import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { fileURLToPath } from "node:url";

// The Python API is intentionally loopback-only and rejects foreign origins.
const localApi = {
  target: "http://127.0.0.1:8765",
  changeOrigin: true,
  rewrite: (path: string) => path.replace(/^\/api/, ""),
  configure: (proxy: import("vite").HttpProxy.ProxyServer) => {
    proxy.on("proxyReq", (request) => {
      request.setHeader("Origin", "http://127.0.0.1:8765");
    });
  },
};

export default defineConfig({
  plugins: [react()],
  build: {
    rolldownOptions: {
      input: {
        workspace: fileURLToPath(new URL("./index.html", import.meta.url)),
        consumer: fileURLToPath(new URL("./consumer.html", import.meta.url)),
      },
    },
  },
  server: { strictPort: true, proxy: { "/api": localApi } },
  preview: { strictPort: true, proxy: { "/api": localApi } },
});
