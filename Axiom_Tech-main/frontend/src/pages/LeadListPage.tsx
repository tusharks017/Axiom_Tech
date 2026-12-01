import React, { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { PlusIcon, SearchIcon } from '../components/Icons'
import { AppLayout } from '../components/layout/AppLayout'
import { PriorityBadge, StatusBadge } from '../components/ui/Badge'
import { Card } from '../components/ui/Card'
import { Modal } from '../components/ui/Modal'
import { EmptyState, ErrorBanner, LoadingSpinner } from '../components/ui/StateViews'
import { extractApiError } from '../services/apiClient'
import { leadService } from '../services/leadService'
import { organizationService } from '../services/organizationService'
import type {
  LeadBrief,
  LeadCreate,
  LeadPriority,
  LeadSource,
  LeadStatus,
  OrganizationRead,
  SortOrder,
} from '../types/api'
import { formatCurrency, formatLabel, formatPercent } from '../utils/formatters'

const STATUS_OPTIONS: LeadStatus[] = [
  'new',
  'enriched',
  'qualified',
  'scored',
  'assigned',
  'contacted',
  'engaged',
  'negotiation',
  'converted',
  'disqualified',
  'lost',
]

const PRIORITY_OPTIONS: LeadPriority[] = ['low', 'medium', 'high', 'critical']

const SOURCE_OPTIONS: LeadSource[] = [
  'website',
  'conference',
  'referral',
  'cold_outreach',
  'inbound_call',
  'webinar',
  'tradeshow',
  'partner',
  'publication',
  'other',
]

export function LeadListPage() {
  const [leads, setLeads] = useState<LeadBrief[]>([])
  const [total, setTotal] = useState(0)
  const [totalPages, setTotalPages] = useState(1)
  const [page, setPage] = useState(1)

  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<LeadStatus | ''>('')
  const [priorityFilter, setPriorityFilter] = useState<LeadPriority | ''>('')
  const [sourceFilter, setSourceFilter] = useState<LeadSource | ''>('')
  const [sortBy, setSortBy] = useState<'created_at' | 'estimated_value' | 'priority'>('created_at')
  const [sortOrder, setSortOrder] = useState<SortOrder>('desc')

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const [showCreate, setShowCreate] = useState(false)
  const [orgs, setOrgs] = useState<OrganizationRead[]>([])
  const [creating, setCreating] = useState(false)
  const [createError, setCreateError] = useState<string | null>(null)
  const [form, setForm] = useState<LeadCreate>({
    first_name: '',
    last_name: '',
    email: '',
    job_title: '',
    organization_id: '',
    country: 'United States',
    therapeutic_area: 'Oncology',
    source: 'website',
    priority: 'medium',
    estimated_value: 75000,
    consent_marketing: true,
    consent_data_processing: true,
    notes: '',
  })

  const fetchLeads = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await leadService.listLeads({
        page,
        page_size: 15,
        search: search.trim() || undefined,
        status: statusFilter || undefined,
        priority: priorityFilter || undefined,
        source: sourceFilter || undefined,
        sort_by: sortBy,
        sort_order: sortOrder,
      })
      setLeads(res.items)
      setTotal(res.total)
      setTotalPages(res.total_pages)
    } catch (err) {
      setError(extractApiError(err, 'Failed to fetch leads.').message)
    } finally {
      setLoading(false)
    }
  }, [page, search, statusFilter, priorityFilter, sourceFilter, sortBy, sortOrder])

  useEffect(() => {
    fetchLeads()
  }, [fetchLeads])

  const openCreateModal = async () => {
    setShowCreate(true)
    setCreateError(null)
    if (orgs.length === 0) {
      try {
        const res = await organizationService.listOrganizations({ page: 1, page_size: 50 })
        setOrgs(res.items)
      } catch {
        // Organizations dropdown is optional
      }
    }
  }

  const handleCreateLead = async (e: React.FormEvent) => {
    e.preventDefault()
    setCreating(true)
    setCreateError(null)
    try {
      await leadService.createLead({
        ...form,
        organization_id: form.organization_id || null,
        estimated_value: form.estimated_value ? Number(form.estimated_value) : null,
      })
      setShowCreate(false)
      setForm({
        first_name: '',
        last_name: '',
        email: '',
        job_title: '',
        organization_id: '',
        country: 'United States',
        therapeutic_area: 'Oncology',
        source: 'website',
        priority: 'medium',
        estimated_value: 75000,
        notes: '',
      })
      fetchLeads()
    } catch (err) {
      setCreateError(extractApiError(err, 'Could not create lead.').message)
    } finally {
      setCreating(false)
    }
  }

  return (
    <AppLayout
      title="Lead Intelligence Directory"
      subtitle={`${total} total leads across pharmaceutical & life-sciences accounts`}
      actions={
        <button
          type="button"
          onClick={openCreateModal}
          className="inline-flex items-center gap-1.5 rounded-xl bg-[#141413] hover:bg-[#2A2A28] px-4 py-2 text-xs font-semibold text-white shadow-sm transition"
        >
          <PlusIcon className="w-4 h-4" />
          New Lead
        </button>
      }
    >
      <div className="space-y-5">
        {/* Filters */}
        <Card bodyClassName="p-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3">
            <div className="lg:col-span-2 relative">
              <SearchIcon className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
              <input
                type="text"
                value={search}
                onChange={(e) => {
                  setPage(1)
                  setSearch(e.target.value)
                }}
                placeholder="Search name, email, title…"
                className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-2 text-xs focus:border-pharma-500 focus:outline-none"
              />
            </div>

            <select
              value={statusFilter}
              onChange={(e) => {
                setPage(1)
                setStatusFilter(e.target.value as LeadStatus | '')
              }}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs bg-white"
            >
              <option value="">All Statuses</option>
              {STATUS_OPTIONS.map((s) => (
                <option key={s} value={s}>
                  {formatLabel(s)}
                </option>
              ))}
            </select>

            <select
              value={priorityFilter}
              onChange={(e) => {
                setPage(1)
                setPriorityFilter(e.target.value as LeadPriority | '')
              }}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs bg-white"
            >
              <option value="">All Priorities</option>
              {PRIORITY_OPTIONS.map((p) => (
                <option key={p} value={p}>
                  {formatLabel(p)}
                </option>
              ))}
            </select>

            <select
              value={sourceFilter}
              onChange={(e) => {
                setPage(1)
                setSourceFilter(e.target.value as LeadSource | '')
              }}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs bg-white"
            >
              <option value="">All Sources</option>
              {SOURCE_OPTIONS.map((s) => (
                <option key={s} value={s}>
                  {formatLabel(s)}
                </option>
              ))}
            </select>

            <select
              value={`${sortBy}:${sortOrder}`}
              onChange={(e) => {
                const [sb, so] = e.target.value.split(':') as [
                  'created_at' | 'estimated_value' | 'priority',
                  SortOrder,
                ]
                setSortBy(sb)
                setSortOrder(so)
              }}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs bg-white"
            >
              <option value="created_at:desc">Newest First</option>
              <option value="created_at:asc">Oldest First</option>
              <option value="estimated_value:desc">Highest Value</option>
              <option value="priority:desc">Highest Priority</option>
            </select>
          </div>
        </Card>

        {error && <ErrorBanner message={error} onRetry={fetchLeads} />}

        <Card bodyClassName="p-0">
          {loading ? (
            <LoadingSpinner label="Loading leads…" />
          ) : leads.length === 0 ? (
            <div className="p-6">
              <EmptyState
                title="No matching leads found"
                description="Try clearing your filters or create a new lead to get started."
              />
            </div>
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 bg-slate-50/70 text-slate-500">
                      <th className="py-3 px-4 font-semibold">Lead &amp; Title</th>
                      <th className="py-3 px-4 font-semibold">Organization</th>
                      <th className="py-3 px-4 font-semibold">Therapeutic Area</th>
                      <th className="py-3 px-4 font-semibold">Status</th>
                      <th className="py-3 px-4 font-semibold">Priority</th>
                      <th className="py-3 px-4 font-semibold">AI Score</th>
                      <th className="py-3 px-4 font-semibold">Conv. Prob</th>
                      <th className="py-3 px-4 font-semibold text-right">Est. Value</th>
                      <th className="py-3 px-4 font-semibold text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {leads.map((lead) => (
                      <tr key={lead.id} className="hover:bg-slate-50/80 transition">
                        <td className="py-3.5 px-4">
                          <Link
                            to={`/leads/${lead.id}`}
                            className="font-semibold text-pharma-700 hover:underline text-sm"
                          >
                            {lead.first_name} {lead.last_name}
                          </Link>
                          <div className="text-[11px] text-slate-500">
                            {lead.job_title ? `${lead.job_title} • ` : ''}
                            {lead.email}
                          </div>
                        </td>
                        <td className="py-3.5 px-4 text-slate-700">
                          <div>{lead.organization_name ?? '—'}</div>
                          {lead.country && (
                            <div className="text-[11px] text-slate-400">{lead.country}</div>
                          )}
                        </td>
                        <td className="py-3.5 px-4 text-slate-700">
                          {lead.therapeutic_area ?? '—'}
                        </td>
                        <td className="py-3.5 px-4">
                          <StatusBadge status={lead.status} />
                        </td>
                        <td className="py-3.5 px-4">
                          <PriorityBadge priority={lead.priority} />
                        </td>
                        <td className="py-3.5 px-4 font-bold text-slate-900">
                          {lead.ai_qualification_score !== null
                            ? `${Math.round(lead.ai_qualification_score)} / 100`
                            : '—'}
                        </td>
                        <td className="py-3.5 px-4 font-medium text-slate-700">
                          {lead.ai_conversion_probability !== null
                            ? formatPercent(lead.ai_conversion_probability)
                            : '—'}
                        </td>
                        <td className="py-3.5 px-4 text-right font-semibold text-slate-900">
                          {formatCurrency(lead.estimated_value)}
                        </td>
                        <td className="py-3.5 px-4 text-right">
                          <Link
                            to={`/leads/${lead.id}`}
                            className="inline-flex items-center rounded-full bg-[#FFF4F0] hover:bg-[#FFE4DB] text-[#F95738] px-3 py-1.5 text-xs font-semibold transition"
                          >
                            Inspect AI →
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {/* Pagination */}
              <div className="px-4 py-3 border-t border-slate-100 flex items-center justify-between text-xs text-slate-600">
                <span>
                  Page {page} of {Math.max(1, totalPages)} ({total} leads)
                </span>
                <div className="flex gap-2">
                  <button
                    type="button"
                    disabled={page <= 1}
                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                    className="rounded-lg border border-slate-200 px-3 py-1.5 font-medium hover:bg-slate-50 disabled:opacity-40"
                  >
                    Previous
                  </button>
                  <button
                    type="button"
                    disabled={page >= totalPages}
                    onClick={() => setPage((p) => p + 1)}
                    className="rounded-lg border border-slate-200 px-3 py-1.5 font-medium hover:bg-slate-50 disabled:opacity-40"
                  >
                    Next
                  </button>
                </div>
              </div>
            </>
          )}
        </Card>
      </div>

      {/* Create Lead Modal */}
      <Modal
        isOpen={showCreate}
        onClose={() => setShowCreate(false)}
        title="Capture New Pharma Lead"
        maxWidth="max-w-xl"
      >
        <form onSubmit={handleCreateLead} className="space-y-4 text-xs">
          {createError && <ErrorBanner message={createError} />}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block font-semibold text-slate-700 mb-1">First Name *</label>
              <input
                required
                value={form.first_name}
                onChange={(e) => setForm({ ...form, first_name: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Last Name *</label>
              <input
                required
                value={form.last_name}
                onChange={(e) => setForm({ ...form, last_name: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Email *</label>
              <input
                type="email"
                required
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Job Title</label>
              <input
                value={form.job_title ?? ''}
                onChange={(e) => setForm({ ...form, job_title: e.target.value })}
                placeholder="VP Clinical Operations"
                className="w-full rounded-lg border border-slate-300 px-3 py-2"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Organization</label>
              <select
                value={form.organization_id ?? ''}
                onChange={(e) => setForm({ ...form, organization_id: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 bg-white"
              >
                <option value="">— Select Organization —</option>
                {orgs.map((o) => (
                  <option key={o.id} value={o.id}>
                    {o.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Therapeutic Area</label>
              <input
                value={form.therapeutic_area ?? ''}
                onChange={(e) => setForm({ ...form, therapeutic_area: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Country</label>
              <input
                value={form.country ?? ''}
                onChange={(e) => setForm({ ...form, country: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Est. Value ($)</label>
              <input
                type="number"
                min={0}
                value={form.estimated_value ?? ''}
                onChange={(e) =>
                  setForm({
                    ...form,
                    estimated_value: e.target.value ? Number(e.target.value) : null,
                  })
                }
                className="w-full rounded-lg border border-slate-300 px-3 py-2"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Source</label>
              <select
                value={form.source}
                onChange={(e) => setForm({ ...form, source: e.target.value as LeadSource })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 bg-white"
              >
                {SOURCE_OPTIONS.map((s) => (
                  <option key={s} value={s}>
                    {formatLabel(s)}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Priority</label>
              <select
                value={form.priority}
                onChange={(e) => setForm({ ...form, priority: e.target.value as LeadPriority })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 bg-white"
              >
                {PRIORITY_OPTIONS.map((p) => (
                  <option key={p} value={p}>
                    {formatLabel(p)}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block font-semibold text-slate-700 mb-1">Notes</label>
            <textarea
              rows={2}
              value={form.notes ?? ''}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2"
            />
          </div>

          <div className="flex flex-wrap gap-4 pt-1">
            <label className="inline-flex items-center gap-2 text-slate-700 font-medium">
              <input
                type="checkbox"
                checked={Boolean(form.consent_data_processing)}
                onChange={(e) =>
                  setForm({ ...form, consent_data_processing: e.target.checked })
                }
                className="rounded border-slate-300"
              />
              Data Processing Consent
            </label>
            <label className="inline-flex items-center gap-2 text-slate-700 font-medium">
              <input
                type="checkbox"
                checked={Boolean(form.consent_marketing)}
                onChange={(e) =>
                  setForm({ ...form, consent_marketing: e.target.checked })
                }
                className="rounded border-slate-300"
              />
              Promotional / Marketing Consent
            </label>
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setShowCreate(false)}
              className="rounded-lg border border-slate-200 px-4 py-2 font-semibold text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={creating}
              className="rounded-lg bg-pharma-600 hover:bg-pharma-700 px-4 py-2 font-semibold text-white disabled:opacity-50"
            >
              {creating ? 'Creating…' : 'Create Lead'}
            </button>
          </div>
        </form>
      </Modal>
    </AppLayout>
  )
}
