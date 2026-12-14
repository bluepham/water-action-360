import json
from sqlalchemy.orm import Session

from app.models.cva_bot_entities import (
    CvaEpisode,
    CvaEpisodeProgress,
    CvaKnowledgeCard,
    CvaMission,
    CvaMissionSubmission,
)
from app.models.entities import Badge, User

CVA_6_BADGES = [
    (
        "cva_explorer",
        "Nhà khám phá",
        "Explorer",
        "Hoàn thành tập truyện 3D & phim hoạt hình khoa học cùng CVA Bot",
        "Complete your first 3D Comic & Science Animation with CVA Bot",
        "/models/badge_01_explorer.glb",
        "#1D4ED8",
        "points",
        30,
    ),
    (
        "cva_water_hero",
        "Dũng sĩ giọt nước",
        "Water Hero",
        "Tiết kiệm xác minh từ 50 Lít nước qua hành động thực tế",
        "Save 50+ teacher-verified liters of water through real missions",
        "/models/badge_02_water_hero.glb",
        "#0284C7",
        "water_liters",
        50,
    ),
    (
        "cva_young_scientist",
        "Nhà khoa học nhí",
        "Young Scientist",
        "Thực hiện phân tích mẫu nước AI hoặc thí nghiệm chỉ thị màu pH",
        "Analyze a water sample in AI Water Lab or pH indicator experiment",
        "/models/badge_03_young_scientist.glb",
        "#7C3AED",
        "scan_count",
        1,
    ),
    (
        "cva_green_warrior",
        "Chiến binh xanh",
        "Green Warrior",
        "Hoàn thành nhiệm vụ bảo vệ môi trường nước được Giáo viên xác nhận",
        "Complete teacher-verified green water protection missions",
        "/models/badge_04_green_warrior.glb",
        "#16A34A",
        "activities",
        2,
    ),
    (
        "cva_stem_innovator",
        "Nhà sáng tạo STEM",
        "STEM Innovator",
        "Thực hành phòng mô phỏng STEM 3D & chế tạo giải pháp lọc/thu nước",
        "Master interactive 3D STEM simulations & water filtration prototypes",
        "/models/badge_05_stem_innovator.glb",
        "#D97706",
        "stem_count",
        1,
    ),
    (
        "cva_life_ambassador",
        "Đại sứ sự sống",
        "Life Ambassador",
        "Đạt 350 Điểm tri thức xanh và lan tỏa thông điệp bảo vệ nguồn nước",
        "Reach 350 Knowledge Green Points as a Water & Life Ambassador",
        "/models/badge_06_life_ambassador.glb",
        "#0D9488",
        "points",
        350,
    ),
]


EPISODES_DATA = [
    {
        "num": 1,
        "slug": "ep01_secret_of_water_drop",
        "title_vi": "Bí mật của giọt nước",
        "title_en": "The Secret of a Water Drop",
        "theme_vi": "Vòng tuần hoàn của nước & Sự sống trên Trái Đất",
        "theme_en": "The Hydrological Cycle & Life on Earth",
        "stem_slug": "model_07_water_cycle",
        "badge": "cva_explorer",
        "takeaway_vi": "Chỉ chưa đến 1% nước trên Trái Đất là nước ngọt dễ tiếp cận cho con người và sinh vật trên cạn.",
        "takeaway_en": "Less than 1% of Earth's water is accessible freshwater supporting terrestrial life.",
        "panels": [
            {"panel": 1, "speaker": "nam", "scene": "waterfall", "vi": "Chào các bạn! Mình là CVA Bot Nam. Đố bạn biết giọt nước trong ly của chúng ta đã du hành hàng triệu năm qua đâu?", "en": "Hi friends! I'm CVA Bot Boy. Can you guess how the water drop in our cup traveled for millions of years?"},
            {"panel": 2, "speaker": "nu", "scene": "evaporation", "vi": "Mình là CVA Bot Nữ đây! Nhờ năng lượng Mặt Trời, nước từ sông biển bốc hơi lên cao và ngưng tụ thành những đám mây trắng xốp.", "en": "I'm CVA Bot Girl! Powered by solar heat, water evaporates from oceans and rivers and condenses into clouds."},
            {"panel": 3, "speaker": "nam", "scene": "rain_forest", "vi": "Khi mây đủ nặng, mưa rơi xuống cánh rừng xanh! Rễ cây giữ nước thấm sâu bổ cập cho mạch nước ngầm mát lành.", "en": "When clouds grow heavy, rain falls onto green forests! Plant roots help water infiltrate into underground aquifers."},
            {"panel": 4, "speaker": "nu", "scene": "mission_call", "vi": "Nhưng chưa tới 1% nước trên Trái Đất là nước ngọt dùng được ngay. Hãy cùng tụi mình khám phá mô phỏng 3D và làm nhiệm vụ Tập 1 nhé!", "en": "Yet less than 1% of Earth's water is usable freshwater. Let's explore the 3D simulation and start Episode 1's mission!"},
        ],
        "film_scenes": [
            {"t": "00:00", "mode": "evaporation", "cc_vi": "Bức xạ Mặt Trời làm các phân tử H₂O trên mặt hồ và đại dương bốc hơi bay lên khí quyển.", "cc_en": "Solar radiation causes H₂O molecules on lakes and oceans to evaporate into the atmosphere."},
            {"t": "00:55", "mode": "condensation", "cc_vi": "Gặp tầng không khí lạnh trên cao, hơi nước ngưng tụ quanh hạt nhân tạo thành mây.", "cc_en": "Meeting cooler upper air, water vapor condenses into cloud droplets."},
            {"t": "01:50", "mode": "precipitation", "cc_vi": "Mưa rơi xuống sườn núi, tạo dòng chảy mặt và thấm qua thảm thực vật rừng vào tầng chứa nước ngầm.", "cc_en": "Rain falls on mountains, creating surface streams and infiltrating through forest soil into aquifers."},
            {"t": "02:50", "mode": "summary", "cc_vi": "Bảo vệ cây xanh đầu nguồn chính là bảo vệ vòng tuần hoàn nước bền vững!", "cc_en": "Protecting watershed forests sustains the natural water cycle!"},
        ],
        "missions": [
            ("survey", "Khảo sát các nguồn sử dụng nước trong gia đình 1 ngày", "Audit 1-Day Household Water Usage", "Ghi lại các thiết bị dùng nước trong nhà và tìm hoạt động tiêu tốn nhiều nước nhất.", 35, 15.0, "estimated"),
            ("experiment", "Thực hành thí nghiệm ngưng tụ hơi nước mini", "Mini Water Condensation Experiment", "Quan sát hơi nước ấm ngưng tụ trên nắp cốc lạnh minh họa quá trình tạo mưa.", 40, 5.0, "measured"),
            ("action", "Tắt vòi nước khi chải răng & rửa tay bằng lượng vừa đủ", "Turn Off Taps While Brushing Teeth", "Thực hiện cùng gia đình trong ngày và chụp ảnh góc nhắc nhở tiết kiệm nước.", 50, 24.0, "measured"),
        ],
    },
    {
        "num": 2,
        "slug": "ep02_crying_water_tap",
        "title_vi": "Chiếc vòi nước biết khóc",
        "title_en": "The Crying Water Tap",
        "theme_vi": "Phát hiện rò rỉ đường ống & Ngăn thất thoát nước sạch",
        "theme_en": "Pipe Leak Detection & Preventing Clean Water Loss",
        "stem_slug": "model_05_leak_detector",
        "badge": "cva_water_hero",
        "takeaway_vi": "Một chiếc vòi nhỏ giọt mỗi giây 1 giọt có thể làm lãng phí hơn 20 lít nước sạch mỗi ngày!",
        "takeaway_en": "A faucet dripping just one drop per second wastes over 20 liters of clean water every single day!",
        "panels": [
            {"panel": 1, "speaker": "nam", "scene": "leaking_tap", "vi": "Lắng nghe kìa CVA Bot Nữ! Tí tách... tí tách... Chiếc vòi ở bồn rửa tay cuối hành lang đang 'khóc' suốt giờ ra chơi!", "en": "Listen, CVA Bot Girl! Drip... drip... The washbasin tap down the hallway has been 'crying' all recess!"},
            {"panel": 2, "speaker": "nu", "scene": "measuring_cup", "vi": "Hãy lấy cốc đong 250 mL và đồng hồ bấm giây đo thử nhé! Chỉ 15 phút mà cốc đã đầy ắp nước rồi.", "en": "Let's test with a 250 mL measuring cup and a stopwatch! In just 15 minutes, the cup is completely full."},
            {"panel": 3, "speaker": "nam", "scene": "math_calc", "vi": "Tính ra 1 giờ mất 1 Lít, một ngày mất 24 Lít, cả tháng thất thoát hơn 720 Lít nước sạch chỉ vì một gioăng cao su mòn!", "en": "That's 1 Liter per hour, 24 Liters a day, and 720 Liters wasted a month from one worn rubber washer!"},
            {"panel": 4, "speaker": "nu", "scene": "fix_valve", "vi": "Khóa chặt vòi và báo thầy cô/chú bảo vệ thay gioăng ngay thôi! Tới lượt các bạn làm Thám tử săn vòi rò rỉ tại trường nhé!", "en": "Let's close the tap tightly and report worn gaskets immediately! Now it's your turn to be a School Leak Detective!"},
        ],
        "film_scenes": [
            {"t": "00:00", "mode": "drip_zoom", "cc_vi": "Quan sát cận cảnh gioăng cao su bị lão hóa khiến dòng nước rỉ qua khe van dù đã vặn tay khóa.", "cc_en": "Close-up of a worn valve gasket letting water seep past a closed faucet handle."},
            {"t": "01:05", "mode": "meter_spin", "cc_vi": "Cách kiểm tra rò rỉ ngầm: khóa toàn bộ vòi trong nhà và quan sát kim đồng hồ nước tổng.", "cc_en": "Hidden leak test: close every tap indoors and watch the master water meter dial."},
            {"t": "02:10", "mode": "aerator", "cc_vi": "Lắp đầu tạo bọt khí (Aerator) giúp trộn khí vào tia nước, rửa sạch êm mà giảm 35–45% lưu lượng.", "cc_en": "Installing a faucet aerator mixes air into the stream, cutting water usage by 35–45%."},
            {"t": "03:05", "mode": "summary", "cc_vi": "Mỗi vết rò được sửa kịp thời cứu hàng nghìn lít nước sạch cho cộng đồng!", "cc_en": "Every repaired leak saves thousands of liters of clean water!"},
        ],
        "missions": [
            ("survey", "Khảo sát vòi nước trong lớp học và khu rửa tay trường", "Inspect School Washroom Faucets", "Kiểm tra các vòi nước, bồn cầu tại trường/nhà, ghi nhận vị trí vòi chưa khóa kỹ hoặc rỉ giọt.", 50, 20.0, "measured"),
            ("experiment", "Đo lưu lượng vòi nước trước và sau khi điều chỉnh van", "Measure Faucet Flow Rate (L/min)", "Dùng ca đong 1–2 Lít và đồng hồ bấm giây tính Lưu lượng = Thể tích / Thời gian.", 45, 18.0, "measured"),
            ("action", "Dán nhãn nhắc 'Khóa vòi nhẹ tay – Cứu ngay giọt nước'", "Place Water-Saving Reminder Stickers", "Thiết kế và dán nhãn nhắc nhở tiết kiệm nước tại bồn rửa tay gia đình hoặc lớp học.", 40, 30.0, "estimated"),
        ],
    },
    {
        "num": 3,
        "slug": "ep03_river_crying_for_help",
        "title_vi": "Dòng sông đang kêu cứu",
        "title_en": "The River Crying for Help",
        "theme_vi": "Ô nhiễm rác nhựa, Phú dưỡng & Giải cứu hệ sinh thái nước",
        "theme_en": "Plastic Pollution, Eutrophication & Restoring Aquatic Ecosystems",
        "stem_slug": "model_08_river_ecosystem",
        "badge": "cva_green_warrior",
        "takeaway_vi": "Rác nhựa làm tắc cống thoát nước và phân rã thành vi nhựa; chất thải hữu cơ dư thừa gây phú dưỡng làm cạn oxy hòa tan (DO) của cá.",
        "takeaway_en": "Plastic litter clogs drains and fragments into microplastics; excess nutrients cause algal blooms that deplete dissolved oxygen (DO).",
        "panels": [
            {"panel": 1, "speaker": "nam", "scene": "polluted_river", "vi": "Ôi! Dòng sông bị ô nhiễm nặng quá! Chai nhựa nổi lềnh bềnh và mặt nước phủ đầy váng tảo xanh đặc quánh.", "en": "Oh no! The river is heavily polluted! Plastic bottles are floating everywhere and thick green algae covers the surface."},
            {"panel": 2, "speaker": "nu", "scene": "ecosystem_explain", "vi": "Chúng ta cần làm gì để giúp dòng sông sạch lại? Trước hết phải hiểu nguyên nhân: nước thải giàu dinh dưỡng làm tảo bùng phát hút cạn oxy của đàn cá!", "en": "What must we do to restore the river? Nutrient-rich runoff triggers algal blooms that suffocate fish by depleting dissolved oxygen!"},
            {"panel": 3, "speaker": "nam", "scene": "safe_cleanup", "vi": "Hãy bắt đầu từ trên bờ an toàn! Phân loại rác nhựa tại nguồn và tuyệt đối không xả rác hay đổ dầu mỡ xuống miệng cống thoát nước mưa.", "en": "Let's act safely on land! Sort plastic waste at the source and never dump trash or cooking oil down storm drains."},
            {"panel": 4, "speaker": "nu", "scene": "green_map_pin", "vi": "Các bạn nhớ đánh dấu điểm thu gom rác và khảo sát lên Bản đồ xanh 360 dưới sự giám sát an toàn của người lớn nhé!", "en": "Pin your safe shoreline cleanup and observations onto Green Map 360 with adult supervision!"},
        ],
        "film_scenes": [
            {"t": "00:00", "mode": "storm_drain", "cc_vi": "Túi nilon và vỏ chai vứt trên đường phố bị mưa cuốn qua cống thoát nước chảy thẳng ra kênh sông.", "cc_en": "Street litter washes through storm drains straight into urban canals and rivers."},
            {"t": "01:10", "mode": "eutrophication", "cc_vi": "Hiện tượng phú dưỡng: dư thừa Nitrat & Photphat làm tảo nở hoa, che khuất ánh sáng và làm giảm oxy hòa tan ban đêm.", "cc_en": "Eutrophication: excess N & P trigger algal blooms, blocking light and crashing nighttime dissolved oxygen."},
            {"t": "02:20", "mode": "trash_skimmer", "cc_vi": "Thiết bị phao nổi năng lượng mặt trời thu gom rác mặt nước trước khi nhựa vỡ vụn thành vi nhựa.", "cc_en": "Solar floating skimmers capture surface plastics before microplastic fragmentation."},
            {"t": "03:15", "mode": "summary", "cc_vi": "Phân loại rác đúng thùng hôm nay – Trả lại dòng sông xanh ngày mai!", "cc_en": "Sort waste properly today – Restore clean rivers tomorrow!"},
        ],
        "missions": [
            ("survey", "Ghi nhận 1 điểm quan sát môi trường nước lên Bản đồ xanh", "Log a Waterway Observation on Green Map", "Quan sát từ vị trí trên bờ có lan can an toàn cùng người lớn và mô tả màu sắc, rác nổi.", 45, 0.0, "estimated"),
            ("action", "Thu gom & phân loại rác nhựa tại sân trường / công viên", "Sort & Collect Recyclable Plastics Safely", "Thu gom vỏ chai nhựa, lon nhôm tại khu vực khô ráo an toàn ngăn trôi xuống cống.", 55, 15.0, "reused"),
            ("action", "Thu gom dầu ăn thừa / pin cũ đúng điểm xử lý nguy hại", "Safe Disposal of Used Oil & Batteries", "Gom dầu chiên thừa vào chai kín thay vì đổ xuống bồn rửa chén gây ô nhiễm nước.", 50, 35.0, "estimated"),
        ],
    },
    {
        "num": 4,
        "slug": "ep04_color_science_lab",
        "title_vi": "Phòng thí nghiệm sắc màu",
        "title_en": "The Color Science Lab",
        "theme_vi": "Chất chỉ thị màu pH, Anthocyanin tự nhiên & Thị giác máy tính AI",
        "theme_en": "pH Color Indicators, Natural Anthocyanins & AI Computer Vision",
        "stem_slug": "model_04_ph_experiment",
        "badge": "cva_young_scientist",
        "takeaway_vi": "Sắc tố Anthocyanin trong bắp cải tím & hoa đậu biếc đổi màu theo độ pH; AI dùng không gian màu CIE LAB (ΔE00) để đọc màu chính xác hơn mắt thường dưới ánh sáng khác nhau.",
        "takeaway_en": "Anthocyanins in red cabbage and butterfly pea shift color with pH; AI uses white-balanced CIE LAB (ΔE00) for illumination-robust screening.",
        "panels": [
            {"panel": 1, "speaker": "nu", "scene": "ph_lab", "vi": "Chào mừng tới Phòng thí nghiệm sắc màu! Chỉ với bắp cải tím hoặc giấy chỉ thị vạn năng, giọt nước sẽ tiết lộ tính axit hay kiềm ngay lập tức!", "en": "Welcome to the Color Science Lab! With red cabbage extract or universal pH strips, water reveals its acidity or alkalinity!"},
            {"panel": 2, "speaker": "nam", "scene": "color_spectrum", "vi": "Ồ kỳ diệu quá! Nước chanh làm dịch bắp cải hóa đỏ hồng (pH ~ 3), nước máy sạch giữ màu tím/xanh lục (pH ~ 7), còn nước xà phòng hóa xanh tím kiềm!", "en": "Amazing! Lemon juice turns it pink-red (pH ~ 3), tap water stays neutral (~7), and soapy water shifts alkaline!"},
            {"panel": 3, "speaker": "nu", "scene": "ai_camera", "vi": "Khi chụp vào WATER AI SCAN, các bạn nhớ đặt cạnh tờ giấy trắng và chờ đúng 15 giây để thuật toán CIEDE2000 cân bằng trắng chuẩn xác nhé!", "en": "When scanning in WATER AI SCAN, place the strip beside a white sheet after 15 seconds so CIEDE2000 white-balances accurately!"},
            {"panel": 4, "speaker": "nam", "scene": "safety_rule", "vi": "Và nhớ quy tắc vàng của nhà khoa học: pH = 7 chỉ là sàng lọc học tập, tuyệt đối KHÔNG kết luận nước uống được trực tiếp chỉ qua màu giấy thử!", "en": "And remember the scientist's golden rule: pH = 7 is screening only—NEVER declare water drinkable based solely on strip color!"},
        ],
        "film_scenes": [
            {"t": "00:00", "mode": "ph_scale", "cc_vi": "Thang đo pH từ 0 đến 14 biểu thị nồng độ ion H⁺ trong dung dịch: <7 Axit, =7 Trung tính, >7 Kiềm.", "cc_en": "The pH 0–14 scale measures H⁺ ion activity: <7 Acidic, 7 Neutral, >7 Alkaline."},
            {"t": "01:00", "mode": "anthocyanin", "cc_vi": "Chiết xuất sắc tố Anthocyanin an toàn từ lá bắp cải tím và hoa đậu biếc bằng nước ấm.", "cc_en": "Extracting natural anthocyanin indicator pigments from red cabbage and butterfly pea flowers."},
            {"t": "02:05", "mode": "ciede2000", "cc_vi": "Cân bằng trắng Von Kries loại bỏ ám vàng đèn phòng, chuyển RGB sang CIE L*a*b* tính sai khác màu ΔE00.", "cc_en": "Von Kries white balance corrects lamp tint before converting RGB to CIE L*a*b* for ΔE00 matching."},
            {"t": "03:00", "mode": "summary", "cc_vi": "Kết hợp chỉ thị màu với tư duy kiểm chứng khoa học trung thực!", "cc_en": "Combine colorimetric testing with rigorous scientific critical thinking!"},
        ],
        "missions": [
            ("experiment", "Thực hiện thí nghiệm giấy chỉ thị pH trên WATER AI SCAN", "Analyze a Real pH Strip in WATER AI SCAN", "Kiểm tra 1 mẫu nước máy hoặc nước mưa bằng giấy thử pH và lưu phiếu phân tích AI.", 45, 0.0, "measured"),
            ("experiment", "Chế tạo dung dịch chỉ thị tự nhiên từ bắp cải tím / đậu biếc", "Make Natural Anthocyanin Indicator at Home", "Thử sự đổi màu trên giấm/chanh, nước lọc và nước baking soda, chụp ảnh dãy sắc màu.", 55, 5.0, "measured"),
            ("survey", "So sánh pH nước mưa và nước máy sinh hoạt tại địa phương", "Compare Local Rainwater vs. Tap Water pH", "Ghi nhận sự chênh lệch pH tự nhiên của nước mưa (thường pH 5.6–6.5) so với nước máy.", 45, 10.0, "rainwater"),
        ],
    },
    {
        "num": 5,
        "slug": "ep05_tiny_water_plant",
        "title_vi": "Nhà máy lọc nước tí hon",
        "title_en": "The Tiny Water Treatment Plant",
        "theme_vi": "Cơ chế lọc đa tầng: Sỏi – Cát thạch anh – Than hoạt tính",
        "theme_en": "Multi-Layer Filtration: Gravel – Quartz Sand – Activated Carbon",
        "stem_slug": "model_02_filtration",
        "badge": "cva_stem_innovator",
        "takeaway_vi": "Sỏi và cát mịn giữ lại hạt cặn lơ lửng theo cơ chế lọc cơ học, còn than hoạt tính có cấu trúc mao quản rỗng khổng lồ giúp hấp phụ mùi và chất màu hữu cơ.",
        "takeaway_en": "Gravel and fine sand trap suspended solids mechanically, while porous activated carbon adsorbs odors and dissolved organic pigments.",
        "panels": [
            {"panel": 1, "speaker": "nam", "scene": "turbid_water", "vi": "Xem chậu nước mưa thu từ sân vừa đục vừa có lá vụn này! Làm sao biến chai nhựa tái chế thành 'Nhà máy lọc nước tí hon' đây?", "en": "Look at this muddy runoff water! How can we turn a recycled bottle into a 'Tiny Water Treatment Plant'?"},
            {"panel": 2, "speaker": "nu", "scene": "filter_layers", "vi": "Bí quyết nằm ở thứ tự 5 tầng vật liệu! Dưới đáy là bông/vải lọc và sỏi đỡ, tiếp theo là than hoạt tính, cát mịn và trên cùng là sỏi lớn phân phối nước.", "en": "The secret is the 5-layer sequence! Filter cotton and support gravel at the bottom, then activated carbon, fine sand, and coarse top gravel."},
            {"panel": 3, "speaker": "nam", "scene": "adsorption", "vi": "Than hoạt tính có hàng triệu lỗ rỗng li ti như miếng bọt biển phân tử, hút giữ mùi hôi và màu lạ cực kỳ hiệu quả!", "en": "Activated carbon has millions of microscopic pores acting like a molecular sponge to adsorb odors and organic colors!"},
            {"panel": 4, "speaker": "nu", "scene": "filtered_use", "vi": "Nước sau lọc trong veo rất tuyệt để tưới vườn cây trường học! Nhớ rằng muốn uống thì phải qua xử lý khử trùng vi sinh đạt chuẩn nhé!", "en": "The clear filtrate is great for watering school gardens! Remember: drinking water always requires certified disinfection!"},
        ],
        "film_scenes": [
            {"t": "00:00", "mode": "coarse_straining", "cc_vi": "Tầng 1 – Sỏi thô giảm áp lực dòng chảy, giữ lá mục và rác kích thước lớn.", "cc_en": "Stage 1 – Coarse gravel cushions inflow and traps large debris."},
            {"t": "01:00", "mode": "sand_filtration", "cc_vi": "Tầng 2 – Cát thạch anh mịn giữ lại bùn đất và hạt keo lơ lửng làm giảm độ đục.", "cc_en": "Stage 2 – Fine quartz sand captures silt and suspended particles, lowering turbidity."},
            {"t": "02:00", "mode": "carbon_pores", "cc_vi": "Tầng 3 – Cơ chế hấp phụ bề mặt trên mao quản than hoạt tính loại bỏ mùi và hợp chất hữu cơ.", "cc_en": "Stage 3 – Surface adsorption inside activated carbon micropores removes odors and organics."},
            {"t": "03:10", "mode": "summary", "cc_vi": "Ứng dụng lọc nước xám tái sử dụng tưới cây xanh tiết kiệm hàng trăm lít nước!", "cc_en": "Apply multi-layer filtration to reuse greywater for lush school gardens!"},
        ],
        "missions": [
            ("experiment", "Tháo lắp & tối ưu độ dày cột lọc trong Phòng STEM 3D", "Optimize Filter Column Layers in 3D STEM Lab", "Thực hành Mô hình 02 để giảm độ đục mô phỏng xuống dưới 15% và hoàn thành bài trắc nghiệm.", 40, 0.0, "estimated"),
            ("action", "Chế tạo mô hình cột lọc nước mini từ vỏ chai PET tái chế", "Build a Recycled PET Bottle Multi-Layer Filter", "Sử dụng sỏi rửa sạch, cát, than hoạt tính và bông gòn thử lọc mẫu nước đục tưới cây.", 65, 25.0, "reused"),
            ("experiment", "Đối chiếu độ trong & pH mẫu nước Trước và Sau khi lọc", "Compare Turbidity & pH Before vs. After Filtration", "Chụp ảnh đối chiếu 2 cốc trước – sau lọc và kiểm tra pH trên WATER AI SCAN.", 50, 15.0, "reused"),
        ],
    },
    {
        "num": 6,
        "slug": "ep06_water_rebirth_and_plants",
        "title_vi": "Hành trình tái sinh của nước",
        "title_en": "The Rebirth Journey of Water",
        "theme_vi": "Tái sử dụng nước, Tưới nhỏ giọt & Sinh lý nước ở Thực vật (Rễ – Mạch gỗ – Khí khổng)",
        "theme_en": "Water Reuse, Drip Irrigation & Plant Water Physiology (Root Hair – Xylem – Stomata)",
        "stem_slug": "model_03_drip_irrigation",
        "badge": "cva_water_hero",
        "takeaway_vi": "Lông hút rễ hấp thụ nước theo cơ chế thẩm thấu, dẫn lên mạch gỗ (Xylem) và thoát hơi qua khí khổng (Stomata). Tưới nhỏ giọt sát gốc giúp giảm bay hơi lãng phí tới 55%.",
        "takeaway_en": "Root hairs absorb water via osmosis, transport it up xylem vessels, and transpire via stomata. Root-zone drip irrigation cuts evaporation loss by 55%.",
        "panels": [
            {"panel": 1, "speaker": "nu", "scene": "rice_water", "vi": "Đừng đổ chậu nước vo gạo và nước rửa rau lần cuối đi nhé CVA Bot Nam! Đó là nguồn 'nước tái sinh' tuyệt vời cho khu vườn đấy!", "en": "Don't pour away that clean vegetable and rice rinse water, CVA Bot Boy! It's nutritious 'reborn water' for our garden!"},
            {"panel": 2, "speaker": "nam", "scene": "root_xylem", "vi": "Khi tưới vào gốc, hàng triệu tế bào lông hút (Root hair) hút nước bằng thẩm thấu rồi đưa thẳng lên mạch gỗ (Xylem) nuôi xanh từng chiếc lá!", "en": "At the roots, millions of root hairs absorb water by osmosis and send it up xylem tubes to nourish every leaf!"},
            {"panel": 3, "speaker": "nu", "scene": "stomata_sun", "vi": "Nếu tưới tràn giữa trưa nắng gắt, nước bốc hơi mất hết mà khí khổng (Stomata) trên lá cũng đóng lại để tự vệ! Tưới nhỏ giọt sáng sớm mới là chuẩn STEM!", "en": "Flood-watering at midday wastes water to evaporation while leaf stomata close! Early-morning drip irrigation is smart STEM!"},
            {"panel": 4, "speaker": "nam", "scene": "hydroponics", "vi": "Chúng mình còn có thể làm bộ tưới nhỏ giọt từ chai nhựa hoặc trồng rau thủy canh Kratky tuần hoàn nước cực kỳ tiết kiệm nữa!", "en": "We can even craft a recycled drip irrigator or grow Kratky hydroponic greens using minimal water!"},
        ],
        "film_scenes": [
            {"t": "00:00", "mode": "osmosis_root", "cc_vi": "Hấp thụ nước qua lông hút theo chênh lệch thế nước (thẩm thấu) và lưu ý tránh bón phân quá đặc gây héo rễ.", "cc_en": "Osmotic water uptake by root hairs—and why overly concentrated fertilizer causes plasmolysis wilting."},
            {"t": "01:05", "mode": "xylem_stomata", "cc_vi": "Động lực dòng mạch gỗ (Xylem) và cơ chế đóng mở tế bào khí khổng (Stomata) điều tiết thoát hơi nước.", "cc_en": "Xylem sap ascent driven by transpiration pull and guard-cell stomatal regulation."},
            {"t": "02:10", "mode": "drip_vs_flood", "cc_vi": "So sánh định lượng: Tưới nhỏ giọt sát vùng rễ tiết kiệm 45–60% nước so với tưới vòi phun tràn.", "cc_en": "Quantitative comparison: Root-zone drip emitters save 45–60% water compared to surface hosing."},
            {"t": "03:10", "mode": "summary", "cc_vi": "Tái sử dụng nước rửa rau sạch mỗi ngày giúp gia đình tiết kiệm 30–50 lít nước!", "cc_en": "Reusing clean vegetable rinse water daily saves 30–50 liters per household!"},
        ],
        "missions": [
            ("action", "Thu gom nước vo gạo / nước rửa rau sạch tưới cây tại nhà", "Reuse Clean Rice & Vegetable Rinse Water for Plants", "Đo thể tích chậu nước tái sử dụng trong ngày bằng ca đong và chụp ảnh tưới cây.", 45, 25.0, "reused"),
            ("action", "Chế tạo bình tưới nhỏ giọt tự động cho chậu cây lớp học", "Craft a Recycled Drip Irrigation Bottle", "Điều chỉnh tốc độ nhỏ giọt sát gốc cây và so sánh độ ẩm đất với tưới tràn.", 60, 35.0, "measured"),
            ("experiment", "Thử nghiệm trồng rau mầm / thủy canh tĩnh tiết kiệm nước", "Grow Sprouts or Static Kratky Hydroponic Greens", "Theo dõi chiều cao cây, hệ rễ và lượng nước tiêu thụ cực thấp trong 7 ngày.", 55, 30.0, "measured"),
        ],
    },
    {
        "num": 7,
        "slug": "ep07_zero_waste_green_school",
        "title_vi": "Ngôi trường xanh không lãng phí",
        "title_en": "Zero-Waste Green School",
        "theme_vi": "Thu gom nước mưa mái trường & Khuôn viên tuần hoàn nước",
        "theme_en": "Campus Rainwater Harvesting & Circular Water Architecture",
        "stem_slug": "model_01_rainwater",
        "badge": "cva_stem_innovator",
        "takeaway_vi": "Thể tích nước mưa thu gom V (Lít) = Lượng mưa (mm) × Diện tích mái (m²) × Hệ số thu gom (0.80–0.90), kết hợp bộ tách nước mưa đầu mùa để loại bụi mái.",
        "takeaway_en": "Rainwater harvest V (L) = Rainfall (mm) × Roof Area (m²) × Runoff Coefficient (0.80–0.90), paired with a first-flush diverter.",
        "panels": [
            {"panel": 1, "speaker": "nam", "scene": "school_rain", "vi": "Mưa rào xuống mái trường rộng 200 m² kìa! Bạn có biết chỉ một cơn mưa 30 mm mang tới bao nhiêu lít nước trời cho không?", "en": "A rainstorm is falling on our 200 m² school roof! Do you know how many liters a single 30 mm shower delivers?"},
            {"panel": 2, "speaker": "nu", "scene": "rain_formula", "vi": "Áp dụng công thức STEM ngay: 30 mm × 200 m² × hệ số 0.85 = 5.100 Lít nước! Đủ tưới mát cả vườn trường suốt hai tuần liền!", "en": "Use the STEM formula: 30 mm × 200 m² × 0.85 = 5,100 Liters! Enough to irrigate the school garden for two weeks!"},
            {"panel": 3, "speaker": "nam", "scene": "first_flush", "vi": "Và đừng quên lắp 'Bộ tách nước mưa đầu mùa' (First-Flush Diverter) để dẫn dòng nước rửa bụi lá trên mái đầu tiên ra riêng nhé!", "en": "And install a First-Flush Diverter to separate the initial dusty roof-wash water before filling the storage tank!"},
            {"panel": 4, "speaker": "nu", "scene": "lid_safety", "vi": "Bồn chứa nước mưa phải luôn đậy nắp lưới kín để ngăn muỗi vằn đẻ trứng, vừa xanh vừa bảo vệ sức khỏe học đường!", "en": "Always cover rainwater tanks with tight mesh lids to prevent mosquitoes—keeping our green school healthy and safe!"},
        ],
        "film_scenes": [
            {"t": "00:00", "mode": "roof_catchment", "cc_vi": "Cách đo diện tích hình chiếu bằng của mái thu nước mưa và chọn máng xối phù hợp.", "cc_en": "Calculating horizontal roof catchment area and sizing gutters."},
            {"t": "01:00", "mode": "ball_diverter", "cc_vi": "Cơ chế bóng nổi tự động đóng ống tách nước đầu mùa khi đầy khoang chứa bụi bẩn.", "cc_en": "Floating-ball valve mechanism automatically sealing the first-flush chamber once full."},
            {"t": "02:05", "mode": "reed_bed", "cc_vi": "Kết hợp bồn cây thủy sinh lọc nước rửa tay và bể chứa nước mưa tưới sân trường.", "cc_en": "Integrating planted reed beds and rainwater cisterns across a green school campus."},
            {"t": "03:05", "mode": "summary", "cc_vi": "Mỗi ngôi trường xanh là một pháo đài tiết kiệm tài nguyên nước!", "cc_en": "Every green school becomes a living hub of water conservation!"},
        ],
        "missions": [
            ("experiment", "Tính tiềm năng thu nước mưa mái nhà/lớp học bằng công thức", "Calculate Your Roof's Rainwater Potential", "Đo/ước lượng diện tích mái (m²) nhân với lượng mưa địa phương và đối chiếu trên Ngân hàng nước.", 45, 50.0, "rainwater"),
            ("action", "Hứng và sử dụng nước mưa sạch tưới cây cảnh gia đình/trường", "Harvest Rainwater for Garden Plants (Mosquito-Safe)", "Thu nước mưa vào xô/thùng có nắp đậy an toàn để tưới cây thay cho nước máy.", 60, 65.0, "rainwater"),
            ("survey", "Lập bản đề xuất cải tạo 1 góc 'Trường học xanh tuần hoàn nước'", "Propose a School Water-Saving Upgrade Spot", "Chụp ảnh khu vực mái hiên hoặc bồn rửa tay trường và đề xuất phương án thu gom/tiết kiệm.", 50, 30.0, "estimated"),
        ],
    },
    {
        "num": 8,
        "slug": "ep08_life_ambassador",
        "title_vi": "Đại sứ sự sống",
        "title_en": "The Life Ambassador",
        "theme_vi": "Nước với Cơ thể sống (Tuần hoàn, Thận, Cân bằng nội môi) & Lan tỏa Cộng đồng",
        "theme_en": "Water in Living Bodies (Circulation, Kidneys, Homeostasis) & Community Leadership",
        "stem_slug": "model_11_green_school",
        "badge": "cva_life_ambassador",
        "takeaway_vi": "Nước chiếm ~65–70% cơ thể người, duy trì thể tích máu tuần hoàn, điều hòa thân nhiệt và giúp đơn vị thận (Nephron) bài tiết chất thải giữ cân bằng nội môi (Homeostasis).",
        "takeaway_en": "Water makes up ~65–70% of the human body, sustaining blood circulation, thermoregulation, and nephron filtration for homeostasis.",
        "panels": [
            {"panel": 1, "speaker": "nu", "scene": "body_water", "vi": "Các bạn đã đi tới tập cuối rồi! Không chỉ dòng sông hay cây xanh, chính cơ thể chúng ta cũng có tới gần 70% là nước đấy!", "en": "Welcome to the finale! Beyond rivers and plants, nearly 70% of our own human body is living water!"},
            {"panel": 2, "speaker": "nam", "scene": "heart_kidney", "vi": "Nước giúp trái tim bơm máu mang oxy nuôi tế bào, điều hòa thân nhiệt khi vận động và giúp hàng triệu Nephron ở thận lọc sạch chất cặn bã!", "en": "Water lets our heart circulate oxygen-rich blood, cools us during exercise, and helps kidney nephrons filter metabolic waste!"},
            {"panel": 3, "speaker": "nu", "scene": "clean_drinking", "vi": "Vì vậy bảo vệ nguồn nước sạch ngoài thiên nhiên chính là bảo vệ trái tim, lá phổi và sự sống của chính gia đình và cộng đồng chúng ta!", "en": "Protecting clean water in nature directly safeguards the health and life of our families and communities!"},
            {"panel": 4, "speaker": "nam", "scene": "ambassador_pledge", "vi": "Chúc mừng các Đại sứ Sự Sống của WATER ACTION 360! Hãy hoàn thành nhiệm vụ lan tỏa để mở khóa Huy hiệu Đại sứ Sự Sống 3D cao quý nhất nhé!", "en": "Congratulations, Life Ambassadors of WATER ACTION 360! Complete the final outreach mission to unlock the 3D Life Ambassador Badge!"},
        ],
        "film_scenes": [
            {"t": "00:00", "mode": "homeostasis", "cc_vi": "Vai trò của nước trong huyết tương, vận chuyển chất dinh dưỡng và cân bằng áp suất thẩm thấu nội môi.", "cc_en": "Water's role in blood plasma transport and cellular osmotic homeostasis."},
            {"t": "01:05", "mode": "nephron_balance", "cc_vi": "Cách đơn vị thận (Nephron) lọc và tái hấp thu nước để giữ cân bằng nước thông minh cho cơ thể.", "cc_en": "How kidney nephrons filter and reabsorb water to maintain fluid balance."},
            {"t": "02:10", "mode": "one_health", "cc_vi": "Mối liên kết Một Sức Khỏe (One Health): Nguồn nước sạch – Nông nghiệp xanh – Con người khỏe mạnh.", "cc_en": "The One Health nexus: Clean Water – Green Agriculture – Healthy People."},
            {"t": "03:15", "mode": "summary", "cc_vi": "Hành động thật – Kết nối thật – Thay đổi thật cùng CVA Bot!", "cc_en": "Real Action – Real Connection – Real Change with CVA Bot!"},
        ],
        "missions": [
            ("action", "Thiết kế Poster / Thông điệp truyền thông 'Bảo vệ nước – Bảo vệ sự sống'", "Design a 'Protect Water – Protect Life' Poster", "Chia sẻ poster hoặc infographic tuyên truyền bảo vệ nguồn nước lên Cộng đồng xanh.", 60, 20.0, "estimated"),
            ("action", "Thực hiện Ngày Hành động xanh tiết kiệm nước cùng cả gia đình", "Lead a Family Water Conservation Action Day", "Hướng dẫn người thân cùng áp dụng ít nhất 3 biện pháp tiết kiệm & tái sử dụng nước.", 70, 60.0, "measured"),
            ("survey", "Tổng kết hành trình CVA Bot & Viết cam kết Đại sứ sự sống", "Complete CVA Bot Reflection & Life Ambassador Pledge", "Tổng hợp số lít nước em đã tiết kiệm và đề xuất sáng kiến tiếp theo cho trường học.", 75, 40.0, "measured"),
        ],
    },
]


# 60 Verified Bilingual Bio-Water & STEM Vocabulary Terms with accurate IPA
SIXTY_CARDS = [
    # Group 1: Plant & Cellular Water Transport (15)
    ("Cell", "/sel/", "Tế bào", "plant_bio", 6, "Đơn vị cấu trúc và chức năng cơ bản của mọi cơ thể sống, chứa 70–80% là nước.", "Basic structural and functional unit of life, composed of 70–80% water.", "Vì sao tế bào thực vật cần đủ nước để giữ sức trương?", "model_03_drip_irrigation"),
    ("Root hair", "/ruːt heə(r)/", "Tế bào lông hút", "plant_bio", 6, "Tế bào biểu bì rễ kéo dài giúp tăng diện tích hấp thụ nước và muối khoáng.", "Elongated root epidermal cell maximizing surface area for water and mineral uptake.", "Vì sao bứng cây đi trồng lại cần giữ bầu đất bảo vệ lông hút?", "model_03_drip_irrigation"),
    ("Osmosis", "/ɒzˈməʊsɪs/", "Thẩm thấu", "plant_bio", 6, "Sự khuếch tán phân tử nước qua màng bán thấm từ nơi thế nước cao sang nơi thế nước thấp.", "Movement of water across a semipermeable membrane from higher to lower water potential.", "Giải thích vì sao bón phân hóa học quá đặc làm cây bị héo?", "model_03_drip_irrigation"),
    ("Xylem", "/ˈzaɪləm/", "Mạch gỗ", "plant_bio", 6, "Hệ mạch dẫn nước và ion khoáng một chiều từ rễ lên thân và lá.", "Vascular tissue transporting water and dissolved minerals upward from roots to leaves.", "Động lực nào giúp dòng mạch gỗ đi ngược trọng lực lên ngọn cây cao?", "model_03_drip_irrigation"),
    ("Phloem", "/ˈfləʊem/", "Mạch rây", "plant_bio", 6, "Hệ mạch vận chuyển chất hữu cơ tổng hợp từ lá đến các cơ quan dự trữ và sinh trưởng.", "Vascular tissue translocating sugars and organic nutrients from leaves to other organs.", "Nước đóng vai trò dung môi thế nào trong dòng mạch rây?", "model_03_drip_irrigation"),
    ("Stomata", "/ˈstəʊmətə/", "Khí khổng", "plant_bio", 6, "Lỗ khí trên bề mặt lá đóng mở điều tiết thoát hơi nước và trao đổi CO₂, O₂.", "Microscopic leaf pores flanked by guard cells regulating transpiration and gas exchange.", "Khi trời nắng gắt và đất khô hạn, khí khổng phản ứng ra sao?", "model_03_drip_irrigation"),
    ("Transpiration", "/ˌtrænspɪˈreɪʃn/", "Thoát hơi nước", "plant_bio", 6, "Quá trình bay hơi nước qua lá tạo lực hút đầu trên và làm mát bề mặt lá.", "Evaporation of water from plant leaves creating upward suction and cooling foliage.", "Vì sao tưới cây buổi sáng sớm giảm thất thoát nước hơn buổi trưa?", "model_07_water_cycle"),
    ("Mineral nutrients", "/ˈmɪnərəl ˈnjuːtriənts/", "Nguyên tố khoáng dinh dưỡng", "plant_bio", 6, "Các ion khoáng hòa tan trong nước cần thiết cho sinh trưởng của thực vật.", "Water-dissolved mineral ions essential for plant metabolism and growth.", "Nguyên tắc bón phân '4 đúng' giúp giảm ô nhiễm nguồn nước như thế nào?", "model_08_river_ecosystem"),
    ("Hydroponics", "/ˌhaɪdrəˈpɒnɪks/", "Thủy canh", "plant_bio", 6, "Kỹ thuật trồng cây không dùng đất, rễ hấp thụ trực tiếp dung dịch dinh dưỡng chuẩn.", "Soilless cultivation growing plants directly in oxygenated nutrient-balanced water.", "Trồng rau thủy canh tuần hoàn tiết kiệm bao nhiêu phần trăm nước so với canh tác truyền thống?", "model_03_drip_irrigation"),
    ("Chloroplast", "/ˈklɔːrəplɑːst/", "Lục lạp", "plant_bio", 6, "Bào quan thực hiện quang hợp ở thực vật và tảo lục.", "Organelle in green plant cells where photosynthesis converts light energy.", "Nước tham gia vào pha sáng quang hợp tại lục lạp để giải phóng khí gì?", "model_08_river_ecosystem"),
    ("Chlorophyll", "/ˈklɔːrəfɪl/", "Diệp lục", "plant_bio", 6, "Sắc tố xanh hấp thụ năng lượng ánh sáng phục vụ quang phân li nước.", "Green pigment absorbing light energy to drive photolysis of water.", "Thiếu nước kéo dài ảnh hưởng thế nào đến hàm lượng diệp lục của lá?", "model_03_drip_irrigation"),
    ("Photosynthesis", "/ˌfəʊtəʊˈsɪnθəsɪs/", "Quang hợp", "plant_bio", 6, "Quá trình sử dụng ánh sáng tổng hợp chất hữu cơ từ CO₂ và H₂O đồng thời giải phóng O₂.", "Process converting CO₂ and H₂O into glucose and O₂ using light energy.", "Tảo quang hợp quá mức trong hồ phú dưỡng ảnh hưởng gì đến oxy ban đêm?", "model_08_river_ecosystem"),
    ("Cellular respiration", "/ˈseljələ ˌrespəˈreɪʃn/", "Hô hấp tế bào", "plant_bio", 8, "Phân giải chất hữu cơ tạo năng lượng ATP cho hoạt động sống của tế bào.", "Metabolic breakdown of organic molecules to generate cellular ATP energy.", "Vì sao rễ cây bị ngập úng lâu ngày lại thối rễ do thiếu oxy hô hấp?", "model_03_drip_irrigation"),
    ("Germination", "/ˌdʒɜːmɪˈneɪʃn/", "Sự nảy mầm", "plant_bio", 6, "Quá trình hạt hút nước trương nở kích hoạt enzyme phát triển thành cây mầm.", "Process by which a hydrated seed activates enzymes and sprouts into a seedling.", "Vai trò quyết định đầu tiên của nước khi ngâm ủ hạt rau mầm là gì?", "model_03_drip_irrigation"),
    ("Auxin", "/ˈɔːksɪn/", "Hormone thực vật Auxin", "plant_bio", 6, "Hormone kích thích giãn dài tế bào, điều khiển hướng sáng và hướng trọng lực của cây.", "Plant hormone regulating cell elongation, phototropism, and root growth.", "Auxin giúp kích thích ra rễ khi giâm cành cây xanh bảo vệ đất thế nào?", "model_07_water_cycle"),

    # Group 2: Human Body Water & Health Physiology (15)
    ("Homeostasis", "/ˌhəʊmiəˈsteɪsɪs/", "Cân bằng nội môi", "body_health", 8, "Duy trì sự ổn định của môi trường trong cơ thể (pH máu, áp suất thẩm thấu, nhiệt độ).", "Maintenance of stable internal physiological conditions including fluid balance and pH.", "Uống đủ nước sạch mỗi ngày hỗ trợ cân bằng nội môi như thế nào?", "model_11_green_school"),
    ("Kidney", "/ˈkɪdni/", "Thận", "body_health", 8, "Cơ quan lọc máu tạo nước tiểu, điều hòa thể tích nước và muối khoáng trong cơ thể.", "Paired organ filtering blood to excrete waste and regulate body water and electrolytes.", "Thói quen nhịn uống nước hoặc ăn quá mặn gây hại gì cho thận?", "model_11_green_school"),
    ("Nephron", "/ˈnefrɒn/", "Đơn vị chức năng thận", "body_health", 8, "Cấu trúc vi thể của thận thực hiện lọc cầu thận và tái hấp thu nước thông minh.", "Microscopic functional unit of the kidney filtering plasma and reabsorbing ~99% water.", "Nephron có điểm gì tương đồng thú vị với nhà máy lọc nước tinh vi?", "model_02_filtration"),
    ("Heart", "/hɑːt/", "Tim", "body_health", 8, "Cơ quan bơm máu tuần hoàn liên tục mang nước, oxy và dinh dưỡng đi nuôi cơ thể.", "Four-chambered muscular pump circulating blood, water, and oxygen throughout the body.", "Khi cơ thể mất nước nặng lúc nắng nóng, nhịp tim thay đổi ra sao?", "model_11_green_school"),
    ("Blood pressure", "/ˈblʌd preʃə(r)/", "Huyết áp", "body_health", 8, "Áp lực dòng máu tác động lên thành mạch, phụ thuộc lực co tim và thể tích dịch máu.", "Force exerted by circulating blood against vessel walls, tied to blood fluid volume.", "Mối liên hệ giữa áp lực nước trong ống dẫn STEM và huyết áp hệ tuần hoàn?", "model_05_leak_detector"),
    ("Alveoli", "/ælˈviːəlaɪ/", "Phế nang", "body_health", 8, "Túi khí mỏng ẩm ướt ở phổi nơi diễn ra khuếch tán O₂ và CO₂ với mao mạch máu.", "Moist microscopic air sacs in lungs where O₂ and CO₂ diffuse across capillaries.", "Vì sao bề mặt trao đổi khí của phế nang luôn cần một lớp dịch ẩm mỏng?", "model_11_green_school"),
    ("Gas exchange", "/ɡæs ɪksˈtʃeɪndʒ/", "Trao đổi khí", "body_health", 8, "Sự khuếch tán O₂ và CO₂ theo chênh lệch phân áp qua bề mặt hô hấp.", "Diffusion of O₂ and CO₂ across respiratory membranes driven by partial pressure gradients.", "Vì sao sục khí trong bể xử lý nước thải giúp vi sinh vật hiếu khí hoạt động mạnh?", "model_06_wastewater_plant"),
    ("Enzyme", "/ˈenzaɪm/", "Chất xúc tác sinh học Enzyme", "body_health", 4, "Protein xúc tác phản ứng sinh hóa, hoạt động tối ưu trong khoảng nhiệt độ và pH xác định.", "Biological catalyst whose activity depends strongly on optimal temperature and pH.", "Vì sao độ pH của môi trường nước thay đổi quá mức lại làm bất hoạt enzyme sinh vật?", "model_04_ph_experiment"),
    ("Digestion", "/daɪˈdʒestʃən/", "Tiêu hóa", "body_health", 8, "Quá trình thủy phân thức ăn nhờ nước và enzyme thành chất dinh dưỡng hấp thụ được.", "Hydrolytic breakdown of food using water and enzymes into absorbable nutrients.", "Vì sao nước sạch an toàn vi sinh là yếu tố số một phòng bệnh đường tiêu hóa?", "model_06_wastewater_plant"),
    ("Immunity", "/ɪˈmjuːnəti/", "Miễn dịch", "body_health", 8, "Khả năng cơ thể nhận diện và tiêu diệt mầm bệnh xâm nhập từ nước bẩn hoặc môi trường.", "Body's defense system protecting against waterborne and environmental pathogens.", "Vì sao nước lọc trong qua cát vẫn cần đun sôi/khử trùng để bảo vệ hệ miễn dịch?", "model_02_filtration"),
    ("Neuron", "/ˈnjʊərɒn/", "Tế bào thần kinh", "body_health", 8, "Tế bào dẫn truyền xung điện hóa dựa trên sự dịch chuyển ion Na⁺, K⁺ trong môi trường dịch.", "Nerve cell transmitting electrochemical impulses via ion gradients in aqueous fluid.", "Mất nước và điện giải khi vận động ảnh hưởng thế nào đến phản xạ thần kinh – cơ?", "model_11_green_school"),
    ("Synapse", "/ˈsaɪnæps/", "Khớp thần kinh (Synapse)", "body_health", 8, "Vị trí tiếp xúc truyền tín hiệu hóa học giữa hai neuron hoặc neuron với cơ quan đáp ứng.", "Junction transmitting chemical neurotransmitter signals between neurons.", "Kim loại nặng ô nhiễm trong nguồn nước (như Chì, Thủy ngân) gây hại hệ thần kinh ra sao?", "model_08_river_ecosystem"),
    ("Insulin", "/ˈɪnsjəlɪn/", "Hormone hạ đường huyết Insulin", "body_health", 8, "Hormone tuyến tụy điều hòa chuyển hóa glucose máu về mức cân bằng nội môi.", "Pancreatic hormone regulating blood glucose uptake for metabolic homeostasis.", "Thay thế nước ngọt có gas bằng nước lọc sạch giúp bảo vệ chuyển hóa đường huyết thế nào?", "model_11_green_school"),
    ("ATP", "/ˌeɪ tiː ˈpiː/", "Đồng tiền năng lượng ATP", "body_health", 8, "Phân tử dự trữ và cung cấp năng lượng trực tiếp cho vận chuyển chủ động qua màng.", "Universal energy currency powering active ion transport across cell membranes.", "Rễ cây hấp thụ khoáng chủ động ngược chiều nồng độ cần tiêu tốn phân tử gì?", "model_03_drip_irrigation"),
    ("Organ system", "/ˈɔːɡən ˈsɪstəm/", "Hệ cơ quan", "body_health", 8, "Tập hợp các cơ quan phối hợp thống nhất duy trì sự sống toàn vẹn của cơ thể.", "Coordinated group of organs working together to sustain living organisms.", "Hệ tuần hoàn, hô hấp và bài tiết phối hợp giữ cân bằng nước cơ thể ra sao?", "model_11_green_school"),

    # Group 3: Hydrological Cycle & Environmental GIS (10)
    ("Water cycle", "/ˈwɔːtə saɪkl/", "Vòng tuần hoàn của nước", "water_cycle", 1, "Sự chu chuyển liên tục của nước qua bốc hơi, ngưng tụ, mưa, dòng chảy mặt và nước ngầm.", "Continuous movement of water through evaporation, condensation, precipitation, and runoff.", "Bê tông hóa mặt đất đô thị làm thay đổi vòng tuần hoàn nước địa phương thế nào?", "model_07_water_cycle"),
    ("Evaporation", "/ɪˌvæpəˈreɪʃn/", "Sự bốc hơi", "water_cycle", 1, "Quá trình nước lỏng hấp thụ nhiệt chuyển thành hơi nước bay vào khí quyển.", "Phase transition of liquid water into vapor driven by solar thermal energy.", "Che phủ gốc cây bằng rơm khô giúp giảm bốc hơi nước mặt đất ra sao?", "model_03_drip_irrigation"),
    ("Condensation", "/ˌkɒndenˈseɪʃn/", "Sự ngưng tụ", "water_cycle", 1, "Quá trình hơi nước gặp lạnh chuyển thành các giọt nước li ti tạo mây và sương.", "Conversion of water vapor into liquid droplets forming clouds and dew.", " Quan sát giọt nước đọng ngoài thành ly nước đá chứng minh hiện tượng gì?", "model_07_water_cycle"),
    ("Precipitation", "/prɪˌsɪpɪˈteɪʃn/", "Giáng thủy (Mưa)", "water_cycle", 1, "Nước từ đám mây rơi xuống mặt đất dưới dạng mưa, tuyết hoặc mưa đá.", "Water released from clouds in the form of rain, sleet, snow, or hail.", "1 mm lượng mưa trên 1 m² mái nhà tương đương bao nhiêu Lít nước?", "model_01_rainwater"),
    ("Infiltration", "/ˌɪnfɪlˈtreɪʃn/", "Sự thấm nước xuống đất", "water_cycle", 1, "Quá trình nước mưa thấm qua các khe rỗng đất mặt bổ cập cho độ ẩm đất và tầng ngầm.", "Downward entry of surface water into soil pores and subsurface strata.", "Rừng cây làm tăng tốc độ thấm nước mưa như thế nào?", "model_09_groundwater"),
    ("Aquifer", "/ˈækwɪfə(r)/", "Tầng chứa nước ngầm", "water_cycle", 1, "Lớp cát sỏi hoặc đá xốp dưới lòng đất tích trữ và dẫn dòng nước ngầm.", "Permeable underground layer of water-bearing rock, gravel, or sand.", "Khai thác giếng ngầm vượt quá lượng bổ cập gây nguy cơ gì?", "model_09_groundwater"),
    ("Surface runoff", "/ˈsɜːfɪs ˈrʌnɒf/", "Dòng chảy mặt", "water_cycle", 3, "Nước mưa chảy tràn trên bề mặt đất cuốn theo bùn cát hoặc chất ô nhiễm ra sông hồ.", "Overland flow of excess rainwater draining into streams, canals, and lakes.", "Làm thế nào ngăn dòng chảy mặt cuốn rác nhựa xuống cống?", "model_12_waste_sorting"),
    ("Eutrophication", "/juːˌtrɒfɪˈkeɪʃn/", "Hiện tượng phú dưỡng", "water_cycle", 3, "Sự dư thừa dinh dưỡng (N, P) trong ao hồ làm tảo nở hoa gây suy giảm oxy hòa tan.", "Nutrient enrichment in water bodies causing dense algal blooms and oxygen depletion.", "Hạn chế xả nước tẩy rửa và phân bón dư thừa giúp ngăn phú dưỡng thế nào?", "model_08_river_ecosystem"),
    ("Dissolved oxygen", "/dɪˈzɒlvd ˈɒksɪdʒən/", "Oxy hòa tan (DO)", "water_cycle", 3, "Lượng khí O₂ hòa tan trong nước quyết định sự sống của cá và thủy sinh vật.", "Concentration of free molecular oxygen in water essential for fish and aquatic life.", "Vì sao cá thường nổi đầu đớp khí vào sáng sớm ở những ao tù nhiều tảo?", "model_08_river_ecosystem"),
    ("Microplastics", "/ˈmaɪkrəʊplæstɪks/", "Vi nhựa", "water_cycle", 3, "Các mảnh nhựa nhỏ hơn 5 mm sinh ra do rác thải nhựa phân rã trong môi trường nước.", "Plastic fragments smaller than 5 mm polluting waterways and aquatic food chains.", "Thu gom rác nổi trên sông sớm ngăn chặn sự hình thành vi nhựa ra sao?", "model_15_floating_trash"),

    # Group 4: Water Chemistry, Colorimetry & Filtration (10)
    ("pH indicator", "/ˌpiː ˈeɪtʃ ˈɪndɪkeɪtə(r)/", "Chất chỉ thị màu pH", "filtration_chem", 4, "Hợp chất hữu cơ biến đổi màu sắc thuận nghịch theo độ axit hoặc kiềm của dung dịch.", "Halochromic chemical compound changing color visibly across specific pH ranges.", "Vì sao mỗi loại giấy chỉ thị phải đối chiếu với đúng bảng màu hiệu chuẩn riêng?", "model_04_ph_experiment"),
    ("Anthocyanin", "/ˌænθəˈsaɪənɪn/", "Sắc tố tự nhiên Anthocyanin", "filtration_chem", 4, "Sắc tố thực vật trong bắp cải tím, hoa đậu biếc đổi từ đỏ (axit) sang tím, xanh lục (kiềm).", "Water-soluble plant pigment shifting from red in acid to blue-green in alkaline media.", "Làm thế nào chiết xuất Anthocyanin an toàn ngay tại gian bếp gia đình?", "model_13_natural_indicators"),
    ("Calibration", "/ˌkælɪˈbreɪʃn/", "Hiệu chuẩn đo lường", "filtration_chem", 4, "Thiết lập mối tương quan chuẩn xác giữa màu sắc chuẩn/thiết bị với giá trị đối chứng.", "Configuring an instrument or color chart against known reference standards.", "Vì sao cần thẻ trắng cân bằng trắng khi chụp ảnh hiệu chuẩn giấy thử?", "model_04_ph_experiment"),
    ("Turbidity", "/tɜːˈbɪdəti/", "Độ đục của nước (NTU)", "filtration_chem", 5, "Mức độ cản trở truyền sáng của nước do các hạt bùn sét, phù sa, vi tảo lơ lửng.", "Cloudiness of water caused by suspended silt, clay, organic matter, and plankton.", "Cảm biến quang học đo độ đục trong trạm IoT hoạt động theo nguyên lý nào?", "model_14_iot_water_sensors"),
    ("Filtration", "/fɪlˈtreɪʃn/", "Quá trình lọc cơ học", "filtration_chem", 5, "Tách các hạt rắn không tan ra khỏi chất lỏng khi cho chảy qua vật liệu xốp (cát, sỏi, vải).", "Mechanical separation of suspended solids from water passing through porous media.", "Vì sao lớp sỏi to đặt trên và cát mịn đặt dưới giúp cột lọc ít bị tắc sớm?", "model_02_filtration"),
    ("Activated carbon", "/ˈæktɪveɪtɪd ˈkɑːbən/", "Than hoạt tính", "filtration_chem", 5, "Vật liệu carbon có diện tích bề mặt mao quản cực lớn chuyên hấp phụ mùi, màu và độc chất hữu cơ.", "Highly porous carbon material with vast surface area for adsorbing odors and organics.", "Rửa sạch bụi than trước khi lắp vào cột lọc STEM có tác dụng gì?", "model_02_filtration"),
    ("Adsorption", "/ædˈzɔːpʃn/", "Sự hấp phụ bề mặt", "filtration_chem", 5, "Quá trình các phân tử chất bẩn bám giữ lên bề mặt rỗng của vật liệu rắn như than hoạt tính.", "Adhesion of dissolved molecules onto the internal microporous surface of activated carbon.", "Phân biệt sự hấp phụ của than hoạt tính với sự thấm hút nước của miếng mút?", "model_02_filtration"),
    ("Sedimentation", "/ˌsedɪmenˈteɪʃn/", "Sự lắng trọng lực", "filtration_chem", 5, "Quá trình các hạt cặn nặng tự lắng xuống đáy bể tĩnh trước khi đưa sang bể lọc.", "Gravity settling of heavy suspended particles to the bottom of a clarifier basin.", "Vì sao bể lắng sơ cấp giúp kéo dài tuổi thọ cho bể lọc cát phía sau?", "model_06_wastewater_plant"),
    ("Disinfection", "/ˌdɪsɪnˈfekʃn/", "Khử trùng nước", "filtration_chem", 5, "Tiêu diệt vi khuẩn, virus gây bệnh bằng đun sôi, tia cực tím (UV) hoặc Clo định mức.", "Inactivation of waterborne pathogenic microbes via boiling, UV light, or chlorination.", "Vì sao nước đã lọc trong veo vẫn bắt buộc khử trùng trước khi ăn uống?", "model_06_wastewater_plant"),
    ("Aeration", "/eəˈreɪʃn/", "Sục khí oxy", "filtration_chem", 5, "Cung cấp oxy hòa tan vào nước giúp khử sắt/mùi và nuôi vi sinh vật hiếu khí phân hủy chất bẩn.", "Introducing air into water to boost dissolved oxygen for aerobic biological treatment.", "Tăng cường độ sục khí trong Mô hình 06 cải thiện hiệu suất xử lý nước thải thế nào?", "model_06_wastewater_plant"),

    # Group 5: Sustainable STEM Water Engineering (10)
    ("Rainwater harvesting", "/ˈreɪnwɔːtə ˈhɑːvɪstɪŋ/", "Thu gom nước mưa", "eco_stem", 7, "Hệ thống thu hứng, lọc sơ cấp và tích trữ nước mưa từ mái nhà phục vụ tưới cây, vệ sinh.", "Collecting, filtering, and storing roof rainwater runoff for sustainable non-potable reuse.", "Tính lượng nước mưa thu được trên mái lớp học 60 m² sau trận mưa 40 mm?", "model_01_rainwater"),
    ("First-flush diverter", "/fɜːst flʌʃ daɪˈvɜːtə(r)/", "Bộ tách nước mưa đầu mùa", "eco_stem", 7, "Thiết bị tách bỏ lượng nước mưa đầu tiên chứa bụi bẩn, phân chim rửa trôi từ mái nhà.", "Pipe mechanism diverting the initial contaminated roof-wash water away from the storage cistern.", "Phao bóng nổi trong ống tách đầu mùa tự động đóng van như thế nào?", "model_01_rainwater"),
    ("Drip irrigation", "/drɪp ˌɪrɪˈɡeɪʃn/", "Tưới nhỏ giọt", "eco_stem", 6, "Cung cấp nước chậm và chính xác tới vùng rễ cây qua hệ ống và đầu nhỏ giọt bù áp.", "Delivering slow, targeted water droplets directly to plant roots with minimal evaporation.", "Làm thế nào điều chỉnh tốc độ giọt nước trên bình tưới tái chế?", "model_03_drip_irrigation"),
    ("Greywater reuse", "/ˈɡreɪwɔːtə ˌriːˈjuːs/", "Tái sử dụng nước xám", "eco_stem", 6, "Tận dụng nguồn nước thải nhẹ (nước rửa rau, nước mưa, nước rửa tay lọc thực vật) để tưới cảnh quan.", "Recycling gently used household water (e.g., vegetable rinse water) for landscape irrigation.", "Loại nước thải nào trong nhà KHÔNG được phép dùng tưới rau ăn sống?", "model_10_eco_house"),
    ("Faucet aerator", "/ˈfɔːsɪt ˈeəreɪtə(r)/", "Đầu vòi tạo bọt khí", "eco_stem", 2, "Phụ kiện lưới gắn đầu vòi trộn bọt khí vào dòng chảy giúp tiết kiệm 30–45% lượng nước.", "Mesh nozzle attachment mixing air with water to maintain pressure while saving 30–45% flow.", "Gắn đầu tạo bọt khí cho 10 vòi rửa tay trường học tiết kiệm bao nhiêu lít mỗi tuần?", "model_10_eco_house"),
    ("Flow rate", "/fləʊ reɪt/", "Lưu lượng dòng chảy", "eco_stem", 2, "Thể tích chất lỏng chảy qua tiết diện ống trong một đơn vị thời gian (Lít/phút hoặc m³/giờ).", "Volume of fluid passing through a pipe or tap per unit time (L/min).", "Em cần những dụng cụ đơn giản nào để đo chính xác lưu lượng vòi nước tại nhà?", "model_05_leak_detector"),
    ("Leak detection", "/liːk dɪˈtekʃn/", "Phát hiện rò rỉ nước", "eco_stem", 2, "Kỹ thuật kiểm tra đồng hồ đo, áp suất và khớp nối nhằm ngăn chặn thất thoát nước sạch.", "Monitoring meters, valves, and pipe joints to identify and repair hidden water losses.", "Dấu hiệu nào trên hóa đơn hoặc đồng hồ nước báo hiệu đường ống ngầm bị rỉ?", "model_05_leak_detector"),
    ("Runoff coefficient", "/ˈrʌnɒf ˌkəʊɪˈfɪʃnt/", "Hệ số dòng chảy thu gom", "eco_stem", 7, "Tỉ lệ lượng nước mưa thực tế thu được trên mái so với tổng lượng mưa rơi xuống (0.75–0.90).", "Ratio of actual collected roof runoff volume to total incident rainfall.", "Vì sao mái tôn nhẵn có hệ số thu gom cao hơn mái bê tông thô nhám?", "model_01_rainwater"),
    ("Water footprint", "/ˈwɔːtə ˈfʊtprɪnt/", "Dấu chân nước", "eco_stem", 8, "Tổng thể tích nước ngọt dùng trực tiếp và gián tiếp để sinh hoạt hoặc sản xuất ra sản phẩm.", "Total volume of freshwater used directly and indirectly by an individual or product.", "Tiết kiệm giấy và thực phẩm thừa giúp giảm 'dấu chân nước' gián tiếp như thế nào?", "model_11_green_school"),
    ("Water conservation", "/ˈwɔːtə ˌkɒnsəˈveɪʃn/", "Bảo tồn & Tiết kiệm nguồn nước", "eco_stem", 8, "Tổng thể các giải pháp sử dụng nước hiệu quả, chống lãng phí và bảo vệ hệ sinh thái nước.", "Sustainable management, efficient usage, and protection of freshwater ecosystems.", "Cam kết hành động thiết thực nhất của em để trở thành Đại sứ nguồn nước là gì?", "model_11_green_school"),
]


def seed_cva_bot_data(db: Session) -> None:
    # 1. Ensure the 6 CVA Bot Hexagonal 3D GLB Badges exist
    existing_badge_codes = {r[0] for r in db.query(Badge.code).all()}
    for code, nvi, nen, dvi, den, glb_path, col, ctype, thresh in CVA_6_BADGES:
        if code not in existing_badge_codes:
            db.add(
                Badge(
                    code=code,
                    name_vi=nvi,
                    name_en=nen,
                    description_vi=dvi,
                    description_en=den,
                    icon_shape=glb_path,
                    color_hex=col,
                    criteria_type=ctype,
                    criteria_threshold=thresh,
                )
            )
    db.flush()

    # 2. Seed 8 CVA Bot Episodes & 24 Practical Missions
    if db.query(CvaEpisode).count() == 0:
        mission_counter = 0
        for ep_spec in EPISODES_DATA:
            ep = CvaEpisode(
                episode_number=ep_spec["num"],
                slug=ep_spec["slug"],
                title_vi=ep_spec["title_vi"],
                title_en=ep_spec["title_en"],
                theme_vi=ep_spec["theme_vi"],
                theme_en=ep_spec["theme_en"],
                cover_image_url="/images/cva_bot_hero.jpg",
                linked_stem_slug=ep_spec["stem_slug"],
                linked_badge_code=ep_spec["badge"],
                comic_panels_json=json.dumps(ep_spec["panels"], ensure_ascii=False),
                film_scenes_json=json.dumps(ep_spec["film_scenes"], ensure_ascii=False),
                film_duration_sec=215,
                key_takeaway_vi=ep_spec["takeaway_vi"],
                key_takeaway_en=ep_spec["takeaway_en"],
            )
            db.add(ep)
            db.flush()

            for m_type, m_vi, m_en, m_guide, m_pts, m_liters, m_wtype in ep_spec["missions"]:
                mission_counter += 1
                db.add(
                    CvaMission(
                        episode_id=ep.id,
                        episode_number=ep.episode_number,
                        mission_order=mission_counter,
                        mission_type=m_type,
                        title_vi=m_vi,
                        title_en=m_en,
                        guide_vi=m_guide,
                        guide_en=m_en,
                        expected_evidence_vi="Ảnh chụp thực tế / Báo cáo ngắn định lượng kết quả",
                        reward_points=m_pts,
                        suggested_water_liters=m_liters,
                        water_saving_type=m_wtype,
                    )
                )
        db.flush()

        # Seed baseline progress for demo student so teachers see a live example
        demo_student = db.query(User).filter(User.username == "minhkhoi_8a1").first()
        first_ep = db.query(CvaEpisode).filter(CvaEpisode.episode_number == 1).first()
        first_mission = db.query(CvaMission).filter(CvaMission.mission_order == 4).first()
        if demo_student and first_ep:
            db.add(
                CvaEpisodeProgress(
                    user_id=demo_student.id,
                    episode_id=first_ep.id,
                    episode_number=1,
                    comic_completed=True,
                    film_completed=True,
                    sim_completed=True,
                )
            )
        if demo_student and first_mission:
            db.add(
                CvaMissionSubmission(
                    user_id=demo_student.id,
                    mission_id=first_mission.id,
                    report_text="Em đã kiểm tra 8 vòi rửa tay khu A, phát hiện 1 vòi cuối dãy khóa chưa chặt bị rỉ nước và đã báo chú bảo vệ siết lại van.",
                    photo_url="/images/hero_banner.jpg",
                    water_saved_liters=20.0,
                    status="pending",
                )
            )
        db.flush()

    # 3. Seed 60 Verified Bilingual Bio-Water & STEM Knowledge Cards
    if db.query(CvaKnowledgeCard).count() == 0:
        for term_en, ipa, term_vi, grp, ep_num, sci_vi, sci_en, app_vi, stem_slug in SIXTY_CARDS:
            db.add(
                CvaKnowledgeCard(
                    term_en=term_en,
                    ipa=ipa,
                    term_vi=term_vi,
                    topic_group=grp,
                    episode_number=ep_num,
                    core_science_vi=sci_vi,
                    core_science_en=sci_en,
                    application_prompt_vi=app_vi,
                    application_prompt_en=f"How can you apply '{term_en}' in practical water & life conservation?",
                    linked_stem_slug=stem_slug,
                    is_approved=True,
                )
            )
        db.flush()

    db.commit()
