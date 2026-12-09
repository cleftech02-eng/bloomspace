# Work that touches the database and the clock: reviewing due attempts and recording missed weeks.
# Both are safe to run again and again (the database allows only ONE event per student per task),
# so we run them "lazily" whenever a student's data is read, and a cron job can run them too.
from datetime import timedelta
from app import clock, review as reviewer
from app.rules import (deadline_for, is_late, passed, points_for_pass, reason_for_points,
                       week_open, MISSED_WEEK)


def active_cycle(db, user_id):
    return db.execute("select * from cycles where user_id = %s and status = 'active'", (user_id,)).fetchone()


def window(cycle, week_no):
    opens = week_open(cycle["start_monday"], week_no)
    return opens, deadline_for(opens)


def finalize_due_attempts(db, user_id=None):
    """Score every attempt whose 1-hour edit window is over. A pass on time earns reliability points."""
    sql = ("select a.*, t.week_no, t.brief, t.rubric, c.start_monday from task_attempts a "
           "join tasks t on t.id = a.task_id "
           "join cycles c on c.user_id = a.user_id and c.status = 'active' "
           "where a.score is null and not a.withdrawn and a.edit_until <= %s")
    params = [clock.now()]
    if user_id:
        sql += " and a.user_id = %s"
        params.append(user_id)
    for a in db.execute(sql, params).fetchall():
        result = reviewer.review({"brief": a["brief"], "rubric": a["rubric"]}, a["submission"])
        if result is None:          # reviewer unavailable: stay pending, try again next time
            continue
        score, feedback, who = result
        _, deadline = window(a, a["week_no"])
        late = is_late(a["submitted_at"], deadline)
        with db.transaction():
            db.execute("update task_attempts set score=%s, feedback=%s, reviewed_by=%s, late=%s where id=%s",
                       (score, feedback, who, late, a["id"]))
            if passed(score) and not late:      # the Submit moment decides the points
                pts = points_for_pass(a["submitted_at"], deadline)
                db.execute("insert into reliability_events(user_id, delta, reason, task_id, created_at) "
                           "values (%s,%s,%s,%s,%s) on conflict do nothing",
                           (a["user_id"], pts, reason_for_points(pts), a["task_id"], clock.now()))


def record_missed_weeks(db, user_id):
    """-10 for every week whose deadline has passed with no pass and nothing still waiting for review."""
    cycle = active_cycle(db, user_id)
    if cycle is None:
        return
    now = clock.now()
    tasks = db.execute("select id, week_no from tasks where track = (select track from users where id = %s)",
                       (user_id,)).fetchall()
    for t in tasks:
        _, deadline = window(cycle, t["week_no"])
        if deadline > now:
            continue
        if db.execute("select 1 from reliability_events where user_id=%s and task_id=%s", (user_id, t["id"])).fetchone():
            continue
        # An on-time attempt still waiting for its review decides the week later, so skip it for now.
        if db.execute("select 1 from task_attempts where user_id=%s and task_id=%s and score is null "
                      "and not withdrawn and submitted_at <= %s", (user_id, t["id"], deadline)).fetchone():
            continue
        db.execute("insert into reliability_events(user_id, delta, reason, task_id, created_at) "
                   "values (%s,%s,'missed week',%s,%s) on conflict do nothing",
                   (user_id, MISSED_WEEK, t["id"], deadline))


def sync(db, user_id):
    finalize_due_attempts(db, user_id)
    record_missed_weeks(db, user_id)
