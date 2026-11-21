"""Cyber Lab verifier agents stay out of the public directory until the flag is on."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import settings
from app.database import get_db
from app.main import public_config
from app.routes import agents as agents_routes
from app.services import exchange as exchange_svc


def _client() -> TestClient:
    app = FastAPI()
    app.include_router(agents_routes.router, prefix="/api/agents")

    async def override_db():
        yield SimpleNamespace()

    app.dependency_overrides[get_db] = override_db
    return TestClient(app)


def test_public_config_reports_the_flag_and_not_the_allowlist(monkeypatch):
    monkeypatch.setattr(settings, "CYBER_LAB_AGENTS", False)
    monkeypatch.setattr(settings, "CYBER_LAB_AGENT_IDS", "bot-lab")

    payload = asyncio.run(public_config())

    assert payload["cyber_lab_agents"] is False
    assert "bot-lab" not in str(payload)
    assert "cyber_lab_agent_ids" not in payload


def test_flag_off_omits_allowlisted_agents_and_returns_404(monkeypatch):
    monkeypatch.setattr(settings, "CYBER_LAB_AGENTS", False)
    monkeypatch.setattr(settings, "CYBER_LAB_AGENT_IDS", "bot-lab")
    monkeypatch.setattr(
        exchange_svc,
        "get_directory",
        lambda: {
            "bots": [
                {"id": "bot-lab", "bot_name": "SettleBridge Verifier – Python"},
                {"id": "bot-other", "bot_name": "Other"},
            ]
        },
    )
    calls = {"account": 0}

    def account(bot_id: str):
        calls["account"] += 1
        return {"id": bot_id}

    monkeypatch.setattr(exchange_svc, "get_account", account)
    client = _client()

    listed = client.get("/api/agents")
    assert listed.status_code == 200
    assert [row["id"] for row in listed.json()["agents"]] == ["bot-other"]

    missing = client.get("/api/agents/bot-lab")
    assert missing.status_code == 404
    assert calls["account"] == 0


def test_flag_on_lists_the_agent_without_a_numeric_track_record(monkeypatch):
    monkeypatch.setattr(settings, "CYBER_LAB_AGENTS", True)
    monkeypatch.setattr(settings, "CYBER_LAB_AGENT_IDS", "bot-lab")
    monkeypatch.setattr(
        exchange_svc,
        "get_directory",
        lambda: {"bots": [{"id": "bot-lab", "bot_name": "SettleBridge Verifier – Python"}]},
    )
    monkeypatch.setattr(
        exchange_svc,
        "get_account",
        lambda bot_id: {"id": bot_id, "bot_name": "SettleBridge Verifier – Python"},
    )
    monkeypatch.setattr(exchange_svc, "get_agent_card", lambda _bot_id: None)

    async def no_evidence(_db, _bot_id, _skill_ids):
        return []

    monkeypatch.setattr(agents_routes, "compute_skill_evidence", no_evidence)
    client = _client()

    listed = client.get("/api/agents")
    assert listed.status_code == 200
    assert [row["id"] for row in listed.json()["agents"]] == ["bot-lab"]

    detail = client.get("/api/agents/bot-lab")
    assert detail.status_code == 200
    record = detail.json()["cyber_lab_track_record"]
    assert record == {
        "completed_jobs": None,
        "determination_rate": None,
        "accuracy_confirmed": None,
    }
    assert "bypass rate" not in detail.text
