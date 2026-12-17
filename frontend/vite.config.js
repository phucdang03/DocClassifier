import { defineConfig } from "vite";
export default defineConfig({
  esbuild: { jsx: "automatic" },
  server: {
    proxy: { "/api": process.env.DOC_API_PROXY || "http://127.0.0.1:8000" },
  },
});
