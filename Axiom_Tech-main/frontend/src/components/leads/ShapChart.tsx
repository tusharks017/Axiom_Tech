import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

export interface ShapItem {
  label: string
  impact: number
  value?: string | number | boolean | null
}

export function ShapChart({ items, title }: { items: ShapItem[]; title?: string }) {
  if (!items || items.length === 0) {
    return (
      <div className="text-xs text-slate-500 py-4 text-center border border-dashed border-slate-200 rounded-lg">
        No SHAP feature attributions available yet. Run AI Scoring or Conversion Prediction to generate live SHAP explanations.
      </div>
    )
  }

  const chartData = items.slice(0, 8).map((item) => ({
    name: item.label,
    impact: Number(item.impact.toFixed(4)),
    rawVal: item.value !== undefined && item.value !== null ? String(item.value) : '',
  }))

  return (
    <div className="space-y-2">
      {title && <div className="text-xs font-semibold text-slate-700">{title}</div>}
      <div className="h-56 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} layout="vertical" margin={{ left: 10, right: 20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#EAEAE6" />
            <XAxis type="number" tick={{ fontSize: 10, fill: '#73736E' }} />
            <YAxis type="category" dataKey="name" width={140} tick={{ fontSize: 11, fill: '#52524E' }} />
            <ReferenceLine x={0} stroke="#8C8C86" />
            <Tooltip
              contentStyle={{
                backgroundColor: '#141413',
                border: 'none',
                borderRadius: '12px',
                color: '#FFFFFF',
                fontSize: '12px',
              }}
              formatter={(value: number) => [
                `${value > 0 ? '+' : ''}${value.toFixed(3)} SHAP impact`,
                'Contribution',
              ]}
            />
            <Bar dataKey="impact" radius={[4, 4, 4, 4]}>
              {chartData.map((entry, idx) => (
                <Cell key={idx} fill={entry.impact >= 0 ? '#10B981' : '#F95738'} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
