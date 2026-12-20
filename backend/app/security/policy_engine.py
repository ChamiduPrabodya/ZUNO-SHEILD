from app.database.schemas import PolicyConfig


def decide(risk_score: int, policy: PolicyConfig) -> str:
    if risk_score >= policy.block_threshold:
        return "BLOCK"
    if risk_score >= policy.review_threshold:
        return "REVIEW"
    return "ALLOW"
