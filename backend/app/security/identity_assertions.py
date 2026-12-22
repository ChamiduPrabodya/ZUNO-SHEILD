import sqlite3
import time
import uuid

import jwt

from app.database.connection import connect
from app.security.identity_context import VerifiedIdentity
from app.security.identity_keys import get_trusted_public_key

MAX_ASSERTION_LIFETIME_SECONDS = 60
CLOCK_SKEW_SECONDS = 5
ASSERTION_TYPE = "zuno-identity+jwt"


class IdentityVerificationError(Exception):
    pass


class IdentityBindingError(IdentityVerificationError):
    pass


class AssertionReplayError(IdentityVerificationError):
    pass


def _required_text(claims: dict, name: str, max_length: int = 200) -> str:
    value = claims.get(name)
    if not isinstance(value, str) or not value.strip() or len(value) > max_length:
        raise IdentityVerificationError(f"Invalid or missing {name} claim.")
    return value


def _reserve_once(organization_id: str, issuer: str, token_id: str, chatbot_id: str, request_id: str, now: int) -> None:
    try:
        with connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("DELETE FROM consumed_assertions WHERE organization_id=? AND consumed_at < ?", (organization_id, now - MAX_ASSERTION_LIFETIME_SECONDS - CLOCK_SKEW_SECONDS))
            db.execute(
                "INSERT INTO consumed_assertions (organization_id, issuer, jti, chatbot_id, request_id, consumed_at) VALUES (?, ?, ?, ?, ?, ?)",
                (organization_id, issuer, token_id, chatbot_id, request_id, now),
            )
    except sqlite3.IntegrityError as exc:
        raise AssertionReplayError("Identity assertion or request ID has already been used.") from exc


def verify_identity_assertion(
    token: str,
    request_id: str,
    chatbot: dict,
    *,
    now: int | None = None,
) -> VerifiedIdentity:
    if not token or len(token) > 8192:
        raise IdentityVerificationError("A valid signed identity assertion is required.")
    if not chatbot.get("trusted_issuer") or not chatbot.get("organization_id") or not chatbot.get("identity_audience"):
        raise IdentityBindingError("Chatbot identity trust is not configured.")
    try:
        parsed_request_id = str(uuid.UUID(request_id))
    except (ValueError, TypeError, AttributeError) as exc:
        raise IdentityVerificationError("Request ID must be a UUID.") from exc

    try:
        header = jwt.get_unverified_header(token)
        unverified = jwt.decode(token, options={"verify_signature": False, "verify_exp": False, "verify_aud": False})
    except jwt.PyJWTError as exc:
        raise IdentityVerificationError("Malformed identity assertion.") from exc
    if header.get("alg") != "EdDSA" or header.get("typ") != ASSERTION_TYPE:
        raise IdentityVerificationError("Only EdDSA ZUNO identity assertions are accepted.")
    issuer = _required_text(unverified, "iss")
    kid = _required_text(header, "kid", 100)
    if issuer != chatbot["trusted_issuer"]:
        raise IdentityBindingError("Assertion issuer does not match the registered chatbot.")
    public_key = get_trusted_public_key(chatbot["organization_id"], issuer, kid, now)
    if not public_key:
        raise IdentityVerificationError("Assertion signing key is not trusted or is outside its validity window.")

    timestamp = int(time.time()) if now is None else now
    try:
        claims = jwt.decode(
            token,
            public_key,
            algorithms=["EdDSA"],
            issuer=chatbot["trusted_issuer"],
            audience=chatbot["identity_audience"],
            leeway=CLOCK_SKEW_SECONDS,
            options={"require": ["iss", "sub", "aud", "iat", "exp", "jti", "org_id", "chatbot_id", "request_id"]},
        )
    except jwt.PyJWTError as exc:
        raise IdentityVerificationError("Identity assertion signature or registered claims are invalid.") from exc

    subject = _required_text(claims, "sub", 120)
    claim_org = _required_text(claims, "org_id", 120)
    claim_chatbot = _required_text(claims, "chatbot_id", 120)
    claim_request_id = _required_text(claims, "request_id", 80)
    token_id = _required_text(claims, "jti", 120)
    if len(token_id) < 16:
        raise IdentityVerificationError("Assertion jti must be an unpredictable identifier.")
    audience = claims.get("aud")
    if not isinstance(audience, str):
        raise IdentityVerificationError("Assertion audience must be a single string.")
    issued_at, expires_at = claims.get("iat"), claims.get("exp")
    if isinstance(issued_at, bool) or not isinstance(issued_at, int) or isinstance(expires_at, bool) or not isinstance(expires_at, int):
        raise IdentityVerificationError("Assertion iat and exp must be integer timestamps.")
    if issued_at > timestamp + CLOCK_SKEW_SECONDS:
        raise IdentityVerificationError("Assertion issued-at time is in the future.")
    if expires_at <= issued_at or expires_at - issued_at > MAX_ASSERTION_LIFETIME_SECONDS:
        raise IdentityVerificationError("Assertion lifetime is invalid or exceeds 60 seconds.")
    if claim_org != chatbot["organization_id"]:
        raise IdentityBindingError("Assertion organization does not match the registered chatbot.")
    if claim_chatbot != chatbot["id"]:
        raise IdentityBindingError("Assertion chatbot binding does not match the gateway path.")
    if claim_request_id != parsed_request_id:
        raise IdentityBindingError("Assertion is bound to a different request ID.")

    _reserve_once(claim_org, issuer, token_id, chatbot["id"], parsed_request_id, timestamp)
    return VerifiedIdentity(
        issuer=issuer,
        subject=subject,
        organization_id=claim_org,
        chatbot_id=claim_chatbot,
        audience=audience,
        issued_at=issued_at,
        expires_at=expires_at,
        token_id=token_id,
        request_id=parsed_request_id,
        key_id=kid,
    )
