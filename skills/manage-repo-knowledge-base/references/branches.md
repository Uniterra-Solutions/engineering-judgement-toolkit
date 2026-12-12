# 分支：什麼算、怎麼找、怎麼寫

一個分支清單的價值全在**觸發可不可判定**：另一個 agent 能不能不執行程式就預測它。這份檔案講五秒濾網、普查順序、grep 速查、什麼算一行、八種分支、七個欄位、以及機器掃描能與不能決定什麼。

## 五秒濾網

任何候選條件，先問三句：兩種結果是什麼？呼叫者看得出哪一種嗎？它是不是只決定呼叫者看不到的事？**五秒內答不出來就排除。**

- **叫不出兩種結果的，不是分支。**
- **回應、欄位、副作用（寫、送、發、刪）、磁碟上的檔案、指標、失敗模式**——其中之一才是可觀察的差異。
- **快取查詢決定延遲而不是輸出**，即使它改變等多久，也排除。
- **每一次排除要留一句理由**：有名字的排除清單，才是「這裡沒有分支」與「沒有人看過」的分別。

## 普查順序

由廣到窄，每一趟在「下一個檔案不再增加行」時停下。

| 趟次 | 找什麼 | 通常在哪 |
| --- | --- | --- |
| 1 | **入口點**——呼叫者能發出的呼叫 | `main`、路由註冊、匯出的 handler、CLI parser、訊息消費者 |
| 2 | **選擇面**——決定走哪條的列舉、設定結構或路由表 | 型別定義、`config`／`settings` 模組、router 模組 |
| 3 | **決策點**——讀那個面的地方 | 入口點能到達的檔案，不是整個目錄 |
| 4 | **守門**——大小、配額、認證、功能開關 | middleware、`limits`／`policy` 模組、建置設定 |
| 5 | **失敗**——哪一個錯誤類別給哪一個回應 | 錯誤列舉、回應轉換 |

- **第 2 趟與第 5 趟讓普查變快，也是最常被跳過的兩趟**：列舉的變體清單就是分支清單；錯誤列舉在公開路徑上的變體，就是拒絕的那些行。
- **先讀這兩個檔案，第 3 趟就從「發現」變成「驗證」。**

## grep 速查

樣式只找候選，五秒濾網才決定誰成為一行。`rg` 是 ripgrep，在大樹上比 `grep -rn` 快。

| 生態 | 入口點 | 決策點 | 設定 |
| --- | --- | --- | --- |
| Rust | `rg -n 'fn main\|#\[tokio::main\]\|pub (async )?fn (new\|run\|handle\|serve)'` | `rg -n '\bmatch\b\|\bif\b\|\belse if\b'`，加 `rg -n '#\[cfg'` | `rg -n 'env::var\|Config::default\|serde\(default'` |
| TypeScript | `rg -n 'export default\|export (async )?function\|\.(get\|post\|put\|delete)\(.*=>'` | `rg -n '\bswitch\b\|\bcase \|!==\?\?\|\|\|'` | `rg -n 'process\.env\|import\.meta\.env\|z\.object'` |
| Python | `rg -n '^def (main\|run\|handle)\|@app\.(get\|post)\|@router\.'` | `rg -n '^\s*(if\|elif\|match) '` | `rg -n 'os\.environ\|getenv\|BaseSettings\|load_config'` |
| Go | `rg -n 'func main\|HandleFunc\|http\.Handle\|\.(GET\|POST)\('` | `rg -n '\bswitch\b\|\bcase \|if err != nil'` | `rg -n 'os\.Getenv\|flag\.\|viper\.'` |
| Java／Kotlin | `rg -n '@(Get\|Post)Mapping\|public static void main\|@RestController'` | `rg -n '\bswitch\b\|\bwhen \|if \('` | `rg -n '@Value\|getProperty\|@ConfigurationProperties'` |

**config key 是第二趟的窄化工具**，因為 default 是觸發的一半：

```
rg -n 'MAX_BODY|max_body' src/            # 常數定義在哪、讀在哪
rg -n 'streaming' -g '!target' -g '!node_modules'
```

- **先 `rg -c` 再讀**：十個命中是一次閱讀，四百個命中是濾網問題。
- **型別定義承載大部分分支結構**：`Mode`、`Config`、`*Error`、路由表，先於使用它們的檔案。

## 什麼算一個業務分支

**呼叫者能說出它走了哪一邊**，才值得一行。

- **呼叫者是程式庫的 import 者、服務的 client、CLI 的終端使用者**；改內部而呼叫者看不出來的重構，是隱形的。
- **兩種結果要叫得出名字。**
- **差異是回應內容或狀態碼、欄位、副作用、磁碟上的檔案、指標、失敗模式**；都沒有的是實作。
- **日誌等級、內部快取命中、防禦性 assert、迴圈的結束檢查、公開面不可能觸發的空值檢查**，只花讀者注意力，回報零。
- **公開路徑上 `match`／`switch`／`elif` 的每一支，要嘛一行，要嘛一條具名的排除。**

## 八種分支與它們的觸發證據

| 種類 | 由什麼選出 | 要引用的觸發證據 |
| --- | --- | --- |
| **dispatch** | 請求的形狀路由到不同 handler（`match req.kind`、路由表、協定行） | match 的那一支或路由條目，加上使它可達的型別 |
| **mode／config** | flag、環境變數、config key，未設時有 default | 讀 key 的那行、它的 default、它被驗證的地方 |
| **資料形狀** | payload 大小、選填欄位在不在、空與非空、基數 | 謂詞，以及允許那一種情況的型別不變量 |
| **政策／上限** | 配額、速率、最大深度、逾時、重試次數 | 常數、它的單位、邊界上走的那一支 |
| **錯誤／重試** | 依賴呼叫的失敗類別、退避、斷路器狀態 | 被匹配的錯誤型別，不是訊息字串 |
| **狀態機** | 轉移前的狀態（idle → running → failed） | 狀態列舉的變體與守門謂詞 |
| **環境** | 平台、功能建置、target、儲存後端 | `cfg`／`sys.platform`／build tag 的謂詞，以及另一邊做什麼 |
| **協定／版本** | 線格式版本、API 版本、能力協商 | 版本比較與相容行為 |

一種都不符合的條件，通常就是該被排除的那一個。

## 行的七個欄位

| id | 分支 | 行為（可觀察） | 觸發（引用） | site | 例子 | notes |
| --- | --- | --- | --- | --- | --- | --- |
| `B01` | streaming 回應 | body 增量送達，`Transfer-Encoding: chunked` | `req.mode == Mode::Stream`，default `Mode::Batch`（`config.toml:12`） | `src/handlers.rs:88` | `POST /v1/jobs {"mode":"stream"}` | cross: `core` 擁有 mode 解析 |
| `B02` | batch 回應 | 完成後一個 JSON body、`200` | `req.mode != Mode::Stream` | `src/handlers.rs:104` | `POST /v1/jobs {}` | 這是 default 路徑 |
| `B03` | 拒絕 payload | `400` + `{"error":"too_large"}` | `body.len() > MAX_BODY`（`limits.rs:9`，8 MiB） | `src/handlers.rs:61` | 9 MiB body | 邊界就是分支 |

- **`id` 在檔案內穩定，並與選擇路徑圖共用**，於是讀者可以表 → 圖 → 表。
- **`行為` 是一句話說出呼叫者看到什麼**，不是「呼叫 `stream_response()`」。
- **`觸發` 是逐字引用的謂詞，加上它依賴的每一個 config key 與 default**；兩個都必須成立的謂詞用 `and` 串起來，在圖上畫成兩個節點。
- **`site` 是謂詞本身的 `path:line`**，不是函數的。
- **`例子` 是一個具體輸入或狀態**；作者說不出例子的行，是猜的。
- **`notes`**：謂詞讀了別的成員擁有的狀態時寫 `cross: {member}`；沒有任何輸入能走到時寫 `unreachable`；觸發解析不出來時寫 `unknown`，並列出試過的搜尋。
- **共用同一個 config key 的分支在表裡相鄰**，於是她們的優先序讀成一塊。

## 讓觸發可判定

- **謂詞逐字引用，並帶 `path:line`。** 程式是權威，散文是索引。
- **參與的設定要寫出 default 與它被讀的地方**，因為大多數「它為什麼那樣做」都是沒人知道的 default。
- **兩個分支重疊時寫出優先序**：「即使 `batch=true`，stream 仍然勝出」只有在兩個謂詞一起讀時才看得見。
- **default 路徑是最重要的一行**：每個入口點都有一支「什麼都不匹配」時走到的分支，那是沒有人記錄、而所有人都依賴的分支。
- **default 要照它實際的行為寫**：「以 400 拒絕」與「把輸入當成第一個列舉變體」都是行，而第二種會吃掉一個下午。
- **一個入口點沒有行、或沒有它的 default 行，就是沒有被記錄。**

## 邊界

- **跨成員的分支寫 `cross: {member}`，不複製**：擁有那個值的成員擁有那一行，兩份副本會漂移，然後在同一次 review 裡互相矛盾。
- **實作在目錄之下的分支，在邊界上記錄**成 `delegates to {package_root}` 加呼叫點，裡面發生什麼由子層記錄。
- **走不到的分支**（建置永遠不設的功能開關、被前面那一支遮蔽的 arm）標 `unreachable`，是移除候選。
- **今天沒有人走到的分支**（合法但沒人設定的模式）仍是一行，`例子` 說明什麼情況會走到。
- **公開的程式庫介面即使本地沒有呼叫者，也是分支**：一個寫著「key 不存在時回傳 `None`」的匯出函數，呼叫者在外面的專案裡。

## 機器掃描

Rust 與 TypeScript 有一支機器掃描，它給的是**下界**，不是清單。

```
python3 scripts/branch_map_rust.py <unit-path> | --member NAME [--root DIR]
python3 scripts/branch_map_ts.py   <unit-path> | --member NAME [--root DIR]
        [--select GLOB] [--json] [--include-tests] [--max-files N]
        [--max-branches N] [--allow-parse-errors]
```

- **語法解析器要裝在跑腳本的那個解譯器裡**：`python3 -m pip install tree_sitter tree_sitter_rust tree_sitter_typescript`。機器上有多個解譯器時，`python3` 可能解析到沒有 parser 的那一個，腳本會以 **2** 結束，而不是給出較小的表。
- **沒有降級模式**：默默回傳較少分支的解析，是一個不可能失敗的閘門。
- **表格是三樣東西**：carrier（型別能合法持有的值，附 closure 標籤）、分支（引用謂詞、它讀什麼、寫什麼、回傳什麼）、limits（看不穿的東西：未展開的巨集、`dyn`／泛型分派、`any`、計算分派、parse error）。
- **機器決定哪些 site 存在、每個謂詞讀什麼；清單決定哪些 site 呼叫者看得見、該叫什麼行為。** 把表格貼進 `AGENTS.md` 是缺陷：那裡的一行必須說出一個行為，而機器叫不出行為。
- **purity 是承重的欄位**：

| 情況 | 意思 | 能從它寫出什麼 |
| --- | --- | --- |
| `pure` | 謂詞只讀參數，與函式自己賦值的區域變數 | 「當 `<謂詞>`，呼叫者看到 `<效果>`」——觸發是關於輸入的陳述 |
| `state:` | 謂詞讀 `self.*`／`this.*` | 觸發是關於接收者狀態的陳述；要說出是哪個欄位，以及那個狀態在別處設定 |
| `impure` | 謂詞讀呼叫之外的東西——別的模組、設定、時鐘、不在純清單上的被呼叫者、閉包捕捉的區域變數 | 從這份檔案答不出來：寫 `trigger: partial`，指名缺少的擁有者 |

- **只有「`pure` 且沒有 `state:`」的行，「在什麼輸入下」才有完整答案。** 把 impure 的謂詞講成由輸入決定，正是這個欄位要防的錯。
- **closure 標籤說狀態清單有多完整**：

| 標籤 | carrier | 完整程度 |
| --- | --- | --- |
| `closed` | `bool`、無 `#[non_exhaustive]` 的列舉、字面量 union、可辨識 union、`Option`／`Result` | 就是全集；`bool` 是 `{true,false}` |
| `declared` | 字串常數區塊、TS `enum`、型別別名 | 有人把值寫下來，沒有東西保證這是全部 |
| `open` | `String`／`&str`／`number`／`any`／`Vec` | 從原始碼列舉不出來；合法集合是 schema 或資料字典的問題 |
| `partitioned` | 與字面量比較的數值 | 狀態不是集合而是區間邊界，門檻是 carrier |
| `product` | struct／interface | 狀態是欄位的乘積，所以列舉欄位，永不列舉乘積 |
| `registered` | trait object、多實作的 interface | 集合是這個單元註冊了什麼 |

- **TS 的 union 在型別層是 `closed`、在執行期被抹除**，所以那裡的 closed 只在「每個寫入者都守型別」時成立。
- **把 `declared` 當 `closed` 讀，會給地圖一個看起來權威、一個錯字就能推翻的集合。**
- **資料驅動的路由**（政策表、路由表、DI 註冊、存在資料裡的狀態機）**沒有 `if` 可找**：這種 repo 掃起來很稀疏，而那份稀疏是資訊，不是「分支很少」的許可。
- **`#[cfg]` 的替代分支照原樣讀**，互斥的兩支會並排出現。
- **每個媒介各算覆蓋**，永不是「所有分支」；完整性的宣稱要說出它列舉了哪些媒介、哪些被宣告在範圍外。

| exit code | 意思 |
| --- | --- |
| `0` | 解析成功，表格覆蓋解析器看得到的部分 |
| `2` | 跑腳本的解譯器缺 `tree_sitter` 或語法 |
| `3` | 找不到單元或指名的成員 |
| `4` | parse error，樹不完整，表格在 `--allow-parse-errors` 顯示解析結果之前不算證據 |

## 反模式

- **線性閱讀**：從第一個檔案頂端讀到最後一個檔案底部，散掉真正重要的路徑，並且最後才讀到定義行為的檔案（型別、設定、路由）。
- **數 `if`**：`rg -c '\bif\b'` 給的數字既不是分支數，也不是剩下的工作量。
- **記錄框架**：「Axum 把請求交給 handler」對每個 Axum app 都成立，對下一個 agent 什麼都沒說；普查從框架結束的地方開始。
- **把測試當規格**：測試是意圖的證據，程式是權威；斷言著程式已不做的事的測試，是一個發現，不是一行。
- **追每個錯誤路徑**：一個把 `DatabaseError` 往上傳的 `?` 是一行（「依賴失敗 → 500」），不是每個呼叫點一行。
- **讀完整個依賴樹**：別成員擁有的分支是一條 `cross:` 註記。
- **停在第一張看起來合理的表**：第一張表永遠缺 default 路徑——什麼都不匹配時走到的那一支。
- **填充表格**：讀了但不改變呼叫者所見的 config 欄位，排除，不要硬塞成一行。

逐字引用謂詞的表，勝過行數多一倍的表。
