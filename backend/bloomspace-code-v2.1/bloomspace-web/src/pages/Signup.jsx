import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import ProgressBar from "../components/ProgressBar";
import GoogleButton from "../components/GoogleButton";

const STEPS = ["Account details", "Invite code", "Email code", "Enter dashboard"];

export default function Signup() {
  const navigate = useNavigate();
  const { refresh } = useAuth();
  const [step, setStep] = useState(1);
  const [mode, setMode] = useState("password");     // "password" or "google"
  const [error, setError] = useState("");
  const [code, setCode] = useState("");
  const [form, setForm] = useState({
    full_name: "", email: "", password: "", track: "programme_coordinator", invite_code: "",
  });

  // update("email") returns a function that saves what the user typed into form.email
  const update = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  async function send(path, body) {              // both sign-up routes end the same way
    try {
      const res = await api(path, { method: "POST", body: JSON.stringify(body) });
      setForm((f) => ({ ...f, email: res.email }));
      setError("");
      setStep(3);
    } catch (err) {
      setError(err.message);
    }
  }
  const sendDetails = () => send("/auth/signup", form);
  const sendGoogle = (id_token) =>
    send("/auth/google", { id_token, track: form.track, invite_code: form.invite_code });

  async function verifyEmail() {                 // right code = signed in
    try {
      await api("/auth/verify-code", {
        method: "POST", body: JSON.stringify({ email: form.email, code }),
      });
      await refresh();
      setError("");
      setStep(4);
    } catch (err) {
      setError(err.message);
    }
  }
  const resend = () =>
    api("/auth/send-code", { method: "POST", body: JSON.stringify({ email: form.email }) })
      .catch((err) => setError(err.message));

  return (
    <div className="card">
      <p>Step {step} of 4: {STEPS[step - 1]}</p>
      <ProgressBar value={(step / 4) * 100} label="Sign-up progress" />
      {step === 1 && (
        <>
          <select aria-label="Track" value={form.track} onChange={update("track")}>
            <option value="product_design">Product Design</option>
            <option value="programme_coordinator">Programme Coordinator</option>
          </select>
          {mode === "password" && (
            <>
              <input placeholder="Full name" value={form.full_name} onChange={update("full_name")} />
              <input placeholder="Email" value={form.email} onChange={update("email")} />
              <input type="password" placeholder="Password (8+ characters)"
                     value={form.password} onChange={update("password")} />
              <button className="btn" onClick={() => setStep(2)}>Continue</button>
              <button className="btn" onClick={() => { setMode("google"); setStep(2); }}>
                Use Google instead
              </button>
            </>
          )}
        </>
      )}
      {step === 2 && (
        <>
          <input placeholder="Invite code" value={form.invite_code} onChange={update("invite_code")} />
          {error && <p role="alert">{error}</p>}
          <button className="btn" onClick={() => { setMode("password"); setStep(1); }}>Back</button>
          {mode === "password"
            ? <button className="btn" onClick={sendDetails}>Send my email code</button>
            : <GoogleButton onToken={sendGoogle} />}
        </>
      )}
      {step === 3 && (
        <>
          <p>We sent a 6-digit code to {form.email}. It expires in 10 minutes.</p>
          <input placeholder="6-digit code" value={code} onChange={(e) => setCode(e.target.value)} />
          {error && <p role="alert">{error}</p>}
          <button className="btn" onClick={resend}>Resend code</button>
          <button className="btn" onClick={verifyEmail}>Verify</button>
        </>
      )}
      {step === 4 && (
        <button className="btn" onClick={() => navigate("/tools")}>See the tools I need</button>
      )}
    </div>
  );
}
