/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        cream: '#FAF7F2',
        parchment: '#F2ECE1',
        ink: '#1E1916',
        muted: '#6B6056',
        terracotta: '#C84B24',
        'terracotta-dark': '#A63A19',
        cardamom: '#1E6F4B',
        saffron: '#C48A1A',
      },
      fontFamily: {
        display: ['"Fraunces"', 'Georgia', 'serif'],
        sans: ['"Plus Jakarta Sans"', 'system-ui', '-apple-system', 'sans-serif'],
      },
      boxShadow: {
        editorial: '0 10px 30px -12px rgba(30, 25, 22, 0.10)',
        card: '0 4px 18px -6px rgba(30, 25, 22, 0.08)',
      },
    },
  },
  plugins: [],
};
