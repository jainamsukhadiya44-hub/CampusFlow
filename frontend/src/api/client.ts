// VITE_API_URL must be set for production builds (e.g. SAM API Gateway URL).
// Falls back to localhost:8000 for local development.
const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

// ─── Types ───────────────────────────────────────────────────

export interface StudentProfile {
  name: string
  enrollment_no: string
  branch: string
  semester: string
  target_attendance: number
}

export interface Task {
  task_id: string
  user_id: string
  title: string
  subject: string
  due_date: string
  priority: 'HIGH' | 'MEDIUM' | 'LOW'
  task_type: 'ASSIGNMENT' | 'EXAM' | 'LAB' | 'SUBMISSION'
  completed: boolean
  created_at: string
  roadmap_day?: number
}

export interface TraceStep {
  step: number
  service: string
  action: string
  input_summary: string
  output_summary: string
  latency_ms: number
  timestamp: string
  status: 'success' | 'error'
}

export interface AgentResponse {
  response: string
  trace: TraceStep[]
  tasks_updated: boolean
  letter_draft: string | null
  attendance_report: AttendanceReport | null
  total_latency_ms: number
  model_used: string
  iterations: number
}

export interface SubjectAttendance {
  name: string
  attended: number
  total: number
  weekly: number
}

export interface SubjectResult extends SubjectAttendance {
  current_pct: number
  target_pct: number
  safe_to_skip: number
  must_attend: number
  status: 'SAFE' | 'AT_RISK' | 'CRITICAL'
  hackathon_impact: {
    classes_during_hackathon: number
    pct_without_od: number
    pct_with_od: number
    safe_without_od: boolean
    recommendation: string
  } | null
}

export interface AttendanceReport {
  subjects: SubjectResult[]
  overall_pct: number
  overall_attended: number
  overall_total: number
  target_pct: number
  health_score: number
  critical_subjects: string[]
  at_risk_subjects: string[]
  verdict: string
}

export interface HealthStatus {
  status: string
  demo_mode: boolean
  services: Record<string, string>
  version: string
  bucket: string
  table: string
}

export interface SampleDocument {
  sample_id: string
  name: string
  description: string
  text: string
  tasks_seeded: number
  icon: string
  color: string
}

export interface UploadResult {
  file_key: string
  s3_url: string
  text: string
  tables: unknown[]
  blocks_count: number
  s3_latency_ms: number
  textract_latency_ms: number
  source: string
  filename: string
}

// ─── Helpers ─────────────────────────────────────────────────
async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE}${path}`
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...options?.headers },
    ...options,
  })
  if (!res.ok) {
    let detail = `HTTP ${res.status}`
    // Only parse JSON if the response declares it — API Gateway 502s return HTML
    const ct = res.headers.get('content-type') || ''
    if (ct.includes('application/json')) {
      try {
        const body = await res.json()
        detail = body.detail?.error || body.detail || body.error || detail
      } catch {}
    }
    throw new Error(detail)
  }
  return res.json() as Promise<T>
}

// ─── API Functions ────────────────────────────────────────────

export async function fetchHealth(): Promise<HealthStatus> {
  return request<HealthStatus>('/api/health')
}

export async function uploadDocument(file: File): Promise<UploadResult> {
  const form = new FormData()
  form.append('file', file)
  const res = await fetch(`${API_BASE}/api/upload`, { method: 'POST', body: form })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.detail?.error || `Upload failed: HTTP ${res.status}`)
  }
  return res.json()
}

export async function getSampleDocument(sampleId: string): Promise<SampleDocument> {
  return request<SampleDocument>(`/api/sample/${sampleId}`)
}

export async function sendAgentMessage(
  message: string,
  documentText: string,
  profile: StudentProfile,
  history: Array<{ role: string; content: Array<{ type: string; text: string }> }>,
  userId: string,
): Promise<AgentResponse> {
  return request<AgentResponse>('/api/agent/chat', {
    method: 'POST',
    body: JSON.stringify({
      message,
      document_text: documentText,
      student_profile: profile,
      history,
      user_id: userId,
    }),
  })
}

export async function getTasks(userId: string): Promise<{ tasks: Task[]; count: number }> {
  return request<{ tasks: Task[]; count: number }>(`/api/tasks?user_id=${encodeURIComponent(userId)}`)
}

export async function toggleTask(taskId: string, userId: string): Promise<{ task_id: string; completed: boolean }> {
  return request<{ task_id: string; completed: boolean }>(`/api/tasks/${taskId}/toggle`, {
    method: 'PUT',
    body: JSON.stringify({ user_id: userId }),
  })
}

export async function simulateAttendance(
  subjects: SubjectAttendance[],
  targetPct: number,
  hackathonDays: number,
  classesPerDay: number,
): Promise<AttendanceReport> {
  return request<AttendanceReport>('/api/attendance/simulate', {
    method: 'POST',
    body: JSON.stringify({
      subjects,
      target_percentage: targetPct,
      hackathon_days: hackathonDays,
      classes_per_day: classesPerDay,
    }),
  })
}

export async function generateLetter(params: {
  letter_type: string
  student_name: string
  enrollment_no: string
  branch: string
  semester: string
  event_name?: string
  start_date?: string
  end_date?: string
  reason?: string
  target_percentage?: number
}): Promise<{ letter_text: string; letter_type: string; subject_line: string }> {
  return request('/api/letters/generate', {
    method: 'POST',
    body: JSON.stringify(params),
  })
}
