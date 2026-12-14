import React, { Suspense, useRef, useState } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { Html, OrbitControls, useGLTF } from '@react-three/drei';
import * as THREE from 'three';
import { Award, BookOpen, Droplets, FlaskConical, Globe2, Leaf, Lightbulb, Lock, CheckCircle2, Square, Volume2 } from 'lucide-react';
import { VISEME_LABELS_VI, VietnameseViseme, useSyncedSpeechPlayer } from './vietnameseVisemes';

const SpinningGlbAsset: React.FC<{
  url: string;
  isSpeaking?: boolean;
  viseme?: VietnameseViseme;
  mouthOpenness?: number;
}> = ({ url, isSpeaking = false, viseme = 'REST', mouthOpenness = 0 }) => {
  const gltf = useGLTF(url);
  const groupRef = useRef<THREE.Group | null>(null);
  const isMascot = url.includes('cva_bot_');

  useFrame((state, delta) => {
    if (!groupRef.current) return;
    if (isSpeaking && isMascot) {
      // Face camera & nod/gesture dynamically with live Vietnamese speech envelope!
      groupRef.current.rotation.y = THREE.MathUtils.lerp(
        groupRef.current.rotation.y,
        Math.sin(state.clock.elapsedTime * 2.4) * 0.22,
        0.15
      );
      groupRef.current.position.y = -0.35 + mouthOpenness * 0.08;
      groupRef.current.rotation.x = -mouthOpenness * 0.1;
    } else {
      groupRef.current.rotation.y += delta * 0.85;
      groupRef.current.position.y = -0.35;
      groupRef.current.rotation.x = 0;
    }
  });

  // Procedural 3D Viseme Mouth Aperture projected on 3D Mascot face while speaking
  const mouthScaleX =
    viseme === 'SPREAD_EI'
      ? 1.45
      : viseme === 'PUCKER_U'
      ? 0.55
      : viseme === 'ROUND_O'
      ? 0.85
      : 1.15;
  const mouthScaleY =
    viseme === 'MBP' || viseme === 'REST'
      ? 0.14
      : Math.max(0.25, 0.35 + mouthOpenness * 1.1);

  return (
    <group ref={groupRef} position={[0, -0.35, 0]}>
      <primitive object={gltf.scene.clone(true)} />
      {isMascot && isSpeaking && (
        <mesh position={[0, 0.52, 0.46]} scale={[0.14 * mouthScaleX, 0.09 * mouthScaleY, 0.04]}>
          <sphereGeometry args={[1, 20, 16]} />
          <meshStandardMaterial color="#450A0A" roughness={0.35} emissive="#FB7185" emissiveIntensity={0.25} />
        </mesh>
      )}
    </group>
  );
};

const BADGE_ICON_MAP: Record<string, any> = {
  cva_explorer: BookOpen,
  cva_water_hero: Droplets,
  cva_young_scientist: FlaskConical,
  cva_green_warrior: Leaf,
  cva_stem_innovator: Lightbulb,
  cva_life_ambassador: Globe2,
};

export const Badge3dShowcase: React.FC<{ badges: any[]; show3dCanvas?: boolean }> = ({
  badges,
  show3dCanvas = true,
}) => {
  const [selectedModel, setSelectedModel] = useState<{
    title: string;
    subtitle: string;
    glb_url: string;
    color: string;
  }>({
    title: badges[0]?.name_vi || 'Nhà khám phá',
    subtitle: badges[0]?.description_vi || 'Huy hiệu GLB 3D lục giác',
    glb_url: badges[0]?.glb_url || '/models/badge_01_explorer.glb',
    color: badges[0]?.color_hex || '#1D4ED8',
  });

  const earnedCount = badges.filter((b) => b.earned).length;
  const mascot3dSpeech = useSyncedSpeechPlayer();
  const isMascotSelected = selectedModel.glb_url.includes('cva_bot_');
  const isNamMascot = selectedModel.glb_url.includes('cva_bot_nam');

  return (
    <div className="aqua-card p-5 space-y-4 border-2 border-amber-200/80">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Award className="w-5 h-5 text-amber-500" />
          <h2 className="font-extrabold text-base text-water-deep">
            Bộ sưu tập 6 Huy hiệu Danh hiệu 3D ({earnedCount}/{badges.length || 6})
          </h2>
        </div>
        <div className="flex items-center gap-1.5 text-[11px] font-bold">
          <button
            type="button"
            onClick={() =>
              setSelectedModel({
                title: 'CVA Bot Nam 3D – Nhà khám phá',
                subtitle: 'Mô hình nhân vật đồng hành 3D (.glb) dựng từ Blender 5.2',
                glb_url: '/models/cva_bot_nam.glb',
                color: '#0284C7',
              })
            }
            className="px-2.5 py-1 rounded-xl bg-sky-50 text-water-deep border border-sky-200 hover:bg-sky-100"
          >
            🤖 Xem CVA Bot Nam 3D
          </button>
          <button
            type="button"
            onClick={() =>
              setSelectedModel({
                title: 'CVA Bot Nữ 3D – Nhà khoa học nhí',
                subtitle: 'Mô hình nhân vật đồng hành 3D (.glb) dựng từ Blender 5.2',
                glb_url: '/models/cva_bot_nu.glb',
                color: '#7C3AED',
              })
            }
            className="px-2.5 py-1 rounded-xl bg-purple-50 text-purple-800 border border-purple-200 hover:bg-purple-100"
          >
            🧬 Xem CVA Bot Nữ 3D
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 items-center">
        {/* 6 Hexagonal Ribboned Badges Grid matching F:\STEM\HOA HOA sketch */}
        <div className={show3dCanvas ? 'lg:col-span-7 grid grid-cols-3 sm:grid-cols-6 lg:grid-cols-3 gap-3' : 'lg:col-span-12 grid grid-cols-3 sm:grid-cols-6 gap-3'}>
          {badges.map((b) => {
            const Icon = BADGE_ICON_MAP[b.code] || Award;
            const isSelected = selectedModel.glb_url === b.glb_url;
            return (
              <button
                key={b.code}
                type="button"
                onClick={() =>
                  setSelectedModel({
                    title: `${b.name_vi} (${b.name_en})`,
                    subtitle: b.description_vi,
                    glb_url: b.glb_url,
                    color: b.color_hex,
                  })
                }
                className={`group relative p-3 rounded-2xl border-2 transition flex flex-col items-center text-center ${
                  isSelected
                    ? 'bg-amber-50/70 border-amber-400 shadow-md scale-[1.02]'
                    : b.earned
                    ? 'bg-white border-emerald-200 hover:border-sky-300'
                    : 'bg-slate-50/80 border-slate-200 opacity-85 hover:opacity-100'
                }`}
              >
                <span className="absolute top-2 right-2">
                  {b.earned ? (
                    <CheckCircle2 className="w-4 h-4 text-emerald-500" />
                  ) : (
                    <Lock className="w-3.5 h-3.5 text-slate-400" />
                  )}
                </span>

                {/* Hexagonal Ribboned SVG + Emblem */}
                <div className="relative w-16 h-20 flex items-center justify-center">
                  <svg viewBox="0 0 100 120" className="w-full h-full drop-shadow">
                    {/* Ribbons */}
                    <polygon points="28,78 44,78 36,115 20,108" fill={b.color_hex} opacity="0.75" />
                    <polygon points="56,78 72,78 80,108 64,115" fill={b.color_hex} opacity="0.75" />
                    {/* Outer Hexagon */}
                    <polygon
                      points="50,4 90,26 90,72 50,94 10,72 10,26"
                      fill={b.color_hex}
                      stroke="#FFFFFF"
                      strokeWidth="3"
                    />
                    {/* Inner Rim */}
                    <polygon
                      points="50,13 81,31 81,67 50,85 19,67 19,31"
                      fill="none"
                      stroke="rgba(255,255,255,0.75)"
                      strokeWidth="2"
                    />
                  </svg>
                  <Icon className="w-7 h-7 text-white absolute top-5 drop-shadow" />
                </div>

                <div className="font-extrabold text-xs text-water-ink leading-tight mt-1">{b.name_vi}</div>
                <div className="text-[10px] text-slate-500 font-medium">{b.name_en}</div>
              </button>
            );
          })}
        </div>

        {/* Interactive 360° WebGL GLB 3D Badge & Mascot Stage */}
        {show3dCanvas && (
          <div className="lg:col-span-5 rounded-2xl overflow-hidden border border-sky-200 bg-gradient-to-b from-sky-100 via-white to-amber-50/50">
            <div className="h-56 relative">
              <Canvas camera={{ position: [0, 0.7, 3.1], fov: 42 }}>
                <ambientLight intensity={0.95} />
                <directionalLight position={[4, 6, 5]} intensity={1.45} />
                <directionalLight position={[-3, 2, -3]} intensity={0.55} color="#38BDF8" />
                <Suspense
                  fallback={
                    <Html center>
                      <span className="text-xs font-bold text-water-deep bg-white px-3 py-1 rounded-full shadow">
                        Đang tải GLB 3D...
                      </span>
                    </Html>
                  }
                >
                  <SpinningGlbAsset
                    url={selectedModel.glb_url}
                    isSpeaking={mascot3dSpeech.lipSync.isPlaying}
                    viseme={mascot3dSpeech.lipSync.viseme}
                    mouthOpenness={mascot3dSpeech.lipSync.mouthOpenness}
                  />
                </Suspense>
                <OrbitControls enableZoom={true} minDistance={1.8} maxDistance={5.5} />
              </Canvas>
              <span className="absolute top-2 left-2 px-2.5 py-0.5 rounded-full bg-white/90 text-[10px] font-extrabold text-water-deep border border-sky-200">
                🧊 Blender GLB 3D · Kéo chuột xoay 360°
              </span>
              {isMascotSelected && mascot3dSpeech.lipSync.isPlaying && (
                <span className="absolute top-2 right-2 px-2.5 py-0.5 rounded-full bg-slate-900/90 text-amber-300 text-[10px] font-extrabold">
                  🎙️ {VISEME_LABELS_VI[mascot3dSpeech.lipSync.viseme]}
                </span>
              )}
            </div>
            <div className="p-3 bg-white border-t border-sky-100 text-xs flex items-center justify-between gap-2">
              <div>
                <div className="font-extrabold text-water-deep">{selectedModel.title}</div>
                <p className="text-[11px] text-slate-600 mt-0.5">{selectedModel.subtitle}</p>
              </div>
              {isMascotSelected && (
                <button
                  type="button"
                  onClick={() => {
                    if (mascot3dSpeech.lipSync.isPlaying) {
                      mascot3dSpeech.stopSynced();
                    } else {
                      mascot3dSpeech.speakSynced({
                        text: isNamMascot
                          ? 'Xin chào các bạn! Mình là CVA Bot Nam ba đê, người bạn khám phá thực địa và bảo vệ nguồn nước sạch cùng bạn!'
                          : 'Xin chào các bạn! Mình là CVA Bot Nữ ba đê, nhà khoa học nhí đồng hành cùng bạn trong phòng thí nghiệm nước và sinh học!',
                        voice: isNamMascot ? 'Minh Đức' : 'Mai Anh',
                        lang: 'vi',
                      });
                    }
                  }}
                  className={`shrink-0 px-3 py-1.5 rounded-xl font-extrabold text-[11px] inline-flex items-center gap-1 ${
                    mascot3dSpeech.lipSync.isPlaying
                      ? 'bg-rose-600 text-white'
                      : 'bg-water-bright hover:bg-sky-600 text-white'
                  }`}
                >
                  {mascot3dSpeech.lipSync.isPlaying ? <Square className="w-3 h-3" /> : <Volume2 className="w-3.5 h-3.5" />}
                  <span>{mascot3dSpeech.lipSync.isPlaying ? 'Dừng' : 'Nghe Bot 3D nói'}</span>
                </button>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
