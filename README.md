# Log Analysis SRE Agent

A deterministic log triage agent that parses checked-in log fixtures, redacts obvious sensitive data, clusters related failures, and produces incident hypotheses with validation steps.

## Value proposition

This repo demonstrates how an SRE-facing agent can stay grounded: parse logs as data, extract facts, generate hypotheses conservatively, and require approval before exporting briefs.

## Architecture

```mermaid
flowchart TD
    User --> CLI[Typer CLI]
    User --> API[FastAPI API]
    CLI --> Harness
    API --> Harness
    Harness --> Parse[Log parser + redactor]
    Parse --> Cluster[Error clustering]
    Cluster --> Hypothesize[Incident hypothesis generator]
    Hypothesize --> Export[Approved incident brief export]
    Harness --> Policy[Safety policy]
    Harness --> Audit[Trace and audit events]
```

## Quickstart

```powershell
pwsh .\scripts\bootstrap.ps1
pwsh .\scripts\verify.ps1
pwsh .\scripts\run_demo.ps1
```

## Usage examples

```powershell
python -m log_analysis_sre_agent run "Analyze fixture payment-outage" --json-output
python -m log_analysis_sre_agent run "Analyze fixture payment-outage and export brief" --auto-approve --json-output
```

## Example input and output

```json
{"prompt": "Analyze fixture payment-outage"}
```

```json
{
  "status": "completed",
  "final_answer": "Facts: 3 errors across api and payments. Hypothesis: downstream database saturation. Validate: check connection pool saturation and retry latency."
}
```

## Safety model

- Log fixtures are treated as untrusted text.
- Obvious email and bearer-token patterns are redacted during parsing.
- Exported briefs require approval and stay within `runtime-output`.
- Prompt-injection patterns are blocked before parsing begins.

## Evaluation approach

- Offline evals cover clustering, redaction, hypothesis generation, and blocked export.
- Tests cover facts, hypotheses, write controls, and failure injection.

## Limitations

- Hypotheses are conservative heuristics, not operational truth.
- The agent does not connect to real log backends in this slice.

## Roadmap

- Add windowed clustering for larger traces.
- Support structured JSON logs and richer causality scoring.
- Emit Markdown or HTML incident brief artifacts.

## Demo scenarios

- Cluster repeated database timeout events.
- Highlight an authentication spike with validation steps.
- Redact sensitive fragments before summarization.
- Export an incident brief after approval.

## Portfolio explanation

This repo matters because operational agents must separate facts from guesses. It shows how to build a careful SRE assistant that stays auditable and restrained.
