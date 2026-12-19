# Alcovia Backend – AI Tools API

## Overview
A FastAPI-based backend service that exposes eight tools for an AI-powered student guidance platform. It supports student information retrieval, roadmaps, sessions, progress tracking, FAQ search, rescheduling, coach escalation, and feedback logging.

## Tech Stack
- Python 3.12
- FastAPI
- Uvicorn
- Pydantic
- JSON-based storage
- Pytest

## Setup and Run

Install dependencies:

```bash
uv sync
```

Start the server:

```bash
uv run uvicorn backend.main:app --reload
```

Open Swagger documentation:

http://127.0.0.1:8000/docs

## Available Tools

1. list_students
2. get_roadmap
3. list_sessions
4. get_progress
5. search_faqs
6. reschedule_session
7. escalate_to_coach
8. log_feedback

Use `GET /tools` to retrieve tool descriptions and argument schemas.

Use `POST /tools/{tool_name}` to execute a tool.

Use `POST /reset` to restore the original dataset and clear the action log.

## Access Control

- Teens can access only their own information.
- Parents can access only their linked children.
- Coaches can access only their assigned students.
- Internal FAQs are restricted to coaches.

## Storage and Logging

- Original datasets are stored as JSON files in the `data/` directory.
- Changes are persisted in `state.json`.
- Successful actions are recorded in `actions_log.jsonl`.
- The reset endpoint restores the original data.

## Design Decisions

- The current application time is read from `meta.json`, rather than the system clock.
- Conflicting FAQ policies are preserved as provided in the dataset. Where relevant, the newer FAQ entry is treated as more recent guidance.
- Escalations and feedback create internal records; they do not send messages.
- JSON files are used instead of a database to keep the implementation simple.

## Testing

Run automated tests:

```bash
uv run pytest -v
```

The project includes tests for API availability, tool discovery, access control, invalid callers, missing arguments, and unknown tools.
