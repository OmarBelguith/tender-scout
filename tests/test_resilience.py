import random

import pytest

from tender_scout.resilience import RetryableError, RetryPolicy, TokenBucket


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s


def test_bucket_allows_burst_then_paces():
    clock = FakeClock()
    bucket = TokenBucket(rate=2.0, capacity=3, clock=clock, sleep=clock.sleep)
    waits = [bucket.acquire() for _ in range(5)]
    assert waits[:3] == [0.0, 0.0, 0.0]
    assert waits[3] == pytest.approx(0.5)
    assert waits[4] == pytest.approx(0.5)


def test_retry_succeeds_after_transient_failures():
    slept = []
    policy = RetryPolicy(max_attempts=4, sleep=slept.append, rng=random.Random(1))
    calls = {"n": 0}

    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise RetryableError("503")
        return "ok"

    assert policy.run(flaky) == "ok"
    assert calls["n"] == 3
    assert len(slept) == 2
    assert all(0 <= s <= 8.0 for s in slept)


def test_retry_respects_retry_after_and_gives_up():
    slept = []
    policy = RetryPolicy(max_attempts=3, sleep=slept.append)

    def always_429():
        raise RetryableError("429", retry_after=2)

    with pytest.raises(RetryableError):
        policy.run(always_429)
    assert slept == [2, 2]


def test_non_retryable_errors_are_not_retried():
    policy = RetryPolicy(sleep=lambda s: None)
    calls = {"n": 0}

    def bad():
        calls["n"] += 1
        raise ValueError("bad query")

    with pytest.raises(ValueError):
        policy.run(bad)
    assert calls["n"] == 1
