---
name: manage-repo-knowledge-base
description: "建立或增量更新 repo 知識庫時，比對 AGENTS.md 的分支變化，只重判受影響的行。"
version: 2.2.0
author: Tsz Kin Lai (LaiTszKin), Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [repo-knowledge-base, agents-md, codebase-mapping, mermaid]
    related_skills: [architecture-design-methodology]
---

# 管理 repo 知識庫

script 從 syntax tree 找出候選分支，由 agent 判斷**走不同路徑時，caller 看見什麼差異**。已有知識庫時，先用 `--diff` 看差異，不要把舊表刪掉重建。

## 先定義會用到的詞

- **member**：workspace manifest 列出的單元，例如 cargo 的 crate 與 JS 的 package。
- **package root**：自己擁有入口點的目錄。深度不使它成為單元，入口點才使它成為單元。
- **branch**：caller 能夠看出來的決策分歧。
- **intent**：那一行的行為，也就是 caller 所看到的差異，用一句話寫。
- **study 區塊**：`<!-- study:begin -->` 與 `<!-- study:end -->` 之間的那一段。script 在裡面維護表格、比對記錄與引用。區塊外的內容由人維護。

## Context

動手之前要確認三件事。

1. **哪一個目錄**：member 或 package root，由入口點決定。根的 `AGENTS.md` 只放 index，不放 branch 表格。
2. **有沒有舊表**：讀該單元的 `AGENTS.md`。已有 `study` 表格就走增量更新；只有手寫內容才是首次建表。格式見 `assets/AGENTS.template.md`。
3. **掃描範圍**：沿用原本的單元、語言與 `--include-tests` 設定。用 `uv` 載入 grammar，別用系統的 `python3`。

## 用 uv 跑 script

在 terminal 將 `skill` 設為本 skill 的目錄，`unit` 設為要掃描的單元目錄。以下兩個函式只選符合該單元語言的一個，後文的 `scan` 指同一個函式。

Rust：

```bash
scan() { uv run --no-project --with tree-sitter --with tree-sitter-rust \
  python "$skill/scripts/branch_map_rust.py" "$unit" "$@"; }
```

TypeScript（含 TSX）：

```bash
scan() { uv run --no-project --with tree-sitter --with tree-sitter-typescript \
  python "$skill/scripts/branch_map_ts.py" "$unit" "$@"; }
```

首次建表用 `scan --write "$unit/AGENTS.md" --quiet`。script 會在手寫內容之後附加 `study` 區塊。讀取各行的 source，填寫「分支」、「行為（可觀察）」與「例子」，再按下文收尾。

## 已有知識庫：只重建受影響的部分

```bash
scan --diff "$unit/AGENTS.md"          # 唯讀，按 id 列出差異
scan --diff "$unit/AGENTS.md" --json   # 需要程式處理時改用這行，讀 summary 和 delta
```

`--diff` 會重掃整個單元，以磁碟上的表格為準，包含尚未 commit 的修改。增量的是表格、標註與 diagram，不是只掃 Git 列出的檔案。先看 `summary.limits` 和 `delta.baseline`，再決定哪些行需要讀 source。

- `legacy`：舊表只有引用，沒有上一輪的 source 指紋。先核對範圍、重複條件及未配對的行。若有可信的 `generated` commit，另看 `git diff <commit> -- <unit>`，檢查只改了結果的分支；沒有可信版本時，直接核對舊行為與目前的 source。舊版刪過的候選可能再出現。第一次 `--write` 會建立比對記錄，不必重填已配對且未變的標註。
- `snapshot`：可以比對上次寫入的指紋。若各組差異和 `pending` 都是空的，且相關 helper、設定或資料沒有改變，就不必重寫。

| `delta` | agent 要做的事 |
| --- | --- |
| `added` | 讀新位置。新行使用未曾分配的 id；若同時有 `removed`，先確認是否為搬檔或無法唯一配對的舊分支。 |
| `changed` | 對照 `before` 和 `previous_behaviour`。條件、所在路徑、被比對的值、分支內容或 purity 變動時，原 id 能配對就保留，但行為會清空。重新核對短名與例子。 |
| `moved` | script 更新行號並保留標註。若 diagram 引用了舊行號，也要更新引用。 |
| `removed` | 該 id 會進入 `retired`，不再使用。移除 diagram 中失效的 terminal，核對其他引用。 |
| `pending` | 寫入後仍缺行為的 id，包含上一輪未完成的行。不能只看 `added`。 |

確認差異後，執行 `scan --write "$unit/AGENTS.md" --quiet`，只處理待判斷的行。script 會保留 `## Selection paths`，由 agent 更新受影響的入口點。若 `removed` 異常多，先確認掃描範圍，別直接寫入。

**收尾**：確認每一行留白都是因為 caller 看不出差異後，才執行 `scan --write "$unit/AGENTS.md" --prune --quiet`。`--prune` 會移除上次已列出而行為仍空白的候選，記住其指紋；未變的候選不會每次重新出現。本次才新增或改變的行會留給 agent 判斷。最後再跑一次 `--diff`，確認沒有遺漏，並 render 改過的 diagram。

## 讀取掃描結果

- `scan --json` 列出所有候選。`path_condition` 是所在語法結構帶來的條件，例如 `else if (b)` 要先滿足 `!(a)`。它不推導所有提前回傳、跨函式效果或 `switch` fall-through。`?` 表示可能提前回傳，不一定是 `Err`。
- `machine!` 的 transition table 每個 cell 一行，`site` 指向該列。不能展開的 macro 計入 `macros_unexpanded`。若行為由 helper、設定或資料表決定，仍要核對這些來源；即使 `--diff` 為空，也不能據此斷言行為不變。
- `--select`、`--max-files`、`--max-branches` 只供局部查閱，不能搭配 `--diff` 或 `--write`。`--allow-parse-errors` 可供診斷，有 parse error 時不能比對或寫表。
- exit `0` 表示執行成功，是否有差異要看輸出。`1` 表示參數、範圍或表格有問題，`2` 是缺少 parser，`3` 是找不到單元或檔案，`4` 是讀取或解析失敗。出錯時保留舊表，不得當成零個分支。

## 七欄，誰填哪一欄

表頭由 script 寫死，也就是 `| id | 分支 | 行為（可觀察） | 觸發（引用） | site | 例子 | notes |`；欄名不符時，script 會拒絕寫入。

| 欄 | 誰填 | 內容 |
| --- | --- | --- |
| `id` | script | `B01` 起，永不重編 |
| 分支 | agent | 短名，兩三個字 |
| **行為（可觀察）** | **agent** | caller 看到的差異，一句話；這是唯一需要判斷的欄 |
| 觸發（引用） | script | 原始條件或對應的分支標記（如 `!(a)`、`(default)`） |
| `site` | script | `path:line` |
| 例子 | agent | 一個具體 input 或 state，會走到這一支 |
| `notes` | script 填 `pure`、`state` 或 `impure`，agent 可補 | `cross:`、`unreachable`、`contradicts:` |

## 標 intent 的判斷標準

一行值得留，是因為**caller 能說出它走了哪一邊**：response 或 status code、field、side effect（寫、送、發、刪）、disk 上的 file、metric，或者 failure mode。

查證後確認 caller 看不出差異，才留空交給 `--prune`。典型的是 log level、內部 cache 命中、防禦性的 `assert`、公開面不可能觸發的 null check，以及只換了內部 helper 的條件。分類與措辭在 `references/branches.md`。

`notes` 的三個 value 是對條件直接讀取內容的靜態判斷，不代表已追蹤所有資料來源：

- **`pure`**：未發現外部讀取。若條件使用區域 variable，要確認其值如何取得。
- **`state`**：觸發讀 `self.*` 或 `this.*`，所以要說明是哪一個 field，以及那個 state 在別處被設定。
- **`impure`**：觸發讀了 call 之外的東西，例如 configuration、clock 或別的 module。**這種行的觸發回答不完**，`notes` 要補上缺的擁有者，不要裝作它由 input 決定。

## Diagram

每一個入口點畫一張 `flowchart`，node 的 id 來自分支表，而表格的每一行恰好是一個 terminal。形狀、template、可攜性，以及「render 不了就不是 diagram」，都在 `references/diagrams.md`。

## 不得做的事

| 不得做的事 | 原因 |
| --- | --- |
| 手改 `id`、`site`、觸發、`branch-map` 或 `retired` 記錄 | 下一次比對要靠這些欄位識別分支與已排除的候選 |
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
