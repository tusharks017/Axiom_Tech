import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ConversionProbabilityChart,
  LeadFunnelChart,
  LeadSourcePerformanceChart,
  PipelineValueChart,
  QualificationDistributionChart,
  RepresentativeWorkloadChart,
  StalledOpportunitiesCard,
  TerritoryPerformanceChart,
} from '../components/charts/AnalyticsCharts'
import { RefreshIcon, SparklesIcon } from '../components/Icons'
import { AppLayout } from '../components/layout/AppLayout'
import { PriorityBadge, StatusBadge } from '../components/ui/Badge'
import { Card } from '../components/ui/Card'
import { ErrorBanner, SkeletonGrid } from '../components/ui/StateViews'
import { analyticsService } from '../services/analyticsService'
import { extractApiError } from '../services/apiClient'
import { leadService } from '../services/leadService'
import { opportunityService } from '../services/opportunityService'
import { representativeService } from '../services/representativeService'
import type {
  AnalyticsOverviewResponse,
  LeadBrief,
  OpportunityDetail,
  RepresentativeDetail,
} from '../types/api'
import { formatCurrency, formatPercent } from '../utils/formatters'

export function ManagerDashboardPage() {
  const [overview, setOverview] = useState<AnalyticsOverviewResponse | null>(null)
  const [leads, setLeads] = useState<LeadBrief[]>([])
  const [reps, setReps] = useState<RepresentativeDetail[]>([])
  const [stalledOpps, setStalledOpps] = useState<OpportunityDetail[]>([])
  const [loading, setLoading] = useState(true)
  const [autoAssigning, setAutoAssigning] = useState(false)
  const [assignmentMessage, setAssignmentMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const loadData = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [ov, leadRes, repRes, oppRes] = await Promise.all([
        analyticsService.getOverview(),
        leadService.listLeads({ page: 1, page_size: 100, sort_by: 'created_at', sort_order: 'desc' }),
        representativeService.listRepresentatives({ page: 1, page_size: 50 }),
        opportunityService.listOpportunities({ page: 1, page_size: 25, stalled_days: 14 }),
      ])
      setOverview(ov)
      setLeads(leadRes.items)
      setReps(repRes.items)
      setStalledOpps(oppRes.items)
    } catch (err) {
      setError(extractApiError(err, 'Failed to load dashboard data.').message)
    } finally {
      setLoading(false)
    }
  }, [])

  const autoAssign = async () => {
    setAutoAssigning(true)
    setAssignmentMessage(null)
    try {
      const result = await leadService.autoAssignHighPriority()
      setAssignmentMessage(
        `Auto-assigned ${result.assigned} high-priority leads; ${result.unassigned} require manager review.`
      )
      await loadData()
    } catch (err) {
      setError(extractApiError(err, 'Could not auto-assign high-priority leads.').message)
    } finally {
      setAutoAssigning(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [loadData])

  return (
    <AppLayout
      title="Manager Executive Dashboard"
      subtitle="Real-time commercial pipeline, AI qualification intelligence, and team capacity"
      actions={
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={autoAssign}
            disabled={autoAssigning || loading}
            className="rounded-lg bg-pharma-600 px-3 py-2 text-xs font-semibold text-white hover:bg-pharma-700 disabled:opacity-50"
          >
            {autoAssigning ? 'Assigning…' : 'Auto-assign High Priority'}
          </button>
          <button
            type="button"
            onClick={loadData}
            disabled={loading || autoAssigning}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <RefreshIcon className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>
      }
    >
      <div className="space-y-6">
        {error && <ErrorBanner message={error} onRetry={loadData} />}
        {assignmentMessage && (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-medium text-emerald-800">
            {assignmentMessage}
          </div>
        )}

        {loading && !overview ? (
          <SkeletonGrid count={4} />
        ) : overview ? (
          <>
            {/* KPI Strip (MOVEXA clean metric cards) */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="bg-white rounded-2xl border border-[#E8E8E4] p-5 shadow-[0_1px_2px_rgba(20,20,19,0.03)]">
                <div className="text-xs font-medium text-[#73736E]">Total Leads</div>
                <div className="text-3xl font-semibold text-[#141413] mt-1.5 tabular-nums">
                  {overview.total_leads}
                </div>
                <div className="text-xs text-[#73736E] mt-2">
                  Avg AI Score:{' '}
                  <span className="font-semibold text-[#F95738]">
                    {overview.avg_ai_qualification_score !== null
                      ? `${overview.avg_ai_qualification_score.toFixed(1)} / 100`
                      : 'Pending'}
                  </span>
                </div>
              </div>

              <div className="bg-white rounded-2xl border border-[#E8E8E4] p-5 shadow-[0_1px_2px_rgba(20,20,19,0.03)]">
                <div className="text-xs font-medium text-[#73736E]">Active Pipeline Value</div>
                <div className="text-3xl font-semibold text-[#141413] mt-1.5 tabular-nums">
                  {formatCurrency(overview.total_pipeline_value, true)}
                </div>
                <div className="text-xs text-emerald-600 font-medium mt-2">
                  ↗ Won: {formatCurrency(overview.won_pipeline_value, true)}
                </div>
              </div>

              <div className="bg-white rounded-2xl border border-[#E8E8E4] p-5 shadow-[0_1px_2px_rgba(20,20,19,0.03)]">
                <div className="text-xs font-medium text-[#73736E]">Lead Conversion Rate</div>
                <div className="text-3xl font-semibold text-[#141413] mt-1.5 tabular-nums">
                  {formatPercent(overview.lead_conversion_rate)}
                </div>
                <div className="text-xs text-[#73736E] mt-2">
                  Avg AI Prob:{' '}
                  <span className="font-semibold text-[#141413]">
                    {overview.avg_ai_conversion_probability !== null
                      ? formatPercent(overview.avg_ai_conversion_probability)
                      : 'Pending'}
                  </span>
                </div>
              </div>

              <div className="bg-white rounded-2xl border border-[#E8E8E4] p-5 shadow-[0_1px_2px_rgba(20,20,19,0.03)]">
                <div className="text-xs font-medium text-[#73736E]">Field Team Capacity</div>
                <div className="text-3xl font-semibold text-[#141413] mt-1.5 tabular-nums">
                  {overview.available_representatives} / {overview.total_representatives}
                </div>
                <div className="text-xs text-[#73736E] mt-2">
                  Available Reps • {overview.total_opportunities} Opportunities
                </div>
              </div>
            </div>

            {/* Warm Peach AI Insights Banner (MOVEXA style) */}
            <Card
              variant="ai"
              title={
                <span className="flex items-center gap-2">
                  <SparklesIcon className="w-4 h-4 text-[#F95738]" />
                  AI Commercial Insights
                </span>
              }
              subtitle="Live executive highlights derived from PostgreSQL & ML scoring"
              action={
                <Link
                  to="/copilot"
                  className="rounded-xl bg-[#141413] hover:bg-[#2A2A28] text-white px-3.5 py-2 text-xs font-semibold transition"
                >
                  Ask AI about these numbers
                </Link>
              }
            >
              <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
                <div className="rounded-xl bg-white/80 border border-[#FBD9CD] p-3.5 text-[#141413]">
                  <span className="font-semibold text-[#F95738]">Pipeline Health:</span>{' '}
                  {stalledOpps.length} open opportunities have been idle for &gt;14 days and need
                  manager review.
                </div>
                <div className="rounded-xl bg-white/80 border border-[#FBD9CD] p-3.5 text-[#141413]">
                  <span className="font-semibold text-[#F95738]">AI Qualification:</span>{' '}
                  {leads.filter((l) => (l.ai_qualification_score ?? 0) >= 70).length} high-intent
                  leads scored ≥70/100 across {overview.total_organizations} accounts.
                </div>
                <div className="rounded-xl bg-white/80 border border-[#FBD9CD] p-3.5 text-[#141413]">
                  <span className="font-semibold text-[#F95738]">Team Routing:</span>{' '}
                  {overview.available_representatives} of {overview.total_representatives} field
                  reps are currently available for AI territory assignment.
                </div>
              </div>
            </Card>

            {/* Primary Charts Grid */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <LeadFunnelChart data={overview.leads_by_status} />
              <PipelineValueChart stages={overview.opportunities_by_stage} />
              <QualificationDistributionChart leads={leads} />
              <ConversionProbabilityChart leads={leads} />
              <TerritoryPerformanceChart reps={reps} />
              <RepresentativeWorkloadChart reps={reps} />
              <LeadSourcePerformanceChart data={overview.leads_by_source} />
              <StalledOpportunitiesCard opportunities={stalledOpps} />
            </div>

            {/* Priority Leads Table */}
            <Card
              title="Priority Leads Requiring Review"
              subtitle="Click any lead to open the AI Lead Intelligence & Copilot view"
              action={
                <Link to="/leads" className="text-xs font-semibold text-pharma-600 hover:underline">
                  All Leads →
                </Link>
              }
            >
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-100 text-slate-500">
                      <th className="py-2.5 pr-4 font-medium">Lead</th>
                      <th className="py-2.5 pr-4 font-medium">Organization</th>
                      <th className="py-2.5 pr-4 font-medium">Status</th>
                      <th className="py-2.5 pr-4 font-medium">Priority</th>
                      <th className="py-2.5 pr-4 font-medium">AI Score</th>
                      <th className="py-2.5 pr-4 font-medium">Conv. Prob</th>
                      <th className="py-2.5 font-medium text-right">Est. Value</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {leads.slice(0, 8).map((lead) => (
                      <tr key={lead.id} className="hover:bg-slate-50">
                        <td className="py-3 pr-4">
                          <Link
                            to={`/leads/${lead.id}`}
                            className="font-semibold text-pharma-700 hover:underline"
                          >
                            {lead.first_name} {lead.last_name}
                          </Link>
                          <div className="text-[11px] text-slate-500">{lead.job_title ?? lead.email}</div>
                        </td>
                        <td className="py-3 pr-4 text-slate-700">
                          {lead.organization_name ?? '—'}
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
                        <td className="py-3 pr-4 font-medium text-slate-700">
                          {lead.ai_conversion_probability !== null
                            ? formatPercent(lead.ai_conversion_probability)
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
            </Card>
          </>
        ) : null}
      </div>
    </AppLayout>
  )
}
