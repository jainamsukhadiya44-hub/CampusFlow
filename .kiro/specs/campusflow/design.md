# CampusFlow — Technical Design

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                        FRONTEND (React 18 + Vite)                   │
│  ┌────────────────────────┐    ┌──────────────────────────────────┐  │
│  │  Left Workspace        │    │  Right: Agent Copilot            │  │
│  │  ┌──────────────────┐  │    │  ┌────────────────────────────┐  │  │
│  │  │ Student Profile  │  │    │  │  Chat Interface            │  │  │
│  │  ├──────────────────┤  │    │  │  Quick Action Prompts      │  │  │
│  │  │ Upload Zone +    │  │◄───┤  │  Live Execution Trace      │  │  │
│  │  │ Sample Docs      │  │    │  │  AWS Telemetry Badges      │  │  │
│  │  ├──────────────────┤  │    │  └────────────────────────────┘  │  │
│  │  │ Tab: Deadlines   │  │    └──────────────────────────────────┘  │
│  │  │ Tab: Attendance  │  │                                           │
│  │  │ Tab: Letters     │  │                                           │
│  │  └──────────────────┘  │                                           │
│  └────────────────────────┘                                           │
└───────────────────────────────┬─────────────────────────────────────┘
                                │ HTTP/REST (port 8000)
┌───────────────────────────────▼─────────────────────────────────────┐
│                     BACKEND (FastAPI, Python 3.11)                   │
│                                                                      │
│  main.py ──► aws_client.py ──► agent_engine.py ──► tools.py         │
│                                                                      │
│  Endpoints:                                                          │
│  POST /api/upload          POST /api/agent/chat                     │
│  GET  /api/sample/{id}     GET  /api/tasks                          │
│  PUT  /api/tasks/{id}/toggle                                        │
│  POST /api/attendance/simulate                                      │
│  POST /api/letters/generate  GET /api/health                        │
└──────┬────────────────────┬────────────┬──────────────┬─────────────┘
       │                    │            │              │
  ┌────▼────┐  ┌────────────▼──┐  ┌─────▼──────┐  ┌───▼──────────┐
  │ Amazon  │  │    Amazon     │  │  Amazon    │  │   Amazon     │
  │   S3    │  │   Textract   │  │  DynamoDB  │  │   Bedrock    │
  │(storage)│  │  (OCR + KV)  │  │  (tasks)   │  │  (agent LLM) │
  └─────────┘  └───────────────┘  └────────────┘  └──────────────┘
```

## Component Design

### Backend: `main.py`
FastAPI application with:
- CORS middleware: origins `["http://localhost:5173", "http://127.0.0.1:5173"]`
- Global `AWSClient` instance initialized at startup via `lifespan` context manager
- Pydantic v2 models for all request/response bodies
- Background task queue for long Textract jobs
- Structured error handling returning `{"error": str, "detail": str}`

**Endpoint contracts:**

| Method | Path | Request | Response |
|--------|------|---------|----------|
| POST | `/api/upload` | `multipart/form-data` file | `{file_key, text, tables, s3_url}` |
| GET | `/api/sample/{id}` | path param `1\|2\|3` | `{sample_id, name, text, description}` |
| POST | `/api/agent/chat` | `ChatRequest` | `{response, trace, tasks_updated, letter_draft}` |
| GET | `/api/tasks` | `?user_id=` | `[Task]` |
| PUT | `/api/tasks/{task_id}/toggle` | body `{user_id}` | `{task_id, completed}` |
| POST | `/api/attendance/simulate` | `AttendanceRequest` | `AttendanceReport` |
| POST | `/api/letters/generate` | `LetterRequest` | `{letter_text, letter_type}` |
| GET | `/api/health` | — | `{status, services, demo_mode}` |

### Backend: `aws_client.py`
Single class `AWSClient` with:
- Constructor: reads env vars, sets `self.demo_mode` flag
- `upload_to_s3(file_bytes, filename) -> dict` — uploads with SSE-S3, returns `{key, url, bucket}`
- `extract_text_textract(file_bytes, filename) -> dict` — sync detection for <5MB, returns `{raw_text, tables, blocks_count}`
- `save_task_dynamodb(task: dict) -> bool`
- `get_tasks_dynamodb(user_id: str) -> list[dict]`
- `toggle_task_dynamodb(user_id: str, task_id: str) -> dict`
- `invoke_bedrock_converse(messages, tools, system_prompt) -> dict` — returns raw Converse API response
- Demo mode: all methods return realistic mock data with `time.sleep(random.uniform(0.3, 1.2))` for authentic latency

### Backend: `agent_engine.py`
Class `AgentEngine` with:
- `run(chat_request) -> AgentResponse` — main entry point
- `_agentic_loop(messages, tools_def, system_prompt) -> tuple[str, list[TraceStep]]`
  - Iterates up to `MAX_ITERATIONS = 10`
  - On `stopReason == "tool_use"`: extracts all `toolUse` blocks, dispatches to `ToolDispatcher`, appends `toolResult` block, continues loop
  - On `stopReason == "end_turn"`: extracts final text, breaks loop
- `ToolDispatcher.dispatch(tool_name, tool_input) -> tuple[Any, TraceStep]` — routes to `tools.py` functions
- Each trace step records: `service`, `action`, `input_summary`, `output_summary`, `latency_ms`, `timestamp`

### Backend: `tools.py`
Pure functions (no side effects except DynamoDB writes via injected client):

```python
def extract_and_save_deadlines(text: str, student_profile: dict, aws_client) -> dict
def generate_study_and_lab_roadmap(deadlines: list, student_profile: dict, aws_client) -> dict  
def audit_attendance_buffer(subjects: list[SubjectAttendance], target_pct: float) -> AttendanceReport
def draft_official_campus_letter(letter_type: str, student_profile: dict, details: dict) -> str
def query_campus_policy(question: str, context_text: str) -> str
```

**`audit_attendance_buffer` deterministic math:**
```
current_pct = (attended / total) * 100
classes_to_attend = max(0, ceil((target * total - attended) / (1 - target)))
safe_to_skip = floor((attended - target * (total + x)) / 1) solved for x:
  safe_to_skip = floor((attended - target * total) / target)
```

### Backend: `sample_docs.py`
Three `SAMPLE_DOCUMENTS` dict entries, each with:
- `id`, `name`, `description`, `icon`, `color`
- `text`: 400–600 word realistic academic document text with dates, subject codes, credit hours
- `pre_seeded_tasks`: 4–6 realistic task dicts ready for DynamoDB insertion

### Frontend Architecture

**Component tree:**
```
App.tsx
├── Header (logo, demo/live badge, AWS status dot)
├── StudentProfile (editable, localStorage-synced)
├── SplitLayout
│   ├── LeftPanel
│   │   ├── UploadZone (react-dropzone)
│   │   ├── SampleDocPills (3 pills)
│   │   └── TabContainer
│   │       ├── DeadlinesTab
│   │       │   ├── ProgressBar
│   │       │   └── TaskCard[] (animated, toggleable)
│   │       ├── AttendanceTab
│   │       │   ├── SubjectRow[] (inputs + live calc)
│   │       │   ├── HackathonSimulator
│   │       │   └── HealthScore
│   │       └── LettersTab
│   │           ├── LetterPreview
│   │           └── ActionButtons (Copy/Print/Download)
│   └── RightPanel (AgentCopilot)
│       ├── ChatMessages
│       │   └── MessageBubble[]
│       │       └── TraceAccordion (expandable steps)
│       ├── QuickActions (prompt chips)
│       └── ChatInput
```

**State management:** React Context (`AppContext`) + `useReducer` with actions:
- `SET_PROFILE`, `SET_TASKS`, `TOGGLE_TASK`, `SET_LETTER`, `ADD_MESSAGE`, `SET_DOCUMENT_TEXT`, `SET_DEMO_MODE`

**Key UI patterns:**
- All task cards animate in with `transition-all duration-300`
- Trace steps use color-coded service badges: S3=blue, Textract=purple, Bedrock=orange, DynamoDB=green
- Typing indicator (3-dot bounce) while agent is processing
- Auto-scroll chat to bottom on new message

## Data Models

### DynamoDB: `CampusFlowTasks`
```
PK: user_id (String)   SK: task_id (String, UUID)
Attributes:
  title (S), subject (S), due_date (S, ISO-8601),
  priority (S: HIGH|MEDIUM|LOW), task_type (S: ASSIGNMENT|EXAM|LAB|SUBMISSION),
  completed (BOOL), created_at (S), roadmap_day (N, optional)
```

### S3: `campusflow-docs-{suffix}`
```
Key pattern: uploads/{user_id}/{timestamp}_{filename}
Metadata: ContentType, ServerSideEncryption=AES256
```

## Bedrock Tool Definitions (JSON Schema)
Each tool maps to a Bedrock `toolSpec` with `inputSchema` defining required fields, used in the Converse API `toolConfig.tools` array.

## Demo Mode Architecture
When `DEMO_MODE=True`:
- `S3Client` → `MockS3` (in-memory dict store)
- `TextractClient` → `MockTextract` (regex-based key extraction from text)
- `DynamoDB` → `MockDynamoDB` (in-memory list, pre-seeded with sample tasks)
- `BedrockRuntime` → `MockBedrock` (scripted tool-use sequences matching common prompts)

The mock Bedrock engine has 4 scripted conversation patterns:
1. Syllabus upload → `extract_and_save_deadlines` → `generate_study_and_lab_roadmap`
2. Attendance check → `audit_attendance_buffer`
3. Hackathon query → `audit_attendance_buffer` → `draft_official_campus_letter`
4. Policy question → `query_campus_policy`

## Security Design
- AWS credentials loaded from environment variables only (never hardcoded)
- S3 bucket created with `BlockPublicAccess: all blocked`
- DynamoDB uses `user_id` partition key to isolate data per student
- FastAPI request validation via Pydantic rejects malformed inputs before AWS calls
- Textract called only for file types: `application/pdf`, `image/jpeg`, `image/png`, `image/webp`
