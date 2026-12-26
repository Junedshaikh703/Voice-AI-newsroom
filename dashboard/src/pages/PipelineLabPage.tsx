import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { EventDetailModal } from "../components/EventDetailModal";
import { processArticlePipeline } from "../services/api";

const PRESET_EXAMPLES = [
  {
    label: "LiveKit WebRTC Latency Update",
    title: "LiveKit improves real-time voice agent TURN routing and SIP barge-in latency",
    url: "https://livekit.io/blog?demo=pipeline-livekit-example",
    source_name: "Pipeline Lab Demo",
    raw_text:
      "LiveKit introduced an updated edge media routing mode for its open-source Agents framework. " +
      "The release focuses on reducing real-time WebRTC audio jitter and speeding up SIP telephony " +
      "interruption handling during spoken dialogue. Developers can adopt the streaming configuration " +
      "directly inside Python and Node voice agent pipelines.",
  },
  {
    label: "Sarvam AI Multilingual Partnership",
    title: "Sarvam AI announces enterprise telephony partnership for Indic STT and TTS",
    url: "https://www.sarvam.ai/?demo=pipeline-sarvam-example",
    source_name: "Pipeline Lab Demo",
    raw_text:
      "Sarvam AI announced a strategic enterprise partnership to deploy Hindi and Tamil voice agents " +
      "across automated customer support telephony lines. The deployment pairs code-mixed speech " +
      "recognition with low-latency regional text-to-speech synthesis and enterprise pricing tiers.",
  },
];

export function PipelineLabPage() {
  const queryClient = useQueryClient();
  const [title, setTitle] = useState(PRESET_EXAMPLES[0].title);
  const [url, setUrl] = useState(PRESET_EXAMPLES[0].url);
  const [sourceName, setSourceName] = useState(PRESET_EXAMPLES[0].source_name);
  const [rawText, setRawText] = useState(PRESET_EXAMPLES[0].raw_text);
  const [inspectEventId, setInspectEventId] = useState<string | null>(null);

  const processMutation = useMutation({
    mutationFn: () =>
      processArticlePipeline({
        title,
        url,
        raw_text: rawText,
        source_name: sourceName,
        data_origin: "sample_demo",
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["events"] });
      void queryClient.invalidateQueries({ queryKey: ["metrics"] });
      void queryClient.invalidateQueries({ queryKey: ["companies"] });
    },
  });

  return (
    <section className="space-y-6">
      <header>
        <h1 className="text-2xl font-semibold text-white">AI Intelligence Processing Lab</h1>
        <p className="mt-1 text-sm text-slate-400">
          Demonstrate how raw article text moves through normalization, company matching,
          classification, claim/evidence extraction, deduplication, and verification.
        </p>
      </header>

      <div className="flex flex-wrap gap-2">
        {PRESET_EXAMPLES.map((preset) => (
          <button
            key={preset.label}
            type="button"
            onClick={() => {
              setTitle(preset.title);
              setUrl(preset.url);
              setSourceName(preset.source_name);
              setRawText(preset.raw_text);
            }}
            className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-slate-300 hover:border-indigo-500 hover:text-white"
          >
            Load Preset: {preset.label}
          </button>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="space-y-4 rounded-xl border border-slate-800 bg-slate-900/60 p-5">
          <h2 className="text-sm font-semibold text-white">1. Raw Article Input</h2>
          <div>
            <label className="block text-xs text-slate-400">Article Headline</label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs text-slate-400">Source URL</label>
              <input
                type="url"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-400">Source Name</label>
              <input
                type="text"
                value={sourceName}
                onChange={(e) => setSourceName(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs text-slate-400">Raw Article Text or HTML</label>
            <textarea
              rows={6}
              value={rawText}
              onChange={(e) => setRawText(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
          </div>
          <button
            type="button"
            disabled={processMutation.isPending}
            onClick={() => processMutation.mutate()}
            className="w-full rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
          >
            {processMutation.isPending
              ? "Processing Pipeline..."
              : "Run Intelligence Processing Pipeline"}
          </button>
          {processMutation.isError && (
            <p className="text-xs text-rose-400">{(processMutation.error as Error).message}</p>
          )}
        </div>

        <div className="space-y-4 rounded-xl border border-slate-800 bg-slate-900/60 p-5">
          <h2 className="text-sm font-semibold text-white">2. Structured Pipeline Output</h2>
          {!processMutation.data ? (
            <p className="text-sm text-slate-400">
              Submit an article on the left to observe each pipeline stage and inspect the resulting
              evidence-linked intelligence record.
            </p>
          ) : (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs">
                <span className="text-emerald-300">
                  {processMutation.data.deduplicated
                    ? "Deduplicated into existing event"
                    : "Created new structured intelligence event"}
                </span>
                <span className="text-slate-300">
                  Mode: <code>{processMutation.data.processing_mode}</code>
                </span>
              </div>

              <ol className="space-y-2.5">
                {processMutation.data.stages.map((st) => (
                  <li
                    key={st.stage}
                    className="rounded-lg border border-slate-800 bg-slate-950/70 p-3"
                  >
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-semibold text-indigo-300">{st.stage}</span>
                      <span className="rounded bg-slate-800 px-2 py-0.5 text-slate-300">
                        {st.status}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-slate-300">{st.detail}</p>
                  </li>
                ))}
              </ol>

              <button
                type="button"
                onClick={() => setInspectEventId(processMutation.data.event_id)}
                className="w-full rounded-lg border border-indigo-500 bg-indigo-600/20 px-4 py-2 text-sm font-medium text-indigo-200 hover:bg-indigo-600/30"
              >
                Inspect Stored Event, Claims & Evidence
              </button>
            </div>
          )}
        </div>
      </div>

      <EventDetailModal eventId={inspectEventId} onClose={() => setInspectEventId(null)} />
    </section>
  );
}
