import { apiClient } from './apiClient'
import type { OrganizationRead, OrganizationType, PaginatedResponse, SortOrder } from '../types/api'

export const organizationService = {
  async listOrganizations(
    params: {
      page?: number
      page_size?: number
      type?: OrganizationType
      country?: string
      search?: string
      sort_by?: 'created_at' | 'updated_at' | 'name' | 'type' | 'headquarters_country'
      sort_order?: SortOrder
    } = {}
  ): Promise<PaginatedResponse<OrganizationRead>> {
    const { data } = await apiClient.get<PaginatedResponse<OrganizationRead>>('/organizations', {
      params,
    })
    return data
  },
}
