import React, { useState } from 'react'
import { NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import {
  BriefcaseIcon,
  ChartIcon,
  DashboardIcon,
  DnaIcon,
  LeadsIcon,
  LogoutIcon,
  MenuIcon,
  SparklesIcon,
  UserCheckIcon,
} from '../Icons'
import { Badge } from '../ui/Badge'

interface NavItem {
  to: string
  label: string
  icon: React.ReactNode
  roles?: Array<'admin' | 'manager' | 'representative'>
}

const NAV_ITEMS: NavItem[] = [
  {
    to: '/dashboard',
    label: 'Manager Dashboard',
    icon: <DashboardIcon className="w-4 h-4" />,
    roles: ['admin', 'manager'],
  },
  {
    to: '/rep-dashboard',
    label: 'Rep Workspace',
    icon: <UserCheckIcon className="w-4 h-4" />,
  },
  {
    to: '/leads',
    label: 'Leads',
    icon: <LeadsIcon className="w-4 h-4" />,
  },
  {
    to: '/opportunities',
    label: 'Opportunities',
    icon: <BriefcaseIcon className="w-4 h-4" />,
  },
  {
    to: '/representatives',
    label: 'Representatives',
    icon: <UserCheckIcon className="w-4 h-4" />,
    roles: ['admin', 'manager'],
  },
  {
    to: '/analytics',
    label: 'Analytics',
    icon: <ChartIcon className="w-4 h-4" />,
    roles: ['admin', 'manager'],
  },
  {
    to: '/copilot',
    label: 'AI Copilot',
    icon: <SparklesIcon className="w-4 h-4" />,
  },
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
  const [mobileOpen, setMobileOpen] = useState(false)

  const visibleNav = NAV_ITEMS.filter(
    (item) => !item.roles || (user && item.roles.includes(user.role))
  )

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const sidebarContent = (
    <div className="flex flex-col h-full bg-slate-900 text-slate-100">
      {/* Brand */}
      <div className="px-5 py-5 border-b border-slate-800 flex items-center gap-3">
        <div className="w-9 h-9 rounded-xl bg-pharma-600 flex items-center justify-center text-white shadow-sm">
          <DnaIcon className="w-5 h-5" />
        </div>
        <div>
          <div className="font-bold text-sm tracking-tight text-white">PharmaLead AI</div>
          <div className="text-[11px] text-slate-400">Life Sciences CRM</div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {visibleNav.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            onClick={() => setMobileOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition ${
                isActive
                  ? 'bg-pharma-600 text-white shadow-sm'
                  : 'text-slate-300 hover:bg-slate-800 hover:text-white'
              }`
            }
          >
            {item.icon}
            <span>{item.label}</span>
          </NavLink>
        ))}
      </nav>

      {/* User Footer */}
      <div className="p-4 border-t border-slate-800 space-y-3">
        {user && (
          <div className="flex items-center justify-between gap-2">
            <div className="min-w-0">
              <div className="text-xs font-semibold text-white truncate">{user.full_name}</div>
              <div className="text-[11px] text-slate-400 truncate">{user.email}</div>
            </div>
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
          </div>
        )}
        <button
          type="button"
          onClick={handleLogout}
          className="w-full flex items-center justify-center gap-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 px-3 py-2 text-xs font-medium transition"
        >
          <LogoutIcon className="w-3.5 h-3.5" />
          Sign Out
        </button>
      </div>
    </div>
  )

  return (
    <div className="min-h-screen bg-slate-50 flex">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 sticky top-0 h-screen">
        {sidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-slate-900/60"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative w-64 max-w-[80vw] h-full z-10">{sidebarContent}</aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-slate-200 px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setMobileOpen(true)}
                className="lg:hidden p-2 rounded-lg text-slate-600 hover:bg-slate-100"
                aria-label="Open menu"
              >
                <MenuIcon className="w-5 h-5" />
              </button>
              <div>
                <h1 className="text-lg sm:text-xl font-bold text-slate-900 tracking-tight">
                  {title}
                </h1>
                {subtitle && <p className="text-xs text-slate-500 mt-0.5">{subtitle}</p>}
              </div>
            </div>
            {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1600px] w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  )
}
