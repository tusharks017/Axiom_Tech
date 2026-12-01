/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        pharma: {
          50:  '#FFF4F0',
          100: '#FFE4DB',
          200: '#FEC8B6',
          300: '#FCA386',
          400: '#FA7952',
          500: '#F95738',
          600: '#E54425',
          700: '#C43419',
          800: '#9F2B16',
          900: '#822717',
        },
        canvas: '#F7F7F5',
        ink: '#141413',
      },
    },
  },
  plugins: [],
}
