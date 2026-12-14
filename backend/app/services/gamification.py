import json
import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.entities import (
    AuditLog,
    Badge,
    Certificate,
    ChallengeSubmission,
    GreenPointLedger,
    Notification,
    StemResult,
    StudentProfile,
    UserBadge,
    WaterAnalysisResult,
    WaterTransaction,
)

GREEN_LEVELS = [
    {"min": 0, "vi": "Mầm xanh", "en": "Green Sprout"},
    {"min": 100, "vi": "Người bạn của nước", "en": "Friend of Water"},
    {"min": 250, "vi": "Nhà khám phá xanh", "en": "Green Explorer"},
    {"min": 500, "vi": "Chiến binh xanh", "en": "Eco Warrior"},
    {"min": 900, "vi": "Đại sứ nguồn nước", "en": "Water Ambassador"},
    {"min": 1500, "vi": "Thủ lĩnh hành động xanh", "en": "Green Action Leader"},
]


def compute_level_info(points: int) -> dict:
    current = GREEN_LEVELS[0]
    next_lvl = None
    for idx, lvl in enumerate(GREEN_LEVELS):
        if points >= lvl["min"]:
            current = lvl
            next_lvl = GREEN_LEVELS[idx + 1] if idx + 1 < len(GREEN_LEVELS) else None
    if next_lvl is None:
        progress_pct = 100.0
        next_min = current["min"]
    else:
        span = max(1, next_lvl["min"] - current["min"])
        progress_pct = round(min(100.0, ((points - current["min"]) / span) * 100.0), 1)
        next_min = next_lvl["min"]
    return {
        "level_vi": current["vi"],
        "level_en": current["en"],
        "next_level_vi": next_lvl["vi"] if next_lvl else current["vi"],
        "next_level_en": next_lvl["en"] if next_lvl else current["en"],
        "current_min": current["min"],
        "next_min": next_min,
        "progress_pct": progress_pct,
    }


def log_audit(
    db: Session,
    actor_user_id: Optional[int],
    action: str,
    target_entity: str,
    target_id: str = "",
    details: Optional[dict] = None,
    ip_address: str = "",
) -> None:
    entry = AuditLog(
        actor_user_id=actor_user_id,
        action=action,
        target_entity=target_entity,
        target_id=str(target_id),
        details_json=json.dumps(details or {}, ensure_ascii=False),
        ip_address=ip_address,
    )
    db.add(entry)


def create_notification(
    db: Session,
    user_id: int,
    title_vi: str,
    title_en: str,
    message_vi: str,
    message_en: str,
    link_path: str = "/",
) -> None:
    db.add(
        Notification(
            user_id=user_id,
            title_vi=title_vi,
            title_en=title_en,
            message_vi=message_vi,
            message_en=message_en,
            link_path=link_path,
        )
    )


def award_green_points(
    db: Session,
    user_id: int,
    points: int,
    reason: str,
    source_type: str,
    source_id: int,
    idempotency_key: str,
    increment_activity_count: bool = False,
) -> bool:
    """
    Idempotently awards green points. Returns True if newly awarded, False if already processed.
    """
    if points <= 0:
        return False
    existing = db.query(GreenPointLedger).filter(GreenPointLedger.idempotency_key == idempotency_key).first()
    if existing:
        return False

    db.add(
        GreenPointLedger(
            idempotency_key=idempotency_key,
            user_id=user_id,
            points=points,
            reason=reason,
            source_type=source_type,
            source_id=source_id,
        )
    )

    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    if profile:
        profile.total_green_points = int(profile.total_green_points or 0) + int(points)
        lvl = compute_level_info(profile.total_green_points)
        profile.current_level = lvl["level_vi"]
        if increment_activity_count:
            profile.completed_activities_count = int(profile.completed_activities_count or 0) + 1

        today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if profile.last_activity_date != today_str:
            profile.streak_days = int(profile.streak_days or 0) + 1
            profile.last_activity_date = today_str

    db.flush()
    evaluate_and_award_badges(db, user_id)
    return True


def record_verified_water_transaction(
    db: Session,
    idempotency_key: str,
    user_id: int,
    source_type: str,
    source_id: int,
    volume_category: str,
    liters: float,
    verified_by: Optional[int] = None,
    classroom_id: Optional[int] = None,
    school_id: Optional[int] = None,
    formula_expression: str = "",
    inputs_dict: Optional[dict] = None,
    method_note: str = "",
) -> bool:
    """
    Strictly records verified water volume (Liters) separately from Green Points.
    Prevents double-counting when a teacher reviews an item multiple times.
    """
    if liters <= 0:
        return False
    valid_categories = ("measured", "estimated", "rainwater", "reused")
    cat = volume_category if volume_category in valid_categories else "estimated"

    existing = db.query(WaterTransaction).filter(WaterTransaction.idempotency_key == idempotency_key).first()
    if existing:
        existing.liters = float(liters)
        existing.volume_category = cat
        existing.is_verified = True
        existing.verified_by = verified_by
        return False

    db.add(
        WaterTransaction(
            idempotency_key=idempotency_key,
            user_id=user_id,
            classroom_id=classroom_id,
            school_id=school_id,
            source_type=source_type,
            source_id=source_id,
            volume_category=cat,
            liters=round(float(liters), 2),
            formula_expression=formula_expression,
            inputs_json=json.dumps(inputs_dict or {}, ensure_ascii=False),
            method_note=method_note,
            is_verified=True,
            verified_by=verified_by,
        )
    )
    db.flush()
    evaluate_and_award_badges(db, user_id)
    return True


def evaluate_and_award_badges(db: Session, user_id: int) -> list[Badge]:
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    points = profile.total_green_points if profile else 0
    activities_done = profile.completed_activities_count if profile else 0

    total_water = (
        db.query(func.coalesce(func.sum(WaterTransaction.liters), 0.0))
        .filter(WaterTransaction.user_id == user_id, WaterTransaction.is_verified.is_(True))
        .scalar()
        or 0.0
    )
    challenge_days_done = (
        db.query(func.count(ChallengeSubmission.id))
        .filter(ChallengeSubmission.user_id == user_id)
        .scalar()
        or 0
    )
    stem_done = (
        db.query(func.count(func.distinct(StemResult.stem_model_id)))
        .filter(StemResult.user_id == user_id)
        .scalar()
        or 0
    )
    scans_done = (
        db.query(func.count(WaterAnalysisResult.id))
        .filter(WaterAnalysisResult.user_id == user_id, WaterAnalysisResult.quality_status == "accepted")
        .scalar()
        or 0
    )

    owned_ids = {
        row[0]
        for row in db.query(UserBadge.badge_id).filter(UserBadge.user_id == user_id).all()
    }
    all_badges = db.query(Badge).all()
    newly_awarded: list[Badge] = []

    for badge in all_badges:
        if badge.id in owned_ids or badge.criteria_type == "manual":
            continue
        qualifies = False
        if badge.criteria_type == "points" and points >= badge.criteria_threshold:
            qualifies = True
        elif badge.criteria_type == "activities" and activities_done >= badge.criteria_threshold:
            qualifies = True
        elif badge.criteria_type == "water_liters" and total_water >= badge.criteria_threshold:
            qualifies = True
        elif badge.criteria_type == "challenge_days" and challenge_days_done >= badge.criteria_threshold:
            qualifies = True
        elif badge.criteria_type == "stem_count" and stem_done >= badge.criteria_threshold:
            qualifies = True
        elif badge.criteria_type == "scan_count" and scans_done >= badge.criteria_threshold:
            qualifies = True

        if qualifies:
            db.add(UserBadge(user_id=user_id, badge_id=badge.id))
            owned_ids.add(badge.id)
            create_notification(
                db,
                user_id=user_id,
                title_vi=f"Chúc mừng đạt huy hiệu: {badge.name_vi}!",
                title_en=f"New Badge Unlocked: {badge.name_en}!",
                message_vi=badge.description_vi,
                message_en=badge.description_en,
                link_path="/",
            )
            newly_awarded.append(badge)

    if newly_awarded:
        db.flush()
    return newly_awarded


def issue_certificate_if_eligible(
    db: Session,
    user_id: int,
    recipient_name: str,
    school_name: str,
    min_days: int = 21,
) -> Optional[Certificate]:
    done_days = (
        db.query(func.count(ChallengeSubmission.id))
        .filter(ChallengeSubmission.user_id == user_id)
        .scalar()
        or 0
    )
    if done_days < min_days:
        return None
    existing = (
        db.query(Certificate)
        .filter(Certificate.user_id == user_id, Certificate.certificate_type == "challenge_21_days")
        .first()
    )
    if existing:
        return existing

    code = f"WA360-CERT-{uuid.uuid4().hex[:10].upper()}"
    cert = Certificate(
        verify_code=code,
        user_id=user_id,
        certificate_type="challenge_21_days",
        title_vi="Chứng nhận Hoàn thành Thử thách 21 Ngày Hành Động Xanh Bảo Vệ Nguồn Nước",
        title_en="Certificate of Completion - 21-Day Water Action Green Challenge",
        recipient_display_name=recipient_name,
        school_display_name=school_name,
    )
    db.add(cert)
    db.flush()
    return cert
