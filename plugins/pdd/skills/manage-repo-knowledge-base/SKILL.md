---
name: manage-repo-knowledge-base
description: "建立與維護 repo 的知識庫：腳本把掃到的分支連引用寫進 AGENTS.md 的 study 區塊，agent 只替每一行說出呼叫者看到什麼；說不出來的行就是假分支。當知識庫要建立、要刷新，或要判斷哪些目錄該有一份時使用。"
version: 2.0.0
author: Tsz Kin Lai (LaiTszKin), Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [repo-knowledge-base, agents-md, codebase-mapping, mermaid]
    related_skills: [architecture-design-methodology]
---

# 管理 repo 知識庫

知識庫裡值錢的只有分支表格。表格該由機器寫：腳本把掃到的分支連引用寫進去，agent 只負責回答一個問題——**呼叫者看到什麼**。回答不出來的行，就是假分支。

## 先定義會用到的詞

- **成員**：workspace manifest 列出的單元（cargo 的 crate、JS 的 package）。
- **套件根**：自己擁有入口點的目錄。深度不使它成為單元，入口點才使它成為單元。
- **分支**：呼叫者能看出來的決策分歧。
- **意圖**：那一行的「行為（可觀察）」——呼叫者看到的差異，一句話。
- **study 區塊**：`<!-- study:begin -->` 與 `<!-- study:end -->` 之間。裡面由腳本寫，外面是人手寫的，永不被動。標記沿用舊名，既有 repo 已經寫入。

## Context

動手之前確認三件事。

1. **哪一個目錄**：成員或套件根，由入口點決定。根 `AGENTS.md` 只放索引，不放分支表。
2. **第一次寫還是重跑**：重跑是安全的（見下）；若檔案裡已有標註，先看一眼上一輪標了什麼。
3. **腳本能不能跑**：用 `uv`，不要用系統的 `python3`。

## 三件事

**一、掃描並寫表。** 腳本讀語法樹，把每個決策點的逐字謂詞、`path:line`、purity 寫進 `study` 區塊的表格。它只寫機器能證明的事。`machine!` 的宣告是例外地讀得懂的巨集：它整個 body 就是一張轉移表，所以每一個格都寫成一行（`Open => { Suspend => Suspended }`，`site` 指到那一列所在的行）。其他巨集的 body 不展開，計入 `# limits` 的 `macros_unexpanded`。

**二、標意圖。** 打開表格，替每一行填「行為（可觀察）」與「例子」。這是整件事裡唯一需要判斷的部分。

**三、收尾。** `--prune` 刪掉沒有標意圖的行（它們是假分支），然後依表格畫選擇路徑圖。

## 用 uv 跑腳本

```bash
# Rust
uv run --with tree-sitter --with tree-sitter-rust \
    python scripts/branch_map_rust.py <unit> --write <unit>/AGENTS.md

# TypeScript
uv run --with tree-sitter --with tree-sitter-typescript \
    python scripts/branch_map_ts.py <unit> --write <unit>/AGENTS.md

# 標完之後，刪掉沒有意圖的行
uv run --with tree-sitter --with tree-sitter-rust \
    python scripts/branch_map_rust.py <unit> --write <unit>/AGENTS.md --prune
```

- **用 `uv`，不要用 `python3`。** uv 自己抓解析器版本，不受本機解譯器與已裝套件影響。直接用 `python3` 跑，常見結果是找不到 grammar、以 exit 2 結束——那不是「這個目錄沒有分支」。
- `--write PATH` 只改 `study` 區塊；檔案不存在就建一份；有人手寫的內容時附加，不覆寫。
- 不帶 `--write` 時只印到 stdout；加 `--json` 給機器讀。
- `--include-tests` 才掃測試；`--max-files`／`--max-branches` 可截斷。

## 七欄，誰填哪一欄

| 欄 | 誰填 | 內容 |
| --- | --- | --- |
| `id` | 腳本 | `B01`…，永不重編 |
| 分支 | agent | 短名，兩三個字 |
| **行為（可觀察）** | **agent** | 呼叫者看到的差異，一句話。**唯一需要判斷的欄** |
| 觸發（引用） | 腳本 | 逐字謂詞 |
| `site` | 腳本 | `path:line` |
| 例子 | agent | 一個具體輸入或狀態，會走到這一支 |
| `notes` | 腳本填 `pure`／`state`／`impure`；agent 可補 | `cross:`、`unreachable`、`contradicts:` |

## 重跑是安全的

- **同一 `site`、同一謂詞**：id 與你寫的每一格都保留。
- **行號移動**（上面插了一行）：id 與標註都留著，`site` 自動更新。
- **謂詞改了**：id 留著，行為清空、`notes` 記 `predicate changed`——那一行要重新判斷。
- **分支消失**：那一行刪掉，id 進 `<!-- retired: … -->`，永不再用。
- **`study` 區塊之外**：一個 byte 都不動。

## 標意圖的判準

一行值得留，是因為**呼叫者能說出它走了哪一邊**：回應或狀態碼、欄位、副作用（寫、送、發、刪）、磁碟上的檔案、指標、失敗模式。

標不出來的，就是假分支，`--prune` 會刪掉它。典型：日誌等級、內部快取命中、防禦性 `assert`、公開面不可能觸發的空值檢查、只換了內部 helper 的條件。分類與措辭在 `references/branches.md`。

`notes` 的三個值決定你能寫多確定：

- **`pure`**：觸發只讀參數，所以「當 X，呼叫者看到 Y」是完整的。
- **`state`**：觸發讀 `self.*`／`this.*`；要說明是哪個欄位、狀態在別處設定。
- **`impure`**：觸發讀了呼叫之外的東西（設定、時鐘、別的模組）。**這種行的觸發回答不完**，`notes` 要補上缺的擁有者，不要裝作由輸入決定。

## 圖

每個入口點一張 `flowchart`，節點 id 來自分支表：表格的每一行恰好是一個終點。形狀、模板、可攜性、以及「渲染不了就不是圖」，都在 `references/diagrams.md`。

## 禁區

| 不得做的事 | 為什麼 |
| --- | --- |
| 手改 `id`、`site`、觸發 | 那是腳本的輸出；手改之後下一次重跑會把你改的當成另一條分支 |
| 留著標不出意圖的行 | 它就是假分支；留著讓表格看起來完整、實際上不可用 |
| 手動重編號 | 圖的終點與所有引用都指向別的分支，而且不會報錯 |
| 把腳本 stdout 貼進 `AGENTS.md` | 那是下界與處置清單，不是表格 |
| 動 `study` 區塊之外的手寫內容 | 那是有維護者的部分 |
| 順手修程式 | 地圖是唯一的改動 |
| 未渲染就接受 mermaid | lint 不是 render |

## 邊界

- **沒有解析器的語言**：只有人工。表格由人寫，但格式相同——`id`、觸發、`site` 照樣要有。
- **行為住在資料裡**（政策表、路由表、註冊表）的 repo：掃描看起來很稀疏，那份稀疏是資訊。
- **沒有入口點也沒有 manifest 的目錄**：不成立為單元，屬於上面那一份。
- **單一分支的目錄**：合併到父層那一份。

## 自檢

- 每個入口點都有 default 行（什麼都不匹配時走的那一支）。
- 每一行的「行為」都寫得出呼叫者看到什麼。
- 沒有標意圖的行：零。
- `impure` 的行，`notes` 寫出了缺的擁有者。
- 表格的每個 id 在圖上恰好是一個終點。
- 每個 mermaid 區塊都渲染過。
