from __future__ import annotations

from collections.abc import Iterable

from .demo_data import LOG_FIXTURES
from .models import ModelDecision, StepRecord, ToolCapability


class FakeDeterministicModel:
    def _fixture(self, prompt: str) -> str:
        lowered = prompt.lower()
        for name in LOG_FIXTURES:
            if name in lowered:
                return name
        return "payment-outage"

    def next_decision(self, prompt: str, steps: list[StepRecord], capabilities: Iterable[ToolCapability]) -> ModelDecision:
        del capabilities
        lowered = prompt.lower()
        fixture_name = self._fixture(prompt)
        wants_export = any(token in lowered for token in {"export", "write", "save"})
        if "list fixtures" in lowered:
            return ModelDecision(kind="tool", rationale="catalog", tool_name="log_fixture_catalog", arguments={})
        if steps:
            last = steps[-1]
            if last.tool_name == "log_fixture_catalog":
                return ModelDecision(kind="final", rationale="catalog ready", final_answer="Available log fixtures: " + ", ".join(last.tool_output["fixture_names"]))
            if last.tool_name == "parse_log_fixture":
                return ModelDecision(kind="tool", rationale="facts ready", tool_name="cluster_log_events", arguments={"fixture_name": fixture_name, "messages": last.tool_output["messages"]})
            if last.tool_name == "cluster_log_events":
                return ModelDecision(kind="tool", rationale="clusters ready", tool_name="generate_incident_hypothesis", arguments={"fixture_name": fixture_name, "clusters": last.tool_output["clusters"], "facts": last.tool_output["facts"]})
            if last.tool_name == "generate_incident_hypothesis":
                if wants_export:
                    return ModelDecision(kind="tool", rationale="export brief", tool_name="export_incident_brief", arguments={"fixture_name": fixture_name, "summary": last.tool_output["summary"]})
                return ModelDecision(kind="final", rationale="hypothesis ready", final_answer=last.tool_output["summary"])
            if last.tool_name == "export_incident_brief":
                return ModelDecision(kind="final", rationale="brief exported", final_answer=f"Exported incident brief for {fixture_name} to {last.tool_output['path']}")
        return ModelDecision(kind="tool", rationale="start parse", tool_name="parse_log_fixture", arguments={"fixture_name": fixture_name})
