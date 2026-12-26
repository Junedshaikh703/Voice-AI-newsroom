import type { DataOrigin, EventType, VerificationStatus } from "../types/intelligence";

const VERIFICATION_STYLES: Record<VerificationStatus, { label: string; classes: string }> = {
  verified: {
    label: "Verified",
    classes: "border-emerald-500/40 bg-emerald-500/15 text-emerald-300",
  },
  corroborated: {
    label: "Corroborated",
    classes: "border-teal-500/40 bg-teal-500/15 text-teal-300",
  },
  partially_verified: {
    label: "Partially Verified",
    classes: "border-amber-500/40 bg-amber-500/15 text-amber-300",
  },
  unverified: {
    label: "Unverified",
    classes: "border-slate-500/40 bg-slate-500/15 text-slate-300",
  },
  conflicting: {
    label: "Conflicting",
    classes: "border-rose-500/40 bg-rose-500/15 text-rose-300",
  },
  rejected: {
    label: "Rejected",
    classes: "border-red-600/40 bg-red-600/15 text-red-300",
  },
};

export function VerificationBadge({ status }: { status: VerificationStatus }) {
  const style = VERIFICATION_STYLES[status] ?? VERIFICATION_STYLES.unverified;
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${style.classes}`}
    >
      {style.label}
    </span>
  );
}

export function DataOriginBadge({ origin }: { origin: DataOrigin }) {
  if (origin === "real_collected") {
    return (
      <span className="inline-flex items-center rounded-full border border-sky-500/40 bg-sky-500/15 px-2.5 py-0.5 text-xs font-medium text-sky-300">
        Real Collected
      </span>
    );
  }
  return (
    <span className="inline-flex items-center rounded-full border border-violet-500/40 bg-violet-500/15 px-2.5 py-0.5 text-xs font-medium text-violet-300">
      Sample Demo
    </span>
  );
}

export function EventTypeBadge({ eventType }: { eventType: EventType }) {
  const isTech = eventType === "technical";
  return (
    <span
      className={`inline-flex items-center rounded-md px-2 py-0.5 text-xs font-medium ${
        isTech
          ? "bg-indigo-500/20 text-indigo-300"
          : "bg-emerald-500/20 text-emerald-300"
      }`}
    >
      {isTech ? "Technical" : "Business"}
    </span>
  );
}

export function formatCategoryLabel(category: string): string {
  return category
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

export function formatShortDate(iso: string | null): string {
  if (!iso) return "Date unknown";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "Date unknown";
  return d.toLocaleDateString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}
