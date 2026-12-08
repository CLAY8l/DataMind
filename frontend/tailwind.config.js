/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#10172b",
          900: "#151e35",
          800: "#202d4d",
        },
        brand: {
          50: "#eff6ff",
          100: "#dbeafe",
          500: "#4b7df8",
          600: "#3465e8",
          700: "#2852c7",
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
