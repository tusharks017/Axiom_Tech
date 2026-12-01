import { apiClient } from './apiClient'
import type { HealthStatus, LoginRequest, RegisterRequest, TokenResponse, UserRead } from '../types/api'

export const authService = {
  async login(payload: LoginRequest): Promise<TokenResponse> {
    const { data } = await apiClient.post<TokenResponse>('/auth/login', payload)
    return data
  },

  async register(payload: RegisterRequest): Promise<TokenResponse> {
    const { data } = await apiClient.post<TokenResponse>('/auth/register', payload)
    return data
  },

  async getMe(): Promise<UserRead> {
    const { data } = await apiClient.get<UserRead>('/auth/me')
    return data
  },

  async getHealth(): Promise<HealthStatus> {
    const { data } = await apiClient.get<HealthStatus>('/health')
    return data
  },
}
