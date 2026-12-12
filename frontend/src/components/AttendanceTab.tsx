import { useState, useEffect } from 'react'
import { BarChart3, Zap, TrendingUp, AlertTriangle, CheckCircle, XCircle } from 'lucide-react'
import { useAppState } from '../hooks/useAppState'
import { simulateAttendance } from '../api/client'
import type { AttendanceReport } from '../api/client'

function StatusBadge({ status }: { status: string }) {
  if (status === 'SAFE') return (
    <span className="flex items-center gap-1 text-xs text-emerald-400 bg-emerald-500/10 border border-emerald-500/30 px-1.5 py-0.5 rounded-full font-medium">
      <CheckCircle className="w-3 h-3" /> Safe
    </span>
  )
  if (status === 'AT_RISK') return (
    <span className="flex items-center gap-1 text-xs text-amber-400 bg-amber-500/10 border border-amber-500/30 px-1.5 py-0.5 rounded-full font-medium">
      <AlertTriangle className="w-3 h-3" /> At Risk
    </span>
  )
  return (
    <span className="flex items-center gap-1 text-xs text-red-400 bg-red-500/10 border border-red-500/30 px-1.5 py-0.5 rounded-full font-medium">
      <XCircle className="w-3 h-3" /> Critical
    </span>
  )
}

export default function AttendanceTab() {
  const { state, dispatch } = useAppState()
  // Local report state — kept in sync with context so agent-driven updates are reflected immediately
  const [report, setReport] = useState<AttendanceReport | null>(state.attendanceReport)
  const [hackathonDays, setHackathonDays] = useState(0)
  const [loading, setLoading] = useState(false)

  // Sync whenever the agent updates attendanceReport in global state
  useEffect(() => {
    if (state.attendanceReport) {
      setReport(state.attendanceReport)
    }
  }, [state.attendanceReport])

  async function runSimulation() {
    setLoading(true)
    try {
      const result = await simulateAttendance(
        state.subjects,
        state.profile.target_attendance,
        hackathonDays,
        2,
      )
      setReport(result)
      dispatch({ type: 'SET_ATTENDANCE_REPORT', payload: result })
    } catch (e) {
      console.error('Attendance simulation failed:', e)
    } finally {
      setLoading(false)
    }
  }

  function updateSubject(index: number, field: 'attended' | 'total' | 'weekly', value: number) {
    dispatch({
      type: 'UPDATE_SUBJECT',
      payload: {
        index,
        subject: { ...state.subjects[index], [field]: Math.max(0, value) },
      },
    })
  }

  return (
    <div className="flex flex-col h-full overflow-hidden gap-3">
      {/* Subject Inputs */}
      <div className="flex-shrink-0">
        <p className="text-xs text-slate-500 mb-2 font-medium uppercase tracking-wider">Subject Attendance</p>
        <div className="space-y-2">
          {state.subjects.map((subj, i) => {
            const pct = subj.total > 0 ? (subj.attended / subj.total) * 100 : 0
            const isLow = pct < state.profile.target_attendance
            return (
              <div key={i} className="bg-slate-800/60 border border-slate-700/50 rounded-lg p-2.5">
                <div className="flex items-center justify-between mb-1.5">
                  <span className="text-xs font-medium text-slate-200 truncate">{subj.name}</span>
                  <span className={`text-xs font-bold ${isLow ? 'text-red-400' : 'text-emerald-400'}`}>
                    {pct.toFixed(0)}%
                  </span>
                </div>
                <div className="w-full h-1 bg-slate-700 rounded-full mb-2">
                  <div
                    className={`h-full rounded-full transition-all duration-300 ${isLow ? 'bg-red-500' : 'bg-emerald-500'}`}
                    style={{ width: `${Math.min(100, pct)}%` }}
                  />
                </div>
                <div className="flex items-center gap-2">
                  <label className="text-xs text-slate-400 w-16 shrink-0">Attended:</label>
                  <input
                    type="number"
                    min={0}
                    max={subj.total}
                    value={subj.attended}
                    onChange={e => updateSubject(i, 'attended', parseInt(e.target.value) || 0)}
                    className="w-14 bg-slate-700 border border-slate-600 rounded px-1.5 py-0.5 text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                  />
                  <label className="text-xs text-slate-400">Total:</label>
                  <input
                    type="number"
                    min={1}
                    value={subj.total}
                    onChange={e => updateSubject(i, 'total', parseInt(e.target.value) || 1)}
                    className="w-14 bg-slate-700 border border-slate-600 rounded px-1.5 py-0.5 text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                  />
                </div>
              </div>
            )
          })}
        </div>
      </div>

      {/* Hackathon Simulator */}
      <div className="flex-shrink-0 bg-indigo-500/5 border border-indigo-500/20 rounded-lg p-2.5">
        <div className="flex items-center gap-1.5 mb-2">
          <Zap className="w-3.5 h-3.5 text-indigo-400" />
          <span className="text-xs font-semibold text-indigo-300">Hackathon Impact Simulator</span>
        </div>
        <div className="flex items-center gap-2">
          <label className="text-xs text-slate-400">Days away:</label>
          <input
            type="range"
            min={0}
            max={7}
            value={hackathonDays}
            onChange={e => setHackathonDays(parseInt(e.target.value))}
            className="flex-1 h-1.5 accent-indigo-500"
          />
          <span className="text-xs font-bold text-indigo-400 w-6 text-center">{hackathonDays}</span>
        </div>
        {hackathonDays > 0 && (
          <p className="text-xs text-slate-400 mt-1">
            Missing {hackathonDays * 2} classes across subjects — run simulation to see impact
          </p>
        )}
      </div>

      {/* Run Button */}
      <button
        onClick={runSimulation}
        disabled={loading}
        className="flex items-center justify-center gap-2 py-2 px-4 bg-indigo-600 hover:bg-indigo-500 disabled:bg-indigo-800 text-white text-sm font-medium rounded-lg transition-colors flex-shrink-0"
      >
        <BarChart3 className="w-4 h-4" />
        {loading ? 'Calculating…' : 'Simulate Attendance'}
      </button>

      {/* Results */}
      {report && (
        <div className="flex-1 overflow-y-auto space-y-2">
          {/* Health Score */}
          <div className="bg-slate-800/60 border border-slate-700/50 rounded-lg p-3 text-center">
            <div className="text-3xl font-bold text-indigo-400">{report.health_score}</div>
            <div className="text-xs text-slate-400">Attendance Health Score</div>
            <div className="text-xs text-slate-300 mt-1 font-medium">{report.verdict}</div>
          </div>

          {/* Per-subject results */}
          {report.subjects.map((s, i) => (
            <div key={i} className="bg-slate-800/50 border border-slate-700/40 rounded-lg p-2.5">
              <div className="flex items-center justify-between mb-1">
                <span className="text-xs font-medium text-slate-200 truncate">{s.subject}</span>
                <StatusBadge status={s.status} />
              </div>
              <div className="grid grid-cols-3 gap-2 mt-1.5">
                <div className="text-center">
                  <div className="text-sm font-bold text-slate-100">{s.current_pct}%</div>
                  <div className="text-xs text-slate-500">Current</div>
                </div>
                <div className="text-center">
                  <div className={`text-sm font-bold ${s.safe_to_skip > 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                    {s.safe_to_skip}
                  </div>
                  <div className="text-xs text-slate-500">Can Skip</div>
                </div>
                <div className="text-center">
                  <div className={`text-sm font-bold ${s.must_attend > 0 ? 'text-amber-400' : 'text-emerald-400'}`}>
                    {s.must_attend}
                  </div>
                  <div className="text-xs text-slate-500">Must Attend</div>
                </div>
              </div>
              {s.hackathon_impact && (
                <div className={`mt-2 text-xs p-2 rounded ${s.hackathon_impact.safe_without_od ? 'bg-emerald-500/10 text-emerald-300' : 'bg-amber-500/10 text-amber-300'}`}>
                  <TrendingUp className="w-3 h-3 inline mr-1" />
                  {s.hackathon_impact.recommendation}
                  {' '}Without OD: <strong>{s.hackathon_impact.pct_without_od}%</strong>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
