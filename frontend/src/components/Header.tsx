import { Zap, Cloud, Server, RefreshCw } from 'lucide-react'
import { useAppState } from '../hooks/useAppState'
import { fetchHealth } from '../api/client'
import { useEffect, useState } from 'react'

export default function Header() {
  const { state, dispatch } = useAppState()
  const [checking, setChecking] = useState(false)

  async function checkHealth() {
    setChecking(true)
    try {
      const h = await fetchHealth()
      dispatch({
        type: 'SET_DEMO_MODE',
        payload: { demo: h.demo_mode, services: h.services },
      })
    } catch {
      dispatch({ type: 'SET_DEMO_MODE', payload: { demo: true, services: {} } })
    } finally {
      setChecking(false)
    }
  }

  useEffect(() => { checkHealth() }, [])

  const statusDot = state.demoMode
    ? 'bg-amber-400'
    : Object.values(state.awsStatus).every(v => v === 'ok')
    ? 'bg-emerald-400'
    : 'bg-red-400'

  return (
    <header className="h-14 bg-slate-900 border-b border-slate-700/60 flex items-center justify-between px-4 shrink-0 z-10">
      {/* Logo */}
      <div className="flex items-center gap-2.5">
        <div className="w-8 h-8 rounded-lg bg-indigo-600 flex items-center justify-center">
          <Zap className="w-4 h-4 text-white" />
        </div>
        <div>
          <span className="font-bold text-slate-50 text-base tracking-tight">CampusFlow</span>
          <span className="ml-2 text-xs text-slate-500">Autonomous AI Campus Agent</span>
        </div>
      </div>

      {/* AWS Status */}
      <div className="flex items-center gap-3">
        {/* Mode Badge */}
        <div
          className={`flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${
            state.demoMode
              ? 'bg-amber-500/10 text-amber-400 border-amber-500/30'
              : 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30'
          }`}
        >
          {state.demoMode ? (
            <Server className="w-3 h-3" />
          ) : (
            <Cloud className="w-3 h-3" />
          )}
          {state.demoMode ? 'Demo Mode' : 'Live AWS'}
        </div>

        {/* Service dots */}
        {!state.demoMode && (
          <div className="hidden sm:flex items-center gap-1.5">
            {Object.entries(state.awsStatus).map(([svc, status]) => (
              <div key={svc} className="flex items-center gap-1 text-xs text-slate-400">
                <div
                  className={`w-1.5 h-1.5 rounded-full ${
                    status === 'ok' ? 'bg-emerald-400' : 'bg-red-400'
                  }`}
                />
                {svc.toUpperCase()}
              </div>
            ))}
          </div>
        )}

        {/* Refresh */}
        <button
          onClick={checkHealth}
          disabled={checking}
          className="p-1.5 rounded-md text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition-colors"
          title="Check AWS status"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${checking ? 'animate-spin' : ''}`} />
        </button>

        {/* Live indicator */}
        <div className="flex items-center gap-1.5 text-xs text-slate-400">
          <div className={`w-2 h-2 rounded-full animate-pulse ${statusDot}`} />
          <span className="hidden sm:inline">
            {state.demoMode ? 'Offline-ready' : 'Connected'}
          </span>
        </div>
      </div>
    </header>
  )
}
