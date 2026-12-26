import type { EventRead } from "../types/intelligence";
import {
  DataOriginBadge,
  EventTypeBadge,
  VerificationBadge,
  formatCategoryLabel,
  formatShortDate,
} from "./Badges";

interface EventCardProps {
  event: EventRead;
  onInspect: (eventId: string) => void;
}

export function EventCard({ event, onInspect }: EventCardProps) {
  return (
    <article className="rounded-xl border border-slate-800 bg-slate-900/60 p-5 transition-colors hover:border-slate-700">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-md bg-slate-800 px-2.5 py-0.5 text-xs font-semibold text-slate-200">
            {event.primary_company_name ?? "Industry-Wide"}
          </span>
          <EventTypeBadge eventType={event.event_type} />
          <span className="rounded-md border border-slate-700 px-2 py-0.5 text-xs text-slate-300">
            {formatCategoryLabel(event.category)}
          </span>
          <DataOriginBadge origin={event.data_origin} />
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-400">
            Importance: <strong className="text-slate-200">{event.importance_score}/100</strong>
          </span>
          <VerificationBadge status={event.verification_status} />
        </div>
      </div>

      <h3 className="mt-3 text-lg font-semibold text-white">{event.title}</h3>
      <p className="mt-2 text-sm leading-relaxed text-slate-300">{event.description}</p>

      {event.why_it_matters && (
        <div className="mt-3 rounded-lg border border-indigo-500/20 bg-indigo-950/30 px-3 py-2 text-xs text-indigo-200">
          <span className="font-semibold text-indigo-300">Why it matters: </span>
          {event.why_it_matters}
        </div>
      )}

      {event.technology_tags.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-1.5">
          {event.technology_tags.map((tag) => (
            <span
              key={tag}
              className="rounded bg-slate-800/80 px-2 py-0.5 text-xs text-slate-300"
            >
              {tag}
            </span>
          ))}
        </div>
      )}

      <footer className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-800/80 pt-3 text-xs text-slate-400">
        <div className="flex flex-wrap items-center gap-3">
          <span>Published: {formatShortDate(event.event_date)}</span>
          <span>•</span>
          <span>
            {event.claim_count} claim{event.claim_count === 1 ? "" : "s"} / {event.source_count}{" "}
            source{event.source_count === 1 ? "" : "s"}
          </span>
          {event.primary_source_url && (
            <>
              <span>•</span>
              <a
                href={event.primary_source_url}
                target="_blank"
                rel="noreferrer"
                className="text-sky-400 underline hover:text-sky-300"
              >
                Original Source ({event.primary_source_name ?? "Link"})
              </a>
            </>
          )}
        </div>
        <button
          type="button"
          onClick={() => onInspect(event.id)}
          className="rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-500"
        >
          Inspect Evidence & Claims
        </button>
      </footer>
    </article>
  );
}
