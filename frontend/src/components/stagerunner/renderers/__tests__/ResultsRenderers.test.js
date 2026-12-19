import React from "react";
import { render, screen } from "@testing-library/react";
import { ResultsTableRenderer, PodiumRenderer } from "../DynamicElementRenderers";

const row = (position, title) => ({ position, score: 10 * (6 - position), votes_count: 1, production: { id: position, title } });
const ALL = [row(1, "First"), row(2, "Second"), row(3, "Third"), row(4, "Fourth"), row(5, "Fifth")];

test("full list (organizers): shows only the last revealed positions", () => {
  render(<ResultsTableRenderer results={ALL} revealedPositions={2} totalCount={5} />);
  expect(screen.getByText("Fourth")).toBeInTheDocument();
  expect(screen.getByText("Fifth")).toBeInTheDocument();
  expect(screen.queryByText("Third")).not.toBeInTheDocument();
  expect(screen.getByText("#4")).toBeInTheDocument();
});

test("partial list (public): keeps the real positions", () => {
  render(<ResultsTableRenderer results={[row(4, "Fourth"), row(5, "Fifth")]} revealedPositions={2} totalCount={5} />);
  expect(screen.getByText("#4")).toBeInTheDocument();
  expect(screen.getByText("#5")).toBeInTheDocument();
  expect(screen.queryByText("#1")).not.toBeInTheDocument();
});

test("nothing revealed shows nothing", () => {
  render(<ResultsTableRenderer results={ALL} revealedPositions={0} totalCount={5} />);
  expect(screen.queryByText("Fifth")).not.toBeInTheDocument();
});

test("without totalCount it still works with a full list", () => {
  render(<ResultsTableRenderer results={ALL} revealedPositions={1} />);
  expect(screen.getByText("Fifth")).toBeInTheDocument();
  expect(screen.queryByText("Fourth")).not.toBeInTheDocument();
});

test("podium puts each production on its own step, by position", () => {
  render(<PodiumRenderer results={[row(2, "Second"), row(3, "Third")]} />);
  expect(screen.getByText("Second")).toBeInTheDocument();
  expect(screen.getByText("Third")).toBeInTheDocument();
  expect(screen.queryByText("First")).not.toBeInTheDocument();
});

test("podium with nothing to show renders nothing", () => {
  const { container } = render(<PodiumRenderer results={[]} />);
  expect(container).toBeEmptyDOMElement();
});
