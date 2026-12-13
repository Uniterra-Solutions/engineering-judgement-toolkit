# host — 全局 state 的持有者，也是唯一的外部調用者

host 是核心的外部調用者，它與 component、plugin 的交流都經由任務 state machine。它和 component 是同一種形狀，都是 pure function 加上宣告任務 state machine，差別在於**全局 state**由它持有，而局部 state 由 component 持有。

## 一、同一個形狀，不同的 state

| | component | host |
| --- | --- | --- |
| 持有 | 局部 state | 全局 state |
| 推進方式 | 一連串操作被 call，任務的結局被交出 | 被任務的結局推進 |
| 判斷什麼 | 業務政策（局部）：這一次 request 允不允許 | 業務政策（全局）：哪一個任務可以啟動、能不能並行、什麼時候結束 |
| 不判斷什麼 | 世界演進到哪一步 | 任務內部走到哪一步 |

判斷仍然只存在於它的 state machine 表裡，而不存在於 code 的條件 branch 裡。所以「host 的業務判斷是零」指的是表外沒有判斷，而不是表裡沒有判斷。

## 二、只經由任務 state machine 交流

component 的內部 function 不由 host 直接 call，plugin 的 implementation 也不由它 call，因為那是 component 的工作。host 只把機器接起來：event 由它送出，然後結局與結果分類由它收到。

## 三、同一個形狀，兩個方向：component 推動局部，host 被動推進全局

component 的機器所交出的結局，就是 host 的 event。因此一個任務內部做到哪一步，不需要由 host 判斷，因為那一步是 component state machine 裡的某一個 cell，不是 host 該猜的事。

兩者的差別只在方向：局部由 component 取用下層的答案來推進，全局由 host 取用任務的結局來推進。兩者都不預測，都只讀。

## 四、它是「當下」的唯一進口

有 state 的永遠是流程，而全局的「當下」，包括時間戳、隨機種子、request 識別碼與外部 input，只能有一個來源。那個來源就是 host：value 由它讀一次、產生，然後傳進去。

這樣做會同時成立兩件事：

- **pure function 保持純**：時間是 parameter，而不是被 function 自己去讀的環境。
- **只有一個真相**：如果三個 module 各自讀 clock，同一次操作就會有三個「當下」，而它們的排序不可重現。

## 五、另外三件只屬於這裡的事

- **組裝**：哪一個 component 用哪一台 plugin 機器，由這裡決定，value 也由這裡傳進去；這是唯一同時認識兩邊的位置。
- **lifecycle**：啟動、就緒與關閉的順序，而失敗時要按相反的順序收乾淨。
- **共用 data 的寫入**：host 是唯一合法的寫入者。

scheduling 與時序，也就是定時、retry 節奏與 backpressure，也在這一層，但**必須在業務 state machine 之外**，下一節會說明為什麼。

## 判斷標準：四個可以檢查的問題

1. **有沒有直接 call pure function，也就是跳過任務？** 如果有，分離就破了。
2. **state machine 裡有沒有時間？** 如果出現 timeout、retry 中、backoff 中這類 state，state set 就變成時間的函數，不再可以列舉，而 bounded exhaustive 當場失效。
3. **code 裡有沒有業務條件 branch？** 把 host 的每一個 `if` 列出來，逐條問「這是 wiring，還是規則」；如果是規則，就要搬回 component 的表裡。
4. **有沒有命名具體的業務 type，或者替下層判斷進度？** 它應該只搬運與推進，而局部不由它判斷。

## 不屬於這裡（以及它該去哪裡）

| 東西 | 它該在哪 |
| --- | --- |
| 局部業務規則、state set | components |
| 外部系統的細節與 SDK type | plugins |
| cache 與第二份真相 | 不該存在；需要加速就重建 |
| 任務內部的進度判斷 | component 的 state machine；host 只讀結局 |
| 行為的分類（哪些情況走哪條路） | 對應那台機器的表 |
| 讀 clock、取隨機 | 由 host 產生後傳入；implementation 細節在 plugins |

## 失敗模式

| 症狀 | 怎麼看出來 | 修法 |
| --- | --- | --- |
| 替下層判斷進度 | 出現「它應該做完了」「大概到第二步了」這類條件 | 刪掉，等它交出結局 |
| 順手做決定 | 出現「如果金額小於⋯⋯就跳過」 | 搬進 component 的表；host 只查表 |
| scheduling state 入 state machine | state set 出現等待、retry 中、backoff 中 | scheduling 留在 state machine 外；表只表達業務階段 |
| configuration 變成第二份 code | 同一份 code 因為 configuration 而走完全不同的決策 | configuration 只能選 implementation 與 parameter；決策結構必須在 code 裡 |
| 跳過任務 call 操作 | host 直接 call pure function | 一律經由任務，因為任務是唯一能推進 state 的入口 |
| 下層自己讀 clock | 某個 component 或 plugin 內部 call「現在時間」 | 改成由 host 傳入；host 是「當下」的唯一進口 |
| 在 host 寫 cache | host 為了效能自己存一份 | 那是第二個寫入者；用 plugin 的內部 cache，或者重建 |
| 關閉順序錯 | 停止時資源洩漏，或 data 只寫了一半 | lifecycle 要有明確的反向順序，失敗路徑也要跑 |

## 怎麼測這一層

host 測的是**推進與 wiring**，而不是局部業務：

- **用 test double 替換所有下層，而且 test double 是機器而不是 function**：結局要能按任意順序被 test double 交出，包括成功、失敗、不可判定與延遲，於是「被動推進全局 state」這件事本身就可以被 exhaustive testing 覆蓋；這是這一層最重要的測試形狀。
- **傳遞**：記錄哪一個 event 被送到哪一台機器、順序是什麼、傳了什麼 value。
- **lifecycle**：啟動失敗、啟動中斷與關閉清理的順序各跑一次，而 oracle 是順序與完整性，不是 output value。
- **不該有的 assertion**：如果 host 的測試需要 assertion 局部業務的結果，那就代表規則漏在 host 裡了。

## 對帳清單（agent 可以自己執行）

- 列出 host 的 dependency，標出任何指向 pure function 的 module 的邊。
- 列出 host 的 state set，標出任何與時間相關的 state。
- 列出 host 的所有條件 branch，逐條分類為 wiring 或規則。
- 搜尋「進度」性質的判斷，例如應該、大概、差不多，逐條刪除。
- 搜尋下層對 clock 與隨機的 call，確認只有 host 在讀。
- 列出所有寫入共用 data 的位置，確認只有 host。
- 列出關閉時的清理步驟，確認它與啟動的順序相反。
