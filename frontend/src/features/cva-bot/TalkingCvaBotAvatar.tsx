import React, { useEffect, useState } from 'react';
import { VISEME_LABELS_VI, VietnameseViseme } from './vietnameseVisemes';

export interface TalkingCvaBotAvatarProps {
  role: 'nam' | 'nu';
  isSpeaking: boolean;
  viseme: VietnameseViseme;
  mouthOpenness: number; // 0..1
  rmsVolume?: number;    // 0..1
  size?: 'sm' | 'md' | 'lg';
  flipHorizontal?: boolean;
  showVisemeBadge?: boolean;
  className?: string;
}

/**
 * Rigged 2.5D Pixar-Style Animated CVA Bot Nam & CVA Bot Nữ Character Component
 * Renders all 8 Vietnamese phonetic mouth visemes (REST, MBP, FV, WIDE_A, ROUND_O, PUCKER_U, SPREAD_EI, DENTAL)
 * synchronized at 60 FPS with live audio amplitude, natural eye blinking, expressive eyebrows,
 * headphone LED equalizers, and animated gesturing arms.
 */
export const TalkingCvaBotAvatar: React.FC<TalkingCvaBotAvatarProps> = ({
  role,
  isSpeaking,
  viseme,
  mouthOpenness,
  rmsVolume = 0,
  size = 'lg',
  flipHorizontal = false,
  showVisemeBadge = false,
  className = '',
}) => {
  const [blinking, setBlinking] = useState(false);
  const [calmPhase, setCalmPhase] = useState(0);

  // Natural asynchronous eye-blink cycle (~every 2.8 - 4.5s)
  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>;
    const scheduleBlink = () => {
      const delay = 2600 + Math.random() * 2000;
      timer = setTimeout(() => {
        setBlinking(true);
        setTimeout(() => {
          setBlinking(false);
          scheduleBlink();
        }, 130);
      }, delay);
    };
    scheduleBlink();
    return () => clearTimeout(timer);
  }, []);

  // Calm, graceful 2.8-second breathing & gesturing sine wave (decoupled from audio spikes so robot NEVER jumps!)
  useEffect(() => {
    let raf = 0;
    const start = performance.now();
    const animateIdle = (now: number) => {
      setCalmPhase(((now - start) / 1000) * 2.25);
      raf = requestAnimationFrame(animateIdle);
    };
    raf = requestAnimationFrame(animateIdle);
    return () => cancelAnimationFrame(raf);
  }, []);

  const open = isSpeaking ? Math.max(0, Math.min(1, mouthOpenness)) : 0;
  const activeViseme: VietnameseViseme = isSpeaking ? viseme : 'REST';

  const dims =
    size === 'sm'
      ? 'w-14 h-14'
      : size === 'md'
      ? 'w-24 h-28'
      : 'w-32 h-36';

  // Rock-steady standing posture: <1px gentle breath, smooth slow hand sway when speaking, zero audio-spike bounce!
  const breathY = Math.sin(calmPhase) * 0.85;
  const browLift =
    activeViseme === 'WIDE_A' || activeViseme === 'ROUND_O'
      ? -1.6
      : isSpeaking
      ? -0.8
      : 0;
  const armWaveDeg = isSpeaking ? -10 + Math.sin(calmPhase * 1.3) * 4.2 : 0;
  const dropletFloatY = Math.sin(calmPhase * 1.15) * 2.0;
  const eqBarH = isSpeaking ? 13 + Math.sin(calmPhase * 2.4) * 3 : 6;

  const isNam = role === 'nam';
  const uid = `cvabot-${role}-${size}`;

  const renderVietnameseVisemeMouth = () => {
    switch (activeViseme) {
      case 'MBP': {
        // M / B / P: Hai môi mím chạm khít nhau, hai bên khóe hơi nhấn nhẹ
        return (
          <g transform="translate(100, 126)">
            <ellipse cx="-16" cy="1" rx="3.2" ry="2.2" fill="#F472B6" opacity="0.45" />
            <ellipse cx="16" cy="1" rx="3.2" ry="2.2" fill="#F472B6" opacity="0.45" />
            <path
              d="M -13 1.5 Q 0 0.2 13 1.5"
              stroke="#0F172A"
              strokeWidth="3.4"
              strokeLinecap="round"
              fill="none"
            />
            <path
              d="M -10 3.2 Q 0 4.4 10 3.2"
              stroke="#0284C7"
              strokeWidth="1.4"
              strokeLinecap="round"
              opacity="0.55"
              fill="none"
            />
          </g>
        );
      }

      case 'FV': {
        // PH / V: Hàm răng cửa trên chạm nhẹ lên môi dưới (Labiodental)
        return (
          <g transform="translate(100, 125)">
            <path
              d="M -13 0 Q 0 -2 13 0 Q 11 7 0 7.5 Q -11 7 -13 0 Z"
              fill="#4C0519"
              stroke="#0F172A"
              strokeWidth="2.2"
            />
            {/* Răng cửa trên đặt lên môi dưới */}
            <path
              d="M -9.5 0.2 L 9.5 0.2 L 8.5 4.6 Q 0 5.4 -8.5 4.6 Z"
              fill="#FFFFFF"
            />
            <line x1="-3.2" y1="0.4" x2="-3.2" y2="4.6" stroke="#CBD5E1" strokeWidth="0.9" />
            <line x1="0" y1="0.4" x2="0" y2="4.8" stroke="#CBD5E1" strokeWidth="0.9" />
            <line x1="3.2" y1="0.4" x2="3.2" y2="4.6" stroke="#CBD5E1" strokeWidth="0.9" />
            {/* Môi dưới ôm vào trong */}
            <path
              d="M -11 5.6 Q 0 8.8 11 5.6"
              stroke="#F43F5E"
              strokeWidth="2.4"
              strokeLinecap="round"
              fill="none"
            />
          </g>
        );
      }

      case 'WIDE_A': {
        // A / Ă / Â: Mở rộng hàm rõ rệt, thấy răng cửa trên, khoang miệng và lưỡi hồng
        const ry = 8.5 + open * 8.5;
        const rx = 14.5 + open * 2.2;
        return (
          <g transform="translate(100, 123)">
            <path
              d={`M ${-rx} 0 Q 0 -3.2 ${rx} 0 C ${rx} ${ry * 1.15}, ${-rx} ${ry * 1.15}, ${-rx} 0 Z`}
              fill="#450A0A"
              stroke="#0F172A"
              strokeWidth="2.4"
            />
            {/* Hàm răng trên */}
            <path
              d={`M ${-rx + 2.5} 0.4 Q 0 -1.6 ${rx - 2.5} 0.4 L ${rx - 4} 4.5 Q 0 5.2 ${-rx + 4} 4.5 Z`}
              fill="#FFFFFF"
            />
            {/* Lưỡi hồng tự nhiên */}
            <ellipse
              cx="0"
              cy={ry * 0.68}
              rx={rx * 0.62}
              ry={Math.max(3.6, ry * 0.34)}
              fill="#FB7185"
            />
          </g>
        );
      }

      case 'ROUND_O': {
        // O / Ô / Ơ: Môi thu tròn hình bầu dục rõ nét
        const rx = 8.8 + open * 2.4;
        const ry = 7.8 + open * 6.4;
        return (
          <g transform="translate(100, 126)">
            <ellipse
              cx="0"
              cy="2"
              rx={rx + 2}
              ry={ry + 1.8}
              fill="#38BDF8"
              opacity="0.35"
            />
            <ellipse
              cx="0"
              cy="2"
              rx={rx}
              ry={ry}
              fill="#450A0A"
              stroke="#0F172A"
              strokeWidth="2.6"
            />
            {/* Răng trên hé nhẹ bên trong khuôn môi O */}
            <path
              d={`M ${-rx * 0.55} ${2 - ry + 2.2} Q 0 ${2 - ry + 3.2} ${rx * 0.55} ${2 - ry + 2.2}`}
              stroke="#FFFFFF"
              strokeWidth="2.4"
              strokeLinecap="round"
            />
            <ellipse
              cx="0"
              cy={2 + ry * 0.48}
              rx={rx * 0.58}
              ry={ry * 0.32}
              fill="#FB7185"
            />
          </g>
        );
      }

      case 'PUCKER_U': {
        // U / Ư / QU / -ông / -ung: Môi chúm tròn nhỏ nhô ra phía trước
        const r = 4.8 + open * 2.6;
        return (
          <g transform="translate(100, 127)">
            {/* Vành môi chúm 3D */}
            <ellipse
              cx="0"
              cy="1"
              rx={r + 3.2}
              ry={r + 2.6}
              fill={isNam ? '#7DD3FC' : '#A5F3FC'}
              stroke="#0284C7"
              strokeWidth="1.4"
            />
            <ellipse
              cx="0"
              cy="1"
              rx={r}
              ry={r * 0.94}
              fill="#3B0712"
              stroke="#0F172A"
              strokeWidth="2.5"
            />
            <ellipse cx="0" cy={1 + r * 0.35} rx={r * 0.5} ry={r * 0.28} fill="#F43F5E" />
          </g>
        );
      }

      case 'SPREAD_EI': {
        // E / Ê / I / Y: Khóe miệng kéo căng ngang sang hai bên, lộ răng sáng
        const rx = 15.8 + open * 1.6;
        const ry = 4.6 + open * 4.4;
        return (
          <g transform="translate(100, 124)">
            <path
              d={`M ${-rx} 1 Q 0 -1.8 ${rx} 1 Q ${rx - 2} ${1 + ry * 1.6} 0 ${1 + ry * 1.65} Q ${-rx + 2} ${1 + ry * 1.6} ${-rx} 1 Z`}
              fill="#450A0A"
              stroke="#0F172A"
              strokeWidth="2.3"
            />
            {/* Dải răng trên sáng rõ khi căng miệng E/Ê/I */}
            <path
              d={`M ${-rx + 2.2} 1.2 Q 0 0 ${rx - 2.2} 1.2 L ${rx - 3.5} 4.6 Q 0 5.1 ${-rx + 3.5} 4.6 Z`}
              fill="#FFFFFF"
            />
            <ellipse cx="0" cy={1 + ry * 1.12} rx={rx * 0.54} ry={Math.max(2.2, ry * 0.38)} fill="#FB7185" />
          </g>
        );
      }

      case 'DENTAL': {
        // Đ / T / N / L / S / X / CH: Hé răng gần nhau, đầu lưỡi nâng sau răng
        const ry = 3.8 + open * 3.4;
        return (
          <g transform="translate(100, 125)">
            <rect
              x="-12.5"
              y="-1"
              width="25"
              height={ry * 2}
              rx={ry}
              fill="#3F0D12"
              stroke="#0F172A"
              strokeWidth="2.2"
            />
            {/* Răng trên */}
            <rect x="-10" y="-0.2" width="20" height="3.1" rx="1.2" fill="#FFFFFF" />
            {/* Đầu lưỡi chạm nhẹ sau răng */}
            <ellipse cx="0" cy={ry * 1.05} rx="6.5" ry="2.2" fill="#FB7185" />
            {/* Răng dưới hé mảnh */}
            <rect x="-8.5" y={ry * 2 - 3.1} width="17" height="2.1" rx="1" fill="#F8FAFC" opacity="0.92" />
          </g>
        );
      }

      case 'REST':
      default: {
        // Trạng thái nghỉ: Mỉm cười thân thiện tự nhiên
        return (
          <g transform="translate(100, 125)">
            <path
              d="M -12.5 0 Q 0 8.5 12.5 0"
              stroke="#0F172A"
              strokeWidth="2.8"
              strokeLinecap="round"
              fill="none"
            />
            <path
              d="M -14.2 -1.2 Q -12.8 0 -11.8 1.5 M 14.2 -1.2 Q 12.8 0 11.8 1.5"
              stroke="#0284C7"
              strokeWidth="1.6"
              strokeLinecap="round"
              fill="none"
            />
          </g>
        );
      }
    }
  };

  return (
    <div className={`relative ${dims} shrink-0 select-none ${className}`}>
      {/* Fixed-position absolute Viseme Indicator Pill (NEVER changes parent width/height or shifts layout!) */}
      {showVisemeBadge && isSpeaking && (
        <div className="absolute -top-5 left-0 z-20 pointer-events-none px-2 py-0.5 rounded-full bg-slate-900/90 text-amber-300 border border-amber-300/60 text-[10px] font-extrabold shadow-md flex items-center gap-1 whitespace-nowrap">
          <span className="inline-block w-1.5 h-1.5 rounded-full bg-emerald-400" />
          <span>{VISEME_LABELS_VI[activeViseme]}</span>
        </div>
      )}

      <div
        className={`w-full h-full relative ${
          isSpeaking ? 'drop-shadow-[0_4px_12px_rgba(14,165,233,0.45)]' : 'drop-shadow-md'
        }`}
        style={{ transform: flipHorizontal ? 'scaleX(-1)' : undefined }}
      >
        <svg viewBox="0 0 200 220" className="w-full h-full overflow-visible">
          <defs>
            {/* Glossy 3D Pixar Water-Drop Head Gradient */}
            <radialGradient id={`${uid}-head`} cx="36%" cy="30%" r="68%">
              <stop offset="0%" stopColor={isNam ? '#E0F2FE' : '#ECFEFF'} />
              <stop offset="35%" stopColor={isNam ? '#38BDF8' : '#22D3EE'} />
              <stop offset="82%" stopColor={isNam ? '#0284C7' : '#0891B2'} />
              <stop offset="100%" stopColor={isNam ? '#0756A5' : '#0E7490'} />
            </radialGradient>

            <linearGradient id={`${uid}-suit`} x1="0%" y1="0%" x2="0%" y2="100%">
              <stop offset="0%" stopColor="#FFFFFF" />
              <stop offset="100%" stopColor={isNam ? '#DBEAFE' : '#FCE7F3'} />
            </linearGradient>

            <radialGradient id={`${uid}-eye`} cx="38%" cy="35%" r="65%">
              <stop offset="0%" stopColor={isNam ? '#38BDF8' : '#A855F7'} />
              <stop offset="65%" stopColor={isNam ? '#0369A1' : '#6D28D9'} />
              <stop offset="100%" stopColor="#0F172A" />
            </radialGradient>
          </defs>

          {/* Calm Steady Pedestal Glow beneath standing character when speaking */}
          {isSpeaking && (
            <ellipse
              cx="100"
              cy="211"
              rx="48"
              ry="7"
              fill={isNam ? '#38BDF8' : '#F472B6'}
              opacity="0.42"
            />
          )}

          {/* TORSO & STEM JACKET (Planted steadily in one spot!) */}
          <g transform="translate(0, 4)">
            {/* Backpack Straps (Nam) */}
            {isNam ? (
              <>
                <rect x="52" y="150" width="14" height="44" rx="7" fill="#FACC15" stroke="#CA8A04" strokeWidth="1.8" />
                <rect x="134" y="150" width="14" height="44" rx="7" fill="#FACC15" stroke="#CA8A04" strokeWidth="1.8" />
              </>
            ) : null}

            {/* Main STEM Lab Coat / Explorer Jacket */}
            <path
              d="M 56 152 Q 100 140 144 152 L 154 206 Q 100 214 46 206 Z"
              fill={`url(#${uid}-suit)`}
              stroke={isNam ? '#0284C7' : '#C084FC'}
              strokeWidth="2.8"
            />
            {/* Jacket Accent Trim */}
            <path
              d="M 88 148 L 100 174 L 112 148"
              fill={isNam ? '#0EA5E9' : '#EC4899'}
              opacity="0.88"
            />
            {/* Eco Water-Leaf Emblem on Chest */}
            <circle cx="100" cy="186" r="11" fill={isNam ? '#E0F2FE' : '#FDF2F8'} stroke="#22C55E" strokeWidth="2" />
            <path d="M 100 179 C 105 184, 105 190, 100 192 C 95 190, 95 184, 100 179 Z" fill="#0EA5E9" />

            {/* Left Resting Arm */}
            <path
              d="M 55 156 Q 36 174 44 196"
              stroke={isNam ? '#38BDF8' : '#22D3EE'}
              strokeWidth="13"
              strokeLinecap="round"
              fill="none"
            />

            {/* Right Graceful Gesturing Arm (smooth slow sine sway, zero jitter!) */}
            <g transform={`translate(144, 160) rotate(${armWaveDeg})`}>
              <path
                d="M 0 0 Q 22 -8 28 -26"
                stroke={isNam ? '#38BDF8' : '#22D3EE'}
                strokeWidth="13"
                strokeLinecap="round"
                fill="none"
              />
              <circle cx="29" cy="-28" r="8.5" fill="#E0F2FE" stroke="#0284C7" strokeWidth="2" />
              {/* CVA Bot Nữ's Calm Floating H2O Droplet */}
              {!isNam && (
                <path
                  d={`M 29 ${-54 + dropletFloatY} C 37 ${-44 + dropletFloatY}, 37 ${-37 + dropletFloatY}, 29 ${-36 + dropletFloatY} C 21 ${-37 + dropletFloatY}, 21 ${-44 + dropletFloatY}, 29 ${-54 + dropletFloatY} Z`}
                  fill="#38BDF8"
                  stroke="#FFFFFF"
                  strokeWidth="1.6"
                />
              )}
            </g>
          </g>

          {/* STEADY WATER-DROP HEAD GROUP (Gentle <1px natural breathing only) */}
          <g transform={`translate(0, ${breathY})`}>
            {/* Headphone Band */}
            <path
              d="M 38 102 C 36 42, 164 42, 162 102"
              fill="none"
              stroke={isNam ? '#E2E8F0' : '#F5D0FE'}
              strokeWidth="7"
              strokeLinecap="round"
            />

            {/* Water-Drop Head Silhouette */}
            <path
              d="M 100 16 C 122 44, 158 72, 158 112 C 158 144, 134 156, 100 156 C 66 156, 42 144, 42 112 C 42 72, 78 44, 100 16 Z"
              fill={`url(#${uid}-head)`}
              stroke="#FFFFFF"
              strokeWidth="2.5"
            />

            {/* 3D Specular Glass Highlight on Droplet Crest */}
            <path
              d="M 92 34 C 75 54, 57 76, 55 100"
              stroke="#FFFFFF"
              strokeWidth="5.5"
              strokeLinecap="round"
              opacity="0.52"
              fill="none"
            />

            {/* Left & Right Headphones with Calm Smooth LED Bars */}
            {[-1, 1].map((side) => {
              const hx = side === -1 ? 36 : 152;
              return (
                <g key={side}>
                  <rect
                    x={hx}
                    y="88"
                    width="13"
                    height="36"
                    rx="6.5"
                    fill="#FFFFFF"
                    stroke={isNam ? '#0284C7' : '#C084FC'}
                    strokeWidth="2.4"
                  />
                  <rect
                    x={hx + 3.5}
                    y={106 - eqBarH / 2}
                    width="6"
                    height={eqBarH}
                    rx="3"
                    fill={isSpeaking ? '#22C55E' : '#38BDF8'}
                  />
                </g>
              );
            })}

            {/* CHARACTER HEADGEAR: Aviator Goggles (CVA Bot Nam) vs Pink Bow + Green Leaf (CVA Bot Nữ) */}
            {isNam ? (
              <g transform="translate(0, -2)">
                {/* Goggle Strap */}
                <path d="M 52 72 Q 100 62 148 72" stroke="#334155" strokeWidth="5" fill="none" />
                {/* Left & Right Aviator Goggle Lenses */}
                <rect x="60" y="54" width="35" height="23" rx="10" fill="#E2E8F0" stroke="#475569" strokeWidth="2.4" />
                <rect x="64" y="58" width="27" height="15" rx="7" fill="#0EA5E9" />
                <path d="M 67 61 L 75 61" stroke="#FFFFFF" strokeWidth="2.2" strokeLinecap="round" />

                <rect x="105" y="54" width="35" height="23" rx="10" fill="#E2E8F0" stroke="#475569" strokeWidth="2.4" />
                <rect x="109" y="58" width="27" height="15" rx="7" fill="#0EA5E9" />
                <path d="M 112 61 L 120 61" stroke="#FFFFFF" strokeWidth="2.2" strokeLinecap="round" />
                {/* Goggle Bridge */}
                <rect x="95" y="62" width="10" height="5" rx="2" fill="#94A3B8" />
              </g>
            ) : (
              <g>
                {/* Cute Pink Ribbon Bow on Crest */}
                <g transform="translate(114, 42) rotate(14)">
                  <path d="M 0 0 C -18 -14, -22 12, 0 4 Z" fill="#F472B6" stroke="#FFFFFF" strokeWidth="1.6" />
                  <path d="M 0 0 C 18 -14, 22 12, 0 4 Z" fill="#F472B6" stroke="#FFFFFF" strokeWidth="1.6" />
                  <circle cx="0" cy="2" r="4.8" fill="#EC4899" stroke="#FFFFFF" strokeWidth="1.4" />
                </g>
                {/* Fresh Green Eco Leaf Hairpin */}
                <path
                  d="M 122 66 C 136 58, 144 70, 130 77 C 122 76, 119 70, 122 66 Z"
                  fill="#22C55E"
                  stroke="#FFFFFF"
                  strokeWidth="1.4"
                />
              </g>
            )}

            {/* Dynamic Eyebrows */}
            <g transform={`translate(0, ${browLift})`}>
              <path
                d="M 64 85 Q 76 80 86 84"
                stroke="#0F172A"
                strokeWidth="2.8"
                strokeLinecap="round"
                fill="none"
              />
              <path
                d="M 114 84 Q 124 80 136 85"
                stroke="#0F172A"
                strokeWidth="2.8"
                strokeLinecap="round"
                fill="none"
              />
            </g>

            {/* Sparkling Eyes with Automatic Natural Blinking */}
            {blinking ? (
              <g>
                <path d="M 63 102 Q 76 108 89 102" stroke="#0F172A" strokeWidth="3.2" strokeLinecap="round" fill="none" />
                <path d="M 111 102 Q 124 108 137 102" stroke="#0F172A" strokeWidth="3.2" strokeLinecap="round" fill="none" />
              </g>
            ) : (
              <g>
                {/* Eyelashes for CVA Bot Nữ */}
                {!isNam && (
                  <>
                    <path d="M 61 95 L 56 91 M 64 91 L 60 86" stroke="#0F172A" strokeWidth="2" strokeLinecap="round" />
                    <path d="M 139 95 L 144 91 M 136 91 L 140 86" stroke="#0F172A" strokeWidth="2" strokeLinecap="round" />
                  </>
                )}
                {/* Left Eye */}
                <ellipse cx="76" cy="102" rx="13.5" ry="14.5" fill="#FFFFFF" stroke="#0F172A" strokeWidth="2" />
                <ellipse cx="77" cy="103" rx="9.5" ry="10.5" fill={`url(#${uid}-eye)`} />
                <circle cx="73.5" cy="98.5" r="3.6" fill="#FFFFFF" />
                <circle cx="80.5" cy="106.5" r="1.7" fill="#FFFFFF" opacity="0.85" />

                {/* Right Eye */}
                <ellipse cx="124" cy="102" rx="13.5" ry="14.5" fill="#FFFFFF" stroke="#0F172A" strokeWidth="2" />
                <ellipse cx="123" cy="103" rx="9.5" ry="10.5" fill={`url(#${uid}-eye)`} />
                <circle cx="119.5" cy="98.5" r="3.6" fill="#FFFFFF" />
                <circle cx="126.5" cy="106.5" r="1.7" fill="#FFFFFF" opacity="0.85" />
              </g>
            )}

            {/* Cute Rosy Cheeks & Little Glossy Nose */}
            <ellipse cx="58" cy="117" rx="7.5" ry="4.2" fill="#FB7185" opacity="0.38" />
            <ellipse cx="142" cy="117" rx="7.5" ry="4.2" fill="#FB7185" opacity="0.38" />
            <ellipse cx="100" cy="114" rx="2.6" ry="1.8" fill="#0369A1" opacity="0.55" />

            {/* LIVE VIETNAMESE 8-VISEME MOUTH */}
            {renderVietnameseVisemeMouth()}
          </g>
        </svg>
      </div>
    </div>
  );
};

/**
 * Word-by-Word Karaoke Highlighted Text Renderer
 * Highlights the exact spoken word in real time as the audio plays!
 */
export const KaraokeHighlightedText: React.FC<{
  text: string;
  activeWordIndex: number;
  isActive: boolean;
  theme?: 'light' | 'dark';
  className?: string;
}> = ({ text, activeWordIndex, isActive, theme = 'light', className = '' }) => {
  const words = text.trim().split(/\s+/).filter(Boolean);
  if (!isActive || activeWordIndex < 0) {
    return <span className={className}>{text}</span>;
  }

  return (
    <span className={className}>
      {words.map((word, idx) => {
        const isCurrent = idx === activeWordIndex;
        const isPast = idx < activeWordIndex;
        const highlightCls = isCurrent
          ? theme === 'dark'
            ? 'bg-amber-300 text-slate-950 px-1 py-0.5 rounded-md font-extrabold shadow-sm transition-colors'
            : 'bg-amber-300/95 text-water-ink px-1 py-0.5 rounded-md font-extrabold shadow-sm ring-1 ring-amber-400 transition-colors'
          : isPast
          ? theme === 'dark'
            ? 'text-cyan-200'
            : 'text-water-deep'
          : '';
        return (
          <React.Fragment key={idx}>
            <span className={highlightCls}>{word}</span>
            {idx < words.length - 1 ? ' ' : ''}
          </React.Fragment>
        );
      })}
    </span>
  );
};
