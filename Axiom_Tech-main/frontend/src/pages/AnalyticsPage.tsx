import { useCallback, useEffect, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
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
import { Card } from '../components/ui/Card'
import { ErrorBanner, LoadingSpinner } from '../components/ui/StateViews'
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

export function AnalyticsPage() {
  const [overview, setOverview] = useState<AnalyticsOverviewResponse | null>(null)
  const [leads, setLeads] = useState<LeadBrief[]>([])
  const [reps, setReps] = useState<RepresentativeDetail[]>([])
  const [stalledOpps, setStalledOpps] = useState<OpportunityDetail[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const loadAnalytics = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [ov, leadRes, repRes, oppRes] = await Promise.all([
        analyticsService.getOverview(),
        leadService.listLeads({ page: 1, page_size: 100 }),
        representativeService.listRepresentatives({ page: 1, page_size: 50 }),
        opportunityService.listOpportunities({ page: 1, page_size: 25, stalled_days: 14 }),
      ])
      setOverview(ov)
      setLeads(leadRes.items)
      setReps(repRes.items)
      setStalledOpps(oppRes.items)
    } catch (err) {
      setError(extractApiError(err, 'Failed to load analytics.').message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadAnalytics()
  }, [loadAnalytics])

  return (
    <AppLayout
      title="Commercial & AI Analytics"
      subtitle="Deep-dive funnel, qualification, conversion, territory, and pipeline telemetry"
      actions={
        <button
          type="button"
          onClick={loadAnalytics}
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
        >
          <RefreshIcon className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      }
    >
      <div className="space-y-6">
        {error && <ErrorBanner message={error} onRetry={loadAnalytics} />}

        {loading && !overview ? (
          <LoadingSpinner label="Aggregating PostgreSQL analytics…" />
        ) : overview ? (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <LeadFunnelChart data={overview.leads_by_status} />
            <QualificationDistributionChart leads={leads} />
            <ConversionProbabilityChart leads={leads} />
            <PipelineValueChart stages={overview.opportunities_by_stage} />
            <TerritoryPerformanceChart reps={reps} />
            <RepresentativeWorkloadChart reps={reps} />
            <LeadSourcePerformanceChart data={overview.leads_by_source} />

            <Card
              title="Leads by Therapeutic Area"
              subtitle="Distribution across life-sciences clinical domains"
            >
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={overview.leads_by_therapeutic_area.map((d) => ({
                      area: d.key,
                      count: d.count,
                    }))}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#EAEAE6" />
                    <XAxis dataKey="area" tick={{ fontSize: 10, fill: '#73736E' }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#73736E' }} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#141413',
                        border: 'none',
                        borderRadius: '12px',
                        color: '#FFFFFF',
                        fontSize: '12px',
                      }}
                    />
                    <Bar dataKey="count" name="Leads" fill="#F95738" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <div className="lg:col-span-2">
              <StalledOpportunitiesCard opportunities={stalledOpps} />
            </div>
          </div>
        ) : null}
      </div>
    </AppLayout>
  )
}
