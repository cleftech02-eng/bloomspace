import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import StarRating from "../components/StarRating";
import ProgressBar from "../components/ProgressBar";
import Badge from "../components/Badge";

const wat = (iso) => new Date(iso).toLocaleString("en-NG", { timeZone: "Africa/Lagos" });

export default function Dashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  useEffect(() => { api("/tasks").then(setData).catch(() => setData(null)); }, []);
  // Accepting records the start. If it is refused (for example the week is over and the student only
  // wants feedback on late work) we still open the workspace: the server decides what is allowed there.
  async function openTask(t) {
    if (!t.accepted && !t.result) await api(`/tasks/${t.id}/accept`, { method: "POST" }).catch(() => {});
    navigate(`/tasks/${t.id}`);
  }

  return (
    <div>
      <div className="card">
        <h1>Welcome, {user.full_name}</h1>
        <p>Reliability: {user.reliability}% ({user.reliability_stars} stars)</p>
        <ProgressBar value={user.reliability} label="Reliability rating" />
      </div>
      {data && data.current_week === 0 && (
        <div className="card">
          <h3>Preparation days</h3>
          <p>Your first task opens on {wat(data.opens_at)}. Get acquainted with the learning
             part, use these days to prepare, and get all your tools ready.</p>
          <Link to="/tools">See the tools you need</Link>
        </div>
      )}
      {data?.tasks.map((t) => (
        <div className="card" key={t.id}>
          <h3>Week {t.week_no}: {t.title} <StarRating value={t.stars} /></h3>
        {t.result && <Badge tone={t.result === "passed" ? "success" : "error"}>{t.result === "passed" ? "Passed" : "Missed week"}</Badge>}
          <p>{t.brief}</p>
          {!t.locked && <p>Deadline: {wat(t.deadline)}</p>}
          <button className="btn" disabled={t.locked}>
            {t.locked ? "Locked" : "Accept task"}
          </button>
        </div>
      ))}
    </div>
  );
}
