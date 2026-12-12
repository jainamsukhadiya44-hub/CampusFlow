# CampusFlow — Autonomous AI Campus Agent

> **Hackathon-winning MVP** built with Kiro's spec-driven workflow + Amazon Web Services.  
> Turn scattered syllabus PDFs, attendance sheets, and bureaucratic forms into completed actions — in one conversation.

---

## AWS Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│  STUDENT BROWSER (React 18 + Tailwind)                              │
│  ┌────────────────────┐  ┌──────────────────────────────────────┐   │
│  │  Left Workspace    │  │  Agent Copilot (Right Panel)         │   │
│  │  • Student Profile │  │  • Chat Interface                    │   │
│  │  • Upload Zone     │  │  • Live AWS Execution Trace          │   │
│  │  • Sample Docs     │  │  • Quick Action Prompts              │   │
│  │  • Deadlines Tab   │  │  • Telemetry Badges                  │   │
│  │  • Attendance Tab  │  └──────────────────────────────────────┘   │
│  │  • Letters Tab     │                                              │
│  └────────────────────┘                                              │
└────────────────────────────┬─────────────────────────────────────────┘
                             │ REST API (port 8000)
┌────────────────────────────▼─────────────────────────────────────────┐
│  FASTAPI BACKEND (Python 3.11)                                        │
│  main.py → aws_client.py → agent_engine.py → tools.py                │
└──────┬──────────────┬────────────────┬────────────────┬──────────────┘
       │              │                │                │
  ┌────▼────┐  ┌──────▼──────┐  ┌─────▼──────┐  ┌─────▼─────────┐
  │   S3    │  │  Textract   │  │  DynamoDB  │  │    Bedrock     │
  │ Upload  │  │  OCR + KV   │  │  Tasks DB  │  │  Nova Pro v1   │
  │ Storage │  │  Extraction │  │  CRUD      │  │  Tool Calling  │
  └─────────┘  └─────────────┘  └────────────┘  └───────────────┘
```

**Data flow for a typical agent request:**
1. User uploads PDF → `S3 PutObject` (SSE-AES256)
2. Backend calls `Textract DetectDocumentText` → raw text + tables
3. Text injected into Bedrock `Converse` API with 5 tool definitions
4. Agent iterates: `toolUse` → Python function → `toolResult` → next call
5. Tools write to `DynamoDB CampusFlowTasks` and return structured output
6. Frontend receives response + full execution trace with per-step latency

---

## Kiro Spec-Driven Development

This project was built using **Kiro's spec workflow**:

```
.kiro/
├── specs/campusflow/
│   ├── requirements.md   ← 8 functional + 4 non-functional requirements
│   ├── design.md         ← Full architecture, component design, data models
│   └── tasks.md          ← 25 implementation tasks with completion tracking
├── steering/
│   └── architecture.md   ← Always-on coding standards & conventions
└── hooks/
    └── verify-backend.json ← SessionStart hook that validates backend health
```

The spec files act as a living contract — every component was implemented against requirements defined in `requirements.md` and architectural decisions in `design.md`.

---

## Quickstart (3 Minutes, Zero AWS Required)

### Prerequisites
- Python 3.11+ and Node.js 18+

### 1. Clone & Install

```bash
git clone <repo-url>
cd CampusFlow
```

### 2. Backend (Demo Mode — no AWS credentials needed)

**macOS / Linux:**
```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
# Leave AWS_ACCESS_KEY_ID empty → auto-activates Demo Mode
uvicorn main:app --reload --port 8000
```

**Windows (PowerShell):**
```powershell
cd backend
pip install -r requirements.txt
Copy-Item .env.example .env
# Leave AWS_ACCESS_KEY_ID empty in .env → auto-activates Demo Mode
uvicorn main:app --reload --port 8000
```

The server starts at `http://localhost:8000`. Visit `/docs` for the interactive Swagger UI.

### 3. Frontend

**macOS / Linux / Windows:**
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` — full application running in Demo Mode.

### 4. Try the Demo

1. Click any **Sample Document pill** (e.g., "Hackathon Circular")
2. Use **Quick Action**: *"3-day hackathon impact + OD letter"*
3. Watch the **Live AWS Telemetry** expand in the agent response
4. Check the **Deadlines** tab — tasks appear automatically
5. Switch to **Letters** tab — your OD letter is ready

---

## Live AWS Setup

### Prerequisites
- AWS account with permissions for S3, DynamoDB, Textract, Bedrock
- Bedrock model access enabled for `amazon.nova-pro-v1:0` in `us-east-1`

### Provision Infrastructure

**macOS / Linux:**
```bash
cd infrastructure
pip install boto3
# Set credentials
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret
export AWS_DEFAULT_REGION=us-east-1
python setup_aws.py
```

**Windows (PowerShell):**
```powershell
cd infrastructure
pip install boto3
$env:AWS_ACCESS_KEY_ID="your_key"
$env:AWS_SECRET_ACCESS_KEY="your_secret"
$env:AWS_DEFAULT_REGION="us-east-1"
python setup_aws.py
```

The script creates the S3 bucket, DynamoDB table, verifies Bedrock access, and writes `backend/.env`.

### Start with Live AWS

```bash
cd backend
uvicorn main:app --reload --port 8000
# Header badge shows "Live AWS" with green dots per service
```

### Frontend — Production Build

For production, set `VITE_API_URL` before building so the frontend hits the deployed API Gateway:

```bash
# macOS / Linux
VITE_API_URL=https://abc123.execute-api.us-east-1.amazonaws.com/prod npm run build

# Windows (PowerShell)
$env:VITE_API_URL="https://abc123.execute-api.us-east-1.amazonaws.com/prod"
npm run build
```

The `ApiUrl` output from `sam deploy` is the URL to use here.

---

## Features

### Agent Capabilities (5 Tools)

| Tool | Action | AWS Service |
|------|--------|-------------|
| `extract_and_save_deadlines` | Parse exam/lab/assignment dates from documents | DynamoDB PutItem |
| `generate_study_and_lab_roadmap` | Build day-by-day study schedule | DynamoDB BatchPut |
| `audit_attendance_buffer` | Deterministic 75% math: skip budget + hackathon impact | (compute) |
| `draft_official_campus_letter` | OD leave / medical / bonafide / extension letters | (generate) |
| `query_campus_policy` | Answer attendance, exam, credit policy questions | (retrieval) |

### Attendance Math (Deterministic)
```
current_pct    = (attended / total) × 100
safe_to_skip   = ⌊ attended/target_decimal − total ⌋
must_attend    = ⌈ (target×total − attended) / (1 − target) ⌉
```
Given the same inputs, these always produce the same outputs. Hackathon impact simulation shows what happens to each subject if OD is/isn't applied.

### Demo Mode
When `AWS_ACCESS_KEY_ID` is empty or `DEMO_MODE=true`:
- All 5 tools work with mock AWS services
- Realistic latency simulation (300–1500ms per call)
- Pre-seeded tasks from sample documents
- Full Bedrock agentic loop with scripted tool-use patterns
- Zero external dependencies — works completely offline

---

## Project Structure

```
CampusFlow/
├── .kiro/
│   ├── specs/campusflow/
│   │   ├── requirements.md
│   │   ├── design.md
│   │   └── tasks.md
│   ├── steering/architecture.md
│   └── hooks/verify-backend.json
├── backend/
│   ├── main.py           ← FastAPI app, 8 endpoints
│   ├── aws_client.py     ← boto3 + demo mock implementations
│   ├── agent_engine.py   ← Bedrock agentic loop + trace recording
│   ├── tools.py          ← 5 tool functions + Bedrock tool schemas
│   ├── sample_docs.py    ← 3 rich sample documents
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── api/client.ts        ← Typed API client
│   │   ├── hooks/useAppState.tsx ← Global state via useReducer
│   │   ├── utils/uuid.ts
│   │   └── components/
│   │       ├── Header.tsx
│   │       ├── StudentProfile.tsx
│   │       ├── UploadZone.tsx
│   │       ├── SampleDocPills.tsx
│   │       ├── DeadlinesTab.tsx
│   │       ├── AttendanceTab.tsx
│   │       ├── LettersTab.tsx
│   │       └── AgentCopilot.tsx
│   ├── package.json
│   └── vite.config.ts
├── infrastructure/
│   ├── setup_aws.py      ← One-click provisioning
│   └── template.yaml     ← AWS SAM serverless template
└── README.md
```

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | AWS connection status per service |
| `POST` | `/api/upload` | Upload PDF/image → S3 + Textract |
| `GET` | `/api/sample/{1\|2\|3}` | Load sample document + seed tasks |
| `POST` | `/api/agent/chat` | Multi-turn Bedrock agent chat |
| `GET` | `/api/tasks?user_id=` | Fetch tasks from DynamoDB |
| `PUT` | `/api/tasks/{id}/toggle` | Toggle task completion |
| `POST` | `/api/attendance/simulate` | Attendance math calculator |
| `POST` | `/api/letters/generate` | Generate formal letter |

Interactive docs: `http://localhost:8000/docs`

---

## SAM Deployment (Production)

```bash
cd infrastructure
sam build
sam deploy --guided \
  --stack-name campusflow-prod \
  --parameter-overrides Stage=prod \
  --capabilities CAPABILITY_IAM
```

---

## Built With

- **Amazon Bedrock** — `amazon.nova-pro-v1:0` with Converse API tool use
- **Amazon S3** — Document storage with SSE-AES256
- **Amazon Textract** — OCR + key-value extraction
- **Amazon DynamoDB** — PAY_PER_REQUEST task storage
- **FastAPI** — Python async backend
- **React 18 + Vite + Tailwind** — Dark-mode SaaS frontend
- **Kiro IDE** — Spec-driven development (requirements → design → tasks → code)

---

*Built for AWS Hackathon 2026 — Institute of Technology & Management*
