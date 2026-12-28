import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // simulation.html lives in public/ and loads three.js from a CDN import map.
  // Without this, Vite's dependency scanner finds that file, treats
  // "three/addons/..." as npm imports it must resolve, and refuses to start.
  // public/ is served verbatim, so the scanner has no business reading it.
  optimizeDeps: { entries: ["index.html"] },
  server: {
    port: 5173,
    // The API runs separately; proxying keeps the frontend origin-clean.
    // Port 8000 is a common default and is often already taken, so allow an
    // override: NANOTHERAPY_API_PORT=8010 npm run dev
    proxy: {
      "/api": {
        target: `http://127.0.0.1:${process.env.NANOTHERAPY_API_PORT ?? 8000}`,
        changeOrigin: true,
      },
    },
  },
  test: { environment: "jsdom", globals: true, setupFiles: "./src/test-setup.ts" },
});
