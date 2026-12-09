---
type: ticket
status: closed
session: backend-use-case-confirmed-no-open
repo: dev-checks
maps_to: [賦能]
dispatched_at: 2026-12-09T23:05:13
closed_at: 2026-12-09T23:08:50
closed_sha: 271de03
---
# project-skeleton：標「已確認」的 use case 不能還有未決問題

主題歸：dave-99（協調 session 名稱，回報與提問用 SendMessage 傳給它）
角色：backend
範圍：`checks/project_skeleton.py` 加一條檢查、`tests/test_project_skeleton.py`、故意寫壞的範例檔、README 的 project-skeleton 一節
對應：賦能（開發者工具，使用者看不到）
風險：低（只加一條格式檢查，不改既有檢查）

## 一句話

use case 標「已確認」就表示可以開工、實作中不必停下來問。所以標「已確認」的 use case 不能還有「## 未決問題」一節，內文也不能有「未定」字樣；有就擋下 commit，訊息說出是哪份、哪一行。

authorized: 「要」（2026-12-09，回答開工前要齊的條件與「dev-checks 擋已確認而仍有未決問題的 use case」）；理由原話「因為要自主運行才行」
範圍解讀（可駁回）：放進 project-skeleton，跟上一張「目標層級」同一處，不另開 hook id；項目升 tag 就生效

## 這一步要改

1. 認「已確認」：檔頭（第一個 `## ` 之前）的 `確認狀態：` 行，值以「已確認」開頭（冒號全形半形都收，前面可以有 `- `）。沒有這行或值不是「已確認」開頭的不查
2. 已確認的檔：有 `## 未決問題` 標題就紅；第一個 `## ` 之後、fence 外的內文出現「未定」也紅，各報一行，含檔案路徑與行號
3. 掛進 `check()`，沒有 `docs/product/use-cases/` 的項目直接通過；只看檔名形如 `<編號>-<名稱>.md` 的（沿用目標層級檢查的檔名判斷）
4. 故意寫壞的範例檔放 `tests/fixtures/use-case-confirmed-open/`：會紅三份（已確認且有未決問題一節、已確認且內文有「未定」、已確認且兩者都有）；會過三份（已確認且乾淨、未確認而有未決問題一節、已確認而「未定」只在 fence 裡）
5. README 的 project-skeleton 一節補一句

實際路徑：項目 `pre-commit run project-skeleton` → `project_skeleton.main` → 新檢查讀 `docs/product/use-cases/*.md` → 違規時結束碼 1
寫入端：無，只讀 use case 檔
驗收分派：執行者自驗（格式檢查，不開 qa）
手冊：不適用（開發者工具）
資源：手機 無；頻道 無；併主幹 執行端照收尾規則；閘門 無；等 無

## 驗收

1. 範例檔三份壞的各紅一次，訊息有檔案與行號；三份好的過。會紅：只查標題不查「未定」，或把未確認的也擋了
2. 用 `pre-commit try-repo` 對 faninsights main 跑 project-skeleton，結果寫進進度：現在應該綠（已確認的四份 PJ-UC01 到 PJ-UC04、PR-UC04 沒有未決一節）；在其中一份加一節「## 未決問題」再跑，紅
3. 全部測試綠

## 最容易漏的地方

- 「確認狀態：未確認」也含「確認」兩字：用「包含已確認」判斷會把「未確認」以外的寫法漏掉或誤判，只認值的開頭是「已確認」
- 「未定」出現在 mermaid 或程式碼 fence 裡（例如流程圖節點文字）也被擋，正常的檔反而紅
- 檔頭的確認說明本身寫到「未定」（例「原本未定，已定案」）：只查第一個 `## ` 之後

## 不要做

- 不判斷未決問題的內容，不用模型判語意
- 不打 tag（收尾規則：協調決定），不改任何項目的設定
- 發現非改既有檢查不可，停下來回報

## 進度
- 23:05 session-window：派出 backend-use-case-confirmed-no-open
- 23:07 backend-use-case-confirmed-no-open：完成。`checks/project_skeleton.py` 加 `check_use_case_confirmed_open` 掛進 `check()`；範例檔六份在 `tests/fixtures/use-case-confirmed-open/`（三紅三過）；README 補說明
  - 暫定：「確認狀態：」行認全檔 fence 外第一行，不限檔頭（faninsights 已確認的五份都把這行寫在「## 例外流程」一節，只認檔頭會一份都認不出來）；「未定」照單子只查第一個 `## ` 之後，跳過確認狀態那行本身。已回報協調，要改成只認檔頭再改
  - 驗收 1：六份範例檔各一條測試，壞的訊息含檔案與行號，好的無輸出，綠
  - 驗收 2：`pre-commit try-repo` 對 faninsights origin/main（9d9497d）跑 project-skeleton：Passed（已確認的 PJ-UC01～04、PR-UC04 都認得）；在 PJ-UC01 末尾加「## 未決問題」再跑：紅，印「已確認的 use case 還有未決問題一節：docs/product/use-cases/PJ-UC01-註冊項目.md:79」
  - 驗收 3：`python -m unittest discover -s tests -t .` 204 個綠；ruff 沒有新增問題（剩下的都是既有的）
  - diff 審查：風險低，不開
- 23:08 session-window：結案 backend-use-case-confirmed-no-open @ 271de03
