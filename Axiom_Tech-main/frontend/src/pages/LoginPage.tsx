import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { DnaIcon } from '../components/Icons'
import { ErrorBanner } from '../components/ui/StateViews'
import { useAuth } from '../context/AuthContext'
import { extractApiError } from '../services/apiClient'
import { authService } from '../services/authService'
import type { HealthStatus, UserRole } from '../types/api'

const DEMO_ACCOUNTS: Array<{ label: string; email: string; password: string; role: string }> = [
  { label: 'Manager', email: 'manager@pharmalead.ai', password: 'Manager@1234', role: 'MANAGER' },
  { label: 'Admin', email: 'admin@pharmalead.ai', password: 'Admin@1234', role: 'ADMIN' },
  { label: 'Rep (Sarah)', email: 'sarah.chen@pharmalead.ai', password: 'Rep@12345', role: 'REP' },
]

export function LoginPage() {
  const { login, register, isAuthenticated, user } = useAuth()
  const navigate = useNavigate()

  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fullName, setFullName] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [health, setHealth] = useState<HealthStatus | null>(null)
  const [healthError, setHealthError] = useState(false)

  const redirectForRole = (role: UserRole) => {
    navigate(role === 'representative' ? '/rep-dashboard' : '/dashboard', { replace: true })
  }

  useEffect(() => {
    if (isAuthenticated && user) {
      redirectForRole(user.role)
    }
  }, [isAuthenticated, user])

  useEffect(() => {
    authService
      .getHealth()
      .then((res) => {
        setHealth(res)
        setHealthError(false)
      })
      .catch(() => {
        setHealth(null)
        setHealthError(true)
      })
  }, [])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      if (mode === 'login') {
        const loggedUser = await login({ email, password })
        redirectForRole(loggedUser.role)
      } else {
        const regUser = await register({ email, password, full_name: fullName })
        redirectForRole(regUser.role)
      }
    } catch (err) {
      setError(extractApiError(err, 'Authentication failed.').message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-pharma-900 to-slate-900 flex items-center justify-center p-4">
      <div className="max-w-md w-full bg-white rounded-2xl shadow-2xl border border-slate-200 overflow-hidden">
        <div className="px-8 pt-8 pb-6 bg-slate-50 border-b border-slate-100 text-center">
          <div className="mx-auto w-12 h-12 rounded-2xl bg-pharma-600 text-white flex items-center justify-center shadow-md mb-3">
            <DnaIcon className="w-6 h-6" />
          </div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">PharmaLead AI</h1>
          <p className="text-xs text-slate-500 mt-1">
            Life Sciences Lead Intelligence &amp; Sales Automation
          </p>
          <div className="mt-3 inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-medium bg-white border border-slate-200 text-slate-600">
            <span
              className={`h-2 w-2 rounded-full ${
                health ? 'bg-emerald-500' : healthError ? 'bg-rose-500' : 'bg-amber-400'
              }`}
            />
            {health
              ? `API Online (v${health.version})`
              : healthError
                ? 'API Offline — Start FastAPI on :8000'
                : 'Connecting to API…'}
          </div>
        </div>

        <div className="p-8 space-y-5">
          <div className="grid grid-cols-2 rounded-lg bg-slate-100 p-1 text-xs font-semibold">
            <button
              type="button"
              onClick={() => {
                setMode('login')
                setError(null)
              }}
              className={`py-2 rounded-md transition ${
                mode === 'login' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600'
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setMode('register')
                setError(null)
              }}
              className={`py-2 rounded-md transition ${
                mode === 'register' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600'
              }`}
            >
              Register Rep
            </button>
          </div>

          {error && <ErrorBanner message={error} />}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === 'register' && (
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Full Name
                </label>
                <input
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Dr. Alex Rivera"
                  className="w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm focus:border-pharma-500 focus:outline-none focus:ring-1 focus:ring-pharma-500"
                />
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Work Email
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@pharmalead.ai"
                className="w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm focus:border-pharma-500 focus:outline-none focus:ring-1 focus:ring-pharma-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Password
              </label>
              <input
                type="password"
                required
                minLength={mode === 'register' ? 8 : 1}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={mode === 'register' ? 'Minimum 8 characters' : '••••••••'}
                className="w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm focus:border-pharma-500 focus:outline-none focus:ring-1 focus:ring-pharma-500"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-lg bg-pharma-600 hover:bg-pharma-700 text-white font-semibold py-2.5 text-sm shadow-sm transition disabled:opacity-50"
            >
              {submitting
                ? 'Authenticating…'
                : mode === 'login'
                  ? 'Sign In to Workspace'
                  : 'Create Representative Account'}
            </button>
          </form>

          {mode === 'login' && (
            <div className="pt-4 border-t border-slate-100">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-2">
                Seeded Demo Accounts
              </div>
              <div className="grid grid-cols-3 gap-2">
                {DEMO_ACCOUNTS.map((acc) => (
                  <button
                    key={acc.email}
                    type="button"
                    onClick={() => {
                      setEmail(acc.email)
                      setPassword(acc.password)
                    }}
                    className="rounded-lg border border-slate-200 bg-slate-50 hover:bg-pharma-50 hover:border-pharma-200 px-2 py-2 text-center transition"
                  >
                    <div className="text-xs font-semibold text-slate-800">{acc.label}</div>
                    <div className="text-[10px] text-slate-500">{acc.role}</div>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
