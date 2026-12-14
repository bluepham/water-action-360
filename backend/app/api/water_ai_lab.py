import io
import json
import secrets
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

import qrcode
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image as RLImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.core.config import UPLOAD_DIR
from app.core.database import get_db
from app.core.security import (
    get_current_user,
    get_current_user_optional,
    require_teacher,
    round_public_coordinates,
    sanitize_and_save_image,
)
from app.models.entities import (
    CalibrationColor,
    CalibrationProfile,
    IndicatorType,
    User,
    WaterAnalysisResult,
    WaterSample,
)
from app.services.colorimetry import hex_to_rgb, rgb_to_lab
from app.services.gamification import award_green_points, log_audit
from app.services.water_vision import analyze_water_strip_image

router = APIRouter(tags=["WATER AI SCAN - Smart Water Analysis Lab"])

MANDATORY_WARNING_VI = (
    "Kết quả nhận diện màu là kết quả sàng lọc hoặc ước lượng phục vụ học tập, "
    "không thay thế kiểm nghiệm chất lượng nước chuyên nghiệp."
)
MANDATORY_WARNING_EN = (
    "Color recognition results are for educational screening/estimation only and do not replace professional laboratory water testing."
)


def _reg_font() -> str:
    for fp in ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf"):
        try:
            pdfmetrics.registerFont(TTFont("VNLabFont", fp))
            return "VNLabFont"
        except Exception:
            continue
    return "Helvetica"


class CalibrationSwatchInput(BaseModel):
    parameter_name: str = "pH"
    numeric_value: float
    range_label: str
    environment_vi: str = ""
    environment_en: str = ""
    hex_color: str


class CreateCalibrationProfilePayload(BaseModel):
    indicator_code: str
    indicator_name_vi: Optional[str] = None
    indicator_name_en: Optional[str] = None
    indicator_category: str = "ph"
    version_code: str = Field(..., min_length=3, max_length=60)
    profile_name: str = Field(..., min_length=3, max_length=180)
    illuminant_note: str = "Hiệu chuẩn thực nghiệm tại phòng STEM"
    reference_image_url: Optional[str] = None
    swatches: list[CalibrationSwatchInput] = Field(..., min_length=2)


class TeacherVerifyScanPayload(BaseModel):
    review_status: str = "approved"  # approved | needs_revision | rejected
    reference_meter_ph: Optional[float] = Field(default=None, ge=0.0, le=14.0)
    teacher_comment: str = ""


@router.get("/api/water-ai/indicators")
def list_indicators_and_calibrations(db: Session = Depends(get_db)):
    indicators = db.query(IndicatorType).order_by(IndicatorType.id.asc()).all()
    out = []
    for ind in indicators:
        prof = (
            db.query(CalibrationProfile)
            .filter(CalibrationProfile.indicator_type_id == ind.id, CalibrationProfile.is_active.is_(True))
            .order_by(CalibrationProfile.created_at.desc())
            .first()
        )
        swatches = []
        if prof:
            colors_rows = (
                db.query(CalibrationColor)
                .filter(CalibrationColor.profile_id == prof.id)
                .order_by(CalibrationColor.parameter_name.asc(), CalibrationColor.numeric_value.asc())
                .all()
            )
            swatches = [
                {
                    "id": c.id,
                    "parameter_name": c.parameter_name,
                    "numeric_value": c.numeric_value,
                    "range_label": c.range_label,
                    "environment_vi": c.environment_vi,
                    "environment_en": c.environment_en,
                    "hex_color": c.hex_color,
                    "rgb": [c.r, c.g, c.b],
                    "lab": [c.lab_l, c.lab_a, c.lab_b],
                }
                for c in colors_rows
            ]
        out.append(
            {
                "id": ind.id,
                "code": ind.code,
                "name_vi": ind.name_vi,
                "name_en": ind.name_en,
                "category": ind.category,
                "description_vi": ind.description_vi,
                "description_en": ind.description_en,
                "read_wait_seconds": ind.read_wait_seconds,
                "requires_custom_calibration": ind.requires_custom_calibration,
                "supported_parameters": json.loads(ind.supported_parameters_json or '["pH"]'),
                "active_profile": (
                    {
                        "id": prof.id,
                        "version_code": prof.version_code,
                        "name": prof.name,
                        "illuminant_note": prof.illuminant_note,
                        "is_illustrative": prof.is_illustrative,
                        "swatches": swatches,
                    }
                    if prof
                    else None
                ),
            }
        )
    return {"scientific_warning_vi": MANDATORY_WARNING_VI, "scientific_warning_en": MANDATORY_WARNING_EN, "indicators": out}


@router.post("/api/water-ai/analyze")
async def analyze_water_sample_endpoint(
    file: UploadFile = File(...),
    water_source_type: str = Form("tap"),
    indicator_code: str = Form("universal_ph_0_14"),
    location_name: str = Form(""),
    province: str = Form("TP. Hồ Chí Minh"),
    latitude: Optional[float] = Form(None),
    longitude: Optional[float] = Form(None),
    temperature_c: Optional[float] = Form(None),
    notes: str = Form(""),
    paired_before_sample_id: Optional[int] = Form(None),
    strip_roi_json: str = Form(""),
    white_ref_roi_json: str = Form(""),
    multi_pad_rois_json: str = Form(""),
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    ind = db.query(IndicatorType).filter(IndicatorType.code == indicator_code).first()
    if not ind:
        ind = db.query(IndicatorType).first()
    prof = (
        db.query(CalibrationProfile)
        .filter(CalibrationProfile.indicator_type_id == ind.id, CalibrationProfile.is_active.is_(True))
        .order_by(CalibrationProfile.created_at.desc())
        .first()
    )
    if not prof:
        raise HTTPException(status_code=400, detail="Chưa có bảng chuẩn hiệu chỉnh cho loại chất chỉ thị này.")

    swatch_rows = db.query(CalibrationColor).filter(CalibrationColor.profile_id == prof.id).all()
    swatches_dicts = [
        {
            "parameter_name": c.parameter_name,
            "numeric_value": c.numeric_value,
            "range_label": c.range_label,
            "environment_vi": c.environment_vi,
            "environment_en": c.environment_en,
            "hex_color": c.hex_color,
            "lab_l": c.lab_l,
            "lab_a": c.lab_a,
            "lab_b": c.lab_b,
        }
        for c in swatch_rows
    ]

    raw_bytes = await file.read()
    uid_tag = current_user.id if current_user else 0
    token_id = uuid.uuid4().hex[:10]
    raw_fname = f"scan_raw_{uid_tag}_{token_id}.jpg"
    proc_fname = f"scan_proc_{uid_tag}_{token_id}.jpg"
    raw_path = UPLOAD_DIR / raw_fname
    proc_path = UPLOAD_DIR / proc_fname
    sanitize_and_save_image(raw_bytes, raw_path)

    strip_roi = json.loads(strip_roi_json) if strip_roi_json.strip() else None
    white_roi = json.loads(white_ref_roi_json) if white_ref_roi_json.strip() else None
    multi_rois = json.loads(multi_pad_rois_json) if multi_pad_rois_json.strip() else None

    analysis = analyze_water_strip_image(
        image_path=raw_path,
        processed_output_path=proc_path,
        swatches=swatches_dicts,
        indicator_category=ind.category,
        strip_roi=strip_roi,
        white_ref_roi=white_roi,
        multi_pad_rois=multi_rois,
    )

    # Associate with logged-in user or demo researcher user if guest test
    owner_user = current_user or db.query(User).order_by(User.id.asc()).first()
    pub_lat, pub_lng = round_public_coordinates(latitude, longitude)

    sample_code = f"WA-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{secrets.token_hex(2).upper()}"
    sample = WaterSample(
        sample_code=sample_code,
        user_id=owner_user.id,
        water_source_type=water_source_type,
        location_name=location_name.strip() or "Phòng thực hành STEM",
        province=province.strip(),
        latitude=pub_lat,
        longitude=pub_lng,
        temperature_c=temperature_c,
        notes=notes.strip(),
        paired_before_sample_id=paired_before_sample_id,
    )
    db.add(sample)
    db.flush()

    qr_token = f"QR-{sample_code}-{secrets.token_hex(3).upper()}"
    is_accepted = analysis["quality_status"] == "accepted"

    if is_accepted:
        pad = analysis["pad"]
        match = analysis["match"]
        sw = match["nearest_swatch"]
        res_row = WaterAnalysisResult(
            sample_id=sample.id,
            user_id=owner_user.id,
            indicator_type_id=ind.id,
            calibration_profile_id=prof.id,
            raw_image_url=f"/uploads/{raw_fname}",
            processed_image_url=f"/uploads/{proc_fname}",
            detection_method="OpenCV_VonKriesWB_ChromaPad_CIEDE2000",
            roi_json=json.dumps({"pad_box_px": pad["pad_box_px"], "strip_roi": strip_roi}, ensure_ascii=False),
            quality_status="accepted",
            quality_score=analysis["quality"]["quality_score"],
            quality_flags_json=json.dumps(analysis["quality"]["flags"]),
            hex_color=pad["hex"],
            rgb_json=json.dumps(list(pad["rgb"])),
            hsv_json=json.dumps(list(pad["hsv"])),
            lab_json=json.dumps(list(pad["lab"])),
            nearest_swatch_label=sw["range_label"],
            nearest_swatch_hex=sw["hex_color"],
            delta_e_2000=match["delta_e_2000"],
            second_delta_e_2000=match["second_delta_e_2000"],
            estimated_ph=match["estimated_value"],
            estimated_ph_range=match["estimated_range"],
            multi_pad_results_json=json.dumps(analysis.get("multi_pad_results", []), ensure_ascii=False),
            confidence_level=match["confidence_level"],
            scientific_explanation_vi=analysis["scientific_explanation_vi"],
            scientific_explanation_en=analysis["scientific_explanation_en"],
            retest_guidance_vi=analysis["retest_guidance_vi"],
            review_status="pending",
            qr_lookup_token=qr_token,
        )
    else:
        res_row = WaterAnalysisResult(
            sample_id=sample.id,
            user_id=owner_user.id,
            indicator_type_id=ind.id,
            calibration_profile_id=prof.id,
            raw_image_url=f"/uploads/{raw_fname}",
            processed_image_url=f"/uploads/{proc_fname}",
            detection_method="OpenCV_QualityGate_Refusal",
            quality_status="rejected",
            quality_score=analysis["quality"]["quality_score"],
            quality_flags_json=json.dumps(analysis["quality"]["flags"]),
            scientific_explanation_vi=analysis["rejection_reason_vi"],
            scientific_explanation_en=analysis["rejection_reason_en"],
            retest_guidance_vi=analysis["rejection_reason_vi"],
            review_status="rejected_quality",
            qr_lookup_token=qr_token,
        )

    db.add(res_row)
    db.flush()

    if is_accepted and current_user:
        award_green_points(
            db,
            user_id=current_user.id,
            points=20,
            reason=f"Phân tích mẫu nước hợp chuẩn {sample_code}",
            source_type="water_scan",
            source_id=res_row.id,
            idempotency_key=f"waterscan_u{current_user.id}_r{res_row.id}",
        )

    db.commit()
    db.refresh(res_row)
    return _serialize_scan_result(res_row, sample, ind, prof, analysis)


def _serialize_scan_result(
    res_row: WaterAnalysisResult,
    sample: WaterSample,
    ind: IndicatorType,
    prof: CalibrationProfile,
    live_analysis: Optional[dict[str, Any]] = None,
) -> dict:
    return {
        "id": res_row.id,
        "sample_id": sample.id,
        "sample_code": sample.sample_code,
        "water_source_type": sample.water_source_type,
        "location_name": sample.location_name,
        "temperature_c": sample.temperature_c,
        "indicator_code": ind.code,
        "indicator_name_vi": ind.name_vi,
        "indicator_name_en": ind.name_en,
        "calibration_version": prof.version_code,
        "raw_image_url": res_row.raw_image_url,
        "processed_image_url": res_row.processed_image_url,
        "detection_method": res_row.detection_method,
        "quality_status": res_row.quality_status,
        "quality_score": res_row.quality_score,
        "quality_flags": json.loads(res_row.quality_flags_json or "[]"),
        "hex_color": res_row.hex_color,
        "rgb": json.loads(res_row.rgb_json or "[0,0,0]"),
        "hsv": json.loads(res_row.hsv_json or "[0,0,0]"),
        "lab": json.loads(res_row.lab_json or "[0,0,0]"),
        "nearest_swatch_label": res_row.nearest_swatch_label,
        "nearest_swatch_hex": res_row.nearest_swatch_hex,
        "delta_e_2000": res_row.delta_e_2000,
        "second_delta_e_2000": res_row.second_delta_e_2000,
        "estimated_ph": res_row.estimated_ph,
        "estimated_ph_range": res_row.estimated_ph_range,
        "multi_pad_results": json.loads(res_row.multi_pad_results_json or "[]"),
        "confidence_level": res_row.confidence_level,
        "scientific_explanation_vi": res_row.scientific_explanation_vi,
        "scientific_explanation_en": res_row.scientific_explanation_en,
        "retest_guidance_vi": res_row.retest_guidance_vi,
        "scientific_warning_vi": MANDATORY_WARNING_VI,
        "scientific_warning_en": MANDATORY_WARNING_EN,
        "reference_meter_ph": res_row.reference_meter_ph,
        "review_status": res_row.review_status,
        "teacher_comment": res_row.teacher_comment,
        "qr_lookup_token": res_row.qr_lookup_token,
        "created_at": res_row.created_at.isoformat(),
        "white_balance": live_analysis.get("white_balance") if live_analysis else None,
    }


@router.get("/api/water-ai/history")
def list_water_scan_history(
    mine_only: bool = False,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    q = (
        db.query(WaterAnalysisResult, WaterSample, IndicatorType, CalibrationProfile)
        .join(WaterSample, WaterSample.id == WaterAnalysisResult.sample_id)
        .join(IndicatorType, IndicatorType.id == WaterAnalysisResult.indicator_type_id)
        .join(CalibrationProfile, CalibrationProfile.id == WaterAnalysisResult.calibration_profile_id)
    )
    if mine_only and current_user:
        q = q.filter(WaterAnalysisResult.user_id == current_user.id)
    rows = q.order_by(WaterAnalysisResult.created_at.desc()).limit(40).all()
    return {"results": [_serialize_scan_result(r, s, i, p) for r, s, i, p in rows]}


@router.get("/api/water-ai/verify/{qr_token}")
def lookup_scan_by_qr(qr_token: str, db: Session = Depends(get_db)):
    row = (
        db.query(WaterAnalysisResult, WaterSample, IndicatorType, CalibrationProfile)
        .join(WaterSample, WaterSample.id == WaterAnalysisResult.sample_id)
        .join(IndicatorType, IndicatorType.id == WaterAnalysisResult.indicator_type_id)
        .join(CalibrationProfile, CalibrationProfile.id == WaterAnalysisResult.calibration_profile_id)
        .filter(WaterAnalysisResult.qr_lookup_token == qr_token.strip())
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiếu phân tích mẫu nước này.")
    return _serialize_scan_result(*row)


@router.post("/api/water-ai/results/{result_id}/verify")
def teacher_verify_water_scan(
    result_id: int,
    payload: TeacherVerifyScanPayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    res = db.query(WaterAnalysisResult).filter(WaterAnalysisResult.id == result_id).first()
    if not res:
        raise HTTPException(status_code=404, detail="Không tìm thấy kết quả phân tích.")
    res.review_status = payload.review_status
    if payload.reference_meter_ph is not None:
        res.reference_meter_ph = payload.reference_meter_ph
    res.teacher_comment = payload.teacher_comment
    log_audit(
        db,
        teacher.id,
        "verify_water_scan",
        "water_analysis_results",
        str(result_id),
        {"reference_meter_ph": payload.reference_meter_ph, "status": payload.review_status},
    )
    db.commit()
    return {"ok": True}


@router.post("/api/water-ai/calibration", status_code=201)
def create_or_update_calibration_profile(
    payload: CreateCalibrationProfilePayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    ind = db.query(IndicatorType).filter(IndicatorType.code == payload.indicator_code.strip()).first()
    if not ind:
        ind = IndicatorType(
            code=payload.indicator_code.strip(),
            name_vi=payload.indicator_name_vi or payload.profile_name,
            name_en=payload.indicator_name_en or payload.profile_name,
            category=payload.indicator_category,
            requires_custom_calibration=(payload.indicator_category == "custom_yellow"),
        )
        db.add(ind)
        db.flush()

    # Deactivate older profiles for this indicator
    db.query(CalibrationProfile).filter(CalibrationProfile.indicator_type_id == ind.id).update({"is_active": False})

    prof = CalibrationProfile(
        indicator_type_id=ind.id,
        version_code=payload.version_code.strip(),
        name=payload.profile_name.strip(),
        illuminant_note=payload.illuminant_note.strip(),
        reference_image_url=payload.reference_image_url,
        is_active=True,
        is_illustrative=False,
        created_by=teacher.id,
    )
    db.add(prof)
    db.flush()

    for sw in payload.swatches:
        r, g, b = hex_to_rgb(sw.hex_color)
        ls, a_s, bs = rgb_to_lab(r, g, b)
        db.add(
            CalibrationColor(
                profile_id=prof.id,
                parameter_name=sw.parameter_name,
                numeric_value=sw.numeric_value,
                range_label=sw.range_label,
                environment_vi=sw.environment_vi,
                environment_en=sw.environment_en,
                hex_color=sw.hex_color.upper(),
                r=r,
                g=g,
                b=b,
                lab_l=ls,
                lab_a=a_s,
                lab_b=bs,
            )
        )

    log_audit(
        db,
        teacher.id,
        "create_calibration_profile",
        "calibration_profiles",
        prof.version_code,
        {"indicator": ind.code, "swatches_count": len(payload.swatches)},
    )
    db.commit()
    return {"ok": True, "profile_id": prof.id, "version_code": prof.version_code}


@router.get("/api/water-ai/results/{result_id}/pdf")
def export_water_analysis_pdf(result_id: int, db: Session = Depends(get_db)):
    row = (
        db.query(WaterAnalysisResult, WaterSample, IndicatorType, CalibrationProfile)
        .join(WaterSample, WaterSample.id == WaterAnalysisResult.sample_id)
        .join(IndicatorType, IndicatorType.id == WaterAnalysisResult.indicator_type_id)
        .join(CalibrationProfile, CalibrationProfile.id == WaterAnalysisResult.calibration_profile_id)
        .filter(WaterAnalysisResult.id == result_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiếu kết quả.")
    res_row, sample, ind, prof = row

    font_name = _reg_font()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title=f"WATER AI SCAN - {sample.sample_code}")
    styles = getSampleStyleSheet()
    t_style = ParagraphStyle("LabT", parent=styles["Title"], fontName=font_name, fontSize=15, textColor=colors.HexColor("#0756A5"))
    b_style = ParagraphStyle("LabB", parent=styles["Normal"], fontName=font_name, fontSize=10, leading=14)
    w_style = ParagraphStyle("LabW", parent=styles["Normal"], fontName=font_name, fontSize=9.5, leading=13, textColor=colors.HexColor("#B45309"))

    # Generate QR image in memory
    qr_img = qrcode.make(f"WATER-ACTION-360|{res_row.qr_lookup_token}|{sample.sample_code}|pH={res_row.estimated_ph}")
    qr_buf = io.BytesIO()
    qr_img.save(qr_buf, format="PNG")
    qr_buf.seek(0)

    story = [
        Paragraph("PHIẾU PHÂN TÍCH SÀNG LỌC MẪU NƯỚC – WATER AI SCAN 360", t_style),
        Spacer(1, 6),
        Paragraph(f"Mã mẫu: <b>{sample.sample_code}</b> | Mã tra cứu QR: <b>{res_row.qr_lookup_token}</b>", b_style),
        Spacer(1, 10),
    ]

    table_data = [
        ["Thông số phân tích", "Kết quả ghi nhận"],
        ["Nguồn mẫu nước & Địa điểm", f"{sample.water_source_type} – {sample.location_name}"],
        ["Chất chỉ thị sử dụng", f"{ind.name_vi}"],
        ["Phiên bản bảng hiệu chuẩn", f"{prof.version_code}"],
        ["Trạng thái chất lượng ảnh", f"{res_row.quality_status.upper()} ({res_row.quality_score}/100)"],
        ["Mã màu HEX / RGB / CIE LAB", f"{res_row.hex_color} | RGB {res_row.rgb_json} | LAB {res_row.lab_json}"],
        ["Ô chuẩn gần nhất & ΔE 2000", f"{res_row.nearest_swatch_label} (ΔE00 = {res_row.delta_e_2000})"],
        ["Khoảng pH ước lượng", f"{res_row.estimated_ph_range} (≈ {res_row.estimated_ph if res_row.estimated_ph is not None else 'N/A'})"],
        ["Mức độ khớp bảng màu", f"{res_row.confidence_level}"],
        ["Đo đối chứng của Giáo viên", f"{res_row.reference_meter_ph if res_row.reference_meter_ph is not None else 'Chưa nhập'}"],
    ]
    tbl = Table(table_data, colWidths=[180, 290])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#009FE3")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, -1), font_name),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#EFFAFF"), colors.white]),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.extend(
        [
            tbl,
            Spacer(1, 12),
            Paragraph(f"<b>Giải thích khoa học:</b> {res_row.scientific_explanation_vi}", b_style),
            Spacer(1, 8),
            Paragraph(f"<b>CẢNH BÁO KHOA HỌC BẮT BUỘC:</b> {MANDATORY_WARNING_VI}", w_style),
            Spacer(1, 10),
            RLImage(qr_buf, width=90, height=90),
        ]
    )
    doc.build(story)
    return Response(
        content=buf.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="phieu_mau_nuoc_{sample.sample_code}.pdf"'},
    )
