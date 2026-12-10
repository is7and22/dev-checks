---
type: ticket
status: closed
session: backend-dc-use-case-test-data
repo: dev-checks
maps_to: [賦能]
dispatched_at: 2026-12-10T18:16:35
closed_at: 2026-12-10T18:20:45
closed_sha: a274d18
---
# project-skeleton：標「已確認」的 use case 要有「測試資料」一節

主題歸：dave-99（協調 session 名稱，回報與提問用 SendMessage 傳給它）
角色：backend
範圍：`checks/project_skeleton.py` 加一條檢查、`tests/test_project_skeleton.py`、故意寫壞的範例檔、README 的 project-skeleton 一節
對應：賦能（開發者工具，使用者看不到）
風險：低（只加一條格式檢查，不改既有檢查）

## 一句話

use case 標「已確認」就可以開工，所以驗收要用的資料也要先設計好。標「已確認」的 use case 一定要有「## 測試資料」一節，而且這一節不是空的；沒有就擋下 commit，訊息說出是哪份檔案，並寫明這一節要寫什麼（主流程與每個例外流程用到的資料、由哪支腳本建、建在哪個環境）。

authorized: 「好.要確保使用者地圖有設計數據.」（2026-12-10 18:15，使用者問派工前有沒有先建地圖與設計數據之後）
範圍解讀（可駁回）：放進 project-skeleton，跟「已確認不能有未決問題」同一處，認「確認狀態：」行的方式照那條（`check_use_case_confirmed_open`）；不檢查表格內容對不對

實際路徑：項目 pre-commit → project-skeleton → `docs/product/use-cases/*.md`
寫入端：無
驗收分派：執行者自驗
手冊：不適用（開發者工具）
資源：手機 無；頻道 無；併主幹 自己的分支併 main；閘門 無；等 無

## 驗收

1. 範例檔：已確認而沒有這一節（紅）、已確認而這一節是空的（紅）、已確認而且有內容（過）、未確認而沒有這一節（過）
2. 測試綠，README 補上說明

## 最容易漏的地方

- faninsights 現在已確認的 use case 都還沒有這一節，正在另一張單補；這條上了 tag 之後，faninsights 升版前要先補完，所以不要打 tag（打 tag 由協調決定）

## 不要做

- 不改既有檢查的行為
- 不打 tag

## 進度
- 18:16 session-window：派出 backend-dc-use-case-test-data
- 18:20 backend-dc-use-case-test-data：project-skeleton 加 `check_use_case_confirmed_test_data`，確認狀態行的認法抽成 `confirmed_status_at` 與未決問題那條共用（行為不變）；新範例檔 `tests/fixtures/use-case-test-data/` 四份照驗收 1 分紅與過；README 補說明；`python -m unittest discover -s tests -t .` 217 條綠
- 18:20 backend-dc-use-case-test-data：暫定：既有範例檔 `use-case-confirmed-open/XX-UC04`、`XX-UC06` 是「已確認而且乾淨」的例子，檔尾各補一段測試資料，讓它們在新檢查下仍然乾淨（不補的話 test_confirmed_clean 會被新檢查打紅，測的意圖不變）
- 18:20 backend-dc-use-case-test-data：暫定：「不是空的」認成節內有一行不是空白也不是標題（表格、清單、code fence 都算）；節到下一個 `# ` 或 `## ` 為止
- 18:20 backend-dc-use-case-test-data：風險低，不開 diff 審查；沒打 tag
- 18:20 session-window：結案 backend-dc-use-case-test-data @ a274d18
