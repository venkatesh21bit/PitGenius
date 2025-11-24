/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Toyota GR Cup Racing Theme
        racing: {
          red: {
            DEFAULT: '#E60000', // Toyota Racing Red
            light: '#FF1A1A',
            dark: '#B30000',
          },
          black: {
            DEFAULT: '#0A0A0A',
            light: '#1A1A1A',
            lighter: '#2A2A2A',
          },
          gray: {
            DEFAULT: '#808080',
            light: '#B3B3B3',
            dark: '#4D4D4D',
          },
          white: {
            DEFAULT: '#FFFFFF',
            off: '#F5F5F5',
          },
          green: {
            DEFAULT: '#00FF00',
            dark: '#00CC00',
          },
          yellow: {
            DEFAULT: '#FFD700',
            dark: '#FFA500',
          },
          blue: {
            DEFAULT: '#0066FF',
            light: '#3385FF',
          },
        },
      },
      fontFamily: {
        racing: ['Rajdhani', 'Orbitron', 'sans-serif'],
        mono: ['Roboto Mono', 'monospace'],
      },
      boxShadow: {
        'racing': '0 0 20px rgba(230, 0, 0, 0.5)',
        'racing-lg': '0 0 40px rgba(230, 0, 0, 0.7)',
        'glow': '0 0 15px rgba(255, 255, 255, 0.3)',
      },
      backgroundImage: {
        'carbon-fiber': "url('data:image/svg+xml,%3Csvg width=\"20\" height=\"20\" viewBox=\"0 0 20 20\" xmlns=\"http://www.w3.org/2000/svg\"%3E%3Cpath d=\"M0 0h20v20H0z\" fill=\"%231a1a1a\"/%3E%3Cpath d=\"M10 0L0 10l10 10 10-10z\" fill=\"%230a0a0a\" fill-opacity=\".5\"/%3E%3C/svg%3E')",
        'checkered-flag': "url('data:image/svg+xml,%3Csvg width=\"40\" height=\"40\" viewBox=\"0 0 40 40\" xmlns=\"http://www.w3.org/2000/svg\"%3E%3Crect width=\"20\" height=\"20\" fill=\"%23ffffff\"/%3E%3Crect x=\"20\" y=\"20\" width=\"20\" height=\"20\" fill=\"%23ffffff\"/%3E%3Crect x=\"20\" width=\"20\" height=\"20\" fill=\"%230a0a0a\"/%3E%3Crect y=\"20\" width=\"20\" height=\"20\" fill=\"%230a0a0a\"/%3E%3C/svg%3E')",
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'spin-slow': 'spin 3s linear infinite',
        'blink': 'blink 1s step-end infinite',
      },
      keyframes: {
        blink: {
          '0%, 50%': { opacity: '1' },
          '51%, 100%': { opacity: '0.3' },
        },
      },
    },
  },
  plugins: [],
}
