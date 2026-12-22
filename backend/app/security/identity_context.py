from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class VerifiedIdentity:
    """Identity claims that have passed signature, claims, binding and replay checks."""

    issuer: str
    subject: str
    organization_id: str
    chatbot_id: str
    audience: str
    issued_at: int
    expires_at: int
    token_id: str
    request_id: str
    key_id: str


@dataclass(frozen=True, slots=True)
class AdminPrincipal:
    administrator_id: str
    email: str
    organization_id: str | None
    role: str
