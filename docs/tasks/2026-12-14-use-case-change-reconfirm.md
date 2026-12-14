---
type: ticket
status: dispatched
repo: dev-checks
session: backend-dc-reconfirm
dispatched_at: 2026-12-14T17:56:43
---
# 已確認的 use case 改了內容，確認狀態要改成待確認

主題歸：mini-16 (3)（協調 session 名稱，回報與提問用 SendMessage 傳給它）
角色：backend
範圍：`checks/project_skeleton.py`（或新 hook，由執行端定）、它的測試與 README
契約：不用改
風險：中（守衛寫錯會恆綠，改了已確認的需求照樣過，不會有錯誤訊息）

authorized: 「應該是先改usecase 和確認圖. 但是這時要多一個確認. 要確認後才派工」「要」（2026-12-14，使用者對 mini-16 (3)，回覆四條做法的第 1 條：已確認的 use case 改了主流程、例外或「畫面」表而確認狀態沒更新，dev-checks 擋）
解讀（可駁回）：比對 commit 前後；「待確認」成為確認狀態的合法值。

## 一句話

需求變更改成兩階段：先改 use case、使用者確認、才派工。目前 use case 標「已確認」後再改內容，標記不會失效。本單讓 commit 時擋下「改了已確認 use case 的需求段落，確認狀態卻沒變」。

## 已經有的

- `checks/project_skeleton.py:128-131`：`CONFIRMED` 只收特定開頭的確認狀態值，目前有「已確認」「未確認」
- use case 的段落：主流程、例外流程、`## 畫面` 表；圖是 `story-map-diagram` 產生的（`<!-- story-map-diagram：自動產生 -->` 區塊）

## 這一步要改

1. 確認狀態的合法值加「待確認」（寫法例「確認狀態：待確認（變更：…）」）
2. 新檢查：staged 版與 HEAD 版比較，HEAD 是「已確認」、而主流程、例外流程或 `## 畫面` 一節有變、確認狀態那一行沒變 → 紅，訊息說改成「待確認（變更：…）」或使用者確認後更新「已確認（日期 原話）」
3. 只改自動產生的圖、措辭以外的其他段（例「測試資料」「未決問題」以外的附註）不擋；哪些段算需求段落寫進 README
4. HEAD 沒有這個檔（新 use case）不適用

實際路徑：協調改已確認的 use case 主流程 → commit 被擋，提示改成待確認
寫入端：無
驗收分派：執行者自驗
手冊：不適用（開發工具）
資源：手機 無；頻道 無；併主幹 收尾規則；閘門 無；等 無

## 最容易漏的地方

- pre-commit 拿到的是工作區檔，要比的是 HEAD：用 `git show HEAD:<path>`；不在 git 的情境（CI 跑 `--all-files`）不能誤紅也不能恆綠，行為寫清楚
- 只比全文會把自動重產的圖當成需求變更：比段落，排除自動產生區塊

## 不要做

- 不改既有 use case 檔
- 打 tag 由協調做

## 驗收

1. 測試：已確認的 use case 改主流程一步而確認狀態不變 → 紅；同時改成「待確認（變更：…）」→ 綠；只重產圖 → 綠；改「畫面」表一格 → 紅；新檔 → 不適用
2. 第 1 項每個紅案例各自先看過它紅，再看過它綠
3. faninsights 主 checkout 跑新 rev 的 `pre-commit run --all-files` 綠
4. 中級：進度有「diff 審查：」一段

## 進度
- 17:56 session-window：派出 backend-dc-reconfirm
