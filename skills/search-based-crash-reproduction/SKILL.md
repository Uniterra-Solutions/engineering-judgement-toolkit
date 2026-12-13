---
name: search-based-crash-reproduction
description: "把報來的崩潰變成一句可執行的 assertion，再從 code 與數學反推出能走到那個結果的路徑：assertion 由結果表述，路徑由 guard 反推，反推不了才退化成有界搜尋。當失敗已知而觸發未知時使用。"
version: 1.1.0
author: Tsz Kin Lai (LaiTszKin), Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [debugging, reproduction, oracle, constraint-solving, search]
    related_skills: [algorithmic-optimize-methodology, architecture-design-methodology]
---

# 搜尋式崩潰重現

先立 assertion，再找路徑：assertion 定義了「重現」是什麼，而路徑是證明這個 assertion 可以被滿足的東西。兩者一旦顛倒——先猜機制，再找證據——搜到的永遠是那個猜測的副本。

## 先定義會用到的詞

- **assertion（oracle）**：一個可執行的謂詞，回答「重現了沒有」；它由**結果**表述，不由路徑表述。
- **fingerprint**：assertion 裡被判定的那一組可觀察量，也就是 exception 的 type 與 message、stack trace 的關鍵 frame、error code、assert id 或 revert selector。
- **guard**：決定一條路徑能不能走的那個謂詞，而反推的對象就是它。
- **condition chain**：從入口到失敗點，每一個 guard「要往哪一邊、需要 input 滿足什麼」串成的序列。
- **negative control**：另一個失敗；assertion 對它必須為假。

## Context

- **報告本身**：message、stack trace、error code 與重現步驟。它足夠寫出 fingerprint，卻從來不夠寫出 input。
- **一個紅的 commit 與一個綠的 commit**：綠的那一個在搜尋開始之後最容易丟。
- **失敗是不是機器可觀察的**：如果不可觀察，就要先讓它可觀察（見 `references/oracle.md`），否則每一次查詢都會回「找不到」。
- **空間有沒有界**：可重建的初始 state、動作字母表，以及凍結的 clock、時區、隨機與外部 dependency。
- **code 在哪**：失敗點的 `path:line`，以及從入口到那裡的 call 路徑。

## Goal

要交出三件產物：

1. **assertion**：在紅的 commit 上失敗、在綠的 commit 上通過，並且對 negative control 為假。
2. **condition chain**：從入口到失敗點，每一個 guard 一行——要它為真或為假，input 必須滿足什麼——並且附上 `path:line`。
3. **input**：一組最小、落在宣告空間之內、依 condition chain 構造出來的 input 或 event 序列，以及把它固定下來的那個測試。

這三件產物合起來有五項可以被檢查：assertion 在紅的 commit 上失敗、assertion 在綠的 commit 上通過、negative control 為假、condition chain 每一步都有引用、pin 在 unfixed 上失敗而在 fixed 上通過。

## assertion 先立

**一、由結果表述。** assertion 讀的是 caller 拿得到的東西，也就是回傳 value、exception、status code 與寫入的 bytes。一個讀內部 state 的 assertion，等於把猜測的機制寫進了前提：它證明「這條路徑存在」，卻不證明「這個結果存在」。

**二、negative control 現在就建。** 另一個 bug 的 stack trace、另一條 revert 路徑，或另一個 code path 上的同症狀，都可以拿來當它。事後才建的控制，只會證實你已經相信的東西。

**三、紅綠都要驗。** 只在綠的 commit 上通過的 assertion，可能只是「沒有 exception」；只在紅的 commit 上成立的 assertion，可能把 bug 的 message 當成了規格。

強度分三級，先認出你要的是哪一級：

| 級 | 斷定的是什麼 | 什麼時候用 |
| --- | --- | --- |
| 1 | 同一個結果：type、message 與 status code | 重現的最低要求 |
| 2 | 同一個失敗點：`site` 的 `file:line` | 要 pin 的時候，因為 message 會改，位置不會亂跑 |
| 3 | 同一個機制：同一條 guard 缺失 | 修完之後要防復發的那個測試 |

第 3 級的 assertion 已經含了機制，所以它只能在 condition chain 建立之後寫，不能當成搜尋的起點。

## 反推：從失敗點往上

對失敗點所在的每一層問三句話：

1. 要在這裡失敗，上一層傳進來的是什麼——是 value 的範圍、type，還是 state？
2. 那個東西要成立，上一個 guard 得往哪一邊？
3. 這樣一路退到入口，第一段 input 長什麼樣？

每退一層寫一行，condition chain 就是這個序列。這一步用讀的、用算的，而不用跑的；可逆謂詞的清單、從條件解出 input 的手法，以及不可逆時的退化路徑，都在 `references/constraints.md`。

## 什麼時候退化成搜尋

condition chain 的某一段不可逆、或者讀不到的時候：

- hash、encryption、signature 與 serialization 格式的內部；
- 外部 state：時間、隨機，以及別的服務；
- 沒有 source code 的 dependency；
- 某個 guard 所依賴的 data 要到 runtime 才存在。

退化之前要先把可以反推的部分做完，因為那部分通常把空間削掉一個數量級。剩下的部分按成本排序：enumerate（小空間）、bounded sampling（大空間、淺路徑），然後是 guided search（長路徑）。空間、seed 與 budget 這三樣只對 sampling 有意義，所以它們出現在這裡，而不出現在最前面。

## 可達性與可滿足性要分開答

- **可滿足但不可達**：條件能夠成立，但是前面的 guard 把它排除了。那並不是這條路徑——要嘛換一條路徑，要嘛那個 guard 本身就是缺陷。
- **可達但不可滿足**：路徑走得通，但是 condition chain 的某一段在合法 input 之下做不到。那個 bug 需要一個不合法的 state，而這件事本身就是一個發現。
- **兩者都成立**才是重現。

## 最小化

反推得到的通常只是「滿足約束」，而不是「最小」。所以要逐項刪：拿掉一個 input 元素，重跑 assertion，仍然失敗就保留這個刪除。

縮減前的版本要留下來當審計，因為它是唯一能說明「這條路徑為什麼不是別的」的東西。

## 判斷標準

- assertion 能被一個不知道機制的人執行嗎，也就是它只讀結果而不讀內部？
- condition chain 的每一步都有 `path:line` 嗎？沒有的那一步，是讀過的還是推的？
- input 落在宣告空間之內嗎？如果不在，就先修空間的宣告。
- negative control 真的為假嗎？它為真，就代表 assertion 抓到的是更一般的東西。
- 同一個 assertion 在 fixed commit 上通過嗎？

## 不得做的事

| 不得做的事 | 原因 |
| --- | --- |
| 先假設機制再找證據 | 「我覺得是 race」之後的每一次搜尋，都在驗證那句話 |
| 用內部 state 當 assertion | 這是循環論證：它證明路徑存在，不證明結果存在 |
| 把「不是預期結果」當 assertion | 任何 bug 都滿足它 |
| 只驗紅、或只驗綠 | 紅與綠各自都能造出假的 assertion |
| 事後才建 negative control | 那只會證實已經相信的結論 |
| 用「找不到」當結論 | 找不到證明某個宣告錯了——空間太窄、assertion 太寬，或者路徑判斷錯——要指名是哪一個 |
| 把 seed 當 input | seed 只在產生它的 generator 版本旁邊才有意義 |
| 宣稱已經修好 | pin 與 guard 是產物，修不修是人對取捨的決定 |

## 五種特別的情況

- **失敗只在生產 data 之下出現，而那份 data 拿不到**：結論是「不可重現」加上「讓它可重現所需的最小可觀察量」，而不是偽造一份 data。
- **崩潰不可觀察**（靜默的 error、data 損壞）：先在邊界上記一次、核對一次，把它變成可觀察的，再談重現。
- **concurrency 與時序**：只有凍結 clock 與 scheduling 才有重播；做不到就換一條路徑，把 race 變成單執行緒下的順序問題。
- **第三方 dependency 的 bug**：condition chain 到 dependency 的邊界為止，pin 在邊界上，不進去看別人的 implementation。
- **修完仍然失敗的案例是另一個缺陷**：兩個都留，兩個都 pin。

## 自檢

- assertion 在紅綠兩邊都跑過，結果如預期。
- negative control 為假。
- condition chain 每一行都有引用，而不可逆的那一段有標出來。
- input 是最小的，而縮減前的版本有留。
- pin 從乾淨的 clone 跑得起來：unfixed 失敗、fixed 通過。
- `BUG-<n>-<slug>.md` 的四節都答了，而且「為什麼」指名了缺失的那一個 guard。
