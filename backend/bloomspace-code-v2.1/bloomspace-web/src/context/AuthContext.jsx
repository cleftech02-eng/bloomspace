import { createContext, useContext, useEffect, useState } from "react";
import { api } from "../lib/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  // On every page load, ask the server "who am I?" (this is why refresh keeps you signed in)
  useEffect(() => {
    api("/me").then(setUser).catch(() => setUser(null)).finally(() => setLoading(false));
  }, []);

  async function refresh() { setUser(await api("/me")); }   // call after verify-code or login
  async function login(email, password) {
    await api("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) });
    await refresh();
  }
  async function logout() {
    await api("/auth/logout", { method: "POST" });
    setUser(null);
  }
  return (
    <AuthContext.Provider value={{ user, loading, login, logout, refresh }}>
      {children}
    </AuthContext.Provider>
  );
}
export const useAuth = () => useContext(AuthContext);
