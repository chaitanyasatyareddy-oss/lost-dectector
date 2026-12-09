import React, { createContext, useContext, useEffect, useState } from 'react';
import { api } from '../services/api';
import type { RuntimeStatus, UserProfile } from '../types';

interface AuthContextValue {
  user: UserProfile | null;
  loading: boolean;
  runtime: RuntimeStatus | null;
  login: (email: string, password: string) => Promise<UserProfile>;
  register: (payload: {
    full_name: string;
    email: string;
    password: string;
    phone?: string;
    organization: string;
    student_id?: string;
  }) => Promise<UserProfile>;
  demoLogin: (role: 'student' | 'finder' | 'admin') => Promise<UserProfile>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [runtime, setRuntime] = useState<RuntimeStatus | null>(null);

  const refreshUser = async () => {
    const token = localStorage.getItem('lfd_token');
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const data = await api.get<{ user: UserProfile }>('/api/auth/me');
      setUser(data.user);
    } catch {
      localStorage.removeItem('lfd_token');
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    api
      .get<RuntimeStatus & { status: string }>('/api/health')
      .then((res) => setRuntime(res))
      .catch(() => setRuntime(null));
    refreshUser();
  }, []);

  const login = async (email: string, password: string) => {
    const res = await api.post<{ access_token: string; user: UserProfile }>('/api/auth/login', {
      email,
      password,
    });
    localStorage.setItem('lfd_token', res.access_token);
    setUser(res.user);
    return res.user;
  };

  const register = async (payload: {
    full_name: string;
    email: string;
    password: string;
    phone?: string;
    organization: string;
    student_id?: string;
  }) => {
    const res = await api.post<{ access_token: string; user: UserProfile }>('/api/auth/register', payload);
    localStorage.setItem('lfd_token', res.access_token);
    setUser(res.user);
    return res.user;
  };

  const demoLogin = async (role: 'student' | 'finder' | 'admin') => {
    const res = await api.post<{ access_token: string; user: UserProfile }>(
      `/api/auth/demo-login?role=${role}`
    );
    localStorage.setItem('lfd_token', res.access_token);
    setUser(res.user);
    return res.user;
  };

  const logout = () => {
    localStorage.removeItem('lfd_token');
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, runtime, login, register, demoLogin, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
