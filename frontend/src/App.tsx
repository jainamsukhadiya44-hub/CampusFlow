import React from 'react'
import { Calendar, BarChart3, FileText } from 'lucide-react'
import { AppProvider, useAppState } from './hooks/useAppState'
import type { ActiveTab } from './hooks/useAppState'
import Header from './components/Header'
import StudentProfile from './components/StudentProfile'
import UploadZone from './components/UploadZone'
import SampleDocPills from './components/SampleDocPills'
import DeadlinesTab from './components/DeadlinesTab'
import AttendanceTab from './components/AttendanceTab'
import LettersTab from './components/LettersTab'
import AgentCopilot from './components/AgentCopilot'

const TABS: Array<{ id: ActiveTab; label: string; icon: React.ComponentType<{ className?: string }> }> = [
  { id: 'deadlines', label: 'Deadlines', icon: Calendar },
  { id: 'attendance', label: 'Attendance', icon: BarChart3 },
  { id: 'letters', label: 'Letters', icon: FileText },
]

function LeftPanel() {
  const { state, dispatch } = useAppState()

  const tabHighlight: Partial<Record<ActiveTab, boolean>> = {
    deadlines: state.tasksHighlighted,
    letters: state.letterHighlighted,
    attendance: state.attendanceHighlighted,
  }

  return (
    <div className="flex flex-col h-full overflow-hidden bg-slate-900 border-r border-slate-700/50">
      <div className="p-3 flex-shrink-0 border-b border-slate-700/40">
        <StudentProfile />
        <SampleDocPills />
        <UploadZone />
      </div>

      {/* Tab bar */}
      <div className="flex border-b border-slate-700/40 flex-shrink-0 px-1 pt-1">
        {TABS.map(tab => {
          const Icon = tab.icon
          const isActive = state.activeTab === tab.id
          const isHighlighted = tabHighlight[tab.id]
          return (
            <button
              key={tab.id}
              onClick={() => {
                dispatch({ type: 'SET_ACTIVE_TAB', payload: tab.id })
                dispatch({ type: 'CLEAR_HIGHLIGHTS' })
              }}
              className={`
                flex items-center gap-1.5 px-3 py-2 text-xs font-medium transition-all duration-200 rounded-t-md relative flex-1 justify-center
                ${isActive
                  ? 'text-indigo-400 border-b-2 border-indigo-500 bg-indigo-500/5'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50'
                }
              `}
            >
              <Icon className="w-3.5 h-3.5" />
              {tab.label}
              {isHighlighted && !isActive && (
                <span className="absolute top-1 right-1.5 w-1.5 h-1.5 rounded-full bg-indigo-400 animate-pulse" />
              )}
            </button>
          )
        })}
      </div>

      {/* Tab content */}
      <div className="flex-1 overflow-hidden p-3">
        {state.activeTab === 'deadlines' && <DeadlinesTab />}
        {state.activeTab === 'attendance' && <AttendanceTab />}
        {state.activeTab === 'letters' && <LettersTab />}
      </div>
    </div>
  )
}

function MainLayout() {
  return (
    <div className="flex flex-col h-screen overflow-hidden bg-slate-900">
      <Header />
      <div className="flex flex-1 overflow-hidden">
        {/* Left panel — fixed width */}
        <div className="w-[420px] min-w-[320px] max-w-[480px] flex-shrink-0 overflow-hidden">
          <LeftPanel />
        </div>
        {/* Right panel — Agent Copilot */}
        <div className="flex-1 overflow-hidden">
          <AgentCopilot />
        </div>
      </div>
    </div>
  )
}

export default function App() {
  return (
    <AppProvider>
      <MainLayout />
    </AppProvider>
  )
}
