import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  BookMarked,
  CheckCircle2,
  Cuboid,
  Gamepad2,
  Plus,
  RotateCcw,
  Search,
  Volume2,
} from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';
import { useVoiceReader } from '../../hooks/useVoiceReader';
import { apiFetch } from '../../services/api';

const GAME_QUESTIONS = [
  {
    level: 1,
    q: 'Trong mô hình "Nhà máy lọc nước tí hon", vật liệu nào có cấu trúc mao quản rỗng giúp hấp phụ mùi hôi và chất màu hữu cơ?',
    options: ['Sỏi cuội lớn', 'Than hoạt tính (Activated carbon)', 'Ống nhựa PVC', 'Lưới chắn lá'],
    answer: 1,
    explain:
      'Giải thích khoa học: Than hoạt tính có hàng triệu lỗ rỗng vi mô tạo diện tích bề mặt cực lớn để hấp phụ mùi và phân tử hữu cơ hòa tan, trong khi sỏi và cát chủ yếu giữ cặn lơ lửng cơ học.',
  },
  {
    level: 1,
    q: 'Khi bón phân hóa học quá đậm đặc quanh gốc cây mà thiếu tưới nước, vì sao cây bị héo rũ?',
    options: [
      'Do thế nước trong đất thấp hơn trong tế bào lông hút (Root hair) khiến rễ mất nước thẩm thấu ngược',
      'Do lá cây ngừng nhận ánh sáng Mặt Trời',
      'Do mạch gỗ (Xylem) biến thành mạch rây',
      'Do nước tự đông đặc ở nhiệt độ phòng',
    ],
    answer: 0,
    explain:
      'Giải thích sinh lý: Nước di chuyển theo cơ chế thẩm thấu (Osmosis) từ nơi nồng độ chất tan thấp sang nơi nồng độ chất tan cao. Đất quá mặn/đậm đặc phân bón rút nước ra khỏi tế bào rễ gây co nguyên sinh làm cây héo!',
  },
  {
    level: 2,
    q: 'Một vòi nước lớp học bị rỉ 1.5 Lít mỗi giờ. Nếu phát hiện và khóa sửa kịp thời, trong 10 ngày chúng ta cứu được bao nhiêu Lít nước sạch?',
    options: ['15 Lít', '150 Lít', '360 Lít', '36 Lít'],
    answer: 2,
    explain:
      'Giải thích định lượng STEM: 1.5 Lít/giờ × 24 giờ/ngày × 10 ngày = 360 Lít nước sạch được bảo vệ!',
  },
  {
    level: 2,
    q: 'Vì sao chỉ số pH ≈ 7.0 trên giấy chỉ thị màu CHƯA ĐỦ để kết luận mẫu nước sông/giếng uống được trực tiếp?',
    options: [
      'Vì giấy pH màu không phát hiện được vi khuẩn gây bệnh (E. coli), kim loại nặng hay thuốc bảo vệ thực vật',
      'Vì nước uống bắt buộc phải có pH = 14',
      'Vì nước pH = 7 không chứa phân tử H₂O',
      'Vì giấy pH chỉ đo được nhiệt độ nước',
    ],
    answer: 0,
    explain:
      'Nguyên tắc an toàn khoa học: Giấy chỉ thị pH chỉ là công cụ sàng lọc tính axit/kiềm học tập. Nước trung tính vẫn có thể nhiễm vi sinh vật hoặc kim loại nặng không màu.',
  },
  {
    level: 3,
    q: 'Trong hệ thống thu gom nước mưa mái trường 120 m², trận mưa 35 mm với hệ số thu gom 0.85 cho thể tích nước ước tính là bao nhiêu?',
    options: ['420 Lít', '3.570 Lít', '4.200 Lít', '1.200 Lít'],
    answer: 1,
    explain:
      'Công thức thủy văn: V = Lượng mưa (35 mm) × Diện tích mái (120 m²) × Hệ số thu gom (0.85) = 3.570 Lít (vì 1 mm mưa trên 1 m² = 1 Lít).',
  },
  {
    level: 3,
    q: 'Thuật ngữ khoa học tiếng Anh nào chỉ "Lỗ khí trên lá đóng mở điều tiết thoát hơi nước và trao đổi CO₂"?',
    options: ['Aquifer (/ˈækwɪfə/)', 'Stomata (/ˈstəʊmətə/)', 'Nephron (/ˈnefrɒn/)', 'Turbidity (/tɜːˈbɪdəti/)'],
    answer: 1,
    explain:
      'Bio-Water English: Stomata (Khí khổng) điều tiết thoát hơi nước ở lá; Aquifer là tầng nước ngầm; Nephron là đơn vị lọc ở thận; Turbidity là độ đục của nước.',
  },
];

export const KnowledgeVaultAndGame: React.FC<{ onProgressUpdate?: () => void }> = ({ onProgressUpdate }) => {
  const { user, openAuthModal } = useAuth();
  const { speak } = useVoiceReader();

  const [subTab, setSubTab] = useState<'cards' | 'game' | 'propose'>('cards');
  const [cards, setCards] = useState<any[]>([]);
  const [topicGroup, setTopicGroup] = useState('all');
  const [searchQ, setSearchQ] = useState('');
  const [flippedIds, setFlippedIds] = useState<Record<number, boolean>>({});

  // Propose new card state
  const [newTermEn, setNewTermEn] = useState('');
  const [newIpa, setNewIpa] = useState('');
  const [newTermVi, setNewTermVi] = useState('');
  const [newScienceVi, setNewScienceVi] = useState('');
  const [proposeMsg, setProposeMsg] = useState('');

  // Mini-game state
  const [gameLevel, setGameLevel] = useState<number>(0); // 0 = all levels, 1..3
  const [qIndex, setQIndex] = useState(0);
  const [pickedOption, setPickedOption] = useState<number | null>(null);
  const [score, setScore] = useState(0);

  const loadCards = () => {
    const params = new URLSearchParams();
    if (topicGroup !== 'all') params.set('topic_group', topicGroup);
    if (searchQ.trim()) params.set('q', searchQ.trim());
    apiFetch(`/api/cva-bot/knowledge-cards?${params.toString()}`)
      .then((res) => setCards(res.cards || []))
      .catch(() => {});
  };

  useEffect(() => {
    loadCards();
  }, [topicGroup, user]);

  const handleToggleMastery = async (cardId: number) => {
    if (!user) return openAuthModal('login');
    await apiFetch(`/api/cva-bot/knowledge-cards/${cardId}/master`, { method: 'POST' });
    loadCards();
    onProgressUpdate?.();
  };

  const handleProposeCard = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) return openAuthModal('login');
    const res = await apiFetch('/api/cva-bot/knowledge-cards/propose', {
      method: 'POST',
      body: JSON.stringify({
        term_en: newTermEn,
        ipa: newIpa,
        term_vi: newTermVi,
        core_science_vi: newScienceVi,
      }),
    });
    setNewTermEn('');
    setNewIpa('');
    setNewTermVi('');
    setNewScienceVi('');
    setProposeMsg(
      res.is_approved
        ? '✓ Đã thêm thẻ thuật ngữ mới vào Kho báu tri thức!'
        : '✓ Đã gửi thẻ thuật ngữ mới chờ Giáo viên duyệt!'
    );
    loadCards();
  };

  const filteredQuestions =
    gameLevel === 0 ? GAME_QUESTIONS : GAME_QUESTIONS.filter((q) => q.level === gameLevel);
  const activeQ = filteredQuestions[qIndex % filteredQuestions.length];

  return (
    <div className="aqua-card p-5 space-y-4 border-2 border-amber-200/70">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-extrabold text-base sm:text-lg text-water-deep">
            🧰 Kho báu Tri thức CVA Bot – 60 Thẻ Thuật Ngữ Song Ngữ & Trò Chơi Khoa Học
          </h2>
          <p className="text-xs text-slate-500">
            Kết hợp Tiếng Anh chuyên ngành Nước – Sinh học sự sống (có phiên âm IPA, phát âm chuẩn & liên kết mô phỏng 3D)
          </p>
        </div>

        <div className="inline-flex rounded-2xl bg-sky-50 p-1 border border-sky-200 text-xs font-extrabold gap-1">
          <button
            type="button"
            onClick={() => setSubTab('cards')}
            className={`px-3 py-1.5 rounded-xl inline-flex items-center gap-1.5 ${
              subTab === 'cards' ? 'bg-water-deep text-white' : 'text-water-ink'
            }`}
          >
            <BookMarked className="w-3.5 h-3.5" /> 60 Thẻ Từ điển ({cards.length})
          </button>
          <button
            type="button"
            onClick={() => {
              setSubTab('game');
              setQIndex(0);
              setPickedOption(null);
            }}
            className={`px-3 py-1.5 rounded-xl inline-flex items-center gap-1.5 ${
              subTab === 'game' ? 'bg-water-green text-white' : 'text-water-ink'
            }`}
          >
            <Gamepad2 className="w-3.5 h-3.5" /> Mini-Game Khoa học
          </button>
          <button
            type="button"
            onClick={() => setSubTab('propose')}
            className={`px-3 py-1.5 rounded-xl inline-flex items-center gap-1 ${
              subTab === 'propose' ? 'bg-amber-500 text-white' : 'text-water-ink'
            }`}
          >
            <Plus className="w-3.5 h-3.5" /> Tạo thẻ mới
          </button>
        </div>
      </div>

      {subTab === 'cards' && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <div className="flex flex-wrap gap-1.5">
              {[
                { id: 'all', label: 'Tất cả (60)' },
                { id: 'water_cycle', label: 'Tuần hoàn & Sông hồ' },
                { id: 'filtration_chem', label: 'Chỉ thị pH & Lọc nước' },
                { id: 'plant_bio', label: 'Cây xanh & Thủy canh' },
                { id: 'body_health', label: 'Cơ thể sống & Sức khỏe' },
                { id: 'eco_stem', label: 'Kỹ thuật STEM' },
              ].map((g) => (
                <button
                  key={g.id}
                  type="button"
                  onClick={() => setTopicGroup(g.id)}
                  className={`px-2.5 py-1.5 rounded-xl font-bold ${
                    topicGroup === g.id ? 'bg-water-bright text-white' : 'bg-sky-50 text-water-ink hover:bg-sky-100'
                  }`}
                >
                  {g.label}
                </button>
              ))}
            </div>

            <div className="flex items-center gap-1.5">
              <input
                type="text"
                value={searchQ}
                onChange={(e) => setSearchQ(e.target.value)}
                placeholder="Tìm thuật ngữ EN / VI..."
                className="px-3 py-1.5 rounded-xl border border-slate-200"
              />
              <button
                type="button"
                onClick={loadCards}
                className="p-2 rounded-xl bg-water-deep text-white"
              >
                <Search className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3.5 max-h-[520px] overflow-y-auto pr-1">
            {cards.map((c) => {
              const flipped = Boolean(flippedIds[c.id]);
              return (
                <div
                  key={c.id}
                  className={`p-4 rounded-2xl border-2 transition flex flex-col justify-between text-xs ${
                    c.mastered
                      ? 'bg-emerald-50/50 border-emerald-300'
                      : 'bg-white border-sky-100 hover:border-sky-300'
                  }`}
                >
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <span className="text-[10px] font-extrabold px-2 py-0.5 rounded-full bg-sky-100 text-water-deep">
                          Tập {c.episode_number}
                        </span>
                        <h3 className="text-base font-extrabold text-water-deep mt-1">{c.term_en}</h3>
                        <div className="text-[11px] text-slate-500 font-mono">{c.ipa}</div>
                      </div>
                      <div className="flex items-center gap-1">
                        <button
                          type="button"
                          onClick={() => speak(c.term_en, 'en')}
                          className="px-2 py-1 rounded-lg bg-sky-50 hover:bg-sky-100 text-water-bright font-bold inline-flex items-center gap-1"
                          title="Nghe phát âm tiếng Anh"
                        >
                          <Volume2 className="w-3.5 h-3.5" /> EN
                        </button>
                        <button
                          type="button"
                          onClick={() => speak(`${c.term_vi}. ${c.core_science_vi}`, 'vi')}
                          className="px-2 py-1 rounded-lg bg-emerald-50 hover:bg-emerald-100 text-water-green font-bold inline-flex items-center gap-1"
                          title="Nghe giải thích tiếng Việt"
                        >
                          <Volume2 className="w-3.5 h-3.5" /> VI
                        </button>
                      </div>
                    </div>

                    <div className="mt-2 font-extrabold text-sm text-water-green">{c.term_vi}</div>

                    {!flipped ? (
                      <p className="text-slate-600 mt-1.5 leading-relaxed">{c.core_science_vi}</p>
                    ) : (
                      <div className="mt-1.5 p-2.5 rounded-xl bg-amber-50 border border-amber-200 space-y-1">
                        <div className="font-bold text-amber-900">💡 Câu hỏi vận dụng thực tiễn:</div>
                        <p className="text-amber-800">{c.application_prompt_vi}</p>
                        <p className="text-[11px] text-slate-500 italic">{c.core_science_en}</p>
                      </div>
                    )}
                  </div>

                  <div className="pt-3 mt-3 border-t border-slate-100 flex items-center justify-between gap-2">
                    <button
                      type="button"
                      onClick={() => setFlippedIds((p) => ({ ...p, [c.id]: !flipped }))}
                      className="text-[11px] font-bold text-water-bright hover:underline"
                    >
                      🔄 {flipped ? 'Xem kiến thức cốt lõi' : 'Lật xem câu hỏi vận dụng'}
                    </button>

                    <div className="flex items-center gap-1.5">
                      <Link
                        to="/stem-3d"
                        className="p-1.5 rounded-lg bg-sky-50 text-water-deep hover:bg-sky-100"
                        title="Mở mô phỏng 3D liên quan"
                      >
                        <Cuboid className="w-3.5 h-3.5" />
                      </Link>
                      <button
                        type="button"
                        onClick={() => handleToggleMastery(c.id)}
                        className={`px-2.5 py-1 rounded-lg font-bold text-[11px] inline-flex items-center gap-1 ${
                          c.mastered
                            ? 'bg-emerald-600 text-white'
                            : 'bg-slate-100 text-slate-700 hover:bg-emerald-50'
                        }`}
                      >
                        <CheckCircle2 className="w-3 h-3" />
                        {c.mastered ? 'Đã thuộc' : 'Đánh dấu thuộc'}
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {subTab === 'game' && activeQ && (
        <div className="p-5 rounded-2xl bg-gradient-to-br from-sky-50 via-white to-emerald-50 border border-sky-200 space-y-4 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-1.5">
              {[
                { lv: 0, label: 'Tất cả cấp độ' },
                { lv: 1, label: '⭐ Cấp 1: Khám phá' },
                { lv: 2, label: '⭐⭐ Cấp 2: Vận dụng' },
                { lv: 3, label: '⭐⭐⭐ Cấp 3: Chuyên gia' },
              ].map((b) => (
                <button
                  key={b.lv}
                  type="button"
                  onClick={() => {
                    setGameLevel(b.lv);
                    setQIndex(0);
                    setPickedOption(null);
                  }}
                  className={`px-3 py-1 rounded-xl font-bold ${
                    gameLevel === b.lv ? 'bg-water-deep text-white' : 'bg-white border border-sky-200'
                  }`}
                >
                  {b.label}
                </button>
              ))}
            </div>

            <div className="flex items-center gap-2">
              <span className="px-3 py-1 rounded-full bg-emerald-100 text-emerald-800 font-extrabold">
                Điểm: {score}
              </span>
              <button
                type="button"
                onClick={() => {
                  setScore(0);
                  setQIndex(0);
                  setPickedOption(null);
                }}
                className="p-1.5 rounded-lg bg-white border border-slate-200"
                title="Chơi lại"
              >
                <RotateCcw className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>

          <div className="text-sm sm:text-base font-extrabold text-water-ink">
            Thử thách #{qIndex + 1}: {activeQ.q}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            {activeQ.options.map((opt, idx) => {
              const isPicked = pickedOption === idx;
              const isRight = idx === activeQ.answer;
              let cls = 'bg-white border-slate-200 hover:border-water-bright';
              if (pickedOption !== null) {
                if (isRight) cls = 'bg-emerald-100 border-emerald-500 text-emerald-950 font-bold';
                else if (isPicked) cls = 'bg-rose-100 border-rose-400 text-rose-900';
              }
              return (
                <button
                  key={idx}
                  type="button"
                  disabled={pickedOption !== null}
                  onClick={() => {
                    setPickedOption(idx);
                    if (idx === activeQ.answer) setScore((s) => s + 20);
                  }}
                  className={`p-3.5 rounded-2xl border-2 text-left transition ${cls}`}
                >
                  {opt}
                </button>
              );
            })}
          </div>

          {pickedOption !== null && (
            <div className="p-3.5 rounded-2xl bg-white border border-sky-200 space-y-2">
              <div
                className={`font-extrabold ${
                  pickedOption === activeQ.answer ? 'text-emerald-700' : 'text-rose-700'
                }`}
              >
                {pickedOption === activeQ.answer
                  ? '🎉 Chính xác! +20 Điểm thử thách CVA Bot!'
                  : '💡 Chưa chính xác – Cùng xem bản chất khoa học nhé:'}
              </div>
              <p className="text-slate-700 leading-relaxed">{activeQ.explain}</p>
              <button
                type="button"
                onClick={() => {
                  setQIndex((i) => i + 1);
                  setPickedOption(null);
                }}
                className="px-4 py-2 rounded-xl bg-water-bright text-white font-extrabold"
              >
                Câu tiếp theo →
              </button>
            </div>
          )}
        </div>
      )}

      {subTab === 'propose' && (
        <form onSubmit={handleProposeCard} className="p-4 rounded-2xl bg-sky-50/70 border border-sky-200 space-y-3 text-xs max-w-xl">
          <h3 className="font-extrabold text-sm text-water-deep">
            ➕ Đóng góp thẻ thuật ngữ mới vào Kho báu tri thức (Giáo viên duyệt)
          </h3>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
            <input
              type="text"
              required
              value={newTermEn}
              onChange={(e) => setNewTermEn(e.target.value)}
              placeholder="Thuật ngữ Tiếng Anh *"
              className="px-3 py-2 rounded-xl border border-slate-200 bg-white"
            />
            <input
              type="text"
              value={newIpa}
              onChange={(e) => setNewIpa(e.target.value)}
              placeholder="Phiên âm IPA (VD: /ˈwɔːtə/)"
              className="px-3 py-2 rounded-xl border border-slate-200 bg-white"
            />
            <input
              type="text"
              required
              value={newTermVi}
              onChange={(e) => setNewTermVi(e.target.value)}
              placeholder="Nghĩa Tiếng Việt *"
              className="px-3 py-2 rounded-xl border border-slate-200 bg-white"
            />
          </div>
          <textarea
            rows={2}
            required
            value={newScienceVi}
            onChange={(e) => setNewScienceVi(e.target.value)}
            placeholder="Giải thích cơ chế khoa học cốt lõi & ứng dụng thực tiễn..."
            className="w-full px-3 py-2 rounded-xl border border-slate-200 bg-white"
          />
          <button type="submit" className="px-5 py-2.5 rounded-xl bg-water-green text-white font-extrabold">
            Gửi thẻ thuật ngữ
          </button>
          {proposeMsg && <p className="font-bold text-emerald-700">{proposeMsg}</p>}
        </form>
      )}
    </div>
  );
};
