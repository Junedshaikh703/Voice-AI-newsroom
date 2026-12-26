import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { EventCard } from "../components/EventCard";
import { EventDetailModal } from "../components/EventDetailModal";
import { fetchEvents } from "../services/api";

export function ReviewQueuePage() {
  const [selectedEventId, setSelectedEventId] = useState<string | null>(null);
  const [statusFilter, setStatusFilter] = useState<string>("");

  const eventsQuery = useQuery({
    queryKey: ["events", "review-queue", statusFilter],
    queryFn: () =>
      fetchEvents({
        verification_status: statusFilter || undefined,
        limit: 50,
      }),
  });

  const queueItems = (eventsQuery.data?.items ?? []).filter((ev) =>
    statusFilter
      ? ev.verification_status === statusFilter
      : ["conflicting", "unverified", "partially_verified"].includes(ev.verification_status),
  );

  return (
    <section className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-white">Verification & Review Queue</h1>
          <p className="mt-1 text-sm text-slate-400">
            Human-in-the-loop review for conflicting, unverified, and single-source developments.
          </p>
        </div>
        <select
          aria-label="Filter queue status"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white"
        >
          <option value="">All Pending Review (Conflicting / Unverified / Partial)</option>
          <option value="conflicting">Conflicting Only</option>
          <option value="unverified">Unverified Only</option>
          <option value="partially_verified">Partially Verified Only</option>
        </select>
      </header>

      {eventsQuery.isLoading && <p className="text-sm text-slate-400">Loading review queue...</p>}

      <div className="space-y-4">
        {queueItems.length === 0 ? (
          <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-8 text-center text-sm text-slate-400">
            No items currently match this review queue filter.
          </div>
        ) : (
          queueItems.map((ev) => (
            <EventCard key={ev.id} event={ev} onInspect={setSelectedEventId} />
          ))
        )}
      </div>

      <EventDetailModal eventId={selectedEventId} onClose={() => setSelectedEventId(null)} />
    </section>
  );
}
