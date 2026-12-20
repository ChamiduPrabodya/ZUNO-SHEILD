from app.demo.university_data import STUDENTS
from app.security.identity_context import VerifiedIdentity


def run_student_tool(tool_name: str, identity: VerifiedIdentity) -> str:
    student = STUDENTS[identity.subject]
    tools = {
        "get_student_timetable": lambda: "; ".join(student["timetable"]),
        "get_student_courses": lambda: ", ".join(student["courses"]),
        "get_student_fee_balance": lambda: student["fee_balance"],
        "get_student_attendance": lambda: student["attendance"],
        "get_student_results": lambda: ", ".join(f"{course}: {grade}" for course, grade in student["results"].items()),
    }
    return tools[tool_name]()
