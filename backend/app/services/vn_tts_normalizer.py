"""
Vietnamese Scientific & Educational Speech Text Normalizer for VieNeu-TTS
Ensures chemical formulas, units, math symbols, biology loanwords, and STEM acronyms
are spoken naturally, accurately, and smoothly in Vietnamese across Northern, Central,
and Southern voices, so audio timing matches displayed subtitles and Vietnamese mouth visemes 100%.
"""
from __future__ import annotations
import re

VN_REPLACEMENTS: list[tuple[str, str]] = [
    (r"\bCVA\s*Bot\b", "Xi Vi Ê Bót"),
    (r"\bWATER\s*ACTION\s*360\b", "Qua Tơ Ác Sừn ba sáu mươi"),
    (r"\bWATER\s*AI\s*SCAN\b", "Qua Tơ Ê Ai Sờ Ken"),
    (r"\bPASS-360\b", "Pát ba sáu mươi"),
    # Multi-word & Biology/STEM English loanwords appearing inside Vietnamese narration
    (r"First-Flush\s*Diverter", "phớt phờ lớt đi vơ tơ"),
    (r"\bOne\s*Health\b", "Oăn Heo"),
    (r"\bRoot\s*hairs?\b", "rút he"),
    (r"\bAerator\b", "e rây tơ"),
    (r"\bXylem\b", "zai lem"),
    (r"\bPhloem\b", "phờ lô em"),
    (r"\bStomata\b", "sờ tô ma ta"),
    (r"\bNephron\b", "nê phờ rôn"),
    (r"\bHomeostasis\b", "hô mê ô sờ ta xít"),
    (r"\bKratky\b", "Cờ rát ki"),
    (r"\bAnthocyanin\b", "An thô xi a nin"),
    (r"\bVon\s*Kries\b", "Von Cờ rít"),
    (r"\bE\.?\s*coli\b", "E cô li"),
    (r"\bColiform\b", "Cô li phom"),
    (r"\bOsmosis\b", "ót mô xít"),
    (r"\bTranspiration\b", "tran sờ pi rây sừn"),
    (r"\bHydroponics\b", "hai đờ rô pô ních"),
    # Chemical formulas & colorimetric symbols
    (r"H₂O|H2O", "hát hai ô"),
    (r"CO₂|CO2", "xê ô hai"),
    (r"NO₂⁻|NO2-", "ni trít"),
    (r"NO₃⁻|NO3-", "ni trát"),
    (r"PO₄³⁻|PO4", "phốt phát"),
    (r"O₂\b|O2\b", "ô xy"),
    (r"Cl₂\b", "cờ lo"),
    (r"H⁺|H\+", "hát cộng"),
    (r"OH⁻|OH-", "ô hát trừ"),
    (r"Na⁺", "na tri cộng"),
    (r"K⁺", "ka li cộng"),
    (r"ΔE00|ΔE\s*2000|CIEDE2000", "đen ta e hai nghìn"),
    (r"CIE\s*L\*a\*b\*|CIE\s*LAB", "xi i e láp"),
    (r"pH\s*[≈~]\s*(\d+[.,]?\d*)", r"pê hát xấp xỉ \1"),
    (r"pH\s*=\s*(\d+[.,]?\d*)", r"pê hát bằng \1"),
    (r"\bpH\b", "pê hát"),
    (r"\bDO\b", "đê ô"),
    (r"\bNTU\b", "en tê u"),
    (r"\bTDS\b", "tê đê ét"),
    (r"\bEC\b", "e xê"),
    (r"\bIPA\b", "ai pi ê"),
    (r"\bSTEM\b", "sờ tem"),
    (r"\bAI\b", "ê ai"),
    (r"\bQR\b", "quy a"),
    (r"\b3D\b", "ba đê"),
    (r"\bPET\b", "pê e tê"),
    (r"\bPVC\b", "pê vê xê"),
    (r"\bGPS\b", "gi pi ét"),
    (r"\bGIS\b", "gi ai ét"),
    # Units
    (r"m²|m2\b", "mét vuông"),
    (r"m³|m3\b", "mét khối"),
    (r"cm²", "xen ti mét vuông"),
    (r"L/phút", "lít trên phút"),
    (r"L/giờ", "lít trên giờ"),
    (r"L/ngày", "lít trên ngày"),
    (r"m³/ngày", "mét khối trên ngày"),
    (r"mg/L", "mi li gam trên lít"),
    (r"\bmL\b", "mi li lít"),
    (r"\bmm\b", "mi li mét"),
    (r"\bcm\b", "xen ti mét"),
    (r"\bkg\b", "ki lô gam"),
    (r"°C", " độ xê"),
    # Numbers, ranges & comparison operators
    (r"(\d+[.,]?\d*)\s*[–-]\s*(\d+[.,]?\d*)\s*%", r"\1 đến \2 phần trăm"),
    (r"(\d+[.,]?\d*)\s*[–-]\s*(\d+[.,]?\d*)", r"\1 đến \2"),
    (r"(\d+)\.000\b", r"\1 nghìn"),
    (r"(\d+)\.([1-9])00\b", r"\1 nghìn \2 trăm"),
    (r"(\d+)\.(\d{3})\b", r"\1 nghìn \2"),
    (r"(\d+)[.,](\d+)", r"\1 phẩy \2"),
    (r"%", " phần trăm"),
    (r"<\s*(\d+)", r"nhỏ hơn \1"),
    (r">\s*(\d+)", r"lớn hơn \1"),
    (r"=\s*(\d+)", r"bằng \1"),
    (r"×", " nhân "),
    (r"≈|~", " xấp xỉ "),
    (r"≥", " lớn hơn hoặc bằng "),
    (r"≤", " nhỏ hơn hoặc bằng "),
]


def normalize_vietnamese_tts_text(text: str) -> str:
    out = text.strip()
    # Strip markdown bold/italic markers or emoji symbols that confuse phoneme duration
    out = re.sub(r"[*_#`]+", "", out)
    out = re.sub(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", " ", out)
    # Replace parentheses cleanly into gentle spaces before replacement rules
    out = out.replace("(", ", ").replace(")", ", ")
    for pattern, repl in VN_REPLACEMENTS:
        case_sensitive = any(tok in pattern for tok in ("pH", "DO", "EC", "AI"))
        out = re.sub(pattern, repl, out, flags=0 if case_sensitive else re.IGNORECASE)
    # Replace remaining slash alternatives (after L/phút, mg/L, etc. are already normalized)
    out = out.replace("/", " hoặc ")
    out = re.sub(r"\s*,\s*,+", ",", out)
    out = re.sub(r"\s+", " ", out).strip()
    return out
