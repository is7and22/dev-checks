---
type: ticket
status: closed
session: backend-dc-use-case-entities
repo: dev-checks
maps_to: [賦能]
dispatched_at: 2026-12-10T18:24:47
closed_at: 2026-12-10T18:33:25
closed_sha: 68abc32
---
# project-skeleton：已確認的 use case 要有「動到的實體與規則」一行，實體要在 domain-model.md

主題歸：dave-99（協調 session 名稱，回報與提問用 SendMessage 傳給它）
角色：backend
範圍：`checks/project_skeleton.py` 加一條檢查、`tests/test_project_skeleton.py`、故意寫壞的範例檔、README 的 project-skeleton 一節
對應：賦能（開發者工具，使用者看不到）
風險：低（只加一條格式檢查，不改既有檢查）

## 一句話

標「已確認」的 use case 要有一行「動到的實體與規則：」，列出它碰到的實體（與規則編號）；列的每個實體都要是 `docs/product/domain-model.md` 裡的一節。缺這一行、或引用了模型裡沒有的實體，就擋下 commit，訊息寫出是哪份檔、哪個實體、模型裡有哪些實體。

authorized: 「要. 建立領域模型要用哪一個skill?storymap?」（2026-12-10 18:24，使用者問領域模型放地圖前後之後）
範圍解讀（可駁回）：放進 project-skeleton，認「確認狀態：」的方式用上一張抽出的共用函式；實體名的寫法（例：模型裡一個實體一個 `## ` 標題，use case 那一行用頓號或逗號分隔，規則編號 R-、AIDE-R- 開頭的不當成實體）由你定，寫進 README；domain-model.md 不存在而有已確認的 use case，也算紅

實際路徑：項目 pre-commit → project-skeleton → `docs/product/use-cases/*.md`、`docs/product/domain-model.md`
寫入端：無
驗收分派：執行者自驗
手冊：不適用（開發者工具）
資源：手機 無；頻道 無；併主幹 自己的分支併 main；閘門 無；等 無

## 驗收

1. 範例檔：已確認而缺這一行（紅）、引用模型沒有的實體（紅）、沒有 domain-model.md（紅）、已確認而且實體都在模型裡（過）、未確認而缺這一行（過）
2. 測試綠，README 補說明；既有範例檔要補的照上一張的做法補，補完原測試要驗的東西不變

## 最容易漏的地方

- faninsights 正在另一張單寫 domain-model.md 與這一行；實體名的寫法要跟它對齊。開工先看 faninsights `docs/tasks/2026-12-10-dev-test-data.md` 的進度有沒有寫實體名的格式，沒有就照你定的寫進 README，回報時附上，我轉過去

## 不要做

- 不改既有檢查的行為
- 不打 tag

## 進度
- 18:24 session-window：派出 backend-dc-use-case-entities
- 18:28 backend-dc-use-case-entities：faninsights `2026-12-10-dev-test-data.md` 進度還沒寫實體名格式，照下面自定，寫進 README
- 18:28 backend-dc-use-case-entities：完成。`check_use_case_entities` 接在測試資料檢查之後，確認狀態行用 `confirmed_status_at` 認
  - 格式：模型 fence 外每個 `## ` 標題一個實體，標題「名稱（說明）」時括號前的名稱也認；use case 取 fence 外第一行 `動到的實體與規則：`（前面可有 `- `），頓號、逗號、分號分隔，括號裡不切，每項去掉括號說明與反引號；`(大寫字母-)*R-數字` 當規則編號跳過
  - 暫定：只列規則編號、沒有實體也過（寧可漏擋不誤擋；要擋再加）；未確認的 use case 不查這一行，也不查它引用的實體（草稿可能引用還沒建模的實體）
  - 範例檔 `tests/fixtures/use-case-entities/`：UC01 缺這一行（紅）、UC02 引用「報表」（紅，只報這一個）、UC03 沒有 domain-model.md（紅）／有模型（過）、UC04 未確認缺這一行（過）；把呼叫拿掉時 9 個新測試轉紅
  - 既有範例檔：上兩組已確認的 8 份在檔尾補「動到的實體與規則：帳號」，兩個測試類別 setUp 寫只有「## 帳號」的模型；補在檔尾，原測試斷言的行號不動
  - `python3 -m unittest discover -s tests -t .` 234 個綠；ruff 綠
  - 對 faninsights main 試跑：PJ-UC02、PJ-UC04 會紅（缺這一行、缺 domain-model.md）。PR-UC03、PR-UC04 寫「確認狀態：內容已確認」，不是「已確認」開頭，三條已確認檢查都不查它們（既有行為，本單沒改）
- 18:31 backend-dc-use-case-entities：協調決定同一張單再改兩處，已改
  - 只列規則編號、沒有實體的改成紅：「已確認的 use case 動到的實體一行只有規則編號：<檔>:<行>（至少列一個實體，…）」；原本暫定的「只列規則編號也過」作廢，`test_rules_only_passes` 改成 `test_rules_only_fails`
  - 確認狀態的值做成白名單：fence 外第一行確認狀態要以「已確認」或「未確認」開頭，其他寫法印「確認狀態要寫「已確認」或「未確認」開頭：<檔>:<行>（寫的是「…」）」。沒有確認狀態行的檔不查（協調沒要求）。認法抽成 `status_line`，`confirmed_status_at` 改用它，行為不變
  - 既有測試 `test_value_must_start_with_confirmed` 原本斷言「尚未已確認」「部分已確認」會過，照這次決定改成：仍不報未決問題，但被白名單擋；「未確認」照舊會過
  - 242 個測試綠，ruff（project_skeleton 與它的測試）綠；把白名單的呼叫拿掉時新測試轉紅
  - 掃 faninsights origin/main（c7e235b）`docs/product/use-cases/` 現有寫法與建議改成的值。建議的理由：本檢查把「已確認」當成可以開工，下面這些都還有開工條件沒到位，或使用者沒確認過

    | 檔 | 現在 | 建議改成 |
    |---|---|---|
    | AC-UC04 | 由協調依 account_list 與 account_manage 兩份 feature 檔寫成 | 未確認（由協調依兩份 feature 檔寫成，使用者還沒確認） |
    | DC-UC01、DC-UC02、PJ-UC01、PJ-UC03、PR-UC03、PR-UC04、PR-UC05、RP-UC01 | 內容已確認（…）；開工條件缺… | 未確認（內容 <日期> 使用者確認；開工條件缺…），條件到位才改已確認 |
    | PJ-UC02、PJ-UC04 | 已確認（…） | 不用改；但要補動到的實體一行與 domain-model.md |
    | PR-UC01、PR-UC02 | 未確認 | 不用改 |
    | AC-UC02、QA-UC01、QA-UC02 | 沒有確認狀態行 | 白名單不查；要不要規定每份都有，協調決定 |

  - healthy：這台機器上找不到 repo（`~/projects`、`~/worktrees` 沒有，只在別的筆記看到它部署在遠端主機），所以沒掃
- 18:33 backend-dc-use-case-entities：協調決定每份 use case 都要有確認狀態行，已加。code fence 外沒有這一行的檔印「缺確認狀態：<檔>（code fence 外加一行「- 確認狀態：未確認」，值用「已確認」或「未確認」開頭）」
  - 既有測試沒有確認狀態行的 use case 補「確認狀態：未確認」：goal-level 範例檔 7 份補在檔尾（原斷言的行號不動）、UseCaseTagTest 的 `use_case` 與 `test_heading_inside_fence_does_not_end_header` 的檔頭補一行。兩個 `test_status_line_inside_fence_ignored` 在 fence 後補一行未確認，原本驗的「fence 裡的已確認不算」不變
  - 白名單測試 `test_no_status_line_not_checked` 改成 `test_no_status_line_fails`；`test_line_inside_fence_ignored` 改成驗「缺確認狀態」而不是驗值
  - 242 個測試綠，ruff 綠
  - faninsights main 會多紅三份：AC-UC02、QA-UC01、QA-UC02 缺確認狀態
- 18:33 session-window：結案 backend-dc-use-case-entities @ 68abc32
