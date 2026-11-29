import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import "@testing-library/jest-dom/vitest";
import App from "./App.jsx";

const opts = (a) => [{ key: "A", text: a[0] }, { key: "B", text: a[1] }];
const MCQ = { id: 1, concept_id: "arrays", difficulty: 2, prompt: "int a[5] = {1, 2};  cout << a[4];  Prints?", options: opts(["Garbage value", "0"]) };
const CODEQ = { id: 7, concept_id: "loops", difficulty: 2, title: "Sum of digits", prompt: "Write sumDigits(n).", starter: "int sumDigits(int n) {\n    return 0;\n}",
  hint: "Use n % 10.", total_tests: 5, examples: [{ setup: "", expr: "sumDigits(123)", expected: "6" }, { setup: "", expr: "sumDigits(0)", expected: "0" }] };
const MAP = [
  { concept_id: "arrays", name: "Arrays", prereqs: [], selected: true, score: 0.35, attempts: 1, status: "weak", misconceptions: {} },
  { concept_id: "loops", name: "Loops", prereqs: [], selected: true, score: 0.8, attempts: 4, status: "mastered", misconceptions: {} },
];
const INS = { recommended: { concept_id: "arrays", name: "Arrays", reason: "Your weakest area" }, misconceptions: [] };
const HIST = { summary: { attempts: 3, correct: 2, accuracy: 67, code_runs: 1, code_solved: 0, active_days: 2 },
  by_topic: [{ concept_id: "arrays", name: "Arrays", attempts: 3, correct: 2 }],
  recent: [{ kind: "mcq", ts: new Date().toISOString(), concept: "Arrays", title: "int a[5]...", correct: false, misconception: "Thinks unfilled slots hold garbage" },
           { kind: "code", ts: new Date().toISOString(), concept: "Loops", title: "Sum of digits", correct: false, passed: 2, total: 5, misconception: null }] };

let calls, server;
const json = (body, status = 200) => ({ ok: status < 400, status, json: async () => body });

beforeEach(() => {
  localStorage.clear();
  calls = [];
  server = { me: { id: 1, name: "Asha Rao", email: "a@x.com", picture: null, kind: "google", attempts: 3 }, mapStatus: 200,
    practice: { done: false, kind: "mcq", concept_id: "arrays", concept_name: "Arrays", status: "weak", score: 0.35, question: MCQ },
    submit: [], codeEnabled: true };
  window.google = undefined;
  globalThis.fetch = vi.fn(async (url, init = {}) => {
    const u = String(url).replace("http://127.0.0.1:8000", "");
    const body = init.body ? JSON.parse(init.body) : null;
    calls.push([init.method ?? "GET", u, body, init.headers?.Authorization]);
    if (u === "/concepts") return json([{ id: "arrays", name: "Arrays", prereqs: [] }]);
    if (u === "/auth/config") return json({ google_client_id: "cid" });
    if (u === "/code/status") return json({ enabled: server.codeEnabled, provider: "judge0" });
    if (u === "/auth/me") return localStorage.getItem("mindmate_token") ? json(server.me) : json({ detail: "no" }, 401);
    if (u === "/users") return json({ id: 1, name: body.name, token: "guest-token" });
    if (u === "/auth/google") return json({ token: "google-token", user: server.me });
    if (u.startsWith("/diagnostic")) return json([MCQ]);
    if (u === "/attempts") return json({ correct: false, answer_key: "B", misconception: null, mastery: { concept_id: "arrays", score: 0.35, status: "weak" } });
    if (u === "/users/1/topics") return json({ topics: init.method === "PUT" ? body.topics : ["arrays", "loops"] });
    if (u === "/tutor/explain") return json({ explanation: "hi", source: "ai", note: null });
    if (u === "/map/1") return server.mapStatus === 200 ? json(MAP) : json({ detail: "Please sign in again" }, server.mapStatus);
    if (u === "/insights/1") return json(INS);
    if (u === "/history/1") return json(HIST);
    if (u.startsWith("/practice/next")) return json(server.practice);
    if (u.startsWith("/code/next")) return json({ enabled: true, code_question: CODEQ });
    if (u === "/code/submit") { const r = server.submit.shift(); return r.status ? json(r.body, r.status) : json(r); }
    if (u === "/code/solution") return json({ solution: "int sumDigits(int n) { /* ref */ }" });
    throw new Error("unmocked " + u);
  });
});

test("guest flow, then the session is remembered after a refresh", async () => {
  const user = userEvent.setup();
  const { unmount } = render(<App />);
  expect(await screen.findByText(/Learn DSA in C\+\+/)).toBeInTheDocument();
  await user.type(screen.getByLabelText("Your name"), "Jay");
  await user.click(screen.getByRole("button", { name: "Start the check" }));
  expect(await screen.findByText("Question 1 of 1")).toBeInTheDocument();
  expect(localStorage.getItem("mindmate_token")).toBe("guest-token");
  expect(calls.find((c) => c[1] === "/users")[2].name).toBe("Jay");
  await user.click(screen.getByRole("button", { name: /Garbage value/ }));
  await user.click(screen.getByRole("button", { name: "Check answer" }));
  await user.click(await screen.findByRole("button", { name: "See results" }));
  expect(await screen.findByText("Here's where you stand")).toBeInTheDocument();
  expect(calls.filter((c) => c[1] === "/attempts")[0][3]).toBe("Bearer guest-token");   // the token is sent
  unmount();

  // refresh: no clicks needed, the learner is recognised and lands on Home
  server.me = { id: 1, name: "Jay", picture: null, kind: "guest", attempts: 1 };
  render(<App />);
  expect(await screen.findByText("Welcome back, Jay")).toBeInTheDocument();
  expect(screen.getByText(/1 of 2 topics mastered · 1 answers so far/)).toBeInTheDocument();
  expect(screen.getByText("Keep your progress on every device")).toBeInTheDocument();
  await userEvent.click(screen.getByRole("button", { name: "Sign out" }));
  expect(localStorage.getItem("mindmate_token")).toBeNull();
  expect(await screen.findByText(/Learn DSA in C\+\+/)).toBeInTheDocument();
});

test("Google sign-in lands on Home and keeps the token", async () => {
  let callback;
  window.google = { accounts: { id: { initialize: (cfg) => { callback = cfg.callback; }, renderButton: vi.fn(), disableAutoSelect: vi.fn() } } };
  render(<App />);
  await screen.findByText(/Learn DSA in C\+\+/);
  await waitFor(() => expect(callback).toBeTruthy());
  await act(async () => { callback({ credential: "google-id-token" }); });
  expect(await screen.findByText("Welcome back, Asha")).toBeInTheDocument();
  expect(calls.find((c) => c[1] === "/auth/google")[2]).toEqual({ credential: "google-id-token" });
  expect(localStorage.getItem("mindmate_token")).toBe("google-token");
  expect(screen.queryByText("Keep your progress on every device")).not.toBeInTheDocument();   // already a Google account
});

test("an expired session sends the learner back to sign in", async () => {
  localStorage.setItem("mindmate_token", "old");
  render(<App />);
  expect(await screen.findByText("Welcome back, Asha")).toBeInTheDocument();
  server.mapStatus = 401;
  await userEvent.click(screen.getByRole("button", { name: "History" }));   // any call that now fails with 401 would do
  server.mapStatus = 200;
  expect(await screen.findByText("Your history")).toBeInTheDocument();
});

test("history screen shows the summary and recent work", async () => {
  localStorage.setItem("mindmate_token", "t");
  render(<App />);
  await screen.findByText("Welcome back, Asha");
  await userEvent.click(screen.getByRole("button", { name: "History" }));
  expect(await screen.findByText("Your history")).toBeInTheDocument();
  expect(screen.getByText("67%")).toBeInTheDocument();
  expect(screen.getByText(/code, 2\/5 tests/)).toBeInTheDocument();
  expect(screen.getByText("Thinks unfilled slots hold garbage")).toBeInTheDocument();
});

test("code challenge: fail, hint, solution unlock, then solve", async () => {
  localStorage.setItem("mindmate_token", "t");
  server.practice = { done: false, kind: "code", concept_id: "loops", concept_name: "Loops", status: "learning", score: 0.7, code_question: CODEQ };
  render(<App />);
  await screen.findByText("Welcome back, Asha");
  await userEvent.click(screen.getByRole("button", { name: "Continue practice" }));
  expect(await screen.findByText("Sum of digits")).toBeInTheDocument();
  expect(screen.getByText("Code challenge")).toBeInTheDocument();
  expect(screen.getByLabelText("Your code")).toHaveValue(CODEQ.starter);

  server.submit.push({ verdict: "wrong_answer", message: "Test 1 gave a different answer.", passed: 0, total: 5, solved: false, can_show_solution: false,
    fail: { test: 1, setup: "", expr: "sumDigits(123)", expected: "6", got: "0" } });
  await userEvent.click(screen.getByRole("button", { name: "Run tests" }));
  expect(await screen.findByText("0 of 5 tests passed")).toBeInTheDocument();
  expect(document.body.textContent).toContain("sumDigits(123)");   // the failing test is shown
  expect(document.body.textContent).toMatch(/Expected\s*6/);
  await userEvent.click(screen.getByText("Show a hint"));
  expect(screen.getByText(/Use n % 10/)).toBeInTheDocument();

  server.submit.push({ verdict: "compile_error", message: "line 2: error: expected ';'", passed: 0, total: 5, solved: false, can_show_solution: true });
  await userEvent.click(screen.getByRole("button", { name: "Run tests" }));
  expect(await screen.findByText("It did not compile")).toBeInTheDocument();
  await userEvent.click(screen.getByText("Show a solution"));
  expect(await screen.findByText(/ref/)).toBeInTheDocument();

  server.submit.push({ verdict: "accepted", message: "All tests passed.", passed: 5, total: 5, solved: true, can_show_solution: true,
    mastery: { concept_id: "loops", score: 0.78, status: "learning" } });
  await userEvent.click(screen.getByRole("button", { name: "Run tests" }));
  expect(await screen.findByText("All 5 tests passed")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Next question" })).toBeInTheDocument();
  expect(screen.queryByText("Skip this one")).not.toBeInTheDocument();
});

test("rate limit message from the server is shown, and skipping a code question asks for the next one", async () => {
  localStorage.setItem("mindmate_token", "t");
  server.practice = { done: false, kind: "code", concept_id: "loops", concept_name: "Loops", status: "learning", score: 0.7, code_question: CODEQ };
  render(<App />);
  await screen.findByText("Welcome back, Asha");
  await userEvent.click(screen.getByRole("button", { name: "Continue practice" }));
  await screen.findByText("Sum of digits");
  server.submit.push({ status: 429, body: { detail: "Give it a few seconds before running again." } });
  await userEvent.click(screen.getByRole("button", { name: "Run tests" }));
  expect(await screen.findByText("Give it a few seconds before running again.")).toBeInTheDocument();
  server.practice = { done: false, kind: "mcq", concept_id: "arrays", concept_name: "Arrays", status: "weak", score: 0.35, question: MCQ };
  await userEvent.click(screen.getByText("Skip this one"));
  expect(await screen.findByText("Practice")).toBeInTheDocument();
  expect(calls.filter((c) => c[1].startsWith("/practice/next")).pop()[1]).toContain("skip=7");
});

test("code challenge button on the map", async () => {
  localStorage.setItem("mindmate_token", "t");
  render(<App />);
  await screen.findByText("Welcome back, Asha");
  await userEvent.click(screen.getByRole("button", { name: "Knowledge map" }));
  await screen.findByText("Your knowledge map");
  await userEvent.click(screen.getByRole("button", { name: /Loops, mastered/ }));
  await userEvent.click(screen.getByRole("button", { name: "Code challenge" }));
  expect(await screen.findByText("Sum of digits")).toBeInTheDocument();
});

test("new Google learner starts with the topic picker, not an empty dashboard", async () => {
  localStorage.setItem("mindmate_token", "t");
  server.me = { ...server.me, attempts: 0 };
  render(<App />);
  expect(await screen.findByText("Hi Asha, let's find your starting point")).toBeInTheDocument();
  await userEvent.click(screen.getByRole("checkbox", { name: "Bit manipulation" }));
  await userEvent.click(screen.getByRole("button", { name: "Start the check" }));
  expect(await screen.findByText("Question 1 of 1")).toBeInTheDocument();
  expect(calls.some((c) => c[0] === "PUT" && c[1] === "/users/1/topics")).toBe(true);
});

test("a single topic still means a check of at least 3 questions, and the level is sent", async () => {
  const user = userEvent.setup();
  render(<App />);
  await screen.findByText(/Learn DSA in C\+\+/);
  expect(screen.getByText(/The check has 12 questions/)).toBeInTheDocument();
  await user.click(screen.getByText("Clear"));
  await user.click(screen.getByRole("checkbox", { name: "Arrays" }));
  expect(screen.getByText(/The check has 3 questions/)).toBeInTheDocument();
  expect(screen.getByRole("radio", { name: "Mixed" })).toHaveAttribute("aria-checked", "true");
  await user.click(screen.getByRole("radio", { name: "Hard" }));
  expect(screen.getByRole("radio", { name: "Hard" })).toHaveAttribute("aria-checked", "true");
  expect(screen.getByText(/Tricky cases and code challenges/)).toBeInTheDocument();
  await user.type(screen.getByLabelText("Your name"), "Jay");
  await user.click(screen.getByRole("button", { name: "Start the check" }));
  await screen.findByText("Question 1 of 1");
  expect(calls.find((c) => c[1].startsWith("/diagnostic"))[1]).toBe("/diagnostic?user_id=1&level=hard");
  expect(screen.getByText("Medium")).toBeInTheDocument();      // the question's own difficulty label (the mock question is level 2)
});

test("mixed sends no level, and Home lets a returning learner pick a level for practice or a new check", async () => {
  localStorage.setItem("mindmate_token", "t");
  const user = userEvent.setup();
  render(<App />);
  await screen.findByText("Welcome back, Asha");
  expect(screen.getByRole("button", { name: "Start a check (3 questions)" })).toBeInTheDocument();   // 2 topics, still 3
  await user.click(screen.getByRole("radio", { name: "Medium" }));
  await user.click(screen.getByRole("button", { name: "Continue practice" }));
  await screen.findByText("Practice");
  expect(calls.filter((c) => c[1].startsWith("/practice/next")).pop()[1]).toContain("level=medium");

  await user.click(screen.getByRole("button", { name: "Home" }));
  await screen.findByText("Welcome back, Asha");
  await user.click(screen.getByRole("radio", { name: "Mixed" }));
  await user.click(screen.getByRole("button", { name: "Start a check (3 questions)" }));
  await screen.findByText("Question 1 of 1");
  expect(calls.filter((c) => c[1].startsWith("/diagnostic")).pop()[1]).toBe("/diagnostic?user_id=1");   // mixed is the default, nothing to send
});
