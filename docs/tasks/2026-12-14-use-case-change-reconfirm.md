---
type: ticket
status: closed
repo: dev-checks
session: backend-dc-reconfirm
dispatched_at: 2026-12-14T17:56:43
closed_at: 2026-12-14T18:21:37
closed_sha: b4574b7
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
- 18:09 backend-dc-reconfirm：完成。新增 `checks/use_case_reconfirm.py`，由 project-skeleton 呼叫，項目不用改設定。基準版用 HEAD，有 `PRE_COMMIT_FROM_REF` 就用它；拿基準版跟工作區檔比，pre-commit 會先收起沒 staged 的改動。需求段落是主流程、例外流程、畫面三節。確認狀態加「待確認」。README 寫明 CI 跑 `--all-files` 時沒東西可比、一定過，要在 CI 抓 `--no-verify` 繞過的 commit 改跑 `--from-ref <主幹> --to-ref HEAD`
  - 暫定：「畫面確認：」那行不算畫面變更（它是畫面自己的確認標記，標成已確認不該被擋）
  - 既有測試改三處：錯誤訊息改成三種值；`test_each_file_reported` 原本用「待確認」當壞值，改成「確認中」；setUp 清掉 `PRE_COMMIT_FROM_REF`
  - 驗收 1、2：`tests/test_use_case_reconfirm.py` 21 條。紅案例（改主流程一步、加一步、改例外、改畫面表一格、三節同時改、fence 內容、from-ref 範圍、partial commit）先斷言紅，同一份改成待確認後斷言綠；把 `reconfirm_problem` 換成恆回 None，8 條紅案例全部失敗。只重產圖（圖在檔頭或在主流程節裡）、改其他節、改畫面確認、只改空白、HEAD 未確認或待確認、新檔、改名，都綠。全套 `python -m unittest discover -s tests -t .` 綠
  - 驗收 3：faninsights 主 checkout 用暫存設定把 dev-checks 指到本分支 e2c5885，跑 `pre-commit run --all-files -c <暫存設定>`，全綠，工作區沒動
  - diff 審查：唯讀子代理。本 repo 沒有 CLAUDE.md 與技術 skill，照 ruff 與既有測試審。必修 0。可修 5 條，修了 4 條：圖在節內的排除補測試；fence 內標題的測試改成會紅（兩條都驗過拿掉對應處理就紅）；setUp 清 `PRE_COMMIT_FROM_REF`；README 補「`--root` 要是 repo 根目錄」。沒修 1 條：在「已確認」後面加字就能繞過。這跟單子「確認狀態那一行沒變才紅」一致，要收緊（例：要求出現新日期）交協調裁定。不修建議 2 條交協調：改「業務規則」不擋，單子只列三節；畫面確認還是未確認時，前端補畫面表也會被擋
- 18:18 backend-dc-reconfirm：照協調裁定改完三項。(1) 改了需求段落、確認的那一行改了卻還是「已確認」開頭，就要多出一個基準版那一行沒有的日期（YYYY-MM-DD），沒有就擋，提示「附使用者確認的日期與原話」。(2)「業務規則」也算需求段落。(3) 畫面改由「畫面確認：」那一行管，不看「確認狀態：」；主流程、例外流程、業務規則照舊看確認狀態。README 改成兩道關的對照表
  - 暫定：日期規則也套用在畫面確認（跟確認狀態同一套）；畫面確認是已確認、畫面有改，而那一行被拿掉 → 擋（否則拿掉那一行就能繞過，沒有別的檢查管它）
  - 測試：`tests/test_use_case_reconfirm.py` 32 條，全套綠。逐條關掉規則看會不會紅：關掉整個檢查紅 17 條、關掉日期規則紅 4 條、拿掉業務規則紅 2 條、畫面改回看確認狀態紅 8 條、不排除圖區塊紅 1 條、不處理 fence 紅 2 條、不排除畫面確認那一行紅 1 條
  - 驗收 3：faninsights 主 checkout 用 0edf7cb 跑 `pre-commit run --all-files` 全綠，工作區沒動（後續只加測試，檢查程式沒變）
  - diff 審查（增量 d12bc7e..）：唯讀子代理，沒有 skill 可載。必修 0。可修 3 條，修了 2 條：畫面確認那一行本身的改動原本測不到，補成會紅的測試；補「畫面確認寫在檔頭」的測試。沒修 1 條交協調：同一天再確認會被擋，因為基準版已有今天的日期，再寫一次不算新日期。在 faninsights PR-UC05 上重現過。照裁定字面「HEAD 版沒有的日期」保留；要放寬可改成比日期出現的次數。不修建議交協調知道：任何新日期都算數，例如開工條件的日期；「待確認」改回「已確認」那次不查日期；faninsights 沒有畫面確認行的 4 份（含已確認的 QA-UC02），畫面改了不再擋
- 18:21 backend-dc-reconfirm：照協調最後一輪裁定改完三處。(1) 新的日期改成比出現次數：同一個日期在那一行多出現一次就算。(2)「待確認」改回「已確認」那一次也要有新的日期，不看節有沒有變。待確認那一行自己寫了日期時，同一個日期要再寫一次。(3) 基準版沒有「畫面確認：」那一行時，畫面改由確認狀態管。README 寫明這條退路，也寫了已知限制：任何新日期都算數
  - 暫定：(2) 兩道關都套用；「未確認」第一次標「已確認」不查（裁定只寫待確認改回已確認）
  - 測試：`tests/test_use_case_reconfirm.py` 39 條，全套綠。逐條關掉規則看會不會紅：日期退回只比有沒有出現過，紅 2 條；拿掉待確認那條，紅 4 條；拿掉畫面退路，紅 1 條
  - 驗收 3：faninsights 主 checkout 用 7c6bed0 跑 `pre-commit run --all-files` 全綠，工作區沒動
  - diff 審查：這輪沒有另開子代理。改動只有三條規則和它們的測試，前兩輪的審查已涵蓋整體設計，這輪改用逐條關掉規則驗證測試
- 18:21 session-window：結案 backend-dc-reconfirm @ b4574b7
