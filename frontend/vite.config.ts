import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: { "/api": "http://127.0.0.1:8000" },
    // the builder imports the option catalog from backend/app/seed, one source for both sides
    fs: { allow: [".."] },
  },
  build: {
    rollupOptions: {
      output: {
        // three.js is heavy, keep it in its own chunk so pages without 3d load fast
        manualChunks: { three: ["three", "@react-three/fiber", "@react-three/drei"] },
      },
    },
  },
});
