/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#15332f",
          900: "#1d403b",
          800: "#2e5550",
        },
        brand: {
          50: "#edf8f5",
          100: "#d6eee7",
          500: "#16856f",
          600: "#116b5a",
          700: "#0d5547",
        },
      },
      boxShadow: {
        card: "0 2px 12px rgba(24, 39, 75, 0.045)",
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};
