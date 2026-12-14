"""
CIE LAB Colorimetry & CIEDE2000 (Delta E 2000) Scientific Implementation
Used by both AI Water Vision (OpenCV pipeline) and Calibration Profile Builder.
Follows Sharma, Wu, Dalal (2005) CIEDE2000 specification under CIE D65 standard illuminant.
"""
from __future__ import annotations
import math


def hex_to_rgb(hex_str: str) -> tuple[int, int, int]:
    h = hex_str.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{max(0, min(255, int(r))):02X}{max(0, min(255, int(g))):02X}{max(0, min(255, int(b))):02X}"


def rgb_to_hsv_deg(r: int, g: int, b: int) -> tuple[float, float, float]:
    rf, gf, bf = r / 255.0, g / 255.0, b / 255.0
    mx = max(rf, gf, bf)
    mn = min(rf, gf, bf)
    diff = mx - mn
    if diff == 0:
        h = 0.0
    elif mx == rf:
        h = (60 * ((gf - bf) / diff) + 360) % 360
    elif mx == gf:
        h = (60 * ((bf - rf) / diff) + 120) % 360
    else:
        h = (60 * ((rf - gf) / diff) + 240) % 360
    s = 0.0 if mx == 0 else (diff / mx) * 100.0
    v = mx * 100.0
    return round(h, 1), round(s, 1), round(v, 1)


def rgb_to_lab(r: int, g: int, b: int) -> tuple[float, float, float]:
    """Converts sRGB (0..255) -> linear RGB -> CIE XYZ (D65) -> CIE L*a*b*."""
    def linearize(c: float) -> float:
        c = max(0.0, min(1.0, c / 255.0))
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    rl, gl, bl = linearize(r), linearize(g), linearize(b)

    # sRGB to XYZ (D65 reference white: Xn=0.95047, Yn=1.00000, Zn=1.08883)
    x = (rl * 0.4124564 + gl * 0.3575761 + bl * 0.1804375) / 0.95047
    y = (rl * 0.2126729 + gl * 0.7151522 + bl * 0.0721750) / 1.00000
    z = (rl * 0.0193339 + gl * 0.1191920 + bl * 0.9503041) / 1.08883

    def f(t: float) -> float:
        delta = 6.0 / 29.0
        return t ** (1.0 / 3.0) if t > delta**3 else (t / (3 * delta**2)) + (4.0 / 29.0)

    fx, fy, fz = f(x), f(y), f(z)
    l_star = 116.0 * fy - 16.0
    a_star = 500.0 * (fx - fy)
    b_star = 200.0 * (fy - fz)
    return round(l_star, 3), round(a_star, 3), round(b_star, 3)


def ciede2000(lab1: tuple[float, float, float], lab2: tuple[float, float, float]) -> float:
    """Exact CIEDE2000 (Delta E 2000) perceptual color difference."""
    L1, a1, b1 = lab1
    L2, a2, b2 = lab2

    C1 = math.hypot(a1, b1)
    C2 = math.hypot(a2, b2)
    C_bar = (C1 + C2) / 2.0
    C_bar7 = C_bar**7
    G = 0.5 * (1.0 - math.sqrt(C_bar7 / (C_bar7 + 25.0**7)))

    a1p = (1.0 + G) * a1
    a2p = (1.0 + G) * a2
    C1p = math.hypot(a1p, b1)
    C2p = math.hypot(a2p, b2)

    def hue_deg(ap: float, b_val: float) -> float:
        if ap == 0.0 and b_val == 0.0:
            return 0.0
        ang = math.degrees(math.atan2(b_val, ap))
        return ang + 360.0 if ang < 0.0 else ang

    h1p = hue_deg(a1p, b1)
    h2p = hue_deg(a2p, b2)

    dLp = L2 - L1
    dCp = C2p - C1p

    if C1p * C2p == 0.0:
        dhp = 0.0
    else:
        diff = h2p - h1p
        if abs(diff) <= 180.0:
            dhp = diff
        elif diff > 180.0:
            dhp = diff - 360.0
        else:
            dhp = diff + 360.0

    dHp = 2.0 * math.sqrt(C1p * C2p) * math.sin(math.radians(dhp / 2.0))

    Lp_bar = (L1 + L2) / 2.0
    Cp_bar = (C1p + C2p) / 2.0

    if C1p * C2p == 0.0:
        hp_bar = h1p + h2p
    else:
        if abs(h1p - h2p) <= 180.0:
            hp_bar = (h1p + h2p) / 2.0
        elif (h1p + h2p) < 360.0:
            hp_bar = (h1p + h2p + 360.0) / 2.0
        else:
            hp_bar = (h1p + h2p - 360.0) / 2.0

    T = (
        1.0
        - 0.17 * math.cos(math.radians(hp_bar - 30.0))
        + 0.24 * math.cos(math.radians(2.0 * hp_bar))
        + 0.32 * math.cos(math.radians(3.0 * hp_bar + 6.0))
        - 0.20 * math.cos(math.radians(4.0 * hp_bar - 63.0))
    )

    d_theta = 30.0 * math.exp(-(((hp_bar - 275.0) / 25.0) ** 2))
    Cp_bar7 = Cp_bar**7
    RC = 2.0 * math.sqrt(Cp_bar7 / (Cp_bar7 + 25.0**7))
    SL = 1.0 + (0.015 * ((Lp_bar - 50.0) ** 2)) / math.sqrt(20.0 + ((Lp_bar - 50.0) ** 2))
    SC = 1.0 + 0.045 * Cp_bar
    SH = 1.0 + 0.015 * Cp_bar * T
    RT = -math.sin(math.radians(2.0 * d_theta)) * RC

    term_L = dLp / SL
    term_C = dCp / SC
    term_H = dHp / SH
    de00 = math.sqrt(term_L**2 + term_C**2 + term_H**2 + RT * term_C * term_H)
    return round(de00, 3)
