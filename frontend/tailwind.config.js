

/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      fontFamily: {
        mono: ["JetBrains Mono", "Fira Code", "ui-monospace", "monospace"],
      },
      colors: {
        neon: {
          blue: "#38bdf8",
          emerald: "#34d399",
          amber: "#fbbf24",
          rose: "#fb7185",
          violet: "#a78bfa",
        },
      },
      boxShadow: {
        glow: "0 0 20px -2px rgba(56, 189, 248, 0.35)",
        "glow-emerald": "0 0 20px -2px rgba(52, 211, 153, 0.35)",
        "glow-rose": "0 0 20px -2px rgba(251, 113, 133, 0.35)",
      },
      keyframes: {
        pulseglow: {
          "0%, 100%": { opacity: "1" },
          "50%": { opacity: "0.55" },
        },
      },
      animation: {
        pulseglow: "pulseglow 1.8s ease-in-out infinite",
      },
    },
  },
  plugins: [],
};

