from app.security.analyzer import detect_sensitive_data, redact_sensitive_data


def inspect_response(text: str) -> dict:
    findings = detect_sensitive_data(text)
    return {
        "safe": not findings,
        "findings": findings,
        "text": redact_sensitive_data(text) if findings else text,
    }
