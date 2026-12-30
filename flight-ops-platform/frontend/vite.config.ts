import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
// FRONTEND_PORT / API_URL cho phép chạy song song với bản khác trên cùng máy (mặc định 5173 -> 8000).
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { port: Number(process.env.FRONTEND_PORT ?? 5173), proxy: { "/api": process.env.API_URL ?? "http://127.0.0.1:8000" } },
});
