import csv
import io
import json
import time
from datetime import datetime, timedelta, timezone
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    get_current_user,
    get_current_user_optional,
    require_teacher,
    round_public_coordinates,
)
from app.models.entities import (
    Activity,
    ActivityEvidence,
    ActivityReview,
    ChallengeDay,
    ChallengeSubmission,
    MapMarker,
    StudentProfile,
    User,
    WaterAnalysisResult,
    WaterSample,
    WaterTransaction,
)
from app.services.gamification import (
    award_green_points,
    create_notification,
    log_audit,
    record_verified_water_transaction,
)

router = APIRouter(tags=["Dashboard, Green Actions & Green Map 360"])

# Simple TTL cache for external open APIs (Nominatim & Open-Meteo) to respect fair-use rate limits
_api_cache: dict[str, tuple[float, object]] = {}
_last_nominatim_call: float = 0.0

VIETNAM_LOCATIONS_FALLBACK = [
    {"display_name": "Trường THCS Phan Văn Trị, Gò Vấp, TP. Hồ Chí Minh", "lat": 10.832, "lon": 106.678},
    {"display_name": "Sông Sài Gòn, TP. Hồ Chí Minh", "lat": 10.824, "lon": 106.707},
    {"display_name": "Hồ Tây, Tây Hồ, Hà Nội", "lat": 21.046, "lon": 105.825},
    {"display_name": "Sông Hàn, Sơn Trà, Đà Nẵng", "lat": 16.074, "lon": 108.229},
    {"display_name": "Sông Hậu, Ninh Kiều, Cần Thơ", "lat": 10.034, "lon": 105.788},
    {"display_name": "Sông Hương, TP. Huế", "lat": 16.467, "lon": 107.590},
]

ACTION_CATEGORIES = {
    "home_water_saving": {"vi": "1. Tiết kiệm nước tại gia đình", "en": "1. Household Water Saving", "base_pts": 60},
    "school_water_saving": {"vi": "2. Tiết kiệm nước tại trường học", "en": "2. School Water Saving", "base_pts": 70},
    "leak_detection": {"vi": "3. Phát hiện & báo cáo vòi rò rỉ", "en": "3. Leak Detection & Reporting", "base_pts": 80},
    "rainwater_harvesting": {"vi": "4. Thu gom nước mưa", "en": "4. Rainwater Harvesting", "base_pts": 100},
    "water_reuse": {"vi": "5. Tái sử dụng nước phù hợp", "en": "5. Safe Greywater Reuse", "base_pts": 65},
    "safe_trash_collection": {"vi": "6. Thu gom rác tại khu vực an toàn", "en": "6. Safe Shoreline/Park Cleanup", "base_pts": 75},
    "tree_planting": {"vi": "7. Trồng cây bảo vệ môi trường", "en": "7. Tree Planting for Watersheds", "base_pts": 80},
    "water_quality_survey": {"vi": "8. Khảo sát chất lượng nguồn nước", "en": "8. Water Quality Field Survey", "base_pts": 90},
    "stem_product_creation": {"vi": "9. Chế tạo sản phẩm STEM", "en": "9. STEM Prototype Creation", "base_pts": 110},
    "water_awareness": {"vi": "10. Tuyên truyền bảo vệ nguồn nước", "en": "10. Water Protection Advocacy", "base_pts": 60},
}


class CreateActivityPayload(BaseModel):
    category: str = Field(..., min_length=3)
    title: str = Field(..., min_length=4, max_length=220)
    objective: str = ""
    performed_at: str = ""
    location_name: str = ""
    team_name: str = ""
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    before_image_url: Optional[str] = None
    after_image_url: Optional[str] = None
    video_url: Optional[str] = None
    quantitative_result: str = ""
    trash_collected_kg: float = Field(default=0.0, ge=0.0, le=5000.0)
    water_saved_liters: float = Field(default=0.0, ge=0.0, le=100000.0)
    water_saving_type: str = "measured"  # measured | estimated | rainwater | reused
    measurement_method: str = ""
    formula_inputs: dict = Field(default_factory=dict)
    self_evaluation: str = ""
    adult_supervised: bool = True
    create_map_marker: bool = True


class ReviewActivityPayload(BaseModel):
    decision: str  # approved | needs_revision | rejected
    comment: str = ""
    adjusted_water_liters: Optional[float] = None
    adjusted_trash_kg: Optional[float] = None
    adjustment_reason: Optional[str] = None
    bonus_points: int = Field(default=0, ge=0, le=200)


class CreateMapMarkerPayload(BaseModel):
    title: str = Field(..., min_length=3, max_length=220)
    marker_type: str = "water_survey"
    water_source_type: str = "river"
    province: str = "TP. Hồ Chí Minh"
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    survey_date: str = ""
    before_image_url: Optional[str] = None
    after_image_url: Optional[str] = None
    measured_ph: Optional[float] = Field(default=None, ge=0.0, le=14.0)
    analysis_summary: str = ""
    environment_description: str = ""
    improvement_action: str = ""
    proposed_solution: str = ""
    adult_supervised: bool = True


@router.get("/api/dashboard/overview")
def get_dashboard_overview(
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    # Zone B: Strictly verified database totals ONLY
    total_water_saved = (
        db.query(func.coalesce(func.sum(WaterTransaction.liters), 0.0))
        .filter(WaterTransaction.is_verified.is_(True))
        .scalar()
        or 0.0
    )
    total_trash_kg = (
        db.query(func.coalesce(func.sum(Activity.trash_collected_kg), 0.0))
        .filter(Activity.status == "approved")
        .scalar()
        or 0.0
    )
    total_students = db.query(func.count(User.id)).filter(User.role == "student", User.is_active.is_(True)).scalar() or 0
    total_approved_activities = db.query(func.count(Activity.id)).filter(Activity.status == "approved").scalar() or 0

    # Growth time series from verified transactions & activities
    approved_acts = db.query(Activity).filter(Activity.status == "approved").order_by(Activity.performed_at.asc()).all()
    daily_buckets: dict[str, dict[str, float]] = {}
    for act in approved_acts:
        dkey = (act.performed_at or act.created_at.strftime("%Y-%m-%d"))[:10]
        if dkey not in daily_buckets:
            daily_buckets[dkey] = {"water": 0.0, "trash": 0.0, "activities": 0}
        daily_buckets[dkey]["water"] += float(act.water_saved_liters or 0)
        daily_buckets[dkey]["trash"] += float(act.trash_collected_kg or 0)
        daily_buckets[dkey]["activities"] += 1

    sorted_dates = sorted(daily_buckets.keys())
    cum_water = 0.0
    growth_series = []
    for dt in sorted_dates:
        cum_water += daily_buckets[dt]["water"]
        growth_series.append(
            {
                "date": dt,
                "daily_water_liters": round(daily_buckets[dt]["water"], 1),
                "cumulative_water_liters": round(cum_water, 1),
                "trash_kg": round(daily_buckets[dt]["trash"], 1),
                "activities": int(daily_buckets[dt]["activities"]),
            }
        )

    # Pending queues for Teacher Zone F
    pending_activities_count = db.query(func.count(Activity.id)).filter(Activity.status == "pending").scalar() or 0
    pending_scans_count = (
        db.query(func.count(WaterAnalysisResult.id))
        .filter(WaterAnalysisResult.review_status == "pending")
        .scalar()
        or 0
    )
    pending_markers_count = db.query(func.count(MapMarker.id)).filter(MapMarker.review_status == "pending").scalar() or 0

    # Next 21-day task for current student
    next_challenge_day = None
    completed_days = 0
    if current_user:
        done_nums = {
            r[0]
            for r in db.query(ChallengeSubmission.day_number)
            .filter(ChallengeSubmission.user_id == current_user.id)
            .all()
        }
        completed_days = len(done_nums)
        target_num = min(21, max([d for d in range(1, 22) if d not in done_nums] or [21]))
        cday = db.query(ChallengeDay).filter(ChallengeDay.day_number == target_num).first()
    else:
        cday = db.query(ChallengeDay).filter(ChallengeDay.day_number == 1).first()

    if cday:
        next_challenge_day = {
            "day_number": cday.day_number,
            "title_vi": cday.title_vi,
            "title_en": cday.title_en,
            "task_vi": cday.task_vi,
            "task_en": cday.task_en,
            "reward_points": cday.reward_points,
            "completed_days": completed_days,
        }

    return {
        "community_metrics": {
            "total_water_saved_liters": round(float(total_water_saved), 1),
            "total_trash_collected_kg": round(float(total_trash_kg), 1),
            "total_students": int(total_students),
            "total_completed_activities": int(total_approved_activities),
        },
        "growth_series": growth_series,
        "teacher_queue": {
            "pending_activities": int(pending_activities_count),
            "pending_water_scans": int(pending_scans_count),
            "pending_map_markers": int(pending_markers_count),
        },
        "challenge_preview": next_challenge_day,
    }


def _serialize_activity(db: Session, act: Activity) -> dict:
    author = db.query(User).filter(User.id == act.user_id).first()
    sp = db.query(StudentProfile).filter(StudentProfile.user_id == act.user_id).first()
    latest_review = (
        db.query(ActivityReview)
        .filter(ActivityReview.activity_id == act.id)
        .order_by(ActivityReview.created_at.desc())
        .first()
    )
    return {
        "id": act.id,
        "user_id": act.user_id,
        "author_name": author.full_name if author else "Học sinh",
        "class_name": sp.class_name if sp else "",
        "school_name": sp.school_name if sp else "",
        "category": act.category,
        "category_label_vi": ACTION_CATEGORIES.get(act.category, {}).get("vi", act.category),
        "category_label_en": ACTION_CATEGORIES.get(act.category, {}).get("en", act.category),
        "title": act.title,
        "objective": act.objective,
        "performed_at": act.performed_at or act.created_at.strftime("%Y-%m-%d"),
        "location_name": act.location_name,
        "team_name": act.team_name or (author.full_name if author else ""),
        "latitude": act.latitude,
        "longitude": act.longitude,
        "before_image_url": act.before_image_url,
        "after_image_url": act.after_image_url,
        "video_url": act.video_url,
        "quantitative_result": act.quantitative_result,
        "trash_collected_kg": act.trash_collected_kg,
        "water_saved_liters": act.water_saved_liters,
        "water_saving_type": act.water_saving_type,
        "measurement_method": act.measurement_method,
        "self_evaluation": act.self_evaluation,
        "adult_supervised": act.adult_supervised,
        "status": act.status,
        "awarded_points": act.awarded_points,
        "likes_count": act.likes_count,
        "comments_count": act.comments_count,
        "review_comment": latest_review.comment if latest_review else "",
        "created_at": act.created_at.isoformat(),
    }


@router.get("/api/activities")
def list_activities(
    category: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    mine_only: bool = False,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    q = db.query(Activity)
    if mine_only and current_user:
        q = q.filter(Activity.user_id == current_user.id)
    elif status_filter:
        if status_filter != "all":
            q = q.filter(Activity.status == status_filter)
    else:
        # Public feed defaults to approved activities plus the logged-in user's own pending submissions
        if current_user and current_user.role in ("teacher", "admin"):
            pass
        elif current_user:
            q = q.filter((Activity.status == "approved") | (Activity.user_id == current_user.id))
        else:
            q = q.filter(Activity.status == "approved")

    if category and category != "all":
        filter_map = {
            "saving": ["home_water_saving", "school_water_saving", "leak_detection"],
            "reuse": ["rainwater_harvesting", "water_reuse"],
            "clean": ["safe_trash_collection", "tree_planting"],
            "stem": ["stem_product_creation"],
            "survey": ["water_quality_survey", "water_awareness"],
        }
        if category in filter_map:
            q = q.filter(Activity.category.in_(filter_map[category]))
        else:
            q = q.filter(Activity.category == category)

    items = q.order_by(Activity.created_at.desc()).limit(60).all()
    return {
        "categories": ACTION_CATEGORIES,
        "activities": [_serialize_activity(db, a) for a in items],
    }


@router.post("/api/activities", status_code=201)
def create_activity(
    payload: CreateActivityPayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.category in ("safe_trash_collection", "water_quality_survey") and not payload.adult_supervised:
        raise HTTPException(
            status_code=400,
            detail="Hoạt động gần sông hồ hoặc thu gom rác bắt buộc xác nhận thực hiện tại khu vực an toàn có người lớn giám sát.",
        )

    sp = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    pub_lat, pub_lng = round_public_coordinates(payload.latitude, payload.longitude)

    act = Activity(
        user_id=current_user.id,
        school_id=sp.school_id if sp else None,
        classroom_id=sp.classroom_id if sp else None,
        category=payload.category if payload.category in ACTION_CATEGORIES else "home_water_saving",
        title=payload.title.strip(),
        objective=payload.objective.strip(),
        performed_at=payload.performed_at or datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        location_name=payload.location_name.strip(),
        team_name=payload.team_name.strip() or current_user.full_name,
        latitude=pub_lat,
        longitude=pub_lng,
        before_image_url=payload.before_image_url,
        after_image_url=payload.after_image_url,
        video_url=payload.video_url,
        quantitative_result=payload.quantitative_result.strip(),
        trash_collected_kg=round(payload.trash_collected_kg, 2),
        water_saved_liters=round(payload.water_saved_liters, 2),
        water_saving_type=payload.water_saving_type,
        measurement_method=payload.measurement_method.strip(),
        formula_inputs_json=json.dumps(payload.formula_inputs, ensure_ascii=False),
        self_evaluation=payload.self_evaluation.strip(),
        adult_supervised=payload.adult_supervised,
        status="pending",
        awarded_points=0,
        points_locked=False,
    )
    db.add(act)
    db.flush()

    for mtype, murl in (
        ("before_image", payload.before_image_url),
        ("after_image", payload.after_image_url),
        ("video", payload.video_url),
    ):
        if murl:
            db.add(ActivityEvidence(activity_id=act.id, media_type=mtype, file_url=murl, exif_stripped=True))

    if payload.create_map_marker and pub_lat is not None and pub_lng is not None:
        db.add(
            MapMarker(
                user_id=current_user.id,
                school_id=sp.school_id if sp else None,
                title=act.title,
                marker_type="unverified",
                water_source_type="tap" if "saving" in act.category else "river",
                province=sp.province if sp else "TP. Hồ Chí Minh",
                school_name=sp.school_name if sp else "",
                latitude=pub_lat,
                longitude=pub_lng,
                survey_date=act.performed_at,
                before_image_url=act.before_image_url,
                after_image_url=act.after_image_url,
                analysis_summary=act.quantitative_result,
                environment_description=act.objective,
                improvement_action=act.measurement_method,
                review_status="pending",
                linked_activity_id=act.id,
            )
        )

    db.commit()
    db.refresh(act)
    return {"activity": _serialize_activity(db, act)}


@router.post("/api/activities/{activity_id}/review")
def review_activity(
    activity_id: int,
    payload: ReviewActivityPayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    act = db.query(Activity).filter(Activity.id == activity_id).first()
    if not act:
        raise HTTPException(status_code=404, detail="Không tìm thấy hoạt động.")
    if payload.decision not in ("approved", "needs_revision", "rejected"):
        raise HTTPException(status_code=400, detail="Quyết định kiểm duyệt không hợp lệ.")

    if (payload.adjusted_water_liters is not None or payload.adjusted_trash_kg is not None) and not (
        payload.adjustment_reason and payload.adjustment_reason.strip()
    ):
        raise HTTPException(status_code=400, detail="Vui lòng nhập lý do khi điều chỉnh số liệu định lượng.")

    if payload.adjusted_water_liters is not None:
        act.water_saved_liters = round(max(0.0, payload.adjusted_water_liters), 2)
    if payload.adjusted_trash_kg is not None:
        act.trash_collected_kg = round(max(0.0, payload.adjusted_trash_kg), 2)

    act.status = payload.decision
    pts_granted = 0

    if payload.decision == "approved":
        base_pts = ACTION_CATEGORIES.get(act.category, {}).get("base_pts", 70)
        total_pts = int(base_pts + payload.bonus_points)
        if not act.points_locked:
            newly_awarded = award_green_points(
                db,
                user_id=act.user_id,
                points=total_pts,
                reason=f"Hoạt động được duyệt: {act.title}",
                source_type="activity",
                source_id=act.id,
                idempotency_key=f"activity_pts_{act.id}",
                increment_activity_count=True,
            )
            if newly_awarded:
                act.awarded_points = total_pts
                pts_granted = total_pts
            act.points_locked = True

        if act.water_saved_liters > 0:
            record_verified_water_transaction(
                db,
                idempotency_key=f"activity_water_{act.id}",
                user_id=act.user_id,
                source_type="activity",
                source_id=act.id,
                volume_category=act.water_saving_type,
                liters=act.water_saved_liters,
                verified_by=teacher.id,
                classroom_id=act.classroom_id,
                school_id=act.school_id,
                formula_expression=act.measurement_method,
                method_note=act.title,
            )

        linked_marker = db.query(MapMarker).filter(MapMarker.linked_activity_id == act.id).first()
        if linked_marker:
            linked_marker.review_status = "approved"
            if act.category == "safe_trash_collection":
                linked_marker.marker_type = "trash_collection"
            elif act.category == "stem_product_creation":
                linked_marker.marker_type = "stem_project"
            elif act.category == "water_quality_survey":
                linked_marker.marker_type = "water_survey"
            else:
                linked_marker.marker_type = "verified_action"

        create_notification(
            db,
            user_id=act.user_id,
            title_vi="Minh chứng Hành động xanh đã được duyệt!",
            title_en="Your Green Action Evidence Was Approved!",
            message_vi=f"Hoạt động '{act.title}' đã được xác nhận (+{act.awarded_points} điểm xanh, {act.water_saved_liters} L nước).",
            message_en=f"Activity '{act.title}' was verified (+{act.awarded_points} green points, {act.water_saved_liters} L water).",
            link_path="/green-actions",
        )
    else:
        create_notification(
            db,
            user_id=act.user_id,
            title_vi="Giáo viên phản hồi minh chứng hoạt động",
            title_en="Teacher Feedback on Your Activity",
            message_vi=f"Hoạt động '{act.title}': {payload.comment or 'Vui lòng bổ sung thêm hình ảnh/cách đo.'}",
            message_en=f"Activity '{act.title}': {payload.comment or 'Please supplement evidence/measurement details.'}",
            link_path="/green-actions",
        )

    db.add(
        ActivityReview(
            activity_id=act.id,
            reviewer_id=teacher.id,
            decision=payload.decision,
            comment=payload.comment,
            adjusted_water_liters=payload.adjusted_water_liters,
            adjusted_trash_kg=payload.adjusted_trash_kg,
            adjustment_reason=payload.adjustment_reason,
            points_granted=pts_granted,
        )
    )
    log_audit(
        db,
        actor_user_id=teacher.id,
        action=f"review_activity_{payload.decision}",
        target_entity="activities",
        target_id=str(act.id),
        details={
            "points_granted": pts_granted,
            "water_liters": act.water_saved_liters,
            "adjustment_reason": payload.adjustment_reason,
        },
    )
    db.commit()
    db.refresh(act)
    return {"activity": _serialize_activity(db, act)}


# ── GREEN MAP 360 ENDPOINTS ──────────────────────────────────────────────────

def _serialize_marker(m: MapMarker) -> dict:
    return {
        "id": m.id,
        "user_id": m.user_id,
        "title": m.title,
        "marker_type": m.marker_type if m.review_status == "approved" else "unverified",
        "intended_marker_type": m.marker_type,
        "water_source_type": m.water_source_type,
        "province": m.province,
        "school_name": m.school_name,
        "latitude": m.latitude,
        "longitude": m.longitude,
        "survey_date": m.survey_date or m.created_at.strftime("%Y-%m-%d"),
        "before_image_url": m.before_image_url,
        "after_image_url": m.after_image_url,
        "measured_ph": m.measured_ph,
        "analysis_summary": m.analysis_summary,
        "environment_description": m.environment_description,
        "improvement_action": m.improvement_action,
        "proposed_solution": m.proposed_solution,
        "review_status": m.review_status,
        "scientific_disclaimer": "Chỉ số pH màu chỉ phục vụ sàng lọc học tập, không dùng để kết luận nguồn nước an toàn để uống.",
    }


@router.get("/api/map/markers")
def list_map_markers(
    province: Optional[str] = None,
    school_name: Optional[str] = None,
    water_source_type: Optional[str] = None,
    review_status: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(MapMarker)
    if province and province != "all":
        q = q.filter(MapMarker.province == province)
    if school_name and school_name != "all":
        q = q.filter(MapMarker.school_name == school_name)
    if water_source_type and water_source_type != "all":
        q = q.filter(MapMarker.water_source_type == water_source_type)
    if review_status and review_status != "all":
        q = q.filter(MapMarker.review_status == review_status)
    if date_from:
        q = q.filter(MapMarker.survey_date >= date_from)
    if date_to:
        q = q.filter(MapMarker.survey_date <= date_to)

    items = q.order_by(MapMarker.created_at.desc()).all()
    serialized = [_serialize_marker(m) for m in items]

    by_province: dict[str, int] = {}
    by_type: dict[str, int] = {}
    for m in serialized:
        by_province[m["province"]] = by_province.get(m["province"], 0) + 1
        by_type[m["marker_type"]] = by_type.get(m["marker_type"], 0) + 1

    return {
        "markers": serialized,
        "regional_stats": {"by_province": by_province, "by_type": by_type, "total": len(serialized)},
    }


@router.post("/api/map/markers", status_code=201)
def create_map_marker(
    payload: CreateMapMarkerPayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sp = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    pub_lat, pub_lng = round_public_coordinates(payload.latitude, payload.longitude)
    is_teacher = current_user.role in ("teacher", "admin")

    m = MapMarker(
        user_id=current_user.id,
        school_id=sp.school_id if sp else None,
        title=payload.title.strip(),
        marker_type=payload.marker_type,
        water_source_type=payload.water_source_type,
        province=payload.province.strip() or (sp.province if sp else "TP. Hồ Chí Minh"),
        school_name=sp.school_name if sp else "Trường THCS Phan Văn Trị",
        latitude=pub_lat or payload.latitude,
        longitude=pub_lng or payload.longitude,
        survey_date=payload.survey_date or datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        before_image_url=payload.before_image_url,
        after_image_url=payload.after_image_url,
        measured_ph=payload.measured_ph,
        analysis_summary=payload.analysis_summary.strip(),
        environment_description=payload.environment_description.strip(),
        improvement_action=payload.improvement_action.strip(),
        proposed_solution=payload.proposed_solution.strip(),
        review_status="approved" if is_teacher else "pending",
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    return {"marker": _serialize_marker(m)}


@router.post("/api/map/markers/{marker_id}/approve")
def approve_map_marker(
    marker_id: int,
    decision: str = Query(default="approved"),
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    m = db.query(MapMarker).filter(MapMarker.id == marker_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Không tìm thấy điểm khảo sát.")
    m.review_status = "approved" if decision == "approved" else "rejected"
    if m.review_status == "approved":
        award_green_points(
            db,
            user_id=m.user_id,
            points=35,
            reason=f"Điểm khảo sát Bản đồ xanh được xác nhận: {m.title}",
            source_type="map_marker",
            source_id=m.id,
            idempotency_key=f"marker_pts_{m.id}",
        )
    log_audit(db, teacher.id, f"marker_{m.review_status}", "map_markers", str(m.id))
    db.commit()
    return {"marker": _serialize_marker(m)}


@router.get("/api/map/export/geojson")
def export_map_geojson(db: Session = Depends(get_db)):
    items = db.query(MapMarker).all()
    features = []
    for m in items:
        s = _serialize_marker(m)
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [m.longitude, m.latitude]},
                "properties": s,
            }
        )
    geojson = {
        "type": "FeatureCollection",
        "name": "water_action_360_green_map",
        "attribution": "© OpenStreetMap contributors | WATER ACTION 360",
        "features": features,
    }
    return Response(
        content=json.dumps(geojson, ensure_ascii=False, indent=2),
        media_type="application/geo+json",
        headers={"Content-Disposition": 'attachment; filename="water_action_360_map.geojson"'},
    )


@router.get("/api/map/export/csv")
def export_map_csv(db: Session = Depends(get_db)):
    items = db.query(MapMarker).all()
    buf = io.StringIO()
    buf.write("\ufeff")  # UTF-8 BOM for Vietnamese Excel support
    writer = csv.writer(buf)
    writer.writerow(
        ["ID", "Tên địa điểm", "Phân loại", "Loại nguồn nước", "Tỉnh/TP", "Trường", "Vĩ độ", "Kinh độ", "Ngày khảo sát", "pH đo", "Trạng thái duyệt"]
    )
    for m in items:
        writer.writerow(
            [m.id, m.title, m.marker_type, m.water_source_type, m.province, m.school_name, m.latitude, m.longitude, m.survey_date, m.measured_ph or "", m.review_status]
        )
    return Response(
        content=buf.getvalue().encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="water_action_360_markers.csv"'},
    )


@router.get("/api/map/geocode")
def search_geocode(q: str = Query(..., min_length=2, max_length=120)):
    global _last_nominatim_call
    cache_key = f"geo:{q.strip().lower()}"
    now = time.time()
    if cache_key in _api_cache and now - _api_cache[cache_key][0] < 86400:
        return {"results": _api_cache[cache_key][1], "cached": True}

    # Respect Nominatim 1 req/s policy
    if now - _last_nominatim_call >= 1.1:
        _last_nominatim_call = now
        try:
            with httpx.Client(timeout=4.0, headers={"User-Agent": settings.NOMINATIM_USER_AGENT}) as client:
                r = client.get(
                    f"{settings.NOMINATIM_BASE_URL}/search",
                    params={"q": q, "format": "json", "limit": 5, "countrycodes": "vn"},
                )
                if r.status_code == 200:
                    data = [
                        {"display_name": item["display_name"], "lat": float(item["lat"]), "lon": float(item["lon"])}
                        for item in r.json()
                    ]
                    if data:
                        _api_cache[cache_key] = (now, data)
                        return {"results": data, "cached": False}
        except Exception:
            pass

    ql = q.lower()
    fallback = [loc for loc in VIETNAM_LOCATIONS_FALLBACK if ql in loc["display_name"].lower()] or VIETNAM_LOCATIONS_FALLBACK[:3]
    return {"results": fallback, "fallback": True}


@router.get("/api/map/weather")
def get_local_rainfall_weather(lat: float = 10.832, lng: float = 106.678):
    cache_key = f"wx:{round(lat,2)}:{round(lng,2)}"
    now = time.time()
    if cache_key in _api_cache and now - _api_cache[cache_key][0] < 1800:
        return _api_cache[cache_key][1]

    try:
        with httpx.Client(timeout=4.0) as client:
            r = client.get(
                f"{settings.OPEN_METEO_BASE_URL}/forecast",
                params={
                    "latitude": round(lat, 3),
                    "longitude": round(lng, 3),
                    "current": "temperature_2m,precipitation,rain",
                    "daily": "precipitation_sum",
                    "timezone": "Asia/Bangkok",
                    "forecast_days": 3,
                },
            )
            if r.status_code == 200:
                payload = {"source": "Open-Meteo", "data": r.json()}
                _api_cache[cache_key] = (now, payload)
                return payload
    except Exception:
        pass

    return {
        "source": "Local Seasonal Baseline (Fallback)",
        "data": {"current": {"temperature_2m": 28.5, "precipitation": 0.0, "rain": 0.0}},
    }
