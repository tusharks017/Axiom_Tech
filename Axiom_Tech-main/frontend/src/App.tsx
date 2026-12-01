import React from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { LoadingSpinner } from './components/ui/StateViews'
import { AuthProvider, useAuth } from './context/AuthContext'
import { AnalyticsPage } from './pages/AnalyticsPage'
import { CopilotPage } from './pages/CopilotPage'
import { LandingPage } from './pages/LandingPage'
import { LeadDetailsPage } from './pages/LeadDetailsPage'
import { LeadListPage } from './pages/LeadListPage'
import { LoginPage } from './pages/LoginPage'
import { ManagerDashboardPage } from './pages/ManagerDashboardPage'
import { OpportunitiesPage } from './pages/OpportunitiesPage'
import { RepresentativeDashboardPage } from './pages/RepresentativeDashboardPage'
import { RepresentativesPage } from './pages/RepresentativesPage'
import type { UserRole } from './types/api'

function ProtectedRoute({
  children,
  allowedRoles,
}: {
  children: React.ReactNode
  allowedRoles?: UserRole[]
}) {
  const { isAuthenticated, isLoading, user } = useAuth()

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50">
        <LoadingSpinner label="Restoring session…" />
      </div>
    )
  }

  if (!isAuthenticated || !user) {
    return <Navigate to="/login" replace />
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return (
      <Navigate
        to={user.role === 'representative' ? '/rep-dashboard' : '/dashboard'}
        replace
      />
    )
  }

  return <>{children}</>
}

function RoleHomeRedirect() {
  const { isAuthenticated, isLoading, user } = useAuth()
  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#F7F7F5]">
        <LoadingSpinner label="Loading PharmaLead AI…" />
      </div>
    )
  }
  if (!isAuthenticated || !user) {
    return <LandingPage />
  }
  return (
    <Navigate
      to={user.role === 'representative' ? '/rep-dashboard' : '/dashboard'}
      replace
    />
  )
}

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/" element={<RoleHomeRedirect />} />

          <Route
            path="/dashboard"
            element={
              <ProtectedRoute allowedRoles={['admin', 'manager']}>
                <ManagerDashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/rep-dashboard"
            element={
              <ProtectedRoute>
                <RepresentativeDashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/leads"
            element={
              <ProtectedRoute>
                <LeadListPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/leads/:id"
            element={
              <ProtectedRoute>
                <LeadDetailsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/opportunities"
            element={
              <ProtectedRoute>
                <OpportunitiesPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/representatives"
            element={
              <ProtectedRoute allowedRoles={['admin', 'manager']}>
                <RepresentativesPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/analytics"
            element={
              <ProtectedRoute allowedRoles={['admin', 'manager']}>
                <AnalyticsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/copilot"
            element={
              <ProtectedRoute>
                <CopilotPage />
              </ProtectedRoute>
            }
          />

          <Route path="*" element={<RoleHomeRedirect />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}

export default App
