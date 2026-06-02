import unittest
from fastapi.testclient import TestClient
from src.api.main import app
from src.db import Base, engine, SessionLocal

class TestAPIAuth(unittest.TestCase):
    """Test Suite for FastAPI REST Authentication endpoints."""

    def setUp(self):
        # Create test tables in a clean local SQLite instance
        Base.metadata.create_all(bind=engine)
        self.client = TestClient(app)
        self.db = SessionLocal()

    def tearDown(self):
        # Clear tables
        Base.metadata.drop_all(bind=engine)
        self.db.close()

    def test_api_register_and_login(self):
        """Tests register -> login pipeline via REST API."""
        # 1. Register user
        reg_payload = {
            "username": "api_test_user",
            "email": "apitest@email.com",
            "password": "strong_password123"
        }
        reg_resp = self.client.post("/api/v1/auth/register", json=reg_payload)
        self.assertEqual(reg_resp.status_code, 200)
        self.assertEqual(reg_resp.json()["username"], "api_test_user")

        # Register same user should raise 400
        dup_resp = self.client.post("/api/v1/auth/register", json=reg_payload)
        self.assertEqual(dup_resp.status_code, 400)

        # 2. Login user
        login_payload = {
            "username_or_email": "api_test_user",
            "password": "strong_password123"
        }
        login_resp = self.client.post("/api/v1/auth/login", json=login_payload)
        self.assertEqual(login_resp.status_code, 200)
        
        data = login_resp.json()
        self.assertIn("access_token", data)
        self.assertEqual(data["user"]["username"], "api_test_user")
        self.assertEqual(data["user"]["subscription_plan"], "free")
