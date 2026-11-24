import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { fileURLToPath } from "node:url";

// The Python API is intentionally loopback-only and rejects foreign origins.
const localApi = {
  target: "http://127.0.0.1:8765",
  changeOrigin: true,
  rewrite: (path: string) => path.replace(/^\/api/, ""),
  configure: (proxy: import("vite").HttpProxy.ProxyServer) => {
    proxy.on("proxyReq", (request, incoming) => {
      request.removeHeader("X-TrustMed-Local-Admin");
      const token = process.env.TRUSTMED_LOCAL_ADMIN_TOKEN;
      const host = incoming.headers.host ?? "";
      const origin = incoming.headers.origin;
      const peer = incoming.socket.remoteAddress;
      if (
        token &&
        /^(?:127\.0\.0\.1|localhost)(?::\d+)?$/.test(host) &&
        (peer === "127.0.0.1" || peer === "::1" || peer === "::ffff:127.0.0.1") &&
        (!origin || origin === `http://${host}`) &&
        (!incoming.headers["sec-fetch-site"] ||
          ["same-origin", "none"].includes(incoming.headers["sec-fetch-site"]))
      ) {
        request.setHeader("X-TrustMed-Local-Admin", token);
      }
      request.setHeader("Origin", "http://127.0.0.1:8765");
    });
  },
};

export default defineConfig({
  plugins: [react()],
  build: {
    rolldownOptions: {
      input: {
        chat: fileURLToPath(new URL("./index.html", import.meta.url)),
        consumer: fileURLToPath(new URL("./consumer.html", import.meta.url)),
      },
    },
  },
  server: { strictPort: true, proxy: { "/api": localApi } },
  preview: { strictPort: true, proxy: { "/api": localApi } },
});
