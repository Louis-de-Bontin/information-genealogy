# Snapshot ledger (historical)

**Superseded:** Exa Snapshot API is out of scope (`DECISIONS.md` D14). Do not spend or log new Snapshot calls. Table below is archive only.

# Snapshot ledger (100 trial requests total)

| Time (ICT) | Query | Cutoff | Results | Left |
|---|---|---|---|---|
| 2026-12-12 11:30 | /search "85% of Facebook videos are watched without sound" (auto, 10, highlights) | 2026-10-25T00:00:00Z | 0 (HTTP 403 SNAPSHOT_NOT_ON_PLAN, request rejected before any results) | 100 (a rejected request should not count; unverified) |
