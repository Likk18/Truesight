/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        background: "hsl(var(--background))",
        card: "hsl(var(--card))",
        "surface-muted": "hsl(var(--surface-muted))",
        foreground: "hsl(var(--foreground))",
        "muted-foreground": "hsl(var(--muted-foreground))",
        primary: {
          DEFAULT: "hsl(var(--primary))",
          foreground: "hsl(var(--primary-foreground))",
        },
        voice: "hsl(var(--voice))",
        evidence: "hsl(var(--evidence))",
        success: "hsl(var(--success))",
        warning: "hsl(var(--warning))",
        conflict: "hsl(var(--conflict))",
        border: "hsl(var(--border))",
        focus: "hsl(var(--focus))",
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', "Inter", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "SFMono-Regular", "monospace"],
      },
      boxShadow: {
        card: "0 1px 2px 0 hsl(30 15% 15% / 0.05), 0 4px 12px -2px hsl(30 15% 15% / 0.04)",
        elevated: "0 8px 24px -4px hsl(30 15% 15% / 0.08), 0 2px 6px -1px hsl(30 15% 15% / 0.04)",
      },
    },
  },
  plugins: [],
};
