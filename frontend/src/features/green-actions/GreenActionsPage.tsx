import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { AlertTriangle, CheckCircle2, Clock, PlusCircle, Upload, WifiOff } from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';
import {
  apiFetch,
  getOfflineActivityDrafts,
  saveOfflineActivityDraft,
  uploadMediaFile,
} from '../../services/api';

export const GreenActionsPage: React.FC = () => {
  const { i18n } = useTranslation();
  const isVi = i18n.language !== 'en';
  const { user, openAuthModal, refreshUser } = useAuth();

  const [categories, setCategories] = useState<Record<string, any>>({});
  const [activities, setActivities] = useState<any[]>([]);
  const [offlineCount, setOfflineCount] = useState<number>(getOfflineActivityDrafts().length);
  const [msg, setMsg] = useState<string>('');

  // Form state
  const [category, setCategory] = useState('home_water_saving');
  const [title, setTitle] = useState('');
  const [objective, setObjective] = useState('');
  const [locationName, setLocationName] = useState('');
  const [teamName, setTeamName] = useState('');
  const [waterLiters, setWaterLiters] = useState<number>(25);
  const [waterType, setWaterType] = useState('measured');
  const [trashKg, setTrashKg] = useState<number>(0);
  const [method, setMethod] = useState('Đo thực tế bằng ca đong thể tích / Lưu lượng × Thời gian giảm');
  const [quantResult, setQuantResult] = useState('');
  const [selfEval, setSelfEval] = useState('');
  const [beforeUrl, setBeforeUrl] = useState('');
  const [afterUrl, setAfterUrl] = useState('');
  const [adultSupervised, setAdultSupervised] = useState(true);
  const [busy, setBusy] = useState(false);

  const loadData = () => {
    apiFetch('/api/activities')
      .then((res) => {
        setCategories(res.categories || {});
        setActivities(res.activities || []);
      })
      .catch(() => {});
  };

  useEffect(() => {
    loadData();
  }, [user]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) {
      openAuthModal('register');
      return;
    }
    setMsg('');
    const payload = {
      category,
      title,
      objective,
      location_name: locationName || user.school_name,
      team_name: teamName || user.full_name,
      water_saved_liters: Number(waterLiters),
      water_saving_type: waterType,
      trash_collected_kg: Number(trashKg),
      measurement_method: method,
      quantitative_result:
        quantResult || `Tiết kiệm ${waterLiters} Lít nước (${waterType}), thu gom ${trashKg} kg rác`,
      self_evaluation: selfEval,
      before_image_url: beforeUrl || '/images/hero_banner.jpg',
      after_image_url: afterUrl || undefined,
      adult_supervised: adultSupervised,
      latitude: 10.832,
      longitude: 106.678,
    };

    if (!navigator.onLine) {
      saveOfflineActivityDraft(payload);
      setOfflineCount(getOfflineActivityDrafts().length);
      setMsg('Đã lưu bản nháp ngoại tuyến! Hệ thống sẽ tự động đồng bộ lên máy chủ khi có mạng trở lại.');
      return;
    }

    setBusy(true);
    try {
      await apiFetch('/api/activities', { method: 'POST', body: JSON.stringify(payload) });
      setTitle('');
      setObjective('');
      setQuantResult('');
      setSelfEval('');
      setMsg(
        'Đã nộp minh chứng thành công! Điểm xanh và số lít nước sẽ tự động cộng vào thành tích ngay sau khi Giáo viên phê duyệt.'
      );
      loadData();
      refreshUser();
    } catch (err: any) {
      setMsg(err.message || 'Có lỗi khi gửi hoạt động.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="max-w-[1440px] mx-auto px-4 py-6 grid grid-cols-1 lg:grid-cols-12 gap-6">
      {/* Left: Submit Real Green Action Evidence */}
      <div className="lg:col-span-5 aqua-card p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h1 className="text-lg font-extrabold text-water-deep flex items-center gap-2">
            <PlusCircle className="w-5 h-5 text-water-green" />
            <span>{isVi ? 'Ghi nhận Hành động xanh thực tế' : 'Submit Real Green Water Action'}</span>
          </h1>
          {offlineCount > 0 && (
            <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-amber-100 text-amber-800 text-xs font-bold">
              <WifiOff className="w-3.5 h-3.5" /> {offlineCount} nháp chờ đồng bộ
            </span>
          )}
        </div>

        <div className="p-3 rounded-2xl bg-amber-50 border border-amber-200 text-xs text-amber-900 flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-amber-600" />
          <span>
            <strong>Nguyên tắc an toàn & trung thực khoa học:</strong> Các hoạt động gần sông, hồ phải có người lớn giám sát; tuyệt đối không xuống nước hoặc tiếp xúc chất thải nguy hiểm. Điểm và thể tích nước chỉ được cộng sau khi Giáo viên duyệt minh chứng.
          </span>
        </div>

        {msg && (
          <div className="p-3 rounded-2xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-bold">
            {msg}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-3 text-xs">
          <div>
            <label className="block font-bold mb-1">Nhóm hành động (10 nhóm chuẩn STEM)</label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 bg-white font-semibold"
            >
              {Object.entries(categories).map(([k, v]: any) => (
                <option key={k} value={k}>
                  {isVi ? v.vi : v.en}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block font-bold mb-1">Tên hoạt động thực hiện *</label>
            <input
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="VD: Thu nước vo gạo và nước mưa tưới 8 chậu cây ban công"
              className="w-full px-3 py-2 rounded-xl border border-slate-200"
            />
          </div>

          <div className="grid grid-cols-2 gap-2.5">
            <div>
              <label className="block font-bold mb-1">Địa điểm</label>
              <input
                type="text"
                value={locationName}
                onChange={(e) => setLocationName(e.target.value)}
                placeholder="Tại gia đình / Trường học"
                className="w-full px-3 py-2 rounded-xl border border-slate-200"
              />
            </div>
            <div>
              <label className="block font-bold mb-1">Người / Nhóm thực hiện</label>
              <input
                type="text"
                value={teamName}
                onChange={(e) => setTeamName(e.target.value)}
                placeholder={user?.full_name || 'Nhóm STEM'}
                className="w-full px-3 py-2 rounded-xl border border-slate-200"
              />
            </div>
          </div>

          <div className="grid grid-cols-3 gap-2">
            <div>
              <label className="block font-bold mb-1">Nước tiết kiệm (Lít)</label>
              <input
                type="number"
                min={0}
                step={0.5}
                value={waterLiters}
                onChange={(e) => setWaterLiters(Number(e.target.value))}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 font-bold text-water-deep"
              />
            </div>
            <div>
              <label className="block font-bold mb-1">Phân loại thể tích</label>
              <select
                value={waterType}
                onChange={(e) => setWaterType(e.target.value)}
                className="w-full px-2 py-2 rounded-xl border border-slate-200 bg-white"
              >
                <option value="measured">Đo thực tế</option>
                <option value="estimated">Ước tính công thức</option>
                <option value="rainwater">Thu nước mưa</option>
                <option value="reused">Nước tái sử dụng</option>
              </select>
            </div>
            <div>
              <label className="block font-bold mb-1">Rác thu gom (kg)</label>
              <input
                type="number"
                min={0}
                step={0.1}
                value={trashKg}
                onChange={(e) => setTrashKg(Number(e.target.value))}
                className="w-full px-3 py-2 rounded-xl border border-slate-200"
              />
            </div>
          </div>

          <div>
            <label className="block font-bold mb-1">Phương pháp đo hoặc công thức ước tính *</label>
            <input
              type="text"
              required
              value={method}
              onChange={(e) => setMethod(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-200"
            />
          </div>

          <div className="grid grid-cols-2 gap-2.5">
            <label className="p-2.5 rounded-xl border border-dashed border-sky-300 bg-sky-50/50 cursor-pointer flex items-center gap-2">
              <Upload className="w-4 h-4 text-water-bright shrink-0" />
              <span className="truncate">{beforeUrl ? '✓ Đã tải ảnh Trước' : 'Tải ảnh Trước khi làm'}</span>
              <input
                type="file"
                accept="image/*"
                className="hidden"
                onChange={async (e) => {
                  const f = e.target.files?.[0];
                  if (f) setBeforeUrl((await uploadMediaFile(f)).url);
                }}
              />
            </label>
            <label className="p-2.5 rounded-xl border border-dashed border-emerald-300 bg-emerald-50/50 cursor-pointer flex items-center gap-2">
              <Upload className="w-4 h-4 text-water-green shrink-0" />
              <span className="truncate">{afterUrl ? '✓ Đã tải ảnh Sau' : 'Tải ảnh Sau hoàn thành'}</span>
              <input
                type="file"
                accept="image/*"
                className="hidden"
                onChange={async (e) => {
                  const f = e.target.files?.[0];
                  if (f) setAfterUrl((await uploadMediaFile(f)).url);
                }}
              />
            </label>
          </div>

          <textarea
            rows={2}
            value={selfEval}
            onChange={(e) => setSelfEval(e.target.value)}
            placeholder="Tự đánh giá bài học rút ra từ hoạt động..."
            className="w-full px-3 py-2 rounded-xl border border-slate-200"
          />

          <label className="flex items-center gap-2 font-semibold text-slate-700">
            <input
              type="checkbox"
              checked={adultSupervised}
              onChange={(e) => setAdultSupervised(e.target.checked)}
              className="rounded text-water-green"
            />
            <span>Cam kết thực hiện tại vị trí an toàn và có người lớn/giáo viên hướng dẫn</span>
          </label>

          <button
            type="submit"
            disabled={busy}
            className="w-full py-3 rounded-2xl bg-gradient-to-r from-water-green to-water-teal text-white font-extrabold text-sm shadow-md hover:opacity-95"
          >
            {busy ? 'Đang gửi minh chứng...' : 'Nộp minh chứng Hành động xanh'}
          </button>
        </form>
      </div>

      {/* Right: Activity Feed & Verification Status */}
      <div className="lg:col-span-7 space-y-4">
        <div className="aqua-card p-5">
          <h2 className="text-base font-extrabold text-water-deep mb-3">
            📋 Nhật ký Hành động xanh & Trạng thái kiểm duyệt ({activities.length})
          </h2>
          <div className="space-y-3">
            {activities.map((a) => (
              <div
                key={a.id}
                className="p-4 rounded-2xl border border-sky-100 bg-white hover:shadow-sm transition flex flex-col sm:flex-row gap-4"
              >
                <img
                  src={a.after_image_url || a.before_image_url || '/images/hero_banner.jpg'}
                  alt={a.title}
                  className="w-full sm:w-36 h-28 object-cover rounded-xl shrink-0"
                />
                <div className="flex-1 text-xs space-y-1.5">
                  <div className="flex items-center justify-between gap-2 flex-wrap">
                    <span className="font-bold text-water-bright">
                      {isVi ? a.category_label_vi : a.category_label_en}
                    </span>
                    <span
                      className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full font-bold ${
                        a.status === 'approved'
                          ? 'bg-emerald-100 text-emerald-800'
                          : a.status === 'needs_revision'
                          ? 'bg-orange-100 text-orange-800'
                          : 'bg-amber-100 text-amber-800'
                      }`}
                    >
                      {a.status === 'approved' ? (
                        <>
                          <CheckCircle2 className="w-3.5 h-3.5" /> Đã xác minh (+{a.awarded_points} đ)
                        </>
                      ) : (
                        <>
                          <Clock className="w-3.5 h-3.5" /> Chờ Giáo viên kiểm duyệt
                        </>
                      )}
                    </span>
                  </div>
                  <h3 className="font-extrabold text-sm text-water-ink">{a.title}</h3>
                  <p className="text-slate-600">
                    <strong>Định lượng:</strong> {a.water_saved_liters} L ({a.water_saving_type}) · Rác:{' '}
                    {a.trash_collected_kg} kg
                  </p>
                  <p className="text-slate-500">
                    <strong>Phương pháp đo:</strong> {a.measurement_method}
                  </p>
                  <div className="text-[11px] text-slate-500">
                    👤 {a.team_name} · 📍 {a.location_name} · 📅 {a.performed_at}
                  </div>
                  {a.review_comment && (
                    <div className="p-2 rounded-xl bg-sky-50 text-water-deep font-medium">
                      💬 Nhận xét GV: {a.review_comment}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
