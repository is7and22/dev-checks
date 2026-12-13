---
type: ticket
status: closed
session: backend-dc-use-case-logic
repo: dev-checks
maps_to: [賦能]
dispatched_at: 2026-12-13T13:26:35
closed_at: 2026-12-13T19:57:19
closed_sha: ee2c3f4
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
- 13:33 backend-dc-use-case-logic：四條寫在新模組 `checks/use_case_logic.py`，由 project-skeleton 的 check() 呼叫；範例檔 `tests/fixtures/use-case-logic/`（`寫對/` 加五份各只紅一條的疊加檔），測試 `tests/test_use_case_logic.py` 26 個綠；README 的 project-skeleton 一節寫了格式、範例與訊息
  - 暫定：「建立：」「結束：」引用 use case 時要帶步驟，只寫編號會擋（單子寫「use case 編號與步驟」；規則 1 的轉換寫的是「可帶步驟」，所以不要求步驟）
  - 暫定：「結束：」的豁免只收「不會結束：<理由>」，不收「不由 use case 結束：」（單子只列了這一種寫法；排程刪除這類情況要放行就得改規則）
  - 暫定：已確認的 use case 沒有「## 主流程」一節時規則 3 不查（單子沒寫；這種情況加擋等於多一條新規則）
  - 引用的認法：`PJ-UC03` 後面接「第 3 步」、空一格的「3」或「3a」，多個步驟用頓號或逗號接；Markdown 連結只看連結文字
  - 既有 21 個 project-skeleton 測試轉紅：舊範例的模型沒有「建立：／結束：」，已確認範例的「1. 做事」沒有例外。已問協調能不能只在範例補合規寫法、斷言不改；回覆前沒動
  - ruff：0.17 的預設規則變多了，既有程式也有 187 條。用舊預設 `--select E4,E7,E9,F` 只剩既有的 E741（story_map_diagram.py），新檔沒有問題
  - 驗收 4：`pre-commit try-repo` 對 faninsights origin/main（0023998，clone 到暫存目錄，faninsights 沒動）跑一次，兩項都有抓到：「工作項目來源」的轉換沒有 use case 觸發（:138），「項目」缺「結束：」（:61）。完整輸出：

```text
vendor/infra-kit：未 checkout，tag 沒查
vendor/acceptance-docs：未 checkout，tag 沒查
領域模型的狀態轉換沒有 use case 觸發：docs/product/domain-model.md:45「帳號（含平台管理者標記）」的「一般 ↔ 平台管理者：平台管理者改標記（R-017）」（引用觸發它的 use case，例「- 啟用 → 停用：平台管理者停用（PJ-UC03 第 3 步、3a）」；不是 use case 觸發的寫「- 啟用 → 停用：不由 use case 觸發：每晚排程同步 Workspace」；只引規則編號不算）
領域模型的實體缺「建立：」一行：docs/product/domain-model.md:29「帳號（含平台管理者標記）」（加一行，例「- 建立：PJ-UC01 第 4 步」，不是 use case 建立的寫「- 建立：不由 use case 建立：<理由>」）
領域模型的實體缺「結束：」一行：docs/product/domain-model.md:29「帳號（含平台管理者標記）」（加一行，例「- 結束：PJ-UC06 第 2 步」，不是 use case 結束的寫「- 結束：不會結束：<理由>」）
領域模型的實體缺「建立：」一行：docs/product/domain-model.md:61「項目」（加一行，例「- 建立：PJ-UC01 第 4 步」，不是 use case 建立的寫「- 建立：不由 use case 建立：<理由>」）
領域模型的實體缺「結束：」一行：docs/product/domain-model.md:61「項目」（加一行，例「- 結束：PJ-UC06 第 2 步」，不是 use case 結束的寫「- 結束：不會結束：<理由>」）
領域模型的實體缺「建立：」一行：docs/product/domain-model.md:80「成員角色」（加一行，例「- 建立：PJ-UC01 第 4 步」，不是 use case 建立的寫「- 建立：不由 use case 建立：<理由>」）
領域模型的實體缺「結束：」一行：docs/product/domain-model.md:80「成員角色」（加一行，例「- 結束：PJ-UC06 第 2 步」，不是 use case 結束的寫「- 結束：不會結束：<理由>」）
領域模型的狀態轉換沒有 use case 觸發：docs/product/domain-model.md:105「單子」的「還沒派出 → 進行中（派出行）→ 已結案（結案行）；重派時從已結案回到進行中。兩…」（引用觸發它的 use case，例「- 啟用 → 停用：平台管理者停用（PJ-UC03 第 3 步、3a）」；不是 use case 觸發的寫「- 啟用 → 停用：不由 use case 觸發：每晚排程同步 Workspace」；只引規則編號不算）
領域模型的實體缺「建立：」一行：docs/product/domain-model.md:101「單子」（加一行，例「- 建立：PJ-UC01 第 4 步」，不是 use case 建立的寫「- 建立：不由 use case 建立：<理由>」）
領域模型的實體缺「結束：」一行：docs/product/domain-model.md:101「單子」（加一行，例「- 結束：PJ-UC06 第 2 步」，不是 use case 結束的寫「- 結束：不會結束：<理由>」）
領域模型的實體缺「建立：」一行：docs/product/domain-model.md:121「故事地圖」（加一行，例「- 建立：PJ-UC01 第 4 步」，不是 use case 建立的寫「- 建立：不由 use case 建立：<理由>」）
領域模型的實體缺「結束：」一行：docs/product/domain-model.md:121「故事地圖」（加一行，例「- 結束：PJ-UC06 第 2 步」，不是 use case 結束的寫「- 結束：不會結束：<理由>」）
領域模型的狀態轉換沒有 use case 觸發：docs/product/domain-model.md:138「工作項目來源」的「沒登記 → 已登記（註冊時填）。目前沒有改登記的寫入路徑，dev 由 backe…」（引用觸發它的 use case，例「- 啟用 → 停用：平台管理者停用（PJ-UC03 第 3 步、3a）」；不是 use case 觸發的寫「- 啟用 → 停用：不由 use case 觸發：每晚排程同步 Workspace」；只引規則編號不算）
領域模型的實體缺「建立：」一行：docs/product/domain-model.md:134「工作項目來源」（加一行，例「- 建立：PJ-UC01 第 4 步」，不是 use case 建立的寫「- 建立：不由 use case 建立：<理由>」）
領域模型的實體缺「結束：」一行：docs/product/domain-model.md:134「工作項目來源」（加一行，例「- 結束：PJ-UC06 第 2 步」，不是 use case 結束的寫「- 結束：不會結束：<理由>」）
領域模型的狀態轉換沒有 use case 觸發：docs/product/domain-model.md:158「工作項目」的「還沒開始 → 進行中 → 完成，只往前推，由小助手依底下單子的狀態推（R-071…」（引用觸發它的 use case，例「- 啟用 → 停用：平台管理者停用（PJ-UC03 第 3 步、3a）」；不是 use case 觸發的寫「- 啟用 → 停用：不由 use case 觸發：每晚排程同步 Workspace」；只引規則編號不算）
領域模型的實體缺「建立：」一行：docs/product/domain-model.md:152「工作項目」（加一行，例「- 建立：PJ-UC01 第 4 步」，不是 use case 建立的寫「- 建立：不由 use case 建立：<理由>」）
領域模型的實體缺「結束：」一行：docs/product/domain-model.md:152「工作項目」（加一行，例「- 結束：PJ-UC06 第 2 步」，不是 use case 結束的寫「- 結束：不會結束：<理由>」）
領域模型的狀態轉換沒有 use case 觸發：docs/product/domain-model.md:197「MCP token」的「有效 → 已撤（本人或平台管理者撤，R-121、R-122）；有效 → 已到期（…」（引用觸發它的 use case，例「- 啟用 → 停用：平台管理者停用（PJ-UC03 第 3 步、3a）」；不是 use case 觸發的寫「- 啟用 → 停用：不由 use case 觸發：每晚排程同步 Workspace」；只引規則編號不算）
領域模型的實體缺「建立：」一行：docs/product/domain-model.md:191「MCP token」（加一行，例「- 建立：PJ-UC01 第 4 步」，不是 use case 建立的寫「- 建立：不由 use case 建立：<理由>」）
領域模型的實體缺「結束：」一行：docs/product/domain-model.md:191「MCP token」（加一行，例「- 結束：PJ-UC06 第 2 步」，不是 use case 結束的寫「- 結束：不會結束：<理由>」）
領域模型的狀態轉換沒有 use case 觸發：docs/product/domain-model.md:225「agent 授權」的「不授權 ↔ 授權：只有平台管理者在後台改（R-130、R-132）；改了下一次查…」（引用觸發它的 use case，例「- 啟用 → 停用：平台管理者停用（PJ-UC03 第 3 步、3a）」；不是 use case 觸發的寫「- 啟用 → 停用：不由 use case 觸發：每晚排程同步 Workspace」；只引規則編號不算）
領域模型的實體缺「建立：」一行：docs/product/domain-model.md:212「agent 授權」（加一行，例「- 建立：PJ-UC01 第 4 步」，不是 use case 建立的寫「- 建立：不由 use case 建立：<理由>」）
領域模型的實體缺「結束：」一行：docs/product/domain-model.md:212「agent 授權」（加一行，例「- 結束：PJ-UC06 第 2 步」，不是 use case 結束的寫「- 結束：不會結束：<理由>」）
領域模型的狀態轉換沒有 use case 觸發：docs/product/domain-model.md:247「對話」的「新對話 → 回答完；問不出是哪張單時 → 等負責人選候選 → 接著答（AIDE-…」（引用觸發它的 use case，例「- 啟用 → 停用：平台管理者停用（PJ-UC03 第 3 步、3a）」；不是 use case 觸發的寫「- 啟用 → 停用：不由 use case 觸發：每晚排程同步 Workspace」；只引規則編號不算）
領域模型的實體缺「建立：」一行：docs/product/domain-model.md:243「對話」（加一行，例「- 建立：PJ-UC01 第 4 步」，不是 use case 建立的寫「- 建立：不由 use case 建立：<理由>」）
領域模型的實體缺「結束：」一行：docs/product/domain-model.md:243「對話」（加一行，例「- 結束：PJ-UC06 第 2 步」，不是 use case 結束的寫「- 結束：不會結束：<理由>」）
領域模型的實體缺「建立：」一行：docs/product/domain-model.md:261「額度」（加一行，例「- 建立：PJ-UC01 第 4 步」，不是 use case 建立的寫「- 建立：不由 use case 建立：<理由>」）
領域模型的實體缺「結束：」一行：docs/product/domain-model.md:261「額度」（加一行，例「- 結束：PJ-UC06 第 2 步」，不是 use case 結束的寫「- 結束：不會結束：<理由>」）
領域模型的實體缺「建立：」一行：docs/product/domain-model.md:274「文件」（加一行，例「- 建立：PJ-UC01 第 4 步」，不是 use case 建立的寫「- 建立：不由 use case 建立：<理由>」）
領域模型的實體缺「結束：」一行：docs/product/domain-model.md:274「文件」（加一行，例「- 結束：PJ-UC06 第 2 步」，不是 use case 結束的寫「- 結束：不會結束：<理由>」）
領域模型的實體缺「建立：」一行：docs/product/domain-model.md:288「每日報告」（加一行，例「- 建立：PJ-UC01 第 4 步」，不是 use case 建立的寫「- 建立：不由 use case 建立：<理由>」）
領域模型的實體缺「結束：」一行：docs/product/domain-model.md:288「每日報告」（加一行，例「- 結束：PJ-UC06 第 2 步」，不是 use case 結束的寫「- 結束：不會結束：<理由>」）
use case 主流程這一步沒想過會失敗：docs/product/use-cases/PJ-UC02-加成員與改角色.md:52 第 3 步（例外流程加一行「- 3a. <會怎麼失敗> → <怎麼處理>」，或在這一步句尾寫「（不會失敗：<理由>）」）
use case 主流程這一步沒想過會失敗：docs/product/use-cases/PR-UC03-以工作項目看進度.md:55 第 1 步（例外流程加一行「- 1a. <會怎麼失敗> → <怎麼處理>」，或在這一步句尾寫「（不會失敗：<理由>）」）
use case 主流程這一步沒想過會失敗：docs/product/use-cases/PR-UC03-以工作項目看進度.md:58 第 4 步（例外流程加一行「- 4a. <會怎麼失敗> → <怎麼處理>」，或在這一步句尾寫「（不會失敗：<理由>）」）
use case 主流程這一步沒想過會失敗：docs/product/use-cases/PR-UC04-問項目狀況.md:49 第 1 步（例外流程加一行「- 1a. <會怎麼失敗> → <怎麼處理>」，或在這一步句尾寫「（不會失敗：<理由>）」）
use case 主流程這一步沒想過會失敗：docs/product/use-cases/PR-UC04-問項目狀況.md:52 第 4 步（例外流程加一行「- 4a. <會怎麼失敗> → <怎麼處理>」，或在這一步句尾寫「（不會失敗：<理由>）」）
use case 主流程這一步沒想過會失敗：docs/product/use-cases/PR-UC05-調整工作項目的預定日.md:55 第 1 步（例外流程加一行「- 1a. <會怎麼失敗> → <怎麼處理>」，或在這一步句尾寫「（不會失敗：<理由>）」）
use case 主流程這一步沒想過會失敗：docs/product/use-cases/QA-UC02-問項目進度.md:50 第 3 步（例外流程加一行「- 3a. <會怎麼失敗> → <怎麼處理>」，或在這一步句尾寫「（不會失敗：<理由>）」）

```
- 13:38 backend-dc-use-case-logic：diff 審查：唯讀子代理審 `git diff --cached origin/main`。本 repo 沒有指定審查 skill（收尾規則寫技術 skill 無），照 ruff 與既有測試審
  - 必修 2 條已修：README 當時沒 stage；「（不會失敗：）（R-004）」這種空理由後面又接括號的寫法會被當成有理由。現在理由不能含括號，寫在句中的空理由也照空理由報
  - 可修已修：轉換寫成兩行時，縮排的續行併進上一項；連結文字沒有編號時改看目標檔名；步驟收「（第 2 步）」「：第 2 步」「第 3、4 步」與全形數字；空一格的裸數字後面要是行尾或標點（「XX-UC02 3 天後」、標題「PR-UC03 2 階段」不再當步驟）；「（不會失敗：…）」後面可以多一個句號；「**狀態與轉換**：」這類粗體標籤也認。補了 11 個測試（一級標題結束一節、只取第一行、use case 的 code fence 不查等），新測試共 37 個綠
  - 不修：例外流程格式不合（`- 1A.`、`2a)`）照 story-map-diagram 的認法不另報；「不會失敗」寫在下一行的續行不認
  - 修完重跑 faninsights，輸出跟上面一字不差
- 19:56 backend-dc-use-case-logic：協調同意後，只在既有範例補上新規則要的寫法，既有斷言一行都沒改：ACCOUNT_MODEL 與 `use-case-entities/domain-model.md` 每節加「建立：不由 use case 建立：測試範例」「結束：不會結束：測試範例」，各處「1. 做事」改成「1. 做事（不會失敗：測試範例）」。`python3 -m unittest discover -s tests -t .` 289 個全綠；ruff（E4,E7,E9,F）只剩原本就有的 E741。驗收 1–5 都過
- 19:57 session-window：結案 backend-dc-use-case-logic @ ee2c3f4
