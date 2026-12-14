import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Award, Calculator, CloudRain, Droplets, Recycle, ShieldCheck } from 'lucide-react';
import { apiFetch } from '../../services/api';
import { EChartBox } from '../../components/EChartBox';

export const WaterBankPage: React.FC = () => {
  const { i18n } = useTranslation();
  const isVi = i18n.language !== 'en';

  const [summary, setSummary] = useState<any>(null);
  const [formulaType, setFormulaType] = useState<'flow_duration' | 'rainwater_roof'>('flow_duration');
  const [flowLpm, setFlowLpm] = useState(6);
  const [reducedMin, setReducedMin] = useState(4);
  const [rainMm, setRainMm] = useState(35);
  const [roofM2, setRoofM2] = useState(80);
  const [coeff, setCoeff] = useState(0.85);
  const [calcResult, setCalcResult] = useState<any>(null);

  useEffect(() => {
    apiFetch('/api/water-bank/summary').then(setSummary).catch(() => {});
  }, []);

  useEffect(() => {
    apiFetch('/api/water-bank/calculate', {
      method: 'POST',
      body: JSON.stringify({
        formula_type: formulaType,
        flow_rate_lpm: flowLpm,
        reduced_minutes: reducedMin,
        rainfall_mm: rainMm,
        roof_area_m2: roofM2,
        runoff_coefficient: coeff,
      }),
    })
      .then(setCalcResult)
      .catch(() => {});
  }, [formulaType, flowLpm, reducedMin, rainMm, roofM2, coeff]);

  const bd = summary?.breakdown_liters || { measured: 0, estimated: 0, rainwater: 0, reused: 0 };

  const pieOption: any = {
    tooltip: { trigger: 'item', formatter: '{b}: {c} L ({d}%)' },
    legend: { bottom: 0, textStyle: { fontSize: 11 } },
    series: [
      {
        type: 'pie',
        radius: ['42%', '70%'],
        itemStyle: { borderRadius: 8, borderColor: '#fff', borderWidth: 2 },
        data: [
          { value: bd.measured, name: isVi ? 'Đo thực tế (L)' : 'Measured (L)', itemStyle: { color: '#009FE3' } },
          { value: bd.rainwater, name: isVi ? 'Thu nước mưa (L)' : 'Rainwater (L)', itemStyle: { color: '#0756A5' } },
          { value: bd.reused, name: isVi ? 'Tái sử dụng (L)' : 'Reused (L)', itemStyle: { color: '#22A447' } },
          { value: bd.estimated, name: isVi ? 'Ước tính công thức (L)' : 'Estimated (L)', itemStyle: { color: '#0DA6A6' } },
        ],
      },
    ],
  };

  return (
    <div className="max-w-[1440px] mx-auto px-4 py-6 space-y-6">
      {/* Top Animated Water Counter Banner */}
      <div className="rounded-3xl p-6 sm:p-8 water-gradient-banner text-white shadow-aqua grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
        <div className="lg:col-span-7 space-y-2">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/20 text-xs font-bold">
            <ShieldCheck className="w-4 h-4" /> NGÂN HÀNG GIỌT NƯỚC ĐÃ XÁC MINH
          </span>
          <h1 className="text-3xl sm:text-5xl font-extrabold tracking-tight">
            {(summary?.total_verified_liters || 0).toLocaleString()} Lít
          </h1>
          <p className="text-xs sm:text-sm text-sky-100">
            Mục tiêu chiến dịch toàn trường: <strong>{(summary?.campaign_goal_liters || 20000).toLocaleString()} Lít</strong>{' '}
            ({summary?.campaign_progress_pct || 0}%) · Chỉ ghi nhận từ minh chứng đã được Giáo viên phê duyệt, khóa chống cộng trùng.
          </p>
          <div className="w-full h-3 bg-white/20 rounded-full overflow-hidden mt-2">
            <div
              className="h-full bg-emerald-300 rounded-full"
              style={{ width: `${summary?.campaign_progress_pct || 0}%` }}
            />
          </div>
        </div>

        {/* Strictly Separated 4 Water Categories vs Separate Green Points */}
        <div className="lg:col-span-5 grid grid-cols-2 gap-2.5 text-xs">
          <div className="bg-white/15 backdrop-blur-sm p-3 rounded-2xl border border-white/25">
            <Droplets className="w-4 h-4 text-sky-200 mb-1" />
            <div className="text-lg font-extrabold">{bd.measured} L</div>
            <div className="text-sky-100">Đo thực tế</div>
          </div>
          <div className="bg-white/15 backdrop-blur-sm p-3 rounded-2xl border border-white/25">
            <CloudRain className="w-4 h-4 text-cyan-200 mb-1" />
            <div className="text-lg font-extrabold">{bd.rainwater} L</div>
            <div className="text-sky-100">Thu gom nước mưa</div>
          </div>
          <div className="bg-white/15 backdrop-blur-sm p-3 rounded-2xl border border-white/25">
            <Recycle className="w-4 h-4 text-emerald-200 mb-1" />
            <div className="text-lg font-extrabold">{bd.reused} L</div>
            <div className="text-sky-100">Tái sử dụng nước</div>
          </div>
          <div className="bg-amber-400/25 backdrop-blur-sm p-3 rounded-2xl border border-amber-200/40">
            <Award className="w-4 h-4 text-amber-200 mb-1" />
            <div className="text-lg font-extrabold">{summary?.separate_green_points_total || 0} điểm</div>
            <div className="text-amber-100 text-[11px]">Điểm thưởng (Tách biệt Lít)</div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Scientific Formula Calculator */}
        <div className="lg:col-span-5 aqua-card p-6 space-y-4 text-xs">
          <div className="flex items-center gap-2 font-extrabold text-base text-water-deep">
            <Calculator className="w-5 h-5 text-water-bright" />
            <span>Công cụ tính định lượng thể tích nước STEM</span>
          </div>

          <div className="grid grid-cols-2 gap-2 bg-sky-50 p-1 rounded-2xl font-bold">
            <button
              type="button"
              onClick={() => setFormulaType('flow_duration')}
              className={`py-2 rounded-xl ${
                formulaType === 'flow_duration' ? 'bg-water-deep text-white' : 'text-water-ink'
              }`}
            >
              Lưu lượng × Thời gian
            </button>
            <button
              type="button"
              onClick={() => setFormulaType('rainwater_roof')}
              className={`py-2 rounded-xl ${
                formulaType === 'rainwater_roof' ? 'bg-water-deep text-white' : 'text-water-ink'
              }`}
            >
              Thu gom nước mưa mái
            </button>
          </div>

          {formulaType === 'flow_duration' ? (
            <div className="space-y-3">
              <div>
                <label className="font-bold flex justify-between mb-1">
                  <span>Lưu lượng vòi nước (Lít/phút):</span>
                  <strong className="text-water-bright">{flowLpm} L/phút</strong>
                </label>
                <input
                  type="range"
                  min={1}
                  max={20}
                  step={0.5}
                  value={flowLpm}
                  onChange={(e) => setFlowLpm(Number(e.target.value))}
                  className="w-full accent-water-bright"
                />
              </div>
              <div>
                <label className="font-bold flex justify-between mb-1">
                  <span>Thời gian giảm xả thừa (phút):</span>
                  <strong className="text-water-green">{reducedMin} phút</strong>
                </label>
                <input
                  type="range"
                  min={0.5}
                  max={30}
                  step={0.5}
                  value={reducedMin}
                  onChange={(e) => setReducedMin(Number(e.target.value))}
                  className="w-full accent-water-green"
                />
              </div>
            </div>
          ) : (
            <div className="space-y-3">
              <div>
                <label className="font-bold flex justify-between mb-1">
                  <span>Lượng mưa trận mưa (mm):</span>
                  <strong className="text-water-bright">{rainMm} mm</strong>
                </label>
                <input
                  type="range"
                  min={5}
                  max={150}
                  step={5}
                  value={rainMm}
                  onChange={(e) => setRainMm(Number(e.target.value))}
                  className="w-full accent-water-bright"
                />
              </div>
              <div>
                <label className="font-bold flex justify-between mb-1">
                  <span>Diện tích mái thu (m²):</span>
                  <strong className="text-water-deep">{roofM2} m²</strong>
                </label>
                <input
                  type="range"
                  min={10}
                  max={400}
                  step={10}
                  value={roofM2}
                  onChange={(e) => setRoofM2(Number(e.target.value))}
                  className="w-full accent-water-deep"
                />
              </div>
              <div>
                <label className="font-bold flex justify-between mb-1">
                  <span>Hệ số thu gom mái:</span>
                  <strong className="text-water-green">{coeff}</strong>
                </label>
                <input
                  type="range"
                  min={0.6}
                  max={0.95}
                  step={0.05}
                  value={coeff}
                  onChange={(e) => setCoeff(Number(e.target.value))}
                  className="w-full accent-water-green"
                />
              </div>
            </div>
          )}

          {calcResult && (
            <div className="p-4 rounded-2xl bg-sky-50 border border-sky-200 space-y-1.5">
              <div className="font-bold text-water-deep">{calcResult.formula_vi}</div>
              <div className="text-slate-600">{calcResult.method}</div>
              <div className="text-2xl font-extrabold text-water-green pt-1">
                = {calcResult.result_liters.toLocaleString()} Lít
              </div>
            </div>
          )}

          <EChartBox option={pieOption} height="220px" />
        </div>

        {/* Classroom Leaderboard & Ledger */}
        <div className="lg:col-span-7 space-y-5">
          <div className="aqua-card p-6">
            <h2 className="font-extrabold text-base text-water-deep mb-4">
              🏆 Bảng xếp hạng Lớp học xanh theo lượng nước đã xác minh
            </h2>
            <div className="space-y-3">
              {(summary?.classroom_leaderboard || []).map((c: any, idx: number) => (
                <div key={c.classroom_id} className="p-3.5 rounded-2xl bg-sky-50/60 border border-sky-100">
                  <div className="flex items-center justify-between text-xs font-bold mb-1.5">
                    <span>
                      #{idx + 1} · Lớp {c.class_name} ({c.school_name})
                    </span>
                    <span className="text-water-deep">
                      {c.verified_liters.toLocaleString()} / {c.goal_liters.toLocaleString()} L ({c.progress_pct}%)
                    </span>
                  </div>
                  <div className="w-full h-2.5 bg-sky-200/50 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-water-bright to-water-green rounded-full"
                      style={{ width: `${c.progress_pct}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="aqua-card p-6">
            <h2 className="font-extrabold text-base text-water-deep mb-3">
              📒 Sổ cái giao dịch nước đã kiểm duyệt gần nhất
            </h2>
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead>
                  <tr className="border-b border-sky-100 text-slate-500">
                    <th className="py-2">Phân loại</th>
                    <th className="py-2">Thể tích</th>
                    <th className="py-2">Phương pháp / Công thức</th>
                    <th className="py-2">Hoạt động nguồn</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(summary?.recent_verified_transactions || []).map((tx: any) => (
                    <tr key={tx.id}>
                      <td className="py-2 font-semibold uppercase text-water-bright">{tx.volume_category}</td>
                      <td className="py-2 font-extrabold text-water-green">+{tx.liters} L</td>
                      <td className="py-2 text-slate-600">{tx.formula_expression}</td>
                      <td className="py-2 text-slate-700">{tx.method_note}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
