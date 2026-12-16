---
type: ticket
status: dispatched
session: backend-dc-spec-landing
repo: dev-checks
maps_to: [賦能]
dispatched_at: 2026-12-16T13:26:14
---
# 暫定與裁定落回規格：落點行、規格 commit 帶編號、反向索引

主題歸：mini-16 (3)（協調 session 名稱，回報與提問用 SendMessage 傳給它）
角色：backend
範圍：`checks/ticket_format.py`（結案的單要有「落點：」）、新增 commit-msg 檢查（動到規格檔要帶編號）、新增反向索引產生器（像 `story_map_diagram.py` 一樣產生並比對）、`.pre-commit-hooks.yaml`、README、`tests/` 與 fixtures
契約：不適用（dev-checks 本身）
對應：賦能（之後改程式的人看得到前面的決定；使用者看不到）
風險：中（新守衛會擋各項目的 commit；判定寬了會擋到不該擋的）
舊版 app 相容：不適用

authorized: 「就是變更和決定沒有同步到規格」「要」「這個先查一下主流做法」「要」（2026-12-16，使用者對協調 mini-16 (3)；最後的「要」回答「第 14 題要照修正後的做法做嗎？內容是三項：『落點：』加結案守衛、commit 動到規格就要帶編號、自動產生反向索引」）

## 一句話

暫定與使用者裁定常只寫在單子進度，規格與測試沒有，之後改的人看不到。做三道檢查：結案的單列出落點、動到規格的 commit 帶編號、從既有連結產生「實體或規則被誰碰到」的反向索引。

## 資訊與規則

1. 落點（`ticket-format` 加一項）：
   - 對象：檔頭 `status: closed` 且檔名日期 2026-12-17 起的單
   - 要有一節或一行以「落點：」開頭。內容是逐條「<暫定或裁定一句> → <檔路徑>[#場景或規則編號]」，或「<一句> → 不放：<理由>」，或整行「落點：無」
   - 列的檔路徑要存在於 repo（路徑不存在就紅）
   - 例子：`- 只有一個 agent 不畫分頁 → agent/tests/features/agent_list.feature#單一 agent`
2. 規格 commit 帶編號（新 commit-msg hook，名稱你定）：
   - commit 動到 `docs/product/use-cases/`、`**/*.feature`、規則表（各項目以設定指定路徑，預設 `docs/agents/*/rules*.md` 與 `agent/tests/*/checks.md`，以 README 為準）時，訊息要含單子檔名日期主題（`2026-12-17-xxx`）或規則編號（`R-\d+`）或 use case 編號（`[A-Z]{2}-UC\d+`）
   - 自動產生區塊的變更（story-map-diagram 等）不算
3. 反向索引（新 hook，名稱你定）：
   - 輸入：`docs/product/domain-model.md` 的實體與規則、各 use case 的「動到的實體與規則」行、feature 的 `@<UC>` 標籤與場景名、規則表的承接欄（有的項目才讀）
   - 產出：`docs/product/traceability.md`，一個實體或規則一節，列碰到它的 use case、feature 場景、規則與檢查；由 hook 產生，跟算出來的不同就紅（同 story-map-diagram 的做法）
   - 引用了模型沒有的實體照現有 `project-skeleton` 擋，不重複擋
4. README 寫三項的判定與例子；規則原文在 dave 的流程文件（不抄進來）

## 最容易漏的地方

- commit-msg 判定掃到自動產生的區塊：每次重產地圖都要帶編號，會擋到正常 commit
- 反向索引沒有決定論排序：每台機器產出順序不同，hook 永遠紅
- 舊單（12-17 之前結案）被新規則擋：只看日期 12-17 起的
- faninsights、healthy、tp1999 的 docs/product 形狀不同：沒有規則表的項目不能因此紅

實際路徑：各項目 pre-commit → dev-checks hooks（ticket-format、commit-msg 新檢查、反向索引）
寫入端：反向索引只由 hook 寫
驗收分派：執行者自驗
手冊：不適用（開發工具）
資源：手機 無；頻道 無；併主幹 照收尾規則；閘門 無；等 無

## 不要做

- 不改各項目 repo（升版與跑 `--all-files` 由協調另派）
- 不打 tag

## 驗收

1. fixtures：結案單沒有「落點：」紅、「落點：無」綠、落點路徑不存在紅、12-16 結案的舊單綠。會紅：判定寬了或窄了
2. fixtures：commit 動到 feature 而訊息沒編號紅、帶 `R-012` 綠、只動自動產生區塊綠。會紅：誤擋或漏擋
3. 在 faninsights 的一份副本跑反向索引：產出含「項目成員」實體，列出至少 AG-UC01 以外碰到它的 use case；連跑兩次輸出相同。會紅：漏連結或順序不定
4. dev-checks 全部測試與 pre-commit 綠；併 main 並 push，傳 [完成] 後停

## 進度
- 13:26 session-window：派出 backend-dc-spec-landing
