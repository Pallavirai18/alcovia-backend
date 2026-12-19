
import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]


DATA_DIR = BASE_DIR / "data"


def load_json(filename):
    file_path = DATA_DIR / filename

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def load_all_data():
    return {
        "students": load_json("students.json"),
        "parents": load_json("parents.json"),
        "coaches": load_json("coaches.json"),
        "roadmaps": load_json("roadmaps.json"),
        "sessions": load_json("sessions.json"),
        "progress_logs": load_json("progress_logs.json"),
        "faqs": load_json("faqs.json"),
        "meta": load_json("meta.json"),
        "sample_calls": load_json("sample_calls.json")
    }
if __name__ == "__main__":
    data = load_all_data()

    for name, records in data.items():
        print(name, ":", type(records).__name__, len(records))