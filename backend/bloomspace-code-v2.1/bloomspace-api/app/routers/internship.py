from fastapi import APIRouter, Depends, HTTPException
from app import clock
from app.db import get_db
from app.rules import current_week, deadline_for, week_open
from app.security import get_current_user
from app.services import sync

router = APIRouter(tags=["internship"])

@router.get("/tasks")
def list_tasks(user=Depends(get_current_user), db=Depends(get_db)):
    sync(db, user["id"])
    cycle = db.execute(
        "select * from cycles where user_id = %s and status = 'active'", (user["id"],)
    ).fetchone()
    if cycle is None:
        raise HTTPException(404, "No active cycle")
    events = {e["task_id"]: e["delta"] for e in db.execute(
        "select task_id, delta from reliability_events where user_id = %s and task_id is not null", (user["id"],)
    ).fetchall()}
    accepted = {a["task_id"] for a in db.execute(
        "select task_id from task_accepts where user_id = %s", (user["id"],)).fetchall()}
    week = current_week(cycle["start_monday"], clock.now())   # 0 = preparing
    tasks = db.execute(
        "select id, week_no, title, brief, stars, deliverables from tasks where track = %s order by week_no",
        (user["track"],),
    ).fetchall()
    for t in tasks:
        # The server decides what is open, so a student cannot cheat in the browser.
        opens = week_open(cycle["start_monday"], t["week_no"])
        t["locked"] = t["week_no"] > week        # only FUTURE weeks are locked; past weeks stay viewable
        t["result"] = None if t["id"] not in events else ("passed" if events[t["id"]] > 0 else "missed")
        t["accepted"] = t["id"] in accepted
        t["opens_at"] = opens
        t["deadline"] = deadline_for(opens)
    return {"current_week": week, "opens_at": cycle["start_monday"], "tasks": tasks}

@router.get("/tools")
def list_tools(user=Depends(get_current_user), db=Depends(get_db)):
    return db.execute(
        "select id, name, why from tools where track = %s order by id", (user["track"],)
    ).fetchall()
