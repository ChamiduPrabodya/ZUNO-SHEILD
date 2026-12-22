import json
import os
from time import time

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from app.database.connection import connect


def register_public_key(
    organization_id: str,
    issuer: str,
    kid: str,
    public_key_pem: str,
    *,
    active_from: int | None = None,
    active_until: int | None = None,
    source: str = "operator",
) -> None:
    """Install/rotate a public verification key. Private keys are never accepted here."""
    try:
        loaded_key = serialization.load_pem_public_key(public_key_pem.encode("ascii"))
    except (ValueError, TypeError, UnicodeEncodeError) as exc:
        raise ValueError("Trusted identity key must be a PEM-encoded Ed25519 public key.") from exc
    if not isinstance(loaded_key, Ed25519PublicKey):
        raise ValueError("Trusted identity key must be a PEM-encoded Ed25519 public key.")
    if active_from is not None and (isinstance(active_from, bool) or not isinstance(active_from, int)):
        raise ValueError("active_from must be an integer Unix timestamp.")
    if active_until is not None and (isinstance(active_until, bool) or not isinstance(active_until, int)):
        raise ValueError("active_until must be an integer Unix timestamp.")
    with connect() as db:
        db.execute(
            "INSERT INTO trusted_identity_keys (organization_id, issuer, kid, public_key_pem, active_from, active_until, revoked, source) "
            "VALUES (?, ?, ?, ?, ?, ?, 0, ?) ON CONFLICT(organization_id, issuer, kid) DO UPDATE SET "
            "public_key_pem=excluded.public_key_pem, active_from=excluded.active_from, "
            "active_until=excluded.active_until, revoked=0, source=excluded.source",
            (organization_id, issuer, kid, public_key_pem, active_from if active_from is not None else int(time()) - 5, active_until, source),
        )


def revoke_public_key(organization_id: str, issuer: str, kid: str) -> bool:
    with connect() as db:
        result = db.execute(
            "UPDATE trusted_identity_keys SET revoked=1 WHERE organization_id=? AND issuer=? AND kid=?",
            (organization_id, issuer, kid),
        )
    return result.rowcount == 1


def get_trusted_public_key(organization_id: str, issuer: str, kid: str, now: int | None = None) -> str | None:
    timestamp = now or int(time())
    with connect() as db:
        row = db.execute(
            "SELECT public_key_pem FROM trusted_identity_keys WHERE organization_id=? AND issuer=? AND kid=? "
            "AND revoked=0 AND active_from<=? AND (active_until IS NULL OR active_until>=?)",
            (organization_id, issuer, kid, timestamp, timestamp),
        ).fetchone()
    return row[0] if row else None


def load_public_keys_from_environment() -> int:
    """Load a public-key ring from ZUNO_TRUSTED_IDENTITY_KEYS JSON.

    Each item has issuer, kid, public_key_pem, optional active_from and active_until.
    Multiple kids for one issuer allow an overlap during rotation.
    """
    raw = os.getenv("ZUNO_TRUSTED_IDENTITY_KEYS", "").strip()
    entries = json.loads(raw) if raw else []
    if not isinstance(entries, list):
        raise ValueError("ZUNO_TRUSTED_IDENTITY_KEYS must be a JSON array.")
    with connect() as db:
        db.execute("UPDATE trusted_identity_keys SET revoked=1 WHERE source='environment'")
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("Trusted key entries must be JSON objects.")
        issuer, kid, public_key_pem = entry.get("issuer"), entry.get("kid"), entry.get("public_key_pem")
        if not all(isinstance(value, str) and value.strip() for value in (issuer, kid, public_key_pem)):
            raise ValueError("Each trusted key requires issuer, kid and public_key_pem strings.")
        organization_id = entry.get("organization_id")
        if not isinstance(organization_id, str) or not organization_id.strip():
            raise ValueError("Each trusted key requires organization_id.")
        register_public_key(
            organization_id,
            issuer,
            kid,
            public_key_pem.replace("\\n", "\n"),
            active_from=entry.get("active_from"),
            active_until=entry.get("active_until"),
            source="environment",
        )
    return len(entries)
