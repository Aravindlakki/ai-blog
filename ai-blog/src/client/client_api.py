import requests
import streamlit as st
from typing import Any, Dict, Optional
from src.config import Config, logger

class APIClient:
    """Consolidated HTTP REST client communicating with the FastAPI backend."""
    
    def __init__(self):
        self.base_url = Config.BACKEND_URL

    def _get_headers(self) -> Dict[str, str]:
        """Injects authentication bearer token if active in the UI session state."""
        headers = {}
        if "access_token" in st.session_state and st.session_state.access_token:
            headers["Authorization"] = f"Bearer {st.session_state.access_token}"
        return headers

    def post(self, endpoint: str, data: Optional[Dict[str, Any]] = None) -> requests.Response:
        """Executes a POST request."""
        url = f"{self.base_url}{endpoint}"
        headers = self._get_headers()
        logger.debug(f"HTTP POST: {url}")
        return requests.post(url, json=data, headers=headers)

    def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> requests.Response:
        """Executes a GET request."""
        url = f"{self.base_url}{endpoint}"
        headers = self._get_headers()
        logger.debug(f"HTTP GET: {url}")
        return requests.get(url, params=params, headers=headers)

    def put(self, endpoint: str, data: Optional[Dict[str, Any]] = None) -> requests.Response:
        """Executes a PUT request."""
        url = f"{self.base_url}{endpoint}"
        headers = self._get_headers()
        logger.debug(f"HTTP PUT: {url}")
        return requests.put(url, json=data, headers=headers)

    def delete(self, endpoint: str) -> requests.Response:
        """Executes a DELETE request."""
        url = f"{self.base_url}{endpoint}"
        headers = self._get_headers()
        logger.debug(f"HTTP DELETE: {url}")
        return requests.delete(url, headers=headers)

    # API Route Wrappers
    def register(self, username: str, email: str, password: str) -> requests.Response:
        return self.post("/api/v1/auth/register", {"username": username, "email": email, "password": password})

    def login(self, username_or_email: str, password: str) -> requests.Response:
        return self.post("/api/v1/auth/login", {"username_or_email": username_or_email, "password": password})

    def get_profile(self) -> requests.Response:
        return self.get("/api/v1/auth/me")

    def generate_blog(self, topic: str, category: str, tone: str, word_count: int, keywords: Optional[str] = None, team_id: Optional[int] = None) -> requests.Response:
        return self.post("/api/v1/content/generate", {
            "topic": topic, "category": category, "tone": tone, 
            "word_count": word_count, "keywords": keywords, "team_id": team_id
        })

    def list_blogs(self, category: Optional[str] = None, status: Optional[str] = None, search: Optional[str] = None, team_id: Optional[int] = None) -> requests.Response:
        params = {}
        if category: params["category"] = category
        if status: params["status"] = status
        if search: params["search"] = search
        if team_id: params["team_id"] = team_id
        return self.get("/api/v1/content/list", params=params)

    def get_blog(self, blog_id: int) -> requests.Response:
        return self.get(f"/api/v1/content/{blog_id}")

    def update_blog(self, blog_id: int, title: str, content: str, status: str) -> requests.Response:
        return self.put(f"/api/v1/content/{blog_id}", {"title": title, "content": content, "status": status})

    def delete_blog(self, blog_id: int) -> requests.Response:
        return self.delete(f"/api/v1/content/{blog_id}")

    def list_versions(self, blog_id: int) -> requests.Response:
        return self.get(f"/api/v1/content/{blog_id}/versions")

    def revert_version(self, blog_id: int, version_number: int) -> requests.Response:
        return self.post(f"/api/v1/content/{blog_id}/revert/{version_number}")

    def schedule_content(self, blog_id: int, platform: str, scheduled_time: str) -> requests.Response:
        return self.post(f"/api/v1/content/{blog_id}/schedule", {"platform": platform, "scheduled_time": scheduled_time})

    # Teams Collaboration APIs
    def create_team(self, name: str) -> requests.Response:
        return self.post("/api/v1/teams", {"name": name})

    def list_teams(self) -> requests.Response:
        return self.get("/api/v1/teams")

    def get_team(self, team_id: int) -> requests.Response:
        return self.get(f"/api/v1/teams/{team_id}")

    def add_team_member(self, team_id: int, username_or_email: str, role: str) -> requests.Response:
        return self.post(f"/api/v1/teams/{team_id}/members", {"username_or_email": username_or_email, "role": role})

    def remove_team_member(self, team_id: int, target_user_id: int) -> requests.Response:
        return self.delete(f"/api/v1/teams/{team_id}/members/{target_user_id}")

    # Billing & Subscription APIs
    def get_subscription(self) -> requests.Response:
        return self.get("/api/v1/billing/subscription")

    def upgrade_plan(self, plan: str) -> requests.Response:
        return self.post("/api/v1/billing/upgrade", {"plan": plan})

    def purchase_credits(self, amount: int) -> requests.Response:
        return self.post("/api/v1/billing/credits/purchase", {"credit_amount": amount})

    def get_invoices(self) -> requests.Response:
        return self.get("/api/v1/billing/invoices")

    def get_transactions(self) -> requests.Response:
        return self.get("/api/v1/billing/transactions")

    # Analytics APIs
    def get_dashboard_analytics(self) -> requests.Response:
        return self.get("/api/v1/analytics/dashboard")
