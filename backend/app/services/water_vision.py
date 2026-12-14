"""
WATER AI SCAN - Scientific OpenCV Colorimetric Strip Analysis Engine
Pipeline:
  Image Input -> Quality Gate (Blur / Underexposure / Glare) -> Perspective & White Balance Normalization
  -> Chromatic Reagent Pad Foreground Segmentation (excludes white handle & gray background!)
  -> Median RGB Extraction -> CIE LAB (D65) -> Exact CIEDE2000 (Delta E 2000) Matching
  -> Ambiguity & Custom-Calibration Guardrails -> Visual Diagnostic Overlay
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import cv2
import numpy as np

from app.services.colorimetry import ciede2000, rgb_to_hex, rgb_to_hsv_deg, rgb_to_lab


def _norm_box_to_px(box: dict[str, float], w: int, h: int) -> tuple[int, int, int, int]:
    x1 = max(0, min(w - 2, int(round(box.get("x", 0.25) * w))))
    y1 = max(0, min(h - 2, int(round(box.get("y", 0.25) * h))))
    bw = max(4, int(round(box.get("w", 0.5) * w)))
    bh = max(4, int(round(box.get("h", 0.5) * h)))
    x2 = max(x1 + 2, min(w, x1 + bw))
    y2 = max(y1 + 2, min(h, y1 + bh))
    return x1, y1, x2, y2


def apply_white_balance(
    bgr: np.ndarray,
    white_ref_roi: Optional[dict[str, float]] = None,
) -> tuple[np.ndarray, dict[str, Any]]:
    """
    Applies Von Kries illuminant normalization using either a user-marked white/gray reference patch
    or an automatically detected neutral high-reflectance reference zone (e.g., white test strip handle).
    """
    h, w = bgr.shape[:2]
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32)
    wb_box_px: Optional[tuple[int, int, int, int]] = None
    wb_mode = "auto_neutral_patch"

    if white_ref_roi and all(k in white_ref_roi for k in ("x", "y", "w", "h")):
        x1, y1, x2, y2 = _norm_box_to_px(white_ref_roi, w, h)
        patch = rgb[y1:y2, x1:x2]
        if patch.size >= 12:
            ref_rgb = np.median(patch.reshape(-1, 3), axis=0)
            wb_box_px = (x1, y1, x2, y2)
            wb_mode = "manual_white_card"
        else:
            ref_rgb = None
    else:
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
        # Neutral white/light-gray pixels (low saturation, bright but not blown-out 255 specular)
        neutral_mask = (hsv[:, :, 1] < 36) & (hsv[:, :, 2] >= 145) & (hsv[:, :, 2] <= 245)
        if int(np.count_nonzero(neutral_mask)) >= 80:
            neutral_pixels = rgb[neutral_mask]
            ref_rgb = np.percentile(neutral_pixels, 75, axis=0)
        else:
            ref_rgb = None
            wb_mode = "gray_world_mild"

    if ref_rgb is not None and float(np.min(ref_rgb)) > 25.0:
        # Chromaticity white-balance: match R and B channels to average luminance without over-brightening dark colors!
        target_lum = float(np.mean(ref_rgb))
        gains = np.clip(target_lum / (ref_rgb + 1e-5), 0.72, 1.42)
        balanced_rgb = np.clip(rgb * gains.reshape(1, 1, 3), 0, 255).astype(np.uint8)
    else:
        gains = np.array([1.0, 1.0, 1.0], dtype=np.float32)
        balanced_rgb = rgb.astype(np.uint8)

    balanced_bgr = cv2.cvtColor(balanced_rgb, cv2.COLOR_RGB2BGR)
    return balanced_bgr, {
        "mode": wb_mode,
        "gains": [round(float(g), 3) for g in gains],
        "wb_box_px": wb_box_px,
    }


def evaluate_image_quality(bgr: np.ndarray, roi_bgr: np.ndarray) -> dict[str, Any]:
    """
    Evaluates sharpness (Laplacian variance), brightness, and glare ratio.
    Rejects images that are too dark, severely washed out by glare, or heavily motion-blurred.
    """
    gray_full = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    lap_var = float(cv2.Laplacian(gray_full, cv2.CV_64F).var())

    hsv_roi = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2HSV)
    v_chan = hsv_roi[:, :, 2]
    s_chan = hsv_roi[:, :, 1]

    mean_v = float(np.mean(v_chan))
    dark_ratio = float(np.mean(v_chan < 42))
    glare_ratio = float(np.mean((v_chan > 248) & (s_chan < 18)))

    flags: list[str] = []
    rejected = False

    if mean_v < 42.0 or dark_ratio > 0.72:
        flags.append("LOW_LIGHT")
        rejected = True
    elif mean_v < 70.0:
        flags.append("DIM_LIGHT_WARNING")

    if glare_ratio > 0.58:
        flags.append("SEVERE_GLARE")
        rejected = True
    elif glare_ratio > 0.25:
        flags.append("PARTIAL_GLARE_FILTERED")

    # Note: clean flat digital test swatches can have low internal texture variance,
    # whereas blurred real camera photos have low edge gradient even across boundaries.
    sobel_x = cv2.Sobel(gray_full, cv2.CV_64F, 1, 0, ksize=3)
    sobel_y = cv2.Sobel(gray_full, cv2.CV_64F, 0, 1, ksize=3)
    max_grad = float(np.percentile(np.hypot(sobel_x, sobel_y), 99))

    if lap_var < 9.0 and max_grad < 28.0:
        flags.append("BLURRY_IMAGE")
        rejected = True

    score = 100.0
    if "DIM_LIGHT_WARNING" in flags:
        score -= 15.0
    if "PARTIAL_GLARE_FILTERED" in flags:
        score -= 12.0
    if lap_var < 35.0:
        score -= 10.0
    if rejected:
        score = min(score, 32.0)

    return {
        "accepted": not rejected,
        "quality_score": round(max(0.0, min(100.0, score)), 1),
        "laplacian_variance": round(lap_var, 2),
        "mean_brightness": round(mean_v, 1),
        "glare_ratio": round(glare_ratio, 3),
        "flags": flags,
    }


def extract_reagent_pad_color(
    balanced_bgr: np.ndarray,
    strip_roi: Optional[dict[str, float]] = None,
) -> dict[str, Any]:
    """
    Segments the active colored reagent pad inside `strip_roi` (or across the whole frame),
    strictly excluding neutral gray/white background, plastic strip handle, and specular highlights.
    """
    h, w = balanced_bgr.shape[:2]
    if strip_roi and all(k in strip_roi for k in ("x", "y", "w", "h")):
        rx1, ry1, rx2, ry2 = _norm_box_to_px(strip_roi, w, h)
        manual_roi = True
    else:
        # Search central 84% of frame to avoid border artifacts
        rx1, ry1 = int(w * 0.08), int(h * 0.06)
        rx2, ry2 = int(w * 0.92), int(h * 0.94)
        manual_roi = False

    sub_bgr = balanced_bgr[ry1:ry2, rx1:rx2]
    sub_rgb = cv2.cvtColor(sub_bgr, cv2.COLOR_BGR2RGB)
    sub_hsv = cv2.cvtColor(sub_bgr, cv2.COLOR_BGR2HSV)
    sub_lab = cv2.cvtColor(sub_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)

    # OpenCV 8-bit LAB centers a,b at 128
    chroma = np.hypot(sub_lab[:, :, 1] - 128.0, sub_lab[:, :, 2] - 128.0)
    sat = sub_hsv[:, :, 1]
    val = sub_hsv[:, :, 2]

    not_glare = ~((val > 246) & (sat < 22))
    not_deep_shadow = val > 28
    chromatic_mask = ((sat >= 36) | (chroma >= 14.0)) & not_glare & not_deep_shadow

    mask_u8 = (chromatic_mask.astype(np.uint8)) * 255
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    mask_u8 = cv2.morphologyEx(mask_u8, cv2.MORPH_OPEN, kernel)
    mask_u8 = cv2.morphologyEx(mask_u8, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(mask_u8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    sub_area = max(1, (rx2 - rx1) * (ry2 - ry1))

    chosen_pixels: Optional[np.ndarray] = None
    pad_box = (rx1, ry1, rx2, ry2)
    pad_found = False

    if contours:
        sub_h, sub_w = sub_bgr.shape[:2]
        white_shaft_mask = (sat < 42) & (val >= 165) & (val <= 250)
        best_score = 0.0
        best_cnt = None
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < max(25.0, sub_area * 0.0012):
                continue
            x, y, cw, ch = cv2.boundingRect(cnt)
            aspect = max(cw, ch) / max(1.0, min(cw, ch))
            if aspect > 6.5:  # Skip thin lines/edges
                continue
            cnt_mask = np.zeros_like(mask_u8)
            cv2.drawContours(cnt_mask, [cnt], -1, 255, -1)
            mean_c = float(np.mean(chroma[cnt_mask > 0]))
            mean_s = float(np.mean(sat[cnt_mask > 0]))

            # Compactness bonus: indicator pads are square or short rectangles (aspect 1.0..2.2)
            compact_factor = 1.6 if aspect <= 2.2 else (1.0 / (aspect - 1.2))

            # Border penalty in auto-detect mode: hands/fingers enter from the frame boundary
            touches_border = (x <= 4) or (y <= 4) or (x + cw >= sub_w - 4) or (y + ch >= sub_h - 4)
            border_factor = 0.06 if (touches_border and not manual_roi) else 1.0

            # White strip shaft adjacency bonus: reagent pads sit directly on a white paper/plastic strip
            pad_margin = max(6, int(min(cw, ch) * 0.35))
            nx1, ny1 = max(0, x - pad_margin), max(0, y - pad_margin)
            nx2, ny2 = min(sub_w, x + cw + pad_margin), min(sub_h, y + ch + pad_margin)
            neighborhood_white = float(np.mean(white_shaft_mask[ny1:ny2, nx1:nx2]))
            shaft_bonus = 2.4 if neighborhood_white >= 0.08 else 1.0

            score = (area**0.45) * (mean_c + 0.35 * mean_s) * compact_factor * border_factor * shaft_bonus
            if score > best_score:
                best_score = score
                best_cnt = cnt

        if best_cnt is not None:
            x, y, cw, ch = cv2.boundingRect(best_cnt)
            cnt_mask = np.zeros_like(mask_u8)
            cv2.drawContours(cnt_mask, [best_cnt], -1, 255, -1)
            valid = (cnt_mask > 0) & not_glare & not_deep_shadow
            if int(np.count_nonzero(valid)) >= 16:
                chosen_pixels = sub_rgb[valid]
                pad_box = (rx1 + x, ry1 + y, rx1 + x + cw, ry1 + y + ch)
                pad_found = True

    # Fallback ONLY if user explicitly drew a tight manual box on a very pale neutral pad (e.g. Nitrite 0 mg/L cream pad)
    if chosen_pixels is None and manual_roi:
        inner_x1 = rx1 + int((rx2 - rx1) * 0.15)
        inner_y1 = ry1 + int((ry2 - ry1) * 0.15)
        inner_x2 = max(inner_x1 + 2, rx2 - int((rx2 - rx1) * 0.15))
        inner_y2 = max(inner_y1 + 2, ry2 - int((ry2 - ry1) * 0.15))
        inner_rgb = cv2.cvtColor(balanced_bgr[inner_y1:inner_y2, inner_x1:inner_x2], cv2.COLOR_BGR2RGB)
        inner_hsv = cv2.cvtColor(balanced_bgr[inner_y1:inner_y2, inner_x1:inner_x2], cv2.COLOR_BGR2HSV)
        valid_inner = ~((inner_hsv[:, :, 2] > 248) & (inner_hsv[:, :, 1] < 16))
        if int(np.count_nonzero(valid_inner)) >= 9:
            chosen_pixels = inner_rgb[valid_inner]
            pad_box = (inner_x1, inner_y1, inner_x2, inner_y2)
            pad_found = True

    if chosen_pixels is None or len(chosen_pixels) == 0:
        return {"pad_found": False, "pad_box_px": pad_box}

    med = np.median(chosen_pixels.reshape(-1, 3), axis=0)
    r, g, b = int(round(med[0])), int(round(med[1])), int(round(med[2]))
    return {
        "pad_found": pad_found,
        "pad_box_px": pad_box,
        "rgb": (r, g, b),
        "hex": rgb_to_hex(r, g, b),
        "hsv": rgb_to_hsv_deg(r, g, b),
        "lab": rgb_to_lab(r, g, b),
        "pixel_count": int(len(chosen_pixels)),
    }


def match_swatches_ciede2000(
    sample_lab: tuple[float, float, float],
    swatches: list[dict[str, Any]],
    indicator_category: str,
    parameter_filter: str = "pH",
) -> dict[str, Any]:
    candidates = [s for s in swatches if s.get("parameter_name", "pH") == parameter_filter] or swatches
    ranked = []
    for sw in candidates:
        sw_lab = (float(sw["lab_l"]), float(sw["lab_a"]), float(sw["lab_b"]))
        de = ciede2000(sample_lab, sw_lab)
        ranked.append((de, sw))
    ranked.sort(key=lambda item: item[0])

    best_de, best_sw = ranked[0]
    second_de, second_sw = ranked[1] if len(ranked) > 1 else (99.0, best_sw)
    margin = round(second_de - best_de, 3)

    # Custom yellow-base paper rule: NEVER extrapolate outside calibrated swatches!
    if indicator_category == "custom_yellow" and best_de > 14.5:
        return {
            "out_of_calibrated_range": True,
            "nearest_swatch": best_sw,
            "delta_e_2000": best_de,
            "second_delta_e_2000": second_de,
            "estimated_value": None,
            "estimated_range": "Ngoài vùng đã hiệu chuẩn thực nghiệm",
            "confidence_level": "uncalibrated_region",
        }

    # Continuous weighted estimate ONLY when the 2nd swatch is genuinely close to the 1st (ambiguous mid-point)
    val1 = float(best_sw["numeric_value"])
    val2 = float(second_sw["numeric_value"])
    if (
        indicator_category in ("ph", "natural")
        and abs(val1 - val2) <= 1.5
        and best_de > 2.2
        and second_de < best_de * 1.85
    ):
        w1 = 1.0 / max(0.25, best_de**2)
        w2 = 1.0 / max(0.25, second_de**2)
        est_val = round((val1 * w1 + val2 * w2) / (w1 + w2), 2)
    else:
        est_val = round(val1, 2)

    if best_de <= 5.0 and margin >= 1.5:
        conf = "high"
    elif best_de <= 13.5:
        conf = "medium"
    elif best_de <= 23.0:
        conf = "low"
    else:
        conf = "very_low"

    return {
        "out_of_calibrated_range": False,
        "nearest_swatch": best_sw,
        "second_swatch": second_sw,
        "delta_e_2000": best_de,
        "second_delta_e_2000": second_de,
        "margin_delta_e": margin,
        "estimated_value": est_val,
        "estimated_range": best_sw["range_label"],
        "confidence_level": conf,
    }


def analyze_water_strip_image(
    image_path: Path,
    processed_output_path: Path,
    swatches: list[dict[str, Any]],
    indicator_category: str = "ph",
    strip_roi: Optional[dict[str, float]] = None,
    white_ref_roi: Optional[dict[str, float]] = None,
    multi_pad_rois: Optional[list[dict[str, Any]]] = None,
) -> dict[str, Any]:
    raw_bytes = np.fromfile(str(image_path), dtype=np.uint8)
    bgr = cv2.imdecode(raw_bytes, cv2.IMREAD_COLOR)
    if bgr is None:
        raise ValueError("Không thể giải mã tệp hình ảnh.")

    h, w = bgr.shape[:2]
    balanced_bgr, wb_info = apply_white_balance(bgr, white_ref_roi=white_ref_roi)

    if strip_roi and all(k in strip_roi for k in ("x", "y", "w", "h")):
        qx1, qy1, qx2, qy2 = _norm_box_to_px(strip_roi, w, h)
        roi_for_quality = balanced_bgr[qy1:qy2, qx1:qx2]
    else:
        roi_for_quality = balanced_bgr

    quality = evaluate_image_quality(bgr, roi_for_quality)
    annotated = balanced_bgr.copy()

    if wb_info.get("wb_box_px"):
        wx1, wy1, wx2, wy2 = wb_info["wb_box_px"]
        cv2.rectangle(annotated, (wx1, wy1), (wx2, wy2), (255, 220, 0), 2)
        cv2.putText(annotated, "WB Ref", (wx1, max(18, wy1 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 220, 0), 2)

    if not quality["accepted"]:
        ok, enc = cv2.imencode(".jpg", annotated, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
        if ok:
            processed_output_path.write_bytes(enc.tobytes())
        reasons_vi = []
        if "LOW_LIGHT" in quality["flags"]:
            reasons_vi.append("Ảnh quá thiếu sáng (độ sáng thấp).")
        if "SEVERE_GLARE" in quality["flags"]:
            reasons_vi.append("Ảnh bị lóa phản quang mạnh che mất màu thật của giấy thử.")
        if "BLURRY_IMAGE" in quality["flags"]:
            reasons_vi.append("Ảnh bị nhòe hoặc mất nét.")
        return {
            "quality_status": "rejected",
            "quality": quality,
            "white_balance": wb_info,
            "rejection_reason_vi": " ".join(reasons_vi) + " Hệ thống từ chối kết luận để đảm bảo tính khoa học. Vui lòng chụp lại nơi đủ ánh sáng tự nhiên, giữ chắc tay và đặt cạnh giấy trắng.",
            "rejection_reason_en": "Image rejected due to insufficient optical quality (low light, glare, or blur). Please retake in steady daylight next to a white reference sheet.",
        }

    pad_info = extract_reagent_pad_color(balanced_bgr, strip_roi=strip_roi)
    if not pad_info.get("pad_found"):
        ok, enc = cv2.imencode(".jpg", annotated, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
        if ok:
            processed_output_path.write_bytes(enc.tobytes())
        return {
            "quality_status": "rejected",
            "quality": {**quality, "accepted": False, "flags": quality["flags"] + ["NO_STRIP_PAD_DETECTED"]},
            "white_balance": wb_info,
            "rejection_reason_vi": "Không xác định được vùng màu giấy chỉ thị rõ ràng (hoặc ảnh chỉ có nền trắng/xám). Vui lòng đưa giấy thử vào khung hướng dẫn hoặc khoanh vùng ô màu bằng tay.",
            "rejection_reason_en": "Could not detect a distinct indicator reagent pad. Please place the test strip inside the guide frame or manually select the pad ROI.",
        }

    px1, py1, px2, py2 = pad_info["pad_box_px"]
    cv2.rectangle(annotated, (px1, py1), (px2, py2), (34, 197, 94), 3)
    cv2.putText(
        annotated,
        f"ROI {pad_info['hex']}",
        (px1, max(22, py1 - 8)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (20, 160, 70),
        2,
    )

    match = match_swatches_ciede2000(
        sample_lab=pad_info["lab"],
        swatches=swatches,
        indicator_category=indicator_category,
        parameter_filter="pH",
    )

    # Multi-pad processing for 5-in-1 multi-parameter test strips
    multi_results = []
    if multi_pad_rois:
        for idx, mroi in enumerate(multi_pad_rois):
            param_name = mroi.get("parameter_name", "pH")
            mp = extract_reagent_pad_color(balanced_bgr, strip_roi=mroi)
            if mp.get("pad_found"):
                mx1, my1, mx2, my2 = mp["pad_box_px"]
                cv2.rectangle(annotated, (mx1, my1), (mx2, my2), (0, 159, 227), 2)
                mm = match_swatches_ciede2000(mp["lab"], swatches, indicator_category, parameter_filter=param_name)
                multi_results.append(
                    {
                        "pad_index": idx + 1,
                        "parameter_name": param_name,
                        "hex": mp["hex"],
                        "estimated_value": mm["estimated_value"],
                        "range_label": mm["estimated_range"],
                        "delta_e_2000": mm["delta_e_2000"],
                    }
                )

    ok, enc = cv2.imencode(".jpg", annotated, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
    if ok:
        processed_output_path.write_bytes(enc.tobytes())

    sw = match["nearest_swatch"]
    est_ph = match["estimated_value"]
    de00 = match["delta_e_2000"]

    if match.get("out_of_calibrated_range"):
        exp_vi = (
            f"Màu trích xuất {pad_info['hex']} có độ sai khác màu ΔE00 = {de00} vượt ngưỡng hiệu chuẩn thực nghiệm của giấy chỉ thị tự chế nền vàng. "
            "Hệ thống tuân thủ nguyên tắc khoa học: không tự suy diễn mức pH chưa được giáo viên hiệu chuẩn."
        )
        exp_en = (
            f"Extracted color {pad_info['hex']} (ΔE00 = {de00}) lies outside teacher-calibrated levels for this custom yellow-base strip. "
            "System strictly abstains from extrapolating uncalibrated pH ranges."
        )
    else:
        exp_vi = (
            f"Vùng đệm giấy chỉ thị có mã màu sau cân bằng trắng là {pad_info['hex']} "
            f"(CIE L*a*b* = {pad_info['lab'][0]}, {pad_info['lab'][1]}, {pad_info['lab'][2]}), "
            f"khớp gần nhất với mẫu chuẩn '{sw['range_label']} – {sw['environment_vi']}' (ΔE00 = {de00}, pH ước lượng ≈ {est_ph}). "
            "Kết quả nhận diện màu là kết quả sàng lọc hoặc ước lượng phục vụ học tập, không thay thế kiểm nghiệm chất lượng nước chuyên nghiệp và không dùng để kết luận nước uống được."
        )
        exp_en = (
            f"White-balanced reagent pad color {pad_info['hex']} "
            f"(CIE L*a*b* = {pad_info['lab'][0]}, {pad_info['lab'][1]}, {pad_info['lab'][2]}) "
            f"matches reference swatch '{sw['range_label']} – {sw['environment_en']}' (ΔE00 = {de00}, estimated pH ≈ {est_ph}). "
            "Colorimetric results are for educational screening only, do not replace certified water laboratory testing, and do not prove potability."
        )

    retest_vi = (
        "Đặt giấy thử trên nền trắng không bóng lóa dưới ánh sáng ban ngày, chụp vuông góc ngay sau đúng thời gian chờ của nhà sản xuất và đối chiếu thêm bằng bút đo pH điện cực nếu cần độ chính xác cao."
    )

    return {
        "quality_status": "accepted",
        "quality": quality,
        "white_balance": wb_info,
        "pad": pad_info,
        "match": match,
        "multi_pad_results": multi_results,
        "scientific_explanation_vi": exp_vi,
        "scientific_explanation_en": exp_en,
        "retest_guidance_vi": retest_vi,
    }
