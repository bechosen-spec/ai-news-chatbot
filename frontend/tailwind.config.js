/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        ink: "#12211b",
        paper: "#f7f4ed",
        emerald: { 950: "#052e24" },
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui"],
        editorial: ["Georgia", "Cambria", "serif"],
      },
    },
  },
  plugins: [],
};
