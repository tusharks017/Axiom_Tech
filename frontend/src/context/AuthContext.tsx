import React, { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { authService } from '../services/authService'
import { TOKEN_STORAGE_KEY, USER_STORAGE_KEY } from '../services/apiClient'
import type { LoginRequest, RegisterRequest, UserRead } from '../types/api'

interface AuthContextValue {
  user: UserRead | null
  token: string | null
  isAuthenticated: boolean
  isLoading: boolean
  login: (payload: LoginRequest) => Promise<UserRead>
  register: (payload: RegisterRequest) => Promise<UserRead>
  logout: () => void
  refreshUser: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined)

function readStoredUser(): UserRead | null {
  try {
    const raw = localStorage.getItem(USER_STORAGE_KEY)
    return raw ? (JSON.parse(raw) as UserRead) : null
  } catch {
    return null
  }
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem(TOKEN_STORAGE_KEY))
  const [user, setUser] = useState<UserRead | null>(() => readStoredUser())
  const [isLoading, setIsLoading] = useState<boolean>(() => Boolean(localStorage.getItem(TOKEN_STORAGE_KEY)))

  const persistAuth = useCallback((accessToken: string, userData: UserRead) => {
    localStorage.setItem(TOKEN_STORAGE_KEY, accessToken)
    localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(userData))
    setToken(accessToken)
    setUser(userData)
  }, [])

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE_KEY)
    localStorage.removeItem(USER_STORAGE_KEY)
    setToken(null)
    setUser(null)
  }, [])

  const refreshUser = useCallback(async () => {
    const storedToken = localStorage.getItem(TOKEN_STORAGE_KEY)
    if (!storedToken) {
      setIsLoading(false)
      return
    }
    try {
      const me = await authService.getMe()
      localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(me))
      setUser(me)
    } catch {
      logout()
    } finally {
      setIsLoading(false)
    }
  }, [logout])

  useEffect(() => {
    refreshUser()
  }, [refreshUser])

  useEffect(() => {
    const onUnauthorized = () => logout()
    window.addEventListener('pharmalead:unauthorized', onUnauthorized)
    return () => window.removeEventListener('pharmalead:unauthorized', onUnauthorized)
  }, [logout])

  const login = useCallback(
    async (payload: LoginRequest) => {
      const res = await authService.login(payload)
      persistAuth(res.access_token, res.user)
      return res.user
    },
    [persistAuth]
  )

  const register = useCallback(
    async (payload: RegisterRequest) => {
      const res = await authService.register(payload)
      persistAuth(res.access_token, res.user)
      return res.user
    },
    [persistAuth]
  )

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: Boolean(token && user),
        isLoading,
        login,
        register,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return ctx
}
