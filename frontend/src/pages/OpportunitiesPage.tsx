import React, { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { SearchIcon } from '../components/Icons'
import { AppLayout } from '../components/layout/AppLayout'
import { StageBadge } from '../components/ui/Badge'
import { Card } from '../components/ui/Card'
import { Modal } from '../components/ui/Modal'
import { EmptyState, ErrorBanner, LoadingSpinner } from '../components/ui/StateViews'
import { extractApiError } from '../services/apiClient'
import { opportunityService } from '../services/opportunityService'
import type { OpportunityDetail, OpportunityStage } from '../types/api'
import { daysSince, formatCurrency, formatDate, formatLabel, formatPercent } from '../utils/formatters'

const STAGES: OpportunityStage[] = [
  'qualification',
  'needs_analysis',
  'proposal',
  'negotiation',
  'closed_won',
  'closed_lost',
]

export function OpportunitiesPage() {
  const [opportunities, setOpportunities] = useState<OpportunityDetail[]>([])
  const [total, setTotal] = useState(0)
  const [view, setView] = useState<'board' | 'table'>('board')
  const [search, setSearch] = useState('')
  const [stageFilter, setStageFilter] = useState<OpportunityStage | ''>('')
  const [stalledOnly, setStalledOnly] = useState(false)

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const [editingOpp, setEditingOpp] = useState<OpportunityDetail | null>(null)
  const [editStage, setEditStage] = useState<OpportunityStage>('qualification')
  const [editValue, setEditValue] = useState<number>(0)
  const [editProb, setEditProb] = useState<number>(0)
  const [saving, setSaving] = useState(false)

  const fetchOpportunities = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await opportunityService.listOpportunities({
        page: 1,
        page_size: 100,
        search: search.trim() || undefined,
        stage: stageFilter || undefined,
        stalled_days: stalledOnly ? 14 : undefined,
      })
      setOpportunities(res.items)
      setTotal(res.total)
    } catch (err) {
      setError(extractApiError(err, 'Failed to load opportunities.').message)
    } finally {
      setLoading(false)
    }
  }, [search, stageFilter, stalledOnly])

  useEffect(() => {
    fetchOpportunities()
  }, [fetchOpportunities])

  const openEdit = (opp: OpportunityDetail) => {
    setEditingOpp(opp)
    setEditStage(opp.stage)
    setEditValue(opp.value ?? 0)
    setEditProb(opp.probability ?? 0.5)
  }

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!editingOpp) return
    setSaving(true)
    try {
      await opportunityService.updateOpportunity(editingOpp.id, {
        stage: editStage,
        value: Number(editValue),
        probability: Number(editProb),
      })
      setEditingOpp(null)
      await fetchOpportunities()
    } catch (err) {
      setError(extractApiError(err).message)
    } finally {
      setSaving(false)
    }
  }

  const totalPipeline = opportunities
    .filter((o) => o.stage !== 'closed_lost')
    .reduce((acc, o) => acc + (o.value ?? 0), 0)

  return (
    <AppLayout
      title="Commercial Opportunities"
      subtitle={`${total} opportunities • Active Value: ${formatCurrency(totalPipeline, true)}`}
      actions={
        <div className="inline-flex rounded-full border border-[#E8E8E4] bg-[#F0F0EC] p-1 text-xs font-semibold">
          <button
            type="button"
            onClick={() => setView('board')}
            className={`px-3.5 py-1.5 rounded-full transition ${
              view === 'board' ? 'bg-white text-[#141413] shadow-sm' : 'text-[#666661]'
            }`}
          >
            Pipeline Board
          </button>
          <button
            type="button"
            onClick={() => setView('table')}
            className={`px-3.5 py-1.5 rounded-full transition ${
              view === 'table' ? 'bg-white text-[#141413] shadow-sm' : 'text-[#666661]'
            }`}
          >
            Table View
          </button>
        </div>
      }
    >
      <div className="space-y-5">
        <Card bodyClassName="p-4">
          <div className="flex flex-wrap items-center gap-3">
            <div className="relative flex-1 min-w-[200px]">
              <SearchIcon className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search opportunity title, account, or lead…"
                className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-2 text-xs"
              />
            </div>

            <select
              value={stageFilter}
              onChange={(e) => setStageFilter(e.target.value as OpportunityStage | '')}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs bg-white"
            >
              <option value="">All Stages</option>
              {STAGES.map((s) => (
                <option key={s} value={s}>
                  {formatLabel(s)}
                </option>
              ))}
            </select>

            <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700 cursor-pointer">
              <input
                type="checkbox"
                checked={stalledOnly}
                onChange={(e) => setStalledOnly(e.target.checked)}
                className="rounded border-slate-300"
              />
              Stalled (&gt;14 days)
            </label>
          </div>
        </Card>

        {error && <ErrorBanner message={error} onRetry={fetchOpportunities} />}

        {loading ? (
          <LoadingSpinner label="Loading opportunities…" />
        ) : opportunities.length === 0 ? (
          <EmptyState
            title="No opportunities found"
            description="Adjust your filters or convert a qualified lead into an opportunity."
          />
        ) : view === 'board' ? (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-6 gap-4">
            {STAGES.map((stage) => {
              const items = opportunities.filter((o) => o.stage === stage)
              const stageSum = items.reduce((s, o) => s + (o.value ?? 0), 0)
              return (
                <div
                  key={stage}
                  className="bg-[#F0F0EC] rounded-2xl border border-[#E8E8E4] p-3 flex flex-col gap-3 min-h-[320px]"
                >
                  <div className="flex items-center justify-between border-b border-[#E2E2DC] pb-2">
                    <div>
                      <div className="text-xs font-semibold text-[#141413]">{formatLabel(stage)}</div>
                      <div className="text-[11px] text-[#73736E]">
                        {items.length} deals • {formatCurrency(stageSum, true)}
                      </div>
                    </div>
                  </div>
                  <div className="space-y-2.5">
                    {items.map((opp) => (
                      <div
                        key={opp.id}
                        className="bg-white rounded-xl border border-[#E8E8E4] p-3.5 shadow-[0_1px_2px_rgba(20,20,19,0.03)] space-y-2 text-xs"
                      >
                        <div className="font-semibold text-[#141413] leading-snug">{opp.title}</div>
                        <div className="text-[11px] text-[#73736E] truncate">
                          {opp.organization_name ?? opp.lead_name ?? '—'}
                        </div>
                        <div className="flex items-center justify-between pt-1">
                          <span className="font-bold text-[#F95738] tabular-nums">
                            {formatCurrency(opp.value, true)}
                          </span>
                          <span className="text-[11px] text-[#73736E] tabular-nums">
                            {formatPercent(opp.probability)}
                          </span>
                        </div>
                        <div className="flex items-center justify-between pt-1.5 border-t border-[#F4F4F1] text-[11px]">
                          <Link
                            to={`/leads/${opp.lead_id}`}
                            className="text-[#141413] hover:text-[#F95738] font-medium"
                          >
                            Lead →
                          </Link>
                          <button
                            type="button"
                            onClick={() => openEdit(opp)}
                            className="rounded-lg bg-[#141413] text-white px-2.5 py-1 text-[11px] font-semibold hover:bg-[#2A2A28]"
                          >
                            Update
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )
            })}
          </div>
        ) : (
          <Card bodyClassName="p-0">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-50/70 text-slate-500">
                    <th className="py-3 px-4 font-semibold">Opportunity</th>
                    <th className="py-3 px-4 font-semibold">Account / Lead</th>
                    <th className="py-3 px-4 font-semibold">Rep</th>
                    <th className="py-3 px-4 font-semibold">Stage</th>
                    <th className="py-3 px-4 font-semibold">Probability</th>
                    <th className="py-3 px-4 font-semibold">Close Date</th>
                    <th className="py-3 px-4 font-semibold">Idle</th>
                    <th className="py-3 px-4 font-semibold text-right">Value</th>
                    <th className="py-3 px-4 font-semibold text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {opportunities.map((opp) => (
                    <tr key={opp.id} className="hover:bg-slate-50">
                      <td className="py-3 px-4 font-semibold text-slate-900">{opp.title}</td>
                      <td className="py-3 px-4">
                        <Link
                          to={`/leads/${opp.lead_id}`}
                          className="text-pharma-700 hover:underline font-medium"
                        >
                          {opp.organization_name ?? opp.lead_name ?? 'View Lead'}
                        </Link>
                      </td>
                      <td className="py-3 px-4 text-slate-600">
                        {opp.representative_name ?? '—'}
                      </td>
                      <td className="py-3 px-4">
                        <StageBadge stage={opp.stage} />
                      </td>
                      <td className="py-3 px-4 text-slate-700">{formatPercent(opp.probability)}</td>
                      <td className="py-3 px-4 text-slate-600">
                        {formatDate(opp.expected_close_date)}
                      </td>
                      <td className="py-3 px-4 text-slate-500">{daysSince(opp.updated_at)}d</td>
                      <td className="py-3 px-4 text-right font-bold text-slate-900">
                        {formatCurrency(opp.value)}
                      </td>
                      <td className="py-3 px-4 text-right">
                        <button
                          type="button"
                          onClick={() => openEdit(opp)}
                          className="rounded-lg bg-slate-100 hover:bg-slate-200 px-2.5 py-1 font-semibold text-slate-700"
                        >
                          Edit
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        )}
      </div>

      <Modal
        isOpen={Boolean(editingOpp)}
        onClose={() => setEditingOpp(null)}
        title="Update Opportunity"
      >
        <form onSubmit={handleSave} className="space-y-4 text-xs">
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Stage</label>
            <select
              value={editStage}
              onChange={(e) => setEditStage(e.target.value as OpportunityStage)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 bg-white"
            >
              {STAGES.map((s) => (
                <option key={s} value={s}>
                  {formatLabel(s)}
                </option>
              ))}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Value ($)</label>
              <input
                type="number"
                min={0}
                value={editValue}
                onChange={(e) => setEditValue(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-300 px-3 py-2"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Probability (0-1)</label>
              <input
                type="number"
                min={0}
                max={1}
                step={0.05}
                value={editProb}
                onChange={(e) => setEditProb(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-300 px-3 py-2"
              />
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setEditingOpp(null)}
              className="rounded-lg border border-slate-200 px-4 py-2 font-semibold text-slate-700"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-pharma-600 px-4 py-2 font-semibold text-white disabled:opacity-50"
            >
              {saving ? 'Saving…' : 'Save Changes'}
            </button>
          </div>
        </form>
      </Modal>
    </AppLayout>
  )
}
