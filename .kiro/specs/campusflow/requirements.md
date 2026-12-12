# CampusFlow — Requirements

## Overview
CampusFlow is an autonomous AI agent platform that eliminates the administrative and academic chaos students face every semester. It ingests raw campus documents (PDFs, images), extracts structured information via Amazon Textract, and executes multi-step agentic workflows via Amazon Bedrock to deliver actionable outputs: deadline schedules, study roadmaps, attendance risk reports, and formal letters — all without manual data entry.

## Functional Requirements

### FR-1: Document Ingestion
- **FR-1.1** Users must be able to drag-and-drop or click-to-upload PDF or image files (JPG, PNG, WEBP) up to 10 MB.
- **FR-1.2** The system must provide exactly 3 built-in "One-Click Sample Documents":
  - Sample 1: B.Tech Semester 1 — Full Syllabus & Lab Schedule (CSE/IT)
  - Sample 2: Mid-Semester Examination Timetable Notice
  - Sample 3: Hackathon Participation & Attendance Circular
- **FR-1.3** Uploaded files must be stored in Amazon S3 with a unique key per upload.
- **FR-1.4** Amazon Textract must extract raw text and key-value tables from every uploaded document.
- **FR-1.5** Extracted text must be returned to the frontend and made available to the Bedrock agent.

### FR-2: Autonomous Bedrock Agent
- **FR-2.1** The agent must use the Amazon Bedrock Converse API with the model `amazon.nova-pro-v1:0` with automatic fallback to `anthropic.claude-3-5-sonnet-20240620-v1:0`.
- **FR-2.2** The agent must implement a full multi-turn tool-use agentic loop (max 10 iterations) that keeps executing until it reaches a final text response.
- **FR-2.3** The agent must expose exactly 5 callable tools:
  - `extract_and_save_deadlines` — parse and prioritize academic deadlines; save to DynamoDB.
  - `generate_study_and_lab_roadmap` — build a day-by-day schedule; save to DynamoDB.
  - `audit_attendance_buffer` — deterministic math for 75% compliance and bunk-budget.
  - `draft_official_campus_letter` — generate formatted formal institutional letters.
  - `query_campus_policy` — retrieve and answer policy questions from document context.
- **FR-2.4** The agent must accept a student profile (name, enrollment number, branch, semester, target attendance %) as context in every request.
- **FR-2.5** The agent must record a structured execution trace (AWS service, action, input summary, output summary, latency_ms) for every tool invocation.

### FR-3: Deadlines & Study Roadmap
- **FR-3.1** The system must display tasks from DynamoDB as interactive cards (title, subject, due date, priority, type, status).
- **FR-3.2** Users must be able to toggle task completion; the toggle must persist to DynamoDB.
- **FR-3.3** Tasks must be color-coded by priority: HIGH (red), MEDIUM (amber), LOW (green).
- **FR-3.4** A progress bar must show percentage of completed tasks.

### FR-4: Attendance Simulator
- **FR-4.1** Users must be able to input attended and total lectures per subject via sliders or number inputs.
- **FR-4.2** The system must compute in real time for each subject: current %, safe-to-skip count, must-attend count, and compliance status vs. target %.
- **FR-4.3** A "Hackathon Impact Simulator" must accept number of days (1–7) and show the per-subject impact of missing that many consecutive classes.
- **FR-4.4** An overall health score (0–100) and a summary verdict must be displayed.

### FR-5: Formal Letter Generator
- **FR-5.1** The agent must be able to generate 4 letter types: Hackathon/OD Leave, Medical Leave, Bonafide Certificate Request, Fee/Submission Extension Request.
- **FR-5.2** Letters must be pre-populated with student profile data, today's date, and the institution header.
- **FR-5.3** Users must be able to Copy to Clipboard, Print, and Download as a `.txt` file from the UI.
- **FR-5.4** A live preview of the formatted letter must appear in the Letters tab.

### FR-6: Live AWS Telemetry
- **FR-6.1** Every agent response must include an execution trace array rendered as expandable step cards in the UI.
- **FR-6.2** Each trace step must display: step number, AWS service badge (color-coded), action taken, input/output summary, and latency in ms.
- **FR-6.3** A total execution time must be shown per agent response.

### FR-7: Student Profile
- **FR-7.1** A profile header must be editable inline (name, enrollment no., branch, semester, target attendance %).
- **FR-7.2** Profile data must persist in browser `localStorage`.

### FR-8: Health & Demo Mode
- **FR-8.1** A `/api/health` endpoint must return AWS connection status per service (S3, Textract, DynamoDB, Bedrock).
- **FR-8.2** If `AWS_ACCESS_KEY_ID` is empty or `DEMO_MODE=true`, the backend must run in Demo Mode with realistic mock implementations.
- **FR-8.3** The frontend must display a "Demo Mode" or "Live AWS" badge in the header.

## Non-Functional Requirements

### NFR-1: Performance
- Document processing (upload → Textract → response) must complete within 15 seconds for files under 5 MB.
- Agent responses must stream progress indicators every 2 seconds while processing.
- Frontend initial load must be under 3 seconds on a 10 Mbps connection.

### NFR-2: Reliability
- Demo Mode must provide 100% feature parity with Live AWS Mode.
- All API endpoints must return structured JSON error responses with an `error` field.
- DynamoDB operations must handle `ConditionalCheckFailedException` and `ResourceNotFoundException` gracefully.

### NFR-3: Security
- AWS credentials must never be exposed to the frontend.
- All S3 uploads must use server-side encryption (AES-256).
- CORS must restrict origins to `localhost:5173` and the configured frontend domain.
- All Pydantic models must validate input before processing.

### NFR-4: Developer Experience
- `DEMO_MODE` must be auto-detected with zero configuration friction.
- A single `setup_aws.py` script must provision all required AWS resources.
- README must enable a working demo in under 3 minutes.
