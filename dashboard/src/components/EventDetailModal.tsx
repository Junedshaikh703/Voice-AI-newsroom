import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { fetchEventDetail, submitEventReview } from "../services/api";
import type { VerificationStatus } from "../types/intelligence";
import {
  DataOriginBadge,
  EventTypeBadge,
  VerificationBadge,
  formatCategoryLabel,
  formatShortDate,
} from "./Badges";

interface EventDetailModalProps {
  eventId: string | null;
  onClose: () => void;
}

const REVIEW_DECISIONS: { value: VerificationStatus; label: string }[] = [
  { value: "verified", label: "Verified" },
  { value: "corroborated", label: "Corroborated" },
  { value: "partially_verified", label: "Partially Verified" },
  { value: "unverified", label: "Unverified" },
  { value: "conflicting", label: "Conflicting" },
  { value: "rejected", label: "Rejected" },
];

export function EventDetailModal({ eventId, onClose }: EventDetailModalProps) {
  const queryClient = useQueryClient();
  const [decision, setDecision] = useState<VerificationStatus>("partially_verified");
  const [notes, setNotes] = useState("");
  const [reviewerName, setReviewerName] = useState("Analyst");

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["event-detail", eventId],
    queryFn: () => fetchEventDetail(eventId!),
    enabled: Boolean(eventId),
  });

  const reviewMutation = useMutation({
    mutationFn: () =>
      submitEventReview(eventId!, {
        decision,
        notes,
        reviewer_name: reviewerName || "Analyst",
      }),
    onSuccess: () => {
      setNotes("");
      void queryClient.invalidateQueries({ queryKey: ["event-detail", eventId] });
      void queryClient.invalidateQueries({ queryKey: ["events"] });
      void queryClient.invalidateQueries({ queryKey: ["metrics"] });
    },
  });

  if (!eventId) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
      <div className="max-h-[90vh] w-full max-w-3xl overflow-y-auto rounded-2xl border border-slate-700 bg-slate-900 p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4 border-b border-slate-800 pb-4">
          <div>
            <p className="text-xs font-medium uppercase tracking-wider text-indigo-400">
              Intelligence Record & Verification Audit
            </p>
            {data && <h2 className="mt-1 text-xl font-semibold text-white">{data.title}</h2>}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg border border-slate-700 px-3 py-1 text-xs text-slate-300 hover:bg-slate-800"
          >
            Close
          </button>
        </div>

        {isLoading && <p className="py-8 text-sm text-slate-400">Loading intelligence details...</p>}
        {isError && (
          <p className="py-8 text-sm text-rose-400">
            Error loading event: {(error as Error).message}
          </p>
        )}

        {data && (
          <div className="mt-5 space-y-6">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded bg-slate-800 px-2.5 py-0.5 text-xs font-semibold text-slate-200">
                {data.primary_company_name ?? "Industry-Wide"}
              </span>
              <EventTypeBadge eventType={data.event_type} />
              <span className="rounded border border-slate-700 px-2 py-0.5 text-xs text-slate-300">
                {formatCategoryLabel(data.category)}
              </span>
              <DataOriginBadge origin={data.data_origin} />
              <VerificationBadge status={data.verification_status} />
              <span className="text-xs text-slate-400">
                Published: {formatShortDate(data.event_date)}
              </span>
            </div>

            <div>
              <h3 className="text-sm font-semibold text-slate-200">Summary</h3>
              <p className="mt-1 text-sm leading-relaxed text-slate-300">{data.description}</p>
              {data.why_it_matters && (
                <div className="mt-3 rounded-lg border border-indigo-500/20 bg-indigo-950/30 p-3 text-xs text-indigo-200">
                  <strong>Why it matters: </strong>
                  {data.why_it_matters}
                </div>
              )}
            </div>

            <div>
              <h3 className="text-sm font-semibold text-slate-200">
                Extracted Claims & Verbatim Evidence ({data.claims.length})
              </h3>
              <div className="mt-2 space-y-3">
                {data.claims.map((claim) => (
                  <div
                    key={claim.id}
                    className="rounded-lg border border-slate-800 bg-slate-950/60 p-3"
                  >
                    <p className="text-sm font-medium text-slate-100">{claim.claim_text}</p>
                    {claim.evidence.map((ev) => (
                      <blockquote
                        key={ev.id}
                        className={`mt-2 border-l-2 pl-3 text-xs ${
                          ev.supports_claim
                            ? "border-emerald-500/60 text-slate-300"
                            : "border-rose-500/60 text-rose-200"
                        }`}
                      >
                        <span className="font-semibold">
                          {ev.supports_claim ? "Supporting quote: " : "Conflicting quote: "}
                        </span>
                        &ldquo;{ev.evidence_quote}&rdquo;
                      </blockquote>
                    ))}
                  </div>
                ))}
              </div>
            </div>

            {data.verification && (
              <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-semibold text-slate-200">Verification Assessment</h3>
                  <span className="text-xs text-slate-400">
                    Evidence Quality Score:{" "}
                    <strong className="text-white">
                      {data.verification.evidence_quality_score}/100
                    </strong>
                  </span>
                </div>
                <p className="mt-2 text-xs leading-relaxed text-slate-300">
                  {data.verification.explanation}
                </p>
                <div className="mt-3 grid grid-cols-2 gap-2 text-xs text-slate-400 sm:grid-cols-3">
                  {Object.entries(data.verification.factors).map(([k, v]) => (
                    <div key={k} className="rounded bg-slate-900 px-2.5 py-1.5">
                      <span className="block text-[11px] text-slate-500">{k}</span>
                      <span className="font-medium text-slate-200">{String(v)}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div>
              <h3 className="text-sm font-semibold text-slate-200">
                Original Sources ({data.sources.length})
              </h3>
              <ul className="mt-2 space-y-1.5 text-xs">
                {data.sources.map((src) => (
                  <li
                    key={src.article_id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded bg-slate-950/60 px-3 py-2"
                  >
                    <div>
                      <span className="font-medium text-slate-200">{src.source_name}</span>
                      <span className="ml-2 text-slate-500">(Tier {src.reliability_tier})</span>
                    </div>
                    <a
                      href={src.canonical_url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-sky-400 underline hover:text-sky-300"
                    >
                      {src.canonical_url}
                    </a>
                  </li>
                ))}
              </ul>
            </div>

            {data.analysis && (
              <div className="text-xs text-slate-500">
                Processed by <code>{data.analysis.model_name}</code> (prompt{" "}
                <code>{data.analysis.prompt_version}</code>)
              </div>
            )}

            <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-4">
              <h3 className="text-sm font-semibold text-slate-200">Human Analyst Review</h3>
              <div className="mt-3 grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="block text-xs text-slate-400">New Verification Status</label>
                  <select
                    value={decision}
                    onChange={(e) => setDecision(e.target.value as VerificationStatus)}
                    className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white"
                  >
                    {REVIEW_DECISIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs text-slate-400">Reviewer Name</label>
                  <input
                    type="text"
                    value={reviewerName}
                    onChange={(e) => setReviewerName(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white"
                  />
                </div>
              </div>
              <textarea
                rows={2}
                placeholder="Add evidence check notes or analyst rationale..."
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                className="mt-3 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white"
              />
              <div className="mt-3 flex items-center justify-between">
                <span className="text-xs text-emerald-400">
                  {reviewMutation.isSuccess ? "Review saved." : ""}
                  {reviewMutation.isError
                    ? `Error: ${(reviewMutation.error as Error).message}`
                    : ""}
                </span>
                <button
                  type="button"
                  disabled={reviewMutation.isPending}
                  onClick={() => reviewMutation.mutate()}
                  className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
                >
                  {reviewMutation.isPending ? "Saving..." : "Submit Review"}
                </button>
              </div>
              {data.reviews.length > 0 && (
                <div className="mt-3 border-t border-slate-800 pt-2">
                  <p className="text-[11px] font-semibold uppercase text-slate-400">
                    Review History
                  </p>
                  <ul className="mt-1 space-y-1 text-xs text-slate-300">
                    {data.reviews.map((rev) => (
                      <li key={rev.id}>
                        <strong className="text-white">{rev.decision}</strong> —{" "}
                        {rev.notes || "No notes"} ({formatShortDate(rev.created_at)})
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
