import { lazy, StrictMode, Suspense } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import "./styles.css";

const DevStatus = lazy(() => import("./DevStatus"));
const isStatusPage = /^\/status\/?$/.test(window.location.pathname);

const root = document.getElementById("root");
if (!root) {
  throw new Error("Missing #root");
}

createRoot(root).render(
  <StrictMode>
    {isStatusPage ? (
      <Suspense fallback={<p role="status">Loading local status</p>}>
        <DevStatus />
      </Suspense>
    ) : <App />}
  </StrictMode>,
);
