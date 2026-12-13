# 標 intent：一行什麼時候值得留

表格由 script 寫，而**唯一需要判斷的 field 是「行為（可觀察）」**。這份 file 講三件事：什麼算可觀察、什麼是假 branch，以及八種 branch 該怎麼命名與舉例；purity 的三個 value 則決定你能講到多確定。

## 什麼算可觀察

只有當 caller 能說出它走了哪一邊，這一行才值得留。差異是下面六種之一：

| 差異 | 例 |
| --- | --- |
| response 內容或 status code | `400 {"error":"too_large"}` 對 `200` |
| field | `chunked: true` 對沒有這個 field |
| side effect | 寫入、送出、發佈、刪除 |
| disk 上的 file | 產出、不產出、覆蓋 |
| metric | 計數、延遲分佈 |
| failure mode | 終態失敗、可 retry 的失敗 |

**caller 是誰**：library 的 import 者、service 的 client，以及 CLI 的終端使用者。內部 refactor 如果 caller 看不出來，那就是隱形的。

## 什麼是假 branch

下面這些條件留下的行，`--prune` 會刪掉；不是因為它們不存在於 code 裡，而是因為它們不改變 caller 看到什麼：

- log level 與 debug output。
- 內部 cache 命中與否。它改變延遲，不改變 output；如果延遲本身是 SLO 的一部分，那要另寫一行專門講延遲。
- 防禦性的 `assert`，以及不可能發生的 branch。
- 公開面上不可能觸發的 null check。
- 只決定「呼叫哪一個內部 helper」的條件。
- 兩個變體行為完全相同，只是寫法不同。

**卡住時的問法**：caller 能不能指出兩次執行的差別？指不出來，就是假 branch。

## 八種 branch：命名與舉例

填「branch」與「例子」的時候，先認出它是哪一種，措辭就會穩。

| 種類 | 由什麼選出 | 例子怎麼寫 |
| --- | --- | --- |
| dispatch | request 的形狀被路由到不同的 handler | 一個具體 request：`POST /v1/jobs {"mode":"stream"}` |
| mode 或 config | flag、environment variable、config key（未設時有 default） | 設定值與未設值各一個 |
| data 形狀 | payload 大小、選填 field 在不在、空與非空 | 邊界那個 input：9 MiB 的 body |
| policy 或上限 | quota、速率、最大深度、timeout、retry 次數 | 剛好到上限，以及剛好超過 |
| error 或 retry | dependency 呼叫的失敗類別、backoff | 一次 timeout、一次 500 |
| state machine | 轉移之前的 state | 一個處於 `Retrying` 的任務 |
| 環境 | 平台、feature build、target、storage backend | 另一邊的 build 設定 |
| protocol 或 version | wire format 版本、API 版本、能力協商 | 舊版本 client 的一次 request |

**每一行都要有例子。** 說不出例子的行通常就是假 branch，因為你指不出什麼 input 會走到它。

## 三個 purity value，決定你能講到多確定

script 在 `notes` 寫一個 value，而它限制的是這一行**能斷言到什麼程度**，不是這一行的好壞。

| value | 意思 | 你該怎麼寫 |
| --- | --- | --- |
| `pure` | 觸發只讀 parameter 與它自己賦值的區域 variable | 「當 `<predicate>`，caller 看到 `<效果>`」，這樣就完整 |
| `state` | 觸發讀 `self.*` 或 `this.*` | 要說出是哪一個 field，以及那個 state 在別處被設定 |
| `impure` | 觸發讀 call 之外的東西：configuration、clock、別的 module，或 closure 捕捉的 variable | 觸發回答不完，所以 `notes` 要補 `partial: <缺的擁有者>`，不要寫得像由 input 決定 |

**把 `impure` 寫成「當 X 就 Y」，是這份表格最常見的謊**，因為它讀起來像證據，於是真的被拿去用。

## Default 行

每一個入口點都有一支「什麼都不匹配」時走到的 branch，而那一支是沒有人記錄、但所有人都依賴的。

它的行為要照實寫：「以 400 拒絕」與「把 input 當成第一個變體、靜默接受」都是答案，而第二種會吃掉讀者一個下午。

## `notes` 可以放什麼

`notes` 由 script 起頭寫 purity，而你可以補這些：

- `cross: {member}`：這條 branch 讀的是別的 member 擁有的 state，所以那一行屬於那個 member。
- `unreachable`：沒有任何 input 能走到，所以這是移除的候選，不是文件。
- `partial: {擁有者}`：`impure` 的行所缺的那一塊。
- `contradicts: {引用的規則}`：人手寫的規則與這一行衝突。**不要改人手寫的規則**，把衝突寫在這裡。

## 五種特別的情況

- **公開 interface 即使本地沒有 caller，也是 branch**：一個寫著「key 不存在時回傳 `None`」的 exported function，它的 caller 在外面的專案裡。
- **測試不進表格**，除非測試本身是交付物（那時用 `--include-tests`）。
- **同一行為的多個入口點各寫各的行**，不要合併，因為合併之後 diagram 上只剩一個 terminal，另一條路徑就消失了。
- **branch 多到表格讀不完**：按入口點拆目錄，產生 package root，而不要在同一張表裡硬塞。
- **掃描結果叫你失望時**：稀疏可能是真的（行為住在 data 裡），也可能是 `### limits` 指出的東西（`machine!` 以外的 macro、`dyn`、`any` 與 parse error）。先看 limits，再決定要不要人工補。`machine_tables` 是已展開的表數，而 `machine_payload_unexpanded` 是帶 payload 的子句，那種表每一個 payload value 一行，仍然要人工。
