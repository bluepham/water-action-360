import React, { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  Bell,
  Bot,
  ChevronDown,
  Compass,
  Cuboid,
  Droplets,
  Flame,
  FlaskConical,
  Home,
  Leaf,
  LogOut,
  MapPin,
  Menu,
  ShieldCheck,
  Users,
  Volume2,
  VolumeX,
} from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { useVoiceReader } from '../hooks/useVoiceReader';
import { apiFetch } from '../services/api';

export const HeaderNav: React.FC = () => {
  const { t, i18n } = useTranslation();
  const location = useLocation();
  const { user, openAuthModal, logout, refreshUser } = useAuth();
  const { voices, voiceEnabled, setVoiceEnabled, selectedVoice, setSelectedVoice, vieneuOnline } = useVoiceReader();

  const [notifOpen, setNotifOpen] = useState(false);
  const [notifs, setNotifs] = useState<any[]>([]);
  const [accountOpen, setAccountOpen] = useState(false);
  const [exploreOpen, setExploreOpen] = useState(false);

  const isVi = i18n.language !== 'en';

  const toggleLanguage = (lang: 'vi' | 'en') => {
    i18n.changeLanguage(lang);
    if (user) {
      apiFetch('/api/auth/preferences', {
        method: 'PATCH',
        body: JSON.stringify({ preferred_lang: lang }),
      }).catch(() => {});
    }
  };

  const handleOpenNotifs = async () => {
    const next = !notifOpen;
    setNotifOpen(next);
    if (next && user) {
      try {
        const res = await apiFetch<{ notifications: any[] }>('/api/notifications');
        setNotifs(res.notifications || []);
      } catch {
        setNotifs([]);
      }
    }
  };

  const markRead = async (id: number) => {
    await apiFetch(`/api/notifications/${id}/read`, { method: 'POST' }).catch(() => {});
    setNotifs((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
    refreshUser();
  };

  const navItems = [
    { path: '/', label: t('nav.home'), icon: Home },
    { path: '/green-map', label: t('nav.greenMap'), icon: MapPin },
    { path: '/green-actions', label: t('nav.greenActions'), icon: Leaf },
    { path: '/community', label: t('nav.community'), icon: Users },
    { path: '/challenges', label: t('nav.challenge21'), icon: Flame },
    { path: '/water-bank', label: t('nav.waterBank'), icon: Droplets },
    { path: '/stem-3d', label: t('nav.stem3d'), icon: Cuboid },
    { path: '/water-ai-lab', label: t('nav.aiLab'), icon: FlaskConical },
    { path: '/cva-bot', label: t('nav.cvaBot'), icon: Bot, highlight: true },
    { path: '/ai-assistant', label: t('nav.assistant'), icon: Bot },
  ];

  const primaryMobileItems = navItems.slice(0, 5);
  const overflowMobileItems = navItems.slice(5);

  return (
    <header className="sticky top-0 z-40 shadow-aqua">
      {/* Top Scenic River-Lake-School Header (background clipped separately so dropdowns never clip!) */}
      <div className="relative z-30 bg-water-deep text-white">
        <div className="absolute inset-0 overflow-hidden pointer-events-none">
          <img
            src="/images/header_panorama.jpg"
            alt="Phong cảnh sông hồ và trường học xanh"
            className="w-full h-full object-cover opacity-25"
          />
          <div className="absolute inset-0 bg-gradient-to-r from-[#0756A5]/92 via-[#009FE3]/82 to-[#0DA6A6]/88" />
        </div>

        <div className="relative max-w-[1440px] mx-auto px-4 py-2.5 flex flex-wrap items-center justify-between gap-3">
          {/* Logo + Water Drop & Leaf Emblem + Slogan */}
          <Link to="/" className="flex items-center gap-3 group">
            <div className="relative w-11 h-11 rounded-2xl bg-white/95 shadow-md flex items-center justify-center shrink-0 group-hover:scale-105 transition-transform">
              <Droplets className="w-6 h-6 text-water-bright fill-sky-200" />
              <Leaf className="w-4 h-4 text-water-green fill-emerald-300 absolute -bottom-0.5 -right-0.5 bg-white rounded-full p-0.5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-lg sm:text-xl font-extrabold tracking-tight text-white drop-shadow-sm">
                  {t('brand.name')}
                </span>
                <span className="hidden md:inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-400/25 border border-emerald-200/40 text-emerald-50">
                  STEM · AI · GIS · 3D
                </span>
              </div>
              <p className="text-[11px] sm:text-xs text-sky-100 font-medium">{t('brand.slogan')}</p>
            </div>
          </Link>

          {/* Right Controls: Voice Selector, Voice Toggle, VI/EN Switch, Bell, User Profile */}
          <div className="flex items-center gap-2 flex-wrap">
            {/* Regional Voice Selector (VieNeu-TTS 3 Regions + English) */}
            <div className="hidden lg:flex items-center bg-white/15 backdrop-blur-sm border border-white/25 rounded-xl px-2 py-1 text-xs">
              <span
                className={`w-2 h-2 rounded-full mr-1.5 ${vieneuOnline ? 'bg-emerald-300' : 'bg-amber-300'}`}
                title={vieneuOnline ? 'VieNeu-TTS v3 Turbo đang kết nối' : 'Chế độ giọng đọc dự phòng'}
              />
              <select
                aria-label={t('header.voiceRegionSelect')}
                value={selectedVoice}
                onChange={(e) => {
                  const v = e.target.value;
                  setSelectedVoice(v);
                  if (user) {
                    apiFetch('/api/auth/preferences', {
                      method: 'PATCH',
                      body: JSON.stringify({ preferred_voice: v }),
                    }).catch(() => {});
                  }
                }}
                className="bg-transparent text-white font-medium focus:outline-none cursor-pointer pr-1 max-w-[205px]"
              >
                {voices.map((v) => (
                  <option key={v.id} value={v.id} className="text-water-ink">
                    {v.name} — {isVi ? v.group_vi : v.group_en}
                  </option>
                ))}
              </select>
            </div>

            {/* Voice On/Off Toggle */}
            <button
              type="button"
              onClick={() => setVoiceEnabled(!voiceEnabled)}
              className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl text-xs font-semibold border transition-all ${
                voiceEnabled
                  ? 'bg-emerald-500/90 border-emerald-300 text-white shadow-sm'
                  : 'bg-white/10 border-white/25 text-sky-100 hover:bg-white/20'
              }`}
              title={voiceEnabled ? t('header.voiceOn') : t('header.voiceOff')}
            >
              {voiceEnabled ? <Volume2 className="w-3.5 h-3.5" /> : <VolumeX className="w-3.5 h-3.5" />}
              <span className="hidden sm:inline">{voiceEnabled ? 'TTS' : 'Mute'}</span>
            </button>

            {/* VI / EN Bilingual Switch */}
            <div className="inline-flex rounded-xl bg-white/15 border border-white/25 p-0.5 text-xs font-bold">
              <button
                type="button"
                onClick={() => toggleLanguage('vi')}
                className={`px-2.5 py-1 rounded-lg transition-all ${
                  isVi ? 'bg-white text-water-deep shadow-sm' : 'text-white/85 hover:text-white'
                }`}
              >
                VI
              </button>
              <button
                type="button"
                onClick={() => toggleLanguage('en')}
                className={`px-2.5 py-1 rounded-lg transition-all ${
                  !isVi ? 'bg-white text-water-deep shadow-sm' : 'text-white/85 hover:text-white'
                }`}
              >
                EN
              </button>
            </div>

            {/* Notification Bell */}
            {user && (
              <div className="relative">
                <button
                  type="button"
                  onClick={handleOpenNotifs}
                  className="relative p-2 rounded-xl bg-white/15 hover:bg-white/25 border border-white/25 transition"
                  aria-label={t('header.notifications')}
                >
                  <Bell className="w-4 h-4" />
                  {user.unread_notifications > 0 && (
                    <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-amber-400 text-water-ink text-[10px] font-extrabold flex items-center justify-center">
                      {user.unread_notifications}
                    </span>
                  )}
                </button>
                {notifOpen && (
                  <div className="absolute right-0 mt-2 w-80 bg-white text-water-ink rounded-2xl shadow-xl border border-sky-100 p-3 z-50">
                    <div className="font-bold text-sm text-water-deep pb-2 border-b border-slate-100">
                      {t('header.notifications')}
                    </div>
                    <div className="max-h-64 overflow-y-auto divide-y divide-slate-100 mt-1">
                      {notifs.length === 0 ? (
                        <p className="text-xs text-slate-500 py-4 text-center">{t('header.noNotifications')}</p>
                      ) : (
                        notifs.map((n) => (
                          <div
                            key={n.id}
                            onClick={() => markRead(n.id)}
                            className={`py-2 px-2 rounded-lg cursor-pointer hover:bg-sky-50 text-xs ${
                              !n.is_read ? 'bg-sky-50/70 font-semibold' : ''
                            }`}
                          >
                            <div className="text-water-deep font-bold">{isVi ? n.title_vi : n.title_en}</div>
                            <div className="text-slate-600 mt-0.5">{isVi ? n.message_vi : n.message_en}</div>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* User Avatar, Name, Class, School & Account Menu */}
            {user ? (
              <div className="relative">
                <button
                  type="button"
                  onClick={() => setAccountOpen(!accountOpen)}
                  className="flex items-center gap-2 bg-white/95 text-water-ink hover:bg-white px-2.5 py-1.5 rounded-2xl shadow-sm transition"
                >
                  <div className="w-7 h-7 rounded-full bg-gradient-to-br from-water-bright to-water-green text-white font-extrabold text-xs flex items-center justify-center">
                    {user.full_name.charAt(0).toUpperCase()}
                  </div>
                  <div className="text-left hidden sm:block leading-tight">
                    <div className="text-xs font-bold text-water-ink max-w-[175px] truncate">{user.full_name}</div>
                    <div className="text-[10px] text-slate-500 max-w-[175px] truncate">
                      {user.class_name ? `${user.class_name} · ` : ''}
                      {user.school_name}
                    </div>
                  </div>
                  <ChevronDown className="w-3.5 h-3.5 text-slate-500" />
                </button>
                {accountOpen && (
                  <div className="absolute right-0 mt-2 w-60 bg-white text-water-ink rounded-2xl shadow-xl border border-sky-100 p-2 z-50 text-xs">
                    <div className="px-3 py-2 border-b border-slate-100">
                      <div className="font-bold text-water-deep">{user.full_name}</div>
                      <div className="text-slate-500 mt-0.5">@{user.username} · {user.passport.passport_code}</div>
                    </div>
                    {(user.role === 'teacher' || user.role === 'admin') && (
                      <Link
                        to="/admin"
                        onClick={() => setAccountOpen(false)}
                        className="flex items-center gap-2 px-3 py-2 rounded-xl hover:bg-sky-50 font-semibold text-water-deep mt-1"
                      >
                        <ShieldCheck className="w-4 h-4 text-water-green" />
                        <span>{t('nav.admin')}</span>
                      </Link>
                    )}
                    <button
                      type="button"
                      onClick={() => {
                        setAccountOpen(false);
                        logout();
                      }}
                      className="w-full flex items-center gap-2 px-3 py-2 rounded-xl hover:bg-rose-50 text-rose-600 font-semibold mt-1"
                    >
                      <LogOut className="w-4 h-4" />
                      <span>{t('header.logout')}</span>
                    </button>
                  </div>
                )}
              </div>
            ) : (
              <button
                type="button"
                onClick={() => openAuthModal('register')}
                className="px-3.5 py-1.5 rounded-2xl bg-white text-water-deep font-bold text-xs shadow-sm hover:bg-sky-50 transition"
              >
                {t('header.loginRegister')}
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Horizontal Main Navigation Bar (9 Required Items + Admin / Mobile Explore) */}
      <nav className="bg-white/95 backdrop-blur-md border-b border-sky-100">
        <div className="max-w-[1440px] mx-auto px-3">
          {/* Desktop 10-item (+ Teacher Admin) horizontal bar */}
          <div className="hidden xl:flex items-center justify-between py-1.5 gap-0.5">
            {navItems.map((item: any) => {
              const Icon = item.icon;
              const active = location.pathname === item.path;
              return (
                <Link
                  key={item.path}
                  to={item.path}
                  className={`flex items-center gap-1 px-2 py-1.5 rounded-xl text-[11px] font-bold transition-all whitespace-nowrap ${
                    active
                      ? item.highlight
                        ? 'bg-gradient-to-r from-indigo-600 to-purple-600 text-white shadow-sm'
                        : 'bg-gradient-to-r from-water-deep to-water-bright text-white shadow-sm'
                      : item.highlight
                      ? 'bg-indigo-50 text-indigo-800 border border-indigo-200 hover:bg-indigo-100'
                      : 'text-water-ink/80 hover:bg-sky-50 hover:text-water-deep'
                  }`}
                >
                  <Icon
                    className={`w-3.5 h-3.5 shrink-0 ${
                      active ? 'text-white' : item.highlight ? 'text-indigo-600' : 'text-water-bright'
                    }`}
                  />
                  <span>{item.label}</span>
                </Link>
              );
            })}
            {(user?.role === 'teacher' || user?.role === 'admin') && (
              <Link
                to="/admin"
                className={`flex items-center gap-1 px-2 py-1.5 rounded-xl text-[11px] font-bold transition-all whitespace-nowrap ${
                  location.pathname === '/admin'
                    ? 'bg-water-green text-white shadow-sm'
                    : 'bg-emerald-50 text-emerald-800 hover:bg-emerald-100'
                }`}
              >
                <ShieldCheck className="w-3.5 h-3.5 shrink-0" />
                <span>{t('nav.admin')}</span>
              </Link>
            )}
          </div>

          {/* Tablet / Mobile bar with "Khám phá / Explore" overflow menu so layout never breaks */}
          <div className="flex xl:hidden items-center justify-between py-1.5 gap-1 overflow-x-auto">
            <div className="flex items-center gap-1">
              {primaryMobileItems.map((item) => {
                const Icon = item.icon;
                const active = location.pathname === item.path;
                return (
                  <Link
                    key={item.path}
                    to={item.path}
                    className={`flex items-center gap-1 px-2.5 py-1.5 rounded-xl text-xs font-bold whitespace-nowrap ${
                      active ? 'bg-water-deep text-white' : 'text-water-ink hover:bg-sky-50'
                    }`}
                  >
                    <Icon className="w-3.5 h-3.5" />
                    <span>{item.label}</span>
                  </Link>
                );
              })}
            </div>

            <div className="relative shrink-0">
              <button
                type="button"
                onClick={() => setExploreOpen(!exploreOpen)}
                className="flex items-center gap-1 px-2.5 py-1.5 rounded-xl text-xs font-bold bg-sky-50 text-water-deep border border-sky-200"
              >
                <Compass className="w-3.5 h-3.5" />
                <span>{t('nav.explore')}</span>
                <Menu className="w-3.5 h-3.5" />
              </button>
              {exploreOpen && (
                <div className="fixed right-3 mt-2 w-60 bg-white rounded-2xl shadow-2xl border border-sky-100 p-2 z-50">
                  {overflowMobileItems.map((item) => {
                    const Icon = item.icon;
                    return (
                      <Link
                        key={item.path}
                        to={item.path}
                        onClick={() => setExploreOpen(false)}
                        className="flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-bold text-water-ink hover:bg-sky-50"
                      >
                        <Icon className="w-4 h-4 text-water-bright" />
                        <span>{item.label}</span>
                      </Link>
                    );
                  })}
                  {(user?.role === 'teacher' || user?.role === 'admin') && (
                    <Link
                      to="/admin"
                      onClick={() => setExploreOpen(false)}
                      className="flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-bold text-emerald-700 bg-emerald-50 mt-1"
                    >
                      <ShieldCheck className="w-4 h-4" />
                      <span>{t('nav.admin')}</span>
                    </Link>
                  )}
                </div>
              )}
            </div>
          </div>
        </div>
      </nav>
    </header>
  );
};
