import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Link } from 'react-router-dom'
import type {
  CountByKey,
  LeadBrief,
  OpportunityDetail,
  RepresentativeDetail,
  StageMetrics,
} from '../../types/api'
import { daysSince, formatCurrency, formatLabel } from '../../utils/formatters'
import { StageBadge } from '../ui/Badge'
import { Card } from '../ui/Card'
import { EmptyState } from '../ui/StateViews'

const COLORS = ['#2563eb', '#0ea5e9', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899', '#64748b']

// 1. Lead Funnel (by status)
export function LeadFunnelChart({ data }: { data: CountByKey[] }) {
  const orderedStages = [
    'new',
    'enriched',
    'qualified',
    'scored',
    'assigned',
    'contacted',
    'engaged',
    'negotiation',
    'converted',
  ]
  const map = new Map(data.map((d) => [d.key, d.count]))
  const chartData = orderedStages
    .map((stage) => ({
      name: formatLabel(stage),
      count: map.get(stage) ?? 0,
    }))
    .filter((d) => d.count > 0 || ['new', 'qualified', 'assigned', 'converted'].includes(d.name.toLowerCase()))

  return (
    <Card title="Lead Funnel" subtitle="Progression of leads across lifecycle statuses">
      {chartData.length === 0 ? (
        <EmptyState title="No funnel data" description="Leads will appear here once created." />
      ) : (
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} layout="vertical" margin={{ left: 20, right: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} />
              <YAxis type="category" dataKey="name" width={90} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="count" name="Leads" fill="#2563eb" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  )
}

// 2. Qualification Distribution
export function QualificationDistributionChart({ leads }: { leads: LeadBrief[] }) {
  const buckets = {
    'High (70-100)': 0,
    'Medium (40-69)': 0,
    'Low (0-39)': 0,
    Unscored: 0,
  }
  leads.forEach((l) => {
    const s = l.ai_qualification_score
    if (s === null || s === undefined) buckets.Unscored += 1
    else if (s >= 70) buckets['High (70-100)'] += 1
    else if (s >= 40) buckets['Medium (40-69)'] += 1
    else buckets['Low (0-39)'] += 1
  })
  const chartData = Object.entries(buckets)
    .map(([name, value]) => ({ name, value }))
    .filter((d) => d.value > 0)

  const bucketColors: Record<string, string> = {
    'High (70-100)': '#10b981',
    'Medium (40-69)': '#f59e0b',
    'Low (0-39)': '#ef4444',
    Unscored: '#94a3b8',
  }

  return (
    <Card title="Qualification Distribution" subtitle="AI lead score tiers across active leads">
      {chartData.length === 0 ? (
        <EmptyState title="No leads" description="Score leads to view qualification tiers." />
      ) : (
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={chartData}
                dataKey="value"
                nameKey="name"
                cx="50%"
                cy="50%"
                innerRadius={50}
                outerRadius={80}
                paddingAngle={3}
              >
                {chartData.map((entry) => (
                  <Cell key={entry.name} fill={bucketColors[entry.name] ?? '#64748b'} />
                ))}
              </Pie>
              <Tooltip />
              <Legend wrapperStyle={{ fontSize: '12px' }} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  )
}

// 3. Conversion Probability Distribution
export function ConversionProbabilityChart({ leads }: { leads: LeadBrief[] }) {
  const buckets = [
    { name: '0-25%', count: 0 },
    { name: '25-50%', count: 0 },
    { name: '50-75%', count: 0 },
    { name: '75-100%', count: 0 },
    { name: 'Pending', count: 0 },
  ]
  leads.forEach((l) => {
    const p = l.ai_conversion_probability
    if (p === null || p === undefined) buckets[4].count += 1
    else if (p < 0.25) buckets[0].count += 1
    else if (p < 0.5) buckets[1].count += 1
    else if (p < 0.75) buckets[2].count += 1
    else buckets[3].count += 1
  })

  return (
    <Card title="Conversion Probability" subtitle="Distribution of predicted conversion likelihood">
      <div className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={buckets}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="name" tick={{ fontSize: 11 }} />
            <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
            <Tooltip />
            <Bar dataKey="count" name="Leads" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  )
}

// 4. Territory Performance
export function TerritoryPerformanceChart({ reps }: { reps: RepresentativeDetail[] }) {
  const byTerritory = new Map<string, { territory: string; ytdRevenue: number; dealsClosed: number }>()
  reps.forEach((r) => {
    const tName = r.territory?.name ?? 'Unassigned'
    const existing = byTerritory.get(tName) ?? { territory: tName, ytdRevenue: 0, dealsClosed: 0 }
    existing.ytdRevenue += r.ytd_revenue || 0
    existing.dealsClosed += r.total_deals_closed || 0
    byTerritory.set(tName, existing)
  })
  const chartData = Array.from(byTerritory.values())

  return (
    <Card title="Territory Performance" subtitle="YTD closed revenue by sales territory">
      {chartData.length === 0 ? (
        <EmptyState title="No territory data" description="No representative territory records found." />
      ) : (
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="territory" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => `$${Math.round(v / 1000)}k`} />
              <Tooltip formatter={(val: number) => formatCurrency(val)} />
              <Bar dataKey="ytdRevenue" name="YTD Revenue" fill="#10b981" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  )
}

// 5. Representative Workload
export function RepresentativeWorkloadChart({ reps }: { reps: RepresentativeDetail[] }) {
  const chartData = reps.slice(0, 10).map((r) => ({
    name: r.full_name?.split(' ')[0] ?? 'Rep',
    active: r.current_active_leads,
    capacity: Math.max(0, r.max_active_leads - r.current_active_leads),
  }))

  return (
    <Card title="Representative Workload" subtitle="Active leads vs. remaining capacity">
      {chartData.length === 0 ? (
        <EmptyState title="No representatives" description="No active representatives found." />
      ) : (
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="name" tick={{ fontSize: 11 }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend wrapperStyle={{ fontSize: '12px' }} />
              <Bar dataKey="active" stackId="a" name="Active Leads" fill="#2563eb" />
              <Bar dataKey="capacity" stackId="a" name="Remaining Capacity" fill="#e2e8f0" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  )
}

// 6. Lead Source Performance
export function LeadSourcePerformanceChart({ data }: { data: CountByKey[] }) {
  const chartData = data.map((d) => ({
    name: formatLabel(d.key),
    count: d.count,
  }))

  return (
    <Card title="Lead Source Performance" subtitle="Inbound & outbound acquisition channels">
      {chartData.length === 0 ? (
        <EmptyState title="No source data" description="Lead source metrics will appear here." />
      ) : (
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="name" tick={{ fontSize: 10 }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="count" name="Leads" radius={[4, 4, 0, 0]}>
                {chartData.map((_, idx) => (
                  <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  )
}

// 7. Pipeline Value (by opportunity stage)
export function PipelineValueChart({ stages }: { stages: StageMetrics[] }) {
  const order = ['qualification', 'needs_analysis', 'proposal', 'negotiation', 'closed_won', 'closed_lost']
  const map = new Map(stages.map((s) => [s.stage, s]))
  const chartData = order
    .map((stage) => {
      const m = map.get(stage)
      return {
        stage: formatLabel(stage),
        value: m?.total_value ?? 0,
        count: m?.count ?? 0,
      }
    })
    .filter((d) => d.value > 0 || d.count > 0)

  return (
    <Card title="Pipeline Value by Stage" subtitle="Total deal value across opportunity stages">
      {chartData.length === 0 ? (
        <EmptyState title="No opportunities" description="Convert qualified leads into opportunities to track pipeline value." />
      ) : (
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="stage" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => `$${Math.round(v / 1000)}k`} />
              <Tooltip formatter={(val: number) => formatCurrency(val)} />
              <Bar dataKey="value" name="Pipeline Value" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  )
}

// 8. Stalled Opportunities
export function StalledOpportunitiesCard({ opportunities }: { opportunities: OpportunityDetail[] }) {
  const openOpps = opportunities.filter(
    (o) => o.stage !== 'closed_won' && o.stage !== 'closed_lost'
  )

  return (
    <Card
      title="Stalled Opportunities"
      subtitle="Open deals with no recent stage movement (>14 days)"
      action={
        <Link to="/opportunities" className="text-xs font-semibold text-pharma-600 hover:underline">
          View All →
        </Link>
      }
    >
      {openOpps.length === 0 ? (
        <EmptyState
          title="No stalled opportunities"
          description="All open pipeline opportunities are progressing within SLA."
        />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-100 text-slate-500">
                <th className="py-2 pr-3 font-medium">Opportunity</th>
                <th className="py-2 pr-3 font-medium">Stage</th>
                <th className="py-2 pr-3 font-medium">Value</th>
                <th className="py-2 font-medium text-right">Idle</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {openOpps.slice(0, 6).map((opp) => (
                <tr key={opp.id} className="hover:bg-slate-50">
                  <td className="py-2.5 pr-3">
                    <Link
                      to={`/leads/${opp.lead_id}`}
                      className="font-semibold text-slate-900 hover:text-pharma-600"
                    >
                      {opp.title}
                    </Link>
                    <div className="text-[11px] text-slate-500">
                      {opp.organization_name ?? opp.lead_name ?? '—'}
                    </div>
                  </td>
                  <td className="py-2.5 pr-3">
                    <StageBadge stage={opp.stage} />
                  </td>
                  <td className="py-2.5 pr-3 font-medium text-slate-800">
                    {formatCurrency(opp.value)}
                  </td>
                  <td className="py-2.5 text-right font-semibold text-amber-600">
                    {daysSince(opp.updated_at)}d
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  )
}
