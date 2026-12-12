# CampusFlow — Implementation Tasks

## Phase 1: Project Scaffolding
- [x] 1.1 Create directory structure: `/backend`, `/frontend/src/components`, `/frontend/src/api`, `/infrastructure`, `.kiro/`
- [x] 1.2 Write `.kiro/specs/campusflow/requirements.md`
- [x] 1.3 Write `.kiro/specs/campusflow/design.md`
- [x] 1.4 Write `.kiro/steering/architecture.md`
- [x] 1.5 Create `.kiro/hooks/verify-backend.kiro.hook`

## Phase 2: Backend Core
- [x] 2.1 Write `backend/requirements.txt` with pinned versions
- [x] 2.2 Write `backend/.env.example`
- [x] 2.3 Implement `backend/aws_client.py` — full boto3 + demo mock implementations
- [x] 2.4 Implement `backend/sample_docs.py` — 3 rich sample documents + pre-seeded tasks
- [x] 2.5 Implement `backend/tools.py` — 5 deterministic tool functions with DynamoDB integration
- [x] 2.6 Implement `backend/agent_engine.py` — full agentic Bedrock loop with trace recording
- [x] 2.7 Implement `backend/main.py` — FastAPI app with all 8 endpoints

## Phase 3: Frontend Core
- [x] 3.1 Write `frontend/package.json` with React 18, Vite, Tailwind, lucide-react
- [x] 3.2 Write `frontend/vite.config.ts` and `frontend/tailwind.config.js`
- [x] 3.3 Write `frontend/index.html`
- [x] 3.4 Write `frontend/src/main.tsx`
- [x] 3.5 Implement `frontend/src/api/client.ts` — typed API client for all 8 endpoints
- [x] 3.6 Implement `frontend/src/hooks/useAppState.tsx` — AppContext + useReducer
- [x] 3.7 Implement `frontend/src/components/Header.tsx`
- [x] 3.8 Implement `frontend/src/components/StudentProfile.tsx`
- [x] 3.9 Implement `frontend/src/components/UploadZone.tsx`
- [x] 3.10 Implement `frontend/src/components/SampleDocPills.tsx`
- [x] 3.11 Implement `frontend/src/components/DeadlinesTab.tsx`
- [x] 3.12 Implement `frontend/src/components/AttendanceTab.tsx`
- [x] 3.13 Implement `frontend/src/components/LettersTab.tsx`
- [x] 3.14 Implement `frontend/src/components/AgentCopilot.tsx`
- [x] 3.15 Implement `frontend/src/App.tsx` — root component, context provider, split layout

## Phase 4: Infrastructure
- [x] 4.1 Write `infrastructure/setup_aws.py` — boto3 provisioning script
- [x] 4.2 Write `infrastructure/template.yaml` — AWS SAM template
- [x] 4.3 Write `README.md` — hackathon-ready documentation

## Phase 5: Integration Verification
- [x] 5.1 Verify all Python imports resolve in `backend/`
- [x] 5.2 Verify `npm run build` succeeds in `frontend/`
- [x] 5.3 Verify CORS headers allow `localhost:5173` → `localhost:8000`
- [x] 5.4 Verify Demo Mode returns valid responses for all endpoints
- [x] 5.5 Verify attendance math determinism with edge cases (0 attended, 100% attended)

## Phase 6: Audit Fixes (post-review)
- [x] 6.1 Fix mock Bedrock loop termination — `"type":"tool_use"` → `"toolUse"` key (aws_client.py)
- [x] 6.2 Fix mock Bedrock tool_result detection — `"type":"tool_result"` → `"toolResult"` key (aws_client.py)
- [x] 6.3 Pass `user_id` to `upload_to_s3` from /api/upload endpoint (main.py)
- [x] 6.4 Extract and thread `user_id` through `AgentEngine.run` → `_agentic_loop` → tool calls (agent_engine.py)
- [x] 6.5 Inject `student_id` from `user_id` into every tool_input before dispatch (agent_engine.py)
- [x] 6.6 Remove duplicate Bedrock trace entry per tool call (agent_engine.py)
- [x] 6.7 Guard `tool_result.get()` against non-dict returns with `_get()` helper (agent_engine.py)
- [x] 6.8 Add `import re` to module top of agent_engine.py; remove inner `import re` from `_inject_profile` (agent_engine.py)
- [x] 6.9 Broaden `_inject_profile` regex to handle multi-word and hyphenated names (agent_engine.py)
- [x] 6.10 Convert `SAMPLE_DOCUMENTS` to lazy factory — dates recomputed on every API call (sample_docs.py)
- [x] 6.11 Add `import re` to tools.py top; remove inner imports from `_parse_date_from_line` (tools.py)
- [x] 6.12 Replace `safe_to_skip=999` sentinel with `total` when target_attendance=0 (tools.py)
- [x] 6.13 Fix `letter_type` to use `Literal[...]` enum in `LetterRequest` Pydantic model (main.py)
- [x] 6.14 Add `Literal` import and fix `file.filename` potential None AttributeError in upload endpoint (main.py)
- [x] 6.15 Remove dead `user_id = "demo_user"` variable from sample endpoint (main.py)
- [x] 6.16 Sync `AttendanceTab` local `report` state to `state.attendanceReport` via `useEffect` (AttendanceTab.tsx)
- [x] 6.17 Escape HTML before markdown substitution in `formatResponse` to prevent XSS (AgentCopilot.tsx)
- [x] 6.18 Wrap `loadTasks` in `useCallback`; add correct deps to both `useEffect` calls (DeadlinesTab.tsx)
- [x] 6.19 Rename `print()` → `handlePrint()` to avoid shadowing `window.print` (LettersTab.tsx)
- [x] 6.20 Fix `request()` error handler to only parse JSON when Content-Type confirms it (api/client.ts)
- [x] 6.21 Document `VITE_API_URL` in `frontend/.env.example` (new file)
- [x] 6.22 Replace CORS_ORIGINS placeholder domain with parameterised `FrontendOrigin` in SAM template (template.yaml)
- [x] 6.23 Remove redundant Function-level `DYNAMODB_TABLE` env var from SAM template (template.yaml)
- [x] 6.24 Replace no-op Textract/Bedrock health checks with real API calls (aws_client.py)
