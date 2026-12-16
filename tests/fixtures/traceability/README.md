# traceability 的範例

`tests/test_traceability.py` 把這個目錄複製到暫存 repo（feature 要在 git 裡才算），跑 hook 產生 `docs/product/traceability.md`，跟 `expected-traceability.md` 比。

- 領域模型：三個實體，`成員角色（項目裡的一個人）` 用全名或括號前的名稱引用都認；通則與 code fence 裡的不算
- use case：PJ-UC10 排在 PJ-UC02 後；PR-UC03 的 code fence 裡那行不算
- feature：Feature、Rule、場景、Examples 的 tag 都算；doc string 裡的不算
- 規則表：`agent/tests/aide/checks.md` 只有表頭含「對應規則」的那張表算
