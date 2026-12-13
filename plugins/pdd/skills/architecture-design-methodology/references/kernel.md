# kernel — 兩個統一的 declaration：state machine 與 data

kernel 的內容不是工具 function，而是**兩個 macro**：一個用來宣告 state machine，另一個用來宣告 data。被這兩個 macro 所定義的，是「這個軟件的基本單位由什麼構成」，所以它們被用在所有層，而只被用在形式。

macro 在這裡指的是寫一次、由機器展開成 code 的模板：寫的人只寫「有什麼」，展開的工作由機器做。

## 為什麼是這兩件事

state machine 與 data 是任何一個軟件都要的兩樣東西，因為沒有 data 結構就什麼都表達不出來，而沒有 state machine，行為無法被列舉，也就無法被測試。這兩件事被統一宣告之後，可以得到三樣東西：

1. **標準統一**：全系統的 state machine 長得一樣，data 也長得一樣，於是跨 module 的閱讀成本與檢查成本是常數，而不是每個 module 各付一次。
2. **各層的 state machine 可以由自己宣告**：component 與 plugin 的 state machine 都由同一個 macro 宣告，而其中要交給外部 call 的那一份，就是它的 task machine；因為宣告的方式已被統一，所以宣告方不必被 caller 所認識。
3. **各層的私有 data 可以被宣告**：不是所有 data 都該進共用位置，而私有 data 由同一個 macro 宣告，語法一致，可見性留在本層，於是共用 data 不會被無關的結構污染。

## 一、state machine 的統一宣告

一個 state machine 的定義由兩件事拼成：第一是有哪些 state，第二是 state 之間的轉移步驟。

下面是被建議的形狀；它只是示意，不是語法承諾：

```
machine <名稱> {
    states      { <state>, <state>, ... }
    transitions { <起始> --<event>--> <目標>, ... }
}
```

macro 的價值不在於少打幾個字，而在於同一個定義因此同時是**declaration**，也是**可以被機器讀的 data**。一個合格的 state machine macro，至少要讓下面四個問題都有答案：

- 全部 state 能不能被列出，連同每個 state 在每個 event 下的去向。
- **missing cell** 能不能被找出，也就是某個 state 在某個 event 下沒有定義；missing cell 是錯，不是預設行為。
- **unreachable** 的 state 能不能被找出。
- 目標相同的 cell 能不能被找出，因為那可能是應該合併的重複，也可能是漏掉了一個區分。

這件事在慣例之下做不到，因為慣例要靠人記得，而 macro 靠機器記得，並且只有被機器記得的東西才可能被檢查。

## 二、data 的統一宣告

一個 data 的定義同樣由兩件事拼成：第一是有哪些 data，也就是 field；第二是每個 field 的 data type。

必須被 macro 保證的是三件事：

- 每個 field 都有 type，不存在沒有 type 的 field。
- 同一種東西在全系統只有一種寫法：識別碼、時間、金額這類基本形狀在 kernel 統一，而不是各層各寫一份。
- macro 產生的 type 可以被其他位置命名，因為 type 是 declaration 而不是 implementation；但是**寫入的入口不在這裡**，寫入權屬於 host。

這兩個 macro 其實是同一件事的兩面：行為有哪些 cell 由 state machine 宣告，而「那些 cell 作用在什麼上面」由 data 宣告。

## 三、macro 能力不足時：升級 macro，不要繞過它

當某個 state machine 或某個 data 結構，用現有的 macro 寫不出來時，有兩條路可走：手寫繞過去，或者升級 macro。

**升級 macro 是比較好的解法**，而理由是可以算出來的：

- macro 一旦升級，所有 dependency kernel 的軟件會一起被升級，於是同一條規則只修一次，受益者是全部 declaration。
- 手寫的那一處只有它自己升級，而且它會立刻成為**第二套標準**；而第二套標準的存在，會使第一套的檢查失效，因為檢查器只認得 macro 產生的形狀，手寫的那一份從此不在檢查範圍之內。
- 系統的完備性來自「所有 declaration 都被同一台機器檢查」，所以繞過去一次，保證就出現一個洞。

因此順序是這樣的：先問「這是形式不夠，還是我在偷懶」；如果是形式不夠，就升級 macro，而升級的前提是既有的 declaration 仍然通過，也就是先加、再遷移、最後才刪。

升級 macro 之前要確認新增的是**形式**而不是**業務**。把「這個 state machine 只准有三種 event」寫進 macro，就是把業務規則混進形式層；被 macro 所表達的是「state machine 怎麼寫」，而不是「這個 state machine 該是什麼」。

## 判斷標準：三個可以檢查的問題

1. **刪掉這兩個 macro 之後，各層的 state machine 與 data 會不會各自長成不同的樣子？** 如果不會，就代表 kernel 沒有換到任何東西。
2. **macro 裡有沒有業務名詞？** 有就是越界；做法很具體，把業務詞表列出來，在 macro 定義與它的註解裡搜尋。
3. **有沒有一處 declaration 是手寫的？** 如果有，它就落在檢查之外，遲早形成第二套標準。

## 不屬於這裡（以及它該去哪裡）

| 東西 | 它該在哪 |
| --- | --- |
| 具體的 state set 與 event set | 宣告它的那一層，用 macro 宣告；不是寫進 kernel |
| 具體的 field 與業務 type | 同上：宣告在用它的一層，語法來自 kernel |
| 業務規則、驗證、政策 | components |
| 網路、file、clock、第三方 SDK | plugins |
| 字串處理、時間工具、數學輔助 | 使用它的那一層，或語言本身；不是形式 |
| 組裝與 configuration 解析 | host |

## 失敗模式

| 症狀 | 怎麼看出來 | 修法 |
| --- | --- | --- |
| 空洞化 | macro 的內容只是對 struct 的一層包裝；要求它列出 state、找出 missing cell，都得不到答案 | 補上列舉與檢查；補不上就刪掉，讓各層直接用語言機制 |
| 肥大 | kernel 裡出現 util、helper、misc，與「兩個基本單位」無關的東西被放了進來 | 讓每個成員回答「它宣告了什麼形式」，答不出就搬回使用它的那一層 |
| 手寫繞過 | 有人不用 macro，自己寫 state machine 或 data 結構 | 先補 macro 的能力，再把那一處搬回來；不要容忍兩套標準並存 |
| 業務被 macro 吸收 | 某個業務的 event 數量或金額上限，開始被 macro 所規定 | 形式層認識了業務，就把它移出去 |
| 可讀性被 macro 壓低 | 一個三 state 的 state machine，要看四層展開才讀得出 branch | 讀不出 branch 的 state machine 無法被審閱，所以要簡化 macro 或改寫法 |
| 私有 data 外洩 | 本該留在 plugin 或 component 私有的結構，出現在共用位置 | 搬回宣告它的那一層；共用位置只放真的被多方命名的 type |
| interface 即契約 | macro 的形狀一改，全 repo 的 declaration 都必須跟著被改動 | 這是形式層的固有性質；升級時先加新形狀、遷移，最後才刪舊形狀 |

## 怎麼測這一層

kernel 測的是形式有沒有拒絕 error 用法的能力，而不是業務行為：

- **形式測試**：用 macro 宣告一個玩具 state machine 與一份玩具 data，然後確認前面那四個問題都有答案，也就是 state 能被列舉、轉移能被列舉、missing cell 能被找出、unreachable 能被找出。
- **rejection test**：故意寫錯，例如漏掉一個 event 的 cell、留下一個沒有 type 的 field、手寫第二套標準，然後確認它**不能通過**；這一層的 oracle 就是「它拒絕什麼」。
- **升級測試**：新增 macro 能力之後，所有既有的 declaration 仍然通過。升級不得使別人的 code 失敗，因為失敗就代表這次升級動了舊形狀，應該拆成兩步。
- kernel 的測試裡不該出現任何業務名詞。

## 對帳清單（agent 可以自己執行）

- 列出所有 state machine 的 declaration，標出不是由 macro 產生的那些。
- 對 macro 逐項確認：state 能不能被列舉、轉移能不能被列舉、missing cell 能不能被找出、unreachable 能不能被找出。
- 掃描 macro 的識別字與註解，把業務名詞列出來。
- 列出各層自行宣告的私有 data，確認它們沒有進共用位置。
- 列出所有寫入入口，確認共用 data 的寫入只留在 host。
- 拿一份舊 declaration 跑一次升級後的 macro，確認它仍然通過。
