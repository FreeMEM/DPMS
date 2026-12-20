import { render, screen } from "@testing-library/react";
import App from "./App";

// The login page loads the current edition; no network in tests
jest.mock("./utils/AxiosWrapper", () => () => ({
  get: jest.fn().mockResolvedValue({ data: [] }),
}));

beforeEach(() => {
  localStorage.clear();
});

test("shows the login page at /app/login", async () => {
  window.history.pushState({}, "", "/app/login");
  render(<App />);
  expect(await screen.findByRole("button", { name: /^Sign in$/i })).toBeInTheDocument();
});

test("sends visitors without a session from a private page to the login page", async () => {
  window.history.pushState({}, "", "/app/my-productions");
  render(<App />);
  expect(await screen.findByRole("button", { name: /^Sign in$/i })).toBeInTheDocument();
  expect(window.location.pathname).toBe("/app/login");
});
