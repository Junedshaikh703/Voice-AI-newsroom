import { useQuery } from "@tanstack/react-query";
import { fetchSettingsSummary } from "../services/api";

export function SettingsPage() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["settings-summary"],
    queryFn: fetchSettingsSummary,
  });

  return (
    <section className="space-y-6">
      <header>
        <h1 className="text-2xl font-semibold text-white">Platform Settings & Scope</h1>
        <p className="mt-1 text-sm text-slate-400">
          Non-sensitive runtime configuration and prototype boundaries.
        </p>
      </header>

      {isLoading && <p className="text-sm text-slate-400">Loading settings...</p>}
      {isError && <p className="text-sm text-rose-400">Unable to load settings summary.</p>}

      {data && (
        <div className="grid gap-4 rounded-xl border border-slate-800 bg-slate-900/60 p-5 sm:grid-cols-2">
          <div>
            <div className="text-xs text-slate-400">Environment</div>
            <div className="mt-1 text-sm font-medium text-white">{data.app_env}</div>
          </div>
          <div>
            <div className="text-xs text-slate-400">Database Backend</div>
            <div className="mt-1 text-sm font-medium text-white">{data.database_backend}</div>
          </div>
          <div>
            <div className="text-xs text-slate-400">AI Processing Mode</div>
            <div className="mt-1 text-sm font-medium text-indigo-300">
              {data.llm_configured
                ? `LLM Configured (${data.llm_provider})`
                : "Deterministic Heuristic Pipeline (No external LLM key required)"}
            </div>
          </div>
          <div>
            <div className="text-xs text-slate-400">Notification Scope</div>
            <div className="mt-1 text-sm font-medium text-amber-300">{data.email_notifications}</div>
          </div>
          <div>
            <div className="text-xs text-slate-400">Collection Interval</div>
            <div className="mt-1 text-sm font-medium text-white">
              {data.collection_interval_minutes} minutes (manual trigger in prototype)
            </div>
          </div>
          <div>
            <div className="text-xs text-slate-400">Max Articles per Source Run</div>
            <div className="mt-1 text-sm font-medium text-white">
              {data.max_articles_per_source_per_run}
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
