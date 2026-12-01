import {
  Area,
  AreaChart,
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

const COLORS = ['#F95738', '#3B82F6', '#10B981', '#F59E0B', '#8B5CF6', '#EC4899', '#64748B']
const TOOLTIP_STYLE = {
  backgroundColor: '#141413',
  border: 'none',
  borderRadius: '12px',
  color: '#FFFFFF',
  fontSize: '12px',
  padding: '8px 12px',
}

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
    .filter(
      (d) =>
        d.count > 0 || ['new', 'qualified', 'assigned', 'converted'].includes(d.name.toLowerCase())
    )

  return (
    <Card title="Lead Funnel" subtitle="Progression of leads across lifecycle statuses">
      {chartData.length === 0 ? (
        <EmptyState title="No funnel data" description="Leads will appear here once created." />
      ) : (
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} layout="vertical" margin={{ left: 20, right: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#EAEAE6" />
              <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11, fill: '#73736E' }} />
              <YAxis
                type="category"
                dataKey="name"
                width={90}
                tick={{ fontSize: 11, fill: '#52524E' }}
              />
              <Tooltip contentStyle={TOOLTIP_STYLE} />
              <Bar dataKey="count" name="Leads" fill="#F95738" radius={[0, 6, 6, 0]} />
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
    'High (70-100)': '#10B981',
    'Medium (40-69)': '#F59E0B',
    'Low (0-39)': '#F95738',
    Unscored: '#D1D5DB',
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
                innerRadius={52}
                outerRadius={82}
                paddingAngle={3}
              >
                {chartData.map((entry) => (
                  <Cell key={entry.name} fill={bucketColors[entry.name] ?? '#64748b'} />
                ))}
              </Pie>
              <Tooltip contentStyle={TOOLTIP_STYLE} />
              <Legend wrapperStyle={{ fontSize: '12px' }} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  )
}

// 3. Conversion Probability Distribution (Smooth Area Chart like MOVEXA Sessions & Revenue)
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
          <AreaChart data={buckets}>
            <defs>
              <linearGradient id="coralArea" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#F95738" stopOpacity={0.28} />
                <stop offset="95%" stopColor="#F95738" stopOpacity={0.0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#EAEAE6" />
            <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#73736E' }} />
            <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#73736E' }} />
            <Tooltip contentStyle={TOOLTIP_STYLE} />
            <Area
              type="monotone"
              dataKey="count"
              name="Leads"
              stroke="#F95738"
              strokeWidth={2.5}
              fill="url(#coralArea)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </Card>
  )
}

// 4. Territory Performance
export function TerritoryPerformanceChart({ reps }: { reps: RepresentativeDetail[] }) {
  const byTerritory = new Map<
    string,
    { territory: string; ytdRevenue: number; dealsClosed: number }
  >()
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
        <EmptyState
          title="No territory data"
          description="No representative territory records found."
        />
      ) : (
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#EAEAE6" />
              <XAxis dataKey="territory" tick={{ fontSize: 11, fill: '#73736E' }} />
              <YAxis
                tick={{ fontSize: 11, fill: '#73736E' }}
                tickFormatter={(v) => `$${Math.round(v / 1000)}k`}
              />
              <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(val: number) => formatCurrency(val)} />
              <Bar dataKey="ytdRevenue" name="YTD Revenue" fill="#3B82F6" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  )
}

// 5. Representative Workload (MOVEXA Therapist Utilization horizontal progress list)
export function RepresentativeWorkloadChart({ reps }: { reps: RepresentativeDetail[] }) {
  const barColors = ['bg-[#F95738]', 'bg-[#3B82F6]', 'bg-[#8B5CF6]', 'bg-[#10B981]', 'bg-[#F59E0B]']

  return (
    <Card title="Representative Utilization" subtitle="Active leads vs. maximum capacity">
      {reps.length === 0 ? (
        <EmptyState title="No representatives" description="No active representatives found." />
      ) : (
        <div className="space-y-4">
          {reps.slice(0, 6).map((r, idx) => {
            const pct =
              r.max_active_leads > 0
                ? Math.min(100, Math.round((r.current_active_leads / r.max_active_leads) * 100))
                : 0
            const initials = (r.full_name ?? 'R')
              .split(' ')
              .map((p) => p[0])
              .slice(0, 2)
              .join('')
              .toUpperCase()
            return (
              <div key={r.id} className="flex items-center gap-3">
                <div className="w-7 h-7 rounded-full bg-[#F4F4F1] text-[#141413] text-[10px] font-semibold flex items-center justify-center shrink-0">
                  {initials}
                </div>
                <div className="w-28 sm:w-36 truncate text-xs font-medium text-[#141413]">
                  {r.full_name ?? 'Unnamed Rep'}
                </div>
                <div className="flex-1 h-2 rounded-full bg-[#F0F0EC] overflow-hidden">
                  <div
                    className={`h-full rounded-full transition-all duration-700 ease-out ${barColors[idx % barColors.length]}`}
                    style={{ width: `${pct}%` }}
                  />
                </div>
                <div className="w-12 text-right text-xs font-semibold tabular-nums text-[#52524E]">
                  {pct}%
                </div>
              </div>
            )
          })}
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
              <CartesianGrid strokeDasharray="3 3" stroke="#EAEAE6" />
              <XAxis dataKey="name" tick={{ fontSize: 10, fill: '#73736E' }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#73736E' }} />
              <Tooltip contentStyle={TOOLTIP_STYLE} />
              <Bar dataKey="count" name="Leads" radius={[6, 6, 0, 0]}>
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
  const order = [
    'qualification',
    'needs_analysis',
    'proposal',
    'negotiation',
    'closed_won',
    'closed_lost',
  ]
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
        <EmptyState
          title="No opportunities"
          description="Convert qualified leads into opportunities to track pipeline value."
        />
      ) : (
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#EAEAE6" />
              <XAxis dataKey="stage" tick={{ fontSize: 10, fill: '#73736E' }} />
              <YAxis
                tick={{ fontSize: 11, fill: '#73736E' }}
                tickFormatter={(v) => `$${Math.round(v / 1000)}k`}
              />
              <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(val: number) => formatCurrency(val)} />
              <Bar dataKey="value" name="Pipeline Value" fill="#8B5CF6" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  )
}

// 8. Stalled Opportunities
export function StalledOpportunitiesCard({
  opportunities,
}: {
  opportunities: OpportunityDetail[]
}) {
  const openOpps = opportunities.filter(
    (o) => o.stage !== 'closed_won' && o.stage !== 'closed_lost'
  )

  return (
    <Card
      title="Stalled Opportunities"
      subtitle="Open deals with no recent stage movement (>14 days)"
      action={
        <Link
          to="/opportunities"
          className="text-xs font-semibold text-[#F95738] hover:underline"
        >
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
              <tr className="border-b border-[#F0F0EC] text-[#73736E]">
                <th className="py-2 pr-3 font-medium">Opportunity</th>
                <th className="py-2 pr-3 font-medium">Stage</th>
                <th className="py-2 pr-3 font-medium">Value</th>
                <th className="py-2 font-medium text-right">Idle</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F4F4F1]">
              {openOpps.slice(0, 6).map((opp) => (
                <tr key={opp.id} className="hover:bg-[#F7F7F5]">
                  <td className="py-2.5 pr-3">
                    <Link
                      to={`/leads/${opp.lead_id}`}
                      className="font-semibold text-[#141413] hover:text-[#F95738]"
                    >
                      {opp.title}
                    </Link>
                    <div className="text-[11px] text-[#73736E]">
                      {opp.organization_name ?? opp.lead_name ?? '—'}
                    </div>
                  </td>
                  <td className="py-2.5 pr-3">
                    <StageBadge stage={opp.stage} />
                  </td>
                  <td className="py-2.5 pr-3 font-medium tabular-nums text-[#141413]">
                    {formatCurrency(opp.value)}
                  </td>
                  <td className="py-2.5 text-right font-semibold tabular-nums text-[#F95738]">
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
