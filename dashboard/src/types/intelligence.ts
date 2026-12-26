export type VerificationStatus =
  | "verified"
  | "corroborated"
  | "partially_verified"
  | "unverified"
  | "conflicting"
  | "rejected";

export type EventType = "technical" | "business";
export type DataOrigin = "real_collected" | "sample_demo";

export interface HealthStatus {
  status: string;
  environment: string;
  version: string;
}

export interface NameCount {
  name: string;
  count: number;
}

export interface CompanyActivityMetric {
  company: string;
  technical: number;
  business: number;
  total: number;
}

export interface DashboardMetrics {
  total_events: number;
  total_articles: number;
  real_collected_events: number;
  sample_demo_events: number;
  technical_events: number;
  business_events: number;
  pending_review_count: number;
  active_sources_count: number;
  total_sources_count: number;
  ai_mode: string;
  verification_distribution: NameCount[];
  company_activity: CompanyActivityMetric[];
  category_breakdown: NameCount[];
  technology_trends: NameCount[];
}

export interface CompanyRead {
  id: string;
  name: string;
  aliases: string[];
  description: string | null;
  headquarters: string | null;
  website_url: string | null;
  docs_url: string | null;
  is_active: boolean;
  event_count: number;
  technical_count: number;
  business_count: number;
  latest_event_date: string | null;
}

export interface CompanyCreate {
  name: string;
  aliases: string[];
  description?: string;
  headquarters?: string;
  website_url?: string;
  docs_url?: string;
}

export interface SourceRead {
  id: string;
  name: string;
  company_id: string | null;
  company_name: string | null;
  canonical_url: string;
  source_type: string;
  collection_method: string;
  feed_url: string | null;
  reliability_tier: number;
  poll_interval_minutes: number;
  is_enabled: boolean;
  last_successful_fetch_at: string | null;
  last_error: string | null;
  error_count: number;
}

export interface CollectionRunRead {
  id: string;
  source_id: string;
  source_name: string;
  status: string;
  articles_discovered: number;
  articles_saved: number;
  error_message: string | null;
  started_at: string;
  finished_at: string | null;
}

export interface EventRead {
  id: string;
  title: string;
  description: string;
  why_it_matters: string | null;
  primary_company_id: string | null;
  primary_company_name: string | null;
  related_companies: string[];
  event_type: EventType;
  category: string;
  technology_tags: string[];
  event_date: string | null;
  discovered_at: string;
  importance_score: number;
  verification_status: VerificationStatus;
  data_origin: DataOrigin;
  primary_source_url: string | null;
  primary_source_name: string | null;
  source_count: number;
  claim_count: number;
}

export interface SourceLinkRead {
  article_id: string;
  title: string;
  canonical_url: string;
  source_name: string;
  reliability_tier: number;
  published_at: string | null;
  is_primary: boolean;
}

export interface ClaimEvidenceRead {
  id: string;
  article_id: string;
  source_url: string | null;
  evidence_quote: string;
  source_location: string | null;
  supports_claim: boolean;
}

export interface ClaimRead {
  id: string;
  claim_text: string;
  verification_status: VerificationStatus;
  evidence: ClaimEvidenceRead[];
}

export interface VerificationDetailRead {
  status: VerificationStatus;
  evidence_quality_score: number;
  factors: Record<string, unknown>;
  explanation: string;
  created_at: string;
}

export interface AiAnalysisRead {
  summary: string;
  why_it_matters: string | null;
  technical_details: string[];
  business_details: string[];
  model_name: string;
  prompt_version: string;
  executed_at: string;
}

export interface ReviewActionRead {
  id: string;
  decision: VerificationStatus;
  notes: string | null;
  created_at: string;
}

export interface EventDetail extends EventRead {
  sources: SourceLinkRead[];
  claims: ClaimRead[];
  verification: VerificationDetailRead | null;
  analysis: AiAnalysisRead | null;
  reviews: ReviewActionRead[];
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  limit: number;
  offset: number;
}

export interface ReportRead {
  id: string;
  report_type: "daily" | "weekly";
  period_start: string;
  period_end: string;
  content: Record<string, unknown>;
  generated_at: string;
}

export interface ProcessArticleRequest {
  title: string;
  url: string;
  raw_text: string;
  source_name: string;
  data_origin: DataOrigin;
}

export interface PipelineStageTrace {
  stage: string;
  status: string;
  detail: string;
}

export interface ProcessArticleResponse {
  event_id: string;
  article_id: string;
  deduplicated: boolean;
  processing_mode: string;
  stages: PipelineStageTrace[];
}

export interface SettingsSummary {
  app_env: string;
  database_backend: string;
  llm_configured: boolean;
  llm_provider: string;
  collection_interval_minutes: number;
  max_articles_per_source_per_run: number;
  email_notifications: string;
}
