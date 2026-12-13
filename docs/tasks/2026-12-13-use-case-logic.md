---
type: ticket
status: dispatched
session: backend-dc-use-case-logic
repo: dev-checks
maps_to: [賦能]
dispatched_at: 2026-12-13T13:26:35
---
# project-skeleton：用領域模型對 use case，不懂業務也抓得到的四種洞

主題歸：mini-16（協調 session 名稱，回報與提問用 SendMessage 傳給它）
角色：backend
範圍：`checks/project_skeleton.py`（或拆出同一個 hook 底下的新模組）加四條檢查、`tests/` 對應測試與故意寫壞的範例檔、README 的 project-skeleton 一節寫格式與範例
對應：賦能（開發者工具，使用者看不到）
風險：中（四條新規則會讓既有項目的 `docs/product/` 第一次紅；引用的項目要升 tag 才生效，faninsights 的修正另開單）

## 一句話

use case 合不合理，業務那一半要人判；結構那一半機器能擋。拿 `docs/product/domain-model.md` 對 use case，擋四種洞：狀態轉換沒有 use case 觸發、實體沒有建立或結束的路、主流程某一步沒想過會失敗、引用的步驟不存在。擋到的每一項都會變成一個要問業務的具體問題。

authorized: 「我想加一些檢驗規則.因為除非對業務非常清楚.不然幾乎無法判別 use case 的合理性」「要」（2026-12-13，使用者對協調 mini-16；「要」回「要把第 1 層的四條機器檢查派給 dev-checks 做嗎？」）
解讀（可駁回）：放進 project-skeleton（它已經讀 domain-model 與 use case 的「動到的實體與規則：」）；主流依據是 Cockburn 的 use case 審查（每一步問會怎麼失敗）與用領域模型做 CRUD、狀態轉換的覆蓋對照。

實例（faninsights main，現在就會擋到的兩處）：

- 「工作項目來源」：沒登記 → 已登記只在註冊時填，模型自己寫「目前沒有改登記的寫入路徑，dev 由 backend_seed 直接改」。要問：註冊後要換 GitHub Project，誰在哪改
- 「項目」：「沒有狀態，註冊後就存在」，沒有結束的路。要問：項目結案後成員還查得到嗎、額度還算嗎

## 已經有的

- `checks/project_skeleton.py`：`DOMAIN_MODEL`、`domain_model_entities`（`## ` 標題是實體）、已確認 use case 的「動到的實體與規則：」檢查（只查已確認的，沒有已確認的就不查模型）
- faninsights 的寫法：模型每節有「狀態與轉換：」，轉換寫成 `- 啟用 → 停用 → 啟用：…（R-011、R-016）；…（PJ-UC03 第 3 步、3a）`，有的只引規則編號、有的引 use case 步驟；use case 有「## 主流程」（`1.`）與「## 例外流程」（`- 2a.`）

## 這一步要改

四條規則，格式寫進 README 並附範例。只查「已確認」的 use case（認法同既有檢查）；模型那兩條在有 `domain-model.md` 時才查。

1. **轉換有觸發者**：模型每節「狀態與轉換：」底下，含 `→` 或 `↔` 的每一項，至少引用一個 use case 編號（可帶步驟，例 `PJ-UC03 第 3 步`、`PJ-UC03 3a`），或寫「不由 use case 觸發：<理由>」（例：排程、外部系統）。只引規則編號（R-011）不算
2. **實體有生命週期**：模型每節要有「建立：」一行（use case 編號與步驟，或「不由 use case 建立：<理由>」），以及「結束：」一行（use case 編號與步驟，或「不會結束：<理由>」）
3. **每一步想過失敗**：已確認 use case 的主流程每一步 `n.`，例外流程要有 `na.`、`nb.`…，或那一步句尾寫「（不會失敗：<理由>）」
4. **引用存在**：模型與 use case 引用的 use case 編號要有那份檔；帶步驟的，步驟要在那份的主流程或例外流程裡；例外流程的 `na.` 的 `n` 要是主流程有的步驟

錯誤訊息寫出檔名、實體或步驟、少了什麼，與一行能照抄的範例。

實際路徑：項目 pre-commit → project-skeleton → `docs/product/domain-model.md`、`docs/product/use-cases/*.md`
寫入端：無（只讀）
驗收分派：執行者自驗（測試與範例檔），協調拿 faninsights 跑一次讀輸出
手冊：不適用（開發者工具）
資源：手機 無；頻道 無；併主幹 自己的分支併 main；閘門 無；等 無

## 最容易漏的地方

- 規則 1 把「引了規則編號」當成有觸發者：faninsights 大半的轉換只引 R 編號，放過去這條就形同沒有，而且不會有錯誤訊息
- 規則 3 對「理由」只驗有沒有寫，寫成「（不會失敗：）」空理由也會過。空理由要擋
- 只查已確認的 use case：未確認的不查，但模型的規則 1、2 不看 use case 確認狀態，引用到未確認的 use case 仍算有觸發者
- 跟 `fixtures` 一樣附故意寫壞的範例，每條規則各一份，確認每條都抓得到

## 不要做

- 不改 faninsights 或其他項目的 `docs/product/`；在 faninsights 上跑出來的清單寫進進度，由協調另開單
- 不打 tag（收尾規則：協調決定）
- 不用關鍵字或 LLM 判斷 use case 寫得合不合理，只驗結構

## 驗收

1. 四條規則各有一份故意寫壞的範例，各自只紅在那一條，訊息指出檔名與位置。少抓一條就紅
2. 每條各有一份寫對的範例是綠的（含「不由 use case 觸發：」「不會結束：」「不會失敗：」的寫法）。寫對也紅就紅
3. 空理由（「不會失敗：」後面沒字）會紅
4. 用 `pre-commit try-repo` 對 faninsights main 跑一次（不改 faninsights），輸出至少含「工作項目來源」轉換沒有 use case 觸發、「項目」沒有「結束：」兩項；完整輸出存進進度。抓不到這兩項就紅
5. 既有測試全綠，`ruff` 綠

## 進度
- 13:26 session-window：派出 backend-dc-use-case-logic
