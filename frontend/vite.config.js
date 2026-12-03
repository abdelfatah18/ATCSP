import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

// All /api calls go to Django. Using a proxy keeps the browser on ONE
// origin, so the session cookie and CSRF token just work (no CORS setup).
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  const backend = env.VITE_BACKEND_URL || "http://127.0.0.1:8000";

  return {
    plugins: [react()],
    server: {
      port: 5173,
      proxy: { "/api": { target: backend, changeOrigin: true } },
    },
  };
});
