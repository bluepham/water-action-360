import secrets
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import UPLOAD_DIR
from app.core.database import get_db
from app.core.security import (
    check_login_rate_limit,
    clear_failed_login,
    create_access_token,
    get_current_user,
    hash_password,
    record_failed_login,
    sanitize_and_save_image,
    verify_password,
)
from app.models.entities import (
    Badge,
    Certificate,
    ChallengeSubmission,
    Classroom,
    Notification,
    School,
    StudentProfile,
    TeacherProfile,
    User,
    UserBadge,
    WaterTransaction,
)
from app.services.gamification import compute_level_info, create_notification, log_audit

router = APIRouter(tags=["Authentication & Users"])


class StudentRegisterPayload(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    username: str = Field(..., min_length=3, max_length=60)
    password: str = Field(..., min_length=6, max_length=128)
    confirm_password: str = Field(..., min_length=6, max_length=128)
    class_name: str = Field(..., min_length=1, max_length=40)
    grade_level: str = Field(..., min_length=1, max_length=30)
    school_name: str = Field(..., min_length=2, max_length=200)
    province: str = Field(..., min_length=2, max_length=120)
    school_code: Optional[str] = Field(default=None, max_length=50)
    avatar_url: Optional[str] = Field(default=None, max_length=300)


class LoginPayload(BaseModel):
    username: str
    password: str


class PreferencesPayload(BaseModel):
    preferred_lang: Optional[str] = None
    preferred_voice: Optional[str] = None


def build_user_passport_dict(db: Session, user: User) -> dict:
    sp = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
    tp = db.query(TeacherProfile).filter(TeacherProfile.user_id == user.id).first()

    points = sp.total_green_points if sp else 0
    lvl = compute_level_info(points)

    earned_badges = (
        db.query(Badge, UserBadge.created_at)
        .join(UserBadge, UserBadge.badge_id == Badge.id)
        .filter(UserBadge.user_id == user.id)
        .order_by(UserBadge.created_at.desc())
        .all()
    )
    badges_list = [
        {
            "id": b.id,
            "code": b.code,
            "name_vi": b.name_vi,
            "name_en": b.name_en,
            "description_vi": b.description_vi,
            "description_en": b.description_en,
            "icon_shape": b.icon_shape,
            "color_hex": b.color_hex,
            "earned_at": earned_at.isoformat() if earned_at else None,
        }
        for b, earned_at in earned_badges
    ]

    verified_water_l = (
        db.query(func.coalesce(func.sum(WaterTransaction.liters), 0.0))
        .filter(WaterTransaction.user_id == user.id, WaterTransaction.is_verified.is_(True))
        .scalar()
        or 0.0
    )
    challenge_days_completed = (
        db.query(func.count(ChallengeSubmission.id))
        .filter(ChallengeSubmission.user_id == user.id)
        .scalar()
        or 0
    )
    unread_notifications = (
        db.query(func.count(Notification.id))
        .filter(Notification.user_id == user.id, Notification.is_read.is_(False))
        .scalar()
        or 0
    )
    certs = db.query(Certificate).filter(Certificate.user_id == user.id).all()

    return {
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "role": user.role,
        "avatar_url": user.avatar_url,
        "preferred_lang": user.preferred_lang,
        "preferred_voice": user.preferred_voice,
        "must_change_password": user.must_change_password,
        "class_name": sp.class_name if sp else ("Quản trị STEM" if tp else ""),
        "grade_level": sp.grade_level if sp else "",
        "school_name": sp.school_name if sp else "Trường THCS Phan Văn Trị",
        "province": sp.province if sp else (tp.province if tp else "TP. Hồ Chí Minh"),
        "passport": {
            "passport_code": sp.passport_code if sp else f"WA360-GV-{user.id}",
            "total_green_points": points,
            "level_vi": lvl["level_vi"],
            "level_en": lvl["level_en"],
            "next_level_vi": lvl["next_level_vi"],
            "next_level_en": lvl["next_level_en"],
            "next_min_points": lvl["next_min"],
            "progress_pct": lvl["progress_pct"],
            "completed_activities_count": sp.completed_activities_count if sp else 0,
            "streak_days": sp.streak_days if sp else 0,
            "verified_water_saved_liters": round(float(verified_water_l), 1),
            "challenge_days_completed": int(challenge_days_completed),
            "badges": badges_list,
            "certificates": [
                {
                    "verify_code": c.verify_code,
                    "title_vi": c.title_vi,
                    "title_en": c.title_en,
                    "issued_at": c.issued_at.isoformat(),
                }
                for c in certs
            ],
        },
        "unread_notifications": int(unread_notifications),
    }


@router.get("/api/schools")
def list_schools(db: Session = Depends(get_db)):
    schools = db.query(School).order_by(School.name).all()
    out = []
    for s in schools:
        classes = db.query(Classroom).filter(Classroom.school_id == s.id).order_by(Classroom.name).all()
        out.append(
            {
                "id": s.id,
                "code": s.code,
                "name": s.name,
                "province": s.province,
                "latitude": s.latitude,
                "longitude": s.longitude,
                "classrooms": [
                    {"id": c.id, "code": c.code, "name": c.name, "grade_level": c.grade_level}
                    for c in classes
                ],
            }
        )
    return {"schools": out}


@router.post("/api/auth/register", status_code=status.HTTP_201_CREATED)
def register_student(payload: StudentRegisterPayload, request: Request, db: Session = Depends(get_db)):
    clean_username = payload.username.strip().lower()
    if " " in clean_username:
        raise HTTPException(status_code=400, detail="Tên đăng nhập không được chứa khoảng trắng.")
    if payload.password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="Mật khẩu xác nhận không khớp.")

    existing = db.query(User).filter(func.lower(User.username) == clean_username).first()
    if existing:
        raise HTTPException(status_code=409, detail="Tên đăng nhập này đã tồn tại. Vui lòng chọn tên khác.")

    # Resolve or auto-create school & classroom so the student immediately syncs to Teacher's dashboard
    school = None
    if payload.school_code:
        school = db.query(School).filter(School.code == payload.school_code.strip().upper()).first()
    if not school:
        school = (
            db.query(School)
            .filter(func.lower(School.name) == payload.school_name.strip().lower())
            .first()
        )
    if not school:
        generated_code = (payload.school_code or f"SCH-{secrets.token_hex(3)}").strip().upper()
        school = School(
            code=generated_code,
            name=payload.school_name.strip(),
            province=payload.province.strip(),
            latitude=10.832,
            longitude=106.678,
        )
        db.add(school)
        db.flush()

    clean_class = payload.class_name.strip().upper()
    classroom = (
        db.query(Classroom)
        .filter(Classroom.school_id == school.id, func.upper(Classroom.name) == clean_class)
        .first()
    )
    if not classroom:
        classroom = Classroom(
            school_id=school.id,
            code=f"{school.code}-{clean_class}-{secrets.token_hex(2).upper()}",
            name=clean_class,
            grade_level=payload.grade_level.strip(),
        )
        db.add(classroom)
        db.flush()

    user = User(
        username=clean_username,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        role="student",
        avatar_url=payload.avatar_url,
        preferred_lang="vi",
        preferred_voice="Mai Anh",
        is_active=True,
        last_login_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.flush()

    passport_code = f"WA360-{datetime.now().year}-{user.id:04d}-{secrets.token_hex(2).upper()}"
    profile = StudentProfile(
        user_id=user.id,
        school_id=school.id,
        classroom_id=classroom.id,
        class_name=classroom.name,
        grade_level=payload.grade_level.strip(),
        school_name=school.name,
        province=payload.province.strip(),
        school_code=school.code,
        total_green_points=0,
        current_level="Mầm xanh",
        completed_activities_count=0,
        streak_days=0,
        passport_code=passport_code,
    )
    db.add(profile)

    create_notification(
        db,
        user_id=user.id,
        title_vi="Chào mừng đến với WATER ACTION 360!",
        title_en="Welcome to WATER ACTION 360!",
        message_vi="Hộ chiếu hành động xanh của em đã sẵn sàng. Hãy bắt đầu Ngày 01 Thử thách 21 ngày hoặc khám phá Phòng thí nghiệm AI!",
        message_en="Your Green Action Passport is ready. Start Day 01 of the 21-Day Challenge or explore the AI Water Lab!",
        link_path="/challenges",
    )
    log_audit(
        db,
        actor_user_id=user.id,
        action="student_register",
        target_entity="users",
        target_id=str(user.id),
        details={"username": user.username, "school": school.name, "class": classroom.name},
        ip_address=request.client.host if request.client else "",
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.username, user.role)
    return {"access_token": token, "token_type": "bearer", "user": build_user_passport_dict(db, user)}


@router.post("/api/auth/login")
def login(payload: LoginPayload, request: Request, db: Session = Depends(get_db)):
    client_ip = request.client.host if request.client else "local"
    uname = payload.username.strip().lower()
    rate_key = f"{client_ip}:{uname}"
    check_login_rate_limit(rate_key)

    user = db.query(User).filter(func.lower(User.username) == uname).first()
    if not user or not verify_password(payload.password, user.password_hash):
        record_failed_login(rate_key)
        raise HTTPException(status_code=401, detail="Tên đăng nhập hoặc mật khẩu không chính xác.")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Tài khoản đã bị giáo viên tạm khóa.")

    clear_failed_login(rate_key)
    user.last_login_at = datetime.now(timezone.utc)
    log_audit(
        db,
        actor_user_id=user.id,
        action="user_login",
        target_entity="users",
        target_id=str(user.id),
        details={"role": user.role},
        ip_address=client_ip,
    )
    db.commit()

    token = create_access_token(user.id, user.username, user.role)
    return {"access_token": token, "token_type": "bearer", "user": build_user_passport_dict(db, user)}


@router.get("/api/auth/me")
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"user": build_user_passport_dict(db, current_user)}


@router.patch("/api/auth/preferences")
def update_preferences(
    payload: PreferencesPayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.preferred_lang in ("vi", "en"):
        current_user.preferred_lang = payload.preferred_lang
    if payload.preferred_voice:
        current_user.preferred_voice = payload.preferred_voice.strip()[:60]
    db.commit()
    return {"ok": True, "preferred_lang": current_user.preferred_lang, "preferred_voice": current_user.preferred_voice}


@router.get("/api/notifications")
def list_notifications(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(30)
        .all()
    )
    return {
        "notifications": [
            {
                "id": n.id,
                "title_vi": n.title_vi,
                "title_en": n.title_en,
                "message_vi": n.message_vi,
                "message_en": n.message_en,
                "link_path": n.link_path,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat(),
            }
            for n in items
        ]
    }


@router.post("/api/notifications/{notif_id}/read")
def mark_notification_read(
    notif_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notif = (
        db.query(Notification)
        .filter(Notification.id == notif_id, Notification.user_id == current_user.id)
        .first()
    )
    if notif:
        notif.is_read = True
        db.commit()
    return {"ok": True}


@router.post("/api/uploads/media")
async def upload_media(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    ext = Path(file.filename or "upload.jpg").suffix.lower()
    allowed_images = {".jpg", ".jpeg", ".png", ".webp"}
    allowed_videos = {".mp4", ".webm"}
    raw = await file.read()

    if ext in allowed_images:
        out_ext = ".png" if ext == ".png" else ".jpg"
        fname = f"img_{current_user.id}_{uuid.uuid4().hex[:12]}{out_ext}"
        dest = UPLOAD_DIR / fname
        sanitize_and_save_image(raw, dest)
        return {"url": f"/uploads/{fname}", "media_type": "image", "exif_stripped": True}
    elif ext in allowed_videos:
        if len(raw) > 25 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Video vượt quá dung lượng tối đa 25MB.")
        fname = f"vid_{current_user.id}_{uuid.uuid4().hex[:12]}{ext}"
        dest = UPLOAD_DIR / fname
        dest.write_bytes(raw)
        return {"url": f"/uploads/{fname}", "media_type": "video", "exif_stripped": True}
    else:
        raise HTTPException(status_code=400, detail="Chỉ chấp nhận tệp ảnh (JPG, PNG, WEBP) hoặc video (MP4, WEBM).")
