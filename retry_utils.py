"""Retry helper for temporary Gemini errors (503 UNAVAILABLE, 429 rate limit)."""

import time

RETRYABLE_MARKERS = ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "overloaded", "high demand")


def with_retry(fn, *args, retries=5, base_delay=3, **kwargs):
    """Call fn(*args, **kwargs); on a temporary error wait and try again.

    Waits 3s, 6s, 12s, 24s between attempts. Other errors are raised immediately.
    """
    for attempt in range(retries):
        try:
            return fn(*args, **kwargs)
        except Exception as e:
            msg = str(e)
            retryable = any(m.lower() in msg.lower() for m in RETRYABLE_MARKERS)
            if retryable and attempt < retries - 1:
                time.sleep(base_delay * (2 ** attempt))
                continue
            raise
