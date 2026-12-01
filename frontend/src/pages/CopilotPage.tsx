import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { SearchIcon } from '../components/Icons'
import { AppLayout } from '../components/layout/AppLayout'
import { LeadCopilotPanel } from '../components/leads/LeadCopilotPanel'
import { PriorityBadge, StatusBadge } from '../components/ui/Badge'
import { Card } from '../components/ui/Card'
import { EmptyState, ErrorBanner, LoadingSpinner } from '../components/ui/StateViews'
import { extractApiError } from '../services/apiClient'
import { leadService } from '../services/leadService'
import type { LeadBrief } from '../types/api'

export function CopilotPage() {
  const [leads, setLeads] = useState<LeadBrief[]>([])
  const [search, setSearch] = useState('')
  const [selectedLead, setSelectedLead] = useState<LeadBrief | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const loadLeads = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await leadService.listLeads({
        page: 1,
        page_size: 50,
        search: search.trim() || undefined,
      })
      setLeads(res.items)
      if (!selectedLead && res.items.length > 0) {
        setSelectedLead(res.items[0])
      }
    } catch (err) {
      setError(extractApiError(err, 'Failed to load leads for Copilot.').message)
    } finally {
      setLoading(false)
    }
  }, [search, selectedLead])

  useEffect(() => {
    loadLeads()
  }, [loadLeads])

  return (
    <AppLayout
      title="AI Sales Copilot"
      subtitle="Lead-scoped executive summaries, next best actions, follow-up emails, and meeting briefs"
    >
      <div className="space-y-5">
        {error && <ErrorBanner message={error} onRetry={loadLeads} />}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Lead Selector */}
          <Card title="Select Lead Context" subtitle="Choose a lead to ground the AI Copilot">
            <div className="space-y-3">
              <div className="relative">
                <SearchIcon className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                <input
                  type="text"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Filter leads…"
                  className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-2 text-xs"
                />
              </div>

              {loading ? (
                <LoadingSpinner label="Loading leads…" />
              ) : leads.length === 0 ? (
                <EmptyState
                  title="No leads available"
                  description="Create or assign a lead to start using the AI Copilot."
                />
              ) : (
                <div className="space-y-2 max-h-[520px] overflow-y-auto pr-1">
                  {leads.map((l) => {
                    const active = selectedLead?.id === l.id
                    return (
                      <button
                        key={l.id}
                        type="button"
                        onClick={() => setSelectedLead(l)}
                        className={`w-full text-left rounded-xl border p-3 transition ${
                          active
                            ? 'border-pharma-500 bg-pharma-50/70 ring-1 ring-pharma-500'
                            : 'border-slate-200 hover:bg-slate-50'
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-bold text-slate-900">
                            {l.first_name} {l.last_name}
                          </span>
                          <PriorityBadge priority={l.priority} />
                        </div>
                        <div className="text-[11px] text-slate-500 mt-0.5 truncate">
                          {l.organization_name ?? l.email}
                        </div>
                        <div className="mt-1.5 flex items-center gap-2">
                          <StatusBadge status={l.status} />
                          {l.therapeutic_area && (
                            <span className="text-[11px] text-slate-500">
                              {l.therapeutic_area}
                            </span>
                          )}
                        </div>
                      </button>
                    )
                  })}
                </div>
              )}
            </div>
          </Card>

          {/* Copilot Workspace */}
          <div className="lg:col-span-2">
            {selectedLead ? (
              <Card
                variant="ai"
                title={`Copilot: ${selectedLead.first_name} ${selectedLead.last_name}`}
                subtitle={`${selectedLead.organization_name ?? selectedLead.email}`}
                action={
                  <Link
                    to={`/leads/${selectedLead.id}`}
                    className="text-xs font-semibold text-[#F95738] hover:underline"
                  >
                    Open Full Lead Details →
                  </Link>
                }
              >
                <LeadCopilotPanel
                  key={selectedLead.id}
                  leadId={selectedLead.id}
                  leadName={`${selectedLead.first_name} ${selectedLead.last_name}`}
                />
              </Card>
            ) : (
              <EmptyState
                title="Select a lead"
                description="Choose a lead from the left panel to start chatting with the AI Sales Copilot."
              />
            )}
          </div>
        </div>
      </div>
    </AppLayout>
  )
}
