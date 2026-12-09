import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";

vi.mock("../lib/api", () => ({ api: vi.fn() }));
const refresh = vi.fn();
vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({ user: { full_name: "Ada Obi", reliability: 100, reliability_stars: 5 }, refresh, loading: false }),
}));

import { api } from "../lib/api";
import Signup from "../pages/Signup";
import Dashboard from "../pages/Dashboard";
import Tools from "../pages/Tools";
import StarRating from "../components/StarRating";
import ProtectedRoute from "../components/ProtectedRoute";

const wrap = (ui) => render(<MemoryRouter>{ui}</MemoryRouter>);
beforeEach(() => { api.mockReset(); refresh.mockReset(); });

async function reachStep3(user) {
  await user.type(screen.getByPlaceholderText("Full name"), "Ada Obi");
  await user.type(screen.getByPlaceholderText("Email"), "ada@example.com");
  await user.type(screen.getByPlaceholderText(/Password/), "longpassword1");
  await user.click(screen.getByText("Continue"));
  await user.type(screen.getByPlaceholderText("Invite code"), "DILP123");
  await user.click(screen.getByText("Send my email code"));
}

test("sign-up goes details -> invite -> emailed code -> dashboard", async () => {
  const user = userEvent.setup();
  api.mockResolvedValue({ email: "ada@example.com" });
  wrap(<Signup />);
  await reachStep3(user);
  expect(await screen.findByText(/Step 3 of 4/)).toBeInTheDocument();
  expect(api).toHaveBeenCalledWith("/auth/signup", expect.objectContaining({ method: "POST" }));
  await user.type(screen.getByPlaceholderText("6-digit code"), "123456");
  await user.click(screen.getByText("Verify"));
  expect(await screen.findByText(/Step 4 of 4/)).toBeInTheDocument();
  expect(refresh).toHaveBeenCalled();
});

test("a wrong invite code shows the server's message", async () => {
  const user = userEvent.setup();
  api.mockRejectedValue(new Error("Invalid or used-up invite code"));
  wrap(<Signup />);
  await reachStep3(user);
  expect(await screen.findByRole("alert")).toHaveTextContent("Invalid or used-up invite code");
  expect(screen.getByText(/Step 2 of 4/)).toBeInTheDocument();
});

test("a wrong emailed code shows the error and stays on step 3", async () => {
  const user = userEvent.setup();
  api.mockResolvedValueOnce({ email: "ada@example.com" }).mockRejectedValueOnce(new Error("Wrong or expired code"));
  wrap(<Signup />);
  await reachStep3(user);
  await user.type(await screen.findByPlaceholderText("6-digit code"), "000000");
  await user.click(screen.getByText("Verify"));
  expect(await screen.findByRole("alert")).toHaveTextContent("Wrong or expired code");
});

test("Google route skips the password and goes to the invite step", async () => {
  const user = userEvent.setup();
  wrap(<Signup />);
  await user.click(screen.getByText("Use Google instead"));
  expect(screen.getByText(/Step 2 of 4/)).toBeInTheDocument();
  expect(screen.queryByPlaceholderText(/Password/)).not.toBeInTheDocument();
  expect(screen.getByText(/Google sign-up is off/)).toBeInTheDocument();   // no client id in tests
});

const task = (over) => ({ id: 1, week_no: 1, title: "Understand the programme", brief: "b", stars: 1,
  locked: false, deadline: "2026-11-30T00:00:00+01:00", ...over });

test("a new student sees the Preparation card and locked tasks", async () => {
  api.mockResolvedValue({ current_week: 0, opens_at: "2026-11-23T00:00:00+01:00", tasks: [task({ locked: true })] });
  wrap(<Dashboard />);
  expect(await screen.findByText("Preparation days")).toBeInTheDocument();
  expect(screen.getByText(/get all your tools ready/)).toBeInTheDocument();
  expect(screen.getByText("Locked")).toBeDisabled();
});

test("in week 1 only the current task can be accepted", async () => {
  api.mockResolvedValue({ current_week: 1, opens_at: "x", tasks: [task(), task({ id: 2, week_no: 2, locked: true })] });
  wrap(<Dashboard />);
  expect(await screen.findByText("Accept task")).toBeEnabled();
  expect(screen.queryByText("Preparation days")).not.toBeInTheDocument();
  expect(screen.getByText("Locked")).toBeDisabled();
});

test("the Tools page lists the tools", async () => {
  api.mockResolvedValue([{ id: 1, name: "Trello or Notion", why: "Task boards" }]);
  wrap(<Tools />);
  await waitFor(() => expect(screen.getByText(/Trello or Notion/)).toBeInTheDocument());
});

test("stars say how many out of five, not just colour", () => {
  render(<StarRating value={3} />);
  expect(screen.getByLabelText("3 out of 5 stars")).toBeInTheDocument();
});
