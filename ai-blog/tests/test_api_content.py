import unittest
from fastapi.testclient import TestClient
from src.api.main import app
from src.db import Base, engine, SessionLocal, User
from src.auth import hash_password, create_access_token

class TestAPIContent(unittest.TestCase):
    """Test Suite for FastAPI REST Content Workspace routing."""

    def setUp(self):
        Base.metadata.create_all(bind=engine)
        self.client = TestClient(app)
        self.db = SessionLocal()
        
        # Insert a default user with credits
        self.test_pwd_hash = hash_password("secret123")
        self.user = User(
            username="writer1",
            email="writer@gmail.com",
            password_hash=self.test_pwd_hash,
            subscription_plan="pro",
            credits=20000
        )
        self.db.add(self.user)
        self.db.commit()
        self.db.refresh(self.user)
        
        # Get auth token
        self.token = create_access_token({"sub": str(self.user.id), "username": self.user.username})
        self.auth_headers = {"Authorization": f"Bearer {self.token}"}

    def tearDown(self):
        Base.metadata.drop_all(bind=engine)
        self.db.close()

    def test_insufficient_credits_rejection(self):
        """Tests that content requests exceeding credit balances are rejected with 402."""
        # Update user credits to zero
        self.user.credits = 0
        self.db.commit()
        
        req_payload = {
            "topic": "Clean Code",
            "category": "Technology",
            "tone": "Professional",
            "word_count": 800
        }
        resp = self.client.post("/api/v1/content/generate", json=req_payload, headers=self.auth_headers)
        self.assertEqual(resp.status_code, 402)
        self.assertIn("credits", resp.json()["detail"].lower())

    def test_mock_generation_fallback(self):
        """Tests that generation falls back to the simulated engine if Gemini key is invalid."""
        req_payload = {
            "topic": "Microservices",
            "category": "Technology",
            "tone": "Casual",
            "word_count": 500,
            "keywords": "microservices, scale"
        }
        resp = self.client.post("/api/v1/content/generate", json=req_payload, headers=self.auth_headers)
        self.assertEqual(resp.status_code, 200)
        
        data = resp.json()
        self.assertEqual(data["title"], "The Ultimate Guide to Microservices")
        self.assertIn("blog_id", data)
        self.assertEqual(data["metadata"]["seo_score"], 85)
        
        # Verify credits deduction
        self.db.refresh(self.user)
        self.assertEqual(self.user.credits, 19500) # 20000 - 500
