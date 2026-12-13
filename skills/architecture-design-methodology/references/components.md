# components — 本質複雜度；把別人的 state machine 塞進自己的

component 的內部形狀與 plugin 一樣，業務判斷都寫成 pure function，對外則以任務 state machine 宣告。差別在兩件事：**本質複雜度**由它承擔，而任何 implementation 的名字都不會出現在它裡面。

## 一、與 plugin 相同的部分

- 判斷被寫成 pure function，I/O 不在這裡。
- 對外以任務 state machine 宣告，讓「有哪些 state、哪些 event 能推進它」都被說清楚。

兩者的分別不在形狀，而在**換掉之後 problem statement 還成不成立**：成立的是 plugin，不成立的是 component。詳細的比較在 `references/plugins.md`。

## 二、核心技巧：表達通用的操作，讓外部把 plugin 的機器注入進來

plugin 不被 component 認識，因為 component 所宣告的是**通用的操作**：需要的是「能做某件事」的一台機器，而不是某個具體的 implementation。

所以它的任務 state machine 所接受的，其實是**另一台機器**：符合 declaration 的 plugin 任務 state machine，由外部 caller（host）注入，而 component 只讀那台機器所交出來的東西，也就是 state、event 與結果分類。

這一點與「plugin 不得被 component 命名」是同一件事的兩種說法：

- 反過來說，任何 implementation 的名字都不該出現在 component 的 declaration 裡。
- 正過來說，把 component 做成「接受一台機器」，於是沒有任何名字需要出現。

做好之後，換掉 plugin 時只要換掉被注入的那一台，而 component 一個字都不必改。這也是為什麼 dependency inversion 在這一層被反轉的不是 type，而是機器本身。

## 三、被動演進：不判斷世界走到哪，只取用別人的 output

這是一條更重要的技巧，也是它最容易被寫壞的地方。

**有 state 的永遠是流程，而流程由下層的機器持有。** 所以世界演進到哪一步，不由 component 自己判斷；它所接受的只有下層機器交出的答案，而那些答案被當成它自己的 event，於是被動地演進。

不這樣做的話，世界就會被 component 自己推測，於是長出這些東西：

- 「對方準備好了嗎」，而那其實是下層機器的某個 state，卻被 component 又判斷了一次。
- 「時間到了嗎」，而時間是 host 傳進來的 value，不是 component 自己去讀的。
- 「已經 retry 幾次了」，而 retry 是 plugin 的內部，卻被 component 自己記了一份。

自己判斷世界與被動演進的差別是可以算出來的：

| | 自己判斷世界 | 被動演進 |
| --- | --- | --- |
| 防禦性判斷 | 每個外部條件一條 | 零；條件就是下層的 state |
| branch 數量 | 世界 state 數 × 業務 state 數 | 業務 state 數 |
| 遺漏 | 只要漏掉一個世界 state 就出錯 | 世界 state 不由這裡列舉，無從漏 |
| 真相 | 兩份，而且會漂移 | 一份 |

**這一點最容易誤讀**：被動演進不是「不判斷」。業務上允不允許，仍然必須由 component 判斷，因為那是它的本質複雜度；而世界是否已經到了那一步，則不由它判斷。前者是政策，後者是事實，而事實由下層機器持有，政策由這裡持有。

## 判斷標準：三個可以檢查的問題

1. **換掉所有 plugin 之後，它的 state machine 要不要改？** 如果要改，就代表偶然複雜度被吸進來了；不改，才是本質複雜度。
2. **它的 input 是「一台機器」還是「某個 implementation」？** 具體的 client、具體的 SDK type 或具體的 function 被當成 input，都是沒有把機器當成 input。
3. **它有沒有自己判斷世界演進到哪一步？** 如果有，例如「還沒好」「時間到了」「應該是 retry 階段」，那就是下層的真實被重複了一次，會漂移也會漏。

## 不屬於這裡（以及它該去哪裡）

| 東西 | 它該在哪 |
| --- | --- |
| 網路、file、SDK type、協定細節 | plugins |
| timeout、retry、backoff、scheduling | plugin 的內部，或 host 的 scheduling；不得進這裡的 state machine |
| 組裝、選擇哪一個 implementation | host，它負責把機器注入進來 |
| 其他 component 的行為 | 不可依賴；只可依賴它的 record type，而且 dependency 圖不得成環 |
| 只被一個 plugin 需要的轉換 | 那個 plugin |
| 世界 state 的列舉 | 持有那台機器的下層，不是這裡 |

## 失敗模式

| 症狀 | 怎麼看出來 | 修法 |
| --- | --- | --- |
| 直接注入 implementation | 具體的 client 被 constructor 收下，而測試要起真服務 | 改成收一台機器，由 host 傳入；測試塞 test double |
| 自己判斷世界 | 出現「還沒好」「還沒到」「應該是第幾次」這類條件 | 刪掉，改用下層機器所交出的 state |
| 兩台機器合成一台 | plugin 的 state set 被抄進自己的 state set | 不抄；只把對方的答案當 event，自己的 state 只記業務進度 |
| state 爆炸 | state 數乘 event 數，使表格沒有人讀得完 | 按變化的原因拆機器，或把純計算抽成獨立 function |
| 只是轉發 | 每個 method 都在 call 同一台下游，而規則不存在於自己身上 | 它不是 component，而是 adapter，併回 plugin |
| 環狀 dependency | A 要 B 的規則，而 B 也要 A 的 | 抽第三個 component 放共用規則，或把一邊降為 record type |
| 用 component 藏 configuration | 行為由傳入的開關決定，而開關來自 configuration | 分類必須是 code 的一部分；configuration 只能選 implementation 與 parameter |

## 怎麼測這一層

- **自己的任務 state machine**：用 bounded exhaustive testing，在有限深度內走遍 reachable 的 state 與 event 序列，而 oracle 是 reachability、逐步的 invariant 與 golden path。
- **塞一台 scripted test double**：答案能按任意順序被 test double 交出，包括成功、失敗、不可判定與延遲，於是「被動演進」這件事本身也可以被 exhaustive testing 覆蓋；這是這一層最重要的測試形狀。
- **mutation test**：故意改壞一條業務規則，例如把「已停用不得再啟用」拿掉，測試必須失敗；通過的 mutation 代表這條規則沒有被測到。
- **測答案而不測 state**：component 對下層所認的只有答案；如果測試必須讀下層機器的內部 field 才寫得出來，那就代表分離沒有成立。

## 對帳清單（agent 可以自己執行）

- 列出 component 的 dependency，標出任何指向具體 implementation 的邊。
- 搜尋「世界 state」的判斷，例如還沒好、時間到、第幾次，逐條標出它重複了下層的哪一個 state。
- 列出自己的 state set，檢查是否混入了下層機器的 state。
- 列出 state machine 的 cell 數與 unreachable 的 cell，指出讀不完的那一台。
- 對每一條業務規則做一次 mutation，並記錄測試是否失敗。
