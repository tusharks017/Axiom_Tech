import axios, { AxiosError } from 'axios'

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '/api'
export const TOKEN_STORAGE_KEY = 'pharmalead_access_token'
export const USER_STORAGE_KEY = 'pharmalead_user'

export interface ApiError {
  status: number
  message: string
  code?: string
  details?: unknown
}

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_STORAGE_KEY)
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError<{ detail?: string; error?: { code?: string; message?: string; details?: unknown } }>) => {
    const status = error.response?.status ?? 0
    if (status === 401 && !error.config?.url?.includes('/auth/login')) {
      localStorage.removeItem(TOKEN_STORAGE_KEY)
      localStorage.removeItem(USER_STORAGE_KEY)
      window.dispatchEvent(new Event('pharmalead:unauthorized'))
    }
    return Promise.reject(error)
  }
)

export function extractApiError(err: unknown, fallback = 'An unexpected error occurred.'): ApiError {
  if (axios.isAxiosError(err)) {
    const status = err.response?.status ?? 0
    const data = err.response?.data as
      | { detail?: string | Array<{ msg?: string }>; error?: { code?: string; message?: string; details?: unknown } }
      | undefined

    if (data?.error?.message) {
      return {
        status,
        message: data.error.message,
        code: data.error.code,
        details: data.error.details,
      }
    }
    if (typeof data?.detail === 'string') {
      return { status, message: data.detail }
    }
    if (Array.isArray(data?.detail) && data.detail.length > 0) {
      return {
        status,
        message: data.detail.map((d) => d.msg ?? 'Validation error').join('; '),
      }
    }
    if (status === 0) {
      return {
        status: 0,
        message: 'Cannot reach the PharmaLead AI backend server. Ensure FastAPI is running on port 8000.',
      }
    }
    return { status, message: err.message || fallback }
  }
  if (err instanceof Error) {
    return { status: 0, message: err.message }
  }
  return { status: 0, message: fallback }
}
