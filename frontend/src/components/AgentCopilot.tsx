import { useState, useRef, useEffect, KeyboardEvent } from 'react'
import { Send, Bot, User, ChevronDown, ChevronUp, Clock, Zap, Database, Cloud, HardDrive, Cpu } from 'lucide-react'
import { useAppState } from '../hooks/useAppState'
import { sendAgentMessage } from '../api/client'
import type { TraceStep } from '../api/client'
import { v4 as uuidv4 } from '../utils/uuid'

const QUICK_ACTIONS = [
  { label: '📄 Process syllabus & build study plan', prompt: 'Process the uploaded document, extract all deadlines, and build me a 2-week study roadmap' },
  { label: '🎯 Check my attendance health', prompt: 'Audit my attendance buffer for all subjects and tell me exactly how many classes I can safely miss' },
  { label: '⚡ 3-day hackathon impact + OD letter', prompt: 'I have a 3-day hackathon next week — check if my attendance allows it and draft my official OD leave letter' },
  { label: '📋 Draft bonafide certificate', prompt: 'Draft a bonafide certificate request letter for me' },
  { label: '📏 Explain attendance policy', prompt: 'Explain the attendance policy, OD leave rules, and what happens if I fall below 75%' },
]

const SERVICE_BADGE: Record<string, { icon: React.ComponentType<{ className?: string }>; color: string }> = {
  S3: { icon: HardDrive, color: 'bg-blue-500/20 text-blue-400 border-blue-500/30' },
  Textract: { icon: Cpu, color: 'bg-purple-500/20 text-purple-400 border-purple-500/30' },
  Bedrock: { icon: Zap, color: 'bg-orange-500/20 text-orange-400 border-orange-500/30' },
  DynamoDB: { icon: Database, color: 'bg-green-500/20 text-green-400 border-green-500/30' },
  System: { icon: Cloud, color: 'bg-slate-500/20 text-slate-400 border-slate-500/30' },
}

function TraceBadge({ service }: { service: string }) {
  const badge = SERVICE_BADGE[service] || SERVICE_BADGE.System
  const Icon = badge.icon
  return (
    <span className={`inline-flex items-center gap-1 text-xs px-1.5 py-0.5 rounded border font-medium ${badge.color}`}>
      <Icon className="w-3 h-3" />
      {service}
    </span>
  )
}

function TraceAccordion({ trace, totalMs }: { trace: TraceStep[]; totalMs: number }) {
  const [open, setOpen] = useState(false)
  if (!trace || trace.length === 0) return null

  return (
    <div className="mt-2 border border-slate-700/50 rounded-lg overflow-hidden">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center justify-between px-3 py-2 bg-slate-800/60 hover:bg-slate-800 transition-colors text-xs"
      >
        <span className="flex items-center gap-2 text-slate-400">
          <Zap className="w-3.5 h-3.5 text-orange-400" />
          <span className="font-medium text-slate-300">{trace.length} AWS Steps</span>
          <Clock className="w-3 h-3" />
          <span>{totalMs}ms total</span>
        </span>
        {open ? <ChevronUp className="w-3.5 h-3.5 text-slate-500" /> : <ChevronDown className="w-3.5 h-3.5 text-slate-500" />}
      </button>

      {open && (
        <div className="divide-y divide-slate-700/40">
          {trace.map((step, i) => (
            <div key={i} className="px-3 py-2 bg-slate-900/40 animate-fade-in">
              <div className="flex items-center gap-2 mb-1">
                <span className="text-xs text-slate-500 w-5 shrink-0">#{step.step}</span>
                <TraceBadge service={step.service} />
                <span className={`text-xs px-1 py-0.5 rounded ${step.status === 'error' ? 'text-red-400 bg-red-500/10' : 'text-emerald-400 bg-emerald-500/10'}`}>
                  {step.status === 'error' ? '✗' : '✓'}
                </span>
                <span className="text-xs text-slate-500 ml-auto">{step.latency_ms}ms</span>
              </div>
              <p className="text-xs font-medium text-slate-300 ml-7">{step.action}</p>
              <p className="text-xs text-slate-500 ml-7 mt-0.5">
                <span className="text-slate-600">In: </span>{step.input_summary}
              </p>
              <p className="text-xs text-slate-400 ml-7 mt-0.5">
                <span className="text-slate-600">Out: </span>{step.output_summary}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

function TypingIndicator() {
  return (
    <div className="flex items-start gap-2.5">
      <div className="w-7 h-7 rounded-full bg-indigo-600/30 border border-indigo-500/40 flex items-center justify-center shrink-0">
        <Bot className="w-3.5 h-3.5 text-indigo-400" />
      </div>
      <div className="bg-slate-800/80 border border-slate-700/50 rounded-2xl rounded-tl-sm px-3.5 py-2.5">
        <div className="flex gap-1 items-center">
          <div className="w-1.5 h-1.5 bg-indigo-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
          <div className="w-1.5 h-1.5 bg-indigo-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
          <div className="w-1.5 h-1.5 bg-indigo-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
        </div>
      </div>
    </div>
  )
}

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;')
}

function formatResponse(text: string): string {
  // Escape first to prevent XSS from LLM output, then apply safe markdown-to-HTML substitutions
  const escaped = escapeHtml(text)
  return escaped
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/`(.+?)`/g, '<code>$1</code>')
    .replace(/\n/g, '<br/>')
}

export default function AgentCopilot() {
  const { state, dispatch } = useAppState()
  const [input, setInput] = useState('')
  const bottomRef = useRef<HTMLDivElement>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [state.messages, state.isAgentLoading])

  async function sendMessage(text: string) {
    if (!text.trim() || state.isAgentLoading) return
    setInput('')

    const userMsg = {
      id: uuidv4(),
      role: 'user' as const,
      content: text,
      trace: [],
      total_latency_ms: 0,
      model_used: '',
      iterations: 0,
      timestamp: new Date().toISOString(),
    }
    dispatch({ type: 'ADD_MESSAGE', payload: userMsg })
    dispatch({ type: 'SET_AGENT_LOADING', payload: true })

    // Build history for Bedrock (last 6 messages, alternating roles)
    const recentHistory = state.messages.slice(-6).map(m => ({
      role: m.role,
      content: [{ type: 'text', text: m.content }],
    }))

    try {
      const resp = await sendAgentMessage(
        text,
        state.documentText,
        state.profile,
        recentHistory,
        state.userId,
      )

      const assistantMsg = {
        id: uuidv4(),
        role: 'assistant' as const,
        content: resp.response,
        trace: resp.trace,
        total_latency_ms: resp.total_latency_ms,
        model_used: resp.model_used,
        iterations: resp.iterations,
        timestamp: new Date().toISOString(),
      }
      dispatch({ type: 'ADD_MESSAGE', payload: assistantMsg })

      // Auto-update workspace panels when agent creates data
      if (resp.tasks_updated) {
        dispatch({ type: 'SET_HIGHLIGHTS', payload: { tasks: true } })
        dispatch({ type: 'SET_ACTIVE_TAB', payload: 'deadlines' })
      }
      if (resp.letter_draft) {
        dispatch({ type: 'SET_LETTER', payload: { draft: resp.letter_draft, type: 'hackathon_od' } })
        dispatch({ type: 'SET_HIGHLIGHTS', payload: { letter: true } })
        setTimeout(() => dispatch({ type: 'SET_ACTIVE_TAB', payload: 'letters' }), 1500)
      }
      if (resp.attendance_report) {
        dispatch({ type: 'SET_ATTENDANCE_REPORT', payload: resp.attendance_report })
        dispatch({ type: 'SET_HIGHLIGHTS', payload: { attendance: true } })
      }
    } catch (e) {
      const errMsg = {
        id: uuidv4(),
        role: 'assistant' as const,
        content: `I encountered an error: ${e instanceof Error ? e.message : 'Unknown error'}. Make sure the backend is running on port 8000.`,
        trace: [],
        total_latency_ms: 0,
        model_used: '',
        iterations: 0,
        timestamp: new Date().toISOString(),
      }
      dispatch({ type: 'ADD_MESSAGE', payload: errMsg })
    } finally {
      dispatch({ type: 'SET_AGENT_LOADING', payload: false })
    }
  }

  function onKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      sendMessage(input)
    }
  }

  return (
    <div className="flex flex-col h-full overflow-hidden">
      {/* Header */}
      <div className="flex items-center gap-2 px-4 py-3 border-b border-slate-700/50 flex-shrink-0">
        <div className="w-7 h-7 rounded-full bg-indigo-600/30 border border-indigo-500/40 flex items-center justify-center">
          <Bot className="w-3.5 h-3.5 text-indigo-400" />
        </div>
        <div>
          <p className="text-sm font-semibold text-slate-200">CampusFlow Agent</p>
          <p className="text-xs text-slate-500">Powered by Amazon Bedrock · Nova Pro</p>
        </div>
        <div className={`ml-auto w-2 h-2 rounded-full ${state.isAgentLoading ? 'bg-indigo-400 animate-pulse' : 'bg-emerald-400'}`} />
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-4 space-y-4">
        {state.messages.length === 0 && (
          <div className="text-center py-8">
            <div className="w-12 h-12 rounded-full bg-indigo-600/20 border border-indigo-500/30 flex items-center justify-center mx-auto mb-3">
              <Bot className="w-6 h-6 text-indigo-400" />
            </div>
            <p className="text-sm font-semibold text-slate-300">Hello! I'm your CampusFlow Agent</p>
            <p className="text-xs text-slate-500 mt-1 max-w-xs mx-auto">
              I can process your syllabus, track deadlines, audit attendance, and draft official letters — all autonomously.
            </p>
          </div>
        )}

        {state.messages.map(msg => (
          <div
            key={msg.id}
            className={`flex items-start gap-2.5 animate-slide-up ${msg.role === 'user' ? 'flex-row-reverse' : ''}`}
          >
            <div className={`w-7 h-7 rounded-full flex items-center justify-center shrink-0 ${
              msg.role === 'user'
                ? 'bg-indigo-600/40 border border-indigo-500/50'
                : 'bg-slate-700 border border-slate-600'
            }`}>
              {msg.role === 'user'
                ? <User className="w-3.5 h-3.5 text-indigo-300" />
                : <Bot className="w-3.5 h-3.5 text-slate-300" />
              }
            </div>

            <div className={`max-w-[85%] ${msg.role === 'user' ? 'items-end' : 'items-start'} flex flex-col`}>
              <div className={`px-3.5 py-2.5 rounded-2xl text-sm leading-relaxed ${
                msg.role === 'user'
                  ? 'bg-indigo-600 text-white rounded-tr-sm'
                  : 'bg-slate-800/80 border border-slate-700/50 text-slate-200 rounded-tl-sm prose-dark'
              }`}>
                <span
                  dangerouslySetInnerHTML={{ __html: formatResponse(msg.content) }}
                />
              </div>

              {msg.role === 'assistant' && msg.trace && msg.trace.length > 0 && (
                <TraceAccordion trace={msg.trace} totalMs={msg.total_latency_ms} />
              )}

              <span className="text-xs text-slate-600 mt-1 px-1">
                {new Date(msg.timestamp).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' })}
                {msg.role === 'assistant' && msg.model_used && (
                  <span className="ml-1 text-indigo-600">· {msg.model_used.split(':')[0].split('.').slice(-1)[0]}</span>
                )}
              </span>
            </div>
          </div>
        ))}

        {state.isAgentLoading && <TypingIndicator />}
        <div ref={bottomRef} />
      </div>

      {/* Quick Actions */}
      {state.messages.length === 0 && (
        <div className="px-4 pb-2 flex-shrink-0">
          <p className="text-xs text-slate-500 mb-2 font-medium">Quick Actions</p>
          <div className="space-y-1.5">
            {QUICK_ACTIONS.map((qa, i) => (
              <button
                key={i}
                onClick={() => sendMessage(qa.prompt)}
                disabled={state.isAgentLoading}
                className="w-full text-left px-3 py-2 bg-slate-800/60 hover:bg-slate-700/60 border border-slate-700/50 hover:border-indigo-500/40 rounded-lg text-xs text-slate-300 hover:text-slate-100 transition-all duration-150"
              >
                {qa.label}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Input */}
      <div className="px-4 py-3 border-t border-slate-700/50 flex-shrink-0">
        <div className="flex gap-2 items-end">
          <textarea
            ref={textareaRef}
            className="flex-1 bg-slate-800/80 border border-slate-700/60 rounded-xl px-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500/60 resize-none max-h-32 min-h-[40px]"
            placeholder="Ask anything about your campus workflow…"
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={onKeyDown}
            rows={1}
            disabled={state.isAgentLoading}
          />
          <button
            onClick={() => sendMessage(input)}
            disabled={!input.trim() || state.isAgentLoading}
            className="w-9 h-9 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:bg-slate-700 disabled:text-slate-500 text-white flex items-center justify-center transition-colors shrink-0"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
        <p className="text-xs text-slate-600 mt-1.5">Enter to send · Shift+Enter for newline</p>
      </div>
    </div>
  )
}
