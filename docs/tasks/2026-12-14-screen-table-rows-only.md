---
type: ticket
status: dispatched
repo: dev-checks
session: backend-dc-screen-rows
dispatched_at: 2026-12-14T18:46:03
---
# 重新確認的守衛：「畫面」一節只比表格列

主題歸：mini-16 (3)（協調 session 名稱，回報與提問用 SendMessage 傳給它）
角色：backend
範圍：v0.15.0 加的重新確認檢查（`checks/project_skeleton.py` 一帶）、它的測試與 README
契約：不用改
風險：低（只縮小「畫面」一節的比對範圍，錯了 faninsights 的 commit 會被擋或放行，協調看得到）

authorized: 「應該是先改usecase 和確認圖. 但是這時要多一個確認. 要確認後才派工」「要」（2026-12-14，使用者對 mini-16 (3)）
解讀（可駁回）：「畫面」一節的需求是表格（哪一步、哪個畫面、哪個 example），表格外的說明句講的是工具怎麼讀這張表，改說明句不算需求變更。

## 一句話

v0.15.0 起「畫面」一節任何一字有變都要重新確認。協調把 faninsights QA-UC02「畫面」一節的說明句從「預覽版每一步的 `Prefer` 帶不到」改成文件區現況時被擋（docs/product/use-cases/QA-UC02-問項目進度.md:69），而那句不是需求。本單讓「畫面」一節只比表格的資料列。

## 這一步要改

1. 「畫面」一節的比對只取 markdown 表格的資料列（表頭與分隔列也算表格的一部分，改欄名要擋）；表格外的段落不比
2. 主流程、例外流程、業務規則照舊整節比
3. README 寫明「畫面」一節只比表格

實際路徑：改已確認 use case「畫面」一節表格外的說明句 → commit 通過；改表格一格 → 擋
寫入端：無
驗收分派：執行者自驗
手冊：不適用（開發工具）
資源：手機 無；頻道 無；併主幹 收尾規則；閘門 無；等 無

## 最容易漏的地方

- 表格外寫了一列不在表格裡的步驟（例說明句帶「第 2 步畫的是…」）：照規則不比，README 寫明需求要寫進表格
- 一節有兩張表：兩張都要比

## 不要做

- 不改 faninsights 的檔；打 tag 由協調做

## 驗收

1. 測試：已確認 use case 只改「畫面」說明句 → 綠；改表格一格 → 紅；改表頭欄名 → 紅；兩張表改第二張 → 紅
2. 把協調暫存的 QA-UC02 改動（說明句一句）套到 faninsights 主 checkout 的工作區跑本分支 hook → 綠；不提交，跑完還原
3. 全套測試綠

## 進度
- 18:46 session-window：派出 backend-dc-screen-rows
