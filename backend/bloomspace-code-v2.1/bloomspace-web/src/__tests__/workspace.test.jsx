import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";

vi.mock("../lib/api", () => ({ api: vi.fn() }));
import { api } from "../lib/api";
import TaskWorkspace from "../pages/TaskWorkspace";
import Button from "../components/Button";
import Modal from "../components/Modal";
import Tabs from "../components/Tabs";
import Badge from "../components/Badge";
import Input from "../components/Input";

const task = { id: 1, week_no: 1, title: "Understand the programme", brief: "Write a summary.", stars: 1,
  deliverables: [{ name: "Overview", type: "file" }, { name: "Stakeholders", type: "tool" }, { name: "Board", type: "link" }] };
const base = { task, opens_at: "2026-11-23T00:00:00+01:00", deadline: "2026-11-30T00:00:00+01:00",
  state: "open", accepted: true, attempts_left: 3, attempts: [] };
const attempt = (over) => ({ id: "a1", attempt_no: 1, withdrawn: false, score: null, feedback: null, late: false,
  editable: true, passed: false, progress: 100, edit_until: new Date(Date.now() + 3600e3).toISOString(), ...over });

const show = () => render(
  <MemoryRouter initialEntries={["/tasks/1"]}>
    <Routes>
      <Route path="/tasks/:id" element={<TaskWorkspace />} />
      <Route path="/dashboard" element={<p>Dashboard page</p>} />
    </Routes>
  </MemoryRouter>);

beforeEach(() => api.mockReset());

test("shows the deadline in Nigerian time and an input for each deliverable type", async () => {
  api.mockResolvedValue(base);
  show();
  expect(await screen.findByText(/Nigerian time/)).toBeInTheDocument();
  expect(screen.getByText(/Overview \(file\)/)).toBeInTheDocument();
  expect(screen.getByLabelText(/Stakeholders \(notes pad\)/)).toBeInTheDocument();
  expect(screen.getByLabelText(/Board \(https link\)/)).toBeInTheDocument();
  expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "0");
});

test("submit sends the typed deliverables to the server", async () => {
  const user = userEvent.setup();
  api.mockResolvedValue(base);
  show();
  await user.type(await screen.findByLabelText(/Stakeholders/), "Ada, coordinator");
  await user.type(screen.getByLabelText(/Board/), "https://trello.com/b/x");
  await user.click(screen.getByText("Submit"));
  const call = api.mock.calls.find((c) => c[0] === "/tasks/1/submit");
  expect(call[1].method).toBe("POST");
  expect(JSON.parse(call[1].body).deliverables[1]).toEqual({ name: "Stakeholders", value: "Ada, coordinator" });
});

test("a server error such as an invalid link is shown in red", async () => {
  const user = userEvent.setup();
  api.mockImplementation((path) => path === "/tasks/1/submit"
    ? Promise.reject(new Error("These deliverables are missing or not valid: Board")) : Promise.resolve(base));
  show();
  await user.click(await screen.findByText("Submit"));
  expect(await screen.findByRole("alert")).toHaveTextContent("not valid: Board");
});

test("inside the edit hour: countdown with Edit, Withdraw and Send for review now; the form is hidden", async () => {
  api.mockResolvedValue({ ...base, attempts_left: 2, attempts: [attempt()] });
  show();
  expect(await screen.findByLabelText("edit time left")).toHaveTextContent(/^(59|60):\d\d$/);
  expect(screen.getByText("Edit")).toBeInTheDocument();
  expect(screen.getByText("Withdraw")).toBeInTheDocument();
  expect(screen.getByText("Send for review now")).toBeInTheDocument();
  expect(screen.queryByText("Submit")).not.toBeInTheDocument();
});

test("Withdraw and Send for review now call the right endpoints", async () => {
  const user = userEvent.setup();
  api.mockResolvedValue({ ...base, attempts_left: 2, attempts: [attempt()] });
  show();
  await user.click(await screen.findByText("Withdraw"));
  expect(api).toHaveBeenCalledWith("/attempts/a1/withdraw", { method: "POST" });
  await user.click(await screen.findByText("Send for review now"));
  expect(api).toHaveBeenCalledWith("/attempts/a1/send-for-review", { method: "POST" });
});

test("a score under 70 shows feedback, attempts left, and the form again", async () => {
  api.mockResolvedValue({ ...base, attempts_left: 2, attempts: [attempt({ score: 55, feedback: "Add more detail.", editable: false })] });
  show();
  expect(await screen.findByText("Result: 55 / 100")).toBeInTheDocument();
  expect(screen.getByText(/Under 70/)).toBeInTheDocument();
  expect(screen.getByText("Add more detail.")).toBeInTheDocument();
  expect(screen.getByText(/Attempts left: 2 of 3/)).toBeInTheDocument();
  expect(screen.getByText("Submit")).toBeInTheDocument();
});

test("a pass shows the passed badge and no form", async () => {
  api.mockResolvedValue({ ...base, state: "passed", attempts_left: 2,
    attempts: [attempt({ score: 88, feedback: "Great.", editable: false, passed: true })] });
  show();
  expect(await screen.findByText("Passed (70 or more)")).toBeInTheDocument();
  expect(screen.queryByText("Submit")).not.toBeInTheDocument();
});

test("late work is labelled 'late, not counted'", async () => {
  api.mockResolvedValue({ ...base, state: "missed", attempts_left: 2,
    attempts: [attempt({ score: 90, late: true, editable: false })] });
  show();
  expect(await screen.findByText("Late, not counted")).toBeInTheDocument();
});

test("Exit asks first, then returns to the dashboard", async () => {
  const user = userEvent.setup();
  api.mockResolvedValue(base);
  show();
  await user.click(await screen.findByText("Exit task"));
  expect(screen.getByRole("dialog")).toHaveTextContent("Anything you typed but did not submit will be lost");
  await user.click(screen.getByText("Leave"));
  expect(await screen.findByText("Dashboard page")).toBeInTheDocument();
});

test("Button, Badge, Input, Modal and Tabs basics", async () => {
  const user = userEvent.setup();
  const pick = vi.fn();
  render(<><Button variant="danger">Delete</Button><Badge tone="success">Passed</Badge>
    <Input label="Email" error="Bad email" /><Modal open={false} title="Hidden">x</Modal>
    <Tabs tabs={[{ id: "a", label: "One" }, { id: "b", label: "Two" }]} active="a" onChange={pick} /></>);
  expect(screen.getByText("Delete")).toHaveClass("btn-danger");
  expect(screen.getByText("Passed")).toHaveClass("badge-success");
  expect(screen.getByRole("alert")).toHaveTextContent("Bad email");
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  expect(screen.getByText("One")).toHaveAttribute("aria-selected", "true");
  await user.click(screen.getByText("Two"));
  expect(pick).toHaveBeenCalledWith("b");
});

test("after the deadline the form stays open for feedback and explains it is late", async () => {
  api.mockResolvedValue({ ...base, state: "missed", attempts: [] });
  show();
  expect(await screen.findByText(/late, not counted/)).toBeInTheDocument();
  expect(screen.getByText("Submit")).toBeInTheDocument();
});
