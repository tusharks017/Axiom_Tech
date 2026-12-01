import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { AppLayout } from '../components/layout/AppLayout'
import { PriorityBadge, StageBadge, StatusBadge } from '../components/ui/Badge'
import { Card } from '../components/ui/Card'
import { EmptyState, ErrorBanner, LoadingSpinner } from '../components/ui/StateViews'
import { useAuth } from '../context/AuthContext'
import { extractApiError } from '../services/apiClient'
import { leadService } from '../services/leadService'
import { opportunityService } from '../services/opportunityService'
import { representativeService } from '../services/representativeService'
import type {
  LeadBrief,
  OpportunityDetail,
  RepresentativeDetail,
  RepresentativeWorkload,
} from '../types/api'
import { formatCurrency, formatDate, formatPercent } from '../utils/formatters'

export function RepresentativeDashboardPage() {
  const { user } = useAuth()
  const [reps, setReps] = useState<RepresentativeDetail[]>([])
  const [selectedRepId, setSelectedRepId] = useState<string>('')
  const [workload, setWorkload] = useState<RepresentativeWorkload | null>(null)
  const [myLeads, setMyLeads] = useState<LeadBrief[]>([])
  const [myOpps, setMyOpps] = useState<OpportunityDetail[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const loadReps = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await representativeService.listRepresentatives({ page: 1, page_size: 50 })
      setReps(res.items)
       const matched =
         res.items.find((r) => r.user_id === user?.id) ??
         (user?.role === 'manager' || user?.role === 'admin' ? res.items[0] : undefined)
      if (matched) {
        setSelectedRepId(matched.id)
      } else {
        setLoading(false)
      }
    } catch (err) {
      setError(extractApiError(err).message)
      setLoading(false)
    }
  }, [user?.id, user?.role])

  useEffect(() => {
    loadReps()
  }, [loadReps])

  useEffect(() => {
    if (!selectedRepId) return
    let active = true
    setLoading(true)
    setError(null)
    Promise.all([
      representativeService.getWorkload(selectedRepId),
      leadService.listLeads({ assigned_representative_id: selectedRepId, page: 1, page_size: 50 }),
      opportunityService.listOpportunities({ representative_id: selectedRepId, page: 1, page_size: 50 }),
    ])
      .then(([wl, leadsRes, oppsRes]) => {
        if (!active) return
        setWorkload(wl)
        setMyLeads(leadsRes.items)
        setMyOpps(oppsRes.items)
      })
      .catch((err) => {
        if (!active) return
        setError(extractApiError(err).message)
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => {
      active = false
    }
  }, [selectedRepId])

  const selectedRep = reps.find((r) => r.id === selectedRepId)

  return (
    <AppLayout
      title="Representative Workspace"
      subtitle="Your assigned life-sciences leads, pipeline opportunities, and capacity"
      actions={
        reps.length > 0 && (user?.role === 'manager' || user?.role === 'admin') ? (
          <select
            value={selectedRepId}
            onChange={(e) => setSelectedRepId(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700"
          >
            {reps.map((r) => (
              <option key={r.id} value={r.id}>
                {r.full_name ?? r.email ?? r.id}
              </option>
            ))}
          </select>
        ) : undefined
      }
    >
      <div className="space-y-6">
        {error && <ErrorBanner message={error} onRetry={loadReps} />}

        {loading ? (
          <LoadingSpinner label="Loading representative workspace…" />
        ) : !selectedRepId ? (
          <EmptyState
            title="No Representative Profile Found"
            description="Your user account does not have an associated representative profile yet."
          />
        ) : (
          <>
            {/* Workload & Performance Strip */}
            {workload && (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                <div className="bg-white rounded-2xl border border-[#E8E8E4] p-5 shadow-[0_1px_2px_rgba(20,20,19,0.03)]">
                  <div className="text-xs font-medium text-[#73736E]">Active Lead Workload</div>
                  <div className="text-3xl font-semibold text-[#141413] mt-1.5 tabular-nums">
                    {workload.active_leads} / {workload.max_active_leads}
                  </div>
                  <div className="mt-2.5 h-2 w-full rounded-full bg-[#F0F0EC] overflow-hidden">
                    <div
                      className={`h-full rounded-full ${
                        workload.utilization_percent >= 85 ? 'bg-rose-500' : 'bg-[#F95738]'
                      }`}
                      style={{ width: `${Math.min(100, workload.utilization_percent)}%` }}
                    />
                  </div>
                  <div className="text-[11px] text-[#73736E] mt-1.5">
                    {workload.utilization_percent.toFixed(0)}% capacity • {workload.remaining_capacity} slots open
                  </div>
                </div>

                <div className="bg-white rounded-2xl border border-[#E8E8E4] p-5 shadow-[0_1px_2px_rgba(20,20,19,0.03)]">
                  <div className="text-xs font-medium text-[#73736E]">YTD Closed Revenue</div>
                  <div className="text-3xl font-semibold text-[#141413] mt-1.5 tabular-nums">
                    {formatCurrency(selectedRep?.ytd_revenue, true)}
                  </div>
                  <div className="text-xs text-[#73736E] mt-2">
                    {selectedRep?.total_deals_closed ?? 0} deals closed
                  </div>
                </div>

                <div className="bg-white rounded-2xl border border-[#E8E8E4] p-5 shadow-[0_1px_2px_rgba(20,20,19,0.03)]">
                  <div className="text-xs font-medium text-[#73736E]">Avg Conversion Rate</div>
                  <div className="text-3xl font-semibold text-[#141413] mt-1.5 tabular-nums">
                    {formatPercent(selectedRep?.avg_conversion_rate)}
                  </div>
                  <div className="text-xs text-[#73736E] mt-2">
                    Avg Deal: {formatCurrency(selectedRep?.avg_deal_size, true)}
                  </div>
                </div>

                <div className="bg-white rounded-2xl border border-[#E8E8E4] p-5 shadow-[0_1px_2px_rgba(20,20,19,0.03)]">
                  <div className="text-xs font-medium text-[#73736E]">Territory &amp; Status</div>
                  <div className="text-xl font-semibold text-[#141413] mt-1.5 truncate">
                    {selectedRep?.territory?.name ?? 'Global'}
                  </div>
                  <div className="text-xs mt-2">
                    <span
                      className={`inline-flex items-center gap-1.5 font-semibold ${
                        workload.is_available ? 'text-emerald-600' : 'text-amber-600'
                      }`}
                    >
                      <span
                        className={`w-2 h-2 rounded-full ${
                          workload.is_available ? 'bg-emerald-500' : 'bg-amber-500'
                        }`}
                      />
                      {workload.is_available ? 'Available for Routing' : 'Unavailable'}
                    </span>
                  </div>
                </div>
              </div>
            )}

            {/* Assigned Leads */}
            <Card
              title={`Assigned Leads (${myLeads.length})`}
              subtitle="Click a lead to inspect AI scores, SHAP drivers, and use the Sales Copilot"
            >
              {myLeads.length === 0 ? (
                <EmptyState
                  title="No assigned leads"
                  description="You currently have no leads assigned to your queue."
                />
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-100 text-slate-500">
                        <th className="py-2.5 pr-4 font-medium">Lead</th>
                        <th className="py-2.5 pr-4 font-medium">Organization</th>
                        <th className="py-2.5 pr-4 font-medium">Therapeutic Area</th>
                        <th className="py-2.5 pr-4 font-medium">Status</th>
                        <th className="py-2.5 pr-4 font-medium">Priority</th>
                        <th className="py-2.5 pr-4 font-medium">AI Score</th>
                        <th className="py-2.5 font-medium text-right">Est. Value</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {myLeads.map((lead) => (
                        <tr key={lead.id} className="hover:bg-slate-50">
                          <td className="py-3 pr-4">
                            <Link
                              to={`/leads/${lead.id}`}
                              className="font-semibold text-pharma-700 hover:underline"
                            >
                              {lead.first_name} {lead.last_name}
                            </Link>
                            <div className="text-[11px] text-slate-500">{lead.email}</div>
                          </td>
                          <td className="py-3 pr-4 text-slate-700">
                            {lead.organization_name ?? '—'}
                          </td>
                          <td className="py-3 pr-4 text-slate-600">
                            {lead.therapeutic_area ?? '—'}
                          </td>
                          <td className="py-3 pr-4">
                            <StatusBadge status={lead.status} />
                          </td>
                          <td className="py-3 pr-4">
                            <PriorityBadge priority={lead.priority} />
                          </td>
                          <td className="py-3 pr-4 font-semibold text-slate-900">
                            {lead.ai_qualification_score !== null
                              ? `${Math.round(lead.ai_qualification_score)}/100`
                              : '—'}
                          </td>
                          <td className="py-3 text-right font-semibold text-slate-900">
                            {formatCurrency(lead.estimated_value)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </Card>

            {/* Assigned Opportunities */}
            <Card
              title={`My Opportunities (${myOpps.length})`}
              subtitle="Active deals in your commercial pipeline"
            >
              {myOpps.length === 0 ? (
                <EmptyState
                  title="No opportunities yet"
                  description="Convert a qualified lead into an opportunity from the Lead Details screen."
                />
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-100 text-slate-500">
                        <th className="py-2.5 pr-4 font-medium">Title</th>
                        <th className="py-2.5 pr-4 font-medium">Account</th>
                        <th className="py-2.5 pr-4 font-medium">Stage</th>
                        <th className="py-2.5 pr-4 font-medium">Probability</th>
                        <th className="py-2.5 pr-4 font-medium">Close Date</th>
                        <th className="py-2.5 font-medium text-right">Value</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {myOpps.map((opp) => (
                        <tr key={opp.id} className="hover:bg-slate-50">
                          <td className="py-3 pr-4 font-semibold text-slate-900">{opp.title}</td>
                          <td className="py-3 pr-4 text-slate-600">
                            {opp.organization_name ?? opp.lead_name ?? '—'}
                          </td>
                          <td className="py-3 pr-4">
                            <StageBadge stage={opp.stage} />
                          </td>
                          <td className="py-3 pr-4 text-slate-700">
                            {formatPercent(opp.probability)}
                          </td>
                          <td className="py-3 pr-4 text-slate-600">
                            {formatDate(opp.expected_close_date)}
                          </td>
                          <td className="py-3 text-right font-semibold text-slate-900">
                            {formatCurrency(opp.value)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </Card>
          </>
        )}
      </div>
    </AppLayout>
  )
}
