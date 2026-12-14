import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, get_current_user_optional, require_teacher
from app.models.cva_bot_entities import (
    CvaCardMastery,
    CvaEpisode,
    CvaEpisodeProgress,
    CvaKnowledgeCard,
    CvaMission,
    CvaMissionSubmission,
)
from app.models.entities import Badge, StemResult, StudentProfile, User, UserBadge, WaterTransaction
from app.services.cva_bot_seed import CVA_6_BADGES
from app.services.gamification import (
    award_green_points,
    create_notification,
    evaluate_and_award_badges,
    log_audit,
    record_verified_water_transaction,
)

router = APIRouter(tags=["CVA Bot Adventure - 3D Comics, Animations, 24 Missions & Knowledge Vault"])


class EpisodeProgressPayload(BaseModel):
    step: str  # comic | film | sim


class SubmitMissionPayload(BaseModel):
    report_text: str = Field(..., min_length=4, max_length=3000)
    photo_url: Optional[str] = None
    video_url: Optional[str] = None
    water_saved_liters: float = Field(default=0.0, ge=0.0, le=20000.0)


class ReviewMissionPayload(BaseModel):
    decision: str  # approved | needs_revision | rejected
    teacher_feedback: str = ""
    adjusted_water_liters: Optional[float] = None


class ProposeCardPayload(BaseModel):
    term_en: str = Field(..., min_length=2, max_length=120)
    ipa: str = ""
    term_vi: str = Field(..., min_length=2, max_length=150)
    topic_group: str = "eco_stem"
    core_science_vi: str = Field(..., min_length=5, max_length=1500)
    application_prompt_vi: str = ""


@router.get("/api/cva-bot/hub")
def get_cva_bot_hub(
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    episodes = db.query(CvaEpisode).order_by(CvaEpisode.episode_number.asc()).all()
    missions = db.query(CvaMission).order_by(CvaMission.mission_order.asc()).all()

    prog_map: dict[int, CvaEpisodeProgress] = {}
    sub_map: dict[int, CvaMissionSubmission] = {}
    owned_badge_codes: set[str] = set()
    mastered_cards_count = 0
    stem_sims_done = 0
    knowledge_points = 0
    verified_liters = 0.0

    if current_user:
        for p in db.query(CvaEpisodeProgress).filter(CvaEpisodeProgress.user_id == current_user.id).all():
            prog_map[p.episode_number] = p
        for s in db.query(CvaMissionSubmission).filter(CvaMissionSubmission.user_id == current_user.id).all():
            sub_map[s.mission_id] = s
        owned_badge_codes = {
            r[0]
            for r in db.query(Badge.code)
            .join(UserBadge, UserBadge.badge_id == Badge.id)
            .filter(UserBadge.user_id == current_user.id)
            .all()
        }
        mastered_cards_count = (
            db.query(func.count(CvaCardMastery.id))
            .filter(CvaCardMastery.user_id == current_user.id, CvaCardMastery.mastered.is_(True))
            .scalar()
            or 0
        )
        stem_sims_done = (
            db.query(func.count(func.distinct(StemResult.stem_model_id)))
            .filter(StemResult.user_id == current_user.id)
            .scalar()
            or 0
        )
        sp = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
        knowledge_points = sp.total_green_points if sp else 0
        verified_liters = (
            db.query(func.coalesce(func.sum(WaterTransaction.liters), 0.0))
            .filter(WaterTransaction.user_id == current_user.id, WaterTransaction.is_verified.is_(True))
            .scalar()
            or 0.0
        )

    cva_codes = [b[0] for b in CVA_6_BADGES]
    badge_rows = db.query(Badge).filter(Badge.code.in_(cva_codes)).all()
    badge_by_code = {b.code: b for b in badge_rows}
    six_badges = []
    for code, nvi, nen, dvi, den, glb_url, col, ctype, thresh in CVA_6_BADGES:
        b = badge_by_code.get(code)
        six_badges.append(
            {
                "id": b.id if b else 0,
                "code": code,
                "name_vi": nvi,
                "name_en": nen,
                "description_vi": dvi,
                "description_en": den,
                "glb_url": glb_url,
                "color_hex": col,
                "criteria_type": ctype,
                "criteria_threshold": thresh,
                "earned": code in owned_badge_codes,
            }
        )

    comics_done = sum(1 for p in prog_map.values() if p.comic_completed)
    films_done = sum(1 for p in prog_map.values() if p.film_completed)
    sims_ep_done = sum(1 for p in prog_map.values() if p.sim_completed)
    missions_verified = sum(1 for s in sub_map.values() if s.status == "approved")

    return {
        "mascots": {
            "nam": {
                "name_vi": "CVA Bot Nam – Nhà khám phá",
                "name_en": "CVA Bot Boy – Explorer",
                "avatar_url": "/images/cva_bot_nam.jpg",
                "glb_url": "/models/cva_bot_nam.glb",
                "voice_vi": "Minh Đức",
                "voice_en": "en-US-GuyNeural",
            },
            "nu": {
                "name_vi": "CVA Bot Nữ – Nhà khoa học nhí",
                "name_en": "CVA Bot Girl – Young Scientist",
                "avatar_url": "/images/cva_bot_nu.jpg",
                "glb_url": "/models/cva_bot_nu.glb",
                "voice_vi": "Mai Anh",
                "voice_en": "en-US-AriaNeural",
            },
        },
        "passport_progress": {
            "comics_completed": comics_done,
            "comics_total": 8,
            "films_completed": films_done,
            "films_total": 8,
            "sims_completed": max(stem_sims_done, sims_ep_done),
            "sims_total": 15,
            "missions_verified": missions_verified,
            "missions_submitted": len(sub_map),
            "missions_total": 24,
            "cards_mastered": int(mastered_cards_count),
            "cards_total": 60,
            "badges_earned": sum(1 for x in six_badges if x["earned"]),
            "badges_total": 6,
            "knowledge_points": int(knowledge_points),
            "verified_water_liters": round(float(verified_liters), 1),
        },
        "six_badges": six_badges,
        "episodes": [
            {
                "id": ep.id,
                "episode_number": ep.episode_number,
                "slug": ep.slug,
                "title_vi": ep.title_vi,
                "title_en": ep.title_en,
                "theme_vi": ep.theme_vi,
                "theme_en": ep.theme_en,
                "cover_image_url": ep.cover_image_url,
                "linked_stem_slug": ep.linked_stem_slug,
                "linked_badge_code": ep.linked_badge_code,
                "comic_panels": json.loads(ep.comic_panels_json or "[]"),
                "film_scenes": json.loads(ep.film_scenes_json or "[]"),
                "film_duration_sec": ep.film_duration_sec,
                "key_takeaway_vi": ep.key_takeaway_vi,
                "key_takeaway_en": ep.key_takeaway_en,
                "comic_completed": bool(prog_map.get(ep.episode_number) and prog_map[ep.episode_number].comic_completed),
                "film_completed": bool(prog_map.get(ep.episode_number) and prog_map[ep.episode_number].film_completed),
                "sim_completed": bool(prog_map.get(ep.episode_number) and prog_map[ep.episode_number].sim_completed),
            }
            for ep in episodes
        ],
        "missions": [
            {
                "id": m.id,
                "episode_number": m.episode_number,
                "mission_order": m.mission_order,
                "mission_type": m.mission_type,
                "title_vi": m.title_vi,
                "title_en": m.title_en,
                "guide_vi": m.guide_vi,
                "guide_en": m.guide_en,
                "expected_evidence_vi": m.expected_evidence_vi,
                "reward_points": m.reward_points,
                "suggested_water_liters": m.suggested_water_liters,
                "water_saving_type": m.water_saving_type,
                "submission": (
                    {
                        "id": sub_map[m.id].id,
                        "status": sub_map[m.id].status,
                        "report_text": sub_map[m.id].report_text,
                        "photo_url": sub_map[m.id].photo_url,
                        "video_url": sub_map[m.id].video_url,
                        "water_saved_liters": sub_map[m.id].water_saved_liters,
                        "awarded_points": sub_map[m.id].awarded_points,
                        "teacher_feedback": sub_map[m.id].teacher_feedback,
                    }
                    if m.id in sub_map
                    else None
                ),
            }
            for m in missions
        ],
    }


@router.post("/api/cva-bot/episodes/{episode_number}/progress")
def mark_cva_episode_progress(
    episode_number: int,
    payload: EpisodeProgressPayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ep = db.query(CvaEpisode).filter(CvaEpisode.episode_number == episode_number).first()
    if not ep:
        raise HTTPException(status_code=404, detail="Không tìm thấy tập truyện CVA Bot.")

    prog = (
        db.query(CvaEpisodeProgress)
        .filter(CvaEpisodeProgress.user_id == current_user.id, CvaEpisodeProgress.episode_id == ep.id)
        .first()
    )
    if not prog:
        prog = CvaEpisodeProgress(user_id=current_user.id, episode_id=ep.id, episode_number=episode_number)
        db.add(prog)

    if payload.step == "comic":
        prog.comic_completed = True
    elif payload.step == "film":
        prog.film_completed = True
    elif payload.step == "sim":
        prog.sim_completed = True

    awarded = award_green_points(
        db,
        user_id=current_user.id,
        points=15,
        reason=f"Hoàn thành {payload.step} Tập {episode_number}: {ep.title_vi}",
        source_type="cva_episode",
        source_id=ep.id,
        idempotency_key=f"cva_ep_{current_user.id}_{episode_number}_{payload.step}",
    )
    evaluate_and_award_badges(db, current_user.id)
    db.commit()
    return {"ok": True, "points_awarded": 15 if awarded else 0}


@router.post("/api/cva-bot/missions/{mission_id}/submit", status_code=201)
def submit_cva_mission(
    mission_id: int,
    payload: SubmitMissionPayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mission = db.query(CvaMission).filter(CvaMission.id == mission_id).first()
    if not mission:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhiệm vụ CVA Bot.")

    sub = (
        db.query(CvaMissionSubmission)
        .filter(CvaMissionSubmission.user_id == current_user.id, CvaMissionSubmission.mission_id == mission_id)
        .first()
    )
    if sub:
        sub.report_text = payload.report_text.strip()
        if payload.photo_url:
            sub.photo_url = payload.photo_url
        if payload.video_url:
            sub.video_url = payload.video_url
        sub.water_saved_liters = payload.water_saved_liters
        if sub.status != "approved":
            sub.status = "pending"
    else:
        sub = CvaMissionSubmission(
            user_id=current_user.id,
            mission_id=mission_id,
            report_text=payload.report_text.strip(),
            photo_url=payload.photo_url,
            video_url=payload.video_url,
            water_saved_liters=payload.water_saved_liters,
            status="pending",
        )
        db.add(sub)

    db.commit()
    return {
        "ok": True,
        "status": sub.status,
        "message": "Đã nộp minh chứng nhiệm vụ CVA Bot! Điểm tri thức và lít nước sẽ được cộng ngay sau khi Giáo viên xác nhận.",
    }


@router.get("/api/cva-bot/admin/submissions")
def list_cva_submissions_for_teacher(
    status: str = Query(default="pending"),
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    q = (
        db.query(CvaMissionSubmission, CvaMission, User)
        .join(CvaMission, CvaMission.id == CvaMissionSubmission.mission_id)
        .join(User, User.id == CvaMissionSubmission.user_id)
    )
    if status != "all":
        q = q.filter(CvaMissionSubmission.status == status)
    rows = q.order_by(CvaMissionSubmission.created_at.desc()).limit(60).all()

    out = []
    for sub, m, u in rows:
        sp = db.query(StudentProfile).filter(StudentProfile.user_id == u.id).first()
        out.append(
            {
                "id": sub.id,
                "mission_id": m.id,
                "mission_order": m.mission_order,
                "episode_number": m.episode_number,
                "mission_title_vi": m.title_vi,
                "reward_points": m.reward_points,
                "student_name": u.full_name,
                "class_name": sp.class_name if sp else "",
                "school_name": sp.school_name if sp else "",
                "report_text": sub.report_text,
                "photo_url": sub.photo_url,
                "video_url": sub.video_url,
                "water_saved_liters": sub.water_saved_liters,
                "status": sub.status,
                "teacher_feedback": sub.teacher_feedback,
                "created_at": sub.created_at.isoformat(),
            }
        )
    return {"submissions": out}


@router.post("/api/cva-bot/admin/submissions/{sub_id}/review")
def review_cva_mission_submission(
    sub_id: int,
    payload: ReviewMissionPayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    sub = db.query(CvaMissionSubmission).filter(CvaMissionSubmission.id == sub_id).first()
    if not sub:
        raise HTTPException(status_code=404, detail="Không tìm thấy bài nộp nhiệm vụ.")
    mission = db.query(CvaMission).filter(CvaMission.id == sub.mission_id).first()
    sp = db.query(StudentProfile).filter(StudentProfile.user_id == sub.user_id).first()

    if payload.adjusted_water_liters is not None:
        sub.water_saved_liters = round(max(0.0, payload.adjusted_water_liters), 2)
    sub.status = payload.decision
    sub.teacher_feedback = payload.teacher_feedback
    sub.reviewed_by = teacher.id

    if payload.decision == "approved":
        if not sub.points_locked:
            newly = award_green_points(
                db,
                user_id=sub.user_id,
                points=mission.reward_points,
                reason=f"Nhiệm vụ CVA Bot #{mission.mission_order} được duyệt: {mission.title_vi}",
                source_type="cva_mission",
                source_id=sub.id,
                idempotency_key=f"cva_mission_pts_{sub.id}",
                increment_activity_count=True,
            )
            if newly:
                sub.awarded_points = mission.reward_points
            sub.points_locked = True

        if sub.water_saved_liters > 0:
            record_verified_water_transaction(
                db,
                idempotency_key=f"cva_mission_water_{sub.id}",
                user_id=sub.user_id,
                source_type="cva_mission",
                source_id=sub.id,
                volume_category=mission.water_saving_type,
                liters=sub.water_saved_liters,
                verified_by=teacher.id,
                classroom_id=sp.classroom_id if sp else None,
                school_id=sp.school_id if sp else None,
                formula_expression=f"Nhiệm vụ CVA Bot Tập {mission.episode_number}",
                method_note=mission.title_vi,
            )

        evaluate_and_award_badges(db, sub.user_id)
        create_notification(
            db,
            user_id=sub.user_id,
            title_vi=f"CVA Bot chúc mừng! Nhiệm vụ #{mission.mission_order} đã được duyệt!",
            title_en=f"CVA Bot Mission #{mission.mission_order} Approved!",
            message_vi=f"+{mission.reward_points} Điểm tri thức & +{sub.water_saved_liters} Lít vào Ngân hàng giọt nước.",
            message_en=f"+{mission.reward_points} Knowledge Points & +{sub.water_saved_liters} L saved.",
            link_path="/cva-bot",
        )

    log_audit(db, teacher.id, f"review_cva_mission_{payload.decision}", "cva_mission_submissions", str(sub.id))
    db.commit()
    return {"ok": True, "status": sub.status}


# ── KNOWLEDGE VAULT: 60 BIO-WATER ENGLISH FLASHCARDS ─────────────────────────

@router.get("/api/cva-bot/knowledge-cards")
def list_knowledge_cards(
    topic_group: Optional[str] = None,
    q: Optional[str] = None,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    is_teacher = current_user and current_user.role in ("teacher", "admin")
    query = db.query(CvaKnowledgeCard)
    if not is_teacher:
        query = query.filter(CvaKnowledgeCard.is_approved.is_(True))
    if topic_group and topic_group != "all":
        query = query.filter(CvaKnowledgeCard.topic_group == topic_group)
    if q and q.strip():
        term = f"%{q.strip()}%"
        query = query.filter((CvaKnowledgeCard.term_en.ilike(term)) | (CvaKnowledgeCard.term_vi.ilike(term)))

    cards = query.order_by(CvaKnowledgeCard.id.asc()).all()
    mastered_ids: set[int] = set()
    if current_user:
        mastered_ids = {
            r[0]
            for r in db.query(CvaCardMastery.card_id)
            .filter(CvaCardMastery.user_id == current_user.id, CvaCardMastery.mastered.is_(True))
            .all()
        }

    return {
        "total": len(cards),
        "mastered_count": len(mastered_ids),
        "cards": [
            {
                "id": c.id,
                "term_en": c.term_en,
                "ipa": c.ipa,
                "term_vi": c.term_vi,
                "topic_group": c.topic_group,
                "episode_number": c.episode_number,
                "core_science_vi": c.core_science_vi,
                "core_science_en": c.core_science_en,
                "application_prompt_vi": c.application_prompt_vi,
                "application_prompt_en": c.application_prompt_en,
                "linked_stem_slug": c.linked_stem_slug,
                "is_approved": c.is_approved,
                "mastered": c.id in mastered_ids,
            }
            for c in cards
        ],
    }


@router.post("/api/cva-bot/knowledge-cards/{card_id}/master")
def toggle_card_mastery(
    card_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(CvaCardMastery)
        .filter(CvaCardMastery.user_id == current_user.id, CvaCardMastery.card_id == card_id)
        .first()
    )
    if existing:
        existing.mastered = not existing.mastered
        state = existing.mastered
    else:
        db.add(CvaCardMastery(user_id=current_user.id, card_id=card_id, mastered=True))
        state = True
        award_green_points(
            db,
            user_id=current_user.id,
            points=5,
            reason=f"Thuộc thẻ thuật ngữ Kho báu tri thức #{card_id}",
            source_type="cva_card",
            source_id=card_id,
            idempotency_key=f"cva_card_{current_user.id}_{card_id}",
        )
    db.commit()
    return {"ok": True, "mastered": state}


@router.post("/api/cva-bot/knowledge-cards/propose", status_code=201)
def propose_new_knowledge_card(
    payload: ProposeCardPayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    is_teacher = current_user.role in ("teacher", "admin")
    card = CvaKnowledgeCard(
        term_en=payload.term_en.strip(),
        ipa=payload.ipa.strip() or "/.../",
        term_vi=payload.term_vi.strip(),
        topic_group=payload.topic_group,
        core_science_vi=payload.core_science_vi.strip(),
        core_science_en=payload.core_science_vi.strip(),
        application_prompt_vi=payload.application_prompt_vi.strip(),
        is_approved=is_teacher,
        created_by=current_user.id,
    )
    db.add(card)
    db.commit()
    return {"ok": True, "id": card.id, "is_approved": card.is_approved}
