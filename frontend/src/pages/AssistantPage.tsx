import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Bot, BookOpen, Mic, MicOff, Send, Sparkles } from 'lucide-react';
import { SpeakButton } from '../hooks/useVoiceReader';
import { apiFetch } from '../services/api';

export const AssistantPage: React.FC = () => {
  const { i18n } = useTranslation();
  const isVi = i18n.language !== 'en';

  const [messages, setMessages] = useState<Array<{ role: 'user' | 'assistant'; text: string; engine?: string; citations?: string[] }>>([
    {
      role: 'assistant',
      text: isVi
        ? 'Xin chào! Mình là **WATER ASSISTANT** – Trợ lý khoa học STEM bảo vệ nguồn nước. Mình tra cứu từ Kho học liệu đã được giáo viên kiểm duyệt, giải thích song ngữ Việt – Anh về độ pH, sai số màu ΔE 2000, hướng dẫn mô hình 3D và gợi ý cách viết báo cáo thí nghiệm KHKT.'
        : 'Hello! I am **WATER ASSISTANT** – your bilingual STEM water science mentor. Ask me about pH colorimetry, CIEDE2000 (ΔE00), 3D STEM simulations, or writing scientific experiment reports.',
      engine: 'Kho tri thức RAG Giáo viên kiểm duyệt',
    },
  ]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [listening, setListening] = useState(false);
  const [resources, setResources] = useState<any[]>([]);
  const [latestScanId, setLatestScanId] = useState<number | null>(null);

  useEffect(() => {
    apiFetch('/api/assistant/resources')
      .then((r) => setResources(r.resources || []))
      .catch(() => {});
    apiFetch('/api/water-ai/history')
      .then((r) => {
        if (r.results?.length) setLatestScanId(r.results[0].id);
      })
      .catch(() => {});
  }, []);

  const sendQuestion = async (qText?: string) => {
    const q = (qText ?? input).trim();
    if (!q) return;
    setMessages((prev) => [...prev, { role: 'user', text: q }]);
    if (!qText) setInput('');
    setBusy(true);
    try {
      const res = await apiFetch('/api/assistant/chat', {
        method: 'POST',
        body: JSON.stringify({
          question: q,
          lang: isVi ? 'vi' : 'en',
          scan_result_id: latestScanId || undefined,
        }),
      });
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: res.answer,
          engine: res.source_engine,
          citations: res.citations,
        },
      ]);
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', text: err.message || 'Không thể kết nối trợ lý.' },
      ]);
    } finally {
      setBusy(false);
    }
  };

  // Opt-in Speech-to-Text (ONLY records after explicit user click, zero voice cloning)
  const toggleMic = () => {
    const SpeechRec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRec) {
      alert('Trình duyệt hiện tại chưa bật Web Speech Recognition. Em hãy nhập câu hỏi trực tiếp nhé!');
      return;
    }
    if (listening) {
      setListening(false);
      return;
    }
    const rec = new SpeechRec();
    rec.lang = isVi ? 'vi-VN' : 'en-US';
    rec.interimResults = false;
    rec.onstart = () => setListening(true);
    rec.onend = () => setListening(false);
    rec.onerror = () => setListening(false);
    rec.onresult = (ev: any) => {
      const transcript = ev.results?.[0]?.[0]?.transcript || '';
      if (transcript) setInput(transcript);
    };
    rec.start();
  };

  const quickPrompts = isVi
    ? [
        'Giải thích kết quả nhận diện giấy chỉ thị pH và chỉ số ΔE 2000 vừa đo',
        'Vì sao pH = 7 vẫn chưa đủ kết luận nước uống được trực tiếp?',
        'Gợi ý 3 ý tưởng dự án STEM bảo vệ nguồn nước cho học sinh THCS',
        'Hướng dẫn cấu trúc viết báo cáo thí nghiệm nghiên cứu khoa học kỹ thuật',
        'Công thức tính lượng nước mưa thu gom trên mái trường học',
      ]
    : [
        'Explain my latest pH strip result and CIEDE2000 ΔE00 score',
        'Why is pH = 7 alone NOT enough to declare water safe to drink?',
        'Suggest 3 practical middle-school STEM water conservation projects',
        'How to structure a student STEM water research experiment report?',
      ];

  return (
    <div className="max-w-[1440px] mx-auto px-4 py-6 grid grid-cols-1 lg:grid-cols-12 gap-6">
      {/* Left Chat Area */}
      <div className="lg:col-span-8 aqua-card p-5 flex flex-col h-[680px]">
        <div className="flex items-center justify-between pb-3 border-b border-sky-100">
          <div className="flex items-center gap-2.5">
            <div className="w-10 h-10 rounded-2xl bg-gradient-to-br from-water-deep to-water-bright text-white flex items-center justify-center">
              <Bot className="w-6 h-6" />
            </div>
            <div>
              <h1 className="font-extrabold text-base text-water-deep">
                WATER ASSISTANT – Trợ lý Nghiên cứu Khoa học & STEM Song ngữ
              </h1>
              <p className="text-[11px] text-slate-500">
                Ưu tiên RAG Học liệu kiểm duyệt · Không truyền dữ liệu cá nhân · Không tự bịa số liệu hóa học
              </p>
            </div>
          </div>
        </div>

        {/* Quick Prompts */}
        <div className="flex flex-wrap gap-1.5 py-3 border-b border-slate-100">
          {quickPrompts.map((qp, i) => (
            <button
              key={i}
              type="button"
              onClick={() => sendQuestion(qp)}
              className="px-2.5 py-1 rounded-xl bg-sky-50 hover:bg-sky-100 text-water-deep text-[11px] font-semibold border border-sky-200 transition inline-flex items-center gap-1"
            >
              <Sparkles className="w-3 h-3 text-water-bright" />
              {qp}
            </button>
          ))}
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto py-4 space-y-3 pr-1">
          {messages.map((m, idx) => (
            <div
              key={idx}
              className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              <div
                className={`max-w-[86%] rounded-2xl p-3.5 text-xs sm:text-sm space-y-2 ${
                  m.role === 'user'
                    ? 'bg-water-deep text-white'
                    : 'bg-sky-50/80 border border-sky-100 text-water-ink'
                }`}
              >
                <div className="whitespace-pre-line leading-relaxed">{m.text}</div>
                {m.role === 'assistant' && (
                  <div className="pt-2 border-t border-sky-200/60 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
                    <span>🔎 Nguồn: {m.engine}</span>
                    <SpeakButton text={m.text.replace(/\*\*/g, '')} />
                  </div>
                )}
              </div>
            </div>
          ))}
          {busy && (
            <div className="text-xs text-water-bright font-bold px-2">
              Đang truy xuất kho học liệu RAG kiểm duyệt...
            </div>
          )}
        </div>

        {/* Input + Opt-in Microphone */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendQuestion();
          }}
          className="pt-3 border-t border-sky-100 flex items-center gap-2"
        >
          <button
            type="button"
            onClick={toggleMic}
            className={`p-2.5 rounded-xl border transition ${
              listening
                ? 'bg-rose-500 text-white border-rose-500 animate-pulse'
                : 'bg-sky-50 text-water-deep border-sky-200 hover:bg-sky-100'
            }`}
            title="Nhấn để hỏi bằng giọng nói (tiếng Việt / tiếng Anh)"
          >
            {listening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
          </button>
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={
              isVi
                ? 'Đặt câu hỏi về độ pH, chất chỉ thị, mô hình 3D hoặc cách viết báo cáo STEM...'
                : 'Ask about pH colorimetry, 3D STEM models, or experiment reports...'
            }
            className="flex-1 px-4 py-2.5 rounded-xl border border-slate-200 text-xs sm:text-sm focus:outline-none focus:border-water-bright"
          />
          <button
            type="submit"
            disabled={busy}
            className="px-4 py-2.5 rounded-xl bg-gradient-to-r from-water-deep to-water-bright text-white font-bold text-xs sm:text-sm inline-flex items-center gap-1.5"
          >
            <Send className="w-4 h-4" />
            <span>{isVi ? 'Gửi' : 'Ask'}</span>
          </button>
        </form>
      </div>

      {/* Right: Vetted Bilingual Knowledge Base */}
      <div className="lg:col-span-4 aqua-card p-5 space-y-3 max-h-[680px] overflow-y-auto">
        <h2 className="font-extrabold text-sm text-water-deep flex items-center gap-2">
          <BookOpen className="w-4 h-4 text-water-green" />
          <span>Kho học liệu STEM Giáo viên kiểm duyệt ({resources.length})</span>
        </h2>
        {resources.map((r) => (
          <div key={r.id} className="p-3.5 rounded-2xl bg-sky-50/60 border border-sky-100 text-xs space-y-1.5">
            <div className="font-extrabold text-water-deep">{isVi ? r.title_vi : r.title_en}</div>
            <p className="text-slate-600 leading-relaxed line-clamp-4">
              {isVi ? r.content_vi : r.content_en}
            </p>
            <SpeakButton text={isVi ? `${r.title_vi}. ${r.content_vi}` : `${r.title_en}. ${r.content_en}`} />
          </div>
        ))}
      </div>
    </div>
  );
};
