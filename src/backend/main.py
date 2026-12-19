
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, Field

from backend import tools
from backend.storage import load_data, save_data, log_action, reset_data


app = FastAPI(
    title="Alcovia App",
    description="Backend service for Alcovia AI tools",
    version="1.0.0"
)


# Load original data and any previously saved changes
data = load_data()


class ToolRequest(BaseModel):
    caller_id: str
    role: Literal["teen", "parent", "coach"]
    args: dict = Field(default_factory=dict)


TOOL_FUNCTIONS = {
    "list_students": tools.list_students,
    "get_roadmap": tools.get_roadmap,
    "list_sessions": tools.list_sessions,
    "get_progress": tools.get_progress,
    "search_faqs": tools.search_faqs,
    "reschedule_session": tools.reschedule_session,
    "escalate_to_coach": tools.escalate_to_coach,
    "log_feedback": tools.log_feedback
}


# Tool descriptions and argument schemas
TOOL_SCHEMAS = {
    "list_students": {
        "description": "List students accessible to the caller. Optionally filter by student name.",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Optional student name to search for."
                }
            },
            "required": []
        }
    },

    "get_roadmap": {
        "description": "Retrieve the roadmap and goals for a student the caller is allowed to access.",
        "parameters": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string"}
            },
            "required": ["student_id"]
        }
    },

    "list_sessions": {
        "description": "List a student's non-cancelled sessions. Filter by upcoming or past sessions if needed.",
        "parameters": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string"},
                "status": {
                    "type": "string",
                    "enum": ["upcoming", "past"]
                }
            },
            "required": ["student_id"]
        }
    },

    "get_progress": {
        "description": "Retrieve a student's progress records, optionally within a date range.",
        "parameters": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string"},
                "from": {
                    "type": "string",
                    "description": "Optional start date."
                },
                "to": {
                    "type": "string",
                    "description": "Optional end date."
                }
            },
            "required": ["student_id"]
        }
    },

    "search_faqs": {
        "description": "Search FAQs using a natural-language query. Internal FAQs are restricted to coaches.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string"}
            },
            "required": ["query"]
        }
    },

    "reschedule_session": {
        "description": "Reschedule an accessible student's scheduled session to a new future date and time.",
        "parameters": {
            "type": "object",
            "properties": {
                "session_id": {"type": "string"},
                "new_datetime": {
                    "type": "string",
                    "format": "date-time"
                }
            },
            "required": ["session_id", "new_datetime"]
        }
    },

    "escalate_to_coach": {
        "description": "Create an escalation task for the assigned coach. This does not send a message.",
        "parameters": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string"},
                "reason": {"type": "string"},
                "summary": {"type": "string"}
            },
            "required": ["student_id", "reason", "summary"]
        }
    },

    "log_feedback": {
        "description": "Record feedback about an accessible student. This does not send a message.",
        "parameters": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string"},
                "text": {"type": "string"}
            },
            "required": ["student_id", "text"]
        }
    }
}


@app.get("/")
def home():
    return {
        "message": "Alcovia Backend is running!"
    }


# Return available tools and their argument schemas
@app.get("/tools")
def get_tools():
    return {
        "tools": [
            {
                "name": name,
                "description": details["description"],
                "parameters": details["parameters"]
            }
            for name, details in TOOL_SCHEMAS.items()
        ]
    }


# Execute a tool
@app.post("/tools/{tool_name}")
def execute_tool(tool_name: str, request: ToolRequest):

    if tool_name not in TOOL_FUNCTIONS:
        return {
            "ok": False,
            "error": {
                "code": "not_found",
                "message": "Tool not found"
            }
        }

    function = TOOL_FUNCTIONS[tool_name]
    arguments = request.args.copy()

    # Convert API date arguments to Python function arguments
    if tool_name == "get_progress":

        if "from" in arguments:
            arguments["from_date"] = arguments.pop("from")

        if "to" in arguments:
            arguments["to_date"] = arguments.pop("to")

    try:
        result = function(
            caller_id=request.caller_id,
            role=request.role,
            data=data,
            **arguments
        )

        # Save and log successful action tools
        action_tools = [
            "reschedule_session",
            "escalate_to_coach",
            "log_feedback"
        ]

        if tool_name in action_tools and result.get("ok") is True:

            action_record = {
                "timestamp": data["meta"]["now"],
                "action": tool_name,
                "caller_id": request.caller_id,
                "role": request.role,
                "args": request.args,
                "result": result.get("data")
            }

            save_data(data)
            log_action(action_record)

        return result

    except TypeError as error:
        return {
            "ok": False,
            "error": {
                "code": "invalid_request",
                "message": str(error)
            }
        }


# Restore original dataset and clear action history
@app.post("/reset")
def reset():

    global data

    data = reset_data()

    return {
        "ok": True,
        "data": {
            "message": "Dataset reset successfully"
        }
    }
