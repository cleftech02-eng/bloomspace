# BloomSpace starter (version 2.1)
Two intern tracks: Product Design and Programme Coordinator. Read BloomSpace_Build_Guide_v2.pdf first.
Version 2.1 adds build-order steps 5 to 8 on the backend and the task workspace on the frontend.

## API (needs Python 3.12 and Postgres 16)
    cd bloomspace-api
    python -m venv venv && source venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env            # then fill in the Brevo key and Google client id
    psql postgresql://postgres:dev@localhost:5432/bloomspace -f migrations/001_init.sql
    psql postgresql://postgres:dev@localhost:5432/bloomspace -f migrations/002_work_flow.sql
    python -m pytest -q             # 51 passed
    uvicorn app.main:app --reload   # http://localhost:8000/docs
    python -m app.jobs              # the Monday job (optional: the API also does this work on its own)

## Web (needs Node.js)
    cd bloomspace-web
    npm install
    cp .env.example .env
    npm run dev                     # http://localhost:5173
    npx vitest run                  # 19 passed

## What is new in 2.1
Backend: accept a task, submit deliverables (checked on the server), 1-hour edit / withdraw window, "send for review now",
3 attempts, review and 70 pass mark, reliability events (+3 / +2 / +1 by Submit time, -10 missed week), the
Monday missed-week job, the certificate check, late work labelled "late, not counted".
Frontend: Task workspace page (deadline in WAT, deliverables by type, progress bar, 1-hour countdown, result panel,
Exit modal) and the components Button, Badge, Input, Modal, Tabs. The Dashboard now opens the workspace.

## Not built yet
Real file uploads and storage (files are checked by name and size only), the real AI reviewer test with the live Claude
API, mentor override, notes pad and Kanban tools, learning modules and quiz, community and messages, AI mentor,
rate limiting, weeks 6 to 13 of task content. Read DECISIONS.md for choices the team must confirm.
