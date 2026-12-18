/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        navy: {
          900: '#0B132B',
          800: '#1C2541',
          700: '#233256',
          600: '#3A506B',
        },
        risk: {
          low: '#10B981',    // Emerald Green
          medium: '#F59E0B', // Amber
          high: '#EF4444',   // Red
        }
      }
    },
  },
  plugins: [],
}
