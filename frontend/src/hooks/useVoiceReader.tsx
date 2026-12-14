import React, { createContext, useContext, useEffect, useRef, useState } from 'react';
import { Volume2, Square, Pause, Play, Download, RotateCcw } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { apiFetch } from '../services/api';

export interface VerifiedVoice {
  id: string;
  name: string;
  region: 'north' | 'central' | 'south' | 'english';
  gender: 'male' | 'female';
  lang: 'vi' | 'en';
  group_vi: string;
  group_en: string;
  verified_in_model: boolean;
  engine: string;
}

interface VoiceContextValue {
  voices: VerifiedVoice[];
  vieneuOnline: boolean;
  voiceEnabled: boolean;
  setVoiceEnabled: (v: boolean) => void;
  selectedVoice: string;
  setSelectedVoice: (v: string) => void;
  speed: number;
  setSpeed: (s: number) => void;
  volume: number;
  setVolume: (v: number) => void;
  isSpeaking: boolean;
  isPaused: boolean;
  lastText: string;
  lastAudioUrl: string | null;
  speak: (text: string, overrideLang?: 'vi' | 'en') => Promise<void>;
  pause: () => void;
  resume: () => void;
  stop: () => void;
  replay: () => void;
}

const VoiceContext = createContext<VoiceContextValue | undefined>(undefined);

export const VoiceReaderProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { i18n } = useTranslation();
  const [voices, setVoices] = useState<VerifiedVoice[]>([]);
  const [vieneuOnline, setVieneuOnline] = useState<boolean>(false);
  const [voiceEnabled, setVoiceEnabled] = useState<boolean>(true);
  const [selectedVoice, setSelectedVoice] = useState<string>('Mai Anh');
  const [speed, setSpeed] = useState<number>(1.0);
  const [volume, setVolume] = useState<number>(1.0);
  const [isSpeaking, setIsSpeaking] = useState<boolean>(false);
  const [isPaused, setIsPaused] = useState<boolean>(false);
  const [lastText, setLastText] = useState<string>('');
  const [lastAudioUrl, setLastAudioUrl] = useState<string | null>(null);

  const audioRef = useRef<HTMLAudioElement | null>(null);

  useEffect(() => {
    apiFetch<{ vieneu_online: boolean; data: VerifiedVoice[]; default_voice: string }>('/api/tts/voices')
      .then((res) => {
        setVoices(res.data || []);
        setVieneuOnline(Boolean(res.vieneu_online));
      })
      .catch(() => {
        setVoices([
          {
            id: 'Mai Anh',
            name: 'Mai Anh',
            region: 'north',
            gender: 'female',
            lang: 'vi',
            group_vi: 'Giọng nữ miền Bắc (Mặc định)',
            group_en: 'Northern Vietnamese Female',
            verified_in_model: false,
            engine: 'Fallback',
          },
          {
            id: 'en-US-AriaNeural',
            name: 'Aria (English)',
            region: 'english',
            gender: 'female',
            lang: 'en',
            group_vi: 'Giọng tiếng Anh',
            group_en: 'English Female',
            verified_in_model: true,
            engine: 'Neural English',
          },
        ]);
      });
  }, []);

  // Automatically sync voice language when user switches VI <-> EN
  useEffect(() => {
    if (i18n.language === 'en' && !selectedVoice.startsWith('en-')) {
      setSelectedVoice('en-US-AriaNeural');
    } else if (i18n.language === 'vi' && selectedVoice.startsWith('en-')) {
      setSelectedVoice('Mai Anh');
    }
  }, [i18n.language]);

  const stop = () => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
    }
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setIsSpeaking(false);
    setIsPaused(false);
  };

  const speak = async (text: string, overrideLang?: 'vi' | 'en') => {
    const clean = text.trim();
    if (!clean) return;
    stop();
    setLastText(clean);

    const lang = overrideLang || (i18n.language === 'en' ? 'en' : 'vi');
    const targetVoice =
      lang === 'en' && !selectedVoice.startsWith('en-')
        ? 'en-US-AriaNeural'
        : lang === 'vi' && selectedVoice.startsWith('en-')
        ? 'Mai Anh'
        : selectedVoice;

    try {
      setIsSpeaking(true);
      const resp = await fetch('/v1/audio/speech', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          model: 'vieneu-v3-turbo',
          input: clean,
          voice: targetVoice,
          lang,
          speed,
        }),
      });
      if (!resp.ok) throw new Error('TTS HTTP failure');
      const blob = await resp.blob();
      if (lastAudioUrl) URL.revokeObjectURL(lastAudioUrl);
      const blobUrl = URL.createObjectURL(blob);
      setLastAudioUrl(blobUrl);

      const audio = new Audio(blobUrl);
      audio.volume = volume;
      audio.playbackRate = speed;
      audioRef.current = audio;
      audio.onended = () => {
        setIsSpeaking(false);
        setIsPaused(false);
      };
      audio.onerror = () => {
        setIsSpeaking(false);
        setIsPaused(false);
      };
      await audio.play();
    } catch {
      // Browser Web Speech fallback if server TTS unavailable
      if ('speechSynthesis' in window) {
        const utter = new SpeechSynthesisUtterance(clean);
        utter.lang = lang === 'en' ? 'en-US' : 'vi-VN';
        utter.rate = speed;
        utter.volume = volume;
        utter.onend = () => setIsSpeaking(false);
        utter.onerror = () => setIsSpeaking(false);
        window.speechSynthesis.speak(utter);
      } else {
        setIsSpeaking(false);
      }
    }
  };

  const pause = () => {
    if (audioRef.current && !audioRef.current.paused) {
      audioRef.current.pause();
      setIsPaused(true);
    } else if ('speechSynthesis' in window && window.speechSynthesis.speaking) {
      window.speechSynthesis.pause();
      setIsPaused(true);
    }
  };

  const resume = () => {
    if (audioRef.current && audioRef.current.paused) {
      audioRef.current.play();
      setIsPaused(false);
    } else if ('speechSynthesis' in window && window.speechSynthesis.paused) {
      window.speechSynthesis.resume();
      setIsPaused(false);
    }
  };

  const replay = () => {
    if (lastText) speak(lastText);
  };

  return (
    <VoiceContext.Provider
      value={{
        voices,
        vieneuOnline,
        voiceEnabled,
        setVoiceEnabled: (v) => {
          if (!v) stop();
          setVoiceEnabled(v);
        },
        selectedVoice,
        setSelectedVoice,
        speed,
        setSpeed,
        volume,
        setVolume,
        isSpeaking,
        isPaused,
        lastText,
        lastAudioUrl,
        speak,
        pause,
        resume,
        stop,
        replay,
      }}
    >
      {children}
    </VoiceContext.Provider>
  );
};

export function useVoiceReader(): VoiceContextValue {
  const ctx = useContext(VoiceContext);
  if (!ctx) throw new Error('useVoiceReader must be used within VoiceReaderProvider');
  return ctx;
}

export const SpeakButton: React.FC<{ text: string; label?: string; className?: string }> = ({
  text,
  label,
  className = '',
}) => {
  const { voiceEnabled, speak, stop, isSpeaking } = useVoiceReader();
  const { t } = useTranslation();

  if (!voiceEnabled) return null;

  return (
    <button
      type="button"
      onClick={() => (isSpeaking ? stop() : speak(text))}
      className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-semibold transition-all bg-water-bg hover:bg-sky-100 text-water-deep border border-sky-200 ${className}`}
      title={t('common.listen')}
    >
      {isSpeaking ? <Square className="w-3.5 h-3.5 text-water-danger" /> : <Volume2 className="w-3.5 h-3.5 text-water-bright" />}
      <span>{label || t('common.listen')}</span>
    </button>
  );
};

export const FloatingAudioDock: React.FC = () => {
  const { isSpeaking, isPaused, pause, resume, stop, replay, lastAudioUrl, selectedVoice, speed, setSpeed, volume, setVolume } =
    useVoiceReader();

  if (!isSpeaking && !lastAudioUrl) return null;

  return (
    <div className="fixed bottom-4 right-4 z-50 bg-white/95 backdrop-blur-md border border-sky-200 shadow-aqua rounded-2xl px-3.5 py-2.5 flex items-center gap-2.5 text-xs text-water-ink">
      <span className="font-bold text-water-deep px-2 py-0.5 rounded-full bg-sky-50 border border-sky-100">
        🎙️ {selectedVoice}
      </span>
      {isSpeaking && !isPaused ? (
        <button onClick={pause} className="p-1.5 rounded-lg bg-amber-50 text-amber-700 hover:bg-amber-100" title="Tạm dừng">
          <Pause className="w-3.5 h-3.5" />
        </button>
      ) : (
        <button onClick={isPaused ? resume : replay} className="p-1.5 rounded-lg bg-emerald-50 text-emerald-700 hover:bg-emerald-100" title="Phát">
          <Play className="w-3.5 h-3.5" />
        </button>
      )}
      <button onClick={stop} className="p-1.5 rounded-lg bg-rose-50 text-rose-700 hover:bg-rose-100" title="Dừng đọc">
        <Square className="w-3.5 h-3.5" />
      </button>
      <button onClick={replay} className="p-1.5 rounded-lg bg-sky-50 text-sky-700 hover:bg-sky-100" title="Đọc lại">
        <RotateCcw className="w-3.5 h-3.5" />
      </button>
      <select
        value={speed}
        onChange={(e) => setSpeed(Number(e.target.value))}
        className="border border-slate-200 rounded-md px-1.5 py-0.5 text-[11px] bg-white"
        title="Tốc độ đọc"
      >
        <option value={0.85}>0.85x</option>
        <option value={1.0}>1.0x</option>
        <option value={1.15}>1.15x</option>
        <option value={1.25}>1.25x</option>
      </select>
      <input
        type="range"
        min={0.2}
        max={1}
        step={0.1}
        value={volume}
        onChange={(e) => setVolume(Number(e.target.value))}
        className="w-14 accent-water-bright"
        title="Âm lượng"
      />
      {lastAudioUrl && (
        <a
          href={lastAudioUrl}
          download="water_action_360_speech.wav"
          className="p-1.5 rounded-lg bg-slate-100 text-slate-700 hover:bg-slate-200"
          title="Tải tệp âm thanh"
        >
          <Download className="w-3.5 h-3.5" />
        </a>
      )}
    </div>
  );
};
