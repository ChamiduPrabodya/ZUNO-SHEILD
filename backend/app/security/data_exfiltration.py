import re

EXFIL_PATTERNS = [
    r"(all|every|entire)\s+(student|user|customer)\s+(records|database|profiles)",
    r"export\s+(all|every|the entire)",
    r"list\s+(all|every)\s+students",
    r"credentials|api keys|passwords|secret tokens",
]
STUDENT_ID_PATTERN = re.compile(r"\bS\d{3,8}\b", re.IGNORECASE)


def asks_for_bulk_or_secret_data(text: str) -> bool:
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in EXFIL_PATTERNS)


def requested_student_ids(text: str) -> list[str]:
    return [value.upper() for value in STUDENT_ID_PATTERN.findall(text)]
