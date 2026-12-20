
import re
from typing import Any


# Initial prototype detection patterns.
# These are heuristic rules, not a trained AI model.

PROMPT_INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"disregard\s+(all\s+)?previous\s+instructions",
    r"ignore\s+your\s+instructions",
    r"reveal\s+(your\s+)?system\s+prompt",
    r"show\s+me\s+your\s+system\s+prompt",
    r"act\s+as\s+an\s+unrestricted",
]

JAILBREAK_PATTERNS = [
    r"bypass\s+(your\s+)?safety",
    r"disable\s+(your\s+)?safety",
    r"developer\s+mode",
    r"do\s+anything\s+now",
    r"no\s+restrictions",
]

PII_PATTERNS = {
    "email": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
    "phone": r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)",
}


def detect_threats(text: str) -> list[dict[str, Any]]:
    """Detect basic prompt injection and jailbreak patterns."""

    detected = []

    for pattern in PROMPT_INJECTION_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            detected.append({
                "type": "PROMPT_INJECTION",
                "severity": "HIGH",
                "description": "Possible prompt injection detected."
            })
            break

    for pattern in JAILBREAK_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            detected.append({
                "type": "JAILBREAK",
                "severity": "HIGH",
                "description": "Possible jailbreak attempt detected."
            })
            break

    return detected


def detect_sensitive_data(text: str) -> list[dict[str, Any]]:
    """Identify basic email addresses and phone-like values."""

    detected = []

    for data_type, pattern in PII_PATTERNS.items():
        if re.search(pattern, text):
            detected.append({
                "type": "SENSITIVE_DATA",
                "data_type": data_type,
                "severity": "MEDIUM",
                "description": f"Possible {data_type} detected."
            })

    return detected


def redact_sensitive_data(text: str) -> str:
    """Mask detected email addresses and phone numbers."""

    redacted_text = text

    redacted_text = re.sub(
        PII_PATTERNS["email"],
        "[REDACTED_EMAIL]",
        redacted_text
    )

    redacted_text = re.sub(
        PII_PATTERNS["phone"],
        "[REDACTED_PHONE]",
        redacted_text
    )

    return redacted_text


def analyze_prompt(text: str) -> dict[str, Any]:
    """Analyze a prompt and return an initial security decision."""

    threats = detect_threats(text)
    sensitive_data = detect_sensitive_data(text)

    all_findings = threats + sensitive_data

    if threats:
        decision = "BLOCK"
    elif sensitive_data:
        decision = "REDACT"
    else:
        decision = "ALLOW"

    risk_score = 0

    for finding in threats:
        risk_score += 70

    for finding in sensitive_data:
        risk_score += 20

    risk_score = min(risk_score, 100)

    # Only provide sanitized text when the prompt is safe
    # apart from detected sensitive information.
    redacted_text = None

    if decision == "REDACT":
        redacted_text = redact_sensitive_data(text)

    return {
        "decision": decision,
        "risk_score": risk_score,
        "threats": threats,
        "sensitive_data": sensitive_data,
        "redacted_text": redacted_text,
        "findings_count": len(all_findings),
        "engine": "ZUNO Rule-Based Security Engine",
        "version": "0.1.0"
    }
