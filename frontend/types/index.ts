export type UserRole = "OWNER" | "ADMIN" | "MANAGER" | "AGENT";
export type OrderStatus =
  | "PENDING"
  | "CONFIRMED"
  | "PROCESSING"
  | "SHIPPED"
  | "DELIVERED"
  | "CANCELLED"
  | "RETURNED";
export type TicketStatus = "OPEN" | "IN_PROGRESS" | "PENDING" | "RESOLVED" | "CLOSED";
export type TicketPriority = "LOW" | "MEDIUM" | "HIGH" | "URGENT";
export type SenderType = "CUSTOMER" | "AGENT" | "SYSTEM";
export type CsvEntityType = "customers" | "products" | "orders" | "order_items";

export interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface Workspace {
  id: string;
  name: string;
  slug: string;
  business_type: string;
  role: UserRole | null;
  created_at: string;
  updated_at: string;
}

export interface WorkspaceMember {
  user_id: string;
  email: string;
  full_name: string;
  role: UserRole;
  joined_at: string;
}

export interface Customer {
  id: string;
  organization_id: string;
  customer_code: string | null;
  full_name: string;
  email: string | null;
  phone: string | null;
  address: string | null;
  city: string | null;
  country: string | null;
  external_id: string | null;
  source: string;
  created_at: string;
  updated_at: string;
}

export interface Product {
  id: string;
  organization_id: string;
  sku: string | null;
  name: string;
  description: string | null;
  category: string | null;
  price: string;
  currency: string;
  is_active: boolean;
  external_id: string | null;
  source: string;
  created_at: string;
  updated_at: string;
}

export interface OrderItem {
  id: string;
  order_id: string;
  product_id: string;
  product_name: string | null;
  product_sku: string | null;
  quantity: number;
  unit_price: string;
  subtotal: string;
}

export interface Order {
  id: string;
  organization_id: string;
  customer_id: string;
  customer_name: string | null;
  order_number: string;
  status: OrderStatus;
  total_amount: string;
  currency: string;
  order_date: string;
  shipped_at: string | null;
  delivered_at: string | null;
  external_id: string | null;
  source: string;
  created_at: string;
  updated_at: string;
}

export interface OrderDetail extends Order {
  customer: Customer | null;
  items: OrderItem[];
}

export interface TicketMessage {
  id: string;
  organization_id: string;
  ticket_id: string;
  sender_type: SenderType;
  sender_user_id: string | null;
  content: string;
  is_internal: boolean;
  created_at: string;
}

export interface TicketEvent {
  id: string;
  organization_id: string;
  ticket_id: string;
  actor_user_id: string | null;
  event_type: string;
  previous_value: string | null;
  new_value: string | null;
  metadata_json: Record<string, unknown> | null;
  created_at: string;
}

export interface Ticket {
  id: string;
  organization_id: string;
  customer_id: string;
  customer_name: string | null;
  order_id: string | null;
  assigned_user_id: string | null;
  subject: string;
  description: string;
  category: string | null;
  priority: TicketPriority;
  sentiment: string | null;
  status: TicketStatus;
  source: string;
  created_by_user_id: string;
  created_at: string;
  updated_at: string;
  resolved_at: string | null;
}

export interface TicketDetail extends Ticket {
  customer: Customer | null;
  order: Order | null;
  messages: TicketMessage[];
  events: TicketEvent[];
}

export interface PaginatedList<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface DashboardSummary {
  customers_count: number;
  products_count: number;
  orders_count: number;
  tickets_count: number;
  open_tickets_count: number;
  resolved_tickets_count: number;
  recent_tickets: Ticket[];
}

export interface CsvRowError {
  row_number: number;
  error: string;
}

export interface CsvImportSummary {
  entity_type: CsvEntityType;
  dry_run: boolean;
  total_rows: number;
  imported_rows: number;
  failed_rows: number;
  skipped_rows: number;
  preview_rows: Record<string, unknown>[];
  errors: CsvRowError[];
}

export interface AiPrediction {
  id: string;
  organization_id: string;
  ticket_id: string;
  model_name: string;
  model_version: string;
  prediction_type: "CLASSIFICATION" | "SENTIMENT";
  predicted_label: string;
  prediction_metadata: Record<string, unknown> | null;
  manual_reviewed: boolean;
  reviewed_by_user_id: string | null;
  created_at: string;
}

export interface TicketAnalyzeResponse {
  classification: AiPrediction;
  sentiment: AiPrediction;
}

export interface KnowledgeDocument {
  id: string;
  organization_id: string;
  original_filename: string;
  display_name: string;
  file_type: string;
  mime_type: string;
  file_size: number;
  storage_provider: string;
  source_path: string | null;
  checksum: string;
  status: "PENDING" | "PROCESSING" | "INDEXED" | "FAILED" | "DELETED";
  version: number;
  is_active_version: boolean;
  chunk_count: number;
  last_error: string | null;
  created_at: string;
  updated_at: string;
  indexed_at: string | null;
}

export interface KnowledgeDocumentListResponse {
  items: KnowledgeDocument[];
  total: number;
  page: number;
  page_size: number;
}

export interface BackgroundJob {
  id: string;
  organization_id: string;
  job_type: string;
  resource_id: string;
  status: "PENDING" | "RUNNING" | "COMPLETED" | "FAILED";
  retry_count: number;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export type JobStatus = "PENDING" | "RUNNING" | "COMPLETED" | "FAILED";
export type JobType = "KNOWLEDGE_INDEX" | "KNOWLEDGE_REINDEX";
export type JobErrorCode =
  | "SOURCE_MISSING"
  | "SOURCE_CHECKSUM_MISMATCH"
  | "DOCUMENT_VERSION_MISMATCH"
  | "UNSUPPORTED_DOCUMENT"
  | "FILE_INVALID"
  | "FILE_TOO_LARGE"
  | "EXTRACTION_FAILED"
  | "EMBEDDING_PROVIDER_ERROR"
  | "STORAGE_UNAVAILABLE"
  | "DATABASE_ERROR"
  | "ACTIVE_JOB_EXISTS"
  | "RETRY_LIMIT_EXCEEDED"
  | "RETRY_NOT_ALLOWED"
  | "INTERNAL_ERROR";

export interface JobListItem {
  id: string;
  job_type: JobType;
  resource_id: string;
  document_display_name: string | null;
  document_version: number | null;
  status: JobStatus;
  retry_count: number;
  retry_of_job_id: string | null;
  retry_child_count: number;
  created_at: string;
  updated_at: string;
  started_at: string | null;
  completed_at: string | null;
  duration_seconds: number | null;
  last_activity_at: string;
  stale_suspected: boolean;
  stale_reason: string | null;
  error_code: JobErrorCode | null;
  public_error_message: string | null;
}

export interface JobListResponse {
  items: JobListItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface JobDetailResponse extends JobListItem {
  retry_parent_status: JobStatus | null;
}

export interface JobRetryResponse {
  parent_job_id: string;
  child_job_id: string;
  status: "PENDING";
  job_type: JobType;
  resource_id: string;
  document_version: number;
  retry_count: number;
  message: string;
}

export interface JobListParams {
  status?: JobStatus;
  job_type?: JobType;
  resource_id?: string;
  start_date?: string;
  end_date?: string;
  page?: number;
  page_size?: number;
  sort_by?: "created_at" | "updated_at" | "started_at" | "completed_at" | "status";
  sort_order?: "asc" | "desc";
}

export interface KnowledgeUploadResponse {
  document: KnowledgeDocument;
  job: BackgroundJob | null;
  deduplicated: boolean;
}

export interface KnowledgeSearchHit {
  document_id: string;
  chunk_id: string;
  filename: string;
  heading: string | null;
  content: string;
  page_number: number | null;
  document_version: number;
  similarity_score: number;
  source_metadata: Record<string, unknown> | null;
}

export interface KnowledgeSearchResponse {
  status: "OK" | "NO_RELEVANT_CONTEXT";
  query: string;
  embedding_model: string;
  top_k: number;
  similarity_threshold: number;
  hits: KnowledgeSearchHit[];
}

export interface CitationItem {
  document_id: string;
  chunk_id: string;
  filename: string;
  heading: string | null;
  page_number: number | null;
  excerpt: string;
  similarity_score: number;
}

export interface AiSuggestion {
  id: string;
  organization_id: string;
  ticket_id: string;
  status: "GENERATED" | "ACCEPTED" | "EDITED" | "REJECTED" | "NO_RELEVANT_CONTEXT";
  suggestion_content: string;
  final_content: string | null;
  citations: CitationItem[];
  embedding_model: string;
  generation_model: string | null;
  retrieval_metadata: Record<string, unknown> | null;
  requires_human_review: boolean;
  approved_by: string | null;
  approved_at: string | null;
  created_at: string;
  updated_at: string;
}

export type AnalyticsPreset = "7d" | "30d" | "90d" | "custom";

export interface AnalyticsDateRangeMeta {
  preset: string;
  start_date: string;
  end_date: string;
  timezone: string;
}

export interface AnalyticsOverview {
  date_range: AnalyticsDateRangeMeta;
  total_tickets: number;
  open_tickets: number;
  pending_tickets: number;
  in_progress_tickets: number;
  resolved_tickets: number;
  closed_tickets: number;
  reopened_tickets: number;
  unassigned_tickets: number;
  current_backlog_tickets: number;
  first_response_count: number;
  first_response_rate: number;
  avg_first_response_minutes: number | null;
  resolved_with_timestamp_count: number;
  resolution_rate: number;
  avg_resolution_minutes: number | null;
  median_resolution_minutes: number | null;
}

export interface TicketTrendPoint {
  bucket: string;
  created_count: number;
  resolved_count: number;
}

export interface TicketTrendsResponse {
  date_range: AnalyticsDateRangeMeta;
  group_by: "day" | "week";
  series: TicketTrendPoint[];
}

export interface DistributionBucket {
  label: string;
  count: number;
  percentage: number;
}

export interface TicketDistributionResponse {
  date_range: AnalyticsDateRangeMeta;
  total_tickets: number;
  by_status: DistributionBucket[];
  by_priority: DistributionBucket[];
  by_category: DistributionBucket[];
  by_sentiment: DistributionBucket[];
}

export interface AgentPerformanceItem {
  user_id: string;
  full_name: string;
  role: string;
  assigned_tickets: number;
  resolved_assigned_tickets: number;
  avg_resolution_minutes_assigned: number | null;
  first_responded_tickets: number;
  avg_first_response_minutes: number | null;
  active_assigned_tickets: number;
}

export interface AgentPerformanceResponse {
  date_range: AnalyticsDateRangeMeta;
  scope: "ALL" | "OWN";
  unassigned_tickets_in_range: number;
  agents: AgentPerformanceItem[];
}

export interface CustomerVolumeItem {
  customer_id: string;
  full_name: string;
  ticket_count: number;
  open_tickets_count: number;
}

export interface CustomerInsightsResponse {
  date_range: AnalyticsDateRangeMeta;
  total_active_customers: number;
  repeat_customers: number;
  repeat_contact_rate: number;
  top_customers: CustomerVolumeItem[];
}

export type SlaStatus = "ON_TRACK" | "AT_RISK" | "BREACHED" | "COMPLETED" | "NOT_APPLICABLE";

export interface SlaPriorityTarget {
  first_response_minutes: number;
  resolution_minutes: number;
}

export interface SlaTargetsMap {
  URGENT: SlaPriorityTarget;
  HIGH: SlaPriorityTarget;
  MEDIUM: SlaPriorityTarget;
  LOW: SlaPriorityTarget;
}

export interface SlaConfig {
  id: string | null;
  organization_id: string;
  enabled: boolean;
  targets: SlaTargetsMap;
  active_backlog_without_sla: number;
  updated_by_user_id: string | null;
  updated_at: string | null;
}

export interface TicketSlaItem {
  ticket_id: string;
  subject: string;
  status: TicketStatus;
  priority: TicketPriority;
  assigned_user_id: string | null;
  assignee_name: string | null;
  customer_name: string | null;
  created_at: string;
  first_response_target_minutes: number | null;
  resolution_target_minutes: number | null;
  first_response_due_at: string | null;
  resolution_due_at: string | null;
  first_response_at: string | null;
  resolved_at: string | null;
  first_response_status: SlaStatus;
  resolution_status: SlaStatus;
  overall_status: SlaStatus;
  first_response_remaining_seconds: number | null;
  resolution_remaining_seconds: number | null;
}

export interface TicketSlaListResponse {
  items: TicketSlaItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface SlaOverview {
  enabled: boolean;
  total_tracked_tickets: number;
  first_response_completed_count: number;
  first_response_compliance_rate: number | null;
  resolution_completed_count: number;
  resolution_compliance_rate: number | null;
  first_response_at_risk: number;
  first_response_breached: number;
  resolution_at_risk: number;
  resolution_breached: number;
  avg_first_response_minutes: number | null;
  avg_resolution_minutes: number | null;
}

export interface PriorityWeights {
  URGENT: number;
  HIGH: number;
  MEDIUM: number;
  LOW: number;
}

export interface RoutingConfig {
  id: string | null;
  organization_id: string;
  auto_assign_enabled: boolean;
  max_active_workload: number;
  priority_weights: PriorityWeights;
  category_specialist_map: Record<string, string[]>;
  updated_by_user_id: string | null;
  updated_at: string | null;
}

export interface AgentWorkloadItem {
  user_id: string;
  full_name: string;
  role: string;
  assigned_active_tickets: number;
  weighted_workload: number;
  max_workload: number;
  remaining_capacity: number;
  workload_percentage: number;
  eligible: boolean;
}

export interface WorkloadListResponse {
  scope: "ALL" | "OWN";
  max_active_workload: number;
  agents: AgentWorkloadItem[];
}

export interface RoutingCandidateSummary {
  user_id: string;
  full_name: string;
  current_workload: number;
  max_workload: number;
  routing_score: number;
  specialist_match: boolean;
  eligible: boolean;
  excluded_reason: string | null;
}

export interface RoutingSuggestion {
  ticket_id: string;
  recommendation_status: "RECOMMENDED" | "ALREADY_ASSIGNED" | "NO_ELIGIBLE_AGENTS";
  recommended_agent_id: string | null;
  recommended_agent_name: string | null;
  routing_score: number | null;
  workload_score: number | null;
  specialist_bonus: number | null;
  current_workload: number | null;
  max_workload: number;
  ticket_priority_weight: number;
  effective_category: string | null;
  specialist_match: boolean;
  manual_approval_required: boolean;
  reasons: string[];
  candidates: RoutingCandidateSummary[];
}

export interface RoutingAssignResponse {
  ticket_id: string;
  previous_assignee_id: string | null;
  new_assignee_id: string;
  assignment_source: "MANUAL" | "AUTO";
  event_id: string;
  ticket: TicketDetail;
}

export interface AiSuggestionSummary {
  total_suggestions: number;
  actionable_suggestions: number;
  reviewed_suggestions: number;
  pending_suggestions: number;
  accepted_suggestions: number;
  edited_suggestions: number;
  rejected_suggestions: number;
  no_relevant_context_count: number;
  review_rate: number | null;
  acceptance_rate: number | null;
  edit_rate: number | null;
  rejection_rate: number | null;
}

export interface AiBreakdownRow {
  label: string;
  total_suggestions: number;
  actionable_suggestions: number;
  reviewed: number;
  pending: number;
  accepted: number;
  edited: number;
  rejected: number;
  no_relevant_context: number;
  review_rate: number | null;
  acceptance_rate: number | null;
  edit_rate: number | null;
  rejection_rate: number | null;
  sample_size: number;
}

export interface AiPredictionReviewStats {
  total_predictions: number;
  total_classification_predictions: number;
  total_sentiment_predictions: number;
  manually_reviewed_predictions: number;
  pending_review_predictions: number;
  manual_review_coverage: number | null;
  classification_reviewed_count: number;
  classification_review_coverage: number | null;
  sentiment_reviewed_count: number;
  sentiment_review_coverage: number | null;
}

export interface AiReviewTimeStats {
  reviewed_with_valid_timestamp_count: number;
  avg_review_minutes: number | null;
  median_review_minutes: number | null;
  by_outcome: Record<string, number | null>;
}

export interface AiPerformanceResponse {
  date_range: AnalyticsDateRangeMeta;
  scope: "ALL" | "OWN";
  summary: AiSuggestionSummary;
  by_category: AiBreakdownRow[];
  by_sentiment: AiBreakdownRow[];
  prediction_review: AiPredictionReviewStats;
  review_time: AiReviewTimeStats;
  metric_definition: string;
  limitations: string[];
}
