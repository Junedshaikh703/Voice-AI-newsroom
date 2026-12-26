import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { EventCard } from "./EventCard";
import type { EventRead } from "../types/intelligence";

const sampleEvent: EventRead = {
  id: "evt_test_1",
  title: "LiveKit WebRTC voice agent update",
  description: "Low-latency streaming update for real-time voice agents.",
  why_it_matters: "Improves turn-taking responsiveness.",
  primary_company_id: "comp_livekit",
  primary_company_name: "LiveKit",
  related_companies: [],
  event_type: "technical",
  category: "latency_infra",
  technology_tags: ["Real-Time Audio", "Voice Agents"],
  event_date: "2026-12-09T00:00:00Z",
  discovered_at: "2026-12-09T00:00:00Z",
  importance_score: 80,
  verification_status: "partially_verified",
  data_origin: "real_collected",
  primary_source_url: "https://github.com/livekit/livekit",
  primary_source_name: "LiveKit GitHub Releases",
  source_count: 1,
  claim_count: 2,
};

describe("EventCard", () => {
  it("renders metadata badges, source link, and triggers inspect callback", () => {
    const onInspect = vi.fn();
    render(<EventCard event={sampleEvent} onInspect={onInspect} />);
    expect(screen.getByText("LiveKit")).toBeInTheDocument();
    expect(screen.getByText("Real Collected")).toBeInTheDocument();
    expect(screen.getByText("Partially Verified")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Original Source/i })).toHaveAttribute(
      "href",
      "https://github.com/livekit/livekit",
    );
    fireEvent.click(screen.getByRole("button", { name: /Inspect Evidence & Claims/i }));
    expect(onInspect).toHaveBeenCalledWith("evt_test_1");
  });
});
