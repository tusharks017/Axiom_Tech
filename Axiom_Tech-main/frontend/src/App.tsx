import { useEffect, useState } from 'react'
import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? '/api'

interface HealthStatus {
  status: string
  service: string
  version: string
}

function App() {
  const [health, setHealth] = useState<HealthStatus | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    axios
      .get<HealthStatus>(`${API_BASE}/health`)
      .then((res) => setHealth(res.data))
      .catch(() => setError('Could not reach the backend API.'))
  }, [])

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-pharma-50 to-pharma-100">
      <div className="max-w-lg w-full mx-4">
        <div className="bg-white rounded-2xl shadow-xl p-8 text-center space-y-6">
          {/* Logo / Title */}
          <div>
            <h1 className="text-4xl font-bold text-pharma-700">
              🧬 PharmaLead AI
            </h1>
            <p className="mt-2 text-gray-500">
              AI-powered lead management for Life Sciences &amp; Pharma
            </p>
          </div>

          {/* Health status card */}
          <div className="rounded-xl border p-5">
            {health ? (
              <div className="space-y-2">
                <span className="inline-flex items-center gap-2 text-green-600 font-semibold text-lg">
                  <span className="relative flex h-3 w-3">
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75" />
                    <span className="relative inline-flex rounded-full h-3 w-3 bg-green-500" />
                  </span>
                  System Online
                </span>
                <dl className="grid grid-cols-2 gap-x-4 gap-y-1 text-sm text-gray-600 mt-3">
                  <dt className="text-right font-medium">Service</dt>
                  <dd className="text-left">{health.service}</dd>
                  <dt className="text-right font-medium">Status</dt>
                  <dd className="text-left capitalize">{health.status}</dd>
                  <dt className="text-right font-medium">Version</dt>
                  <dd className="text-left">{health.version}</dd>
                </dl>
              </div>
            ) : error ? (
              <div className="text-red-500 font-medium">{error}</div>
            ) : (
              <div className="text-gray-400">Connecting to backend…</div>
            )}
          </div>

          {/* Footer */}
          <p className="text-xs text-gray-400">
            Phase 1 — Project Foundation
          </p>
        </div>
      </div>
    </div>
  )
}

export default App
