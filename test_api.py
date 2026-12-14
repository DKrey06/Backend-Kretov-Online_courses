import pytest
from fastapi.testclient import TestClient
import os

os.environ["DATABASE_URL"] = "postgresql://postgres:postgres@localhost:5432/test_db"
os.environ["JWT_SECRET"] = "test-secret"
os.environ["ADMIN_USERNAME"] = "admin"
os.environ["ADMIN_PASSWORD"] = "admin-test-pass"

from main import app
from db.database import init_db

@pytest.fixture(scope="session", autouse=True)
def setup_db():
    init_db()
    yield

client = TestClient(app)

#Тест 1: Создание без токена (401)
def test_create_course_unauthorized():
    response = client.post("/api/courses", json={
        "title": "Test Course",
        "teacher": "Test Teacher",
        "seats": 10
    })
    assert response.status_code == 401

#Тест 2: Получение несуществующего курса (404)
def test_get_missing_course():
    response = client.get("/api/courses/999999")
    assert response.status_code == 404

#Тест 3: Создание с токеном (201)
def test_create_course_authorized():
    client.post("/auth/register", json={"username": "testuser", "password": "secret123"})
    login_res = client.post("/auth/login", json={"username": "testuser", "password": "secret123"})
    token = login_res.json()["access_token"]

    response = client.post("/api/courses", 
        json={"title": "Test Course", "teacher": "Test Teacher", "seats": 10},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 201