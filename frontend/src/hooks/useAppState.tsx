import React, { createContext, useContext, useReducer, useEffect, ReactNode } from 'react'
import type { Task, StudentProfile, TraceStep, AttendanceReport, SubjectAttendance } from '../api/client'

// ─── State ───────────────────────────────────────────────────

export type ActiveTab = 'deadlines' | 'attendance' | 'letters'

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  trace: TraceStep[]
  total_latency_ms: number
  model_used: string
  iterations: number
  timestamp: string
}

export interface AppState {
  profile: StudentProfile
  tasks: Task[]
  documentText: string
  documentName: string
  activeTab: ActiveTab
  messages: ChatMessage[]
  isAgentLoading: boolean
  letterDraft: string
  letterType: string
  attendanceReport: AttendanceReport | null
  subjects: SubjectAttendance[]
  demoMode: boolean
  awsStatus: Record<string, string>
  userId: string
  tasksHighlighted: boolean
  letterHighlighted: boolean
  attendanceHighlighted: boolean
}

const DEFAULT_PROFILE: StudentProfile = {
  name: 'Alex Kumar',
  enrollment_no: 'CS2024001',
  branch: 'Computer Science & Engineering',
  semester: 'I',
  target_attendance: 75,
}

const DEFAULT_SUBJECTS: SubjectAttendance[] = [
  { name: 'AEM (CS101)', attended: 18, total: 24, weekly: 6 },
  { name: 'LDP (CS102)', attended: 20, total: 26, weekly: 6 },
  { name: 'CEP (CS103)', attended: 14, total: 18, weekly: 4 },
  { name: 'ED (CS104)', attended: 15, total: 20, weekly: 4 },
  { name: 'LDP Lab (CS105L)', attended: 8, total: 10, weekly: 3 },
]

function loadProfile(): StudentProfile {
  try {
    const saved = localStorage.getItem('cf_profile')
    if (saved) return { ...DEFAULT_PROFILE, ...JSON.parse(saved) }
  } catch {}
  return DEFAULT_PROFILE
}

function loadSubjects(): SubjectAttendance[] {
  try {
    const saved = localStorage.getItem('cf_subjects')
    if (saved) return JSON.parse(saved)
  } catch {}
  return DEFAULT_SUBJECTS
}

const INITIAL_STATE: AppState = {
  profile: loadProfile(),
  tasks: [],
  documentText: '',
  documentName: '',
  activeTab: 'deadlines',
  messages: [],
  isAgentLoading: false,
  letterDraft: '',
  letterType: 'hackathon_od',
  attendanceReport: null,
  subjects: loadSubjects(),
  demoMode: true,
  awsStatus: {},
  userId: 'demo_user',
  tasksHighlighted: false,
  letterHighlighted: false,
  attendanceHighlighted: false,
}

// ─── Actions ─────────────────────────────────────────────────

type Action =
  | { type: 'SET_PROFILE'; payload: Partial<StudentProfile> }
  | { type: 'SET_TASKS'; payload: Task[] }
  | { type: 'TOGGLE_TASK'; payload: { task_id: string; completed: boolean } }
  | { type: 'ADD_TASKS'; payload: Task[] }
  | { type: 'SET_DOCUMENT'; payload: { text: string; name: string } }
  | { type: 'SET_ACTIVE_TAB'; payload: ActiveTab }
  | { type: 'ADD_MESSAGE'; payload: ChatMessage }
  | { type: 'SET_AGENT_LOADING'; payload: boolean }
  | { type: 'SET_LETTER'; payload: { draft: string; type: string } }
  | { type: 'SET_ATTENDANCE_REPORT'; payload: AttendanceReport }
  | { type: 'UPDATE_SUBJECT'; payload: { index: number; subject: SubjectAttendance } }
  | { type: 'SET_DEMO_MODE'; payload: { demo: boolean; services: Record<string, string> } }
  | { type: 'SET_HIGHLIGHTS'; payload: { tasks?: boolean; letter?: boolean; attendance?: boolean } }
  | { type: 'CLEAR_HIGHLIGHTS' }

function reducer(state: AppState, action: Action): AppState {
  switch (action.type) {
    case 'SET_PROFILE': {
      const updated = { ...state.profile, ...action.payload }
      try { localStorage.setItem('cf_profile', JSON.stringify(updated)) } catch {}
      return { ...state, profile: updated }
    }
    case 'SET_TASKS':
      return { ...state, tasks: action.payload }
    case 'TOGGLE_TASK':
      return {
        ...state,
        tasks: state.tasks.map(t =>
          t.task_id === action.payload.task_id ? { ...t, completed: action.payload.completed } : t,
        ),
      }
    case 'ADD_TASKS': {
      const existingIds = new Set(state.tasks.map(t => t.task_id))
      const newTasks = action.payload.filter(t => !existingIds.has(t.task_id))
      return { ...state, tasks: [...state.tasks, ...newTasks] }
    }
    case 'SET_DOCUMENT':
      return { ...state, documentText: action.payload.text, documentName: action.payload.name }
    case 'SET_ACTIVE_TAB':
      return { ...state, activeTab: action.payload }
    case 'ADD_MESSAGE':
      return { ...state, messages: [...state.messages, action.payload] }
    case 'SET_AGENT_LOADING':
      return { ...state, isAgentLoading: action.payload }
    case 'SET_LETTER':
      return { ...state, letterDraft: action.payload.draft, letterType: action.payload.type }
    case 'SET_ATTENDANCE_REPORT':
      return { ...state, attendanceReport: action.payload }
    case 'UPDATE_SUBJECT': {
      const updated = [...state.subjects]
      updated[action.payload.index] = action.payload.subject
      try { localStorage.setItem('cf_subjects', JSON.stringify(updated)) } catch {}
      return { ...state, subjects: updated }
    }
    case 'SET_DEMO_MODE':
      return { ...state, demoMode: action.payload.demo, awsStatus: action.payload.services }
    case 'SET_HIGHLIGHTS':
      return {
        ...state,
        tasksHighlighted: action.payload.tasks ?? state.tasksHighlighted,
        letterHighlighted: action.payload.letter ?? state.letterHighlighted,
        attendanceHighlighted: action.payload.attendance ?? state.attendanceHighlighted,
      }
    case 'CLEAR_HIGHLIGHTS':
      return { ...state, tasksHighlighted: false, letterHighlighted: false, attendanceHighlighted: false }
    default:
      return state
  }
}

// ─── Context ─────────────────────────────────────────────────

interface AppContextValue {
  state: AppState
  dispatch: React.Dispatch<Action>
}

const AppContext = createContext<AppContextValue | null>(null)

export function AppProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(reducer, INITIAL_STATE)
  return <AppContext.Provider value={{ state, dispatch }}>{children}</AppContext.Provider>
}

export function useAppState(): AppContextValue {
  const ctx = useContext(AppContext)
  if (!ctx) throw new Error('useAppState must be used inside AppProvider')
  return ctx
}
