import { ConvexProvider, ConvexReactClient } from "convex/react";
import { lazy, StrictMode, Suspense } from "react";
import { createRoot } from "react-dom/client";
import { convexUrl } from "./config";
import { App } from "./app/App";
import "./styles.css";

const DevStatus = lazy(() => import("./status/DevStatus"));
const isStatusPage = /^\/status\/?$/.test(window.location.pathname);
const convex = convexUrl ? new ConvexReactClient(convexUrl) : null;

const root = document.getElementById("root");
if (!root) throw new Error("Missing #root");

createRoot(root).render(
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
  </StrictMode>,
);
