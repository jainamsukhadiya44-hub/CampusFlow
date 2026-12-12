---
inclusion: always
---

# CampusFlow — Architecture Steering

## Project Identity
- **Name:** CampusFlow
- **Purpose:** Autonomous AI agent for student academic workflow automation
- **Stack:** FastAPI (Python 3.11) + React 18 (TypeScript) + AWS (S3, Textract, DynamoDB, Bedrock)
- **Backend port:** 8000 | **Frontend port:** 5173

## Coding Standards

### Python (Backend)
- Use Python 3.11+ type hints everywhere (`str`, `dict`, `list[T]`, `Optional[T]`)
- Pydantic v2 for all API models (`model_config = ConfigDict(...)`)
- Never use bare `except:` — always catch specific exceptions and log them
- All AWS calls wrapped in `try/except (ClientError, Exception)` with fallback to demo mock
- Use `logging.getLogger(__name__)` — no `print()` in production code
- Environment variables via `os.getenv(KEY, default)` — never hardcoded credentials
- All DynamoDB items must include `user_id`, `task_id`, `created_at` fields
- Latency measurement: `start = time.time()` ... `latency_ms = int((time.time() - start) * 1000)`

### TypeScript (Frontend)
- Strict TypeScript: `"strict": true` in tsconfig
- All API response types defined in `src/api/client.ts`
- No `any` types — use proper interfaces or `unknown` with type guards
- React components: functional only, no class components
- State updates via context actions — no prop drilling beyond 2 levels
- Tailwind classes only — no inline styles, no CSS modules
- `lucide-react` for all icons — no other icon libraries

### AWS Conventions
- S3 bucket: `campusflow-docs-{random_suffix}` (lowercase, no underscores)
- DynamoDB table: `CampusFlowTasks` (PascalCase, no hyphens)
- All S3 keys: `uploads/{user_id}/{timestamp}_{sanitized_filename}`
- Bedrock region: `us-east-1` (Nova Pro availability)
- DynamoDB region: same as `AWS_DEFAULT_REGION` env var (default `us-east-1`)

## Demo Mode Contract
When `DEMO_MODE=true` OR `AWS_ACCESS_KEY_ID` is unset/empty:
- ALL AWS operations use mock implementations
- Mock latency: `time.sleep(random.uniform(0.3, 1.5))` per operation
- Mock Bedrock MUST execute realistic tool-use sequences (not just return text)
- Pre-seeded DynamoDB mock contains at least 6 tasks across 3 subjects
- S3 mock returns a fake URL: `https://campusflow-demo.s3.amazonaws.com/uploads/demo/{key}`

## Agent Tool Contract
Every tool function signature:
```python
def tool_name(input_dict: dict, aws_client: AWSClient) -> dict:
    # Returns: {"result": ..., "summary": str (max 200 chars for trace UI)}
```
Tool dispatcher catches all exceptions and returns `{"error": str, "summary": "Tool failed: {e}"}`.

## UI Color System
```
Background:    slate-900 (#0f172a)
Surface:       slate-800 (#1e293b)
Surface-2:     slate-700 (#334155)
Border:        slate-600 (#475569)
Accent:        indigo-500 (#6366f1)
Accent-hover:  indigo-400 (#818cf8)
Success:       emerald-500 (#10b981)
Warning:       amber-500 (#f59e0b)
Danger:        red-500 (#ef4444)
Text-primary:  slate-50 (#f8fafc)
Text-muted:    slate-400 (#94a3b8)
```

## AWS Service Badge Colors (Tailwind)
- S3: `bg-blue-500/20 text-blue-400 border-blue-500/30`
- Textract: `bg-purple-500/20 text-purple-400 border-purple-500/30`
- Bedrock: `bg-orange-500/20 text-orange-400 border-orange-500/30`
- DynamoDB: `bg-green-500/20 text-green-400 border-green-500/30`
- System: `bg-slate-500/20 text-slate-400 border-slate-500/30`

## Critical Rules
1. NEVER commit AWS credentials to any file
2. NEVER use `TODO` or placeholder comments — implement fully
3. NEVER skip Demo Mode — it must work offline for hackathon judges
4. ALWAYS return structured JSON from API endpoints (never plain text errors)
5. The agent loop MUST handle tool-use correctly: collect ALL toolUse blocks from one response, execute them all, then send all toolResult blocks back in a single user message
6. Attendance math MUST be deterministic — given the same inputs, always produce the same output
