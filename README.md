# ZUNO Shield prototype

ZUNO Shield is a local prototype for adding a security gateway in front of an existing AI chatbot. The university workflow uses fictional records and a deterministic local mock provider. External AI or university services are not connected.

## Start the backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

The API listens on `http://127.0.0.1:8000`. SQLite data is stored in `backend/zuno_shield.db` by default. Set `ZUNO_DB_PATH` to use another path.

## Start the frontend

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The frontend uses `VITE_API_BASE_URL` from `.env` when set, or defaults to `http://127.0.0.1:8000`.

## University demo

1. Register an active chatbot in **My Chatbots**.
2. Use the gateway demo or **Security Playground** to send a timetable, courses, fees, attendance, or results request.
3. For the local signed-identity demo, set `$env:ZUNO_ENVIRONMENT='development'` and `$env:ZUNO_ENABLE_DEMO_IDENTITY='1'` in the backend terminal before starting Uvicorn. This opts in to an ephemeral Ed25519 university signing key held only in backend memory. The Playground asks this local-only route to sign a short-lived assertion; the frontend never receives a private key.
4. Try requesting the other student's ID, prompt injection, bulk student records, or SQL input. Gateway decisions are written to Threat Monitoring and Audit Logs.

## API routes

- `POST /api/v1/gateway/{chatbot_id}/chat` — requires `X-ZUNO-Identity-Assertion` and `X-ZUNO-Request-Id`; raw `X-Student-Id` is not used.
- `POST /api/v1/dev/identity-assertions/{chatbot_id}` — test-only assertion issuer, available only with both development environment settings enabled.
- `GET|POST /api/v1/chatbots`, `PUT|DELETE /api/v1/chatbots/{chatbot_id}` — persistent chatbot registry.
- `GET|PUT /api/v1/chatbots/{chatbot_id}/policy` — deterministic per-chatbot controls.
- `GET /api/v1/monitoring/summary` and `/api/v1/monitoring/events` — backend-derived metrics and events.
- `GET /api/v1/audit-logs` — filtered event records.
- `GET /api/v1/integrations` and `POST /api/v1/integrations/test` — integration inventory and local mock check.
- `GET|PUT /api/v1/settings` — organization name, environment label, and retention setting.
- `POST /api/v1/security/analyze` — retained standalone analyzer endpoint.
- `GET /api/v1/dataset/validate` — dataset checks.

## Signed identity configuration

Chatbot registration stores an organization ID, trusted issuer, and expected assertion audience. Production university backends own their Ed25519 private keys and issue EdDSA JWT assertions with `iss`, `sub`, `aud`, `iat`, `exp`, `jti`, `org_id`, `chatbot_id`, and `request_id` claims. ZUNO loads public-only key rings from `ZUNO_TRUSTED_IDENTITY_KEYS`, a JSON array of objects containing `issuer`, `kid`, `public_key_pem`, optional `active_from`, and optional `active_until`. Multiple key IDs for one issuer can overlap during rotation; after the maximum token lifetime and clock-skew window, revoke or remove the retired key. Never put a private signing key in this configuration.

Assertions are limited to 60 seconds, with five seconds of clock-skew tolerance. SQLite uniquely records issuer plus `jti` and chatbot plus request ID in one immediate transaction before processing, so assertion and request replay are rejected. The development issuer creates a fresh key in memory at startup; its assertions stop validating after that process restarts.

## Implemented safeguards and limitations

- Tool calls use fixed Python functions and accept only an immutable `VerifiedIdentity` created after signature, registered-claim, chatbot/organization binding, and replay checks. Student IDs found in prompts can trigger a denial but never determine which student's data is queried. No model can issue SQL or authorize its own tool access.
- Audit rows store category, reason, masked identity, decision, risk, and timing. Raw prompts, student record payloads, and credentials are not stored. The retention setting prunes old event rows when a new event is recorded.
- Detection is deterministic and heuristic. It catches the included examples but cannot detect every language, encoding, obfuscation, or novel attack. Keyword rules can create false positives and can miss false negatives; for example, indirect prompt injection in an attached document is not analyzed by this prototype.
- The SQLite database is suitable for local demonstrations only. Signed assertions verify a configured university issuer but do not implement student authentication at the university. There is no administrator login or complete tenant isolation. The local demo issuer is not real university authentication and must remain disabled outside development. Public key registry provisioning and rotation are configuration/operator tasks; no trust-key administration API is exposed. Do not expose management or development identity routes to untrusted networks.
- OpenAI-compatible and custom integrations are displayed as unconfigured. The app reports the mock provider as available only because it runs locally.

## Verification

From `backend`, run `python -m unittest discover -s tests -v` and `python -m compileall -q app tests`. From `frontend`, run `npm run build` and `npm run lint`.
