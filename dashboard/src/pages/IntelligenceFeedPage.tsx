import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { EventCard } from "../components/EventCard";
import { EventDetailModal } from "../components/EventDetailModal";
import { fetchCompanies, fetchEvents } from "../services/api";

interface IntelligenceFeedPageProps {
  fixedEventType?: "technical" | "business";
  pageTitle?: string;
  pageDescription?: string;
}

const TECHNOLOGY_OPTIONS = [
  "STT",
  "TTS",
  "Speech-to-Speech",
  "Real-Time Audio",
  "Voice Agents",
  "Telephony / SIP",
  "Multilingual / Indic",
  "Open Source",
  "Research / Benchmarks",
];

export function IntelligenceFeedPage({
  fixedEventType,
  pageTitle = "Intelligence Feed",
  pageDescription = "Search and filter verified, unverified, and live-collected Voice AI developments.",
}: IntelligenceFeedPageProps) {
  const [search, setSearch] = useState("");
  const [companyId, setCompanyId] = useState("");
  const [eventType, setEventType] = useState(fixedEventType ?? "");
  const [technology, setTechnology] = useState("");
  const [verificationStatus, setVerificationStatus] = useState("");
  const [dataOrigin, setDataOrigin] = useState("");
  const [days, setDays] = useState<string>("");
  const [minImportance, setMinImportance] = useState<string>("");
  const [selectedEventId, setSelectedEventId] = useState<string | null>(null);

  const companiesQuery = useQuery({
    queryKey: ["companies"],
    queryFn: fetchCompanies,
  });

  const activeType = fixedEventType ?? eventType;

  const eventsQuery = useQuery({
    queryKey: [
      "events",
      search,
      companyId,
      activeType,
      technology,
      verificationStatus,
      dataOrigin,
      days,
      minImportance,
    ],
    queryFn: () =>
      fetchEvents({
        q: search || undefined,
        company_id: companyId || undefined,
        event_type: activeType || undefined,
        technology: technology || undefined,
        verification_status: verificationStatus || undefined,
        data_origin: dataOrigin || undefined,
        days: days ? Number(days) : undefined,
        min_importance: minImportance ? Number(minImportance) : undefined,
      }),
  });

  return (
    <section className="space-y-6">
      <header>
        <h1 className="text-2xl font-semibold text-white">{pageTitle}</h1>
        <p className="mt-1 text-sm text-slate-400">{pageDescription}</p>
      </header>

      <div className="grid gap-3 rounded-xl border border-slate-800 bg-slate-900/60 p-4 sm:grid-cols-2 lg:grid-cols-4">
        <input
          type="search"
          placeholder="Search headlines, technologies, companies..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder:text-slate-500 sm:col-span-2"
        />

        <select
          aria-label="Filter by company"
          value={companyId}
          onChange={(e) => setCompanyId(e.target.value)}
          className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
        >
          <option value="">All Companies</option>
          {companiesQuery.data?.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>

        {!fixedEventType && (
          <select
            aria-label="Filter by category type"
            value={eventType}
            onChange={(e) => setEventType(e.target.value)}
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
          >
            <option value="">Technical & Business</option>
            <option value="technical">Technical Only</option>
            <option value="business">Business Only</option>
          </select>
        )}

        <select
          aria-label="Filter by technology"
          value={technology}
          onChange={(e) => setTechnology(e.target.value)}
          className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
        >
          <option value="">All Technologies</option>
          {TECHNOLOGY_OPTIONS.map((t) => (
            <option key={t} value={t}>
              {t}
            </option>
          ))}
        </select>

        <select
          aria-label="Filter by verification status"
          value={verificationStatus}
          onChange={(e) => setVerificationStatus(e.target.value)}
          className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
        >
          <option value="">All Verification Statuses</option>
          <option value="verified">Verified</option>
          <option value="corroborated">Corroborated</option>
          <option value="partially_verified">Partially Verified</option>
          <option value="unverified">Unverified</option>
          <option value="conflicting">Conflicting</option>
          <option value="rejected">Rejected</option>
        </select>

        <select
          aria-label="Filter by data origin"
          value={dataOrigin}
          onChange={(e) => setDataOrigin(e.target.value)}
          className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
        >
          <option value="">Real & Demo Data</option>
          <option value="real_collected">Real Collected Only</option>
          <option value="sample_demo">Sample Demo Only</option>
        </select>

        <select
          aria-label="Filter by date window"
          value={days}
          onChange={(e) => setDays(e.target.value)}
          className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
        >
          <option value="">Any Date</option>
          <option value="1">Last 24 Hours</option>
          <option value="7">Last 7 Days</option>
          <option value="30">Last 30 Days</option>
        </select>

        <select
          aria-label="Filter by minimum importance"
          value={minImportance}
          onChange={(e) => setMinImportance(e.target.value)}
          className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
        >
          <option value="">Any Importance</option>
          <option value="70">High Importance (70+)</option>
          <option value="50">Medium+ Importance (50+)</option>
        </select>
      </div>

      {eventsQuery.isLoading && (
        <p className="text-sm text-slate-400">Loading intelligence feed...</p>
      )}
      {eventsQuery.isError && (
        <p className="text-sm text-rose-400">
          Error loading feed: {(eventsQuery.error as Error).message}
        </p>
      )}

      {eventsQuery.data && (
        <div className="space-y-4">
          <p className="text-xs text-slate-400">
            Showing {eventsQuery.data.items.length} of {eventsQuery.data.total} intelligence record(s)
          </p>
          {eventsQuery.data.items.length === 0 ? (
            <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-8 text-center text-sm text-slate-400">
              No intelligence items match your current filters.
            </div>
          ) : (
            eventsQuery.data.items.map((ev) => (
              <EventCard key={ev.id} event={ev} onInspect={setSelectedEventId} />
            ))
          )}
        </div>
      )}

      <EventDetailModal eventId={selectedEventId} onClose={() => setSelectedEventId(null)} />
    </section>
  );
}
