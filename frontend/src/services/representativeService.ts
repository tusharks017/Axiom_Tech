import { apiClient } from './apiClient'
import type {
  PaginatedResponse,
  RepresentativeDetail,
  RepresentativeWorkload,
  SortOrder,
} from '../types/api'

export interface RepresentativeListParams {
  page?: number
  page_size?: number
  territory_id?: string
  is_available?: boolean
  therapeutic_area?: string
  customer_segment?: string
  search?: string
  sort_by?:
    | 'created_at'
    | 'current_active_leads'
    | 'avg_conversion_rate'
    | 'avg_deal_size'
    | 'total_deals_closed'
    | 'ytd_revenue'
  sort_order?: SortOrder
}

export const representativeService = {
  async listAvailableRepresentatives(): Promise<RepresentativeDetail[]> {
    const { data } = await apiClient.get<RepresentativeDetail[]>('/representatives/available')
    return data
  },
  async listRepresentatives(
    params: RepresentativeListParams = {}
  ): Promise<PaginatedResponse<RepresentativeDetail>> {
    const { data } = await apiClient.get<PaginatedResponse<RepresentativeDetail>>(
      '/representatives',
      { params }
    )
    return data
  },

  async getRepresentative(representativeId: string): Promise<RepresentativeDetail> {
    const { data } = await apiClient.get<RepresentativeDetail>(
      `/representatives/${representativeId}`
    )
    return data
  },

  async getWorkload(representativeId: string): Promise<RepresentativeWorkload> {
    const { data } = await apiClient.get<RepresentativeWorkload>(
      `/representatives/${representativeId}/workload`
    )
    return data
  },

  async updateRepresentative(
    representativeId: string,
    payload: {
      territory_id?: string | null
      max_active_leads?: number
      is_available?: boolean
    }
  ): Promise<RepresentativeDetail> {
    const { data } = await apiClient.patch<RepresentativeDetail>(
      `/representatives/${representativeId}`,
      payload
    )
    return data
  },
}
