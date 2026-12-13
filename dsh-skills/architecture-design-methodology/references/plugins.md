# plugins — 偶然複雜度；外部只透過任務 state machine 呼叫它

plugin 是承載**偶然複雜度**的地方，因為換掉它之後 problem statement 仍然成立。也正因為它會被換掉，它的內部形狀與它的呼叫方式必須被分開設計。

這裡有兩個技巧，一個對內，一個對外：

- 對內，業務判斷全部被寫成 pure function。
- 對外，以任務 state machine 宣告，而任何外部元件的 call 都經由它。

## 一、對內：業務判斷都是 pure function

plugin 裡真正含判斷的部分，例如該不該 retry、這個回應算成功還是失敗、這批 data 要切成幾段，全部被寫成 pure function，從 input 到 output，不碰 I/O。

I/O 則被留在外面那一小段：收 data、送 data 與等待都在那裡發生。這樣切開之後有三個結果：

- **可以被 exhaustive testing 覆蓋**：pure function 的 input 空間可以被列舉，或者被 property-based test 覆蓋；而混在 I/O 裡的判斷，只能靠模擬整個外部世界才測得到。
- **快**：沒有等待的判斷，跑幾萬次也只是幾萬次 function call。
- **可替換**：協定換了，要改的是外面負責收發的那一小段，而判斷不動。

## 二、對外：用任務 state machine 宣告

**data 本身沒有 state，有 state 的永遠是流程。** 被這一條所決定的，是 plugin 對外該交出什麼：不是一堆旗標，也不是一個「我做到哪了」的 field，而是一台**任務 state machine**（task machine），由它宣告這個任務本身有哪些 state、哪些 event 能推進它。

宣告之後，implementation 不必被外部 caller 認識，三件事就已經被知道：

- 這個任務現在在哪一個階段。
- 此刻還能發生什麼 event，以及不會發生什麼。
- 失敗是不是終態，以及能不能再試。

plugin 的對外 interface 因此是「一台機器」而不是「一組 function」，因為 function 所說得出來的只有「你可以叫我」，而機器所說得出來的才是「你叫我之後會經歷什麼」。

被 state machine 所宣告的是**流程 state**，不是內部 data。內部的中間 variable、cache 與 connection pool 都留在裡面，外部看不到也不需要看到，因為內部 state 一旦被外洩出去，implementation 就被寫進了 interface。

## 三、任何外部元件都透過任務 state machine 呼叫 plugin

這是消滅與外部複雜度耦合的關鍵。

偶然複雜度的 implementation 細節一定會變，例如協定改版、SDK 升版、error 碼重編、timeout 調整。任何**直接**接上這些細節的 caller，都會被綁在當前的 implementation 上，於是換一個 plugin 就要改 caller；而那一改，本質複雜度的那一側就被偶然複雜度所污染，而這正是分層要防的事。

改成透過任務 state machine 呼叫之後，耦合被削到只剩 declaration：

- event 由 caller 送出，而**state 與結果分類**由 caller 收到，也就是成功、可 retry 的失敗、不可 retry 的失敗，或不可判定。
- 不用被知道、也不需要被知道的是：用的是哪個 SDK、內部 retry 幾次、timeout 設多少。
- 換 plugin 的時候 declaration 不變，所以 caller 一個字都不動。

由此有三條推論，每一條都可以拿來檢查現存的 code：

- **plugin 的 type 不得被 component 命名**，component 只讀 host 傳進來的 value。
- **host 只做 wiring**：兩邊由它接起來，value 由它傳過去，而 plugin 的內部 function 不由它直接 call。
- **plugin 之間不得互相 call**，需要組合的時候由 component 編排。

## 判斷標準：三個可以檢查的問題

1. **換掉它之後，problem statement 是否仍然成立？** 如果不成立，它就是業務規則，屬於 component。
2. **它的判斷是不是都在 pure function 裡？** 如果有判斷埋在 I/O 與等待之間，就把它拆開：判斷抽成 pure function，I/O 只留下收發。
3. **外部有沒有任何一處直接 call 它的具體 function，或者命名它的 type？** 如果有，耦合就沒有消滅，只是換了一個位置。

## 不屬於這裡（以及它該去哪裡）

| 東西 | 它該在哪 |
| --- | --- |
| 業務規則與政策 | components |
| 跨 implementation 的編排（先 A 後 B） | components |
| 共用 data 的寫入 | host |
| 另一個 plugin 的行為 | 不可依賴；需要組合時由 component 編排 |
| 時序決策（多久 retry、何時放棄） | 可以是 plugin 的內部，但必須回報成結果分類，不得把時間洩漏給上層 |
| 只用在這個 plugin 的輔助 type | 這個 plugin 的私有 declaration，不進共用 type |

## 失敗模式

| 症狀 | 怎麼看出來 | 修法 |
| --- | --- | --- |
| 判斷埋在 I/O 裡 | 測試要起真服務、要等 timeout，才測得到「該不該 retry」 | 判斷抽成 pure function，I/O 只負責收發 |
| 任務 state machine 只是形式 | 對外只有一個 `run()`，沒有宣告 state，而進度只好被 caller 自己猜 | 宣告 state 與 event；進度是宣告出來的，不是猜出來的 |
| 內部 state 外洩 | interface 回傳內部的中間 variable 或 connection object | 只交出 state、event 與結果分類 |
| 外部直接接上 implementation | plugin 的 type 被 component 或 host 命名、內部 function 被 call | 改走任務 state machine；type 在邊界轉換掉 |
| plugin 爆炸 | 每個小差異一個 plugin，而 interface 幾乎相同 | 按**變化的原因**分，不按 implementation 分 |
| 空洞 plugin | 整個file只有一個轉發 function | 併回 component，或直接用上游套件 |
| 假的可替換 | interface 存在，但只有一個 implementation 而且永遠不會換 | 刪掉 interface；多一層邊界要付 declaration 與傳 value 的成本 |
| 互相 call | 一個 plugin 依賴另一個 plugin | 拆開，由 component 編排 |
| SDK type 洩漏 | 上層的簽名出現第三方 type | 在邊界轉換；上層只認自己定義的 input 與結果 |
| 時間洩漏 | timeout 或 backoff 被上層自己算，只為了等它 | plugin 回報結果分類，而等待是它的內部 |

## 怎麼測這一層

- **pure function 的 exhaustive testing**：判斷被抽出來之後，用 exhaustive testing 或 property-based test 覆蓋它的 input 空間。這是這一層最有價值的一批測試，因為它們快、穩，而且不需要外部世界。
- **contract test**：同一組 event 與期望的 state 轉移、結果分類，對每一個 plugin 都跑一次；換 implementation 的時候契約不動。
- **record and replay**：把一次真實的互動錄下來，包括 request 與 response，重放的時候就不需要外部系統；這是這一層的 oracle，也就是被錄下來的那個真實案例。
- **失敗注入**：timeout、拒絕、error 格式、部分成功各跑一次，因為 error 路徑比成功路徑更需要證據。
- **可控 clock**：所有與時間有關的行為都用可以控制的 clock 來測，不用真的等。

## 對帳清單（agent 可以自己執行）

- 列出 plugin 裡的每一段判斷，標出沒有被寫成 pure function 的那些。
- 列出對外 interface，檢查它有沒有宣告 state 與 event，並標出只有 `run()` 的。
- 搜尋外部（component、host）對 plugin type 與內部 function 的引用。
- 列出 plugin 的 dependency，標出指向另一個 plugin 或 host 的邊。
- 檢查上層的簽名是否出現第三方 type。
- 對每個 plugin 跑同一組 contract test，並記錄結果是否一致。
