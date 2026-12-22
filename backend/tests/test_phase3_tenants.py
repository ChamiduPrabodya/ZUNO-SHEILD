import os
import tempfile
import unittest
from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.database.connection import connect, initialize_database
from app.database.schemas import ChatbotInput
from app.services.admin_service import create_administrator
from app.services.chatbot_service import create_chatbot, save_policy
from app.services.organization_service import create_organization
from app.security.admin_auth import authenticate


class TenantAuthorizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.previous_db = os.environ.get("ZUNO_DB_PATH")
        os.environ["ZUNO_DB_PATH"] = os.path.join(cls.temp_dir.name, "tenant-test.sqlite3")
        os.environ.pop("ZUNO_ENABLE_DEMO_IDENTITY", None)
        os.environ.pop("ZUNO_ENVIRONMENT", None)
        initialize_database()
        cls.org_a = create_organization("Northwind", "northwind")
        cls.org_b = create_organization("Contoso", "contoso")
        cls.bot_a = create_chatbot(cls.org_a["id"], ChatbotInput(name="Northwind assistant"))
        cls.bot_b = create_chatbot(cls.org_b["id"], ChatbotInput(name="Contoso assistant"))
        with connect() as db:
            timestamp = datetime.now(timezone.utc).isoformat()
            for event_id, org, bot in (("evt-a", cls.org_a, cls.bot_a), ("evt-b", cls.org_b, cls.bot_b)):
                db.execute("INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", (event_id, org["id"], bot["id"], bot["name"], timestamp, "NORMAL_REQUEST", "LOW", "ALLOW", 0, "test", 1.0, None))
        cls.owner_a = create_administrator("owner-a@example.test", "correct horse battery 1", "organization_owner", cls.org_a["id"])
        cls.viewer_a = create_administrator("viewer-a@example.test", "correct horse battery 2", "viewer", cls.org_a["id"])
        cls.security_a = create_administrator("security-a@example.test", "correct horse battery 5", "security_administrator", cls.org_a["id"])
        cls.owner_b = create_administrator("owner-b@example.test", "correct horse battery 3", "organization_owner", cls.org_b["id"])
        cls.platform = create_administrator("platform@example.test", "correct horse battery 4", "platform_admin", None)
        from app.main import app
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        if cls.previous_db is None:
            os.environ.pop("ZUNO_DB_PATH", None)
        else:
            os.environ["ZUNO_DB_PATH"] = cls.previous_db
        cls.temp_dir.cleanup()

    def token(self, email, password):
        token, _, _ = authenticate(email, password)
        return {"Authorization": f"Bearer {token}"}

    def test_chatbot_list_and_direct_object_access_are_tenant_scoped(self):
        headers = self.token("owner-a@example.test", "correct horse battery 1")
        listed = self.client.get("/api/v1/chatbots", headers=headers)
        self.assertEqual(listed.status_code, 200)
        self.assertEqual([bot["id"] for bot in listed.json()], [self.bot_a["id"]])
        cross_policy = self.client.get(f"/api/v1/chatbots/{self.bot_b['id']}/policy", headers=headers)
        self.assertEqual(cross_policy.status_code, 404)
        cross_update = self.client.put(f"/api/v1/chatbots/{self.bot_b['id']}/policy", headers=headers, json={})
        self.assertEqual(cross_update.status_code, 404)

    def test_chatbot_status_transitions_are_tenant_scoped(self):
        owner_a = self.token("owner-a@example.test", "correct horse battery 1")
        owner_b = self.token("owner-b@example.test", "correct horse battery 3")
        inactive = self.client.patch(f"/api/v1/chatbots/{self.bot_a['id']}/status?status=inactive", headers=owner_a)
        active = self.client.patch(f"/api/v1/chatbots/{self.bot_a['id']}/status?status=active", headers=owner_a)
        cross = self.client.patch(f"/api/v1/chatbots/{self.bot_a['id']}/status?status=inactive", headers=owner_b)
        self.assertEqual((inactive.status_code, active.status_code, cross.status_code), (200, 200, 404))

    def test_audit_and_monitoring_queries_only_return_current_tenant(self):
        headers = self.token("owner-a@example.test", "correct horse battery 1")
        for path in ("/api/v1/audit-logs", "/api/v1/monitoring/events"):
            response = self.client.get(path, headers=headers)
            self.assertEqual(response.status_code, 200)
            self.assertEqual({event["id"] for event in response.json()}, {"evt-a"})
        summary = self.client.get("/api/v1/monitoring/summary", headers=headers).json()
        self.assertEqual(summary["requests_processed"], 1)

    def test_viewer_cannot_write_but_can_read(self):
        headers = self.token("viewer-a@example.test", "correct horse battery 2")
        self.assertEqual(self.client.get("/api/v1/chatbots", headers=headers).status_code, 200)
        create = self.client.post("/api/v1/chatbots", headers=headers, json={"name": "Forbidden"})
        self.assertEqual(create.status_code, 403)
        self.assertEqual(self.client.put("/api/v1/settings", headers=headers, json={"organization_name": "Updated", "audit_retention_days": 20, "gateway_environment": "Development"}).status_code, 403)

    def test_security_administrator_can_manage_policy_but_not_admin_accounts(self):
        headers = self.token("security-a@example.test", "correct horse battery 5")
        self.assertEqual(self.client.put(f"/api/v1/chatbots/{self.bot_a['id']}/policy", headers=headers, json={}).status_code, 200)
        self.assertEqual(self.client.post("/api/v1/organizations/me/administrators", headers=headers, json={"email": "new@example.test", "password": "a sufficiently long password", "role": "viewer"}).status_code, 403)

    def test_owner_cannot_assign_owner_and_cannot_view_another_org_admins(self):
        owner_a = self.token("owner-a@example.test", "correct horse battery 1")
        create_owner = self.client.post("/api/v1/organizations/me/administrators", headers=owner_a, json={"email": "another-owner@example.test", "password": "a sufficiently long password", "role": "organization_owner"})
        self.assertEqual(create_owner.status_code, 403)
        self.assertEqual({x["email"] for x in self.client.get("/api/v1/organizations/me/administrators", headers=owner_a).json()}, {"owner-a@example.test", "viewer-a@example.test", "security-a@example.test"})

    def test_platform_admin_can_create_org_and_assign_first_owner(self):
        platform = self.token("platform@example.test", "correct horse battery 4")
        org = self.client.post("/api/v1/organizations", headers=platform, json={"name": "Fabrikam", "slug": "fabrikam"})
        self.assertEqual(org.status_code, 201)
        owner = self.client.post(f"/api/v1/organizations/{org.json()['id']}/administrators", headers=platform, json={"email": "fabrikam-owner@example.test", "password": "a sufficiently long password", "role": "organization_owner"})
        self.assertEqual(owner.status_code, 201)

    def test_organization_ids_in_request_body_are_rejected(self):
        headers = self.token("owner-a@example.test", "correct horse battery 1")
        response = self.client.post("/api/v1/chatbots", headers=headers, json={"name": "Scoped", "organization_id": self.org_b["id"]})
        self.assertEqual(response.status_code, 422)

    def test_tenant_settings_and_keys_are_scoped(self):
        headers_a = self.token("owner-a@example.test", "correct horse battery 1")
        headers_b = self.token("owner-b@example.test", "correct horse battery 3")
        self.client.put("/api/v1/settings", headers=headers_a, json={"organization_name": "Northwind Updated", "audit_retention_days": 80, "gateway_environment": "Staging"})
        settings_a = self.client.get("/api/v1/settings", headers=headers_a).json()
        settings_b = self.client.get("/api/v1/settings", headers=headers_b).json()
        self.assertEqual(settings_a["organization_name"], "Northwind Updated")
        self.assertEqual(settings_b["organization_name"], "Contoso")
        self.assertEqual(self.client.get("/api/v1/identity-keys", headers=headers_a).json(), [])

    def test_suspended_organization_sessions_are_denied(self):
        platform_headers = self.token("platform@example.test", "correct horse battery 4")
        owner_headers = self.token("owner-b@example.test", "correct horse battery 3")
        response = self.client.patch(f"/api/v1/organizations/{self.org_b['id']}/status", headers=platform_headers, json={"status": "suspended"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/api/v1/chatbots", headers=owner_headers).status_code, 401)
        self.client.patch(f"/api/v1/organizations/{self.org_b['id']}/status", headers=platform_headers, json={"status": "active"})


if __name__ == "__main__":
    unittest.main()
