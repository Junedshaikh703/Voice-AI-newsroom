import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { formatShortDate } from "../components/Badges";
import {
  fetchCollectionRuns,
  fetchSources,
  toggleSourceEnabled,
  triggerAllCollections,
  triggerSourceCollect,
} from "../services/api";

export function SourcesPage() {
  const queryClient = useQueryClient();

  const sourcesQuery = useQuery({
    queryKey: ["sources"],
    queryFn: fetchSources,
  });

  const runsQuery = useQuery({
    queryKey: ["collection-runs"],
    queryFn: fetchCollectionRuns,
  });

  const invalidateAll = () => {
    void queryClient.invalidateQueries({ queryKey: ["sources"] });
    void queryClient.invalidateQueries({ queryKey: ["collection-runs"] });
    void queryClient.invalidateQueries({ queryKey: ["events"] });
    void queryClient.invalidateQueries({ queryKey: ["metrics"] });
  };

  const toggleMutation = useMutation({
    mutationFn: ({ id, enabled }: { id: string; enabled: boolean }) =>
      toggleSourceEnabled(id, enabled),
    onSuccess: invalidateAll,
  });

  const collectOneMutation = useMutation({
    mutationFn: (id: string) => triggerSourceCollect(id),
    onSuccess: invalidateAll,
  });

  const collectAllMutation = useMutation({
    mutationFn: triggerAllCollections,
    onSuccess: invalidateAll,
  });

  return (
    <section className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-white">Source Management & Monitoring</h1>
          <p className="mt-1 text-sm text-slate-400">
            Configure monitored RSS feeds, research APIs, and official company sources. Live
            collection fetches public arXiv and RSS/Atom endpoints.
          </p>
        </div>
        <button
          type="button"
          disabled={collectAllMutation.isPending}
          onClick={() => collectAllMutation.mutate()}
          className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
        >
          {collectAllMutation.isPending ? "Collecting..." : "Collect All Enabled Sources"}
        </button>
      </header>

      <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900/60">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-slate-800 bg-slate-900 text-slate-400">
            <tr>
              <th className="px-4 py-3">Source</th>
              <th className="px-4 py-3">Company / Type</th>
              <th className="px-4 py-3">Method</th>
              <th className="px-4 py-3">Tier</th>
              <th className="px-4 py-3">Last Success</th>
              <th className="px-4 py-3">Status / Errors</th>
              <th className="px-4 py-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/80 text-slate-300">
            {sourcesQuery.data?.map((src) => (
              <tr key={src.id} className="hover:bg-slate-800/30">
                <td className="px-4 py-3">
                  <div className="font-medium text-white">{src.name}</div>
                  <a
                    href={src.canonical_url}
                    target="_blank"
                    rel="noreferrer"
                    className="text-[11px] text-sky-400 underline"
                  >
                    {src.canonical_url}
                  </a>
                </td>
                <td className="px-4 py-3">
                  <div>{src.company_name ?? "Industry / Publisher"}</div>
                  <div className="text-[11px] text-slate-500">{src.source_type}</div>
                </td>
                <td className="px-4 py-3">
                  <span className="rounded bg-slate-800 px-2 py-0.5 uppercase">
                    {src.collection_method}
                  </span>
                </td>
                <td className="px-4 py-3">Tier {src.reliability_tier}</td>
                <td className="px-4 py-3">
                  {src.last_successful_fetch_at
                    ? formatShortDate(src.last_successful_fetch_at)
                    : "Never"}
                </td>
                <td className="px-4 py-3">
                  {src.last_error ? (
                    <span className="text-rose-400">
                      Error ({src.error_count}): {src.last_error.slice(0, 70)}
                    </span>
                  ) : (
                    <span className={src.is_enabled ? "text-emerald-400" : "text-slate-500"}>
                      {src.is_enabled ? "Enabled" : "Disabled"}
                    </span>
                  )}
                </td>
                <td className="px-4 py-3 text-right">
                  <div className="flex justify-end gap-2">
                    <button
                      type="button"
                      onClick={() =>
                        toggleMutation.mutate({ id: src.id, enabled: !src.is_enabled })
                      }
                      className="rounded border border-slate-700 px-2.5 py-1 text-[11px] hover:bg-slate-800"
                    >
                      {src.is_enabled ? "Disable" : "Enable"}
                    </button>
                    <button
                      type="button"
                      disabled={collectOneMutation.isPending}
                      onClick={() => collectOneMutation.mutate(src.id)}
                      className="rounded bg-indigo-600/20 px-2.5 py-1 text-[11px] text-indigo-300 hover:bg-indigo-600/30 disabled:opacity-50"
                    >
                      Collect Now
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
        <h2 className="text-sm font-semibold text-white">Collection Run History</h2>
        {!runsQuery.data || runsQuery.data.length === 0 ? (
          <p className="mt-2 text-xs text-slate-400">
            No collection runs executed yet. Click &ldquo;Collect Now&rdquo; on an RSS or API
            source above to fetch live Voice AI updates.
          </p>
        ) : (
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="border-b border-slate-800 text-slate-400">
                <tr>
                  <th className="py-2 pr-4">Source</th>
                  <th className="py-2 pr-4">Status</th>
                  <th className="py-2 pr-4">Discovered</th>
                  <th className="py-2 pr-4">New Saved</th>
                  <th className="py-2">Notes / Errors</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {runsQuery.data.map((run) => (
                  <tr key={run.id}>
                    <td className="py-2 pr-4 font-medium text-white">{run.source_name}</td>
                    <td className="py-2 pr-4">
                      <span
                        className={
                          run.status === "completed"
                            ? "text-emerald-400"
                            : run.status === "failed"
                              ? "text-rose-400"
                              : "text-amber-300"
                        }
                      >
                        {run.status}
                      </span>
                    </td>
                    <td className="py-2 pr-4">{run.articles_discovered}</td>
                    <td className="py-2 pr-4">{run.articles_saved}</td>
                    <td className="py-2 text-slate-400">{run.error_message ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}
