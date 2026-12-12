import { ConvexProvider, ConvexReactClient } from "convex/react";
import { lazy, StrictMode, Suspense } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import "./styles.css";

const DevStatus = lazy(() => import("./DevStatus"));
const isStatusPage = /^\/status\/?$/.test(window.location.pathname);

function resolveConvexUrl() {
  const fromVite = import.meta.env.VITE_CONVEX_URL?.trim();
  if (fromVite) return fromVite;
  const fromRepo = typeof __APP_CONVEX_URL__ === "string" ? __APP_CONVEX_URL__.trim() : "";
  return fromRepo || "";
}

const convexUrl = resolveConvexUrl();
const convex = convexUrl ? new ConvexReactClient(convexUrl) : null;

const root = document.getElementById("root");
if (!root) {
  throw new Error("Missing #root");
}

const tree = (
  <StrictMode>
    {isStatusPage ? (
      <Suspense fallback={<p role="status">Loading local status</p>}>
        <DevStatus />
      </Suspense>
    ) : convex ? (
      <ConvexProvider client={convex}>
        <App convexEnabled />
      </ConvexProvider>
    ) : (
      <App />
    )}
  </StrictMode>
);

createRoot(root).render(tree);