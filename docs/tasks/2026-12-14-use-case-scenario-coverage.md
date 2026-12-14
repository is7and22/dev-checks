---
type: ticket
status: closed
session: backend-dc-use-case-scenario-coverage
repo: dev-checks
maps_to: [賦能]
dispatched_at: 2026-12-14T09:14:43
closed_at: 2026-12-14T09:24:48
closed_sha: fdb5a5c
---
# project-skeleton：已確認 use case 的主流程與每個例外，都要對到一個標了步驟標籤的場景

主題歸：mini-16 (3)（協調 session 名稱，回報與提問用 SendMessage 傳給它）
角色：backend
範圍：`checks/project_skeleton.py`（或同一個 hook 底下的新模組，例 `checks/use_case_logic.py` 旁邊另開一個）加一條檢查、`tests/` 對應測試與故意寫壞的範例檔、README 的 project-skeleton 一節寫標籤格式與範例
對應：賦能（開發者工具，使用者看不到）
風險：中（既有項目第一次紅；引用的項目要升 tag 才生效，faninsights 補標籤另開單）

## 一句話

驗收就是使用者確認過的 use case。要讓文件站逐條標「通過、沒過、沒有測試」，每一條都要對得到會跑的場景。現在 feature 檔只標整份 use case（`@AC-UC02`），use case 寫了某個例外、場景卻漏掉，沒有任何檢查會紅。加一條檢查，用步驟標籤把兩邊對起來。

authorized: 「驗收應該就是完成使用者確認後的 usecase」「開單.內容是：文件站採用 Starlight，「怎麼驗收」改成逐條列 use case；feature 場景補標到步驟；dev-checks 加上「每一條都要對到場景」的檢查。」（2026-12-14，使用者對協調 mini-16）

## 資訊與規則

標籤格式（feature 檔，場景或 Rule 那一層）：

- `@<use case 編號>-main`：主流程，例 `@AC-UC02-main`
- `@<use case 編號>-<例外編號>`：例外，例 `@AC-UC02-2a`
- 標在 Feature 那一層的步驟標籤不算，因為它會套到整份檔的每個場景，等於沒對

規則：

1. 例外流程「確認狀態：已確認」的 use case：主流程要有至少一個場景標 `-main`，例外流程的每一條（na.、nb.…）要有至少一個場景標對應的標籤
2. 某一條真的不做自動測試，在 use case 那一行的結尾寫「（不自動測：<理由>）」，理由不能空。例如要真的 Google 帳號才走得到的流程
3. 標籤指到不存在的 use case 或例外要紅，例如 `@AC-UC02-9z`
4. 沒確認的 use case 不查，但規則 3 照查
5. 錯誤訊息要寫出哪一份 use case、哪一條、該加什麼標籤，或寫「不自動測」的格式

沿用既有的程式：feature 解析已經有 `feature_scenarios`；use case 的主流程與例外怎麼讀，沿用 `use_case_logic.py` 讀「na.」的寫法，不要另寫一份。

實際路徑：開發者 commit → pre-commit project-skeleton → 讀 `docs/product/use-cases/*.md` 與 git 追蹤的 `*.feature`
寫入端：無（唯讀檢查）
驗收分派：執行者自驗
手冊：不適用（開發者工具）
資源：手機 無；頻道 無；併主幹 照收尾規則；閘門 無；等 無

## 最容易漏的地方

- 把 Feature 層的標籤算進去：整份檔標一個 `@AC-UC02-2a`，所有場景都會「對到」，檢查永遠綠，也沒有錯誤訊息。測試要有一個範例是只在 Feature 層標，必須紅
- 「不自動測」的理由寫成空白或只寫「無」也過了
- 例外編號大小寫或全形字（`2Ａ`）沒處理，導致對不到又看不懂為什麼

## 不要做

- 不改既有四條 use case 邏輯檢查的行為
- 不打 tag（由協調決定）
- 不改任何項目

## 驗收

1. 範例：已確認的 use case 有 2a、2b，場景只標了 `-main` 與 `-2a` → 紅，訊息指出 2b
2. 同上，2b 寫了「（不自動測：要真的 Google 帳號）」→ 綠；理由空白 → 紅
3. 只在 Feature 層標 `@X-UC01-2a` → 紅
4. 標籤 `@X-UC01-9z` 指到不存在的例外 → 紅，就算那份 use case 沒確認
5. 沒確認的 use case 少了標籤 → 綠
6. 既有測試全綠，README 有格式與範例

## 進度
- 09:14 session-window：派出 backend-dc-use-case-scenario-coverage
- 09:23 backend-dc-use-case-scenario-coverage：完成。新模組 `checks/scenario_coverage.py`，宣告 contracts 時由 project-skeleton 呼叫；`feature_scenarios` 加 `feature_level` 參數（預設不變）；use case 的主流程與例外沿用 `use_case_logic.load_use_cases`。測試 `tests/test_scenario_coverage.py`、範例 `tests/fixtures/scenario-coverage/`、README「場景涵蓋」段。驗收 1–6 各有測試，全部 312 個測試綠
  - 暫定：只在宣告 contracts 時查（跟 feature 檔的 use case 標記同條件；沒宣告 contracts 的項目沒有 feature 檔，查了已確認的 use case 會全紅）
  - 暫定：主流程的「不自動測」寫在「## 主流程」標題結尾（單子只說「那一行」，主流程沒有單獨一行）
  - 暫定：全形、大寫、小寫編號的步驟標籤報「要寫成半形、編號大寫、後綴小寫」並照正規寫法算涵蓋（只正規化不報，文件站若照字面比對會對不到）
  - 暫定：標在 Feature 層的步驟標籤不分確認狀態一律紅（比單子規則 4 嚴；Feature 層的標籤本來就無效）
  - 暫定：沒套到任何場景的標籤（檔裡沒有場景、空的 Rule、檔尾）不查；理由不能含括號，同「不會失敗：」
  - diff 審查：唯讀子代理，本 repo 沒有項目 CLAUDE.md 與指定技術 skill，照 ruff 與既有測試審。沒有要修的；小問題已修兩項：小寫編號的標籤原本被默默略過，以及全形 ＮＡ 與只寫頓號的理由原本會過。README 範例的 2a、2b 跟 gherkin 範例對齊。另外三項記成上面的暫定
- 09:24 session-window：結案 backend-dc-use-case-scenario-coverage @ fdb5a5c
