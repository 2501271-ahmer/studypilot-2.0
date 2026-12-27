/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: "class",
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#051f40",
          900: "#062853",
          800: "#073267",
          700: "#0b3f7e",
          600: "#1d65c1",
        },
      },
    },
  },
  plugins: [],
};
