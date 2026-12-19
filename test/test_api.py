
from fastapi.testclient import TestClient

from backend.main import app


client = TestClient(app)


# Test 1: Home endpoint
def test_home():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["message"] == "Alcovia Backend is running!"


# Test 2: Get all available tools
def test_get_tools():
    response = client.get("/tools")

    assert response.status_code == 200

    tools = response.json()["tools"]

    assert len(tools) == 8


# Test 3: Teen can access their own roadmap
def test_teen_access_own_roadmap():
    response = client.post(
        "/tools/get_roadmap",
        json={
            "caller_id": "ST001",
            "role": "teen",
            "args": {
                "student_id": "ST001"
            }
        }
    )

    assert response.status_code == 200
    assert response.json()["ok"] is True


# Test 4: Parent cannot access another parent's student
def test_parent_cannot_access_other_student():
    response = client.post(
        "/tools/get_roadmap",
        json={
            "caller_id": "P001",
            "role": "parent",
            "args": {
                "student_id": "ST002"
            }
        }
    )

    assert response.status_code == 200
    assert response.json()["ok"] is False
    assert response.json()["error"]["code"] == "forbidden"


# Test 5: Teen cannot access another student's roadmap
def test_teen_cannot_access_other_student():
    response = client.post(
        "/tools/get_roadmap",
        json={
            "caller_id": "ST001",
            "role": "teen",
            "args": {
                "student_id": "ST002"
            }
        }
    )

    assert response.json()["ok"] is False
    assert response.json()["error"]["code"] == "forbidden"


# Test 6: Invalid caller
def test_invalid_caller():
    response = client.post(
        "/tools/get_roadmap",
        json={
            "caller_id": "UNKNOWN123",
            "role": "parent",
            "args": {
                "student_id": "ST001"
            }
        }
    )

    assert response.json()["ok"] is False
    assert response.json()["error"]["code"] == "forbidden"


# Test 7: Missing required argument
def test_missing_student_id():
    response = client.post(
        "/tools/get_roadmap",
        json={
            "caller_id": "ST001",
            "role": "teen",
            "args": {}
        }
    )

    assert response.json()["ok"] is False
    assert response.json()["error"]["code"] == "invalid_request"


# Test 8: Unknown tool
def test_unknown_tool():
    response = client.post(
        "/tools/unknown_tool",
        json={
            "caller_id": "ST001",
            "role": "teen",
            "args": {}
        }
    )

    assert response.json()["ok"] is False
    assert response.json()["error"]["code"] == "not_found"
