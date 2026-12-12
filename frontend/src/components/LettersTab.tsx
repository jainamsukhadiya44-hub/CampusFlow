import { useState } from 'react'
import { FileText, Copy, Printer, Download, CheckCircle, Loader2 } from 'lucide-react'
import { useAppState } from '../hooks/useAppState'
import { generateLetter } from '../api/client'

const LETTER_TYPES = [
  { value: 'hackathon_od', label: 'Hackathon / OD Leave' },
  { value: 'medical_leave', label: 'Medical Leave' },
  { value: 'bonafide', label: 'Bonafide Certificate' },
  { value: 'fee_extension', label: 'Fee / Submission Extension' },
]

export default function LettersTab() {
  const { state, dispatch } = useAppState()
  const [letterType, setLetterType] = useState('hackathon_od')
  const [eventName, setEventName] = useState('')
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')
  const [reason, setReason] = useState('')
  const [loading, setLoading] = useState(false)
  const [copied, setCopied] = useState(false)

  const draft = state.letterDraft

  async function generate() {
    setLoading(true)
    try {
      const result = await generateLetter({
        letter_type: letterType,
        student_name: state.profile.name,
        enrollment_no: state.profile.enrollment_no,
        branch: state.profile.branch,
        semester: state.profile.semester,
        event_name: eventName,
        start_date: startDate,
        end_date: endDate,
        reason,
        target_percentage: state.profile.target_attendance,
      })
      dispatch({ type: 'SET_LETTER', payload: { draft: result.letter_text, type: letterType } })
    } catch (e) {
      console.error('Letter generation failed:', e)
    } finally {
      setLoading(false)
    }
  }

  async function copyToClipboard() {
    if (!draft) return
    try {
      await navigator.clipboard.writeText(draft)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch {}
  }

  function handlePrint() {
    if (!draft) return
    const w = window.open('', '_blank')
    if (!w) return
    w.document.write(`<html><head><title>Letter</title><style>body{font-family:monospace;white-space:pre-wrap;padding:40px;font-size:13px;line-height:1.6}</style></head><body>${draft.replace(/</g,'&lt;').replace(/>/g,'&gt;')}</body></html>`)
    w.document.close()
    w.print()
  }

  function download() {
    if (!draft) return
    const blob = new Blob([draft], { type: 'text/plain' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${letterType}_letter_${state.profile.name.replace(/\s+/g, '_')}.txt`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="flex flex-col h-full overflow-hidden gap-3">
      {/* Letter type selector */}
      <div className="flex-shrink-0">
        <label className="text-xs text-slate-400 mb-1 block">Letter Type</label>
        <div className="grid grid-cols-2 gap-1.5">
          {LETTER_TYPES.map(t => (
            <button
              key={t.value}
              onClick={() => setLetterType(t.value)}
              className={`text-xs py-1.5 px-2 rounded-md border transition-colors text-left ${
                letterType === t.value
                  ? 'bg-indigo-600 border-indigo-500 text-white'
                  : 'bg-slate-800 border-slate-700 text-slate-300 hover:border-indigo-500/50'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
      </div>

      {/* Conditional fields */}
      <div className="flex-shrink-0 space-y-2">
        {letterType === 'hackathon_od' && (
          <input
            className="w-full bg-slate-700/60 border border-slate-600 rounded-md px-2.5 py-1.5 text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
            placeholder="Event name (e.g., AWS Build-On Hackathon)"
            value={eventName}
            onChange={e => setEventName(e.target.value)}
          />
        )}
        {(letterType !== 'bonafide') && (
          <div className="grid grid-cols-2 gap-1.5">
            <div>
              <label className="text-xs text-slate-500 block mb-0.5">Start Date</label>
              <input
                type="date"
                className="w-full bg-slate-700/60 border border-slate-600 rounded-md px-2 py-1 text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                value={startDate}
                onChange={e => setStartDate(e.target.value)}
              />
            </div>
            <div>
              <label className="text-xs text-slate-500 block mb-0.5">End Date</label>
              <input
                type="date"
                className="w-full bg-slate-700/60 border border-slate-600 rounded-md px-2 py-1 text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                value={endDate}
                onChange={e => setEndDate(e.target.value)}
              />
            </div>
          </div>
        )}
        <textarea
          className="w-full bg-slate-700/60 border border-slate-600 rounded-md px-2.5 py-1.5 text-xs text-slate-100 focus:outline-none focus:border-indigo-500 resize-none"
          rows={2}
          placeholder="Additional reason or details (optional)"
          value={reason}
          onChange={e => setReason(e.target.value)}
        />
      </div>

      {/* Generate button */}
      <button
        onClick={generate}
        disabled={loading}
        className="flex items-center justify-center gap-2 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:bg-indigo-800 text-white text-sm font-medium rounded-lg transition-colors flex-shrink-0"
      >
        {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <FileText className="w-4 h-4" />}
        {loading ? 'Drafting…' : 'Generate Letter'}
      </button>

      {/* Letter preview */}
      {draft && (
        <div className="flex-1 flex flex-col overflow-hidden">
          {/* Action buttons */}
          <div className="flex gap-2 mb-2 flex-shrink-0">
            <button
              onClick={copyToClipboard}
              className="flex items-center gap-1 px-2.5 py-1.5 bg-slate-700 hover:bg-slate-600 text-slate-200 text-xs rounded-md transition-colors flex-1 justify-center"
            >
              {copied ? <CheckCircle className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
              {copied ? 'Copied!' : 'Copy'}
            </button>
            <button
              onClick={handlePrint}
              className="flex items-center gap-1 px-2.5 py-1.5 bg-slate-700 hover:bg-slate-600 text-slate-200 text-xs rounded-md transition-colors flex-1 justify-center"
            >
              <Printer className="w-3.5 h-3.5" />
              Print
            </button>
            <button
              onClick={download}
              className="flex items-center gap-1 px-2.5 py-1.5 bg-slate-700 hover:bg-slate-600 text-slate-200 text-xs rounded-md transition-colors flex-1 justify-center"
            >
              <Download className="w-3.5 h-3.5" />
              .txt
            </button>
          </div>

          {/* Letter text */}
          <div className="flex-1 overflow-y-auto bg-slate-900/60 border border-slate-700/50 rounded-lg p-3">
            <pre className="text-xs text-slate-300 whitespace-pre-wrap font-mono leading-relaxed">
              {draft}
            </pre>
          </div>
        </div>
      )}

      {!draft && (
        <div className="flex-1 flex items-center justify-center">
          <div className="text-center">
            <FileText className="w-8 h-8 text-slate-600 mx-auto mb-2" />
            <p className="text-xs text-slate-500">Select a type and generate your letter</p>
            <p className="text-xs text-slate-600 mt-1">Or ask the agent: "Draft my OD letter"</p>
          </div>
        </div>
      )}
    </div>
  )
}
