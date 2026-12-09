// ---------------------------------------------------------------
// BloomSpace API helper
// - Every backend call in the app goes through api()
// - Turns raw browser errors ("Failed to fetch") into plain messages
// - Retries when the Render server is still waking up
// ---------------------------------------------------------------

// Production variable: VITE_API_BASE_URL (e.g. https://intern-net-od5a.onrender.com/api/v1).
// VITE_API_URL is still accepted for backwards compatibility with older .env files.
const BASE_URL = (import.meta.env.VITE_API_BASE_URL || import.meta.env.VITE_API_URL || "").replace(/\/+$/, "");

// Cookies are sent by default, because the login cookie needs them.
// The backend must list your exact site URL in CORS and allow credentials.
// Set VITE_API_CREDENTIALS=false only if your backend allows every origin (*) and logs in by token.
const USE_COOKIES = import.meta.env.VITE_API_CREDENTIALS !== "false";

const REQUEST_TIMEOUT_MS = 30000; // wait up to 30s for each attempt
const RETRY_DELAYS_MS = [3000, 6000, 10000]; // pauses before retry 1, 2, 3
const WAKING_STATUSES = new Set([502, 503, 504]); // what Render sends while waking

export const NETWORK_ERROR_MESSAGE =
  "We couldn't reach the BloomSpace server. Please check your internet connection and try again in a moment.";

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

const readToken = () => {
  try {
    return localStorage.getItem("bloomToken");
  } catch {
    return null;
  }
};

// Works with FastAPI ({detail: "..."} or a list of validation errors)
// and with {message} / {error} style backends.
function readableError(data, status) {
  const detail = data?.detail;

  if (typeof detail === "string" && detail.trim()) return detail;

  if (Array.isArray(detail) && detail.length) {
    const first = detail[0] || {};
    const field = Array.isArray(first.loc) ? first.loc[first.loc.length - 1] : "";
    const msg = first.msg || "Invalid input";
    return field && field !== "body" ? `${field}: ${msg}` : msg;
  }

  if (typeof data?.message === "string" && data.message.trim()) return data.message;
  if (typeof data?.error === "string" && data.error.trim()) return data.error;

  if (WAKING_STATUSES.has(status))
    return "The BloomSpace server is starting up. Please wait a few seconds and try again.";
  if (status === 401) return "Your details were not accepted, or your session has expired.";
  if (status === 403) return "You don't have permission to do that.";
  if (status === 404) return "We couldn't find what you were looking for.";
  if (status === 429) return "Too many attempts. Please wait a moment and try again.";
  if (status >= 500) return "Something went wrong on our side. Please try again shortly.";
  return `Request failed (${status}). Please try again.`;
}

export async function api(endpoint, options = {}) {
  if (!BASE_URL) {
    console.error("VITE_API_BASE_URL (or VITE_API_URL) is missing. Add it to .env (local) or Vercel's Environment tab (live), then rebuild.");
    throw new Error("The app isn't connected to its server yet. Please contact the BloomSpace team.");
  }

  const url = `${BASE_URL}/${String(endpoint).replace(/^\/+/, "")}`;
  const token = readToken();
  const hasBody = options.body !== undefined && options.body !== null;

  const headers = {
    Accept: "application/json",
    ...(hasBody ? { "Content-Type": "application/json" } : {}),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...options.headers,
  };

  let lastError;

  for (let attempt = 0; attempt <= RETRY_DELAYS_MS.length; attempt++) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
    const canRetry = attempt < RETRY_DELAYS_MS.length;

    try {
      const response = await fetch(url, {
        ...options,
        headers,
        signal: controller.signal,
        ...(USE_COOKIES ? { credentials: "include" } : {}),
      });
      clearTimeout(timer);

      // Server is asleep / restarting: wait and try again.
      if (WAKING_STATUSES.has(response.status) && canRetry) {
        window.dispatchEvent(new Event("bloom:waking"));
        await sleep(RETRY_DELAYS_MS[attempt]);
        continue;
      }

      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        const error = new Error(readableError(data, response.status));
        error.status = response.status;
        error.data = data;
        throw error; // real answer from the server: don't retry
      }

      window.dispatchEvent(new Event("bloom:awake"));
      return data;
    } catch (err) {
      clearTimeout(timer);

      if (err.status) throw err; // HTTP error from the server, already readable

      // No answer at all (offline, server asleep, CORS block, timeout).
      lastError = err;
      if (canRetry) {
        window.dispatchEvent(new Event("bloom:waking"));
        await sleep(RETRY_DELAYS_MS[attempt]);
        continue;
      }
    }
  }

  console.error("API unreachable:", url, lastError);
  const error = new Error(NETWORK_ERROR_MESSAGE);
  error.code = "NETWORK";
  throw error;
}

// Sends a harmless request on page load so a sleeping Render server starts waking up
// before the visitor reaches a form. no-cors means it can never show a CORS error.
export function warmUpServer() {
  if (!BASE_URL) return;
  fetch(`${BASE_URL}/`, { mode: "no-cors", cache: "no-store" }).catch(() => {});
}
