import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import QRCode from 'qrcode';
import { Award, CheckCircle2, Flame, Lock, Upload } from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';
import { SpeakButton } from '../../hooks/useVoiceReader';
import { apiFetch, uploadMediaFile } from '../../services/api';

export const ChallengesPage: React.FC = () => {
  const { i18n } = useTranslation();
  const isVi = i18n.language !== 'en';
  const { user, openAuthModal, refreshUser } = useAuth();

  const [data, setData] = useState<any>(null);
  const [selectedDayNum, setSelectedDayNum] = useState<number>(1);
  const [reflection, setReflection] = useState('');
  const [evidenceNote, setEvidenceNote] = useState('');
  const [waterSaved, setWaterSaved] = useState<number>(12);
  const [imgUrl, setImgUrl] = useState('');
  const [msg, setMsg] = useState('');
  const [qrDataUrl, setQrDataUrl] = useState<string>('');

  const loadChallenge = () => {
    apiFetch('/api/challenges/21-days')
      .then((res) => {
        setData(res);
        if (res.certificate?.verify_code) {
          QRCode.toDataURL(
            `${window.location.origin}/api/certificates/verify/${res.certificate.verify_code}`,
            { width: 140 }
          ).then(setQrDataUrl);
        }
      })
      .catch(() => {});
  };

  useEffect(() => {
    loadChallenge();
  }, [user]);

  const days = data?.days || [];
  const activeDay = days.find((d: any) => d.day_number === selectedDayNum) || days[0];

  useEffect(() => {
    if (activeDay?.submission) {
      setReflection(activeDay.submission.reflection_answer || '');
      setEvidenceNote(activeDay.submission.evidence_note || '');
      setWaterSaved(activeDay.submission.water_saved_liters || 0);
    } else {
      setReflection('');
      setEvidenceNote('');
      setWaterSaved(12);
      setImgUrl('');
    }
    setMsg('');
  }, [selectedDayNum, data]);

  const handleSubmitDay = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) return openAuthModal('register');
    try {
      const res = await apiFetch(`/api/challenges/days/${selectedDayNum}/submit`, {
        method: 'POST',
        body: JSON.stringify({
          reflection_answer: reflection,
          evidence_note: evidenceNote,
          water_saved_liters: Number(waterSaved),
          evidence_image_url: imgUrl || undefined,
        }),
      });
      setMsg(
        `Chúc mừng hoàn thành Ngày ${selectedDayNum}! Em nhận được +${res.points_awarded} điểm Hộ chiếu xanh.`
      );
      loadChallenge();
      refreshUser();
    } catch (err: any) {
      setMsg(err.message || 'Không thể lưu tiến độ.');
    }
  };

  return (
    <div className="max-w-[1440px] mx-auto px-4 py-6 space-y-6">
      {/* Banner */}
      <div className="aqua-card p-6 bg-gradient-to-r from-[#0756A5] via-[#0DA6A6] to-[#22A447] text-white flex flex-wrap items-center justify-between gap-4">
        <div>
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/20 text-xs font-bold mb-2">
            <Flame className="w-4 h-4 text-amber-300" />
            21 DAYS OF WATER HABITS
          </span>
          <h1 className="text-xl sm:text-2xl font-extrabold">
            {isVi ? data?.challenge?.title_vi : data?.challenge?.title_en}
          </h1>
          <p className="text-xs sm:text-sm text-sky-100 mt-1">
            {isVi ? data?.challenge?.description_vi : data?.challenge?.description_en}
          </p>
        </div>
        <div className="bg-white/15 backdrop-blur-md rounded-2xl px-5 py-3 text-center border border-white/30">
          <div className="text-3xl font-extrabold">{data?.completed_count || 0} / 21</div>
          <div className="text-xs text-sky-100 font-semibold">
            {isVi ? 'Ngày đã hoàn thành' : 'Days Completed'}
          </div>
        </div>
      </div>

      {/* Electronic QR Certificate (Shown once 21 days completed) */}
      {data?.certificate && (
        <div className="aqua-card p-6 border-2 border-amber-400 bg-gradient-to-br from-amber-50/70 via-white to-sky-50 flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="inline-flex items-center gap-1.5 text-amber-700 font-extrabold text-xs">
              <Award className="w-5 h-5" /> GIẤY CHỨNG NHẬN ĐIỆN TỬ XÁC THỰC QR
            </div>
            <h2 className="text-lg font-extrabold text-water-deep">
              {isVi ? data.certificate.title_vi : data.certificate.title_en}
            </h2>
            <p className="text-sm text-water-ink">
              Trao cho học sinh: <strong>{data.certificate.recipient_display_name}</strong> ·{' '}
              {data.certificate.school_display_name}
            </p>
            <p className="text-xs text-slate-500">
              Mã xác thực công khai (không chứa thông tin nhạy cảm):{' '}
              <code className="font-bold text-water-deep">{data.certificate.verify_code}</code>
            </p>
          </div>
          {qrDataUrl && (
            <img src={qrDataUrl} alt="QR Verify Certificate" className="w-28 h-28 rounded-xl border border-amber-200" />
          )}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: 21-Day Grid */}
        <div className="lg:col-span-5 aqua-card p-5">
          <h2 className="font-extrabold text-sm text-water-deep mb-3">
            📅 Lộ trình 21 Ngày Hành Động Xanh
          </h2>
          <div className="grid grid-cols-3 sm:grid-cols-3 gap-2.5">
            {days.map((d: any) => {
              const active = d.day_number === selectedDayNum;
              return (
                <button
                  key={d.day_number}
                  onClick={() => setSelectedDayNum(d.day_number)}
                  className={`p-3 rounded-2xl border text-left transition ${
                    active
                      ? 'bg-water-deep text-white border-water-deep shadow-md'
                      : d.completed
                      ? 'bg-emerald-50 border-emerald-300 text-emerald-900'
                      : 'bg-white border-sky-100 hover:bg-sky-50'
                  }`}
                >
                  <div className="flex items-center justify-between text-xs font-extrabold">
                    <span>Ngày {String(d.day_number).padStart(2, '0')}</span>
                    {d.completed && <CheckCircle2 className="w-4 h-4 text-emerald-500" />}
                  </div>
                  <div className="text-[11px] font-medium mt-1 line-clamp-2 opacity-90">
                    {isVi ? d.title_vi : d.title_en}
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        {/* Right: Active Day Detail & Evidence Submission */}
        {activeDay && (
          <div className="lg:col-span-7 aqua-card p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <span className="text-xs font-extrabold text-water-green uppercase">
                  NGÀY {String(activeDay.day_number).padStart(2, '0')} · +{activeDay.reward_points} ĐIỂM XANH
                </span>
                <h2 className="text-xl font-extrabold text-water-deep mt-0.5">
                  {isVi ? activeDay.title_vi : activeDay.title_en}
                </h2>
              </div>
              <SpeakButton
                text={
                  isVi
                    ? `Ngày ${activeDay.day_number}: ${activeDay.title_vi}. Hướng dẫn: ${activeDay.guide_vi}. Nhiệm vụ hôm nay: ${activeDay.task_vi}`
                    : `Day ${activeDay.day_number}: ${activeDay.title_en}. Guide: ${activeDay.guide_en}. Mission: ${activeDay.task_en}`
                }
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-12 gap-4 items-center bg-sky-50/70 p-4 rounded-2xl border border-sky-100">
              <img
                src={activeDay.illustration_url || '/images/hero_banner.jpg'}
                alt={activeDay.title_vi}
                className="sm:col-span-4 w-full h-28 object-cover rounded-xl"
              />
              <div className="sm:col-span-8 text-xs space-y-2">
                <div>
                  <strong className="text-water-deep">📖 Kiến thức & Hướng dẫn:</strong>
                  <p className="text-slate-700 mt-0.5">{isVi ? activeDay.guide_vi : activeDay.guide_en}</p>
                </div>
                <div>
                  <strong className="text-water-green">🎯 Nhiệm vụ thực tế:</strong>
                  <p className="text-slate-700 mt-0.5">{isVi ? activeDay.task_vi : activeDay.task_en}</p>
                </div>
              </div>
            </div>

            {msg && (
              <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-bold">
                {msg}
              </div>
            )}

            <form onSubmit={handleSubmitDay} className="space-y-3 text-xs">
              <div>
                <label className="block font-bold text-water-ink mb-1">
                  💬 Câu hỏi phản hồi: {isVi ? activeDay.reflection_question_vi : activeDay.reflection_question_en} *
                </label>
                <textarea
                  rows={3}
                  required
                  value={reflection}
                  onChange={(e) => setReflection(e.target.value)}
                  placeholder="Nhập câu trả lời và quan sát thực tế của em..."
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block font-bold mb-1">Lượng nước tự ghi nhận trong ngày (Lít)</label>
                  <input
                    type="number"
                    min={0}
                    step={0.5}
                    value={waterSaved}
                    onChange={(e) => setWaterSaved(Number(e.target.value))}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200"
                  />
                </div>
                <label className="p-2.5 rounded-xl border border-dashed border-sky-300 bg-sky-50/40 cursor-pointer flex items-center gap-2 mt-5">
                  <Upload className="w-4 h-4 text-water-bright" />
                  <span>{imgUrl ? '✓ Đã tải ảnh minh chứng' : 'Tải ảnh minh chứng ngày (tùy chọn)'}</span>
                  <input
                    type="file"
                    accept="image/*"
                    className="hidden"
                    onChange={async (e) => {
                      const f = e.target.files?.[0];
                      if (f) setImgUrl((await uploadMediaFile(f)).url);
                    }}
                  />
                </label>
              </div>

              <button
                type="submit"
                className="w-full py-3 rounded-2xl bg-gradient-to-r from-water-green to-water-teal text-white font-extrabold text-sm shadow-md hover:opacity-95"
              >
                {activeDay.completed
                  ? '✓ Đã hoàn thành – Cập nhật câu trả lời'
                  : `Nộp minh chứng hoàn thành Ngày ${String(activeDay.day_number).padStart(2, '0')}`}
              </button>
            </form>
          </div>
        )}
      </div>
    </div>
  );
};
