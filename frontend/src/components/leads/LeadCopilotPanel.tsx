import React, { useState } from 'react'
import { aiService } from '../../services/aiService'
import { extractApiError } from '../../services/apiClient'
import type {
  FollowUpEmailResponse,
  LeadSummaryResponse,
  MeetingBriefResponse,
  NextActionResponse,
} from '../../types/api'
import { SendIcon, SparklesIcon } from '../Icons'
import { Badge } from '../ui/Badge'
import { ErrorBanner, LoadingSpinner } from '../ui/StateViews'

type CopilotTab = 'chat' | 'summary' | 'next-action' | 'follow-up' | 'meeting-brief'

interface ChatMessage {
  role: 'user' | 'assistant'
  text: string
}

export function LeadCopilotPanel({
  leadId,
  leadName,
}: {
  leadId: string
  leadName: string
}) {
  const [activeTab, setActiveTab] = useState<CopilotTab>('chat')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: 'assistant',
      text: `Hi! I'm your PharmaLead AI Copilot for ${leadName}. Ask me anything about their clinical fit, objections, or next steps.`,
    },
  ])
  const [question, setQuestion] = useState('')

  const [summary, setSummary] = useState<LeadSummaryResponse | null>(null)
  const [nextAction, setNextAction] = useState<NextActionResponse | null>(null)
  const [emailContext, setEmailContext] = useState('')
  const [followUp, setFollowUp] = useState<FollowUpEmailResponse | null>(null)
  const [meetingBrief, setMeetingBrief] = useState<MeetingBriefResponse | null>(null)
  const [copied, setCopied] = useState(false)

  const handleChat = async (e: React.FormEvent) => {
    e.preventDefault()
    const q = question.trim()
    if (!q || loading) return
    setMessages((prev) => [...prev, { role: 'user', text: q }])
    setQuestion('')
    setLoading(true)
    setError(null)
    try {
      const res = await aiService.chat(leadId, q)
      setMessages((prev) => [...prev, { role: 'assistant', text: res.answer }])
    } catch (err) {
      setError(extractApiError(err).message)
    } finally {
      setLoading(false)
    }
  }

  const runAction = async (tab: CopilotTab) => {
    setActiveTab(tab)
    setError(null)
    if (tab === 'summary' && !summary) {
      setLoading(true)
      try {
        setSummary(await aiService.getLeadSummary(leadId))
      } catch (err) {
        setError(extractApiError(err).message)
      } finally {
        setLoading(false)
      }
    } else if (tab === 'next-action' && !nextAction) {
      setLoading(true)
      try {
        setNextAction(await aiService.getNextAction(leadId))
      } catch (err) {
        setError(extractApiError(err).message)
      } finally {
        setLoading(false)
      }
    } else if (tab === 'meeting-brief' && !meetingBrief) {
      setLoading(true)
      try {
        setMeetingBrief(await aiService.getMeetingBrief(leadId))
      } catch (err) {
        setError(extractApiError(err).message)
      } finally {
        setLoading(false)
      }
    }
  }

  const handleDraftEmail = async () => {
    setLoading(true)
    setError(null)
    try {
      setFollowUp(await aiService.draftFollowUp(leadId, emailContext || undefined))
    } catch (err) {
      setError(extractApiError(err).message)
    } finally {
      setLoading(false)
    }
  }

  const copyEmail = () => {
    if (!followUp) return
    navigator.clipboard.writeText(`Subject: ${followUp.subject}\n\n${followUp.body}`)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const tabs: Array<{ id: CopilotTab; label: string }> = [
    { id: 'chat', label: 'Ask Copilot' },
    { id: 'summary', label: 'Summary' },
    { id: 'next-action', label: 'Next Action' },
    { id: 'follow-up', label: 'Follow-Up Email' },
    { id: 'meeting-brief', label: 'Meeting Brief' },
  ]

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-1.5 border-b border-slate-200 pb-3">
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => runAction(t.id)}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
              activeTab === t.id
                ? 'bg-pharma-600 text-white shadow-sm'
                : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {error && <ErrorBanner message={error} />}

      {activeTab === 'chat' && (
        <div className="space-y-3">
          <div className="h-64 overflow-y-auto rounded-xl border border-slate-200 bg-slate-50 p-3 space-y-3">
            {messages.map((m, idx) => (
              <div
                key={idx}
                className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-[85%] rounded-xl px-3.5 py-2.5 text-xs leading-relaxed whitespace-pre-wrap ${
                    m.role === 'user'
                      ? 'bg-pharma-600 text-white'
                      : 'bg-white border border-slate-200 text-slate-800 shadow-sm'
                  }`}
                >
                  {m.text}
                </div>
              </div>
            ))}
            {loading && (
              <div className="text-xs text-slate-400 italic flex items-center gap-1.5">
                <SparklesIcon className="w-3.5 h-3.5 animate-pulse text-pharma-600" />
                Copilot is thinking…
              </div>
            )}
          </div>
          <form onSubmit={handleChat} className="flex gap-2">
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder={`Ask about ${leadName} (e.g., "What objections should I prepare for?")`}
              className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-xs focus:border-pharma-500 focus:outline-none focus:ring-1 focus:ring-pharma-500"
            />
            <button
              type="submit"
              disabled={loading || !question.trim()}
              className="inline-flex items-center gap-1.5 rounded-lg bg-pharma-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-pharma-700 disabled:opacity-50"
            >
              <SendIcon className="w-3.5 h-3.5" />
              Send
            </button>
          </form>
        </div>
      )}

      {activeTab === 'summary' && (
        <div>
          {loading ? (
            <LoadingSpinner label="Generating executive summary…" />
          ) : summary ? (
            <div className="space-y-3 text-xs">
              <p className="text-slate-700 leading-relaxed bg-slate-50 p-3.5 rounded-xl border border-slate-200">
                {summary.summary}
              </p>
              {summary.risks.length > 0 && (
                <div>
                  <div className="font-semibold text-slate-800 mb-1.5">Identified Risks</div>
                  <ul className="list-disc pl-5 space-y-1 text-rose-700">
                    {summary.risks.map((r, i) => (
                      <li key={i}>{r}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          ) : null}
        </div>
      )}

      {activeTab === 'next-action' && (
        <div>
          {loading ? (
            <LoadingSpinner label="Computing next best action…" />
          ) : nextAction ? (
            <div className="rounded-xl border border-pharma-200 bg-pharma-50/50 p-4 space-y-2.5 text-xs">
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant="blue">{nextAction.action}</Badge>
                <Badge variant="indigo">Channel: {nextAction.channel}</Badge>
                <Badge variant="emerald">Timeline: {nextAction.timeline}</Badge>
              </div>
              <p className="text-slate-700 leading-relaxed">{nextAction.reasoning}</p>
            </div>
          ) : null}
        </div>
      )}

      {activeTab === 'follow-up' && (
        <div className="space-y-3 text-xs">
          <div className="flex flex-col sm:flex-row gap-2">
            <input
              type="text"
              value={emailContext}
              onChange={(e) => setEmailContext(e.target.value)}
              placeholder="Optional context (e.g., met at BIO International, interested in Phase III assay)"
              className="flex-1 rounded-lg border border-slate-300 px-3 py-2 focus:border-pharma-500 focus:outline-none"
            />
            <button
              type="button"
              onClick={handleDraftEmail}
              disabled={loading}
              className="rounded-lg bg-pharma-600 px-4 py-2 font-semibold text-white hover:bg-pharma-700 disabled:opacity-50"
            >
              {loading ? 'Drafting…' : 'Draft Follow-Up'}
            </button>
          </div>
          {followUp && (
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-2">
              <div className="flex items-center justify-between gap-2">
                <div className="font-semibold text-slate-900">Subject: {followUp.subject}</div>
                <button
                  type="button"
                  onClick={copyEmail}
                  className="text-pharma-600 font-semibold hover:underline"
                >
                  {copied ? 'Copied!' : 'Copy'}
                </button>
              </div>
              <pre className="whitespace-pre-wrap font-sans text-slate-700 leading-relaxed">
                {followUp.body}
              </pre>
            </div>
          )}
        </div>
      )}

      {activeTab === 'meeting-brief' && (
        <div>
          {loading ? (
            <LoadingSpinner label="Preparing meeting brief…" />
          ) : meetingBrief ? (
            <div className="space-y-3 text-xs">
              <div className="bg-slate-50 p-3.5 rounded-xl border border-slate-200">
                <div className="font-semibold text-slate-900 mb-1">Customer Background</div>
                <p className="text-slate-700 leading-relaxed">{meetingBrief.customer_background}</p>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div className="border border-slate-200 rounded-xl p-3">
                  <div className="font-semibold text-slate-900 mb-1.5">Discussion Points</div>
                  <ul className="list-disc pl-4 space-y-1 text-slate-700">
                    {meetingBrief.discussion_points.map((p, i) => (
                      <li key={i}>{p}</li>
                    ))}
                  </ul>
                </div>
                <div className="border border-slate-200 rounded-xl p-3">
                  <div className="font-semibold text-slate-900 mb-1.5">Discovery Questions</div>
                  <ul className="list-disc pl-4 space-y-1 text-slate-700">
                    {meetingBrief.questions_to_ask.map((q, i) => (
                      <li key={i}>{q}</li>
                    ))}
                  </ul>
                </div>
                <div className="border border-slate-200 rounded-xl p-3">
                  <div className="font-semibold text-slate-900 mb-1.5">Potential Objections</div>
                  <ul className="list-disc pl-4 space-y-1 text-rose-700">
                    {meetingBrief.potential_objections.map((o, i) => (
                      <li key={i}>{o}</li>
                    ))}
                  </ul>
                </div>
                <div className="border border-slate-200 rounded-xl p-3">
                  <div className="font-semibold text-slate-900 mb-1.5">Product Interest</div>
                  <ul className="list-disc pl-4 space-y-1 text-slate-700">
                    {meetingBrief.product_interest.map((p, i) => (
                      <li key={i}>{p}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          ) : null}
        </div>
      )}
    </div>
  )
}
