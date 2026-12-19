"""Rate limiting and retries for calls to TED.

TED is a shared public service. We stay polite (token bucket) and survive
transient failures (retry with exponential backoff and full jitter on 429 and
5xx), but fail fast on client errors that a retry cannot fix.
"""

from __future__ import annotations

import random
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, TypeVar

T = TypeVar("T")


class TokenBucket:
    """Allow `rate` calls per second on average, with bursts up to `capacity`."""

    def __init__(self, rate: float, capacity: int, clock: Callable[[], float] = time.monotonic,
                 sleep: Callable[[float], None] = time.sleep):
        if rate <= 0 or capacity < 1:
            raise ValueError("rate must be > 0 and capacity >= 1")
        self.rate = rate
        self.capacity = capacity
        self._tokens = float(capacity)
        self._clock = clock
        self._sleep = sleep
        self._last = clock()
        self._lock = threading.Lock()

    def _refill(self) -> None:
        now = self._clock()
        self._tokens = min(self.capacity, self._tokens + (now - self._last) * self.rate)
        self._last = now

    def acquire(self) -> float:
        """Block until a token is available. Returns seconds waited."""
        waited = 0.0
        while True:
            with self._lock:
                self._refill()
                if self._tokens >= 1:
                    self._tokens -= 1
                    return waited
                wait = (1 - self._tokens) / self.rate
            self._sleep(wait)
            waited += wait


class RetryableError(Exception):
    """A failure worth retrying (rate limited, server error, timeout)."""

    def __init__(self, message: str, retry_after: float | None = None):
        super().__init__(message)
        self.retry_after = retry_after


@dataclass
class RetryPolicy:
    max_attempts: int = 4
    base_delay: float = 0.5
    max_delay: float = 8.0
    sleep: Callable[[float], None] = time.sleep
    rng: random.Random = field(default_factory=random.Random)

    def delay(self, attempt: int, retry_after: float | None) -> float:
        if retry_after is not None:
            return min(retry_after, self.max_delay)
        # Full jitter: spreads retries from many clients instead of synchronising them.
        return self.rng.uniform(0, min(self.max_delay, self.base_delay * 2 ** attempt))

    def run(self, fn: Callable[[], T], on_retry: Callable[[int, Exception, float], None] | None = None) -> T:
        for attempt in range(self.max_attempts):
            try:
                return fn()
            except RetryableError as exc:
                if attempt == self.max_attempts - 1:
                    raise
                wait = self.delay(attempt, exc.retry_after)
                if on_retry:
                    on_retry(attempt + 1, exc, wait)
                self.sleep(wait)
        raise AssertionError("unreachable")
