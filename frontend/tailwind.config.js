/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        water: {
          deep: '#0756A5',
          bright: '#009FE3',
          green: '#22A447',
          teal: '#0DA6A6',
          bg: '#EFFAFF',
          ink: '#10284E',
          warn: '#F59E0B',
          danger: '#DC2626',
        },
      },
      fontFamily: {
        sans: ['"Be Vietnam Pro"', 'Inter', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        aqua: '0 10px 30px -8px rgba(7, 86, 165, 0.14)',
        card: '0 6px 20px -6px rgba(16, 40, 78, 0.09)',
      },
    },
  },
  plugins: [],
};
