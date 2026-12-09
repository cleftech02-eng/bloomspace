import tasksMock from "../mocks/tasks.json";
import meMock from "../mocks/me.json";
import toolsMock from "../mocks/tools.json";
import taskMock from "../mocks/task.json";

const BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
const USE_MOCKS = import.meta.env.VITE_USE_MOCKS === "true";
const MOCKS = { "/tasks": tasksMock, "/me": meMock, "/tools": toolsMock, "/tasks/1": taskMock };

export async function api(path, options = {}) {
  if (USE_MOCKS && MOCKS[path] && !options.method) return MOCKS[path];
  const res = await fetch(BASE + path, {
    credentials: "include",             // sends the login cookie with every request
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail ?? "Something went wrong"); // FastAPI puts the message in "detail"
  }
  return res.status === 204 ? null : res.json();
}
