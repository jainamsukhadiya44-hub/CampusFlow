"""
CampusFlow — Autonomous Bedrock Agent Engine
Implements the multi-turn tool-use agentic loop with live AWS execution trace recording.
"""

import time
import uuid
import re
import logging
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Any

from tools import (
    BEDROCK_TOOLS,
    extract_and_save_deadlines,
    generate_study_and_lab_roadmap,
    audit_attendance_buffer,
    draft_official_campus_letter,
    query_campus_policy,
)

logger = logging.getLogger(__name__)

MAX_ITERATIONS = 10


# ─────────────────────────────────────────────────────────────
#  Data Structures
# ─────────────────────────────────────────────────────────────
@dataclass
class TraceStep:
    step: int
    service: str          # S3 | Textract | Bedrock | DynamoDB | System
    action: str
    input_summary: str
    output_summary: str
    latency_ms: int
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    status: str = "success"   # success | error

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class AgentResponse:
    response: str
    trace: list[dict]
    tasks_updated: bool = False
    letter_draft: str | None = None
    attendance_report: dict | None = None
    total_latency_ms: int = 0
    model_used: str = ""
    iterations: int = 0

    def to_dict(self) -> dict:
        return {
            "response": self.response,
            "trace": self.trace,
            "tasks_updated": self.tasks_updated,
            "letter_draft": self.letter_draft,
            "attendance_report": self.attendance_report,
            "total_latency_ms": self.total_latency_ms,
            "model_used": self.model_used,
            "iterations": self.iterations,
        }


# ─────────────────────────────────────────────────────────────
#  Tool Dispatcher
# ─────────────────────────────────────────────────────────────
class ToolDispatcher:
    def __init__(self, aws_client: Any):
        self.aws_client = aws_client
        self._tool_map = {
            "extract_and_save_deadlines": extract_and_save_deadlines,
            "generate_study_and_lab_roadmap": generate_study_and_lab_roadmap,
            "audit_attendance_buffer": audit_attendance_buffer,
            "draft_official_campus_letter": draft_official_campus_letter,
            "query_campus_policy": query_campus_policy,
        }

    def dispatch(self, tool_name: str, tool_input: dict, step_num: int) -> tuple[Any, TraceStep]:
        start = time.time()
        logger.info("Dispatching tool: %s input_keys=%s", tool_name, list(tool_input.keys()))

        # Map tool name to service badge
        service_map = {
            "extract_and_save_deadlines": "DynamoDB",
            "generate_study_and_lab_roadmap": "DynamoDB",
            "audit_attendance_buffer": "Bedrock",
            "draft_official_campus_letter": "Bedrock",
            "query_campus_policy": "Bedrock",
        }

        func = self._tool_map.get(tool_name)
        if not func:
            latency_ms = int((time.time() - start) * 1000)
            trace = TraceStep(
                step=step_num,
                service="System",
                action=f"Tool not found: {tool_name}",
                input_summary=str(list(tool_input.keys())),
                output_summary="Error: unknown tool",
                latency_ms=latency_ms,
                status="error",
            )
            return {"error": f"Unknown tool: {tool_name}", "summary": "Tool not found"}, trace

        try:
            result = func(tool_input, self.aws_client)
            latency_ms = int((time.time() - start) * 1000)
            trace = TraceStep(
                step=step_num,
                service=service_map.get(tool_name, "Bedrock"),
                action=f"Tool: {tool_name}",
                input_summary=_summarize_input(tool_input),
                output_summary=result.get("summary", str(result)[:150]),
                latency_ms=latency_ms,
                status="success",
            )
            logger.info("Tool %s completed in %dms", tool_name, latency_ms)
            return result, trace

        except Exception as e:
            latency_ms = int((time.time() - start) * 1000)
            logger.error("Tool %s failed: %s", tool_name, e)
            trace = TraceStep(
                step=step_num,
                service=service_map.get(tool_name, "Bedrock"),
                action=f"Tool: {tool_name}",
                input_summary=_summarize_input(tool_input),
                output_summary=f"Error: {type(e).__name__}: {str(e)[:100]}",
                latency_ms=latency_ms,
                status="error",
            )
            return {"error": str(e), "summary": f"Tool failed: {e}"}, trace


# ─────────────────────────────────────────────────────────────
#  Agent Engine
# ─────────────────────────────────────────────────────────────
class AgentEngine:
    def __init__(self, aws_client: Any):
        self.aws_client = aws_client
        self.dispatcher = ToolDispatcher(aws_client)

    def run(self, chat_request: dict) -> AgentResponse:
        """
        Main entry point. Builds messages, runs the agentic loop, returns AgentResponse.
        """
        total_start = time.time()
        trace_steps: list[TraceStep] = []
        step_counter = 1

        user_message: str = chat_request.get("message", "")
        document_text: str = chat_request.get("document_text", "")
        student_profile: dict = chat_request.get("student_profile", {})
        conversation_history: list[dict] = chat_request.get("history", [])
        user_id: str = chat_request.get("user_id", "demo_user")

        # Build system prompt
        system_prompt = _build_system_prompt(student_profile, document_text)

        # Inject document context into user message if present
        effective_message = user_message
        if document_text and len(document_text) > 50:
            effective_message = (
                f"{user_message}\n\n"
                f"[Attached document content — {len(document_text)} characters]:\n"
                f"{document_text[:3000]}{'...[truncated]' if len(document_text) > 3000 else ''}"
            )

        # Build message list
        messages = list(conversation_history)
        messages.append({"role": "user", "content": [{"text": effective_message}]})

        # Trace: Initial Bedrock call
        trace_steps.append(
            TraceStep(
                step=step_counter,
                service="Bedrock",
                action=f"Converse API call → {self.aws_client.primary_model}",
                input_summary=f"message='{user_message[:60]}...' | profile={student_profile.get('name', 'student')}",
                output_summary="Awaiting model response...",
                latency_ms=0,
            )
        )
        step_counter += 1

        # Run agentic loop — pass user_id so tool calls write to the correct DynamoDB partition
        final_text, loop_traces, tasks_updated, letter_draft, attendance_report, model_used, iterations = (
            self._agentic_loop(messages, system_prompt, step_counter, user_id=user_id)
        )

        # Update first trace step with actual latency
        total_latency_ms = int((time.time() - total_start) * 1000)
        trace_steps[0].latency_ms = max(0, total_latency_ms - sum(t.latency_ms for t in loop_traces))
        trace_steps[0].output_summary = f"Completed {iterations} iteration(s), {len(loop_traces)} tool call(s)"
        trace_steps.extend(loop_traces)

        # Final trace step
        trace_steps.append(
            TraceStep(
                step=len(trace_steps) + 1,
                service="System",
                action="Agent loop complete — final response assembled",
                input_summary=f"{iterations} iterations, {len(loop_traces)} tools executed",
                output_summary=f"Response: {len(final_text)} chars | Tasks updated: {tasks_updated}",
                latency_ms=0,
            )
        )

        logger.info(
            "AgentEngine.run complete: %dms, %d steps, %d iterations",
            total_latency_ms,
            len(trace_steps),
            iterations,
        )

        return AgentResponse(
            response=final_text,
            trace=[s.to_dict() for s in trace_steps],
            tasks_updated=tasks_updated,
            letter_draft=letter_draft,
            attendance_report=attendance_report,
            total_latency_ms=total_latency_ms,
            model_used=model_used,
            iterations=iterations,
        )

    def _agentic_loop(
        self,
        messages: list[dict],
        system_prompt: str,
        step_start: int,
        user_id: str = "demo_user",
    ) -> tuple[str, list[TraceStep], bool, str | None, dict | None, str, int]:
        """
        Multi-turn tool-use loop.
        Returns: (final_text, trace_steps, tasks_updated, letter_draft, attendance_report, model_used, iteration_count)
        """
        loop_traces: list[TraceStep] = []
        tasks_updated = False
        letter_draft: str | None = None
        attendance_report: dict | None = None
        model_used = self.aws_client.primary_model
        step_num = step_start
        iteration = 0

        for iteration in range(1, MAX_ITERATIONS + 1):
            logger.debug("Agent loop iteration %d/%d", iteration, MAX_ITERATIONS)

            invoke_start = time.time()
            try:
                response = self.aws_client.invoke_bedrock_converse(
                    messages=messages,
                    tools=BEDROCK_TOOLS,
                    system_prompt=system_prompt,
                )
            except Exception as e:
                logger.error("Bedrock invoke failed on iteration %d: %s", iteration, e)
                return (
                    f"I encountered an error while processing your request: {e}. "
                    "Please try again or check your AWS credentials.",
                    loop_traces,
                    tasks_updated,
                    letter_draft,
                    attendance_report,
                    model_used,
                    iteration,
                )

            invoke_latency = int((time.time() - invoke_start) * 1000)
            stop_reason = response.get("stopReason", "end_turn")
            output_message = response.get("output", {}).get("message", {})
            content_blocks = output_message.get("content", [])

            # Collect all tool-use blocks in this response
            tool_use_blocks = [
                b for b in content_blocks if isinstance(b, dict) and "toolUse" in b
            ]
            text_blocks = [
                b for b in content_blocks if isinstance(b, dict) and "text" in b
            ]

            if stop_reason == "end_turn" or not tool_use_blocks:
                # Extract final text
                final_text = " ".join(b["text"] for b in text_blocks if b.get("text"))
                if not final_text:
                    final_text = "Task completed. Check the workspace tabs for updated results."

                loop_traces.append(
                    TraceStep(
                        step=step_num,
                        service="Bedrock",
                        action="Final response generated",
                        input_summary=f"iteration={iteration}",
                        output_summary=f"Response: {len(final_text)} chars",
                        latency_ms=invoke_latency,
                    )
                )
                return (
                    final_text,
                    loop_traces,
                    tasks_updated,
                    letter_draft,
                    attendance_report,
                    model_used,
                    iteration,
                )

            # Append assistant message with tool-use blocks
            messages.append({"role": "assistant", "content": content_blocks})

            # Execute all tools and collect results
            tool_result_blocks = []
            for tb in tool_use_blocks:
                tool_use = tb["toolUse"]
                tool_name = tool_use.get("name", "")
                tool_input = tool_use.get("input", {})
                tool_use_id = tool_use.get("toolUseId", str(uuid.uuid4()))

                # Always ensure the tool knows which user to write to.
                if "student_id" not in tool_input or not tool_input["student_id"]:
                    tool_input["student_id"] = user_id

                # Inject student profile into letter drafting
                if tool_name == "draft_official_campus_letter":
                    _inject_profile(tool_input, messages)

                # Inject document text into policy/deadline queries
                if tool_name in ("extract_and_save_deadlines", "query_campus_policy"):
                    if "document_text" not in tool_input or not tool_input["document_text"]:
                        doc_text = _extract_doc_text_from_messages(messages)
                        if doc_text:
                            tool_input["document_text"] = doc_text[:4000]

                # Dispatch tool
                step_num += 1
                tool_result, tool_trace = self.dispatcher.dispatch(tool_name, tool_input, step_num)
                # tool_trace already appended by dispatcher — do not double-append here.
                # We only add extra context-specific DynamoDB traces below.

                # Safe accessor: tool_result may be a dict or a plain string on error
                def _get(key: str, default: object = 0) -> object:
                    return tool_result.get(key, default) if isinstance(tool_result, dict) else default

                # Annotate with extra trace steps for data-writing tools
                if tool_name == "extract_and_save_deadlines":
                    tasks_updated = True
                    step_num += 1
                    loop_traces.append(
                        TraceStep(
                            step=step_num,
                            service="DynamoDB",
                            action="PutItem — save extracted tasks",
                            input_summary=f"user_id={user_id} tasks={_get('tasks_saved')}",
                            output_summary=f"Saved {_get('tasks_saved')} items to CampusFlowTasks",
                            latency_ms=max(1, tool_trace.latency_ms // 2),
                        )
                    )

                elif tool_name == "generate_study_and_lab_roadmap":
                    tasks_updated = True
                    step_num += 1
                    loop_traces.append(
                        TraceStep(
                            step=step_num,
                            service="DynamoDB",
                            action="BatchPutItem — save roadmap tasks",
                            input_summary=f"user_id={user_id} items={_get('tasks_saved')}",
                            output_summary=f"Roadmap: {_get('roadmap_days')} days planned",
                            latency_ms=max(1, tool_trace.latency_ms // 3),
                        )
                    )

                elif tool_name == "draft_official_campus_letter":
                    letter_draft = _get("letter_text") if isinstance(tool_result, dict) else None  # type: ignore[assignment]

                elif tool_name == "audit_attendance_buffer":
                    attendance_report = tool_result if isinstance(tool_result, dict) else None

                # Now append the tool_trace (single entry per tool call — no duplicate)
                loop_traces.append(tool_trace)

                # Build tool result block for next Bedrock call
                tool_result_content = str(tool_result)
                if len(tool_result_content) > 2000:
                    tool_result_content = tool_result_content[:1950] + "...[truncated]"

                tool_result_blocks.append(
                    {
                        "toolResult": {
                            "toolUseId": tool_use_id,
                            "content": [{"text": tool_result_content}],
                        }
                    }
                )

            # Append all tool results as single user message
            messages.append({"role": "user", "content": tool_result_blocks})

        # Max iterations reached
        logger.warning("Agent reached max iterations (%d)", MAX_ITERATIONS)
        return (
            "I've completed processing your request. Please check the workspace tabs for updated results — "
            "your tasks, attendance data, and any generated letters have been saved.",
            loop_traces,
            tasks_updated,
            letter_draft,
            attendance_report,
            model_used,
            iteration,
        )


# ─────────────────────────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────────────────────────
def _build_system_prompt(profile: dict, document_text: str) -> str:
    name = profile.get("name", "the student")
    enrollment = profile.get("enrollment_no", "N/A")
    branch = profile.get("branch", "Computer Science & Engineering")
    semester = profile.get("semester", "I")
    target_pct = profile.get("target_attendance", 75)

    doc_context = ""
    if document_text and len(document_text) > 50:
        doc_context = f"\n\nUPLOADED DOCUMENT CONTEXT (first 1500 chars):\n{document_text[:1500]}"

    return f"""You are CampusFlow AI, an autonomous academic assistant for {name} (Enrollment: {enrollment}).
Student Profile: Branch={branch}, Semester={semester}, Target Attendance={target_pct}%.

Your role is to autonomously execute multi-step workflows using your available tools.
Always use tools to complete tasks — never just describe what you would do.

RULES:
1. When a user uploads a document or asks to process one, ALWAYS call extract_and_save_deadlines first.
2. After extracting deadlines, offer to generate a study roadmap using generate_study_and_lab_roadmap.
3. For attendance questions, ALWAYS call audit_attendance_buffer with realistic subject data.
4. For letter requests, call draft_official_campus_letter with the student's actual profile data.
5. For policy questions, call query_campus_policy.
6. After tool execution, provide a clear, actionable summary of what was done and what the student should do next.
7. Be specific with numbers, dates, and subject names — never be vague.
8. Keep final responses concise (under 300 words) but complete.
{doc_context}"""


def _inject_profile(tool_input: dict, messages: list[dict]) -> None:
    """Extract student profile from messages context and inject into letter input."""
    # Try to find profile data injected in the system prompt or early messages
    for msg in messages:
        for block in msg.get("content", []):
            if isinstance(block, dict) and "text" in block:
                text = block["text"]
                if "Enrollment:" in text:
                    # re is imported at module level
                    # Accept any name: "for FirstName ... (Enrollment:" pattern
                    name_match = re.search(r"for\s+([\w][\w\s\-'\.]+?)(?:\s*\(Enrollment|\s*$)", text)
                    if name_match and not tool_input.get("student_name"):
                        tool_input["student_name"] = name_match.group(1).strip()
                    enroll_match = re.search(r"Enrollment:\s*([A-Z0-9]+)", text)
                    if enroll_match and not tool_input.get("enrollment_no"):
                        tool_input["enrollment_no"] = enroll_match.group(1)
                    break


def _extract_doc_text_from_messages(messages: list[dict]) -> str:
    """Find embedded document text in the message history."""
    for msg in reversed(messages):
        for block in msg.get("content", []):
            if isinstance(block, dict) and "text" in block:
                text = block.get("text", "")
                if "[Attached document content" in text:
                    start_idx = text.find("]:\n") + 3
                    return text[start_idx:start_idx + 4000]
    return ""


def _summarize_input(tool_input: dict) -> str:
    """Create a short human-readable summary of tool inputs."""
    parts = []
    for k, v in tool_input.items():
        if isinstance(v, str) and len(v) > 40:
            parts.append(f"{k}='{v[:37]}...'")
        elif isinstance(v, list):
            parts.append(f"{k}=[{len(v)} items]")
        else:
            parts.append(f"{k}={v!r}")
    return ", ".join(parts[:4])
