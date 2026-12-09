from datetime import datetime, timedelta, timezone
from app.rules import *

D = datetime(2026, 11, 30, tzinfo=timezone.utc)

def test_reliability_tiers():
    assert points_for_pass(D - timedelta(hours=50), D) == 3
    assert points_for_pass(D - timedelta(hours=10), D) == 2
    assert points_for_pass(D - timedelta(hours=2), D) == 1

def test_late_is_not_counted():
    assert points_for_pass(D + timedelta(minutes=1), D) == 0

def test_pass_mark_is_70():
    assert passed(70) and not passed(69)

def test_rating_is_clamped_after_each_event():
    assert rating_from_events([3, -10]) == 90      # not 93

def test_rating_never_below_zero():
    assert rating_from_events([MISSED_WEEK] * 20) == 0

def test_stars_from_rating():
    assert stars_from_rating(90) == 4.5

def test_edit_window_is_one_hour():
    t = datetime(2026, 11, 29, 23, 30, tzinfo=timezone.utc)
    assert can_edit(t, t + timedelta(minutes=59))
    assert not can_edit(t, t + timedelta(minutes=61))

def test_deadline_is_next_monday():
    assert deadline_for(datetime(2026, 11, 23)) == datetime(2026, 11, 30)

def test_next_monday_in_nigeria():
    # Tuesday 17 Nov 2026 -> Monday 23 Nov 00:00 WAT
    got = next_monday_wat(datetime(2026, 11, 17, 12, 0, tzinfo=timezone.utc))
    assert (got.year, got.month, got.day, got.hour) == (2026, 11, 23, 0)
    # on a Monday, the next one is a week later
    assert next_monday_wat(datetime(2026, 11, 23, 9, 0, tzinfo=timezone.utc)).day == 30

def test_current_week():
    s = datetime(2026, 11, 23, tzinfo=timezone.utc)
    assert current_week(s, s - timedelta(days=1)) == 0
    assert current_week(s, s) == 1
    assert current_week(s, s + timedelta(days=7)) == 2
    assert current_week(s, s + timedelta(days=400)) == 13

def test_certificate_allows_two_missed_weeks():
    assert certificate_ok(11) and not certificate_ok(10)


def test_deliverable_rules():
    assert deliverable_ok("link", "https://figma.com/file/x") and not deliverable_ok("link", "http://figma.com")
    assert not deliverable_ok("link", "https://nodots") and not deliverable_ok("link", "https://a b.com")
    assert deliverable_ok("tool", "some notes") and not deliverable_ok("tool", "   ")
    assert deliverable_ok("file", {"filename": "log.XLSX", "size_bytes": 10})
    assert not deliverable_ok("file", {"filename": "run.exe", "size_bytes": 10})
    assert not deliverable_ok("file", {"filename": "a.pdf", "size_bytes": 11 * 1024 * 1024})
    assert not deliverable_ok("file", {"filename": "a.pdf", "size_bytes": 0})


def test_progress_and_lateness():
    assert progress_pct(1, 2) == 50 and progress_pct(0, 0) == 0
    assert is_late(D + timedelta(seconds=1), D) and not is_late(D, D)
