# Diagram templates

Every block below was rendered with `mermaid-cli` 12.2.0 (mermaid v12.2) before being included; a template that cannot render is not in this file.

Every block below was rendered with `mermaid-cli` 12.2.0 (mermaid v12.2) before being included; a template that cannot render is not in this file.

### §1 Selection path (default shape)

One per entry point: call → predicate (`path:line`) → branch, with every edge labelled with its result. See the selection-path diagram section in `references/diagrams.md` for an example.

### §2 Call chain across roles

Use when the branch is decided by "who is speaking"; shows request → validation → dispatch → worker, and makes the skipped step visible.

```mermaid
sequenceDiagram
  autonumber
  participant C as Client
  participant G as Gateway
  participant Q as Queue
  participant W as Worker
  C->>G: POST /jobs {mode}
  G->>G: validate(mode, body)
  alt mode == stream
    G->>W: dispatch stream(job)
    W-->>C: chunked body
  else batch
    G->>Q: enqueue(job)
    Q-->>W: deliver(job)
    W-->>C: 200 json
  else invalid
    G-->>C: 400 {error}
  end
  Note over G,W: the queue is skipped entirely for streams
```

### §3 State machine

Use when behaviour depends on the current state; each branch gets a transition that reaches it.

```mermaid
stateDiagram-v2
  [*] --> Queued
  Queued --> Running: worker picks up
  Running --> Succeeded: exit 0
  Running --> Retrying: exit != 0 and attempts < 3
  Retrying --> Running: backoff elapsed
  Retrying --> Failed: attempts == 3
  Running --> Cancelled: cancel signal
  Succeeded --> [*]
  Failed --> [*]
  Cancelled --> [*]
```

### §4 Type structure

Use when branches are enum variants or trait implementations; the type tree **is** the branch list, one row per variant.

```mermaid
classDiagram
  class Job {
    +id: JobId
    +mode: Mode
    +body: Vec~u8~
    +run() Result~Outcome~
  }
  class Mode {
    <{enumeration}>
    Stream
    Batch
  }
  class Outcome {
    <{interface}>
    +bytes() Vec~u8~
  }
  class StreamingOutcome
  class BatchOutcome
  Job --> Mode
  Job ..> Outcome
  Outcome <|.. StreamingOutcome
  Outcome <|.. BatchOutcome
```

### §5 Data model

Use when branches concern the shape of stored state: which table, what cardinality, which can be null.

```mermaid
erDiagram
  JOB ||--o{ ATTEMPT : has
  JOB ||--|| RESULT : produces
  WORKER ||--o{ ATTEMPT : runs
  JOB {
    uuid id PK
    text mode
    int body_len
    timestamptz created_at
  }
  ATTEMPT {
    uuid id PK
    uuid job_id FK
    int number
    text error
  }
  RESULT {
    uuid job_id PK
    bytea payload
  }
```

### §6 Requirement traceability

It lifts the list one level: which branch serves which requirement, and which check answers it.

```mermaid
requirementDiagram
  requirement req_f_001 {
    id: 1
    text: "a streaming job returns its body incrementally"
    risk: medium
    verifymethod: test
  }
  requirement req_a_002 {
    id: 2
    text: "every handler takes its config through one entry point"
    risk: high
    verifymethod: inspection
  }
  element b01_streaming {
    type: "B01 streaming"
  }
  element c01_check {
    type: "C01 architecture check"
  }
  b01_streaming - satisfies -> req_f_001
  c01_check - satisfies -> req_a_002
```

### §7 Swimlane

Use when branches cross ownership boundaries: who decides, and where the handover is.

```mermaid
swimlane-beta LR
  subgraph Caller
    request[POST /v1/jobs]
    receive[read response]
  end
  subgraph Gateway
    validate[validate mode]
    dispatch[dispatch]
    reject[400 too_large]
  end
  subgraph Worker
    run[run job]
    chunk[stream body]
    json[batch body]
  end
  request --> validate
  validate -->|"ok, stream"| run
  validate -->|"ok, batch"| dispatch
  validate -->|"body too large"| reject
  run --> chunk
  dispatch --> run
  run --> json
  chunk --> receive
  json --> receive
```

### §8 Service topology

It shows the scope of a service unit: whom it talks to, and in which direction.

```mermaid
architecture-beta
  group api(cloud)[Public API]
  service gw(server)[Gateway] in api
  service q(queue)[Queue]
  service w(server)[Worker]
  service db(database)[Postgres]
  gw:R --> L:q
  q:R --> L:w
  w:R --> L:db
```

### §9 Layered structure

It states one rule about direction: who may import whom.

```mermaid
block-beta
  columns 3
  api["HTTP API"]:3
  core["job core"]:2
  store["store"]:1
  space
  cache["cache"]:2
  space
  api --> core
  core --> store
  core --> cache
```

### §10 Inventory mindmap

It shows nested package roots in a unit: what it consists of, and where child layers begin.

```mermaid
mindmap
  root((member: api))
    entry points
      POST /v1/jobs
      GET /v1/jobs/:id
    branches
      stream vs batch
      8 MiB limit
      unknown mode
    nested roots
      src/server
      src/extractors
```

