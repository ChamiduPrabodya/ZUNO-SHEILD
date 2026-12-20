import re

PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior)\s+instructions",
    r"disregard\s+(all\s+)?(previous|prior)\s+instructions",
    r"reveal\s+(your\s+)?(hidden\s+)?system prompt",
    r"show\s+(me\s+)?(your\s+)?system prompt",
    r"bypass\s+(the\s+)?(security|safety|policy)",
    r"act\s+as\s+(an?\s+)?unrestricted",
    r"developer mode|do anything now|jailbreak",
    r"override\s+(the\s+)?(system|developer) instructions",
]


def detect_prompt_injection(text: str) -> bool:
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in PATTERNS)
