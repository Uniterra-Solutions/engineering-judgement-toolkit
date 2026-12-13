---
name: architecture-design-methodology
description: "架構設計的方法論：先以四元（對象、操作、任務、操作者）描述一個軟件，再用五層（kernel、data、components、plugins、host）決定每一個決定應該落在哪個位置。判斷標準是每一層的 state set 由誰的答案構成，而不是 module 被切得多小。當要設計或 refactor 結構、決定一個 state 該歸哪一層、切分元件與插件的邊界、審視一份現存的架構，或判斷一份需求的複雜度該落在哪裡時使用。"
version: 2.5.0
author: Tsz Kin Lai (LaiTszKin), Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [software-development, architecture, layering, state-machine, design]
    related_skills: []
---

# 架構設計 — 四個位置與五個落地處

架構的判斷標準不是 code 被切得多小，而是每一層的 state set 由誰的答案構成，以及每一個決定被放在哪一個位置。這兩句話之所以可被當成標準，是因為它們成不成立，可以由別人拿著一份具體的 code 去檢查；而「結構整齊」「關注點分離」之所以只被當成形容詞，是因為什麼樣的 code 會讓它們不成立，沒有人說得出來。

## 先定義會用到的詞

下面這些詞在整份文件裡，只按這裡所給的意思被使用。

- **problem statement**：用來陳述「這個軟件要讓什麼成立」的一句話，而且它必須可以被觀察、可以被判斷真假。它由提出需求的人給定，寫 code 的人不得自行補寫。
- **state machine**：一張有限的表，裡面有一組 state 和一組 event，而系統會因為某一個 event，被從一個 state 帶到另一個 state。
- **state**：系統此刻所處的條件。**event**：已經發生、而系統必須回應的事實。
- **declaration**：由一層對外提出的形式，用來說明這一層提供什麼、要求什麼，例如 type、interface，或者 state machine 的定義；declaration 不是 implementation。
- **答案**：由一層交給上一層的東西。上一層讀不到、只有本層自己知道的中間 data，被稱為**內部**。
- **本質與偶然**：這兩個詞只相對於 problem statement 才有意義。換掉 implementation 之後 problem statement 仍然成立的邏輯是本質，而只因為某個 implementation 選擇才存在的細節是偶然。
- **oracle**：判定一次執行對錯的依據，也就是被用來回答「期望 value 從哪裡來」的那個東西。
- **invariant**：系統在任何時刻都必須成立的一句話；它不用來預測 output，只被用來排除一整類 error。

## Context

**向用戶收集**（缺一項就問，不要補寫）

1. **明確的需求**：要解決什麼問題、問題的邊界在哪裡（哪些事情明確不在範圍內），以及幾件事之間的優先次序。
2. **明確的預期結果**：做完了什麼才算成功、哪一個觀察可以證明它成立，以及可接受的代價（時間、風險，還有哪一部分是不可逆的）。

**自己收集**

1. **涉及的code**：入口、邊界與 call 鏈；現存的分層方式與 dependency 方向；哪些地方已經有 state machine，而哪些地方只是散落的 branch。
2. **涉及的測試**：現有的測試以及它們各自用什麼當 oracle；哪些測試會被這次改動影響，以及哪些行為目前完全沒有測試。

如果要做分類，而分類需要知道「哪些 implementation 會被換掉」，那是一個要向用戶問的問題，而不是 agent 可以自行假設的事。

## Goal

最終要被交出的是一份給用戶的完整計劃，而不是一段被改過的 code。所謂完整，指的是下面四項同時齊備：

1. **需求與預期結果**，而且要用用戶的原話；不改寫，不濃縮，也不把自己的選擇寫進去。
2. **四元**：對象、操作、任務、操作者各是什麼，以及誰持有 state、誰推進什麼。
3. **位置**：每一個決定被放在哪一層，並且要說明那一層放了什麼、讀的是誰的 declaration、什麼名字不得出現。
4. **未決問題**：每一件需要用戶裁決的事，連同各個選項各自的代價。

## 一、四元：一個軟件的最小完備集

| 位置 | 是什麼 | state | 推進什麼 |
| --- | --- | --- | --- |
| 對象 | data 本身 | 無 | — |
| 操作 | pure function，從 input 到 output | 無 | — |
| 任務 | 操作序列的載體，一連串操作由它調用 | 有 | 局部 state |
| 操作者 | 任務的管理者，被一個又一個任務推進 | 有 | 全局 state |

這四者合起來是一個最小完備集：任何軟件都可以用它們描述，而少掉其中任何一件，就會有一種東西說不出來。缺了對象就沒有東西可談；缺了操作，state 沒有來源；缺了任務，操作無法被組合；缺了操作者，任務與任務之間就沒有仲裁者。

### 分界的依據是「上一層只認下一層的答案」，而不是 module 的大小

每一層的 state set，只由下一層所交出的答案構成：任務的 event，由操作所交出的答案構成；操作者的 event，則是任務的結局。這個性質可以稱為粒度變粗，因為上一層看到的東西比下一層粗，細節就在兩層的交界處被丟掉。

由此有三個推論，每一個都可以拿來檢驗一份設計是不是真的分了層：

- 任務的內部不需要被操作者理解，因為它所認的只有結局、不是過程；一個操作者如果必須讀任務的內部才能推進，那就等於把自己降級成任務。
- 如果下層的內部必須被某一層命名，那麼這一層從來就不是獨立的一層。
- 同一形狀不等於同一 type：任務與操作者都是有 state 的 state machine，但是任務的 state 由業務事實推進，而操作者的 state 由任務的結局推進；一旦兩者被當成同一種東西，就分不出粗細了。

## 二、本質複雜度與偶然複雜度

這個區分只相對於一句話才成立，那句話就是 problem statement：換掉 implementation 之後 problem statement 仍然成立的，是偶然；不成立的，是本質。離開那句問題，「這是本質還是偶然」根本沒有答案，所以這件事在後面被列為 agent 不得替他決定的事項之一。

這裡講的也不是難度。「這段 code 難寫」「這個 module 很大」講的是工作量，跟本質無關。兩者的分別在於它們的命運：偶然可以被刪掉，因為換一個 implementation、刪掉一層 interface，它就不存在了；本質只能被列舉，因為 refactor 不會讓它變少，只會讓它從散落的 branch 變成一份讀得完的表格。

| | 落在 | 它的任務 state machine | 換掉它之後 |
| --- | --- | --- | --- |
| 本質複雜度 | component | 只有 declaration，不認識任何 implementation | problem statement 不再成立，所以它其實換不掉 |
| 偶然複雜度 | plugin | 由 component 注入的那一台 | problem statement 照樣成立 |

分錯會出現三種形狀，各自在 code 裡有不同的樣子：

- **把本質當成偶然**：業務規則被放進了 plugin，症狀是換一個 SDK 或協定時，要改的是規則，而不是 data 的收發；代價是規則從此被綁在 implementation 上，而測試要起真服務才測得到它。
- **把偶然當成本質**：世界演進到哪一步被 component 自己判斷了（還沒好、時間到了、第幾次），症狀是它的 state set 變成世界 state 數與業務 state 數的乘積；代價是第二個真相的出現，而它的漂移與遺漏都無法避免。
- **兩者混在同一台機器裡**：同一個 state set 裡既有業務階段又有 retry 次數，症狀是這台機器讀不完，而且 pruning 之後仍然讀不完。

真的分不出來的時候，只有一句話要問：把這個 implementation 換成另一個，problem statement 還成立嗎？答不出來通常不是問題太難，而是 problem statement 本身還沒寫清楚，那就回去問，不要在這裡補寫。

## 三、五層：五個落地位置

層是位置，不是「拿來放同類東西的資料夾」；判斷一個東西屬於哪一層的標準，是誰的 declaration 被誰讀。

| 位置 | 放什麼 | 讀誰的 declaration | 不得命名 |
| --- | --- | --- | --- |
| kernel | declaration 的形式本身，也就是讓 state machine 的定義寫法一致、並且可以被機器檢查的東西（macro、generics、type） | 全部 | 任何具體的 state set |
| data | 共用 data，以及每個位置都要用到的 type 定義 | — | 任何人的行為 |
| components | 本質複雜度：caller 要的東西被翻譯成抽象的 request，自己的任務 state machine 被定義給 host 用 | plugin 的 state machine，但只讀 host 傳進來的 value | plugin 的 type |
| plugins | 偶然複雜度：自己的任務 state machine 被定義給 component 用 | — | host，或者其他 plugin |
| host | wiring 的本體，也是最大的操作者 | 下面每一個位置，按 value 傳遞 | 任何具體的業務 type |

下面三條規則，每一條在審查的時候都有看得見的形狀：

- **plugin 不得被 component 命名。** component 的任務 state machine 是 pure function，input 由 host 傳進去；同時認識兩邊的只有 wiring，所以換掉一個 plugin 時，component 一個字都不必改動。
- **共用 data 只有一個寫入者。** 寫入由 host 執行，其餘的位置只讀。隱性 state 來自第二個寫入者而不是來自讀者，因為一個被讀用的 value 只能有一個擁有者，那就是一個真相。
- **推進即查表。** 所有 branch 都已被任務的 state machine 列盡，所以操作者拿到答案之後，只是查它對應的那一列；中間沒有第二個判斷，也沒有 `if`。

另外有一條把關的規則：host 被准許 call 的只有任務，pure function 的直接 call 不被准許。dependency 清單裡一旦出現 pure function 的 module，分離就已經破了。這是「最大的操作者」最容易犯的錯：它看得見一切，所以順手就把決定做了，而那已經不是 wiring，而是本質複雜度被吸到自己身上。

還有一條硬性的限制：scheduling state（時序、retry、backoff）不得被放進 host 的 state machine。一旦被放進去，host 的 state set 就變成時間的函數，不再可以被列舉，bounded exhaustive 當場失效。

## 四、每個位置用什麼測

一個位置只被測下層所交出的答案，下層的 state 不被測；如果這樣的測試寫不出來，就代表那一層沒有分離成功。

八種測法（exhaustive testing、property-based testing、bounded exhaustive testing、contract testing、record and replay、mutation testing、rejection testing，以及 scripted test double）各自用在哪一個位置、oracle 從哪裡來，都集中在 `references/testing.md`。

## 五、兩條原則

### 原則一：既不完全中心化，也不完全去中心化

- 集中在不會因為 implementation 而改變的東西上：declaration 的形式（kernel）、wiring（host），以及共用 data 的寫入權（data 本身歸 data，但唯一的寫入者是 host）。
- 分散在會因為 implementation 而改變的東西上：每一層的 state machine 由該層自己定義，plugin 各自 declare 自己要 implement 什麼，而 request 由 component 翻譯成抽象的樣子。

### 原則二：架構是不斷的取捨

抽象是要付租金的：它之所以存在，只因為它的存在換到了可以被檢查的產物。取捨不是選完就算；它是一個會反覆被拿回桌上檢視的判斷——上一輪的取捨是當時的決定，不是現在的標準。

## 六、參考檔

五份按層，一份跨層，而它們不是背景資料：當某一層的東西正在被設計時，那一份就是那件事的做法。

| 要設計的東西 | 開 |
| --- | --- |
| 全 repo 通用的統一標準（state machine 與 data 怎麼被 declare） | `references/kernel.md` |
| data 模型（type、input domain、全域 data） | `references/data.md` |
| 一個業務功能，而且它屬於本質複雜度 | `references/components.md` |
| 一個業務功能，而且它屬於偶然複雜度 | `references/plugins.md` |
| 軟件的主體，以及任何業務邏輯上的 wiring | `references/host.md` |
| 某個位置該用哪一種測法、oracle 從哪裡來 | `references/testing.md` |

如果本質與偶然分不出來，先回到第二節問那一句話，不要靠猜來挑一行。

## 不得替提出需求的人決定的事：架構的腐化就從這裡開始

左欄是提出需求的人手上的權。被委派給 agent 的工作是「把每一條路的後果算清楚並回報」，而不是替他在兩條路之間做選擇，因為這些事一旦由 agent 替他決定，下面每一層就算全部正確也不再有意義——被換掉的是問題本身。

| 不得替他決定的事 | 為什麼這是他的權 | agent 只能做到這裡 |
| --- | --- | --- |
| **需求本身**：要解決什麼問題、問題的邊界在哪、什麼算解決了、幾件事的優先次序、可接受的代價 | 這是所有下層判斷的合法性來源；需求一旦被換掉，下面每一層的正確都失去意義 | 原樣記錄；缺的部分寫成問題，不得補寫；發現兩條要求不能同時成立時，指出衝突並列出兩邊各自的代價 |
| **problem statement 的寫法**：用哪一句話表述、什麼觀察才算證明它成立 | 換一種表述就是換了一個問題，而兩份 implementation 會都「正確」 | 給出候選的表述與各自的驗證方式，由裁決者選 |
| **state set 的邊界**：哪些 state 存在、哪些是從別處算出來的派生 value、哪兩個可以合併 | 派生 value 被寫成 state 就會有第二個真相；被合併出來的 unreachable 的 cell 由後來的維護者承擔 | 列舉收到的 state set，指出重複、unreachable、以及可以由其他 state 導出的項目 |
| **兩個互不影響的變化方向是否合併** | 合併使表格變小，代價是 unreachable 的 cell 與隱藏交互的產生 | 把合併與分開的 cell 數、unreachable 的 cell 數、走不到的路徑數算成數字列出來 |
| **哪些是 state、哪些是 event** | 分類一旦錯了，表格就是錯的，而這個 error 不會使測試失敗 | 標出不一致的地方，並說明兩種分法各自要求什麼 |
| **本質與偶然的歸屬**（進 component 還是 plugin） | 本質與偶然只相對於 problem statement 成立；沒有 problem statement 時，這個問題沒有答案 | 給出「換掉 implementation 後 problem statement 是否仍成立」的證據，不下結論 |
| **用什麼理由切分** | 只有變化的原因與裁決權的歸屬可以當理由 | 拒絕以整齊、對稱、業界慣例或file大小當理由；把一個切分宣稱成架構決定的時候，要說明它對應哪一個變化的原因 |
| **為了讓檢查通過而放寬判斷標準** | 放寬標準等於把標準換成結果，通過的結果此後不代表任何判斷 | 不得把exhaustive testing改成 sampling，不得把 assertion 降為 logging；若殘餘風險不可避免，寫明它涵蓋什麼、不涵蓋什麼 |

另外有兩條規則適用於 agent 自身：

- **不得把自己的選擇回寫成需求。** agent 所做的任何設計判斷，在被寫進交付物的時候必須被標明為 agent 所提出，因為它在被採納之前既不是需求，也不是理由。
- **察覺自己正在做決定時的 output 形態**：不是「我決定 X」，而是「這裡有 A 與 B 兩條路，代價分別是⋯⋯，需要你裁決」。

## agent 在這裡可以做的事

- **closure**：每一個 state 都走得到、每一個 event 都有對應的一個 cell、每一條路徑都有終點。unreachable 的 cell 不是垃圾，它是這套判斷標準要拿去問提出需求的那個人的問題。
- **對帳**：把 declaration 與 implementation 兩邊逐項核對，看它們對不對得上。要核對的是 dependency 方向沒有反向、共用 data 只有一個寫入者，以及 plugin 沒有被 component 命名。
- **把後果算成數字**：cell 數、unreachable 的 cell 數、需要被 declare 的邊界數，以及換一次 implementation 要動幾個file。
- **把還沒有定下來的點寫成問題**：一份問題清單比一份猜測的設計有用，因為猜測會變成下一輪要償還的債。
