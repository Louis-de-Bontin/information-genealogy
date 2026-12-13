"""Hard wall-clock deadlines for blocking client calls (Convex, Grok)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout
from typing import Callable, TypeVar

T = TypeVar("T")


class DeadlineExceeded(TimeoutError):
    """A wrapped call did not finish before its deadline."""


def run_with_deadline(fn: Callable[[], T], timeout_s: float) -> T:
    if timeout_s <= 0:
        raise DeadlineExceeded("deadline already expired")
    pool = ThreadPoolExecutor(max_workers=1)
    try:
        future = pool.submit(fn)
        try:
            return future.result(timeout=timeout_s)
        except FuturesTimeout as exc:
            raise DeadlineExceeded(f"timed out after {timeout_s}s") from exc
    finally:
        pool.shutdown(wait=False, cancel_futures=True)