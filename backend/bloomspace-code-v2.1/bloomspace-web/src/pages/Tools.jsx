import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";

export default function Tools() {
  const [tools, setTools] = useState([]);
  useEffect(() => { api("/tools").then(setTools).catch(() => setTools([])); }, []);
  return (
    <div className="card">
      <h1>Tools you need for your track</h1>
      <p>These run on your own computer, not inside BloomSpace. Get them ready before your first task.</p>
      <ul>
        {tools.map((t) => <li key={t.id}><b>{t.name}</b>: {t.why}</li>)}
      </ul>
      <Link to="/dashboard">Go to my dashboard</Link>
    </div>
  );
}
