
import React, { useState, useEffect } from "react";
import { api } from "../lib/api";
import "./formatTime.css";

function parseWindowToSeconds(windowStr) {
  const match = windowStr.match(/(\d+)/);
  const days = match ? Number(match[1]) : 5;
  return days * 24 * 60 * 60;
}

function formatTime(totalSeconds) {
  const s = Math.max(0, totalSeconds);
  const d = Math.floor(s / 86400);
  const h = Math.floor((s % 86400) / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = s % 60;
  const pad = (n) => String(n).padStart(2, "0");

  return `${d}d ${pad(h)}:${pad(m)}:${pad(sec)}`;
}

export default function TaskDetail() {
  const [task, setTask] = useState({
    id: 1,
    title: "Plan a project kickoff",
    desc: "Create a clear starting point for your project team.",
    level: "1★ Beginner",
    window: "5 days",
    month: 1,
    cycle: 3,
  });

  const [secondsLeft, setSecondsLeft] = useState(
    parseWindowToSeconds("5 days")
  );

  const [isPaused, setIsPaused] = useState(false);
  const [checked, setChecked] = useState([false, false, false]);
  const [link, setLink] = useState("");
  const [submitted, setSubmitted] = useState(false);

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  // Read task ID and cycle from the URL hash
  useEffect(() => {
    const hash = window.location.hash;
    const queryString = hash.includes("?")
      ? hash.split("?")[1]
      : "";

    const params = new URLSearchParams(queryString);

    const taskId = Number(params.get("task")) || 1;
    const cycle = Number(params.get("cycle")) || 3;

    const fetchTask = async () => {
      try {
        setLoading(true);
        setError("");

        const response = await api(
          `/internship/tasks/${taskId}`,
          {
            method: "GET",
          }
        );

        const taskData = response.task || response.data || response;

        const loadedTask = {
          id: taskData.id || taskId,
          title: taskData.title || "Plan a project kickoff",
          desc:
            taskData.desc ||
            taskData.description ||
            "Create a clear starting point for your project team.",
          level: taskData.level || "1★ Beginner",
          window: taskData.window || "5 days",
          month: taskData.month || 1,
          cycle: taskData.cycle || cycle,
        };

        setTask(loadedTask);
        setSecondsLeft(parseWindowToSeconds(loadedTask.window));
      } catch (err) {
        console.error("Task loading error:", err);

        // Keep the default task visible if the API request fails.
        setError(
          "Could not load task details from the server. Showing the default task."
        );
      } finally {
        setLoading(false);
      }
    };

    fetchTask();
  }, []);

  // TASK TIMER
  useEffect(() => {
    if (isPaused || secondsLeft <= 0) return;

    const timer = setInterval(() => {
      setSecondsLeft((prev) => Math.max(0, prev - 1));
    }, 1000);

    return () => clearInterval(timer);
  }, [isPaused, secondsLeft]);

  const handlePause = () => {
    setIsPaused((prev) => !prev);
  };

  const handleFastForward = () => {
    setSecondsLeft((prev) => Math.max(0, prev - 3600));
  };

  const handleReset = () => {
    setSecondsLeft(parseWindowToSeconds(task.window));
    setIsPaused(false);
  };

  const toggleCheck = (index) => {
    setChecked((prev) =>
      prev.map((item, i) => (i === index ? !item : item))
    );
  };

  const doneCount = checked.filter(Boolean).length;
  const progress = Math.round((doneCount / 3) * 100);
  const canSubmit = doneCount === 3 && secondsLeft > 0;

  const handleSignOut = async () => {
    try {
      await api("/auth/logout", {
        method: "POST",
      });
    } catch (err) {
      console.error("Logout error:", err);
    } finally {
      localStorage.removeItem("bloomUser");
      localStorage.removeItem("bloomCycle");
      localStorage.removeItem("bloomCycleStarted");
      localStorage.removeItem("bloomToken");
      localStorage.removeItem("bloomLoggedIn");

      window.location.hash = "Login";
    }
  };

  // SUBMIT TASK TO BACKEND
  const handleSubmitForReview = async () => {
    if (!canSubmit) {
      alert(
        "Complete all 3 deliverables before you submit for review."
      );
      return;
    }

    if (!link.trim()) {
      alert("Please provide your project workspace link.");
      return;
    }

    try {
      setSubmitting(true);
      setError("");

      const response = await api(
        `/internship/tasks/${task.id}/submit`,
        {
          method: "POST",
          body: JSON.stringify({
            cycle: task.cycle,
            month: task.month,
            deliverables: [
              {
                title: "Project kickoff brief",
                completed: checked[0],
              },
              {
                title: "Milestone and responsibility plan",
                completed: checked[1],
              },
              {
                title: "Deliverable 3",
                completed: checked[2],
                link: link.trim(),
              },
            ],
            link: link.trim(),
          }),
        }
      );

      setSubmitted(true);

      // Save completion locally for the task board.
      const key = `bloomCompletedTasks_${task.cycle}`;
      const saved = JSON.parse(localStorage.getItem(key) || "[]");

      if (!saved.includes(task.id)) {
        localStorage.setItem(
          key,
          JSON.stringify([...saved, task.id])
        );
      }

      alert("Your task has been submitted for review!");

      window.location.hash =
        `internship-cycle?cycle=${task.cycle}`;
    } catch (err) {
      console.error("Task submission error:", err);
      setError(
        err.message || "Could not submit your task. Please try again."
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="task-page">
      {/* HEADER */}
      <header className="task-header">
        <div className="task-logo">BloomSpace</div>

        <nav className="task-nav">
          <a href="#portfolio">Portfolio</a>
          <a href="#dashboard">Dashboard</a>
          <a href="#analytics">Analytics</a>
          <a href="#roadmap">Roadmap</a>
          <a href="#certificate">Certificate</a>
          <a href="#resources">Resources</a>
          <a href="#community">Community Hub</a>
          <a href="#messages">Messages</a>
          <a href="#profile">Profile</a>
        </nav>

        <div className="task-top-right">
          <button
            className="task-rating-btn"
            onClick={() => (window.location.hash = "rating")}
          >
            ★ Rating
          </button>

          <button
            className="task-signout-btn"
            onClick={handleSignOut}
          >
            Sign out
          </button>
        </div>
      </header>

      <div className="task-dotted"></div>

      <main className="task-main">
        {loading && <p>Loading task details...</p>}

        {error && (
          <p style={{ color: "red", marginBottom: "15px" }}>
            {error}
          </p>
        )}

        {/* TASK CARD */}
        <section className="task-detail-card">
          <button
            className="task-back"
            onClick={() =>
              (window.location.hash =
                `internship-cycle?cycle=${task.cycle}`)
            }
          >
            ← BACK TO TASK BOARD
          </button>

          <div className="task-pills">
            <span className="task-pill">Task {task.id}</span>
            <span className="task-pill">{task.level}</span>
            <span className="task-pill">
              Window: {task.window}
            </span>
            <span className="task-pill">
              Month {task.month} of {task.cycle}
            </span>
          </div>

          <h1>{task.title}</h1>

          <p className="task-detail-sub">{task.desc}</p>

          {/* TIMER */}
          <div className="task-window-box">
            <div>
              <p className="task-window-label">TASK WINDOW</p>

              <p className="task-timer">
                {formatTime(secondsLeft)}
              </p>

              {secondsLeft === 0 && (
                <p className="task-expired">
                  Time don finish — Reset to try again
                </p>
              )}
            </div>

            <div className="task-window-actions">
              <button
                className="task-window-btn"
                onClick={handlePause}
              >
                {isPaused ? "▶ Resume" : "|| Pause"}
              </button>

              <button
                className="task-window-btn"
                onClick={handleFastForward}
              >
                → Fast-forward
              </button>

              <button
                className="task-window-btn"
                onClick={handleReset}
              >
                ↻ Reset
              </button>
            </div>
          </div>
        </section>

        {/* DELIVERABLES */}
        <section className="task-deliver-card">
          <div className="task-deliver-top">
            <p className="task-deliver-kicker">
              DELIVERABLES / OUTCOME CHECKLIST · {doneCount} OF 3
            </p>

            <span>{progress}%</span>
          </div>

          <div className="task-deliver-bar">
            <div
              className="task-deliver-fill"
              style={{ width: `${progress}%` }}
            ></div>
          </div>

          <p className="task-deliver-sub">
            Complete all three deliverables before submitting
            your task for review.
          </p>

          <div className="deliver-row">
            <div>
              <p className="deliver-title">
                {checked[0] ? "●" : "○"} Project kickoff brief
              </p>

              <p className="deliver-desc">
                Define the goal, stakeholders and expected outcome.
              </p>
            </div>

            <button
              className={
                checked[0] ? "deliver-btn done" : "deliver-btn"
              }
              onClick={() => toggleCheck(0)}
              disabled={submitted}
            >
              {checked[0] ? "✓ Done" : "Check & submit"}
            </button>
          </div>

          <div className="deliver-row">
            <div>
              <p className="deliver-title">
                {checked[1] ? "●" : "○"} Milestone and responsibility plan
              </p>

              <p className="deliver-desc">
                List the key steps, owners and target dates.
              </p>
            </div>

            <button
              className={
                checked[1] ? "deliver-btn done" : "deliver-btn"
              }
              onClick={() => toggleCheck(1)}
              disabled={submitted}
            >
              {checked[1] ? "✓ Done" : "Check & submit"}
            </button>
          </div>

          <div className="deliver-row">
            <div>
              <p className="deliver-title">
                {checked[2] ? "●" : "○"} Deliverable 3 (link)
              </p>

              <p className="deliver-desc">
                Share a link to your project workspace.
              </p>
            </div>

            <div className="deliver-link-row">
              <input
                className="deliver-input"
                placeholder="https://..."
                value={link}
                onChange={(e) => {
                  setLink(e.target.value);
                  if (checked[2]) {
                    setChecked((prev) =>
                      prev.map((item, i) =>
                        i === 2 ? false : item
                      )
                    );
                  }
                }}
                disabled={submitted}
              />

              <button
                className={
                  checked[2]
                    ? "deliver-btn done"
                    : "deliver-btn white-btn"
                }
                disabled={submitted}
                onClick={() => {
                  if (!link.trim()) {
                    alert("Paste your link first");
                    return;
                  }

                  toggleCheck(2);
                }}
              >
                {checked[2] ? "✓ Done" : "Submit link"}
              </button>
            </div>
          </div>

          <div className="deliver-bottom">
            <span>
              {3 - doneCount} DELIVERABLES OUTSTANDING
            </span>

            <button
              className={
                canSubmit
                  ? "submit-review-btn active"
                  : "submit-review-btn"
              }
              onClick={handleSubmitForReview}
              disabled={submitting || submitted}
            >
              {submitting
                ? "Submitting..."
                : submitted
                ? "✓ Submitted"
                : "Submit task for review"}
            </button>
          </div>

          {!canSubmit && (
            <p className="submit-note">
              Timer must still dey run + all 3 deliverables must
              dey done before you fit submit.
            </p>
          )}
        </section>
      </main>
    </div>
  );
}
