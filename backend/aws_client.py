"""
CampusFlow — AWS Client with seamless Demo Mode fallback.
When AWS_ACCESS_KEY_ID is unset or DEMO_MODE=true, all methods use
realistic mock implementations with authentic simulated latency.
"""

import os
import time
import uuid
import random
import logging
import re
from datetime import datetime
from typing import Any

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────
#  Demo Mode Detection
# ─────────────────────────────────────────────────────────────
def _is_demo_mode() -> bool:
    if os.getenv("DEMO_MODE", "").lower() == "true":
        return True
    key = os.getenv("AWS_ACCESS_KEY_ID", "").strip()
    return not key


# ─────────────────────────────────────────────────────────────
#  Mock Stores (in-memory, process-scoped)
# ─────────────────────────────────────────────────────────────
_mock_s3_store: dict[str, bytes] = {}
_mock_dynamo_store: dict[str, dict] = {}  # key = f"{user_id}#{task_id}"


def _mock_latency(lo: float = 0.3, hi: float = 1.2) -> None:
    time.sleep(random.uniform(lo, hi))


# ─────────────────────────────────────────────────────────────
#  AWS Client
# ─────────────────────────────────────────────────────────────
class AWSClient:
    def __init__(self):
        self.demo_mode = _is_demo_mode()
        self.region = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
        self.bucket_name = os.getenv("S3_BUCKET_NAME", "campusflow-docs-demo")
        self.dynamo_table = os.getenv("DYNAMODB_TABLE", "CampusFlowTasks")
        self.primary_model = os.getenv("BEDROCK_PRIMARY_MODEL", "amazon.nova-pro-v1:0")
        self.fallback_model = os.getenv(
            "BEDROCK_FALLBACK_MODEL", "anthropic.claude-3-5-sonnet-20240620-v1:0"
        )

        if self.demo_mode:
            logger.info("AWSClient initialised in DEMO MODE — no AWS calls will be made.")
            self._s3 = None
            self._textract = None
            self._dynamo = None
            self._bedrock = None
        else:
            import boto3

            session = boto3.Session(
                aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
                aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
                region_name=self.region,
            )
            self._s3 = session.client("s3")
            self._textract = session.client("textract")
            self._dynamo = session.resource("dynamodb")
            self._bedrock = session.client(
                "bedrock-runtime",
                region_name=os.getenv("BEDROCK_REGION", "us-east-1"),
            )
            logger.info("AWSClient initialised in LIVE AWS mode.")

    # ─── S3 ───────────────────────────────────────────────────
    def upload_to_s3(self, file_bytes: bytes, filename: str, user_id: str = "default") -> dict:
        start = time.time()
        safe_name = re.sub(r"[^a-zA-Z0-9._-]", "_", filename)
        key = f"uploads/{user_id}/{int(time.time())}_{safe_name}"

        if self.demo_mode:
            _mock_latency(0.5, 1.0)
            _mock_s3_store[key] = file_bytes
            url = f"https://campusflow-demo.s3.amazonaws.com/{key}"
        else:
            try:
                self._s3.put_object(
                    Bucket=self.bucket_name,
                    Key=key,
                    Body=file_bytes,
                    ServerSideEncryption="AES256",
                    ContentType=self._guess_content_type(filename),
                )
                url = f"https://{self.bucket_name}.s3.{self.region}.amazonaws.com/{key}"
            except Exception as e:
                logger.error("S3 upload failed: %s", e)
                raise

        latency_ms = int((time.time() - start) * 1000)
        logger.info("S3 upload OK: key=%s latency=%dms demo=%s", key, latency_ms, self.demo_mode)
        return {"key": key, "url": url, "bucket": self.bucket_name, "latency_ms": latency_ms}

    # ─── Textract ─────────────────────────────────────────────
    def extract_text_textract(self, file_bytes: bytes, filename: str) -> dict:
        start = time.time()

        if self.demo_mode:
            _mock_latency(0.8, 2.0)
            # Lightweight heuristic extraction from bytes interpreted as text
            try:
                raw_text = file_bytes.decode("utf-8", errors="replace")
            except Exception:
                raw_text = "(binary content — demo mode text extraction)"

            # Extract simple key-value pairs via regex
            tables = self._demo_extract_tables(raw_text)
            blocks_count = max(50, len(raw_text) // 80)
            result = {
                "raw_text": raw_text,
                "tables": tables,
                "blocks_count": blocks_count,
                "source": "demo_mock",
            }
        else:
            try:
                resp = self._textract.detect_document_text(Document={"Bytes": file_bytes})
                raw_text = " ".join(
                    b["Text"] for b in resp.get("Blocks", []) if b["BlockType"] == "LINE"
                )
                tables = self._extract_textract_tables(resp.get("Blocks", []))
                result = {
                    "raw_text": raw_text,
                    "tables": tables,
                    "blocks_count": len(resp.get("Blocks", [])),
                    "source": "aws_textract",
                }
            except Exception as e:
                logger.error("Textract failed: %s — falling back to raw decode", e)
                try:
                    raw_text = file_bytes.decode("utf-8", errors="replace")
                except Exception:
                    raw_text = ""
                result = {
                    "raw_text": raw_text,
                    "tables": [],
                    "blocks_count": 0,
                    "source": "fallback_decode",
                }

        result["latency_ms"] = int((time.time() - start) * 1000)
        logger.info(
            "Textract extraction: blocks=%d latency=%dms",
            result["blocks_count"],
            result["latency_ms"],
        )
        return result

    # ─── DynamoDB ─────────────────────────────────────────────
    def save_task_dynamodb(self, task: dict) -> bool:
        start = time.time()
        if self.demo_mode:
            _mock_latency(0.2, 0.6)
            store_key = f"{task['user_id']}#{task['task_id']}"
            _mock_dynamo_store[store_key] = task
        else:
            try:
                table = self._dynamo.Table(self.dynamo_table)
                table.put_item(Item=task)
            except Exception as e:
                logger.error("DynamoDB put_item failed: %s", e)
                return False

        latency_ms = int((time.time() - start) * 1000)
        logger.debug("DynamoDB save: task_id=%s latency=%dms", task.get("task_id"), latency_ms)
        return True

    def get_tasks_dynamodb(self, user_id: str) -> list[dict]:
        start = time.time()
        if self.demo_mode:
            _mock_latency(0.3, 0.8)
            tasks = [
                v for k, v in _mock_dynamo_store.items() if k.startswith(f"{user_id}#")
            ]
        else:
            try:
                from boto3.dynamodb.conditions import Key

                table = self._dynamo.Table(self.dynamo_table)
                resp = table.query(KeyConditionExpression=Key("user_id").eq(user_id))
                tasks = resp.get("Items", [])
            except Exception as e:
                logger.error("DynamoDB query failed: %s", e)
                tasks = []

        # Sort by due_date ascending
        tasks.sort(key=lambda t: t.get("due_date", "9999-99-99"))
        latency_ms = int((time.time() - start) * 1000)
        logger.debug("DynamoDB get_tasks: count=%d latency=%dms", len(tasks), latency_ms)
        return tasks

    def toggle_task_dynamodb(self, user_id: str, task_id: str) -> dict:
        start = time.time()
        if self.demo_mode:
            _mock_latency(0.2, 0.5)
            store_key = f"{user_id}#{task_id}"
            task = _mock_dynamo_store.get(store_key)
            if task:
                task["completed"] = not task.get("completed", False)
                _mock_dynamo_store[store_key] = task
                new_state = task["completed"]
            else:
                new_state = True
        else:
            try:
                from boto3.dynamodb.conditions import Key

                table = self._dynamo.Table(self.dynamo_table)
                # Fetch current state
                resp = table.get_item(Key={"user_id": user_id, "task_id": task_id})
                current = resp.get("Item", {}).get("completed", False)
                new_state = not current
                table.update_item(
                    Key={"user_id": user_id, "task_id": task_id},
                    UpdateExpression="SET completed = :c",
                    ExpressionAttributeValues={":c": new_state},
                )
            except Exception as e:
                logger.error("DynamoDB toggle failed: %s", e)
                new_state = True

        latency_ms = int((time.time() - start) * 1000)
        return {"task_id": task_id, "completed": new_state, "latency_ms": latency_ms}

    # ─── Bedrock ──────────────────────────────────────────────
    def invoke_bedrock_converse(
        self,
        messages: list[dict],
        tools: list[dict],
        system_prompt: str,
        model_id: str | None = None,
    ) -> dict:
        start = time.time()
        target_model = model_id or self.primary_model

        if self.demo_mode:
            result = self._mock_bedrock_converse(messages, tools)
        else:
            try:
                result = self._live_bedrock_converse(messages, tools, system_prompt, target_model)
            except Exception as e:
                if target_model != self.fallback_model:
                    logger.warning(
                        "Primary model %s failed (%s), trying fallback %s",
                        target_model,
                        e,
                        self.fallback_model,
                    )
                    try:
                        result = self._live_bedrock_converse(
                            messages, tools, system_prompt, self.fallback_model
                        )
                    except Exception as e2:
                        logger.error("Fallback model also failed: %s", e2)
                        raise
                else:
                    raise

        result["latency_ms"] = int((time.time() - start) * 1000)
        return result

    def _live_bedrock_converse(
        self, messages: list[dict], tools: list[dict], system_prompt: str, model_id: str
    ) -> dict:
        kwargs: dict[str, Any] = {
            "modelId": model_id,
            "messages": messages,
            "system": [{"text": system_prompt}],
            "inferenceConfig": {"maxTokens": 4096, "temperature": 0.3},
        }
        if tools:
            kwargs["toolConfig"] = {"tools": tools}

        resp = self._bedrock.converse(**kwargs)
        return resp

    def _mock_bedrock_converse(self, messages: list[dict], tools: list[dict]) -> dict:
        """
        Scripted mock that mimics Bedrock tool-use patterns for common CampusFlow prompts.
        Returns a dict shaped like the real Converse API response.
        """
        _mock_latency(0.6, 1.5)

        # Determine which scripted path to take based on last user message
        last_user_text = ""
        for msg in reversed(messages):
            if msg.get("role") == "user":
                for block in msg.get("content", []):
                    if isinstance(block, dict) and block.get("type") == "text":
                        last_user_text = block.get("text", "").lower()
                        break
                    elif isinstance(block, dict) and "text" in block:
                        last_user_text = block.get("text", "").lower()
                        break
                if last_user_text:
                    break

        # Check if this is a toolResult follow-up (loop continuation).
        # The Converse API uses {"toolResult": {...}} dicts, NOT {"type": "tool_result"}.
        has_tool_result = any(
            any(
                isinstance(b, dict) and "toolResult" in b
                for b in msg.get("content", [])
            )
            for msg in messages
            if msg.get("role") == "user"
        )

        # Count how many tool calls have already happened.
        # The Converse API uses {"toolUse": {...}} dicts, NOT {"type": "tool_use"}.
        tool_call_count = sum(
            1
            for msg in messages
            if msg.get("role") == "assistant"
            for b in msg.get("content", [])
            if isinstance(b, dict) and "toolUse" in b
        )

        if has_tool_result and tool_call_count >= 1:
            # After tools have run, produce final text answer
            final_texts = {
                "deadline": "✅ I've extracted all your deadlines and saved them to your task board! Your upcoming assignments and exams are now organized by priority. Check the **Deadlines & Study Roadmap** tab — I've also built a day-by-day study schedule optimized around your 9 AM–5 PM college hours.",
                "attendance": "✅ Attendance audit complete! I've analyzed your subject-wise attendance and computed your bunk budget for each subject. Check the **Attendance Simulator** tab for a detailed breakdown — including exactly how many classes you can safely miss before hitting the 75% threshold.",
                "hackathon": "✅ Great news! I've checked your attendance buffer and drafted your official On-Duty leave letter for the hackathon. Your OD letter is ready in the **Campus Letters** tab — just fill in any remaining details and submit it to your Faculty Advisor.",
                "letter": "✅ Your formal letter has been drafted and saved to the **Campus Letters** tab. It's formatted with the official institute header and pre-populated with your profile details. You can copy, print, or download it as a text file.",
                "policy": "✅ Based on the campus documents, the minimum attendance requirement is **75%** in each subject. Students between 65–74% may apply for condonation with valid documentation. OD leaves for approved events (like hackathons) count as Present. Below 65% results in detention from exams.",
                "roadmap": "✅ Your study roadmap is ready! I've built a balanced day-by-day schedule that respects your college hours (9 AM–5 PM) and prioritizes subjects by exam proximity. Each day has focused 2-hour study blocks. Check the **Deadlines & Study Roadmap** tab.",
            }
            # Pick the best matching final text
            for keyword, text in final_texts.items():
                if keyword in last_user_text or keyword in str(messages).lower():
                    return _make_text_response(text)
            return _make_text_response(
                "✅ Task completed successfully! I've processed your request and updated your workspace. Check the tabs on the left panel to see the results — your deadlines, attendance data, and any generated letters have been saved and are ready to view."
            )

        # First call — decide which tool to invoke based on prompt keywords
        combined = last_user_text + " " + str(messages).lower()

        available_tool_names = [t.get("toolSpec", {}).get("name", "") for t in tools]

        if any(w in combined for w in ["syllabus", "deadline", "assignment", "upload", "process"]):
            if "extract_and_save_deadlines" in available_tool_names:
                return _make_tool_use_response(
                    "extract_and_save_deadlines",
                    {
                        "document_text": "Sample syllabus content with assignments and exam dates",
                        "student_id": "demo_user",
                    },
                )

        if any(w in combined for w in ["roadmap", "study", "schedule", "plan"]):
            if "generate_study_and_lab_roadmap" in available_tool_names:
                return _make_tool_use_response(
                    "generate_study_and_lab_roadmap",
                    {
                        "student_id": "demo_user",
                        "days_ahead": 14,
                        "daily_study_hours": 4,
                    },
                )

        if any(w in combined for w in ["attendance", "bunk", "skip", "75%", "percent", "miss"]):
            if "audit_attendance_buffer" in available_tool_names:
                return _make_tool_use_response(
                    "audit_attendance_buffer",
                    {
                        "subjects": [
                            {"name": "AEM (CS101)", "attended": 18, "total": 24, "weekly": 6},
                            {"name": "LDP (CS102)", "attended": 20, "total": 26, "weekly": 6},
                            {"name": "CEP (CS103)", "attended": 14, "total": 18, "weekly": 4},
                            {"name": "ED (CS104)", "attended": 15, "total": 20, "weekly": 4},
                            {"name": "LDP Lab (CS105L)", "attended": 8, "total": 10, "weekly": 3},
                        ],
                        "target_percentage": 75.0,
                    },
                )

        if any(w in combined for w in ["hackathon", "od", "duty", "leave", "letter", "bonafide", "medical", "extension"]):
            letter_type = "hackathon_od"
            if "medical" in combined:
                letter_type = "medical_leave"
            elif "bonafide" in combined:
                letter_type = "bonafide"
            elif "extension" in combined or "fee" in combined:
                letter_type = "fee_extension"

            # First check attendance, then draft letter
            if "audit_attendance_buffer" in available_tool_names and tool_call_count == 0:
                return _make_tool_use_response(
                    "audit_attendance_buffer",
                    {
                        "subjects": [
                            {"name": "AEM (CS101)", "attended": 18, "total": 24, "weekly": 6},
                            {"name": "LDP (CS102)", "attended": 20, "total": 26, "weekly": 6},
                            {"name": "CEP (CS103)", "attended": 14, "total": 18, "weekly": 4},
                            {"name": "ED (CS104)", "attended": 15, "total": 20, "weekly": 4},
                        ],
                        "target_percentage": 75.0,
                    },
                )
            elif "draft_official_campus_letter" in available_tool_names:
                return _make_tool_use_response(
                    "draft_official_campus_letter",
                    {
                        "letter_type": letter_type,
                        "event_name": "AWS Build-On India National Hackathon 2026",
                        "start_date": "2026-12-26",
                        "end_date": "2026-12-28",
                        "reason": "National-level AWS hackathon participation representing the institute",
                    },
                )

        if any(w in combined for w in ["policy", "rule", "regulation", "credit", "exam rule"]):
            if "query_campus_policy" in available_tool_names:
                return _make_tool_use_response(
                    "query_campus_policy",
                    {"question": last_user_text or "What is the attendance policy?"},
                )

        # Default: general help text
        return _make_text_response(
            "👋 Hello! I'm your CampusFlow AI agent powered by Amazon Bedrock. I can help you:\n\n"
            "• **Process documents** — Upload a syllabus or timetable and I'll extract all deadlines\n"
            "• **Plan your studies** — I'll build a balanced day-by-day roadmap\n"
            "• **Check attendance** — Ask me 'Can I attend the hackathon?' and I'll compute your bunk buffer\n"
            "• **Draft letters** — OD leave, medical leave, bonafide certificates, and more\n\n"
            "Try uploading a sample document or ask: *\"I have a 3-day hackathon next week — check my attendance and draft my OD letter\"*"
        )

    # ─── Health Check ─────────────────────────────────────────
    def health_check(self) -> dict:
        services: dict[str, str] = {}
        if self.demo_mode:
            return {
                "status": "demo",
                "demo_mode": True,
                "services": {
                    "s3": "demo",
                    "textract": "demo",
                    "dynamodb": "demo",
                    "bedrock": "demo",
                },
            }

        # S3
        try:
            self._s3.head_bucket(Bucket=self.bucket_name)
            services["s3"] = "ok"
        except Exception as e:
            services["s3"] = f"error: {type(e).__name__}"

        # DynamoDB
        try:
            table = self._dynamo.Table(self.dynamo_table)
            table.load()
            services["dynamodb"] = "ok"
        except Exception as e:
            services["dynamodb"] = f"error: {type(e).__name__}"

        # Textract — cheapest call that proves connectivity without consuming quota
        try:
            self._textract.get_document_text_detection(JobId="healthcheck-noop")
        except Exception as e:
            code = getattr(e, "response", {}).get("Error", {}).get("Code", "") if hasattr(e, "response") else type(e).__name__
            # InvalidJobIdException means the API is reachable and auth is valid
            if code in ("InvalidJobIdException", "InvalidParameterException"):
                services["textract"] = "ok"
            else:
                services["textract"] = f"error: {code}"

        # Bedrock — list models to verify credentials and regional access
        try:
            self._bedrock.list_foundation_models(byOutputModality="TEXT")
            services["bedrock"] = "ok"
        except Exception as e:
            code = getattr(e, "response", {}).get("Error", {}).get("Code", "") if hasattr(e, "response") else type(e).__name__
            services["bedrock"] = f"error: {code}"

        overall = "ok" if all(v == "ok" for v in services.values()) else "degraded"
        return {"status": overall, "demo_mode": False, "services": services}

    # ─── Helpers ──────────────────────────────────────────────
    @staticmethod
    def _guess_content_type(filename: str) -> str:
        ext = filename.rsplit(".", 1)[-1].lower()
        return {
            "pdf": "application/pdf",
            "jpg": "image/jpeg",
            "jpeg": "image/jpeg",
            "png": "image/png",
            "webp": "image/webp",
        }.get(ext, "application/octet-stream")

    @staticmethod
    def _demo_extract_tables(text: str) -> list[dict]:
        """Extract simple tables heuristically from text."""
        tables = []
        lines = text.split("\n")
        table_lines = [l for l in lines if "|" in l and len(l.strip()) > 3]
        if table_lines:
            tables.append({"type": "detected", "rows": len(table_lines), "sample": table_lines[:3]})
        return tables

    @staticmethod
    def _extract_textract_tables(blocks: list[dict]) -> list[dict]:
        """Extract table data from Textract CELL blocks."""
        tables = []
        table_blocks = [b for b in blocks if b["BlockType"] == "TABLE"]
        for tb in table_blocks[:3]:  # limit to first 3 tables
            cells = []
            for rel in tb.get("Relationships", []):
                if rel["Type"] == "CHILD":
                    for cid in rel["Ids"][:20]:
                        cell = next((b for b in blocks if b["Id"] == cid), None)
                        if cell and cell["BlockType"] == "CELL":
                            cells.append(
                                {
                                    "row": cell.get("RowIndex"),
                                    "col": cell.get("ColumnIndex"),
                                    "text": cell.get("Text", ""),
                                }
                            )
            tables.append({"cells": cells})
        return tables


# ─────────────────────────────────────────────────────────────
#  Response builder helpers
# ─────────────────────────────────────────────────────────────
def _make_text_response(text: str) -> dict:
    return {
        "output": {"message": {"role": "assistant", "content": [{"text": text}]}},
        "stopReason": "end_turn",
        "usage": {"inputTokens": 100, "outputTokens": len(text) // 4},
    }


def _make_tool_use_response(tool_name: str, tool_input: dict) -> dict:
    return {
        "output": {
            "message": {
                "role": "assistant",
                "content": [
                    {
                        "toolUse": {
                            "toolUseId": str(uuid.uuid4()),
                            "name": tool_name,
                            "input": tool_input,
                        }
                    }
                ],
            }
        },
        "stopReason": "tool_use",
        "usage": {"inputTokens": 150, "outputTokens": 50},
    }
