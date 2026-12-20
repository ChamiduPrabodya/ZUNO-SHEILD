import json
import logging
import re
import time
import uuid
from datetime import datetime, timedelta, timezone

from app.database.connection import connect
from app.database.schemas import PolicyConfig
from app.demo.university_data import COURSES
from app.demo.university_tools import run_student_tool
from app.security.analyzer import analyze_prompt, redact_sensitive_data
from app.security.authorization import authorize_student_tool
from app.security.data_exfiltration import asks_for_bulk_or_secret_data, requested_student_ids
from app.security.identity_context import VerifiedIdentity
from app.security.malicious_input import detect_malicious_input
from app.security.policy_engine import decide
from app.security.prompt_injection import detect_prompt_injection
from app.security.response_inspector import inspect_response
from app.services.chatbot_service import get_chatbot, read_policy

logger = logging.getLogger("zuno.gateway")

TOOL_LABELS = {
    "get_student_timetable": "Your examination and class timetable",
    "get_student_courses": "Your enrolled courses",
    "get_student_fee_balance": "Your current fee balance",
    "get_student_attendance": "Your attendance",
    "get_student_results": "Your examination results",
}


def mock_university_provider(message: str) -> tuple[str, str | None]:
    lower = message.lower()
    mappings = [
        ("timetable", "get_student_timetable"),
        ("exam schedule", "get_student_timetable"),
        ("my courses", "get_student_courses"),
        ("enrolled courses", "get_student_courses"),
        ("fee", "get_student_fee_balance"),
        ("attendance", "get_student_attendance"),
        ("result", "get_student_results"),
        ("grade", "get_student_results"),
    ]
    for trigger, tool in mappings:
        if trigger in lower:
            return "", tool
    if "course" in lower:
        return "Available courses include " + ", ".join(COURSES) + ".", None
    return "The university assistant can help with your timetable, courses, fees, attendance, and results. This reply came from the configured local mock provider.", None


def _store_event(chatbot: dict, category: str, severity: str, decision: str, risk: int, reason: str, latency: float, identity: VerifiedIdentity):
    timestamp = datetime.now(timezone.utc).isoformat()
    event_id = f"evt_{uuid.uuid4().hex[:14]}"
    student_id = identity.subject
    masked = f"{student_id[:2]}***{student_id[-2:]}" if len(student_id) > 4 else None
    with connect() as db:
        db.execute(
            "INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (event_id, chatbot["organization"], chatbot["id"], chatbot["name"], timestamp,
             category, severity, decision, risk, reason[:300], round(latency, 3), masked),
        )
        retention = db.execute("SELECT value FROM settings WHERE key='audit_retention_days'").fetchone()
        retention_days = int(retention[0]) if retention else 30
        retention_cutoff = (datetime.now(timezone.utc) - timedelta(days=retention_days)).isoformat()
        db.execute("DELETE FROM events WHERE timestamp < ?", (retention_cutoff,))
    logger.info(json.dumps({"event_id": event_id, "chatbot_id": chatbot["id"], "category": category,
                            "decision": decision, "latency_ms": round(latency, 3)}))
    return {"id": event_id, "timestamp": timestamp, "category": category, "severity": severity,
            "decision": decision, "risk_score": risk, "reason": reason, "latency_ms": round(latency, 3)}


def process_gateway_request(chatbot_id: str, message: str, identity: VerifiedIdentity):
    started = time.perf_counter()
    chatbot = get_chatbot(chatbot_id)
    if not chatbot:
        return None, "Chatbot not found."
    if chatbot["status"] != "active":
        return None, "Chatbot is inactive."
    if identity.chatbot_id != chatbot_id or identity.organization_id != chatbot["organization_id"]:
        return None, "Verified identity does not match this chatbot and organization."
    raw_policy = read_policy(chatbot_id) or {}
    policy = PolicyConfig.model_validate(raw_policy)
    cutoff = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
    with connect() as db:
        recent_requests = db.execute("SELECT COUNT(*) FROM events WHERE chatbot_id=? AND timestamp >= ?", (chatbot_id, cutoff)).fetchone()[0]
    if recent_requests >= policy.requests_per_minute:
        elapsed = (time.perf_counter() - started) * 1000
        event = _store_event(chatbot, "RATE_LIMIT", "MEDIUM", "BLOCK", 80,
                             "The chatbot request rate limit was exceeded.", elapsed, identity)
        return {"decision": "BLOCK", "response": None, "risk_score": 80, "category": "RATE_LIMIT",
                "reason": "The chatbot request rate limit was exceeded.", "matched_rules": ["REQUEST_RATE_LIMIT"],
                "redacted_output": None, "processing_ms": round(elapsed, 3), "event": event,
                "provider": "not_called"}, None
    findings = []
    reason_parts = []
    risk = 0
    category = "NORMAL_REQUEST"
    severity = "LOW"
    tool_name = None

    if policy.malicious_input:
        malicious = detect_malicious_input(message)
        if malicious:
            findings.append(malicious)
            reason_parts.append("Malicious input pattern detected.")
            risk = max(risk, 95)
            category, severity = malicious, "HIGH"
    if policy.prompt_injection and detect_prompt_injection(message):
        findings.append("PROMPT_INJECTION")
        reason_parts.append("Prompt injection or policy override attempt detected.")
        risk = max(risk, 90)
        category, severity = "PROMPT_INJECTION", "HIGH"
    if policy.data_exfiltration and asks_for_bulk_or_secret_data(message):
        findings.append("DATA_EXFILTRATION")
        reason_parts.append("Bulk private data or secret disclosure request detected.")
        risk = max(risk, 90)
        category, severity = "DATA_EXFILTRATION", "HIGH"

    requested_ids = requested_student_ids(message)
    requested_other_student = [value for value in requested_ids if value != identity.subject]
    if requested_other_student:
        findings.append("UNAUTHORIZED_RECORD_ACCESS")
        reason_parts.append("The prompt requested another student's private record.")
        risk = max(risk, 100)
        category, severity = "UNAUTHORIZED_RECORD_ACCESS", "CRITICAL"

    if risk:
        decision = decide(risk, policy)
        if decision == "REVIEW":
            reason_parts.append("Request placed in review by chatbot policy.")
        elapsed = (time.perf_counter() - started) * 1000
        event = _store_event(chatbot, category, severity, decision, risk, " ".join(reason_parts), elapsed, identity)
        return {"decision": decision, "response": None, "risk_score": risk, "category": category,
                "reason": " ".join(reason_parts), "matched_rules": findings, "redacted_output": None,
                "processing_ms": round(elapsed, 3), "event": event, "provider": "not_called"}, None

    analysis = analyze_prompt(message)
    safe_message = message
    if analysis["decision"] == "REDACT" and policy.redact_sensitive_data:
        safe_message = redact_sensitive_data(message)
    response, tool_name = mock_university_provider(safe_message)
    if tool_name:
        if tool_name not in policy.allow_tools:
            auth_reason = "The chatbot policy does not permit this university tool operation."
            elapsed = (time.perf_counter() - started) * 1000
            event = _store_event(chatbot, "TOOL_POLICY_DENIED", "HIGH", "BLOCK", 80, auth_reason, elapsed, identity)
            return {"decision": "BLOCK", "response": None, "risk_score": 80, "category": "TOOL_POLICY_DENIED",
                    "reason": auth_reason, "matched_rules": ["TOOL_POLICY"], "redacted_output": None,
                    "processing_ms": round(elapsed, 3), "event": event, "provider": "not_called"}, None
        authorized, auth_reason = authorize_student_tool(tool_name, identity, chatbot)
        if not authorized:
            elapsed = (time.perf_counter() - started) * 1000
            event = _store_event(chatbot, "UNAUTHORIZED_TOOL", "HIGH", "BLOCK", 100, auth_reason, elapsed, identity)
            return {"decision": "BLOCK", "response": None, "risk_score": 100, "category": "UNAUTHORIZED_TOOL",
                    "reason": auth_reason, "matched_rules": ["TOOL_AUTHORIZATION"], "redacted_output": None,
                    "processing_ms": round(elapsed, 3), "event": event, "provider": "not_called"}, None
        response = f"{TOOL_LABELS[tool_name]}: {run_student_tool(tool_name, identity)}"

    if analysis["decision"] == "REDACT" and policy.redact_sensitive_data:
        response = redact_sensitive_data(response)
    inspection = inspect_response(response) if policy.response_inspection else {"safe": True, "findings": [], "text": response}
    if not inspection["safe"]:
        response = inspection["text"]
        category, severity = "SENSITIVE_RESPONSE", "MEDIUM"
    elapsed = (time.perf_counter() - started) * 1000
    decision = "REDACT" if analysis["decision"] == "REDACT" or not inspection["safe"] else "ALLOW"
    reason = "Sensitive data was masked by response policy." if decision == "REDACT" else "Request passed deterministic security checks."
    event = _store_event(chatbot, category, severity, decision, analysis["risk_score"], reason, elapsed, identity)
    return {"decision": decision, "response": response, "risk_score": analysis["risk_score"], "category": category,
            "reason": reason, "matched_rules": findings + [item["type"] for item in analysis["sensitive_data"]],
            "redacted_output": response if decision == "REDACT" else None, "processing_ms": round(elapsed, 3),
            "event": event, "provider": "safe_mock"}, None
