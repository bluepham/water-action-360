import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider } from './hooks/useAuth';
import { FloatingAudioDock, VoiceReaderProvider } from './hooks/useVoiceReader';
import { HeaderNav } from './components/HeaderNav';
import { AuthModal } from './features/authentication/AuthModal';
import { HomePage } from './pages/HomePage';

const GreenMapPage = lazy(() => import('./features/green-map/GreenMapPage').then((m) => ({ default: m.GreenMapPage })));
const GreenActionsPage = lazy(() => import('./features/green-actions/GreenActionsPage').then((m) => ({ default: m.GreenActionsPage })));
const CommunityPage = lazy(() => import('./features/community/CommunityPage').then((m) => ({ default: m.CommunityPage })));
const ChallengesPage = lazy(() => import('./features/challenges/ChallengesPage').then((m) => ({ default: m.ChallengesPage })));
const WaterBankPage = lazy(() => import('./features/water-bank/WaterBankPage').then((m) => ({ default: m.WaterBankPage })));
const Stem3dPage = lazy(() => import('./features/stem-3d/Stem3dPage').then((m) => ({ default: m.Stem3dPage })));
const WaterAiLabPage = lazy(() => import('./features/water-ai-scan/WaterAiLabPage').then((m) => ({ default: m.WaterAiLabPage })));
const CvaBotAdventurePage = lazy(() => import('./features/cva-bot/CvaBotAdventurePage').then((m) => ({ default: m.CvaBotAdventurePage })));
const AssistantPage = lazy(() => import('./pages/AssistantPage').then((m) => ({ default: m.AssistantPage })));
const AdminPage = lazy(() => import('./features/administration/AdminPage').then((m) => ({ default: m.AdminPage })));

const queryClient = new QueryClient();

export const App: React.FC = () => {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <VoiceReaderProvider>
          <BrowserRouter>
            <div className="min-h-screen flex flex-col bg-water-bg text-water-ink">
              <HeaderNav />
              <main className="flex-1">
                <Suspense
                  fallback={
                    <div className="py-16 text-center text-xs font-bold text-water-deep">
                      Đang tải phân hệ STEM...
                    </div>
                  }
                >
                  <Routes>
                    <Route path="/" element={<HomePage />} />
                    <Route path="/green-map" element={<GreenMapPage />} />
                    <Route path="/green-actions" element={<GreenActionsPage />} />
                    <Route path="/community" element={<CommunityPage />} />
                    <Route path="/challenges" element={<ChallengesPage />} />
                    <Route path="/water-bank" element={<WaterBankPage />} />
                    <Route path="/stem-3d" element={<Stem3dPage />} />
                    <Route path="/water-ai-lab" element={<WaterAiLabPage />} />
                    <Route path="/cva-bot" element={<CvaBotAdventurePage />} />
                    <Route path="/ai-assistant" element={<AssistantPage />} />
                    <Route path="/admin" element={<AdminPage />} />
                  </Routes>
                </Suspense>
              </main>
              <footer className="bg-white border-t border-sky-100 py-5 mt-10 text-xs text-slate-500">
                <div className="max-w-[1440px] mx-auto px-4 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <strong className="text-water-deep">WATER ACTION 360</strong> – Hành động thật · Kết nối thật · Thay đổi thật.
                  </div>
                  <div>
                    Dữ liệu bản đồ © OpenStreetMap contributors · Giọng nói pnnbao97/VieNeu-TTS · Xử lý ảnh OpenCV CIEDE2000
                  </div>
                </div>
              </footer>
              <AuthModal />
              <FloatingAudioDock />
            </div>
          </BrowserRouter>
        </VoiceReaderProvider>
      </AuthProvider>
    </QueryClientProvider>
  );
};

export default App;
