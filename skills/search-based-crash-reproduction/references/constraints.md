# 反推：把 guard 翻成約束

assertion 定了之後，剩下的問題就是「什麼 input 能走到那個結果」。答案多半不在搜尋裡，而在 guard 條件的反推裡，因為讀得懂的 code 不必跑。

## 反推的三個對象

從失敗點往上，每一層問同一組問題，而被反推的東西只有三種：

| 對象 | 問什麼 | 例 |
| --- | --- | --- |
| **value** | 傳進來的 value 要落在什麼範圍、滿足什麼關係 | `idx` 要 ≥ `len`，於是 `idx` 得由外部提供 |
| **結構** | data 的形狀：長度、基數、必填與選填、嵌幾層 | body 要 8 MiB + 1 byte |
| **state** | 走到這裡之前，系統必須在哪一個 state | 任務必須是 `Retrying`，而且 retry 次數已達上限 |

每反推一層就寫一行：guard 的 `path:line`、要它往哪一邊、因此 input 要滿足什麼。這一串就是 condition chain，而它的價值在於可以被檢查，不在於好看。

## 可逆謂詞目錄

| 寫法 | 要它成立，input 得滿足 | 陷阱 |
| --- | --- | --- |
| `x > C` | 整數：`x ≥ C+1`；浮點：`x > C` | 單位（ms 對 s、bytes 對 chars） |
| `x >= C` / `x <= C` | 邊界值本身就是解 | 邊界值常被前面的 guard 擋掉 |
| `x == C` | 直接把 `x` 設成 C | `C` 來自 configuration，要去讀它的 default |
| `a <= x && x < b` | 挑 `a`、`b-1`、`(a+b)/2` | 開閉區間差一 |
| `len(s) > MAX` | `MAX+1` 個**bytes**；若比的是字元，挑多位元組字元 | UTF-8：一個中文字 3 bytes，emoji 4 bytes |
| `len(s) < N`（要它為假） | `N` 個單位 | 空字串與 `null` 是不同 branch |
| `a + b > C` | 讓和超過 `C`；若 type 有界，用溢位值 | debug build 會 panic、release build 會回繞，而兩者都算發現 |
| `idx + n <= len`（要它為假） | 讓右邊溢位，或讓 `n > len` | 溢位檢查本身可能就是缺陷所在 |
| `x % n == 0` | `x = k*n` | 負數與 0 的處理 |
| `x as u8 == C` | `x = C + 256k` | 截斷是常見的 guard 繞過 |
| 浮點比較 | `NaN` 使所有比較為假；`-0.0 == 0.0` | `NaN` 常常就是那條「什麼都不匹配」的路 |
| 位元遮罩 `x & mask != 0` | 設一個在遮罩裡的位 | 有號整數的算術右移 |
| `match` 或 `switch` 的某一支 | 需要該變體的 value | 變體能不能被外部構造？ |
| time 比較 `t1 < t2` | 需要特定的順序，而不是特定差值 | TOCTOU：檢查與使用之間的那個時間窗 |

## 結構邊界四件套

value 的邊界之外，形狀也有邊界，而且更容易被漏掉：

1. **空**：`""`、`[]`、`{}`、`None`，或者零筆。
2. **單一**：只有一個元素，因為很多 bug 只在「只有一個」的時候出現，例如去重、配對與取最大值。
3. **滿**：剛好達到上限。
4. **多一**：上限再加一。

這四個值合起來往往就能走完一個單元的大半 branch，而成本比 sampling 低。

## 從條件解出 input

condition chain 通常是欠定的，因為自由度比約束多；解的時候照這個順序：

1. **先固定自由度最少的**：enum、有界整數、`bool` 與必填 field。
2. **再挑邊界**：不要挑中間值，因為中間值通過的檢查，邊界值才不通過。
3. **最後解耦合的那一個**：例如「時間差要小於 X」就凍結 clock，不要去構造真實的延遲。
4. **解完立刻驗**：把 input 丟進 assertion；不成立就是 condition chain 某一行錯了，回頭改那一行，不要加更多 input 去湊。

## 不可逆的時候怎麼辦

退化的做法有三種，照順序用：

- **分而治之**：把 condition chain 切成可逆與不可逆兩段，可逆的那段先解成具體 value，於是不可逆的那段空間小得多（例如 hash 的 input 只剩一個待定的 field）。
- **換等價條件**：對不可逆的段落用等價類的代表值。hash 不必反解，因為如果 guard 比的是「前 4 bytes 等於某值」，那 4 bytes 就是可以被 enumerate 的空間。
- **guided search**：把 condition chain 當成 fitness，也就是走了幾個 guard、離失敗點多遠。這個時候才需要空間宣告、seed 與 budget，而且三個 seed 試完再談加 budget，因為窄空間與平的 fitness 都長得像「需要更多次執行」。

## 可達性

可滿足不等於可達：條件都成立、路徑卻走不到，是因為前面有 guard 把它排除了。

- **有 state machine 的時候，直接搜 state graph**：把 `(state, event)` 列舉出來，從初始 state 做 BFS 到失敗 state，就得到最短的 event 序列；這比「試幾次」可靠得多。
- **沒有 state machine 的時候，用 call graph**：從入口 BFS 到失敗點的 call 路徑，而不可達就代表那是死碼，或者被 guard 擋住。
- **不可達有兩種結論**：要嘛那個 state 根本不存在（缺陷在別處），要嘛擋住它的那個 guard 就是缺陷，因為它允許了一個不該被允許的 state。

## 常被漏掉的 guard

- **early return**：function 開頭幾行的 `if ... { return }`，最容易被當成樣板跳過。
- **驗證層**：schema、deserialization 與 whitelist。
- **授權**：角色、擁有者與租戶。
- **cache**：同一個 input 第二次走的路與第一次不同。
- **feature flag 與 configuration 的 default**：未設定的時候走哪一邊。
- **初始化順序**：singleton、connection pool 與註冊表在失敗點之前是否已經就緒。
- **type 寬度與 encoding**：`u8` 對 `usize`、bytes 對 chars、以及時區。

## 反模式

- **沿著猜測的機制反推**：你會把 condition chain 彎向那個猜測。
- **只挑中間值**：中間值通過所有檢查，什麼都沒重現。
- **把「加更多 input 去湊」當成解題**：assertion 不成立的時候，錯的是 condition chain 的某一行，不是 input 不夠多。
- **跳過 early return**：condition chain 少了一段，於是 input 永遠到不了失敗點。
- **把 sampling 當第一手段**：能反推的部分不反推，等於用抽樣去解一個有解析解的問題。
- **可達性與可滿足性只答一個**：兩個都答才是重現。
