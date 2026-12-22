# Phase 3 tenant security

## Administrator setup

The application does not ship with an administrator account or password. Initialize the backend database, then create the first Platform Administrator from an interactive terminal in `backend`:

```powershell
python create_platform_admin.py
```

The password is entered with terminal input and stored as an Argon2id hash. Platform Administrators create organizations and the first Organization Owner for each organization. Organization Owners can add Security Administrators and Viewers. A session is an opaque random bearer token, stored only as a SHA-256 digest in SQLite, and expires after 30 minutes. The frontend keeps the token in memory and clears it on sign-out or refresh.

## Tenant enforcement

Organization scope comes from the validated administrator session for management APIs. Chatbot, policy, event, setting and trusted-key queries include the session organization ID. Policies and events also have composite foreign keys to the organization/chatbot pair. Chatbot IDs or organization IDs supplied by request bodies do not set tenant scope. Platform Administrator routes are explicit and separate.

Phase 2 EdDSA assertions remain bound to the chatbot's registered issuer, audience, organization and ID. Trusted keys are looked up by organization, issuer and key ID. Existing Phase 2 keys that cannot be associated safely with a chatbot are retained as revoked records for review. Replay records use organization-scoped unique constraints.

The university identity issuer and synthetic university tools are a demo adapter. The issuer remains disabled unless both `ZUNO_ENVIRONMENT=development` and `ZUNO_ENABLE_DEMO_IDENTITY=1` are set. It is not real university authentication.

## Database migration and backups

Migrations are numbered in `schema_migrations`; migrations 1 and 2 establish tenant tables and administrator sessions. The Phase 2 to Phase 3 migration preserves chatbot, policy, audit event, settings, assertion replay, and key rows. Unmatched old keys are preserved as revoked. Legacy orphan references receive inactive archived chatbot placeholders so audit rows remain referentially valid.

Before applying migrations to an existing deployment, stop writers and take a consistent SQLite backup. The workspace migration was preceded by a SQLite online backup at `backend/backups/zuno_shield_pre_phase3_20261221.sqlite3.bak`; it passed `PRAGMA integrity_check`. `backend/backups/` is ignored so database copies are not committed. For other deployments, use SQLite's online backup API or `sqlite3` `.backup` before startup.

## Roles

- Platform Administrator: create/suspend organizations and provision organization accounts.
- Organization Owner: update organization settings, manage organization administrators and chatbot configuration.
- Security Administrator: manage chatbot configuration, policies, integrations, trusted keys and security settings.
- Viewer: read organization chatbots, policies, settings, monitoring and audit data.

The university demo adapter checks that tool records are requested for the verified subject and that the verified organization and chatbot match. The generic gateway security core receives only the adapter interface.

## Remaining limitations

This is a local SQLite prototype, not a production-ready identity or tenant platform. Production deployment still needs a managed database with reviewed migration/backup procedures, TLS and secure cookie/session strategy, MFA or federated administrator authentication, operational key custody/rotation, secret management, rate limits and monitoring, and independent security review. Tests cover the implemented API and migration paths, but do not prove complete isolation across future routes or untested operational paths. The development issuer does not authenticate real students, and the demo administrator login does not provide enterprise SSO.
