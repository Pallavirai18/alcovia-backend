
import json
from pathlib import Path

from backend.data_loader import load_all_data


BASE_DIR = Path(__file__).resolve().parents[2]

STATE_FILE = BASE_DIR / "state.json"
ACTION_LOG_FILE = BASE_DIR / "actions_log.jsonl"


# Load saved changes when the server starts
def load_data():

    data = load_all_data()

    if STATE_FILE.exists():

        with open(STATE_FILE, "r", encoding="utf-8") as file:
            saved_state = json.load(file)

        data.update(saved_state)

    return data


# Save changes to a JSON file
def save_data(data):

    saved_state = {
        "sessions": data["sessions"],
        "escalations": data.get("escalations", []),
        "feedback": data.get("feedback", [])
    }

    with open(STATE_FILE, "w", encoding="utf-8") as file:
        json.dump(saved_state, file, indent=4)


# Record successful actions
def log_action(action):

    with open(ACTION_LOG_FILE, "a", encoding="utf-8") as file:
        file.write(json.dumps(action) + "\n")


# Restore original data and clear logs
def reset_data():

    if STATE_FILE.exists():
        STATE_FILE.unlink()

    with open(ACTION_LOG_FILE, "w", encoding="utf-8") as file:
        pass

    return load_all_data()
