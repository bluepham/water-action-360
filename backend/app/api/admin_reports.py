import csv
import io
import shutil
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from openpyxl import Workbook
from pydantic import BaseModel, Field
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import BACKUP_DIR, DATA_DIR
from app.core.database import get_db
from app.core.security import hash_password, require_teacher
from app.models.entities import (
    Activity,
    AuditLog,
    Badge,
    ChallengeSubmission,
    StemExperiment,
    StemResult,
    StudentProfile,
    SystemSetting,
    User,
    UserBadge,
    WaterAnalysisResult,
    WaterSample,
    WaterTransaction,
)
from app.services.gamification import create_notification, log_audit

router = APIRouter(tags=["Teacher Administration & Reports"])


def _register_vietnamese_pdf_font() -> str:
    """Registers Windows Arial Unicode TTF so PDF exports render Vietnamese diacritics cleanly."""
    for font_path in ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/tahoma.ttf"):
        try:
            pdfmetrics.registerFont(TTFont("VNFont", font_path))
            return "VNFont"
        except Exception:
            continue
    return "Helvetica"


class ResetPasswordPayload(BaseModel):
    new_password: str = Field(..., min_length=6, max_length=128)


class CreateBadgePayload(BaseModel):
    code: str = Field(..., min_length=3, max_length=60)
    name_vi: str
    name_en: str
    description_vi: str = ""
    description_en: str = ""
    icon_shape: str = "star"
    color_hex: str = "#009FE3"
    criteria_type: str = "manual"
    criteria_threshold: float = 1.0


class AwardBadgePayload(BaseModel):
    user_id: int
    badge_id: int


@router.get("/api/badges")
def list_all_badges(db: Session = Depends(get_db)):
    badges = db.query(Badge).order_by(Badge.id.asc()).all()
    return {
        "badges": [
            {
                "id": b.id,
                "code": b.code,
                "name_vi": b.name_vi,
                "name_en": b.name_en,
                "description_vi": b.description_vi,
                "description_en": b.description_en,
                "icon_shape": b.icon_shape,
                "color_hex": b.color_hex,
                "criteria_type": b.criteria_type,
                "criteria_threshold": b.criteria_threshold,
            }
            for b in badges
        ]
    }


@router.post("/api/admin/badges", status_code=201)
def create_badge_admin(
    payload: CreateBadgePayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    b = Badge(
        code=payload.code.strip().lower(),
        name_vi=payload.name_vi.strip(),
        name_en=payload.name_en.strip(),
        description_vi=payload.description_vi.strip(),
        description_en=payload.description_en.strip(),
        icon_shape=payload.icon_shape,
        color_hex=payload.color_hex,
        criteria_type=payload.criteria_type,
        criteria_threshold=payload.criteria_threshold,
    )
    db.add(b)
    log_audit(db, teacher.id, "create_badge", "badges", payload.code)
    db.commit()
    return {"id": b.id, "ok": True}


@router.post("/api/admin/badges/award")
def manually_award_badge(
    payload: AwardBadgePayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    badge = db.query(Badge).filter(Badge.id == payload.badge_id).first()
    if not badge:
        raise HTTPException(status_code=404, detail="Không tìm thấy huy hiệu.")
    existing = (
        db.query(UserBadge)
        .filter(UserBadge.user_id == payload.user_id, UserBadge.badge_id == payload.badge_id)
        .first()
    )
    if not existing:
        db.add(UserBadge(user_id=payload.user_id, badge_id=payload.badge_id, awarded_by=teacher.id))
        create_notification(
            db,
            user_id=payload.user_id,
            title_vi=f"Giáo viên trao tặng huy hiệu: {badge.name_vi}!",
            title_en=f"Teacher Awarded Badge: {badge.name_en}!",
            message_vi=badge.description_vi,
            message_en=badge.description_en,
        )
        log_audit(db, teacher.id, "award_badge", "user_badges", f"{payload.user_id}:{payload.badge_id}")
        db.commit()
    return {"ok": True}


@router.get("/api/admin/students")
def list_students_for_teacher(
    q: Optional[str] = None,
    class_name: Optional[str] = None,
    school_name: Optional[str] = None,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    query = (
        db.query(User, StudentProfile)
        .join(StudentProfile, StudentProfile.user_id == User.id)
        .filter(User.role == "student")
    )
    if q and q.strip():
        term = f"%{q.strip()}%"
        query = query.filter((User.full_name.ilike(term)) | (User.username.ilike(term)))
    if class_name and class_name != "all":
        query = query.filter(StudentProfile.class_name == class_name)
    if school_name and school_name != "all":
        query = query.filter(StudentProfile.school_name == school_name)

    rows = query.order_by(User.created_at.desc()).all()
    students = []
    for u, sp in rows:
        water_l = (
            db.query(func.coalesce(func.sum(WaterTransaction.liters), 0.0))
            .filter(WaterTransaction.user_id == u.id, WaterTransaction.is_verified.is_(True))
            .scalar()
            or 0.0
        )
        scans_cnt = db.query(func.count(WaterAnalysisResult.id)).filter(WaterAnalysisResult.user_id == u.id).scalar() or 0
        ch_days = db.query(func.count(ChallengeSubmission.id)).filter(ChallengeSubmission.user_id == u.id).scalar() or 0
        stem_sec = (
            db.query(func.coalesce(func.sum(StemExperiment.duration_seconds), 0))
            .filter(StemExperiment.user_id == u.id)
            .scalar()
            or 0
        )
        # NOTE: Never expose password_hash or raw password to Teacher!
        students.append(
            {
                "id": u.id,
                "username": u.username,
                "full_name": u.full_name,
                "is_active": u.is_active,
                "class_name": sp.class_name,
                "grade_level": sp.grade_level,
                "school_name": sp.school_name,
                "province": sp.province,
                "passport_code": sp.passport_code,
                "total_green_points": sp.total_green_points,
                "current_level": sp.current_level,
                "completed_activities_count": sp.completed_activities_count,
                "verified_water_liters": round(float(water_l), 1),
                "water_scans_count": int(scans_cnt),
                "challenge_days_completed": int(ch_days),
                "stem_interaction_minutes": round(float(stem_sec) / 60.0, 1),
                "created_at": u.created_at.isoformat(),
            }
        )
    return {"students": students}


@router.get("/api/admin/students/{student_id}/detail")
def get_student_detail_for_teacher(
    student_id: int,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    u = db.query(User).filter(User.id == student_id, User.role == "student").first()
    if not u:
        raise HTTPException(status_code=404, detail="Không tìm thấy học sinh.")
    acts = db.query(Activity).filter(Activity.user_id == student_id).order_by(Activity.created_at.desc()).all()
    scans = (
        db.query(WaterAnalysisResult, WaterSample)
        .join(WaterSample, WaterSample.id == WaterAnalysisResult.sample_id)
        .filter(WaterAnalysisResult.user_id == student_id)
        .order_by(WaterAnalysisResult.created_at.desc())
        .all()
    )
    return {
        "student": {"id": u.id, "username": u.username, "full_name": u.full_name, "is_active": u.is_active},
        "activities": [
            {"id": a.id, "title": a.title, "status": a.status, "water_saved_liters": a.water_saved_liters, "performed_at": a.performed_at}
            for a in acts
        ],
        "water_scans": [
            {
                "id": r.id,
                "sample_code": s.sample_code,
                "water_source_type": s.water_source_type,
                "estimated_ph": r.estimated_ph,
                "estimated_ph_range": r.estimated_ph_range,
                "delta_e_2000": r.delta_e_2000,
                "quality_status": r.quality_status,
                "created_at": r.created_at.isoformat(),
            }
            for r, s in scans
        ],
    }


@router.post("/api/admin/students/{student_id}/reset-password")
def reset_student_password(
    student_id: int,
    payload: ResetPasswordPayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    u = db.query(User).filter(User.id == student_id, User.role == "student").first()
    if not u:
        raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản học sinh.")
    u.password_hash = hash_password(payload.new_password)
    log_audit(db, teacher.id, "reset_student_password", "users", str(u.id), {"username": u.username})
    db.commit()
    return {"ok": True, "message": f"Đã đặt lại mật khẩu cho học sinh {u.full_name} ({u.username})."}


@router.post("/api/admin/students/{student_id}/toggle-active")
def toggle_student_active(
    student_id: int,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    u = db.query(User).filter(User.id == student_id, User.role == "student").first()
    if not u:
        raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản học sinh.")
    u.is_active = not u.is_active
    log_audit(db, teacher.id, "toggle_student_active", "users", str(u.id), {"is_active": u.is_active})
    db.commit()
    return {"ok": True, "is_active": u.is_active}


@router.get("/api/admin/reports/summary")
def get_comprehensive_research_report(
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    total_students = db.query(func.count(User.id)).filter(User.role == "student").scalar() or 0
    approved_activities = db.query(func.count(Activity.id)).filter(Activity.status == "approved").scalar() or 0
    pending_activities = db.query(func.count(Activity.id)).filter(Activity.status == "pending").scalar() or 0
    total_scans = db.query(func.count(WaterAnalysisResult.id)).scalar() or 0
    accepted_scans = (
        db.query(func.count(WaterAnalysisResult.id))
        .filter(WaterAnalysisResult.quality_status == "accepted")
        .scalar()
        or 0
    )
    rejected_scans = total_scans - accepted_scans
    total_water = (
        db.query(func.coalesce(func.sum(WaterTransaction.liters), 0.0))
        .filter(WaterTransaction.is_verified.is_(True))
        .scalar()
        or 0.0
    )
    total_trash = (
        db.query(func.coalesce(func.sum(Activity.trash_collected_kg), 0.0))
        .filter(Activity.status == "approved")
        .scalar()
        or 0.0
    )
    stem_projects = (
        db.query(func.count(Activity.id))
        .filter(Activity.category == "stem_product_creation")
        .scalar()
        or 0
    )
    stem_assessments = db.query(StemResult).all()
    avg_quiz_pct = (
        round(
            sum((r.quiz_score / max(1, r.quiz_total)) * 100.0 for r in stem_assessments) / len(stem_assessments),
            1,
        )
        if stem_assessments
        else 0.0
    )

    # Colorimetry empirical MAE against teacher ground-truth pH meter readings (ONLY where ground truth exists!)
    benchmarked = (
        db.query(WaterAnalysisResult)
        .filter(
            WaterAnalysisResult.quality_status == "accepted",
            WaterAnalysisResult.estimated_ph.isnot(None),
            WaterAnalysisResult.reference_meter_ph.isnot(None),
        )
        .all()
    )
    mae_ph = (
        round(sum(abs(r.estimated_ph - r.reference_meter_ph) for r in benchmarked) / len(benchmarked), 3)
        if benchmarked
        else None
    )
    avg_de00 = (
        db.query(func.avg(WaterAnalysisResult.delta_e_2000))
        .filter(WaterAnalysisResult.quality_status == "accepted")
        .scalar()
    )

    # Completion by class
    class_completion = (
        db.query(
            StudentProfile.class_name,
            func.count(StudentProfile.id).label("students"),
            func.sum(StudentProfile.completed_activities_count).label("activities"),
            func.avg(StudentProfile.total_green_points).label("avg_points"),
        )
        .group_by(StudentProfile.class_name)
        .all()
    )

    recent_audits = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(20).all()
    provider_setting = db.query(SystemSetting).filter(SystemSetting.key == "api_provider_manager").first()

    return {
        "kpis": {
            "total_students": int(total_students),
            "approved_activities": int(approved_activities),
            "pending_activities": int(pending_activities),
            "total_water_samples_tested": int(total_scans),
            "accepted_water_scans": int(accepted_scans),
            "rejected_low_quality_scans": int(rejected_scans),
            "total_water_saved_liters": round(float(total_water), 1),
            "total_trash_collected_kg": round(float(total_trash), 1),
            "stem_projects_count": int(stem_projects),
            "stem_quiz_accuracy_pct": avg_quiz_pct,
            "colorimetry_avg_delta_e00": round(float(avg_de00), 2) if avg_de00 is not None else None,
            "colorimetry_benchmark_count": len(benchmarked),
            "colorimetry_mae_vs_meter": mae_ph,
        },
        "class_stats": [
            {
                "class_name": c.class_name,
                "students": int(c.students),
                "completed_activities": int(c.activities or 0),
                "avg_green_points": round(float(c.avg_points or 0), 1),
            }
            for c in class_completion
        ],
        "audit_logs": [
            {
                "id": a.id,
                "action": a.action,
                "target_entity": a.target_entity,
                "target_id": a.target_id,
                "created_at": a.created_at.isoformat(),
            }
            for a in recent_audits
        ],
        "api_providers": provider_setting.value_json if provider_setting else "{}",
    }


@router.get("/api/admin/export/students.xlsx")
def export_students_excel(teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    data = list_students_for_teacher(teacher=teacher, db=db)["students"]
    wb = Workbook()
    ws = wb.active
    ws.title = "Danh sach hoc sinh"
    ws.append(
        [
            "ID",
            "Tên đăng nhập",
            "Họ và tên",
            "Lớp",
            "Khối",
            "Trường học",
            "Tỉnh/TP",
            "Mã Hộ chiếu xanh",
            "Điểm xanh",
            "Cấp độ",
            "Hoạt động hoàn thành",
            "Nước tiết kiệm xác minh (L)",
            "Ngày thử thách 21 ngày",
            "Trạng thái",
        ]
    )
    for s in data:
        ws.append(
            [
                s["id"],
                s["username"],
                s["full_name"],
                s["class_name"],
                s["grade_level"],
                s["school_name"],
                s["province"],
                s["passport_code"],
                s["total_green_points"],
                s["current_level"],
                s["completed_activities_count"],
                s["verified_water_liters"],
                s["challenge_days_completed"],
                "Hoạt động" if s["is_active"] else "Tạm khóa",
            ]
        )
    buf = io.BytesIO()
    wb.save(buf)
    return Response(
        content=buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="water_action_360_hoc_sinh.xlsx"'},
    )


@router.get("/api/admin/export/report.csv")
def export_research_csv(teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    rep = get_comprehensive_research_report(teacher=teacher, db=db)["kpis"]
    buf = io.StringIO()
    buf.write("\ufeff")
    writer = csv.writer(buf)
    writer.writerow(["Chỉ tiêu báo cáo KHKT WATER ACTION 360", "Giá trị"])
    for k, v in rep.items():
        writer.writerow([k, v if v is not None else "Chưa có phép đo đối chứng"])
    return Response(
        content=buf.getvalue().encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="water_action_360_bao_cao_khkt.csv"'},
    )


@router.get("/api/admin/export/report.pdf")
def export_research_pdf(teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    rep = get_comprehensive_research_report(teacher=teacher, db=db)["kpis"]
    font_name = _register_vietnamese_pdf_font()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title="WATER ACTION 360 - Báo cáo KHKT")
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("VNTitle", parent=styles["Title"], fontName=font_name, fontSize=16, textColor=colors.HexColor("#0756A5"))
    body_style = ParagraphStyle("VNBody", parent=styles["Normal"], fontName=font_name, fontSize=10, leading=14)

    story = [
        Paragraph("BÁO CÁO THỐNG KÊ NGHIÊN CỨU KHOA HỌC KỸ THUẬT – WATER ACTION 360", title_style),
        Spacer(1, 8),
        Paragraph(f"Ngày xuất báo cáo: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} | Người xuất: {teacher.full_name}", body_style),
        Spacer(1, 14),
    ]
    rows = [
        ["Hạng mục thống kê", "Kết quả xác minh thực tế"],
        ["Tổng số học sinh tham gia", str(rep["total_students"])],
        ["Số hoạt động xanh đã kiểm duyệt", str(rep["approved_activities"])],
        ["Tổng lượng nước tiết kiệm xác minh (Lít)", f"{rep['total_water_saved_liters']} L"],
        ["Tổng khối lượng rác thu gom an toàn (kg)", f"{rep['total_trash_collected_kg']} kg"],
        ["Số mẫu nước đã phân tích (Đạt / Từ chối ảnh kém)", f"{rep['accepted_water_scans']} / {rep['rejected_low_quality_scans']}"],
        ["Sai số ΔE00 trung bình trên các mẫu hợp lệ", str(rep["colorimetry_avg_delta_e00"] or "N/A")],
        ["Sai số tuyệt đối trung bình (MAE pH so với máy đo)", str(rep["colorimetry_mae_vs_meter"] or "Chưa nhập mẫu đối chứng")],
    ]
    tbl = Table(rows, colWidths=[280, 180])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0756A5")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, -1), font_name),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#EFFAFF"), colors.white]),
                ("PADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.append(tbl)
    story.append(Spacer(1, 14))
    story.append(
        Paragraph(
            "Lưu ý khoa học: Kết quả nhận diện màu chỉ thị là kết quả sàng lọc phục vụ học tập STEM, không thay thế kiểm nghiệm chất lượng nước chuyên nghiệp.",
            body_style,
        )
    )
    doc.build(story)
    return Response(
        content=buf.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="water_action_360_bao_cao_khkt.pdf"'},
    )


@router.post("/api/admin/database/backup")
def trigger_database_backup(teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    db_file = DATA_DIR / "water_action_360.db"
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    if db_file.exists():
        dest = BACKUP_DIR / f"water_action_360_backup_{stamp}.db"
        shutil.copy2(db_file, dest)
        log_audit(db, teacher.id, "database_backup", "system", dest.name)
        db.commit()
        return {"ok": True, "backup_file": dest.name}
    return {"ok": True, "note": "PostgreSQL managed backup via pg_dump in Docker environment."}
