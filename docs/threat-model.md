# Threat Model

## Risks
- leaking sensitive log fragments
- unsafe exports
- overconfident incident conclusions

## Mitigations
- redaction at parse time
- approval gating on writes
- explicit fact / hypothesis / validation separation
