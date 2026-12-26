import type {
  CollectionRunRead,
  CompanyCreate,
  CompanyRead,
  DashboardMetrics,
  EventDetail,
  EventRead,
  HealthStatus,
  PaginatedResponse,
  ProcessArticleRequest,
  ProcessArticleResponse,
  ReportRead,
  ReviewActionRead,
  SettingsSummary,
  SourceRead,
  VerificationStatus,
} from "../types/intelligence";

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const errBody = (await response.json()) as { detail?: string };
      if (errBody.detail) {
        message = errBody.detail;
      }
    } catch {
      // keep status fallback
    }
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

export function fetchHealth(): Promise<HealthStatus> {
  return requestJson<HealthStatus>("/health");
}

export function fetchMetrics(): Promise<DashboardMetrics> {
  return requestJson<DashboardMetrics>("/api/v1/metrics");
}

export function fetchCompanies(): Promise<CompanyRead[]> {
  return requestJson<CompanyRead[]>("/api/v1/companies");
}

export function createCompany(payload: CompanyCreate): Promise<CompanyRead> {
  return requestJson<CompanyRead>("/api/v1/companies", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export interface EventFilterParams {
  q?: string;
  company_id?: string;
  event_type?: string;
  technology?: string;
  verification_status?: string;
  data_origin?: string;
  min_importance?: number;
  days?: number;
  limit?: number;
}

export function fetchEvents(params: EventFilterParams = {}): Promise<PaginatedResponse<EventRead>> {
  const sp = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== "" && value !== null) {
      sp.set(key, String(value));
    }
  });
  const qs = sp.toString();
  return requestJson<PaginatedResponse<EventRead>>(`/api/v1/events${qs ? `?${qs}` : ""}`);
}

export function fetchEventDetail(eventId: string): Promise<EventDetail> {
  return requestJson<EventDetail>(`/api/v1/events/${eventId}`);
}

export function submitEventReview(
  eventId: string,
  payload: { decision: VerificationStatus; notes: string; reviewer_name: string },
): Promise<ReviewActionRead> {
  return requestJson<ReviewActionRead>(`/api/v1/events/${eventId}/review`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchSources(): Promise<SourceRead[]> {
  return requestJson<SourceRead[]>("/api/v1/sources");
}

export function toggleSourceEnabled(sourceId: string, isEnabled: boolean): Promise<SourceRead> {
  return requestJson<SourceRead>(`/api/v1/sources/${sourceId}`, {
    method: "PATCH",
    body: JSON.stringify({ is_enabled: isEnabled }),
  });
}

export function triggerSourceCollect(sourceId: string): Promise<CollectionRunRead> {
  return requestJson<CollectionRunRead>(`/api/v1/sources/${sourceId}/collect`, {
    method: "POST",
  });
}

export function triggerAllCollections(): Promise<CollectionRunRead[]> {
  return requestJson<CollectionRunRead[]>("/api/v1/sources/collect-all", {
    method: "POST",
  });
}

export function fetchCollectionRuns(): Promise<CollectionRunRead[]> {
  return requestJson<CollectionRunRead[]>("/api/v1/collection-runs");
}

export function fetchReports(reportType?: "daily" | "weekly"): Promise<ReportRead[]> {
  const qs = reportType ? `?report_type=${reportType}` : "";
  return requestJson<ReportRead[]>(`/api/v1/reports${qs}`);
}

export function generateReport(reportType: "daily" | "weekly"): Promise<ReportRead> {
  return requestJson<ReportRead>("/api/v1/reports/generate", {
    method: "POST",
    body: JSON.stringify({ report_type: reportType }),
  });
}

export function processArticlePipeline(
  payload: ProcessArticleRequest,
): Promise<ProcessArticleResponse> {
  return requestJson<ProcessArticleResponse>("/api/v1/pipeline/process", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchSettingsSummary(): Promise<SettingsSummary> {
  return requestJson<SettingsSummary>("/api/v1/settings/summary");
}
