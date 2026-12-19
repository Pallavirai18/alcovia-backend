
import re
import uuid

from datetime import datetime, date

from backend.data_loader import load_all_data
from backend.permissions import (
    validate_caller,
    get_accessible_students
)


# --------------------------------------------------
# COMMON ERROR RESPONSE
# --------------------------------------------------

def error_response(code, message):
    return {
        "ok": False,
        "error": {
            "code": code,
            "message": message
        }
    }


# --------------------------------------------------
# 1. LIST STUDENTS
# --------------------------------------------------

def list_students(caller_id, role, data, name=None):

    if not validate_caller(caller_id, role, data):
        return error_response("forbidden", "Invalid caller")

    accessible_ids = get_accessible_students(caller_id, role, data)

    students = []

    for student in data["students"]:

        if student["student_id"] not in accessible_ids:
            continue

        if name and name.lower() not in student["name"].lower():
            continue

        students.append({
            "student_id": student["student_id"],
            "name": student["name"],
            "grade": student["grade"],
            "status": student["status"]
        })

    return {
        "ok": True,
        "data": students
    }


# --------------------------------------------------
# 2. GET ROADMAP
# --------------------------------------------------

def get_roadmap(caller_id, role, student_id, data):

    if not validate_caller(caller_id, role, data):
        return error_response("forbidden", "Invalid caller")

    accessible_ids = get_accessible_students(caller_id, role, data)

    if student_id not in accessible_ids:
        return error_response(
            "forbidden",
            "You cannot access this student's roadmap"
        )

    for roadmap in data["roadmaps"]:

        if roadmap["student_id"] == student_id:
            return {
                "ok": True,
                "data": roadmap
            }

    return error_response("not_found", "Roadmap not found")


# --------------------------------------------------
# 3. LIST SESSIONS
# --------------------------------------------------

def list_sessions(caller_id, role, student_id, data, status=None):

    if not validate_caller(caller_id, role, data):
        return error_response("forbidden", "Invalid caller")

    accessible_ids = get_accessible_students(caller_id, role, data)

    if student_id not in accessible_ids:
        return error_response(
            "forbidden",
            "You cannot access this student's sessions"
        )

    if status not in (None, "upcoming", "past"):
        return error_response(
            "invalid_request",
            "Status must be upcoming or past"
        )

    current_time = datetime.fromisoformat(data["meta"]["now"])

    sessions = []

    for session in data["sessions"]:

        if session["student_id"] != student_id:
            continue

        # Do not include cancelled sessions
        if session["status"] == "cancelled":
            continue

        session_time = datetime.fromisoformat(session["start"])

        if status == "upcoming" and session_time < current_time:
            continue

        if status == "past" and session_time >= current_time:
            continue

        safe_session = {
            key: value
            for key, value in session.items()
            if key != "internal_note"
        }

        sessions.append(safe_session)

    sessions.sort(
        key=lambda item: datetime.fromisoformat(item["start"])
    )

    if status == "past":
        sessions.reverse()

    return {
        "ok": True,
        "data": sessions
    }


# --------------------------------------------------
# HELPER: PARSE PROGRESS DATE
# --------------------------------------------------

def parse_progress_date(value):

    try:
        return date.fromisoformat(value)

    except ValueError:
        return datetime.strptime(value, "%d/%m/%Y").date()


# --------------------------------------------------
# 4. GET PROGRESS
# --------------------------------------------------

def get_progress(
    caller_id,
    role,
    student_id,
    data,
    from_date=None,
    to_date=None
):

    if not validate_caller(caller_id, role, data):
        return error_response("forbidden", "Invalid caller")

    accessible_ids = get_accessible_students(caller_id, role, data)

    if student_id not in accessible_ids:
        return error_response(
            "forbidden",
            "You cannot access this student's progress"
        )

    try:
        start_date = (
            date.fromisoformat(from_date)
            if from_date else None
        )

        end_date = (
            date.fromisoformat(to_date)
            if to_date else None
        )

    except ValueError:
        return error_response(
            "invalid_request",
            "Dates must use YYYY-MM-DD format"
        )

    if start_date and end_date and start_date > end_date:
        return error_response(
            "invalid_request",
            "from date cannot be after to date"
        )

    progress = []

    for entry in data["progress_logs"]:

        if entry["student_id"].strip().upper() != student_id.upper():
            continue

        try:
            entry_date = parse_progress_date(entry["date"])

        except ValueError:
            continue

        if start_date and entry_date < start_date:
            continue

        if end_date and entry_date > end_date:
            continue

        progress.append(entry)

    progress.sort(
        key=lambda item: parse_progress_date(item["date"])
    )

    return {
        "ok": True,
        "data": progress
    }


# --------------------------------------------------
# 5. SEARCH FAQS
# --------------------------------------------------

def search_faqs(caller_id, role, query, data):

    if not validate_caller(caller_id, role, data):
        return error_response("forbidden", "Invalid caller")

    if not isinstance(query, str) or not query.strip():
        return error_response(
            "invalid_request",
            "Search query cannot be empty"
        )

    stop_words = {
        "a", "an", "the", "is", "are", "was", "were",
        "what", "how", "when", "where", "why", "who",
        "do", "does", "can", "i", "we", "you", "my",
        "me", "to", "of", "for", "in", "on", "and",
        "or", "it", "this", "that"
    }

    query_words = {
        word for word in re.findall(r"\b\w+\b", query.lower())
        if word not in stop_words
    }

    if not query_words:
        return error_response(
            "invalid_request",
            "Please provide a more specific search query"
        )

    results = []

    for faq in data["faqs"]:

        audience = faq.get("audience", "all")

        if audience == "internal" and role != "coach":
            continue

        question = faq.get("question", "").lower()
        answer = faq.get("answer", "").lower()
        category = faq.get("category", "").lower()

        question_words = set(re.findall(r"\b\w+\b", question))
        answer_words = set(re.findall(r"\b\w+\b", answer))
        category_words = set(re.findall(r"\b\w+\b", category))

        question_matches = query_words.intersection(question_words)
        answer_matches = query_words.intersection(answer_words)
        category_matches = query_words.intersection(category_words)

        score = (
            len(question_matches) * 3
            + len(answer_matches)
            + len(category_matches)
        )

        if score > 0:
            result = faq.copy()
            result["_score"] = score
            results.append(result)

    results.sort(
        key=lambda item: (
            item["_score"],
            item.get("updated_at", "")
        ),
        reverse=True
    )

    for result in results:
        result.pop("_score", None)

    return {
        "ok": True,
        "data": results
    }


# --------------------------------------------------
# 6. RESCHEDULE SESSION
# --------------------------------------------------

def reschedule_session(
    caller_id,
    role,
    session_id,
    new_datetime,
    data
):

    if not validate_caller(caller_id, role, data):
        return error_response("forbidden", "Invalid caller")

    session = next(
        (
            item for item in data["sessions"]
            if item["session_id"] == session_id
        ),
        None
    )

    if session is None:
        return error_response("not_found", "Session not found")

    accessible_ids = get_accessible_students(caller_id, role, data)

    if session["student_id"] not in accessible_ids:
        return error_response(
            "forbidden",
            "You cannot access this session"
        )

    try:
        new_start = datetime.fromisoformat(new_datetime)

    except (ValueError, TypeError):
        return error_response(
            "invalid_request",
            "Invalid datetime format"
        )

    if new_start.tzinfo is None:
        return error_response(
            "invalid_request",
            "Datetime must include a timezone"
        )

    current_time = datetime.fromisoformat(data["meta"]["now"])

    if new_start <= current_time:
        return error_response(
            "invalid_request",
            "New session time must be in the future"
        )

    if session["status"] != "scheduled":
        return error_response(
            "invalid_request",
            "Only scheduled sessions can be rescheduled"
        )

    session["start"] = new_start.isoformat()

    safe_session = {
        key: value
        for key, value in session.items()
        if key != "internal_note"
    }

    return {
        "ok": True,
        "data": safe_session
    }


# --------------------------------------------------
# 7. ESCALATE TO COACH
# --------------------------------------------------

def escalate_to_coach(
    caller_id,
    role,
    student_id,
    reason,
    summary,
    data
):

    if not validate_caller(caller_id, role, data):
        return error_response("forbidden", "Invalid caller")

    accessible_ids = get_accessible_students(caller_id, role, data)

    if student_id not in accessible_ids:
        return error_response(
            "forbidden",
            "You cannot escalate for this student"
        )

    if not isinstance(reason, str) or not reason.strip():
        return error_response(
            "invalid_request",
            "Reason cannot be empty"
        )

    if not isinstance(summary, str) or not summary.strip():
        return error_response(
            "invalid_request",
            "Summary cannot be empty"
        )

    student = next(
        (
            item for item in data["students"]
            if item["student_id"] == student_id
        ),
        None
    )

    if student is None:
        return error_response("not_found", "Student not found")

    coach_id = student["coach_id"]

    task_id = "TASK-" + uuid.uuid4().hex[:8].upper()

    escalation = {
        "task_id": task_id,
        "student_id": student_id,
        "coach_id": coach_id,
        "reason": reason.strip(),
        "summary": summary.strip()
    }

    if "escalations" not in data:
        data["escalations"] = []

    data["escalations"].append(escalation)

    return {
        "ok": True,
        "data": {
            "task_id": task_id,
            "student_id": student_id,
            "coach_id": coach_id,
            "reason": reason.strip()
        }
    }


# --------------------------------------------------
# 8. LOG FEEDBACK
# --------------------------------------------------

def log_feedback(
    caller_id,
    role,
    student_id,
    text,
    data
):

    if not validate_caller(caller_id, role, data):
        return error_response("forbidden", "Invalid caller")

    accessible_ids = get_accessible_students(caller_id, role, data)

    if student_id not in accessible_ids:
        return error_response(
            "forbidden",
            "You cannot submit feedback for this student"
        )

    if not isinstance(text, str) or not text.strip():
        return error_response(
            "invalid_request",
            "Feedback text cannot be empty"
        )

    feedback_id = "FB-" + uuid.uuid4().hex[:8].upper()

    feedback = {
        "feedback_id": feedback_id,
        "student_id": student_id,
        "text": text.strip()
    }

    if "feedback" not in data:
        data["feedback"] = []

    data["feedback"].append(feedback)

    return {
        "ok": True,
        "data": {
            "feedback_id": feedback_id,
            "student_id": student_id
        }
    }


# --------------------------------------------------
# TEST TOOL 8
# --------------------------------------------------

if __name__ == "__main__":

    data = load_all_data()

    result = log_feedback(
        caller_id="ST010",
        role="teen",
        student_id="ST010",
        text="I enjoyed the mentor session.",
        data=data
    )

    print("Log feedback result:")
    print(result)
