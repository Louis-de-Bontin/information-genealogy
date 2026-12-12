import { fileURLToPath } from "node:url";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

const repoRoot = fileURLToPath(new URL("..", import.meta.url));

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, repoRoot, "");
  const convexUrl = env.VITE_CONVEX_URL?.trim() || env.CONVEX_URL?.trim() || "";

  return {
    plugins: [react()],
    envDir: "..",
    define: {
      __APP_CONVEX_URL__: JSON.stringify(convexUrl),
    },
    server: {
      host: "127.0.0.1",
      port: 5173,
      strictPort: true,
      fs: { allow: [repoRoot] },
    },
  };
});