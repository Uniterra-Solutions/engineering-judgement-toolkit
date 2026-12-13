<!-- pdd:manage-repo-knowledge-base：表格與 generated 行由 script 寫，agent 只填「分支」、「行為」與「例子」；表頭由 script 決定，不要改。 -->
<!-- 節名的語言跟著 repo 的文件語言；這份模板用英文節名，中文 repo 請照譯，識別字保留原文。 -->

# {單元名稱}

<!-- study:begin -->
## Branches

| id | 分支 | 行為（可觀察） | 觸發（引用） | site | 例子 | notes |
| --- | --- | --- | --- | --- | --- | --- |
| `B01` | {短名} | {呼叫者看到什麼} | `{逐字謂詞}` | `{path}:{line}` | {一個具體輸入} | pure |
| `B02` | {default} | {什麼都不匹配時呼叫者看到什麼} | `{上面那些謂詞都不成立}` | `{path}:{line}` | {什麼都不匹配的輸入} | pure |

## Selection paths

```mermaid
flowchart TD
  E1(["{入口，呼叫者發出的呼叫}"])
  P1{"{逐字謂詞}<br/>{path}:{line}"}
  B01["B01 {短名}"]
  B02["B02 {default}"]
  E1 --> P1
  P1 -- "yes" --> B01
  P1 -- "no" --> B02
```

<!-- generated: <40 字元 commit> @ <YYYY-MM-DD> -->
<!-- study:end -->
