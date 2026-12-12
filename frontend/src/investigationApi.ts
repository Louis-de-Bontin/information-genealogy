const apiBase = import.meta.env.VITE_API_URL?.replace(/\/$/, "") ?? "http://127.0.0.1:8000";

export async function startWorkerRun(args: {
  investigationId: string;
  input: string;
  reused: boolean;
}) {
  const res = await fetch(`${apiBase}/investigations/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      investigationId: args.investigationId,
      input: args.input,
      reused: args.reused,
    }),
  });
  if (!res.ok) {
    const detail = await res.text().catch(() => "");
    throw new Error(
      detail.trim()
        ? `Worker start failed (${res.status}): ${detail.trim().slice(0, 200)}`
        : `Worker start failed (${res.status}). Is FastAPI running at ${apiBase}?`,
    );
  }
}