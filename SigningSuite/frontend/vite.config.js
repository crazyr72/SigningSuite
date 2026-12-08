import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development the SPA runs on :5173 and proxies /api to the backend on
// :8030. In production Caddy reverse-proxies /api to the same backend, so the
// frontend always calls "/api" and behaves identically in both places.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": "http://localhost:8030",
    },
  },
  build: {
    outDir: "dist",
    assetsDir: "assets",
  },
});