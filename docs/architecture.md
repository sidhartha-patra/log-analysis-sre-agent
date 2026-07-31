# Architecture

```mermaid
sequenceDiagram
    participant U as User
    participant H as Harness
    participant P as Parse Tool
    participant C as Cluster Tool
    participant G as Hypothesis Tool
    participant E as Export Tool
    U->>H: Analyze fixture
    H->>P: Parse and redact logs
    P-->>H: Facts
    H->>C: Build clusters
    C-->>H: Cluster summaries
    H->>G: Generate hypotheses
    G-->>H: Hypothesis + validation
    H->>E: Export brief (approval required)
    E-->>H: Saved path
```
