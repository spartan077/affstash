import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#eff6ff',      // Very light blue
          100: '#dbeafe',     // Light blue
          200: '#bfdbfe',     // Medium light blue
          300: '#93c5fd',     // Medium blue
          400: '#60a5fa',     // Medium dark blue
          500: '#3b82f6',     // Blue 500 - Primary action color
          600: '#2563eb',     // Dark blue 600
          700: '#1d4ed8',     // Dark blue 700
          800: '#1e40af',     // Dark blue 800
          900: '#1e3a8a',     // Dark blue 900
          950: '#172554',     // Very dark blue
        },
        secondary: {
          50: '#fdf4ff',
          100: '#fae8ff',
          200: '#f5d0fe',
          300: '#f0abfc',
          400: '#e879f9',
          500: '#d946ef',     // Purple 500
          600: '#c026d3',
          700: '#a21caf',
          800: '#86198f',
          900: '#701a75',
        },
        success: {
          light: '#86efac',
          DEFAULT: '#22c55e',
          dark: '#16a34a',
        },
        warning: {
          light: '#fcd34d',
          DEFAULT: '#f59e0b',
          dark: '#d97706',
        },
        danger: {
          light: '#fca5a5',
          DEFAULT: '#ef4444',
          dark: '#dc2626',
        },
      },
    },
  },
  plugins: [],
};
export default config;
