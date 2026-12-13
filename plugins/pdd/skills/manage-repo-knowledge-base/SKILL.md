---
name: manage-repo-knowledge-base
description: "建立與維護 repo 的知識庫：script 把掃到的 branch 連引用寫進 AGENTS.md 的 study 區塊，agent 只替每一行說出 caller 看到什麼；說不出來的行就是假 branch。當知識庫要建立、要刷新，或要判斷哪些目錄該有一份時使用。"
version: 2.1.0
author: Tsz Kin Lai (LaiTszKin), Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [repo-knowledge-base, agents-md, codebase-mapping, mermaid]
    related_skills: [architecture-design-methodology]
---

# 管理 repo 知識庫

知識庫裡值錢的只有 branch 表格，而表格該由機器寫：script 把掃到的 branch 連同引用寫進去，agent 只負責回答一個問題，也就是**caller 看到什麼**。回答不出來的行就是假 branch。

## 先定義會用到的詞

- **member**：workspace manifest 列出的單元，例如 cargo 的 crate 與 JS 的 package。
- **package root**：自己擁有入口點的目錄。深度不使它成為單元，入口點才使它成為單元。
- **branch**：caller 能夠看出來的決策分歧。
- **intent**：那一行的行為，也就是 caller 所看到的差異，用一句話寫。
- **study 區塊**：`<!-- study:begin -->` 與 `<!-- study:end -->` 之間的那一段。裡面由 script 寫，外面由人寫，而外面永遠不會被動。標記沿用舊名，因為既有的 repo 已經寫入了。

## Context

動手之前要確認三件事。

1. **哪一個目錄**：member 或 package root，由入口點決定。根的 `AGENTS.md` 只放 index，不放 branch 表格。
2. **第一次寫，還是重跑**：重跑是安全的（見下）；如果 file 裡已經有標註，先看一眼上一輪標了什麼。
3. **script 能不能跑**：用 `uv`，不要用系統的 `python3`。

## 三件事

**一、掃描並寫表。** script 讀 syntax tree，把每一個 decision point 的逐字 predicate、`path:line` 與 purity 寫進 `study` 區塊的表格，而它只寫機器證明得出來的事。`machine!` 的 declaration 是例外，因為它是讀得懂的 macro：整個 body 就是一張 transition table，所以每一個 cell 都寫成一行（`Open => { Suspend => Suspended }`，`site` 指到那一列所在的行）。其他 macro 的 body 不展開，計入 `# limits` 的 `macros_unexpanded`。

**二、標 intent。** 打開表格，替每一行填「行為（可觀察）」與「例子」。這是整件事裡唯一需要判斷的部分。

**三、收尾。** 用 `--prune` 刪掉沒有 intent 的行，因為它們是假 branch；然後依表格畫出選擇路徑的 diagram。

## 用 uv 跑 script

```bash
# Rust
uv run --with tree-sitter --with tree-sitter-rust \
    python scripts/branch_map_rust.py <unit> --write <unit>/AGENTS.md

# TypeScript
uv run --with tree-sitter --with tree-sitter-typescript \
    python scripts/branch_map_ts.py <unit> --write <unit>/AGENTS.md

# 標完之後，刪掉沒有 intent 的行
uv run --with tree-sitter --with tree-sitter-rust \
    python scripts/branch_map_rust.py <unit> --write <unit>/AGENTS.md --prune
```

- **要用 `uv`，不要用 `python3`。** uv 自己抓 parser 的版本，不受本機 interpreter 與已安裝 package 影響；直接用 `python3` 跑，常見的結果是找不到 grammar 並以 exit 2 結束，而那不是「這個目錄沒有 branch」。
- `--write PATH` 只改 `study` 區塊；file 不存在就建一份，而遇到有人手寫的內容時附加，不覆寫。
- 不帶 `--write` 時只印到 stdout，加 `--json` 則給機器讀。
- `--include-tests` 才會掃測試；`--max-files` 與 `--max-branches` 可以截斷。

## 七欄，誰填哪一欄

表頭由 script 寫死，也就是 `| id | 分支 | 行為（可觀察） | 觸發（引用） | site | 例子 | notes |`；改動任何一個欄名，下一次重跑就會把它當成另一張表。

| 欄 | 誰填 | 內容 |
| --- | --- | --- |
| `id` | script | `B01` 起，永不重編 |
| 分支 | agent | 短名，兩三個字 |
| **行為（可觀察）** | **agent** | caller 看到的差異，一句話；這是唯一需要判斷的欄 |
| 觸發（引用） | script | 逐字 predicate |
| `site` | script | `path:line` |
| 例子 | agent | 一個具體 input 或 state，會走到這一支 |
| `notes` | script 填 `pure`、`state` 或 `impure`，agent 可補 | `cross:`、`unreachable`、`contradicts:` |

## 重跑是安全的

- **同一個 `site`、同一個 predicate**：`id` 與你寫的每一格都保留。
- **行號移動**（上面插了一行）：`id` 與標註都留著，`site` 自動更新。
- **predicate 改了**：`id` 留著，行為清空，`notes` 記 `predicate changed`，而那一行要重新判斷。
- **branch 消失**：那一行刪掉，`id` 進 `<!-- retired: … -->`，永不再用。
- **`study` 區塊之外**：一個 byte 都不動。

## 標 intent 的判斷標準

一行值得留，是因為**caller 能說出它走了哪一邊**：response 或 status code、field、side effect（寫、送、發、刪）、disk 上的 file、metric，或者 failure mode。

標不出來的行就是假 branch，`--prune` 會刪掉它。典型的是 log level、內部 cache 命中、防禦性的 `assert`、公開面不可能觸發的 null check，以及只換了內部 helper 的條件。分類與措辭在 `references/branches.md`。

`notes` 的三個 value 決定你能寫到多確定：

- **`pure`**：觸發只讀 parameter，所以「當 X，caller 看到 Y」是完整的。
- **`state`**：觸發讀 `self.*` 或 `this.*`，所以要說明是哪一個 field，以及那個 state 在別處被設定。
- **`impure`**：觸發讀了 call 之外的東西，例如 configuration、clock 或別的 module。**這種行的觸發回答不完**，`notes` 要補上缺的擁有者，不要裝作它由 input 決定。

## Diagram

每一個入口點畫一張 `flowchart`，node 的 id 來自分支表，而表格的每一行恰好是一個 terminal。形狀、template、可攜性，以及「render 不了就不是 diagram」，都在 `references/diagrams.md`。

## 不得做的事

| 不得做的事 | 原因 |
| --- | --- |
| 手改 `id`、`site` 或觸發 | 那是 script 的 output；手改之後，下一次重跑會把你改的當成另一條 branch |
| 留著標不出 intent 的行 | 它就是假 branch；留著只讓表格看起來完整，實際上不可用 |
| 手動重編號 | diagram 的 terminal 與所有引用都指向別的 branch，而且不會報錯 |
| 把 script 的 stdout 貼進 `AGENTS.md` | 那是下界與處置清單，不是表格 |
| 動 `study` 區塊之外的手寫內容 | 那一部分是有維護者的 |
| 順手修 code | 這份地圖是唯一的改動 |
| 未 render 就接受 mermaid | lint 不是 render |

## 四種特別的情況

- **語言沒有 parser**：只能人工。表格由人寫，但格式相同，`id`、觸發與 `site` 照樣要有。
- **行為住在 data 裡**（policy table、routing table、registry）：掃描看起來很稀疏，而那份稀疏本身就是資訊。
- **沒有入口點也沒有 manifest 的目錄**：它不成為一個單元，屬於上面那一份。
- **只有單一 branch 的目錄**：合併到父層那一份。

## 自檢

- 每一個入口點都有 default 行，也就是什麼都不匹配時走的那一支。
- 每一行的「行為」都寫得出 caller 看到什麼。
- 沒有標 intent 的行：零。
- `impure` 的行，`notes` 寫出了缺的擁有者。
- 表格的每一個 `id` 在 diagram 上恰好是一個 terminal。
- 每一個 mermaid 區塊都 render 過。
