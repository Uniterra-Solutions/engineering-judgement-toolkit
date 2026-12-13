# Layout 與 data structure：降常數的具體手法

在同一條階數曲線上，常數可以差一個數量級，而差異幾乎都來自同一件事：**data 放在哪裡，以及走過去要幾步**。

## 先建立規模感

| 層級 | 大約容量 | 命中成本 | 錯過的代價 |
| --- | --- | --- | --- |
| register | 幾十個 word | 0 | — |
| L1 | 32 到 64 KB | 約 4 cycles | — |
| L2 | 256 KB 到 1 MB | 約 12 cycles | — |
| L3 | 數 MB 到數十 MB | 約 40 cycles | — |
| main memory | GB | — | 約 100 到 300 cycles |
| disk 或 network | — | — | 10⁵ 到 10⁶ cycles |

**一個 cache line 是 64 bytes。** 你抓一個 `u64`，實際被搬動的是 8 個，所以「每一筆 data 多大」比「有幾筆 data」更決定常數。

由此的推論是：同一份 data 走兩趟，比走一趟但每一步都 miss 便宜；而走兩趟勝過走一趟 miss 的前提，是第二趟還在 cache 裡。

## Pointer chasing

- **linked list、tree，以及用 `Box` 或 `Rc` 包裝的 object**：每一次 `next` 都是一次可能的 miss，而且無法 prefetch，因為位址要到上一個 node 才知道。
- **array 加 index**：位址可以算、可以 prefetch、可以 vectorize。絕大多數「`Vec` 比 `LinkedList` 快十倍」的傳說都來自這裡。
- **插入必須發生在中間的時候**：用 gap buffer、chunked array 或 B-tree，而不是 linked list。
- **pointer chasing 的正當用途**：data 量大到無法搬遷，例如 node 大小不一、生命週期不同。

## AoS 與 SoA

```text
AoS: [x0 y0 z0][x1 y1 z1][x2 y2 z2]        // 整筆一起用的時候好
SoA: [x0 x1 x2 …][y0 y1 y2 …][z0 z1 z2 …]  // 只掃單一 field 的時候好
```

- **只讀一兩個 field 的掃描用 SoA**：一次 cache line 會帶進 8 個有用的 value，而不是 2 個。
- **整筆 object 一起處理用 AoS**：少一次位址計算，也少一份配置。
- **hot 與 cold 分裂**：把「每次都用」的 field 與「只在 error 路徑用」的 field 分開放，因為 error 處理的 field 不該佔用熱路徑的 cache line。

## 配置是隱形成本

- **每一次 `malloc`、`Box::new` 或 `Vec::push` 的成長**，都可能是 syscall 級的成本，例如 arena 邊界與 page mapping。
- **arena、slab 或 pool**：同一生命週期的小 object 一起配置、一起釋放；代價是「不能單獨釋放」，所以要確認語意允許。
- **預先 `reserve`**：知道上限就一次配到位，避免成長時搬遷，也就是 amortized `O(1)` 的那一次尖峰。
- **配置熱點要看 allocator**：`malloc` 佔比高的時候，換 data structure 往往比換 allocator 有效。

## Hash table 的三個旋鈕

| 旋鈕 | 選擇 | 影響 |
| --- | --- | --- |
| load factor | 0.5 到 0.7（open addressing） | 高於 0.8 的時候探測長度爆開 |
| collision 處理 | open addressing（對 cache 友善）或 chaining（對刪除友善） | open addressing 的刪除需要 tombstone，長期會退化 |
| hash function | 快而且分佈均勻（SipHash、xxHash、FxHash） | 太簡單會被 hash flood 攻擊，太慢則勝過線性掃描 |

- **知不知道 key 的來源，決定 hash function**：內部的整數 key 用便宜的，而外部的 string key 要用抗碰撞的，否則最壞的 `O(n)` 是可以被觸發的。
- **小 table 不要用 hash**：n 小於 8 到 16 的時候線性掃描更快，因為 hash 計算與 pointer chasing 的成本超過 8 次比較。

## bitset 與壓縮表示

- **稠密的 boolean**（存在性、去重、集合運算）用 bitset：一個 word 可以做 64 個判斷，交集就是 `AND`。
- **稀疏的情況**用 Roaring bitmap 或排序 array，因為 bitset 在稀疏時等於把 memory 變成垃圾。
- **整數序列**用 varint 或 delta encoding：時間戳與遞增 id 的壓縮比常常超過 10 倍，代價是隨機存取要解碼。
- **量化**：用 `u8`、`u16` 或定點數取代 `f64`，memory bandwidth 直接減半或減到四分之一，前提是 value 域與精度都被證明過。

## SIMD 友善的形狀

自動 vectorization 失敗的常見原因，按出現頻率排列：

1. **loop 內有 branch**，尤其是難以預測的那種。做法是拆成兩個 loop，或者先 partition。
2. **alias 不確定**，也就是兩個 pointer 可能指向同一塊。做法是用能表達「不重疊」的 type 或語言機制。
3. **跨元素 dependency**，例如前一個結果餵給下一個。做法是改成兩階段，先算區域和，再算 prefix。
4. **gather**，也就是用 index 跳著取。做法是重排 data 成連續的，先排序再掃描。

**排序加掃描**常常比「按 index 跳著取」快一個數量級，即使多了一次排序。

## 四種不該動 layout 的情況

- **data 量小於一個 cache page**：layout 優化沒有東西可以優化。
- **compiler 或 runtime 已經處理過**：JIT 與 managed runtime 的 object layout 不在你的控制內，硬改通常徒勞。
- **可讀性與可移植性會壞**：手寫的對齊與 padding 會在不同平台失效，所以要先確認這條路徑真的是 hotspot。
- **跨語言的邊界**：FFI 或 serialization 邊界上的 layout 改動，會被轉換成本吃掉。

## 判斷標準

- hotspot 路徑上的每一次 data 存取，用的是「算出來的位址」，還是「追 pointer」？
- 一個 cache line 帶進來的 data，有幾成真的被用到？
- 配置在熱路徑上嗎？能不能一次配到位？
- 這條路徑有 branch 嗎？那個 branch 可預測嗎？
- 改動之後，memory 用量上升多少，而那是誰買單？
