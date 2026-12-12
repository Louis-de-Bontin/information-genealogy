import { requestJson } from "./http";

/** Ask the backend worker to research a Convex investigation and publish batches to it. */
export async function startWorkerRun(args: { investigationId: string; input: string; reused: boolean }) {
  await requestJson<{ status: string }>("/investigations/run", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(args),
  });
}
