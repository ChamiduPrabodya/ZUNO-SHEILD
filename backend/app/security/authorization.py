from app.demo.university_data import STUDENTS
from app.security.identity_context import VerifiedIdentity


def authorize_student_tool(tool_name: str, identity: VerifiedIdentity, chatbot: dict) -> tuple[bool, str]:
    if tool_name not in {
        "get_student_timetable", "get_student_courses", "get_student_fee_balance",
        "get_student_attendance", "get_student_results",
    }:
        return False, "The requested tool is not on the approved university tool list."
    if identity.subject not in STUDENTS:
        return False, "The verified student subject is not present in the university backend."
    if identity.chatbot_id != chatbot["id"] or identity.organization_id != chatbot["organization_id"]:
        return False, "Verified identity is not bound to this chatbot and organization."
    return True, "Authorized for the authenticated student's own records."
