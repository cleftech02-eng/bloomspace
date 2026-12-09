# Run by cron every Monday just after 00:00 WAT:   python -m app.jobs
# (The API also does the same work lazily, so the numbers are right even if cron is late.)
import psycopg
from psycopg.rows import dict_row
from app.config import settings
from app.services import finalize_due_attempts, record_missed_weeks


def run():
    with psycopg.connect(settings.database_url, row_factory=dict_row, autocommit=True) as db:
        finalize_due_attempts(db)
        for u in db.execute("select distinct user_id from cycles where status = 'active'").fetchall():
            record_missed_weeks(db, u["user_id"])


if __name__ == "__main__":
    run()
    print("weekly job done")
