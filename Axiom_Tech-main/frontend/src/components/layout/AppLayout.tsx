import React, { useState } from 'react'
import { NavLink, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import {
  DnaIcon,
  LogoutIcon,
  MenuIcon,
  SparklesIcon,
} from '../Icons'
import { Badge } from '../ui/Badge'

interface NavItem {
  to: string
  label: string
  roles?: Array<'admin' | 'manager' | 'representative'>
}

const NAV_ITEMS: NavItem[] = [
  { to: '/dashboard', label: 'Dashboard', roles: ['admin', 'manager'] },
  { to: '/rep-dashboard', label: 'Workspace' },
  { to: '/leads', label: 'Leads' },
  { to: '/opportunities', label: 'Pipeline' },
  { to: '/representatives', label: 'Reps & Roles', roles: ['admin', 'manager'] },
  { to: '/analytics', label: 'Analytics', roles: ['admin', 'manager'] },
  { to: '/copilot', label: 'AI Copilot' },
]

export function AppLayout({
  title,
  subtitle,
  actions,
  children,
}: {
  title: string
  subtitle?: string
  actions?: React.ReactNode
  children: React.ReactNode
}) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [mobileOpen, setMobileOpen] = useState(false)
  const [quickSearch, setQuickSearch] = useState('')

  const visibleNav = NAV_ITEMS.filter(
    (item) => !item.roles || (user && item.roles.includes(user.role))
  )

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const handleQuickSearch = (e: React.FormEvent) => {
    e.preventDefault()
    if (quickSearch.trim()) {
      navigate('/copilot')
      setQuickSearch('')
    }
  }

  const initials = user?.full_name
    ? user.full_name
        .split(' ')
        .map((n) => n[0])
        .slice(0, 2)
        .join('')
        .toUpperCase()
    : 'PL'

  return (
    <div className="min-h-screen bg-[#F7F7F5] text-[#141413] flex flex-col">
      {/* Top Navigation Bar (MOVEXA-inspired airy header) */}
      <header className="sticky top-0 z-40 bg-white/95 backdrop-blur border-b border-[#E8E8E4]">
        <div className="max-w-[1480px] mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
          {/* Brand + Nav Links */}
          <div className="flex items-center gap-6">
            <button
              type="button"
              onClick={() => setMobileOpen(!mobileOpen)}
              className="lg:hidden p-2 rounded-xl text-[#52524E] hover:bg-[#F4F4F1]"
              aria-label="Toggle menu"
            >
              <MenuIcon className="w-5 h-5" />
            </button>

            <NavLink to="/" className="flex items-center gap-2.5 shrink-0">
              <div className="w-8 h-8 rounded-xl bg-[#F95738] flex items-center justify-center text-white shadow-sm">
                <DnaIcon className="w-4 h-4" />
              </div>
              <span className="font-bold text-sm tracking-tight text-[#141413]">
                PHARMALEAD<span className="text-[#F95738]">.</span>
              </span>
            </NavLink>

            <nav className="hidden lg:flex items-center gap-1">
              {visibleNav.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) =>
                    `px-3 py-1.5 rounded-full text-xs font-medium transition ${
                      isActive
                        ? 'bg-[#141413] text-white'
                        : 'text-[#666661] hover:text-[#141413] hover:bg-[#F4F4F1]'
                    }`
                  }
                >
                  {item.label}
                </NavLink>
              ))}
            </nav>
          </div>

          {/* Center AI Search Pill */}
          <form
            onSubmit={handleQuickSearch}
            className="hidden md:flex items-center flex-1 max-w-md relative"
          >
            <SparklesIcon className="w-3.5 h-3.5 text-[#F95738] absolute left-3.5 pointer-events-none" />
            <input
              type="text"
              value={quickSearch}
              onChange={(e) => setQuickSearch(e.target.value)}
              placeholder="Ask PharmaLead AI or jump to Copilot…"
              className="w-full rounded-full bg-[#F4F4F1] border border-transparent focus:border-[#E8E8E4] focus:bg-white pl-9 pr-14 py-2 text-xs text-[#141413] placeholder:text-[#8C8C86] focus:outline-none transition"
            />
            <span className="absolute right-3 rounded-md bg-white border border-[#E8E8E4] px-1.5 py-0.5 text-[10px] font-medium text-[#73736E]">
              AI
            </span>
          </form>

          {/* Right User Controls */}
          <div className="flex items-center gap-3">
            {user && (
              <div className="hidden sm:flex items-center gap-2.5">
                <Badge
                  variant={
                    user.role === 'admin'
                      ? 'purple'
                      : user.role === 'manager'
                        ? 'blue'
                        : 'emerald'
                  }
                >
                  {user.role.toUpperCase()}
                </Badge>
                <div className="text-right leading-tight">
                  <div className="text-xs font-semibold text-[#141413]">{user.full_name}</div>
                  <div className="text-[10px] text-[#73736E]">{user.email}</div>
                </div>
                <div className="w-8 h-8 rounded-full bg-[#141413] text-white text-xs font-semibold flex items-center justify-center">
                  {initials}
                </div>
              </div>
            )}
            <button
              type="button"
              onClick={handleLogout}
              title="Sign Out"
              className="inline-flex items-center gap-1.5 rounded-full border border-[#E8E8E4] bg-white hover:bg-[#F4F4F1] text-[#52524E] px-3 py-1.5 text-xs font-medium transition"
            >
              <LogoutIcon className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Sign out</span>
            </button>
          </div>
        </div>

        {/* Mobile Nav Drawer */}
        {mobileOpen && (
          <div className="lg:hidden border-t border-[#E8E8E4] bg-white px-4 py-3 flex flex-wrap gap-1.5">
            {visibleNav.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `px-3 py-1.5 rounded-full text-xs font-medium ${
                    isActive
                      ? 'bg-[#141413] text-white'
                      : 'bg-[#F4F4F1] text-[#52524E]'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </div>
        )}
      </header>

      {/* Page Title Bar */}
      <div className="max-w-[1480px] w-full mx-auto px-4 sm:px-6 lg:px-8 pt-6 pb-2">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-xl sm:text-2xl font-semibold text-[#141413] tracking-tight">
              {title}
            </h1>
            {subtitle && <p className="text-xs text-[#73736E] mt-1">{subtitle}</p>}
          </div>
          {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
        </div>
      </div>

      {/* Main Canvas */}
      <main
        key={location.pathname}
        className="animate-page-enter flex-1 max-w-[1480px] w-full mx-auto px-4 sm:px-6 lg:px-8 py-5"
      >
        {children}
      </main>
    </div>
  )
}
