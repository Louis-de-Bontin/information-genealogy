"""Exa retrieval layer for the Information Genealogy System."""
try:  # load EXA_API_KEY etc. from a local .env file if present
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass
from .models import ProvenanceRecord, SCHEMA_VERSION
from .cache import FileCache, CacheMiss, cache_key
from .client import GenealogyExa, FetchResult
from .compare import (
    make_windows,
    search_windows,
    WindowResult,
    build_timeline,
    first_seen_by_url,
    VersionStore,
    track_url,
    track_urls,
    diff_records,
    ContentChange,
)
from .snapshot import snapshot_search, snapshot_contents, SnapshotDisabled

__all__ = [n for n in dir() if not n.startswith("_")]
