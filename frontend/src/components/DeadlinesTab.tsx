import { useEffect, useState, useCallback } from 'react'
import { CheckCircle2, Circle, Calendar, BookOpen, FlaskConical, FileText, GraduationCap, RefreshCw } from 'lucide-react'
import { useAppState } from '../hooks/useAppState'
import { getTasks, toggleTask } from '../api/client'
import type { Task } from '../api/client'

const PRIORITY_COLORS: Record<string, string> = {
  HIGH: 'bg-red-500/15 text-red-400 border-red-500/30',
  MEDIUM: 'bg-amber-500/15 text-amber-400 border-amber-500/30',
  LOW: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
}

const TYPE_ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  ASSIGNMENT: FileText,
  EXAM: GraduationCap,
  LAB: FlaskConical,
  SUBMISSION: BookOpen,
}

function daysUntil(dateStr: string): number {
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const due = new Date(dateStr)
  return Math.ceil((due.getTime() - today.getTime()) / (1000 * 60 * 60 * 24))
}

function formatDue(dateStr: string): string {
  const days = daysUntil(dateStr)
  const date = new Date(dateStr)
  const formatted = date.toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })
  if (days < 0) return `Overdue (${formatted})`
  if (days === 0) return 'Due Today'
  if (days === 1) return 'Due Tomorrow'
  if (days <= 7) return `In ${days} days (${formatted})`
  return formatted
}

export default function DeadlinesTab() {
  const { state, dispatch } = useAppState()
  const [loading, setLoading] = useState(false)
  const [filter, setFilter] = useState<'all' | 'pending' | 'completed'>('pending')

  // useCallback so effects that depend on loadTasks get a stable reference
  const loadTasks = useCallback(async () => {
    setLoading(true)
    try {
      const res = await getTasks(state.userId)
      dispatch({ type: 'SET_TASKS', payload: res.tasks })
    } catch (e) {
      console.error('Failed to load tasks:', e)
    } finally {
      setLoading(false)
    }
  }, [state.userId, dispatch])

  useEffect(() => { loadTasks() }, [loadTasks])

  // Auto-refresh when agent sets tasks_updated
  useEffect(() => {
    if (state.tasksHighlighted) {
      loadTasks()
      dispatch({ type: 'CLEAR_HIGHLIGHTS' })
    }
  }, [state.tasksHighlighted, loadTasks, dispatch])

  async function handleToggle(task: Task) {
    // Optimistic update
    dispatch({ type: 'TOGGLE_TASK', payload: { task_id: task.task_id, completed: !task.completed } })
    try {
      await toggleTask(task.task_id, state.userId)
    } catch {
      // Revert
      dispatch({ type: 'TOGGLE_TASK', payload: { task_id: task.task_id, completed: task.completed } })
    }
  }

  const filtered = state.tasks.filter(t => {
    if (filter === 'pending') return !t.completed
    if (filter === 'completed') return t.completed
    return true
  })

  const total = state.tasks.length
  const completed = state.tasks.filter(t => t.completed).length
  const progress = total > 0 ? Math.round((completed / total) * 100) : 0

  return (
    <div className="flex flex-col h-full overflow-hidden">
      {/* Progress */}
      {total > 0 && (
        <div className="mb-3 flex-shrink-0">
          <div className="flex justify-between items-center mb-1">
            <span className="text-xs text-slate-400">{completed}/{total} tasks complete</span>
            <span className="text-xs font-semibold text-indigo-400">{progress}%</span>
          </div>
          <div className="w-full h-1.5 bg-slate-700 rounded-full overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-indigo-500 to-indigo-400 rounded-full transition-all duration-500"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>
      )}

      {/* Filter + Refresh */}
      <div className="flex items-center justify-between gap-2 mb-2 flex-shrink-0">
        <div className="flex gap-1">
          {(['all', 'pending', 'completed'] as const).map(f => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`px-2.5 py-1 rounded-md text-xs font-medium transition-colors capitalize ${
                filter === f
                  ? 'bg-indigo-600 text-white'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-700'
              }`}
            >
              {f}
            </button>
          ))}
        </div>
        <button
          onClick={loadTasks}
          disabled={loading}
          className="p-1.5 text-slate-400 hover:text-slate-200 hover:bg-slate-700 rounded-md transition-colors"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
        </button>
      </div>

      {/* Task List */}
      <div className="flex-1 overflow-y-auto space-y-1.5 pr-0.5">
        {filtered.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-8 text-center">
            <div className="w-10 h-10 rounded-full bg-slate-800 flex items-center justify-center mb-2">
              <Calendar className="w-5 h-5 text-slate-500" />
            </div>
            <p className="text-sm text-slate-400">
              {total === 0 ? 'No tasks yet' : `No ${filter} tasks`}
            </p>
            <p className="text-xs text-slate-500 mt-1">
              {total === 0
                ? 'Upload a document or use a sample to get started'
                : 'Try a different filter'}
            </p>
          </div>
        ) : (
          filtered.map(task => {
            const Icon = TYPE_ICONS[task.task_type] || FileText
            const days = daysUntil(task.due_date)
            const isOverdue = days < 0 && !task.completed

            return (
              <div
                key={task.task_id}
                className={`
                  flex items-start gap-2.5 p-2.5 rounded-lg border transition-all duration-200 group
                  ${task.completed
                    ? 'bg-slate-800/30 border-slate-700/40 opacity-60'
                    : isOverdue
                    ? 'bg-red-500/5 border-red-500/20'
                    : 'bg-slate-800/50 border-slate-700/50 hover:border-slate-600/70'
                  }
                  animate-slide-up
                `}
              >
                <button
                  onClick={() => handleToggle(task)}
                  className="mt-0.5 shrink-0 text-slate-500 hover:text-indigo-400 transition-colors"
                >
                  {task.completed ? (
                    <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  ) : (
                    <Circle className="w-4 h-4" />
                  )}
                </button>

                <div className="flex-1 min-w-0">
                  <p className={`text-xs font-medium leading-snug ${task.completed ? 'line-through text-slate-500' : 'text-slate-200'}`}>
                    {task.title}
                  </p>
                  <div className="flex items-center gap-1.5 mt-1 flex-wrap">
                    <span className="flex items-center gap-0.5 text-xs text-slate-400">
                      <Icon className="w-3 h-3" />
                      {task.subject}
                    </span>
                    <span className={`text-xs ${isOverdue ? 'text-red-400 font-medium' : 'text-slate-500'}`}>
                      · {formatDue(task.due_date)}
                    </span>
                  </div>
                </div>

                <span className={`text-xs px-1.5 py-0.5 rounded border font-medium shrink-0 ${PRIORITY_COLORS[task.priority] || PRIORITY_COLORS.LOW}`}>
                  {task.priority}
                </span>
              </div>
            )
          })
        )}
      </div>
    </div>
  )
}
