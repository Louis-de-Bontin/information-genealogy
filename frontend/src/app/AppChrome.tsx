import type { FormEvent, ReactNode } from "react";

export interface CaseOption {
  id: string;
  label: string;
}

export function AppChrome({
  children,
  query,
  setQuery,
  hint,
  notice,
  status,
  statusTone = "ok",
  busy = false,
  onCancel,
  cases,
  activeCaseId,
  onSubmit,
  onPickCase,
}: {
  children: ReactNode;
  query: string;
  setQuery: (value: string) => void;
  hint: string;
  notice: string;
  status: string;
  statusTone?: "ok" | "warn";
  busy?: boolean;
  onCancel?: () => void;
  cases: readonly CaseOption[];
  activeCaseId: string;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  onPickCase: (id: string) => void;
}) {
  return (
    <div className="app-shell">
      <header className="masthead">
        <div className="brand">
          <span className="brand-icon" aria-hidden="true"><i /><i /><i /></span>
          <span>Information <strong>Genealogy</strong></span>
        </div>
        <form
          className="query-form masthead-search"
          onSubmit={onSubmit}
          aria-busy={busy}
          onKeyDown={(event) => {
            if (busy && event.key === "Enter") event.preventDefault();
          }}
        >
          <label htmlFor="investigation-query" className="sr-only">Enter a claim or source URL</label>
          {busy ? <span className="progress-spinner masthead-spinner" aria-hidden="true" /> : null}
          <input
            id="investigation-query"
            name="investigation-query"
            type="search"
            autoComplete="off"
            value={query}
            disabled={busy}
            onChange={(event) => setQuery(event.target.value)}
            onKeyDown={(event) => {
              if (busy && event.key === "Enter") event.preventDefault();
            }}
            placeholder="Paste a claim or article URL"
          />
          {busy && onCancel ? (
            <button type="button" className="cancel-investigation" onClick={onCancel}>
              Cancel
            </button>
          ) : null}
          <button type="submit" disabled={busy || !query.trim()}>
            {busy ? "Investigating…" : <>Investigate <span aria-hidden="true">↗</span></>}
          </button>
        </form>
        <div className="cache-status" data-tone={statusTone}><i aria-hidden="true" /> {status}</div>
      </header>
      <div className="masthead-meta">
        {cases.length ? (
          <div className="case-switch" aria-label="Saved investigations">
            {cases.map((item) => (
              <button key={item.id} type="button" disabled={busy} aria-pressed={item.id === activeCaseId} onClick={() => onPickCase(item.id)} title={item.label}>
                {item.label.length > 48 ? `${item.label.slice(0, 47)}…` : item.label}
              </button>
            ))}
          </div>
        ) : null}
        {hint ? <p role="status" className="query-hint">{hint}</p> : notice ? <p className="fixture-notice">{notice}</p> : null}
      </div>
      {children}
    </div>
  );
}
