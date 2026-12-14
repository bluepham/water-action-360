import React, { useEffect, useRef, useState } from 'react';
import {
  BookOpen,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Film,
  Loader2,
  Pause,
  Play,
  FastForward,
  Square,
  Subtitles,
  Volume2,
  VolumeX,
} from 'lucide-react';
import { KaraokeHighlightedText, TalkingCvaBotAvatar } from './TalkingCvaBotAvatar';
import { drawScienceFilmFrame } from './scienceFilmRenderer';
import { prefetchTtsAudioUrl, useSyncedSpeechPlayer } from './vietnameseVisemes';

interface ComicPanel {
  panel: number;
  speaker: 'nam' | 'nu';
  scene: string;
  vi: string;
  en: string;
}

interface FilmScene {
  t: string;
  mode: string;
  cc_vi: string;
  cc_en: string;
}

interface ComicAndFilmStudioProps {
  episode: any;
  onMarkStepDone: (step: 'comic' | 'film', silentIfGuest?: boolean) => void;
}

type AccentRegion = 'north' | 'central' | 'south';

const REGION_ROLE_VOICES: Record<AccentRegion, { label: string; nam: string; nu: string }> = {
  north: { label: 'Giọng Bắc', nam: 'Minh Đức', nu: 'Mai Anh' },
  central: { label: 'Giọng Trung', nam: 'Quang Sơn', nu: 'Ngọc Trân' },
  south: { label: 'Giọng Nam', nam: 'Thái Sơn', nu: 'Mỹ Duyên' },
};

// Clean episode-specific 3D widescreen backgrounds (no duplicate static faces behind live characters!)
const EPISODE_SCENE_BACKGROUNDS: Record<number, string> = {
  1: '/images/header_panorama.jpg',
  2: '/images/scene_leaking_tap.jpg',
  3: '/images/scene_polluted_river.jpg',
  4: '/images/water_ai_lab.jpg',
  5: '/images/scene_filter_and_roots.jpg',
  6: '/images/scene_filter_and_roots.jpg',
  7: '/images/scene_rainwater_school.jpg',
  8: '/images/header_panorama.jpg',
};

// Panel-specific scientific visual callout badges matching every panel's dialogue
const PANEL_VISUAL_CALLOUTS: Record<string, string> = {
  waterfall: '🌍 Hành trình triệu năm của phân tử H₂O',
  evaporation: '☀️ Bức xạ Mặt Trời → Bốc hơi & Ngưng tụ tạo mây',
  rain_forest: '🌲 Mưa rừng đầu nguồn thấm bổ cập tầng nước ngầm',
  mission_call: '💧 < 1% nước trên Trái Đất là nước ngọt dễ tiếp cận',
  leaking_tap: '🚰 Phát hiện vòi rò rỉ tại hành lang trường học',
  measuring_cup: '⏱️ Thí nghiệm đo: Đầy cốc 250 mL chỉ sau 15 phút',
  math_calc: '🧮 1 L/giờ = 24 L/ngày = 720 Lít thất thoát/tháng!',
  fix_valve: '🔧 Khóa van & thay gioăng cao su chống thất thoát',
  polluted_river: '⚠️ Cảnh báo rác nhựa nổi & tảo xanh phủ mặt sông',
  ecosystem_explain: '🐟 Phú dưỡng (N, P dư thừa) làm giảm Oxy hòa tan (DO)',
  safe_cleanup: '♻️ Phân loại rác trên bờ an toàn – Không đổ dầu xuống cống',
  green_map_pin: '📍 Ghi nhận điểm khảo sát lên Bản đồ xanh 360',
  ph_lab: '🧪 Chất chỉ thị màu pH & sắc tố bắp cải tím / đậu biếc',
  color_spectrum: '🌈 pH ~ 3 Đỏ hồng · pH ~ 7 Tím/Lục · pH > 8 Xanh kiềm',
  ai_camera: '📷 Cân bằng trắng giấy trắng 15s · Thuật toán CIEDE2000',
  safety_rule: '🛡️ Quy tắc vàng: pH = 7 KHÔNG kết luận nước uống trực tiếp!',
  turbid_water: '🫗 Nước mưa sân trường chứa lá mục & cặn lơ lửng',
  filter_layers: '⏳ Thứ tự 5 tầng: Sỏi lớn → Cát mịn → Than hoạt tính → Bông lọc',
  adsorption: '🔬 Mao quản rỗng than hoạt tính hấp phụ mùi & màu hữu cơ',
  filtered_use: '🌱 Nước sau lọc tưới vườn trường (uống cần khử trùng chuẩn)',
  rice_water: '🥣 Tái sử dụng nước vo gạo & nước rửa rau sạch cuối',
  root_xylem: '🌿 Lông hút rễ (Root hair) thẩm thấu → Mạch gỗ (Xylem)',
  stomata_sun: '🍃 Khí khổng (Stomata) đóng giữa trưa – Tưới nhỏ giọt sáng sớm',
  hydroponics: '💧 Bình tưới nhỏ giọt PET & Thủy canh tĩnh Kratky',
  school_rain: '🏫 Mái trường xanh 200 m² đón cơn mưa rào 30 mm',
  rain_formula: '📐 V = 30 mm × 200 m² × 0.85 = 5.100 Lít nước mưa!',
  first_flush: '🟠 Bộ tách nước mưa đầu mùa (First-Flush) loại bụi mái',
  lid_safety: '🛡️ Đậy nắp lưới kín chống muỗi vằn bảo vệ sức khỏe',
  body_water: '🧬 Cơ thể con người chứa gần 70% là nước sống',
  heart_kidney: '❤️ Tim tuần hoàn máu & Hàng triệu Nephron thận lọc cặn',
  clean_drinking: '🌏 Một Sức Khỏe (One Health): Nước sạch – Sinh thái – Con người',
  ambassador_pledge: '🏅 Mở khóa Huy hiệu Đại sứ Sự Sống 3D cao quý!',
};

export const ComicAndFilmStudio: React.FC<ComicAndFilmStudioProps> = ({ episode, onMarkStepDone }) => {
  const panels: ComicPanel[] = episode?.comic_panels || [];
  const scenes: FilmScene[] = episode?.film_scenes || [];
  const epNum: number = episode?.episode_number || 1;

  // Shared 3-Region Vietnamese Voice Accent Selector
  const [region, setRegion] = useState<AccentRegion>('north');
  const [langMode, setLangMode] = useState<'vi' | 'en' | 'dual'>('dual');

  // ── 1. 3D COMIC READER STATE & LIP-SYNC PLAYER ────────────────────────────
  const [panelIdx, setPanelIdx] = useState(0);
  const [activeComicRole, setActiveComicRole] = useState<'none' | 'nam' | 'nu'>('none');
  const [autoPlayEpisode, setAutoPlayEpisode] = useState(false);
  const autoPlayAbortRef = useRef<number>(0);
  const comicPlayer = useSyncedSpeechPlayer();

  // ── 2. 8 SCIENCE ANIMATION FILMS STATE & CONTINUOUS LIVE CLOCK ────────────
  const [filmPlaying, setFilmPlaying] = useState(true); // Runs immediately on load!
  const [filmSceneIdx, setFilmSceneIdx] = useState(0);
  const [sceneLocalRatio, setSceneLocalRatio] = useState(0); // 0..1 locked to audio/timeline progress
  const [showCc, setShowCc] = useState(true);
  const [filmVoiceOn, setFilmVoiceOn] = useState(true);
  const [audioUnlockTick, setAudioUnlockTick] = useState(0);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const canvasTickRef = useRef<number>(0);
  const sceneRatioRef = useRef<number>(0);
  const filmStartSceneRef = useRef<number>(0);
  const voicedPassCountRef = useRef<number>(0);
  const filmRunTokenRef = useRef<number>(0);
  const filmPlayer = useSyncedSpeechPlayer();

  const resolveVoice = (role: 'nam' | 'nu', isEn: boolean) => {
    if (isEn) return role === 'nam' ? 'en-US-GuyNeural' : 'en-US-AriaNeural';
    return role === 'nam' ? REGION_ROLE_VOICES[region].nam : REGION_ROLE_VOICES[region].nu;
  };

  // Keep ref in sync for 60 FPS canvas loop without recreating effect every frame
  useEffect(() => {
    sceneRatioRef.current = sceneLocalRatio;
  }, [sceneLocalRatio]);

  // On episode switch: reset comic to panel 1 and immediately run the new episode's Science Film!
  useEffect(() => {
    autoPlayAbortRef.current += 1;
    setAutoPlayEpisode(false);
    comicPlayer.stopSynced();
    setActiveComicRole('none');
    setPanelIdx(0);

    filmRunTokenRef.current += 1;
    filmPlayer.stopSynced();
    filmStartSceneRef.current = 0;
    voicedPassCountRef.current = 0;
    setFilmSceneIdx(0);
    setSceneLocalRatio(0);
    setFilmPlaying(true);
  }, [epNum]);

  const stopAllComicSpeech = () => {
    autoPlayAbortRef.current += 1;
    setAutoPlayEpisode(false);
    comicPlayer.stopSynced();
    setActiveComicRole('none');
  };

  const stopFilmPlayback = () => {
    filmRunTokenRef.current += 1;
    filmPlayer.stopSynced();
    setFilmPlaying(false);
  };

  // Speak single comic panel with synchronized 8-viseme mouth & word-by-word karaoke
  const handlePlaySinglePanel = async (idx = panelIdx) => {
    const p = panels[idx];
    if (!p) return;
    stopFilmPlayback();
    autoPlayAbortRef.current += 1;
    setAutoPlayEpisode(false);

    const readEn = langMode === 'en';
    const text = readEn ? p.en : p.vi;
    const voice = resolveVoice(p.speaker, readEn);

    // Prefetch next panel in background for instant response
    if (idx + 1 < panels.length) {
      const nextP = panels[idx + 1];
      prefetchTtsAudioUrl(readEn ? nextP.en : nextP.vi, resolveVoice(nextP.speaker, readEn), readEn ? 'en' : 'vi').catch(
        () => {}
      );
    }

    setActiveComicRole(p.speaker);
    const completed = await comicPlayer.speakSynced({
      text,
      voice,
      lang: readEn ? 'en' : 'vi',
    });
    setActiveComicRole('none');
    if (completed && idx === panels.length - 1) {
      onMarkStepDone('comic');
    }
  };

  // Auto-play all 4 comic panels sequentially with role switching & automatic panel turn!
  const handleAutoPlayAllPanels = async () => {
    if (!panels.length) return;
    stopFilmPlayback();
    const runId = ++autoPlayAbortRef.current;
    setAutoPlayEpisode(true);
    const readEn = langMode === 'en';

    for (let i = panelIdx; i < panels.length; i++) {
      if (runId !== autoPlayAbortRef.current) break;
      setPanelIdx(i);
      const p = panels[i];
      const text = readEn ? p.en : p.vi;
      const voice = resolveVoice(p.speaker, readEn);

      // Prefetch i + 1 while i plays so panel transition is seamless!
      if (i + 1 < panels.length) {
        const np = panels[i + 1];
        prefetchTtsAudioUrl(readEn ? np.en : np.vi, resolveVoice(np.speaker, readEn), readEn ? 'en' : 'vi').catch(
          () => {}
        );
      }

      setActiveComicRole(p.speaker);
      const ok = await comicPlayer.speakSynced({
        text,
        voice,
        lang: readEn ? 'en' : 'vi',
      });
      if (!ok || runId !== autoPlayAbortRef.current) break;
      if (i === panels.length - 1) {
        onMarkStepDone('comic');
      }
    }

    if (runId === autoPlayAbortRef.current) {
      setAutoPlayEpisode(false);
      setActiveComicRole('none');
    }
  };

  // ── CONTINUOUS LIVE SCIENCE FILM SEQUENCER (Runs immediately & loops smoothly!) ──
  const filmPresenterRole: 'nam' | 'nu' = epNum % 2 === 1 ? 'nu' : 'nam';

  useEffect(() => {
    if (!filmPlaying || scenes.length === 0) return;

    // Stop comic voice if active so two voices never talk at once
    autoPlayAbortRef.current += 1;
    setAutoPlayEpisode(false);
    comicPlayer.stopSynced();
    setActiveComicRole('none');

    const runToken = ++filmRunTokenRef.current;
    const readEn = langMode === 'en';
    const voice = resolveVoice(filmPresenterRole, readEn);

    const runContinuousFilm = async () => {
      let startIdx = filmStartSceneRef.current;
      filmStartSceneRef.current = 0;

      while (runToken === filmRunTokenRef.current) {
        const useRealAudio = filmVoiceOn && voicedPassCountRef.current === 0;

        for (let sIdx = startIdx; sIdx < scenes.length; sIdx++) {
          if (runToken !== filmRunTokenRef.current) return;
          setFilmSceneIdx(sIdx);
          setSceneLocalRatio(0);

          const sc = scenes[sIdx];
          const text = readEn ? sc.cc_en : sc.cc_vi;

          if (useRealAudio && sIdx + 1 < scenes.length) {
            const nextSc = scenes[sIdx + 1];
            prefetchTtsAudioUrl(readEn ? nextSc.cc_en : nextSc.cc_vi, voice, readEn ? 'en' : 'vi').catch(() => {});
          }

          const finished = await filmPlayer.speakSynced({
            text,
            voice,
            lang: readEn ? 'en' : 'vi',
            visualOnly: !useRealAudio,
            fallbackToVisualOnBlock: true,
            visualDurationSec: 6.2,
            onFrameProgress: (ratio) => {
              if (runToken === filmRunTokenRef.current) {
                setSceneLocalRatio(ratio);
              }
            },
          });

          if (!finished || runToken !== filmRunTokenRef.current) return;
        }

        if (runToken !== filmRunTokenRef.current) return;
        onMarkStepDone('film', true);
        voicedPassCountRef.current += 1;
        startIdx = 0;
      }
    };

    runContinuousFilm();
    return () => {
      filmRunTokenRef.current += 1;
      filmPlayer.stopSynced();
    };
  }, [filmPlaying, filmVoiceOn, region, langMode, epNum, scenes.length, audioUnlockTick]);

  // ── 60 FPS EPISODE- & SCENE-ACCURATE SCIENCE ANIMATION CANVAS (Always alive!) ──
  useEffect(() => {
    let rafId = 0;
    const render = () => {
      const canvas = canvasRef.current;
      if (canvas) {
        const ctx = canvas.getContext('2d');
        if (ctx) {
          canvasTickRef.current += filmPlaying ? 1 : 0.3;
          drawScienceFilmFrame(
            ctx,
            canvas.width,
            canvas.height,
            epNum,
            filmSceneIdx,
            sceneRatioRef.current,
            canvasTickRef.current
          );
        }
      }
      rafId = requestAnimationFrame(render);
    };
    rafId = requestAnimationFrame(render);
    return () => cancelAnimationFrame(rafId);
  }, [filmPlaying, epNum, filmSceneIdx]);

  const currentPanel = panels[panelIdx] || panels[0];
  const activeScene = scenes[filmSceneIdx] || scenes[0];
  const totalScenes = Math.max(1, scenes.length);
  const overallFilmRatio = Math.min(1, (filmSceneIdx + sceneLocalRatio) / totalScenes);
  const virtualDisplaySec = Math.round(overallFilmRatio * 215); // Maps 4 chaptered scenes to 03:35 chapter timeline

  const handleTogglePlayFilm = () => {
    if (filmPlaying) {
      stopFilmPlayback();
    } else {
      voicedPassCountRef.current = 0;
      if (filmSceneIdx >= scenes.length - 1 && sceneLocalRatio >= 0.98) {
        filmStartSceneRef.current = 0;
        setFilmSceneIdx(0);
        setSceneLocalRatio(0);
      } else {
        filmStartSceneRef.current = filmSceneIdx;
      }
      setFilmPlaying(true);
    }
  };

  const handleSeekFilmScene = (targetRatio: number) => {
    const clamped = Math.max(0, Math.min(0.999, targetRatio));
    const targetScene = Math.min(scenes.length - 1, Math.floor(clamped * totalScenes));
    const remRatio = clamped * totalScenes - targetScene;
    filmStartSceneRef.current = targetScene;
    voicedPassCountRef.current = 0;
    setFilmSceneIdx(targetScene);
    setSceneLocalRatio(remRatio);
    if (filmPlaying) {
      setAudioUnlockTick((t) => t + 1);
    } else {
      setFilmPlaying(true);
    }
  };

  return (
    <div className="space-y-3">
      {/* Shared Studio Voice & Bilingual Lip-Sync Control Strip */}
      <div className="aqua-card px-4 py-2.5 border border-sky-200 flex flex-wrap items-center justify-between gap-2 text-xs bg-gradient-to-r from-sky-50 via-white to-indigo-50">
        <div className="flex items-center gap-2 flex-wrap">
          <span className="font-extrabold text-water-deep">🎙️ Đồng bộ Giọng nói & Khẩu hình 8 Viseme Tiếng Việt:</span>
          <div className="inline-flex rounded-xl bg-white border border-sky-200 p-0.5 font-extrabold text-[11px] shadow-sm">
            {(['north', 'central', 'south'] as AccentRegion[]).map((reg) => (
              <button
                key={reg}
                type="button"
                onClick={() => setRegion(reg)}
                className={`px-2.5 py-1 rounded-lg transition ${
                  region === reg ? 'bg-water-deep text-white shadow-sm' : 'text-slate-600 hover:bg-sky-50'
                }`}
              >
                {REGION_ROLE_VOICES[reg].label} ({REGION_ROLE_VOICES[reg].nam} & {REGION_ROLE_VOICES[reg].nu})
              </button>
            ))}
          </div>
        </div>

        {/* VI | EN | VI/EN Switcher */}
        <div className="flex items-center gap-2">
          <span className="text-[11px] font-bold text-slate-500">Ngôn ngữ đọc & phụ đề:</span>
          <div className="inline-flex rounded-xl bg-white border border-sky-200 p-0.5 font-extrabold text-[11px]">
            {(['vi', 'en', 'dual'] as const).map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setLangMode(m)}
                className={`px-2.5 py-1 rounded-lg ${
                  langMode === m ? 'bg-water-bright text-white' : 'text-slate-600 hover:bg-sky-50'
                }`}
              >
                {m === 'vi' ? 'VI' : m === 'en' ? 'EN' : 'VI / EN'}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* =================================================================== */}
        {/* LEFT: 3D BILINGUAL COMIC READER WITH LIVE RIGGED LIP-SYNC CHARACTERS */}
        {/* =================================================================== */}
        <div className="lg:col-span-6 aqua-card overflow-hidden flex flex-col justify-between border-2 border-sky-200">
          <div>
            <div className="bg-gradient-to-r from-[#0756A5] to-[#009FE3] px-4 py-3 text-white flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2 font-extrabold text-xs sm:text-sm">
                <BookOpen className="w-4 h-4 text-amber-300" />
                <span>
                  Truyện tranh 3D – Tập {epNum}: {episode?.title_vi}
                </span>
              </div>
              {episode?.comic_completed && (
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-emerald-400/25 border border-emerald-200 text-[11px] font-bold">
                  <CheckCircle2 className="w-3.5 h-3.5" /> Đã đọc
                </span>
              )}
            </div>

            {/* Illustrated Episode-Matched 3D Scene Stage + Dual Talking CVA Bot Characters */}
            <div className="relative min-h-[325px] p-3.5 flex flex-col justify-between bg-sky-100 overflow-hidden">
              <img
                src={EPISODE_SCENE_BACKGROUNDS[epNum] || '/images/header_panorama.jpg'}
                alt={episode?.title_vi}
                className="absolute inset-0 w-full h-full object-cover transition-all duration-500"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-slate-950/80 via-slate-900/20 to-slate-900/30" />

              {/* Top Panel Indicator + Scene Visual Callout + Active Voice Role */}
              <div className="relative z-10 flex flex-wrap items-center justify-between gap-1.5">
                <span className="px-2.5 py-1 rounded-full bg-white/95 text-water-deep font-extrabold text-xs shadow">
                  Khung tranh {panelIdx + 1} / {panels.length}
                </span>

                {currentPanel?.scene && (
                  <span className="px-2.5 py-1 rounded-full bg-slate-900/80 backdrop-blur-sm text-cyan-200 border border-cyan-300/35 font-bold text-[11px] shadow">
                    {PANEL_VISUAL_CALLOUTS[currentPanel.scene] || '💧 Khám phá khoa học nguồn nước'}
                  </span>
                )}

                <span className="px-2.5 py-1 rounded-full bg-amber-400 text-water-ink font-extrabold text-[11px] shadow">
                  {currentPanel?.speaker === 'nam'
                    ? `🎙️ CVA Bot Nam (${langMode === 'en' ? 'Guy EN' : REGION_ROLE_VOICES[region].nam})`
                    : `🎙️ CVA Bot Nữ (${langMode === 'en' ? 'Aria EN' : REGION_ROLE_VOICES[region].nu})`}
                </span>
              </div>

              {/* Dual Character Stage + Synchronized Karaoke Speech Bubble */}
              {currentPanel && (
                <div className="relative z-10 mt-4 space-y-2">
                  {/* Speech Bubble with pointer arrow toward speaking character */}
                  <div className="relative bg-white/95 backdrop-blur-md rounded-2xl p-3.5 shadow-2xl border-2 border-sky-200 text-xs sm:text-sm space-y-1.5">
                    {(langMode === 'vi' || langMode === 'dual') && (
                      <p className="font-bold text-water-ink leading-relaxed">
                        <KaraokeHighlightedText
                          text={currentPanel.vi}
                          activeWordIndex={comicPlayer.lipSync.activeWordIndex}
                          isActive={comicPlayer.lipSync.isPlaying}
                          theme="light"
                        />
                      </p>
                    )}
                    {(langMode === 'en' || langMode === 'dual') && (
                      <p className="text-xs font-medium text-sky-700 italic leading-relaxed border-t border-sky-100 pt-1">
                        <KaraokeHighlightedText
                          text={currentPanel.en}
                          activeWordIndex={comicPlayer.lipSync.activeWordIndex}
                          isActive={comicPlayer.lipSync.isPlaying && langMode === 'en'}
                          theme="light"
                        />
                      </p>
                    )}
                    {/* Speech bubble tail pointing down-left to CVA Bot Nam or down-right to CVA Bot Nữ */}
                    <div
                      className={`absolute -bottom-2.5 w-4 h-4 bg-white border-r-2 border-b-2 border-sky-200 rotate-45 ${
                        currentPanel.speaker === 'nam' ? 'left-14' : 'right-14'
                      }`}
                    />
                  </div>

                  {/* Steady Rigged CVA Bot Nam (Left) & CVA Bot Nữ (Right) standing firmly in place! */}
                  <div className="flex items-end justify-between px-3 pt-1">
                    <div className={currentPanel.speaker === 'nam' ? 'opacity-100' : 'opacity-85'}>
                      <TalkingCvaBotAvatar
                        role="nam"
                        isSpeaking={activeComicRole === 'nam' && comicPlayer.lipSync.isPlaying}
                        viseme={comicPlayer.lipSync.viseme}
                        mouthOpenness={comicPlayer.lipSync.mouthOpenness}
                        rmsVolume={comicPlayer.lipSync.rmsVolume}
                        size="md"
                        showVisemeBadge={activeComicRole === 'nam'}
                      />
                    </div>

                    {/* Calm Speech Progress Indicator while speaking */}
                    {comicPlayer.lipSync.isPlaying && (
                      <div className="mb-3 px-3 py-1 rounded-full bg-slate-900/90 border border-sky-400/40 text-sky-200 text-[10px] font-bold flex items-center gap-1.5 shadow-lg">
                        <span className="w-2 h-2 rounded-full bg-emerald-400" />
                        <span>Đang đọc khớp âm {Math.round(comicPlayer.lipSync.progressRatio * 100)}%</span>
                      </div>
                    )}

                    <div className={currentPanel.speaker === 'nu' ? 'opacity-100' : 'opacity-85'}>
                      <TalkingCvaBotAvatar
                        role="nu"
                        isSpeaking={activeComicRole === 'nu' && comicPlayer.lipSync.isPlaying}
                        viseme={comicPlayer.lipSync.viseme}
                        mouthOpenness={comicPlayer.lipSync.mouthOpenness}
                        rmsVolume={comicPlayer.lipSync.rmsVolume}
                        size="md"
                        showVisemeBadge={activeComicRole === 'nu'}
                      />
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Comic Footer Controls */}
          <div className="p-3 bg-sky-50/80 border-t border-sky-100 flex flex-wrap items-center justify-between gap-2 text-xs">
            <div className="flex items-center gap-1.5 flex-wrap">
              <button
                type="button"
                onClick={() =>
                  comicPlayer.lipSync.isPlaying || comicPlayer.lipSync.isLoading
                    ? stopAllComicSpeech()
                    : handlePlaySinglePanel(panelIdx)
                }
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-water-bright text-white font-extrabold shadow-sm hover:bg-sky-600"
              >
                {comicPlayer.lipSync.isLoading ? (
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                ) : comicPlayer.lipSync.isPlaying && !autoPlayEpisode ? (
                  <Square className="w-3.5 h-3.5" />
                ) : (
                  <Volume2 className="w-3.5 h-3.5" />
                )}
                <span>
                  {comicPlayer.lipSync.isPlaying && !autoPlayEpisode ? 'Dừng thoại' : 'Nghe thoại phân vai'}
                </span>
              </button>

              <button
                type="button"
                onClick={() => (autoPlayEpisode ? stopAllComicSpeech() : handleAutoPlayAllPanels())}
                className={`inline-flex items-center gap-1 px-2.5 py-1.5 rounded-xl font-extrabold border transition ${
                  autoPlayEpisode
                    ? 'bg-rose-600 text-white border-rose-600'
                    : 'bg-white text-water-deep border-sky-200 hover:bg-sky-100'
                }`}
                title="Đọc và tự động chuyển qua cả 4 khung tranh"
              >
                {autoPlayEpisode ? <Square className="w-3.5 h-3.5" /> : <FastForward className="w-3.5 h-3.5" />}
                <span>{autoPlayEpisode ? 'Dừng tự động' : 'Đọc cả tập'}</span>
              </button>
            </div>

            <div className="flex items-center gap-1.5">
              <button
                type="button"
                disabled={panelIdx === 0}
                onClick={() => {
                  stopAllComicSpeech();
                  setPanelIdx((i) => Math.max(0, i - 1));
                }}
                className="p-1.5 rounded-xl bg-white border border-sky-200 disabled:opacity-40"
              >
                <ChevronLeft className="w-4 h-4" />
              </button>
              {panelIdx < panels.length - 1 ? (
                <button
                  type="button"
                  onClick={() => {
                    stopAllComicSpeech();
                    setPanelIdx((i) => Math.min(panels.length - 1, i + 1));
                  }}
                  className="px-3 py-1.5 rounded-xl bg-water-deep text-white font-bold inline-flex items-center gap-1"
                >
                  <span>Tiếp</span> <ChevronRight className="w-4 h-4" />
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => onMarkStepDone('comic')}
                  className="px-3 py-1.5 rounded-xl bg-water-green text-white font-extrabold"
                >
                  ✓ Hoàn thành Tập {epNum}
                </button>
              )}
            </div>
          </div>
        </div>

        {/* =================================================================== */}
        {/* RIGHT: 8 AUDIO-LOCKED SCIENCE ANIMATION FILMS WITH TALKING PRESENTER */}
        {/* =================================================================== */}
        <div className="lg:col-span-6 aqua-card overflow-hidden flex flex-col justify-between border-2 border-indigo-200">
          <div>
            <div className="bg-gradient-to-r from-indigo-700 via-[#0756A5] to-[#0DA6A6] px-4 py-3 text-white flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2 font-extrabold text-xs sm:text-sm">
                <Film className="w-4 h-4 text-pink-200" />
                <span>Phim hoạt hình khoa học – {episode?.theme_vi}</span>
              </div>
              {episode?.film_completed && (
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-emerald-400/25 border border-emerald-200 text-[11px] font-bold">
                  <CheckCircle2 className="w-3.5 h-3.5" /> Đã xem
                </span>
              )}
            </div>

            <div className="relative bg-slate-900 min-h-[325px]">
              <canvas ref={canvasRef} width={580} height={325} className="w-full h-[325px] block" />

              {/* Top-Left Chapter Scene & Audio-Sync Status Pill */}
              <div className="absolute top-3 left-3 flex items-center gap-2 bg-slate-900/80 backdrop-blur-sm text-white px-3 py-1 rounded-full border border-white/20 text-[11px] shadow">
                <span
                  className={`w-2 h-2 rounded-full ${
                    filmPlayer.lipSync.isPlaying ? 'bg-emerald-400 animate-ping' : 'bg-sky-400'
                  }`}
                />
                <span className="font-extrabold">
                  Cảnh {filmSceneIdx + 1}/{scenes.length} ({activeScene?.t || '00:00'})
                </span>
                {filmPlayer.lipSync.isLoading && (
                  <span className="text-amber-300 inline-flex items-center gap-1">
                    <Loader2 className="w-3 h-3 animate-spin" /> Đang tải giọng...
                  </span>
                )}
              </div>

              {/* If browser muted ungestured initial autoplay, offer 1-click instant voice unlock */}
              {filmPlaying && filmVoiceOn && filmPlayer.lipSync.autoplayMuted && (
                <button
                  type="button"
                  onClick={() => {
                    filmStartSceneRef.current = filmSceneIdx;
                    voicedPassCountRef.current = 0;
                    setAudioUnlockTick((t) => t + 1);
                  }}
                  className="absolute top-3 right-3 z-20 px-3 py-1 rounded-full bg-amber-400 hover:bg-amber-300 text-slate-950 font-extrabold text-[11px] shadow-lg inline-flex items-center gap-1.5"
                >
                  <Volume2 className="w-3.5 h-3.5" />
                  <span>Bật tiếng thuyết minh</span>
                </button>
              )}

              {/* Center Big Play Button when manually paused */}
              {!filmPlaying && (
                <button
                  type="button"
                  onClick={handleTogglePlayFilm}
                  className="absolute inset-0 m-auto w-16 h-16 rounded-full bg-white/95 hover:bg-white text-water-deep shadow-2xl flex items-center justify-center transition transform hover:scale-105 z-20"
                  title="Phát phim khoa học có thuyết minh khớp khẩu hình"
                >
                  <Play className="w-8 h-8 ml-1 fill-water-deep" />
                </button>
              )}

              {/* Steady CVA Bot Presenter (Standing firmly in 1 spot) + Synchronized Karaoke Bilingual CC */}
              <div className="absolute bottom-2 left-2 right-2 flex items-end gap-2.5 z-10 pointer-events-none">
                <div className="shrink-0">
                  <TalkingCvaBotAvatar
                    role={filmPresenterRole}
                    isSpeaking={filmPlaying && filmPlayer.lipSync.isPlaying}
                    viseme={filmPlayer.lipSync.viseme}
                    mouthOpenness={filmPlayer.lipSync.mouthOpenness}
                    rmsVolume={filmPlayer.lipSync.rmsVolume}
                    size="md"
                    showVisemeBadge={filmPlaying}
                  />
                </div>

                {showCc && activeScene && (
                  <div className="flex-1 bg-slate-950/90 backdrop-blur-md text-white rounded-2xl px-3.5 py-2.5 text-xs space-y-1 border border-sky-300/30 shadow-xl">
                    {(langMode === 'vi' || langMode === 'dual') && (
                      <div className="font-bold text-sky-100 leading-snug">
                        <KaraokeHighlightedText
                          text={activeScene.cc_vi}
                          activeWordIndex={filmPlayer.lipSync.activeWordIndex}
                          isActive={filmPlaying && filmPlayer.lipSync.isPlaying}
                          theme="dark"
                        />
                      </div>
                    )}
                    {(langMode === 'en' || langMode === 'dual') && (
                      <div className="text-[11px] text-amber-200 italic leading-snug">
                        <KaraokeHighlightedText
                          text={activeScene.cc_en}
                          activeWordIndex={filmPlayer.lipSync.activeWordIndex}
                          isActive={filmPlaying && filmPlayer.lipSync.isPlaying && langMode === 'en'}
                          theme="dark"
                        />
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Video Controls Bar */}
          <div className="p-3 bg-slate-900 text-white flex flex-wrap items-center justify-between gap-2 text-xs">
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={handleTogglePlayFilm}
                className="p-1.5 rounded-lg bg-water-bright hover:bg-sky-500 text-white"
                title={filmPlaying ? 'Tạm dừng phim' : 'Phát phim'}
              >
                {filmPlaying ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
              </button>
              <span className="font-mono text-[11px] text-sky-200">
                0{Math.floor(virtualDisplaySec / 60)}:{String(virtualDisplaySec % 60).padStart(2, '0')} / 03:35
              </span>
            </div>

            {/* Scene Jump Dots + Continuous Audio-Synced Progress Slider */}
            <div className="flex-1 min-w-[110px] flex items-center gap-2">
              <input
                type="range"
                min={0}
                max={100}
                step={1}
                value={Math.round(overallFilmRatio * 100)}
                onChange={(e) => handleSeekFilmScene(Number(e.target.value) / 100)}
                className="w-full accent-water-bright cursor-pointer"
              />
            </div>

            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => {
                  filmStartSceneRef.current = filmSceneIdx;
                  voicedPassCountRef.current = 0;
                  setFilmVoiceOn((v) => !v);
                }}
                className={`px-2.5 py-1 rounded-lg font-bold text-[11px] inline-flex items-center gap-1 ${
                  filmVoiceOn ? 'bg-emerald-500 text-white' : 'bg-white/15 text-slate-300'
                }`}
                title="Bật/tắt giọng thuyết minh đồng bộ thời lượng cảnh"
              >
                {filmVoiceOn ? <Volume2 className="w-3.5 h-3.5" /> : <VolumeX className="w-3.5 h-3.5" />}
                <span>Thuyết minh</span>
              </button>
              <button
                type="button"
                onClick={() => setShowCc(!showCc)}
                className={`px-2 py-1 rounded-lg font-bold text-[11px] inline-flex items-center gap-1 ${
                  showCc ? 'bg-amber-400 text-slate-900' : 'bg-white/15 text-slate-300'
                }`}
                title="Phụ đề song ngữ Karaoke"
              >
                <Subtitles className="w-3.5 h-3.5" /> CC
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
