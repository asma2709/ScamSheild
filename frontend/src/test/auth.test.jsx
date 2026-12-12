import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";
import * as authService from "../services/authService.js";
import * as analysisService from "../services/analysisService.js";
import { getErrorMessage } from "../services/api.js";
import { getToken, setToken } from "../services/tokenStorage.js";
import { apiError, renderApp, student } from "./renderApp.jsx";

vi.mock("../services/authService.js");
vi.mock("../services/analysisService.js");
// The layout's backend-status badge calls /health; keep it offline-safe in tests.
vi.mock("../services/api.js", async (orig) => ({ ...(await orig()), getHealth: () => Promise.resolve({ status: "ok" }) }));

beforeEach(() => {
  vi.resetAllMocks();
  analysisService.getDashboardRequest.mockResolvedValue({
    total_analyses: 0,
    safe_opportunities: 0,
    suspicious_opportunities: 0,
    saved_reports: 0,
    risk_distribution: { low: 0, medium: 0, high: 0, critical: 0 },
    category_breakdown: [],
    recent_analyses: [],
  });
});

const fillLogin = async (user, email = "priya@college.edu", password = "Sturdy123") => {
  await user.type(screen.getByLabelText("Email address"), email);
  await user.type(screen.getByLabelText("Password"), password);
};

describe("login page", () => {
  it("shows validation errors without calling the API", async () => {
    const user = userEvent.setup();
    renderApp("/login");
    await user.click(await screen.findByRole("button", { name: "Log in" }));
    expect(await screen.findByText("Enter your email address.")).toBeInTheDocument();
    expect(screen.getByText("Enter your password.")).toBeInTheDocument();
    expect(authService.loginRequest).not.toHaveBeenCalled();
  });

  it("logs in, stores the token and redirects to the dashboard", async () => {
    authService.loginRequest.mockResolvedValue({ access_token: "tok123", user: student });
    const user = userEvent.setup();
    renderApp("/login");
    await screen.findByText("Welcome back");
    await fillLogin(user);
    await user.click(screen.getByRole("button", { name: "Log in" }));
    expect(await screen.findByText(/Welcome, Priya/, {}, { timeout: 3000 })).toBeInTheDocument();
    expect(getToken()).toBe("tok123");
    expect(sessionStorage.getItem("scamshield.token")).toBe("tok123"); // "Remember me" off -> sessionStorage
  });

  it("uses localStorage when Remember me is ticked", async () => {
    authService.loginRequest.mockResolvedValue({ access_token: "tok-remember", user: student });
    const user = userEvent.setup();
    renderApp("/login");
    await screen.findByText("Welcome back");
    await fillLogin(user);
    await user.click(screen.getByLabelText("Remember me"));
    await user.click(screen.getByRole("button", { name: "Log in" }));
    await screen.findByText(/Welcome, Priya/);
    expect(localStorage.getItem("scamshield.token")).toBe("tok-remember");
  });

  it("shows the server error for wrong credentials and stays on the page", async () => {
    authService.loginRequest.mockRejectedValue(apiError(401, "Incorrect email or password."));
    const user = userEvent.setup();
    renderApp("/login");
    await screen.findByText("Welcome back");
    await fillLogin(user, "priya@college.edu", "Wrong12345");
    await user.click(screen.getByRole("button", { name: "Log in" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Incorrect email or password.");
    expect(getToken()).toBeNull();
    expect(screen.getByRole("button", { name: "Log in" })).toBeEnabled();
  });

  it("shows loading state and prevents duplicate submissions", async () => {
    let resolve;
    authService.loginRequest.mockReturnValue(new Promise((r) => { resolve = r; }));
    const user = userEvent.setup();
    renderApp("/login");
    await screen.findByText("Welcome back");
    await fillLogin(user);
    const btn = screen.getByRole("button", { name: "Log in" });
    await user.click(btn);
    expect(await screen.findByRole("button", { name: "Logging in…" })).toBeDisabled();
    await user.keyboard("{Enter}");
    expect(authService.loginRequest).toHaveBeenCalledTimes(1);
    resolve({ access_token: "t", user: student });
    await screen.findByText(/Welcome, Priya/);
  });
});

describe("registration page", () => {
  const fill = async (user, over = {}) => {
    const v = { name: "Priya Raman", email: "priya@college.edu", pw: "Sturdy123", confirm: "Sturdy123", ...over };
    await user.type(screen.getByLabelText("Full name"), v.name);
    await user.type(screen.getByLabelText("Email address"), v.email);
    await user.type(screen.getByLabelText("Password"), v.pw);
    await user.type(screen.getByLabelText("Confirm password"), v.confirm);
  };

  it("validates before submitting", async () => {
    const user = userEvent.setup();
    renderApp("/register");
    await screen.findByText("Create your account");
    await fill(user, { pw: "weak", confirm: "weak2", email: "bad" });
    await user.click(screen.getByRole("button", { name: "Create account" }));
    expect(await screen.findByText(/valid email/)).toBeInTheDocument();
    expect(screen.getByText(/at least 8 characters/i, { selector: "p#password-error" })).toBeInTheDocument();
    expect(screen.getByText("Passwords don’t match.")).toBeInTheDocument();
    expect(authService.registerRequest).not.toHaveBeenCalled();
  });

  it("registers and sends the student to log in", async () => {
    authService.registerRequest.mockResolvedValue({ message: "ok", user: student });
    const user = userEvent.setup();
    renderApp("/register");
    await screen.findByText("Create your account");
    await fill(user);
    await user.click(screen.getByRole("button", { name: "Create account" }));
    expect(await screen.findByText("Welcome back")).toBeInTheDocument();
    expect(screen.getByText("Account created. Log in to continue.")).toBeInTheDocument();
    expect(screen.getByLabelText("Email address")).toHaveValue("priya@college.edu");
  });

  it("shows a duplicate-email error from the API", async () => {
    authService.registerRequest.mockRejectedValue(apiError(409, "An account with this email already exists. Try logging in instead."));
    const user = userEvent.setup();
    renderApp("/register");
    await screen.findByText("Create your account");
    await fill(user);
    await user.click(screen.getByRole("button", { name: "Create account" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("already exists");
  });
});

describe("protected routes and session", () => {
  const protectedPaths = ["/dashboard", "/analyze", "/results", "/history", "/saved", "/profile"];

  it.each(protectedPaths)("redirects %s to login when signed out", async (path) => {
    renderApp(path);
    expect(await screen.findByText("Welcome back")).toBeInTheDocument();
  });

  it("restores the session after a refresh and shows real profile data", async () => {
    setToken("saved-token", false);
    authService.meRequest.mockResolvedValue(student);
    renderApp("/profile");
    // No protected content is shown while the session is being checked.
    expect(screen.queryByText("Profile information")).not.toBeInTheDocument();
    expect(await screen.findByText("Profile information")).toBeInTheDocument();
    expect(screen.getAllByText("Priya Raman").length).toBeGreaterThan(0);
    expect(screen.getAllByText("priya@college.edu").length).toBeGreaterThan(0);
    expect(screen.getByText("1 December 2026")).toBeInTheDocument();
  });

  it("drops an invalid stored token and goes to login", async () => {
    setToken("expired", false);
    authService.meRequest.mockRejectedValue(apiError(401, "Not authenticated."));
    renderApp("/dashboard");
    expect(await screen.findByText("Welcome back")).toBeInTheDocument();
    expect(getToken()).toBeNull();
  });

  it("keeps the token if the server is just unreachable", async () => {
    setToken("still-good", false);
    authService.meRequest.mockRejectedValue(Object.assign(new Error("Network Error"), { code: "ERR_NETWORK" }));
    renderApp("/dashboard");
    await screen.findByText("Welcome back");
    expect(getToken()).toBe("still-good");
  });

  it("redirects signed-in students away from login", async () => {
    setToken("t", false);
    authService.meRequest.mockResolvedValue(student);
    renderApp("/login");
    expect(await screen.findByText(/Welcome, Priya/, {}, { timeout: 3000 })).toBeInTheDocument();
  });

  it("logs out, clears the token and blocks protected pages", async () => {
    setToken("t", true);
    authService.meRequest.mockResolvedValue(student);
    authService.logoutRequest.mockResolvedValue({ message: "Logged out." });
    const user = userEvent.setup();
    renderApp("/dashboard");
    await screen.findByText(/Welcome, Priya/);
    await user.click(screen.getByRole("button", { name: /Logout/ }));
    expect(await screen.findByText("Welcome back")).toBeInTheDocument();
    expect(getToken()).toBeNull();
    expect(localStorage.getItem("scamshield.token")).toBeNull();
    expect(authService.logoutRequest).toHaveBeenCalled();
  });

  it("logs out locally even if the logout request fails", async () => {
    setToken("t", false);
    authService.meRequest.mockResolvedValue(student);
    authService.logoutRequest.mockRejectedValue(new Error("offline"));
    const user = userEvent.setup();
    renderApp("/profile");
    await screen.findByText("Profile information");
    await user.click(screen.getByRole("button", { name: "Log out" }));
    await waitFor(() => expect(getToken()).toBeNull());
    expect(await screen.findByText("Welcome back")).toBeInTheDocument();
  });
});

describe("getErrorMessage", () => {
  it("handles network failures", () => expect(getErrorMessage(new Error("x"))).toMatch(/Can’t reach the server/));
  it("handles timeouts", () => expect(getErrorMessage({ code: "ECONNABORTED" })).toMatch(/too long/));
  it("reads string details", () => expect(getErrorMessage(apiError(409, "Exists."))).toBe("Exists."));
  it("reads the first validation message", () =>
    expect(getErrorMessage(apiError(422, [{ msg: "Value error, Passwords do not match." }]))).toBe("Passwords do not match."));
  it("falls back for unexpected bodies", () => expect(getErrorMessage(apiError(500, undefined), "Fallback")).toBe("Fallback"));
});
