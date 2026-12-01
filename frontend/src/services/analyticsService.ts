import { apiClient } from './apiClient'
import type { AnalyticsOverviewResponse } from '../types/api'

export const analyticsService = {
  async getOverview(): Promise<AnalyticsOverviewResponse> {
    const { data } = await apiClient.get<AnalyticsOverviewResponse>('/analytics/overview')
    return data
  },
}
