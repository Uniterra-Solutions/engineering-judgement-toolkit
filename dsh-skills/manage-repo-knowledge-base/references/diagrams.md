# Diagram：什麼時候畫、畫成什麼

一張 diagram 靠**回答 table 答不了的問題**取得位置。shape 選錯不會報錯，只會默默丟掉資訊。這份 file 決定一個單元需不需要 diagram、哪一種 shape 回答哪一個問題、每一種 shape 顯示不了什麼，以及每一張 diagram 都要守的規則。

**預設的 shape 是每個 entry point 一張選擇路徑圖**；其他 shape 要靠「回答 flowchart 答不了的問題」來取得位置。

## 哪一種 shape 回答哪一個問題

| diagram 要回答的問題 | shape | template |
| --- | --- | --- |
| 這個 input 會走哪一支，而什麼使它走 | 選擇路徑（`flowchart TD`） | §1 |
| 誰決定這件事，而交接在哪裡 | swimlane | §7 |
| call 的順序是什麼，而哪一步被跳過 | sequence | §2 |
| 哪些 state 合法，而什麼在它們之間移動 | state | §3 |
| 這個 type 有哪些變體 | class（enum、trait、impl） | §4 |
| 存下來的 data 長什麼樣，而哪一列勝出 | ER | §5 |
| 這一支服務哪一條需求，而什麼檢查它 | requirement | §6 |
| 這個單元跟哪些 service 講話 | architecture | §8 |
| 哪一層可以 import 哪一層 | layer block | §9 |
| 這個單元由什麼組成，而再往下的界在哪裡 | mindmap | §10 |

每一個 entry point 兩張 diagram 是實務上限：選擇路徑，加上最多一張結構圖（當這個單元的 branch 大多是 type branch）。第三張 diagram 通常意味著兩個 entry point 被併進了一張畫。

## 五種不該畫 diagram 的情況

一張 diagram 若一對一地重述 table，而且沒有增加任何走法，那就是雜訊，因為維護成本加倍，而兩者一旦漂移，信任就減半。

- **一個 branch 就是一行。** 一個 `if` 的 flowchart，只是一句話的圖。
- **清單就是 table。** 七個以上、沒有順序的兄弟項，是 table 而不是 diagram。
- **value 的問題放 table。** 數字、數量與比例從 node 身上得不到什麼。
- **一個事實不需要兩張 diagram。** 回答較貴那個問題的 shape 勝出，其餘用 link。
- **顏色不是區分。** 意義由 id 與 label 承載；只在顏色上成立的差別，在列印、深色模式以及某些讀者那裡都會消失。

## 每一種 shape 顯示不了什麼

shape 選錯不會失敗，只會丟資訊。

| shape | 顯示不了 | 改用 |
| --- | --- | --- |
| flowchart | data 的形狀、基數、儲存 | ER 或 class |
| sequence | 哪一個 predicate 決定了 branch，因為它只顯示一則 message 發生過 | flowchart，或者把 predicate 當成箭頭 label |
| state | concurrency，或者一個 state 有兩個擁有者 | swimlane，加上 table 裡的一條 invariant |
| class | runtime 的順序、config 的 default | flowchart 或 sequence |
| ER | control flow，以及哪一支讀了那一列 | flowchart，並在觸發裡指名那一列 |
| mindmap | predicate、順序，以及任何有方向的東西 | flowchart |

## 每一張 diagram 都要守的規則

- **node 的 id 來自分支 table。** 標著 `B07` 的 node，是在宣稱 `B07` 那一行存在，而讀者會比對這兩個集合。
- **每一條 edge 都要說出它為什麼被走。** label 是 `yes`、`no` 或那個 value；沒有 label 的 edge 丟掉的是合取。
- **predicate 的 node 要帶它的 `path:line`**，因為 diagram 是靠打開 file 走出來的；沒有位置的 node 會把讀者送回搜尋。
- **node 只能是「caller 看得見的東西」或「選擇它的 predicate」**；程式與 function 名兩者都不是，而貼進去的 expression 會在沒有人重讀的 diagram 裡過時。
- **方向每份 file 宣告一次。** `TD` 適合 pipeline，`LR` 適合細長的鏈，而宣告了就不要中途換。
- **與 code 一起 commit 的 diagram 用穩定型別**（見下面的 portability 分級）。
- **render 不了的區塊不是證據**，因為 lint 通過不等於 render 通過。

## 選擇路徑圖

每一個 entry point 一張 `flowchart`，由上而下，除非鏈很細長。node 只有三種，沒有別的。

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

| 元素 | 規則 |
| --- | --- |
| entry point | 體育場 node `(["..."])`，寫的是 caller 發出的 call，不是 function 名 |
| predicate | 菱形 `{"..."}`，放逐字 predicate，第二行放 `path:line`（用 `<br/>`） |
| branch | 矩形 `["B{k} {行為}"]`，id 與 table 那一行完全一致 |
| edge label | 走這條 edge 的 predicate 結果：`yes`、`no`，或那個 value（`"mode=stream"`） |
| 方向 | `TD` 給 pipeline、`LR` 給細長的鏈，而一份 file 只有一個方向 |

node 的 id 是 `E{k}`、`P{k}`、`B{k}`，沒有空白、沒有標點，也不會被兩件事共用。label 可以放任何文字，但**含 `(`、`)`、`[`、`]`、`{`、`}`、`"`、`:`、`|` 的 label 是最常見的壞法**；解法有兩個，一是整句加引號（`B01["B01 reject (400)"]`），二是用 HTML entity（`&lt;`、`&gt;`）。

diagram 必須滿足下面六件事：

- **table 的每一行恰好出現一次，而且作為 terminal。** 沒有 terminal 的 branch 是沒有路徑的斷言，而沒有對應行的 terminal 是有證據的路徑。
- **每一個 terminal 都從某個 entry point 可達。** 不可達的 terminal，要嘛是 table 裡的 `unreachable`（那是一個發現），要嘛是畫錯。
- **每一條 edge 都帶它的 predicate 結果。** 標成「else」或沒有 label 的 edge，丟掉的是 diagram 唯一勝過 table 的東西，也就是合取。
- **每一個 predicate 的 node 都帶 `path:line`。**
- **node 裡不放程式。** `P1{"mode == \"stream\""}` 可以，而 `P1{"let m = parse_mode(cfg)?; ..."}` 是貼上，會在沒有人重讀的 diagram 裡過時。
- **id 的形式正確，而且只宣告一次**：沒有 id 帶兩個 label，也沒有 label 帶兩個 id。
- **區塊以 `flowchart` 開頭，並用 `mermaid` fence 包起來。**

**讀回一條選擇路徑**：從 entry point 走到 terminal `B0k` 的那條路徑，就是這一行的觸發；路上的每一個 predicate 照順序用 `and` 串起來，`yes` 保留 predicate，`no` 則否定它。串出來的那句話如果不等於 table 的 `trigger` 欄，兩者之一就錯了，而找出哪一個錯，正是兩個都寫的目的。**table 與 diagram 是同一個斷言的兩種 shape。**

## 尺寸紀律

- **要捲動才看得完的 diagram，沒有人會走。** 拆法有兩個動作，而順序是先按 entry point 拆。
- **多 entry point 的 file，每一個 entry point 一張 diagram。** 不共用任何 predicate 的兩張 diagram，永不合併。
- **共用同一個結果的鏈要塌縮**：十個 predicate 都通向同一個拒絕，就變成一個 node（標最外層的 guard），其餘列在那一行的 `notes`，並說明已經塌縮過。
- **沒有 node 上限。** 「必須拆」的訊號是讀者無法用看的回答「什麼觸發 `B07`」，而那個訊號遠早於任何數字出現。
- **一張 diagram 需要超過一個螢幕的目錄，就代表有嵌套的 package root**；細節屬於子 file，不屬於父層 diagram 的第二個螢幕。

## 壞 diagram 怎麼壞

結構條件是必要而不充分，而它們與「render 得出來」之間的落差，就是 mermaid 的詞法規則。

- **一個孤立的 `)` 對每一項結構檢查都隱形**，然而 fence 對、開頭對、id 對、每一行都有 terminal，mermaid 仍然拒絕它。
- **只有 render 看得見詞法錯誤**，所以 lint 與 render 是不同強度的證據。
- **render 失敗先在 label 修，其次在 id 修**，因為原因幾乎總是一個引號或一個括號。

```
npx -y @mermaid-js/mermaid-cli -i AGENTS.md -o /tmp/agents-render.svg
```

## 十個 template

下面每一個區塊，都在寫進來之前用 `mermaid-cli` 12.2.0（mermaid v12.2）render 過；render 不了的 template 不在這份 file 裡。

### §1 選擇路徑（預設 shape）

每一個 entry point 一張：call → predicate（`path:line`）→ branch，而每一條 edge 標它的結果。例子見上一節。

### §2 跨角色的 call 鏈

當 branch 是由「誰在說話」決定的時候用，顯示 request → 驗證 → 派工 → worker，並讓被跳過的那一步看得見。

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

當行為取決於目前的 state 時用，而每一個 branch 配一條走到它的 transition。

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

### §4 Type 結構

當 branch 是 enum 的變體或 trait 的 impl 時，type 樹**就是** branch 清單，每一個變體一行。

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

當 branch 是關於存下來的 state 的形狀時用：哪一列、什麼基數、哪一個可以為空。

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

### §6 需求追溯

它把清單升一層：哪一個 branch 服務哪一條需求，而哪一個檢查回答它。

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

當 branch 跨越所有權的邊界時用：誰決定，而交接在哪裡。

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

### §8 Service 拓撲

它顯示一個 service 單元的範圍：跟誰講話，以及往哪個方向。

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

### §9 分層結構

它陳述一條關於方向的規則：誰可以 import 誰。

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

### §10 清單 mindmap

它顯示單元裡嵌套的 package root：由什麼組成，以及子層從哪裡開始。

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

| 級別 | 型別 | 用在哪 |
| --- | --- | --- |
| 穩定（GitHub、GitLab、VS Code 與多數檢視器都 render） | `flowchart`、`sequenceDiagram`、`classDiagram`、`stateDiagram-v2`、`erDiagram`、`gantt`、`pie`、`journey`、`gitGraph`、`requirementDiagram`、`timeline`、`mindmap`、`quadrantChart` | 任何要與 code 一起 commit 的東西 |
| beta（語法會動，舊 renderer 會拒絕） | `block-beta`、`architecture-beta`、`packet-beta`、`radar-beta`、`kanban`、`swimlane-beta`、`treeView-beta`、`xychart-beta`、`sankey-beta`、`C4Context` | 本機文件，或者已知 renderer 版本的時候 |

renderer 的版本可以在 Markdown 裡查：一個內容為 `info` 的 fence 區塊會印出它在用的 mermaid 版本，而那就是決定 beta 語法能不能跟著 code commit 的事實。

## 會咬人的語法

| 症狀 | 原因 | 正確寫法 |
| --- | --- | --- |
| `radar` 直接失敗 | type 名與 value 的語法都不對 | `radar-beta`，軸寫 `axis a["Label"], b["Label"]`，value 寫 `curve c["Name"]{1,2,3}` |
| `swimlanes` 失敗 | 沒有 `lane` 這個 keyword | `swimlane-beta LR`，每一條 lane 一個 `subgraph {lane} … end` |
| `architecture-beta` 的 node 錯誤 | 缺 icon type 或缺 group 歸屬 | `service gw(server)[Gateway] in api`；edge 要帶把手：`gw:R --> L:q` |
| `requirementDiagram` 的箭頭錯誤 | 動詞必須在破折號之間 | `b01_streaming - satisfies -> req_f_001` |
| label 被截或 parse error | label 裡有未加引號的 `( ) [ ] { } : \|` | 整句加引號：`B01["B01 400 (too_large)"]`；`<br/>` 在引號內有效 |
| diagram 寬到讀不了 | 一個方向放太多 node | 按 entry point 拆，或者把 `TD` 與 `LR` 互換 |

## Render

```bash
npx -y @mermaid-js/mermaid-cli -i block.mmd -o block.svg          # 文件
npx -y @mermaid-js/mermaid-cli -i block.mmd -o block.png -b white # 聊天、投影片
```

render 出來的圖，是「這張 diagram 沒問題」唯一算證據的形式；render 失敗的區塊是未 render，不是 lint 通過。
