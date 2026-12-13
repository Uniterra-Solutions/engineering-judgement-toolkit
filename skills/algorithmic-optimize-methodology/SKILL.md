---
name: algorithmic-optimize-methodology
description: "換掉 cost function 而不是把 code 改快：先認出真正的 scale parameter 與成本的種類（工作量、常數、搬運），再選一個能說出名字的技巧——降階、攤還、換 data structure、pruning、vectorization——並用 scale curve 證明被換掉的是一條曲線而不是一個數字。當某段計算太慢、太貴或吃太多 memory 時使用。"
version: 1.1.0
author: Tsz Kin Lai (LaiTszKin), Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [performance, algorithms, complexity, data-structures, measurement]
    related_skills: [architecture-design-methodology, search-based-crash-reproduction]
---

# 演算法優化方法論

優化不是把 code 改快，而是**換掉 cost function**。同一件事在 n 秒完成與在 log n 秒完成，不是同一條曲線上的兩個點；把常數砍一半，只是把同一條曲線往下平移。分不清這兩件事的人，會在需要換曲線的地方去調 parameter。

## 先定義會用到的詞

- **cost function**：從 input 的規模對應到實際工作量。它有三個加數，分別是**工作量**（由演算法決定的 operation 次數）、**常數**（每一次 operation 有多貴，例如 cache、branch 與 configuration），以及**搬運**（data 的移動，例如 memory、disk 與 network）。
- **scale parameter**：真正驅動成本的那個量。它不是「file 數」，而是元素數、bit 長度、來回次數與 node 數。
- **hotspot**：佔總成本大部分的那條 call 路徑。hotspot 之外的優化只是修辭。
- **scale curve**：成本對規模的實測關係，至少要有兩個規模點；單點測量只能回答「現在多快」。
- **negative control**：證明測量器分得出差異，做法是同一份 code 跑兩次，看變異是不是小於你想偵測的幅度。

## Context

動手之前要先量清楚三件事。

1. **現在的曲線**：至少在 n 與 4n 各測一次，因為這一步決定你面對的是哪一類問題——常數慢（兩點的倍率不變），還是複雜度差（倍率爆開）。
2. **規模會長到多大**：n 的上限決定降階值不值得。如果 n 永遠不超過 32，`O(n²)` 的雙迴圈會勝過 hash table 的配置成本。
3. **正確性的依據**：既有的測試、invariant，以及差分用的 reference 實作。優化最容易破壞的是邊界，而邊界通常沒有人測。

順帶要確認的是：data 能不能重排（layout 優化需要它）、能不能用多核或 SIMD，以及 memory 的預算有多少。

## Goal

要交出四件產物：

1. **一條新的 scale curve**，而不只是「變快了」。它要能寫成 `O(n log n)`、`O(n)`、`O(n/64)` 這樣的名字。
2. **每一個改動都對應一個技巧名**。說不出技巧名，通常代表你調了 parameter，而不是換了結構。
3. **正確性**：同一組 input 得到同樣的 output，而差異（近似、精度、順序）要被證明可以接受，不是被忽略。
4. **核對**：memory、I/O 與平行度各自付出了什麼。工作量降下來而搬運升上去，常常只是換了買單的人。

## 三條主線

| 主線 | 症狀 | 出手 |
| --- | --- | --- |
| **降階** | 4n 的耗時是 n 的 10 倍以上 | 換演算法或 data structure，讓曲線的形狀改變 |
| **降常數** | 倍率正常，但每一個單位都貴 | layout、branch、configuration 與 vectorization；曲線不變，整體下移 |
| **減搬運** | 時間花在等待：memory miss、syscall、network 來回 | 批次、prefetch、壓縮表示，以及把計算搬到 data 旁邊 |

這個順序不是偏好，而是經濟：降階的收益隨 n 成長，降常數的收益固定，而減搬運的收益取決於距離。所以 n 會長大就先降階，n 到頂了再談常數。

## 技巧目錄

### 降階

| 技巧 | 什麼時候成立 | 什麼時候失效 |
| --- | --- | --- |
| **用 index 取代掃描**：hash table、B-tree、inverted index | 查詢次數多於插入，而 key 可以比較或可以 hash | 每次查詢都用不同的 key 而且只查一次，因為建 index 比掃描貴 |
| **用排序換結構**：先排序，再用雙指標或 binary search | data 已經排好，或者排序之後可以重複受益 | 只查一次 |
| **sliding window 或雙指標** 取代雙迴圈 | 條件對區間單調，也就是加入元素只會讓它更難滿足 | 條件非單調，需要滑動窗口加撤銷，或者改用 segment tree |
| **prefix sum 或 prefix product** | 大量區間查詢，而且沒有更新 | 有更新，要改用 Fenwick 或 segment tree |
| **segment tree 或 Fenwick** | 區間查詢與點更新交錯發生 | 只有少數查詢，直接掃就好 |
| **差分陣列** | 大量區間加，最後才求值一次 | 需要中途查詢 |
| **單調 stack 或單調 queue** | 要找「下一個更大」或滑窗極值 | 需要任意區間，要改用 sparse table |
| **離散化** | value 域巨大，但只有少量不同的 value | value 域本來就小 |
| **分治**（merge sort、CDQ、quickselect） | 問題可以切成互不重疊的子問題，而合併的成本低 | 合併比計算還貴 |
| **DP 加 memoization** | 子問題重複，而且可以從已解的子問題推導 | state 空間與 input 同階，等於沒省到 |
| **greedy 加排序**（區間排程、Huffman） | 可以證明交換律或最優子結構 | greedy 選不出全域最優，要改用 DP 或 LP |
| **union-find** | 動態連通性、離線合併 | 需要拆開，也就是不可撤銷 |

### 攤還與前處理

| 技巧 | 成立的條件 | 代價 |
| --- | --- | --- |
| **預計算**（建表、預掃一遍） | 同一份 data 被查很多次 | 冷啟動變慢，memory 上升 |
| **memoization** | pure function、parameter 域有限、重複率高 | cache 失效與 memory 成長，而不純的 function 會給錯答案 |
| **增量更新** | input 只小幅變動 | 要維護額外的聚合結構，而它容易與真實 state 漂移 |
| **惰性求值** | 大部分結果用不到 | debug 變難，memory 峰值難以預測 |
| **amortized 分析**（動態 array、均攤 O(1)） | 貴的 operation 會「付清」後面的便宜 operation | 單次最壞情況仍然貴，所以在有延遲上限時不適用 |

### Data structure 與 layout

| 技巧 | 什麼時候用 | 陷阱 |
| --- | --- | --- |
| **連續 array 取代 linked list** | 走訪多於插入 | 中間插入變貴，要改用 gap buffer 或分段 |
| **AoS 對 SoA** | SoA 用在只掃少數 field 的時候；AoS 用在整筆一起用的時候 | 跨 field 關聯查詢時，cache line 變多 |
| **open addressing 對 chaining** | 高 load factor、查詢多 | 刪除要用 tombstone |
| **bitset** | 稠密的 boolean 與集合運算 | 稀疏時浪費，要改用 Roaring bitmap |
| **arena 或 slab 配置** | 大量小 object、同一生命週期 | 成長時要搬遷，而 pointer 會失效 |
| **ring buffer** | 有界的串流與 log | 覆寫時要處理讀取者 |
| **結構化排序 key**（把多次比較壓成一次） | 比較成本高，例如 string 與複合 object | 需要額外空間 |

### 收窄 input domain 與 pruning

- **稀疏表示**：大部分是零的時候，只存非零的部分，例如 CSR 與 sparse vector。
- **量化與 bit 壓縮**：用整數域、定點數取代浮點，而 bit 寬度剛好夠用就好（`u8` 而不是 `usize`）。
- **branch and bound**：有可計算的下界，就剪掉整個子樹。
- **早退出**：命中的時候就回傳，但要先確認語意允許，而且不改變可觀察的結果。
- **近似**：sampling、Bloom filter、LSH、HyperLogLog，都是用誤差界換成本，所以必須寫出誤差界以及它失效的分佈。

### 平行與 vectorization

| 技巧 | 成立條件 | 失效條件 |
| --- | --- | --- |
| **分治或 map-reduce** | 子任務獨立，而合併的成本低 | 有全域 dependency，或者合併比計算貴 |
| **管線** | 階段之間可以重疊 | 階段長度不均，因為最慢的那一段決定吞吐 |
| **SIMD 或自動 vectorization** | data 連續、沒有 branch、沒有跨元素的 dependency | 有 gather、有 branch，或者 alias 不確定 |
| **無 branch 的寫法** | branch 難以預測，例如隨機條件 | branch 高度可預測時反而更慢 |
| **避免 false sharing** | 多 thread 寫不同的 variable | 過度 padding 浪費 memory |

**平行化不改變複雜度。** 16 核跑 `O(n²)` 仍然是 `O(n²)`，只是常數除以 16，而斜率不變，所以 n 一大就回到原點。

## 三份細節

- **`references/complexity.md`**：怎麼認出真正的 scale parameter、用兩點與四點量出階數、`O(n²)` 的四個來源與各自的換法、amortized 與最壞情況、DP 的三個條件、pruning、近似演算法的誤差界，以及什麼時候不該降階。
- **`references/structures.md`**：降常數的做法——cache 層級與 64 bytes 的 cache line、pointer chasing、AoS 與 SoA、配置與 arena、hash table 的三個旋鈕、bitset 與壓縮表示，以及讓自動 vectorization 成功的形狀。
- **`references/measure.md`**：讓「更快」可以被檢查——scale curve、hotspot 定位（包含往下找一層）、統計與 negative control、把等待與計算分開、七種假勝利，以及成本搬去哪裡了的核對表。

## 量測與證明

- **兩點以上才叫曲線**：n 與 4n。耗時乘 2 是線性，乘 4 是 `n log n` 或線性但常數變動，乘 16 是二次。單點測量只能回答「現在多快」。
- **同機、同 input、warmup、取中位數**：第一次跑包含載入與 JIT，而平均值會被尾巴拉走。
- **negative control**：同一份 code 跑兩次，看變異有多大；如果變異大於你想偵測的幅度，這次測量就無效。
- **看最壞情況**：平均快不代表 p99 快；data 分佈偏斜的時候，平均值只是給自己看的安慰。
- **報曲線，不報倍數**：「快 2.3 倍」在 n 變 10 倍之後，可能是「慢 4 倍」。
- **核對所有軸**：延遲、吞吐、memory、I/O 次數與正確性。如果某一個軸的勝利是靠另一個軸買單，要把它寫出來。

## 判斷標準

- 你能說出新的 cost function 嗎？說不出來，代表你只量到了一個數字。
- scale parameter 是什麼，而它會長到多大？
- 這個技巧的最壞情況是什麼，那個情況會不會出現？
- 正確性用什麼證明？近似演算法的誤差界在哪裡？
- 成本被搬去哪裡了，是時間換空間、CPU 換 I/O，還是延遲換吞吐？
- hotspot 真的在這條路徑上嗎？

## 不得做的事

| 不得做的事 | 原因 |
| --- | --- |
| 沒量就宣稱快 | 改動量與雜訊同階的時候，「快」只是回歸到平均值 |
| 只測一個規模點 | 這樣分不出被換掉的是曲線，還是只砍了常數 |
| 用平均值蓋掉尾巴 | p99 才是使用者的體驗，而平均值是給投影片的 |
| 稱之為「優化」卻把成本搬走 | memory 換時間也是交易，要說清楚是誰買單 |
| 在 hotspot 之外動手 | 讀起來很勤奮，但對總成本沒有影響 |
| 用平行化掩蓋演算法問題 | 斜率不變，所以核心數一用完就回到原點 |
| 用 cache 卻沒有失效條件 | cache 是最容易產生錯答案的優化 |
| 把 `O(n²)` 的常數調到能跑 | 這是延後付款，不是付款 |

## 五種特別的情況

- **成本在 I/O 或 network 上**：演算法優化沒有用；要做的是批次、prefetch，以及把計算搬到 data 旁邊。
- **n 很小而且永遠不會變大**：常數與 cache 行為決定一切，漸近沒有意義，此時可讀性比複雜度值錢。
- **需要精確的結果**：近似演算法不適用，除非能證明誤差界，而且誤差落在容忍範圍內。
- **compiler 已經優化過**：手動展開與手動 vectorization 常常無效，要先看 compiler 產出的 assembly 再動手。
- **data 的分佈未知**：先用生產樣本或最壞分佈量一次，否則你優化的是合成 input。

## 自檢

- 有兩點以上的 scale curve，而且改動前後都在。
- 每一個改動都說得出技巧名與新的 cost function。
- negative control 做過，而變異小於收益。
- 最壞情況（最差的 input 或最差的分佈）有量過，或者至少有界。
- memory、I/O 與平行度的代價都寫出來了。
- 正確性有依據：測試、invariant，或誤差界。
