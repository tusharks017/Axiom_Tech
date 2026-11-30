import { apiClient } from './apiClient'
import type {
  ChatResponse,
  FollowUpEmailResponse,
  LeadSummaryResponse,
  MeetingBriefResponse,
  NextActionResponse,
} from '../types/api'

export const aiService = {
  async getLeadSummary(leadId: string): Promise<LeadSummaryResponse> {
    const { data } = await apiClient.post<LeadSummaryResponse>(`/ai/leads/${leadId}/summary`)
    return data
  },

  async getNextAction(leadId: string): Promise<NextActionResponse> {
    const { data } = await apiClient.post<NextActionResponse>(`/ai/leads/${leadId}/next-action`)
    return data
  },

  async draftFollowUp(leadId: string, context?: string): Promise<FollowUpEmailResponse> {
    const { data } = await apiClient.post<FollowUpEmailResponse>(
      `/ai/leads/${leadId}/follow-up`,
      context ? { context } : {}
    )
    return data
  },

  async getMeetingBrief(leadId: string): Promise<MeetingBriefResponse> {
    const { data } = await apiClient.post<MeetingBriefResponse>(
      `/ai/leads/${leadId}/meeting-brief`
    )
    return data
  },

  async chat(leadId: string, question: string): Promise<ChatResponse> {
    const { data } = await apiClient.post<ChatResponse>('/ai/chat', {
      lead_id: leadId,
      question,
    })
    return data
  },
}
