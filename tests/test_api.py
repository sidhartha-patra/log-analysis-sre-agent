from __future__ import annotations

from fastapi.testclient import TestClient

from log_analysis_sre_agent.api import create_app


def test_health_endpoint_lists_tools() -> None:
    client = TestClient(create_app())
    response = client.get("/health")
    assert response.status_code == 200
    assert "parse_log_fixture" in response.json()["tools"]


def test_run_endpoint_executes_triage() -> None:
    client = TestClient(create_app())
    response = client.post("/v1/agent/run", json={"prompt": "Analyze fixture payment-outage"})
    assert response.status_code == 200
    assert response.json()["status"] == "completed"
