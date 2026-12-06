import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The browser only ever calls TRACE's own backend under /api.
// In development, Vite forwards /api to the FastAPI server on port 8000.
const backend = { "/api": { target: "http://127.0.0.1:8000", changeOrigin: false } };

export default defineConfig({
  plugins: [react()],
  server: { port: 5173, strictPort: true, proxy: backend },
  preview: { port: 4173, strictPort: true, proxy: backend },
  build: { outDir: "dist", emptyOutDir: true, sourcemap: false },
});
