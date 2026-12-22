"""Versioned SQLite migrations for ZUNO's local prototype database.

Database access is isolated behind repositories so this schema can be ported to
PostgreSQL without changing API authorization rules. SQLite migrations are kept
explicit because tenant ownership requires a careful Phase 2 data conversion.
"""

import re
import uuid
from datetime import datetime, timezone


def _table_rows(db, table: str) -> list[dict]:
    try:
        return [dict(row) for row in db.execute(f"SELECT * FROM {table}").fetchall()]
    except Exception:
        return []


def _slug(value: str) -> str:
    result = re.sub(r"[^a-z0-9]+", "-", (value or "legacy-organization").lower()).strip("-")[:90]
    return result or "legacy-organization"


def _legacy_org_name(value: str | None) -> str:
    return (value or "Legacy Organization").strip() or "Legacy Organization"


def _execute_script(db, script: str) -> None:
    """Execute simple DDL statements without sqlite3.executescript's implicit commit."""
    for statement in script.split(";"):
        if statement.strip():
            db.execute(statement)


def migrate_tenant_schema(db) -> None:
    bots = _table_rows(db, "chatbots")
    policies = _table_rows(db, "policies")
    events = _table_rows(db, "events")
    settings = {row.get("key"): row.get("value") for row in _table_rows(db, "settings")}
    old_keys = _table_rows(db, "trusted_identity_keys")
    old_assertions = _table_rows(db, "consumed_assertions")

    for index, event in enumerate(events):
        if not event.get("chatbot_id"):
            event["chatbot_id"] = f"legacy-event-{event.get('id') or index}"
    for index, policy in enumerate(policies):
        if not policy.get("chatbot_id"):
            policy["chatbot_id"] = f"legacy-policy-{index}"
    for index, assertion in enumerate(old_assertions):
        if not assertion.get("chatbot_id"):
            assertion["chatbot_id"] = f"legacy-assertion-{index}"

    names: dict[str, str] = {}
    for bot in bots:
        name = _legacy_org_name(bot.get("organization"))
        names.setdefault(name.casefold(), name)
    for event in events:
        bot_id = event.get("chatbot_id")
        if not any(bot.get("id") == bot_id for bot in bots):
            name = _legacy_org_name(event.get("organization_id"))
            names.setdefault(name.casefold(), name)
    if not names:
        name = _legacy_org_name(settings.get("organization_name", "ZUNO Demo Organization"))
        names[name.casefold()] = name

    org_ids: dict[str, str] = {}
    used_org_ids: set[str] = set()
    org_slugs: dict[str, str] = {}
    used_slugs: set[str] = set()
    for folded, name in names.items():
        matching_old = [bot.get("organization_id") for bot in bots if _legacy_org_name(bot.get("organization")).casefold() == folded and bot.get("organization_id")]
        org_id = matching_old[0] if matching_old else f"org_{_slug(name)}"
        base = org_id
        suffix = 2
        while org_id in used_org_ids:
            org_id = f"{base}-{suffix}"
            suffix += 1
        used_org_ids.add(org_id)
        org_ids[folded] = org_id
        slug = _slug(name)
        base_slug = slug
        suffix = 2
        while slug in used_slugs:
            slug = f"{base_slug}-{suffix}"
            suffix += 1
        used_slugs.add(slug)
        org_slugs[folded] = slug

    bot_org: dict[str, str] = {}
    bot_rows: dict[str, dict] = {}
    for bot in bots:
        bot_id = bot.get("id")
        if not bot_id:
            continue
        name = _legacy_org_name(bot.get("organization"))
        org_id = org_ids[name.casefold()]
        bot_org[bot_id] = org_id
        bot_rows[bot_id] = bot

    orphan_org_id = "org_legacy-unassigned"
    if (any(not event.get("chatbot_id") or event.get("chatbot_id") not in bot_org for event in events)
            or any(policy.get("chatbot_id") not in bot_org for policy in policies)
            or any(item.get("chatbot_id") not in bot_org for item in old_assertions)
            or any(not any(bot.get("trusted_issuer") == key.get("issuer") for bot in bots) for key in old_keys)):
        if orphan_org_id not in used_org_ids:
            names["legacy organization"] = "Legacy Organization"
            org_ids["legacy organization"] = orphan_org_id
            org_slugs["legacy organization"] = _slug("Legacy Organization")
            used_org_ids.add(orphan_org_id)

    placeholder_ids: set[str] = set()
    for row in [*events, *policies, *old_assertions]:
        bot_id = row.get("chatbot_id")
        if bot_id and bot_id not in bot_rows:
            bot_rows[bot_id] = {
                "id": bot_id,
                "name": f"Legacy archived chatbot {bot_id[:24]}",
                "organization": "Legacy Organization",
                "organization_id": orphan_org_id,
                "trusted_issuer": "",
                "identity_audience": "urn:zuno:gateway",
                "description": "Archived migration placeholder preserving a pre-existing policy or audit reference.",
                "environment": "Development",
                "provider": "Unavailable",
                "model": "legacy",
                "integration_method": "ZUNO Gateway",
                "backend_endpoint": None,
                "status": "inactive",
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            bot_org[bot_id] = orphan_org_id
            placeholder_ids.add(bot_id)

    # All source data is now held in migration-local values. Rebuild the SQLite
    # tables so tenant ownership is represented by foreign keys, not conventions.
    db.execute("DROP TABLE IF EXISTS policies")
    db.execute("DROP TABLE IF EXISTS events")
    db.execute("DROP TABLE IF EXISTS consumed_assertions")
    db.execute("DROP TABLE IF EXISTS trusted_identity_keys")
    db.execute("DROP TABLE IF EXISTS chatbots")
    db.execute("DROP TABLE IF EXISTS settings")

    _execute_script(db,
        """
        CREATE TABLE organizations (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            slug TEXT NOT NULL UNIQUE,
            status TEXT NOT NULL CHECK(status IN ('active','suspended')),
            settings_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL
        );
        CREATE TABLE chatbots (
            id TEXT PRIMARY KEY,
            organization_id TEXT NOT NULL REFERENCES organizations(id) ON DELETE RESTRICT,
            name TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            environment TEXT NOT NULL DEFAULT 'Development',
            provider TEXT NOT NULL DEFAULT 'Mock provider',
            model TEXT NOT NULL DEFAULT 'university-demo-v1',
            integration_method TEXT NOT NULL DEFAULT 'ZUNO Gateway',
            backend_endpoint TEXT,
            status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','inactive','archived')),
            trusted_issuer TEXT NOT NULL DEFAULT '',
            identity_audience TEXT NOT NULL DEFAULT 'urn:zuno:gateway',
            created_at TEXT NOT NULL,
            UNIQUE (organization_id, id)
        );
        CREATE TABLE policies (
            organization_id TEXT NOT NULL REFERENCES organizations(id) ON DELETE RESTRICT,
            chatbot_id TEXT NOT NULL,
            config_json TEXT NOT NULL,
            PRIMARY KEY (organization_id, chatbot_id),
            FOREIGN KEY (organization_id, chatbot_id) REFERENCES chatbots(organization_id, id) ON DELETE RESTRICT
        );
        CREATE TABLE events (
            id TEXT PRIMARY KEY,
            organization_id TEXT NOT NULL REFERENCES organizations(id) ON DELETE RESTRICT,
            chatbot_id TEXT NOT NULL,
            chatbot_name TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            category TEXT NOT NULL,
            severity TEXT NOT NULL,
            decision TEXT NOT NULL,
            risk_score INTEGER NOT NULL,
            reason TEXT NOT NULL,
            latency_ms REAL NOT NULL,
            user_id_masked TEXT,
            FOREIGN KEY (organization_id, chatbot_id) REFERENCES chatbots(organization_id, id) ON DELETE RESTRICT
        );
        CREATE TABLE organization_settings (
            organization_id TEXT NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
            key TEXT NOT NULL,
            value TEXT NOT NULL,
            PRIMARY KEY (organization_id, key)
        );
        CREATE TABLE integrations (
            organization_id TEXT NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
            id TEXT NOT NULL,
            name TEXT NOT NULL,
            kind TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'not_configured',
            config_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            PRIMARY KEY (organization_id, id)
        );
        CREATE TABLE trusted_identity_keys (
            organization_id TEXT NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
            issuer TEXT NOT NULL,
            kid TEXT NOT NULL,
            public_key_pem TEXT NOT NULL,
            active_from INTEGER NOT NULL,
            active_until INTEGER,
            revoked INTEGER NOT NULL DEFAULT 0,
            source TEXT NOT NULL DEFAULT 'operator',
            PRIMARY KEY (organization_id, issuer, kid)
        );
        CREATE TABLE consumed_assertions (
            organization_id TEXT NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
            issuer TEXT NOT NULL,
            jti TEXT NOT NULL,
            chatbot_id TEXT NOT NULL,
            request_id TEXT NOT NULL,
            consumed_at INTEGER NOT NULL,
            PRIMARY KEY (organization_id, issuer, jti),
            UNIQUE (organization_id, chatbot_id, request_id),
            FOREIGN KEY (organization_id, chatbot_id) REFERENCES chatbots(organization_id, id) ON DELETE CASCADE
        );
        CREATE INDEX idx_chatbots_org_created ON chatbots(organization_id, created_at);
        CREATE INDEX idx_policies_org_chatbot ON policies(organization_id, chatbot_id);
        CREATE INDEX idx_events_org_timestamp ON events(organization_id, timestamp);
        CREATE INDEX idx_events_org_chatbot ON events(organization_id, chatbot_id, timestamp);
        CREATE INDEX idx_keys_org_issuer ON trusted_identity_keys(organization_id, issuer, kid);
        """
    )

    timestamp = datetime.now(timezone.utc).isoformat()
    for folded, name in names.items():
        db.execute("INSERT INTO organizations (id,name,slug,status,created_at) VALUES (?,?,?,?,?)", (org_ids[folded], name, org_slugs[folded], "active", timestamp))
    for bot_id, bot in bot_rows.items():
        org_id = bot_org[bot_id]
        db.execute(
            "INSERT INTO chatbots (id,organization_id,name,description,environment,provider,model,integration_method,backend_endpoint,status,trusted_issuer,identity_audience,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (bot_id, org_id, bot.get("name") or f"Legacy archived chatbot {bot_id}", bot.get("description") or "",
             bot.get("environment") or "Development", bot.get("provider") or "Unavailable", bot.get("model") or "legacy",
             bot.get("integration_method") or "ZUNO Gateway", bot.get("backend_endpoint"),
             "archived" if bot_id in placeholder_ids else (bot.get("status") if bot.get("status") in {"active", "inactive"} else "inactive"),
             bot.get("trusted_issuer") or "", bot.get("identity_audience") or "urn:zuno:gateway",
             bot.get("created_at") or timestamp),
        )

    for policy in policies:
        bot_id = policy.get("chatbot_id")
        if bot_id in bot_org:
            db.execute("INSERT OR IGNORE INTO policies VALUES (?,?,?)", (bot_org[bot_id], bot_id, policy.get("config_json") or "{}"))
    for event in events:
        bot_id = event.get("chatbot_id")
        if not bot_id or bot_id not in bot_org:
            bot_id = next(iter(placeholder_ids), None)
        if not bot_id:
            continue
        db.execute(
            "INSERT OR IGNORE INTO events VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (event.get("id") or f"legacy_evt_{len(events)}", bot_org[bot_id], bot_id,
             event.get("chatbot_name") or bot_rows[bot_id].get("name") or "Legacy archived chatbot",
             event.get("timestamp") or timestamp, event.get("category") or "LEGACY", event.get("severity") or "LOW",
             event.get("decision") or "REVIEW", int(event.get("risk_score") or 0),
             event.get("reason") or "Preserved from the pre-tenant database.", float(event.get("latency_ms") or 0), event.get("user_id_masked")),
        )

    # Settings were global in Phase 2. Copy values to each migrated organization;
    # organization_name is represented by organizations.name from now on.
    for org_id in used_org_ids:
        for key, value in settings.items():
            if key and key != "organization_name" and value is not None:
                db.execute("INSERT OR REPLACE INTO organization_settings VALUES (?,?,?)", (org_id, key, str(value)))
        db.execute("INSERT OR IGNORE INTO organization_settings VALUES (?,?,?)", (org_id, "audit_retention_days", "30"))

    # Public keys are copied only into organizations whose registered chatbot
    # already named that issuer. Unmatched keys are preserved as revoked legacy
    # records under the unassigned tenant for operator review.
    for key in old_keys:
        issuer = key.get("issuer") or "legacy-unknown-issuer"
        matching_orgs = {bot_org[b["id"]] for b in bots if b.get("trusted_issuer") == issuer and b.get("id") in bot_org}
        targets = matching_orgs or {orphan_org_id}
        for org_id in targets:
            db.execute(
                "INSERT OR IGNORE INTO trusted_identity_keys VALUES (?,?,?,?,?,?,?,?)",
                (org_id, issuer, key.get("kid") or "legacy-unknown-kid", key.get("public_key_pem") or "",
                 int(key.get("active_from") or 0), key.get("active_until"), 1 if not matching_orgs else int(key.get("revoked") or 0), key.get("source") or "legacy"),
            )
    for assertion_index, assertion in enumerate(old_assertions):
        bot_id = assertion.get("chatbot_id")
        if bot_id in bot_org:
            db.execute(
                "INSERT OR IGNORE INTO consumed_assertions VALUES (?,?,?,?,?,?)",
                (bot_org[bot_id], assertion.get("issuer") or "legacy", assertion.get("jti") or f"legacy-{assertion_index}-{uuid.uuid4().hex}", bot_id,
                 assertion.get("request_id") or f"legacy-{bot_id}", int(assertion.get("consumed_at") or 0)),
            )


def migrate_admin_schema(db) -> None:
    _execute_script(db,
        """
        CREATE TABLE administrators (
            id TEXT PRIMARY KEY,
            organization_id TEXT REFERENCES organizations(id) ON DELETE CASCADE,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('platform_admin','organization_owner','security_administrator','viewer')),
            status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','disabled')),
            created_at TEXT NOT NULL,
            CHECK ((role='platform_admin' AND organization_id IS NULL) OR (role!='platform_admin' AND organization_id IS NOT NULL))
        );
        CREATE INDEX idx_administrators_org_role ON administrators(organization_id, role, status);
        CREATE TABLE admin_sessions (
            id TEXT PRIMARY KEY,
            administrator_id TEXT NOT NULL REFERENCES administrators(id) ON DELETE CASCADE,
            token_hash TEXT NOT NULL UNIQUE,
            created_at INTEGER NOT NULL,
            expires_at INTEGER NOT NULL,
            revoked_at INTEGER
        );
        CREATE INDEX idx_admin_sessions_admin ON admin_sessions(administrator_id, expires_at);
        CREATE TABLE auth_failures (
            email_key TEXT NOT NULL,
            occurred_at INTEGER NOT NULL
        );
        CREATE INDEX idx_auth_failures_email_time ON auth_failures(email_key, occurred_at);
        """
    )


def run_migrations(db) -> list[int]:
    db.execute("CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY, name TEXT NOT NULL, applied_at TEXT NOT NULL)")
    applied = {row[0] for row in db.execute("SELECT version FROM schema_migrations").fetchall()}
    migrations = [
        (1, "organization_tenant_foundation", migrate_tenant_schema),
        (2, "administrator_authentication_and_sessions", migrate_admin_schema),
    ]
    applied_now = []
    for version, name, migration in migrations:
        if version in applied:
            continue
        db.execute("BEGIN IMMEDIATE")
        try:
            migration(db)
            db.execute("INSERT INTO schema_migrations VALUES (?,?,?)", (version, name, datetime.now(timezone.utc).isoformat()))
            db.commit()
            applied_now.append(version)
        except Exception:
            db.rollback()
            raise
    return applied_now
