import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import App from "./App";

describe("App", () => {
  it("renders Voice AI Newsroom navigation and overview heading", () => {
    render(<App />);
    expect(screen.getByText("VOICE AI NEWSROOM")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Voice AI Intelligence Overview" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Intelligence Feed" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "AI Pipeline Lab" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Reports" })).toBeInTheDocument();
  });
});
