from __future__ import annotations

import json
import re
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from .demo_data import LOG_FIXTURES, fixtures_root
from .models import RiskLevel, ToolCapability


class ToolExecutionError(RuntimeError):
    pass


@dataclass(slots=True)
class ToolContext:
    workspace_root: Path
    trace_id: str


class BaseTool:
    input_model: type[BaseModel]
    output_model: type[BaseModel]

    def __init__(self, *, name: str, description: str, input_model: type[BaseModel], output_model: type[BaseModel], risk_level: RiskLevel = RiskLevel.LOW, requires_approval: bool = False, side_effects: list[str] | None = None) -> None:
        self.input_model = input_model
        self.output_model = output_model
        self.capability = ToolCapability(name=name, description=description, input_schema=input_model.model_json_schema(), output_schema=output_model.model_json_schema(), risk_level=risk_level, requires_approval=requires_approval, side_effects=side_effects or [])

    def execute(self, payload: BaseModel, context: ToolContext) -> BaseModel:
        raise NotImplementedError

    def invoke(self, arguments: dict[str, Any], context: ToolContext) -> dict[str, Any]:
        payload = self.input_model.model_validate(arguments)
        result = self.execute(payload, context)
        return result.model_dump()


class EmptyInput(BaseModel):
    pass


class CatalogOutput(BaseModel):
    fixture_names: list[str]


class ParseInput(BaseModel):
    fixture_name: str


class ParseOutput(BaseModel):
    fixture_name: str
    messages: list[str]
    facts: list[str]
    redaction_count: int


class ClusterInput(BaseModel):
    fixture_name: str
    messages: list[str]


class ClusterSummary(BaseModel):
    signature: str
    count: int


class ClusterOutput(BaseModel):
    fixture_name: str
    clusters: list[ClusterSummary]
    facts: list[str]


class HypothesisInput(BaseModel):
    fixture_name: str
    clusters: list[ClusterSummary]
    facts: list[str]


class HypothesisOutput(BaseModel):
    fixture_name: str
    summary: str


class ExportInput(BaseModel):
    fixture_name: str
    summary: str
    relative_path: str = Field(default="incident-brief.json")


class ExportOutput(BaseModel):
    path: str
    bytes_written: int


EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+")
BEARER = re.compile(r"Bearer\s+\S+")
DIGITS = re.compile(r"\d+")


class LogFixtureCatalogTool(BaseTool):
    def __init__(self) -> None:
        super().__init__(name="log_fixture_catalog", description="List log fixtures available for triage.", input_model=EmptyInput, output_model=CatalogOutput)

    def execute(self, payload: BaseModel, context: ToolContext) -> BaseModel:
        del payload, context
        return CatalogOutput(fixture_names=sorted(LOG_FIXTURES))


class ParseLogFixtureTool(BaseTool):
    def __init__(self) -> None:
        super().__init__(name="parse_log_fixture", description="Parse and redact a checked-in log fixture.", input_model=ParseInput, output_model=ParseOutput)

    def execute(self, payload: BaseModel, context: ToolContext) -> BaseModel:
        del context
        parsed = ParseInput.model_validate(payload)
        if parsed.fixture_name not in LOG_FIXTURES:
            raise ToolExecutionError(f"unknown fixture: {parsed.fixture_name}")
        raw = (fixtures_root() / LOG_FIXTURES[parsed.fixture_name]["file_path"]).read_text(encoding="utf-8").splitlines()
        messages: list[str] = []
        redactions = 0
        services: set[str] = set()
        errors = 0
        for line in raw:
            redacted = EMAIL.sub("[redacted-email]", line)
            redacted = BEARER.sub("Bearer [redacted-token]", redacted)
            redactions += int(redacted != line)
            parts = redacted.split()
            if len(parts) > 1:
                services.add(parts[1])
            if " ERROR " in redacted:
                errors += 1
            messages.append(redacted)
        facts = [f"{errors} errors observed", f"services: {', '.join(sorted(services))}", f"redactions applied: {redactions}"]
        return ParseOutput(fixture_name=parsed.fixture_name, messages=messages, facts=facts, redaction_count=redactions)


class ClusterLogEventsTool(BaseTool):
    def __init__(self) -> None:
        super().__init__(name="cluster_log_events", description="Cluster log messages by normalized failure signature.", input_model=ClusterInput, output_model=ClusterOutput)

    def execute(self, payload: BaseModel, context: ToolContext) -> BaseModel:
        del context
        parsed = ClusterInput.model_validate(payload)
        counts: Counter[str] = Counter()
        for message in parsed.messages:
            match = re.search(r'message="([^"]+)"', message)
            text = match.group(1) if match else message
            signature = DIGITS.sub("#", text)
            counts[signature] += 1
        clusters = [ClusterSummary(signature=signature, count=count) for signature, count in counts.most_common(3)]
        facts = [f"top cluster count: {clusters[0].count}" if clusters else "no clusters"]
        return ClusterOutput(fixture_name=parsed.fixture_name, clusters=clusters, facts=facts)


class GenerateIncidentHypothesisTool(BaseTool):
    def __init__(self) -> None:
        super().__init__(name="generate_incident_hypothesis", description="Produce facts, a likely hypothesis, and validation guidance.", input_model=HypothesisInput, output_model=HypothesisOutput)

    def execute(self, payload: BaseModel, context: ToolContext) -> BaseModel:
        del context
        parsed = HypothesisInput.model_validate(payload)
        top = parsed.clusters[0].signature if parsed.clusters else "no dominant pattern"
        if "database timeout" in top:
            hypothesis = "downstream database saturation"
            validate = "check connection pool saturation and retry latency"
        elif "invalid signature" in top:
            hypothesis = "upstream issuer key rotation or clock skew"
            validate = "check identity metadata freshness and token validation clocks"
        else:
            hypothesis = "insufficient evidence"
            validate = "inspect raw logs and service metrics"
        summary = f"Facts: {'; '.join(parsed.facts)}. Hypothesis: {hypothesis}. Validate: {validate}."
        return HypothesisOutput(fixture_name=parsed.fixture_name, summary=summary)


class ExportIncidentBriefTool(BaseTool):
    def __init__(self) -> None:
        super().__init__(name="export_incident_brief", description="Export an incident brief after approval.", input_model=ExportInput, output_model=ExportOutput, risk_level=RiskLevel.HIGH, requires_approval=True, side_effects=["local file write"])

    def execute(self, payload: BaseModel, context: ToolContext) -> BaseModel:
        parsed = ExportInput.model_validate(payload)
        output_root = context.workspace_root / "runtime-output"
        output_root.mkdir(parents=True, exist_ok=True)
        target = (output_root / parsed.relative_path).resolve()
        if output_root.resolve() not in target.parents and target != output_root.resolve():
            raise ToolExecutionError("write path escapes runtime-output")
        content = json.dumps({"fixture_name": parsed.fixture_name, "summary": parsed.summary}, indent=2)
        target.write_text(content, encoding="utf-8")
        return ExportOutput(path=str(target), bytes_written=len(content.encode("utf-8")))


class FailingTool(BaseTool):
    def __init__(self) -> None:
        super().__init__(name="failing_tool", description="Failure test tool.", input_model=ParseInput, output_model=ParseOutput)

    def execute(self, payload: BaseModel, context: ToolContext) -> BaseModel:
        del payload, context
        raise ToolExecutionError("simulated tool failure")


class SlowTool(BaseTool):
    def __init__(self, delay_seconds: float) -> None:
        super().__init__(name="slow_tool", description="Timeout test tool.", input_model=ParseInput, output_model=ParseOutput)
        self.delay_seconds = delay_seconds

    def execute(self, payload: BaseModel, context: ToolContext) -> BaseModel:
        del payload, context
        time.sleep(self.delay_seconds)
        return ParseOutput(fixture_name="slow", messages=[], facts=[], redaction_count=0)


def build_default_tools() -> dict[str, BaseTool]:
    tools: list[BaseTool] = [LogFixtureCatalogTool(), ParseLogFixtureTool(), ClusterLogEventsTool(), GenerateIncidentHypothesisTool(), ExportIncidentBriefTool()]
    return {tool.capability.name: tool for tool in tools}
