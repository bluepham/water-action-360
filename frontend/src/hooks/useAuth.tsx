import React, { createContext, useContext, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { apiFetch, getAuthToken, setAuthToken, syncOfflineActivityDrafts } from '../services/api';

export interface PassportBadge {
  id: number;
  code: string;
  name_vi: string;
  name_en: string;
  description_vi: string;
  description_en: string;
  icon_shape: string;
  color_hex: string;
  earned_at?: string;
}

export interface UserPassport {
  passport_code: string;
  total_green_points: number;
  level_vi: string;
  level_en: string;
  next_level_vi: string;
  next_level_en: string;
  next_min_points: number;
  progress_pct: number;
  completed_activities_count: number;
  streak_days: number;
  verified_water_saved_liters: number;
  challenge_days_completed: number;
  badges: PassportBadge[];
  certificates: Array<{ verify_code: string; title_vi: string; title_en: string; issued_at: string }>;
}

export interface AuthUser {
  id: number;
  username: string;
  full_name: string;
  role: 'student' | 'teacher' | 'admin';
  avatar_url?: string | null;
  preferred_lang: string;
  preferred_voice: string;
  class_name: string;
  grade_level: string;
  school_name: string;
  province: string;
  passport: UserPassport;
  unread_notifications: number;
}

interface AuthContextValue {
  user: AuthUser | null;
  loading: boolean;
  authModalOpen: boolean;
  authModalDefaultTab: 'login' | 'register';
  openAuthModal: (tab?: 'login' | 'register') => void;
  closeAuthModal: () => void;
  login: (username: string, password: string) => Promise<void>;
  registerStudent: (payload: Record<string, any>) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [authModalOpen, setAuthModalOpen] = useState<boolean>(false);
  const [authModalDefaultTab, setAuthModalDefaultTab] = useState<'login' | 'register'>('login');
  const { i18n } = useTranslation();

  const refreshUser = async () => {
    const token = getAuthToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const data = await apiFetch<{ user: AuthUser }>('/api/auth/me');
      setUser(data.user);
      if (data.user.preferred_lang && data.user.preferred_lang !== i18n.language) {
        i18n.changeLanguage(data.user.preferred_lang);
      }
      await syncOfflineActivityDrafts();
    } catch {
      setAuthToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUser();
    const onOnline = () => {
      syncOfflineActivityDrafts().then((n) => {
        if (n > 0) refreshUser();
      });
    };
    window.addEventListener('online', onOnline);
    return () => window.removeEventListener('online', onOnline);
  }, []);

  const login = async (username: string, password: string) => {
    const res = await apiFetch<{ access_token: string; user: AuthUser }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
    setAuthToken(res.access_token);
    setUser(res.user);
    setAuthModalOpen(false);
  };

  const registerStudent = async (payload: Record<string, any>) => {
    const res = await apiFetch<{ access_token: string; user: AuthUser }>('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    setAuthToken(res.access_token);
    setUser(res.user);
    setAuthModalOpen(false);
  };

  const logout = () => {
    setAuthToken(null);
    setUser(null);
  };

  const openAuthModal = (tab: 'login' | 'register' = 'login') => {
    setAuthModalDefaultTab(tab);
    setAuthModalOpen(true);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        authModalOpen,
        authModalDefaultTab,
        openAuthModal,
        closeAuthModal: () => setAuthModalOpen(false),
        login,
        registerStudent,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
