# Decisions to confirm (one line each, with why)

1. Withdrawing inside the 1-hour window does NOT use up an attempt. (The guide does not say.) Change: count withdrawn rows in routers/work.py.
2. Submit needs EVERY required deliverable to verify. Otherwise a student could burn an attempt on empty work. Change: check_deliverables().
3. A student cannot send a new attempt while the last one is waiting for its review.
4. Late work (after the deadline) is accepted for feedback only: labelled "late, not counted", the week stays missed (-10).
5. An attempt submitted before the deadline but reviewed after it still counts: the Submit moment decides. The -10 job waits until that review is done.
6. Missed weeks are recorded lazily (whenever a student's data is read) AND by `python -m app.jobs`. The database allows one event per student per task, so running twice is safe.
7. Only FUTURE weeks are locked on the task list (v2 locked everything except the current week, which hid past results).
8. Sign-up on a Monday: rules.next_monday_wat() sends it to the NEXT Monday. The team rule says non-Monday sign-ups wait for Monday, so confirm what a Monday sign-up should do.
9. "Reject task" is not built: the guide does not say what rejecting does to the week. The workspace has an Exit modal only.
10. The reviewer is a STAND-IN unless ANTHROPIC_API_KEY is set. The Claude reviewer code is written but NOT tested against the live API.
11. File uploads: the API checks name, type and size sent by the browser. Real storage and virus scanning are still to do.
