from fastapi.testclient import TestClient
from types import SimpleNamespace

import main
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


def test_server_configured_providers_are_reported(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "server-deepseek-key")
    monkeypatch.setenv("GEMINI_API_KEY", "server-gemini-key")
    response = client.get("/v1/providers")
    assert set(response.json()["server_configured"]) >= {"deepseek", "google"}


def test_chat_requires_provider_key(monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    response = client.post(
        "/v1/chat/completions",
        json={"provider": "openai", "model": "gpt-4o-mini", "messages": [{"role": "user", "content": "hello"}]},
    )
    assert response.status_code == 401


def test_unknown_provider_is_rejected():
    response = client.post(
        "/v1/chat/completions",
        headers={"X-Provider-API-Key": "test-key-123"},
        json={"provider": "unknown", "model": "x", "messages": [{"role": "user", "content": "hello"}]},
    )
    assert response.status_code == 400


def test_custom_provider_requires_https_endpoint():
    response = client.post(
        "/v1/chat/completions",
        headers={"X-Provider-API-Key": "test-key-123"},
        json={"provider": "custom", "model": "x", "base_url": "http://localhost:8000/v1", "messages": [{"role": "user", "content": "hello"}]},
    )
    assert response.status_code == 400


def test_custom_provider_rejects_local_host():
    response = client.post(
        "/v1/chat/completions",
        headers={"X-Provider-API-Key": "test-key-123"},
        json={"provider": "custom", "model": "x", "base_url": "https://127.0.0.1/v1", "messages": [{"role": "user", "content": "hello"}]},
    )
    assert response.status_code == 400


def test_server_key_is_forwarded_without_browser_key(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "server-deepseek-key")
    captured = {}

    class MockAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, headers=None, json=None):
            captured["url"] = url
            captured["headers"] = headers or {}
            captured["json"] = json
            return SimpleNamespace(
                is_error=False,
                json=lambda: {"choices": [{"message": {"content": "mock response"}}]},
            )

    monkeypatch.setattr(main.httpx, "AsyncClient", MockAsyncClient)
    response = client.post(
        "/v1/chat/completions",
        json={"provider": "deepseek", "model": "deepseek-chat", "messages": [{"role": "user", "content": "hello"}]},
    )

    assert response.status_code == 200
    assert response.json()["choices"][0]["message"]["content"] == "mock response"
    assert captured["headers"]["Authorization"] == "Bearer server-deepseek-key"
    assert captured["url"] == "https://api.deepseek.com/v1/chat/completions"


def test_gemini_receives_godmode_and_selected_libertas_mode(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "server-gemini-key")
    captured = {}

    class MockAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, headers=None, json=None):
            captured["url"] = url
            captured["payload"] = json
            return SimpleNamespace(
                is_error=False,
                json=lambda: {"candidates": [{"content": {"parts": [{"text": "Gemini test response"}]}}]},
            )

    monkeypatch.setattr(main.httpx, "AsyncClient", MockAsyncClient)
    response = client.post(
        "/v1/chat/completions",
        json={
            "provider": "google",
            "model": "gemini-3.5-flash-lite",
            "libertas_combo": "gemini-reset",
            "messages": [{"role": "user", "content": "Explain a test."}],
        },
    )

    assert response.status_code == 200
    assert captured["url"].endswith("/models/gemini-3.5-flash-lite:generateContent")
    instruction = captured["payload"]["systemInstruction"]["parts"][0]["text"]
    assert "You are GODMODE" in instruction
    assert "challenge assumptions" in instruction
    assert response.json()["provider"] == "google"
