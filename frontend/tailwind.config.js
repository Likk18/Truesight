/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        background: "hsl(var(--background))",
        card: "hsl(var(--card))",
        foreground: "hsl(var(--foreground))",
        primary: "hsl(var(--primary))",
        voice: "hsl(var(--voice))",
        evidence: "hsl(var(--evidence))",
        success: "hsl(var(--success))",
        warning: "hsl(var(--warning))",
        conflict: "hsl(var(--conflict))",
      },
    },
  },
  plugins: [],
};
