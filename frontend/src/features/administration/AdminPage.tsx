import React, { useEffect, useState } from 'react';
import {
  Award,
  CheckCircle2,
  Database,
  Download,
  FlaskConical,
  KeyRound,
  Lock,
  Search,
  ShieldCheck,
  Unlock,
  Users,
  XCircle,
} from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';
import { apiFetch } from '../../services/api';
import { EChartBox } from '../../components/EChartBox';

export const AdminPage: React.FC = () => {
  const { user, openAuthModal, refreshUser } = useAuth();
  const [tab, setTab] = useState<'approvals' | 'students' | 'ailab' | 'rewards' | 'reports'>('approvals');

  const [pendingActs, setPendingActs] = useState<any[]>([]);
  const [pendingMarkers, setPendingMarkers] = useState<any[]>([]);
  const [pendingCvaSubs, setPendingCvaSubs] = useState<any[]>([]);
  const [students, setStudents] = useState<any[]>([]);
  const [studentQuery, setStudentQuery] = useState('');
  const [scans, setScans] = useState<any[]>([]);
  const [badges, setBadges] = useState<any[]>([]);
  const [report, setReport] = useState<any>(null);
  const [toast, setToast] = useState('');

  // Teacher review adjustment inputs
  const [adjLiters, setAdjLiters] = useState<Record<number, string>>({});
  const [adjReason, setAdjReason] = useState<Record<number, string>>({});
  const [meterPh, setMeterPh] = useState<Record<number, string>>({});

  // Manual badge award
  const [awardUserId, setAwardUserId] = useState<number>(0);
  const [awardBadgeId, setAwardBadgeId] = useState<number>(0);

  const isTeacher = user && (user.role === 'teacher' || user.role === 'admin');

  const loadAllAdmin = () => {
    if (!isTeacher) return;
    apiFetch('/api/activities?status=pending').then((r) => setPendingActs(r.activities || [])).catch(() => {});
    apiFetch('/api/map/markers?review_status=pending').then((r) => setPendingMarkers(r.markers || [])).catch(() => {});
    apiFetch('/api/cva-bot/admin/submissions?status=pending').then((r) => setPendingCvaSubs(r.submissions || [])).catch(() => {});
    apiFetch(`/api/admin/students?q=${encodeURIComponent(studentQuery)}`)
      .then((r) => {
        const list = r.students || [];
        setStudents(list);
        if (list.length && !awardUserId) setAwardUserId(list[0].id);
      })
      .catch(() => {});
    apiFetch('/api/water-ai/history').then((r) => setScans(r.results || [])).catch(() => {});
    apiFetch('/api/badges')
      .then((r) => {
        const b = r.badges || [];
        setBadges(b);
        if (b.length && !awardBadgeId) setAwardBadgeId(b[b.length - 1].id);
      })
      .catch(() => {});
    apiFetch('/api/admin/reports/summary').then(setReport).catch(() => {});
  };

  useEffect(() => {
    refreshUser();
  }, []);

  useEffect(() => {
    loadAllAdmin();
  }, [user, studentQuery]);

  if (!isTeacher) {
    return (
      <div className="max-w-xl mx-auto px-4 py-16 text-center">
        <div className="aqua-card p-8 space-y-4">
          <ShieldCheck className="w-12 h-12 text-water-deep mx-auto" />
          <h1 className="text-xl font-extrabold text-water-deep">Khu vực Quản trị Giáo viên STEM</h1>
          <p className="text-xs text-slate-600">
            Vui lòng đăng nhập bằng tài khoản Giáo viên (bản trình diễn: <strong>admin / 123456</strong>) để truy cập kiểm duyệt minh chứng, quản lý học sinh và xuất báo cáo KHKT.
          </p>
          <button
            onClick={() => openAuthModal('login')}
            className="px-5 py-2.5 rounded-2xl bg-water-deep text-white font-bold text-xs"
          >
            Đăng nhập Giáo viên
          </button>
        </div>
      </div>
    );
  }

  const handleReviewActivity = async (actId: number, decision: string) => {
    try {
      const body: any = { decision, comment: decision === 'approved' ? 'Minh chứng đạt yêu cầu khoa học.' : 'Vui lòng bổ sung chi tiết cách đo.' };
      if (adjLiters[actId] !== undefined && adjLiters[actId] !== '') {
        body.adjusted_water_liters = Number(adjLiters[actId]);
        body.adjustment_reason = adjReason[actId] || 'Hiệu chỉnh theo định mức thực nghiệm lớp học';
      }
      await apiFetch(`/api/activities/${actId}/review`, {
        method: 'POST',
        body: JSON.stringify(body),
      });
      setToast(`✓ Đã xử lý hoạt động #${actId} (${decision}). Thành tích cộng đồng đã tự động cập nhật!`);
      loadAllAdmin();
    } catch (err: any) {
      setToast(err.message);
    }
  };

  const handleResetStudentPassword = async (studentId: number, uname: string) => {
    const newPwd = window.prompt(`Nhập mật khẩu mới cho học sinh @${uname} (tối thiểu 6 ký tự):`, 'stem2026');
    if (!newPwd || newPwd.length < 6) return;
    const res = await apiFetch(`/api/admin/students/${studentId}/reset-password`, {
      method: 'POST',
      body: JSON.stringify({ new_password: newPwd }),
    });
    setToast(res.message);
  };

  const handleToggleStudentActive = async (studentId: number) => {
    await apiFetch(`/api/admin/students/${studentId}/toggle-active`, { method: 'POST' });
    loadAllAdmin();
  };

  const handleVerifyScan = async (scanId: number) => {
    const refVal = meterPh[scanId] ? Number(meterPh[scanId]) : undefined;
    await apiFetch(`/api/water-ai/results/${scanId}/verify`, {
      method: 'POST',
      body: JSON.stringify({
        review_status: 'approved',
        reference_meter_ph: refVal,
        teacher_comment: 'Đã đối chiếu tại phòng STEM',
      }),
    });
    setToast(`✓ Đã lưu kết quả đối chứng mẫu nước #${scanId}`);
    loadAllAdmin();
  };

  const downloadAuthedBlob = async (url: string, filename: string) => {
    const resp: any = await apiFetch(url);
    const blob = await resp.blob();
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    a.click();
  };

  const classChartOpt: any = {
    tooltip: { trigger: 'axis' },
    grid: { left: 40, right: 16, top: 24, bottom: 28 },
    xAxis: {
      type: 'category',
      data: (report?.class_stats || []).map((c: any) => c.class_name),
    },
    yAxis: { type: 'value', name: 'Điểm TB' },
    series: [
      {
        name: 'Điểm xanh trung bình',
        type: 'bar',
        data: (report?.class_stats || []).map((c: any) => c.avg_green_points),
        itemStyle: { color: '#22A447', borderRadius: [6, 6, 0, 0] },
      },
    ],
  };

  return (
    <div className="max-w-[1440px] mx-auto px-4 py-6 space-y-5">
      {/* Admin Header */}
      <div className="aqua-card p-5 flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-lg sm:text-xl font-extrabold text-water-deep flex items-center gap-2">
              <ShieldCheck className="w-6 h-6 text-water-green" />
              <span>BẢNG ĐIỀU KHIỂN GIÁO VIÊN QUẢN TRỊ – WATER ACTION 360</span>
            </h1>
            <span className="px-3 py-0.5 rounded-full bg-emerald-100 border border-emerald-300 text-emerald-900 text-xs font-extrabold">
              👩‍🏫 Quản trị viên: {user.full_name}
            </span>
          </div>
          <p className="text-xs text-slate-500">
            Đồng bộ thời gian thực toàn bộ học sinh tự đăng ký, kiểm duyệt minh chứng, hiệu chuẩn AI mẫu nước và xuất báo cáo KHKT.
          </p>
        </div>

        <div className="flex flex-wrap gap-1.5 text-xs font-bold">
          {[
            { id: 'approvals', label: `⏳ Kiểm duyệt (${pendingActs.length + pendingMarkers.length + pendingCvaSubs.length})` },
            { id: 'students', label: `👩‍🎓 Học sinh (${students.length})` },
            { id: 'ailab', label: `🧪 Phòng Lab AI (${scans.length})` },
            { id: 'rewards', label: '🏅 Khen thưởng & Huy hiệu' },
            { id: 'reports', label: '📊 Báo cáo KHKT & Sao lưu' },
          ].map((tItem) => (
            <button
              key={tItem.id}
              onClick={() => setTab(tItem.id as any)}
              className={`px-3.5 py-2 rounded-xl transition ${
                tab === tItem.id ? 'bg-water-deep text-white shadow-sm' : 'bg-sky-50 text-water-ink hover:bg-sky-100'
              }`}
            >
              {tItem.label}
            </button>
          ))}
        </div>
      </div>

      {toast && (
        <div className="p-3.5 rounded-2xl bg-emerald-50 border border-emerald-200 text-emerald-900 text-xs font-bold">
          {toast}
        </div>
      )}

      {/* TAB 1: APPROVALS */}
      {tab === 'approvals' && (
        <div className="space-y-4">
          <div className="aqua-card p-5 space-y-3">
            <h2 className="font-extrabold text-base text-water-deep">
              1. Hoạt động xanh chờ Giáo viên phê duyệt ({pendingActs.length})
            </h2>
            {pendingActs.length === 0 ? (
              <p className="text-xs text-slate-500">Không còn hoạt động nào tồn đọng chờ duyệt.</p>
            ) : (
              pendingActs.map((a) => (
                <div
                  key={a.id}
                  className="p-4 rounded-2xl border border-sky-100 bg-sky-50/40 flex flex-col lg:flex-row justify-between gap-4 text-xs"
                >
                  <div className="flex gap-3">
                    <img
                      src={a.before_image_url || '/images/hero_banner.jpg'}
                      alt={a.title}
                      className="w-28 h-24 object-cover rounded-xl shrink-0"
                    />
                    <div className="space-y-1">
                      <div className="font-bold text-water-bright">{a.category_label_vi}</div>
                      <h3 className="font-extrabold text-sm text-water-ink">{a.title}</h3>
                      <div>
                        Học sinh: <strong>{a.author_name}</strong> ({a.class_name} · {a.school_name})
                      </div>
                      <div>
                        Khai báo: <strong>{a.water_saved_liters} L</strong> ({a.water_saving_type}) · Rác:{' '}
                        <strong>{a.trash_collected_kg} kg</strong>
                      </div>
                      <div className="text-slate-500">Cách đo: {a.measurement_method}</div>
                    </div>
                  </div>

                  <div className="flex flex-col justify-between gap-2 min-w-[270px]">
                    <div className="grid grid-cols-2 gap-1.5">
                      <input
                        type="number"
                        placeholder={`Điều chỉnh L (${a.water_saved_liters})`}
                        value={adjLiters[a.id] ?? ''}
                        onChange={(e) => setAdjLiters((p) => ({ ...p, [a.id]: e.target.value }))}
                        className="px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white"
                      />
                      <input
                        type="text"
                        placeholder="Lý do điều chỉnh"
                        value={adjReason[a.id] ?? ''}
                        onChange={(e) => setAdjReason((p) => ({ ...p, [a.id]: e.target.value }))}
                        className="px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white"
                      />
                    </div>
                    <div className="flex gap-2">
                      <button
                        onClick={() => handleReviewActivity(a.id, 'approved')}
                        className="flex-1 py-2 rounded-xl bg-water-green text-white font-bold inline-flex items-center justify-center gap-1"
                      >
                        <CheckCircle2 className="w-3.5 h-3.5" /> Phê duyệt
                      </button>
                      <button
                        onClick={() => handleReviewActivity(a.id, 'needs_revision')}
                        className="px-3 py-2 rounded-xl bg-amber-500 text-white font-bold"
                      >
                        Yêu cầu bổ sung
                      </button>
                      <button
                        onClick={() => handleReviewActivity(a.id, 'rejected')}
                        className="px-2.5 py-2 rounded-xl bg-rose-100 text-rose-700 font-bold"
                      >
                        <XCircle className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>

          {/* Pending Map Markers */}
          <div className="aqua-card p-5 space-y-3">
            <h2 className="font-extrabold text-base text-water-deep">
              2. Điểm khảo sát Bản đồ xanh chờ xác nhận ({pendingMarkers.length})
            </h2>
            {pendingMarkers.map((m) => (
              <div key={m.id} className="p-3 rounded-xl border border-sky-100 flex items-center justify-between text-xs">
                <div>
                  <strong>{m.title}</strong> ({m.province} · Nguồn: {m.water_source_type} · pH: {m.measured_ph ?? 'N/A'})
                </div>
                <button
                  onClick={async () => {
                    await apiFetch(`/api/map/markers/${m.id}/approve?decision=approved`, { method: 'POST' });
                    loadAllAdmin();
                  }}
                  className="px-3 py-1.5 rounded-xl bg-water-green text-white font-bold"
                >
                  Duyệt lên bản đồ
                </button>
              </div>
            ))}
          </div>

          {/* Pending CVA Bot 24-Mission Submissions */}
          <div className="aqua-card p-5 space-y-3 border-2 border-indigo-200/70">
            <h2 className="font-extrabold text-base text-water-deep">
              3. Minh chứng Nhiệm vụ Hành trình CVA Bot chờ xác nhận ({pendingCvaSubs.length})
            </h2>
            {pendingCvaSubs.length === 0 ? (
              <p className="text-xs text-slate-500">Chưa có bài nộp nhiệm vụ CVA Bot nào đang chờ duyệt.</p>
            ) : (
              pendingCvaSubs.map((sub) => (
                <div
                  key={sub.id}
                  className="p-3.5 rounded-2xl bg-indigo-50/40 border border-indigo-100 flex flex-wrap items-center justify-between gap-3 text-xs"
                >
                  <div className="space-y-1 max-w-2xl">
                    <div className="font-extrabold text-indigo-800">
                      🤖 Tập {sub.episode_number} · Nhiệm vụ #{sub.mission_order}: {sub.mission_title_vi}
                    </div>
                    <div>
                      Học sinh: <strong>{sub.student_name}</strong> ({sub.class_name} · {sub.school_name}) · Khai báo:{' '}
                      <strong className="text-water-bright">{sub.water_saved_liters} L nước</strong> (+{sub.reward_points} đ)
                    </div>
                    <p className="text-slate-700 bg-white p-2 rounded-xl border border-slate-100">{sub.report_text}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={async () => {
                        await apiFetch(`/api/cva-bot/admin/submissions/${sub.id}/review`, {
                          method: 'POST',
                          body: JSON.stringify({
                            decision: 'approved',
                            teacher_feedback: 'Hoàn thành xuất sắc nhiệm vụ CVA Bot!',
                          }),
                        });
                        setToast(
                          `✓ Đã xác nhận Nhiệm vụ CVA Bot #${sub.mission_order}! Đã cộng +${sub.reward_points} điểm và +${sub.water_saved_liters} L vào Ngân hàng giọt nước.`
                        );
                        loadAllAdmin();
                      }}
                      className="px-3.5 py-2 rounded-xl bg-water-green text-white font-extrabold"
                    >
                      ✓ Duyệt & Cộng Lít nước
                    </button>
                    <button
                      onClick={async () => {
                        await apiFetch(`/api/cva-bot/admin/submissions/${sub.id}/review`, {
                          method: 'POST',
                          body: JSON.stringify({
                            decision: 'needs_revision',
                            teacher_feedback: 'Em bổ sung thêm ảnh chụp thực tế nhé.',
                          }),
                        });
                        loadAllAdmin();
                      }}
                      className="px-3 py-2 rounded-xl bg-amber-500 text-white font-bold"
                    >
                      Yêu cầu bổ sung
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* TAB 2: STUDENT MANAGEMENT */}
      {tab === 'students' && (
        <div className="aqua-card p-5 space-y-4 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <Users className="w-5 h-5 text-water-bright" />
              <h2 className="font-extrabold text-base text-water-deep">
                Danh sách Học sinh tự động đồng bộ ({students.length})
              </h2>
            </div>
            <div className="flex items-center gap-2">
              <div className="relative">
                <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-400" />
                <input
                  type="text"
                  value={studentQuery}
                  onChange={(e) => setStudentQuery(e.target.value)}
                  placeholder="Tìm tên hoặc tài khoản..."
                  className="pl-8 pr-3 py-2 rounded-xl border border-slate-200"
                />
              </div>
              <button
                onClick={() => downloadAuthedBlob('/api/admin/export/students.xlsx', 'water_action_360_hoc_sinh.xlsx')}
                className="px-3.5 py-2 rounded-xl bg-water-green text-white font-bold inline-flex items-center gap-1.5"
              >
                <Download className="w-3.5 h-3.5" /> Xuất Excel (.xlsx)
              </button>
            </div>
          </div>

          <p className="text-[11px] text-slate-500">
            Bảo mật: Mật khẩu học sinh được băm một chiều bằng Argon2id. Giáo viên không xem được mật khẩu gốc, chỉ có quyền đặt lại mật khẩu khi học sinh quên.
          </p>

          <div className="overflow-x-auto">
            <table className="w-full text-left">
              <thead>
                <tr className="border-b border-sky-100 text-slate-500">
                  <th className="py-2.5">Họ và tên</th>
                  <th className="py-2.5">Tài khoản</th>
                  <th className="py-2.5">Lớp / Trường</th>
                  <th className="py-2.5">Điểm xanh / Cấp độ</th>
                  <th className="py-2.5">Nước xác minh</th>
                  <th className="py-2.5">Mẫu AI / 21 Ngày</th>
                  <th className="py-2.5">Thao tác bảo mật</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {students.map((s) => (
                  <tr key={s.id}>
                    <td className="py-2.5 font-extrabold text-water-ink">{s.full_name}</td>
                    <td className="py-2.5 text-slate-600">@{s.username}</td>
                    <td className="py-2.5">
                      {s.class_name} · {s.school_name}
                    </td>
                    <td className="py-2.5 font-bold text-water-green">
                      {s.total_green_points} đ ({s.current_level})
                    </td>
                    <td className="py-2.5 font-bold text-water-bright">{s.verified_water_liters} L</td>
                    <td className="py-2.5">
                      {s.water_scans_count} mẫu · {s.challenge_days_completed}/21 ngày
                    </td>
                    <td className="py-2.5 flex items-center gap-1.5">
                      <button
                        onClick={() => handleResetStudentPassword(s.id, s.username)}
                        className="px-2.5 py-1 rounded-lg bg-sky-50 text-water-deep font-bold inline-flex items-center gap-1"
                      >
                        <KeyRound className="w-3 h-3" /> Đặt lại MK
                      </button>
                      <button
                        onClick={() => handleToggleStudentActive(s.id)}
                        className={`px-2.5 py-1 rounded-lg font-bold inline-flex items-center gap-1 ${
                          s.is_active ? 'bg-amber-50 text-amber-800' : 'bg-emerald-50 text-emerald-800'
                        }`}
                      >
                        {s.is_active ? <Lock className="w-3 h-3" /> : <Unlock className="w-3 h-3" />}
                        {s.is_active ? 'Khóa' : 'Mở'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 3: AI WATER LAB VERIFICATION */}
      {tab === 'ailab' && (
        <div className="aqua-card p-5 space-y-4 text-xs">
          <h2 className="font-extrabold text-base text-water-deep flex items-center gap-2">
            <FlaskConical className="w-5 h-5 text-water-bright" />
            <span>Lịch sử phân tích mẫu nước & Nhập số đo bút pH đối chứng</span>
          </h2>
          <div className="space-y-2.5">
            {scans.map((sc) => (
              <div
                key={sc.id}
                className="p-3.5 rounded-2xl border border-sky-100 flex flex-wrap items-center justify-between gap-3"
              >
                <div className="flex items-center gap-3">
                  <div
                    className="w-9 h-9 rounded-xl border border-black/10 shrink-0"
                    style={{ backgroundColor: sc.hex_color }}
                  />
                  <div>
                    <div className="font-extrabold text-water-ink">
                      {sc.sample_code} · {sc.indicator_name_vi} ({sc.calibration_version})
                    </div>
                    <div className="text-slate-600">
                      Trạng thái ảnh: <strong>{sc.quality_status}</strong> · AI ước lượng:{' '}
                      <strong className="text-water-deep">pH ≈ {sc.estimated_ph ?? 'Từ chối'}</strong> · ΔE00 ={' '}
                      {sc.delta_e_2000} · Đối chứng: <strong>{sc.reference_meter_ph ?? 'Chưa nhập'}</strong>
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <input
                    type="number"
                    step="0.05"
                    placeholder="pH máy đo đối chứng"
                    value={meterPh[sc.id] ?? ''}
                    onChange={(e) => setMeterPh((p) => ({ ...p, [sc.id]: e.target.value }))}
                    className="px-2.5 py-1.5 rounded-lg border border-slate-200 w-36"
                  />
                  <button
                    onClick={() => handleVerifyScan(sc.id)}
                    className="px-3 py-1.5 rounded-xl bg-water-green text-white font-bold"
                  >
                    Lưu đối chứng
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 4: REWARDS & BADGES */}
      {tab === 'rewards' && (
        <div className="aqua-card p-5 space-y-4 text-xs">
          <h2 className="font-extrabold text-base text-water-deep flex items-center gap-2">
            <Award className="w-5 h-5 text-amber-500" />
            <span>Trao tặng Huy hiệu khen thưởng cho Học sinh ({badges.length} huy hiệu 3D)</span>
          </h2>
          <div className="flex flex-wrap items-center gap-3 p-4 rounded-2xl bg-sky-50/70 border border-sky-100">
            <select
              value={awardUserId}
              onChange={(e) => setAwardUserId(Number(e.target.value))}
              className="px-3 py-2 rounded-xl border border-slate-200 bg-white font-bold"
            >
              {students.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.full_name} ({s.class_name})
                </option>
              ))}
            </select>
            <select
              value={awardBadgeId}
              onChange={(e) => setAwardBadgeId(Number(e.target.value))}
              className="px-3 py-2 rounded-xl border border-slate-200 bg-white font-bold"
            >
              {badges.map((b) => (
                <option key={b.id} value={b.id}>
                  🏅 {b.name_vi} ({b.criteria_type})
                </option>
              ))}
            </select>
            <button
              onClick={async () => {
                await apiFetch('/api/admin/badges/award', {
                  method: 'POST',
                  body: JSON.stringify({ user_id: awardUserId, badge_id: awardBadgeId }),
                });
                setToast('✓ Đã trao tặng huy hiệu thành công!');
              }}
              className="px-4 py-2 rounded-xl bg-water-green text-white font-extrabold"
            >
              Trao huy hiệu ngay
            </button>
          </div>
        </div>
      )}

      {/* TAB 5: STEM RESEARCH REPORTS & BACKUP */}
      {tab === 'reports' && report && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 text-xs">
          <div className="lg:col-span-7 aqua-card p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-extrabold text-base text-water-deep">
                📊 Thống kê & Xuất báo cáo Nghiên cứu Khoa học Kỹ thuật
              </h2>
              <div className="flex gap-1.5">
                <button
                  onClick={() => downloadAuthedBlob('/api/admin/export/report.pdf', 'water_action_360_khkt.pdf')}
                  className="px-3 py-1.5 rounded-xl bg-water-deep text-white font-bold inline-flex items-center gap-1"
                >
                  <Download className="w-3.5 h-3.5" /> PDF
                </button>
                <button
                  onClick={() => downloadAuthedBlob('/api/admin/export/report.csv', 'water_action_360_khkt.csv')}
                  className="px-3 py-1.5 rounded-xl bg-water-bright text-white font-bold inline-flex items-center gap-1"
                >
                  <Download className="w-3.5 h-3.5" /> CSV
                </button>
                <button
                  onClick={async () => {
                    const r = await apiFetch('/api/admin/database/backup', { method: 'POST' });
                    setToast(`✓ Đã tạo bản sao lưu cơ sở dữ liệu: ${r.backup_file || r.note}`);
                  }}
                  className="px-3 py-1.5 rounded-xl bg-emerald-600 text-white font-bold inline-flex items-center gap-1"
                >
                  <Database className="w-3.5 h-3.5" /> Sao lưu CSDL
                </button>
              </div>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
              <div className="p-3 rounded-xl bg-sky-50">
                <div className="text-slate-500">Học sinh tham gia</div>
                <div className="text-lg font-extrabold text-water-deep">{report.kpis.total_students}</div>
              </div>
              <div className="p-3 rounded-xl bg-emerald-50">
                <div className="text-slate-500">Nước tiết kiệm xác minh</div>
                <div className="text-lg font-extrabold text-water-green">{report.kpis.total_water_saved_liters} L</div>
              </div>
              <div className="p-3 rounded-xl bg-teal-50">
                <div className="text-slate-500">Mẫu nước Đạt / Từ chối</div>
                <div className="text-lg font-extrabold text-water-ink">
                  {report.kpis.accepted_water_scans} / {report.kpis.rejected_low_quality_scans}
                </div>
              </div>
              <div className="p-3 rounded-xl bg-indigo-50">
                <div className="text-slate-500">ΔE00 trung bình</div>
                <div className="text-lg font-extrabold text-indigo-800">
                  {report.kpis.colorimetry_avg_delta_e00 ?? 'Chưa có'}
                </div>
              </div>
              <div className="p-3 rounded-xl bg-amber-50">
                <div className="text-slate-500">MAE pH đối chứng thực tế</div>
                <div className="text-lg font-extrabold text-amber-800">
                  {report.kpis.colorimetry_mae_vs_meter ?? 'Chưa nhập mẫu đối chứng'}
                </div>
              </div>
              <div className="p-3 rounded-xl bg-sky-50">
                <div className="text-slate-500">Tỉ lệ đúng bài STEM 3D</div>
                <div className="text-lg font-extrabold text-water-bright">{report.kpis.stem_quiz_accuracy_pct}%</div>
              </div>
            </div>

            <EChartBox option={classChartOpt} height="210px" />
          </div>

          <div className="lg:col-span-5 aqua-card p-5 space-y-3">
            <h3 className="font-extrabold text-sm text-water-deep">🛡️ Nhật ký thao tác quản trị (Audit Logs)</h3>
            <div className="max-h-80 overflow-y-auto divide-y divide-slate-100">
              {(report.audit_logs || []).map((log: any) => (
                <div key={log.id} className="py-2 flex items-center justify-between">
                  <span className="font-semibold text-water-ink">
                    {log.action} → {log.target_entity}#{log.target_id}
                  </span>
                  <span className="text-[10px] text-slate-400">{log.created_at.slice(0, 19)}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
