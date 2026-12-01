import React, { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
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
  AlertIcon,
  ArrowLeftIcon,
  BuildingIcon,
  CheckCircleIcon,
  PlusIcon,
  SparklesIcon,
} from '../components/Icons'
import { AppLayout } from '../components/layout/AppLayout'
import { LeadCopilotPanel } from '../components/leads/LeadCopilotPanel'
import { ShapChart, type ShapItem } from '../components/leads/ShapChart'
import {
  Badge,
  PriorityBadge,
  RiskBadge,
  StageBadge,
  StatusBadge,
  TierBadge,
} from '../components/ui/Badge'
import { Card } from '../components/ui/Card'
import { Modal } from '../components/ui/Modal'
import { EmptyState, ErrorBanner, LoadingSpinner, ScoreGauge } from '../components/ui/StateViews'
import { useAuth } from '../context/AuthContext'
import { aiService } from '../services/aiService'
import { extractApiError } from '../services/apiClient'
import { leadService } from '../services/leadService'
import { opportunityService } from '../services/opportunityService'
import type {
  AssignmentCandidate,
  AssignmentResult,
  ConversionPredictionResponse,
  DuplicateCheckResult,
  InteractionDirection,
  InteractionType,
  LeadDetail,
  LeadEnrichment,
  LeadInteractionRead,
  LeadScoreResponse,
  NextActionResponse,
  OpportunityDetail,
  OpportunityStage,
} from '../types/api'
import {
  formatCurrency,
  formatDate,
  formatDateTime,
  formatLabel,
  formatPercent,
} from '../utils/formatters'

export function LeadDetailsPage() {
  const { id } = useParams<{ id: string }>()
  const { user } = useAuth()

  const [lead, setLead] = useState<LeadDetail | null>(null)
  const [interactions, setInteractions] = useState<LeadInteractionRead[]>([])
  const [opportunities, setOpportunities] = useState<OpportunityDetail[]>([])

  // AI Intelligence states
  const [scoreData, setScoreData] = useState<LeadScoreResponse | null>(null)
  const [conversionData, setConversionData] = useState<ConversionPredictionResponse | null>(null)
  const [enrichment, setEnrichment] = useState<LeadEnrichment | null>(null)
  const [duplicateResult, setDuplicateResult] = useState<DuplicateCheckResult | null>(null)
  const [recommendations, setRecommendations] = useState<AssignmentCandidate[]>([])
  const [lastAssignment, setLastAssignment] = useState<AssignmentResult | null>(null)
  const [nextAction, setNextAction] = useState<NextActionResponse | null>(null)

  const [loading, setLoading] = useState(true)
  const [aiLoading, setAiLoading] = useState(false)
  const [assigningId, setAssigningId] = useState<string | null>(null)
  const [overrideUnavailable, setOverrideUnavailable] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [actionMessage, setActionMessage] = useState<string | null>(null)

  // Modals
  const [showLogInteraction, setShowLogInteraction] = useState(false)
  const [interactionForm, setInteractionForm] = useState({
    interaction_type: 'call' as InteractionType,
    direction: 'outbound' as InteractionDirection,
    subject: '',
    content: '',
    outcome: '',
    duration_minutes: 20,
  })
  const [savingInteraction, setSavingInteraction] = useState(false)

  const [showCreateOpp, setShowCreateOpp] = useState(false)
  const [oppForm, setOppForm] = useState({
    title: '',
    stage: 'qualification' as OpportunityStage,
    value: 100000,
    probability: 0.4,
    notes: '',
  })
  const [savingOpp, setSavingOpp] = useState(false)

  const loadBaseLead = useCallback(async () => {
    if (!id) return
    setLoading(true)
    setError(null)
    try {
      const [leadRes, intRes, oppRes] = await Promise.all([
        leadService.getLead(id),
        leadService.listInteractions(id, { page: 1, page_size: 25 }),
        opportunityService.listOpportunities({ lead_id: id, page: 1, page_size: 10 }),
      ])
      setLead(leadRes)
      setInteractions(intRes.items)
      setOpportunities(oppRes.items)
      setOppForm((prev) => ({
        ...prev,
        title: `${leadRes.organization?.name ?? leadRes.last_name} — ${leadRes.therapeutic_area ?? 'Commercial'} Deal`,
        value: leadRes.estimated_value ?? 100000,
        probability: leadRes.ai_conversion_probability ?? 0.4,
      }))
    } catch (err) {
      setError(extractApiError(err, 'Failed to load lead details.').message)
    } finally {
      setLoading(false)
    }
  }, [id])

  const runFullAiIntelligence = useCallback(async () => {
    if (!id) return
    setAiLoading(true)
    setActionMessage(null)
    setError(null)
    try {
      const res = await leadService.runPipeline(id)
      setLead(res.lead)
      setEnrichment(res.enrichment)
      setDuplicateResult(res.duplicate_check)
      setScoreData(res.score)
      setConversionData(res.conversion)
      setRecommendations(res.recommendations.recommendations)
      if (res.next_action) setNextAction(res.next_action)
      setActionMessage(
        'Full AI Pipeline executed: Enrichment, Duplicate Check, SHAP Score, Conversion, Rep Match & Next Best Action persisted.'
      )
    } catch (err) {
      setError(extractApiError(err).message)
    } finally {
      setAiLoading(false)
    }
  }, [id])

  useEffect(() => {
    loadBaseLead()
  }, [loadBaseLead])

  // Auto-load AI recommendations & intelligence once lead is fetched
  useEffect(() => {
    if (lead && !scoreData && !aiLoading) {
      leadService
        .recommendRepresentatives(lead.id, 5)
        .then((r) => setRecommendations(r.recommendations))
        .catch(() => {})
      leadService
        .checkDuplicate(lead.id)
        .then(setDuplicateResult)
        .catch(() => {})
    }
  }, [lead, scoreData, aiLoading])

  const handleAssignRep = async (repId: string) => {
    if (!lead) return
    setAssigningId(repId)
    setError(null)
    try {
      const res = await leadService.assignRepresentative(lead.id, {
        representative_id: repId,
        override_unavailable: overrideUnavailable,
      })
      if (res.status === 'ASSIGNED') {
        setLastAssignment(res)
        setActionMessage(`Assigned to ${res.representative_name} (${res.match_score}% match).`)
      } else {
        setActionMessage(`${res.reason} ${res.recommended_action}`)
      }
      await loadBaseLead()
    } catch (err) {
      setError(extractApiError(err, 'Could not assign representative.').message)
    } finally {
      setAssigningId(null)
    }
  }

  const handleLogInteraction = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!lead) return
    setSavingInteraction(true)
    try {
      await leadService.createInteraction(lead.id, {
        ...interactionForm,
        representative_id: lead.assigned_representative_id,
      })
      setShowLogInteraction(false)
      setInteractionForm({
        interaction_type: 'call',
        direction: 'outbound',
        subject: '',
        content: '',
        outcome: '',
        duration_minutes: 20,
      })
      await loadBaseLead()
    } catch (err) {
      setError(extractApiError(err).message)
    } finally {
      setSavingInteraction(false)
    }
  }

  const handleCreateOpp = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!lead || !lead.assigned_representative_id) return
    setSavingOpp(true)
    try {
      await opportunityService.createOpportunity({
        lead_id: lead.id,
        representative_id: lead.assigned_representative_id,
        title: oppForm.title,
        stage: oppForm.stage,
        value: Number(oppForm.value),
        probability: Number(oppForm.probability),
        notes: oppForm.notes || null,
      })
      setShowCreateOpp(false)
      await loadBaseLead()
    } catch (err) {
      setError(extractApiError(err).message)
    } finally {
      setSavingOpp(false)
    }
  }

  if (loading) {
    return (
      <AppLayout title="Lead Intelligence">
        <LoadingSpinner label="Loading lead intelligence…" />
      </AppLayout>
    )
  }

  if (!lead) {
    return (
      <AppLayout title="Lead Not Found">
        <ErrorBanner message={error ?? 'Lead record not found.'} onRetry={loadBaseLead} />
      </AppLayout>
    )
  }

  const leadFullName = `${lead.first_name} ${lead.last_name}`
  const displayScore = scoreData?.score ?? lead.ai_qualification_score
  const displayQual =
    scoreData?.qualification ??
    (displayScore !== null && displayScore !== undefined
      ? displayScore >= 70
        ? 'HIGH'
        : displayScore >= 40
          ? 'MEDIUM'
          : 'LOW'
      : 'PENDING')

  const displayConvProb =
    conversionData?.conversion_probability ?? lead.ai_conversion_probability
  const displayRisk =
    conversionData?.risk_level ??
    (displayConvProb !== null && displayConvProb !== undefined
      ? displayConvProb >= 0.65
        ? 'LOW'
        : displayConvProb >= 0.35
          ? 'MEDIUM'
          : 'HIGH'
      : 'MEDIUM')

  // Build SHAP items from live scoreData, conversionData, or stored ai_score_explanation
  const shapItems: ShapItem[] = []
  if (scoreData) {
    scoreData.top_positive_factors.forEach((f) =>
      shapItems.push({ label: f.label, impact: Math.abs(f.impact), value: f.value })
    )
    scoreData.top_negative_factors.forEach((f) =>
      shapItems.push({ label: f.label, impact: -Math.abs(f.impact), value: f.value })
    )
  } else if (conversionData) {
    conversionData.top_factors.forEach((f) =>
      shapItems.push({
        label: f.label,
        impact: f.direction === 'negative' ? -Math.abs(f.impact) : Math.abs(f.impact),
        value: f.value,
      })
    )
  } else if (lead.ai_score_explanation && Array.isArray((lead.ai_score_explanation as { top_factors?: unknown[] }).top_factors)) {
    const raw = (lead.ai_score_explanation as { top_factors: Array<{ label?: string; feature?: string; impact?: number; value?: string | number | boolean | null }> }).top_factors
    raw.forEach((f) => {
      if (typeof f.impact === 'number') {
        shapItems.push({
          label: f.label ?? f.feature ?? 'Factor',
          impact: f.impact,
          value: f.value,
        })
      }
    })
  }

  // Representative match breakdown for "Why This Representative?"
  const activeRepCandidate =
    recommendations.find((r) => r.representative_id === lead.assigned_representative_id) ??
    recommendations[0]
  const activeBreakdown = lastAssignment?.score_breakdown ?? activeRepCandidate?.score_breakdown
  const activeReasons = lastAssignment?.reasons ?? activeRepCandidate?.reasons ?? []

  const breakdownChartData = activeBreakdown
    ? [
        { metric: 'Territory', score: Math.round(activeBreakdown.territory * 100) },
        { metric: 'Therapeutic', score: Math.round(activeBreakdown.therapeutic_specialization * 100) },
        { metric: 'Segment', score: Math.round(activeBreakdown.customer_segment * 100) },
        { metric: 'Availability', score: Math.round(activeBreakdown.availability * 100) },
        { metric: 'Workload', score: Math.round(activeBreakdown.workload * 100) },
        { metric: 'Relationship', score: Math.round(activeBreakdown.relationship * 100) },
        { metric: 'History', score: Math.round(activeBreakdown.historical_performance * 100) },
      ]
    : []

  const locationStr = [lead.city, lead.state, lead.country].filter(Boolean).join(', ') || '—'
  const isDuplicate = Boolean(lead.duplicate_of_id || duplicateResult?.duplicate_detected)
  const isManagerOrAdmin = user?.role === 'manager' || user?.role === 'admin'

  return (
    <AppLayout
      title={leadFullName}
      subtitle={`${lead.job_title ?? 'Contact'} • ${lead.organization?.name ?? 'Independent'}`}
      actions={
        <div className="flex flex-wrap items-center gap-2">
          <Link
            to="/leads"
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#E8E8E4] bg-white px-3.5 py-2 text-xs font-semibold text-[#141413] hover:bg-[#F4F4F1] transition"
          >
            <ArrowLeftIcon className="w-3.5 h-3.5" />
            Back to Leads
          </Link>
          <button
            type="button"
            onClick={runFullAiIntelligence}
            disabled={aiLoading}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#141413] hover:bg-[#2A2A28] px-4 py-2 text-xs font-semibold text-white shadow-sm disabled:opacity-50 transition"
          >
            <SparklesIcon className={`w-4 h-4 text-[#F95738] ${aiLoading ? 'animate-spin' : ''}`} />
            {aiLoading ? 'Running AI Models…' : 'Run Full AI Analysis'}
          </button>
        </div>
      }
    >
      <div className="space-y-6">
        {error && <ErrorBanner message={error} />}
        {actionMessage && (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-medium text-emerald-800 flex items-center gap-2">
            <CheckCircleIcon className="w-4 h-4 text-emerald-600 shrink-0" />
            {actionMessage}
          </div>
        )}

        {/* Executive Context Strip: Organization, Location, Therapeutic Area, Product Interest, Intent, Engagement, Duplicate Status */}
        <Card bodyClassName="p-5">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5 text-xs">
            <div className="space-y-1.5">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                <BuildingIcon className="w-3.5 h-3.5" />
                Organization &amp; Location
              </div>
              <div className="text-sm font-bold text-slate-900">
                {lead.organization?.name ?? enrichment?.organization_name ?? 'Unspecified Org'}
              </div>
              <div className="flex flex-wrap gap-1.5">
                <Badge variant="indigo">
                  {formatLabel(lead.organization?.type ?? enrichment?.organization_type ?? 'other')}
                </Badge>
                <StatusBadge status={lead.status} />
                <PriorityBadge priority={lead.priority} />
              </div>
              <div className="text-slate-600 pt-1">📍 {locationStr}</div>
            </div>

            <div className="space-y-1.5">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                Clinical &amp; Product Fit
              </div>
              <div>
                <span className="text-slate-500">Therapeutic Area: </span>
                <span className="font-semibold text-slate-900">
                  {lead.therapeutic_area ?? enrichment?.therapeutic_area ?? '—'}
                </span>
              </div>
              <div>
                <span className="text-slate-500">Product Interest: </span>
                <div className="flex flex-wrap gap-1 mt-1">
                  {lead.products.length > 0 ? (
                    lead.products.map((p) => (
                      <Badge key={p.id} variant="cyan">
                        {p.name}
                      </Badge>
                    ))
                  ) : enrichment?.product_interest && enrichment.product_interest.length > 0 ? (
                    enrichment.product_interest.map((name, i) => (
                      <Badge key={i} variant="cyan">
                        {name}
                      </Badge>
                    ))
                  ) : (
                    <span className="text-slate-400">No products tagged</span>
                  )}
                </div>
              </div>
            </div>

            <div className="space-y-1.5">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                Buying Signals &amp; Engagement
              </div>
              <div>
                <span className="text-slate-500">Purchase Intent: </span>
                <span className="font-semibold text-slate-900">
                  {formatLabel(lead.purchase_intent ?? enrichment?.purchase_intent)}
                </span>
              </div>
              <div>
                <span className="text-slate-500">Timeline: </span>
                <span className="font-medium text-slate-800">
                  {formatLabel(lead.purchase_timeline)}
                </span>
              </div>
              <div>
                <span className="text-slate-500">Engagement Score: </span>
                <span className="font-bold text-pharma-700">
                  {lead.engagement_score !== null ? `${lead.engagement_score.toFixed(1)} / 100` : '—'}
                </span>
              </div>
            </div>

            <div className="space-y-1.5">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                Duplicate &amp; Data Quality
              </div>
              {isDuplicate ? (
                <div className="rounded-lg bg-rose-50 border border-rose-200 p-2.5 text-rose-800 space-y-1">
                  <div className="font-bold flex items-center gap-1.5">
                    <AlertIcon className="w-4 h-4 text-rose-600" />
                    Duplicate Detected (
                    {duplicateResult ? formatPercent(duplicateResult.confidence) : 'Linked'})
                  </div>
                  {duplicateResult?.matching_reasons.map((r, i) => (
                    <div key={i} className="text-[11px]">
                      • {r}
                    </div>
                  ))}
                </div>
              ) : (
                <div className="rounded-lg bg-emerald-50 border border-emerald-200 p-2.5 text-emerald-800 font-semibold flex items-center gap-1.5">
                  <CheckCircleIcon className="w-4 h-4 text-emerald-600" />
                  Unique Lead (No Duplicates)
                </div>
              )}
              <div className="text-[11px] text-slate-500">
                Source: {formatLabel(lead.source)} • Updated {formatDate(lead.updated_at)}
              </div>
              <div className="flex flex-wrap gap-1.5 pt-1">
                <Badge variant={lead.consent_marketing ? 'emerald' : 'rose'}>
                  {lead.consent_marketing ? 'Marketing Consent: Yes' : 'Marketing Consent: No'}
                </Badge>
                <Badge variant={lead.consent_data_processing ? 'emerald' : 'amber'}>
                  {lead.consent_data_processing ? 'Data Consent: Yes' : 'Data Consent: No'}
                </Badge>
              </div>
            </div>
          </div>
        </Card>

        {/* Row 1: AI Lead Score | Conversion Probability | Next Best Action */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Section 1: AI Lead Score */}
          <Card
            title="AI Lead Score"
            subtitle={scoreData ? `Model: ${scoreData.model_name}` : 'XGBoost Qualification Tier'}
            action={<TierBadge tier={displayQual} />}
          >
            <div className="space-y-4">
              <ScoreGauge
                value={displayScore}
                max={100}
                label={`Qualification: ${displayQual}`}
                sublabel={
                  scoreData
                    ? `Confidence: ${formatPercent(scoreData.model_confidence)}`
                    : 'Run AI Analysis to refresh live score'
                }
                colorClass={
                  displayQual === 'HIGH'
                    ? 'text-emerald-600'
                    : displayQual === 'MEDIUM'
                      ? 'text-amber-500'
                      : 'text-rose-500'
                }
              />
              {scoreData?.summary && (
                <p className="text-xs text-slate-600 bg-slate-50 p-3 rounded-lg border border-slate-100">
                  {scoreData.summary}
                </p>
              )}
            </div>
          </Card>

          {/* Section 2: Conversion Probability */}
          <Card
            title="Conversion Probability"
            subtitle={
              conversionData
                ? `Model: ${conversionData.model_name}`
                : 'Calibrated Win Likelihood'
            }
            action={<RiskBadge risk={displayRisk} />}
          >
            <div className="space-y-4">
              <ScoreGauge
                value={
                  displayConvProb !== null && displayConvProb !== undefined
                    ? displayConvProb * 100
                    : null
                }
                max={100}
                label="Predicted Conversion %"
                sublabel={`Risk Assessment: ${displayRisk}`}
                colorClass={
                  displayRisk === 'LOW'
                    ? 'text-emerald-600'
                    : displayRisk === 'MEDIUM'
                      ? 'text-amber-500'
                      : 'text-rose-500'
                }
              />
              <div className="text-xs text-slate-500">
                Calibrated probability combining engagement velocity, therapeutic fit, and historical win patterns.
              </div>
            </div>
          </Card>

          {/* Section 6: Next Best Action */}
          <Card
            variant="ai"
            title="Next Best Action"
            subtitle="AI-recommended commercial engagement step"
            action={
              nextAction ? (
                <Badge variant="blue">{nextAction.action}</Badge>
              ) : (
                <Badge variant="slate">AI Copilot</Badge>
              )
            }
          >
            {nextAction ? (
              <div className="space-y-3 text-xs">
                <div className="flex flex-wrap gap-2">
                  <Badge variant="indigo">Channel: {nextAction.channel}</Badge>
                  <Badge variant="emerald">Timeline: {nextAction.timeline}</Badge>
                </div>
                <p className="text-slate-700 leading-relaxed bg-pharma-50/50 border border-pharma-100 rounded-lg p-3">
                  {nextAction.reasoning}
                </p>
              </div>
            ) : (
              <div className="space-y-3 text-xs text-slate-600">
                <p>
                  Click <strong>Run Full AI Analysis</strong> above or use the{' '}
                  <strong>Next Action</strong> tab in the AI Copilot below to generate a tailored
                  channel, timeline, and rationale.
                </p>
                <button
                  type="button"
                  onClick={async () => {
                    try {
                      setNextAction(await aiService.getNextAction(lead.id))
                    } catch (err) {
                      setError(extractApiError(err).message)
                    }
                  }}
                  className="rounded-lg bg-pharma-50 hover:bg-pharma-100 text-pharma-700 px-3 py-1.5 font-semibold"
                >
                  Generate Next Best Action
                </button>
              </div>
            )}
          </Card>
        </div>

        {/* Row 2: Section 3 (Why This Lead? SHAP) + Section 7 (Opportunity Value) */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <Card
            className="lg:col-span-2"
            title="Why This Lead? (SHAP Explainability)"
            subtitle="Green bars push qualification/conversion up; red bars pull it down"
          >
            <div className="space-y-4">
              <ShapChart items={shapItems} />
              {shapItems.length > 0 && (
                <div className="flex flex-wrap gap-2 pt-2 border-t border-slate-100">
                  {shapItems.slice(0, 6).map((f, idx) => (
                    <span
                      key={idx}
                      className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-[11px] font-medium border ${
                        f.impact >= 0
                          ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                          : 'bg-rose-50 border-rose-200 text-rose-800'
                      }`}
                    >
                      <span>{f.label}:</span>
                      <strong>
                        {f.value !== undefined && f.value !== null ? String(f.value) : '—'}
                      </strong>
                      <span>
                        ({f.impact >= 0 ? '+' : ''}
                        {f.impact.toFixed(2)})
                      </span>
                    </span>
                  ))}
                </div>
              )}
            </div>
          </Card>

          {/* Section 7: Opportunity Value */}
          <Card
            title="Opportunity Value"
            subtitle="Estimated deal size & active pipeline opportunities"
            action={
              lead.assigned_representative_id ? (
                <button
                  type="button"
                  onClick={() => setShowCreateOpp(true)}
                  className="inline-flex items-center gap-1 rounded-lg bg-pharma-600 hover:bg-pharma-700 px-2.5 py-1.5 text-[11px] font-semibold text-white"
                >
                  <PlusIcon className="w-3.5 h-3.5" />
                  Convert
                </button>
              ) : undefined
            }
          >
            <div className="space-y-4 text-xs">
              <div className="rounded-xl bg-slate-50 border border-slate-200 p-4">
                <div className="text-slate-500 font-medium">Estimated Lead Value</div>
                <div className="text-2xl font-bold text-slate-900 mt-1">
                  {formatCurrency(lead.estimated_value)}
                </div>
              </div>

              {opportunities.length === 0 ? (
                <p className="text-slate-500">
                  No formal opportunities created from this lead yet.
                  {!lead.assigned_representative_id &&
                    ' Assign a representative first to convert this lead.'}
                </p>
              ) : (
                <div className="space-y-2">
                  <div className="font-semibold text-slate-700">Linked Opportunities</div>
                  {opportunities.map((opp) => (
                    <div
                      key={opp.id}
                      className="rounded-lg border border-slate-200 p-3 flex items-center justify-between gap-2"
                    >
                      <div className="min-w-0">
                        <div className="font-semibold text-slate-900 truncate">{opp.title}</div>
                        <div className="mt-1 flex items-center gap-2">
                          <StageBadge stage={opp.stage} />
                          <span className="text-slate-500">
                            {formatPercent(opp.probability)} win
                          </span>
                        </div>
                      </div>
                      <div className="font-bold text-slate-900 shrink-0">
                        {formatCurrency(opp.value)}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </Card>
        </div>

        {/* Row 3: Section 4 (Recommended Representative) + Section 5 (Why This Representative?) */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card
            title="Recommended Representative"
            subtitle="AI-ranked territory, specialty, and capacity matching"
            action={
              lead.assigned_representative_summary ? (
                <Badge variant="emerald">
                  Assigned: {lead.assigned_representative_summary.full_name}
                </Badge>
              ) : (
                <Badge variant="amber">Unassigned</Badge>
              )
            }
          >
            <div className="space-y-3 text-xs">
              {isManagerOrAdmin && (
                <label className="flex items-center gap-2 text-[11px] text-slate-600">
                  <input
                    type="checkbox"
                    checked={overrideUnavailable}
                    onChange={(e) => setOverrideUnavailable(e.target.checked)}
                    className="rounded border-slate-300"
                  />
                  Allow manager override for unavailable representatives
                </label>
              )}

              {recommendations.length === 0 ? (
                <EmptyState
                  title="No recommendations loaded"
                  description="Click Run Full AI Analysis to rank suitable sales representatives."
                />
              ) : (
                <div className="space-y-2.5">
                  {recommendations.map((rec, idx) => {
                    const isAssigned = lead.assigned_representative_id === rec.representative_id
                    return (
                      <div
                        key={rec.representative_id}
                        className={`rounded-xl border p-3.5 flex items-center justify-between gap-3 ${
                          isAssigned
                            ? 'border-emerald-300 bg-emerald-50/50'
                            : 'border-slate-200 bg-white'
                        }`}
                      >
                        <div>
                          <div className="flex items-center gap-2">
                            <span className="font-bold text-slate-900">
                              #{idx + 1} {rec.representative_name}
                            </span>
                            <Badge variant={rec.match_score >= 75 ? 'emerald' : 'blue'}>
                              {rec.match_score}% Match
                            </Badge>
                          </div>
                          <div className="text-[11px] text-slate-500 mt-0.5">
                            Territory: {rec.territory_name ?? 'Global'}
                          </div>
                        </div>
                        <button
                          type="button"
                          disabled={isAssigned || assigningId === rec.representative_id}
                          onClick={() => handleAssignRep(rec.representative_id)}
                          className={`rounded-lg px-3 py-1.5 font-semibold transition ${
                            isAssigned
                              ? 'bg-emerald-100 text-emerald-800 cursor-default'
                              : 'bg-pharma-600 hover:bg-pharma-700 text-white disabled:opacity-50'
                          }`}
                        >
                          {isAssigned
                            ? 'Assigned'
                            : assigningId === rec.representative_id
                              ? 'Assigning…'
                              : 'Assign'}
                        </button>
                      </div>
                    )
                  })}
                </div>
              )}
            </div>
          </Card>

          {/* Section 5: Why This Representative? */}
          <Card
            title="Why This Representative?"
            subtitle="7-dimension explainable assignment score breakdown"
          >
            {breakdownChartData.length === 0 ? (
              <EmptyState
                title="No match breakdown available"
                description="Representative match factors will appear once recommendations are computed."
              />
            ) : (
              <div className="space-y-4">
                <div className="h-48">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={breakdownChartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#EAEAE6" />
                      <XAxis dataKey="metric" tick={{ fontSize: 10, fill: '#73736E' }} />
                      <YAxis domain={[0, 100]} tick={{ fontSize: 10, fill: '#73736E' }} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#141413',
                          border: 'none',
                          borderRadius: '12px',
                          color: '#FFFFFF',
                          fontSize: '12px',
                        }}
                        formatter={(v: number) => `${v}%`}
                      />
                      <Bar dataKey="score" name="Match %" fill="#F95738" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
                {activeReasons.length > 0 && (
                  <div className="space-y-1 text-xs border-t border-slate-100 pt-3">
                    <div className="font-semibold text-slate-800">Assignment Rationale</div>
                    <ul className="list-disc pl-4 space-y-1 text-slate-600">
                      {activeReasons.map((reason, i) => (
                        <li key={i}>{reason}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}
          </Card>
        </div>

        {/* Row 4: Section 8 (Interaction Timeline) + Section 9 (AI Sales Copilot) */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card
            title={`Interaction Timeline (${interactions.length})`}
            subtitle="Chronological touchpoints, sentiment, and outcomes"
            action={
              <button
                type="button"
                onClick={() => setShowLogInteraction(true)}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 px-2.5 py-1.5 text-xs font-semibold text-slate-700"
              >
                <PlusIcon className="w-3.5 h-3.5" />
                Log Interaction
              </button>
            }
          >
            {interactions.length === 0 ? (
              <EmptyState
                title="No interactions logged"
                description="Log calls, emails, or demos to enrich AI scoring and Copilot context."
              />
            ) : (
              <div className="space-y-3 max-h-96 overflow-y-auto pr-1">
                {interactions.map((item) => (
                  <div
                    key={item.id}
                    className="rounded-xl border border-slate-200 p-3.5 text-xs space-y-1.5 bg-slate-50/50"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-1.5">
                        <Badge variant="blue">{formatLabel(item.interaction_type)}</Badge>
                        <Badge variant="slate">{formatLabel(item.direction)}</Badge>
                        {item.sentiment_score !== null && (
                          <Badge
                            variant={
                              item.sentiment_score >= 0.2
                                ? 'emerald'
                                : item.sentiment_score <= -0.2
                                  ? 'rose'
                                  : 'slate'
                            }
                          >
                            Sentiment: {item.sentiment_score.toFixed(2)}
                          </Badge>
                        )}
                      </div>
                      <span className="text-[11px] text-slate-400">
                        {formatDateTime(item.occurred_at)}
                      </span>
                    </div>
                    {item.subject && (
                      <div className="font-semibold text-slate-900">{item.subject}</div>
                    )}
                    {item.content && <p className="text-slate-600">{item.content}</p>}
                    {item.outcome && (
                      <div className="text-[11px] text-emerald-700 font-medium">
                        Outcome: {item.outcome}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </Card>

          <Card
            variant="ai"
            title="AI Sales Copilot"
            subtitle={`Lead-scoped GenAI assistant for ${leadFullName}`}
          >
            <LeadCopilotPanel leadId={lead.id} leadName={leadFullName} />
          </Card>
        </div>
      </div>

      {/* Log Interaction Modal */}
      <Modal
        isOpen={showLogInteraction}
        onClose={() => setShowLogInteraction(false)}
        title="Log Lead Interaction"
      >
        <form onSubmit={handleLogInteraction} className="space-y-4 text-xs">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Type</label>
              <select
                value={interactionForm.interaction_type}
                onChange={(e) =>
                  setInteractionForm({
                    ...interactionForm,
                    interaction_type: e.target.value as InteractionType,
                  })
                }
                className="w-full rounded-lg border border-slate-300 px-3 py-2 bg-white"
              >
                {(['call', 'email', 'meeting', 'demo', 'webinar', 'note'] as InteractionType[]).map(
                  (t) => (
                    <option key={t} value={t}>
                      {formatLabel(t)}
                    </option>
                  )
                )}
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Direction</label>
              <select
                value={interactionForm.direction}
                onChange={(e) =>
                  setInteractionForm({
                    ...interactionForm,
                    direction: e.target.value as InteractionDirection,
                  })
                }
                className="w-full rounded-lg border border-slate-300 px-3 py-2 bg-white"
              >
                <option value="outbound">Outbound</option>
                <option value="inbound">Inbound</option>
              </select>
            </div>
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Subject</label>
            <input
              required
              value={interactionForm.subject}
              onChange={(e) => setInteractionForm({ ...interactionForm, subject: e.target.value })}
              placeholder="Discovery call on Phase III biomarker assay"
              className="w-full rounded-lg border border-slate-300 px-3 py-2"
            />
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Notes / Summary</label>
            <textarea
              rows={3}
              value={interactionForm.content}
              onChange={(e) => setInteractionForm({ ...interactionForm, content: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2"
            />
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Outcome</label>
            <input
              value={interactionForm.outcome}
              onChange={(e) => setInteractionForm({ ...interactionForm, outcome: e.target.value })}
              placeholder="Requested technical dossier"
              className="w-full rounded-lg border border-slate-300 px-3 py-2"
            />
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setShowLogInteraction(false)}
              className="rounded-lg border border-slate-200 px-4 py-2 font-semibold text-slate-700"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={savingInteraction}
              className="rounded-lg bg-pharma-600 px-4 py-2 font-semibold text-white disabled:opacity-50"
            >
              {savingInteraction ? 'Saving…' : 'Save Interaction'}
            </button>
          </div>
        </form>
      </Modal>

      {/* Convert to Opportunity Modal */}
      <Modal
        isOpen={showCreateOpp}
        onClose={() => setShowCreateOpp(false)}
        title="Convert Lead to Opportunity"
      >
        <form onSubmit={handleCreateOpp} className="space-y-4 text-xs">
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Opportunity Title *</label>
            <input
              required
              value={oppForm.title}
              onChange={(e) => setOppForm({ ...oppForm, title: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2"
            />
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Stage</label>
              <select
                value={oppForm.stage}
                onChange={(e) =>
                  setOppForm({ ...oppForm, stage: e.target.value as OpportunityStage })
                }
                className="w-full rounded-lg border border-slate-300 px-3 py-2 bg-white"
              >
                {(
                  [
                    'qualification',
                    'needs_analysis',
                    'proposal',
                    'negotiation',
                  ] as OpportunityStage[]
                ).map((s) => (
                  <option key={s} value={s}>
                    {formatLabel(s)}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Value ($)</label>
              <input
                type="number"
                min={0}
                value={oppForm.value}
                onChange={(e) => setOppForm({ ...oppForm, value: Number(e.target.value) })}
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
                value={oppForm.probability}
                onChange={(e) => setOppForm({ ...oppForm, probability: Number(e.target.value) })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2"
              />
            </div>
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Notes</label>
            <textarea
              rows={2}
              value={oppForm.notes}
              onChange={(e) => setOppForm({ ...oppForm, notes: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2"
            />
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setShowCreateOpp(false)}
              className="rounded-lg border border-slate-200 px-4 py-2 font-semibold text-slate-700"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={savingOpp}
              className="rounded-lg bg-pharma-600 px-4 py-2 font-semibold text-white disabled:opacity-50"
            >
              {savingOpp ? 'Creating…' : 'Create Opportunity'}
            </button>
          </div>
        </form>
      </Modal>
    </AppLayout>
  )
}
