# The business rules. Pure functions: no database, easy to test.
from datetime import datetime, timedelta, timezone

WAT = timezone(timedelta(hours=1))        # Nigerian time (UTC+1)
TOTAL_WEEKS = 13                          # 3-month cycle: one task per week
PASS_MARK = 70
MAX_ATTEMPTS = 3
MAX_MISSED = 2                            # certificate: at most 2 missed weeks
MISSED_WEEK = -10
EDIT_WINDOW = timedelta(hours=1)          # edit or withdraw time after Submit

def next_monday_wat(now: datetime) -> datetime:
    """The next Monday 00:00 Nigerian time (a Monday today gives next week's)."""
    local = now.astimezone(WAT)
    days = (7 - local.weekday()) % 7 or 7
    return (local + timedelta(days=days)).replace(hour=0, minute=0, second=0, microsecond=0)

def week_open(start: datetime, week_no: int) -> datetime:
    return start + timedelta(weeks=week_no - 1)

def deadline_for(opens: datetime) -> datetime:
    return opens + timedelta(days=7)      # next Monday 00:00

def current_week(start: datetime, now: datetime) -> int:
    """0 = preparation (first Monday not here yet), otherwise 1..13."""
    if now < start:
        return 0
    return min(TOTAL_WEEKS, (now - start).days // 7 + 1)

def points_for_pass(submitted_at: datetime, deadline: datetime) -> int:
    hours_early = (deadline - submitted_at).total_seconds() / 3600
    if hours_early < 0:
        return 0                          # late: not counted
    if hours_early >= 48:
        return 3
    if hours_early >= 6:
        return 2
    return 1

def passed(score: int) -> bool:
    return score >= PASS_MARK

def can_edit(submitted_at: datetime, now: datetime) -> bool:
    return now - submitted_at <= EDIT_WINDOW

def rating_from_events(deltas: list[int]) -> int:
    """Start at 100. Apply each change in order, never leaving 0-100."""
    rating = 100
    for d in deltas:
        rating = max(0, min(100, rating + d))
    return rating

def stars_from_rating(rating: int) -> float:
    return rating / 20                    # 100% = 5.0 stars

def certificate_ok(passed_weeks: int) -> bool:
    return TOTAL_WEEKS - passed_weeks <= MAX_MISSED


# ---- Step 5-8 rules (still pure functions: no database) ----------------------------
from urllib.parse import urlparse

ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "docx", "xlsx", "csv", "pptx", "txt", "md"}
MAX_FILE_BYTES = 10 * 1024 * 1024


def deliverable_ok(kind: str, value) -> bool:
    """Does this handed-in item count? Same rules as the guide: file / link / tool."""
    if kind == "file":      # value = {"filename": "log.xlsx", "size_bytes": 1234}
        if not isinstance(value, dict):
            return False
        name, size = str(value.get("filename", "")), value.get("size_bytes")
        ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        return ext in ALLOWED_EXTENSIONS and isinstance(size, int) and 0 < size <= MAX_FILE_BYTES
    if kind == "link":      # value = "https://..."
        if not isinstance(value, str):
            return False
        u = urlparse(value.strip())
        return u.scheme == "https" and "." in u.netloc and " " not in value.strip()
    if kind == "tool":      # value = text from the notes pad, board or sheet
        return isinstance(value, str) and bool(value.strip())
    return False


def progress_pct(verified: int, required: int) -> int:
    return 0 if required == 0 else round(100 * verified / required)


def is_late(submitted_at: datetime, deadline: datetime) -> bool:
    return submitted_at > deadline


def reason_for_points(points: int) -> str:
    return {3: "pass 48h+ early", 2: "pass 6-48h early", 1: "pass last 6h"}[points]
