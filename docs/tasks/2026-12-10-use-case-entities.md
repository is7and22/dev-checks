---
type: ticket
status: dispatched
session: backend-dc-use-case-entities
repo: dev-checks
maps_to: [賦能]
dispatched_at: 2026-12-10T18:24:47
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
