/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_URL?: string;
  readonly VITE_CONVEX_URL?: string;
}

declare const __APP_CONVEX_URL__: string;

interface ImportMeta {
  readonly env: ImportMetaEnv;
}