# One place that says "what time is it". Tests replace now() to travel in time.
from datetime import datetime, timezone


def now() -> datetime:
    return datetime.now(timezone.utc)
