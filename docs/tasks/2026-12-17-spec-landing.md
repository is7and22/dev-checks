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
- 13:35 backend-dc-spec-landing：三道檢查寫完：ticket-format 加落點、新 hook spec-commit-ref（commit-msg）、新 hook traceability；全部測試 413 條綠（含真 pre-commit 框架與真 git commit 的 commit-msg），本 repo pre-commit 綠
- 13:35 backend-dc-spec-landing：驗收 3 在 faninsights origin/main 副本跑：領域模型沒有「項目成員」，對應的實體是「成員角色」，產出列 13 個 use case（AG-UC01 以外，如 PJ-UC01、PJ-UC02、PR-UC03）；換 PYTHONHASHSEED 連跑兩次 cmp 相同。faninsights 207 張單跑新 ticket-format 全綠
- 13:35 backend-dc-spec-landing：暫定：檔名沒有日期的結案單不查落點（單子寫「檔名日期 12-17 起」，沒日期的舊檔不該被新規則弄紅）
- 13:35 backend-dc-spec-landing：暫定：「落點：」有項目後遇到空行就停（落點寫在進度段裡時，後面的進度行不被當成落點而誤擋）
- 13:35 backend-dc-spec-landing：暫定：spec-commit-ref 的 use case 編號用 [A-Z]+-UC\d+（跟 project-skeleton 一致，比單子寫的兩個字母寬）；merge commit 不查（git merge 也跑 commit-msg，不跳過會擋到帶進規格變更的 merge）；空行與行尾空白的變化不算動到
- 13:35 backend-dc-spec-landing：暫定：反向索引的規則表連結欄認「對應規則」或「承接」（各項目都沒有叫「承接」的欄，faninsights 的檢查清單用「對應規則」）；場景的規則只認 @R- tag，Rule: 名稱裡的編號不算
- 13:44 backend-dc-spec-landing：diff 審查：唯讀子代理；本 repo 沒有 CLAUDE.md 也沒指定審查 skill（收尾規則寫技術 skill 無，照 ruff 與既有測試），所以沒載 skill。必修 2 已修：(1) 裝 commit-msg 後沒寫 stages 的 hook 會在 commit-msg 階段再跑、forbidden-text 掃到 commit 訊息而擋 commit → ticket-format、forbidden-text、project-skeleton、story-map-diagram、traceability 加 stages [pre-commit, pre-push, manual]，框架測試驗訊息含 pattern 也能 commit（加回 commit-msg 會紅）；(2) 反向索引編號數字相同（R-012 與 R-12）時排序落回 set 順序、換 hash seed 輸出不同 → 排序 key 加原字串，補六個 seed 的測試。可修 6 已修：落點路徑停在中文標點、「無」可接句號或括號、子清單不算一條、只錯落點時不印標籤提示、絕對路徑與跑出 repo 擋、補 staged 與工作目錄不同的測試。不修 3：amend 限制（README 已寫）、use case 用 listdir 跟 story-map-diagram 一致、ruff UP032 是既有風格
- 13:44 backend-dc-spec-landing：全部測試 407 條綠，本 repo pre-commit 綠；ruff（不含 UP）新檔全綠
- 13:44 backend-dc-spec-landing：暫定：既有四支 hook 加 stages [pre-commit, pre-push, manual]（新 commit-msg hook 帶出的副作用；保留 pre-push 與 manual，只排除訊息階段）
- 13:44 backend-dc-spec-landing：協調注意：pyproject 版本沒動（打 tag 由協調決定）；各項目升版後要 pre-commit install --hook-type commit-msg 或設 default_install_hook_types，spec-commit-ref 才會跑；faninsights 的規則表在 docs/agents/aide/spec-r2/，預設路徑抓不到，要給 --rules-table
