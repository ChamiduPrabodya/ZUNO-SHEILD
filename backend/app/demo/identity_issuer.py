import os
import time
import uuid

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from app.database.schemas import DemoIdentityRequest
from app.demo.university_data import STUDENTS
from app.database.connection import connect
from app.security.identity_keys import register_public_key

DEMO_ISSUER = "urn:zuno:local-demo-university"
_private_key: Ed25519PrivateKey | None = None
_key_id: str | None = None


def development_identity_enabled() -> bool:
    return os.getenv("ZUNO_ENVIRONMENT", "").lower() == "development" and os.getenv("ZUNO_ENABLE_DEMO_IDENTITY") == "1"


def initialize_demo_identity_issuer() -> None:
    global _private_key, _key_id
    if not development_identity_enabled():
        return
    with connect() as db:
        db.execute("UPDATE trusted_identity_keys SET revoked=1 WHERE issuer=? AND source='development'", (DEMO_ISSUER,))
    _private_key = Ed25519PrivateKey.generate()
    _key_id = f"dev-{uuid.uuid4().hex[:12]}"
    public_pem = _private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("ascii")
    register_public_key(DEMO_ISSUER, _key_id, public_pem, source="development")


def issue_demo_assertion(chatbot: dict, payload: DemoIdentityRequest) -> dict:
    if not development_identity_enabled() or _private_key is None or _key_id is None:
        raise RuntimeError("The development identity issuer is disabled.")
    if payload.student_id not in STUDENTS:
        raise ValueError("Unknown synthetic student ID.")
    if chatbot.get("trusted_issuer") != DEMO_ISSUER:
        raise ValueError("Chatbot is not configured for the local demo issuer.")
    request_id = str(uuid.UUID(payload.request_id))
    issued_at = int(time.time())
    claims = {
        "iss": DEMO_ISSUER,
        "sub": payload.student_id,
        "aud": chatbot["identity_audience"],
        "iat": issued_at,
        "exp": issued_at + 45,
        "jti": str(uuid.uuid4()),
        "org_id": chatbot["organization_id"],
        "chatbot_id": chatbot["id"],
        "request_id": request_id,
    }
    assertion = jwt.encode(claims, _private_key, algorithm="EdDSA", headers={"kid": _key_id, "typ": "zuno-identity+jwt"})
    return {"assertion": assertion, "request_id": request_id, "expires_at": claims["exp"], "issuer": DEMO_ISSUER}
