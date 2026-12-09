import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv, type ProxyOptions } from "vite";
import { fileURLToPath } from "node:url";

export default defineConfig(({ mode }) => {
const fileEnv = loadEnv(mode, fileURLToPath(new URL("../..", import.meta.url)), "");
const apiTarget = process.env["API_PROXY_TARGET"] ?? fileEnv["API_PROXY_TARGET"] ?? "http://127.0.0.1:3001";
const apiProxy: Record<string, ProxyOptions> = {
  "/api": {
    target: apiTarget,
    changeOrigin: false,
  },
};

return {
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      "@demo/ui": fileURLToPath(new URL("../../packages/ui/src", import.meta.url)),
    },
  },
  server: { proxy: apiProxy },
  preview: { proxy: apiProxy },
};
});
