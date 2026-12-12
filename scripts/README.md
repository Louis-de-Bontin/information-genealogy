# scripts

**Owner:** PM / shared.

**Purpose:** Repo-wide checks.

| Script | Use |
|--------|-----|
| `validate_graph.py` | Schema + semantic checks (delegates to `.agents/skills/graph-contract/validate_graph.py`) |

```bash
pip install jsonschema
python3 scripts/validate_graph.py
```