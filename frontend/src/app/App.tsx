import { ConvexApp } from "./ConvexApp";
import { LocalApp } from "./LocalApp";

/** Convex mode streams live batches; local mode calls the FastAPI pipeline directly. */
export function App({ convexEnabled = false }: { convexEnabled?: boolean }) {
  return convexEnabled ? <ConvexApp /> : <LocalApp />;
}
