# assertion：怎麼立、怎麼驗、什麼不能斷

assertion 是這個技能的地基。它寫錯了，後面每一步都會「成功」，因為你會找到一條真的走到失敗點的路徑，然後把它當成這個 bug 的原因。

## assertion 讀什麼

它只讀 caller 拿得到的東西：

| 面 | 讀法 |
| --- | --- |
| 回傳 value | value 本身、type，以及 `Option`／`Result` 的變體 |
| exception | type 加上 message 的**結構**（見下） |
| error code／status code | value，以及 body 的關鍵 field |
| 寫入的 bytes | file、socket 與 database row 的內容 |
| process 的退出碼與 stderr 的形狀 | CLI 與 worker |
| 副作用 | 發出幾次 request、寫了幾列、送了幾則訊息 |

不讀的東西是：內部 state、區域 variable、呼叫了哪一個 function、走了哪一個 branch，以及 log。

## fingerprint 怎麼組

fingerprint 是 assertion 裡「算重現」的那一部分，而**必要元素與偶然元素要分開**：

| 元素 | 必要 | 偶然（不要當 fingerprint） |
| --- | --- | --- |
| exception type | 是 | — |
| message | 結構：正則或子串 | 絕對路徑、thread id、時間戳、指標位址 |
| stack trace | function 名加 file 名 | 行號（會漂）與內聯層級 |
| error code | 是 | message 文字 |
| assert id | 是 | assertion 裡的字面值本身 |

**message 含路徑、時間或位址的時候，不要整串比對**：換一台機器、換一個時區就會失敗，而那不是重現，是脆弱。用正則把可變段吃掉，剩下的才是指紋。

## 強度階梯的三個實務陷阱

- **第 1 級（同一結果）**：message 最容易被改，例如在地化或加 field；所以要用結構化比較，否則你 pin 的是一個會被善意改動弄失敗的東西。
- **第 2 級（同一失敗點）**：用 function 名加 file 名，不要用行號，因為行號在修 bug 的那個 commit 就會變，pin 於是失敗，而它失敗的理由與 bug 無關。
- **第 3 級（同一機制）**：這一級要說得出「少了哪一個 guard」；說不出來，就代表你還沒有 condition chain，也就還不能寫第 3 級。

## negative control

它的**目的**是證明 assertion 不會對「別的失敗」也說重現。四種做法，挑一個現在做得到的：

1. **另一個 bug 的 trace**：手邊任何一個別的失敗，assertion 對它必須為假。
2. **另一條 revert 路徑**：同一份合約、另一個 revert selector 的失敗。
3. **同症狀、另一條 path**：同樣的 `400`，由另一個 handler 產生。
4. **合成**：一個必然失敗的 call，例如錯的 type 或空的 input，assertion 對它必須為假。

**控制要在 assertion 定稿之前建**，因為事後才建的控制，你會無意識地挑一個剛好被排除的例子。

## 紅綠檢驗

- **unfixed 失敗**：在乾淨的 clone 上、用 pin 的 input，assertion 成立。
- **fixed 通過**：同一個 assertion 不成立。
- **兩邊都要真的跑起來，而不是被跳過**：跳過的測試、編譯失敗與缺 fixture，都會長得像通過。
- **assertion 要與 bug 的 message 無關地讀結果**：如果 assertion 自己引用了 bug 的那句 message，它在 fixed commit 上也可能成立，因為那句話還在別處。

## 把不可觀察的失敗變成可觀察

靜默的 error、data 損壞與數值漂移，都需要先有一個可讀的結果面：

- **在邊界上記一次**：寫入磁碟前後各取一次，然後比對。
- **核對**：算一次總和、計數或 hash，再與預期比。
- **用性質而不是 value**：單調、冪等、守恆，以及排序不變。
- **不改語意**：加的觀察點不能改變執行順序或 data 的形狀，否則你重現的是加了觀察點之後的行為。

## 不能當 assertion 的東西

- **內部 state**：等於把猜測的機制寫成前提。
- **呼叫了哪一個 function、走了哪一個 branch**：那是路徑，不是結果。
- **log**：可以被改、被降級、被過濾，而它不是對外承諾。
- **覆蓋率**：它說你跑過哪一行，不說結果對不對。
- **「沒有 panic」**：那是「什麼都沒發生」，任何不做事的 input 都滿足它。

## 判斷標準

- 一個不知道機制的人，能不能只靠 assertion 就判斷重現了？
- assertion 在 fixed commit 上是否為假？
- negative control 是否為假？
- fingerprint 裡有沒有路徑、時間、位址、行號這類會自然漂移的東西？
- assertion 有沒有引用 bug 自己的 message，卻又拿它當「重現了」的證據？
