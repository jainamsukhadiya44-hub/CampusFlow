import { useState } from 'react'
import { User, Edit3, Check, X } from 'lucide-react'
import { useAppState } from '../hooks/useAppState'

export default function StudentProfile() {
  const { state, dispatch } = useAppState()
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState(state.profile)

  function startEdit() {
    setDraft(state.profile)
    setEditing(true)
  }

  function save() {
    dispatch({ type: 'SET_PROFILE', payload: draft })
    setEditing(false)
  }

  function cancel() {
    setDraft(state.profile)
    setEditing(false)
  }

  const p = state.profile

  return (
    <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-3.5 mb-3">
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="w-9 h-9 rounded-full bg-indigo-600/30 border border-indigo-500/40 flex items-center justify-center shrink-0">
            <User className="w-4 h-4 text-indigo-400" />
          </div>
          {!editing ? (
            <div className="min-w-0">
              <p className="font-semibold text-slate-100 text-sm truncate">{p.name}</p>
              <p className="text-xs text-slate-400 truncate">
                {p.enrollment_no} · {p.branch.split(' ').slice(-2).join(' ')} · Sem {p.semester}
              </p>
              <p className="text-xs text-indigo-400 mt-0.5">
                Target: {p.target_attendance}% attendance
              </p>
            </div>
          ) : (
            <div className="flex flex-col gap-1.5 flex-1 min-w-0">
              <input
                className="bg-slate-700 border border-slate-600 rounded-md px-2 py-1 text-xs text-slate-100 w-full focus:outline-none focus:border-indigo-500"
                value={draft.name}
                onChange={e => setDraft(d => ({ ...d, name: e.target.value }))}
                placeholder="Full Name"
              />
              <div className="grid grid-cols-2 gap-1.5">
                <input
                  className="bg-slate-700 border border-slate-600 rounded-md px-2 py-1 text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                  value={draft.enrollment_no}
                  onChange={e => setDraft(d => ({ ...d, enrollment_no: e.target.value }))}
                  placeholder="Enrollment No."
                />
                <input
                  className="bg-slate-700 border border-slate-600 rounded-md px-2 py-1 text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                  value={draft.semester}
                  onChange={e => setDraft(d => ({ ...d, semester: e.target.value }))}
                  placeholder="Semester"
                />
              </div>
              <input
                className="bg-slate-700 border border-slate-600 rounded-md px-2 py-1 text-xs text-slate-100 w-full focus:outline-none focus:border-indigo-500"
                value={draft.branch}
                onChange={e => setDraft(d => ({ ...d, branch: e.target.value }))}
                placeholder="Branch / Department"
              />
              <div className="flex items-center gap-1.5">
                <label className="text-xs text-slate-400 whitespace-nowrap">Target %:</label>
                <input
                  type="number"
                  min={0}
                  max={100}
                  className="bg-slate-700 border border-slate-600 rounded-md px-2 py-1 text-xs text-slate-100 w-16 focus:outline-none focus:border-indigo-500"
                  value={draft.target_attendance}
                  onChange={e => setDraft(d => ({ ...d, target_attendance: parseFloat(e.target.value) || 75 }))}
                />
              </div>
            </div>
          )}
        </div>

        <div className="flex items-center gap-1 shrink-0">
          {!editing ? (
            <button
              onClick={startEdit}
              className="p-1.5 rounded-md text-slate-400 hover:text-slate-200 hover:bg-slate-700 transition-colors"
            >
              <Edit3 className="w-3.5 h-3.5" />
            </button>
          ) : (
            <>
              <button
                onClick={save}
                className="p-1.5 rounded-md text-emerald-400 hover:bg-emerald-500/10 transition-colors"
              >
                <Check className="w-3.5 h-3.5" />
              </button>
              <button
                onClick={cancel}
                className="p-1.5 rounded-md text-red-400 hover:bg-red-500/10 transition-colors"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
