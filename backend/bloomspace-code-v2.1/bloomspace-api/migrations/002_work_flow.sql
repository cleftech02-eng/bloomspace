-- Step 5-8 tables: submissions, one reliability event per task, task acceptance.
-- Run after 001_init.sql:  psql $DATABASE_URL -f migrations/002_work_flow.sql

-- A withdrawn attempt keeps its number, so a new attempt can be number 4 in the table.
-- The "max 3 attempts" rule is enforced in the code (non-withdrawn attempts only).
alter table task_attempts drop constraint if exists task_attempts_attempt_no_check;
alter table task_attempts add constraint attempt_no_positive check (attempt_no >= 1);
alter table task_attempts add column if not exists submission jsonb not null default '[]';

-- Link every reliability event to the task it came from (null = older rows).
alter table reliability_events add column if not exists task_id int references tasks(id);
-- The database itself guarantees ONE pass-or-missed event per student per task.
create unique index if not exists one_event_per_task
    on reliability_events(user_id, task_id) where task_id is not null;

create table if not exists task_accepts (
    user_id uuid not null references users(id) on delete cascade,
    task_id int not null references tasks(id),
    accepted_at timestamptz not null default now(),
    primary key (user_id, task_id)
);
