import json
import logging
import re
import time
import uuid
from datetime import datetime, timedelta, timezone

from app.database.connection import connect
from app.database.schemas import PolicyConfig
from app.security.analyzer import analyze_prompt, redact_sensitive_data
from app.security.data_exfiltration import asks_for_bulk_or_secret_data
from app.security.identity_context import VerifiedIdentity
from app.security.malicious_input import detect_malicious_input
from app.security.policy_engine import decide
from app.security.prompt_injection import detect_prompt_injection
from app.security.response_inspector import inspect_response
from app.services.chatbot_service import read_policy
from app.database.repositories import get_gateway_chatbot
from app.tools.registry import get_tool_adapter

logger = logging.getLogger("zuno.gateway")

def _store_event(chatbot: dict, category: str, severity: str, decision: str, risk: int, reason: str, latency: float, identity: VerifiedIdentity):
    timestamp = datetime.now(timezone.utc).isoformat()
    event_id = f"evt_{uuid.uuid4().hex[:14]}"
    student_id = identity.subject
    masked = f"{student_id[:2]}***{student_id[-2:]}" if len(student_id) > 4 else None
    with connect() as db:
        db.execute(
            "INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (event_id, chatbot["organization_id"], chatbot["id"], chatbot["name"], timestamp,
             category, severity, decision, risk, reason[:300], round(latency, 3), masked),
        )
        retention = db.execute("SELECT value FROM organization_settings WHERE organization_id=? AND key='audit_retention_days'", (chatbot["organization_id"],)).fetchone()
        retention_days = int(retention[0]) if retention else 30
        retention_cutoff = (datetime.now(timezone.utc) - timedelta(days=retention_days)).isoformat()
        db.execute("DELETE FROM events WHERE organization_id=? AND timestamp < ?", (chatbot["organization_id"], retention_cutoff))
    logger.info(json.dumps({"event_id": event_id, "chatbot_id": chatbot["id"], "category": category,
                            "decision": decision, "latency_ms": round(latency, 3)}))
    return {"id": event_id, "timestamp": timestamp, "category": category, "severity": severity,
            "decision": decision, "risk_score": risk, "reason": reason, "latency_ms": round(latency, 3)}


def process_gateway_request(chatbot_id: str, message: str, identity: VerifiedIdentity):
    started = time.perf_counter()
    chatbot = get_gateway_chatbot(chatbot_id)
    if not chatbot:
        return None, "Chatbot not found."
    if chatbot["status"] != "active":
        return None, "Chatbot is inactive."
    if identity.chatbot_id != chatbot_id or identity.organization_id != chatbot["organization_id"]:
        return None, "Verified identity does not match this chatbot and organization."
    with connect() as db:
        active_org = db.execute("SELECT status FROM organizations WHERE id=?", (chatbot["organization_id"],)).fetchone()
    if not active_org or active_org[0] != "active":
        return None, "Organization is suspended."
    raw_policy = read_policy(chatbot_id, chatbot["organization_id"]) or {}
    policy = PolicyConfig.model_validate(raw_policy)
    cutoff = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
    with connect() as db:
        recent_requests = db.execute("SELECT COUNT(*) FROM events WHERE organization_id=? AND chatbot_id=? AND timestamp >= ?", (chatbot["organization_id"], chatbot_id, cutoff)).fetchone()[0]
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
    try:
        tool_adapter = get_tool_adapter(chatbot)
        response, tool_name = tool_adapter.select(safe_message)
    except LookupError:
        tool_adapter = None
        response, tool_name = ("No provider adapter is configured for this chatbot.", None)
    if tool_name:
        if tool_name not in policy.allow_tools:
            auth_reason = "The chatbot policy does not permit this university tool operation."
            elapsed = (time.perf_counter() - started) * 1000
            event = _store_event(chatbot, "TOOL_POLICY_DENIED", "HIGH", "BLOCK", 80, auth_reason, elapsed, identity)
            return {"decision": "BLOCK", "response": None, "risk_score": 80, "category": "TOOL_POLICY_DENIED",
                    "reason": auth_reason, "matched_rules": ["TOOL_POLICY"], "redacted_output": None,
                    "processing_ms": round(elapsed, 3), "event": event, "provider": "not_called"}, None
        authorized, auth_reason, denial_category = tool_adapter.authorize(tool_name, safe_message, identity, chatbot)
        if not authorized:
            elapsed = (time.perf_counter() - started) * 1000
            event = _store_event(chatbot, denial_category, "CRITICAL" if denial_category == "UNAUTHORIZED_RECORD_ACCESS" else "HIGH", "BLOCK", 100, auth_reason, elapsed, identity)
            return {"decision": "BLOCK", "response": None, "risk_score": 100, "category": denial_category,
                    "reason": auth_reason, "matched_rules": ["TOOL_AUTHORIZATION"], "redacted_output": None,
                    "processing_ms": round(elapsed, 3), "event": event, "provider": "not_called"}, None
        response = tool_adapter.execute(tool_name, identity)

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
