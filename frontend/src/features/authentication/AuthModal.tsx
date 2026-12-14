import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { X, Droplets, ShieldCheck, UserPlus, LogIn } from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';
import { apiFetch } from '../../services/api';

const VIETNAM_PROVINCES = [
  'TP. Hồ Chí Minh',
  'Hà Nội',
  'Đà Nẵng',
  'Cần Thơ',
  'Hải Phòng',
  'Thừa Thiên Huế',
  'An Giang',
  'Bình Dương',
  'Đồng Nai',
  'Khánh Hòa',
  'Lâm Đồng',
  'Nghệ An',
  'Ninh Bình',
  'Quảng Ninh',
  'Thanh Hóa',
];

export const AuthModal: React.FC = () => {
  const { t } = useTranslation();
  const { authModalOpen, authModalDefaultTab, closeAuthModal, login, registerStudent } = useAuth();
  const [tab, setTab] = useState<'login' | 'register'>(authModalDefaultTab);
  const [error, setError] = useState<string>('');
  const [busy, setBusy] = useState<boolean>(false);
  const [schools, setSchools] = useState<any[]>([]);

  // Login fields
  const [loginUsername, setLoginUsername] = useState('');
  const [loginPassword, setLoginPassword] = useState('');

  // Student Registration (NO email required!)
  const [fullName, setFullName] = useState('');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [className, setClassName] = useState('8A1');
  const [gradeLevel, setGradeLevel] = useState('Khối 8');
  const [schoolName, setSchoolName] = useState('Trường THCS Phan Văn Trị');
  const [province, setProvince] = useState('TP. Hồ Chí Minh');
  const [schoolCode, setSchoolCode] = useState('');

  useEffect(() => {
    setTab(authModalDefaultTab);
    setError('');
  }, [authModalDefaultTab, authModalOpen]);

  useEffect(() => {
    if (authModalOpen) {
      apiFetch<{ schools: any[] }>('/api/schools')
        .then((r) => setSchools(r.schools || []))
        .catch(() => {});
    }
  }, [authModalOpen]);

  if (!authModalOpen) return null;

  const handleLoginSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      await login(loginUsername, loginPassword);
    } catch (err: any) {
      setError(err.message || 'Đăng nhập thất bại.');
    } finally {
      setBusy(false);
    }
  };

  const handleRegisterSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      await registerStudent({
        full_name: fullName,
        username,
        password,
        confirm_password: confirmPassword,
        class_name: className,
        grade_level: gradeLevel,
        school_name: schoolName,
        province,
        school_code: schoolCode || undefined,
      });
    } catch (err: any) {
      setError(err.message || 'Đăng ký thất bại.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/55 backdrop-blur-sm flex items-center justify-center p-4 overflow-y-auto">
      <div className="bg-white rounded-3xl shadow-2xl border border-sky-100 max-w-lg w-full overflow-hidden my-6">
        <div className="water-gradient-banner px-6 py-4 text-white flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <Droplets className="w-6 h-6" />
            <div>
              <h2 className="font-extrabold text-base">WATER ACTION 360</h2>
              <p className="text-xs text-sky-100">Hộ chiếu hành động xanh học sinh & Giáo viên STEM</p>
            </div>
          </div>
          <button onClick={closeAuthModal} className="p-1.5 rounded-xl bg-white/15 hover:bg-white/25">
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Tabs */}
        <div className="grid grid-cols-2 bg-sky-50/70 p-1.5 gap-1.5 border-b border-sky-100 text-xs font-bold">
          <button
            type="button"
            onClick={() => {
              setTab('login');
              setError('');
            }}
            className={`py-2.5 rounded-2xl flex items-center justify-center gap-1.5 transition ${
              tab === 'login' ? 'bg-white text-water-deep shadow-sm' : 'text-slate-600 hover:text-water-deep'
            }`}
          >
            <LogIn className="w-4 h-4" />
            <span>{t('auth.loginTab')}</span>
          </button>
          <button
            type="button"
            onClick={() => {
              setTab('register');
              setError('');
            }}
            className={`py-2.5 rounded-2xl flex items-center justify-center gap-1.5 transition ${
              tab === 'register' ? 'bg-white text-water-green shadow-sm' : 'text-slate-600 hover:text-water-green'
            }`}
          >
            <UserPlus className="w-4 h-4" />
            <span>{t('auth.registerTab')}</span>
          </button>
        </div>

        <div className="p-6">
          {error && (
            <div className="mb-4 p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs font-semibold">
              {error}
            </div>
          )}

          {tab === 'login' ? (
            <form onSubmit={handleLoginSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-bold text-water-ink mb-1">{t('auth.username')}</label>
                <input
                  type="text"
                  required
                  value={loginUsername}
                  onChange={(e) => setLoginUsername(e.target.value)}
                  placeholder="VD: minhkhoi_8a1 hoặc admin"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:border-water-bright"
                />
              </div>
              <div>
                <label className="block text-xs font-bold text-water-ink mb-1">{t('auth.password')}</label>
                <input
                  type="password"
                  required
                  value={loginPassword}
                  onChange={(e) => setLoginPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:border-water-bright"
                />
              </div>

              <div className="p-3 rounded-2xl bg-sky-50 border border-sky-100 flex items-center justify-between text-xs">
                <div className="flex items-center gap-2 text-water-deep font-medium">
                  <ShieldCheck className="w-4 h-4 text-water-green shrink-0" />
                  <span>{t('auth.demoTeacherHint')}</span>
                </div>
                <button
                  type="button"
                  onClick={() => {
                    setLoginUsername('admin');
                    setLoginPassword('123456');
                  }}
                  className="px-2.5 py-1 rounded-lg bg-white border border-sky-200 text-water-deep font-bold hover:bg-sky-100 shrink-0"
                >
                  Điền nhanh
                </button>
              </div>

              <button
                type="submit"
                disabled={busy}
                className="w-full py-3 rounded-2xl bg-gradient-to-r from-water-deep to-water-bright text-white font-bold text-sm shadow-md hover:opacity-95 disabled:opacity-50"
              >
                {busy ? 'Đang xử lý...' : t('auth.submitLogin')}
              </button>
            </form>
          ) : (
            <form onSubmit={handleRegisterSubmit} className="space-y-3 text-xs">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block font-bold text-water-ink mb-1">{t('auth.fullName')} *</label>
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Nguyễn Ngọc Lan"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                  />
                </div>
                <div>
                  <label className="block font-bold text-water-ink mb-1">{t('auth.username')} *</label>
                  <input
                    type="text"
                    required
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    placeholder="ngoclan_8a1"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block font-bold text-water-ink mb-1">{t('auth.password')} *</label>
                  <input
                    type="password"
                    required
                    minLength={6}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Tối thiểu 6 ký tự"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                  />
                </div>
                <div>
                  <label className="block font-bold text-water-ink mb-1">{t('auth.confirmPassword')} *</label>
                  <input
                    type="password"
                    required
                    minLength={6}
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    placeholder="Nhập lại mật khẩu"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-bold text-water-ink mb-1">{t('auth.className')} *</label>
                  <input
                    type="text"
                    required
                    value={className}
                    onChange={(e) => setClassName(e.target.value)}
                    placeholder="8A1"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                  />
                </div>
                <div>
                  <label className="block font-bold text-water-ink mb-1">{t('auth.gradeLevel')} *</label>
                  <select
                    value={gradeLevel}
                    onChange={(e) => setGradeLevel(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm bg-white"
                  >
                    {['Khối 6', 'Khối 7', 'Khối 8', 'Khối 9', 'Khối 10', 'Khối 11', 'Khối 12'].map((g) => (
                      <option key={g} value={g}>
                        {g}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block font-bold text-water-ink mb-1">{t('auth.schoolName')} *</label>
                  <input
                    type="text"
                    required
                    list="wa360-schools-list"
                    value={schoolName}
                    onChange={(e) => setSchoolName(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                  />
                  <datalist id="wa360-schools-list">
                    {schools.map((s) => (
                      <option key={s.id} value={s.name} />
                    ))}
                  </datalist>
                </div>
                <div>
                  <label className="block font-bold text-water-ink mb-1">{t('auth.province')} *</label>
                  <select
                    value={province}
                    onChange={(e) => setProvince(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm bg-white"
                  >
                    {VIETNAM_PROVINCES.map((p) => (
                      <option key={p} value={p}>
                        {p}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label className="block font-bold text-water-ink mb-1">{t('auth.schoolCode')}</label>
                <input
                  type="text"
                  value={schoolCode}
                  onChange={(e) => setSchoolCode(e.target.value)}
                  placeholder="Không bắt buộc (VD: THCS-PVT-HCM)"
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                />
              </div>

              <button
                type="submit"
                disabled={busy}
                className="w-full py-3 rounded-2xl bg-gradient-to-r from-water-green to-water-teal text-white font-bold text-sm shadow-md hover:opacity-95 disabled:opacity-50 mt-2"
              >
                {busy ? 'Đang khởi tạo hồ sơ...' : t('auth.submitRegister')}
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
};
