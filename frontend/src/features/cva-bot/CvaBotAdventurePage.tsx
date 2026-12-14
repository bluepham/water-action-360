import React, { Suspense, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { Canvas } from '@react-three/fiber';
import { Html, OrbitControls, useGLTF } from '@react-three/drei';
import QRCode from 'qrcode';
import {
  Award,
  BookOpen,
  Bot,
  Camera,
  CheckCircle2,
  ClipboardCheck,
  Cuboid,
  Droplets,
  Film,
  Lock,
  Play,
  Send,
  Sparkles,
  Square,
  Video,
  Volume2,
} from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';
import { useVoiceReader } from '../../hooks/useVoiceReader';
import { apiFetch, uploadMediaFile } from '../../services/api';
import { ComicAndFilmStudio } from './ComicAndFilmStudio';
import { Badge3dShowcase } from './Badge3dViewer';
import { KnowledgeVaultAndGame } from './KnowledgeVaultAndGame';
import { KaraokeHighlightedText, TalkingCvaBotAvatar } from './TalkingCvaBotAvatar';
import { useSyncedSpeechPlayer } from './vietnameseVisemes';

const InlineStemGlbPreview: React.FC<{ url: string }> = ({ url }) => {
  const gltf = useGLTF(url);
  return <primitive object={gltf.scene.clone(true)} />;
};

export const CvaBotAdventurePage: React.FC = () => {
  const { user, openAuthModal, refreshUser } = useAuth();
  const { speak } = useVoiceReader();

  const [hub, setHub] = useState<any>(null);
  const [selectedEpNum, setSelectedEpNum] = useState<number>(1);
  const [showAllMissions, setShowAllMissions] = useState<boolean>(false);
  const [activeMissionId, setActiveMissionId] = useState<number | null>(null);
  const [qrPassportUrl, setQrPassportUrl] = useState<string>('');

  // Inline 3D filtration / simulation toggles
  const [filterLayers, setFilterLayers] = useState({
    gravelCoarse: true,
    gravelFine: true,
    quartzSand: true,
    activatedCarbon: true,
    filterCotton: true,
  });

  // Mission Submission Form
  const [reportText, setReportText] = useState('');
  const [photoUrl, setPhotoUrl] = useState('');
  const [videoUrl, setVideoUrl] = useState('');
  const [waterSavedL, setWaterSavedL] = useState<number>(20);
  const [submitMsg, setSubmitMsg] = useState('');

  // Inline CVA Bot AI Chat + Live Lip-Sync Voice
  const [botGender, setBotGender] = useState<'nam' | 'nu'>('nu');
  const [botQuestion, setBotQuestion] = useState('');
  const [botReply, setBotReply] = useState(
    'Xin chào! Mình là CVA Bot đồng hành cùng em. Hãy chọn 1 trong 8 tập truyện để khám phá khoa học, làm thí nghiệm 3D, nộp nhiệm vụ thực tế và sưu tập trọn bộ 6 Huy hiệu 3D nhé!'
  );
  const [botBusy, setBotBusy] = useState(false);
  const botSpeech = useSyncedSpeechPlayer();

  const comicSectionRef = useRef<HTMLDivElement | null>(null);
  const simSectionRef = useRef<HTMLDivElement | null>(null);
  const missionSectionRef = useRef<HTMLDivElement | null>(null);
  const vaultSectionRef = useRef<HTMLDivElement | null>(null);
  const badgeSectionRef = useRef<HTMLDivElement | null>(null);

  const loadHub = () => {
    apiFetch('/api/cva-bot/hub')
      .then((res) => {
        setHub(res);
        if (!activeMissionId && res.missions?.length) {
          setActiveMissionId(res.missions[0].id);
          setWaterSavedL(res.missions[0].suggested_water_liters || 20);
        }
      })
      .catch(() => {});
  };

  useEffect(() => {
    loadHub();
  }, [user]);

  useEffect(() => {
    const code = user?.passport?.passport_code || 'PASS-360-CVABOT';
    QRCode.toDataURL(`WATER-ACTION-360|${code}|${user?.full_name || 'Guest'}`, { width: 96 }).then(setQrPassportUrl);
  }, [user]);

  const episodes = hub?.episodes || [];
  const activeEpisode = episodes.find((e: any) => e.episode_number === selectedEpNum) || episodes[0];
  const allMissions = hub?.missions || [];
  const visibleMissions = showAllMissions
    ? allMissions
    : allMissions.filter((m: any) => m.episode_number === selectedEpNum);
  const selectedMission =
    allMissions.find((m: any) => m.id === activeMissionId) || visibleMissions[0] || allMissions[0];
  const prog = hub?.passport_progress || {
    comics_completed: 0,
    comics_total: 8,
    films_completed: 0,
    films_total: 8,
    sims_completed: 0,
    sims_total: 15,
    missions_verified: 0,
    missions_total: 24,
    badges_earned: 0,
    badges_total: 6,
    knowledge_points: 0,
    verified_water_liters: 0,
  };

  const handleMarkStepDone = async (step: 'comic' | 'film' | 'sim', silentIfGuest = false) => {
    if (!user) {
      if (silentIfGuest) return;
      return openAuthModal('register');
    }
    await apiFetch(`/api/cva-bot/episodes/${selectedEpNum}/progress`, {
      method: 'POST',
      body: JSON.stringify({ step }),
    });
    loadHub();
    refreshUser();
  };

  const handleSubmitMission = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) return openAuthModal('register');
    if (!selectedMission) return;
    setSubmitMsg('');
    const res = await apiFetch(`/api/cva-bot/missions/${selectedMission.id}/submit`, {
      method: 'POST',
      body: JSON.stringify({
        report_text: reportText,
        photo_url: photoUrl || undefined,
        video_url: videoUrl || undefined,
        water_saved_liters: Number(waterSavedL),
      }),
    });
    setReportText('');
    setPhotoUrl('');
    setVideoUrl('');
    setSubmitMsg(res.message);
    loadHub();
  };

  const handleAskInlineBot = async (promptOverride?: string) => {
    const q = (promptOverride ?? botQuestion).trim();
    if (!q) return;
    setBotBusy(true);
    if (!promptOverride) setBotQuestion('');
    try {
      const res = await apiFetch('/api/assistant/chat', {
        method: 'POST',
        body: JSON.stringify({
          question: `[Tập ${selectedEpNum}: ${activeEpisode?.title_vi}] ${q}`,
          lang: 'vi',
          stem_model_slug: activeEpisode?.linked_stem_slug,
        }),
      });
      setBotReply(res.answer);
    } catch (err: any) {
      setBotReply(err.message || 'CVA Bot đang bận, thử lại sau nhé!');
    } finally {
      setBotBusy(false);
    }
  };

  const activeFilterLayerCount = Object.values(filterLayers).filter(Boolean).length;

  return (
    <div className="max-w-[1440px] mx-auto px-4 py-5 space-y-6">
      {/* TOP 3-COLUMN HERO DASHBOARD (Matching F:\STEM\HOA HOA\BOT reference layout!) */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        {/* LEFT COLUMN: HÀNH TRÌNH 8 TẬP TRUYỆN */}
        <aside className="xl:col-span-3 aqua-card p-4 flex flex-col justify-between border-2 border-sky-200/80">
          <div>
            <div className="flex items-center justify-between pb-2.5 mb-2.5 border-b border-sky-100">
              <div className="font-extrabold text-sm text-water-deep flex items-center gap-1.5">
                <BookOpen className="w-4 h-4 text-water-bright" />
                <span>Hành trình 8 tập truyện</span>
              </div>
              <span className="text-[11px] font-extrabold px-2 py-0.5 rounded-full bg-sky-100 text-water-deep">
                {prog.comics_completed}/8
              </span>
            </div>

            <div className="space-y-1.5">
              {episodes.map((ep: any) => {
                const isSelected = ep.episode_number === selectedEpNum;
                const done = ep.comic_completed && ep.film_completed;
                return (
                  <button
                    key={ep.episode_number}
                    type="button"
                    onClick={() => {
                      setSelectedEpNum(ep.episode_number);
                      const epMissions = allMissions.filter((m: any) => m.episode_number === ep.episode_number);
                      if (epMissions.length) {
                        setActiveMissionId(epMissions[0].id);
                        setWaterSavedL(epMissions[0].suggested_water_liters || 20);
                      }
                    }}
                    className={`w-full text-left px-3 py-2 rounded-2xl text-xs transition flex items-center justify-between gap-2 ${
                      isSelected
                        ? 'bg-gradient-to-r from-[#0756A5] to-[#009FE3] text-white font-extrabold shadow-md'
                        : done
                        ? 'bg-emerald-50/90 text-emerald-900 border border-emerald-200 font-bold'
                        : 'bg-sky-50/60 hover:bg-sky-100 text-water-ink font-semibold'
                    }`}
                  >
                    <div className="flex items-center gap-2 truncate">
                      <span
                        className={`w-5 h-5 rounded-lg text-[11px] font-extrabold flex items-center justify-center shrink-0 ${
                          isSelected ? 'bg-white text-water-deep' : 'bg-white border border-sky-200 text-water-deep'
                        }`}
                      >
                        {ep.episode_number}
                      </span>
                      <span className="truncate">{ep.title_vi}</span>
                    </div>
                    {done ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                    ) : isSelected ? (
                      <Play className="w-3.5 h-3.5 fill-current shrink-0" />
                    ) : (
                      <Sparkles className="w-3.5 h-3.5 text-sky-400 shrink-0" />
                    )}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="mt-3 pt-2.5 border-t border-sky-100 text-[11px] text-slate-500">
            Mỗi tập truyện dẫn trực tiếp tới <strong>1 phim khoa học</strong>, <strong>1 mô phỏng 3D</strong> và{' '}
            <strong>3 nhiệm vụ thực tế</strong>!
          </div>
        </aside>

        {/* CENTER COLUMN: CVA BOT HERO BANNER + 6 COLORFUL FEATURE TILES */}
        <section className="xl:col-span-6 space-y-4">
          <div className="relative rounded-3xl overflow-hidden shadow-aqua border-2 border-sky-200 min-h-[300px] flex flex-col justify-between p-5 text-white">
            <img
              src="/images/cva_bot_hero.jpg"
              alt="CVA Bot Nam và CVA Bot Nữ đồng hành bảo vệ nguồn nước"
              className="absolute inset-0 w-full h-full object-cover"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-[#0756A5]/90 via-[#0756A5]/25 to-[#0756A5]/55" />

            {/* Top Mascot Name Pills */}
            <div className="relative z-10 flex items-center justify-between gap-2 flex-wrap">
              <span className="px-3 py-1 rounded-full bg-sky-600/90 backdrop-blur-sm border border-sky-200/60 text-xs font-extrabold shadow">
                🤖 CVA Bot Nam · Nhà khám phá
              </span>
              <span className="px-3 py-1 rounded-full bg-purple-600/90 backdrop-blur-sm border border-purple-200/60 text-xs font-extrabold shadow">
                🧬 CVA Bot Nữ · Nhà khoa học nhí
              </span>
            </div>

            {/* Center Title & CTA */}
            <div className="relative z-10 text-center mt-24 space-y-2">
              <div className="inline-block px-3.5 py-0.5 rounded-full bg-emerald-500/90 text-[11px] font-extrabold tracking-wide uppercase shadow">
                HÀNH TRÌNH CÙNG
              </div>
              <h1 className="text-3xl sm:text-4xl font-extrabold tracking-tight text-amber-300 drop-shadow-[0_3px_8px_rgba(0,0,0,0.6)]">
                CVA BOT ADVENTURE
              </h1>
              <p className="text-xs sm:text-sm font-bold text-white drop-shadow">
                Khám phá khoa học – Thực hiện nhiệm vụ – Bảo vệ nguồn nước
              </p>
              <div className="pt-1">
                <button
                  type="button"
                  onClick={() => {
                    speak(
                      `Xin chào! Mình là CVA Bot! Chào mừng bạn bước vào Tập ${selectedEpNum}: ${
                        activeEpisode?.title_vi || 'Bí mật của giọt nước'
                      }. Hãy cùng đọc truyện tranh 3D, xem phim khoa học và làm nhiệm vụ bảo vệ nguồn nước nhé!`
                    );
                    comicSectionRef.current?.scrollIntoView({ behavior: 'smooth' });
                  }}
                  className="inline-flex items-center gap-2 px-6 py-2.5 rounded-full bg-gradient-to-r from-amber-400 to-orange-500 hover:from-amber-300 hover:to-orange-400 text-water-ink font-extrabold text-sm shadow-xl transition transform hover:scale-105"
                >
                  <Play className="w-4 h-4 fill-water-ink" />
                  <span>Bắt đầu hành trình</span>
                </button>
              </div>
            </div>
          </div>

          {/* 6 Iconic Feature Tiles Row (Matching the 6 pastel cards below the CVA Bot hero!) */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5 text-center text-xs">
            {[
              {
                title: 'Thư viện truyện 3D',
                sub: '8 tập song ngữ',
                bg: 'from-pink-50 to-rose-100 border-pink-200 text-rose-900',
                icon: BookOpen,
                onClick: () => comicSectionRef.current?.scrollIntoView({ behavior: 'smooth' }),
              },
              {
                title: 'Phim hoạt hình',
                sub: '8 phim khoa học',
                bg: 'from-purple-50 to-indigo-100 border-indigo-200 text-indigo-900',
                icon: Film,
                onClick: () => comicSectionRef.current?.scrollIntoView({ behavior: 'smooth' }),
              },
              {
                title: 'Thế giới mô phỏng',
                sub: '15 phòng STEM 3D',
                bg: 'from-cyan-50 to-sky-100 border-sky-200 text-sky-900',
                icon: Cuboid,
                onClick: () => simSectionRef.current?.scrollIntoView({ behavior: 'smooth' }),
              },
              {
                title: 'Nhiệm vụ CVA Bot',
                sub: '24 nhiệm vụ thực tế',
                bg: 'from-emerald-50 to-teal-100 border-emerald-200 text-emerald-900',
                icon: ClipboardCheck,
                onClick: () => missionSectionRef.current?.scrollIntoView({ behavior: 'smooth' }),
              },
              {
                title: 'Kho báu tri thức',
                sub: '60 thẻ IPA & Game',
                bg: 'from-amber-50 to-yellow-100 border-amber-200 text-amber-900',
                icon: Sparkles,
                onClick: () => vaultSectionRef.current?.scrollIntoView({ behavior: 'smooth' }),
              },
              {
                title: 'Bộ sưu tập huy hiệu',
                sub: '6 huy hiệu GLB 3D',
                bg: 'from-orange-50 to-amber-100 border-orange-200 text-orange-900',
                icon: Award,
                onClick: () => badgeSectionRef.current?.scrollIntoView({ behavior: 'smooth' }),
              },
            ].map((tile, i) => {
              const Icon = tile.icon;
              return (
                <button
                  key={i}
                  type="button"
                  onClick={tile.onClick}
                  className={`p-3 rounded-2xl bg-gradient-to-b ${tile.bg} border shadow-sm hover:shadow-md hover:-translate-y-0.5 transition flex flex-col items-center justify-center gap-1`}
                >
                  <Icon className="w-6 h-6" />
                  <div className="font-extrabold leading-tight">{tile.title}</div>
                  <div className="text-[10px] opacity-80 font-semibold">{tile.sub}</div>
                </button>
              );
            })}
          </div>
        </section>

        {/* RIGHT COLUMN: HỘ CHIẾU HÀNH ĐỘNG XANH PASS-360 WITH QR CODE */}
        <aside className="xl:col-span-3 aqua-card p-4 flex flex-col justify-between border-2 border-emerald-200/80 bg-gradient-to-b from-white to-sky-50/50">
          <div className="space-y-3">
            <div className="flex items-center justify-between pb-2 border-b border-sky-100">
              <span className="font-extrabold text-sm text-water-deep">🛡️ Hộ chiếu hành động xanh</span>
              <span className="px-2 py-0.5 rounded-full bg-emerald-500 text-white text-[10px] font-extrabold">
                PASS-360
              </span>
            </div>

            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <img
                  src="/images/cva_bot_nam.jpg"
                  alt="Avatar"
                  className="w-12 h-12 rounded-2xl object-cover border-2 border-sky-300"
                />
                <div>
                  <div className="font-extrabold text-sm text-water-ink">
                    {user ? user.full_name : 'Khách tham quan STEM'}
                  </div>
                  <div className="text-[11px] text-slate-500">
                    {user ? `${user.class_name || 'GV'} · ${user.school_name}` : 'Chưa đăng nhập'}
                  </div>
                </div>
              </div>
              {qrPassportUrl && (
                <img
                  src={qrPassportUrl}
                  alt="PASS-360 QR"
                  className="w-14 h-14 rounded-xl border border-sky-200 shrink-0"
                />
              )}
            </div>

            {/* 4 Progress Counters Grid matching mockup */}
            <div className="grid grid-cols-4 gap-1.5 text-center text-[11px]">
              <div className="p-2 rounded-xl bg-sky-50 border border-sky-100">
                <div className="font-extrabold text-water-deep">
                  {prog.comics_completed}/{prog.comics_total}
                </div>
                <div className="text-[10px] text-slate-500">Truyện</div>
              </div>
              <div className="p-2 rounded-xl bg-purple-50 border border-purple-100">
                <div className="font-extrabold text-purple-800">
                  {prog.films_completed}/{prog.films_total}
                </div>
                <div className="text-[10px] text-slate-500">Phim</div>
              </div>
              <div className="p-2 rounded-xl bg-cyan-50 border border-cyan-100">
                <div className="font-extrabold text-cyan-800">
                  {prog.sims_completed}/{prog.sims_total}
                </div>
                <div className="text-[10px] text-slate-500">Mô phỏng</div>
              </div>
              <div className="p-2 rounded-xl bg-emerald-50 border border-emerald-100">
                <div className="font-extrabold text-emerald-800">
                  {prog.missions_verified}/{prog.missions_total}
                </div>
                <div className="text-[10px] text-slate-500">Nhiệm vụ</div>
              </div>
            </div>

            {/* Verified Water Liters & Knowledge Points */}
            <div className="grid grid-cols-2 gap-2 text-xs">
              <div className="p-2.5 rounded-xl bg-gradient-to-br from-sky-500 to-cyan-600 text-white">
                <div className="text-[10px] opacity-90">Ngân hàng nước</div>
                <div className="text-base font-extrabold">{prog.verified_water_liters} Lít</div>
              </div>
              <div className="p-2.5 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-600 text-white">
                <div className="text-[10px] opacity-90">Điểm tri thức</div>
                <div className="text-base font-extrabold">{prog.knowledge_points} đ</div>
              </div>
            </div>

            {/* Mini 6-Hexagon Strip */}
            <div>
              <div className="text-[11px] font-bold text-slate-600 mb-1">
                🏅 Huy hiệu CVA Bot ({prog.badges_earned}/6)
              </div>
              <div className="grid grid-cols-6 gap-1">
                {(hub?.six_badges || []).map((b: any) => (
                  <div
                    key={b.code}
                    title={`${b.name_vi} (${b.earned ? 'Đã mở khóa' : 'Chưa mở khóa'})`}
                    style={{ backgroundColor: b.earned ? b.color_hex : '#CBD5E1' }}
                    className="h-7 rounded-lg flex items-center justify-center text-white text-xs font-extrabold shadow-sm"
                  >
                    {b.earned ? '★' : <Lock className="w-3 h-3" />}
                  </div>
                ))}
              </div>
            </div>
          </div>

          {!user && (
            <button
              type="button"
              onClick={() => openAuthModal('register')}
              className="mt-3 w-full py-2 rounded-xl bg-water-green text-white font-extrabold text-xs"
            >
              Tạo Hộ chiếu PASS-360 ngay
            </button>
          )}
        </aside>
      </div>

      {/* SECTION 2: 3D COMIC READER + SCIENCE ANIMATION FILM */}
      <div ref={comicSectionRef}>
        <ComicAndFilmStudio episode={activeEpisode} onMarkStepDone={handleMarkStepDone} />
      </div>

      {/* SECTION 3: EMBEDDED 3D SIMULATION + 24 PRACTICAL MISSIONS + CVA BOT AI */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Embedded Interactive 3D STEM Lab Card */}
        <div ref={simSectionRef} className="lg:col-span-4 aqua-card p-4 space-y-3 border-2 border-cyan-200/80 text-xs">
          <div className="flex items-center justify-between">
            <h2 className="font-extrabold text-sm text-water-deep flex items-center gap-1.5">
              <Cuboid className="w-4 h-4 text-water-bright" />
              <span>Mô phỏng 3D Tập {selectedEpNum}</span>
            </h2>
            <Link to="/stem-3d" className="text-[11px] font-bold text-water-bright hover:underline">
              Mở toàn bộ 15 phòng 3D ↗
            </Link>
          </div>

          <div className="h-52 rounded-2xl overflow-hidden bg-gradient-to-b from-sky-100 to-emerald-50 border border-sky-200 relative">
            <Canvas camera={{ position: [2.8, 2.0, 3.0], fov: 42 }}>
              <ambientLight intensity={0.9} />
              <directionalLight position={[4, 7, 4]} intensity={1.35} />
              <Suspense
                fallback={
                  <Html center>
                    <span className="text-xs font-bold text-water-deep">Đang tải 3D...</span>
                  </Html>
                }
              >
                <InlineStemGlbPreview
                  url={`/models/${activeEpisode?.linked_stem_slug || 'model_02_filtration'}.glb`}
                />
              </Suspense>
              <OrbitControls enableZoom={true} />
            </Canvas>
          </div>

          {/* Interactive Filtration Layer Checklist + Before/After Preview */}
          <div className="grid grid-cols-2 gap-2 items-center bg-sky-50/70 p-2.5 rounded-xl border border-sky-100">
            <div className="space-y-1">
              {[
                { k: 'gravelCoarse', label: 'Sỏi lớn' },
                { k: 'quartzSand', label: 'Cát thạch anh' },
                { k: 'activatedCarbon', label: 'Than hoạt tính' },
                { k: 'filterCotton', label: 'Bông / Vải lọc' },
              ].map((ly) => (
                <label key={ly.k} className="flex items-center gap-1.5 font-semibold cursor-pointer">
                  <input
                    type="checkbox"
                    checked={(filterLayers as any)[ly.k]}
                    onChange={(e) =>
                      setFilterLayers((p) => ({ ...p, [ly.k]: e.target.checked }))
                    }
                    className="accent-water-green"
                  />
                  <span>{ly.label}</span>
                </label>
              ))}
            </div>
            <div className="text-center p-2 rounded-xl bg-white border border-sky-100">
              <div className="text-[10px] font-bold text-slate-500">Độ trong sau mô phỏng</div>
              <div className="text-lg font-extrabold text-water-green">
                {Math.min(96, activeFilterLayerCount * 20)}%
              </div>
              <div className="text-[10px] text-slate-500">Xoay 360° trực tiếp</div>
            </div>
          </div>

          <button
            type="button"
            onClick={() => handleMarkStepDone('sim')}
            className="w-full py-2.5 rounded-xl bg-gradient-to-r from-water-bright to-water-teal text-white font-extrabold shadow-sm"
          >
            {activeEpisode?.sim_completed
              ? '✓ Đã hoàn thành thực hành 3D'
              : '▶ Xác nhận thực hành Mô phỏng 3D (+15 đ)'}
          </button>
        </div>

        {/* 24 Practical Missions & Evidence Upload */}
        <div ref={missionSectionRef} className="lg:col-span-5 aqua-card p-4 space-y-3 border-2 border-emerald-200/80 text-xs">
          <div className="flex items-center justify-between gap-2">
            <h2 className="font-extrabold text-sm text-water-deep flex items-center gap-1.5">
              <ClipboardCheck className="w-4 h-4 text-water-green" />
              <span>
                {showAllMissions
                  ? 'Tất cả 24 Nhiệm vụ cùng CVA Bot'
                  : `Nhiệm vụ thực tế Tập ${selectedEpNum} (3 nhiệm vụ)`}
              </span>
            </h2>
            <button
              type="button"
              onClick={() => setShowAllMissions(!showAllMissions)}
              className="text-[11px] font-bold text-water-green hover:underline"
            >
              {showAllMissions ? `Lọc theo Tập ${selectedEpNum}` : 'Xem tất cả 24 nhiệm vụ'}
            </button>
          </div>

          <div className="max-h-40 overflow-y-auto space-y-1.5 pr-1">
            {visibleMissions.map((m: any) => {
              const active = selectedMission?.id === m.id;
              return (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => {
                    setActiveMissionId(m.id);
                    setWaterSavedL(m.suggested_water_liters || 20);
                    setSubmitMsg('');
                  }}
                  className={`w-full text-left p-2.5 rounded-xl border transition flex items-center justify-between gap-2 ${
                    active
                      ? 'bg-emerald-50 border-emerald-400 font-bold'
                      : 'bg-white border-slate-200 hover:bg-sky-50'
                  }`}
                >
                  <span className="truncate">
                    #{m.mission_order}. {m.title_vi}
                  </span>
                  <div className="flex items-center gap-1 shrink-0">
                    <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 font-extrabold text-[10px]">
                      +{m.reward_points}đ
                    </span>
                    {m.suggested_water_liters > 0 && (
                      <span className="px-2 py-0.5 rounded-full bg-sky-100 text-water-deep font-extrabold text-[10px]">
                        +{m.suggested_water_liters}L
                      </span>
                    )}
                    {m.submission?.status === 'approved' && (
                      <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                    )}
                  </div>
                </button>
              );
            })}
          </div>

          {selectedMission && (
            <form onSubmit={handleSubmitMission} className="p-3 rounded-2xl bg-sky-50/70 border border-sky-100 space-y-2.5">
              <div className="font-bold text-water-deep">{selectedMission.guide_vi}</div>

              <div className="grid grid-cols-3 gap-2">
                <label className="p-2 rounded-xl bg-white border border-sky-200 cursor-pointer flex flex-col items-center gap-1 font-bold text-[11px] hover:bg-sky-50">
                  <Camera className="w-4 h-4 text-orange-500" />
                  <span>{photoUrl ? '✓ Đã tải ảnh' : 'Tải ảnh'}</span>
                  <input
                    type="file"
                    accept="image/*"
                    className="hidden"
                    onChange={async (e) => {
                      const f = e.target.files?.[0];
                      if (f) setPhotoUrl((await uploadMediaFile(f)).url);
                    }}
                  />
                </label>

                <label className="p-2 rounded-xl bg-white border border-sky-200 cursor-pointer flex flex-col items-center gap-1 font-bold text-[11px] hover:bg-sky-50">
                  <Video className="w-4 h-4 text-rose-500" />
                  <span>{videoUrl ? '✓ Đã tải video' : 'Tải video'}</span>
                  <input
                    type="file"
                    accept="video/*"
                    className="hidden"
                    onChange={async (e) => {
                      const f = e.target.files?.[0];
                      if (f) setVideoUrl((await uploadMediaFile(f)).url);
                    }}
                  />
                </label>

                <div className="p-1.5 rounded-xl bg-white border border-sky-200 flex flex-col items-center justify-center">
                  <span className="text-[10px] text-slate-500">Nước tiết kiệm (L)</span>
                  <input
                    type="number"
                    min={0}
                    step={1}
                    value={waterSavedL}
                    onChange={(e) => setWaterSavedL(Number(e.target.value))}
                    className="w-16 text-center font-extrabold text-water-deep focus:outline-none"
                  />
                </div>
              </div>

              <textarea
                rows={2}
                required
                value={reportText}
                onChange={(e) => setReportText(e.target.value)}
                placeholder="Báo cáo ngắn kết quả thực hiện nhiệm vụ của em để gửi Giáo viên xác nhận..."
                className="w-full px-3 py-2 rounded-xl border border-slate-200 bg-white"
              />

              <button
                type="submit"
                className="w-full py-2.5 rounded-xl bg-water-green hover:bg-emerald-600 text-white font-extrabold shadow-sm"
              >
                Nộp minh chứng cho Giáo viên kiểm duyệt
              </button>
              {submitMsg && <p className="text-emerald-700 font-bold">{submitMsg}</p>}
            </form>
          )}
        </div>

        {/* Inline CVA Bot AI Companion Widget with Live 8-Viseme Lip-Sync */}
        <div className="lg:col-span-3 aqua-card p-4 flex flex-col justify-between border-2 border-indigo-200/80 text-xs">
          <div className="space-y-2.5">
            <div className="flex items-center justify-between gap-1">
              <div className="flex items-center gap-2">
                <TalkingCvaBotAvatar
                  role={botGender}
                  isSpeaking={botSpeech.lipSync.isPlaying}
                  viseme={botSpeech.lipSync.viseme}
                  mouthOpenness={botSpeech.lipSync.mouthOpenness}
                  rmsVolume={botSpeech.lipSync.rmsVolume}
                  size="sm"
                />
                <div>
                  <div className="font-extrabold text-water-deep">Trợ lý AI – CVA Bot</div>
                  <div className="text-[10px] text-emerald-600 font-bold">
                    {botSpeech.lipSync.isPlaying
                      ? `● Đang nói (${botSpeech.lipSync.viseme})`
                      : '● Đang trực tuyến song ngữ'}
                  </div>
                </div>
              </div>
              <div className="inline-flex rounded-lg bg-sky-50 border border-sky-200 p-0.5 text-[10px] font-bold">
                <button
                  type="button"
                  onClick={() => {
                    botSpeech.stopSynced();
                    setBotGender('nam');
                  }}
                  className={`px-1.5 py-0.5 rounded ${botGender === 'nam' ? 'bg-water-deep text-white' : ''}`}
                >
                  Nam
                </button>
                <button
                  type="button"
                  onClick={() => {
                    botSpeech.stopSynced();
                    setBotGender('nu');
                  }}
                  className={`px-1.5 py-0.5 rounded ${botGender === 'nu' ? 'bg-purple-600 text-white' : ''}`}
                >
                  Nữ
                </button>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-1.5">
              {[
                'Giải thích kiến thức tập này',
                'Hướng dẫn làm thí nghiệm',
                'Gợi ý hoàn thành nhiệm vụ',
                'Từ vựng tiếng Anh chủ đề nước',
              ].map((chip) => (
                <button
                  key={chip}
                  type="button"
                  onClick={() => {
                    botSpeech.stopSynced();
                    handleAskInlineBot(chip);
                  }}
                  className="p-2 rounded-xl bg-sky-50 hover:bg-sky-100 text-water-deep font-bold text-left border border-sky-100 text-[11px]"
                >
                  💬 {chip}
                </button>
              ))}
            </div>

            <div className="p-3 rounded-2xl bg-sky-50/70 border border-sky-100 max-h-36 overflow-y-auto text-slate-700 leading-relaxed whitespace-pre-line">
              {botBusy ? (
                'CVA Bot đang tra cứu học liệu...'
              ) : (
                <KaraokeHighlightedText
                  text={botReply}
                  activeWordIndex={botSpeech.lipSync.activeWordIndex}
                  isActive={botSpeech.lipSync.isPlaying}
                  theme="light"
                />
              )}
            </div>

            <button
              type="button"
              disabled={botBusy}
              onClick={() => {
                if (botSpeech.lipSync.isPlaying || botSpeech.lipSync.isLoading) {
                  botSpeech.stopSynced();
                } else {
                  botSpeech.speakSynced({
                    text: botReply,
                    voice: botGender === 'nam' ? 'Minh Đức' : 'Mai Anh',
                    lang: 'vi',
                  });
                }
              }}
              className={`w-full py-1.5 rounded-xl font-extrabold text-[11px] inline-flex items-center justify-center gap-1.5 transition ${
                botSpeech.lipSync.isPlaying
                  ? 'bg-rose-600 text-white'
                  : 'bg-indigo-600 hover:bg-indigo-700 text-white'
              }`}
            >
              {botSpeech.lipSync.isPlaying ? <Square className="w-3 h-3" /> : <Volume2 className="w-3.5 h-3.5" />}
              <span>
                {botSpeech.lipSync.isPlaying ? 'Dừng CVA Bot đọc' : 'Nghe CVA Bot đọc trả lời (Khớp miệng)'}
              </span>
            </button>
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleAskInlineBot();
            }}
            className="mt-3 flex items-center gap-1.5"
          >
            <input
              type="text"
              value={botQuestion}
              onChange={(e) => setBotQuestion(e.target.value)}
              placeholder="Hỏi CVA Bot..."
              className="flex-1 px-3 py-2 rounded-xl border border-slate-200"
            />
            <button
              type="submit"
              className="p-2 rounded-xl bg-water-bright text-white"
              title="Gửi câu hỏi"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>
      </div>

      {/* SECTION 4: 6 HEXAGONAL GLB 3D BADGES SHOWCASE */}
      <div ref={badgeSectionRef}>
        <Badge3dShowcase badges={hub?.six_badges || []} show3dCanvas={true} />
      </div>

      {/* SECTION 5: KNOWLEDGE VAULT (60 BIO-WATER CARDS & 3-LEVEL GAME) */}
      <div ref={vaultSectionRef}>
        <KnowledgeVaultAndGame onProgressUpdate={loadHub} />
      </div>

      {/* BOTTOM OPERATIONAL PIPELINE RIBBON (Matching F:\STEM\HOA HOA diagram & footer bar!) */}
      <div className="rounded-3xl water-gradient-banner p-4 text-white shadow-aqua flex flex-wrap items-center justify-around gap-3 text-xs font-extrabold">
        <span>📖 1. Học qua truyện 3D</span>
        <span>→</span>
        <span>🧊 2. Trải nghiệm mô phỏng</span>
        <span>→</span>
        <span>📋 3. Thực hiện 24 nhiệm vụ</span>
        <span>→</span>
        <span>🛡️ 4. Giáo viên kiểm duyệt</span>
        <span>→</span>
        <span>💧 5. Ngân hàng giọt nước</span>
        <span>→</span>
        <span>🏅 6. Nhận 6 huy hiệu GLB 3D</span>
      </div>
    </div>
  );
};
