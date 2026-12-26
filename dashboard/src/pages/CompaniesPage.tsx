import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { EventCard } from "../components/EventCard";
import { EventDetailModal } from "../components/EventDetailModal";
import { createCompany, fetchCompanies, fetchEvents } from "../services/api";

export function CompaniesPage() {
  const queryClient = useQueryClient();
  const [selectedCompanyId, setSelectedCompanyId] = useState<string | null>(null);
  const [selectedEventId, setSelectedEventId] = useState<string | null>(null);
  const [showAddForm, setShowAddForm] = useState(false);

  const [name, setName] = useState("");
  const [aliases, setAliases] = useState("");
  const [headquarters, setHeadquarters] = useState("");
  const [websiteUrl, setWebsiteUrl] = useState("");
  const [description, setDescription] = useState("");

  const companiesQuery = useQuery({
    queryKey: ["companies"],
    queryFn: fetchCompanies,
  });

  const activeCompany =
    companiesQuery.data?.find((c) => c.id === selectedCompanyId) ??
    companiesQuery.data?.[0] ??
    null;

  const companyEventsQuery = useQuery({
    queryKey: ["events", "company", activeCompany?.id],
    queryFn: () => fetchEvents({ company_id: activeCompany!.id }),
    enabled: Boolean(activeCompany?.id),
  });

  const addMutation = useMutation({
    mutationFn: () =>
      createCompany({
        name,
        aliases: aliases
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        headquarters: headquarters || undefined,
        website_url: websiteUrl || undefined,
        description: description || undefined,
      }),
    onSuccess: (created) => {
      setName("");
      setAliases("");
      setHeadquarters("");
      setWebsiteUrl("");
      setDescription("");
      setShowAddForm(false);
      setSelectedCompanyId(created.id);
      void queryClient.invalidateQueries({ queryKey: ["companies"] });
    },
  });

  return (
    <section className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-white">Company Intelligence</h1>
          <p className="mt-1 text-sm text-slate-400">
            Configurable Voice AI watchlist covering US, European, and Indian companies.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setShowAddForm((prev) => !prev)}
          className="rounded-lg border border-indigo-500/40 bg-indigo-600/20 px-4 py-2 text-sm font-medium text-indigo-300 hover:bg-indigo-600/30"
        >
          {showAddForm ? "Cancel" : "+ Add Watchlist Company"}
        </button>
      </header>

      {showAddForm && (
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
          <h2 className="text-sm font-semibold text-white">Add Company to Watchlist</h2>
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            <input
              type="text"
              placeholder="Company name (e.g., Skit.ai)"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
            <input
              type="text"
              placeholder="Aliases (comma-separated)"
              value={aliases}
              onChange={(e) => setAliases(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
            <input
              type="text"
              placeholder="Headquarters (e.g., Bengaluru / New York)"
              value={headquarters}
              onChange={(e) => setHeadquarters(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
            <input
              type="url"
              placeholder="Official website URL"
              value={websiteUrl}
              onChange={(e) => setWebsiteUrl(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
            <input
              type="text"
              placeholder="Short company focus description"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white sm:col-span-2"
            />
          </div>
          <div className="mt-3 flex items-center justify-between">
            <span className="text-xs text-rose-400">
              {addMutation.isError ? (addMutation.error as Error).message : ""}
            </span>
            <button
              type="button"
              disabled={!name.trim() || addMutation.isPending}
              onClick={() => addMutation.mutate()}
              className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
            >
              {addMutation.isPending ? "Saving..." : "Save Company"}
            </button>
          </div>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-2">
          {companiesQuery.data?.map((comp) => {
            const isSelected = activeCompany?.id === comp.id;
            return (
              <button
                key={comp.id}
                type="button"
                onClick={() => setSelectedCompanyId(comp.id)}
                className={`w-full rounded-xl border p-4 text-left transition-colors ${
                  isSelected
                    ? "border-indigo-500 bg-indigo-950/30"
                    : "border-slate-800 bg-slate-900/50 hover:border-slate-700"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-white">{comp.name}</span>
                  <span className="rounded bg-slate-800 px-2 py-0.5 text-xs text-slate-300">
                    {comp.event_count} event{comp.event_count === 1 ? "" : "s"}
                  </span>
                </div>
                {comp.headquarters && (
                  <p className="mt-1 text-xs text-slate-400">{comp.headquarters}</p>
                )}
              </button>
            );
          })}
        </div>

        <div className="space-y-5 lg:col-span-2">
          {activeCompany && (
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <h2 className="text-xl font-semibold text-white">{activeCompany.name}</h2>
                  {activeCompany.headquarters && (
                    <p className="text-xs text-slate-400">{activeCompany.headquarters}</p>
                  )}
                </div>
                <div className="flex gap-3 text-xs">
                  {activeCompany.website_url && (
                    <a
                      href={activeCompany.website_url}
                      target="_blank"
                      rel="noreferrer"
                      className="rounded border border-slate-700 px-3 py-1 text-sky-400 hover:bg-slate-800"
                    >
                      Official Site
                    </a>
                  )}
                  {activeCompany.docs_url && (
                    <a
                      href={activeCompany.docs_url}
                      target="_blank"
                      rel="noreferrer"
                      className="rounded border border-slate-700 px-3 py-1 text-sky-400 hover:bg-slate-800"
                    >
                      Documentation
                    </a>
                  )}
                </div>
              </div>
              {activeCompany.description && (
                <p className="mt-3 text-sm text-slate-300">{activeCompany.description}</p>
              )}
              <div className="mt-4 flex flex-wrap gap-4 text-xs text-slate-400">
                <span>
                  Technical updates:{" "}
                  <strong className="text-indigo-300">{activeCompany.technical_count}</strong>
                </span>
                <span>
                  Business updates:{" "}
                  <strong className="text-emerald-300">{activeCompany.business_count}</strong>
                </span>
                {activeCompany.aliases.length > 0 && (
                  <span>Aliases: {activeCompany.aliases.join(", ")}</span>
                )}
              </div>
            </div>
          )}

          <div className="space-y-4">
            <h3 className="text-sm font-semibold text-slate-200">
              Company Developments ({companyEventsQuery.data?.total ?? 0})
            </h3>
            {companyEventsQuery.data?.items.length === 0 ? (
              <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-6 text-sm text-slate-400">
                No developments recorded yet for this company. Run live collection or test the AI
                Pipeline Lab to ingest an article.
              </div>
            ) : (
              companyEventsQuery.data?.items.map((ev) => (
                <EventCard key={ev.id} event={ev} onInspect={setSelectedEventId} />
              ))
            )}
          </div>
        </div>
      </div>

      <EventDetailModal eventId={selectedEventId} onClose={() => setSelectedEventId(null)} />
    </section>
  );
}
