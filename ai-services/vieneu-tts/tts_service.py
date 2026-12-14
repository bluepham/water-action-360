"""
Standalone VieNeu-TTS v3 Turbo OpenAI-Compatible Microservice Wrapper for WATER ACTION 360
Repository reference: https://github.com/pnnbao97/VieNeu-TTS
Exposes:
  - GET  /health
  - GET  /v1/models
  - GET  /v1/voices
  - POST /v1/audio/speech
Can run standalone on port 8018 (`python ai-services/vieneu-tts/tts_service.py`) or connect to an existing VieNeu daemon.
"""
import hashlib
import io
import os
import threading
import wave
from pathlib import Path
from typing import Any

import numpy as np
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = ROOT / "assets" / "audio" / "vieneu_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

ENGINE_MODE = os.environ.get("VIENEU_MODE", "v3turbo")
DEFAULT_VOICE = os.environ.get("VIENEU_DEFAULT_VOICE", "Mai Anh")

app = FastAPI(title="WATER ACTION 360 - VieNeu-TTS Service", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

_engine: Any = None
_lock = threading.Lock()
_voices: list[dict[str, str]] = []


def get_tts_engine() -> Any:
    global _engine, _voices
    if _engine is None:
        with _lock:
            if _engine is None:
                from vieneu import Vieneu  # type: ignore

                _engine = Vieneu(mode=ENGINE_MODE)
                raw = _engine.list_preset_voices()
                _voices = [
                    {"label": str(v[0]), "id": str(v[1])} if isinstance(v, (list, tuple)) and len(v) >= 2 else {"label": str(v), "id": str(v)}
                    for v in (raw or [])
                ]
    return _engine


class SpeechReq(BaseModel):
    model: str = "vieneu-v3-turbo"
    input: str
    voice: str = DEFAULT_VOICE


@app.get("/health")
def health():
    eng = get_tts_engine()
    return JSONResponse({"ok": bool(eng), "engine": "pnnbao97/VieNeu-TTS", "mode": ENGINE_MODE, "defaultVoice": DEFAULT_VOICE, "voices": _voices})


@app.get("/v1/models")
def models():
    return {"object": "list", "data": [{"id": "vieneu-v3-turbo", "owned_by": "pnnbao97/VieNeu-TTS"}]}


@app.get("/v1/voices")
def voices():
    get_tts_engine()
    return {"object": "list", "voices": _voices, "defaultVoice": DEFAULT_VOICE}


@app.post("/v1/audio/speech")
def speech(req: SpeechReq):
    txt = " ".join(req.input.strip().split())[:600]
    if not txt:
        raise HTTPException(status_code=400, detail="Empty text")
    voice = req.voice.strip() or DEFAULT_VOICE
    key = hashlib.sha256(f"{ENGINE_MODE}|{voice}|{txt}".encode("utf-8")).hexdigest()[:22]
    out_wav = CACHE_DIR / f"vn_{key}.wav"
    if not out_wav.exists():
        eng = get_tts_engine()
        with _lock:
            arr = np.asarray(eng.infer(txt, voice=voice), dtype=np.float32).reshape(-1)
            pcm16 = np.clip(arr * 32767.0, -32768, 32767).astype(np.int16)
            buf = io.BytesIO()
            with wave.open(buf, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(48000)
                wf.writeframes(pcm16.tobytes())
            out_wav.write_bytes(buf.getvalue())
    return FileResponse(str(out_wav), media_type="audio/wav")


if __name__ == "__main__":
    port = int(os.environ.get("VIENEU_PORT", "8018"))
    uvicorn.run(app, host="127.0.0.1", port=port)
