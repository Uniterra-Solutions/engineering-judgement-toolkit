# Diagrams: when to draw one, and what shape

A diagram earns its place by **answering a question the table cannot**. Choosing the wrong shape raises no error; it silently drops information. This file decides whether a unit needs a diagram, which shape answers which question, what each shape cannot show, and the rules every diagram must follow.

**The default shape is one selection-path diagram per entry point**; any other shape must earn its place by "answering a question a flowchart cannot".

## Which shape answers which question

| Question the diagram answers | Shape | Template |
| --- | --- | --- |
| Which branch does this input take, and what makes it take that one | selection path (`flowchart TD`) | §1 |
| Who decides this, and where is the handover | swimlane | §7 |
| What is the call order, and which step is skipped | sequence | §2 |
| Which states are legal, and what moves between them | state | §3 |
| What variants does this type have | class (enum, trait, impl) | §4 |
| What does stored data look like, and which row wins | ER | §5 |
| Which requirement does this branch serve, and what checks it | requirement | §6 |
| Which services does this unit talk to | architecture | §8 |
| Which layer may import which layer | layer block | §9 |
| What does this unit consist of, and where is the next boundary down | mindmap | §10 |

Two diagrams per entry point is the practical ceiling: a selection path plus at most one structural diagram (when most branches in the unit are type branches). A third diagram usually means two entry points were merged into one picture.

## Five cases where you should not draw a diagram

A diagram that restates the table one-to-one and adds no path is noise, because maintenance cost doubles and once the two drift, trust halves.

- **One branch is one row.** A flowchart for a single `if` is a picture of one sentence.
- **A list is a table.** Seven or more unordered siblings are a table, not a diagram.
- **Value questions go in the table.** Numbers, counts and ratios gain nothing from being nodes.
- **One fact does not need two diagrams.** The shape answering the more expensive question wins; link the rest.
- **Colour is not a distinction.** Meaning is carried by id and label; a difference that exists only in colour disappears in print, in dark mode, and for some readers.

## What each shape cannot show

Choosing the wrong shape does not fail; it loses information.

| Shape | Cannot show | Use instead |
| --- | --- | --- |
| flowchart | data shape, cardinality, storage | ER or class |
| sequence | which predicate decided the branch, because it only shows that a message occurred | flowchart, or put the predicate on the arrow label |
| state | concurrency, or a state with two owners | swimlane, plus an invariant row in the table |
| class | runtime order, config defaults | flowchart or sequence |
| ER | control flow, and which branch read that row | flowchart, naming that row in the trigger |
| mindmap | predicates, order, and anything with direction | flowchart |

## Rules every diagram must follow

- **Node ids come from the branch table.** A node labelled `B07` claims that row `B07` exists, and the reader will compare the two sets.
- **Every edge says why it is taken.** The label is `yes`, `no`, or that value; an unlabelled edge drops the conjunction.
- **A predicate node carries its `path:line`**, because the diagram is walked by opening files; a node without a location sends the reader back to searching.
- **A node may only be "something the caller sees" or "the predicate that selects it"**; neither program code nor function names, and expressions pasted in go stale in a diagram nobody rereads.
- **Declare the direction once per file.** `TD` suits pipelines, `LR` suits long thin chains, and once declared do not switch midway.
- **Diagrams committed with code use stable types** (see the portability tiers below).
- **A block that cannot render is not evidence**, because passing lint is not passing render.

## Selection-path diagram

One `flowchart` per entry point, top to bottom unless the chain is long and thin. There are only three kinds of node and no others.

```mermaid
flowchart TD
  E1(["CLI: serve --mode <mode>"])
  P1{"mode == stream?<br/>config.toml:12"}
  P2{"body <= 8MiB?<br/>limits.rs:9"}
  B01["B01 streaming response"]
  B02["B02 batch response"]
  B03["B03 rejected: too_large"]
  B04["B04 rejected: bad mode"]

  E1 --> P1
  P1 -- "yes" --> P2
  P1 -- "unknown value" --> B04
  P2 -- "yes" --> B01
  P2 -- "no" --> B03
```

| Element | Rule |
| --- | --- |
| entry point | stadium node `(["..."])`, writing the call the caller makes, not the function name |
| predicate | diamond `{"..."}`, holding the verbatim predicate with `path:line` on a second line (use `<br/>`) |
| branch | rectangle `["B{k} {behaviour}"]`, id exactly matching the table row |
| edge label | the predicate result that takes this edge: `yes`, `no`, or that value (`"mode=stream"`) |
| direction | `TD` for pipelines, `LR` for long thin chains, and one direction per file |

Node ids are `E{k}`, `P{k}`, `B{k}`, with no spaces, no punctuation, and never shared by two things. Labels may hold any text, but **labels containing `(`, `)`, `[`, `]`, `{`, `}`, `"`, `:`, `|` are the most common breakage**; there are two fixes: quote the whole label (`B01["B01 reject (400)"]`), or use HTML entities (`&lt;`, `&gt;`).

A diagram must satisfy these six things:

- **Every row of the table appears exactly once, as a terminal.** A branch with no terminal is an assertion with no path, and a terminal with no matching row is a path with no evidence.
- **Every terminal is reachable from some entry point.** An unreachable terminal is either `unreachable` in the table (a finding), or drawn wrong.
- **Every edge carries its predicate result.** An edge labelled "else" or unlabelled drops the one thing the diagram has over the table: the conjunction.
- **Every predicate node carries `path:line`.**
- **No program code in a node.** `P1{"mode == \"stream\""}` is fine, while `P1{"let m = parse_mode(cfg)?; ..."}` is a paste that goes stale in a diagram nobody rereads.
- **Ids are well-formed and declared once**: no id with two labels, no label with two ids.
- **The block starts with `flowchart` and is wrapped in a `mermaid` fence.**

**Reading a selection path back**: the path from the entry point to terminal `B0k` is that row's trigger; join every predicate along the way in order with `and`, keeping `yes` predicates and negating those on `no` edges. If the resulting sentence does not equal the table's `trigger` column, one of them is wrong, and finding which is exactly why both are written. **The table and the diagram are two shapes of the same assertion.**

## Size discipline

- **Nobody walks a diagram that needs scrolling.** There are two splitting moves, and the order is entry point first.
- **A file with multiple entry points gets one diagram per entry point.** Two diagrams sharing no predicate are never merged.
- **Collapse chains that share one result**: ten predicates all leading to the same rejection become one node (labelled with the outermost guard), the rest listed in that row's `notes` saying they were collapsed.
- **No node limit.** The signal for "must split" is a reader unable to answer "what triggers `B07`" by looking, and that signal arrives long before any number does.
- **A diagram needing more than one screen means nested package roots**; detail belongs in child files, not on a second screen of the parent diagram.

## How bad diagrams break

Structural conditions are necessary but not sufficient, and the gap between them and "it renders" is mermaid's lexical rules.

- **A stray `)` is invisible to every structural check**, yet with the fence, opening line, ids and terminals all correct, mermaid still rejects it.
- **Only render sees lexical errors**, so lint and render are evidence of different strength.
- **When render fails, fix the label first, then the id**, because the cause is almost always a quote or a parenthesis.

```
npx -y @mermaid-js/mermaid-cli -i AGENTS.md -o /tmp/agents-render.svg
```

## The ten templates

Every block below was rendered with `mermaid-cli` 12.2.0 (mermaid v12.2) before being included; a template that cannot render is not in this file.

### §1 Selection path (default shape)

One per entry point: call → predicate (`path:line`) → branch, with every edge labelled with its result. See the previous section for an example.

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

## Portability

| Tier | Types | Use |
| --- | --- | --- |
| Stable (GitHub, GitLab, VS Code and most viewers render it) | `flowchart`, `sequenceDiagram`, `classDiagram`, `stateDiagram-v2`, `erDiagram`, `gantt`, `pie`, `journey`, `gitGraph`, `requirementDiagram`, `timeline`, `mindmap`, `quadrantChart` | anything committed with code |
| Beta (syntax moves; older renderers reject it) | `block-beta`, `architecture-beta`, `packet-beta`, `radar-beta`, `kanban`, `swimlane-beta`, `treeView-beta`, `xychart-beta`, `sankey-beta`, `C4Context` | local documents, or when the renderer version is known |

The renderer version can be checked in Markdown: a fence block containing `info` prints the mermaid version it uses, and that is the fact deciding whether beta syntax can be committed with code.

## Syntax that bites

| Symptom | Cause | Correct form |
| --- | --- | --- |
| `radar` fails outright | Both type name and value syntax are wrong | `radar-beta`, axes as `axis a["Label"], b["Label"]`, values as `curve c["Name"]{1,2,3}` |
| `swimlanes` fails | There is no `lane` keyword | `swimlane-beta LR`, one `subgraph {lane} … end` per lane |
| `architecture-beta` node error | Missing icon type or group membership | `service gw(server)[Gateway] in api`; edges need handles: `gw:R --> L:q` |
| `requirementDiagram` arrow error | The verb must be between dashes | `b01_streaming - satisfies -> req_f_001` |
| Label truncated or parse error | Label contains unquoted `( ) [ ] { } : \|` | Quote the whole label: `B01["B01 400 (too_large)"]`; `<br/>` works inside quotes |
| Diagram too wide to read | Too many nodes in one direction | Split by entry point, or swap `TD` and `LR` |

## Render

```bash
npx -y @mermaid-js/mermaid-cli -i block.mmd -o block.svg          # documents
npx -y @mermaid-js/mermaid-cli -i block.mmd -o block.png -b white # chat, slides
```

The rendered image is the only form that counts as evidence that "this diagram is fine"; a block that fails to render is unrendered, not passing lint.
