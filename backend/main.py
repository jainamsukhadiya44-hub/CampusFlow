"""
CampusFlow — FastAPI Application
Backend on port 8000. CORS allows localhost:5173.
"""

import os
import logging
from contextlib import asynccontextmanager
from typing import Optional, Literal

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field

# Load .env if present
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from aws_client import AWSClient
from agent_engine import AgentEngine
from sample_docs import SAMPLE_DOCUMENTS
from tools import audit_attendance_buffer, draft_official_campus_letter

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("campusflow")

# ─────────────────────────────────────────────────────────────
#  App Lifespan — initialise AWS client once
# ─────────────────────────────────────────────────────────────
aws: AWSClient = None  # type: ignore
agent: AgentEngine = None  # type: ignore


@asynccontextmanager
async def lifespan(app: FastAPI):
    global aws, agent
    aws = AWSClient()
    agent = AgentEngine(aws)
    logger.info(
        "CampusFlow started — demo_mode=%s bucket=%s table=%s",
        aws.demo_mode,
        aws.bucket_name,
        aws.dynamo_table,
    )
    yield
    logger.info("CampusFlow shutting down.")


app = FastAPI(
    title="CampusFlow API",
    version="1.0.0",
    description="Autonomous AI agent for student campus workflow automation",
    lifespan=lifespan,
)

# CORS
_cors_origins_raw = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
)
_cors_origins = [o.strip() for o in _cors_origins_raw.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─────────────────────────────────────────────────────────────
#  Pydantic Models
# ─────────────────────────────────────────────────────────────
class StudentProfile(BaseModel):
    model_config = ConfigDict(extra="allow")
    name: str = "Student"
    enrollment_no: str = "XXXXXX"
    branch: str = "Computer Science & Engineering"
    semester: str = "I"
    target_attendance: float = Field(default=75.0, ge=0.0, le=100.0)


class ChatRequest(BaseModel):
    message: str
    document_text: Optional[str] = ""
    student_profile: Optional[StudentProfile] = None
    history: Optional[list[dict]] = []
    user_id: Optional[str] = "demo_user"


class TaskToggleRequest(BaseModel):
    user_id: str = "demo_user"


class SubjectAttendance(BaseModel):
    name: str
    attended: int = Field(ge=0)
    total: int = Field(ge=1)
    weekly: int = Field(default=4, ge=0)


class AttendanceSimulateRequest(BaseModel):
    subjects: list[SubjectAttendance]
    target_percentage: float = Field(default=75.0, ge=0.0, le=100.0)
    hackathon_days: int = Field(default=0, ge=0, le=30)
    classes_per_day: int = Field(default=2, ge=0, le=20)


class LetterRequest(BaseModel):
    letter_type: Literal["hackathon_od", "medical_leave", "bonafide", "fee_extension"] = "hackathon_od"
    student_name: str = "Student Name"
    enrollment_no: str = "XXXXXX"
    branch: str = "Computer Science & Engineering"
    semester: str = "I"
    event_name: Optional[str] = ""
    start_date: Optional[str] = ""
    end_date: Optional[str] = ""
    reason: Optional[str] = ""
    target_percentage: float = 75.0


# ─────────────────────────────────────────────────────────────
#  Endpoints
# ─────────────────────────────────────────────────────────────

# ── GET /api/health ───────────────────────────────────────────
@app.get("/api/health")
async def health():
    result = aws.health_check()
    return {
        "status": result["status"],
        "demo_mode": result["demo_mode"],
        "services": result["services"],
        "version": "1.0.0",
        "bucket": aws.bucket_name,
        "table": aws.dynamo_table,
    }


# ── POST /api/upload ──────────────────────────────────────────
@app.post("/api/upload")
async def upload_document(file: UploadFile = File(...), user_id: str = "demo_user"):
    # Validate file type
    allowed_types = {
        "application/pdf",
        "image/jpeg",
        "image/jpg",
        "image/png",
        "image/webp",
    }
    content_type = file.content_type or ""
    if content_type not in allowed_types and not any(
        (file.filename or "").lower().endswith(ext) for ext in [".pdf", ".jpg", ".jpeg", ".png", ".webp"]
    ):
        raise HTTPException(
            status_code=400,
            detail={"error": "Unsupported file type", "allowed": list(allowed_types)},
        )

    file_bytes = await file.read()
    if len(file_bytes) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail={"error": "File too large", "max_size_mb": 10},
        )

    try:
        # Upload to S3 — pass user_id so each student's files are namespaced
        s3_result = aws.upload_to_s3(file_bytes, file.filename or "upload.pdf", user_id=user_id)

        # Extract text via Textract
        textract_result = aws.extract_text_textract(file_bytes, file.filename or "upload.pdf")

        return {
            "file_key": s3_result["key"],
            "s3_url": s3_result["url"],
            "text": textract_result["raw_text"],
            "tables": textract_result.get("tables", []),
            "blocks_count": textract_result.get("blocks_count", 0),
            "s3_latency_ms": s3_result.get("latency_ms", 0),
            "textract_latency_ms": textract_result.get("latency_ms", 0),
            "source": textract_result.get("source", "unknown"),
            "filename": file.filename,
        }
    except Exception as e:
        logger.error("Upload error: %s", e)
        raise HTTPException(status_code=500, detail={"error": str(e)})


# ── GET /api/sample/{sample_id} ───────────────────────────────
@app.get("/api/sample/{sample_id}")
async def get_sample_document(sample_id: str):
    if sample_id not in SAMPLE_DOCUMENTS:
        raise HTTPException(
            status_code=404,
            detail={"error": f"Sample {sample_id!r} not found", "valid_ids": ["1", "2", "3"]},
        )

    doc = SAMPLE_DOCUMENTS[sample_id]

    # Pre-seed tasks into DynamoDB (mock or live) so tabs load with data immediately.
    # Tasks in sample_docs.py already carry user_id="demo_user".
    seeded = 0
    for task in doc.get("pre_seeded_tasks", []):
        if aws.save_task_dynamodb(task):
            seeded += 1

    return {
        "sample_id": sample_id,
        "name": doc["name"],
        "description": doc["description"],
        "text": doc["text"],
        "tasks_seeded": seeded,
        "icon": doc.get("icon", "FileText"),
        "color": doc.get("color", "indigo"),
    }


# ── POST /api/agent/chat ──────────────────────────────────────
@app.post("/api/agent/chat")
async def agent_chat(req: ChatRequest):
    try:
        profile_dict = req.student_profile.model_dump() if req.student_profile else {}

        agent_resp = agent.run(
            {
                "message": req.message,
                "document_text": req.document_text or "",
                "student_profile": profile_dict,
                "history": req.history or [],
                "user_id": req.user_id or "demo_user",
            }
        )

        return agent_resp.to_dict()

    except Exception as e:
        logger.error("Agent chat error: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail={"error": str(e)})


# ── GET /api/tasks ────────────────────────────────────────────
@app.get("/api/tasks")
async def get_tasks(user_id: str = "demo_user"):
    tasks = aws.get_tasks_dynamodb(user_id)
    return {"tasks": tasks, "count": len(tasks), "user_id": user_id}


# ── PUT /api/tasks/{task_id}/toggle ───────────────────────────
@app.put("/api/tasks/{task_id}/toggle")
async def toggle_task(task_id: str, req: TaskToggleRequest):
    result = aws.toggle_task_dynamodb(req.user_id, task_id)
    return result


# ── POST /api/attendance/simulate ─────────────────────────────
@app.post("/api/attendance/simulate")
async def simulate_attendance(req: AttendanceSimulateRequest):
    subjects_dicts = [s.model_dump() for s in req.subjects]
    result = audit_attendance_buffer(
        {
            "subjects": subjects_dicts,
            "target_percentage": req.target_percentage,
            "hackathon_days": req.hackathon_days,
            "classes_per_day": req.classes_per_day,
        },
        aws,
    )
    return result


# ── POST /api/letters/generate ────────────────────────────────
@app.post("/api/letters/generate")
async def generate_letter(req: LetterRequest):
    result = draft_official_campus_letter(req.model_dump(), aws)
    return result


# ── GET / (root ping) ─────────────────────────────────────────
@app.get("/")
async def root():
    return {
        "app": "CampusFlow",
        "version": "1.0.0",
        "status": "running",
        "demo_mode": aws.demo_mode if aws else True,
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

# AWS Lambda handler (used by SAM/serverless deployment via Mangum)
try:
    from mangum import Mangum
    handler = Mangum(app, lifespan="off")
except ImportError:
    # Mangum is optional — only needed for Lambda deployment
    handler = None  # type: ignore
