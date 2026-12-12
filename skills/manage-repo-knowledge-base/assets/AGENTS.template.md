<!-- pdd:manage-repo-knowledge-base 使用的模板。合併規則與各節規則：references/agents-md.md。
     節名的語言跟著 repo 的文件語言：這份模板用英文節名，中文 repo 請照譯，識別字保留原文。 -->

# {單元名稱}

<!-- study:begin -->
## Scope

<一段話：呼叫者從這個目錄得到什麼。說它在產品裡的職責，不是它的內部結構。這段話若對兄弟目錄也成立，
就是寫得太泛，對讀者沒有用。>

## Entry points

| 入口點 | 呼叫方式 | 位置 |
| --- | --- | --- |
| <種類：HTTP／CLI／匯出的函式／事件> | <呼叫者實際發出的呼叫> | `{path}:{line}` |

## Branches

| id | 分支 | 行為（可觀察） | 觸發（引用） | site | 例子 | notes |
| --- | --- | --- | --- | --- | --- | --- |
| `B01` | {短名} | {呼叫者看到什麼} | `{逐字謂詞}` + config `{key}={default}`（`{path}:{line}`） | `{path}:{line}` | {一個具體輸入} | |
| `B02` | <default 路徑——永不省略> | {什麼都不匹配時呼叫者看到什麼} | {上面那些謂詞都不成立} | `{path}:{line}` | {什麼都不匹配的輸入} | default |

## Selection paths

```mermaid
flowchart TD
  E1(["{呼叫}"])
  P1{"{逐字謂詞}<br/>{path}:{line}"}
  B01["B01 {短名}"]
  B02["B02 {default}"]
  E1 --> P1
  P1 -- "yes" --> B01
  P1 -- "no" --> B02
```

## Invariants and traps

- {今天成立、改一下就會壞的規則} — 執行於 `{path}:{line}`
- <沒有人執行、但程式假設成立的規則> — not enforced

## Verify

```
{最便宜的、真的能跑起這個目錄的命令}
<一套針對這個單元的測試>
```

## Nested package roots

| 路徑 | 子層擁有的入口點 |
| --- | --- |
| `{path}/` | {子層擁有的入口點} |

`沒有——這是葉節點；沒有更深的單元擁有入口點。`

## Provenance

- generated: `<40 字元 commit>` @ `<YYYY-MM-DD>`
- by: `pdd:manage-repo-knowledge-base`
<!-- study:end -->
