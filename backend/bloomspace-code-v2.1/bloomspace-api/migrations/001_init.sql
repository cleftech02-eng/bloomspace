create extension if not exists pgcrypto;
create type track as enum
  ('product_design','programme_coordinator');

create table users (
  id uuid primary key default gen_random_uuid(),
  full_name text not null,
  email text not null unique,
  password_hash text,                       -- empty for Google sign-up
  google_id text unique,
  email_verified boolean not null default false,
  track track not null,
  created_at timestamptz not null default now()
);
create table invite_codes (
  code text primary key,
  max_uses int not null default 100,
  uses int not null default 0,
  expires_at timestamptz
);
create table verification_codes (
  id uuid primary key default gen_random_uuid(),
  email text not null,
  code_hash text not null,
  expires_at timestamptz not null,
  attempts int not null default 0,
  used boolean not null default false
);
create table tasks (
  id serial primary key,
  track track not null,
  week_no int not null check (week_no between 1 and 13),
  title text not null,
  brief text not null,
  stars int not null default 1 check (stars between 1 and 5),
  deliverables jsonb not null,
  rubric text not null,
  unique (track, week_no)
);
create table cycles (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references users(id) on delete cascade,
  duration_months int not null default 3 check (duration_months = 3),
  start_monday timestamptz not null,        -- first Monday 00:00 Nigerian time
  status text not null default 'active' check (status in ('active','reset','complete'))
);
create unique index one_active_cycle_per_user on cycles(user_id) where status = 'active';
create table task_attempts (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references users(id) on delete cascade,
  task_id int not null references tasks(id),
  attempt_no int not null check (attempt_no between 1 and 3),
  submitted_at timestamptz not null default now(),
  edit_until timestamptz not null,          -- submitted_at + 1 hour
  withdrawn boolean not null default false,
  score int check (score between 0 and 100),
  feedback text,
  reviewed_by text,                         -- 'ai' or 'mentor'
  late boolean not null default false,
  unique (user_id, task_id, attempt_no)
);
create table reliability_events (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references users(id) on delete cascade,
  delta int not null,
  reason text not null,
  created_at timestamptz not null default now()
);
create table tools (
  id serial primary key,
  track track not null,
  name text not null,
  why text not null
);

insert into invite_codes(code) values ('DILP123');
insert into tasks(track, week_no, title, brief, stars, deliverables, rubric) values
 ('product_design',1,'Map the user''s journey','Draw how a student moves through BloomSpace from sign-up to portfolio and list where they could get stuck.',1,'[{"name": "User flow (Figma link or image)", "type": "link"}, {"name": "Pain points list", "type": "tool"}]'::jsonb,'The flow covers sign-up, learning, a weekly task, submit, review and portfolio.
At least 5 pain points, each tied to a specific step in the flow.
The flow is readable: one idea per box, arrows show direction.'),
 ('product_design',2,'Create a simple style guide','Choose colours, a font and spacing steps for a student app and explain each choice.',1,'[{"name": "Tokens sheet: colours, type, spacing, corner radius", "type": "file"}, {"name": "Short note explaining the choices", "type": "tool"}]'::jsonb,'Colours are written as hex codes; text and background have enough contrast.
Body text is at least 16px equivalent; spacing uses a small set of steps.
The note gives a reason for each choice, not just a description.'),
 ('product_design',3,'Design the component kit','Design Button, Card, Input and ProgressBar in Figma with hover, disabled and error versions.',2,'[{"name": "Figma components link", "type": "link"}, {"name": "States checklist (default, hover, disabled, error)", "type": "tool"}]'::jsonb,'All four components exist as real Figma components, not loose shapes.
Each component has the required states, and names are clear (Button/Primary).
Colours and spacing come from the tokens sheet.'),
 ('product_design',4,'Wireframe the key screens','Make low-fidelity wireframes for Login, Dashboard and Task workspace, designed phone-first.',2,'[{"name": "Low-fi wireframes (Figma link)", "type": "link"}, {"name": "Design rationale memo", "type": "tool"}]'::jsonb,'Three screens, drawn narrow-first, using boxes and text only.
Locked, empty and error states are shown at least once.
The memo explains three decisions and why they help a student.'),
 ('product_design',5,'Test it with three people','Ask three people to finish one task on your wireframes, record what went wrong, then fix the biggest problems.',2,'[{"name": "Usability notes from three people", "type": "tool"}, {"name": "Revised screens (Figma link)", "type": "link"}, {"name": "Change log: problem, fix, why", "type": "tool"}]'::jsonb,'Notes cover three different people and say what each one did, not what they felt.
At least three problems are fixed in the revised screens.
The change log links every fix to a problem found in testing.'),
 ('programme_coordinator',1,'Understand the programme','Read the BloomSpace overview and write a one-page summary of what the programme does and who is involved.',1,'[{"name": "Programme overview one-pager", "type": "file"}, {"name": "Stakeholder list: who, role, what they need", "type": "tool"}]'::jsonb,'The one-pager states the goal, who it is for, and how a week works.
At least 5 stakeholders, each with a clear role and need.
Plain language, one page, no copied paragraphs.'),
 ('programme_coordinator',2,'Clean and summarise the attendance sheet','You are given a messy attendance sheet. Fix the errors, log every fix, and report what it shows.',1,'[{"name": "Cleaned attendance sheet", "type": "file"}, {"name": "Cleaning log: row, problem, fix", "type": "tool"}, {"name": "Three-line summary of what you found", "type": "tool"}]'::jsonb,'Planted mistakes (duplicates, mixed dates, misspelt names, blanks) are found and fixed.
Every fix is in the log, so a reviewer can check it against the answer key.
The summary gives attendance rate and one clear observation.'),
 ('programme_coordinator',3,'Plan the four-week schedule','Build a four-week calendar for a small programme with sessions, deadlines and reviews, and spot clashes.',2,'[{"name": "Four-week programme calendar", "type": "file"}, {"name": "Risk and clash list with a fix for each", "type": "tool"}]'::jsonb,'The calendar shows sessions, deadlines and reviews with owners and times.
At least 3 real clashes or risks are named, for example public holidays or exams.
Every risk has a practical fix.'),
 ('programme_coordinator',4,'Run a kickoff meeting','Prepare and run a 30-minute kickoff for a team of 3 to 5 people, then follow up.',2,'[{"name": "Meeting agenda", "type": "file"}, {"name": "Minutes with decisions and action owners", "type": "tool"}, {"name": "Follow-up email draft", "type": "tool"}]'::jsonb,'The agenda has times, a goal and who leads each item.
Minutes list decisions and actions, each with an owner and a date.
The email is short, polite, and lists the actions clearly.'),
 ('programme_coordinator',5,'Report progress','Track a small project on a board and report progress to a stakeholder in one page.',2,'[{"name": "One-page progress report", "type": "file"}, {"name": "Task board with done, doing and next", "type": "tool"}, {"name": "Next-week plan", "type": "tool"}]'::jsonb,'The report says what is done, what is late, and what help is needed.
The board matches the report: nothing in the report is missing from the board.
The next-week plan has clear, achievable tasks with owners.');
insert into tools(track, name, why) values
 ('product_design','Figma account','Flows, wireframes, components, prototype'),
 ('product_design','A phone for testing','Usability tests with three people'),
 ('product_design','A spreadsheet or document app','Tokens sheet and notes'),
 ('programme_coordinator','Microsoft Excel or Google Sheets','Attendance sheet, calendar and trackers'),
 ('programme_coordinator','Word or Google Docs, and PowerPoint or Slides','One-pagers, minutes and reports'),
 ('programme_coordinator','Google Meet or Zoom','Run the kickoff meeting'),
 ('programme_coordinator','Trello or Notion','Task boards');
