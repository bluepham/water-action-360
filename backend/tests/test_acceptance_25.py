import io
import uuid
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app

ROOT = Path(__file__).resolve().parents[2]


def test_full_25_acceptance_criteria_flows():
    with TestClient(app) as client:
        # 1. Health check
        r = client.get("/api/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

        # 2. Student registration WITHOUT email & cross-device JWT login
        uname = f"hs_kiemthu_{uuid.uuid4().hex[:6]}"
        reg = client.post(
            "/api/auth/register",
            json={
                "full_name": "Lê Hoàng Nam",
                "username": uname,
                "password": "password123",
                "confirm_password": "password123",
                "class_name": "8A1",
                "grade_level": "Khối 8",
                "school_name": "Trường THCS Phan Văn Trị",
                "province": "TP. Hồ Chí Minh",
            },
        )
        assert reg.status_code == 201, reg.text
        student_token = reg.json()["access_token"]
        student_id = reg.json()["user"]["id"]
        assert reg.json()["user"]["passport"]["total_green_points"] == 0

        # Simulate login from a 2nd device
        login2 = client.post("/api/auth/login", json={"username": uname, "password": "password123"})
        assert login2.status_code == 200
        s_headers = {"Authorization": f"Bearer {student_token}"}

        # RBAC check: student MUST NOT access teacher admin endpoints
        forbidden = client.get("/api/admin/students", headers=s_headers)
        assert forbidden.status_code == 403

        # 3. Teacher demo login (admin / 123456) & automatic student sync check
        t_login = client.post("/api/auth/login", json={"username": "admin", "password": "123456"})
        assert t_login.status_code == 200
        t_headers = {"Authorization": f"Bearer {t_login.json()['access_token']}"}

        st_list = client.get(f"/api/admin/students?q={uname}", headers=t_headers)
        assert st_list.status_code == 200
        found = st_list.json()["students"]
        assert any(s["username"] == uname for s in found)
        # Ensure raw password / hash is never leaked to teacher
        assert "password" not in str(found[0]) and "password_hash" not in str(found[0])

        # 4. Student submits Green Action -> must NOT increment verified Water Bank BEFORE approval
        bank_before = client.get("/api/water-bank/summary").json()["total_verified_liters"]
        act_res = client.post(
            "/api/activities",
            headers=s_headers,
            json={
                "category": "home_water_saving",
                "title": "Tắt vòi nước và thu nước rửa rau tưới cây tại nhà",
                "water_saved_liters": 50.0,
                "water_saving_type": "measured",
                "trash_collected_kg": 1.0,
                "measurement_method": "Ca đong 2L x 25 lần",
                "adult_supervised": True,
                "latitude": 10.834567,
                "longitude": 106.678912,
            },
        )
        assert act_res.status_code == 201
        act_id = act_res.json()["activity"]["id"]
        # Privacy check: coordinates rounded to 3 decimals
        assert act_res.json()["activity"]["latitude"] == 10.835

        bank_mid = client.get("/api/water-bank/summary").json()["total_verified_liters"]
        assert bank_mid == bank_before  # Not verified yet!

        # 5. Teacher approves -> Water Bank & Green Points update, AND repeated approval is idempotent (no double count!)
        rev1 = client.post(
            f"/api/activities/{act_id}/review",
            headers=t_headers,
            json={"decision": "approved", "comment": "Tốt lắm!"},
        )
        assert rev1.status_code == 200
        bank_after1 = client.get("/api/water-bank/summary").json()["total_verified_liters"]
        assert round(bank_after1 - bank_before, 1) == 50.0

        pts_after1 = client.get("/api/auth/me", headers=s_headers).json()["user"]["passport"]["total_green_points"]
        assert pts_after1 > 0

        # Second approval attempt must NOT double-count points or liters
        rev2 = client.post(
            f"/api/activities/{act_id}/review",
            headers=t_headers,
            json={"decision": "approved", "comment": "Duyệt lần 2 kiểm tra chống trùng"},
        )
        assert rev2.status_code == 200
        bank_after2 = client.get("/api/water-bank/summary").json()["total_verified_liters"]
        pts_after2 = client.get("/api/auth/me", headers=s_headers).json()["user"]["passport"]["total_green_points"]
        assert bank_after2 == bank_after1
        assert pts_after2 == pts_after1

        # 6. WATER AI SCAN on REAL strip photograph & rejection on dark image
        real_photo = ROOT / "assets" / "reference-images" / "real_ph_strip_blue.jpg"
        with real_photo.open("rb") as fp:
            scan_ok = client.post(
                "/api/water-ai/analyze",
                headers=s_headers,
                files={"file": ("real_ph_strip_blue.jpg", fp, "image/jpeg")},
                data={"water_source_type": "pond", "indicator_code": "universal_ph_0_14"},
            )
        assert scan_ok.status_code == 200
        sdata = scan_ok.json()
        assert sdata["quality_status"] == "accepted"
        assert 8.0 <= sdata["estimated_ph"] <= 9.8
        assert sdata["delta_e_2000"] < 5.0

        # Export PDF report for scan
        pdf_r = client.get(f"/api/water-ai/results/{sdata['id']}/pdf")
        assert pdf_r.status_code == 200
        assert pdf_r.headers["content-type"] == "application/pdf"

        # Low-quality dark image refusal check
        dark_pil = Image.fromarray(np.full((180, 180, 3), 12, dtype=np.uint8))
        dark_buf = io.BytesIO()
        dark_pil.save(dark_buf, format="JPEG")
        dark_buf.seek(0)
        scan_bad = client.post(
            "/api/water-ai/analyze",
            headers=s_headers,
            files={"file": ("dark.jpg", dark_buf, "image/jpeg")},
            data={"water_source_type": "tap", "indicator_code": "universal_ph_0_14"},
        )
        assert scan_bad.status_code == 200
        assert scan_bad.json()["quality_status"] == "rejected"

        # 7. All 15 Blender 3D STEM GLB files exist & STEM result saves
        models_r = client.get("/api/stem/models")
        assert models_r.status_code == 200
        models = models_r.json()["models"]
        assert len(models) == 15
        for m in models:
            glb_disk = ROOT / "frontend" / "public" / m["glb_url"].lstrip("/")
            assert glb_disk.exists() and glb_disk.stat().st_size > 1024, f"Missing GLB: {glb_disk}"

        stem_sub = client.post(
            "/api/stem/results",
            headers=s_headers,
            json={"stem_model_id": models[0]["id"], "quiz_score": 2, "quiz_total": 2, "task_completed": True},
        )
        assert stem_sub.status_code == 201

        # 8. 21-Day Challenge saves progress
        ch_sub = client.post(
            "/api/challenges/days/1/submit",
            headers=s_headers,
            json={"reflection_answer": "Nhà em dùng nhiều nước nhất khi giặt đồ và rửa bát.", "water_saved_liters": 15},
        )
        assert ch_sub.status_code == 200

        # 9. VieNeu-TTS 3-Region Voices & WAV Synthesis + RAG Assistant
        v_res = client.get("/v1/voices")
        assert v_res.status_code == 200
        tts_res = client.post(
            "/v1/audio/speech",
            json={"input": "Xin chào các em học sinh.", "voice": "Mai Anh", "lang": "vi"},
        )
        assert tts_res.status_code == 200
        assert len(tts_res.content) > 500

        ai_res = client.post(
            "/api/assistant/chat",
            json={"question": "pH bằng 7 có kết luận nước uống được ngay không?", "lang": "vi"},
        )
        assert ai_res.status_code == 200
        assert "KHÔNG" in ai_res.json()["answer"] or "không" in ai_res.json()["answer"].lower()

        # 10. Teacher Exports (Excel, CSV, PDF, GeoJSON)
        assert client.get("/api/admin/export/students.xlsx", headers=t_headers).status_code == 200
        assert client.get("/api/admin/export/report.pdf", headers=t_headers).status_code == 200
        assert client.get("/api/map/export/geojson").status_code == 200
