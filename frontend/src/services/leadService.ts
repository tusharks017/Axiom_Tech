import { apiClient } from './apiClient'
import type {
  AssignmentRecommendationResponse,
  AssignmentRequest,
  AssignmentResult,
  BulkAssignmentResult,
  UnassignedAssignmentResult,
  ConversionPredictionResponse,
  DuplicateCheckResult,
  InteractionDirection,
  InteractionType,
  LeadBrief,
  LeadCreate,
  LeadDetail,
  LeadEnrichment,
  LeadInteractionCreate,
  LeadInteractionRead,
  LeadPipelineResponse,
  LeadPriority,
  LeadScoreResponse,
  LeadSource,
  LeadStatus,
  LeadUpdate,
  PaginatedResponse,
  SortOrder,
} from '../types/api'

export interface LeadListParams {
  page?: number
  page_size?: number
  status?: LeadStatus
  priority?: LeadPriority
  source?: LeadSource
  therapeutic_area?: string
  country?: string
  organization_id?: string
  assigned_representative_id?: string
  search?: string
  sort_by?:
    | 'created_at'
    | 'updated_at'
    | 'first_name'
    | 'last_name'
    | 'estimated_value'
    | 'status'
    | 'priority'
    | 'engagement_score'
  sort_order?: SortOrder
}

export const leadService = {
  async listLeads(params: LeadListParams = {}): Promise<PaginatedResponse<LeadBrief>> {
    const { data } = await apiClient.get<PaginatedResponse<LeadBrief>>('/leads', { params })
    return data
  },

  async getLead(leadId: string): Promise<LeadDetail> {
    const { data } = await apiClient.get<LeadDetail>(`/leads/${leadId}`)
    return data
  },

  async createLead(payload: LeadCreate, runPipeline = true): Promise<LeadDetail> {
    const { data } = await apiClient.post<LeadDetail>('/leads', payload, {
      params: { run_pipeline: runPipeline },
    })
    return data
  },

  async runPipeline(leadId: string): Promise<LeadPipelineResponse> {
    const { data } = await apiClient.post<LeadPipelineResponse>(`/leads/${leadId}/pipeline`)
    return data
  },

  async updateLead(leadId: string, payload: LeadUpdate): Promise<LeadDetail> {
    const { data } = await apiClient.put<LeadDetail>(`/leads/${leadId}`, payload)
    return data
  },

  async deleteLead(leadId: string): Promise<{ message: string }> {
    const { data } = await apiClient.delete<{ message: string }>(`/leads/${leadId}`)
    return data
  },

  async enrichLead(leadId: string): Promise<LeadEnrichment> {
    const { data } = await apiClient.post<LeadEnrichment>(`/leads/${leadId}/enrich`)
    return data
  },

  async checkDuplicate(leadId: string): Promise<DuplicateCheckResult> {
    const { data } = await apiClient.post<DuplicateCheckResult>(`/leads/${leadId}/duplicate-check`)
    return data
  },

  async scoreLead(leadId: string): Promise<LeadScoreResponse> {
    const { data } = await apiClient.post<LeadScoreResponse>(`/leads/${leadId}/score`)
    return data
  },

  async predictConversion(leadId: string): Promise<ConversionPredictionResponse> {
    const { data } = await apiClient.post<ConversionPredictionResponse>(
      `/leads/${leadId}/predict-conversion`
    )
    return data
  },

  async recommendRepresentatives(
    leadId: string,
    topN = 5
  ): Promise<AssignmentRecommendationResponse> {
    const { data } = await apiClient.post<AssignmentRecommendationResponse>(
      `/leads/${leadId}/recommend-representative`,
      null,
      { params: { top_n: topN } }
    )
    return data
  },

  async assignRepresentative(
    leadId: string,
    payload: AssignmentRequest = {}
  ): Promise<AssignmentResult | UnassignedAssignmentResult> {
    const { data } = await apiClient.post<AssignmentResult | UnassignedAssignmentResult>(
      `/leads/${leadId}/assign`,
      payload
    )
    return data
  },

  async previewAssignment(leadId: string): Promise<AssignmentRecommendationResponse> {
    const { data } = await apiClient.get<AssignmentRecommendationResponse>(
      `/leads/${leadId}/assignment-recommendation`
    )
    return data
  },

  async autoAssignHighPriority(): Promise<BulkAssignmentResult> {
    const { data } = await apiClient.post<BulkAssignmentResult>('/leads/auto-assign')
    return data
  },

  async listInteractions(
    leadId: string,
    params: {
      page?: number
      page_size?: number
      interaction_type?: InteractionType
      direction?: InteractionDirection
      sort_by?: 'occurred_at' | 'created_at' | 'interaction_type'
      sort_order?: SortOrder
    } = {}
  ): Promise<PaginatedResponse<LeadInteractionRead>> {
    const { data } = await apiClient.get<PaginatedResponse<LeadInteractionRead>>(
      `/leads/${leadId}/interactions`,
      { params }
    )
    return data
  },

  async createInteraction(
    leadId: string,
    payload: LeadInteractionCreate
  ): Promise<LeadInteractionRead> {
    const { data } = await apiClient.post<LeadInteractionRead>(
      `/leads/${leadId}/interactions`,
      payload
    )
    return data
  },
}
