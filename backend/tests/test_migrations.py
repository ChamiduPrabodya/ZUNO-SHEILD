import os
import sqlite3
import tempfile
import unittest

from app.database.connection import initialize_database


class VersionedMigrationTests(unittest.TestCase):
    def test_phase2_records_survive_tenant_migration(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "phase2.sqlite3")
            db = sqlite3.connect(path)
            db.executescript("""
                CREATE TABLE chatbots (id TEXT PRIMARY KEY, name TEXT NOT NULL, organization TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', environment TEXT NOT NULL DEFAULT 'Development', provider TEXT NOT NULL DEFAULT 'Mock provider', model TEXT NOT NULL DEFAULT 'university-demo-v1', integration_method TEXT NOT NULL DEFAULT 'ZUNO Gateway', backend_endpoint TEXT, status TEXT NOT NULL DEFAULT 'active', created_at TEXT NOT NULL);
                CREATE TABLE policies (chatbot_id TEXT PRIMARY KEY, config_json TEXT NOT NULL);
                CREATE TABLE events (id TEXT PRIMARY KEY, organization_id TEXT NOT NULL, chatbot_id TEXT NOT NULL, chatbot_name TEXT NOT NULL, timestamp TEXT NOT NULL, category TEXT NOT NULL, severity TEXT NOT NULL, decision TEXT NOT NULL, risk_score INTEGER NOT NULL, reason TEXT NOT NULL, latency_ms REAL NOT NULL, user_id_masked TEXT);
                CREATE TABLE trusted_identity_keys (issuer TEXT NOT NULL,kid TEXT NOT NULL,public_key_pem TEXT NOT NULL,active_from INTEGER NOT NULL,active_until INTEGER,revoked INTEGER NOT NULL DEFAULT 0,source TEXT NOT NULL DEFAULT 'operator',PRIMARY KEY(issuer,kid));
                CREATE TABLE consumed_assertions (issuer TEXT NOT NULL,jti TEXT NOT NULL,chatbot_id TEXT NOT NULL,request_id TEXT NOT NULL,consumed_at INTEGER NOT NULL,PRIMARY KEY(issuer,jti),UNIQUE(chatbot_id,request_id));
                CREATE TABLE settings (key TEXT PRIMARY KEY,value TEXT NOT NULL);
                INSERT INTO chatbots VALUES ('legacy-bot','Legacy assistant','Legacy Corp','kept','Staging','Mock provider','legacy-v1','ZUNO Gateway',NULL,'active','2026-01-01T00:00:00Z');
                INSERT INTO policies VALUES ('legacy-bot','{"allow_tools":[]}');
                INSERT INTO events VALUES ('legacy-event','Legacy Corp','legacy-bot','Legacy assistant','2026-01-02T00:00:00Z','PROMPT_INJECTION','HIGH','BLOCK',90,'kept audit record',12.5,'ab***yz');
                INSERT INTO trusted_identity_keys VALUES ('urn:legacy','legacy-kid','not-trusted-placeholder',0,NULL,0,'operator');
                INSERT INTO consumed_assertions VALUES ('urn:legacy','legacy-jti','legacy-bot','legacy-request',100);
                INSERT INTO settings VALUES ('audit_retention_days','99');
            """)
            db.close()
            previous = os.environ.get("ZUNO_DB_PATH")
            os.environ["ZUNO_DB_PATH"] = path
            try:
                self.assertEqual(initialize_database(), [1, 2])
                db = sqlite3.connect(path)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM chatbots").fetchone()[0], 1)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM policies").fetchone()[0], 1)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM events WHERE id='legacy-event'").fetchone()[0], 1)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM trusted_identity_keys WHERE issuer='urn:legacy' AND revoked=1").fetchone()[0], 1)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM consumed_assertions WHERE jti='legacy-jti'").fetchone()[0], 1)
                self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
                self.assertEqual(db.execute("SELECT MAX(version) FROM schema_migrations").fetchone()[0], 2)
                migrated_bot = db.execute("SELECT name,trusted_issuer FROM chatbots WHERE id='legacy-bot'").fetchone()
                self.assertEqual(migrated_bot, ("Legacy assistant", ""))
                db.close()
            finally:
                if previous is None:
                    os.environ.pop("ZUNO_DB_PATH", None)
                else:
                    os.environ["ZUNO_DB_PATH"] = previous


if __name__ == "__main__":
    unittest.main()
