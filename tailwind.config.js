/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        // --- Base surfaces (near-black, faint cyan tint -- a "scanner" dark, not pure neutral) ---
        background: "#0A0C10",
        surface: "#10141B",
        "surface-raised": "#161B24",
        border: "#1F2530",

        // --- Text ---
        "text-primary": "#E7EAF0",
        "text-muted": "#8B93A1",
        "text-faint": "#5B6472",

        // --- Signal gradient accent (used sparingly: CTAs, score rings, active states) ---
        "signal-cyan": "#22D3EE",
        "signal-violet": "#8B5CF6",

        // --- Semantic score bands ---
        success: "#34D399",
        warning: "#FBBF24",
        danger: "#F87171",
      },
      fontFamily: {
        display: ["Space Grotesk", "sans-serif"],
        body: ["Inter", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
      },
      backgroundImage: {
        "signal-gradient": "linear-gradient(135deg, #22D3EE 0%, #8B5CF6 100%)",
        "signal-gradient-soft": "linear-gradient(135deg, rgba(34,211,238,0.12) 0%, rgba(139,92,246,0.12) 100%)",
      },
      keyframes: {
        scanline: {
          "0%": { transform: "translateY(-100%)", opacity: "0" },
          "10%": { opacity: "1" },
          "90%": { opacity: "1" },
          "100%": { transform: "translateY(100%)", opacity: "0" },
        },
        "fade-in-up": {
          "0%": { opacity: "0", transform: "translateY(8px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        "pulse-glow": {
          "0%, 100%": { opacity: "0.5" },
          "50%": { opacity: "1" },
        },
      },
      animation: {
        scanline: "scanline 2.2s ease-in-out infinite",
        "fade-in-up": "fade-in-up 0.4s ease-out forwards",
        "pulse-glow": "pulse-glow 2.5s ease-in-out infinite",
      },
      boxShadow: {
        glow: "0 0 24px rgba(34, 211, 238, 0.15)",
      },
    },
  },
  plugins: [],
};
