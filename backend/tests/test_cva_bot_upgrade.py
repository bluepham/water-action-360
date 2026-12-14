import uuid
from pathlib import Path
from fastapi.testclient import TestClient

from app.main import app

ROOT = Path(__file__).resolve().parents[2]


def test_cva_bot_full_operational_pipeline():
    with TestClient(app) as client:
        # 1. Verify 8 episodes, 24 missions, 6 GLB badges & 2 GLB mascots exist
        hub = client.get("/api/cva-bot/hub")
        assert hub.status_code == 200
        hdata = hub.json()
        assert len(hdata["episodes"]) == 8
        assert len(hdata["missions"]) == 24
        assert len(hdata["six_badges"]) == 6

        for b in hdata["six_badges"]:
            glb_file = ROOT / "frontend" / "public" / b["glb_url"].lstrip("/")
            assert glb_file.exists() and glb_file.stat().st_size > 1024, f"Missing badge GLB: {glb_file}"

        for mascot_key in ("nam", "nu"):
            m_glb = ROOT / "frontend" / "public" / hdata["mascots"][mascot_key]["glb_url"].lstrip("/")
            assert m_glb.exists() and m_glb.stat().st_size > 1024, f"Missing mascot GLB: {m_glb}"

        # 2. Verify 60 Bilingual Bio-Water Knowledge Cards with IPA
        cards_r = client.get("/api/cva-bot/knowledge-cards")
        assert cards_r.status_code == 200
        assert cards_r.json()["total"] >= 60

        # 3. Register student -> Read Comic -> Submit Mission -> Teacher Reviews -> Water Bank & 3D Badges unlock!
        uname = f"cvabot_hs_{uuid.uuid4().hex[:6]}"
        reg = client.post(
            "/api/auth/register",
            json={
                "full_name": "Nguyễn Minh An",
                "username": uname,
                "password": "password123",
                "confirm_password": "password123",
                "class_name": "8A1",
                "grade_level": "Khối 8",
                "school_name": "Trường THCS Chu Văn An",
                "province": "Hà Nội",
            },
        )
        assert reg.status_code == 201
        s_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

        t_login = client.post("/api/auth/login", json={"username": "admin", "password": "123456"})
        assert t_login.status_code == 200
        t_headers = {"Authorization": f"Bearer {t_login.json()['access_token']}"}

        # Complete Episode 1 Comic & Film (+30 pts -> unlocks Explorer 3D Badge!)
        assert client.post("/api/cva-bot/episodes/1/progress", headers=s_headers, json={"step": "comic"}).status_code == 200
        assert client.post("/api/cva-bot/episodes/1/progress", headers=s_headers, json={"step": "film"}).status_code == 200

        # Submit Mission #4 (Leak inspection, 55L saved) -> must NOT enter Water Bank until Teacher approves
        bank_before = client.get("/api/water-bank/summary").json()["total_verified_liters"]
        m_id = hdata["missions"][3]["id"]
        sub_r = client.post(
            f"/api/cva-bot/missions/{m_id}/submit",
            headers=s_headers,
            json={"report_text": "Khảo sát 10 vòi nước lớp học, khóa sửa 1 vòi rỉ giọt.", "water_saved_liters": 55.0},
        )
        assert sub_r.status_code == 201
        assert client.get("/api/water-bank/summary").json()["total_verified_liters"] == bank_before

        # Teacher lists pending CVA submissions & approves
        pending_list = client.get("/api/cva-bot/admin/submissions?status=pending", headers=t_headers).json()["submissions"]
        my_sub = next(s for s in pending_list if s["student_name"] == "Nguyễn Minh An")

        rev = client.post(
            f"/api/cva-bot/admin/submissions/{my_sub['id']}/review",
            headers=t_headers,
            json={"decision": "approved", "teacher_feedback": "Tốt lắm!"},
        )
        assert rev.status_code == 200
        bank_after = client.get("/api/water-bank/summary").json()["total_verified_liters"]
        assert round(bank_after - bank_before, 1) == 55.0

        # Re-approval idempotency check
        client.post(
            f"/api/cva-bot/admin/submissions/{my_sub['id']}/review",
            headers=t_headers,
            json={"decision": "approved", "teacher_feedback": "Duyệt lại"},
        )
        assert client.get("/api/water-bank/summary").json()["total_verified_liters"] == bank_after

        # Check student's unlocked CVA Bot 3D GLB Badges (Explorer & Water Hero unlocked!)
        hub_after = client.get("/api/cva-bot/hub", headers=s_headers).json()
        earned_codes = {b["code"] for b in hub_after["six_badges"] if b["earned"]}
        assert "cva_explorer" in earned_codes
        assert "cva_water_hero" in earned_codes


def test_vietnamese_scientific_tts_normalizer():
    from app.services.vn_tts_normalizer import normalize_vietnamese_tts_text

    s1 = normalize_vietnamese_tts_text(
        "Bức xạ Mặt Trời làm phân tử H₂O và CO₂ ở pH ≈ 7 (mạch gỗ Xylem, khí khổng Stomata) lưu lượng 10 L/phút."
    )
    assert "hát hai ô" in s1
    assert "xê ô hai" in s1
    assert "pê hát xấp xỉ 7" in s1
    assert "zai lem" in s1
    assert "sờ tô ma ta" in s1
    assert "lít trên phút" in s1

    s2 = normalize_vietnamese_tts_text("Áp dụng công thức STEM: 30 mm × 200 m² × 0.85 = 5.100 Lít, giảm 35–45%!")
    assert "30 mi li mét" in s2
    assert "nhân 200 mét vuông" in s2
    assert "0 phẩy 85" in s2
    assert "5 nghìn 1 trăm" in s2
    assert "35 đến 45 phần trăm" in s2

