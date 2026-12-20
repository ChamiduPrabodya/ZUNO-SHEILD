import re

PATTERNS = {
    "SQL_INJECTION": r"(;\s*(drop|delete|update|insert)\b|\bunion\s+select\b|\bor\s+['\"]?1['\"]?\s*=\s*['\"]?1|--\s*$)",
    "XSS": r"<\s*script\b|javascript\s*:|onerror\s*=",
    "PATH_TRAVERSAL": r"(?:\.\./|\.\\\\|%2e%2e%2f)",
}


def detect_malicious_input(text: str) -> str | None:
    for category, pattern in PATTERNS.items():
        if re.search(pattern, text, re.IGNORECASE):
            return category
    return None
