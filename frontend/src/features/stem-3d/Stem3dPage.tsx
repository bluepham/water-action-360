import React, { Suspense, useEffect, useMemo, useRef, useState } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { Html, OrbitControls, useGLTF } from '@react-three/drei';
import * as THREE from 'three';
import { useTranslation } from 'react-i18next';
import {
  CheckCircle2,
  Cuboid,
  Eye,
  Layers,
  Pause,
  Play,
  RotateCcw,
  Scissors,
  Sliders,
  Volume2,
} from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';
import { SpeakButton, useVoiceReader } from '../../hooks/useVoiceReader';
import { apiFetch } from '../../services/api';

function supportsWebGL(): boolean {
  try {
    const canvas = document.createElement('canvas');
    return Boolean(
      window.WebGLRenderingContext &&
        (canvas.getContext('webgl2') || canvas.getContext('webgl'))
    );
  } catch {
    return false;
  }
}

interface GlbLabSceneProps {
  glbUrl: string;
  parts: Array<{ id: string; vi: string; en: string; pos: [number, number, number] }>;
  isVi: boolean;
  showLabels: boolean;
  explodeFactor: number;
  clipY: number;
  clipEnabled: boolean;
  running: boolean;
  flowIntensity: number;
  selectedPartId: string | null;
  onSelectPart: (part: { id: string; vi: string; en: string }) => void;
}

const GlbLabScene: React.FC<GlbLabSceneProps> = ({
  glbUrl,
  parts,
  isVi,
  showLabels,
  explodeFactor,
  clipY,
  clipEnabled,
  running,
  flowIntensity,
  selectedPartId,
  onSelectPart,
}) => {
  const gltf = useGLTF(glbUrl);
  const dropletsRef = useRef<THREE.Group | null>(null);

  const clipPlane = useMemo(() => new THREE.Plane(new THREE.Vector3(0, -1, 0), 2.5), []);

  useEffect(() => {
    clipPlane.constant = clipY;
  }, [clipY, clipPlane]);

  // Clone GLB scene so each simulation mutates exploded transforms & clipping cleanly
  const clonedScene = useMemo(() => {
    const sc = gltf.scene.clone(true);
    sc.traverse((child: any) => {
      if (child.isMesh) {
        child.castShadow = true;
        child.receiveShadow = true;
        child.userData.origPos = child.position.clone();
        if (child.material) {
          child.material = child.material.clone();
        }
      }
    });
    return sc;
  }, [gltf.scene]);

  // Apply Exploded Parts mode + Cross-Section Clipping Plane + Active Part Highlight
  useEffect(() => {
    clonedScene.traverse((child: any) => {
      if (child.isMesh && child.userData.origPos) {
        const orig: THREE.Vector3 = child.userData.origPos;
        const dir = orig.clone();
        if (dir.lengthSq() < 0.01) dir.set(0, 0.5, 0);
        child.position.copy(orig).addScaledVector(dir.normalize(), explodeFactor * 0.85);

        if (child.material) {
          child.material.clippingPlanes = clipEnabled ? [clipPlane] : [];
          child.material.clipShadows = true;
          const isSelected = selectedPartId && child.name.includes(selectedPartId);
          if ('emissive' in child.material) {
            child.material.emissive = new THREE.Color(isSelected ? '#009FE3' : '#000000');
            child.material.emissiveIntensity = isSelected ? 0.45 : 0.0;
          }
        }
      }
    });
  }, [clonedScene, explodeFactor, clipEnabled, clipY, selectedPartId, clipPlane]);

  // Animated water droplets / bubbles reacting to simulation running & flowIntensity
  useFrame((_, delta) => {
    if (!running || !dropletsRef.current) return;
    const speed = 0.7 + flowIntensity * 1.6;
    dropletsRef.current.children.forEach((drop, idx) => {
      drop.position.y -= delta * speed * (0.8 + (idx % 4) * 0.2);
      if (drop.position.y < 0.1) {
        drop.position.y = 2.2 + (idx % 5) * 0.25;
      }
    });
  });

  const dropletCoords = useMemo(
    () =>
      Array.from({ length: 24 }, (_, i) => ({
        x: ((i % 6) - 2.5) * 0.35,
        y: 0.4 + (i % 5) * 0.42,
        z: (Math.floor(i / 6) - 1.5) * 0.35,
      })),
    []
  );

  return (
    <group>
      <primitive
        object={clonedScene}
        onClick={(e: any) => {
          e.stopPropagation();
          const hitName = e.object?.name || '';
          const matched = parts.find((p) => hitName.includes(p.id)) || parts[0];
          if (matched) onSelectPart(matched);
        }}
      />

      {/* Dynamic Flowing Water Droplets */}
      <group ref={dropletsRef}>
        {dropletCoords.map((d, idx) => (
          <mesh key={idx} position={[d.x, d.y, d.z]}>
            <sphereGeometry args={[0.032, 10, 10]} />
            <meshStandardMaterial
              color="#00B4FF"
              transparent
              opacity={running ? 0.78 : 0.25}
              roughness={0.1}
              metalness={0.1}
            />
          </mesh>
        ))}
      </group>

      {/* Bilingual 3D Annotations */}
      {showLabels &&
        parts.map((pt) => (
          <Html
            key={pt.id}
            position={[
              pt.pos[0] * (1 + explodeFactor * 0.35),
              pt.pos[1] * (1 + explodeFactor * 0.25),
              pt.pos[2] * (1 + explodeFactor * 0.35),
            ]}
            center
            distanceFactor={6}
          >
            <button
              type="button"
              onClick={() => onSelectPart(pt)}
              className={`px-2 py-0.5 rounded-full text-[10px] font-extrabold whitespace-nowrap shadow border transition ${
                selectedPartId === pt.id
                  ? 'bg-water-green text-white border-white scale-110'
                  : 'bg-white/92 text-water-deep border-sky-300 hover:bg-sky-50'
              }`}
            >
              {isVi ? pt.vi : pt.en}
            </button>
          </Html>
        ))}
    </group>
  );
};

function computeModelSimulationOutputs(slug: string, params: Record<string, number>, isVi: boolean) {
  switch (slug) {
    case 'model_01_rainwater': {
      const gross = (params.rainfall_mm || 45) * (params.roof_area_m2 || 80) * (params.efficiency || 0.85);
      const firstFlush = Math.min(40, (params.roof_area_m2 || 80) * 0.4);
      const net = Math.max(0, Math.round(gross - firstFlush));
      const cap = params.tank_capacity_l || 3000;
      return {
        flowNorm: Math.min(1, (params.rainfall_mm || 45) / 100),
        headline: `${Math.min(net, cap).toLocaleString()} Lít thu vào bồn (Tổng dòng thu: ${net.toLocaleString()} L)`,
        detail:
          net > cap
            ? `⚠️ Tràn bể ${(net - cap).toLocaleString()} L! Hãy tăng dung tích bồn chứa.`
            : `✓ Tách đầu mùa ${Math.round(firstFlush)} L · Bồn đạt ${Math.round((net / cap) * 100)}% dung tích.`,
      };
    }
    case 'model_02_filtration': {
      const sand = params.sand_cm || 12;
      const carb = params.carbon_cm || 10;
      const flow = params.inflow_lpm || 0.8;
      const turbRemain = Math.max(4, Math.round(65 - sand * 1.9 - carb * 1.6 + flow * 9));
      return {
        flowNorm: Math.min(1, flow / 2.5),
        headline: `Độ đục cặn còn lại (mô phỏng): ${turbRemain}% · Tốc độ lọc: ${flow} L/phút`,
        detail: isVi
          ? 'Lưu ý: Cột lọc cát – than giữ cặn cơ học & mùi, KHÔNG chứng minh nước uống trực tiếp khi chưa khử trùng.'
          : 'Note: Sand-carbon column removes suspended solids/odor; does NOT certify direct drinking safety.',
      };
    }
    case 'model_03_drip_irrigation': {
      const em = params.emitters_count || 12;
      const pr = params.pressure_bar || 1.2;
      const dur = params.duration_min || 20;
      const dripL = Math.round(em * 0.06 * Math.sqrt(pr) * dur * 10) / 10;
      const hoseL = Math.round(dripL * 2.15 * 10) / 10;
      return {
        flowNorm: Math.min(1, pr / 2.2),
        headline: `Tưới nhỏ giọt dùng ${dripL} L (Tiết kiệm ${(hoseL - dripL).toFixed(1)} L so với tưới tràn ${hoseL} L)`,
        detail: `Hiệu suất tiết kiệm nước tưới đạt ~53% trên ${em} gốc cây.`,
      };
    }
    case 'model_05_leak_detector': {
      const hole = params.leak_hole_mm || 2.5;
      const valve = (params.valve_open_pct ?? 100) / 100;
      const hrs = params.hours_elapsed || 24;
      const lostL = Math.round(hole * hole * 1.85 * valve * hrs * 10) / 10;
      return {
        flowNorm: valve * Math.min(1, hole / 5),
        headline: `Lượng nước thất thoát: ${lostL} Lít trong ${hrs} giờ`,
        detail: valve === 0 ? '✓ Đã đóng van cô lập thành công (0 L thất thoát)!' : '⚠️ Hãy khóa van cô lập về 0% để sửa khớp nối.',
      };
    }
    default: {
      const vals = Object.values(params);
      const avg = vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : 50;
      return {
        flowNorm: Math.min(1, Math.max(0.2, avg / 100)),
        headline: isVi
          ? `Chỉ số vận hành mô phỏng: ${Math.round(avg * 10) / 10} (Phản hồi thời gian thực)`
          : `Live Simulation Index: ${Math.round(avg * 10) / 10}`,
        detail: isVi
          ? 'Thay đổi các thanh trượt thông số để quan sát sự biến thiên trực tiếp trên mô hình 3D.'
          : 'Adjust the parameter sliders to observe real-time changes in the 3D simulation.',
      };
    }
  }
}

export const Stem3dPage: React.FC = () => {
  const { i18n } = useTranslation();
  const isVi = i18n.language !== 'en';
  const { user, openAuthModal, refreshUser } = useAuth();
  const { speak, voiceEnabled } = useVoiceReader();

  const [models, setModels] = useState<any[]>([]);
  const [activeSlug, setActiveSlug] = useState<string>('model_01_rainwater');
  const [params, setParams] = useState<Record<string, number>>({});
  const [running, setRunning] = useState<boolean>(true);
  const [showLabels, setShowLabels] = useState<boolean>(true);
  const [explodeFactor, setExplodeFactor] = useState<number>(0);
  const [clipEnabled, setClipEnabled] = useState<boolean>(false);
  const [clipY, setClipY] = useState<number>(1.4);
  const [selectedPart, setSelectedPart] = useState<any>(null);
  const [quizAnswers, setQuizAnswers] = useState<Record<number, number>>({});
  const [statusMsg, setStatusMsg] = useState<string>('');
  const [webglOk] = useState<boolean>(() => supportsWebGL());
  const startTimeRef = useRef<number>(Date.now());

  useEffect(() => {
    apiFetch('/api/stem/models')
      .then((res) => {
        const list = res.models || [];
        setModels(list);
        if (list.length > 0) {
          initModelDefaults(list[0]);
        }
      })
      .catch(() => {});
  }, []);

  const activeModel = models.find((m) => m.slug === activeSlug) || models[0];

  const initModelDefaults = (m: any) => {
    const def: Record<string, number> = {};
    (m.parameters || []).forEach((p: any) => {
      def[p.key] = p.default;
    });
    setParams(def);
    setExplodeFactor(0);
    setClipEnabled(false);
    setSelectedPart(null);
    setQuizAnswers({});
    setStatusMsg('');
    startTimeRef.current = Date.now();
  };

  const handleSelectModel = (m: any) => {
    setActiveSlug(m.slug);
    initModelDefaults(m);
  };

  const simOut = useMemo(
    () => computeModelSimulationOutputs(activeModel?.slug || '', params, isVi),
    [activeModel?.slug, params, isVi]
  );

  const handlePartClick = (pt: { id: string; vi: string; en: string }) => {
    setSelectedPart(pt);
    if (voiceEnabled) {
      speak(isVi ? `Bộ phận: ${pt.vi}` : `Component: ${pt.en}`);
    }
  };

  const handleSaveAndGrade = async () => {
    if (!user) return openAuthModal('register');
    if (!activeModel) return;
    const quiz = activeModel.quiz || [];
    let score = 0;
    quiz.forEach((q: any, idx: number) => {
      if (quizAnswers[idx] === q.answer) score++;
    });
    const elapsedSec = Math.max(15, Math.round((Date.now() - startTimeRef.current) / 1000));

    await apiFetch('/api/stem/experiments', {
      method: 'POST',
      body: JSON.stringify({
        stem_model_id: activeModel.id,
        parameters_snapshot: params,
        computed_outputs: simOut,
        duration_seconds: elapsedSec,
      }),
    });

    const res = await apiFetch('/api/stem/results', {
      method: 'POST',
      body: JSON.stringify({
        stem_model_id: activeModel.id,
        quiz_score: score,
        quiz_total: Math.max(1, quiz.length),
        task_completed: true,
        interaction_seconds: elapsedSec,
      }),
    });
    setStatusMsg(
      `✓ Đã lưu thí nghiệm! Kết quả đánh giá: ${score}/${quiz.length} câu đúng (+${res.points_awarded} điểm xanh).`
    );
    refreshUser();
  };

  return (
    <div className="max-w-[1440px] mx-auto px-4 py-6 space-y-5">
      {/* Header */}
      <div className="aqua-card p-5 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg sm:text-xl font-extrabold text-water-deep flex items-center gap-2">
            <Cuboid className="w-6 h-6 text-water-bright" />
            <span>
              {isVi
                ? 'PHÒNG SÁNG TẠO STEM 3D – 15 MÔ HÌNH TƯƠNG TÁC VẬT LIỆU PBR (.GLB)'
                : '3D STEM INNOVATION STUDIO – 15 INTERACTIVE PBR .GLB SIMULATIONS'}
            </span>
          </h1>
          <p className="text-xs text-slate-500">
            {isVi
              ? 'Dựng từ Blender 5.2 · Xoay 360° · Cắt lớp mặt cắt · Tháo rời từng bộ phận · Nhãn song ngữ VI/EN & Giọng đọc thuyết minh'
              : 'Built with Blender 5.2 · 360° Orbit · Cross-Section Slicing · Exploded View · Bilingual Labels & Voice Narration'}
          </p>
        </div>
        {activeModel && (
          <SpeakButton
            text={
              isVi
                ? `${activeModel.title_vi}. ${activeModel.summary_vi}. ${activeModel.scientific_note_vi}`
                : `${activeModel.title_en}. ${activeModel.summary_en}. ${activeModel.scientific_note_en}`
            }
          />
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Left Catalog: All 15 STEM Models */}
        <div className="lg:col-span-3 aqua-card p-3.5 max-h-[760px] overflow-y-auto space-y-1.5">
          <div className="text-xs font-extrabold text-water-deep px-2 pb-1">
            🧊 Danh mục 15 Mô phỏng STEM ({models.length})
          </div>
          {models.map((m) => {
            const active = m.slug === activeModel?.slug;
            return (
              <button
                key={m.slug}
                onClick={() => handleSelectModel(m)}
                className={`w-full text-left p-2.5 rounded-xl text-xs transition flex items-start gap-2 ${
                  active
                    ? 'bg-gradient-to-r from-water-deep to-water-bright text-white font-bold shadow-sm'
                    : 'hover:bg-sky-50 text-water-ink'
                }`}
              >
                <span
                  className={`px-1.5 py-0.5 rounded-md text-[10px] font-extrabold shrink-0 ${
                    active ? 'bg-white/20 text-white' : 'bg-sky-100 text-water-deep'
                  }`}
                >
                  {String(m.order_index).padStart(2, '0')}
                </span>
                <span className="line-clamp-2">{isVi ? m.title_vi : m.title_en}</span>
              </button>
            );
          })}
        </div>

        {/* Center 3D WebGL Canvas */}
        <div className="lg:col-span-6 space-y-4">
          <div className="aqua-card p-3 space-y-3">
            {/* 3D Interactive Toolbar */}
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <div className="flex flex-wrap items-center gap-1.5">
                <button
                  type="button"
                  onClick={() => setRunning(!running)}
                  className={`px-3 py-1.5 rounded-xl font-bold inline-flex items-center gap-1 ${
                    running ? 'bg-amber-500 text-white' : 'bg-water-green text-white'
                  }`}
                >
                  {running ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
                  {running ? (isVi ? 'Tạm dừng' : 'Pause') : isVi ? 'Chạy mô phỏng' : 'Run'}
                </button>
                <button
                  type="button"
                  onClick={() => activeModel && initModelDefaults(activeModel)}
                  className="px-2.5 py-1.5 rounded-xl bg-slate-100 hover:bg-slate-200 font-bold inline-flex items-center gap-1"
                >
                  <RotateCcw className="w-3.5 h-3.5" /> {isVi ? 'Đặt lại' : 'Reset'}
                </button>
                <button
                  type="button"
                  onClick={() => setShowLabels(!showLabels)}
                  className={`px-2.5 py-1.5 rounded-xl font-bold border inline-flex items-center gap-1 ${
                    showLabels ? 'bg-sky-100 text-water-deep border-sky-300' : 'bg-white border-slate-200'
                  }`}
                >
                  <Eye className="w-3.5 h-3.5" /> {isVi ? 'Chú thích VI/EN' : 'Labels'}
                </button>
                <button
                  type="button"
                  onClick={() => setClipEnabled(!clipEnabled)}
                  className={`px-2.5 py-1.5 rounded-xl font-bold border inline-flex items-center gap-1 ${
                    clipEnabled ? 'bg-rose-600 text-white border-rose-600' : 'bg-white border-slate-200'
                  }`}
                >
                  <Scissors className="w-3.5 h-3.5" /> {isVi ? 'Cắt lớp' : 'Cross-Section'}
                </button>
              </div>
            </div>

            {/* Explode & Cross-Section Sliders */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 px-2 py-1.5 rounded-xl bg-sky-50/70 text-xs">
              <label className="flex items-center gap-2 font-bold">
                <Layers className="w-4 h-4 text-water-bright shrink-0" />
                <span className="whitespace-nowrap">{isVi ? 'Tháo rời bộ phận:' : 'Explode:'}</span>
                <input
                  type="range"
                  min={0}
                  max={1.5}
                  step={0.05}
                  value={explodeFactor}
                  onChange={(e) => setExplodeFactor(Number(e.target.value))}
                  className="w-full accent-water-bright"
                />
              </label>
              {clipEnabled && (
                <label className="flex items-center gap-2 font-bold">
                  <Scissors className="w-4 h-4 text-rose-500 shrink-0" />
                  <span className="whitespace-nowrap">{isVi ? 'Cao độ cắt:' : 'Slice Y:'}</span>
                  <input
                    type="range"
                    min={0.2}
                    max={2.4}
                    step={0.05}
                    value={clipY}
                    onChange={(e) => setClipY(Number(e.target.value))}
                    className="w-full accent-rose-500"
                  />
                </label>
              )}
            </div>

            {/* 3D Viewport */}
            <div className="relative h-[430px] rounded-2xl overflow-hidden bg-gradient-to-b from-[#DDF3FF] via-[#EFFAFF] to-[#E2F5EA] border border-sky-200">
              {webglOk && activeModel ? (
                <Canvas
                  shadows
                  camera={{ position: [3.4, 2.5, 3.6], fov: 42 }}
                  gl={{ localClippingEnabled: true, antialias: true }}
                >
                  <ambientLight intensity={0.85} />
                  <directionalLight position={[5, 8, 5]} intensity={1.35} castShadow />
                  <directionalLight position={[-4, 3, -3]} intensity={0.45} color="#7DD3FC" />
                  <Suspense
                    fallback={
                      <Html center>
                        <div className="px-4 py-2 rounded-xl bg-white shadow font-bold text-xs text-water-deep">
                          Đang tải mô hình GLB 3D...
                        </div>
                      </Html>
                    }
                  >
                    <GlbLabScene
                      glbUrl={activeModel.glb_url}
                      parts={activeModel.parts || []}
                      isVi={isVi}
                      showLabels={showLabels}
                      explodeFactor={explodeFactor}
                      clipY={clipY}
                      clipEnabled={clipEnabled}
                      running={running}
                      flowIntensity={simOut.flowNorm}
                      selectedPartId={selectedPart?.id || null}
                      onSelectPart={handlePartClick}
                    />
                  </Suspense>
                  <OrbitControls makeDefault enableDamping dampingFactor={0.08} minDistance={1.8} maxDistance={10} />
                  <gridHelper args={[8, 16, '#93C5FD', '#DBEAFE']} position={[0, -0.08, 0]} />
                </Canvas>
              ) : (
                <div className="h-full flex flex-col items-center justify-center p-6 text-center text-xs text-slate-600">
                  <p className="font-bold text-water-deep mb-2">
                    Chế độ xem đơn giản (Thiết bị không bật tăng tốc phần cứng WebGL)
                  </p>
                  <p>{activeModel ? (isVi ? activeModel.summary_vi : activeModel.summary_en) : ''}</p>
                </div>
              )}

              {selectedPart && (
                <div className="absolute bottom-3 left-3 right-3 bg-white/95 backdrop-blur-md rounded-xl p-2.5 shadow border border-sky-200 flex items-center justify-between text-xs">
                  <div>
                    <strong className="text-water-deep">
                      🔍 {selectedPart.vi} / {selectedPart.en}
                    </strong>
                  </div>
                  <button
                    type="button"
                    onClick={() => speak(isVi ? selectedPart.vi : selectedPart.en)}
                    className="p-1.5 rounded-lg bg-sky-50 text-water-bright"
                  >
                    <Volume2 className="w-4 h-4" />
                  </button>
                </div>
              )}
            </div>

            {/* Real-time Quantitative Simulation Output */}
            <div className="p-3.5 rounded-2xl bg-gradient-to-r from-sky-50 to-emerald-50 border border-sky-200 text-xs space-y-1">
              <div className="font-extrabold text-sm text-water-deep">⚡ {simOut.headline}</div>
              <div className="text-slate-700 font-medium">{simOut.detail}</div>
            </div>
          </div>
        </div>

        {/* Right Panel: Parameters, Practical Task & Quiz */}
        {activeModel && (
          <div className="lg:col-span-3 space-y-4">
            <div className="aqua-card p-4 space-y-3 text-xs">
              <h2 className="font-extrabold text-sm text-water-deep flex items-center gap-1.5">
                <Sliders className="w-4 h-4 text-water-bright" />
                <span>Điều chỉnh thông số thí nghiệm</span>
              </h2>
              {(activeModel.parameters || []).map((p: any) => (
                <div key={p.key}>
                  <div className="flex justify-between font-bold mb-1">
                    <span>{isVi ? p.vi : p.en}</span>
                    <span className="text-water-bright">{params[p.key] ?? p.default}</span>
                  </div>
                  <input
                    type="range"
                    min={p.min}
                    max={p.max}
                    step={p.step}
                    value={params[p.key] ?? p.default}
                    onChange={(e) => setParams((prev) => ({ ...prev, [p.key]: Number(e.target.value) }))}
                    className="w-full accent-water-bright"
                  />
                </div>
              ))}

              <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-[11px] text-amber-900">
                <strong>Ghi chú khoa học:</strong> {isVi ? activeModel.scientific_note_vi : activeModel.scientific_note_en}
              </div>
            </div>

            <div className="aqua-card p-4 space-y-3 text-xs">
              <h3 className="font-extrabold text-sm text-water-green">🎯 Nhiệm vụ thực hành & Câu hỏi đánh giá</h3>
              <p className="p-2.5 rounded-xl bg-emerald-50/70 border border-emerald-100 text-slate-700">
                {isVi ? activeModel.practical_task_vi : activeModel.practical_task_en}
              </p>

              {(activeModel.quiz || []).map((q: any, qIdx: number) => (
                <div key={qIdx} className="space-y-1.5 pt-1">
                  <div className="font-bold text-water-ink">
                    Câu {qIdx + 1}: {isVi ? q.q_vi : q.q_en}
                  </div>
                  {(q.options || []).map((opt: string, oIdx: number) => (
                    <label
                      key={oIdx}
                      className={`flex items-center gap-2 p-2 rounded-xl border cursor-pointer ${
                        quizAnswers[qIdx] === oIdx
                          ? 'bg-sky-50 border-water-bright font-bold'
                          : 'border-slate-200 hover:bg-slate-50'
                      }`}
                    >
                      <input
                        type="radio"
                        name={`q_${qIdx}`}
                        checked={quizAnswers[qIdx] === oIdx}
                        onChange={() => setQuizAnswers((prev) => ({ ...prev, [qIdx]: oIdx }))}
                      />
                      <span>{opt}</span>
                    </label>
                  ))}
                </div>
              ))}

              {statusMsg && (
                <div className="p-2.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 font-bold flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4 shrink-0" />
                  <span>{statusMsg}</span>
                </div>
              )}

              <button
                type="button"
                onClick={handleSaveAndGrade}
                className="w-full py-2.5 rounded-xl bg-gradient-to-r from-water-green to-water-teal text-white font-extrabold shadow-sm"
              >
                Lưu kết quả học tập & Nộp bài
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
