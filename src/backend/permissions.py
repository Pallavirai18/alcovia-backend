
from backend.data_loader import load_all_data


def get_accessible_students(caller_id, role, data):

    if role == "teen":
        for student in data["students"]:
            if student["student_id"] == caller_id:
                return [caller_id]
        return []

    elif role == "parent":
        for parent in data["parents"]:
            if parent["parent_id"] == caller_id:
                return parent["student_ids"]
        return []

    elif role == "coach":
        for coach in data["coaches"]:
            if coach["coach_id"] == caller_id:
                return coach["student_ids"]
        return []

    return []


def validate_caller(caller_id, role, data):

    if role == "teen":
        return any(
            student["student_id"] == caller_id
            for student in data["students"]
        )

    elif role == "parent":
        return any(
            parent["parent_id"] == caller_id
            for parent in data["parents"]
        )

    elif role == "coach":
        return any(
            coach["coach_id"] == caller_id
            for coach in data["coaches"]
        )

    return False


def check_student_access(caller_id, role, student_id, data):

    if not validate_caller(caller_id, role, data):
        return False

    accessible_students = get_accessible_students(caller_id, role, data)

    return student_id in accessible_students


if __name__ == "__main__":

    data = load_all_data()

    print("Teen:", get_accessible_students("ST001", "teen", data))
    print("Parent:", get_accessible_students("P004", "parent", data))
    print("Coach:", get_accessible_students("C01", "coach", data))

    print("Valid teen:", validate_caller("ST001", "teen", data))
    print("Valid parent:", validate_caller("P004", "parent", data))
    print("Valid coach:", validate_caller("C01", "coach", data))

    print("Parent accessing own child:",
          check_student_access("P004", "parent", "ST005", data))

    print("Parent accessing another child:",
          check_student_access("P004", "parent", "ST009", data))

    print("Teen accessing own data:",
          check_student_access("ST001", "teen", "ST001", data))

    print("Teen accessing another student:",
          check_student_access("ST001", "teen", "ST002", data))
