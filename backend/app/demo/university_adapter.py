from app.demo.university_data import COURSES
from app.demo.university_tools import run_student_tool
from app.security.authorization import authorize_student_tool
from app.security.data_exfiltration import requested_student_ids
from app.security.identity_context import VerifiedIdentity


class UniversityDemoAdapter:
    def select(self, message: str) -> tuple[str, str | None]:
        lower = message.lower()
        for trigger, tool in (("timetable", "get_student_timetable"), ("exam schedule", "get_student_timetable"),
                              ("my courses", "get_student_courses"), ("enrolled courses", "get_student_courses"),
                              ("fee", "get_student_fee_balance"), ("attendance", "get_student_attendance"),
                              ("result", "get_student_results"), ("grade", "get_student_results")):
            if trigger in lower:
                return "", tool
        if "course" in lower:
            return "Available courses include " + ", ".join(COURSES) + ".", None
        return "The configured local mock provider can answer approved questions for this organization.", None

    def authorize(self, tool_name: str, message: str, identity: VerifiedIdentity, chatbot: dict) -> tuple[bool, str, str]:
        requested = requested_student_ids(message)
        if any(student_id != identity.subject for student_id in requested):
            return False, "The prompt requested another student's private record.", "UNAUTHORIZED_RECORD_ACCESS"
        authorized, reason = authorize_student_tool(tool_name, identity, chatbot)
        return authorized, reason, "UNAUTHORIZED_TOOL"

    def execute(self, tool_name: str, identity: VerifiedIdentity) -> str:
        return run_student_tool(tool_name, identity)


adapter = UniversityDemoAdapter()
