# 圖：什麼時候畫、畫成什麼

一張圖靠**回答表格答不了的問題**取得位置。形狀選錯不會報錯，只會默默丟掉資訊。這份檔案決定一個單元需不需要圖、哪種形狀答哪個問題、每種形狀顯示不了什麼、以及每張圖都要守的規則。

**預設形狀是每個入口點一張選擇路徑圖**；其他形狀要靠「回答流程圖答不了的問題」來取得位置。

## 哪種形狀答哪個問題

| 圖要回答的問題 | 形狀 | 模板 |
| --- | --- | --- |
| 這個輸入會走哪一支，什麼使它走 | 選擇路徑（`flowchart TD`） | §1 |
| 誰決定這件事，交接在哪 | 泳道 | §7 |
| 呼叫的順序是什麼，哪一步被跳過 | 時序 | §2 |
| 哪些狀態合法，什麼在它們之間移動 | 狀態 | §3 |
| 這個型別有哪些變體 | 類別（列舉、trait、實作） | §4 |
| 存下來的資料長什麼樣，哪一列勝出 | ER | §5 |
| 這一支服務哪條需求，什麼檢查它 | 需求 | §6 |
| 這個單元跟哪些服務講話 | 架構 | §8 |
| 哪一層可以 import 哪一層 | 分層區塊 | §9 |
| 這個單元由什麼組成，再往下的界在哪 | 心智圖 | §10 |

每個入口點兩張圖是實務上限——選擇路徑，加上最多一張結構圖（當這個單元的分支大多是型別分支）。第三張圖通常意味著兩個入口點被併進了一張畫。

## 什麼時候不要畫

一張圖若一對一地重述表格，沒有增加任何走法，就是噪音：維護成本加倍，兩者一漂移信任就減半。

- **一個分支是一行。** 一個 `if` 的流程圖，是一句話的圖。
- **清單就是表格。** 七個以上、沒有順序的兄弟項，是表格不是圖。
- **值的問題放表格。** 數字、數量、比例從節點得不到什麼。
- **一個事實不需要兩張圖。** 回答較貴那個問題的形狀勝出，其餘用連結。
- **顏色不是區分。** id 與標籤承載意義；只在顏色上成立的差別，在列印、深色模式、以及某些讀者那裡都會消失。

## 每種形狀顯示不了什麼

選錯形狀不會失敗，只會丟資訊。

| 形狀 | 顯示不了 | 改用 |
| --- | --- | --- |
| flowchart | 資料形狀、基數、儲存 | ER 或類別 |
| 時序 | 哪個謂詞決定了分支——它只顯示一則訊息發生過 | flowchart，或把謂詞當箭頭標籤 |
| 狀態 | 並發，或一個狀態兩個擁有者 | 泳道，加上表格裡的一條不變量 |
| 類別 | 執行期順序、設定 default | flowchart 或時序 |
| ER | 控制流、哪一支讀了那一列 | flowchart，並在觸發裡指名那一列 |
| 心智圖 | 謂詞、順序、任何有方向的東西 | flowchart |

## 每張圖都要守的規則

- **節點 id 來自分支表。** 標著 `B07` 的節點，是在宣稱 `B07` 那一行存在；讀者會比對兩個集合。
- **每條邊說出它為什麼被走。** 標籤是 `yes`、`no` 或那個值；沒有標籤的邊丟掉合取。
- **謂詞節點帶它的 `path:line`。** 圖是靠開檔案走出來的，沒有位置的節點把讀者送回搜尋。
- **節點是「呼叫者看得見的東西」或「選擇它的謂詞」。** 程式與函數名兩者都不是；貼進去的運算式會在沒有人重讀的圖裡過時。
- **方向每份檔案宣告一次。** `TD` 適合管線，`LR` 適合細長的鏈；宣告了就不要中途換。
- **與程式碼一起 commit 的圖用穩定型別**（見下面 portability 分級）。
- **渲染不了的區塊不是證據。** lint 通過不是渲染。

## 選擇路徑圖

每個入口點一張 `flowchart`，由上而下，除非鏈很細長。只有三種節點，沒有別的。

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
| 入口點 | 體育場節點 `(["..."])`，寫呼叫者發出的呼叫，不是函數名 |
| 謂詞 | 菱形 `{"..."}`，逐字謂詞，第二行放 `path:line`（用 `<br/>`） |
| 分支 | 矩形 `["B{k} {行為}"]`，id 與表格那一行完全一致 |
| 邊標籤 | 走這條邊的謂詞結果：`yes`、`no`，或那個值（`"mode=stream"`） |
| 方向 | `TD` 給管線、`LR` 給細長的鏈，一份檔案一個方向 |

節點 id 是 `E{k}`、`P{k}`、`B{k}`：沒有空白、沒有標點、不會被兩件事共用。標籤可以放任何文字，但**含 `(`、`)`、`[`、`]`、`{`、`}`、`"`、`:`、`|` 的標籤是最常見的壞法**——要嘛整句加引號（`B01["B01 reject (400)"]`），要嘛用 HTML 實體（`&lt;`、`&gt;`）。

圖必須滿足：

- **每一行表格恰好出現一次，作為終點。** 沒有終點的分支是沒有路徑的斷言；沒有對應行的終點是有證據的路徑。
- **每個終點都從某個入口點可達。** 不可達的終點，要嘛是表格裡的 `unreachable`（這是發現），要嘛是畫錯。
- **每條邊帶它的謂詞結果。** 標成「else」或沒有標籤的邊，丟掉圖唯一勝過表格的東西：合取。
- **每個謂詞節點帶 `path:line`。**
- **節點裡不放程式。** `P1{"mode == \"stream\""}` 可以；`P1{"let m = parse_mode(cfg)?; ..."}` 是貼上，會在沒有人重讀的圖裡過時。
- **id 形式正確且只宣告一次**：沒有 id 帶兩個標籤，沒有標籤帶兩個 id。
- **區塊以 `flowchart` 開頭並用 `mermaid` 圍籬。**

**讀回一條選擇路徑**：從入口點走到終點 `B0k` 的路徑，就是這一行的觸發——路上的每個謂詞照順序用 `and` 串起來，`yes` 保留謂詞、`no` 否定它。串出來的那句話不等於表格的 `trigger` 欄，就是兩者之一錯了；找出哪一個錯，正是兩個都寫的目的。**表格與圖是同一個斷言的兩種形狀。**

## 尺寸紀律

- **要捲動才看得完的圖，沒有人會走。** 拆法有兩個動作，先按入口點拆。
- **多入口點的檔案，每個入口點一張圖。** 不共用任何謂詞的兩張圖，永不合併。
- **共用同一個結果的鏈第二個塌縮**：十個謂詞都通向同一個拒絕，就變成一個節點（標最外層的守門），其餘列在那一行的 `notes`，並說明塌縮過。
- **沒有節點上限。** 「必須拆」的訊號是：讀者無法用看的回答「什麼觸發 `B07`」，那個訊號遠早於任何數字出現。
- **一張圖需要超過一個螢幕的目錄，就是有嵌套套件根。** 細節屬於子檔案，不屬於父層圖的第二個螢幕。

## 壞圖怎麼壞

結構條件是必要而不充分；它們與「渲染得出來」之間的落差，就是 mermaid 的詞法規則。

- **一個孤立的 `)` 對每個結構檢查都隱形。** 圍籬對、開頭對、id 對、每行都有終點，mermaid 仍然拒絕它。
- **只有渲染看得見詞法錯誤。** lint 與渲染是不同強度的證據。
- **渲染失敗先在標籤修，其次在 id 修**——原因幾乎總是一個引號或一個括號。

```
npx -y @mermaid-js/mermaid-cli -i AGENTS.md -o /tmp/agents-render.svg
```

## 十個模板

以下每個區塊都在寫進來之前用 `mermaid-cli` 12.2.0（mermaid v12.2）渲染過；渲染不了的模板不在這份檔案裡。

### §1 選擇路徑（預設形狀）

每個入口點一張：呼叫 → 謂詞（`path:line`）→ 分支，每條邊標它的結果。見上一節的例子。

### §2 跨角色呼叫鏈

當分支是由「誰在說話」決定時用，顯示 請求 → 驗證 → 派工 → worker，並讓被跳過的一步看得見。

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

### §3 狀態機

當行為取決於目前狀態時用，每個分支配一條走到它的轉移。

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

### §4 型別結構

當分支是列舉的變體或 trait 的實作時，型別樹**就是**分支清單：每個變體一行。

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

### §5 資料模型

當分支是關於存下來的狀態的形狀時用：哪一列、什麼基數、哪個可為空。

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

把清單升一層：哪個分支服務哪條需求，哪個檢查回答它。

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

### §7 泳道

當分支跨越所有權邊界時用：誰決定，交接在哪。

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

### §8 服務拓撲

顯示一個服務單元的範圍：跟誰講話、哪個方向。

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

陳述一條關於方向的規則：誰可以 import 誰。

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

### §10 清單心智圖

顯示單元的嵌套套件根：它由什麼組成、子層從哪裡開始。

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

## 可攜性

| 級別 | 型別 | 用在哪 |
| --- | --- | --- |
| 穩定（GitHub、GitLab、VS Code 與多數檢視器都渲染） | `flowchart`、`sequenceDiagram`、`classDiagram`、`stateDiagram-v2`、`erDiagram`、`gantt`、`pie`、`journey`、`gitGraph`、`requirementDiagram`、`timeline`、`mindmap`、`quadrantChart` | 與程式碼一起 commit 的任何東西 |
| beta（語法會動，舊渲染器拒絕） | `block-beta`、`architecture-beta`、`packet-beta`、`radar-beta`、`kanban`、`swimlane-beta`、`treeView-beta`、`xychart-beta`、`sankey-beta`、`C4Context` | 本機文件；或已知渲染器版本時 |

渲染器版本可以在 Markdown 裡查：一個內容為 `info` 的圍籬區塊會印出它在用的 mermaid 版本——那是決定 beta 語法能不能跟著程式碼 commit 的事實。

## 會咬人的語法

| 症狀 | 原因 | 正確寫法 |
| --- | --- | --- |
| `radar` 直接失敗 | 型別名與值的語法都不對 | `radar-beta`，軸寫 `axis a["Label"], b["Label"]`，值寫 `curve c["Name"]{1,2,3}` |
| `swimlanes` 失敗 | 沒有 `lane` 這個關鍵字 | `swimlane-beta LR`，每條泳道一個 `subgraph {lane} … end` |
| `architecture-beta` 節點錯誤 | 缺 icon 型別或缺 group 歸屬 | `service gw(server)[Gateway] in api`；邊要帶把手：`gw:R --> L:q` |
| `requirementDiagram` 箭頭錯誤 | 動詞必須在破折號之間 | `b01_streaming - satisfies -> req_f_001` |
| 標籤被截或 parse error | 標籤裡有未加引號的 `( ) [ ] { } : \|` | 整句加引號：`B01["B01 400 (too_large)"]`；`<br/>` 在引號內有效 |
| 圖寬到讀不了 | 一個方向太多節點 | 按入口點拆，或 `TD` ↔ `LR` 互換 |

## 渲染

```bash
npx -y @mermaid-js/mermaid-cli -i block.mmd -o block.svg          # 文件
npx -y @mermaid-js/mermaid-cli -i block.mmd -o block.png -b white # 聊天、投影片
```

渲染出來的圖，是「這張圖沒問題」唯一算證據的形式；渲染失敗的區塊是未渲染，不是 lint 通過。
