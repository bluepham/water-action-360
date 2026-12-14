import React, { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import L from 'leaflet';
import {
  Award,
  CheckCircle2,
  Clock,
  Cuboid,
  Droplets,
  Flame,
  FlaskConical,
  Globe2,
  Heart,
  Leaf,
  MapPin,
  MessageCircle,
  Recycle,
  ShieldCheck,
  Sparkles,
  Trash2,
  Trees,
  Users,
} from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { SpeakButton } from '../hooks/useVoiceReader';
import { apiFetch } from '../services/api';
import { EChartBox } from '../components/EChartBox';

const MARKER_COLORS: Record<string, string> = {
  water_survey: '#009FE3',
  verified_action: '#22A447',
  needs_survey: '#F59E0B',
  pollution_alert: '#DC2626',
  stem_project: '#7C3AED',
  trash_collection: '#0DA6A6',
  unverified: '#64748B',
};

export const HomePage: React.FC = () => {
  const { t, i18n } = useTranslation();
  const isVi = i18n.language !== 'en';
  const navigate = useNavigate();
  const { user, openAuthModal } = useAuth();

  const [overview, setOverview] = useState<any>(null);
  const [activities, setActivities] = useState<any[]>([]);
  const [activeFilter, setActiveFilter] = useState<string>('all');
  const [chartPeriod, setChartPeriod] = useState<'day' | 'week' | 'month'>('day');
  const [markers, setMarkers] = useState<any[]>([]);

  const miniMapContainerRef = useRef<HTMLDivElement | null>(null);
  const miniMapInstanceRef = useRef<L.Map | null>(null);

  useEffect(() => {
    apiFetch('/api/dashboard/overview').then(setOverview).catch(() => {});
    apiFetch('/api/map/markers').then((r) => setMarkers(r.markers || [])).catch(() => {});
  }, [user]);

  useEffect(() => {
    apiFetch(`/api/activities?category=${activeFilter}`)
      .then((r) => setActivities((r.activities || []).slice(0, 6)))
      .catch(() => {});
  }, [activeFilter, user]);

  // Initialize Real OpenStreetMap Leaflet Mini-Map (Zone E)
  useEffect(() => {
    if (!miniMapContainerRef.current) return;
    if (!miniMapInstanceRef.current) {
      const map = L.map(miniMapContainerRef.current, {
        center: [10.832, 106.685],
        zoom: 12,
        zoomControl: false,
        attributionControl: true,
      });
      L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 18,
        attribution: '&copy; OpenStreetMap',
      }).addTo(map);
      miniMapInstanceRef.current = map;
    }
    const map = miniMapInstanceRef.current;
    map.eachLayer((layer) => {
      if (layer instanceof L.CircleMarker) {
        map.removeLayer(layer);
      }
    });
    markers.forEach((m) => {
      const col = MARKER_COLORS[m.marker_type] || '#009FE3';
      L.circleMarker([m.latitude, m.longitude], {
        radius: 8,
        color: '#FFFFFF',
        weight: 2,
        fillColor: col,
        fillOpacity: 0.92,
      })
        .bindTooltip(m.title)
        .addTo(map);
    });
  }, [markers]);

  useEffect(() => {
    return () => {
      miniMapInstanceRef.current?.remove();
      miniMapInstanceRef.current = null;
    };
  }, []);

  const metrics = overview?.community_metrics || {
    total_water_saved_liters: 0,
    total_trash_collected_kg: 0,
    total_students: 0,
    total_completed_activities: 0,
  };

  const growthSeries = overview?.growth_series || [];
  const chartOption: any = {
    tooltip: { trigger: 'axis' },
    grid: { left: 42, right: 16, top: 24, bottom: 26 },
    xAxis: {
      type: 'category',
      data: growthSeries.map((g: any) => g.date),
      axisLabel: { fontSize: 11, color: '#475569' },
    },
    yAxis: {
      type: 'value',
      name: isVi ? 'Lít nước' : 'Liters',
      axisLabel: { fontSize: 11, color: '#475569' },
      splitLine: { lineStyle: { color: '#E2E8F0', type: 'dashed' } },
    },
    series: [
      {
        name: isVi ? 'Lũy kế nước tiết kiệm (L)' : 'Cumulative Water Saved (L)',
        type: chartPeriod === 'day' ? 'line' : 'bar',
        smooth: true,
        data: growthSeries.map((g: any) =>
          chartPeriod === 'day' ? g.cumulative_water_liters : g.daily_water_liters
        ),
        itemStyle: { color: '#009FE3', borderRadius: [6, 6, 0, 0] },
        areaStyle:
          chartPeriod === 'day'
            ? {
                color: {
                  type: 'linear',
                  x: 0,
                  y: 0,
                  x2: 0,
                  y2: 1,
                  colorStops: [
                    { offset: 0, color: 'rgba(0,159,227,0.35)' },
                    { offset: 1, color: 'rgba(34,164,71,0.03)' },
                  ],
                },
              }
            : undefined,
      },
    ],
  };

  const introSpeechVi =
    'Xin chào các em đến với WATER ACTION 360. Hôm nay chúng ta sẽ cùng bảo vệ nguồn nước qua những thí nghiệm STEM 3D, kiểm tra mẫu nước bằng giấy chỉ thị màu và thực hiện thử thách 21 ngày hành động xanh.';
  const introSpeechEn =
    'Welcome to WATER ACTION 360. Let us protect our water resources together through interactive 3D STEM labs, AI colorimetric strip testing, and the 21-day green water challenge.';

  return (
    <div className="max-w-[1440px] mx-auto px-4 py-6 space-y-6">
      {/* TOP ROW: Zone A (Large Hero Left) + Zone C (Green Action Passport Right) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* KHU VỰC A – BANNER CHÍNH */}
        <section className="lg:col-span-8 relative rounded-3xl overflow-hidden shadow-aqua border border-sky-200/70 bg-white grid grid-cols-1 md:grid-cols-12">
          <div className="md:col-span-7 p-6 sm:p-8 flex flex-col justify-between bg-gradient-to-br from-[#0756A5] via-[#0082C8] to-[#0DA6A6] text-white">
            <div>
              <div className="flex items-center justify-between gap-2 flex-wrap mb-3">
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/15 border border-white/25 text-xs font-bold">
                  <Sparkles className="w-3.5 h-3.5 text-amber-300" />
                  <span>STEM · AI · GIS · 3D LAB</span>
                </span>
                <SpeakButton
                  text={isVi ? introSpeechVi : introSpeechEn}
                  className="!bg-white/95 !text-water-deep !border-white"
                />
              </div>

              <h1 className="text-2xl sm:text-3xl xl:text-4xl font-extrabold leading-tight tracking-tight">
                {t('hero.headline')}
              </h1>

              {/* 3 Core Messages */}
              <div className="flex flex-wrap gap-2 mt-4">
                <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-2xl bg-white/15 backdrop-blur-sm border border-white/25 text-xs font-bold">
                  <Droplets className="w-3.5 h-3.5 text-sky-200" />
                  {t('hero.msg1')}
                </span>
                <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-2xl bg-emerald-500/30 backdrop-blur-sm border border-emerald-200/40 text-xs font-bold">
                  <Recycle className="w-3.5 h-3.5 text-emerald-200" />
                  {t('hero.msg2')}
                </span>
                <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-2xl bg-teal-500/30 backdrop-blur-sm border border-teal-200/40 text-xs font-bold">
                  <Leaf className="w-3.5 h-3.5 text-lime-200" />
                  {t('hero.msg3')}
                </span>
              </div>

              <p className="text-xs sm:text-sm text-sky-50/95 mt-4 leading-relaxed">{t('hero.desc')}</p>
            </div>

            {/* 3 Required Action Buttons */}
            <div className="flex flex-wrap gap-2.5 mt-6">
              <button
                type="button"
                onClick={() => (user ? navigate('/green-actions') : openAuthModal('register'))}
                className="px-4 py-2.5 rounded-2xl bg-white text-water-deep font-extrabold text-xs sm:text-sm shadow-md hover:bg-sky-50 transition"
              >
                🚀 {t('hero.ctaJoin')}
              </button>
              <Link
                to="/stem-3d"
                className="px-4 py-2.5 rounded-2xl bg-water-green hover:bg-emerald-600 text-white font-bold text-xs sm:text-sm shadow-md transition inline-flex items-center gap-1.5"
              >
                <Cuboid className="w-4 h-4" />
                <span>{t('hero.ctaStem')}</span>
              </Link>
              <Link
                to="/water-ai-lab"
                className="px-4 py-2.5 rounded-2xl bg-white/15 hover:bg-white/25 border border-white/35 text-white font-bold text-xs sm:text-sm transition inline-flex items-center gap-1.5"
              >
                <FlaskConical className="w-4 h-4" />
                <span>{t('hero.ctaScan')}</span>
              </Link>
            </div>
          </div>

          {/* Right Student STEM Illustration */}
          <div className="md:col-span-5 relative min-h-[240px] bg-sky-100">
            <img
              src="/images/hero_banner.jpg"
              alt="Học sinh Việt Nam thực hành mô hình lọc nước và kiểm tra pH nguồn nước"
              className="w-full h-full object-cover"
            />
            <div className="absolute bottom-3 left-3 right-3 bg-white/92 backdrop-blur-md rounded-2xl p-2.5 shadow-md border border-sky-100 text-[11px] text-water-ink flex items-center gap-2">
              <ShieldCheck className="w-5 h-5 text-water-green shrink-0" />
              <span className="font-semibold">
                {isVi
                  ? 'Học sinh Việt Nam chế tạo mô hình lọc nước & kiểm tra chỉ thị màu thực tế'
                  : 'Vietnamese students testing STEM water filtration & colorimetric pH'}
              </span>
            </div>
          </div>
        </section>

        {/* KHU VỰC C – HỘ CHIẾU HÀNH ĐỘNG XANH */}
        <section className="lg:col-span-4 aqua-card p-5 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-sky-100">
              <div className="flex items-center gap-2">
                <Award className="w-5 h-5 text-water-green" />
                <h2 className="font-extrabold text-base text-water-deep">{t('home.passportTitle')}</h2>
              </div>
              <span className="text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-emerald-50 text-water-green border border-emerald-200">
                {user ? user.passport.passport_code : 'PASS-360'}
              </span>
            </div>

            {user ? (
              <div className="mt-4 space-y-3.5">
                <div className="flex items-center gap-3">
                  <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-water-deep to-water-teal text-white font-extrabold text-lg flex items-center justify-center shadow-sm">
                    {user.full_name.charAt(0)}
                  </div>
                  <div>
                    <div className="font-extrabold text-sm text-water-ink">{user.full_name}</div>
                    <div className="text-xs text-slate-500">
                      {user.class_name ? `${user.class_name} · ` : ''}
                      {user.school_name}
                    </div>
                    <div className="inline-flex items-center gap-1 mt-1 px-2 py-0.5 rounded-full bg-sky-50 text-water-deep text-[11px] font-bold border border-sky-200">
                      🌱 {isVi ? user.passport.level_vi : user.passport.level_en}
                    </div>
                  </div>
                </div>

                {/* Progress Bar */}
                <div className="bg-sky-50/70 rounded-2xl p-3 border border-sky-100">
                  <div className="flex justify-between text-xs font-bold mb-1.5">
                    <span className="text-water-deep">
                      {t('home.greenPoints')}: {user.passport.total_green_points} {t('common.points')}
                    </span>
                    <span className="text-water-green">{user.passport.progress_pct}%</span>
                  </div>
                  <div className="w-full h-2.5 bg-sky-200/60 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-water-bright to-water-green rounded-full transition-all"
                      style={{ width: `${user.passport.progress_pct}%` }}
                    />
                  </div>
                  <div className="text-[11px] text-slate-500 mt-1">
                    {isVi ? 'Cấp tiếp theo:' : 'Next tier:'}{' '}
                    <strong className="text-water-ink">
                      {isVi ? user.passport.next_level_vi : user.passport.next_level_en} ({user.passport.next_min_points} đ)
                    </strong>
                  </div>
                </div>

                {/* Stats Mini Grid */}
                <div className="grid grid-cols-3 gap-2 text-center">
                  <div className="p-2 rounded-xl bg-emerald-50/80 border border-emerald-100">
                    <div className="text-base font-extrabold text-water-green">
                      {user.passport.completed_activities_count}
                    </div>
                    <div className="text-[10px] text-slate-600 font-semibold">
                      {isVi ? 'Hoạt động' : 'Actions'}
                    </div>
                  </div>
                  <div className="p-2 rounded-xl bg-amber-50/80 border border-amber-100">
                    <div className="text-base font-extrabold text-amber-600">
                      🔥 {user.passport.streak_days}
                    </div>
                    <div className="text-[10px] text-slate-600 font-semibold">{t('home.streakDays')}</div>
                  </div>
                  <div className="p-2 rounded-xl bg-sky-50/80 border border-sky-100">
                    <div className="text-base font-extrabold text-water-bright">
                      {user.passport.verified_water_saved_liters}L
                    </div>
                    <div className="text-[10px] text-slate-600 font-semibold">
                      {isVi ? 'Nước đã lưu' : 'Saved L'}
                    </div>
                  </div>
                </div>

                {/* Earned 3D Badges */}
                <div>
                  <div className="text-xs font-bold text-slate-600 mb-1.5">
                    {t('home.badgesEarned')} ({user.passport.badges.length})
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {user.passport.badges.length === 0 ? (
                      <span className="text-xs text-slate-400">
                        {isVi
                          ? 'Hãy hoàn thành Ngày 01 hoặc phân tích mẫu nước để nhận huy hiệu đầu tiên!'
                          : 'Complete Day 01 or analyze a water sample to earn your first 3D badge!'}
                      </span>
                    ) : (
                      user.passport.badges.slice(0, 5).map((b) => (
                        <span
                          key={b.id}
                          style={{ borderColor: b.color_hex }}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-xl bg-white border-2 text-[11px] font-bold text-water-ink shadow-sm"
                        >
                          🏅 {isVi ? b.name_vi : b.name_en}
                        </span>
                      ))
                    )}
                  </div>
                </div>
              </div>
            ) : (
              <div className="py-6 text-center space-y-3">
                <div className="w-14 h-14 mx-auto rounded-2xl bg-sky-50 border border-sky-200 flex items-center justify-center text-water-bright">
                  <Award className="w-8 h-8" />
                </div>
                <p className="text-xs text-slate-600 px-2">
                  {isVi
                    ? 'Tạo tài khoản học sinh trong 20 giây (không cần email) để sở hữu Hộ chiếu hành động xanh, tích lũy huy hiệu 3D và lưu lịch sử thí nghiệm.'
                    : 'Create a student account in 20 seconds (no email required) to unlock your Green Action Passport and 3D badges.'}
                </p>
                <div className="flex justify-center gap-2">
                  <button
                    onClick={() => openAuthModal('register')}
                    className="px-4 py-2 rounded-xl bg-water-green text-white font-bold text-xs shadow-sm hover:bg-emerald-600"
                  >
                    {isVi ? 'Đăng ký Học sinh' : 'Student Sign Up'}
                  </button>
                  <button
                    onClick={() => openAuthModal('login')}
                    className="px-4 py-2 rounded-xl bg-sky-50 text-water-deep font-bold text-xs border border-sky-200 hover:bg-sky-100"
                  >
                    {isVi ? 'Đăng nhập' : 'Sign In'}
                  </button>
                </div>
              </div>
            )}
          </div>
        </section>
      </div>

      {/* NEW SPOTLIGHT ROW: HÀNH TRÌNH CÙNG CVA BOT NAM & NỮ */}
      <section className="aqua-card overflow-hidden border-2 border-indigo-200/80 grid grid-cols-1 lg:grid-cols-12 shadow-aqua">
        <div className="lg:col-span-5 relative min-h-[210px]">
          <img
            src="/images/cva_bot_hero.jpg"
            alt="Hành trình cùng CVA Bot Nam và CVA Bot Nữ"
            className="w-full h-full object-cover"
          />
          <div className="absolute inset-0 bg-gradient-to-r from-transparent to-indigo-950/35" />
          <div className="absolute bottom-3 left-3 flex gap-2">
            <span className="px-2.5 py-1 rounded-full bg-sky-600/95 text-white text-[11px] font-extrabold shadow">
              🤖 CVA Bot Nam
            </span>
            <span className="px-2.5 py-1 rounded-full bg-purple-600/95 text-white text-[11px] font-extrabold shadow">
              🧬 CVA Bot Nữ
            </span>
          </div>
        </div>

        <div className="lg:col-span-7 p-5 sm:p-6 bg-gradient-to-br from-sky-50 via-white to-indigo-50/70 flex flex-col justify-between gap-4">
          <div>
            <span className="inline-flex items-center gap-1.5 px-3 py-0.5 rounded-full bg-indigo-100 text-indigo-800 text-xs font-extrabold">
              ✨ NÂNG CẤP MỚI · HÀNH TRÌNH CÙNG CVA BOT SONG NGỮ
            </span>
            <h2 className="text-xl sm:text-2xl font-extrabold text-water-deep mt-1.5">
              {isVi
                ? 'Khám phá 8 Tập Truyện Tranh 3D · 8 Phim Khoa Học · 24 Nhiệm Vụ Thực Tiễn & 6 Huy Hiệu GLB 3D'
                : 'Explore 8 Bilingual 3D Comics · 8 Science Films · 24 Missions & 6 Hexagonal 3D GLB Badges'}
            </h2>
            <p className="text-xs sm:text-sm text-slate-600 mt-1">
              {isVi
                ? 'Đồng hành cùng CVA Bot Nam (giọng Minh Đức) & CVA Bot Nữ (giọng Mai Anh): mỗi tập truyện dẫn trực tiếp tới thí nghiệm mô phỏng 3D, nhiệm vụ tiết kiệm nước thật được Giáo viên xác nhận và Kho báu 60 thẻ thuật ngữ Bio-Water English!'
                : 'Join CVA Bot Boy & Girl with dual role-voiced narration: every 3D comic episode connects directly to a 3D lab simulation, teacher-verified water mission, and 60 IPA flashcards!'}
            </p>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap gap-2 text-[11px] font-extrabold">
              <span className="px-2.5 py-1 rounded-xl bg-rose-50 text-rose-800 border border-rose-200">📖 8 Truyện 3D</span>
              <span className="px-2.5 py-1 rounded-xl bg-purple-50 text-purple-800 border border-purple-200">🎬 8 Phim 3D</span>
              <span className="px-2.5 py-1 rounded-xl bg-cyan-50 text-cyan-800 border border-cyan-200">🧊 15 Mô phỏng</span>
              <span className="px-2.5 py-1 rounded-xl bg-emerald-50 text-emerald-800 border border-emerald-200">📋 24 Nhiệm vụ</span>
              <span className="px-2.5 py-1 rounded-xl bg-amber-50 text-amber-800 border border-amber-200">🏅 6 Huy hiệu GLB 3D</span>
            </div>
            <Link
              to="/cva-bot"
              className="px-5 py-2.5 rounded-2xl bg-gradient-to-r from-indigo-600 via-water-bright to-water-green text-white font-extrabold text-xs sm:text-sm shadow-md hover:opacity-95 transition"
            >
              🤖 Mở Hành trình CVA Bot ngay →
            </Link>
          </div>
        </div>
      </section>

      {/* SECOND ROW: Zone B (Community Impact + Chart) & Zone H (Water Drop Bank Live Counter) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* KHU VỰC B – KẾT QUẢ CỘNG ĐỒNG */}
        <section className="lg:col-span-8 aqua-card p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
            <div>
              <h2 className="font-extrabold text-base sm:text-lg text-water-deep">
                {t('home.communityResults')}
              </h2>
              <p className="text-xs text-slate-500">{t('home.verifiedOnlyNote')}</p>
            </div>
            <div className="inline-flex rounded-xl bg-sky-50 p-1 border border-sky-100 text-xs font-bold">
              {(['day', 'week', 'month'] as const).map((p) => (
                <button
                  key={p}
                  onClick={() => setChartPeriod(p)}
                  className={`px-2.5 py-1 rounded-lg ${
                    chartPeriod === p ? 'bg-water-deep text-white' : 'text-slate-600'
                  }`}
                >
                  {p === 'day' ? (isVi ? 'Ngày' : 'Day') : p === 'week' ? (isVi ? 'Tuần' : 'Week') : isVi ? 'Tháng' : 'Month'}
                </button>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-4">
            <div className="p-3.5 rounded-2xl bg-gradient-to-br from-sky-50 to-cyan-50 border border-sky-200/70">
              <Droplets className="w-5 h-5 text-water-bright mb-1" />
              <div className="text-xl font-extrabold text-water-deep">
                {metrics.total_water_saved_liters.toLocaleString()} L
              </div>
              <div className="text-xs text-slate-600 font-medium">{t('home.waterSaved')}</div>
            </div>
            <div className="p-3.5 rounded-2xl bg-gradient-to-br from-emerald-50 to-teal-50 border border-emerald-200/70">
              <Trash2 className="w-5 h-5 text-water-green mb-1" />
              <div className="text-xl font-extrabold text-water-green">
                {metrics.total_trash_collected_kg.toLocaleString()} kg
              </div>
              <div className="text-xs text-slate-600 font-medium">{t('home.trashCollected')}</div>
            </div>
            <div className="p-3.5 rounded-2xl bg-gradient-to-br from-indigo-50 to-sky-50 border border-indigo-200/70">
              <Users className="w-5 h-5 text-indigo-600 mb-1" />
              <div className="text-xl font-extrabold text-water-ink">{metrics.total_students}</div>
              <div className="text-xs text-slate-600 font-medium">{t('home.studentsJoined')}</div>
            </div>
            <div className="p-3.5 rounded-2xl bg-gradient-to-br from-amber-50 to-orange-50 border border-amber-200/70">
              <CheckCircle2 className="w-5 h-5 text-amber-600 mb-1" />
              <div className="text-xl font-extrabold text-amber-700">{metrics.total_completed_activities}</div>
              <div className="text-xs text-slate-600 font-medium">{t('home.activitiesCompleted')}</div>
            </div>
          </div>

          <EChartBox option={chartOption} height="200px" />
        </section>

        {/* KHU VỰC H – NGÂN HÀNG GIỌT NƯỚC */}
        <section className="lg:col-span-4 rounded-3xl overflow-hidden shadow-aqua bg-gradient-to-br from-[#0756A5] via-[#009FE3] to-[#22A447] text-white p-6 flex flex-col justify-between relative">
          <div>
            <div className="flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/20 text-xs font-bold">
                <Droplets className="w-4 h-4" />
                {t('home.waterBankTitle')}
              </span>
              <Globe2 className="w-6 h-6 text-sky-100 animate-float-slow" />
            </div>

            <div className="my-6 text-center">
              <div className="inline-flex items-center justify-center w-20 h-20 rounded-full bg-white/20 backdrop-blur-md border-2 border-white/40 mb-3 animate-float-slow">
                <Droplets className="w-10 h-10 text-white fill-sky-200" />
              </div>
              <div className="text-4xl font-extrabold tracking-tight drop-shadow">
                {metrics.total_water_saved_liters.toLocaleString()}{' '}
                <span className="text-xl font-bold">{t('common.liters')}</span>
              </div>
              <p className="text-xs text-sky-100 mt-1.5">
                {isVi
                  ? 'Tổng thể tích nước tiết kiệm, thu gom nước mưa & tái sử dụng đã được xác minh'
                  : 'Total verified water conserved, harvested & reused'}
              </p>
            </div>
          </div>

          <div className="space-y-3">
            <div className="bg-white/15 backdrop-blur-sm rounded-2xl p-3 flex items-center justify-between text-xs">
              <span className="flex items-center gap-1.5 font-semibold">
                <Trees className="w-4 h-4 text-emerald-200" />
                {isVi ? 'Tương đương tưới mát cây xanh:' : 'Equivalent tree waterings:'}
              </span>
              <strong className="text-sm">{Math.round(metrics.total_water_saved_liters / 5)} cây</strong>
            </div>
            <Link
              to="/water-bank"
              className="block w-full text-center py-2.5 rounded-2xl bg-white text-water-deep font-extrabold text-xs shadow hover:bg-sky-50 transition"
            >
              {isVi ? 'Mở Ngân hàng giọt nước & Công thức tính →' : 'Open Water Drop Bank & Formulas →'}
            </Link>
          </div>
        </section>
      </div>

      {/* THIRD ROW: Zone D (Featured Green Actions Left) + Zone E (Mini Green Map Right) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* KHU VỰC D – HOẠT ĐỘNG NỔI BẬT */}
        <section className="lg:col-span-8 aqua-card p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
            <h2 className="font-extrabold text-base sm:text-lg text-water-deep">
              {t('home.featuredActivities')}
            </h2>
            <Link to="/green-actions" className="text-xs font-bold text-water-bright hover:underline">
              {isVi ? 'Gửi minh chứng mới →' : 'Submit New Evidence →'}
            </Link>
          </div>

          {/* 6 Category Filters */}
          <div className="flex flex-wrap gap-1.5 mb-4">
            {[
              { id: 'all', label: t('home.filterAll') },
              { id: 'saving', label: t('home.filterSaving') },
              { id: 'reuse', label: t('home.filterReuse') },
              { id: 'clean', label: t('home.filterClean') },
              { id: 'stem', label: t('home.filterStem') },
              { id: 'survey', label: t('home.filterSurvey') },
            ].map((f) => (
              <button
                key={f.id}
                onClick={() => setActiveFilter(f.id)}
                className={`px-3 py-1.5 rounded-xl text-xs font-bold transition ${
                  activeFilter === f.id
                    ? 'bg-water-deep text-white shadow-sm'
                    : 'bg-sky-50 text-water-ink hover:bg-sky-100'
                }`}
              >
                {f.label}
              </button>
            ))}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {activities.map((act) => (
              <article
                key={act.id}
                className="rounded-2xl border border-sky-100 overflow-hidden bg-white hover:shadow-md transition flex flex-col justify-between"
              >
                <div>
                  <div className="relative h-40 bg-sky-100">
                    <img
                      src={act.after_image_url || act.before_image_url || '/images/hero_banner.jpg'}
                      alt={act.title}
                      className="w-full h-full object-cover"
                    />
                    <span
                      className={`absolute top-2.5 right-2.5 px-2.5 py-0.5 rounded-full text-[11px] font-bold shadow-sm ${
                        act.status === 'approved'
                          ? 'bg-emerald-500 text-white'
                          : 'bg-amber-400 text-water-ink'
                      }`}
                    >
                      {act.status === 'approved' ? `✓ ${t('common.approved')}` : `⏳ ${t('common.pending')}`}
                    </span>
                  </div>
                  <div className="p-3.5">
                    <div className="text-[11px] font-bold text-water-bright">
                      {isVi ? act.category_label_vi : act.category_label_en}
                    </div>
                    <h3 className="font-bold text-sm text-water-ink mt-0.5 line-clamp-2">{act.title}</h3>
                    <p className="text-xs text-slate-500 mt-1 line-clamp-2">{act.quantitative_result}</p>
                  </div>
                </div>
                <div className="px-3.5 py-2.5 bg-sky-50/60 border-t border-sky-100 flex items-center justify-between text-[11px] text-slate-600">
                  <span className="font-semibold truncate max-w-[150px]">👥 {act.team_name}</span>
                  <div className="flex items-center gap-3">
                    <span className="inline-flex items-center gap-1">
                      <Heart className="w-3.5 h-3.5 text-rose-500" /> {act.likes_count}
                    </span>
                    <span className="inline-flex items-center gap-1">
                      <MessageCircle className="w-3.5 h-3.5 text-sky-600" /> {act.comments_count}
                    </span>
                    <span>{act.performed_at}</span>
                  </div>
                </div>
              </article>
            ))}
          </div>
        </section>

        {/* RIGHT STACK: Zone E (Mini Green Map) + Zone G (21-Day Challenge) + Zone F (Teacher/Student Role Box) */}
        <div className="lg:col-span-4 space-y-6">
          {/* KHU VỰC E – BẢN ĐỒ XANH THU NHỎ */}
          <section className="aqua-card p-4">
            <div className="flex items-center justify-between mb-2.5">
              <div className="flex items-center gap-1.5 font-extrabold text-sm text-water-deep">
                <MapPin className="w-4 h-4 text-water-green" />
                <span>{t('home.miniMapTitle')}</span>
              </div>
              <Link
                to="/green-map"
                className="text-xs font-bold text-water-bright hover:underline"
              >
                {t('home.openFullMap')} ↗
              </Link>
            </div>
            <div
              onClick={() => navigate('/green-map')}
              className="relative h-52 rounded-2xl overflow-hidden border border-sky-200 cursor-pointer"
            >
              <div ref={miniMapContainerRef} className="w-full h-full" />
            </div>
            <div className="flex flex-wrap gap-2 mt-2.5 text-[10px] font-semibold text-slate-600">
              <span className="inline-flex items-center gap-1">
                <i className="w-2.5 h-2.5 rounded-full bg-[#009FE3]" /> Khảo sát nước
              </span>
              <span className="inline-flex items-center gap-1">
                <i className="w-2.5 h-2.5 rounded-full bg-[#22A447]" /> Hành động xanh
              </span>
              <span className="inline-flex items-center gap-1">
                <i className="w-2.5 h-2.5 rounded-full bg-[#DC2626]" /> Cảnh báo
              </span>
              <span className="inline-flex items-center gap-1">
                <i className="w-2.5 h-2.5 rounded-full bg-[#7C3AED]" /> Dự án STEM
              </span>
            </div>
          </section>

          {/* KHU VỰC G – THỬ THÁCH 21 NGÀY */}
          <section className="aqua-card p-4 bg-gradient-to-br from-white to-emerald-50/50">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-1.5 font-extrabold text-sm text-water-green">
                <Flame className="w-4 h-4 text-amber-500" />
                <span>{t('home.challengeTitle')}</span>
              </div>
              <span className="text-xs font-extrabold text-water-deep">
                {overview?.challenge_preview?.completed_days || 0} / 21 {isVi ? 'ngày' : 'days'}
              </span>
            </div>
            <div className="w-full h-2 bg-emerald-100 rounded-full overflow-hidden mb-3">
              <div
                className="h-full bg-water-green rounded-full"
                style={{ width: `${((overview?.challenge_preview?.completed_days || 0) / 21) * 100}%` }}
              />
            </div>
            {overview?.challenge_preview && (
              <div className="p-3 rounded-2xl bg-white border border-emerald-100 text-xs space-y-1.5">
                <div className="font-bold text-water-deep">
                  {isVi ? 'Nhiệm vụ hôm nay' : "Today's Mission"} (Ngày {overview.challenge_preview.day_number}):{' '}
                  {isVi ? overview.challenge_preview.title_vi : overview.challenge_preview.title_en}
                </div>
                <p className="text-slate-600">
                  {isVi ? overview.challenge_preview.task_vi : overview.challenge_preview.task_en}
                </p>
              </div>
            )}
            <Link
              to="/challenges"
              className="mt-3 block w-full text-center py-2 rounded-xl bg-water-green text-white font-bold text-xs hover:bg-emerald-600 transition"
            >
              {isVi ? 'Thực hiện & Nộp minh chứng ngày hôm nay →' : "Complete Today's Challenge →"}
            </Link>
          </section>

          {/* KHU VỰC F – QUẢN TRỊ & KIỂM DUYỆT (GV) HOẶC NHIỆM VỤ CÁ NHÂN (HS) */}
          <section className="aqua-card p-4">
            {user && (user.role === 'teacher' || user.role === 'admin') ? (
              <div>
                <div className="flex items-center gap-2 font-extrabold text-sm text-water-deep mb-3">
                  <ShieldCheck className="w-4 h-4 text-water-green" />
                  <span>{t('home.teacherZoneTitle')}</span>
                </div>
                <div className="grid grid-cols-2 gap-2 text-xs">
                  <Link
                    to="/admin"
                    className="p-2.5 rounded-xl bg-amber-50 border border-amber-200 font-bold text-amber-800 hover:bg-amber-100"
                  >
                    ⏳ Chờ duyệt ({overview?.teacher_queue?.pending_activities || 0})
                  </Link>
                  <Link
                    to="/admin"
                    className="p-2.5 rounded-xl bg-sky-50 border border-sky-200 font-bold text-water-deep hover:bg-sky-100"
                  >
                    🧪 Mẫu nước AI ({overview?.teacher_queue?.pending_water_scans || 0})
                  </Link>
                  <Link
                    to="/admin"
                    className="p-2.5 rounded-xl bg-emerald-50 border border-emerald-200 font-bold text-emerald-800 hover:bg-emerald-100"
                  >
                    👩‍🎓 Quản lý học sinh
                  </Link>
                  <Link
                    to="/admin"
                    className="p-2.5 rounded-xl bg-indigo-50 border border-indigo-200 font-bold text-indigo-800 hover:bg-indigo-100"
                  >
                    📊 Xuất báo cáo KHKT
                  </Link>
                </div>
              </div>
            ) : (
              <div>
                <div className="flex items-center gap-2 font-extrabold text-sm text-water-deep mb-2.5">
                  <Clock className="w-4 h-4 text-water-bright" />
                  <span>{t('home.studentZoneTitle')}</span>
                </div>
                <ul className="space-y-2 text-xs text-slate-700">
                  <li className="p-2.5 rounded-xl bg-sky-50/80 border border-sky-100 flex items-center justify-between">
                    <span>🧪 Kiểm tra 1 mẫu nước bằng giấy chỉ thị pH</span>
                    <Link to="/water-ai-lab" className="font-bold text-water-bright">
                      Mở Lab →
                    </Link>
                  </li>
                  <li className="p-2.5 rounded-xl bg-emerald-50/80 border border-emerald-100 flex items-center justify-between">
                    <span>🧊 Thực hành Mô hình lọc nước & thu nước mưa 3D</span>
                    <Link to="/stem-3d" className="font-bold text-water-green">
                      Thực hành →
                    </Link>
                  </li>
                </ul>
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  );
};
