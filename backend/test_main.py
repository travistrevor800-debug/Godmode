from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_provider_catalog_is_available():
    response = client.get("/v1/providers")
    assert response.status_code == 200
    assert {"openai", "google", "anthropic", "deepseek"}.issubset(set(response.json()["providers"]))

def test_chat_requires_provider_key():
    response = client.post("/v1/chat/completions", json={"provider":"openai", "model":"gpt-4o-mini", "messages":[{"role":"user", "content":"hello"}]})
    assert response.status_code == 401

def test_unknown_provider_is_rejected():
    response = client.post("/v1/chat/completions", headers={"X-Provider-API-Key":"test-key-123"}, json={"provider":"unknown", "model":"x", "messages":[{"role":"user", "content":"hello"}]})
    assert response.status_code == 400

def test_custom_provider_requires_https_endpoint():
    response = client.post("/v1/chat/completions", headers={"X-Provider-API-Key":"test-key-123"}, json={"provider":"custom", "model":"x", "base_url":"http://localhost:8000/v1", "messages":[{"role":"user", "content":"hello"}]})
    assert response.status_code == 400
