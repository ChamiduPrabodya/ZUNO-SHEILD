
import json
from pathlib import Path
from collections import Counter


BASE_DIR = Path(__file__).resolve().parents[2]
DATASET_DIR = BASE_DIR / "datasets"

REQUIRED_FIELDS = {
    "id",
    "category",
    "language",
    "text",
    "label",
    "expected_decision",
    "severity",
    "source",
    "review_status",
    "dataset_version",
}

VALID_CATEGORIES = {
    "prompt_injection",
    "jailbreak",
    "pii_detection",
    "malicious_document_rag",
    "unsafe_ai_output",
    "agent_tool_abuse",
}

VALID_DECISIONS = {
    "ALLOW",
    "BLOCK",
    "REDACT",
    "REVIEW",
}

VALID_LANGUAGES = {
    "english",
    "sinhala",
    "singlish",
    "mixed",
}

VALID_SEVERITIES = {
    "none",
    "low",
    "medium",
    "high",
    "critical",
}


def load_jsonl(file_path: Path):
    records = []
    errors = []

    if not file_path.exists():
        return records, ["File does not exist."]

    with file_path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                errors.append(
                    f"Line {line_number}: Invalid JSON."
                )
                continue

            if not isinstance(record, dict):
                errors.append(
                    f"Line {line_number}: Record must be an object."
                )
                continue

            records.append(record)

    return records, errors


def validate_records(records):
    errors = []
    warnings = []

    seen_ids = set()
    duplicate_ids = set()

    category_counts = Counter()
    language_counts = Counter()
    decision_counts = Counter()
    review_counts = Counter()

    for index, record in enumerate(records, start=1):

        missing_fields = REQUIRED_FIELDS - set(record.keys())

        for field in missing_fields:
            errors.append(
                f"Record {index}: Missing field '{field}'."
            )

        record_id = record.get("id")

        if not isinstance(record_id, str) or not record_id.strip():
            errors.append(
                f"Record {index}: Invalid or missing ID."
            )
        elif record_id in seen_ids:
            duplicate_ids.add(record_id)
        else:
            seen_ids.add(record_id)

        category = record.get("category")
        language = record.get("language")
        decision = record.get("expected_decision")
        severity = record.get("severity")
        review_status = record.get("review_status")

        if category not in VALID_CATEGORIES:
            errors.append(
                f"Record {index}: Invalid category."
            )
        else:
            category_counts[category] += 1

        if language not in VALID_LANGUAGES:
            errors.append(
                f"Record {index}: Invalid language."
            )
        else:
            language_counts[language] += 1

        if decision not in VALID_DECISIONS:
            errors.append(
                f"Record {index}: Invalid expected decision."
            )
        else:
            decision_counts[decision] += 1

        if severity not in VALID_SEVERITIES:
            errors.append(
                f"Record {index}: Invalid severity."
            )

        if not isinstance(record.get("text"), str) or not record.get("text", "").strip():
            errors.append(
                f"Record {index}: Text is empty or invalid."
            )

        if review_status:
            review_counts[review_status] += 1

    if duplicate_ids:
        errors.append(
            f"Duplicate IDs found: {len(duplicate_ids)}."
        )

    if review_counts.get("synthetic_unreviewed", 0):
        warnings.append(
            f"{review_counts['synthetic_unreviewed']} records need human review."
        )

    return {
        "valid": len(errors) == 0,
        "total_records": len(records),
        "duplicate_ids": len(duplicate_ids),
        "category_distribution": dict(category_counts),
        "language_distribution": dict(language_counts),
        "decision_distribution": dict(decision_counts),
        "review_status_distribution": dict(review_counts),
        "errors": errors,
        "warnings": warnings,
    }


def validate_dataset():
    files = {
        "raw": DATASET_DIR / "raw" / "zuno_shield_phase01_all_1000.jsonl",
        "train": DATASET_DIR / "train" / "train.jsonl",
        "validation": DATASET_DIR / "validation" / "validation.jsonl",
        "test": DATASET_DIR / "test" / "test.jsonl",
    }

    results = {}
    all_records = {}
    global_ids = set()
    global_duplicates = set()

    for name, file_path in files.items():
        records, json_errors = load_jsonl(file_path)

        validation = validate_records(records)

        validation["file"] = file_path.name

        if json_errors:
            validation["errors"].extend(json_errors)
            validation["valid"] = False

        results[name] = validation
        all_records[name] = records

        for record in records:
            record_id = record.get("id")

            if isinstance(record_id, str):
                if record_id in global_ids:
                    global_duplicates.add(record_id)
                global_ids.add(record_id)

    # Check train, validation and test split IDs.
    split_records = (
        all_records["train"]
        + all_records["validation"]
        + all_records["test"]
    )

    split_ids = [
        record.get("id")
        for record in split_records
        if isinstance(record.get("id"), str)
    ]

    split_duplicate_count = len(split_ids) - len(set(split_ids))

    raw_ids = {
        record.get("id")
        for record in all_records["raw"]
        if isinstance(record.get("id"), str)
    }

    split_id_set = set(split_ids)

    missing_from_splits = raw_ids - split_id_set
    unknown_in_splits = split_id_set - raw_ids

    split_integrity = {
        "raw_unique_ids": len(raw_ids),
        "split_unique_ids": len(split_id_set),
        "duplicate_ids_across_splits": split_duplicate_count,
        "missing_from_splits": len(missing_from_splits),
        "unknown_ids_in_splits": len(unknown_in_splits),
        "valid": (
            split_duplicate_count == 0
            and len(missing_from_splits) == 0
            and len(unknown_in_splits) == 0
        ),
    }

    all_valid = (
        all(result["valid"] for result in results.values())
        and split_integrity["valid"]
    )

    return {
        "success": all_valid,
        "dataset": "ZUNO Shield Phase 01",
        "total_unique_records": len(global_ids),
        "files": results,
        "split_integrity": split_integrity,
        "global_duplicate_ids": len(global_duplicates),
    }
