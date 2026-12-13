# BUG-<n> — <一句話說明失敗>

| 欄 | 值 |
| --- | --- |
| Bug | `BUG-<n>` |
| Plan | `<plan-dir>/` |
| 狀態 | `open` / `fixed in <commit>` / `not reproducible` |
| 首次見到 | <日期與來源：使用者報告、失敗的測試，或事故> |
| assertion | `<path>:<function 或測試名>`，也就是那一句可執行的謂詞 |
| fingerprint | <被判定的可觀察量：exception type、message 的結構、失敗點的 function 與 file、error code> |
| 失敗的 commit | `<sha>`，因為它在這裡重現 |
| 通過的 commit | `<sha>`，因為它在這裡不重現 |
| negative control | <另一個失敗，而 assertion 對它為假> |
| input | `<path>`，最小的一組；縮減前的版本在 `<path>` |
| Pin | `<path>`，固定下來的那個測試 |

## 1. 長什麼樣

<一段話：誰做了什麼、他看到什麼，以及他預期什麼。把 fingerprint 寫成散文，並指名在哪一個 commit 上它是失敗的。
讀者如果想像不出這個失敗，就無法判斷修法。>

## 2. Assertion

<重現的定義，貼成可執行的樣子：它讀哪一個結果面、怎麼比對、而為什麼這樣比不會漂。
指名它驗過的三件事：在失敗的 commit 上成立、在通過的 commit 上不成立，以及在 negative control 上不成立。>

## 3. Condition chain

從 entry point 到失敗點，一層一行。每一行寫三樣：guard 的 `path:line`、它要往哪一邊，以及因此 input 要滿足什麼。

| # | guard | 要往哪一邊 | input 因此要滿足 | 引用 |
| --- | --- | --- | --- | --- |
| 1 | <條件> | 真或假 | <範圍、長度、state> | `<path>:<line>` |

<不可逆、靠搜尋跨過去的那一段要標出來，並說明為什麼，例如 hash、外部 state 或 runtime 的 data。>

## 4. 為什麼與怎麼修

<機制用一句話寫，然後指名**缺失的那一個 guard**，或者那個從未合法的 transition；「為什麼」是唯一能推廣到下一個同型 bug 的部分。>

<最小修法：移除機制而不是症狀，順帶指出一條宣告式的 guard，讓同一個類別在下一次是失敗的。>
<說出這個修法不覆蓋什麼，因為沒有邊界的修法只是換個說法的重寫。>
<修不修是人的決定，而這份 file 給的是機制、pin 與代價。>
