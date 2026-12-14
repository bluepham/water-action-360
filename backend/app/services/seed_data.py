import json
import uuid
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.models.entities import (
    Activity,
    Badge,
    CalibrationColor,
    CalibrationProfile,
    Challenge,
    ChallengeDay,
    Classroom,
    CommunityPost,
    IndicatorType,
    LearningResource,
    MapMarker,
    School,
    StemModel,
    StudentProfile,
    SystemSetting,
    TeacherProfile,
    User,
    WaterTransaction,
)
from app.services.colorimetry import hex_to_rgb, rgb_to_lab


def _add_swatch(db: Session, profile_id: int, param: str, val: float, rng: str, env_vi: str, env_en: str, hex_c: str):
    r, g, b = hex_to_rgb(hex_c)
    l_s, a_s, b_s = rgb_to_lab(r, g, b)
    db.add(
        CalibrationColor(
            profile_id=profile_id,
            parameter_name=param,
            numeric_value=val,
            range_label=rng,
            environment_vi=env_vi,
            environment_en=env_en,
            hex_color=hex_c.upper(),
            r=r,
            g=g,
            b=b,
            lab_l=l_s,
            lab_a=a_s,
            lab_b=b_s,
        )
    )


def seed_initial_data(db: Session) -> None:
    # 1. Schools & Classrooms
    if db.query(School).count() == 0:
        s1 = School(
            code="THCS-PVT-HCM",
            name="Trường THCS Phan Văn Trị",
            province="TP. Hồ Chí Minh",
            district="Gò Vấp",
            latitude=10.832,
            longitude=106.678,
        )
        s2 = School(
            code="THCS-CVA-HN",
            name="Trường THCS Chu Văn An",
            province="Hà Nội",
            district="Tây Hồ",
            latitude=21.043,
            longitude=105.833,
        )
        s3 = School(
            code="THPT-LQD-DN",
            name="Trường THPT Chuyên Lê Quý Đôn",
            province="Đà Nẵng",
            district="Sơn Trà",
            latitude=16.074,
            longitude=108.229,
        )
        db.add_all([s1, s2, s3])
        db.flush()

        c1 = Classroom(school_id=s1.id, code="PVT-8A1", name="8A1", grade_level="Khối 8", water_goal_liters=6000.0)
        c2 = Classroom(school_id=s1.id, code="PVT-9A2", name="9A2", grade_level="Khối 9", water_goal_liters=7500.0)
        c3 = Classroom(school_id=s2.id, code="CVA-7A3", name="7A3", grade_level="Khối 7", water_goal_liters=5000.0)
        c4 = Classroom(school_id=s3.id, code="LQD-10A1", name="10A1", grade_level="Khối 10", water_goal_liters=8000.0)
        db.add_all([c1, c2, c3, c4])
        db.flush()

    first_school = db.query(School).first()
    first_class = db.query(Classroom).first()

    # 2. Demo Admin Teacher Account (ONLY when DEMO_MODE=True)
    admin_user = db.query(User).filter(User.username == settings.DEMO_ADMIN_USERNAME).first()
    if admin_user and "Minh Châu" in (admin_user.full_name or ""):
        admin_user.full_name = "Cô Nguyễn Thị Hoa"
        db.flush()
    if not admin_user and settings.DEMO_MODE:
        admin_user = User(
            username=settings.DEMO_ADMIN_USERNAME,
            password_hash=hash_password(settings.DEMO_ADMIN_PASSWORD),
            full_name="Cô Nguyễn Thị Hoa",
            role="admin",
            preferred_lang="vi",
            preferred_voice="Mai Anh",
            is_active=True,
            must_change_password=(settings.APP_ENV == "production"),
        )
        db.add(admin_user)
        db.flush()
        db.add(
            TeacherProfile(
                user_id=admin_user.id,
                school_id=first_school.id if first_school else None,
                subject="Khoa học Tự nhiên & Giáo dục STEM",
                title="Giáo viên chủ nhiệm Dự án WATER ACTION 360",
                province="TP. Hồ Chí Minh",
            )
        )
        db.flush()

    # Create 2 sample verified student profiles so community rankings & feed have authentic baseline entries
    demo_student = db.query(User).filter(User.username == "minhkhoi_8a1").first()
    if not demo_student and first_school and first_class:
        demo_student = User(
            username="minhkhoi_8a1",
            password_hash=hash_password("stem2026"),
            full_name="Trần Minh Khôi",
            role="student",
            preferred_lang="vi",
            preferred_voice="Minh Đức",
            is_active=True,
        )
        db.add(demo_student)
        db.flush()
        db.add(
            StudentProfile(
                user_id=demo_student.id,
                school_id=first_school.id,
                classroom_id=first_class.id,
                class_name=first_class.name,
                grade_level=first_class.grade_level,
                school_name=first_school.name,
                province=first_school.province,
                school_code=first_school.code,
                total_green_points=285,
                current_level="Nhà khám phá xanh",
                completed_activities_count=3,
                streak_days=5,
                passport_code="WA360-PASS-MK8A1",
            )
        )
        db.flush()

    # 3. Indicator Types & Separate Calibration Profiles (Section VI.4 & VI.5)
    if db.query(IndicatorType).count() == 0:
        indicators_spec = [
            {
                "code": "universal_ph_0_14",
                "name_vi": "Giấy chỉ thị pH vạn năng (0 – 14)",
                "name_en": "Universal pH Indicator Strip (0 – 14)",
                "cat": "ph",
                "wait": 15,
                "custom": False,
                "params": ["pH"],
                "desc_vi": "Thang đo đầy đủ pH 0–14 cho học tập và sàng lọc mẫu nước sinh hoạt, nước mưa, sông hồ.",
                "desc_en": "Full pH 0–14 screening strip for tap, rain, pond, and river water education.",
                "ver": "UNI-PH14-2026.1",
                "illustrative": False,
                "swatches": [
                    ("pH", 1.0, "pH 0 – 1", "Axit rất mạnh", "Very Strong Acid", "#D61F2C"),
                    ("pH", 2.0, "pH 2", "Axit mạnh", "Strong Acid", "#E8432E"),
                    ("pH", 3.0, "pH 3", "Axit", "Acidic", "#F26822"),
                    ("pH", 4.0, "pH 4", "Axit trung bình", "Moderately Acidic", "#F7941D"),
                    ("pH", 5.0, "pH 5", "Axit nhẹ", "Weakly Acidic", "#FBC02D"),
                    ("pH", 6.0, "pH 6", "Hơi axit", "Slightly Acidic", "#E6D229"),
                    ("pH", 7.0, "pH 7", "Trung tính", "Neutral", "#6DBE45"),
                    ("pH", 8.0, "pH 8", "Gần trung tính / Kiềm rất nhẹ", "Near Neutral / Mild Alkaline", "#289E6A"),
                    ("pH", 9.0, "pH 9", "Kiềm nhẹ", "Weakly Alkaline", "#1488C8"),
                    ("pH", 10.0, "pH 10", "Kiềm trung bình", "Moderately Alkaline", "#265AA6"),
                    ("pH", 11.0, "pH 11", "Kiềm", "Alkaline", "#4B3B96"),
                    ("pH", 12.0, "pH 12", "Kiềm mạnh", "Strong Alkaline", "#6A2C91"),
                    ("pH", 13.5, "pH 13 – 14", "Kiềm rất mạnh", "Very Strong Alkaline", "#4A186B"),
                ],
            },
            {
                "code": "normax_ph_1_14",
                "name_vi": "Giấy cuộn đo pH 1–14 chuẩn phòng Lab (NORMAX)",
                "name_en": "Laboratory Roll pH 1–14 Paper (NORMAX)",
                "cat": "ph",
                "wait": 15,
                "custom": False,
                "params": ["pH"],
                "desc_vi": "Bảng màu chuẩn hiệu chỉnh theo cuộn giấy chỉ thị phòng thí nghiệm pH 1–14.",
                "desc_en": "Calibrated color wheel profile for laboratory roll universal pH 1–14 paper.",
                "ver": "NORMAX-NX30114R-V1",
                "illustrative": False,
                "swatches": [
                    ("pH", 1.5, "pH 1 – 2", "Axit mạnh", "Strong Acid", "#C22E58"),
                    ("pH", 3.5, "pH 3 – 4", "Axit", "Acidic", "#E47328"),
                    ("pH", 5.5, "pH 5 – 6", "Axit nhẹ", "Slightly Acidic", "#E9B924"),
                    ("pH", 7.0, "pH 7", "Trung tính", "Neutral", "#9DA338"),
                    ("pH", 8.0, "pH 8", "Gần trung tính", "Near Neutral", "#528250"),
                    ("pH", 9.5, "pH 9 – 10", "Kiềm nhẹ", "Weakly Alkaline", "#385D48"),
                    ("pH", 12.0, "pH 11 – 14", "Kiềm mạnh", "Strong Alkaline", "#6A3E76"),
                ],
            },
            {
                "code": "litmus_purple",
                "name_vi": "Giấy quỳ tím (Phân biệt Axit / Trung tính / Bazơ)",
                "name_en": "Purple Litmus Paper (Acid / Neutral / Base)",
                "cat": "litmus",
                "wait": 10,
                "custom": False,
                "params": ["pH"],
                "desc_vi": "Chỉ dùng phân loại định tính môi trường axit (hóa đỏ), trung tính (giữ tím) và bazơ (hóa xanh).",
                "desc_en": "Qualitative acid/neutral/base classification only (Red = Acid, Purple = Neutral, Blue = Base).",
                "ver": "LITMUS-STD-2026",
                "illustrative": False,
                "swatches": [
                    ("pH", 3.5, "pH < 5.0 (Hóa đỏ)", "Môi trường Axit", "Acidic Medium", "#DF3B57"),
                    ("pH", 7.0, "pH 5.5 – 8.0 (Tím)", "Gần trung tính", "Neutral Medium", "#8E6BB0"),
                    ("pH", 10.0, "pH > 8.3 (Hóa xanh)", "Môi trường Bazơ (Kiềm)", "Alkaline / Basic Medium", "#2F78C4"),
                ],
            },
            {
                "code": "red_cabbage",
                "name_vi": "Chất chỉ thị tự nhiên từ Bắp cải tím (Anthocyanin)",
                "name_en": "Natural Red Cabbage Extract (Anthocyanin)",
                "cat": "natural",
                "wait": 30,
                "custom": False,
                "params": ["pH"],
                "desc_vi": "Sắc tố anthocyanin đổi màu liên tục: Đỏ (axit mạnh) → Hồng → Tím (trung tính) → Xanh lam → Lục vàng (kiềm mạnh).",
                "desc_en": "Anthocyanin pigment transitions from Red (acid) -> Purple (neutral) -> Blue-Teal -> Yellow-Green (strong base).",
                "ver": "NAT-CABBAGE-2026",
                "illustrative": False,
                "swatches": [
                    ("pH", 2.0, "pH 1 – 2", "Axit mạnh (Đỏ tươi)", "Strong Acid (Bright Red)", "#D82246"),
                    ("pH", 4.0, "pH 3 – 5", "Axit nhẹ (Hồng tím)", "Weak Acid (Pink-Violet)", "#C85296"),
                    ("pH", 7.0, "pH 6 – 7", "Trung tính (Tím)", "Neutral (Violet)", "#7A489D"),
                    ("pH", 8.5, "pH 8 – 9", "Kiềm nhẹ (Xanh lam)", "Mild Base (Blue)", "#2D6EB4"),
                    ("pH", 10.5, "pH 10 – 11", "Kiềm (Xanh ngọc lục)", "Alkaline (Teal-Green)", "#2B997B"),
                    ("pH", 12.5, "pH 12 – 14", "Kiềm mạnh (Vàng lục)", "Strong Base (Yellow-Green)", "#B8C434"),
                ],
            },
            {
                "code": "butterfly_pea",
                "name_vi": "Chất chỉ thị từ Hoa đậu biếc (Clitoria ternatea)",
                "name_en": "Butterfly Pea Flower Indicator",
                "cat": "natural",
                "wait": 30,
                "custom": False,
                "params": ["pH"],
                "desc_vi": "Dịch chiết hoa đậu biếc: Tím hồng trong axit chanh/giấm, xanh biếc ở nước trung tính, xanh lá trong môi trường kiềm.",
                "desc_en": "Butterfly pea extract: Magenta-purple in acid, deep cobalt blue at neutral pH, emerald green in base.",
                "ver": "NAT-PEA-2026",
                "illustrative": False,
                "swatches": [
                    ("pH", 3.0, "pH 2 – 4", "Axit (Đỏ tím / Hồng sen)", "Acidic (Magenta-Purple)", "#B82E8A"),
                    ("pH", 5.5, "pH 5 – 6", "Axit nhẹ (Tím lam)", "Slightly Acidic (Indigo)", "#5C3FA3"),
                    ("pH", 7.0, "pH 7", "Trung tính (Xanh biếc)", "Neutral (Deep Blue)", "#1E5BB8"),
                    ("pH", 9.0, "pH 8 – 10", "Kiềm nhẹ (Xanh lam lục)", "Weak Base (Cyan-Teal)", "#188C8A"),
                    ("pH", 11.5, "pH 11 – 13", "Kiềm mạnh (Xanh lục)", "Strong Base (Green)", "#3A9D4E"),
                ],
            },
            {
                "code": "multi_strip_5in1",
                "name_vi": "Que thử nước đa chỉ tiêu chuyên dụng (5 ô màu)",
                "name_en": "5-in-1 Multi-Parameter Water Test Strip",
                "cat": "multi",
                "wait": 30,
                "custom": False,
                "params": ["pH", "Alkalinity_mgL", "Hardness_mgL", "Nitrite_mgL", "FreeChlorine_mgL"],
                "desc_vi": "Chỉ phân tích Clo, Nitrit, Độ cứng, Độ kiềm khi sử dụng đúng que thử đa chỉ tiêu 5 ô tương ứng.",
                "desc_en": "Analyzes pH, Total Alkalinity, Hardness, Nitrite, and Free Chlorine ONLY with matching 5-pad reagent strips.",
                "ver": "MULTI-5PAD-2026",
                "illustrative": False,
                "swatches": [
                    ("pH", 6.2, "pH 6.2", "Hơi axit", "Slightly Acidic", "#F2B632"),
                    ("pH", 7.2, "pH 7.2", "Trung tính ổn định", "Optimal Neutral", "#E87A3D"),
                    ("pH", 8.4, "pH 8.4", "Kiềm nhẹ", "Weakly Alkaline", "#C9335A"),
                    ("Nitrite_mgL", 0.0, "NO2- ~ 0 mg/L", "Không phát hiện Nitrit", "No Nitrite Detected", "#F5F2EB"),
                    ("Nitrite_mgL", 1.0, "NO2- ~ 1.0 mg/L", "Cảnh báo có Nitrit", "Elevated Nitrite", "#F2A6C2"),
                    ("FreeChlorine_mgL", 0.5, "Cl2 ~ 0.5 mg/L", "Clo dư mức sinh hoạt", "Normal Residual Chlorine", "#D4E8B6"),
                    ("Hardness_mgL", 120.0, "GH ~ 120 mg/L", "Nước cứng trung bình", "Moderate Hardness", "#4E9A7E"),
                ],
            },
            {
                "code": "custom_yellow_paper",
                "name_vi": "Giấy chỉ thị tự chế nền vàng (Giáo viên hiệu chuẩn)",
                "name_en": "Custom Yellow-Base Indicator Paper (Teacher Calibrated)",
                "cat": "custom_yellow",
                "wait": 20,
                "custom": True,
                "params": ["pH"],
                "desc_vi": "Chế độ chuyên biệt cho giấy chỉ thị tự chế có màu vàng ban đầu (nghệ/giấy tẩm). Chỉ đối chiếu các mức pH đã được giáo viên hiệu chuẩn thực nghiệm, tuyệt đối không tự suy diễn ngoài vùng chuẩn.",
                "desc_en": "Dedicated mode for homemade yellow-base indicator strips (e.g., turmeric). Matches strictly against teacher-calibrated levels without extrapolating uncalibrated pH ranges.",
                "ver": "CUSTOM-YELLOW-EXP-V1",
                "illustrative": False,
                "swatches": [
                    ("pH", 4.0, "pH 4.0 (Đã hiệu chuẩn)", "Axit - Giữ vàng sáng", "Calibrated Acid - Bright Yellow", "#F4D028"),
                    ("pH", 7.0, "pH 7.0 (Đã hiệu chuẩn)", "Trung tính - Vàng đậm", "Calibrated Neutral - Deep Yellow", "#E5B822"),
                    ("pH", 9.5, "pH 9.5 (Đã hiệu chuẩn)", "Kiềm nhẹ - Cam đất", "Calibrated Mild Base - Amber-Orange", "#D66B22"),
                    ("pH", 11.5, "pH 11.5 (Đã hiệu chuẩn)", "Kiềm mạnh - Đỏ nâu", "Calibrated Base - Brick Red", "#A82A1E"),
                ],
            },
        ]

        for spec in indicators_spec:
            ind = IndicatorType(
                code=spec["code"],
                name_vi=spec["name_vi"],
                name_en=spec["name_en"],
                category=spec["cat"],
                description_vi=spec["desc_vi"],
                description_en=spec["desc_en"],
                read_wait_seconds=spec["wait"],
                requires_custom_calibration=spec["custom"],
                supported_parameters_json=json.dumps(spec["params"]),
            )
            db.add(ind)
            db.flush()
            prof = CalibrationProfile(
                indicator_type_id=ind.id,
                version_code=spec["ver"],
                name=f"{spec['name_vi']} [{spec['ver']}]",
                is_active=True,
                is_illustrative=spec["illustrative"],
                created_by=admin_user.id if admin_user else None,
            )
            db.add(prof)
            db.flush()
            for param, val, rng, evi, een, hx in spec["swatches"]:
                _add_swatch(db, prof.id, param, val, rng, evi, een, hx)
        db.flush()

    # 4. 20+ 3D Badges (Section XI)
    if db.query(Badge).count() == 0:
        badges_data = [
            ("golden_drop", "Giọt nước vàng", "Golden Water Drop", "Khởi đầu hành trình bảo vệ nguồn nước", "Started the water protection journey", "droplet", "#F59E0B", "points", 15),
            ("water_saver", "Nhà tiết kiệm nước", "Water Saver", "Tiết kiệm xác minh từ 100 lít nước trở lên", "Saved at least 100 verified liters of water", "shield", "#009FE3", "water_liters", 100),
            ("reuse_expert", "Chuyên gia tái sử dụng", "Water Reuse Expert", "Tiết kiệm và tái sử dụng đạt 300 lít nước", "Saved and reused 300 liters of water", "recycle", "#0DA6A6", "water_liters", 300),
            ("river_guardian", "Người bảo vệ dòng sông", "River Guardian", "Hoàn thành 3 hoạt động xanh thực tế được duyệt", "Completed 3 verified green actions", "wave", "#0756A5", "activities", 3),
            ("young_scientist", "Nhà khoa học trẻ", "Young Water Scientist", "Phân tích thành công mẫu nước đầu tiên tại Phòng AI", "Analyzed first water sample in AI Water Lab", "flask", "#22A447", "scan_count", 1),
            ("stem_creator", "Nhà sáng tạo STEM", "STEM Innovator", "Hoàn thành thực hành 2 mô phỏng STEM 3D", "Completed 2 interactive 3D STEM simulations", "cube", "#7C3AED", "stem_count", 2),
            ("env_surveyor", "Nhà khảo sát môi trường", "Environmental Surveyor", "Đạt 200 điểm xanh từ khảo sát và bảo vệ nước", "Reached 200 Green Points", "compass", "#0D9488", "points", 200),
            ("community_ambassador", "Đại sứ cộng đồng", "Community Ambassador", "Đạt 500 điểm xanh lan tỏa cộng đồng", "Reached 500 Green Points", "globe", "#0284C7", "points", 500),
            ("streak_7_days", "Hoàn thành 7 ngày", "7-Day Challenge Finisher", "Hoàn thành tuần đầu tiên Thử thách 21 ngày", "Completed 7 days of the 21-Day Challenge", "medal", "#10B981", "challenge_days", 7),
            ("streak_14_days", "Hoàn thành 14 ngày", "14-Day Challenge Finisher", "Hoàn thành 14 ngày Thử thách bảo vệ nước", "Completed 14 days of the 21-Day Challenge", "medal", "#0EA5E9", "challenge_days", 14),
            ("streak_21_days", "Hoàn thành 21 ngày", "21-Day Master Champion", "Chinh phục trọn vẹn 21 ngày thói quen xanh", "Completed all 21 days of the Water Challenge", "trophy", "#F59E0B", "challenge_days", 21),
            ("rain_harvester", "Kỹ sư thu nước mưa", "Rainwater Engineer", "Đạt 600 lít nước trong Ngân hàng giọt nước", "Accumulated 600 verified liters in Water Bank", "cloud", "#38BDF8", "water_liters", 600),
            ("leak_detective", "Thám tử chống rò rỉ", "Leak Detective", "Hoàn thành 5 hoạt động xanh được giáo viên duyệt", "Completed 5 verified green actions", "wrench", "#F97316", "activities", 5),
            ("ph_master", "Chuyên gia chỉ thị màu", "Colorimetry Master", "Thực hiện 5 phép phân tích mẫu nước hợp chuẩn", "Completed 5 valid AI water strip analyses", "palette", "#EC4899", "scan_count", 5),
            ("stem_architect", "Kiến trúc sư STEM 3D", "3D STEM Architect", "Thực hành 5 mô hình phòng thí nghiệm 3D", "Completed 5 interactive 3D STEM labs", "cpu", "#6366F1", "stem_count", 5),
            ("stem_grandmaster", "Quán quân phòng Lab 3D", "3D Lab Grandmaster", "Khám phá và đánh giá 10 mô hình STEM 3D", "Mastered 10 interactive 3D STEM models", "star", "#8B5CF6", "stem_count", 10),
            ("clean_shore_hero", "Hiệp sĩ bờ sông sạch", "Clean Shoreline Hero", "Hoàn thành 8 hoạt động bảo vệ môi trường nước", "Completed 8 verified water actions", "leaf", "#16A34A", "activities", 8),
            ("thousand_liters", "Ngân hàng 1.000 Lít", "1,000-Liter Milestone", "Đóng góp 1.000 lít nước tiết kiệm đã xác minh", "Contributed 1,000 verified liters of saved water", "droplet", "#0369A1", "water_liters", 1000),
            ("water_leader", "Thủ lĩnh nguồn nước", "Water Action Leader", "Chạm mốc 1.500 điểm Hộ chiếu hành động xanh", "Reached 1,500 Green Passport Points", "crown", "#EAB308", "points", 1500),
            ("teacher_commendation", "Sao sáng kiến xanh", "Green Innovation Star", "Huy hiệu khen thưởng đặc biệt từ Giáo viên", "Special commendation awarded by Teacher", "award", "#EF4444", "manual", 1),
        ]
        for code, nvi, nen, dvi, den, shp, col, ctype, thresh in badges_data:
            db.add(
                Badge(
                    code=code,
                    name_vi=nvi,
                    name_en=nen,
                    description_vi=dvi,
                    description_en=den,
                    icon_shape=shp,
                    color_hex=col,
                    criteria_type=ctype,
                    criteria_threshold=thresh,
                )
            )
        db.flush()

    # 5. 21-Day Challenge (Exact 21 days from Section IX)
    if db.query(Challenge).count() == 0:
        ch = Challenge(
            code="WATER-21-DAYS",
            title_vi="Thử thách 21 Ngày Hình Thành Thói Quen Bảo Vệ Nguồn Nước",
            title_en="21-Day Water Protection & Conservation Habit Challenge",
            description_vi="Mỗi ngày một hành động STEM thực tế tại gia đình, trường học và cộng đồng để hình thành thói quen bền vững.",
            description_en="One practical STEM water action every day at home, school, and community to build lasting eco-habits.",
            total_days=21,
            min_days_for_certificate=21,
            is_active=True,
        )
        db.add(ch)
        db.flush()

        days_spec = [
            (1, "Tìm hiểu lượng nước sử dụng trong gia đình", "Audit Household Water Usage", "Đọc đồng hồ nước hoặc liệt kê các thiết bị dùng nước trong nhà trong 1 ngày.", "Read your water meter or list daily water-using fixtures at home.", "Ghi lại 3 hoạt động tiêu thụ nhiều nước nhất trong gia đình em.", "Record the top 3 water-consuming activities in your household.", "Hoạt động nào trong gia đình em đang dùng nhiều nước nhất và vì sao?", "Which activity in your home uses the most water and why?"),
            (2, "Tắt vòi nước khi đánh răng", "Turn Off the Tap While Brushing", "Một vòi nước mở liên tục chảy khoảng 6 lít/phút. Tắt vòi trong 2 phút chải răng giúp tiết kiệm ~12 lít mỗi lần.", "A running tap flows ~6 L/min. Turning it off while brushing saves ~12 L per session.", "Thực hành dùng cốc nước và tắt vòi khi đánh răng sáng – tối.", "Use a cup and turn off the faucet while brushing morning and night.", "Em ước tính gia đình mình tiết kiệm được bao nhiêu lít nước hôm nay?", "How many liters did your family save today by turning off the tap?"),
            (3, "Kiểm tra vòi nước bị rò rỉ", "Inspect Faucets & Pipes for Leaks", "Một vòi nhỏ giọt 1 giọt/giây có thể làm thất thoát hơn 17–20 lít nước sạch mỗi ngày.", "A faucet dripping once per second wastes 17–20 liters of clean water daily.", "Quan sát toàn bộ vòi nước, bồn cầu tại nhà hoặc lớp học và báo người lớn sửa nếu rỉ nước.", "Inspect faucets and toilets at home or school and report leaks to an adult.", "Em đã kiểm tra bao nhiêu vòi nước và phát hiện tình trạng gì?", "How many faucets did you inspect and what did you find?"),
            (4, "Đo lượng nước sử dụng trong một hoạt động", "Measure Water Volume in One Daily Task", "Dùng ca đong hoặc tính Lưu lượng (L/phút) × Thời gian (phút) khi rửa rau hoặc rửa tay.", "Use a measuring pitcher or compute Flow Rate (L/min) × Duration (min) during dish/vegetable washing.", "Đo thực tế thể tích nước trước và sau khi áp dụng cách rửa tiết kiệm.", "Measure actual water volume before and after applying water-saving rinsing.", "Số liệu đo thực tế của em chênh lệch bao nhiêu lít?", "What was the measured liter difference before vs. after?"),
            (5, "Tìm hiểu cách tái sử dụng nước phù hợp", "Learn Safe Greywater Reuse Practices", "Nước vo gạo hoặc nước rửa rau lần cuối (không xà phòng hóa chất mạnh) rất tốt để tưới cây.", "Rice-rinse water or final vegetable-rinse water (free of harsh soap) is great for watering plants.", "Thu lại ít nhất 1 chậu nước vo gạo/rửa rau sạch để tái sử dụng.", "Collect at least one basin of clean vegetable/rice rinse water for reuse.", "Loại nước nào an toàn để tưới cây và loại nào KHÔNG nên tái sử dụng?", "Which rinse water is safe for plants and which should NOT be reused?"),
            (6, "Tưới cây tiết kiệm nước", "Water Plants Efficiently", "Tưới vào sáng sớm hoặc chiều mát giảm bay hơi; tưới nhỏ giọt sát gốc tiết kiệm 40–60% nước.", "Watering early morning/evening reduces evaporation; drip watering saves 40–60% water.", "Tưới cây tại nhà hoặc bồn hoa lớp học bằng bình tưới nhỏ giọt hoặc nước tái sử dụng.", "Water plants using reused water or a targeted drip bottle.", "Em tưới vào khung giờ nào và tiết kiệm khoảng bao nhiêu lít?", "What time did you water the plants and how many liters were saved?"),
            (7, "Tổng kết tuần đầu tiên", "Week 1 Water Habit Review", "Nhìn lại 6 ngày thay đổi thói quen sử dụng nước tại gia đình.", "Review your first 6 days of household water conservation habits.", "Tổng hợp tổng số lít nước em đã tiết kiệm trong Tuần 1.", "Sum up the total liters of water you conserved in Week 1.", "Thói quen nào trong tuần 1 em thấy dễ duy trì nhất?", "Which Week 1 habit was easiest for you to maintain?"),
            (8, "Tìm hiểu nguồn nước địa phương", "Explore Local Water Sources", "Tìm hiểu sông, kênh, hồ hoặc nhà máy cấp nước sạch phục vụ khu vực trường và nơi em ở.", "Identify the rivers, canals, lakes, or waterworks supplying your neighborhood.", "Tra cứu tên nguồn nước mặt gần trường trên Bản đồ xanh 360.", "Locate a nearby surface water body on Green Map 360.", "Nguồn nước sinh hoạt nơi em sống đến từ đâu và đang gặp nguy cơ gì?", "Where does your local water come from and what risks does it face?"),
            (9, "Tìm hiểu các loại chất chỉ thị màu", "Study pH & Color Indicators", "Khám phá nguyên lý đổi màu của giấy pH vạn năng, giấy quỳ tím, bắp cải tím và hoa đậu biếc.", "Learn how universal pH paper, litmus, red cabbage, and butterfly pea change color with pH.", "Xem bảng đối chiếu màu trong Phòng thí nghiệm AI.", "Explore the interactive color calibration tables in WATER AI SCAN.", "Vì sao chỉ số pH=7 chưa đủ để kết luận nước uống được trực tiếp?", "Why is pH=7 alone NOT enough to conclude water is safe to drink?"),
            (10, "Kiểm tra mẫu nước bằng giấy thử dưới sự hướng dẫn", "Guided Water Strip Test", "Nhúng giấy chỉ thị pH vào mẫu nước máy hoặc nước mưa có sự hướng dẫn của giáo viên/phụ huynh.", "Dip a pH indicator strip in tap or rainwater under teacher/parent supervision.", "Chụp ảnh giấy thử trên nền đủ sáng và phân tích bằng WATER AI SCAN.", "Capture the strip in good lighting and analyze it with WATER AI SCAN.", "Khoảng pH ước lượng và mức độ sai khác màu ΔE00 mẫu của em là bao nhiêu?", "What estimated pH range and ΔE00 value did your sample show?"),
            (11, "Ghi nhận một điểm khảo sát trên bản đồ xanh", "Log a Survey Point on Green Map", "Kết nối dữ liệu thực địa lên Bản đồ xanh 360 (vị trí làm tròn bảo mật).", "Contribute a field observation to Green Map 360 (privacy-rounded GPS).", "Tạo 1 điểm khảo sát nguồn nước hoặc điểm xanh quanh trường/khu phố an toàn.", "Add one water survey or green action marker in a safe area.", "Tình trạng môi trường quanh điểm khảo sát của em như thế nào?", "How would you describe the environmental condition at your survey spot?"),
            (12, "Thu gom rác tại khu vực an toàn", "Safe Litter Collection Near Waterways", "Thu gom vỏ chai nhựa, túi nilon tại sân trường hoặc công viên khô ráo, an toàn có người lớn giám sát.", "Collect plastic bottles and litter in a dry, safe park/schoolyard with adult supervision.", "Phân loại và cân/ước lượng khối lượng rác nhựa ngăn không cho trôi xuống cống thoát nước.", "Sort and weigh litter prevented from entering storm drains.", "Loại rác nào xuất hiện nhiều nhất trong buổi thu gom của em?", "What type of litter was most common during your cleanup?"),
            (13, "Thiết kế thông điệp bảo vệ nguồn nước", "Design a Water Protection Message", "Một thông điệp trực quan đặt cạnh bồn rửa tay nhắc nhở cả lớp tắt kỹ vòi nước.", "A visual reminder next to washbasins encourages everyone to close taps tightly.", "Vẽ hoặc thiết kế 1 poster/nhãn nhắc tiết kiệm nước cho lớp học hoặc gia đình.", "Create a water-saving sign or poster for your classroom or home sink.", "Thông điệp ngắn gọn em tâm đắc nhất là gì?", "What is your favorite short water-saving slogan?"),
            (14, "Tổng kết tuần thứ hai", "Week 2 Scientific Exploration Review", "Tổng kết kỹ năng khảo sát nguồn nước, chỉ thị pH và bảo vệ cảnh quan.", "Summarize your water testing, pH indicator, and field survey discoveries.", "Kiểm tra tiến độ Hộ chiếu hành động xanh sau 2 tuần.", "Check your Green Action Passport progress after two weeks.", "Điều thú vị nhất em học được từ thí nghiệm chỉ thị màu là gì?", "What was the most surprising insight from your pH indicator test?"),
            (15, "Tìm hiểu hệ thống thu gom nước mưa", "Explore Rainwater Harvesting Systems", "Công thức V (Lít) = Lượng mưa (mm) × Diện tích mái (m²) × Hệ số thu gom.", "Formula: V (L) = Rainfall (mm) × Roof Area (m²) × Runoff Coefficient.", "Mở Mô hình 3D số 01 và tính lượng nước mưa mái trường có thể thu được.", "Open 3D STEM Model 01 and calculate potential rainwater harvest.", "Bộ phận 'tách nước mưa đầu mùa' có vai trò khoa học gì?", "What is the scientific purpose of a first-flush diverter?"),
            (16, "Thực hành mô phỏng lọc nước 3D", "Practice 3D Multi-Layer Water Filtration", "Tìm hiểu vai trò cơ học và hấp phụ của sỏi, cát thạch anh và than hoạt tính.", "Understand mechanical straining and adsorption across gravel, sand, and activated carbon.", "Tháo lắp và điều chỉnh chiều dày các lớp vật liệu trong Mô hình 3D số 02.", "Adjust layer thicknesses and run filtration in 3D STEM Model 02.", "Vì sao nước trong sau cột lọc cát – than vẫn cần khử trùng trước khi uống?", "Why does clear water from a sand-carbon filter still require disinfection before drinking?"),
            (17, "Thiết kế sản phẩm STEM", "Prototype a Practical STEM Water Device", "Vận dụng vật liệu tái chế (chai nhựa, ống dẫn nhỏ giọt, cảm biến) tạo mô hình thực tế.", "Use recycled bottles, drip tubing, or sensors to build a physical water-saving device.", "Phác thảo hoặc lắp ráp 1 bộ tưới nhỏ giọt / cột lọc mini / phễu thu nước mưa.", "Build or sketch a mini drip irrigator, filter column, or rain collector.", "Sản phẩm STEM của em giải quyết vấn đề thực tế nào?", "What real-world problem does your STEM prototype solve?"),
            (18, "Chia sẻ sáng kiến với cộng đồng", "Share Your Initiative with Green Community", "Lan tỏa mô hình hoặc mẹo tiết kiệm nước để các bạn cùng lớp học hỏi.", "Inspire classmates by sharing your STEM prototype or water-saving tip.", "Đăng 1 bài chia sẻ vào Cộng đồng xanh của lớp.", "Publish a post in the Green Community feed.", "Em nhận được góp ý hoặc ý tưởng mở rộng nào từ thầy cô, bạn bè?", "What feedback or improvement idea did you receive?"),
            (19, "Thực hiện hoạt động xanh cùng gia đình", "Family Green Water Action Day", "Kết nối bố mẹ, anh chị cùng tham gia kiểm tra đồng hồ nước và tưới cây tiết kiệm.", "Engage family members in checking water meters and reusing rinse water.", "Cùng gia đình thực hiện 1 hành động tiết kiệm nước và ghi nhận kết quả.", "Complete a joint family water-saving action and record the liters saved.", "Gia đình em phản hồi thế nào khi cùng tham gia thử thách?", "How did your family respond to joining the water challenge?"),
            (20, "Đánh giá sự thay đổi thói quen", "Evaluate Your 20-Day Habit Transformation", "Đối chiếu thói quen dùng nước của bản thân ngày hôm nay so với Ngày 01.", "Compare your daily water habits today against Day 01.", "Tự đánh giá 3 thói quen bảo vệ nước em đã duy trì tự giác mỗi ngày.", "List 3 water-saving habits that have now become automatic for you.", "Thói quen nào em cam kết tiếp tục giữ vững sau thử thách?", "Which habit do you commit to keeping permanently?"),
            (21, "Hoàn thành báo cáo hành động xanh", "Complete Your Green Action Final Report", "Tổng hợp minh chứng định lượng cho Hộ chiếu xanh và nhận Chứng nhận điện tử.", "Compile your quantitative impact and unlock your verifiable e-Certificate.", "Hoàn thành tổng kết 21 ngày để hệ thống cấp Giấy chứng nhận QR.", "Submit your Day 21 summary to earn your QR-verifiable Certificate.", "Em muốn đề xuất dự án STEM bảo vệ nguồn nước nào tiếp theo cho trường mình?", "What next school-wide STEM water project would you propose?"),
        ]

        for dnum, tvi, ten, gvi, gen, kvi, ken, qvi, qen in days_spec:
            db.add(
                ChallengeDay(
                    challenge_id=ch.id,
                    day_number=dnum,
                    title_vi=tvi,
                    title_en=ten,
                    guide_vi=gvi,
                    guide_en=gen,
                    task_vi=kvi,
                    task_en=ken,
                    reflection_question_vi=qvi,
                    reflection_question_en=qen,
                    reward_points=20 if dnum in (7, 14, 21) else 15,
                )
            )
        db.flush()

    # 6. All 15 Interactive 3D STEM Models (Section VII.2)
    if db.query(StemModel).count() == 0:
        models_spec = [
            (
                1,
                "model_01_rainwater",
                "Hệ thống thu gom nước mưa thông minh",
                "Smart Rainwater Harvesting System",
                "engineering",
                "Mô phỏng mái thu nước, máng xối, bộ tách nước mưa đầu mùa, lọc sơ cấp, bồn chứa và đồng hồ đo thể tích.",
                "Simulates roof catchment, gutter, first-flush diverter, primary screen filter, storage tank, and flow meter.",
                "Công thức: V (Lít) = Lượng mưa (mm) × Diện tích mái (m²) × Hiệu suất thu gom (0.70–0.90) trừ lượng tách đầu mùa.",
                "Formula: V (L) = Rainfall (mm) × Roof Area (m²) × Collection Efficiency (0.70–0.90) minus first-flush volume.",
                [
                    {"id": "Roof", "vi": "Mái nhà thu nước", "en": "Catchment Roof", "pos": [0, 2.3, 0]},
                    {"id": "Gutter", "vi": "Máng hứng nước", "en": "Rain Gutter", "pos": [1.4, 1.85, 0]},
                    {"id": "Downspout", "vi": "Đường ống dẫn", "en": "Conveyance Pipe", "pos": [1.45, 1.2, 0.4]},
                    {"id": "PrimaryFilter", "vi": "Bộ lọc rác sơ cấp", "en": "Primary Leaf Filter", "pos": [1.2, 1.35, -0.3]},
                    {"id": "FirstFlush", "vi": "Bộ tách nước mưa đầu mùa", "en": "First-Flush Diverter", "pos": [1.45, 0.55, 0.4]},
                    {"id": "StorageTank", "vi": "Thùng chứa nước mưa", "en": "Rainwater Storage Tank", "pos": [-0.3, 0.75, 0.8]},
                    {"id": "FlowMeter", "vi": "Đồng hồ đo thể tích", "en": "Volume Flow Meter", "pos": [0.45, 0.45, 1.35]},
                    {"id": "OutletTap", "vi": "Vòi cấp nước tái sử dụng", "en": "Reuse Outlet Tap", "pos": [0.75, 0.35, 1.35]},
                ],
                [
                    {"key": "rainfall_mm", "vi": "Lượng mưa (mm)", "en": "Rainfall (mm)", "min": 5, "max": 120, "step": 5, "default": 45},
                    {"key": "roof_area_m2", "vi": "Diện tích mái (m²)", "en": "Roof Area (m²)", "min": 20, "max": 300, "step": 10, "default": 80},
                    {"key": "efficiency", "vi": "Hệ số thu gom", "en": "Runoff Efficiency", "min": 0.6, "max": 0.95, "step": 0.05, "default": 0.85},
                    {"key": "tank_capacity_l", "vi": "Dung tích bồn (L)", "en": "Tank Capacity (L)", "min": 500, "max": 10000, "step": 500, "default": 3000},
                ],
                "Điều chỉnh diện tích mái 100 m², lượng mưa 40 mm, hệ số 0.85 và xác định dung tích bồn tối thiểu để không tràn bể.",
                "Set roof area to 100 m², rainfall 40 mm, efficiency 0.85, and determine the minimum tank capacity to prevent overflow.",
                [
                    {"q_vi": "Với lượng mưa 40 mm trên mái 100 m² và hệ số thu gom 0.85, thể tích nước thu được trước tách đầu mùa là bao nhiêu?", "q_en": "With 40 mm rain on a 100 m² roof at 0.85 efficiency, what is the gross collected volume?", "options": ["340 Lít", "3.400 Lít", "4.000 Lít", "850 Lít"], "answer": 1},
                    {"q_vi": "Bộ tách nước mưa đầu mùa giúp loại bỏ thành phần nào?", "q_en": "What does the first-flush diverter remove?", "options": ["Bụi bẩn, lá mục rửa trôi từ mái nhà lúc mới mưa", "Toàn bộ khoáng chất hòa tan", "Khí oxy trong nước", "Áp lực thủy tĩnh"], "answer": 0},
                ],
            ),
            (
                2,
                "model_02_filtration",
                "Hệ thống lọc nước nhiều tầng trong suốt",
                "Transparent Multi-Layer Water Filtration Column",
                "treatment",
                "Cột lọc trong suốt gồm sỏi đỡ, cát thạch anh, than hoạt tính và sỏi thô phía trên giữ cặn lơ lửng.",
                "Transparent acrylic column with support gravel, quartz sand, activated carbon, and top coarse gravel.",
                "Lưu ý khoa học: Đây là mô hình minh họa cơ chế lọc cơ học & hấp phụ, KHÔNG chứng minh nước sau lọc đạt chuẩn uống trực tiếp.",
                "Scientific Note: Demonstrates mechanical filtration & adsorption; filtered water is NOT certified safe for direct drinking without disinfection.",
                [
                    {"id": "AcrylicColumn", "vi": "Thân cột lọc trong suốt", "en": "Transparent Filter Column", "pos": [0, 1.2, 0]},
                    {"id": "TopGravel", "vi": "Lớp sỏi thô phân phối nước", "en": "Top Coarse Gravel Layer", "pos": [0, 1.85, 0]},
                    {"id": "QuartzSand", "vi": "Lớp cát mịn giữ cặn lơ lửng", "en": "Fine Quartz Sand Layer", "pos": [0, 1.45, 0]},
                    {"id": "ActivatedCarbon", "vi": "Lớp than hoạt tính hấp phụ mùi/màu", "en": "Activated Carbon Layer", "pos": [0, 1.05, 0]},
                    {"id": "SupportGravel", "vi": "Lớp sỏi đỡ & lưới đáy", "en": "Bottom Support Gravel & Mesh", "pos": [0, 0.65, 0]},
                    {"id": "CleanBeaker", "vi": "Bình hứng nước sau lọc", "en": "Filtrate Collection Vessel", "pos": [0, 0.2, 0]},
                ],
                [
                    {"key": "sand_cm", "vi": "Độ dày lớp cát (cm)", "en": "Sand Thickness (cm)", "min": 4, "max": 25, "step": 1, "default": 12},
                    {"key": "carbon_cm", "vi": "Độ dày than hoạt tính (cm)", "en": "Activated Carbon (cm)", "min": 3, "max": 20, "step": 1, "default": 10},
                    {"key": "inflow_lpm", "vi": "Lưu lượng cấp (L/phút)", "en": "Inflow Rate (L/min)", "min": 0.2, "max": 3.0, "step": 0.2, "default": 0.8},
                ],
                "Tăng độ dày lớp than hoạt tính và cát mịn để giảm độ đục mô phỏng xuống dưới 15% ở lưu lượng vừa phải.",
                "Adjust sand and activated carbon thickness to reduce simulated turbidity below 15% at moderate flow.",
                [
                    {"q_vi": "Lớp vật liệu nào có vai trò chính hấp phụ mùi và một phần chất hữu cơ hòa tan?", "q_en": "Which layer primarily adsorbs odor and dissolved organics?", "options": ["Sỏi đỡ", "Than hoạt tính", "Vỏ nhựa cột lọc", "Nắp phễu"], "answer": 1},
                    {"q_vi": "Nước trong suốt chảy ra từ mô hình cột lọc cát – than có uống trực tiếp ngay được không?", "q_en": "Is clear water from a sand-carbon column safe to drink immediately?", "options": ["Không, vì chưa loại bỏ hoàn toàn vi sinh vật/kim loại nặng và chưa kiểm nghiệm", "Có thể uống ngay mọi nguồn nước", "Chỉ cần thêm sỏi to là uống được", "Tùy màu ống nhựa"], "answer": 0},
                ],
            ),
            (
                3,
                "model_03_drip_irrigation",
                "Hệ thống tưới nhỏ giọt tiết kiệm nước",
                "Water-Saving Drip Irrigation System",
                "conservation",
                "So sánh trực quan lượng nước tiêu thụ giữa tưới tràn truyền thống và tưới nhỏ giọt sát gốc cây.",
                "Compares water consumption between flood/hose watering and targeted root-zone drip emitters.",
                "Tưới nhỏ giọt giảm thất thoát do bốc hơi mặt đất và chảy tràn, tiết kiệm 40%–65% lượng nước.",
                "Drip irrigation minimizes surface evaporation and runoff, conserving 40%–65% water.",
                [
                    {"id": "HeaderTank", "vi": "Bể chứa nước cao áp", "en": "Elevated Supply Tank", "pos": [-1.5, 1.5, 0]},
                    {"id": "MainValve", "vi": "Van điều áp tổng", "en": "Pressure Control Valve", "pos": [-0.9, 0.75, 0]},
                    {"id": "DripLines", "vi": "Ống dẫn nhánh PE", "en": "PE Lateral Drip Lines", "pos": [0.3, 0.35, 0]},
                    {"id": "Emitters", "vi": "Đầu tưới nhỏ giọt bù áp", "en": "Pressure-Compensating Emitters", "pos": [0.3, 0.4, 0.5]},
                    {"id": "PlantBeds", "vi": "Luống cây xanh trường học", "en": "School Garden Plant Beds", "pos": [0.4, 0.2, 0]},
                ],
                [
                    {"key": "emitters_count", "vi": "Số đầu tưới", "en": "Number of Emitters", "min": 4, "max": 32, "step": 2, "default": 12},
                    {"key": "pressure_bar", "vi": "Áp lực nước (bar)", "en": "Water Pressure (bar)", "min": 0.5, "max": 2.5, "step": 0.1, "default": 1.2},
                    {"key": "duration_min", "vi": "Thời gian tưới (phút)", "en": "Duration (min)", "min": 5, "max": 60, "step": 5, "default": 20},
                ],
                "Cấu hình 16 đầu tưới ở áp lực 1.0 bar trong 15 phút và đối chiếu lượng nước tiết kiệm so với tưới vòi phun.",
                "Configure 16 emitters at 1.0 bar for 15 minutes and compare water saved against hose watering.",
                [
                    {"q_vi": "Ưu điểm lớn nhất của tưới nhỏ giọt sát gốc là gì?", "q_en": "What is the main advantage of root-zone drip irrigation?", "options": ["Cấp ẩm trực tiếp vùng rễ, hạn chế bay hơi và chảy tràn", "Làm ngập toàn bộ sân vườn", "Tăng tốc độ xói mòn đất", "Tiêu tốn nhiều nước hơn"], "answer": 0},
                ],
            ),
            (
                4,
                "model_04_ph_experiment",
                "Thí nghiệm giấy chỉ thị màu pH tương tác",
                "Interactive pH Indicator Paper Lab",
                "chemistry",
                "Nhúng que chỉ thị vào các cốc dung dịch có pH khác nhau và đối chiếu sự chuyển màu trên thang chuẩn.",
                "Dip indicator strips into solution beakers of varying pH and observe chromatic shifts against the reference chart.",
                "Mỗi chất chỉ thị (vạn năng, quỳ tím, bắp cải tím) có khoảng chuyển màu pKa đặc trưng riêng.",
                "Each indicator (universal, litmus, anthocyanin) exhibits distinct pKa color transition ranges.",
                [
                    {"id": "SolutionBeakers", "vi": "Bộ cốc thủy tinh chứa mẫu thử", "en": "Glass Sample Beakers", "pos": [0, 0.45, 0]},
                    {"id": "IndicatorStrip", "vi": "Giấy chỉ thị pH", "en": "pH Indicator Strip", "pos": [0, 1.05, 0]},
                    {"id": "ColorChart", "vi": "Bảng thang màu chuẩn 0–14", "en": "Standard pH 0–14 Reference Chart", "pos": [0, 1.2, -0.8]},
                    {"id": "LabTray", "vi": "Bàn thí nghiệm chống hóa chất", "en": "Chemical-Resistant Lab Bench", "pos": [0, 0.05, 0]},
                ],
                [
                    {"key": "solution_ph", "vi": "Độ pH dung dịch mẫu", "en": "Sample Solution pH", "min": 1.0, "max": 13.0, "step": 0.5, "default": 7.0},
                    {"key": "dip_depth", "vi": "Độ nhúng giấy thử (%)", "en": "Strip Immersion (%)", "min": 0, "max": 100, "step": 10, "default": 80},
                ],
                "Nhúng giấy thử vào dung dịch pH 4.0 (axit nhẹ) và pH 9.5 (kiềm nhẹ), ghi nhận sự đổi màu tương ứng.",
                "Immerse the strip at pH 4.0 and pH 9.5 and compare the resulting indicator colors.",
                [
                    {"q_vi": "Ở pH = 7.0 (môi trường trung tính), giấy chỉ thị pH vạn năng tiêu chuẩn thường có màu gì?", "q_en": "At neutral pH 7.0, what color does standard universal pH paper show?", "options": ["Xanh lục / vàng lục trung tính", "Đỏ thẫm", "Tím sẫm", "Đen"], "answer": 0},
                ],
            ),
            (
                5,
                "model_05_leak_detector",
                "Bộ phát hiện và xử lý rò rỉ đường ống nước",
                "Pipe Leak Detection & Repair Simulator",
                "conservation",
                "Quan sát lưu lượng kế và cảm biến áp suất trên mạng ống để khoanh vùng khớp nối rò rỉ và khóa van kịp thời.",
                "Monitor flow meters and pressure sensors to isolate a leaking pipe joint, shut the isolation valve, and compute water saved.",
                "Chênh lệch lưu lượng đầu vào và đầu ra khi mọi vòi tiêu thụ đã đóng là dấu hiệu rõ nhất của rò rỉ ngầm.",
                "Flow discrepancy when all consumer taps are closed indicates hidden pipe leakage.",
                [
                    {"id": "MainPipe", "vi": "Đường ống cấp nước chính", "en": "Main Supply Pipe", "pos": [0, 0.8, 0]},
                    {"id": "IsolationValve", "vi": "Van khóa cô lập nhánh", "en": "Branch Isolation Valve", "pos": [-1.1, 0.95, 0]},
                    {"id": "FlowSensor", "vi": "Đồng hồ & Cảm biến lưu lượng", "en": "Digital Flow Meter", "pos": [-0.4, 1.05, 0]},
                    {"id": "LeakJoint", "vi": "Khớp nối rò rỉ cần thay gioăng", "en": "Leaking Pipe Coupling", "pos": [0.5, 0.8, 0]},
                    {"id": "ConsumerTap", "vi": "Vòi nước cuối nguồn", "en": "End-User Faucet", "pos": [1.4, 0.85, 0]},
                ],
                [
                    {"key": "leak_hole_mm", "vi": "Kích thước vết rò (mm)", "en": "Leak Aperture (mm)", "min": 0, "max": 6, "step": 0.5, "default": 2.5},
                    {"key": "valve_open_pct", "vi": "Độ mở van tổng (%)", "en": "Isolation Valve Open (%)", "min": 0, "max": 100, "step": 10, "default": 100},
                    {"key": "hours_elapsed", "vi": "Thời gian thất thoát (giờ)", "en": "Elapsed Time (hours)", "min": 1, "max": 72, "step": 1, "default": 24},
                ],
                "Phát hiện lượng nước thất thoát trong 24 giờ ở vết rò 2.5 mm và đóng van cô lập (0%) để chặn thất thoát.",
                "Measure 24-hour water loss from a 2.5 mm leak, then close the isolation valve (0%) to stop loss.",
                [
                    {"q_vi": "Khi tất cả vòi nước trong trường đã khóa nhưng đồng hồ nước tổng vẫn quay, điều đó báo hiệu gì?", "q_en": "If all school taps are shut off yet the master meter keeps spinning, what does it indicate?", "options": ["Có rò rỉ trên đường ống hoặc phao bồn chứa bị kẹt", "Nước tự sinh ra thêm", "Đồng hồ đo độ pH", "Ánh sáng mặt trời mạnh"], "answer": 0},
                ],
            ),
            (
                6,
                "model_06_wastewater_plant",
                "Hệ thống xử lý nước thải sinh hoạt 5 công đoạn",
                "5-Stage Educational Wastewater Treatment Plant",
                "treatment",
                "Mô phỏng song chắn rác, bể lắng sơ cấp, bể sục khí sinh học hiếu khí, bể lọc cát và khử trùng đầu ra.",
                "Simulates bar screening, primary sedimentation, aerobic biological aeration tank, sand filtration, and disinfection.",
                "Vi sinh vật hiếu khí trong bể sục khí phân hủy chất hữu cơ hòa tan trước khi lọc trong và khử trùng.",
                "Aerobic microbes in the aeration basin break down dissolved organic matter prior to filtration and disinfection.",
                [
                    {"id": "BarScreen", "vi": "1. Song chắn rác thô", "en": "1. Coarse Bar Screen", "pos": [-1.8, 0.6, 0]},
                    {"id": "PrimarySettler", "vi": "2. Bể lắng cặn sơ cấp", "en": "2. Primary Clarifier", "pos": [-0.9, 0.55, 0]},
                    {"id": "BioAeration", "vi": "3. Bể xử lý sinh học sục khí", "en": "3. Biological Aeration Basin", "pos": [0.0, 0.55, 0]},
                    {"id": "SandFilter", "vi": "4. Bể lọc tinh nhiều lớp", "en": "4. Polishing Filter", "pos": [0.9, 0.55, 0]},
                    {"id": "UVDisinfection", "vi": "5. Ngăn khử trùng an toàn", "en": "5. Disinfection Chamber", "pos": [1.75, 0.5, 0]},
                ],
                [
                    {"key": "aeration_rate", "vi": "Cường độ sục khí oxy (%)", "en": "Aeration Intensity (%)", "min": 10, "max": 100, "step": 10, "default": 75},
                    {"key": "retention_hr", "vi": "Thời gian lưu nước (giờ)", "en": "Retention Time (hr)", "min": 2, "max": 12, "step": 1, "default": 6},
                ],
                "Điều chỉnh cường độ sục khí ≥ 75% và thời gian lưu ≥ 6 giờ để hiệu suất xử lý BOD mô phỏng đạt trên 85%.",
                "Set aeration ≥ 75% and retention ≥ 6 hours to achieve over 85% simulated organic removal efficiency.",
                [
                    {"q_vi": "Công đoạn nào sử dụng vi sinh vật có ích kết hợp sục khí oxy để phân hủy chất bẩn hữu cơ?", "q_en": "Which stage uses beneficial microbes and oxygen aeration to digest organic pollutants?", "options": ["Bể xử lý sinh học", "Song chắn rác sắt", "Ống thoát tràn", "Mái che mưa"], "answer": 0},
                ],
            ),
            (
                7,
                "model_07_water_cycle",
                "Vòng tuần hoàn của nước trong tự nhiên",
                "Natural Hydrological Water Cycle",
                "environment",
                "Mô phỏng bốc hơi từ biển/hồ, ngưng tụ thành mây, mưa rơi trên núi, dòng chảy mặt, thấm đất và tầng nước ngầm.",
                "Visualizes evaporation, cloud condensation, precipitation, surface river runoff, soil infiltration, and groundwater recharge.",
                "Rừng đầu nguồn giúp tăng tỉ lệ nước mưa thấm bổ cập tầng nước ngầm và giảm lũ quét dòng chảy mặt.",
                "Watershed forests increase rainwater infiltration into aquifers and mitigate flash surface runoff.",
                [
                    {"id": "SunEvaporation", "vi": "Bốc hơi nước dưới bức xạ Mặt Trời", "en": "Solar Evaporation Zone", "pos": [1.4, 1.8, 0]},
                    {"id": "RainClouds", "vi": "Ngưng tụ mây & Mưa rơi", "en": "Cloud Condensation & Rain", "pos": [-0.9, 2.2, 0]},
                    {"id": "MountainRunoff", "vi": "Dòng chảy mặt sông suối", "en": "Mountain Surface Runoff", "pos": [-0.4, 0.9, 0]},
                    {"id": "ForestInfiltration", "vi": "Thảm rừng thấm giữ nước", "en": "Forest Soil Infiltration", "pos": [-0.9, 1.1, 0.5]},
                    {"id": "AquiferLayer", "vi": "Tầng dòng chảy nước ngầm", "en": "Subsurface Aquifer Flow", "pos": [0.0, 0.2, 0]},
                ],
                [
                    {"key": "solar_heat", "vi": "Nhiệt độ bức xạ (°C)", "en": "Ambient Temperature (°C)", "min": 15, "max": 40, "step": 1, "default": 30},
                    {"key": "forest_cover_pct", "vi": "Độ che phủ cây xanh (%)", "en": "Forest Cover (%)", "min": 5, "max": 95, "step": 5, "default": 65},
                ],
                "So sánh tỉ lệ thấm bổ cập nước ngầm khi độ che phủ rừng giảm xuống 15% so với khi đạt 75%.",
                "Compare groundwater recharge rate when forest cover drops to 15% versus 75%.",
                [
                    {"q_vi": "Khi thảm thực vật rừng bị suy giảm mạnh, hiện tượng nào xảy ra với vòng tuần hoàn nước?", "q_en": "When forest cover drops sharply, what happens to the local water cycle?", "options": ["Dòng chảy mặt tăng đột ngột gây xói mòn, lượng thấm bổ cập nước ngầm giảm", "Nước ngầm tự động dâng cao vô hạn", "Nước ngừng bốc hơi hoàn toàn", "Mưa biến thành cát"], "answer": 0},
                ],
            ),
            (
                8,
                "model_08_river_ecosystem",
                "Hệ sinh thái sông hồ và tác động phú dưỡng",
                "River-Lake Ecosystem & Eutrophication Impact",
                "environment",
                "Quan sát mối liên hệ giữa rác thải nhựa, dinh dưỡng dư thừa (N, P), tảo nở hoa, oxy hòa tan (DO) và thủy sinh vật.",
                "Simulates how plastic litter and excess nutrient runoff (N, P) trigger algal blooms and deplete dissolved oxygen (DO).",
                "Dư thừa nitrat/photphat gây hiện tượng phú dưỡng (tảo bùng phát), làm suy giảm oxy hòa tan khiến cá tôm ngạt thở.",
                "Excess nitrate/phosphate causes eutrophication, depleting dissolved oxygen needed by aquatic life.",
                [
                    {"id": "WaterBody", "vi": "Khối nước hồ sinh thái", "en": "Freshwater Lake Body", "pos": [0, 0.4, 0]},
                    {"id": "AquaticPlants", "vi": "Thực vật thủy sinh & Cá", "en": "Submerged Plants & Fish", "pos": [-0.5, 0.35, 0.3]},
                    {"id": "DischargePipe", "vi": "Nguồn nước chảy tràn ven bờ", "en": "Shoreline Runoff Inlet", "pos": [-1.5, 0.7, -0.5]},
                    {"id": "AlgaeLayer", "vi": "Vùng tảo mặt nước", "en": "Surface Algae Indicator", "pos": [0.4, 0.68, 0]},
                ],
                [
                    {"key": "nutrient_load", "vi": "Tải lượng dinh dưỡng xả thải (%)", "en": "Nutrient Runoff Load (%)", "min": 0, "max": 100, "step": 5, "default": 25},
                    {"key": "plastic_waste", "vi": "Mật độ rác nổi (%)", "en": "Floating Litter (%)", "min": 0, "max": 100, "step": 5, "default": 15},
                ],
                "Giảm tải lượng dinh dưỡng dư thừa và rác nổi xuống dưới 20% để phục hồi nồng độ Oxy hòa tan (DO ≥ 6.5 mg/L).",
                "Reduce nutrient runoff and floating litter below 20% to restore Dissolved Oxygen (DO ≥ 6.5 mg/L).",
                [
                    {"q_vi": "Hiện tượng phú dưỡng (tảo nở hoa dày đặc) làm hại cá và sinh vật thủy sinh chủ yếu do đâu?", "q_en": "How does severe eutrophication harm fish and aquatic organisms?", "options": ["Làm suy giảm nghiêm trọng lượng oxy hòa tan (DO) trong nước, nhất là ban đêm", "Làm nước đóng băng", "Biến nước ngọt thành nước biển mặn", "Tăng ánh sáng đáy hồ"], "answer": 0},
                ],
            ),
            (
                9,
                "model_09_groundwater",
                "Mô hình địa tầng và khai thác nước ngầm bền vững",
                "Aquifer Stratigraphy & Sustainable Groundwater Extraction",
                "environment",
                "Mặt cắt 3D các tầng đất mặt, tầng sét cách nước, tầng cát sỏi chứa nước (aquifer) và giếng bơm khai thác.",
                "3D geological cross-section showing topsoil, clay confining layer, sand-gravel aquifer, and extraction well.",
                "Khai thác vượt quá tốc độ bổ cập tự nhiên gây hạ thấp mực nước ngầm và nguy cơ sụt lún nền đất.",
                "Over-pumping beyond natural recharge lowers the water table and risks land subsidence.",
                [
                    {"id": "TopSoil", "vi": "Tầng đất mặt thấm nước", "en": "Permeable Topsoil", "pos": [0, 1.45, 0]},
                    {"id": "ClayLayer", "vi": "Tầng sét ít thấm", "en": "Confining Clay Layer", "pos": [0, 1.05, 0]},
                    {"id": "AquiferSand", "vi": "Tầng cát sỏi chứa nước ngầm", "en": "Water-Bearing Aquifer", "pos": [0, 0.55, 0]},
                    {"id": "Bedrock", "vi": "Tầng đá gốc", "en": "Impermeable Bedrock", "pos": [0, 0.15, 0]},
                    {"id": "ExtractionWell", "vi": "Giếng khoan & Máy bơm", "en": "Extraction Well & Pump", "pos": [0.2, 1.6, 0]},
                ],
                [
                    {"key": "pumping_rate", "vi": "Lưu lượng bơm khai thác (m³/ngày)", "en": "Pumping Rate (m³/day)", "min": 5, "max": 100, "step": 5, "default": 30},
                    {"key": "rain_recharge", "vi": "Lượng mưa bổ cập (%)", "en": "Rain Recharge (%)", "min": 10, "max": 100, "step": 5, "default": 60},
                ],
                "Cân bằng lưu lượng bơm khai thác không vượt quá tốc độ bổ cập để giữ mực nước ngầm ổn định.",
                "Balance pumping rate with recharge so the aquifer water table stays above the warning threshold.",
                [
                    {"q_vi": "Hậu quả trực tiếp của việc bơm khai thác nước ngầm quá mức kéo dài là gì?", "q_en": "What is a direct consequence of chronic groundwater over-extraction?", "options": ["Hạ thấp mực nước ngầm, cạn giếng và nguy cơ sụt lún đất, xâm nhập mặn", "Tăng lượng mưa bão", "Làm dày tầng đá gốc", "Tăng oxy khí quyển"], "answer": 0},
                ],
            ),
            (
                10,
                "model_10_eco_house",
                "Ngôi nhà thông minh tiết kiệm nước",
                "Water-Efficient Smart Eco-House",
                "conservation",
                "Khám phá nhà bếp, phòng tắm và sân vườn để nâng cấp vòi tạo bọt khí, bồn cầu 2 chế độ xả và thu nước xám.",
                "Navigate kitchen, bathroom, and garden zones to compare standard fixtures against aerator taps and dual-flush fixtures.",
                "Đầu vòi tạo bọt khí (aerator) trộn không khí vào tia nước giúp rửa sạch hiệu quả mà giảm 30–45% lưu lượng.",
                "Faucet aerators mix air into the stream, maintaining wash pressure while reducing flow by 30–45%.",
                [
                    {"id": "KitchenZone", "vi": "Khu nhà bếp (Vòi tạo bọt tiết kiệm)", "en": "Kitchen Aerator Sink", "pos": [-1.0, 0.55, 0.4]},
                    {"id": "BathroomZone", "vi": "Phòng tắm (Vòi sen & Xả kép 3L/6L)", "en": "Bathroom Dual-Flush & Eco Shower", "pos": [0.2, 0.65, -0.4]},
                    {"id": "GardenZone", "vi": "Sân vườn tái sử dụng nước mưa", "en": "Rain-Fed Eco Garden", "pos": [1.3, 0.35, 0.5]},
                ],
                [
                    {"key": "eco_fixtures_level", "vi": "Mức lắp thiết bị tiết kiệm (%)", "en": "Eco-Fixture Adoption (%)", "min": 0, "max": 100, "step": 25, "default": 75},
                    {"key": "family_members", "vi": "Số thành viên gia đình", "en": "Household Members", "min": 2, "max": 8, "step": 1, "default": 4},
                ],
                "Nâng mức thiết bị tiết kiệm lên 100% cho gia đình 4 người và tính số lít nước giảm được mỗi tháng.",
                "Upgrade eco-fixtures to 100% for a 4-person household and calculate monthly liters saved.",
                [
                    {"q_vi": "Thiết bị nhỏ gắn ở đầu vòi rửa tay giúp giữ lực tia nước êm nhưng giảm 30–45% lượng nước gọi là gì?", "q_en": "What small nozzle attachment mixes air with water to cut faucet usage by 30–45%?", "options": ["Đầu lọc tạo bọt khí (Aerator)", "Ống tăng áp công nghiệp", "Bình đun siêu tốc", "Đồng hồ đo điện"], "answer": 0},
                ],
            ),
            (
                11,
                "model_11_green_school",
                "Mô hình Trường học xanh 3D tuần hoàn nước",
                "3D Water-Circular Green School Campus",
                "engineering",
                "Khuôn viên trường học tích hợp mái thu nước mưa, khu rửa tay tuần hoàn tưới bồn hoa và trạm quan trắc STEM.",
                "School campus combining roof rainwater harvesting, handwash greywater garden beds, and a student STEM water station.",
                "Trường học 800 học sinh áp dụng vòi nhấn tự ngắt và thu nước mưa tưới cây có thể tiết kiệm hàng trăm m³ mỗi năm.",
                "A school of 800 students using self-closing taps and rainwater irrigation saves hundreds of cubic meters yearly.",
                [
                    {"id": "SchoolBuilding", "vi": "Dãy lớp học mái thu nước mưa", "en": "Classroom Block & Rain Roof", "pos": [0, 1.3, -0.5]},
                    {"id": "WashStation", "vi": "Khu rửa tay vòi nhấn tự ngắt", "en": "Self-Closing Handwash Station", "pos": [-1.2, 0.5, 0.6]},
                    {"id": "UndergroundCistern", "vi": "Bể nước mưa & Bồn lọc thực vật", "en": "Rain Cistern & Reed Bed", "pos": [1.2, 0.45, 0.5]},
                    {"id": "SchoolGarden", "vi": "Vườn sinh học STEM học sinh", "en": "Student STEM Eco-Garden", "pos": [0.2, 0.3, 1.0]},
                ],
                [
                    {"key": "students_count", "vi": "Quy mô học sinh", "en": "Student Count", "min": 200, "max": 1500, "step": 100, "default": 600},
                    {"key": "rain_reuse_pct", "vi": "Tỉ lệ tận dụng nước mưa (%)", "en": "Rainwater Utilization (%)", "min": 0, "max": 100, "step": 10, "default": 70},
                ],
                "Thiết lập quy mô trường 600 học sinh với 80% tận dụng nước mưa tưới vườn trường để đánh giá lượng nước máy tiết kiệm.",
                "Simulate a 600-student campus with 80% rainwater garden irrigation to estimate municipal water saved.",
                [
                    {"q_vi": "Giải pháp nào phù hợp nhất cho khu bồn rửa tay học sinh để tránh quên khóa vòi?", "q_en": "Which fixture best prevents taps from being left running in school washrooms?", "options": ["Vòi nhấn định lượng tự ngắt hoặc cảm biến kèm đầu tạo bọt", "Tháo bỏ toàn bộ van khóa", "Dùng ống cứu hỏa cỡ lớn", "Chỉ mở nước 1 lần mỗi tháng"], "answer": 0},
                ],
            ),
            (
                12,
                "model_12_waste_sorting",
                "Phân loại rác tại nguồn bảo vệ cống thoát nước & sông hồ",
                "Source Waste Sorting for Waterway Protection",
                "environment",
                "Thực hành phân loại rác tái chế, rác hữu cơ và rác nguy hại (pin/hóa chất) ngăn rò rỉ độc chất vào nguồn nước.",
                "Sort recyclables, organic waste, and hazardous items (batteries/chemicals) to prevent waterway contamination.",
                "Pin cũ và dầu mỡ đổ xuống bồn rửa/cống thoát nước gây ô nhiễm nặng nguồn nước mặt và làm tắc hệ thống xử lý.",
                "Improperly discarded batteries and cooking oil severely pollute surface water and clog treatment pipes.",
                [
                    {"id": "OrganicBin", "vi": "Thùng Xanh lá – Rác hữu cơ ủ phân", "en": "Green Bin – Organic Compost", "pos": [-1.1, 0.6, 0]},
                    {"id": "RecycleBin", "vi": "Thùng Xanh dương – Nhựa/Kim loại tái chế", "en": "Blue Bin – Recyclables", "pos": [0.0, 0.6, 0]},
                    {"id": "HazardousBin", "vi": "Thùng Cam/Đỏ – Pin & Rác nguy hại", "en": "Red/Amber Bin – Hazardous Waste", "pos": [1.1, 0.6, 0]},
                    {"id": "StormDrain", "vi": "Cửa thu nước mưa bảo vệ sông", "en": "Protected Storm Drain", "pos": [0, 0.1, 1.0]},
                ],
                [
                    {"key": "sorting_accuracy", "vi": "Tỉ lệ phân loại đúng tại nguồn (%)", "en": "Source Sorting Rate (%)", "min": 0, "max": 100, "step": 10, "default": 80},
                ],
                "Đưa tỉ lệ phân loại rác tại nguồn lên trên 90% để ngăn rác nhựa làm nghẽn cửa thu nước mưa.",
                "Raise source waste sorting accuracy above 90% to keep storm drains clear of plastic debris.",
                [
                    {"q_vi": "Dầu ăn thừa sau chiên rán nên xử lý thế nào để KHÔNG gây tắc ống và ô nhiễm nguồn nước?", "q_en": "How should used cooking oil be handled to protect pipes and waterways?", "options": ["Gom vào chai kín chuyển điểm thu gom tái chế/rác đúng quy định, tuyệt đối không đổ xuống bồn rửa", "Đổ thẳng xuống cống thoát nước mưa", "Đổ xuống ao cá", "Pha với xà phòng đổ ra sông"], "answer": 0},
                ],
            ),
            (
                13,
                "model_13_natural_indicators",
                "Chiết xuất chất chỉ thị màu tự nhiên (Bắp cải tím & Đậu biếc)",
                "Natural Plant Indicator Extraction Lab",
                "chemistry",
                "Mô phỏng quy trình ngâm chiết sắc tố anthocyanin bằng nước ấm, lọc lấy dịch trong và thử trên dãy dung dịch axit – bazơ.",
                "Simulates warm-water extraction of anthocyanin pigments from red cabbage and butterfly pea flowers and pH testing.",
                "Chất chỉ thị tự nhiên an toàn, thân thiện với học sinh THCS khi thực hiện thí nghiệm hóa học xanh tại nhà/lớp.",
                "Plant-derived anthocyanin indicators enable safe, green-chemistry pH experiments for middle-school students.",
                [
                    {"id": "ExtractionFlask", "vi": "Bình chiết sắc tố thực vật ấm", "en": "Warm Pigment Extraction Beaker", "pos": [-1.1, 0.6, 0]},
                    {"id": "FilterFunnel", "vi": "Phễu giấy lọc bã thực vật", "en": "Paper Filtration Funnel", "pos": [-0.2, 0.85, 0]},
                    {"id": "TestTubeRack", "vi": "Giá ống nghiệm dãy màu pH 2–12", "en": "pH 2–12 Color Spectrum Rack", "pos": [0.9, 0.6, 0]},
                ],
                [
                    {"key": "extract_conc", "vi": "Nồng độ dịch chiết (%)", "en": "Extract Concentration (%)", "min": 20, "max": 100, "step": 10, "default": 70},
                    {"key": "test_ph", "vi": "pH ống nghiệm thử", "en": "Test Tube pH", "min": 2, "max": 12, "step": 1, "default": 3},
                ],
                "Thử dịch chiết bắp cải tím ở pH 3 (nước chanh), pH 7 (nước cất) và pH 11 (nước xà phòng loãng).",
                "Test red cabbage extract at pH 3 (lemon), pH 7 (pure water), and pH 11 (soapy water).",
                [
                    {"q_vi": "Hợp chất sắc tố tự nhiên nào trong bắp cải tím và hoa đậu biếc tạo nên khả năng đổi màu theo pH?", "q_en": "Which natural pigment family in red cabbage and butterfly pea changes color with pH?", "options": ["Anthocyanin", "Chlorophyll (Diệp lục)", "Tinh bột ngô", "Xenlulozơ"], "answer": 0},
                ],
            ),
            (
                14,
                "model_14_iot_water_sensors",
                "Trạm cảm biến IoT giám sát môi trường nước (ESP32)",
                "IoT Water Quality Sensor Station (pH, Temp, Turbidity)",
                "engineering",
                "Mô phỏng đầu dò điện cực pH, cảm biến nhiệt độ DS18B20, cảm biến quang độ đục kết nối vi điều khiển và pin mặt trời.",
                "Simulates a glass pH electrode, DS18B20 temperature probe, optical turbidity sensor, microcontroller, and solar panel.",
                "Độ pH điện cực phụ thuộc nhiệt độ (phương trình Nernst), nên trạm đo luôn cần cảm biến nhiệt độ đi kèm để bù nhiệt.",
                "Electrode pH voltage varies with temperature (Nernst equation), requiring a paired temperature probe for compensation.",
                [
                    {"id": "ControlBox", "vi": "Hộp vi điều khiển & Màn hình OLED", "en": "MCU & OLED Telemetry Enclosure", "pos": [0, 1.35, 0]},
                    {"id": "SolarPanel", "vi": "Tấm pin năng lượng mặt trời", "en": "Solar Power Panel", "pos": [0, 1.9, -0.2]},
                    {"id": "PhElectrode", "vi": "Đầu dò điện cực pH thủy tinh", "en": "Glass pH Electrode Probe", "pos": [-0.5, 0.55, 0.2]},
                    {"id": "TempProbe", "vi": "Cảm biến nhiệt độ chống nước DS18B20", "en": "DS18B20 Waterproof Temp Probe", "pos": [0.0, 0.55, 0.2]},
                    {"id": "TurbiditySensor", "vi": "Cảm biến độ đục quang học", "en": "Optical Turbidity Sensor", "pos": [0.5, 0.55, 0.2]},
                ],
                [
                    {"key": "water_temp_c", "vi": "Nhiệt độ mẫu (°C)", "en": "Water Temp (°C)", "min": 10, "max": 40, "step": 1, "default": 27},
                    {"key": "turbidity_ntu", "vi": "Độ đục mô phỏng (NTU)", "en": "Simulated Turbidity (NTU)", "min": 1, "max": 200, "step": 5, "default": 18},
                    {"key": "sensor_ph", "vi": "Giá trị điện cực pH", "en": "Electrode pH", "min": 4.0, "max": 10.0, "step": 0.1, "default": 7.2},
                ],
                "Kiểm tra ngưỡng cảnh báo tự động của trạm IoT khi độ đục vượt 50 NTU hoặc pH ra ngoài khoảng 6.0 – 8.5.",
                "Test the IoT station's automatic alert threshold when turbidity exceeds 50 NTU or pH leaves 6.0–8.5.",
                [
                    {"q_vi": "Vì sao trạm đo pH điện tử luôn gắn kèm cảm biến nhiệt độ nước?", "q_en": "Why is a temperature sensor paired with an electronic pH probe?", "options": ["Để bù trừ sự thay đổi điện thế điện cực theo nhiệt độ (hiệu chỉnh Nernst)", "Để đun sôi nước sông", "Để đổi màu vỏ nhựa", "Để tăng độ đục"], "answer": 0},
                ],
            ),
            (
                15,
                "model_15_floating_trash",
                "Thiết bị thu gom rác nổi tự động trên mặt nước",
                "Solar Floating Surface Trash Collector",
                "engineering",
                "Mô phỏng phao nổi đôi, băng tải/cánh hướng dòng thu rác nhựa mặt nước về giỏ chứa mà không cản trở cá bơi bên dưới.",
                "Simulates twin pontoons, water-current guide wings, and a conveyor/skimmer basket capturing floating plastics safely.",
                "Tận dụng hướng dòng chảy tự nhiên kết hợp bơm hút mặt giúp thu gom rác nổi trước khi vỡ thành vi nhựa.",
                "Harnesses surface currents and a low-power skimmer pump to capture floating plastics before microplastic fragmentation.",
                [
                    {"id": "TwinPontoons", "vi": "Thân phao nổi đôi cân bằng", "en": "Twin Buoyancy Pontoons", "pos": [0, 0.45, 0]},
                    {"id": "GuideWings", "vi": "Cánh hướng dòng gom rác nổi", "en": "V-Shape Trash Guide Arms", "pos": [0, 0.45, 1.05]},
                    {"id": "ConveyorMesh", "vi": "Băng tải lưới vớt rác nhựa", "en": "Inclined Mesh Conveyor", "pos": [0, 0.65, 0.3]},
                    {"id": "CollectionBasket", "vi": "Khoang giỏ chứa rác", "en": "Removable Trash Basket", "pos": [0, 0.6, -0.55]},
                    {"id": "SolarRoof", "vi": "Mái pin mặt trời cấp điện", "en": "Solar Canopy", "pos": [0, 1.25, -0.2]},
                ],
                [
                    {"key": "flow_speed_ms", "vi": "Vận tốc dòng chảy (m/s)", "en": "Current Speed (m/s)", "min": 0.1, "max": 1.5, "step": 0.1, "default": 0.6},
                    {"key": "wing_angle_deg", "vi": "Góc mở cánh gom (°)", "en": "Guide Wing Angle (°)", "min": 20, "max": 70, "step": 5, "default": 45},
                ],
                "Điều chỉnh góc mở cánh hướng dòng 45°–55° ở dòng chảy 0.6 m/s để đạt hiệu suất thu gom rác nổi cao nhất.",
                "Tune guide wing angle to 45°–55° at 0.6 m/s flow speed to maximize floating plastic capture rate.",
                [
                    {"q_vi": "Việc thu gom sớm chai túi nhựa nổi trên sông kênh giúp ngăn ngừa nguy cơ lâu dài nào?", "q_en": "Capturing floating plastic debris early helps prevent which long-term hazard?", "options": ["Ngăn rác nhựa phân rã thành hạt vi nhựa đi vào chuỗi thức ăn thủy sinh và tắc cống", "Làm nước sông bốc hơi nhanh hơn", "Tăng độ mặn của nước", "Giảm lượng mưa mùa hè"], "answer": 0},
                ],
            ),
        ]

        for (
            idx,
            slug,
            tvi,
            ten,
            cat,
            svi,
            sen,
            nvi,
            nen,
            parts,
            params,
            task_vi,
            task_en,
            quiz,
        ) in models_spec:
            db.add(
                StemModel(
                    slug=slug,
                    order_index=idx,
                    title_vi=tvi,
                    title_en=ten,
                    category=cat,
                    summary_vi=svi,
                    summary_en=sen,
                    scientific_note_vi=nvi,
                    scientific_note_en=nen,
                    glb_url=f"/models/{slug}.glb",
                    thumbnail_url="/images/hero_banner.jpg",
                    parts_json=json.dumps(parts, ensure_ascii=False),
                    parameters_json=json.dumps(params, ensure_ascii=False),
                    practical_task_vi=task_vi,
                    practical_task_en=task_en,
                    quiz_json=json.dumps(quiz, ensure_ascii=False),
                )
            )
        db.flush()

    # 7. Teacher-Vetted Bilingual Knowledge Base for RAG Water Assistant (Section XII)
    if db.query(LearningResource).count() == 0:
        kb_docs = [
            (
                "ph-water-science",
                "chemistry",
                "Khái niệm độ pH và giới hạn đánh giá chất lượng nước",
                "Understanding pH and Limits of Colorimetric Water Screening",
                "Độ pH đo mức độ hoạt động của ion H+ trong nước trên thang từ 0 đến 14 (pH < 7 là axit, pH = 7 trung tính, pH > 7 là kiềm/bazơ). Theo QCVN 08:2023/BTNMT về chất lượng nước mặt, pH thông thường cho đời sống thủy sinh và sinh hoạt nằm khoảng 6.0 – 8.5. LƯU Ý QUAN TRỌNG: Giấy chỉ thị màu pH chỉ là phép sàng lọc học tập. Tuyệt đối KHÔNG kết luận nước uống được chỉ dựa vào pH, vì giấy thử màu pH không phát hiện được vi khuẩn (E. coli, Coliform), kim loại nặng (Asen, Chì, Thủy ngân) hay thuốc bảo vệ thực vật.",
                "pH measures hydrogen ion activity from 0 to 14 (<7 acidic, 7 neutral, >7 alkaline). Typical surface water standards (e.g., QCVN 08:2023) fall within pH 6.0–8.5. CRITICAL SCIENTIFIC RULE: Color indicator strips are educational screening tools only. NEVER declare water safe to drink based solely on pH, as pH strips cannot detect pathogens (E. coli), heavy metals (Arsenic, Lead), or pesticides.",
                "ph axit bazo kiem trung tinh giay quy tim van nang uong duoc khong qcvn acid alkaline neutral drinkable",
            ),
            (
                "ciede2000-color-calibration",
                "ai_vision",
                "Nguyên lý cân bằng trắng, không gian màu CIE LAB và Delta E 2000",
                "White Balance, CIE LAB Color Space, and CIEDE2000 Colorimetry",
                "Màu RGB trên ảnh phụ thuộc rất mạnh vào ánh sáng môi trường (đèn vàng, bóng râm, nắng gắt). WATER AI SCAN chuẩn hóa ảnh bằng thẻ tham chiếu trắng/xám, tách riêng vùng đệm phản ứng khỏi thân que nhựa và vùng lóa sáng, lấy giá trị trung vị rồi chuyển sang không gian màu cảm nhận đồng đều CIE L*a*b*. Khoảng cách ΔE00 (CIEDE2000) càng nhỏ chứng tỏ màu giấy thử càng khớp bảng chuẩn hiệu chỉnh (ΔE00 < 4: rất sát; 4–10: tương đối khớp; > 18: sai lệch cao, cần chụp lại hoặc hiệu chuẩn đúng loại giấy).",
                "Raw RGB values shift dramatically under warm lamps or shadows. WATER AI SCAN normalizes illumination using a white/gray reference patch, segments the reagent pad away from glare and background, extracts median RGB, converts to perceptual CIE L*a*b*, and computes CIEDE2000 (ΔE00). Lower ΔE00 means closer match to the calibrated reference chart.",
                "delta e 2000 ciede2000 lab rgb hsv can bang trang hieu chuan anh sang mo nhoe loa white balance calibration",
            ),
            (
                "rainwater-and-water-bank-formulas",
                "stem_math",
                "Công thức tính lượng nước tiết kiệm và thu gom nước mưa",
                "Water Conservation & Rainwater Harvesting Formulas",
                "1) Lượng nước tiết kiệm đo/ước tính (Lít) = Lưu lượng dòng chảy (Lít/phút) × Thời gian giảm sử dụng (phút). Ví dụ: Vòi chảy 6 L/phút, tắt vòi 2 phút khi đánh răng giúp tiết kiệm 12 Lít. 2) Thể tích thu gom nước mưa ước tính (Lít) = Lượng mưa (mm) × Diện tích mái thu (m²) × Hệ số thu gom (0.75–0.90 đối với mái tôn/ngói sạch). Vì 1 mm mưa trên 1 m² tương đương đúng 1 Lít nước. Trong Ngân hàng giọt nước, thể tích nước (Lít) luôn tách biệt hoàn toàn với Điểm thưởng xanh.",
                "1) Water Saved (L) = Flow Rate (L/min) × Reduced Duration (min). 2) Estimated Rainwater Harvested (L) = Rainfall (mm) × Roof Catchment Area (m²) × Runoff Coefficient (0.75–0.90), since 1 mm of rain on 1 m² equals 1 Liter. Water volume (L) is strictly separated from Green Points.",
                "cong thuc tiet kiem nuoc thu gom nuoc mua ngan hang giot nuoc lit luu luong formula rainwater liters",
            ),
            (
                "natural-indicators-stem",
                "chemistry",
                "Chế tạo chất chỉ thị màu tự nhiên từ Bắp cải tím, Hoa đậu biếc và Nghệ",
                "Making Natural pH Indicators from Red Cabbage, Butterfly Pea, and Turmeric",
                "Bắp cải tím và hoa đậu biếc giàu sắc tố Anthocyanin: chuyển đỏ hồng trong axit (chanh, giấm), tím hoặc xanh biếc ở môi trường trung tính, và xanh lục/vàng lục trong môi trường kiềm (nước xà phòng, baking soda). Giấy nghệ (nền vàng ban đầu) giữ màu vàng trong axit – trung tính và chỉ chuyển đỏ nâu khi gặp kiềm (pH > 8.5), do đó hệ thống có chế độ riêng không tự suy diễn các mức axit chưa phân biệt được.",
                "Red cabbage and butterfly pea contain anthocyanins turning red/magenta in acid, purple/blue at neutral pH, and green/yellow-green in alkaline solutions. Turmeric yellow strips stay yellow in acid/neutral media and turn reddish-brown only in base, requiring dedicated non-extrapolating calibration.",
                "bap cai tim hoa dau biec nghe tu che anthocyanin natural indicator",
            ),
            (
                "stem-report-writing-guide",
                "methodology",
                "Hướng dẫn viết báo cáo thí nghiệm nghiên cứu khoa học kỹ thuật học sinh",
                "Guide to Writing a Student STEM Water Science Research Report",
                "Một báo cáo KHKT chuẩn gồm 6 phần: (1) Câu hỏi nghiên cứu & Giả thuyết khoa học; (2) Tổng quan & Địa điểm khảo sát (ghi rõ an toàn có người lớn giám sát); (3) Vật liệu & Phương pháp đo (loại giấy chỉ thị, phiên bản bảng chuẩn, thiết bị đo đối chứng); (4) Bảng số liệu thực nghiệm & Biểu đồ sai số (phân biệt rõ dữ liệu đo thực tế và dữ liệu mô phỏng 3D); (5) Thảo luận nguyên nhân sai số (ánh sáng, nhiệt độ, hạn chế của chỉ thị màu); (6) Giải pháp STEM cải thiện và kiến nghị cộng đồng.",
                "A rigorous student STEM report includes: (1) Research Question & Hypothesis; (2) Site Context & Adult Safety Supervision; (3) Materials & Calibration Method; (4) Experimental Data Tables & Charts (separating real measurements from 3D simulations); (5) Error & Limitation Analysis; (6) Proposed STEM Solution.",
                "viet bao cao thi nghiem khkt nghien cuu khoa hoc bieu do cau hoi report experiment",
            ),
        ]
        for slug, topic, tvi, ten, cvi, cen, kw in kb_docs:
            db.add(
                LearningResource(
                    slug=slug,
                    topic=topic,
                    title_vi=tvi,
                    title_en=ten,
                    content_vi=cvi,
                    content_en=cen,
                    keywords=kw,
                    is_teacher_verified=True,
                )
            )
        db.flush()

    # 8. Verified Baseline Activities, Water Bank Transactions, Map Markers & Community Posts
    if db.query(Activity).count() == 0 and demo_student and admin_user and first_school and first_class:
        a1 = Activity(
            user_id=demo_student.id,
            school_id=first_school.id,
            classroom_id=first_class.id,
            category="rainwater_harvesting",
            title="Lắp đặt thùng thu gom nước mưa tưới vườn thuốc nam trường học",
            objective="Thu nước mưa từ mái hành lang dãy B phục vụ tưới bồn cây STEM.",
            performed_at="2026-12-05",
            location_name="Trường THCS Phan Văn Trị, Gò Vấp, TP.HCM",
            team_name="Nhóm STEM 8A1",
            latitude=10.832,
            longitude=106.678,
            before_image_url="/images/hero_banner.jpg",
            after_image_url="/images/hero_banner.jpg",
            quantitative_result="Thu được 420 Lít nước mưa sau cơn mưa 28mm trên mái 18m²",
            trash_collected_kg=1.5,
            water_saved_liters=420.0,
            water_saving_type="rainwater",
            measurement_method="V = 28 mm × 18 m² × 0.83 = 418.3 L (đối chiếu vạch bồn 420 L)",
            self_evaluation="Hệ thống tách nước đầu mùa hoạt động tốt, nước trong dùng tưới cây.",
            adult_supervised=True,
            status="approved",
            awarded_points=120,
            points_locked=True,
            likes_count=14,
            comments_count=3,
        )
        a2 = Activity(
            user_id=demo_student.id,
            school_id=first_school.id,
            classroom_id=first_class.id,
            category="school_water_saving",
            title="Kiểm tra và gắn 12 đầu vòi tạo bọt khí tại khu rửa tay dãy A",
            objective="Giảm lưu lượng xả thừa khi học sinh rửa tay giờ ra chơi.",
            performed_at="2026-12-06",
            location_name="Khu rửa tay học sinh - THCS Phan Văn Trị",
            team_name="Câu lạc bộ Môi trường Xanh",
            latitude=10.833,
            longitude=106.679,
            before_image_url="/images/water_ai_lab.jpg",
            after_image_url="/images/hero_banner.jpg",
            quantitative_result="Giảm lưu lượng từ 7.5 L/phút xuống 4.5 L/phút, tiết kiệm đo thực tế 360 L/ngày",
            trash_collected_kg=0.0,
            water_saved_liters=360.0,
            water_saving_type="measured",
            measurement_method="Đo bằng ca đong định mức 2 Lít và đồng hồ bấm giây trước/sau lắp đặt",
            self_evaluation="Tia nước êm, không bắn ướt áo và tiết kiệm 40% lượng nước.",
            adult_supervised=True,
            status="approved",
            awarded_points=100,
            points_locked=True,
            likes_count=19,
            comments_count=4,
        )
        a3 = Activity(
            user_id=demo_student.id,
            school_id=first_school.id,
            classroom_id=first_class.id,
            category="safe_trash_collection",
            title="Thu gom rác nhựa ven công viên bờ kênh Tham Lương (khu vực lan can an toàn)",
            objective="Ngăn vỏ chai nhựa và túi nilon trôi xuống kênh nước.",
            performed_at="2026-12-07",
            location_name="Công viên bờ kênh Tham Lương, TP.HCM",
            team_name="Đội Tình nguyện Xanh Khối 8–9",
            latitude=10.838,
            longitude=106.665,
            before_image_url="/images/header_panorama.jpg",
            after_image_url="/images/hero_banner.jpg",
            quantitative_result="Thu gom và phân loại 14.5 kg rác nhựa & lon nhôm, tái sử dụng 85 L nước tưới cây",
            trash_collected_kg=14.5,
            water_saved_liters=85.0,
            water_saving_type="reused",
            measurement_method="Cân đồng hồ lò xo tại điểm tập kết rác tái chế dưới sự giám sát của GV",
            self_evaluation="Đảm bảo an toàn 100% trên lối đi công viên có lan can và giáo viên đi cùng.",
            adult_supervised=True,
            status="approved",
            awarded_points=65,
            points_locked=True,
            likes_count=22,
            comments_count=5,
        )
        a_pending = Activity(
            user_id=demo_student.id,
            school_id=first_school.id,
            classroom_id=first_class.id,
            category="leak_detection",
            title="Phát hiện và báo bảo vệ thay van phao bồn nước nhà vệ sinh tầng 2",
            objective="Ngăn nước rỉ liên tục qua ống xả tràn.",
            performed_at="2026-12-08",
            location_name="Khu vệ sinh tầng 2 - THCS Phan Văn Trị",
            team_name="Trần Minh Khôi (8A1)",
            latitude=10.832,
            longitude=106.678,
            before_image_url="/images/water_ai_lab.jpg",
            quantitative_result="Ước tính ngăn thất thoát 140 Lít nước sạch mỗi ngày",
            trash_collected_kg=0.0,
            water_saved_liters=140.0,
            water_saving_type="estimated",
            measurement_method="Đo cốc 500mL đầy trong 5 phút -> 6 L/giờ × 24 giờ ≈ 144 L",
            self_evaluation="Đã báo chú bảo vệ khóa van và thay gioăng mới ngay trong chiều.",
            adult_supervised=True,
            status="pending",
            awarded_points=0,
            points_locked=False,
        )
        db.add_all([a1, a2, a3, a_pending])
        db.flush()

        # Matching verified Water Bank Ledger transactions (ONLY for the 3 approved activities!)
        for act in (a1, a2, a3):
            db.add(
                WaterTransaction(
                    idempotency_key=f"activity_water_{act.id}",
                    user_id=act.user_id,
                    classroom_id=act.classroom_id,
                    school_id=act.school_id,
                    source_type="activity",
                    source_id=act.id,
                    volume_category=act.water_saving_type,
                    liters=act.water_saved_liters,
                    formula_expression=act.measurement_method,
                    method_note=act.title,
                    is_verified=True,
                    verified_by=admin_user.id,
                )
            )
        db.flush()

    # 9. Real Vietnamese Geographic Map Markers (7 distinct categories from Section IV.3)
    if db.query(MapMarker).count() == 0 and admin_user:
        markers = [
            ("Trạm khảo sát mẫu nước Sông Sài Gòn (Bến Bình Đông)", "water_survey", "river", "TP. Hồ Chí Minh", "Trường THCS Phan Văn Trị", 10.824, 106.707, "2026-12-05", 7.1, "pH sàng lọc ~7.1 (chỉ thị vạn năng), độ đục trung bình sau triều cường.", "Bờ kè thoáng, có một số lục bình trôi.", "Lấy mẫu trên bờ lan can có GV giám sát.", "Tiếp tục theo dõi pH theo tuần.", "approved"),
            ("Hệ thống thu gom nước mưa sân trường Phan Văn Trị", "verified_action", "rain", "TP. Hồ Chí Minh", "Trường THCS Phan Văn Trị", 10.832, 106.678, "2026-12-05", 6.5, "Nước mưa sau tách đầu mùa có pH ~6.5, dùng tưới vườn cây trường.", "Khuôn viên xanh sạch, bồn chứa 1.000L kín nắp chống muỗi.", "Thu 420L nước mưa tuần đầu tháng 12.", "Mở rộng thêm máng thu dãy nhà C.", "approved"),
            ("Điểm khảo sát Hồ Tây – Trích Sài", "needs_survey", "lake", "Hà Nội", "Trường THCS Chu Văn An", 21.046, 105.825, "2026-12-06", 7.8, "pH sàng lọc ~7.8, xuất hiện tảo xanh nhẹ ven bờ sau đợt nắng.", "Cần khảo sát lặp lại vào buổi sáng để đối chiếu ảnh hưởng quang hợp của tảo.", "Ghi nhận mật độ tảo ven hồ.", "Bổ sung đo đối chứng nhiệt độ và độ đục.", "approved"),
            ("Điểm phản ánh nước đục & rác nổi rạch Cầu Sơn", "pollution_alert", "river", "TP. Hồ Chí Minh", "Trường THCS Phan Văn Trị", 10.811, 106.709, "2026-12-07", 6.2, "Nước sẫm màu, có rác nhựa ứ đọng tại lưới chắn cống.", "Không xuống gần mép nước; chỉ chụp ảnh từ trên cầu đi bộ.", "Gửi báo cáo phản ánh về đoàn phường & ban dự án.", "Đề xuất đặt thùng rác phân loại và biển nhắc nhở.", "approved"),
            ("Mô hình Cột lọc nước nhiều tầng & Tưới nhỏ giọt STEM", "stem_project", "tap", "Đà Nẵng", "Trường THPT Chuyên Lê Quý Đôn", 16.074, 108.229, "2026-12-06", 7.2, "Trạm thử nghiệm lọc nước xám bồn rửa tay tưới vườn trường.", "Hoạt động ổn định, tiết kiệm ~180L/ngày.", "Chế tạo bởi CLB STEM Lý – Hóa – Sinh.", "Tích hợp thêm cảm biến độ đục ESP32.", "approved"),
            ("Điểm thu gom 14.5kg rác nhựa công viên Tham Lương", "trash_collection", "river", "TP. Hồ Chí Minh", "Trường THCS Phan Văn Trị", 10.838, 106.665, "2026-12-07", None, "Đã thu gom sạch vỏ chai PET và túi nilon dọc lối đi bộ.", "Lối đi công viên đã sạch thoáng.", "Phân loại 14.5 kg nhựa chuyển điểm tái chế.", "Duy trì đội tuần tra xanh cuối tuần.", "approved"),
            ("Điểm ghi nhận mới: Giếng nước tưới vườn hộ dân Gò Vấp", "unverified", "well", "TP. Hồ Chí Minh", "Trường THCS Phan Văn Trị", 10.841, 106.671, "2026-12-08", 6.0, "Học sinh mới gửi phiếu khảo sát pH ~6.0, đang chờ giáo viên duyệt.", "Giếng khoan dùng tưới cây cảnh.", "Đã chụp ảnh giấy chỉ thị vạn năng.", "Chờ giáo viên đối chiếu bảng chuẩn.", "pending"),
        ]
        for (
            title,
            mtype,
            wsrc,
            prov,
            sname,
            lat,
            lng,
            sdate,
            mph,
            asum,
            edesc,
            iact,
            psol,
            rstat,
        ) in markers:
            db.add(
                MapMarker(
                    user_id=demo_student.id if demo_student else admin_user.id,
                    school_id=first_school.id if first_school else None,
                    title=title,
                    marker_type=mtype,
                    water_source_type=wsrc,
                    province=prov,
                    school_name=sname,
                    latitude=lat,
                    longitude=lng,
                    survey_date=sdate,
                    before_image_url="/images/header_panorama.jpg",
                    after_image_url="/images/hero_banner.jpg",
                    measured_ph=mph,
                    analysis_summary=asum,
                    environment_description=edesc,
                    improvement_action=iact,
                    proposed_solution=psol,
                    review_status=rstat,
                )
            )
        db.flush()

    # 10. Community Posts
    if db.query(CommunityPost).count() == 0 and demo_student and admin_user:
        db.add_all(
            [
                CommunityPost(
                    user_id=demo_student.id,
                    classroom_group="Nhóm STEM 8A1",
                    topic_tag="sang-tao-stem",
                    post_type="stem_project",
                    title="Chia sẻ bản thiết kế bộ tách nước mưa đầu mùa bằng ống PVC và bóng nổi",
                    content="Nhóm mình vừa hoàn thiện bộ tách 15 lít nước mưa đầu mùa tự động đóng van bằng quả bóng nhựa rỗng bên trong ống đứng D90. Nước sau khi qua phễu lưới inox rất trong, dùng tưới bồn cây sân trường tiết kiệm hơn 400 lít tuần qua!",
                    image_url="/images/hero_banner.jpg",
                    votes_count=18,
                    reactions_count=24,
                    comments_count=2,
                    moderation_status="visible",
                ),
                CommunityPost(
                    user_id=admin_user.id,
                    classroom_group="Cộng đồng chung",
                    topic_tag="khao-sat-nuoc",
                    post_type="water_tip",
                    title="Hướng dẫn chụp ảnh giấy chỉ thị màu pH đạt độ chính xác cao trong WATER AI SCAN",
                    content="Các em lưu ý 3 nguyên tắc vàng khi phân tích mẫu nước: (1) Chờ đúng 15 giây sau khi nhúng giấy thử; (2) Đặt giấy thử cạnh tờ giấy trắng tham chiếu dưới ánh sáng tự nhiên ban ngày, tránh bóng đổ hoặc đèn flash chói trực tiếp; (3) Không bao giờ kết luận nước uống được chỉ dựa vào pH!",
                    image_url="/images/water_ai_lab.jpg",
                    votes_count=31,
                    reactions_count=42,
                    comments_count=5,
                    moderation_status="visible",
                ),
            ]
        )
        db.flush()

    # 11. System Settings & API Provider Manager Registry (Section XV)
    if db.query(SystemSetting).count() == 0:
        providers = {
            "openstreetmap_tiles": {"endpoint": "https://tile.openstreetmap.org/{z}/{x}/{y}.png", "policy": "Max 2 req/s, browser tile viewing only, never bulk scrape, © OpenStreetMap contributors", "cache_ttl_sec": 86400, "fallback": "Local GeoJSON vector rivers boundary"},
            "nominatim_geocoding": {"endpoint": settings.NOMINATIM_BASE_URL, "policy": "Max 1 req/sec with school User-Agent & server cache", "cache_ttl_sec": 604800, "fallback": "Built-in 63 Vietnam provinces coordinate directory"},
            "open_meteo_weather": {"endpoint": settings.OPEN_METEO_BASE_URL, "policy": "Non-commercial educational weather & rainfall forecast", "cache_ttl_sec": 1800, "fallback": "Seasonal local rainfall averages"},
            "vieneu_tts": {"endpoint": settings.VIENEU_TTS_URL, "policy": "Local open-source pnnbao97/VieNeu-TTS v3 Turbo + SHA-256 WAV cache", "cache_ttl_sec": 2592000, "fallback": "Web Speech API / espeak-ng"},
            "water_assistant_ai": {"endpoint": settings.OLLAMA_BASE_URL, "policy": "1. Teacher-verified RAG KB -> 2. Local Ollama -> 3. Optional Gemini (zero PII sent)", "cache_ttl_sec": 3600, "fallback": "Verified internal bilingual RAG engine"},
        }
        db.add(
            SystemSetting(
                key="api_provider_manager",
                value_json=json.dumps(providers, ensure_ascii=False),
                description="Quản lý trạng thái, giới hạn tần suất, bộ nhớ đệm và dự phòng các API mã nguồn mở",
            )
        )
    db.commit()
