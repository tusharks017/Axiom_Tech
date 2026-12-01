import { useCallback, useEffect, useState } from 'react'
import { SearchIcon } from '../components/Icons'
import { AppLayout } from '../components/layout/AppLayout'
import { Badge } from '../components/ui/Badge'
import { Card } from '../components/ui/Card'
import { Modal } from '../components/ui/Modal'
import { EmptyState, ErrorBanner, LoadingSpinner } from '../components/ui/StateViews'
import { extractApiError } from '../services/apiClient'
import { representativeService } from '../services/representativeService'
import type { RepresentativeDetail, RepresentativeWorkload } from '../types/api'
import { formatCurrency, formatPercent } from '../utils/formatters'

export function RepresentativesPage() {
  const [reps, setReps] = useState<RepresentativeDetail[]>([])
  const [search, setSearch] = useState('')
  const [availFilter, setAvailFilter] = useState<'all' | 'available' | 'unavailable'>('all')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const [selectedWorkload, setSelectedWorkload] = useState<RepresentativeWorkload | null>(null)
  const [loadingWorkload, setLoadingWorkload] = useState(false)

  const fetchReps = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await representativeService.listRepresentatives({
        page: 1,
        page_size: 100,
        search: search.trim() || undefined,
        is_available:
          availFilter === 'all' ? undefined : availFilter === 'available',
      })
      setReps(res.items)
    } catch (err) {
      setError(extractApiError(err, 'Failed to load representatives.').message)
    } finally {
      setLoading(false)
    }
  }, [search, availFilter])

  useEffect(() => {
    fetchReps()
  }, [fetchReps])

  const inspectWorkload = async (repId: string) => {
    setLoadingWorkload(true)
    try {
      const wl = await representativeService.getWorkload(repId)
      setSelectedWorkload(wl)
    } catch (err) {
      setError(extractApiError(err).message)
    } finally {
      setLoadingWorkload(false)
    }
  }

  const toggleAvailability = async (rep: RepresentativeDetail) => {
    try {
      await representativeService.updateRepresentative(rep.id, {
        is_available: !rep.is_available,
      })
      await fetchReps()
    } catch (err) {
      setError(extractApiError(err, 'Could not update representative availability.').message)
    }
  }

  return (
    <AppLayout
      title="Representative Management"
      subtitle="Field sales capacity, therapeutic specialization, and territory performance"
    >
      <div className="space-y-5">
        <Card bodyClassName="p-4">
          <div className="flex flex-wrap items-center gap-3">
            <div className="relative flex-1 min-w-[220px]">
              <SearchIcon className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search representative name or email…"
                className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-2 text-xs"
              />
            </div>

            <select
              value={availFilter}
              onChange={(e) =>
                setAvailFilter(e.target.value as 'all' | 'available' | 'unavailable')
              }
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs bg-white"
            >
              <option value="all">All Availability</option>
              <option value="available">Available Only</option>
              <option value="unavailable">Unavailable Only</option>
            </select>
          </div>
        </Card>

        {error && <ErrorBanner message={error} onRetry={fetchReps} />}

        {loading ? (
          <LoadingSpinner label="Loading sales representatives…" />
        ) : reps.length === 0 ? (
          <EmptyState
            title="No representatives found"
            description="No sales representatives match your current filter criteria."
          />
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
            {reps.map((rep) => {
              const onLeave = rep.availability_status === 'ON_LEAVE'
              const util =
                rep.max_active_leads > 0
                  ? Math.min(100, (rep.current_active_leads / rep.max_active_leads) * 100)
                  : 0
              return (
                <Card key={rep.id} bodyClassName="p-5 space-y-4">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="text-sm font-bold text-slate-900">
                        {rep.full_name ?? 'Unnamed Rep'}
                      </h3>
                      <p className="text-xs text-slate-500">{rep.email}</p>
                      <p className="text-[11px] text-pharma-700 font-medium mt-0.5">
                        Territory: {rep.territory?.name ?? 'Global'}
                      </p>
                    </div>
                    <Badge variant={onLeave ? 'amber' : rep.is_available ? 'emerald' : 'amber'}>
                      {onLeave ? 'ON LEAVE' : rep.is_available ? 'Available' : 'Unavailable'}
                    </Badge>
                  </div>

                  {/* Capacity Bar */}
                  <div className="space-y-1 text-xs">
                    <div className="flex justify-between text-slate-600">
                      <span>Active Lead Load</span>
                      <span className="font-semibold text-slate-900">
                        {rep.current_active_leads} / {rep.max_active_leads} ({util.toFixed(0)}%)
                      </span>
                    </div>
                    <div className="h-2 w-full rounded-full bg-slate-100 overflow-hidden">
                      <div
                        className={`h-full rounded-full ${
                          util >= 85 ? 'bg-rose-500' : util >= 60 ? 'bg-amber-500' : 'bg-pharma-600'
                        }`}
                        style={{ width: `${util}%` }}
                      />
                    </div>
                  </div>

                  {/* Metrics */}
                  <div className="grid grid-cols-3 gap-2 pt-2 border-t border-slate-100 text-center text-xs">
                    <div>
                      <div className="text-[11px] text-slate-400">Conv Rate</div>
                      <div className="font-bold text-slate-900">
                        {formatPercent(rep.avg_conversion_rate)}
                      </div>
                    </div>
                    <div>
                      <div className="text-[11px] text-slate-400">Closed</div>
                      <div className="font-bold text-slate-900">{rep.total_deals_closed}</div>
                    </div>
                    <div>
                      <div className="text-[11px] text-slate-400">YTD Rev</div>
                      <div className="font-bold text-emerald-700">
                        {formatCurrency(rep.ytd_revenue, true)}
                      </div>
                    </div>
                  </div>

                  {/* Therapeutic Areas */}
                  {rep.therapeutic_areas.length > 0 && (
                    <div className="flex flex-wrap gap-1">
                      {rep.therapeutic_areas.slice(0, 4).map((ta) => (
                        <Badge key={ta} variant="cyan">
                          {ta}
                        </Badge>
                      ))}
                    </div>
                  )}

                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={() => inspectWorkload(rep.id)}
                      disabled={loadingWorkload}
                      className="flex-1 rounded-xl border border-[#E8E8E4] bg-white hover:bg-[#F4F4F1] py-2 text-xs font-semibold text-[#141413] transition"
                    >
                      Inspect Workload
                    </button>
                    <button
                      type="button"
                      onClick={() => toggleAvailability(rep)}
                      disabled={onLeave}
                      className="rounded-xl bg-[#141413] hover:bg-[#2A2A28] px-3.5 py-2 text-xs font-semibold text-white transition"
                    >
                      {onLeave ? 'Leave Active' : rep.is_available ? 'Set Busy' : 'Set Available'}
                    </button>
                  </div>
                </Card>
              )
            })}
          </div>
        )}
      </div>

      <Modal
        isOpen={Boolean(selectedWorkload)}
        onClose={() => setSelectedWorkload(null)}
        title={`Workload Details — ${selectedWorkload?.representative_name ?? ''}`}
      >
        {selectedWorkload && (
          <div className="space-y-3 text-xs">
            <div className="grid grid-cols-2 gap-3">
              <div className="rounded-xl bg-slate-50 border border-slate-200 p-3">
                <div className="text-slate-500">Active Leads</div>
                <div className="text-xl font-bold text-slate-900">
                  {selectedWorkload.active_leads}
                </div>
              </div>
              <div className="rounded-xl bg-slate-50 border border-slate-200 p-3">
                <div className="text-slate-500">Remaining Capacity</div>
                <div className="text-xl font-bold text-emerald-700">
                  {selectedWorkload.remaining_capacity}
                </div>
              </div>
              <div className="rounded-xl bg-slate-50 border border-slate-200 p-3">
                <div className="text-slate-500">Utilization</div>
                <div className="text-xl font-bold text-pharma-700">
                  {selectedWorkload.utilization_percent.toFixed(1)}%
                </div>
              </div>
              <div className="rounded-xl bg-slate-50 border border-slate-200 p-3">
                <div className="text-slate-500">At Capacity?</div>
                <div className="text-xl font-bold text-slate-900">
                  {selectedWorkload.at_capacity ? 'Yes' : 'No'}
                </div>
              </div>
            </div>
          </div>
        )}
      </Modal>
    </AppLayout>
  )
}
