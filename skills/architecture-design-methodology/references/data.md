# data — 純 data，以及把非法 input 擋在 input domain 之外

data 的原則本身很簡單：**只有 data，沒有行為**。真正需要技巧的是第二件事，也就是用私有 data 把每個元件的 input domain 收窄，讓不合法的 value 根本不存在。

## 一、純 data

data type 只有兩件事：它有哪些 field，以及每個 field 的 type。它沒有 method 可以判斷事情，沒有 I/O，也沒有規則。

這一層的判斷標準只有一條：type 只描述形狀，判斷不由它承載。一個 type 上如果有會做判斷的 method，行為就藏在 data 裡，而那些行為屬於 component。

## 二、私有 data：讓非法 input 在 type 層就不存在

這一段是 data 模型設計最重要的一個技巧。

每個 component 與 plugin 都可以宣告**只屬於自己的 data type**，用在它自己的 input 與 output 上。私有 type 的目的不是封裝，而是**讓不合法的組合無法被構造出來**；於是 pure function 收到的永遠是合法 value，它內部不需要再檢查。

這樣做有三種收益：

1. **pure function 保持純淨**：防禦性檢查不再被需要，為了 error input 而長出來的提前返回也不再被需要，所以 function 裡剩下的 branch 全部是真正的業務 branch。
2. **快**：驗證只在**構造的那一刻**被做一次，同一個 value 被 N 個 function 使用也不必付出 N 次驗證成本，執行路徑上也少掉多餘的條件跳轉。
3. **可測試**：非法 input 在 type 層就已經被排除，所以測試只需覆蓋合法域內的 branch；測試的 input 空間從「所有可能的 value」被縮小到「合法的 value」，而可測性的提升來自這裡，不是來自更多測試。

### 具體手法

- **同一件事在不同階段用不同 type**：未驗證的字串與已驗證的位址是兩個 type，而不是同一個 type 加一個「已驗證」的 boolean，因為旗標一旦被加上，非法的組合仍然構造得出來。
- **互斥的情形用 enum 或 sum type**：不要用三個可為空 value 的 field 表示「可能是 A、B 或 C」，因為可為空 value 的 field 允許「同時是 A 和 B」，而那正是非法 state。
- **constructor 唯一**：驗證只被寫在 constructor 裡，field 不被公開，外部無法繞過；constructor 回傳成功或失敗，而失敗之後往哪裡去，是 caller 的事。
- **invariant 掛在 type 上**：非空、範圍、正規化（大小寫、去空白、單位）在建構的時候一次做完，之後任何地方都不重做。
- **避免原始 type 裸奔**：識別碼、金額、時間各自是一個 type，彼此不可替換，因為三個並排的字串或整數可以互換，而互換之後的 code 仍然看起來正確。
- **deserialization 就是建構處**：從file、網路或 database 進來的 data，必須走同一個 constructor；外部 input 永遠不可信，而這不是多餘的檢查，這是唯一的一次檢查。
- **只包會被混淆或被誤用的東西**：把每個整數都包一層，換來的是難讀，不是安全。
- **會變的驗證規則不進 type**：被 type 保證的是結構性 invariant，也就是非空、範圍與正規化；而「餘額不足不得轉帳」會隨政策改變，它屬於 component 的 state machine。
- **跨 process 邊界要另外收口**：type 在 serialization 之後就消失了，所以接收端的 constructor 是唯一的防線；假設對面已經驗證過，等於把 invariant 的保證交給別人的 code。

## 三、全域 data 模型：與全局 state 相關，但本身沒有 state

全域位置放的不是業務 state，而是**每個位置都可能需要的、關於當下世界的那幾個量**，也就是時間戳、request 識別碼、租戶識別碼、版本號與隨機種子。

它們的共同點是：這些量**描述全局 state，而本身不持有 state**。時間戳是一個 value，不是「現在」這件事，它由 host 產生並傳進去，而不是讓各層自己去讀 clock。

要把一個 value 放進全域之前，先問一句話：把它換成別人給的另一個 value，code 的行為應該改變嗎？如果應該改變，它就是 input，定義在全域 type 裡並由 host 傳遞；如果不應該改變，它根本就不該存在。

以下是反例，出現就要修：

- function 內部 call「現在時間」，這既無法測試也無法重現。
- function 內部取隨機數，結果同上，而且失敗之後無法重放。
- 全域可變的 singleton，例如 configuration、連線或計數器，那是隱藏 dependency，等於把 parameter 藏在全域。
- 把業務 state 寄存到全域 data 裡；state 屬於 state machine，而全域 data 只放沒有 state 的量。

## 判斷標準：三個可以檢查的問題

1. **這個 type 上有行為嗎？** 如果有，它就不是純 data。
2. **這個 pure function 的 input type，構造得出非法 value 嗎？** 如果構造得出來，就代表 input domain 沒有被收窄，而驗證會散落到每一個 call 點。
3. **這個全域 value 是 host 產生、其餘位置只讀的嗎？** 如果不是，它就是隱藏 dependency 或者第二個真相。

## 不屬於這裡（以及它該去哪裡）

| 東西 | 它該在哪 |
| --- | --- |
| 判斷、政策、會變的驗證規則 | components 的 state machine |
| 讀 clock、取隨機、開連線 | host 產生後傳入；implementation 細節在 plugins |
| 業務 state | state machine，不是 table |
| cache 與index | plugin 的內部，且可重建 |
| 第三方 SDK 的 type | 在 plugin 邊界轉換掉，不進共用 type |
| 只被一處使用的結構 | 那一層的私有 type |

## 失敗模式

| 症狀 | 怎麼看出來 | 修法 |
| --- | --- | --- |
| data 帶行為 | type 上有會做判斷的 method | 把行為搬到 component，type 只留形狀 |
| 旗標代替 type | 同一個 type 配一個 boolean 表示「已驗證」「已啟用」或「已完成」 | 拆成兩個 type，讓非法的組合構造不出來 |
| 原始 type 裸奔 | 簽名裡出現三個字串或三個整數，順序一錯就出事 | 各給一個 type，讓互換變成不可能 |
| 驗證散落各處 | 多個 function 各自檢查同一件事，而條件開始不一致 | 集中到 constructor；function 只收已驗證的 type |
| function 自己讀 clock 或隨機 | 測試要睡一段時間，或重跑幾次才偶爾失敗 | 改成 parameter 注入，由 host 提供 |
| 全域 singleton | module 層級的可變靜態 state | 改成連線與設定由 host 組裝後傳入 |
| deserialization 不驗證 | 外部進來的 data 直接建成 type | 走同一個 constructor；外部 input 一律不可信 |
| 業務 state 放 data 層 | table 上有「階段」，卻沒有對應的 state machine | state 回到 state machine，data 只記結果 |
| 派生 value 存成 field | 某個 field 可以由其他 field 推出，而且曾經不同步 | 刪掉 field 改成計算；要效能就標明它是可重建的 cache |

## 怎麼測這一層

- **rejection test**：故意構造非法的組合，例如空字串、超出範圍、兩個互斥的旗標同時為真，然後確認它**根本構造不出來**；這是這一層的 oracle，它所判斷的就是「拒絕什麼」。
- **constructor 測試**：每個 constructor 成功一次、失敗一次。這是常數成本，一次寫完。
- **pure function 測試**：input domain 只剩合法 value，所以只需覆蓋業務 branch；非法 input 不必重測，那是 constructor 的工作。
- **時間與隨機**：以 parameter 注入，並在測試裡固定它們，於是執行可以重現。
- **serialization 往返**：寫出之後再讀回，仍然是一個合法的 value，而不合法的會在構造的地方被拒絕。

## 對帳清單（agent 可以自己執行）

- 列出所有 data type，標出帶 method 或帶判斷的那些。
- 列出所有 pure function 的 input type，逐個問：構造得出非法 value 嗎？
- 列出簽名中的原始 type（string、integer、boolean），標出可能被混淆的地方。
- 搜尋 function 內部的「現在時間」「隨機」與全域可變 state 的 call。
- 列出所有 constructor 與 deserialization 入口，確認外部 input 都經過同一個。
- 列出可以由其他 data 推出的 field。
