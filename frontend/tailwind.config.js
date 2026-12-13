/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        bsr: {
          navy: '#0B2244',
          blue: '#164E8A',
          accent: '#D97706',
          surface: '#F4F7FB',
        },
      },
    },
  },
  plugins: [],
}
