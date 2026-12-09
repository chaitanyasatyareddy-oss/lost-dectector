import React, { createContext, useContext, useEffect, useState } from 'react';

export type LanguageCode = 'en' | 'es' | 'hi';

const TRANSLATIONS: Record<LanguageCode, Record<string, string>> = {
  en: {
    tagline: 'Lost Something? Let AI Find It!',
    dashboard: 'Dashboard',
    browse: 'Browse Items',
    reportLost: 'Report Lost',
    reportFound: 'Report Found',
    matches: 'AI Matches',
    verification: 'Verification',
    recovery: 'Recovery',
    notifications: 'Notifications',
    agents: 'AI Agents',
    campusMap: 'Campus Map',
    admin: 'Admin',
  },
  es: {
    tagline: '¿Perdiste algo? ¡Deja que la IA lo encuentre!',
    dashboard: 'Panel',
    browse: 'Explorar',
    reportLost: 'Reportar Perdido',
    reportFound: 'Reportar Encontrado',
    matches: 'Coincidencias IA',
    verification: 'Verificación',
    recovery: 'Recuperación',
    notifications: 'Notificaciones',
    agents: 'Agentes IA',
    campusMap: 'Mapa del Campus',
    admin: 'Admin',
  },
  hi: {
    tagline: 'कुछ खो गया? AI को इसे खोजने दें!',
    dashboard: 'डैशबोर्ड',
    browse: 'वस्तुएँ देखें',
    reportLost: 'खोया रिपोर्ट करें',
    reportFound: 'मिला रिपोर्ट करें',
    matches: 'AI मिलान',
    verification: 'सत्यापन',
    recovery: 'रिकवरी',
    notifications: 'सूचनाएं',
    agents: 'AI एजेंट',
    campusMap: 'कैंपस मैप',
    admin: 'एडमिन',
  },
};

interface ThemeContextValue {
  dark: boolean;
  toggleDark: () => void;
  lang: LanguageCode;
  setLang: (lang: LanguageCode) => void;
  t: (key: string) => string;
}

const ThemeContext = createContext<ThemeContextValue | undefined>(undefined);

export const ThemeProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [dark, setDark] = useState(() => localStorage.getItem('lfd_theme') !== 'light');
  const [lang, setLang] = useState<LanguageCode>(() => (localStorage.getItem('lfd_lang') as LanguageCode) || 'en');

  useEffect(() => {
    const root = document.documentElement;
    if (dark) {
      root.classList.add('dark');
      localStorage.setItem('lfd_theme', 'dark');
    } else {
      root.classList.remove('dark');
      localStorage.setItem('lfd_theme', 'light');
    }
  }, [dark]);

  const changeLang = (next: LanguageCode) => {
    setLang(next);
    localStorage.setItem('lfd_lang', next);
  };

  const t = (key: string) => TRANSLATIONS[lang]?.[key] || TRANSLATIONS.en[key] || key;

  return (
    <ThemeContext.Provider value={{ dark, toggleDark: () => setDark((d) => !d), lang, setLang: changeLang, t }}>
      {children}
    </ThemeContext.Provider>
  );
};

export function useTheme(): ThemeContextValue {
  const ctx = useContext(ThemeContext);
  if (!ctx) throw new Error('useTheme must be used within ThemeProvider');
  return ctx;
}
