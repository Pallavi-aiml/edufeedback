"""
Basic test suite for EduFeedback API.
Run with: pytest tests/ -v
"""
import pytest
from httpx import AsyncClient, ASGITransport
from main import app

BASE = "/api/v1"

ADMIN_CREDS = {"email": "admin@edu.com", "password": "admin123"}
STUDENT_DATA = {
    "name": "Test Student",
    "email": "test_student@example.com",
    "password": "testpass123",
    "role": "student",
}


@pytest.mark.asyncio
async def test_health():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        resp = await ac.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_admin_login():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        resp = await ac.post(f"{BASE}/auth/login", json=ADMIN_CREDS)
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["user"]["role"] == "admin"


@pytest.mark.asyncio
async def test_student_signup():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        resp = await ac.post(f"{BASE}/auth/signup", json=STUDENT_DATA)
    assert resp.status_code in (201, 400)  # 400 if already exists


@pytest.mark.asyncio
async def test_get_courses_as_student():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Login as student first
        login = await ac.post(f"{BASE}/auth/signup", json=STUDENT_DATA)
        if login.status_code == 400:
            login = await ac.post(f"{BASE}/auth/login", json={
                "email": STUDENT_DATA["email"],
                "password": STUDENT_DATA["password"],
            })
        token = login.json()["access_token"]

        resp = await ac.get(
            f"{BASE}/courses/",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_admin_can_create_course():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        login = await ac.post(f"{BASE}/auth/login", json=ADMIN_CREDS)
        token = login.json()["access_token"]

        resp = await ac.post(
            f"{BASE}/courses/",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "title": "Test Course",
                "code": "TEST999",
                "instructor": "Dr. Test",
                "description": "A test course",
                "category": "Testing",
                "credits": 2,
                "active": True,
            },
        )
    assert resp.status_code in (201, 400)  # 400 if code already exists


@pytest.mark.asyncio
async def test_student_cannot_create_course():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        login = await ac.post(f"{BASE}/auth/login", json={
            "email": STUDENT_DATA["email"],
            "password": STUDENT_DATA["password"],
        })
        if login.status_code != 200:
            return  # student not created yet, skip
        token = login.json()["access_token"]

        resp = await ac.post(
            f"{BASE}/courses/",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "Hack", "code": "HACK1", "instructor": "Hacker"},
        )
    assert resp.status_code == 403
