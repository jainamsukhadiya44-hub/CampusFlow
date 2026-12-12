import { useState } from 'react'
import { BookOpen, Calendar, Zap, Loader2, CheckCircle } from 'lucide-react'
import { useAppState } from '../hooks/useAppState'
import { getSampleDocument } from '../api/client'

const SAMPLES = [
  {
    id: '1',
    label: 'Syllabus & Lab',
    description: 'B.Tech Sem 1 course structure + lab schedule',
    icon: BookOpen,
    color: 'indigo',
  },
  {
    id: '2',
    label: 'Mid-Sem Timetable',
    description: 'Official examination schedule with venues',
    icon: Calendar,
    color: 'amber',
  },
  {
    id: '3',
    label: 'Hackathon Circular',
    description: 'OD leave policy & attendance rules',
    icon: Zap,
    color: 'emerald',
  },
]

const colorMap: Record<string, string> = {
  indigo: 'border-indigo-500/40 bg-indigo-500/10 hover:bg-indigo-500/20 text-indigo-300',
  amber: 'border-amber-500/40 bg-amber-500/10 hover:bg-amber-500/20 text-amber-300',
  emerald: 'border-emerald-500/40 bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-300',
}

export default function SampleDocPills() {
  const { dispatch } = useAppState()
  const [loading, setLoading] = useState<string | null>(null)
  const [loaded, setLoaded] = useState<string[]>([])

  async function handleSample(id: string) {
    if (loading) return
    setLoading(id)
    try {
      const doc = await getSampleDocument(id)
      dispatch({ type: 'SET_DOCUMENT', payload: { text: doc.text, name: doc.name } })
      setLoaded(prev => [...prev, id])
      setTimeout(() => setLoaded(prev => prev.filter(x => x !== id)), 3000)
    } catch (e) {
      console.error('Sample load failed:', e)
    } finally {
      setLoading(null)
    }
  }

  return (
    <div className="mb-3">
      <p className="text-xs text-slate-500 mb-1.5 font-medium uppercase tracking-wider">
        One-Click Sample Documents
      </p>
      <div className="flex flex-col gap-1.5">
        {SAMPLES.map(s => {
          const Icon = s.icon
          const isLoading = loading === s.id
          const isDone = loaded.includes(s.id)
          return (
            <button
              key={s.id}
              onClick={() => handleSample(s.id)}
              disabled={!!loading}
              className={`
                flex items-center gap-2.5 px-3 py-2 rounded-lg border text-left transition-all duration-200
                ${colorMap[s.color]}
                ${loading && !isLoading ? 'opacity-50' : ''}
              `}
            >
              <div className="shrink-0">
                {isLoading ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : isDone ? (
                  <CheckCircle className="w-4 h-4 text-emerald-400" />
                ) : (
                  <Icon className="w-4 h-4" />
                )}
              </div>
              <div className="min-w-0">
                <p className="text-xs font-semibold truncate">{s.label}</p>
                <p className="text-xs opacity-70 truncate">{s.description}</p>
              </div>
            </button>
          )
        })}
      </div>
    </div>
  )
}
