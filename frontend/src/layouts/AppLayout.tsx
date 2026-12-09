import React, { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  Activity,
  Bell,
  CheckCircle2,
  Compass,
  Cpu,
  LayoutDashboard,
  LogOut,
  Map as MapIcon,
  Menu,
  Moon,
  PlusCircle,
  Search,
  Shield,
  ShieldCheck,
  Sparkles,
  Sun,
  User,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useTheme, type LanguageCode } from '../context/ThemeContext';
import { api } from '../services/api';
import { Logo } from '../components/Logo';

export const AppLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, runtime, demoLogin, logout } = useAuth();
  const { dark, toggleDark, lang, setLang, t } = useTheme();
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    if (!user) {
      setUnreadCount(0);
      return;
    }
    api
      .get<{ unread_count: number }>('/api/notifications')
      .then((res) => setUnreadCount(res.unread_count || 0))
      .catch(() => {});
  }, [user, location.pathname]);

  const navItems = [
    { to: '/dashboard', label: t('dashboard'), icon: LayoutDashboard, auth: true },
    { to: '/browse', label: t('browse'), icon: Search, auth: false },
    { to: '/report-lost', label: t('reportLost'), icon: PlusCircle, auth: true },
    { to: '/report-found', label: t('reportFound'), icon: Compass, auth: true },
    { to: '/matches', label: t('matches'), icon: Sparkles, auth: true },
    { to: '/verification', label: t('verification'), icon: ShieldCheck, auth: true },
    { to: '/recovery', label: t('recovery'), icon: CheckCircle2, auth: true },
    { to: '/notifications', label: t('notifications'), icon: Bell, auth: true, badge: unreadCount },
    { to: '/agents', label: t('agents'), icon: Cpu, auth: false },
    { to: '/campus-map', label: t('campusMap'), icon: MapIcon, auth: false },
  ];

  if (user?.role === 'admin') {
    navItems.push({ to: '/admin', label: t('admin'), icon: Shield, auth: true });
  }

  const handleQuickDemoSwitch = async (role: 'student' | 'finder' | 'admin') => {
    await demoLogin(role);
    navigate(role === 'admin' ? '/admin' : '/dashboard');
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 dark:bg-[#050816] dark:text-slate-100">
      {/* Demo / Runtime Mode Banner */}
      {runtime && runtime.mode === 'demo_local' && (
        <div className="border-b border-blue-500/20 bg-gradient-to-r from-[#0A1128] via-[#13224A] to-[#281554] px-4 py-1.5 text-xs text-slate-200">
          <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <span className="inline-flex items-center gap-1 rounded-full bg-purple-500/20 px-2 py-0.5 text-[11px] font-semibold text-purple-200 border border-purple-400/30">
                <Activity className="h-3 w-3" /> DEMO &amp; LOCAL FULL-STACK MODE
              </span>
              <span className="text-slate-300">
                Running with local SQLite + Pillow CV heuristics
                {!runtime.gemini_configured && ' (Set GEMINI_API_KEY & Supabase keys in .env for cloud mode)'}.
              </span>
            </div>
            <div className="flex items-center gap-1.5">
              <span className="text-slate-400">Quick Demo Switch:</span>
              <button
                onClick={() => handleQuickDemoSwitch('student')}
                className="rounded bg-white/10 px-2 py-0.5 hover:bg-white/20 transition"
              >
                Student (Owner)
              </button>
              <button
                onClick={() => handleQuickDemoSwitch('finder')}
                className="rounded bg-white/10 px-2 py-0.5 hover:bg-white/20 transition"
              >
                Finder
              </button>
              <button
                onClick={() => handleQuickDemoSwitch('admin')}
                className="rounded bg-purple-500/30 px-2 py-0.5 hover:bg-purple-500/50 transition"
              >
                Admin
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="flex">
        {/* Desktop Sidebar */}
        <aside className="sticky top-0 hidden h-screen w-64 shrink-0 flex-col border-r border-slate-200/80 bg-white/95 px-4 py-5 dark:border-slate-800/80 dark:bg-[#080E23] lg:flex">
          <Link to="/" className="mb-6 px-2">
            <Logo />
          </Link>

          <nav className="flex-1 space-y-1 overflow-y-auto">
            {navItems
              .filter((item) => !item.auth || user)
              .map((item) => {
                const active = location.pathname === item.to || location.pathname.startsWith(`${item.to}/`);
                const Icon = item.icon;
                return (
                  <Link
                    key={item.to}
                    to={item.to}
                    className={`flex items-center justify-between rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                      active
                        ? 'bg-gradient-to-r from-blue-600 to-purple-600 text-white shadow-md shadow-blue-600/20'
                        : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-300 dark:hover:bg-slate-800/70 dark:hover:text-white'
                    }`}
                  >
                    <span className="flex items-center gap-2.5">
                      <Icon className="h-4 w-4" />
                      {item.label}
                    </span>
                    {item.badge ? (
                      <span className="rounded-full bg-rose-500 px-1.5 py-0.5 text-[10px] font-bold text-white">
                        {item.badge}
                      </span>
                    ) : null}
                  </Link>
                );
              })}
          </nav>

          <div className="mt-4 border-t border-slate-200 pt-4 dark:border-slate-800">
            {user ? (
              <div className="space-y-2">
                <Link
                  to="/profile"
                  className="flex items-center gap-2.5 rounded-xl p-2 hover:bg-slate-100 dark:hover:bg-slate-800"
                >
                  <div className="flex h-8 w-8 items-center justify-center rounded-full bg-blue-600/15 text-blue-600 dark:text-blue-400">
                    <User className="h-4 w-4" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="truncate text-xs font-semibold text-slate-900 dark:text-white">{user.full_name}</div>
                    <div className="truncate text-[11px] uppercase text-purple-600 dark:text-purple-400">{user.role}</div>
                  </div>
                </Link>
                <button
                  onClick={() => {
                    logout();
                    navigate('/');
                  }}
                  className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-xs font-medium text-rose-600 hover:bg-rose-50 dark:text-rose-400 dark:hover:bg-rose-950/30"
                >
                  <LogOut className="h-4 w-4" /> Sign Out
                </button>
              </div>
            ) : (
              <div className="flex flex-col gap-2">
                <Link
                  to="/login"
                  className="rounded-xl bg-blue-600 px-4 py-2 text-center text-sm font-semibold text-white hover:bg-blue-700"
                >
                  Sign In
                </Link>
                <Link
                  to="/signup"
                  className="rounded-xl border border-slate-300 px-4 py-2 text-center text-sm font-semibold text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                >
                  Create Account
                </Link>
              </div>
            )}
          </div>
        </aside>

        {/* Main Content */}
        <div className="flex min-w-0 flex-1 flex-col">
          {/* Topbar */}
          <header className="sticky top-0 z-30 flex items-center justify-between border-b border-slate-200/80 bg-white/85 px-4 py-3 backdrop-blur-md dark:border-slate-800/80 dark:bg-[#050816]/85 lg:px-8">
            <div className="flex items-center gap-3">
              <button
                onClick={() => setMobileOpen(true)}
                className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800 lg:hidden"
                aria-label="Open menu"
              >
                <Menu className="h-5 w-5" />
              </button>
              <div className="lg:hidden">
                <Link to="/">
                  <Logo compact />
                </Link>
              </div>
              <div className="hidden text-xs font-medium text-slate-500 dark:text-slate-400 sm:block">
                {t('tagline')}
              </div>
            </div>

            <div className="flex items-center gap-2">
              <select
                value={lang}
                onChange={(e) => setLang(e.target.value as LanguageCode)}
                aria-label="Language"
                className="rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-xs font-medium text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
              >
                <option value="en">EN</option>
                <option value="es">ES</option>
                <option value="hi">HI</option>
              </select>

              <button
                onClick={toggleDark}
                aria-label="Toggle color theme"
                className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
              >
                {dark ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4 text-navy-900" />}
              </button>

              {user && (
                <Link
                  to="/notifications"
                  className="relative rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
                  aria-label="Notifications"
                >
                  <Bell className="h-4 w-4" />
                  {unreadCount > 0 && (
                    <span className="absolute -right-1 -top-1 flex h-4 w-4 items-center justify-center rounded-full bg-rose-500 text-[10px] font-bold text-white">
                      {unreadCount}
                    </span>
                  )}
                </Link>
              )}
            </div>
          </header>

          {/* Mobile Drawer */}
          {mobileOpen && (
            <div className="fixed inset-0 z-50 flex lg:hidden">
              <div className="fixed inset-0 bg-black/60" onClick={() => setMobileOpen(false)} />
              <div className="relative z-10 flex w-72 flex-col bg-white p-5 dark:bg-[#080E23]">
                <div className="mb-6 flex items-center justify-between">
                  <Logo />
                  <button onClick={() => setMobileOpen(false)} className="p-1">
                    <X className="h-5 w-5" />
                  </button>
                </div>
                <nav className="flex-1 space-y-1 overflow-y-auto">
                  {navItems
                    .filter((i) => !i.auth || user)
                    .map((item) => {
                      const Icon = item.icon;
                      return (
                        <Link
                          key={item.to}
                          to={item.to}
                          onClick={() => setMobileOpen(false)}
                          className="flex items-center justify-between rounded-xl px-3 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-slate-800"
                        >
                          <span className="flex items-center gap-2.5">
                            <Icon className="h-4 w-4" />
                            {item.label}
                          </span>
                          {item.badge ? (
                            <span className="rounded-full bg-rose-500 px-2 py-0.5 text-[10px] font-bold text-white">
                              {item.badge}
                            </span>
                          ) : null}
                        </Link>
                      );
                    })}
                </nav>
              </div>
            </div>
          )}

          <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 lg:px-8">{children}</main>
        </div>
      </div>
    </div>
  );
};
