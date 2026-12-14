"""Re-exports WATER AI SCAN colorimetry & OpenCV strip vision modules for standalone research scripts."""
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.colorimetry import ciede2000, hex_to_rgb, rgb_to_hex, rgb_to_hsv_deg, rgb_to_lab  # noqa: E402,F401
from app.services.water_vision import analyze_water_strip_image, apply_white_balance, evaluate_image_quality, extract_reagent_pad_color  # noqa: E402,F401
