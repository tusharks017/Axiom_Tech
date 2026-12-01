// TypeScript interfaces & enums matching the FastAPI backend schemas 1:1

export type UserRole = 'admin' | 'manager' | 'representative'

export type OrganizationType =
  | 'pharma_manufacturer'
  | 'biotech'
  | 'cro'
  | 'cmo'
  | 'hospital'
  | 'clinic'
  | 'research_institute'
  | 'distributor'
  | 'government'
  | 'academic'
  | 'other'

export type LeadSource =
  | 'website'
  | 'conference'
  | 'referral'
  | 'cold_outreach'
  | 'inbound_call'
  | 'webinar'
  | 'tradeshow'
  | 'partner'
  | 'publication'
  | 'other'

export type LeadStatus =
  | 'new'
  | 'enriched'
  | 'qualified'
  | 'scored'
  | 'assigned'
  | 'contacted'
  | 'engaged'
  | 'negotiation'
  | 'converted'
  | 'disqualified'
  | 'lost'

export type LeadPriority = 'low' | 'medium' | 'high' | 'critical'

export type PurchaseIntent = 'exploring' | 'evaluating' | 'ready_to_buy' | 'renewing'

export type PurchaseTimeline =
  | 'immediate'
  | 'short_term'
  | 'mid_term'
  | 'long_term'
  | 'exploratory'

export type InteractionType =
  | 'email'
  | 'call'
  | 'meeting'
  | 'demo'
  | 'webinar'
  | 'conference'
  | 'note'
  | 'system'

export type InteractionDirection = 'inbound' | 'outbound' | 'system'

export type OpportunityStage =
  | 'qualification'
  | 'needs_analysis'
  | 'proposal'
  | 'negotiation'
  | 'closed_won'
  | 'closed_lost'

export type AssignmentMethod =
  | 'manual'
  | 'ai_recommended'
  | 'round_robin'
  | 'load_balanced'
  | 'territory_match'

export type RepresentativeAvailabilityStatus = 'AVAILABLE' | 'ON_LEAVE' | 'UNAVAILABLE'

export type QualificationTier = 'LOW' | 'MEDIUM' | 'HIGH'
export type RiskLevel = 'LOW' | 'MEDIUM' | 'HIGH'
export type BusinessPotential = 'low' | 'medium' | 'high'
export type SortOrder = 'asc' | 'desc'

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export interface HealthStatus {
  status: string
  service: string
  version: string
}

export interface UserRead {
  id: string
  email: string
  full_name: string
  role: UserRole
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface LoginRequest {
  email: string
  password: string
}

export interface RegisterRequest {
  email: string
  full_name: string
  password: string
  role: UserRole
}

export interface TokenResponse {
  access_token: string
  token_type: string
  expires_in: number
  user: UserRead
}

export interface OrganizationRead {
  id: string
  name: string
  type: OrganizationType
  website: string | null
  industry_segment: string | null
  employee_count_range: string | null
  annual_revenue_range: string | null
  headquarters_country: string | null
  headquarters_state: string | null
  headquarters_city: string | null
  description: string | null
  created_at: string
  updated_at: string
}

export interface ProductRead {
  id: string
  name: string
  category: string | null
  therapeutic_area: string | null
  description: string | null
  sku: string | null
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface TerritoryRead {
  id: string
  name: string
  region: string
  countries: string[]
  description: string | null
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface AssignedRepresentativeSummary {
  id: string
  user_id: string
  full_name: string | null
  email: string | null
  territory_id: string | null
  is_available: boolean
}

export interface LeadBrief {
  id: string
  first_name: string
  last_name: string
  email: string
  job_title: string | null
  organization_id: string | null
  organization_name: string | null
  country: string | null
  source: LeadSource
  status: LeadStatus
  priority: LeadPriority
  therapeutic_area: string | null
  estimated_value: number | null
  ai_qualification_score: number | null
  ai_conversion_probability: number | null
  assigned_representative_id: string | null
  created_at: string
  updated_at: string
}

export interface LeadDetail {
  id: string
  first_name: string
  last_name: string
  email: string
  phone: string | null
  job_title: string | null
  department: string | null
  linkedin_url: string | null
  organization_id: string | null
  country: string | null
  state: string | null
  city: string | null
  source: LeadSource
  therapeutic_area: string | null
  purchase_intent: PurchaseIntent | null
  purchase_timeline: PurchaseTimeline | null
  estimated_value: number | null
  consent_marketing: boolean
  consent_data_processing: boolean
  notes: string | null
  status: LeadStatus
  priority: LeadPriority
  engagement_score: number | null
  last_engagement_at: string | null
  ai_qualification_score: number | null
  ai_conversion_probability: number | null
  ai_score_explanation: Record<string, unknown> | null
  ai_recommended_actions: unknown[] | Record<string, unknown> | null
  consent_date: string | null
  assigned_representative_id: string | null
  duplicate_of_id: string | null
  created_at: string
  updated_at: string
  organization: OrganizationRead | null
  products: ProductRead[]
  assigned_representative_summary: AssignedRepresentativeSummary | null
}

export interface LeadCreate {
  first_name: string
  last_name: string
  email: string
  phone?: string | null
  job_title?: string | null
  department?: string | null
  linkedin_url?: string | null
  organization_id?: string | null
  country?: string | null
  state?: string | null
  city?: string | null
  source?: LeadSource
  priority?: LeadPriority
  therapeutic_area?: string | null
  purchase_intent?: PurchaseIntent | null
  purchase_timeline?: PurchaseTimeline | null
  estimated_value?: number | null
  consent_marketing?: boolean
  consent_data_processing?: boolean
  notes?: string | null
  product_ids?: string[]
}

export interface LeadUpdate extends Partial<LeadCreate> {
  status?: LeadStatus
}

export interface LeadEnrichment {
  organization_name: string | null
  organization_type: OrganizationType | null
  location: string | null
  therapeutic_area: string | null
  product_interest: string[]
  department: string | null
  purchase_intent: PurchaseIntent | null
  engagement_indicators: string[]
  business_potential: BusinessPotential
}

export interface DuplicateCheckResult {
  duplicate_detected: boolean
  confidence: number
  matched_lead_id: string | null
  matching_reasons: string[]
}

export interface ScoreFactor {
  feature: string
  label: string
  value: string | number | boolean | null
  impact: number
}

export interface LeadScoreResponse {
  lead_id: string
  score: number
  qualification: QualificationTier
  model_confidence: number
  class_probabilities: Record<string, number>
  top_positive_factors: ScoreFactor[]
  top_negative_factors: ScoreFactor[]
  summary: string
  model_name: string
}

export interface ConversionFactor {
  feature: string
  label: string
  value: string | number | boolean | null
  impact: number
  direction: string
}

export interface ConversionPredictionResponse {
  lead_id: string
  conversion_probability: number
  conversion_percentage: number
  risk_level: RiskLevel
  top_factors: ConversionFactor[]
  model_name: string
}

export interface AssignmentScoreBreakdown {
  territory: number
  therapeutic_specialization: number
  customer_segment: number
  availability: number
  workload: number
  relationship: number
  historical_performance: number
}

export interface AssignmentCandidate {
  representative_id: string
  representative_name: string
  territory_name: string | null
  match_score: number
  score_breakdown: AssignmentScoreBreakdown
  reasons: string[]
}

export interface AssignmentRecommendationResponse {
  lead_id: string
  recommendations: AssignmentCandidate[]
  excluded_representatives: ExcludedRepresentative[]
}

export interface ExcludedRepresentative {
  representative_id: string
  name: string
  reason: string
}

export interface AssignmentRequest {
  representative_id?: string | null
  override_unavailable?: boolean
}

export interface AssignmentResult {
  status: 'ASSIGNED'
  assignment_id: string
  lead_id: string
  representative_id: string
  representative_name: string
  match_score: number
  score_breakdown: AssignmentScoreBreakdown
  reasons: string[]
  method: AssignmentMethod
  assigned_at: string
  overrode_unavailability: boolean
}

export interface UnassignedAssignmentResult {
  status: 'UNASSIGNED'
  lead_id: string
  reason: string
  recommended_action: string
}

export interface BulkAssignmentResult {
  assigned: number
  unassigned: number
  results: Array<AssignmentResult | UnassignedAssignmentResult>
}

export interface RepresentativeDetail {
  id: string
  user_id: string
  territory_id: string | null
  therapeutic_areas: string[]
  customer_segments: string[]
  specializations: string[]
  max_active_leads: number
  is_available: boolean
  availability_status: RepresentativeAvailabilityStatus
  leave_start_date: string | null
  leave_end_date: string | null
  current_active_leads: number
  avg_conversion_rate: number
  avg_deal_size: number
  avg_response_time_hours: number
  total_deals_closed: number
  ytd_revenue: number
  created_at: string
  updated_at: string
  full_name: string | null
  email: string | null
  user_is_active: boolean | null
  territory: TerritoryRead | null
}

export interface RepresentativeWorkload {
  representative_id: string
  representative_name: string
  active_leads: number
  max_active_leads: number
  remaining_capacity: number
  utilization_percent: number
  is_available: boolean
  availability_status: RepresentativeAvailabilityStatus
  leave_start_date: string | null
  leave_end_date: string | null
  at_capacity: boolean
}

export interface LeadInteractionRead {
  id: string
  lead_id: string
  representative_id: string | null
  interaction_type: InteractionType
  direction: InteractionDirection
  subject: string | null
  content: string | null
  outcome: string | null
  sentiment_score: number | null
  duration_minutes: number | null
  occurred_at: string
  created_at: string
}

export interface LeadInteractionCreate {
  representative_id?: string | null
  interaction_type: InteractionType
  direction?: InteractionDirection
  subject?: string | null
  content?: string | null
  outcome?: string | null
  sentiment_score?: number | null
  duration_minutes?: number | null
  occurred_at?: string | null
}

export interface OpportunityDetail {
  id: string
  lead_id: string
  representative_id: string
  title: string
  stage: OpportunityStage
  value: number | null
  probability: number | null
  expected_close_date: string | null
  actual_close_date: string | null
  closed_at: string | null
  notes: string | null
  created_at: string
  updated_at: string
  lead_name: string | null
  lead_email: string | null
  organization_name: string | null
  representative_name: string | null
}

export interface OpportunityCreate {
  lead_id: string
  representative_id: string
  title: string
  stage?: OpportunityStage
  value?: number | null
  probability?: number | null
  expected_close_date?: string | null
  notes?: string | null
}

export interface OpportunityUpdate {
  title?: string | null
  stage?: OpportunityStage | null
  value?: number | null
  probability?: number | null
  expected_close_date?: string | null
  actual_close_date?: string | null
  notes?: string | null
}

export interface CountByKey {
  key: string
  count: number
}

export interface StageMetrics {
  stage: string
  count: number
  total_value: number
}

export interface TerritoryMetrics {
  territory: string
  rep_count: number
  ytd_revenue: number
  deals_closed: number
}

export interface RepWorkloadSummary {
  representative_id: string
  representative_name: string
  active_leads: number
  max_active_leads: number
  utilization_percent: number
}

export interface AnalyticsOverviewResponse {
  total_leads: number
  total_organizations: number
  total_representatives: number
  available_representatives: number
  total_opportunities: number
  total_interactions: number
  total_estimated_lead_value: number
  total_pipeline_value: number
  won_pipeline_value: number
  lead_conversion_rate: number
  leads_by_status: CountByKey[]
  leads_by_priority: CountByKey[]
  leads_by_source: CountByKey[]
  leads_by_therapeutic_area: CountByKey[]
  opportunities_by_stage: StageMetrics[]
  qualification_distribution?: CountByKey[]
  conversion_probability_buckets?: CountByKey[]
  territory_performance?: TerritoryMetrics[]
  representative_workload?: RepWorkloadSummary[]
  stalled_opportunities_count?: number
  avg_ai_qualification_score: number | null
  avg_ai_conversion_probability: number | null
}

export interface LeadSummaryResponse {
  lead_id: string
  summary: string
  risks: string[]
}

export type NextActionType =
  | 'CALL'
  | 'EMAIL'
  | 'DEMO'
  | 'MEETING'
  | 'FOLLOW_UP'
  | 'ESCALATE'
  | 'WAIT'

export interface NextActionResponse {
  lead_id: string
  action: NextActionType
  channel: string
  timeline: string
  reasoning: string
}

export interface FollowUpEmailResponse {
  lead_id: string
  subject: string
  body: string
}

export interface MeetingBriefResponse {
  lead_id: string
  customer_background: string
  discussion_points: string[]
  product_interest: string[]
  previous_interactions: string[]
  questions_to_ask: string[]
  potential_objections: string[]
}

export interface ChatResponse {
  lead_id: string
  answer: string
}

export interface LeadPipelineResponse {
  lead: LeadDetail
  enrichment: LeadEnrichment
  duplicate_check: DuplicateCheckResult
  score: LeadScoreResponse
  conversion: ConversionPredictionResponse
  recommendations: AssignmentRecommendationResponse
  next_action: NextActionResponse | null
}
