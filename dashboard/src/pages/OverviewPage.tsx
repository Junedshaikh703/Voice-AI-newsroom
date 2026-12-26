import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  DataOriginBadge,
  VerificationBadge,
  formatShortDate,
} from "../components/Badges";
import { EventDetailModal } from "../components/EventDetailModal";
import {
  fetchCollectionRuns,
  fetchEvents,
  fetchMetrics,
  triggerAllCollections,
} from "../services/api";

const VERIFICATION_COLORS: Record<string, string> = {
  verified: "#10b981",
  corroborated: "#14b8a6",
  partially_verified: "#f59e0b",
  unverified: "#64748b",
  conflicting: "#f43f5e",
  rejected: "#ef4444",
};

export function OverviewPage() {
  const queryClient = useQueryClient();
  const [selectedEventId, setSelectedEventId] = useState<string | null>(null);

  const metricsQuery = useQuery({
    queryKey: ["metrics"],
    queryFn: fetchMetrics,
  });
  const recentEventsQuery = useQuery({
    queryKey: ["events", "overview-recent"],
    queryFn: () => fetchEvents({ limit: 5 }),
  });
  const runsQuery = useQuery({
    queryKey: ["collection-runs"],
    queryFn: fetchCollectionRuns,
  });

  const collectMutation = useMutation({
    mutationFn: triggerAllCollections,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["metrics"] });
      void queryClient.invalidateQueries({ queryKey: ["events"] });
      void queryClient.invalidateQueries({ queryKey: ["collection-runs"] });
      void queryClient.invalidateQueries({ queryKey: ["sources"] });
    },
  });

  const m = metricsQuery.data;

  return (
    <section className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-white">Voice AI Intelligence Overview</h1>
          <p className="mt-1 text-sm text-slate-400">
            Real-time monitoring of Voice AI models, agent platforms, infrastructure, and market moves.
          </p>
        </div>
        <button
          type="button"
          disabled={collectMutation.isPending}
          onClick={() => collectMutation.mutate()}
          className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
        >
          {collectMutation.isPending ? "Collecting Live Feeds..." : "Collect Live Sources Now"}
        </button>
      </header>

      {collectMutation.isError && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-300">
          Collection notice: {(collectMutation.error as Error).message}
        </div>
      )}

      {metricsQuery.isLoading && (
        <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-6 text-sm text-slate-400">
          Loading dashboard metrics...
        </div>
      )}

      {metricsQuery.isError && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-6 text-sm text-rose-300">
          Failed to connect to backend API: {(metricsQuery.error as Error).message}
        </div>
      )}

      {m && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
              <div className="text-xs font-medium uppercase tracking-wider text-slate-400">
                Total Developments
              </div>
              <div className="mt-2 text-2xl font-bold text-white">{m.total_events}</div>
              <div className="mt-1 text-xs text-slate-400">
                <span className="text-sky-300">{m.real_collected_events} real</span> ·{" "}
                <span className="text-violet-300">{m.sample_demo_events} demo</span>
              </div>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
              <div className="text-xs font-medium uppercase tracking-wider text-slate-400">
                Technical vs Business
              </div>
              <div className="mt-2 text-2xl font-bold text-white">
                {m.technical_events} / {m.business_events}
              </div>
              <div className="mt-1 text-xs text-slate-400">Technical / Business split</div>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
              <div className="text-xs font-medium uppercase tracking-wider text-slate-400">
                Needs Review
              </div>
              <div className="mt-2 text-2xl font-bold text-amber-300">
                {m.pending_review_count}
              </div>
              <div className="mt-1 text-xs text-slate-400">Unverified or conflicting</div>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
              <div className="text-xs font-medium uppercase tracking-wider text-slate-400">
                Active Sources
              </div>
              <div className="mt-2 text-2xl font-bold text-emerald-300">
                {m.active_sources_count} / {m.total_sources_count}
              </div>
              <div className="mt-1 text-xs text-slate-400">Enabled feeds & APIs</div>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
              <div className="text-xs font-medium uppercase tracking-wider text-slate-400">
                AI Processing Mode
              </div>
              <div className="mt-2 text-sm font-semibold text-indigo-300">{m.ai_mode}</div>
              <div className="mt-1 text-xs text-slate-400">{m.total_articles} raw articles</div>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
              <h2 className="text-sm font-semibold text-white">Company-Wise Activity</h2>
              <p className="text-xs text-slate-400">Technical vs Business developments by company</p>
              <div className="mt-4 h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={m.company_activity}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="company" stroke="#94a3b8" fontSize={11} />
                    <YAxis stroke="#94a3b8" fontSize={11} allowDecimals={false} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0f172a",
                        borderColor: "#334155",
                        color: "#f8fafc",
                      }}
                    />
                    <Legend />
                    <Bar dataKey="technical" name="Technical" stackId="a" fill="#6366f1" />
                    <Bar dataKey="business" name="Business" stackId="a" fill="#10b981" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
              <h2 className="text-sm font-semibold text-white">Verification Status Distribution</h2>
              <p className="text-xs text-slate-400">
                Evidence-grounded reliability breakdown across stored developments
              </p>
              <div className="mt-4 h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={m.verification_distribution}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} />
                    <YAxis stroke="#94a3b8" fontSize={11} allowDecimals={false} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0f172a",
                        borderColor: "#334155",
                        color: "#f8fafc",
                      }}
                    />
                    <Bar dataKey="count" name="Events">
                      {m.verification_distribution.map((entry) => (
                        <Cell
                          key={entry.name}
                          fill={VERIFICATION_COLORS[entry.name] ?? "#64748b"}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-3">
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5 lg:col-span-2">
              <h2 className="text-sm font-semibold text-white">Recent Important Developments</h2>
              <div className="mt-3 space-y-3">
                {recentEventsQuery.data?.items.map((ev) => (
                  <div
                    key={ev.id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-800 bg-slate-950/60 p-3"
                  >
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-xs font-semibold text-indigo-300">
                          {ev.primary_company_name ?? "Industry-Wide"}
                        </span>
                        <DataOriginBadge origin={ev.data_origin} />
                        <VerificationBadge status={ev.verification_status} />
                      </div>
                      <button
                        type="button"
                        onClick={() => setSelectedEventId(ev.id)}
                        className="mt-1 text-left text-sm font-medium text-white hover:text-indigo-300"
                      >
                        {ev.title}
                      </button>
                    </div>
                    <span className="text-xs text-slate-400">
                      Score {ev.importance_score} · {formatShortDate(ev.event_date)}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="space-y-6">
              <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
                <h2 className="text-sm font-semibold text-white">Key Technology Trends</h2>
                <div className="mt-3 space-y-2">
                  {m.technology_trends.map((trend) => (
                    <div key={trend.name} className="flex items-center justify-between text-xs">
                      <span className="text-slate-300">{trend.name}</span>
                      <span className="rounded bg-slate-800 px-2 py-0.5 font-semibold text-indigo-300">
                        {trend.count}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
                <h2 className="text-sm font-semibold text-white">Recent Collection Runs</h2>
                {runsQuery.data && runsQuery.data.length > 0 ? (
                  <ul className="mt-3 space-y-2 text-xs">
                    {runsQuery.data.slice(0, 5).map((run) => (
                      <li key={run.id} className="flex items-center justify-between text-slate-300">
                        <span className="truncate pr-2">{run.source_name}</span>
                        <span
                          className={
                            run.status === "completed"
                              ? "text-emerald-400"
                              : run.status === "failed"
                                ? "text-rose-400"
                                : "text-slate-400"
                          }
                        >
                          {run.status} ({run.articles_saved} saved)
                        </span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-2 text-xs text-slate-400">
                    No live collection runs triggered yet. Click &ldquo;Collect Live Sources Now&rdquo;
                    above or visit Source Management.
                  </p>
                )}
              </div>
            </div>
          </div>
        </>
      )}

      <EventDetailModal eventId={selectedEventId} onClose={() => setSelectedEventId(null)} />
    </section>
  );
}
