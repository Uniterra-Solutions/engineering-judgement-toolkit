# testing — 每一種測法，用在哪一個位置

測什麼由**位置**決定，而對錯由**oracle**決定。oracle 越靠近 problem statement，這個測試就越有價值；如果 oracle 是抄自 implementation，那測試只證明 code 等於自己。

## 起點：測答案，不測 state

一個位置只被測**下層所交出的答案**，也就是任務對操作的答案，以及操作者對任務的結局。

由此有一個很硬的推論：**如果一個層的測試在寫出來之前，必須讓下層曝露內部 field，那麼這一層沒有分離成功。** 這件事會比審查更早被測試所發現，所以寫不出測試本身就是一個結論。

## oracle 的等級

由強到弱排列，選最上面那一個你能拿到的：

1. **從 problem statement 獨立推出的 reference model**：另外寫一份逐步比對的 implementation。它最強，因為它與被測的 implementation 不共用同一段邏輯。
2. **invariant**：任何時刻都必須成立的一句話，它不用來預測 output，只被用來排除一整類 error。
3. **由 spec 手寫的對照表**，也就是 golden table：一張 input 到期望 output 的表。要注意它在被寫的時候有沒有回頭去看 implementation。
4. **錄下來的真實案例**：一次真實互動的 request 與回應。它所測的是「我們怎麼理解外部」，而不是外部對不對。
5. **抄自 implementation 的 output**：最弱。它只保證行為不變，不保證行為正確；refactor 的時候它會失敗，但失敗不代表錯。

## 八種測法

### 1. exhaustive testing

- **用在哪**：input 空間可以列舉的 pure function。當 data 層收窄過 input domain 之後，這一類會變多。
- **怎麼做**：每一個 input 都跑一次。
- **oracle**：由 spec 手寫的 golden table。

### 2. property-based testing

- **用在哪**：input 空間無法列舉的 pure function。
- **怎麼做**：餵大量隨機 input，assert invariant 恆成立，並在失敗時記下那組 input 以便重放。
- **oracle**：invariant 本身。invariant 必須能指出「在什麼情況下它會不成立」，否則一直通過的測試就毫無用處。

### 3. bounded exhaustive testing

- **用在哪**：任務的 state machine，也就是 component、plugin 與 host 各有一台。
- **怎麼做**：在有限的深度之內，走遍所有 reachable 的 state 與 event 序列。
- **oracle**：reachable 性、逐步的 invariant 與 golden path；重點是每一步之後都檢查 invariant，而不是只檢查終點。
- **pruning**：合併等價的 state，也就是行為相同的 state；invariant 一旦被破就停；再加上深度上限。

### 4. contract testing

- **用在哪**：同一個 interface 有多個 implementation，也就是 plugin。
- **怎麼做**：同一組 input 與期望的結果分類，對每一個 implementation 都跑一次，於是換 implementation 的時候契約不動。
- **oracle**：契約本身就是判斷標準，而它同時是「跨 implementation 一致性」唯一能表達的形式；外部系統不可信的時候，被測的是我們的理解，而不是對方。

### 5. record and replay

- **用在哪**：與外部世界的互動，例如網路、clock 與file。
- **怎麼做**：把一次真實的互動錄下來，重放的時候就不需要外部系統。
- **oracle**：被錄下來的那個案例。錄下來的是成功路徑，所以 error 路徑要用失敗注入補上，也就是 timeout、拒絕、error 格式與部分成功。

### 6. mutation testing

- **用在哪**：任何一條「宣稱被測到」的業務規則。
- **怎麼做**：故意改壞規則，例如把「已停用不得再啟用」拿掉，而測試必須失敗。
- **oracle**：mutation 本身。通過的 mutation 代表這條規則沒有被測到；它檢驗的是測試而不是 code。

### 7. rejection testing

- **用在哪**：kernel 的形式，以及 data 的 constructor 與 type。
- **怎麼做**：故意寫錯的用法必須**不能通過**，例如漏掉一個 event 的 cell、留下沒有 type 的 field、手寫第二套標準，或者構造出非法的組合。
- **oracle**：它拒絕什麼。這一層沒有業務 output 可以 assertion，所以拒絕就是它唯一的證據。

### 8. scripted test double

- **用在哪**：被動演進的消費方，也就是以下層機器的答案為 input 的 component，以及以下任務結局為 input 的 host。
- **怎麼做**：test double 是**一台機器而不是一個 function**，結局要能按任意順序由它交出，包括成功、失敗、不可判定與延遲。
- **oracle**：自己的 state machine（bounded exhaustive）加上逐步的 invariant。

## 對照表：位置 → 測法

| 位置 | 主要測法 | 額外 |
| --- | --- | --- |
| kernel（declaration 的形式） | rejection test、形式測試 | 升級測試：新能力不得使既有 declaration 失敗 |
| data（純 data、私有 type） | rejection test、constructor 測試 | serialization 往返；時間與隨機以 parameter 注入 |
| components（本質複雜度） | bounded exhaustive ＋ scripted test double 機器 | mutation test 關鍵規則 |
| plugins（偶然複雜度） | pure function exhaustive testing、contract test、案例重放 | 失敗注入、可控 clock |
| host（全局 state） | scripted test double 機器、lifecycle 測試 | 傳遞與順序的 assertion；不該有局部業務 assertion |

## 反模式

| 症狀 | 為什麼錯 |
| --- | --- |
| 測上層的 state | 上層只該讀答案；讀內部就代表分離沒有成立 |
| 用 implementation 的 output 當期望 value | oracle 變成「code 等於自己」 |
| assertion 寫在終點、不查過程 | 序列中段的 error 會被終點的巧合掩蓋 |
| test double 只回傳固定答案 | 被動演進的 error 永遠測不到 |
| 為提高覆蓋率而測偶然 | 一 refactor 就失敗，覆蓋率上升而信心不動 |
| 用一次通過的 E2E 代替擬 exhaustive testing | 走過的是一條路徑，不是 reachable 子圖 |
