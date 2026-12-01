import React, { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { DnaIcon, SparklesIcon } from '../components/Icons'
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

export function LandingPage() {
  const { login, register } = useAuth()
  const navigate = useNavigate()
  const loginFrameRef = useRef<HTMLDivElement>(null)

  // Brief intro splash matching the reference video's coral wipe reveal
  const [showSplash, setShowSplash] = useState(true)

  // Embedded Login State
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fullName, setFullName] = useState('')
  const [registrationRole, setRegistrationRole] = useState<UserRole>('representative')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [health, setHealth] = useState<HealthStatus | null>(null)
  const [healthError, setHealthError] = useState(false)

  useEffect(() => {
    const timer = setTimeout(() => setShowSplash(false), 1650)
    return () => clearTimeout(timer)
  }, [])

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

  const redirectForRole = (role: UserRole) => {
    navigate(role === 'representative' ? '/rep-dashboard' : '/dashboard', { replace: true })
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      if (mode === 'login') {
        const loggedUser = await login({ email, password })
        redirectForRole(loggedUser.role)
      } else {
        const regUser = await register({ email, password, full_name: fullName, role: registrationRole })
        redirectForRole(regUser.role)
      }
    } catch (err) {
      setError(extractApiError(err, 'Authentication failed.').message)
    } finally {
      setSubmitting(false)
    }
  }

  const scrollToLogin = () => {
    loginFrameRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' })
  }

  return (
    <div className="min-h-screen bg-[#F7F7F5] text-[#141413] relative overflow-x-hidden">
      {/* Intro Splash & Coral Circular Wipe (from reference video) */}
      {showSplash && (
        <div className="fixed inset-0 z-50 bg-[#F7F7F5] flex items-center justify-center pointer-events-none">
          <div className="flex items-center gap-2 text-3xl sm:text-4xl font-bold tracking-tight text-[#141413]">
            <span>PHARMALEAD</span>
            <span className="w-3 h-3 rounded-full bg-[#F95738] inline-block" />
          </div>
          <div className="animate-coral-wipe absolute w-[60vw] h-[60vw] rounded-full bg-[#F95738]" />
        </div>
      )}

      {/* Soft Peach Radial Ambient Glow */}
      <div
        className="pointer-events-none absolute -top-40 left-1/2 -translate-x-1/2 w-[900px] h-[520px] rounded-full opacity-55 blur-3xl"
        style={{
          background:
            'radial-gradient(circle, rgba(249,87,56,0.22) 0%, rgba(255,244,240,0.45) 55%, rgba(247,247,245,0) 75%)',
        }}
      />

      {/* Top Floating Navigation */}
      <header className="relative z-20 max-w-[1280px] mx-auto px-4 sm:px-6 lg:px-8 pt-5 pb-3 flex items-center justify-between gap-4">
        <Link to="/" className="flex items-center gap-2 shrink-0">
          <div className="w-8 h-8 rounded-xl bg-[#F95738] flex items-center justify-center text-white shadow-sm">
            <DnaIcon className="w-4 h-4" />
          </div>
          <span className="font-bold text-base tracking-tight text-[#141413]">
            PHARMALEAD<span className="text-[#F95738]">.</span>
          </span>
        </Link>

        <div className="flex items-center gap-2.5">
          <Link
            to="/login"
            className="text-xs font-semibold text-[#52524E] hover:text-[#141413] px-3 py-2"
          >
            Sign in
          </Link>
          <button
            type="button"
            onClick={scrollToLogin}
            className="rounded-full bg-[#141413] hover:bg-[#2A2A28] text-white text-xs font-semibold px-4 py-2.5 shadow-sm"
          >
            Open workspace
          </button>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative z-10 max-w-4xl mx-auto px-4 sm:px-6 pt-12 sm:pt-16 pb-12 text-center">
        <h1
          className="animate-hero-rise text-4xl sm:text-6xl font-semibold tracking-tight text-[#141413] leading-[1.08]"
          style={{ animationDelay: '0.25s' }}
        >
          The calm, AI-powered home
          <br />
          for pharma lead intelligence
        </h1>

        <p
          className="animate-hero-rise mt-5 text-sm sm:text-base text-[#666661] max-w-2xl mx-auto leading-relaxed"
          style={{ animationDelay: '0.38s' }}
        >
          Capture life-sciences leads, score them with XGBoost &amp; SHAP explainability,
          predict conversion, route to the best-matched representative, and draft compliant
          outreach — all in one unified workspace.
        </p>

        {/* Dual CTAs */}
        <div
          className="animate-hero-rise mt-7 flex flex-wrap items-center justify-center gap-3"
          style={{ animationDelay: '0.5s' }}
        >
          <button
            type="button"
            onClick={scrollToLogin}
            className="inline-flex items-center gap-2.5 rounded-full bg-[#141413] hover:bg-[#2A2A28] text-white text-xs sm:text-sm font-semibold pl-5 pr-2 py-2 shadow-md"
          >
            <span>Sign in to workspace</span>
            <span className="w-7 h-7 rounded-full bg-white/15 flex items-center justify-center text-xs">
              →
            </span>
          </button>
          <button
            type="button"
            onClick={scrollToLogin}
            className="inline-flex items-center gap-2 rounded-full bg-white border border-[#E8E8E4] hover:bg-[#F4F4F1] text-[#141413] text-xs sm:text-sm font-semibold px-5 py-2.5 shadow-sm"
          >
            <SparklesIcon className="w-4 h-4 text-[#F95738]" />
            <span>Explore AI Pipeline</span>
          </button>
        </div>
      </section>

      {/* Elevated Showcase Frame — Project Login Page embedded in place of dashboard */}
      <section
        ref={loginFrameRef}
        className="relative z-10 max-w-5xl mx-auto px-4 sm:px-6 pb-16"
      >
        <div className="animate-showcase-float rounded-3xl bg-white border border-[#E8E8E4] shadow-[0_24px_60px_rgba(20,20,19,0.09)] overflow-hidden">
          {/* Mock Browser / App Chrome Bar */}
          <div className="px-5 py-3 bg-[#FAF9F7] border-b border-[#F0F0EC] flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full bg-[#F95738]" />
              <span className="w-2.5 h-2.5 rounded-full bg-amber-400" />
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-500" />
              <span className="ml-2 text-[11px] font-medium text-[#73736E]">
                app.pharmalead.ai / login
              </span>
            </div>
            <div className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-medium bg-white border border-[#E8E8E4] text-[#52524E]">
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

          {/* Embedded Login Workspace */}
          <div className="grid grid-cols-1 lg:grid-cols-12">
            {/* Left Context Panel */}
            <div className="lg:col-span-5 bg-gradient-to-br from-[#FFF4F0] via-[#FFF9F6] to-white p-7 sm:p-8 border-b lg:border-b-0 lg:border-r border-[#F0F0EC] flex flex-col justify-between gap-6">
              <div className="space-y-4">
                <div className="inline-flex items-center gap-2 text-xs font-semibold text-[#F95738]">
                  <SparklesIcon className="w-4 h-4" />
                  LIVE WORKSPACE ACCESS
                </div>
                <h2 className="text-xl font-bold text-[#141413] tracking-tight">
                  Sign in to PharmaLead AI
                </h2>
                <p className="text-xs text-[#666661] leading-relaxed">
                  Authenticate with your role credentials to access the Manager Dashboard,
                  Lead Intelligence &amp; SHAP Explainability, Representative Workspace,
                  Pipeline Kanban, and AI Sales Copilot.
                </p>
              </div>

              <div className="space-y-2.5 text-xs">
                <div className="rounded-xl bg-white/90 border border-[#FBD9CD] p-3">
                  <div className="font-semibold text-[#141413]">Manager &amp; Admin</div>
                  <div className="text-[11px] text-[#73736E]">
                    Full analytics, team routing, audit logs &amp; pipeline oversight
                  </div>
                </div>
                <div className="rounded-xl bg-white/90 border border-[#FBD9CD] p-3">
                  <div className="font-semibold text-[#141413]">Sales Representative</div>
                  <div className="text-[11px] text-[#73736E]">
                    Assigned leads, AI Next Best Action &amp; consent-safe Copilot
                  </div>
                </div>
              </div>
            </div>

            {/* Right Interactive Login Form (identical functionality to LoginPage) */}
            <div className="lg:col-span-7 p-7 sm:p-8 space-y-5">
              <div className="grid grid-cols-2 rounded-xl bg-[#F4F4F1] p-1 text-xs font-semibold">
                <button
                  type="button"
                  onClick={() => {
                    setMode('login')
                    setError(null)
                  }}
                  className={`py-2 rounded-lg transition ${
                    mode === 'login' ? 'bg-white text-[#141413] shadow-sm' : 'text-[#666661]'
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
                  className={`py-2 rounded-lg transition ${
                    mode === 'register' ? 'bg-white text-[#141413] shadow-sm' : 'text-[#666661]'
                  }`}
                >
                  Register
                </button>
              </div>

              {error && <ErrorBanner message={error} />}

              <form onSubmit={handleSubmit} className="space-y-4">
                {mode === 'register' && (
                  <div className="space-y-4">
                    <div>
                      <label className="block text-xs font-semibold text-[#141413] mb-1">
                        Account Type
                      </label>
                      <select
                        value={registrationRole}
                        onChange={(e) => setRegistrationRole(e.target.value as UserRole)}
                        className="w-full rounded-xl border border-[#E8E8E4] px-3.5 py-2.5 text-sm focus:border-[#F95738] focus:outline-none"
                      >
                        <option value="representative">User / Representative</option>
                        <option value="manager" disabled>Manager (admin approval required)</option>
                        <option value="admin" disabled>Admin (admin approval required)</option>
                      </select>
                      <p className="mt-1 text-[11px] text-[#73736E]">
                        Manager and admin access is granted by an existing administrator.
                      </p>
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-[#141413] mb-1">
                        Full Name
                      </label>
                      <input
                        type="text"
                        required
                        value={fullName}
                        onChange={(e) => setFullName(e.target.value)}
                        placeholder="Dr. Alex Rivera"
                        className="w-full rounded-xl border border-[#E8E8E4] px-3.5 py-2.5 text-sm focus:border-[#F95738] focus:outline-none"
                      />
                    </div>
                  </div>
                )}

                <div>
                  <label className="block text-xs font-semibold text-[#141413] mb-1">
                    Work Email
                  </label>
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="name@pharmalead.ai"
                    className="w-full rounded-xl border border-[#E8E8E4] px-3.5 py-2.5 text-sm focus:border-[#F95738] focus:outline-none"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-[#141413] mb-1">
                    Password
                  </label>
                  <input
                    type="password"
                    required
                    minLength={mode === 'register' ? 8 : 1}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder={mode === 'register' ? 'Minimum 8 characters' : '••••••••'}
                    className="w-full rounded-xl border border-[#E8E8E4] px-3.5 py-2.5 text-sm focus:border-[#F95738] focus:outline-none"
                  />
                </div>

                <button
                  type="submit"
                  disabled={submitting}
                  className="w-full rounded-xl bg-[#141413] hover:bg-[#2A2A28] text-white font-semibold py-2.5 text-sm shadow-sm transition disabled:opacity-50"
                >
                  {submitting
                    ? 'Authenticating…'
                    : mode === 'login'
                      ? 'Sign In to Workspace'
                      : 'Create Representative Account'}
                </button>
              </form>

              {mode === 'login' && (
                <div className="pt-4 border-t border-[#F0F0EC]">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-[#8C8C86] mb-2">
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
                        className="rounded-xl border border-[#E8E8E4] bg-[#FAF9F7] hover:bg-[#FFF4F0] hover:border-[#FBD9CD] px-2 py-2 text-center transition"
                      >
                        <div className="text-xs font-semibold text-[#141413]">{acc.label}</div>
                        <div className="text-[10px] text-[#73736E]">{acc.role}</div>
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}
