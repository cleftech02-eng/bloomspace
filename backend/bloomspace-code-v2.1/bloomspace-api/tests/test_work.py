# Tests for steps 5-8: submit, 1-hour edit window, attempts, review, reliability, missed weeks, certificate.
# A fake clock lets us "travel" to any moment, so we never wait for real time.
from datetime import datetime, timedelta, timezone
import pytest
from app import clock, jobs
from app.rules import WAT
from tests.conftest import last_code
from tests.test_api import signup

START = datetime(2026, 11, 23, tzinfo=WAT)           # Monday 00:00 WAT: week 1 opens
DEADLINE = START + timedelta(days=7)                  # next Monday 00:00 WAT
LONG = "A detailed answer. " * 25                     # the stand-in reviewer gives long notes 95
SHORT = "too short"                                   # ... and short notes under 70


@pytest.fixture()
def at(monkeypatch):
    state = {"t": START}
    monkeypatch.setattr(clock, "now", lambda: state["t"])
    def set_time(t):
        state["t"] = t
    return set_time


def ready(client, db, email="Ada@Example.com"):
    signup(client, email=email)
    client.post("/auth/verify-code", json={"email": email.lower(), "code": last_code()})
    db.execute("update cycles set start_monday = %s", (START,))


def payload(task, text=LONG):
    value = {"file": {"filename": "work.pdf", "size_bytes": 1000}, "link": "https://figma.com/file/abc", "tool": text}
    return {"deliverables": [{"name": d["name"], "value": value[d["type"]]} for d in task["deliverables"]]}


def week1(client):
    return client.get("/tasks").json()["tasks"][0]


def events(db):
    return [(r["delta"], r["reason"]) for r in db.execute("select delta, reason from reliability_events order by created_at")]


def test_bad_deliverables_are_rejected_and_use_no_attempt(client, db, at):
    ready(client, db)
    t = week1(client)
    bad = {"deliverables": [{"name": d["name"], "value": "not a valid value"} for d in t["deliverables"]]}
    assert client.post(f"/tasks/{t['id']}/submit", json=bad).status_code == 422
    assert db.execute("select count(*) as n from task_attempts").fetchone()["n"] == 0


def test_future_task_is_locked(client, db, at):
    ready(client, db)
    t2 = client.get("/tasks").json()["tasks"][1]
    assert t2["locked"]
    assert client.get(f"/tasks/{t2['id']}").status_code == 403
    assert client.post(f"/tasks/{t2['id']}/submit", json={"deliverables": []}).status_code == 403
    assert client.post(f"/tasks/{t2['id']}/accept").status_code == 409


def test_accept_the_open_task(client, db, at):
    ready(client, db)
    t = week1(client)
    assert client.post(f"/tasks/{t['id']}/accept").json() == {"accepted": True}
    assert client.get(f"/tasks/{t['id']}").json()["accepted"] is True


def test_early_pass_gives_plus_3_and_rating_stays_clamped(client, db, at):
    ready(client, db)
    t = week1(client)
    at(DEADLINE - timedelta(hours=60))
    a = client.post(f"/tasks/{t['id']}/submit", json=payload(t)).json()
    assert a["editable"] and a["score"] is None and a["progress"] == 100
    at(DEADLINE - timedelta(hours=60) + timedelta(minutes=61))
    d = client.get(f"/tasks/{t['id']}").json()
    assert d["state"] == "passed" and d["attempts"][0]["score"] >= 70 and d["attempts"][0]["passed"]
    assert events(db) == [(3, "pass 48h+ early")]
    assert client.get("/me").json()["reliability"] == 100          # +3 at 100 stays 100


def test_points_follow_the_submit_time(client, db, at):
    ready(client, db)
    t = week1(client)
    at(DEADLINE - timedelta(hours=3))
    client.post(f"/tasks/{t['id']}/submit", json=payload(t))
    at(DEADLINE - timedelta(hours=1))
    client.get("/me")
    assert events(db) == [(1, "pass last 6h")]


def test_edit_and_withdraw_only_inside_the_hour(client, db, at):
    ready(client, db)
    t = week1(client)
    at(START + timedelta(days=1))
    a = client.post(f"/tasks/{t['id']}/submit", json=payload(t)).json()
    at(START + timedelta(days=1, minutes=30))
    assert client.put(f"/attempts/{a['id']}", json=payload(t, "New text " * 40)).status_code == 200
    at(START + timedelta(days=1, minutes=61))
    assert client.put(f"/attempts/{a['id']}", json=payload(t)).status_code == 409
    assert client.post(f"/attempts/{a['id']}/withdraw").status_code == 409


def test_withdraw_does_not_use_up_an_attempt(client, db, at):
    ready(client, db)
    t = week1(client)
    a = client.post(f"/tasks/{t['id']}/submit", json=payload(t)).json()
    assert client.post(f"/attempts/{a['id']}/withdraw").json()["withdrawn"] is True
    d = client.get(f"/tasks/{t['id']}").json()
    assert d["attempts_left"] == 3 and d["state"] == "open"
    assert client.post(f"/tasks/{t['id']}/submit", json=payload(t)).status_code == 201


def test_send_for_review_now(client, db, at):
    ready(client, db)
    t = week1(client)
    a = client.post(f"/tasks/{t['id']}/submit", json=payload(t)).json()
    r = client.post(f"/attempts/{a['id']}/send-for-review").json()
    assert r["score"] >= 70 and r["editable"] is False and r["reviewed_by"] == "stub"


def test_fail_costs_nothing_then_retry_passes(client, db, at):
    ready(client, db)
    t = week1(client)
    at(DEADLINE - timedelta(hours=100))
    a1 = client.post(f"/tasks/{t['id']}/submit", json=payload(t, SHORT)).json()
    assert client.post(f"/attempts/{a1['id']}/send-for-review").json()["score"] < 70
    assert events(db) == []                                       # a failed attempt adds no row
    d = client.get(f"/tasks/{t['id']}").json()
    assert d["state"] == "open" and d["attempts_left"] == 2
    at(DEADLINE - timedelta(hours=2))
    a2 = client.post(f"/tasks/{t['id']}/submit", json=payload(t)).json()
    assert a2["attempt_no"] == 2
    at(DEADLINE - timedelta(hours=2) + timedelta(minutes=61))
    client.get("/me")
    assert events(db) == [(1, "pass last 6h")]                     # the PASSING attempt's Submit time


def test_a_new_attempt_waits_for_the_last_review(client, db, at):
    ready(client, db)
    t = week1(client)
    client.post(f"/tasks/{t['id']}/submit", json=payload(t, SHORT))
    assert client.post(f"/tasks/{t['id']}/submit", json=payload(t)).status_code == 409


def test_maximum_three_attempts(client, db, at):
    ready(client, db)
    t = week1(client)
    for _ in range(3):
        a = client.post(f"/tasks/{t['id']}/submit", json=payload(t, SHORT)).json()
        client.post(f"/attempts/{a['id']}/send-for-review")
    assert client.post(f"/tasks/{t['id']}/submit", json=payload(t)).status_code == 409


def test_cannot_submit_again_after_passing(client, db, at):
    ready(client, db)
    t = week1(client)
    a = client.post(f"/tasks/{t['id']}/submit", json=payload(t)).json()
    client.post(f"/attempts/{a['id']}/send-for-review")
    assert client.post(f"/tasks/{t['id']}/submit", json=payload(t)).status_code == 409


def test_late_work_is_labelled_and_the_week_stays_missed(client, db, at):
    ready(client, db)
    t = week1(client)
    at(DEADLINE + timedelta(hours=2))
    a = client.post(f"/tasks/{t['id']}/submit", json=payload(t)).json()
    assert a["late"] is True
    at(DEADLINE + timedelta(hours=4))
    d = client.get(f"/tasks/{t['id']}").json()
    assert d["attempts"][0]["score"] >= 70 and d["attempts"][0]["passed"] is False
    assert d["state"] == "missed" and events(db) == [(-10, "missed week")]
    assert client.get("/me").json()["reliability"] == 90


def test_missed_week_is_recorded_once(client, db, at):
    ready(client, db)
    at(DEADLINE + timedelta(minutes=1))
    assert client.get("/me").json()["reliability"] == 90
    assert client.get("/me").json()["reliability"] == 90
    assert client.get("/tasks").status_code == 200
    assert db.execute("select count(*) as n from reliability_events").fetchone()["n"] == 1


def test_submit_just_before_midnight_is_not_penalised_while_waiting(client, db, at):
    ready(client, db)
    t = week1(client)
    at(DEADLINE - timedelta(minutes=30))
    client.post(f"/tasks/{t['id']}/submit", json=payload(t))      # edit window ends AFTER the deadline
    at(DEADLINE + timedelta(minutes=5))
    client.get("/me")
    assert events(db) == []                                       # still waiting: no -10 yet
    at(DEADLINE + timedelta(minutes=40))
    client.get("/me")
    assert events(db) == [(1, "pass last 6h")]                    # the Submit moment counted


def test_a_failed_review_after_midnight_becomes_a_missed_week(client, db, at):
    ready(client, db)
    t = week1(client)
    at(DEADLINE - timedelta(minutes=30))
    client.post(f"/tasks/{t['id']}/submit", json=payload(t, SHORT))
    at(DEADLINE + timedelta(minutes=40))
    client.get("/me")
    assert events(db) == [(-10, "missed week")]


def test_weekly_job_records_missed_weeks(client, db, at):
    ready(client, db)
    at(DEADLINE + timedelta(minutes=5))
    jobs.run()
    assert events(db) == [(-10, "missed week")]
    jobs.run()
    assert len(events(db)) == 1


def test_certificate_counts_passed_and_missed_weeks(client, db, at):
    ready(client, db)
    assert client.get("/certificate").json()["on_track"] is True
    at(START + timedelta(days=7 * 3 + 1))                          # weeks 1-3 all closed, nothing handed in
    c = client.get("/certificate").json()
    assert c["missed_weeks"] == 3 and c["on_track"] is False and c["earned"] is False


def test_tasks_list_shows_results_and_only_future_weeks_locked(client, db, at):
    ready(client, db)
    at(DEADLINE + timedelta(hours=1))
    d = client.get("/tasks").json()
    assert d["current_week"] == 2
    assert [t["locked"] for t in d["tasks"]] == [False, False, True, True, True]
    assert d["tasks"][0]["result"] == "missed"


def test_one_student_cannot_touch_anothers_attempt(client, db, at):
    ready(client, db)
    t = week1(client)
    a = client.post(f"/tasks/{t['id']}/submit", json=payload(t)).json()
    client.post("/auth/logout")
    ready(client, db, email="bob@example.com")
    assert client.put(f"/attempts/{a['id']}", json=payload(t)).status_code == 404
    assert client.post(f"/attempts/{a['id']}/withdraw").status_code == 404
