import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, get_current_user_optional, require_teacher
from app.models.entities import (
    Certificate,
    Challenge,
    ChallengeDay,
    ChallengeSubmission,
    Classroom,
    Comment,
    CommunityPost,
    Reaction,
    School,
    StemExperiment,
    StemModel,
    StemResult,
    StudentProfile,
    User,
    WaterTransaction,
)
from app.services.gamification import (
    award_green_points,
    issue_certificate_if_eligible,
    log_audit,
)

router = APIRouter(tags=["Community, 21-Day Challenge, Water Bank & STEM 3D"])


# ── GREEN COMMUNITY ──────────────────────────────────────────────────────────

class CreatePostPayload(BaseModel):
    classroom_group: str = "Cộng đồng chung"
    topic_tag: str = "tiet-kiem-nuoc"
    post_type: str = "story"
    title: str = Field(..., min_length=3, max_length=220)
    content: str = Field(..., min_length=5, max_length=4000)
    image_url: Optional[str] = None
    video_url: Optional[str] = None


class CreateCommentPayload(BaseModel):
    content: str = Field(..., min_length=1, max_length=1000)


class ModeratePostPayload(BaseModel):
    moderation_status: str  # visible | hidden | needs_edit | delete
    moderation_note: str = ""


@router.get("/api/community/posts")
def list_community_posts(
    topic_tag: Optional[str] = None,
    classroom_group: Optional[str] = None,
    q: Optional[str] = None,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    query = db.query(CommunityPost)
    is_teacher = current_user and current_user.role in ("teacher", "admin")
    if not is_teacher:
        query = query.filter(CommunityPost.moderation_status == "visible")

    if topic_tag and topic_tag != "all":
        query = query.filter(CommunityPost.topic_tag == topic_tag)
    if classroom_group and classroom_group != "all":
        query = query.filter(CommunityPost.classroom_group == classroom_group)
    if q and q.strip():
        like_term = f"%{q.strip()}%"
        query = query.filter((CommunityPost.title.ilike(like_term)) | (CommunityPost.content.ilike(like_term)))

    posts = query.order_by(CommunityPost.created_at.desc()).limit(50).all()
    out = []
    for p in posts:
        author = db.query(User).filter(User.id == p.user_id).first()
        sp = db.query(StudentProfile).filter(StudentProfile.user_id == p.user_id).first()
        comments = (
            db.query(Comment, User.full_name)
            .join(User, User.id == Comment.user_id)
            .filter(Comment.post_id == p.id, Comment.is_hidden.is_(False))
            .order_by(Comment.created_at.asc())
            .all()
        )
        out.append(
            {
                "id": p.id,
                "user_id": p.user_id,
                "author_name": author.full_name if author else "Thành viên",
                "author_role": author.role if author else "student",
                "class_name": sp.class_name if sp else "",
                "school_name": sp.school_name if sp else "",
                "classroom_group": p.classroom_group,
                "topic_tag": p.topic_tag,
                "post_type": p.post_type,
                "title": p.title,
                "content": p.content,
                "image_url": p.image_url,
                "video_url": p.video_url,
                "votes_count": p.votes_count,
                "reactions_count": p.reactions_count,
                "comments_count": len(comments),
                "reported_count": p.reported_count,
                "moderation_status": p.moderation_status,
                "moderation_note": p.moderation_note,
                "created_at": p.created_at.isoformat(),
                "comments": [
                    {
                        "id": c.id,
                        "author_name": cname,
                        "content": c.content,
                        "created_at": c.created_at.isoformat(),
                    }
                    for c, cname in comments
                ],
            }
        )
    return {"posts": out}


@router.post("/api/community/posts", status_code=201)
def create_community_post(
    payload: CreatePostPayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = CommunityPost(
        user_id=current_user.id,
        classroom_group=payload.classroom_group.strip() or "Cộng đồng chung",
        topic_tag=payload.topic_tag.strip(),
        post_type=payload.post_type,
        title=payload.title.strip(),
        content=payload.content.strip(),
        image_url=payload.image_url,
        video_url=payload.video_url,
        moderation_status="visible",
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return {"id": post.id, "ok": True}


@router.post("/api/community/posts/{post_id}/react")
def react_to_post(
    post_id: int,
    kind: str = Query(default="like"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = db.query(CommunityPost).filter(CommunityPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Không tìm thấy bài viết.")
    target_type = "vote" if kind == "vote" else "post"
    existing = (
        db.query(Reaction)
        .filter(Reaction.user_id == current_user.id, Reaction.target_type == target_type, Reaction.target_id == post_id)
        .first()
    )
    if not existing:
        db.add(Reaction(user_id=current_user.id, target_type=target_type, target_id=post_id, reaction_kind=kind))
        if kind == "vote":
            post.votes_count = int(post.votes_count or 0) + 1
        else:
            post.reactions_count = int(post.reactions_count or 0) + 1
        db.commit()
    return {"reactions_count": post.reactions_count, "votes_count": post.votes_count}


@router.post("/api/community/posts/{post_id}/comments", status_code=201)
def comment_on_post(
    post_id: int,
    payload: CreateCommentPayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = db.query(CommunityPost).filter(CommunityPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Không tìm thấy bài viết.")
    c = Comment(post_id=post_id, user_id=current_user.id, content=payload.content.strip())
    post.comments_count = int(post.comments_count or 0) + 1
    db.add(c)
    db.commit()
    return {"id": c.id, "ok": True}


@router.post("/api/community/posts/{post_id}/report")
def report_community_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = db.query(CommunityPost).filter(CommunityPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Không tìm thấy bài viết.")
    post.reported_count = int(post.reported_count or 0) + 1
    log_audit(db, current_user.id, "report_post", "community_posts", str(post_id))
    db.commit()
    return {"ok": True, "reported_count": post.reported_count}


@router.post("/api/community/posts/{post_id}/moderate")
def moderate_community_post(
    post_id: int,
    payload: ModeratePostPayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    post = db.query(CommunityPost).filter(CommunityPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Không tìm thấy bài viết.")
    if payload.moderation_status == "delete":
        db.delete(post)
        log_audit(db, teacher.id, "delete_post", "community_posts", str(post_id), {"note": payload.moderation_note})
        db.commit()
        return {"ok": True, "deleted": True}
    post.moderation_status = payload.moderation_status
    post.moderation_note = payload.moderation_note
    log_audit(db, teacher.id, f"moderate_post_{payload.moderation_status}", "community_posts", str(post_id))
    db.commit()
    return {"ok": True, "moderation_status": post.moderation_status}


# ── 21-DAY CHALLENGE & QR CERTIFICATES ───────────────────────────────────────

class SubmitChallengeDayPayload(BaseModel):
    reflection_answer: str = Field(..., min_length=3, max_length=2000)
    evidence_note: str = ""
    evidence_image_url: Optional[str] = None
    water_saved_liters: float = Field(default=0.0, ge=0.0, le=5000.0)


@router.get("/api/challenges/21-days")
def get_21_day_challenge(
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    challenge = db.query(Challenge).filter(Challenge.code == "WATER-21-DAYS").first()
    if not challenge:
        raise HTTPException(status_code=404, detail="Chưa khởi tạo chương trình 21 ngày.")
    days = (
        db.query(ChallengeDay)
        .filter(ChallengeDay.challenge_id == challenge.id)
        .order_by(ChallengeDay.day_number.asc())
        .all()
    )

    submissions_by_day: dict[int, ChallengeSubmission] = {}
    cert = None
    if current_user:
        subs = (
            db.query(ChallengeSubmission)
            .filter(ChallengeSubmission.user_id == current_user.id, ChallengeSubmission.challenge_id == challenge.id)
            .all()
        )
        submissions_by_day = {s.day_number: s for s in subs}
        cert = (
            db.query(Certificate)
            .filter(Certificate.user_id == current_user.id, Certificate.certificate_type == "challenge_21_days")
            .first()
        )

    return {
        "challenge": {
            "id": challenge.id,
            "code": challenge.code,
            "title_vi": challenge.title_vi,
            "title_en": challenge.title_en,
            "description_vi": challenge.description_vi,
            "description_en": challenge.description_en,
            "total_days": challenge.total_days,
            "min_days_for_certificate": challenge.min_days_for_certificate,
        },
        "completed_count": len(submissions_by_day),
        "certificate": (
            {
                "verify_code": cert.verify_code,
                "title_vi": cert.title_vi,
                "title_en": cert.title_en,
                "recipient_display_name": cert.recipient_display_name,
                "school_display_name": cert.school_display_name,
                "issued_at": cert.issued_at.isoformat(),
            }
            if cert
            else None
        ),
        "days": [
            {
                "id": d.id,
                "day_number": d.day_number,
                "title_vi": d.title_vi,
                "title_en": d.title_en,
                "guide_vi": d.guide_vi,
                "guide_en": d.guide_en,
                "task_vi": d.task_vi,
                "task_en": d.task_en,
                "reflection_question_vi": d.reflection_question_vi,
                "reflection_question_en": d.reflection_question_en,
                "illustration_url": d.illustration_url,
                "reward_points": d.reward_points,
                "completed": d.day_number in submissions_by_day,
                "submission": (
                    {
                        "reflection_answer": submissions_by_day[d.day_number].reflection_answer,
                        "evidence_note": submissions_by_day[d.day_number].evidence_note,
                        "evidence_image_url": submissions_by_day[d.day_number].evidence_image_url,
                        "water_saved_liters": submissions_by_day[d.day_number].water_saved_liters,
                        "points_awarded": submissions_by_day[d.day_number].points_awarded,
                        "created_at": submissions_by_day[d.day_number].created_at.isoformat(),
                    }
                    if d.day_number in submissions_by_day
                    else None
                ),
            }
            for d in days
        ],
    }


@router.post("/api/challenges/days/{day_number}/submit")
def submit_challenge_day(
    day_number: int,
    payload: SubmitChallengeDayPayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    challenge = db.query(Challenge).filter(Challenge.code == "WATER-21-DAYS").first()
    cday = (
        db.query(ChallengeDay)
        .filter(ChallengeDay.challenge_id == challenge.id, ChallengeDay.day_number == day_number)
        .first()
    )
    if not cday:
        raise HTTPException(status_code=404, detail="Không tìm thấy ngày thử thách này.")

    existing = (
        db.query(ChallengeSubmission)
        .filter(ChallengeSubmission.user_id == current_user.id, ChallengeSubmission.challenge_day_id == cday.id)
        .first()
    )
    if existing:
        existing.reflection_answer = payload.reflection_answer.strip()
        existing.evidence_note = payload.evidence_note.strip()
        if payload.evidence_image_url:
            existing.evidence_image_url = payload.evidence_image_url
        db.commit()
        return {"ok": True, "already_completed": True, "points_awarded": existing.points_awarded}

    sub = ChallengeSubmission(
        user_id=current_user.id,
        challenge_id=challenge.id,
        challenge_day_id=cday.id,
        day_number=day_number,
        reflection_answer=payload.reflection_answer.strip(),
        evidence_note=payload.evidence_note.strip(),
        evidence_image_url=payload.evidence_image_url,
        water_saved_liters=payload.water_saved_liters,
        status="completed",
        points_awarded=cday.reward_points,
    )
    db.add(sub)
    db.flush()

    award_green_points(
        db,
        user_id=current_user.id,
        points=cday.reward_points,
        reason=f"Hoàn thành Ngày {day_number:02d} Thử thách 21 ngày: {cday.title_vi}",
        source_type="challenge",
        source_id=sub.id,
        idempotency_key=f"challenge_u{current_user.id}_d{day_number}",
    )

    sp = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    cert = issue_certificate_if_eligible(
        db,
        user_id=current_user.id,
        recipient_name=current_user.full_name,
        school_name=sp.school_name if sp else "Trường THCS Phan Văn Trị",
        min_days=challenge.min_days_for_certificate,
    )
    db.commit()
    return {
        "ok": True,
        "day_number": day_number,
        "points_awarded": cday.reward_points,
        "certificate_issued": cert.verify_code if cert else None,
    }


@router.get("/api/certificates/verify/{verify_code}")
def verify_certificate_public(verify_code: str, db: Session = Depends(get_db)):
    cert = db.query(Certificate).filter(Certificate.verify_code == verify_code.strip()).first()
    if not cert:
        raise HTTPException(status_code=404, detail="Mã giấy chứng nhận không tồn tại.")
    # Public verification contains NO sensitive PII (no home address, phone, GPS, or birth date)
    return {
        "valid": True,
        "verify_code": cert.verify_code,
        "title_vi": cert.title_vi,
        "title_en": cert.title_en,
        "recipient_display_name": cert.recipient_display_name,
        "school_display_name": cert.school_display_name,
        "issued_by_name": cert.issued_by_name,
        "issued_at": cert.issued_at.isoformat(),
    }


# ── WATER DROP BANK (STRICTLY SEPARATES WATER LITERS FROM GREEN POINTS) ──────

class FormulaCalcPayload(BaseModel):
    formula_type: str  # flow_duration | rainwater_roof
    flow_rate_lpm: float = 6.0
    reduced_minutes: float = 2.0
    rainfall_mm: float = 35.0
    roof_area_m2: float = 60.0
    runoff_coefficient: float = 0.85


@router.post("/api/water-bank/calculate")
def calculate_water_formula(payload: FormulaCalcPayload):
    if payload.formula_type == "rainwater_roof":
        liters = round(payload.rainfall_mm * payload.roof_area_m2 * payload.runoff_coefficient, 2)
        return {
            "formula_type": "rainwater_roof",
            "formula_vi": "Thể tích nước mưa ước tính (Lít) = Lượng mưa (mm) × Diện tích mái (m²) × Hệ số thu gom",
            "formula_en": "Estimated Rainwater Volume (L) = Rainfall (mm) × Roof Area (m²) × Runoff Coefficient",
            "inputs": {
                "rainfall_mm": {"value": payload.rainfall_mm, "unit": "mm"},
                "roof_area_m2": {"value": payload.roof_area_m2, "unit": "m²"},
                "runoff_coefficient": {"value": payload.runoff_coefficient, "unit": "hệ số (0.60–0.95)"},
            },
            "method": "Quy đổi chuẩn thủy văn: 1 mm mưa trên 1 m² diện tích thu nước = 1 Lít nước.",
            "result_liters": liters,
            "volume_category": "rainwater",
        }
    else:
        liters = round(payload.flow_rate_lpm * payload.reduced_minutes, 2)
        return {
            "formula_type": "flow_duration",
            "formula_vi": "Lượng nước tiết kiệm (Lít) = Lưu lượng dòng chảy (L/phút) × Thời gian giảm sử dụng (phút)",
            "formula_en": "Water Saved (L) = Flow Rate (L/min) × Reduced Usage Time (min)",
            "inputs": {
                "flow_rate_lpm": {"value": payload.flow_rate_lpm, "unit": "Lít/phút"},
                "reduced_minutes": {"value": payload.reduced_minutes, "unit": "phút"},
            },
            "method": "Đo thực nghiệm bằng ca đong thể tích và đồng hồ bấm giây hoặc định mức đầu vòi.",
            "result_liters": liters,
            "volume_category": "measured",
        }


@router.get("/api/water-bank/summary")
def get_water_bank_summary(db: Session = Depends(get_db)):
    txs = db.query(WaterTransaction).filter(WaterTransaction.is_verified.is_(True)).order_by(WaterTransaction.created_at.desc()).all()

    by_category = {"measured": 0.0, "estimated": 0.0, "rainwater": 0.0, "reused": 0.0}
    total_verified_liters = 0.0
    for t in txs:
        by_category[t.volume_category] = round(by_category.get(t.volume_category, 0.0) + float(t.liters), 1)
        total_verified_liters += float(t.liters)

    total_green_points_awarded = db.query(func.coalesce(func.sum(StudentProfile.total_green_points), 0)).scalar() or 0

    # Classroom ranking
    class_rows = (
        db.query(
            Classroom.id,
            Classroom.name,
            Classroom.grade_level,
            Classroom.water_goal_liters,
            School.name.label("school_name"),
            func.coalesce(func.sum(WaterTransaction.liters), 0.0).label("verified_liters"),
        )
        .join(School, School.id == Classroom.school_id)
        .outerjoin(
            WaterTransaction,
            (WaterTransaction.classroom_id == Classroom.id) & (WaterTransaction.is_verified.is_(True)),
        )
        .group_by(Classroom.id, School.name)
        .order_by(func.coalesce(func.sum(WaterTransaction.liters), 0.0).desc())
        .all()
    )

    campaign_goal_liters = sum(float(r.water_goal_liters or 5000.0) for r in class_rows) or 20000.0

    return {
        "total_verified_liters": round(total_verified_liters, 1),
        "breakdown_liters": by_category,
        "separate_green_points_total": int(total_green_points_awarded),
        "campaign_goal_liters": round(campaign_goal_liters, 1),
        "campaign_progress_pct": round(min(100.0, (total_verified_liters / campaign_goal_liters) * 100.0), 1),
        "classroom_leaderboard": [
            {
                "classroom_id": r.id,
                "class_name": r.name,
                "grade_level": r.grade_level,
                "school_name": r.school_name,
                "verified_liters": round(float(r.verified_liters), 1),
                "goal_liters": float(r.water_goal_liters),
                "progress_pct": round(min(100.0, (float(r.verified_liters) / max(1.0, float(r.water_goal_liters))) * 100.0), 1),
            }
            for r in class_rows
        ],
        "recent_verified_transactions": [
            {
                "id": t.id,
                "volume_category": t.volume_category,
                "liters": t.liters,
                "formula_expression": t.formula_expression,
                "method_note": t.method_note,
                "created_at": t.created_at.isoformat(),
            }
            for t in txs[:25]
        ],
    }


# ── STEM 3D STUDIO ENDPOINTS ─────────────────────────────────────────────────

class SaveStemExperimentPayload(BaseModel):
    stem_model_id: int
    parameters_snapshot: dict
    computed_outputs: dict
    duration_seconds: int = Field(default=60, ge=1, le=7200)
    notes: str = ""


class SubmitStemAssessmentPayload(BaseModel):
    stem_model_id: int
    quiz_score: int = Field(..., ge=0, le=20)
    quiz_total: int = Field(..., ge=1, le=20)
    task_completed: bool = True
    interaction_seconds: int = Field(default=60, ge=1, le=7200)


class UpdateStemModelAdminPayload(BaseModel):
    title_vi: str
    title_en: str
    summary_vi: str = ""
    summary_en: str = ""
    glb_url: str
    youtube_url: Optional[str] = None
    pdf_guide_url: Optional[str] = None
    practical_task_vi: str = ""
    practical_task_en: str = ""


@router.get("/api/stem/models")
def list_stem_models(db: Session = Depends(get_db)):
    models = db.query(StemModel).filter(StemModel.is_active.is_(True)).order_by(StemModel.order_index.asc()).all()
    return {
        "models": [
            {
                "id": m.id,
                "slug": m.slug,
                "order_index": m.order_index,
                "title_vi": m.title_vi,
                "title_en": m.title_en,
                "category": m.category,
                "summary_vi": m.summary_vi,
                "summary_en": m.summary_en,
                "scientific_note_vi": m.scientific_note_vi,
                "scientific_note_en": m.scientific_note_en,
                "glb_url": m.glb_url,
                "thumbnail_url": m.thumbnail_url,
                "youtube_url": m.youtube_url,
                "pdf_guide_url": m.pdf_guide_url,
                "parts": json.loads(m.parts_json or "[]"),
                "parameters": json.loads(m.parameters_json or "[]"),
                "practical_task_vi": m.practical_task_vi,
                "practical_task_en": m.practical_task_en,
                "quiz": json.loads(m.quiz_json or "[]"),
            }
            for m in models
        ]
    }


@router.post("/api/stem/experiments", status_code=201)
def save_stem_experiment(
    payload: SaveStemExperimentPayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    exp = StemExperiment(
        user_id=current_user.id,
        stem_model_id=payload.stem_model_id,
        parameters_snapshot_json=json.dumps(payload.parameters_snapshot, ensure_ascii=False),
        computed_outputs_json=json.dumps(payload.computed_outputs, ensure_ascii=False),
        duration_seconds=payload.duration_seconds,
        notes=payload.notes,
    )
    db.add(exp)
    db.commit()
    return {"id": exp.id, "ok": True}


@router.post("/api/stem/results", status_code=201)
def submit_stem_result(
    payload: SubmitStemAssessmentPayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    model = db.query(StemModel).filter(StemModel.id == payload.stem_model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="Không tìm thấy mô hình 3D.")

    pts = 25 if (payload.quiz_score >= payload.quiz_total and payload.task_completed) else 15
    res = StemResult(
        user_id=current_user.id,
        stem_model_id=model.id,
        quiz_score=payload.quiz_score,
        quiz_total=payload.quiz_total,
        task_completed=payload.task_completed,
        interaction_seconds=payload.interaction_seconds,
        points_awarded=pts,
    )
    db.add(res)
    db.flush()

    awarded = award_green_points(
        db,
        user_id=current_user.id,
        points=pts,
        reason=f"Hoàn thành thực hành Mô phỏng STEM 3D: {model.title_vi}",
        source_type="stem_3d",
        source_id=model.id,
        idempotency_key=f"stem3d_u{current_user.id}_m{model.id}",
    )
    db.commit()
    return {"id": res.id, "points_awarded": pts if awarded else 0, "ok": True}


@router.put("/api/stem/models/{model_id}")
def update_stem_model_admin(
    model_id: int,
    payload: UpdateStemModelAdminPayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    m = db.query(StemModel).filter(StemModel.id == model_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Không tìm thấy mô hình STEM.")
    m.title_vi = payload.title_vi
    m.title_en = payload.title_en
    m.summary_vi = payload.summary_vi
    m.summary_en = payload.summary_en
    m.glb_url = payload.glb_url
    m.youtube_url = payload.youtube_url
    m.pdf_guide_url = payload.pdf_guide_url
    m.practical_task_vi = payload.practical_task_vi
    m.practical_task_en = payload.practical_task_en
    log_audit(db, teacher.id, "update_stem_model", "stem_models", str(m.id))
    db.commit()
    return {"ok": True}
