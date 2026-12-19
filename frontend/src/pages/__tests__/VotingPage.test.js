import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import VotingPage from "../VotingPage";
import { editionsAPI, votingAPI } from "../../services/api";

jest.mock("react-i18next", () => ({
  useTranslation: () => ({ t: (key) => key }),
}));
jest.mock("../../@dpms-freemem/MainBar", () => () => null);
jest.mock("../../components/common/ThreeBackground", () => () => null);
jest.mock("../../components/common/BackgroundToggle", () => () => null);
jest.mock("../../services/api", () => ({
  editionsAPI: { list: jest.fn(), getProductions: jest.fn() },
  votingAPI: {
    currentPeriods: jest.fn(),
    myVotes: jest.fn(),
    getConfig: jest.fn(),
    myVerification: jest.fn(),
    useAttendanceCode: jest.fn(),
    vote: jest.fn(),
    updateVote: jest.fn(),
  },
}));

const CODE_TEXT = "This edition asks for an attendance code to vote. Enter the code you got at the party.";

const setup = ({ accessMode, verified }) => {
  const end = new Date(Date.now() + 3600 * 1000).toISOString();
  votingAPI.currentPeriods.mockResolvedValue({ data: [{ edition: 1, end_date: end }] });
  editionsAPI.list.mockResolvedValue({ data: [{ id: 1, title: "Party" }] });
  editionsAPI.getProductions.mockResolvedValue({
    data: [{ id: 10, title: "Elevated", authors: "a", compo_name: "Demo" }],
  });
  votingAPI.myVotes.mockResolvedValue({ data: [] });
  votingAPI.getConfig.mockResolvedValue({ data: [{ voting_mode: "public", access_mode: accessMode }] });
  votingAPI.myVerification.mockResolvedValue({ data: { edition: 1, is_verified: verified } });
  render(<VotingPage />);
};

beforeEach(() => jest.clearAllMocks());

test("asks for the attendance code in code mode when not verified", async () => {
  setup({ accessMode: "code", verified: false });
  expect(await screen.findByText(CODE_TEXT)).toBeInTheDocument();
  expect(votingAPI.myVerification).toHaveBeenCalledWith(1);
});

test("does not ask for a code in open mode", async () => {
  setup({ accessMode: "open", verified: false });
  await screen.findByText("Elevated");
  expect(screen.queryByText(CODE_TEXT)).not.toBeInTheDocument();
  expect(votingAPI.myVerification).not.toHaveBeenCalled();
});

test("does not ask for a code when already verified", async () => {
  setup({ accessMode: "code", verified: true });
  await waitFor(() => expect(votingAPI.myVerification).toHaveBeenCalled());
  await screen.findByText("Elevated");
  expect(screen.queryByText(CODE_TEXT)).not.toBeInTheDocument();
});

test("redeeming a valid code hides the form", async () => {
  setup({ accessMode: "code", verified: false });
  await screen.findByText(CODE_TEXT);
  votingAPI.useAttendanceCode.mockResolvedValue({ data: {} });
  votingAPI.myVerification.mockResolvedValue({ data: { edition: 1, is_verified: true } });

  fireEvent.change(screen.getByLabelText("Attendance code"), { target: { value: " PARTY-0001 " } });
  fireEvent.click(screen.getByRole("button", { name: "Redeem" }));

  await waitFor(() => expect(screen.queryByText(CODE_TEXT)).not.toBeInTheDocument());
  expect(votingAPI.useAttendanceCode).toHaveBeenCalledWith("PARTY-0001");
  expect(await screen.findByText("Code redeemed: you can vote now")).toBeInTheDocument();
});

test("an invalid code shows an error and keeps the form", async () => {
  setup({ accessMode: "code", verified: false });
  await screen.findByText(CODE_TEXT);
  votingAPI.useAttendanceCode.mockRejectedValue({ response: { data: { code: ["Invalid code"] } } });

  fireEvent.change(screen.getByLabelText("Attendance code"), { target: { value: "NOPE" } });
  fireEvent.click(screen.getByRole("button", { name: "Redeem" }));

  expect(await screen.findByText("Invalid code")).toBeInTheDocument();
  expect(screen.getByText(CODE_TEXT)).toBeInTheDocument();
});
