import { apiClient } from './apiClient'
import type {
  OpportunityCreate,
  OpportunityDetail,
  OpportunityStage,
  OpportunityUpdate,
  PaginatedResponse,
  SortOrder,
} from '../types/api'

export interface OpportunityListParams {
  page?: number
  page_size?: number
  stage?: OpportunityStage
  representative_id?: string
  lead_id?: string
  min_value?: number
  max_value?: number
  stalled_days?: number
  search?: string
  sort_by?: 'created_at' | 'updated_at' | 'value' | 'probability' | 'expected_close_date' | 'stage'
  sort_order?: SortOrder
}

export const opportunityService = {
  async listOpportunities(
    params: OpportunityListParams = {}
  ): Promise<PaginatedResponse<OpportunityDetail>> {
    const { data } = await apiClient.get<PaginatedResponse<OpportunityDetail>>('/opportunities', {
      params,
    })
    return data
  },

  async getOpportunity(opportunityId: string): Promise<OpportunityDetail> {
    const { data } = await apiClient.get<OpportunityDetail>(`/opportunities/${opportunityId}`)
    return data
  },

  async createOpportunity(payload: OpportunityCreate): Promise<OpportunityDetail> {
    const { data } = await apiClient.post<OpportunityDetail>('/opportunities', payload)
    return data
  },

  async updateOpportunity(
    opportunityId: string,
    payload: OpportunityUpdate
  ): Promise<OpportunityDetail> {
    const { data } = await apiClient.put<OpportunityDetail>(
      `/opportunities/${opportunityId}`,
      payload
    )
    return data
  },

  async deleteOpportunity(opportunityId: string): Promise<{ message: string }> {
    const { data } = await apiClient.delete<{ message: string }>(
      `/opportunities/${opportunityId}`
    )
    return data
  },
}
