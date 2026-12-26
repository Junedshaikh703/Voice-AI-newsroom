import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { DataOriginBadge, VerificationBadge, formatShortDate } from "../components/Badges";
import { EventDetailModal } from "../components/EventDetailModal";
import { fetchReports, generateReport } from "../services/api";
import type { DataOrigin, VerificationStatus } from "../types/intelligence";

interface ReportEventItem {
  event_id: string;
  headline: string;
  company: string;
  category: string;
  summary: string;
  why_it_matters?: string;
  importance_score: number;
  verification_status: VerificationStatus;
  data_origin: DataOrigin;
  sources: string[];
}

export function ReportsPage() {
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<"daily" | "weekly">("daily");
  const [selectedReportId, setSelectedReportId] = useState<string | null>(null);
  const [inspectEventId, setInspectEventId] = useState<string | null>(null);

  const reportsQuery = useQuery({
    queryKey: ["reports", activeTab],
    queryFn: () => fetchReports(activeTab),
  });

  const generateMutation = useMutation({
    mutationFn: () => generateReport(activeTab),
    onSuccess: (created) => {
      setSelectedReportId(created.id);
      void queryClient.invalidateQueries({ queryKey: ["reports"] });
    },
  });

  const activeReport =
    reportsQuery.data?.find((r) => r.id === selectedReportId) ?? reportsQuery.data?.[0] ?? null;

  const content = activeReport?.content ?? {};
  const companyComparison =
    (content.company_activity_comparison as
      | { company: string; technical: number; business: number; total: number }[]
      | undefined) ?? [];

  const renderItemList = (items: ReportEventItem[] | undefined, emptyMsg: string) => {
    if (!items || items.length === 0) {
      return <p className="text-xs text-slate-400">{emptyMsg}</p>;
    }
    return (
      <div className="space-y-3">
        {items.map((item) => (
          <div
            key={item.event_id}
            className="rounded-lg border border-slate-800 bg-slate-950/60 p-3"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded bg-slate-800 px-2 py-0.5 text-xs font-semibold text-slate-200">
                  {item.company}
                </span>
                <DataOriginBadge origin={item.data_origin} />
                <VerificationBadge status={item.verification_status} />
              </div>
              <button
                type="button"
                onClick={() => setInspectEventId(item.event_id)}
                className="text-xs text-indigo-300 underline hover:text-indigo-200"
              >
                Inspect Details
              </button>
            </div>
            <h4 className="mt-2 text-sm font-semibold text-white">{item.headline}</h4>
            <p className="mt-1 text-xs text-slate-300">{item.summary}</p>
            {item.sources.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-2 text-[11px]">
                {item.sources.map((url) => (
                  <a
                    key={url}
                    href={url}
                    target="_blank"
                    rel="noreferrer"
                    className="text-sky-400 underline hover:text-sky-300"
                  >
                    {url}
                  </a>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>
    );
  };

  return (
    <section className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-white">Intelligence Reports</h1>
          <p className="mt-1 text-sm text-slate-400">
            Dashboard-only daily and weekly intelligence briefs stored in the database. Automated
            email delivery is excluded from scope.
          </p>
        </div>
        <button
          type="button"
          disabled={generateMutation.isPending}
          onClick={() => generateMutation.mutate()}
          className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
        >
          {generateMutation.isPending
            ? "Generating..."
            : `Generate New ${activeTab === "daily" ? "Daily" : "Weekly"} Report`}
        </button>
      </header>

      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-3">
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => {
              setActiveTab("daily");
              setSelectedReportId(null);
            }}
            className={`rounded-lg px-4 py-2 text-sm font-medium ${
              activeTab === "daily"
                ? "bg-indigo-600 text-white"
                : "bg-slate-900 text-slate-400 hover:text-white"
            }`}
          >
            Daily Report
          </button>
          <button
            type="button"
            onClick={() => {
              setActiveTab("weekly");
              setSelectedReportId(null);
            }}
            className={`rounded-lg px-4 py-2 text-sm font-medium ${
              activeTab === "weekly"
                ? "bg-indigo-600 text-white"
                : "bg-slate-900 text-slate-400 hover:text-white"
            }`}
          >
            Weekly Report
          </button>
        </div>

        {reportsQuery.data && reportsQuery.data.length > 0 && (
          <select
            aria-label="Select report snapshot"
            value={activeReport?.id ?? ""}
            onChange={(e) => setSelectedReportId(e.target.value)}
            className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-white"
          >
            {reportsQuery.data.map((rep) => (
              <option key={rep.id} value={rep.id}>
                Snapshot: {formatShortDate(rep.generated_at)} ({rep.id})
              </option>
            ))}
          </select>
        )}
      </div>

      {reportsQuery.isLoading && <p className="text-sm text-slate-400">Loading reports...</p>}

      {activeReport && (
        <div className="space-y-6">
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg font-semibold text-white">
                {String(content.title ?? `${activeTab.toUpperCase()} Report`)}
              </h2>
              <span className="text-xs text-slate-400">
                Generated: {formatShortDate(activeReport.generated_at)}
              </span>
            </div>
            <p className="mt-2 text-sm text-slate-300">{String(content.executive_summary ?? "")}</p>
            <p className="mt-2 text-xs text-slate-400">{String(content.scope_note ?? "")}</p>
          </div>

          {activeTab === "daily" ? (
            <div className="grid gap-6 lg:grid-cols-2">
              <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
                <h3 className="mb-3 text-sm font-semibold text-white">Technical Updates</h3>
                {renderItemList(
                  content.technical_updates as ReportEventItem[] | undefined,
                  "No technical updates in this window.",
                )}
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
                <h3 className="mb-3 text-sm font-semibold text-white">Business Updates</h3>
                {renderItemList(
                  content.business_updates as ReportEventItem[] | undefined,
                  "No business updates in this window.",
                )}
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5 lg:col-span-2">
                <h3 className="mb-3 text-sm font-semibold text-amber-300">
                  Unverified or Conflicting Findings
                </h3>
                {renderItemList(
                  content.unverified_or_conflicting as ReportEventItem[] | undefined,
                  "No unverified or conflicting findings.",
                )}
              </div>
            </div>
          ) : (
            <div className="space-y-6">
              {companyComparison.length > 0 && (
                <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
                  <h3 className="text-sm font-semibold text-white">Company Activity Comparison</h3>
                  <div className="mt-4 h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={companyComparison}>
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
                        <Bar dataKey="technical" name="Technical" fill="#6366f1" />
                        <Bar dataKey="business" name="Business" fill="#10b981" />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              )}

              <div className="grid gap-6 lg:grid-cols-2">
                <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
                  <h3 className="text-sm font-semibold text-white">Competitive Landscape</h3>
                  <p className="mt-2 text-xs leading-relaxed text-slate-300">
                    {String(content.competitive_landscape ?? "")}
                  </p>
                </div>
                <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
                  <h3 className="text-sm font-semibold text-white">Topics to Monitor Next Week</h3>
                  <ul className="mt-2 list-disc space-y-1.5 pl-4 text-xs text-slate-300">
                    {((content.topics_to_monitor_next_week as string[] | undefined) ?? []).map(
                      (topic) => (
                        <li key={topic}>{topic}</li>
                      ),
                    )}
                  </ul>
                </div>
              </div>

              <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
                <h3 className="mb-3 text-sm font-semibold text-white">Major Weekly Developments</h3>
                {renderItemList(
                  content.major_developments as ReportEventItem[] | undefined,
                  "No developments recorded.",
                )}
              </div>
            </div>
          )}
        </div>
      )}

      <EventDetailModal eventId={inspectEventId} onClose={() => setInspectEventId(null)} />
    </section>
  );
}
