/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          950: '#050816',
          900: '#0A1128',
          800: '#0F1B3D',
          700: '#162756',
        },
        electric: {
          500: '#2563EB',
          400: '#3B82F6',
          600: '#1D4ED8',
        },
        detective: {
          purple: '#7C3AED',
          violet: '#8B5CF6',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
