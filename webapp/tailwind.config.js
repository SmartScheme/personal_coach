/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        background: '#090d16',
        card: '#0f172a',
        emerald: {
          500: '#10b981',
          400: '#34d399',
        }
      }
    },
  },
  plugins: [],
}
