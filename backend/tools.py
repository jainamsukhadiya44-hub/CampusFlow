"""
CampusFlow — Deterministic Tool Functions
These are the 5 tools callable by the Bedrock agent.
All attendance math is deterministic: same inputs always produce same outputs.
"""

import math
import re
import uuid
import logging
from datetime import datetime, timedelta
from typing import Any

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────
#  Tool 1: Extract & Save Deadlines
# ─────────────────────────────────────────────────────────────
def extract_and_save_deadlines(tool_input: dict, aws_client: Any) -> dict:
    """
    Parse deadlines from document text and save them to DynamoDB.
    Returns list of saved tasks with priority ranking.
    """
    text: str = tool_input.get("document_text", "")
    student_id: str = tool_input.get("student_id", "demo_user")
    target_pct: float = float(tool_input.get("target_percentage", 75.0))

    today = datetime.now().date()
    tasks = []

    # Keyword patterns that signal deadlines
    deadline_patterns = [
        ("assignment", "ASSIGNMENT", "MEDIUM"),
        ("Assignment", "ASSIGNMENT", "MEDIUM"),
        ("lab practical", "LAB", "HIGH"),
        ("Lab Practical", "LAB", "HIGH"),
        ("Lab Experiment", "LAB", "MEDIUM"),
        ("Mid-Sem Exam", "EXAM", "HIGH"),
        ("mid-sem exam", "EXAM", "HIGH"),
        ("Exam —", "EXAM", "HIGH"),
        ("exam", "EXAM", "HIGH"),
        ("Submission:", "SUBMISSION", "MEDIUM"),
        ("submission", "SUBMISSION", "MEDIUM"),
        ("Due:", "ASSIGNMENT", "MEDIUM"),
        ("due:", "ASSIGNMENT", "MEDIUM"),
        ("Tutorial Sheet", "SUBMISSION", "MEDIUM"),
    ]

    lines = text.split("\n")
    for line in lines:
        line_stripped = line.strip()
        if not line_stripped or len(line_stripped) < 10:
            continue

        # Try to parse a date from the line
        parsed_date = _parse_date_from_line(line_stripped)
        if not parsed_date:
            continue

        # Determine task type
        task_type = "ASSIGNMENT"
        priority = "MEDIUM"
        for pattern, t_type, pri in deadline_patterns:
            if pattern.lower() in line_stripped.lower():
                task_type = t_type
                priority = pri
                break

        # Raise priority for items due within 5 days
        days_until = (parsed_date - today).days
        if days_until <= 3:
            priority = "HIGH"
        elif days_until <= 7 and priority == "LOW":
            priority = "MEDIUM"

        # Extract subject hint
        subject = _extract_subject(line_stripped)

        # Build title from the line
        title = line_stripped
        # Remove date strings from title
        for date_fmt in [
            parsed_date.strftime("%d %B %Y"),
            parsed_date.strftime("%B %d, %Y"),
            parsed_date.strftime("%Y-%m-%d"),
        ]:
            title = title.replace(date_fmt, "").strip().strip(":—-").strip()
        if len(title) > 80:
            title = title[:77] + "..."

        task = {
            "task_id": str(uuid.uuid4()),
            "user_id": student_id,
            "title": title or f"{task_type.title()} due {parsed_date}",
            "subject": subject,
            "due_date": parsed_date.isoformat(),
            "priority": priority,
            "task_type": task_type,
            "completed": False,
            "created_at": datetime.now().isoformat(),
        }
        tasks.append(task)

    # Deduplicate by similarity of title
    tasks = _deduplicate_tasks(tasks)

    # Save to DynamoDB
    saved_count = 0
    for task in tasks:
        if aws_client.save_task_dynamodb(task):
            saved_count += 1

    # Build urgency summary
    high_count = sum(1 for t in tasks if t["priority"] == "HIGH")
    urgent = [t["title"] for t in tasks if t["priority"] == "HIGH"][:3]

    summary = f"Extracted {len(tasks)} deadlines ({high_count} HIGH priority), saved {saved_count} to DynamoDB"
    logger.info(summary)

    return {
        "tasks_extracted": len(tasks),
        "tasks_saved": saved_count,
        "high_priority_count": high_count,
        "urgent_tasks": urgent,
        "tasks": tasks[:10],
        "summary": summary,
    }


# ─────────────────────────────────────────────────────────────
#  Tool 2: Generate Study & Lab Roadmap
# ─────────────────────────────────────────────────────────────
def generate_study_and_lab_roadmap(tool_input: dict, aws_client: Any) -> dict:
    """
    Build a realistic day-by-day study schedule balanced around 9 AM–5 PM college hours.
    Saves roadmap tasks to DynamoDB.
    """
    student_id: str = tool_input.get("student_id", "demo_user")
    days_ahead: int = int(tool_input.get("days_ahead", 14))
    daily_study_hours: int = int(tool_input.get("daily_study_hours", 4))

    today = datetime.now().date()
    subjects = [
        {"name": "AEM (CS101)", "daily_target_pages": 15, "type": "theory"},
        {"name": "LDP (CS102)", "daily_target_pages": 10, "type": "theory+lab"},
        {"name": "CEP (CS103)", "daily_target_pages": 8, "type": "theory"},
        {"name": "ED (CS104)", "daily_target_pages": 2, "type": "drawing"},
        {"name": "LDP Lab (CS105L)", "daily_target_pages": 0, "type": "lab"},
    ]

    roadmap_tasks = []
    day_slot = 0

    for day_offset in range(days_ahead):
        study_date = today + timedelta(days=day_offset)
        weekday = study_date.weekday()  # 0=Mon, 6=Sun

        # Skip Sundays; reduced schedule on Saturdays
        if weekday == 6:
            continue

        is_saturday = weekday == 5
        available_hours = 2 if is_saturday else daily_study_hours

        # Rotate through subjects
        day_subjects = subjects[day_slot % len(subjects) : day_slot % len(subjects) + 2]
        if not day_subjects:
            day_subjects = subjects[:2]
        day_slot += 1

        for subj in day_subjects:
            if available_hours <= 0:
                break

            if subj["type"] == "drawing":
                activity = f"Complete 1 ED drawing sheet practice"
                hours = 1
            elif subj["type"] == "lab":
                activity = f"Write and test 2 C programs for upcoming lab"
                hours = 1
            else:
                activity = f"Study {subj['name']} — revise notes and attempt 10 practice problems"
                hours = 2

            task = {
                "task_id": str(uuid.uuid4()),
                "user_id": student_id,
                "title": f"[Day {day_offset+1}] {activity}",
                "subject": subj["name"],
                "due_date": study_date.isoformat(),
                "priority": "LOW",
                "task_type": "ASSIGNMENT",
                "completed": False,
                "created_at": datetime.now().isoformat(),
                "roadmap_day": day_offset + 1,
            }
            roadmap_tasks.append(task)
            available_hours -= hours

    # Save to DynamoDB
    saved_count = 0
    for task in roadmap_tasks[:20]:  # Limit to 20 roadmap items
        if aws_client.save_task_dynamodb(task):
            saved_count += 1

    summary = f"Generated {len(roadmap_tasks)}-task roadmap over {days_ahead} days, saved {saved_count} items"
    logger.info(summary)

    return {
        "roadmap_days": days_ahead,
        "tasks_generated": len(roadmap_tasks),
        "tasks_saved": saved_count,
        "daily_study_hours": daily_study_hours,
        "roadmap_preview": [
            {"day": t["roadmap_day"], "date": t["due_date"], "title": t["title"]}
            for t in roadmap_tasks[:7]
        ],
        "summary": summary,
    }


# ─────────────────────────────────────────────────────────────
#  Tool 3: Audit Attendance Buffer (DETERMINISTIC MATH)
# ─────────────────────────────────────────────────────────────
def audit_attendance_buffer(tool_input: dict, aws_client: Any) -> dict:
    """
    Deterministic attendance calculation.
    Given attended/total per subject and a target %, compute:
    - Current %
    - Classes can safely skip (bunk buffer)
    - Classes must attend to reach target
    - Overall health score
    """
    subjects_raw: list[dict] = tool_input.get("subjects", [])
    target_pct: float = float(tool_input.get("target_percentage", 75.0))
    hackathon_days: int = int(tool_input.get("hackathon_days", 0))
    classes_per_day: int = int(tool_input.get("classes_per_day", 2))
    target_decimal = target_pct / 100.0

    results = []
    overall_attended = 0
    overall_total = 0

    for subj in subjects_raw:
        name = subj.get("name", "Unknown Subject")
        attended = int(subj.get("attended", 0))
        total = int(subj.get("total", 1))
        weekly_classes = int(subj.get("weekly", 4))

        if total == 0:
            total = 1  # prevent division by zero

        current_pct = (attended / total) * 100.0

        # Classes you can still skip and stay at or above target:
        # attended / (total + 0) >= target  → current check
        # To find safe_to_skip x: attended / (total + x) >= target
        # x <= (attended / target) - total
        if target_decimal > 0:
            safe_to_skip = max(0, math.floor(attended / target_decimal - total))
        else:
            # No attendance target set — cap at total conducted so UI stays sensible
            safe_to_skip = total

        # Classes needed to REACH target from current position:
        # (attended + x) / (total + x) >= target
        # attended + x >= target * (total + x)
        # attended + x >= target*total + target*x
        # x(1 - target) >= target*total - attended
        # x >= (target*total - attended) / (1 - target)
        if current_pct < target_pct:
            if target_decimal < 1.0:
                must_attend = math.ceil(
                    (target_decimal * total - attended) / (1.0 - target_decimal)
                )
            else:
                must_attend = total  # 100% target
        else:
            must_attend = 0

        # Hackathon impact
        hackathon_impact = None
        if hackathon_days > 0:
            classes_missed = hackathon_days * classes_per_day
            post_attended = attended  # OD = no loss
            post_total_no_od = total + classes_missed  # if no OD
            post_pct_no_od = (post_attended / max(post_total_no_od, 1)) * 100.0
            post_pct_with_od = current_pct  # OD counts as present

            hackathon_impact = {
                "classes_during_hackathon": classes_missed,
                "pct_without_od": round(post_pct_no_od, 1),
                "pct_with_od": round(post_pct_with_od, 1),
                "safe_without_od": post_pct_no_od >= target_pct,
                "recommendation": (
                    "✅ Safe to attend even without OD"
                    if post_pct_no_od >= target_pct
                    else "⚠️ Apply for OD leave — attendance drops below target without it"
                ),
            }

        status = (
            "SAFE" if current_pct >= target_pct + 5
            else "AT_RISK" if current_pct >= target_pct
            else "CRITICAL"
        )

        overall_attended += attended
        overall_total += total

        results.append(
            {
                "subject": name,
                "attended": attended,
                "total": total,
                "current_pct": round(current_pct, 1),
                "target_pct": target_pct,
                "safe_to_skip": safe_to_skip,
                "must_attend": must_attend,
                "status": status,
                "hackathon_impact": hackathon_impact,
            }
        )

    # Overall health score (0–100)
    overall_pct = (overall_attended / max(overall_total, 1)) * 100.0
    health_score = min(100, int((overall_pct / target_pct) * 85 + 15))
    critical_subjects = [r["subject"] for r in results if r["status"] == "CRITICAL"]
    at_risk_subjects = [r["subject"] for r in results if r["status"] == "AT_RISK"]

    if not critical_subjects and not at_risk_subjects:
        verdict = f"🟢 All subjects above {target_pct}% — you're in great shape!"
    elif critical_subjects:
        verdict = f"🔴 CRITICAL: {', '.join(critical_subjects)} are below {target_pct}% — attend every class immediately."
    else:
        verdict = f"🟡 AT RISK: {', '.join(at_risk_subjects)} are right at the threshold — do not miss any more classes."

    summary = (
        f"Attendance audit: {len(results)} subjects, overall {overall_pct:.1f}%, "
        f"{len(critical_subjects)} critical, {len(at_risk_subjects)} at-risk. {verdict}"
    )
    logger.info(summary)

    return {
        "subjects": results,
        "overall_pct": round(overall_pct, 1),
        "overall_attended": overall_attended,
        "overall_total": overall_total,
        "target_pct": target_pct,
        "health_score": health_score,
        "critical_subjects": critical_subjects,
        "at_risk_subjects": at_risk_subjects,
        "verdict": verdict,
        "summary": summary[:200],
    }


# ─────────────────────────────────────────────────────────────
#  Tool 4: Draft Official Campus Letter
# ─────────────────────────────────────────────────────────────
def draft_official_campus_letter(tool_input: dict, aws_client: Any) -> dict:
    """
    Generate a formatted, ready-to-print institutional letter.
    Supported types: hackathon_od, medical_leave, bonafide, fee_extension
    """
    letter_type: str = tool_input.get("letter_type", "hackathon_od")
    student_name: str = tool_input.get("student_name", "Student Name")
    enrollment_no: str = tool_input.get("enrollment_no", "XXXXXX")
    branch: str = tool_input.get("branch", "Computer Science & Engineering")
    semester: str = tool_input.get("semester", "I")
    event_name: str = tool_input.get("event_name", "")
    start_date: str = tool_input.get("start_date", "")
    end_date: str = tool_input.get("end_date", "")
    reason: str = tool_input.get("reason", "")
    target_pct: float = float(tool_input.get("target_percentage", 75.0))

    today = datetime.now().strftime("%d %B %Y")
    header = f"""INSTITUTE OF TECHNOLOGY & MANAGEMENT
Department of {branch}
Ref. No.: ITM/CSE/{datetime.now().strftime('%Y-%m')}/____

Date: {today}"""

    if letter_type == "hackathon_od":
        subject_line = f"Application for On-Duty (OD) Leave — {event_name or 'Hackathon/Technical Event'}"
        body = f"""
To,
The Head of Department,
Department of {branch},
Institute of Technology & Management.

Subject: {subject_line}

Respected Sir/Madam,

I, {student_name}, Enrollment No. {enrollment_no}, a student of Semester {semester},
Department of {branch}, humbly request you to kindly grant me On-Duty (OD) leave
for the dates mentioned below in order to participate in the following event:

  Event Name   : {event_name or 'National Level Technical Hackathon'}
  Event Dates  : {start_date or '____'} to {end_date or '____'}
  Venue        : As per invitation letter enclosed
  Organiser    : As per invitation letter enclosed

I confirm that:
  1. I have read and understood the OD leave policy (Academic Handbook, Section 7.3).
  2. My current attendance is above {target_pct}% in all subjects, and OD-marked
     classes will ensure I remain compliant with institute attendance norms.
  3. I will ensure that all missed coursework is completed within one week of return.
  4. I am enclosing the official invitation/registration confirmation letter.

Kindly approve my OD application and issue the On-Duty leave certificate at the earliest,
as the submission deadline is at least 5 working days before the event.

Thanking you in anticipation of a favourable response.

Yours sincerely,

{student_name}
Enrollment No.: {enrollment_no}
Semester: {semester} | Branch: {branch}
Contact: __________________ | Email: __________________

Enclosures:
  1. Official invitation / confirmation letter from organiser
  2. Event brochure / registration details
  3. Faculty Advisor's recommendation (if obtained)

─────────────────────────────────────────────────────────
FOR OFFICE USE ONLY
Faculty Advisor Approval: __________________ Date: ______
HOD Approval: ______________________________ Date: ______
OD Certificate Issued: □ Yes  □ No
─────────────────────────────────────────────────────────"""

    elif letter_type == "medical_leave":
        subject_line = "Application for Medical Leave and Attendance Condonation"
        body = f"""
To,
The Head of Department,
Department of {branch},
Institute of Technology & Management.

Subject: {subject_line}

Respected Sir/Madam,

I, {student_name}, Enrollment No. {enrollment_no}, Semester {semester},
Department of {branch}, wish to inform you that I was unable to attend college
due to a medical condition during the following period:

  Leave Period : {start_date or '____'} to {end_date or '____'}
  Reason       : {reason or 'Illness / Medical condition (details attached)'}
  Doctor/Hospital: __________________

I am enclosing a medical certificate issued by a registered medical practitioner
in support of my application. I kindly request you to:
  1. Consider the above absence as Medical Leave and reduce it from the total
     conducted lectures for attendance calculation purposes.
  2. Grant attendance condonation, if applicable, as per institute norms.

I assure you that this absence was unavoidable and I am now fully recovered and
attending all classes regularly. I will ensure that all missed coursework is
completed at the earliest.

Thanking you.

Yours sincerely,

{student_name}
Enrollment No.: {enrollment_no}
Semester: {semester} | Branch: {branch}

Enclosure: Medical Certificate from Dr. __________________ (Dated: ________)"""

    elif letter_type == "bonafide":
        subject_line = "Request for Bonafide Certificate"
        body = f"""
To,
The Principal / Head of Department,
Institute of Technology & Management.

Subject: {subject_line}

Respected Sir/Madam,

I, {student_name}, Enrollment No. {enrollment_no}, a bona fide student of
Semester {semester}, Department of {branch} at Institute of Technology &
Management, request you to kindly issue me a Bonafide Certificate.

The certificate is required for the following purpose:
  Purpose: {reason or 'As required for official / scholarship / visa purposes'}

My details for the certificate are as follows:
  Full Name         : {student_name}
  Enrollment No.    : {enrollment_no}
  Programme         : B.Tech — {branch}
  Current Semester  : {semester}
  Academic Year     : 2026–27
  Date of Admission : __________________

I shall be highly obliged if you could issue the certificate at the earliest convenience.

Thanking you.

Yours faithfully,

{student_name}
Enrollment No.: {enrollment_no}
Date: {today}"""

    elif letter_type == "fee_extension":
        subject_line = "Request for Fee Payment Extension / Submission Deadline Extension"
        body = f"""
To,
The Head of Department / Dean (Academic Affairs),
Institute of Technology & Management.

Subject: {subject_line}

Respected Sir/Madam,

I, {student_name}, Enrollment No. {enrollment_no}, Semester {semester},
Department of {branch}, write to request a short extension for the following:

  Item requiring extension : {reason or 'Semester fee payment / assignment submission'}
  Original deadline        : {start_date or '____'}
  Requested extension till : {end_date or '____'}

Reason for the request:
  {reason or 'Due to unavoidable personal/financial circumstances, I am unable to meet the original deadline. I assure complete compliance by the extended date.'}

I sincerely apologise for any inconvenience caused and assure you that this is an
exceptional circumstance. I am committed to meeting all future deadlines without
any default.

Thanking you for your understanding and kind consideration.

Yours sincerely,

{student_name}
Enrollment No.: {enrollment_no}
Semester: {semester} | Branch: {branch}
Date: {today}

Supporting Document(s): __________________ (if applicable)"""

    else:
        subject_line = "General Application"
        body = f"""
To,
The Head of Department,
Department of {branch},
Institute of Technology & Management.

Subject: {subject_line}

Respected Sir/Madam,

I, {student_name}, Enrollment No. {enrollment_no}, Semester {semester},
Department of {branch}, write to bring to your kind attention the following matter:

{reason or '(State your request here)'}

I request you to kindly consider my application and take the necessary action.

Thanking you.

Yours sincerely,

{student_name}
Enrollment No.: {enrollment_no}
Date: {today}"""

    full_letter = f"{header}\n{body}"
    summary = f"Drafted {letter_type.replace('_', ' ').title()} letter for {student_name} ({enrollment_no})"
    logger.info(summary)

    return {
        "letter_text": full_letter,
        "letter_type": letter_type,
        "subject_line": subject_line,
        "student_name": student_name,
        "summary": summary,
    }


# ─────────────────────────────────────────────────────────────
#  Tool 5: Query Campus Policy
# ─────────────────────────────────────────────────────────────
def query_campus_policy(tool_input: dict, aws_client: Any) -> dict:
    """
    Answer policy questions using the campus document context + built-in rules.
    """
    question: str = tool_input.get("question", "What is the attendance policy?")
    context_text: str = tool_input.get("context_text", "")
    q_lower = question.lower()

    # Built-in policy knowledge base
    policies = {
        "attendance": {
            "keywords": ["attendance", "75%", "75 percent", "bunk", "skip", "detained"],
            "answer": (
                "**Attendance Policy:**\n"
                "• Minimum 75% attendance is mandatory in every subject.\n"
                "• Students below 75% are detained and cannot appear in the End Semester Examination.\n"
                "• Condonation window: 65%–74% with valid medical certificate.\n"
                "• Below 65%: No condonation — subject re-registration required.\n"
                "• OD (On-Duty) leaves for approved events count as Present.\n"
                "• Medical leave reduces total conducted (not attended) if properly certified."
            ),
        },
        "od_leave": {
            "keywords": ["od", "on-duty", "on duty", "duty leave", "hackathon leave"],
            "answer": (
                "**On-Duty (OD) Leave Policy:**\n"
                "• Maximum 7 OD days per semester.\n"
                "• Requires prior approval at least 5 days before the event.\n"
                "• Needs: Invitation letter + Faculty Advisor signature + HOD approval.\n"
                "• OD-marked days count as PRESENT for attendance calculation.\n"
                "• Collect OD certificate from the department office before the event."
            ),
        },
        "exam": {
            "keywords": ["exam", "examination", "mid-sem", "end-sem", "admit card"],
            "answer": (
                "**Examination Policy:**\n"
                "• Admit card required for all examinations — no entry without it.\n"
                "• Report 15 minutes before examination commencement.\n"
                "• Mobile phones and electronic devices are strictly prohibited.\n"
                "• Blue/black ballpoint pen mandatory for theory papers.\n"
                "• Pencils permitted only for Engineering Drawing.\n"
                "• Students must have ≥75% attendance to appear in exams."
            ),
        },
        "credits": {
            "keywords": ["credit", "credits", "cgpa", "sgpa", "grading"],
            "answer": (
                "**Credit & Grading Policy:**\n"
                "• Semester I total credits: 15 (4+4+2+2+2+1).\n"
                "• Grading system: 10-point scale (O=10, A+=9, A=8, B+=7, B=6, C=5, F=0).\n"
                "• SGPA = Σ(Credit × Grade Points) / Σ Credits for the semester.\n"
                "• CGPA = Cumulative average across all semesters.\n"
                "• Minimum passing grade: C (5 grade points) in each subject."
            ),
        },
    }

    answer_parts = []

    # Check context text for relevant info
    if context_text:
        context_lines = [
            l.strip()
            for l in context_text.split("\n")
            if any(kw in l.lower() for kw in q_lower.split()[:5]) and len(l.strip()) > 20
        ]
        if context_lines:
            answer_parts.append("**From your uploaded document:**\n" + "\n".join(context_lines[:5]))

    # Match built-in policy
    matched_policy = None
    for _key, policy in policies.items():
        if any(kw in q_lower for kw in policy["keywords"]):
            matched_policy = policy
            break

    if matched_policy:
        answer_parts.append(matched_policy["answer"])
    else:
        answer_parts.append(
            "**General Academic Policy:**\n"
            "• Minimum 75% attendance required in all subjects.\n"
            "• OD leave counts as present for approved events (max 7 days/semester).\n"
            "• Medical leave reduces total conducted if certified.\n"
            "• Minimum passing grade: C (5 grade points).\n"
            "• Exam admit card mandatory — collect from department 5 days before exam.\n\n"
            "For specific policy queries, please refer to the Academic Handbook or contact your Faculty Advisor."
        )

    full_answer = "\n\n".join(answer_parts)
    summary = f"Answered policy query about: '{question[:60]}'"
    logger.info(summary)

    return {
        "question": question,
        "answer": full_answer,
        "sources": ["Built-in campus policy knowledge", "Uploaded document context"]
        if context_text
        else ["Built-in campus policy knowledge"],
        "summary": summary,
    }


# ─────────────────────────────────────────────────────────────
#  Bedrock Tool Definitions (JSON Schema for Converse API)
# ─────────────────────────────────────────────────────────────
BEDROCK_TOOLS = [
    {
        "toolSpec": {
            "name": "extract_and_save_deadlines",
            "description": (
                "Parse academic deadlines (assignments, lab submissions, exam dates) "
                "from document text. Prioritize by urgency and save to DynamoDB. "
                "Use this whenever a user uploads or references a syllabus, timetable, or schedule."
            ),
            "inputSchema": {
                "json": {
                    "type": "object",
                    "properties": {
                        "document_text": {
                            "type": "string",
                            "description": "The extracted text from the uploaded document",
                        },
                        "student_id": {
                            "type": "string",
                            "description": "The student's unique identifier",
                        },
                        "target_percentage": {
                            "type": "number",
                            "description": "Target attendance percentage (default 75)",
                        },
                    },
                    "required": ["document_text", "student_id"],
                }
            },
        }
    },
    {
        "toolSpec": {
            "name": "generate_study_and_lab_roadmap",
            "description": (
                "Build a realistic day-by-day study and lab-prep schedule balanced "
                "around college hours (9 AM – 5 PM). Saves the roadmap to DynamoDB. "
                "Use this after extracting deadlines or when asked to plan a study schedule."
            ),
            "inputSchema": {
                "json": {
                    "type": "object",
                    "properties": {
                        "student_id": {
                            "type": "string",
                            "description": "The student's unique identifier",
                        },
                        "days_ahead": {
                            "type": "integer",
                            "description": "Number of days to plan ahead (default 14)",
                        },
                        "daily_study_hours": {
                            "type": "integer",
                            "description": "Target study hours per day after college (default 4)",
                        },
                    },
                    "required": ["student_id"],
                }
            },
        }
    },
    {
        "toolSpec": {
            "name": "audit_attendance_buffer",
            "description": (
                "Compute exact attendance percentages, bunk budget (safe-to-skip), "
                "and classes-must-attend for each subject. Also simulate hackathon impact. "
                "Use when asked about attendance, skipping classes, or hackathon feasibility."
            ),
            "inputSchema": {
                "json": {
                    "type": "object",
                    "properties": {
                        "subjects": {
                            "type": "array",
                            "description": "List of subject attendance records",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "name": {"type": "string"},
                                    "attended": {"type": "integer"},
                                    "total": {"type": "integer"},
                                    "weekly": {
                                        "type": "integer",
                                        "description": "Weekly class count",
                                    },
                                },
                                "required": ["name", "attended", "total"],
                            },
                        },
                        "target_percentage": {
                            "type": "number",
                            "description": "Target attendance % (default 75)",
                        },
                        "hackathon_days": {
                            "type": "integer",
                            "description": "Days of hackathon to simulate (0 = no simulation)",
                        },
                        "classes_per_day": {
                            "type": "integer",
                            "description": "Average classes per day during hackathon (default 2)",
                        },
                    },
                    "required": ["subjects"],
                }
            },
        }
    },
    {
        "toolSpec": {
            "name": "draft_official_campus_letter",
            "description": (
                "Generate a formal, ready-to-print institutional letter. "
                "Letter types: hackathon_od, medical_leave, bonafide, fee_extension. "
                "Use when asked to write, draft, or create any official college application."
            ),
            "inputSchema": {
                "json": {
                    "type": "object",
                    "properties": {
                        "letter_type": {
                            "type": "string",
                            "enum": ["hackathon_od", "medical_leave", "bonafide", "fee_extension"],
                            "description": "Type of letter to draft",
                        },
                        "student_name": {"type": "string"},
                        "enrollment_no": {"type": "string"},
                        "branch": {"type": "string"},
                        "semester": {"type": "string"},
                        "event_name": {
                            "type": "string",
                            "description": "Name of event (for OD letters)",
                        },
                        "start_date": {"type": "string", "description": "Start date (YYYY-MM-DD)"},
                        "end_date": {"type": "string", "description": "End date (YYYY-MM-DD)"},
                        "reason": {"type": "string", "description": "Reason or additional details"},
                        "target_percentage": {
                            "type": "number",
                            "description": "Target attendance % for context",
                        },
                    },
                    "required": ["letter_type"],
                }
            },
        }
    },
    {
        "toolSpec": {
            "name": "query_campus_policy",
            "description": (
                "Answer questions about exam rules, credit requirements, attendance policies, "
                "OD leave rules, and academic regulations using campus document context. "
                "Use when students ask about policies, rules, or regulations."
            ),
            "inputSchema": {
                "json": {
                    "type": "object",
                    "properties": {
                        "question": {
                            "type": "string",
                            "description": "The policy question to answer",
                        },
                        "context_text": {
                            "type": "string",
                            "description": "Relevant document text as additional context",
                        },
                    },
                    "required": ["question"],
                }
            },
        }
    },
]


# ─────────────────────────────────────────────────────────────
#  Private helpers
# ─────────────────────────────────────────────────────────────
def _parse_date_from_line(line: str) -> "datetime.date | None":
    """Try to extract a date from a text line."""
    # re and datetime are both imported at module top level.
    patterns = [
        (r"\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{4})\b", "%d %B %Y"),
        (r"\b(\d{4})-(\d{2})-(\d{2})\b", "%Y-%m-%d"),
        (r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", "%d/%m/%Y"),
    ]

    for pattern, fmt in patterns:
        match = re.search(pattern, line, re.IGNORECASE)
        if match:
            try:
                if fmt == "%d %B %Y":
                    date_str = f"{match.group(1)} {match.group(2)} {match.group(3)}"
                    return datetime.strptime(date_str, fmt).date()
                elif fmt == "%Y-%m-%d":
                    return datetime.strptime(match.group(0), fmt).date()
                elif fmt == "%d/%m/%Y":
                    return datetime.strptime(match.group(0), fmt).date()
            except ValueError:
                continue
    return None


def _extract_subject(line: str) -> str:
    """Guess the subject from a line of text."""
    subject_map = {
        "CS101": "AEM (CS101)",
        "AEM": "AEM (CS101)",
        "Mathematics": "AEM (CS101)",
        "CS102": "LDP (CS102)",
        "LDP": "LDP (CS102)",
        "Programming": "LDP (CS102)",
        "CS103": "CEP (CS103)",
        "CEP": "CEP (CS103)",
        "English": "CEP (CS103)",
        "CS104": "ED (CS104)",
        "ED": "ED (CS104)",
        "Drawing": "ED (CS104)",
        "CS105L": "LDP Lab (CS105L)",
        "Lab": "LDP Lab (CS105L)",
        "Practical": "LDP Lab (CS105L)",
        "Hackathon": "Hackathon (AWS)",
        "AWS": "Hackathon (AWS)",
        "Administration": "Administration",
        "Hall Ticket": "Examination Cell",
        "OD": "Administration",
    }
    for keyword, subject in subject_map.items():
        if keyword.lower() in line.lower():
            return subject
    return "General"


def _deduplicate_tasks(tasks: list[dict]) -> list[dict]:
    """Remove duplicate tasks by normalizing titles."""
    seen_titles = set()
    unique = []
    for task in tasks:
        normalized = task["title"].lower().strip()[:50]
        if normalized not in seen_titles:
            seen_titles.add(normalized)
            unique.append(task)
    return unique
