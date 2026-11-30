import React from 'react'
import { AlertIcon, RefreshIcon } from '../Icons'

export function LoadingSpinner({ label = 'Loading…' }: { label?: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-12 text-slate-500 gap-3">
      <div className="h-8 w-8 animate-spin rounded-full border-4 border-slate-200 border-t-pharma-600" />
      <span className="text-sm font-medium">{label}</span>
    </div>
  )
}

export function SkeletonGrid({ count = 4 }: { count?: number }) {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      {Array.from({ length: count }).map((_, idx) => (
        <div
          key={idx}
          className="bg-white rounded-xl border border-slate-200 p-5 animate-pulse space-y-3"
        >
          <div className="h-3 w-24 bg-slate-200 rounded" />
          <div className="h-7 w-20 bg-slate-200 rounded" />
          <div className="h-2.5 w-32 bg-slate-100 rounded" />
        </div>
      ))}
    </div>
  )
}

export function ErrorBanner({
  message,
  onRetry,
}: {
  message: string
  onRetry?: () => void
}) {
  return (
    <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 flex flex-wrap items-center justify-between gap-3 text-rose-800">
      <div className="flex items-center gap-3">
        <AlertIcon className="w-5 h-5 text-rose-600 shrink-0" />
        <p className="text-sm font-medium">{message}</p>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="inline-flex items-center gap-1.5 rounded-lg bg-white px-3 py-1.5 text-xs font-semibold text-rose-700 border border-rose-200 hover:bg-rose-100 transition"
        >
          <RefreshIcon className="w-3.5 h-3.5" />
          Retry
        </button>
      )}
    </div>
  )
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string
  description: string
  action?: React.ReactNode
}) {
  return (
    <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50/70 py-12 px-6 text-center">
      <h4 className="text-sm font-semibold text-slate-900">{title}</h4>
      <p className="text-xs text-slate-500 mt-1 max-w-md mx-auto">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  )
}

export function ScoreGauge({
  value,
  max = 100,
  label,
  sublabel,
  colorClass = 'text-pharma-600',
}: {
  value: number | null | undefined
  max?: number
  label: string
  sublabel?: string
  colorClass?: string
}) {
  const safeVal = value !== null && value !== undefined ? Math.min(max, Math.max(0, value)) : 0
  const pct = (safeVal / max) * 100
  const radius = 38
  const circumference = 2 * Math.PI * radius
  const strokeDashoffset = circumference - (pct / 100) * circumference

  return (
    <div className="flex items-center gap-4">
      <div className="relative w-24 h-24 shrink-0 flex items-center justify-center">
        <svg className="w-24 h-24 -rotate-90" viewBox="0 0 96 96">
          <circle
            cx="48"
            cy="48"
            r={radius}
            fill="none"
            stroke="currentColor"
            strokeWidth="8"
            className="text-slate-100"
          />
          <circle
            cx="48"
            cy="48"
            r={radius}
            fill="none"
            stroke="currentColor"
            strokeWidth="8"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={value !== null && value !== undefined ? strokeDashoffset : circumference}
            className={`${colorClass} transition-all duration-700 ease-out`}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-xl font-bold text-slate-900">
            {value !== null && value !== undefined ? Math.round(value) : '—'}
          </span>
          <span className="text-[10px] uppercase tracking-wider text-slate-400">
            / {max}
          </span>
        </div>
      </div>
      <div>
        <div className="text-sm font-semibold text-slate-900">{label}</div>
        {sublabel && <div className="text-xs text-slate-500 mt-0.5">{sublabel}</div>}
      </div>
    </div>
  )
}
