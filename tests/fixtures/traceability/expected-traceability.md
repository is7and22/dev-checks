# 反向索引

<!-- traceability：自動產生，不要手改。更新：TRACEABILITY_WRITE=1 pre-commit run traceability --all-files -->

查一個實體或規則被哪些 use case、場景、檢查碰到。來源：docs/product/domain-model.md、docs/product/use-cases/ 的「動到的實體與規則：」、feature 檔的 @use case 與 @規則 標籤、規則表的「對應規則」或「承接」欄。

## 實體

### 項目

- 規則：R-102
- use case：PJ-UC02 加成員與改角色
  - 場景：backend/tests/features/members.feature「小美把陳顧問加進來」
  - 場景：backend/tests/features/members.feature「不是成員查不到」
  - 場景：backend/tests/features/members.feature「角色值」
- use case：PJ-UC10 封存項目
  - 場景：backend/tests/features/members.feature「角色值」

### 成員角色（項目裡的一個人）

- 規則：R-10、R-106
- use case：PJ-UC02 加成員與改角色
  - 場景：backend/tests/features/members.feature「小美把陳顧問加進來」
  - 場景：backend/tests/features/members.feature「不是成員查不到」
  - 場景：backend/tests/features/members.feature「角色值」
- use case：PJ-UC10 封存項目
  - 場景：backend/tests/features/members.feature「角色值」

### 工作項目

- 規則：R-071
- use case：PR-UC03 以工作項目看進度
  - 場景：agent/tests/features/work_items.feature「以 Project 的列為單位回答」
  - 場景：agent/tests/features/work_items.feature「沒有規則標籤」

## 規則

### AIDE-R-026

- use case：PR-UC03 以工作項目看進度

### R-10

- 實體：成員角色（項目裡的一個人）

### R-070

- use case：PR-UC03 以工作項目看進度
- 場景：agent/tests/features/work_items.feature「以 Project 的列為單位回答」
- 檢查：agent/tests/aide/checks.md C-042
- 檢查：agent/tests/aide/checks.md C-043

### R-071

- 實體：工作項目
- 場景：agent/tests/features/work_items.feature「以 Project 的列為單位回答」
- 檢查：agent/tests/aide/checks.md C-043

### R-102

- 實體：項目
- use case：PJ-UC10 封存項目

### R-106

- 實體：成員角色（項目裡的一個人）
- use case：PJ-UC02 加成員與改角色
- 場景：backend/tests/features/members.feature「不是成員查不到」

<!-- /traceability -->
