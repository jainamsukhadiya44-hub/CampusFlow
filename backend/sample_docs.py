"""
CampusFlow — Sample Academic Documents
Dates are computed fresh on every call so they never go stale.
"""

from datetime import datetime, timedelta
import uuid


def _fmt(d: datetime) -> str:
    return d.strftime("%d %B %Y")


def _iso(d: datetime) -> str:
    return d.strftime("%Y-%m-%d")


def _make_task(title: str, subject: str, days: int, priority: str, task_type: str) -> dict:
    today = datetime.now()
    return {
        "task_id": str(uuid.uuid4()),
        "user_id": "demo_user",
        "title": title,
        "subject": subject,
        "due_date": _iso(today + timedelta(days=days)),
        "priority": priority,
        "task_type": task_type,
        "completed": False,
        "created_at": today.isoformat(),
    }


def _build_sample_1() -> dict:
    today = datetime.now()
    return {
        "id": "1",
        "name": "B.Tech Sem 1 — Syllabus & Lab Schedule",
        "description": "Full CSE/IT semester syllabus with lab timetable, assignment deadlines, and credit hours",
        "icon": "BookOpen",
        "color": "indigo",
        "text": f"""
INSTITUTE OF TECHNOLOGY & MANAGEMENT — DEPARTMENT OF COMPUTER SCIENCE & ENGINEERING
ACADEMIC YEAR 2026–27 | SEMESTER I — COURSE STRUCTURE & LAB SCHEDULE

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
COURSE DETAILS & CREDIT STRUCTURE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Subject Code  | Subject Name                             | Credits | Type
CS101         | Applied Engineering Mathematics (AEM)   |   4     | Theory
CS102         | Logic Design & Programming (LDP)         |   4     | Theory
CS103         | Communication & English Proficiency (CEP)|   2     | Theory
CS104         | Engineering Drawing (ED)                 |   2     | Theory
CS105L        | LDP Laboratory (C Programming)           |   2     | Lab
CS106L        | ED Drawing Laboratory                    |   1     | Lab

Total Credits: 15

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
UNIT BREAKDOWN — CS102: LOGIC DESIGN & PROGRAMMING
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Unit 1: Introduction to Computer Systems & C Basics (Weeks 1–2)
  - Number systems, data types, operators, I/O functions
  - Assignment 1 Due: {_fmt(today + timedelta(days=5))}

Unit 2: Control Structures — Loops & Conditionals (Weeks 3–4)
  - if/else, switch, for, while, do-while
  - Assignment 2 Due: {_fmt(today + timedelta(days=12))}

Unit 3: Arrays & Strings in C (Weeks 5–6)
  - 1D/2D arrays, string functions, matrix operations
  - Lab Practical 1 Due: {_fmt(today + timedelta(days=16))}
  - Assignment 3 Due: {_fmt(today + timedelta(days=18))}

Unit 4: Functions & Pointers (Weeks 7–8)
  - Recursive functions, pointer arithmetic, call by reference
  - Lab Practical 2 Due: {_fmt(today + timedelta(days=25))}

Unit 5: Structures, Unions & File I/O (Weeks 9–10)
  - struct/union definitions, file handling (fopen, fread, fwrite)
  - Lab Practical 3 Due: {_fmt(today + timedelta(days=32))}
  - Final Assignment Due: {_fmt(today + timedelta(days=35))}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
UNIT BREAKDOWN — CS101: APPLIED ENGINEERING MATHEMATICS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Unit 1: Matrices & Determinants
  - Rank, Echelon form, Cramer's rule, Eigenvalues
  - Tutorial Sheet 1 Submission: {_fmt(today + timedelta(days=7))}

Unit 2: Probability Theory
  - Bayes theorem, random variables, distributions
  - Tutorial Sheet 2 Submission: {_fmt(today + timedelta(days=14))}

Unit 3: Statistics, Correlation & Curve Fitting
  - Mean/variance, Pearson correlation, least squares
  - Tutorial Sheet 3 Submission: {_fmt(today + timedelta(days=21))}

Unit 4: Vector Spaces & Linear Transformations
  - Basis, dimension, kernel, image
  - Tutorial Sheet 4 Submission: {_fmt(today + timedelta(days=28))}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
WEEKLY LAB SCHEDULE — CS105L (C Programming Lab)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Monday 10:00–12:00 | Batch A — Computer Lab 3, Block B
Wednesday 14:00–16:00 | Batch B — Computer Lab 3, Block B
Friday 10:00–12:00 | Batch C — Computer Lab 4, Block B

Lab Experiment 1: Basic I/O & Data Types — Week 2
Lab Experiment 2: Loops & Pattern Printing — Week 4
Lab Experiment 3: Array Sorting & Searching — Week 6
Lab Experiment 4: String Manipulation — Week 7
Lab Experiment 5: Recursive Functions — Week 8
Lab Experiment 6: Pointer Applications — Week 9
Lab Experiment 7: Structure & File I/O Mini Project — Week 10

ATTENDANCE POLICY: Minimum 75% attendance compulsory in ALL subjects to appear in End Semester Examination.
Students below 75% will be DETAINED and must re-register for the subject.
""",
        "pre_seeded_tasks": [
            _make_task("CS102 Assignment 1 — Number Systems & C Basics", "LDP (CS102)", 5, "HIGH", "ASSIGNMENT"),
            _make_task("CS101 Tutorial Sheet 1 — Matrices & Determinants", "AEM (CS101)", 7, "HIGH", "SUBMISSION"),
            _make_task("CS102 Assignment 2 — Control Structures", "LDP (CS102)", 12, "MEDIUM", "ASSIGNMENT"),
            _make_task("CS101 Tutorial Sheet 2 — Probability Theory", "AEM (CS101)", 14, "MEDIUM", "SUBMISSION"),
            _make_task("CS105L Practical 1 — Arrays & Sorting", "LDP Lab (CS105L)", 16, "HIGH", "LAB"),
        ],
    }


def _build_sample_2() -> dict:
    today = datetime.now()
    return {
        "id": "2",
        "name": "Mid-Semester Examination Timetable",
        "description": "Official mid-sem exam schedule with venue, timings, and syllabus covered",
        "icon": "Calendar",
        "color": "amber",
        "text": f"""
INSTITUTE OF TECHNOLOGY & MANAGEMENT
OFFICE OF THE CONTROLLER OF EXAMINATIONS

CIRCULAR No. COE/2026-27/MID-SEM/001
Date: {_fmt(today)}

NOTICE — MID-SEMESTER EXAMINATION SCHEDULE
Semester I — B.Tech (All Branches: CSE / IT / ECE / MECH / CIVIL)

This is to notify all students of Semester I that the Mid-Semester Examinations
will be conducted as per the schedule below. Students are advised to report
15 minutes before the examination commencement time.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
EXAMINATION TIMETABLE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Date                      | Subject Code | Subject                   | Time           | Venue
{_fmt(today + timedelta(days=8))}  | CS101        | Applied Engg. Mathematics | 10:00–11:30 AM | Exam Hall A
{_fmt(today + timedelta(days=9))}  | CS102        | Logic Design & Programming| 10:00–11:30 AM | Exam Hall B
{_fmt(today + timedelta(days=10))} | CS103        | Comm. & English Proficiency| 10:00–11:00 AM | Lecture Hall 1
{_fmt(today + timedelta(days=11))} | CS104        | Engineering Drawing       | 10:00–12:00 PM | Drawing Hall

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SYLLABUS COVERED IN MID-SEM
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CS101 (AEM): Units 1 & 2 — Matrices, Determinants, Probability
CS102 (LDP): Units 1 & 2 — C Basics, Operators, Control Structures
CS103 (CEP): Unit 1 — Vocabulary Building, Grammar Basics
CS104 (ED):  Sheets 1–3 — Scales, Conic Curves

IMPORTANT NOTES:
1. Hall tickets must be collected from the department office by {_fmt(today + timedelta(days=5))}.
2. Mobile phones and electronic devices are strictly prohibited inside exam halls.
3. Students with less than 75% attendance will NOT be permitted to appear for exams.
4. Admit card MANDATORY — no entry without admit card.
5. Blue/black ballpoint pen only. Pencils permitted only for Engineering Drawing.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STUDY RESOURCES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Recommended study hours: Minimum 3 hours/day for theory subjects
CS101 — Practice 20 matrix problems per day, focus on eigenvalue calculations
CS102 — Write and compile at least 5 programs daily; revise loop patterns
CS103 — Read 2 comprehension passages per day; practice grammar exercises
CS104 — Re-draw all practice sheets; focus on scale constructions

— Controller of Examinations
   Institute of Technology & Management
""",
        "pre_seeded_tasks": [
            _make_task("Collect Hall Ticket from Department Office", "Examination Cell", 5, "HIGH", "SUBMISSION"),
            _make_task("CS101 Mid-Sem Exam — AEM (Units 1 & 2)", "AEM (CS101)", 8, "HIGH", "EXAM"),
            _make_task("CS102 Mid-Sem Exam — LDP (Units 1 & 2)", "LDP (CS102)", 9, "HIGH", "EXAM"),
            _make_task("CS103 Mid-Sem Exam — CEP (Unit 1)", "CEP (CS103)", 10, "MEDIUM", "EXAM"),
            _make_task("CS104 Mid-Sem Exam — Engineering Drawing", "ED (CS104)", 11, "MEDIUM", "EXAM"),
            _make_task("AEM Revision — Revise matrix & eigenvalue problems", "AEM (CS101)", 7, "HIGH", "ASSIGNMENT"),
        ],
    }


def _build_sample_3() -> dict:
    today = datetime.now()
    return {
        "id": "3",
        "name": "Hackathon & Attendance Circular",
        "description": "Official hackathon participation notice, OD leave policy, and attendance condonation rules",
        "icon": "Zap",
        "color": "emerald",
        "text": f"""
INSTITUTE OF TECHNOLOGY & MANAGEMENT
DEPARTMENT OF COMPUTER SCIENCE & ENGINEERING

CIRCULAR No. CSE/2026-27/HACKATHON/007
Date: {_fmt(today)}

SUBJECT: Participation in AWS Student Hackathon 2026 — Duty Leave (OD) & Attendance Policy

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
HACKATHON DETAILS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Event: AWS Build-On India — National Student Hackathon 2026
Organiser: Amazon Web Services India & AICTE
Venue: Indian Institute of Technology, Mumbai — Innovation Hub
Dates: {_fmt(today + timedelta(days=14))} to {_fmt(today + timedelta(days=16))} (3 Days)
Travel: {_fmt(today + timedelta(days=13))} (Departure) | {_fmt(today + timedelta(days=17))} (Return)
Registered Teams from ITM: 4 teams (12 students)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
DUTY LEAVE (OD) POLICY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

As per institute regulations (Academic Handbook Section 7.3):
- Students participating in inter-college/national events with PRIOR APPROVAL are eligible for
  On-Duty (OD) leave. OD leaves are marked as PRESENT for attendance calculation purposes.
- Maximum OD leave permissible per semester: 7 working days
- OD leaves for hackathons require: Invitation letter + Faculty advisor signature + HOD approval

PROCEDURE FOR OD APPLICATION:
1. Submit application to Faculty Advisor AT LEAST 5 days before event: Due by {_fmt(today + timedelta(days=9))}
2. Collect Faculty Advisor's signed approval
3. Submit to HOD office for final approval
4. Collect OD letter from Department Office by {_fmt(today + timedelta(days=12))}
5. Present OD letter to subject teachers before leaving

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
ATTENDANCE CONDONATION RULES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

MINIMUM REQUIRED: 75% attendance in every subject.
CONDONATION WINDOW: Students between 65%–74% may apply for condonation with valid medical certificate.
NO CONDONATION: Below 65% — student is detained and cannot appear in End Sem Exam.

CALCULATION METHOD:
  Attendance % = (Lectures Attended / Total Lectures Conducted) × 100
  OD-marked classes count as ATTENDED.
  Medical leave does NOT count as attended — only reduces total conducted.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
WEEKLY CLASS SCHEDULE (FOR ATTENDANCE REFERENCE)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Subject | Mon | Tue | Wed | Thu | Fri | Weekly Total
CS101   |  2  |  -  |  2  |  -  |  2  |   6 lectures
CS102   |  2  |  2  |  -  |  2  |  -  |   6 lectures
CS103   |  -  |  2  |  -  |  2  |  -  |   4 lectures
CS104   |  -  |  -  |  2  |  -  |  2  |   4 lectures
CS105L  |  2  |  -  |  2  |  -  |  2  |   6 lab hrs

TOTAL WORKING DAYS IN SEMESTER: Approximately 90 days (after deducting holidays).
EXAM WEEKS (no regular classes): 2 weeks.
EFFECTIVE TEACHING WEEKS: 16 weeks.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
REQUIRED ACTION FOR PARTICIPATING STUDENTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Deadline 1: Submit OD application to Faculty Advisor by {_fmt(today + timedelta(days=9))}
Deadline 2: Collect approved OD letter from HOD office by {_fmt(today + timedelta(days=12))}
Deadline 3: Distribute OD copies to all subject teachers before {_fmt(today + timedelta(days=13))}

For any queries, contact: Dr. Priya Sharma (Faculty Advisor, CSE) | priya.sharma@itm.edu.in
""",
        "pre_seeded_tasks": [
            _make_task("Submit OD Application to Faculty Advisor", "Administration", 9, "HIGH", "SUBMISSION"),
            _make_task("Collect Approved OD Letter from HOD Office", "Administration", 12, "HIGH", "SUBMISSION"),
            _make_task("Distribute OD Copies to Subject Teachers", "Administration", 13, "HIGH", "SUBMISSION"),
            _make_task("AWS Hackathon — Day 1 (Travel + Check-In)", "Hackathon (AWS)", 13, "HIGH", "EXAM"),
            _make_task("Pre-Hackathon: Prepare AWS Architecture Diagram", "Hackathon (AWS)", 11, "MEDIUM", "ASSIGNMENT"),
        ],
    }


# Lightweight metadata used for the catalog listing (no text/tasks computed)
SAMPLE_CATALOG: dict[str, dict] = {
    "1": {"id": "1", "name": "B.Tech Sem 1 — Syllabus & Lab Schedule",
          "icon": "BookOpen", "color": "indigo",
          "description": "Full CSE/IT semester syllabus with lab timetable, assignment deadlines, and credit hours"},
    "2": {"id": "2", "name": "Mid-Semester Examination Timetable",
          "icon": "Calendar", "color": "amber",
          "description": "Official mid-sem exam schedule with venue, timings, and syllabus covered"},
    "3": {"id": "3", "name": "Hackathon & Attendance Circular",
          "icon": "Zap", "color": "emerald",
          "description": "Official hackathon participation notice, OD leave policy, and attendance condonation rules"},
}

_BUILDERS = {"1": _build_sample_1, "2": _build_sample_2, "3": _build_sample_3}


def get_sample_document(sample_id: str) -> dict | None:
    """
    Build and return a sample document with fresh dates on every call.
    Returns None if sample_id is not recognised.
    """
    builder = _BUILDERS.get(sample_id)
    if builder is None:
        return None
    return builder()


# For backwards-compatible imports that reference SAMPLE_DOCUMENTS directly,
# provide a property-like shim.  Any direct dict access will trigger a build.
class _LazyDocs:
    """Lazy proxy so ``SAMPLE_DOCUMENTS[id]`` always returns a fresh document."""

    def __contains__(self, item: str) -> bool:
        return item in _BUILDERS

    def __getitem__(self, key: str) -> dict:
        doc = get_sample_document(key)
        if doc is None:
            raise KeyError(key)
        return doc

    def get(self, key: str, default=None):  # type: ignore[override]
        doc = get_sample_document(key)
        return doc if doc is not None else default


SAMPLE_DOCUMENTS = _LazyDocs()
