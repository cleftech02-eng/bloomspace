import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();                    // stop the browser reloading the page
    try {
      await login(email, password);
      navigate("/dashboard");
    } catch (err) {
      setError(err.message);
    }
  }
  return (
    <form className="card" onSubmit={handleSubmit}>
      <h1>Log in</h1>
      <input value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email" />
      <input type="password" value={password} placeholder="Password"
             onChange={(e) => setPassword(e.target.value)} />
      {error && <p role="alert">{error}</p>}
      <button className="btn">Log in</button>
    </form>
  );
}
