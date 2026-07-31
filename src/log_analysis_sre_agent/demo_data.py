from __future__ import annotations

from pathlib import Path
from typing import TypedDict


class LogFixture(TypedDict):
    file_path: str
    summary: str


def fixtures_root() -> Path:
    return Path(__file__).resolve().parents[2] / "fixtures" / "logs"


LOG_FIXTURES: dict[str, LogFixture] = {
    "payment-outage": {"file_path": "payment_outage.log", "summary": "database timeout burst across api and payments"},
    "auth-spike": {"file_path": "auth_spike.log", "summary": "repeated authentication signature failures"},
}
