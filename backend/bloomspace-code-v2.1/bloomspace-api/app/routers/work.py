# Accept a task, submit work, edit/withdraw in the 1-hour window, get a review, see the certificate.
from datetime import timedelta
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from app import clock
from app.db import get_db
from app.rules import (MAX_ATTEMPTS, TOTAL_WEEKS, MAX_MISSED, EDIT_WINDOW, certificate_ok,
                       deliverable_ok, is_late, passed, progress_pct)
from app.schemas import SubmitIn
from app.security import get_current_user
from app.services import active_cycle, sync, window

router = APIRouter(tags=["work"])


def load_task(db, user, task_id):
    task = db.execute("select * from tasks where id = %s and track = %s", (task_id, user["track"])).fetchone()
    cycle = active_cycle(db, user["id"])
    if task is None or cycle is None:
        raise HTTPException(404, "Task not found")
    opens, deadline = window(cycle, task["week_no"])
    return task, opens, deadline


def check_deliverables(task, items):
    """Server-side verification. Returns every deliverable with verified true/false."""
    given = {i.name: i.value for i in items}
    wanted = {d["name"] for d in task["deliverables"]}
    if set(given) - wanted:
        raise HTTPException(422, "Unknown deliverable: " + ", ".join(sorted(set(given) - wanted)))
    out = [{"name": d["name"], "type": d["type"], "value": given.get(d["name"]),
            "verified": deliverable_ok(d["type"], given.get(d["name"]))} for d in task["deliverables"]]
    bad = [d["name"] for d in out if not d["verified"]]
    if bad:
        raise HTTPException(422, "These deliverables are missing or not valid: " + ", ".join(bad))
    return out


def attempt_out(a, now):
    ver = sum(1 for d in a["submission"] if d["verified"])
    return {"id": a["id"], "attempt_no": a["attempt_no"], "submitted_at": a["submitted_at"],
            "edit_until": a["edit_until"], "withdrawn": a["withdrawn"], "score": a["score"],
            "feedback": a["feedback"], "reviewed_by": a["reviewed_by"], "late": a["late"],
            "editable": a["score"] is None and not a["withdrawn"] and now < a["edit_until"],
            "passed": a["score"] is not None and passed(a["score"]) and not a["late"],
            "progress": progress_pct(ver, len(a["submission"])), "submission": a["submission"]}


def my_attempt(db, user, attempt_id, must_be_editable=True):
    a = db.execute("select * from task_attempts where id = %s and user_id = %s", (attempt_id, user["id"])).fetchone()
    if a is None:
        raise HTTPException(404, "Attempt not found")
    if must_be_editable and (a["withdrawn"] or a["score"] is not None or clock.now() >= a["edit_until"]):
        raise HTTPException(409, "The edit window has closed")
    return a


@router.get("/tasks/{task_id}")
def task_detail(task_id: int, user=Depends(get_current_user), db=Depends(get_db)):
    sync(db, user["id"])
    task, opens, deadline = load_task(db, user, task_id)
    now = clock.now()
    if now < opens:
        raise HTTPException(403, "This task is still locked")
    attempts = db.execute("select * from task_attempts where user_id=%s and task_id=%s order by attempt_no",
                          (user["id"], task_id)).fetchall()
    event = db.execute("select delta from reliability_events where user_id=%s and task_id=%s",
                       (user["id"], task_id)).fetchone()
    live = [a for a in attempts if not a["withdrawn"]]
    pending = any(a["score"] is None for a in live)
    if event and event["delta"] > 0:
        state = "passed"
    elif event:
        state = "missed"
    elif pending:
        state = "pending_review"
    else:
        state = "open" if now < deadline else "closed"
    accepted = db.execute("select 1 from task_accepts where user_id=%s and task_id=%s", (user["id"], task_id)).fetchone()
    return {"task": {k: task[k] for k in ("id", "week_no", "title", "brief", "stars", "deliverables")},
            "opens_at": opens, "deadline": deadline, "state": state, "accepted": bool(accepted),
            "attempts_left": max(0, MAX_ATTEMPTS - len(live)),
            "attempts": [attempt_out(a, now) for a in attempts]}


@router.post("/tasks/{task_id}/accept")
def accept_task(task_id: int, user=Depends(get_current_user), db=Depends(get_db)):
    task, opens, deadline = load_task(db, user, task_id)
    if not (opens <= clock.now() < deadline):
        raise HTTPException(409, "This task is not open right now")
    db.execute("insert into task_accepts(user_id, task_id) values (%s,%s) on conflict do nothing", (user["id"], task_id))
    return {"accepted": True}


@router.post("/tasks/{task_id}/submit", status_code=201)
def submit(task_id: int, data: SubmitIn, user=Depends(get_current_user), db=Depends(get_db)):
    sync(db, user["id"])
    task, opens, deadline = load_task(db, user, task_id)
    now = clock.now()
    if now < opens:
        raise HTTPException(403, "This task is still locked")
    if db.execute("select 1 from reliability_events where user_id=%s and task_id=%s and delta > 0",
                  (user["id"], task_id)).fetchone():
        raise HTTPException(409, "You already passed this task")
    live = db.execute("select score from task_attempts where user_id=%s and task_id=%s and not withdrawn",
                      (user["id"], task_id)).fetchall()
    if len(live) >= MAX_ATTEMPTS:
        raise HTTPException(409, "No attempts left (maximum 3)")
    if any(a["score"] is None for a in live):
        raise HTTPException(409, "Your last attempt is still waiting for review")
    submission = check_deliverables(task, data.deliverables)
    attempt_no = db.execute("select coalesce(max(attempt_no), 0) + 1 as n from task_attempts "
                            "where user_id=%s and task_id=%s", (user["id"], task_id)).fetchone()["n"]
    from psycopg.types.json import Jsonb
    a = db.execute(
        "insert into task_attempts(user_id, task_id, attempt_no, submitted_at, edit_until, late, submission) "
        "values (%s,%s,%s,%s,%s,%s,%s) returning *",
        (user["id"], task_id, attempt_no, now, now + EDIT_WINDOW, is_late(now, deadline), Jsonb(submission)),
    ).fetchone()
    return attempt_out(a, now)


@router.put("/attempts/{attempt_id}")
def edit_attempt(attempt_id: UUID, data: SubmitIn, user=Depends(get_current_user), db=Depends(get_db)):
    a = my_attempt(db, user, attempt_id)
    task = db.execute("select * from tasks where id = %s", (a["task_id"],)).fetchone()
    from psycopg.types.json import Jsonb
    a = db.execute("update task_attempts set submission = %s where id = %s returning *",
                   (Jsonb(check_deliverables(task, data.deliverables)), attempt_id)).fetchone()
    return attempt_out(a, clock.now())


@router.post("/attempts/{attempt_id}/withdraw")
def withdraw(attempt_id: UUID, user=Depends(get_current_user), db=Depends(get_db)):
    my_attempt(db, user, attempt_id)
    a = db.execute("update task_attempts set withdrawn = true where id = %s returning *", (attempt_id,)).fetchone()
    return attempt_out(a, clock.now())


@router.post("/attempts/{attempt_id}/send-for-review")
def send_for_review(attempt_id: UUID, user=Depends(get_current_user), db=Depends(get_db)):
    my_attempt(db, user, attempt_id)
    db.execute("update task_attempts set edit_until = %s where id = %s", (clock.now(), attempt_id))
    sync(db, user["id"])
    a = my_attempt(db, user, attempt_id, must_be_editable=False)
    return attempt_out(a, clock.now())


@router.get("/certificate")
def certificate(user=Depends(get_current_user), db=Depends(get_db)):
    sync(db, user["id"])
    rows = db.execute("select delta from reliability_events where user_id=%s and task_id is not null",
                      (user["id"],)).fetchall()
    passed_weeks = sum(1 for r in rows if r["delta"] > 0)
    missed = sum(1 for r in rows if r["delta"] < 0)
    finished = passed_weeks + missed >= TOTAL_WEEKS
    return {"passed_weeks": passed_weeks, "missed_weeks": missed, "total_weeks": TOTAL_WEEKS,
            "max_missed": MAX_MISSED, "on_track": missed <= MAX_MISSED,
            "earned": finished and certificate_ok(passed_weeks)}
