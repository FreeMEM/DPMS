import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import { AuthContext } from "../../../AuthContext";
import Signup from "../Signup";

// The page loads the current edition; no network in tests
jest.mock("../../../utils/AxiosWrapper", () => () => ({
  get: jest.fn().mockResolvedValue({ data: [] }),
}));

jest.mock("react-i18next", () => ({
  useTranslation: () => ({ t: (key) => key }),
}));

describe("Signup Component", () => {
  const mockSignup = jest.fn();

  beforeEach(() => {
    mockSignup.mockReset();
  });

  const renderSignup = () =>
    render(
      <AuthContext.Provider value={{ signup: mockSignup, isAuthenticated: false, loading: false }}>
        <MemoryRouter initialEntries={["/signup"]}>
          <Routes>
            <Route path="/signup" element={<Signup />} />
            <Route path="/confirmation-sent" element={<p>Confirmation page</p>} />
          </Routes>
        </MemoryRouter>
      </AuthContext.Provider>
    );

  const fill = (id, value) => fireEvent.change(document.getElementById(id), { target: { value } });

  const fillForm = () => {
    fill("email", "user@example.com");
    fill("nickname", "scener");
    fill("firstName", "Ana");
    fill("lastName", "Demo");
    fill("group", "Group");
    fill("password", "password123");
    fill("passwordConfirmation", "password123");
  };

  const submit = () => fireEvent.click(screen.getByRole("button", { name: /^Sign Up$/i }));

  test("renders the signup form", () => {
    renderSignup();
    expect(screen.getByLabelText(/^Email$/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/^Nickname$/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/^Password$/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/^Confirm Password$/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /^Sign Up$/i })).toBeInTheDocument();
  });

  test("sends the form data and goes to the confirmation page", async () => {
    mockSignup.mockResolvedValueOnce({});
    renderSignup();
    fillForm();
    submit();

    await waitFor(() => expect(screen.getByText("Confirmation page")).toBeInTheDocument());
    expect(mockSignup).toHaveBeenCalledWith({
      email: "user@example.com",
      nickname: "scener",
      password: "password123",
      password_confirmation: "password123",
      first_name: "Ana",
      last_name: "Demo",
      group: "Group",
    });
  });

  test("shows the API field errors", async () => {
    mockSignup.mockRejectedValueOnce({
      response: { status: 400, data: { password_confirmation: ["Passwords do not match."] } },
    });
    renderSignup();
    fillForm();
    submit();

    expect(await screen.findByText("Passwords do not match.")).toBeInTheDocument();
    expect(screen.queryByText("Confirmation page")).not.toBeInTheDocument();
  });

  test("shows a generic error when the request fails", async () => {
    mockSignup.mockRejectedValueOnce(new Error("Network Error"));
    renderSignup();
    fillForm();
    submit();

    expect(await screen.findByText("Registration failed. Please try again.")).toBeInTheDocument();
  });
});
