"""CLI: python -m genealogy_exa search "query" [--n 5] [--start 2020-01-01] [--end 2021-01-01] [--offline]"""
import argparse
import json

from .client import GenealogyExa


def main() -> None:
    ap = argparse.ArgumentParser(prog="genealogy_exa")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("--n", type=int, default=5)
    s.add_argument("--start")
    s.add_argument("--end")
    s.add_argument("--domain", action="append")
    s.add_argument("--offline", action="store_true")
    s.add_argument("--cache-dir", default="cache")
    a = ap.parse_args()
    c = GenealogyExa(cache_dir=a.cache_dir, offline=a.offline)
    r = c.search(a.query, num_results=a.n, start_published_date=a.start, end_published_date=a.end, include_domains=a.domain)
    for rec in r.records:
        print(json.dumps({k: getattr(rec, k) for k in ("title", "url", "published_date", "domain", "content_hash")}))
    print("cache_hit=%s request_id=%s cost=%s" % (r.cache_hit, r.request_id, r.cost_dollars))


if __name__ == "__main__":
    main()
