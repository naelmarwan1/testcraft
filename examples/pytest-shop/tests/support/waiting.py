"""Polling helper for tests that wait on asynchronous state."""
from __future__ import annotations

import time
from typing import Callable


def wait_until(predicate: Callable[[], bool], timeout: float = 2.0, interval: float = 0.01, message: str = "condition") -> None:
    """Return as soon as predicate() is true; fail the test after timeout seconds."""
    deadline = time.monotonic() + timeout
    while not predicate():
        if time.monotonic() >= deadline:
            raise AssertionError(f"timed out after {timeout}s waiting for {message}")
        time.sleep(interval)  # testcraft: allow polling interval of the shared wait helper
