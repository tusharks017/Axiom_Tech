import React from 'react'
import { formatLabel } from '../../utils/formatters'

type BadgeVariant =
  | 'slate'
  | 'blue'
  | 'indigo'
  | 'emerald'
  | 'amber'
  | 'rose'
  | 'purple'
  | 'cyan'

const VARIANT_CLASSES: Record<BadgeVariant, string> = {
  slate: 'bg-slate-100 text-slate-700 ring-slate-200',
  blue: 'bg-blue-50 text-blue-700 ring-blue-200',
  indigo: 'bg-indigo-50 text-indigo-700 ring-indigo-200',
  emerald: 'bg-emerald-50 text-emerald-700 ring-emerald-200',
  amber: 'bg-amber-50 text-amber-800 ring-amber-200',
  rose: 'bg-rose-50 text-rose-700 ring-rose-200',
  purple: 'bg-purple-50 text-purple-700 ring-purple-200',
  cyan: 'bg-cyan-50 text-cyan-700 ring-cyan-200',
}

export function Badge({
  children,
  variant = 'slate',
  className = '',
}: {
  children: React.ReactNode
  variant?: BadgeVariant
  className?: string
}) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${VARIANT_CLASSES[variant]} ${className}`}
    >
      {children}
    </span>
  )
}

export function StatusBadge({ status }: { status: string }) {
  const map: Record<string, BadgeVariant> = {
    new: 'slate',
    enriched: 'cyan',
    qualified: 'blue',
    scored: 'indigo',
    assigned: 'purple',
    contacted: 'blue',
    engaged: 'emerald',
    negotiation: 'amber',
    converted: 'emerald',
    disqualified: 'rose',
    lost: 'rose',
  }
  return <Badge variant={map[status] ?? 'slate'}>{formatLabel(status)}</Badge>
}

export function PriorityBadge({ priority }: { priority: string }) {
  const map: Record<string, BadgeVariant> = {
    low: 'slate',
    medium: 'blue',
    high: 'amber',
    critical: 'rose',
  }
  return <Badge variant={map[priority] ?? 'slate'}>{formatLabel(priority)}</Badge>
}

export function TierBadge({ tier }: { tier: 'LOW' | 'MEDIUM' | 'HIGH' | string }) {
  const normalized = tier.toUpperCase()
  const variant: BadgeVariant =
    normalized === 'HIGH' ? 'emerald' : normalized === 'MEDIUM' ? 'amber' : 'rose'
  return <Badge variant={variant}>{normalized}</Badge>
}

export function RiskBadge({ risk }: { risk: 'LOW' | 'MEDIUM' | 'HIGH' | string }) {
  const normalized = risk.toUpperCase()
  const variant: BadgeVariant =
    normalized === 'LOW' ? 'emerald' : normalized === 'MEDIUM' ? 'amber' : 'rose'
  return <Badge variant={variant}>{normalized} RISK</Badge>
}

export function StageBadge({ stage }: { stage: string }) {
  const map: Record<string, BadgeVariant> = {
    qualification: 'slate',
    needs_analysis: 'blue',
    proposal: 'indigo',
    negotiation: 'amber',
    closed_won: 'emerald',
    closed_lost: 'rose',
  }
  return <Badge variant={map[stage] ?? 'slate'}>{formatLabel(stage)}</Badge>
}
