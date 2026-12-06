/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./src/**/*.{ts,tsx,js,jsx}", "./systems/**/ui/**/*.{ts,tsx,js,jsx}"],
  theme: {
    extend: {
      colors: {
        tealBrand: "#0D9488",
        paperStock: "#F5F2EB",
        inkBlack: "#111111",
      },
      fontFamily: {
        display: ['"Inter"', '"Helvetica Neue"', "Arial", "sans-serif"],
        mono: ['"JetBrains Mono"', '"Courier New"', "monospace"],
      },
    },
  },
  plugins: [],
};

