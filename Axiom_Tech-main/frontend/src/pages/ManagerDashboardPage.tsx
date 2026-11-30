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
import { RefreshIcon } from '../components/Icons'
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

  useEffect(() => {
    loadData()
  }, [loadData])

  return (
    <AppLayout
      title="Manager Executive Dashboard"
      subtitle="Real-time commercial pipeline, AI qualification intelligence, and team capacity"
      actions={
        <button
          type="button"
          onClick={loadData}
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
        >
          <RefreshIcon className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      }
    >
      <div className="space-y-6">
        {error && <ErrorBanner message={error} onRetry={loadData} />}

        {loading && !overview ? (
          <SkeletonGrid count={4} />
        ) : overview ? (
          <>
            {/* KPI Strip */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
                <div className="text-xs font-medium text-slate-500">Total Leads</div>
                <div className="text-2xl font-bold text-slate-900 mt-1">{overview.total_leads}</div>
                <div className="text-xs text-slate-500 mt-1">
                  Avg AI Score:{' '}
                  <span className="font-semibold text-pharma-700">
                    {overview.avg_ai_qualification_score !== null
                      ? `${overview.avg_ai_qualification_score.toFixed(1)} / 100`
                      : 'Pending'}
                  </span>
                </div>
              </div>

              <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
                <div className="text-xs font-medium text-slate-500">Active Pipeline Value</div>
                <div className="text-2xl font-bold text-slate-900 mt-1">
                  {formatCurrency(overview.total_pipeline_value, true)}
                </div>
                <div className="text-xs text-emerald-600 font-medium mt-1">
                  Won: {formatCurrency(overview.won_pipeline_value, true)}
                </div>
              </div>

              <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
                <div className="text-xs font-medium text-slate-500">Lead Conversion Rate</div>
                <div className="text-2xl font-bold text-slate-900 mt-1">
                  {formatPercent(overview.lead_conversion_rate)}
                </div>
                <div className="text-xs text-slate-500 mt-1">
                  Avg AI Conv Prob:{' '}
                  <span className="font-semibold text-slate-700">
                    {overview.avg_ai_conversion_probability !== null
                      ? formatPercent(overview.avg_ai_conversion_probability)
                      : 'Pending'}
                  </span>
                </div>
              </div>

              <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
                <div className="text-xs font-medium text-slate-500">Field Team Capacity</div>
                <div className="text-2xl font-bold text-slate-900 mt-1">
                  {overview.available_representatives} / {overview.total_representatives}
                </div>
                <div className="text-xs text-slate-500 mt-1">
                  Available Reps • {overview.total_opportunities} Opportunities
                </div>
              </div>
            </div>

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
