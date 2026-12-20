import os
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "zuno_shield.db"


class ClosingConnection(sqlite3.Connection):
    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()


def database_path() -> Path:
    return Path(os.getenv("ZUNO_DB_PATH", str(DEFAULT_DB_PATH))).expanduser()


def connect() -> sqlite3.Connection:
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10, factory=ClosingConnection)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def initialize_database() -> None:
    with connect() as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS chatbots (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                organization TEXT NOT NULL,
                organization_id TEXT NOT NULL DEFAULT '',
                trusted_issuer TEXT NOT NULL DEFAULT '',
                identity_audience TEXT NOT NULL DEFAULT 'urn:zuno:gateway',
                description TEXT NOT NULL DEFAULT '',
                environment TEXT NOT NULL DEFAULT 'Development',
                provider TEXT NOT NULL DEFAULT 'Mock provider',
                model TEXT NOT NULL DEFAULT 'university-demo-v1',
                integration_method TEXT NOT NULL DEFAULT 'ZUNO Gateway',
                backend_endpoint TEXT,
                status TEXT NOT NULL DEFAULT 'active',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS policies (
                chatbot_id TEXT PRIMARY KEY REFERENCES chatbots(id) ON DELETE CASCADE,
                config_json TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS events (
                id TEXT PRIMARY KEY,
                organization_id TEXT NOT NULL,
                chatbot_id TEXT NOT NULL,
                chatbot_name TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                category TEXT NOT NULL,
                severity TEXT NOT NULL,
                decision TEXT NOT NULL,
                risk_score INTEGER NOT NULL,
                reason TEXT NOT NULL,
                latency_ms REAL NOT NULL,
                user_id_masked TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_events_timestamp ON events(timestamp);
            CREATE INDEX IF NOT EXISTS idx_events_chatbot ON events(chatbot_id);
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            INSERT OR IGNORE INTO settings VALUES ('organization_name', 'ZUNO Demo University');
            INSERT OR IGNORE INTO settings VALUES ('audit_retention_days', '30');
            INSERT OR IGNORE INTO settings VALUES ('gateway_environment', 'Development');
            CREATE TABLE IF NOT EXISTS trusted_identity_keys (
                issuer TEXT NOT NULL,
                kid TEXT NOT NULL,
                public_key_pem TEXT NOT NULL,
                active_from INTEGER NOT NULL,
                active_until INTEGER,
                revoked INTEGER NOT NULL DEFAULT 0,
                source TEXT NOT NULL DEFAULT 'operator',
                PRIMARY KEY (issuer, kid)
            );
            CREATE TABLE IF NOT EXISTS consumed_assertions (
                issuer TEXT NOT NULL,
                jti TEXT NOT NULL,
                chatbot_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                consumed_at INTEGER NOT NULL,
                PRIMARY KEY (issuer, jti),
                UNIQUE (chatbot_id, request_id)
            );
            """
        )
        columns = {row["name"] for row in db.execute("PRAGMA table_info(chatbots)").fetchall()}
        migrations = {
            "organization_id": "TEXT NOT NULL DEFAULT ''",
            "trusted_issuer": "TEXT NOT NULL DEFAULT ''",
            "identity_audience": "TEXT NOT NULL DEFAULT 'urn:zuno:gateway'",
        }
        for name, definition in migrations.items():
            if name not in columns:
                db.execute(f"ALTER TABLE chatbots ADD COLUMN {name} {definition}")
        key_columns = {row["name"] for row in db.execute("PRAGMA table_info(trusted_identity_keys)").fetchall()}
        if "source" not in key_columns:
            db.execute("ALTER TABLE trusted_identity_keys ADD COLUMN source TEXT NOT NULL DEFAULT 'operator'")
        db.execute("UPDATE chatbots SET organization_id = 'org_' || lower(replace(replace(organization, ' ', '-'), '.', '')) WHERE organization_id = ''")
