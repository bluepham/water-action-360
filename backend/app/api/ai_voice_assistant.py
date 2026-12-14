import hashlib
import re
import shutil
import subprocess
from pathlib import Path
from typing import Optional

import edge_tts
import httpx
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import TTS_CACHE_DIR, settings
from app.core.database import get_db
from app.models.entities import LearningResource, StemModel, WaterAnalysisResult
from app.services.vn_tts_normalizer import normalize_vietnamese_tts_text

router = APIRouter(tags=["VieNeu-TTS 3-Region Voice, Speech-to-Text & Water Assistant RAG"])

# Canonical regional mapping verified against pnnbao97/VieNeu-TTS v3 Turbo preset voices
REGIONAL_VOICE_CATALOG = [
    {"id": "Mai Anh", "name": "Mai Anh", "region": "north", "gender": "female", "lang": "vi", "group_vi": "Giọng nữ miền Bắc (Mặc định)", "group_en": "Northern Vietnamese Female (Default)"},
    {"id": "Ngọc Linh", "name": "Ngọc Linh", "region": "north", "gender": "female", "lang": "vi", "group_vi": "Giọng nữ miền Bắc (Kể chuyện)", "group_en": "Northern Vietnamese Female (Story)"},
    {"id": "Minh Đức", "name": "Minh Đức", "region": "north", "gender": "male", "lang": "vi", "group_vi": "Giọng nam miền Bắc", "group_en": "Northern Vietnamese Male"},
    {"id": "Hải Đăng", "name": "Hải Đăng", "region": "north", "gender": "male", "lang": "vi", "group_vi": "Giọng nam miền Bắc (Tự nhiên)", "group_en": "Northern Vietnamese Male (Natural)"},
    {"id": "Quang Sơn", "name": "Quang Sơn", "region": "central", "gender": "male", "lang": "vi", "group_vi": "Giọng nam miền Trung", "group_en": "Central Vietnamese Male"},
    {"id": "Ngọc Trân", "name": "Ngọc Trân", "region": "central", "gender": "female", "lang": "vi", "group_vi": "Giọng nữ miền Trung", "group_en": "Central Vietnamese Female"},
    {"id": "Thái Sơn", "name": "Thái Sơn", "region": "south", "gender": "male", "lang": "vi", "group_vi": "Giọng nam miền Nam", "group_en": "Southern Vietnamese Male"},
    {"id": "Mỹ Duyên", "name": "Mỹ Duyên", "region": "south", "gender": "female", "lang": "vi", "group_vi": "Giọng nữ miền Nam", "group_en": "Southern Vietnamese Female"},
    {"id": "Thùy Dung", "name": "Thùy Dung", "region": "south", "gender": "female", "lang": "vi", "group_vi": "Giọng nữ miền Nam (Tin tức)", "group_en": "Southern Vietnamese Female (News)"},
    {"id": "en-US-AriaNeural", "name": "Aria (English STEM)", "region": "english", "gender": "female", "lang": "en", "group_vi": "Giọng tiếng Anh (Nữ)", "group_en": "English Female Voice"},
    {"id": "en-US-GuyNeural", "name": "Guy (English STEM)", "region": "english", "gender": "male", "lang": "en", "group_vi": "Giọng tiếng Anh (Nam)", "group_en": "English Male Voice"},
]


def _probe_vieneu_engine() -> dict:
    """Queries the installed local VieNeu-TTS server for live health and verified preset voices."""
    try:
        with httpx.Client(timeout=2.5) as client:
            r = client.get(f"{settings.VIENEU_TTS_URL}/health")
            if r.status_code == 200:
                data = r.json()
                raw_voices = data.get("voices") or []
                installed_ids = {v.get("id") for v in raw_voices if isinstance(v, dict) and v.get("id")}
                return {"online": True, "engine": data.get("engine", "pnnbao97/VieNeu-TTS"), "mode": data.get("mode", "v3turbo"), "installed_ids": installed_ids}
    except Exception:
        pass
    return {"online": False, "engine": "fallback", "mode": "offline", "installed_ids": set()}


def _espeak_fallback_wav(text: str, lang: str, out_path: Path) -> bool:
    win_bin = Path("C:/Program Files/eSpeak NG/espeak-ng.exe")
    linux_bin = shutil.which("espeak-ng")
    espeak_cmd = str(win_bin) if win_bin.exists() else linux_bin
    if not espeak_cmd:
        return False
    voice_code = "en-us" if lang == "en" else "vi"
    try:
        subprocess.run(
            [espeak_cmd, "-v", voice_code, "-s", "155", "-w", str(out_path), text[:600]],
            check=True,
            timeout=8,
            capture_output=True,
        )
        return out_path.exists() and out_path.stat().st_size > 128
    except Exception:
        return False


class SpeechPayload(BaseModel):
    model: str = "vieneu-v3-turbo"
    input: str = Field(..., min_length=1, max_length=1800)
    voice: str = "Mai Anh"
    lang: str = "vi"
    speed: float = Field(default=1.0, ge=0.5, le=2.0)


@router.get("/api/tts/health")
@router.get("/health")
def tts_health():
    probe = _probe_vieneu_engine()
    return {
        "status": "ok",
        "vieneu_online": probe["online"],
        "vieneu_engine": probe["engine"],
        "vieneu_mode": probe["mode"],
        "vieneu_url": settings.VIENEU_TTS_URL,
        "english_tts_enabled": settings.ENABLE_EDGE_TTS_ENGLISH,
        "voice_cloning_enabled": False,
    }


@router.get("/v1/models")
@router.get("/api/tts/models")
def tts_models():
    probe = _probe_vieneu_engine()
    return {
        "object": "list",
        "data": [
            {"id": "vieneu-v3-turbo", "owned_by": "pnnbao97/VieNeu-TTS", "online": probe["online"]},
            {"id": "english-neural-tts", "owned_by": "edge-tts/espeak-ng", "online": True},
        ],
    }


@router.get("/v1/voices")
@router.get("/api/tts/voices")
def list_verified_voices():
    probe = _probe_vieneu_engine()
    installed = probe["installed_ids"]
    voices = []
    for item in REGIONAL_VOICE_CATALOG:
        if item["lang"] == "vi":
            # Only list Vietnamese regional voices that are genuinely verified on the installed VieNeu-TTS engine (or fallback note if engine offline)
            is_verified = (item["id"] in installed) if probe["online"] else False
            if probe["online"] and not is_verified:
                continue
            voices.append({**item, "verified_in_model": is_verified, "engine": "VieNeu-TTS v3 Turbo" if is_verified else "Browser/eSpeak Fallback"})
        else:
            voices.append({**item, "verified_in_model": True, "engine": "Neural English TTS"})

    return {
        "object": "list",
        "vieneu_online": probe["online"],
        "default_voice": "Mai Anh",
        "data": voices,
    }


async def _synthesize_to_cache(text: str, voice: str, lang: str) -> tuple[Path, str, str]:
    raw_clean = " ".join(text.strip().split())[:1000]
    is_english = lang == "en" or voice.startswith("en-")
    clean_text = raw_clean if is_english else normalize_vietnamese_tts_text(raw_clean)[:1000]
    chosen_voice = voice if not (is_english and not voice.startswith("en-")) else "en-US-AriaNeural"
    if not is_english and chosen_voice.startswith("en-"):
        chosen_voice = "Mai Anh"

    cache_key = hashlib.sha256(f"{lang}|{chosen_voice}|{clean_text}".encode("utf-8")).hexdigest()[:24]

    if is_english:
        mp3_path = TTS_CACHE_DIR / f"en_{cache_key}.mp3"
        if mp3_path.exists() and mp3_path.stat().st_size > 200:
            return mp3_path, "audio/mpeg", "edge-tts-cache"
        if settings.ENABLE_EDGE_TTS_ENGLISH:
            try:
                comm = edge_tts.Communicate(clean_text, chosen_voice)
                await comm.save(str(mp3_path))
                if mp3_path.exists() and mp3_path.stat().st_size > 200:
                    return mp3_path, "audio/mpeg", "edge-tts"
            except Exception:
                pass
        wav_fallback = TTS_CACHE_DIR / f"en_fb_{cache_key}.wav"
        if _espeak_fallback_wav(clean_text, "en", wav_fallback):
            return wav_fallback, "audio/wav", "espeak-ng"
        raise HTTPException(status_code=503, detail="English TTS temporarily unavailable.")

    # 1. Primary Vietnamese 3-Region Synthesis via local pnnbao97/VieNeu-TTS
    wav_path = TTS_CACHE_DIR / f"vi_{cache_key}.wav"
    if wav_path.exists() and wav_path.stat().st_size > 256:
        return wav_path, "audio/wav", "VieNeu-TTS-cache"

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                f"{settings.VIENEU_TTS_URL}/v1/audio/speech",
                json={"model": "vieneu-v3-turbo", "input": clean_text, "voice": chosen_voice},
            )
            if resp.status_code == 200 and len(resp.content) > 256:
                wav_path.write_bytes(resp.content)
                return wav_path, "audio/wav", "VieNeu-TTS"
    except Exception:
        pass

    # 2. Cloud Render Deployment Neural Vietnamese Fallback (Male & Female role voices via edge-tts, 0 MB RAM)
    mp3_vi_path = TTS_CACHE_DIR / f"vi_neural_{cache_key}.mp3"
    if mp3_vi_path.exists() and mp3_vi_path.stat().st_size > 200:
        return mp3_vi_path, "audio/mpeg", "cloud-vi-neural-cache"
    try:
        male_voices = {"Minh Đức", "Hải Đăng", "Quang Sơn", "Thái Sơn"}
        vi_neural_voice = "vi-VN-NamMinhNeural" if chosen_voice in male_voices else "vi-VN-HoaiMyNeural"
        comm_vi = edge_tts.Communicate(clean_text, vi_neural_voice)
        await comm_vi.save(str(mp3_vi_path))
        if mp3_vi_path.exists() and mp3_vi_path.stat().st_size > 200:
            return mp3_vi_path, "audio/mpeg", f"cloud-neural-{vi_neural_voice}"
    except Exception:
        pass

    # 3. Offline fallback via eSpeak-NG Vietnamese (Windows & Linux)
    if _espeak_fallback_wav(clean_text, "vi", wav_path):
        return wav_path, "audio/wav", "espeak-ng-fallback"

    raise HTTPException(status_code=503, detail="Dịch vụ giọng đọc VieNeu-TTS đang bận hoặc chưa khởi động.")


@router.post("/v1/audio/speech")
@router.post("/api/tts/speech")
async def synthesize_speech_post(payload: SpeechPayload):
    audio_path, media_type, engine_used = await _synthesize_to_cache(payload.input, payload.voice, payload.lang)
    return FileResponse(
        path=str(audio_path),
        media_type=media_type,
        filename=audio_path.name,
        headers={"X-TTS-Engine": engine_used, "Cache-Control": "public, max-age=86400"},
    )


@router.get("/api/tts/speak")
async def synthesize_speech_get(
    text: str = Query(..., min_length=1, max_length=1200),
    voice: str = Query("Mai Anh"),
    lang: str = Query("vi"),
):
    audio_path, media_type, engine_used = await _synthesize_to_cache(text, voice, lang)
    return FileResponse(
        path=str(audio_path),
        media_type=media_type,
        filename=audio_path.name,
        headers={"X-TTS-Engine": engine_used, "Cache-Control": "public, max-age=86400"},
    )


# ── SPEECH-TO-TEXT (OPT-IN MICROPHONE ONLY, ZERO VOICE CLONING) ──────────────

@router.post("/api/stt/transcribe")
async def transcribe_speech_audio(
    file: UploadFile = File(...),
    lang: str = Query(default="vi"),
):
    raw = await file.read()
    if len(raw) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Tệp ghi âm quá lớn (tối đa 10MB).")
    # Try local faster-whisper if installed in runtime
    try:
        import tempfile
        from faster_whisper import WhisperModel  # type: ignore

        with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tf:
            tf.write(raw)
            tmp_path = tf.name
        model = WhisperModel("small", device="cpu", compute_type="int8")
        segments, _ = model.transcribe(tmp_path, language="en" if lang == "en" else "vi")
        transcript = " ".join(seg.text.strip() for seg in segments).strip()
        Path(tmp_path).unlink(missing_ok=True)
        return {"ok": True, "engine": "faster-whisper-local", "text": transcript}
    except Exception:
        return {
            "ok": False,
            "engine": "browser_web_speech_recommended",
            "detail": "Sử dụng nhận diện giọng nói trực tiếp Web Speech API trên trình duyệt (tiếng Việt / tiếng Anh).",
        }


# ── WATER ASSISTANT BILINGUAL RAG AI ─────────────────────────────────────────

class AssistantChatPayload(BaseModel):
    question: str = Field(..., min_length=2, max_length=1500)
    lang: str = "vi"
    scan_result_id: Optional[int] = None
    stem_model_slug: Optional[str] = None


def _scrub_pii(text: str) -> str:
    """Removes phone numbers, emails, and exact GPS decimals before any optional external LLM call."""
    cleaned = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "[EMAIL_REDACTED]", text)
    cleaned = re.sub(r"\b0\d{8,10}\b", "[PHONE_REDACTED]", cleaned)
    cleaned = re.sub(r"\b\d{1,2}\.\d{4,}\b", "[COORD_ROUNDED]", cleaned)
    return cleaned


def _retrieve_rag_resources(db: Session, query: str) -> list[LearningResource]:
    docs = db.query(LearningResource).filter(LearningResource.is_teacher_verified.is_(True)).all()
    q_tokens = set(re.findall(r"\w+", query.lower()))
    scored = []
    for doc in docs:
        haystack = f"{doc.title_vi} {doc.title_en} {doc.keywords} {doc.content_vi} {doc.content_en}".lower()
        h_tokens = set(re.findall(r"\w+", haystack))
        overlap = len(q_tokens & h_tokens)
        kw_bonus = sum(2 for kw in (doc.keywords or "").lower().split() if kw in q_tokens)
        scored.append((overlap + kw_bonus, doc))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [d for sc, d in scored[:3] if sc > 0] or docs[:2]


@router.get("/api/assistant/resources")
def list_learning_resources(db: Session = Depends(get_db)):
    docs = db.query(LearningResource).filter(LearningResource.is_teacher_verified.is_(True)).all()
    return {
        "resources": [
            {
                "id": d.id,
                "slug": d.slug,
                "topic": d.topic,
                "title_vi": d.title_vi,
                "title_en": d.title_en,
                "content_vi": d.content_vi,
                "content_en": d.content_en,
            }
            for d in docs
        ]
    }


@router.post("/api/assistant/chat")
async def chat_with_water_assistant(payload: AssistantChatPayload, db: Session = Depends(get_db)):
    q = payload.question.strip()
    is_en = payload.lang == "en"
    rag_docs = _retrieve_rag_resources(db, q)

    exp_context = ""
    if payload.scan_result_id:
        scan = db.query(WaterAnalysisResult).filter(WaterAnalysisResult.id == payload.scan_result_id).first()
        if scan and scan.quality_status == "accepted":
            exp_context = (
                f"[Dữ liệu thực nghiệm đã đo / Measured Screening Data]: HEX={scan.hex_color}, "
                f"pH ước lượng ≈ {scan.estimated_ph} ({scan.estimated_ph_range}), ΔE00={scan.delta_e_2000}."
            )

    sim_context = ""
    if payload.stem_model_slug:
        sm = db.query(StemModel).filter(StemModel.slug == payload.stem_model_slug).first()
        if sm:
            sim_context = (
                f"[Dữ liệu mô phỏng STEM 3D / 3D Simulation Context]: {sm.title_vi} ({sm.title_en}) — {sm.scientific_note_vi}"
            )

    kb_context = "\n\n".join(
        f"- {d.title_en if is_en else d.title_vi}: {d.content_en if is_en else d.content_vi}" for d in rag_docs
    )

    system_rules = (
        "Bạn là WATER ASSISTANT – Trợ lý khoa học giáo dục STEM bảo vệ nguồn nước. "
        "Nguyên tắc bắt buộc: (1) Không tự bịa kết quả phân tích hóa học khi chưa có dữ liệu đo; "
        "(2) Không bao giờ khẳng định nước uống được chỉ dựa vào pH; "
        "(3) Phân biệt rõ [Dữ liệu thực nghiệm], [Dữ liệu mô phỏng 3D] và [Gợi ý học tập STEM]."
    )
    safe_prompt = f"{system_rules}\n\nKho học liệu kiểm duyệt:\n{kb_context}\n{exp_context}\n{sim_context}\n\nCâu hỏi học sinh: {_scrub_pii(q)}"

    # Tier 2: Try Local Ollama if running
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            ol_resp = await client.post(
                f"{settings.OLLAMA_BASE_URL}/api/generate",
                json={"model": settings.OLLAMA_MODEL, "prompt": safe_prompt, "stream": False},
            )
            if ol_resp.status_code == 200:
                ans = (ol_resp.json().get("response") or "").strip()
                if ans:
                    return {
                        "answer": ans,
                        "source_engine": f"Ollama Local ({settings.OLLAMA_MODEL}) + Teacher RAG",
                        "citations": [d.title_en if is_en else d.title_vi for d in rag_docs],
                    }
    except Exception:
        pass

    # Tier 3: Optional Gemini API (ONLY if GEMINI_API_KEY configured, zero PII sent)
    if settings.GEMINI_API_KEY:
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                gem_url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent"
                gem_resp = await client.post(
                    gem_url,
                    params={"key": settings.GEMINI_API_KEY},
                    json={"contents": [{"parts": [{"text": safe_prompt}]}]},
                )
                if gem_resp.status_code == 200:
                    cands = gem_resp.json().get("candidates") or []
                    if cands:
                        txt = cands[0].get("content", {}).get("parts", [{}])[0].get("text", "").strip()
                        if txt:
                            return {
                                "answer": txt,
                                "source_engine": "Gemini Educational API (PII-Scrubbed) + Teacher RAG",
                                "citations": [d.title_en if is_en else d.title_vi for d in rag_docs],
                            }
        except Exception:
            pass

    # Tier 1 / Tier 4 Deterministic Teacher-Verified Bilingual RAG Synthesis
    ql = q.lower()
    sections: list[str] = []

    if exp_context:
        sections.append(exp_context)
    if sim_context:
        sections.append(sim_context)

    if any(w in ql for w in ("uống được", "drink", "potable", "an toàn để uống")):
        if is_en:
            sections.append(
                "**[Scientific Safety Rule]**: Colorimetric pH test strips CANNOT determine if water is safe to drink. "
                "Even if pH is neutral (~7.0), water may still contain bacteria (E. coli), heavy metals, or chemical contaminants that require certified laboratory testing and proper treatment/boiling."
            )
        else:
            sections.append(
                "**[Cảnh báo khoa học quan trọng]**: Chỉ số pH từ giấy chỉ thị màu **KHÔNG đủ cơ sở kết luận nước uống được**. "
                "Dù pH gần trung tính (~7.0), mẫu nước vẫn có thể chứa vi sinh vật (E. coli, Coliform), kim loại nặng hoặc tạp chất hòa tan cần xét nghiệm chuyên sâu và đun sôi/lọc chuẩn."
            )

    if any(w in ql for w in ("ý tưởng", "stem", "dự án", "project", "idea", "chế tạo")):
        if is_en:
            sections.append(
                "**[Educational STEM Project Ideas]**:\n"
                "1. *First-Flush Rainwater Collector*: Build a PVC ball-valve diverter separating the first 15L of roof runoff.\n"
                "2. *Smart Root-Zone Drip Irrigator*: Compare soil moisture & water liters used against traditional hose watering.\n"
                "3. *Anthocyanin Calibration Study*: Measure CIEDE2000 error curves of red cabbage vs. butterfly pea strips across pH 3–11."
            )
        else:
            sections.append(
                "**[Gợi ý ý tưởng dự án STEM thực tế]**:\n"
                "1. *Bộ tách nước mưa đầu mùa tự động*: Dùng ống PVC và phao bóng nổi tách 15 lít nước rửa mái đầu tiên trước khi thu vào bồn tưới cây.\n"
                "2. *Hệ thống tưới nhỏ giọt đối chứng*: Đo định lượng số lít nước tiết kiệm được trên hai luống rau cùng diện tích.\n"
                "3. *Nghiên cứu độ bền màu giấy chỉ thị tự nhiên*: So sánh sai số ΔE00 giữa dịch chiết bắp cải tím và hoa đậu biếc theo thời gian bảo quản."
            )

    # Always include verified RAG knowledge excerpts
    primary = rag_docs[0]
    if is_en:
        sections.append(f"**[Verified STEM Knowledge – {primary.title_en}]**:\n{primary.content_en}")
        if len(rag_docs) > 1:
            sections.append(f"**[Related Reference – {rag_docs[1].title_en}]**:\n{rag_docs[1].content_en}")
        sections.append(
            "**[Self-Check Question]**: Can you identify which variables in your experiment are *measured experimental data* versus *estimated/simulated values*?"
        )
    else:
        sections.append(f"**[Kho tri thức STEM đã kiểm duyệt – {primary.title_vi}]**:\n{primary.content_vi}")
        if len(rag_docs) > 1:
            sections.append(f"**[Tài liệu liên quan – {rag_docs[1].title_vi}]**:\n{rag_docs[1].content_vi}")
        sections.append(
            "**[Câu hỏi gợi mở tư duy]**: Trong thí nghiệm của em, đâu là *số liệu đo thực nghiệm trực tiếp* và đâu là *giá trị ước lượng/mô phỏng*?"
        )

    return {
        "answer": "\n\n".join(sections),
        "source_engine": "Kho tri thức RAG Giáo viên kiểm duyệt (Internal Verified RAG)",
        "citations": [d.title_en if is_en else d.title_vi for d in rag_docs],
    }
