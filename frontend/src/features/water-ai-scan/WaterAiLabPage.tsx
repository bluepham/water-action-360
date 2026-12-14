import React, { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import QRCode from 'qrcode';
import {
  AlertTriangle,
  Camera,
  CheckCircle2,
  Crosshair,
  Download,
  FlaskConical,
  Palette,
  RefreshCw,
  Timer,
  Upload,
  XCircle,
} from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';
import { SpeakButton } from '../../hooks/useVoiceReader';
import { apiFetch } from '../../services/api';
import { EChartBox } from '../../components/EChartBox';

const WATER_SOURCES = [
  { id: 'tap', vi: 'Nước máy sinh hoạt', en: 'Municipal Tap Water' },
  { id: 'well', vi: 'Nước giếng', en: 'Well Water' },
  { id: 'rain', vi: 'Nước mưa', en: 'Rainwater' },
  { id: 'pond', vi: 'Nước ao', en: 'Pond Water' },
  { id: 'lake', vi: 'Nước hồ', en: 'Lake Water' },
  { id: 'river', vi: 'Nước sông / kênh', en: 'River / Canal Water' },
  { id: 'pre_treat', vi: 'Nước trước khi xử lý lọc', en: 'Pre-Treatment Water' },
  { id: 'post_treat', vi: 'Nước sau khi qua mô hình lọc', en: 'Post-Filtration Water' },
  { id: 'lab_solution', vi: 'Dung dịch thí nghiệm STEM khác', en: 'STEM Lab Test Solution' },
];

export const WaterAiLabPage: React.FC = () => {
  const { i18n } = useTranslation();
  const isVi = i18n.language !== 'en';
  const { user } = useAuth();

  const [indicators, setIndicators] = useState<any[]>([]);
  const [selectedIndCode, setSelectedIndCode] = useState('universal_ph_0_14');
  const [waterSource, setWaterSource] = useState('tap');
  const [locationName, setLocationName] = useState('Phòng thực hành KHTN – Trường THCS Phan Văn Trị');
  const [tempC, setTempC] = useState<string>('27.5');
  const [pairedBeforeId, setPairedBeforeId] = useState<string>('');

  // Image / Camera / Manual ROI state
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string>('');
  const [cameraActive, setCameraActive] = useState(false);
  const [liveWarning, setLiveWarning] = useState<string>('');
  const [countdown, setCountdown] = useState<number>(0);

  // Manual ROI drawing mode: 'none' | 'strip' | 'white'
  const [roiMode, setRoiMode] = useState<'none' | 'strip' | 'white'>('none');
  const [stripRoi, setStripRoi] = useState<{ x: number; y: number; w: number; h: number } | null>(null);
  const [whiteRoi, setWhiteRoi] = useState<{ x: number; y: number; w: number; h: number } | null>(null);
  const [dragStart, setDragStart] = useState<{ x: number; y: number } | null>(null);

  // Analysis output & history
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [qrImg, setQrImg] = useState<string>('');
  const [history, setHistory] = useState<any[]>([]);

  // Teacher Calibration Modal state
  const [showCalBuilder, setShowCalBuilder] = useState(false);
  const [calVerCode, setCalVerCode] = useState('CUSTOM-EXP-2026.2');
  const [calName, setCalName] = useState('Bảng hiệu chuẩn thực nghiệm lớp STEM');
  const [calSwatches, setCalSwatches] = useState([
    { numeric_value: 4.0, range_label: 'pH 4.0', environment_vi: 'Axit thực nghiệm', hex_color: '#F49D22' },
    { numeric_value: 7.0, range_label: 'pH 7.0', environment_vi: 'Trung tính thực nghiệm', hex_color: '#6BB848' },
    { numeric_value: 9.0, range_label: 'pH 9.0', environment_vi: 'Kiềm nhẹ thực nghiệm', hex_color: '#1685C8' },
  ]);
  const [calMsg, setCalMsg] = useState('');

  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const imgBoxRef = useRef<HTMLDivElement | null>(null);

  const loadLabData = () => {
    apiFetch('/api/water-ai/indicators')
      .then((r) => setIndicators(r.indicators || []))
      .catch(() => {});
    apiFetch('/api/water-ai/history')
      .then((r) => setHistory(r.results || []))
      .catch(() => {});
  };

  useEffect(() => {
    loadLabData();
    return () => stopCamera();
  }, []);

  useEffect(() => {
    if (countdown <= 0) return;
    const timer = setTimeout(() => setCountdown((c) => c - 1), 1000);
    return () => clearTimeout(timer);
  }, [countdown]);

  const activeIndicator = indicators.find((i) => i.code === selectedIndCode) || indicators[0];

  const startCamera = async () => {
    setLiveWarning('');
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'environment', width: { ideal: 1280 }, height: { ideal: 720 } },
      });
      streamRef.current = stream;
      setCameraActive(true);
      setTimeout(() => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          videoRef.current.play();
        }
      }, 100);
    } catch (err: any) {
      setLiveWarning(`Không mở được camera trực tiếp (${err.message}). Em có thể tải ảnh hoặc dùng ảnh mẫu thật.`);
    }
  };

  const stopCamera = () => {
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    setCameraActive(false);
  };

  const captureFromCamera = () => {
    if (!videoRef.current) return;
    const v = videoRef.current;
    const canvas = document.createElement('canvas');
    canvas.width = v.videoWidth || 960;
    canvas.height = v.videoHeight || 720;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.drawImage(v, 0, 0, canvas.width, canvas.height);

    // Quick client-side brightness/glare inspection
    const imgData = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
    let sumLum = 0;
    let glarePixels = 0;
    const step = 16;
    let count = 0;
    for (let i = 0; i < imgData.length; i += 4 * step) {
      const r = imgData[i];
      const g = imgData[i + 1];
      const b = imgData[i + 2];
      const lum = 0.299 * r + 0.587 * g + 0.114 * b;
      sumLum += lum;
      if (r > 248 && g > 248 && b > 248) glarePixels++;
      count++;
    }
    const avgLum = sumLum / Math.max(1, count);
    if (avgLum < 50) setLiveWarning('⚠️ Cảnh báo thiếu sáng: Ảnh hơi tối, nên di chuyển ra nơi có ánh sáng tự nhiên.');
    else if (glarePixels / Math.max(1, count) > 0.45)
      setLiveWarning('⚠️ Cảnh báo lóa sáng: Có phản chiếu mạnh, hãy nghiêng nhẹ tránh đèn chiếu thẳng.');
    else setLiveWarning('');

    canvas.toBlob(
      (blob) => {
        if (!blob) return;
        const f = new File([blob], 'camera_strip.jpg', { type: 'image/jpeg' });
        setSelectedFile(f);
        setPreviewUrl(URL.createObjectURL(blob));
        setStripRoi(null);
        setWhiteRoi(null);
        stopCamera();
      },
      'image/jpeg',
      0.92
    );
  };

  const loadRealSampleStripPhoto = async () => {
    const resp = await fetch('/images/real_ph_strip_blue.jpg');
    const blob = await resp.blob();
    const f = new File([blob], 'real_ph_strip_blue.jpg', { type: 'image/jpeg' });
    setSelectedFile(f);
    setPreviewUrl(URL.createObjectURL(blob));
    setStripRoi(null);
    setWhiteRoi(null);
    setResult(null);
  };

  const handleMouseDownRoi = (e: React.MouseEvent) => {
    if (roiMode === 'none' || !imgBoxRef.current) return;
    const rect = imgBoxRef.current.getBoundingClientRect();
    const x = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
    const y = Math.max(0, Math.min(1, (e.clientY - rect.top) / rect.height));
    setDragStart({ x, y });
  };

  const handleMouseUpRoi = (e: React.MouseEvent) => {
    if (roiMode === 'none' || !dragStart || !imgBoxRef.current) return;
    const rect = imgBoxRef.current.getBoundingClientRect();
    const x2 = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
    const y2 = Math.max(0, Math.min(1, (e.clientY - rect.top) / rect.height));
    const box = {
      x: Math.min(dragStart.x, x2),
      y: Math.min(dragStart.y, y2),
      w: Math.max(0.04, Math.abs(x2 - dragStart.x)),
      h: Math.max(0.04, Math.abs(y2 - dragStart.y)),
    };
    if (roiMode === 'strip') setStripRoi(box);
    if (roiMode === 'white') setWhiteRoi(box);
    setDragStart(null);
    setRoiMode('none');
  };

  const runOpenCvAnalysis = async () => {
    if (!selectedFile) return;
    setBusy(true);
    try {
      const fd = new FormData();
      fd.append('file', selectedFile);
      fd.append('water_source_type', waterSource);
      fd.append('indicator_code', selectedIndCode);
      fd.append('location_name', locationName);
      if (tempC) fd.append('temperature_c', tempC);
      if (pairedBeforeId) fd.append('paired_before_sample_id', pairedBeforeId);
      if (stripRoi) fd.append('strip_roi_json', JSON.stringify(stripRoi));
      if (whiteRoi) fd.append('white_ref_roi_json', JSON.stringify(whiteRoi));

      const res = await apiFetch('/api/water-ai/analyze', { method: 'POST', body: fd });
      setResult(res);
      if (res.qr_lookup_token) {
        QRCode.toDataURL(`${window.location.origin}/api/water-ai/verify/${res.qr_lookup_token}`, {
          width: 110,
        }).then(setQrImg);
      }
      loadLabData();
    } catch (err: any) {
      setLiveWarning(err.message || 'Phân tích thất bại.');
    } finally {
      setBusy(false);
    }
  };

  const saveTeacherCalibration = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/api/water-ai/calibration', {
        method: 'POST',
        body: JSON.stringify({
          indicator_code: selectedIndCode,
          version_code: calVerCode,
          profile_name: calName,
          swatches: calSwatches,
        }),
      });
      setCalMsg('✓ Đã lưu bảng hiệu chuẩn màu mới vào cơ sở dữ liệu!');
      loadLabData();
    } catch (err: any) {
      setCalMsg(err.message || 'Chỉ tài khoản Giáo viên mới có quyền lưu bảng chuẩn.');
    }
  };

  const validHistory = history.filter((h) => h.quality_status === 'accepted' && h.estimated_ph != null);
  const historyChartOpt: any = {
    tooltip: { trigger: 'axis' },
    grid: { left: 36, right: 16, top: 20, bottom: 26 },
    xAxis: {
      type: 'category',
      data: validHistory.slice(0, 10).reverse().map((h) => h.sample_code.slice(-6)),
    },
    yAxis: { type: 'value', min: 0, max: 14, name: 'pH' },
    series: [
      {
        name: 'pH ước lượng',
        type: 'bar',
        data: validHistory.slice(0, 10).reverse().map((h) => h.estimated_ph),
        itemStyle: { color: '#009FE3', borderRadius: [6, 6, 0, 0] },
      },
    ],
  };

  return (
    <div className="max-w-[1440px] mx-auto px-4 py-6 space-y-6">
      {/* Lab Header */}
      <div className="aqua-card overflow-hidden grid grid-cols-1 lg:grid-cols-12">
        <div className="lg:col-span-8 p-6 bg-gradient-to-r from-[#0756A5] via-[#0082C8] to-[#0DA6A6] text-white flex flex-col justify-between">
          <div>
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/15 text-xs font-bold mb-2">
              <FlaskConical className="w-4 h-4 text-emerald-200" />
              WATER AI SCAN – OPENCV · VON KRIES WB · CIE LAB ΔE 2000
            </span>
            <h1 className="text-xl sm:text-2xl font-extrabold">
              {isVi
                ? 'PHÒNG PHÂN TÍCH MẪU NƯỚC & CHẤT CHỈ THỊ MÀU THÔNG MINH'
                : 'WATER AI SCAN – SMART COLORIMETRIC WATER ANALYSIS LAB'}
            </h1>
            <p className="text-xs sm:text-sm text-sky-100 mt-1">
              {isVi
                ? 'Cân bằng trắng tự động/thẻ chuẩn → Tách nền que thử khỏi vùng phản ứng → Trích xuất trung vị CIE L*a*b* → Đối chiếu khoảng cách màu chuẩn quốc tế CIEDE2000 (ΔE00).'
                : 'White-balance normalization → Chromatic reagent pad segmentation → Median CIE L*a*b* extraction → Exact CIEDE2000 (ΔE00) matching.'}
            </p>
          </div>

          <div className="mt-4 p-3 rounded-2xl bg-amber-400/20 border border-amber-200/45 text-xs text-amber-50 flex items-start gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-300 shrink-0 mt-0.5" />
            <span>
              <strong>Cảnh báo khoa học bắt buộc:</strong> “Kết quả nhận diện màu là kết quả sàng lọc hoặc ước lượng phục vụ học tập, không thay thế kiểm nghiệm chất lượng nước chuyên nghiệp.” Không kết luận nước uống được chỉ dựa vào pH.
            </span>
          </div>
        </div>
        <div className="lg:col-span-4 h-48 lg:h-auto">
          <img src="/images/water_ai_lab.jpg" alt="Water AI Lab" className="w-full h-full object-cover" />
        </div>
      </div>

      {/* Main 2-Column Lab Bench */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* LEFT: 4-Step Acquisition & Calibration Controls */}
        <div className="lg:col-span-6 space-y-5">
          <div className="aqua-card p-5 space-y-4 text-xs">
            <div className="flex items-center justify-between">
              <h2 className="font-extrabold text-sm text-water-deep">
                Bước 1 & 2: Khai báo mẫu nước & Chọn chất chỉ thị màu
              </h2>
              <SpeakButton text="Xin chào các em. Hôm nay chúng ta sẽ cùng kiểm tra mẫu nước bằng giấy chỉ thị màu. Hãy chọn đúng loại giấy thử, chờ đủ thời gian phản ứng và chụp ảnh nơi đủ ánh sáng." />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block font-bold mb-1">1. Nguồn mẫu nước khảo sát</label>
                <select
                  value={waterSource}
                  onChange={(e) => setWaterSource(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 bg-white font-semibold"
                >
                  {WATER_SOURCES.map((s) => (
                    <option key={s.id} value={s.id}>
                      {isVi ? s.vi : s.en}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block font-bold mb-1">2. Loại chất chỉ thị (Bảng màu riêng)</label>
                <select
                  value={selectedIndCode}
                  onChange={(e) => setSelectedIndCode(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 bg-white font-semibold text-water-deep"
                >
                  {indicators.map((ind) => (
                    <option key={ind.code} value={ind.code}>
                      {isVi ? ind.name_vi : ind.name_en}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
              <input
                type="text"
                value={locationName}
                onChange={(e) => setLocationName(e.target.value)}
                placeholder="Vị trí lấy mẫu"
                className="sm:col-span-2 px-3 py-2 rounded-xl border border-slate-200"
              />
              <div className="flex items-center gap-1.5">
                <input
                  type="number"
                  step="0.5"
                  value={tempC}
                  onChange={(e) => setTempC(e.target.value)}
                  placeholder="°C"
                  className="w-20 px-2.5 py-2 rounded-xl border border-slate-200"
                />
                <button
                  type="button"
                  onClick={() => setCountdown(activeIndicator?.read_wait_seconds || 15)}
                  className="flex-1 py-2 px-2 rounded-xl bg-amber-50 border border-amber-200 text-amber-800 font-bold inline-flex items-center justify-center gap-1"
                >
                  <Timer className="w-3.5 h-3.5" />
                  {countdown > 0 ? `${countdown}s` : `Đếm ${activeIndicator?.read_wait_seconds || 15}s`}
                </button>
              </div>
            </div>

            {/* Compare Before/After Option */}
            {validHistory.length > 0 && (
              <div>
                <label className="block font-bold mb-1 text-slate-600">
                  Đối chiếu mẫu Trước / Sau xử lý (Tùy chọn):
                </label>
                <select
                  value={pairedBeforeId}
                  onChange={(e) => setPairedBeforeId(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 bg-white"
                >
                  <option value="">-- Không ghép cặp (Phân tích độc lập) --</option>
                  {validHistory.slice(0, 8).map((h) => (
                    <option key={h.sample_id} value={h.sample_id}>
                      So với mẫu trước: {h.sample_code} ({h.water_source_type} · pH ≈ {h.estimated_ph})
                    </option>
                  ))}
                </select>
              </div>
            )}

            {/* Active Indicator Dedicated Reference Swatch Bar */}
            {activeIndicator?.active_profile && (
              <div className="p-3 rounded-2xl bg-sky-50/70 border border-sky-100 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-water-deep">
                    🎨 Bảng màu hiệu chuẩn: {activeIndicator.active_profile.version_code}
                  </span>
                  {user && (user.role === 'teacher' || user.role === 'admin') && (
                    <button
                      type="button"
                      onClick={() => setShowCalBuilder(!showCalBuilder)}
                      className="text-[11px] font-bold text-water-green hover:underline inline-flex items-center gap-1"
                    >
                      <Palette className="w-3.5 h-3.5" /> Hiệu chuẩn bảng màu mới
                    </button>
                  )}
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {activeIndicator.active_profile.swatches.map((sw: any) => (
                    <div
                      key={sw.id}
                      className="flex flex-col items-center p-1.5 rounded-xl bg-white border border-slate-200 min-w-[54px]"
                      title={`${sw.range_label} (${sw.environment_vi})`}
                    >
                      <span
                        className="w-7 h-5 rounded-md border border-black/10"
                        style={{ backgroundColor: sw.hex_color }}
                      />
                      <span className="text-[10px] font-extrabold mt-1">{sw.range_label}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Teacher Calibration Studio */}
          {showCalBuilder && (
            <form onSubmit={saveTeacherCalibration} className="aqua-card p-5 space-y-3 text-xs border-2 border-emerald-300">
              <h3 className="font-extrabold text-sm text-water-green">
                🛠️ Hiệu chuẩn Bảng màu thực nghiệm Giáo viên ({selectedIndCode})
              </h3>
              <div className="grid grid-cols-2 gap-2">
                <input
                  type="text"
                  value={calVerCode}
                  onChange={(e) => setCalVerCode(e.target.value)}
                  placeholder="Mã phiên bản"
                  className="px-3 py-2 rounded-xl border border-slate-200"
                />
                <input
                  type="text"
                  value={calName}
                  onChange={(e) => setCalName(e.target.value)}
                  placeholder="Tên bộ mẫu"
                  className="px-3 py-2 rounded-xl border border-slate-200"
                />
              </div>
              <div className="space-y-2">
                {calSwatches.map((sw, idx) => (
                  <div key={idx} className="grid grid-cols-4 gap-2 items-center">
                    <input
                      type="number"
                      step="0.5"
                      value={sw.numeric_value}
                      onChange={(e) => {
                        const copy = [...calSwatches];
                        copy[idx].numeric_value = Number(e.target.value);
                        copy[idx].range_label = `pH ${e.target.value}`;
                        setCalSwatches(copy);
                      }}
                      className="px-2 py-1.5 rounded-lg border border-slate-200"
                    />
                    <input
                      type="text"
                      value={sw.environment_vi}
                      onChange={(e) => {
                        const copy = [...calSwatches];
                        copy[idx].environment_vi = e.target.value;
                        setCalSwatches(copy);
                      }}
                      className="col-span-2 px-2 py-1.5 rounded-lg border border-slate-200"
                    />
                    <input
                      type="color"
                      value={sw.hex_color}
                      onChange={(e) => {
                        const copy = [...calSwatches];
                        copy[idx].hex_color = e.target.value;
                        setCalSwatches(copy);
                      }}
                      className="w-full h-8 rounded cursor-pointer"
                    />
                  </div>
                ))}
              </div>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() =>
                    setCalSwatches([
                      ...calSwatches,
                      { numeric_value: 11.0, range_label: 'pH 11.0', environment_vi: 'Kiềm', hex_color: '#5B3292' },
                    ])
                  }
                  className="px-3 py-1.5 rounded-xl bg-sky-50 font-bold text-water-deep"
                >
                  + Thêm ô màu
                </button>
                <button type="submit" className="px-4 py-1.5 rounded-xl bg-water-green text-white font-bold">
                  Lưu bảng chuẩn
                </button>
              </div>
              {calMsg && <p className="font-bold text-emerald-700">{calMsg}</p>}
            </form>
          )}

          {/* Step 3: Camera & Image Capture */}
          <div className="aqua-card p-5 space-y-3 text-xs">
            <h2 className="font-extrabold text-sm text-water-deep">
              Bước 3: Chụp ảnh chuẩn hoặc tải ảnh giấy chỉ thị thật
            </h2>

            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={cameraActive ? stopCamera : startCamera}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-water-bright text-white font-bold shadow-sm hover:bg-sky-600"
              >
                <Camera className="w-4 h-4" />
                <span>{cameraActive ? 'Đóng Camera' : 'Mở Camera / Webcam'}</span>
              </button>

              <label className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-water-deep text-white font-bold cursor-pointer shadow-sm hover:opacity-95">
                <Upload className="w-4 h-4" />
                <span>Tải ảnh từ thiết bị</span>
                <input
                  type="file"
                  accept="image/*"
                  className="hidden"
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    if (f) {
                      setSelectedFile(f);
                      setPreviewUrl(URL.createObjectURL(f));
                      setStripRoi(null);
                      setWhiteRoi(null);
                    }
                  }}
                />
              </label>

              <button
                type="button"
                onClick={loadRealSampleStripPhoto}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-emerald-50 border border-emerald-300 text-emerald-800 font-bold hover:bg-emerald-100"
              >
                🧪 Nạp ảnh chụp que thử thật (Kiểm thử nhanh)
              </button>
            </div>

            {liveWarning && (
              <div className="p-2.5 rounded-xl bg-amber-50 border border-amber-200 text-amber-800 font-semibold">
                {liveWarning}
              </div>
            )}

            {/* Live Camera View with Framing Guide Boxes */}
            {cameraActive && (
              <div className="relative rounded-2xl overflow-hidden bg-slate-900 border-2 border-water-bright">
                <video ref={videoRef} className="w-full h-64 object-cover" playsInline muted />
                <div className="absolute inset-0 pointer-events-none flex items-center justify-center gap-6">
                  <div className="w-24 h-40 border-2 border-dashed border-emerald-400 rounded-xl flex items-end justify-center pb-1 text-[10px] font-bold text-emerald-200 bg-emerald-900/15">
                    Giấy thử
                  </div>
                  <div className="w-20 h-20 border-2 border-dashed border-white rounded-xl flex items-end justify-center pb-1 text-[10px] font-bold text-white bg-white/10">
                    Thẻ trắng WB
                  </div>
                </div>
                <button
                  type="button"
                  onClick={captureFromCamera}
                  className="absolute bottom-3 left-1/2 -translate-x-1/2 px-5 py-2 rounded-full bg-white text-water-deep font-extrabold shadow-lg"
                >
                  📸 Chụp mẫu ngay
                </button>
              </div>
            )}

            {/* Preview & Manual ROI Selection Canvas */}
            {previewUrl && !cameraActive && (
              <div className="space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-slate-500 font-medium">
                    OpenCV tự động tách vùng ô màu, hoặc kéo chuột để chọn thủ công:
                  </span>
                  <div className="flex gap-1.5">
                    <button
                      type="button"
                      onClick={() => setRoiMode(roiMode === 'strip' ? 'none' : 'strip')}
                      className={`px-2.5 py-1 rounded-lg font-bold border inline-flex items-center gap-1 ${
                        roiMode === 'strip'
                          ? 'bg-emerald-600 text-white border-emerald-600'
                          : 'bg-white border-slate-200'
                      }`}
                    >
                      <Crosshair className="w-3 h-3" /> Vùng giấy thử
                    </button>
                    <button
                      type="button"
                      onClick={() => setRoiMode(roiMode === 'white' ? 'none' : 'white')}
                      className={`px-2.5 py-1 rounded-lg font-bold border ${
                        roiMode === 'white'
                          ? 'bg-amber-500 text-white border-amber-500'
                          : 'bg-white border-slate-200'
                      }`}
                    >
                      Ô trắng WB
                    </button>
                    {(stripRoi || whiteRoi) && (
                      <button
                        type="button"
                        onClick={() => {
                          setStripRoi(null);
                          setWhiteRoi(null);
                        }}
                        className="px-2 py-1 rounded-lg bg-slate-100 text-slate-600 font-bold"
                      >
                        Đặt lại tự động
                      </button>
                    )}
                  </div>
                </div>

                <div
                  ref={imgBoxRef}
                  onMouseDown={handleMouseDownRoi}
                  onMouseUp={handleMouseUpRoi}
                  className={`relative rounded-2xl overflow-hidden border-2 border-sky-200 bg-slate-100 select-none ${
                    roiMode !== 'none' ? 'cursor-crosshair' : ''
                  }`}
                >
                  <img src={previewUrl} alt="Sample preview" className="w-full max-h-72 object-contain mx-auto" />
                  {stripRoi && (
                    <div
                      style={{
                        left: `${stripRoi.x * 100}%`,
                        top: `${stripRoi.y * 100}%`,
                        width: `${stripRoi.w * 100}%`,
                        height: `${stripRoi.h * 100}%`,
                      }}
                      className="absolute border-2 border-emerald-500 bg-emerald-400/15 pointer-events-none"
                    />
                  )}
                  {whiteRoi && (
                    <div
                      style={{
                        left: `${whiteRoi.x * 100}%`,
                        top: `${whiteRoi.y * 100}%`,
                        width: `${whiteRoi.w * 100}%`,
                        height: `${whiteRoi.h * 100}%`,
                      }}
                      className="absolute border-2 border-amber-400 bg-amber-300/15 pointer-events-none"
                    />
                  )}
                </div>

                <button
                  type="button"
                  disabled={busy}
                  onClick={runOpenCvAnalysis}
                  className="w-full py-3 rounded-2xl bg-gradient-to-r from-water-deep via-water-bright to-water-green text-white font-extrabold text-sm shadow-md hover:opacity-95 inline-flex items-center justify-center gap-2"
                >
                  {busy ? (
                    <>
                      <RefreshCw className="w-4 h-4 animate-spin" /> Đang phân tích OpenCV & CIE LAB ΔE00...
                    </>
                  ) : (
                    <>🔬 Bước 4: Phân tích mẫu nước bằng OpenCV & CIEDE2000</>
                  )}
                </button>
              </div>
            )}
          </div>
        </div>

        {/* RIGHT: Scientific Analysis Output & History */}
        <div className="lg:col-span-6 space-y-5">
          {result ? (
            <div className="aqua-card p-5 space-y-4 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-sky-100">
                <div>
                  <span className="text-[11px] font-bold text-water-bright">
                    MÃ MẪU: {result.sample_code} · BẢNG CHUẨN: {result.calibration_version}
                  </span>
                  <h2 className="text-base font-extrabold text-water-deep">
                    Kết quả phân tích & Kiểm định quang học
                  </h2>
                </div>
                <div className="flex items-center gap-2">
                  <SpeakButton
                    text={
                      isVi ? result.scientific_explanation_vi : result.scientific_explanation_en
                    }
                  />
                  <a
                    href={`/api/water-ai/results/${result.id}/pdf`}
                    className="inline-flex items-center gap-1 px-3 py-1.5 rounded-full bg-water-deep text-white font-bold"
                  >
                    <Download className="w-3.5 h-3.5" /> PDF
                  </a>
                </div>
              </div>

              {result.quality_status === 'rejected' ? (
                <div className="p-4 rounded-2xl bg-rose-50 border-2 border-rose-300 text-rose-900 space-y-2">
                  <div className="flex items-center gap-2 font-extrabold text-sm text-rose-700">
                    <XCircle className="w-5 h-5" />
                    <span>TỪ CHỐI KẾT LUẬN DO CHẤT LƯỢNG ẢNH KHÔNG ĐẠT ({result.quality_score}/100)</span>
                  </div>
                  <p className="leading-relaxed">{result.scientific_explanation_vi}</p>
                </div>
              ) : (
                <>
                  {/* Visual pH Gauge Meter */}
                  <div className="p-4 rounded-2xl bg-gradient-to-r from-sky-50 to-emerald-50 border border-sky-200 flex flex-wrap items-center justify-between gap-4">
                    <div>
                      <div className="text-xs font-bold text-slate-500">Khoảng chỉ tiêu ước lượng</div>
                      <div className="text-3xl font-extrabold text-water-deep">
                        {result.estimated_ph != null ? `pH ≈ ${result.estimated_ph}` : result.estimated_ph_range}
                      </div>
                      <div className="text-xs font-bold text-water-green mt-0.5">
                        Ô chuẩn gần nhất: {result.nearest_swatch_label} · ΔE00 = {result.delta_e_2000}
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <div className="text-center">
                        <div
                          className="w-12 h-12 rounded-2xl border-2 border-white shadow-md mx-auto"
                          style={{ backgroundColor: result.hex_color }}
                        />
                        <span className="text-[10px] font-bold block mt-1">Mẫu {result.hex_color}</span>
                      </div>
                      <div className="text-center">
                        <div
                          className="w-12 h-12 rounded-2xl border-2 border-white shadow-md mx-auto"
                          style={{ backgroundColor: result.nearest_swatch_hex }}
                        />
                        <span className="text-[10px] font-bold block mt-1">Chuẩn {result.nearest_swatch_hex}</span>
                      </div>
                      {qrImg && <img src={qrImg} alt="QR Lookup" className="w-16 h-16 rounded-xl border border-sky-200" />}
                    </div>
                  </div>

                  {/* Interactive 0-14 pH Scale Bar */}
                  {result.estimated_ph != null && (
                    <div className="space-y-1">
                      <div className="h-3.5 rounded-full w-full relative overflow-hidden flex">
                        {[
                          '#D61F2C',
                          '#E8432E',
                          '#F26822',
                          '#F7941D',
                          '#FBC02D',
                          '#E6D229',
                          '#6DBE45',
                          '#289E6A',
                          '#1488C8',
                          '#265AA6',
                          '#4B3B96',
                          '#6A2C91',
                        ].map((c, i) => (
                          <div key={i} className="flex-1 h-full" style={{ backgroundColor: c }} />
                        ))}
                      </div>
                      <div className="relative h-4 text-[10px] font-bold text-slate-500 flex justify-between">
                        <span>0 (Axit)</span>
                        <span
                          style={{ left: `${Math.min(96, Math.max(2, (result.estimated_ph / 14) * 100))}%` }}
                          className="absolute -top-1 -translate-x-1/2 px-1.5 py-0.2 rounded bg-water-ink text-white text-[10px]"
                        >
                          ▲ {result.estimated_ph}
                        </span>
                        <span>7 (Trung tính)</span>
                        <span>14 (Kiềm)</span>
                      </div>
                    </div>
                  )}

                  {/* Side-by-side Original vs OpenCV Processed ROI Image */}
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <div className="font-bold text-slate-600 mb-1">Ảnh mẫu ban đầu</div>
                      <img
                        src={result.raw_image_url}
                        alt="Raw sample"
                        className="w-full h-44 object-contain bg-slate-100 rounded-xl border border-slate-200"
                      />
                    </div>
                    <div>
                      <div className="font-bold text-water-green mb-1">Ảnh sau cân bằng trắng & ROI OpenCV</div>
                      <img
                        src={result.processed_image_url}
                        alt="Processed OpenCV ROI"
                        className="w-full h-44 object-contain bg-slate-100 rounded-xl border-2 border-emerald-300"
                      />
                    </div>
                  </div>

                  {/* Colorimetric Data Grid (HEX, RGB, HSV, LAB, Quality, Confidence) */}
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
                    <div className="p-2.5 rounded-xl bg-sky-50/70 border border-sky-100">
                      <div className="text-slate-500">HEX & RGB trung vị</div>
                      <div className="font-extrabold text-water-ink">
                        {result.hex_color} · ({result.rgb.join(', ')})
                      </div>
                    </div>
                    <div className="p-2.5 rounded-xl bg-sky-50/70 border border-sky-100">
                      <div className="text-slate-500">Không gian HSV</div>
                      <div className="font-extrabold text-water-ink">
                        H:{result.hsv[0]}° S:{result.hsv[1]}% V:{result.hsv[2]}%
                      </div>
                    </div>
                    <div className="p-2.5 rounded-xl bg-sky-50/70 border border-sky-100">
                      <div className="text-slate-500">Không gian CIE L*a*b*</div>
                      <div className="font-extrabold text-water-ink">{result.lab.join(', ')}</div>
                    </div>
                    <div className="p-2.5 rounded-xl bg-emerald-50/70 border border-emerald-100">
                      <div className="text-slate-500">Sai khác màu CIEDE2000</div>
                      <div className="font-extrabold text-water-green">
                        ΔE00 = {result.delta_e_2000} (Kế tiếp: {result.second_delta_e_2000})
                      </div>
                    </div>
                    <div className="p-2.5 rounded-xl bg-emerald-50/70 border border-emerald-100">
                      <div className="text-slate-500">Chất lượng quang học</div>
                      <div className="font-extrabold text-water-ink">{result.quality_score} / 100</div>
                    </div>
                    <div className="p-2.5 rounded-xl bg-emerald-50/70 border border-emerald-100">
                      <div className="text-slate-500">Mức khớp phép đối chiếu</div>
                      <div className="font-extrabold uppercase text-water-deep">{result.confidence_level}</div>
                    </div>
                  </div>

                  {/* Scientific Explanation & Retest Guidance */}
                  <div className="p-3.5 rounded-2xl bg-sky-50 border border-sky-200 space-y-1.5 leading-relaxed">
                    <div className="font-extrabold text-water-deep flex items-center gap-1.5">
                      <CheckCircle2 className="w-4 h-4 text-water-green" /> Giải thích khoa học:
                    </div>
                    <p className="text-slate-700">
                      {isVi ? result.scientific_explanation_vi : result.scientific_explanation_en}
                    </p>
                    <p className="text-slate-600">
                      <strong>Hướng dẫn kiểm tra lặp lại:</strong> {result.retest_guidance_vi}
                    </p>
                  </div>
                </>
              )}
            </div>
          ) : (
            <div className="aqua-card p-6 text-center space-y-3">
              <FlaskConical className="w-10 h-10 text-water-bright mx-auto" />
              <h3 className="font-extrabold text-base text-water-deep">
                Sẵn sàng phân tích quang học giấy chỉ thị màu
              </h3>
              <p className="text-xs text-slate-500 max-w-md mx-auto">
                Hãy bấm <strong>“Nạp ảnh chụp que thử thật”</strong> hoặc tải ảnh từ điện thoại/webcam để xem quy trình cân bằng trắng, tách vùng đệm phản ứng và tính ΔE 2000 trực tiếp.
              </p>
            </div>
          )}

          {/* Historical Samples Comparison Chart */}
          <div className="aqua-card p-5 space-y-3">
            <h3 className="font-extrabold text-sm text-water-deep">
              📈 Biểu đồ so sánh các lần phân tích mẫu nước gần đây ({validHistory.length})
            </h3>
            {validHistory.length > 0 ? (
              <EChartBox option={historyChartOpt} height="190px" />
            ) : (
              <p className="text-xs text-slate-400">Chưa có mẫu phân tích nào được lưu.</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
