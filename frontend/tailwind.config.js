/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#081229",
          900: "#0F1E40",
          800: "#1E3A8A",
        },
        electric: {
          600: "#1D4ED8",
          500: "#2563EB",
          400: "#3B82F6",
        },
        qcyan: {
          600: "#0891B2",
          500: "#06B6D4",
          400: "#22D3EE",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "Segoe UI", "Roboto", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
    },
  },
  plugins: [],
};
