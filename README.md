# dev-checks

各項目共用的 [pre-commit](https://pre-commit.com/) 檢查。項目在 `.pre-commit-config.yaml` 引用本 repo 並固定版本，本機 `git commit` 時跑，CI 用 `pre-commit run --all-files` 再跑一次。

檢查只放「跨項目都一樣」的流程規則。單一項目自己的規則放在該項目。

## 有哪些檢查

| hook id | 擋什麼 | 狀態 |
|---|---|---|
| `ticket-format` | `docs/tasks/` 裡的派工單缺必要的行：「實際路徑：」「寫入端：」「驗收分派：」。檔名日期 2026-11-23 起（或檔名沒有日期）的單另要「最容易漏」一段或一行、「手冊：」，以及「範圍：」行含 backend／後端且內文含 OpenAPI、回傳或新欄位時的「舊版 app 相容：」。檔名日期 2026-12-17 起、檔頭 `status: closed` 的單另要「落點：」，列的檔要存在；細節見下面 | 有 |
| `forbidden-text` | repo 裡出現不該出現的字串，例如另一個 repo 的路徑或內部連結語法。字串由引用的項目用 `args` 給 | 有 |
| `project-skeleton` | 項目骨架缺了或放錯地方。必要的檔與目錄、宣告了的選配、README 的「目錄」標題與驗收文件指標行、submodule 釘 tag、資料夾名只用英文、不蓋掉 dev 命名空間、feature 檔的 use case 標記、use case 的目標層級行與確認狀態的值、已確認的 use case 或畫面改了需求段落（畫面只比表格）要改確認的那一行、已確認的 use case 沒有未決問題、有測試資料、動到的實體都在領域模型、use case 邏輯、已確認 use case 的主流程與每個例外都對到場景、compose 自建服務的 `OTEL_SERVICE_NAME`；細節見下一節 | 有 |
| `story-map-diagram` | `docs/product/story-map.md` 的故事地圖（`docs/product/story-map.svg`）與各 use case 檔的流程圖，跟功能表、角色地圖、use case 檔、feature 檔算出來的不同，或還沒產生；功能表有的功能，角色地圖對應的格子沒列；細節見下面 | 有 |
| `spec-commit-ref` | commit 動到 use case、feature 或規則表，訊息卻沒帶單子檔名、規則編號或 use case 編號；commit-msg 階段跑，細節見下面 | 有 |
| `traceability` | `docs/product/traceability.md`（反向索引：實體與規則被哪些 use case、場景、檢查碰到）跟領域模型、use case、feature、規則表算出來的不同，或還沒產生；細節見下面 | 有 |
| `commit-identity` | commit 的作者或提交者 email 不在允許清單，例如沒設 `user.email` 時 git 用的本機預設身分。清單由引用的項目用 `args` 給；細節見下面 | 有 |

每支檢查都附會紅的測試：放一份違規的檔，確認檢查擋下並說出缺什麼。

### ticket-format 的落點

暫定與使用者裁定只寫在單子進度時，規格與測試都沒有它，之後改程式的人看不到。所以結案的單要列出每條暫定與裁定落到哪個檔。

- 對象：檔名開頭日期 2026-12-17 起，且檔頭（第一行 `---` 到下一個 `---`）`status: closed` 的單。檔名沒有日期、日期在門檻之前、還沒結案的不查，舊單不會被弄紅
- 寫法：一行以「落點：」開頭（前面可以有 `- `、`> `、`#`），或一節 `## 落點`。全形冒號，半形不算；code fence 裡的不算；句中提到的不算
- 項目：「落點：」後面的值，加上緊接著的清單項（第一項之前可以隔空行；有項目以後遇到空行、標題或不是清單的行就停，所以寫在進度段裡時後面的進度行不會被當成落點）。比上一項縮排深的子清單是那一項的說明，不算一條。每一項是下面兩種之一：
  - `<暫定或裁定一句> → <檔路徑>[#場景名或規則編號]`：路徑相對 repo 根目錄（`--root`，預設目前目錄，pre-commit 從根目錄跑），要存在，絕對路徑或用 `..` 跑出 repo 的擋。路徑到第一個空白、`#`、括號或中文標點（`、，。；：`）為止；反引號去掉；Markdown 連結看連結目標。錨點不查。一條只寫一個檔，要落到兩個檔就寫兩條
  - `<一句> → 不放：<理由>`：純實作細節這類不落到規格的，理由不能空
- 沒有暫定與裁定：「落點：無」，或 `## 落點` 底下一行「無」或一項「- 無」。「無」後面可以接句號或括號說明（「落點：無（這張沒有暫定）」）；「無法…」這類不算
- 一句裡有箭頭時取最後一個「→」切

```md
## 落點

- 只有一個 agent 不畫分頁 → agent/tests/features/agent_list.feature#單一 agent
- 只停用不刪除 → docs/product/domain-model.md#帳號
- 按鈕用灰色 → 不放：純實作細節，畫面規格沒有顏色
```

訊息：「<檔>: 結案的單缺「落點：」」「<檔>:<行> 落點的檔不存在：<路徑>（路徑相對 repo 根目錄）」「…落點的路徑要相對 repo 根目錄、在 repo 裡…」「<檔>:<行> 落點這一條沒有「→」：…」「…箭頭前沒寫是哪個暫定或裁定…」「…箭頭後沒寫檔路徑…」「…「不放：」沒寫理由…」。範例檔在 `tests/fixtures/ticket-landing/`。

### spec-commit-ref

改規格的 commit 帶上為什麼改：之後的人從 `git log` 找得回單子或規則。

- 規格檔：`docs/product/use-cases/` 底下的檔、任何目錄的 `*.feature`、規則表。規則表預設 `docs/agents/*/rules*.md` 與 `agent/tests/*/checks.md`；項目的路徑不同時用 `--rules-table <glob>` 給（可給多次，給了就取代預設）。`*` 不跨目錄，`**` 跨
- 動到：要 commit 的版本（index）跟 HEAD 比，新檔、刪檔都算。自動產生的區塊（`<!-- <名稱>：自動產生 …` 到 `<!-- /<名稱> -->`，例如 story-map-diagram 的流程圖）、空行、行尾空白的變化不算，所以重產地圖不用帶編號
- 訊息要含下面任一個：單子檔名的日期與主題（`2026-12-17-spec-landing`，只有日期不算）、規則編號（`R-012`、`AIDE-R-024`）、use case 編號（`PR-UC03`）。`#` 開頭的註解行與 `git commit -v` 剪刀線以下的 diff 不算
- 不查：merge commit（有 `MERGE_HEAD` 時；帶進來的 commit 各自查過）、只動規格以外的檔
- 已知限制：`git commit --amend` 只看這次相對 HEAD 多改的部分，原 commit 已經動過的規格不再查

```yaml
      - id: spec-commit-ref
        # 規則表在別處時才給；給了就取代預設
        args: [--rules-table, "docs/agents/*/*/rules*.md", --rules-table, "agent/tests/*/checks.md"]
```

這支在 commit-msg 階段跑，`pre-commit install` 預設只裝 pre-commit 階段，要另裝：

```sh
pre-commit install --hook-type commit-msg
```

或在 `.pre-commit-config.yaml` 頂層寫 `default_install_hook_types: [pre-commit, commit-msg]`，之後 `pre-commit install` 兩個都裝。本 repo 其他 hook 的預設 `stages` 是 `[pre-commit, pre-push, manual]`：沒寫 `stages` 的 hook 在每個裝了的階段都跑，commit-msg 階段傳進來的檔是 commit 訊息，forbidden-text 會去掃訊息。項目在自己的設定改了某個 hook 的 `stages`，不要加 `commit-msg`。沒收到訊息檔（裝錯階段）時回 2 並印出這段。CI 跑 `pre-commit run --all-files` 是 pre-commit 階段，不會跑這支。

### traceability

從已經寫在別處的連結產生反向索引 `docs/product/traceability.md`：一個實體或規則一節，列碰到它的 use case、feature 場景、規則與檢查。不手寫，只由 hook 寫。

讀這些東西：

- `docs/product/domain-model.md`：code fence 外每個 `## ` 標題是一個實體，照出現順序；該節（到下一個 `#`、`##`）裡出現的規則編號是它的規則
- `docs/product/use-cases/<編號>-<名稱>.md`：code fence 外第一行「動到的實體與規則：」，切法同 project-skeleton（頓號、逗號、分號分隔，括號裡不切，實體寫全名或括號前的名稱都認）。不看確認狀態
- `git ls-files '*.feature'` 的場景：tag 算法同 project-skeleton（Feature、Rule、場景、Examples）。`@<use case 編號>` 連到那份 use case，`@R-<數字>`（前面可以接 `AIDE-` 這類前綴）連到規則。`Rule:` 名稱裡寫的編號不算，要寫成 tag。沒追蹤的 feature 檔不算
- 規則表（預設同 spec-commit-ref，`--rules-table` 換）：表頭有「對應規則」或「承接」欄的表，每列第一欄是檢查編號，那一欄的規則編號都連到它。沒有規則表、沒有這種欄的項目略過，不會紅

產出：

- 「## 實體」：每個實體一節，列它的規則，再列碰到它的 use case，每個 use case 底下列標了它的場景
- 「## 規則」：每個出現過的規則編號一節，列有它的實體、列了它的 use case、標了它的場景、對應它的檢查
- 排序固定：實體照領域模型；use case 與規則照編號，前綴相同時比數字（`R-9` 在 `R-10` 前），數字也相同（`R-012` 與 `R-12`）再比字串；場景照檔名再照檔裡的順序；檢查照規則表路徑再照編號。換機器、重跑輸出都相同
- 同一個編號在不同規則表（例 backend 與 agent 各有 R-001）當成同一條，不分
- 引用了模型沒有的實體不列，由 project-skeleton 擋，這裡不重複報

預設只比對，不同或還不存在就失敗並印出更新指令；沒有 `docs/product/domain-model.md` 的項目直接通過。更新（同 story-map-diagram，要帶 `--all-files`）：

```sh
TRACEABILITY_WRITE=1 pre-commit run traceability --all-files
git add docs/product/traceability.md
```

範例檔在 `tests/fixtures/traceability/`，`expected-traceability.md` 是它的產出。

### project-skeleton

項目根目錄要有 `project-skeleton.toml`，宣告選了哪些選配。沒有選配也要有這個檔並寫 `optional = []`，沒有這個檔就失敗。用 TOML 是因為標準函式庫 `tomllib` 讀得了，所以 pre-commit 用的 Python 要 3.11 以上。

```toml
# project-skeleton.toml
# 可選：contracts（契約）、design（介面）、deploy（部署）、acceptance-docs（驗收文件）
optional = ["contracts", "deploy"]
```

每個項目都要有：`README.md`（含「目錄」一節）、`CLAUDE.md`、`.claude/skills/`、`mise.toml`、`.env.example`、`.gitignore`、`.pre-commit-config.yaml`、`compose.yaml` 或 `compose.yml`、`scripts/check_all.sh`、`docs/tasks/`、`docs/adr/`，以及 CI：`.github/workflows/` 與 `bitbucket-pipelines.yml` 恰好一個。

compose 自建服務的 `OTEL_SERVICE_NAME`：不論宣告什麼都查。根目錄的 compose 主檔裡有 `build:` 的服務，`environment` 要有 `OTEL_SERVICE_NAME` 且有值，否則印「缺 OTEL_SERVICE_NAME：<檔> 的服務 <服務名>（…）」與補法：Python 用 `opentelemetry-instrument` 包住啟動指令，Node 用 `NODE_OPTIONS` 載 `@opentelemetry/auto-instrumentations-node`，CommonJS 用 `--require`，ESM 要 `--experimental-loader` 加 `--import` 兩個都給，且兩個套件列為直接依賴。漏一個服務，trace 就在那裡斷成兩條，不會有錯誤訊息。`environment` 的 mapping 與 `KEY=value` 清單都認，`<<: *anchor` 合併進來的也算；只寫鍵不給值（從 shell 帶進來）不算。只讀主檔，`compose.dev.yml` 這類疊加檔裡補的不算；沒有 `build:` 的第三方映像（資料庫、Collector）不查。`extends:` 不展開：從別的服務繼承來的 `environment` 不算，靠 `extends` 繼承 `build:` 的服務不查。

宣告了選配才查：

| 選配 | 要有 |
|---|---|
| `contracts` | `docs/contracts/`、`docs/product/story-map.md`（故事地圖）、`docs/product/use-cases/`（use case，檔名 `<編號>-<名稱>.md`）；feature 檔要標 use case 編號（見下） |
| `design` | `docs/design/` |
| `deploy` | submodule `vendor/infra-kit`（釘 tag）、`deploy/ansible/inventory/`、`deploy/ansible/vars/project.yaml` |
| `acceptance-docs` | submodule `vendor/acceptance-docs`（釘 tag）、`docs/acceptance/README.md`（說明）、`docs/acceptance/figures/`、`docs/acceptance/records/`、`scripts/acceptance/make-acceptance.sh`；README 要有一行指到驗收文件說明（見下） |

submodule 釘 tag：`.gitmodules` 有登記、git index 裡是 gitlink；有 checkout 時另查 HEAD 正好在一個 tag 上。沒有 checkout 時（CI 不拉 private submodule）印「未 checkout，tag 沒查」，不算失敗。pre-commit 只在失敗時顯示輸出，要看到這行用 `pre-commit run -v`。

放錯地方：

| 路徑 | 應該放哪 |
|---|---|
| `tests/e2e/`、`automated-tests/` | `e2e/`（劇本測試，用到才建） |
| 根目錄的 `docker-compose*.yml`、`docker-compose*.yaml` | `compose.yaml` 或 `compose.yml` |
| `.gitmodules` 裡不在 `vendor/` 底下的 submodule | `vendor/` |
| `doc/` | `docs/` |
| `docs/decisions/` | `docs/adr/` |
| `documents/` | `docs/`（驗收文件放 `docs/acceptance/`） |

資料夾名只用英文：不論宣告什麼都查。`git ls-files` 列出的每個路徑，除了最後一段的檔名，任何一層資料夾名有非 ASCII 字元就擋，印「資料夾名要用英文：<資料夾路徑>（檔名可以中文）」，同一個資料夾只印一次。`docs/dev/本機開發.md` 可以，`docs/開發/x.md` 不行。只有 `.gitkeep` 的空資料夾也在 `git ls-files` 裡，照樣查；沒追蹤的檔不查；submodule 只查掛點路徑，不查裡面的內容。

不蓋掉 dev 命名空間：不論宣告什麼、項目有沒有用 agent-kit 都查。agent-kit 的 import 前綴 `dev` 是沒有 `__init__.py` 的命名空間套件，搜尋路徑上只要有 `dev.py` 或帶 `__init__.py` 的 `dev/`，`from dev.chat import …` 就只報 `No module named 'dev.chat'`。`git ls-files` 列出的路徑裡，任何一層檔名是 `dev.py`，或最後兩段是 `dev/__init__.py`，各印一行「會蓋掉 dev 命名空間（agent-kit）：<路徑>，改名」。比對完整名字：`devtools.py`、`dev_utils.py` 不算，沒有 `__init__.py` 的 `docs/dev/` 也不算。

feature 檔的 use case 標記：宣告了 `contracts` 才查。`git ls-files '*.feature'` 列出的每個檔，逐個場景算出它的 tag：Feature 層的 tag、`Rule` 層的 tag 與場景自己的 tag 合起來，Scenario Outline 另加它底下 `Examples` 的 tag。場景沒有任何一個 `@<大寫字母>-UC<數字>` 形式的 tag，印「缺 use case 標記：<檔>:<行> <場景名>」。有這種 tag，但 `docs/product/use-cases/` 底下沒有以「<編號>-」或「<編號>.」開頭的 `.md`，印「use case 不存在：@<編號>（<檔>:<行>）」，同一個編號只印一次。`@AC-UC2` 對不到 `AC-UC02-登入.md`，`@AC-UC1` 也對不到 `AC-UC10-匯出.md`。`@wip`、`@slow` 這類其他 tag 不管。

一般標在 Feature 上，涵蓋底下所有場景；只有例外的場景才另標：

```gherkin
@AC-UC02
Feature: 登入

  Scenario: 密碼錯三次鎖帳號
    Given ...

  @QA-UC01 @slow
  Scenario: 鎖定後客服解鎖
    Given ...
```

只認行首（去掉空白後）的 `@` 與這些關鍵字，英文與 zh-TW 都收，冒號全形半形都可以：`Feature`／`功能`、`Rule`／`規則`、`Scenario`／`Example`／`場景`／`劇本`、`Scenario Outline`／`場景大綱`／`劇本大綱`、`Examples`／`例子`。`"""` 與 ```` ``` ```` 包起來的 doc string 裡的行不算。沒追蹤的 feature 檔不查。

use case 的目標層級：不論宣告什麼，有 `docs/product/use-cases/` 就查。檔名形如 `<大寫字母>-UC<數字>-<名稱>.md` 的每份，檔頭（第一個 `## ` 之前，code fence 裡的不算）要有一行 `- 目標層級：使用者目標（理由）`。冒號全形半形都收，括號要全形，理由去掉空白後不能是空的。沒有這行印「缺目標層級：<檔>，在檔頭…」；不是「使用者目標」開頭、沒有全形括號、理由空白，各印一行說哪裡不對。寫在 `## 主流程` 這類段落裡的不算有。只查格式，不判斷理由寫得對不對。`README.md` 與不合檔名格式的檔不查。

use case 要有確認狀態，而且只收三種值：有 `docs/product/use-cases/` 就查，檔名格式同上。code fence 外第一行 `確認狀態：`（冒號全形半形都收，前面可以有 `- `；寫在檔頭或某一節裡都認）的值要以「已確認」「未確認」或「待確認」開頭，括號說明可以接在後面。「待確認」用在已確認的 use case 改了需求、等使用者再確認（見下一段）。其他寫法（例「內容已確認」「確認中」、空白）印「確認狀態要寫「已確認」或「未確認」或「待確認」開頭：<檔>:<行>（寫的是「<值，超過 30 字截斷>」）」。沒有確認狀態行（code fence 裡的不算）印「缺確認狀態：<檔>（code fence 外加一行「- 確認狀態：未確認」，值用「已確認」或「未確認」或「待確認」開頭）」。沒有這一行或寫成別的值，下面三條已確認的檢查都查不到那份檔，所以兩種都擋。

已確認的 use case 改了需求段落，確認的那一行也要改：需求變更先改 use case、使用者確認、才派工。有 `docs/product/use-cases/` 就查，檔名格式同上。拿基準版跟工作區檔比，分兩道關，各管各的節：

| 那一行 | 管的節 |
|---|---|
| `確認狀態：` | 主流程、例外流程、業務規則 |
| `畫面確認：` | 畫面 |

退路：基準版沒有 `畫面確認：` 那一行的 use case，畫面改由 `確認狀態：` 管，已確認的照樣擋。

- 每道關：基準版那一行以「已確認」開頭、它管的節有變時才查；基準版是「未確認」的不查，「待確認」只查改回已確認那一次（見下）。兩道關互不相干：確認狀態是未確認、畫面確認是已確認，改畫面表照樣擋；畫面確認未確認時改畫面表不擋
- 那一行一字未改，印「use case 改了<節名，頓號分隔>，<確認狀態或畫面確認>是已確認卻沒改：<檔>:<那一行的行號>（先改成「<那一行>：待確認（變更：<改了什麼>）」，使用者確認後再改成「<那一行>：已確認（<日期> 使用者「<原話>」）」）」
- 新的日期：新值裡某個 `YYYY-MM-DD` 出現的次數比基準版那一行多。基準版沒有的日期算；同一天再確認，同一個日期多寫一次也算
- 改了但仍是「已確認」開頭，就要有新的日期；沒有印「use case 改了<節名>，<那一行>仍是已確認卻沒有新的日期：<檔>:<行>（附使用者確認的日期與原話，寫成「…：已確認（<日期> 使用者「<原話>」）」；還沒確認先改成「…：待確認（變更：<改了什麼>）」）」。改成「待確認（…）」不查日期
- 基準版那一行是「待確認」開頭、新值改回「已確認」開頭，就要有新的日期，不看節有沒有變（這一步是使用者確認的紀錄）；沒有印「<確認狀態或畫面確認>從待確認改回已確認卻沒有新的日期：<檔>:<行>（附使用者確認的日期與原話，寫成「…：已確認（<日期> 使用者「<原話>」）」）」。待確認那一行自己寫了日期時，同一個日期要再寫一次。「未確認」第一次標「已確認」不在這條
- 已知限制：日期是機械訊號，不判斷是不是使用者確認的日期。順手在同一行加別的新日期（例「開工條件 2026-12-14 到位」）也會過
- `畫面確認：` 那一行被拿掉，印「use case 改了畫面，畫面確認那一行拿掉了：<檔>（改成「畫面確認：待確認（變更：<改了什麼>）」，不要拿掉）」。`確認狀態：` 那一行被拿掉由上面確認狀態的檢查擋，這裡不重複報
- 兩行的認法：code fence 外第一行，冒號全形半形都收，前面可以有 `- `，寫在檔頭或某一節裡都認
- 節：標題以節名開頭的 `## ` 節，到下一個 `# ` 或 `## ` 為止。code fence 裡的行算內容（fence 裡的標題不算標題），表格的一格也算
- 「畫面」一節只比 markdown 表格與 code fence：表頭、分隔列、資料列都算（改欄名也擋），一節有幾張表都比；表格外的說明段落不比，它講的是怎麼讀這張表。需求要寫進表格：說明句裡寫「第 2 步畫的是…」這類步驟不會被擋。表格的認法：一行帶 `|`、下一行是帶 `|` 的分隔列（`---`，可帶 `:`），到空行或不帶 `|` 的行為止。主流程、例外流程、業務規則照舊整節比
- 不算變更：story-map-diagram 自動產生的區塊（`<!-- story-map-diagram` 到 `<!-- /story-map-diagram -->`）、空行、行尾空白、兩道關的那一行本身，以及其他節（檔頭、測試資料、未決問題…）
- 基準版：有環境變數 `PRE_COMMIT_FROM_REF` 用它，否則用 `HEAD`。commit 時 pre-commit 會先把沒 staged 的改動收起來，工作區就是要 commit 的版本，所以比的是 staged 版與 HEAD
- 不適用：基準版沒有這個檔（新 use case；改名也當新檔）、repo 還沒有 commit。不在 git 印「不在 git，已確認 use case 的變更沒比」；`PRE_COMMIT_FROM_REF` 找不到印「找不到 PRE_COMMIT_FROM_REF=<值>，已確認 use case 的變更沒比」。兩者都不算失敗
- CI 跑 `pre-commit run --all-files` 時工作區就是 HEAD，這條沒東西可比，一定過；要在 CI 抓 `--no-verify` 繞過的 commit，改跑 `pre-commit run --from-ref <主幹> --to-ref HEAD`，比的是主幹與 HEAD 的差（中間的 commit 不逐個看）
- `--root` 要是 repo 根目錄：在 linked worktree 裡 commit 時 hook 帶著 `GIT_DIR`，root 指向子目錄會什麼都比不到

已確認的 use case 不能還有未決問題：同樣有 `docs/product/use-cases/` 就查，檔名格式同上。code fence 外第一行 `確認狀態：`（冒號全形半形都收，前面可以有 `- `；寫在檔頭或某一節裡都認）的值以「已確認」開頭的，有 `## 未決問題` 標題印「已確認的 use case 還有未決問題一節：<檔>:<行>」；第一個 `## ` 之後、code fence 外的內文有「未定」印「已確認的 use case 內文有「未定」：<檔>:<行>」，確認狀態那行本身不查。值不是「已確認」開頭（例「未確認」）或沒有這行的不查。不判斷未決問題的內容。

已確認的 use case 要有測試資料：有 `docs/product/use-cases/` 就查，檔名格式與確認狀態行的認法同上。已確認的檔沒有 `## 測試資料` 標題（code fence 裡的不算）印「已確認的 use case 缺測試資料一節：<檔>（加「## 測試資料」，寫主流程與每個例外流程用到的資料、由哪支腳本建、建在哪個環境）」。這一節到下一個 `# ` 或 `## ` 標題為止，裡面只有空行或 `### ` 這類小標題時印「已確認的 use case 測試資料一節是空的：<檔>:<行>（…）」；表格、清單、code fence 都算有內容。不判斷內容對不對。

已確認的 use case 動到的實體要在領域模型：有 `docs/product/use-cases/` 就查，檔名格式與確認狀態行的認法同上。寫法：

```md
<!-- docs/product/domain-model.md：一個實體一節 ## -->
## 項目
## 工作項目（Project 的一列）

<!-- use case：檔頭或任一節，一行 -->
- 動到的實體與規則：項目、工作項目（目標日、改期理由）、R-012、AIDE-R-024
```

- use case 取 code fence 外第一行 `動到的實體與規則：`，冒號全形半形都收，前面可以有 `- `。用頓號、逗號、分號分隔（全形半形都收），括號裡的不切；每項去掉括號以後的說明與反引號。`R-012`、`AIDE-R-024` 這類規則編號（`R-<數字>`，前面可以接大寫字母加 `-`）不當實體
- 領域模型取 code fence 外的每個 `## ` 標題當一個實體，`###` 以下不算。標題寫成「名稱（說明）」時，引用寫全名或括號前的名稱都認
- 已確認的檔沒有這一行，印「已確認的 use case 缺動到的實體一行：<檔>（加一行「- 動到的實體與規則：項目、工作項目、R-012」，實體用 docs/product/domain-model.md 的 ## 標題）」；這一行沒寫東西，印「…動到的實體一行是空的：<檔>:<行>（…）」；只列規則編號、沒有實體，印「…動到的實體一行只有規則編號：<檔>:<行>（至少列一個實體，…）」；列了模型沒有的實體，每個印一行「use case 引用的實體不在領域模型：<檔>:<行> 的「<實體>」（docs/product/domain-model.md 有：<標題清單>）」
- 有已確認的 use case 而沒有 `docs/product/domain-model.md`，印「缺：docs/product/domain-model.md（…：<已確認的檔>）」。沒有已確認的 use case 就不查模型。未確認的檔不查這一行

use case 邏輯：拿領域模型對 use case，只驗結構，不判斷寫得合不合理。擋到的每一項都是一個要問業務的具體問題（例：這個狀態誰改、這個實體什麼時候結束、這一步失敗了怎麼辦）。四條：

1. **轉換有觸發者**（有 `docs/product/domain-model.md` 就查）：每個 `## ` 實體的「狀態與轉換：」一行（冒號全形半形都收，前面可以有 `- `），它冒號後的值與緊接著的清單項（中間可以隔空行；縮排的非清單行併進上一項，其他不是清單的行就停；只取該節第一行「狀態與轉換：」），凡含 `→` 或 `↔` 的，都要引用至少一個 use case 編號，或寫「不由 use case 觸發：<理由>」（排程、外部系統這類）。只引規則編號（`R-011`）不算。引用到未確認的 use case 也算
2. **實體有生命週期**（同上）：每個 `## ` 實體要有「建立：」與「結束：」兩行（前面可以有 `- `，各取該節第一行）。值要引用 use case 編號且帶步驟，或寫「不由 use case 建立：<理由>」「不會結束：<理由>」。只寫編號沒帶步驟、只寫規則編號都擋
3. **每一步想過失敗**（只查已確認的 use case）：`## 主流程` 的每一步 `n.`，`## 例外流程` 要有 `- na.`、`- nb.`…，或那一步句尾寫「（不會失敗：<理由>）」（括號、冒號全形半形都收，後面可以多一個句號；理由不能含括號）
4. **引用存在**：領域模型（不看確認狀態）與已確認的 use case 裡引用的 use case 編號，`docs/product/use-cases/` 要有那份檔；帶步驟的，步驟要在那份的主流程或例外流程。已確認的 use case，例外流程 `na.` 的 `n` 要是主流程有的步驟

三處「<理由>」只驗有沒有寫：後面沒字、只有空白或空括號都擋，「（不會失敗：）」寫在句中也擋。標籤可以加粗（`**狀態與轉換**：`）。`#`、`##` 標題結束一節；code fence 裡的行不查。寫法：

```md
<!-- docs/product/domain-model.md -->
## 帳號

- 建立：PJ-UC01 第 4 步
- 結束：不會結束：停用後保留身分與追溯，不刪

狀態與轉換：

- 啟用 → 停用：平台管理者停用（R-011；PJ-UC03 第 3 步、3a）
- 停用 → 啟用：不由 use case 觸發：每晚排程跟 Workspace 同步

<!-- 已確認的 use case -->
## 主流程

1. 平台管理者填帳號名稱與密碼
2. 系統建立帳號（不會失敗：名稱重複已在第 1 步擋下）

## 例外流程

- 1a. 帳號名稱已存在 → 不建立，告知已存在
```

引用的認法：`PJ-UC03` 這樣的編號（大寫字母、`-UC`、數字），後面可以接步驟：「第 3 步」（前面可以有括號或冒號，`PJ-UC03（第 3 步）`）、「第 3、4 步」，或空一格寫「3」「3a」；多個步驟用頓號或逗號接（`PJ-UC03 第 3 步、3a`）。全形數字照半形認。空一格的裸數字後面要是行尾或標點才算步驟，`PJ-UC03 3 天後` 的 3 不算。Markdown 連結看連結文字，文字裡沒有編號時看目標檔名：`[PR-UC03](PR-UC03-以工作項目看進度.md) 2b`、`[看進度](PR-UC03-以工作項目看進度.md) 2b` 都算 PR-UC03 的 2b。

訊息（`<檔>:<行>` 都是行號）：

- 「領域模型的狀態轉換沒有 use case 觸發：<檔>:<行>「<實體>」的「<轉換>」（…）」；「領域模型的「不由 use case 觸發：」沒寫理由：…」
- 「領域模型的實體缺「建立：」一行：<檔>:<標題行>「<實體>」（…）」，「結束：」同；「領域模型的「建立：」只寫了 use case 編號，沒帶步驟：…」「…沒引用 use case：…」「…沒寫理由：…」
- 「use case 主流程這一步沒想過會失敗：<檔>:<行> 第 <n> 步（例外流程加一行「- <n>a. <會怎麼失敗> → <怎麼處理>」，或在這一步句尾寫「（不會失敗：<理由>）」）」；「use case 主流程的「不會失敗：」沒寫理由：…」
- 「引用的 use case 不存在：<檔>:<行> 的 <編號>（…）」；「引用的 use case 步驟不存在：<檔>:<行> 的 <編號> <步驟>（<那份檔> 的主流程與例外流程有：…）」；「use case 例外流程對不到主流程的步驟：<檔>:<行> 的 <na>（主流程有：…）」

範例檔在 `tests/fixtures/use-case-logic/`：`寫對/` 四條都過，其他目錄各換一份檔、只紅在一條。

場景涵蓋：宣告了 `contracts` 才查。驗收就是使用者確認過的 use case，每一條都要對得到會跑的場景。feature 檔在場景、`Rule` 或 `Examples` 那一層標步驟標籤：

- `@<use case 編號>-main`：主流程，例 `@AC-UC02-main`
- `@<use case 編號>-<例外編號>`：例外，例 `@AC-UC02-2a`

```gherkin
@AC-UC02
Feature: 登入

  @AC-UC02-main
  Scenario: 帳號密碼正確就進首頁
    Given ...

  @AC-UC02-2a @AC-UC02-2b
  Rule: 密碼錯

    Scenario: 錯一次提示重打
      Given ...
```

```md
<!-- 已確認的 use case：某一條不做自動測試，在那一行結尾寫理由 -->
## 主流程

## 例外流程

- 2a. 密碼錯 → 提示重打
- 2b. 密碼錯三次 → 鎖帳號
- 2c. Google 帳號被停用 → 擋下（不自動測：要真的 Google 帳號才走得到）
```

1. **主流程與每個例外都有場景**（只查已確認的 use case）：主流程有編號步驟的，要有場景標 `-main`；例外流程的每一條 `- na.` 要有場景標 `-na`。某一條不做自動測試，在那一行結尾寫「（不自動測：<理由>）」，主流程寫在 `## 主流程` 標題結尾（括號、冒號全形半形都收，後面可以多一個句號）。理由後面沒字、只有空白或標點，或只寫「無」「沒有」「略」「-」「N/A」「TODO」（全形也算）都擋，寫在句中的空理由也擋
2. **標籤指到的要存在**（不看確認狀態）：`docs/product/use-cases/` 要有那份 use case，例外編號要在它的例外流程。`@AC-UC02-9z`、只寫數字的 `@AC-UC02-2` 都擋
3. **Feature 層的步驟標籤不算**：它套到整份檔的每個場景，等於沒對，標了就擋，也不算涵蓋。`Rule` 層的算，只套到那條 `Rule` 底下的場景
4. **半形、編號大寫、後綴小寫**：`@AC-UC02-2Ａ`、`@AC-UC02-2A`、`@AC-UC02-Main`、`@ac-uc02-2a` 擋下並寫出該怎麼寫（照正規寫法算涵蓋，不會再報一次沒有場景）

步驟標籤的認法：先轉半形、不分大小寫，`@<字母>-UC<數字>-` 後面接 `main` 或數字加字母。只查套到場景上的標籤：檔裡沒有場景、`Rule` 底下沒有場景、檔尾沒接東西的標籤不查。理由不能含括號（同「不會失敗：」）。`@AC-UC02-smoke` 這類其他後綴不管。步驟標籤不代替 use case 標記，場景照樣要有 `@AC-UC02`（標在 Feature 上就好）。檔案範圍、關鍵字與 doc string 的認法同 use case 標記；沒追蹤的 feature 檔不算。

訊息：

- 「已確認的 use case 主流程沒有場景：<檔>:<標題行> <編號>（測主流程的場景上一行標 @<編號>-main；…）」
- 「已確認的 use case 例外沒有場景：<檔>:<行> <na>（測這一條的場景上一行標 @<編號>-<na>；…）」
- 「use case 的「不自動測：」沒寫理由：<檔>:<行> <主流程或 na>（…）」
- 「步驟標籤指到不存在的 use case：<檔>:<行> <標籤>（…）」；「步驟標籤指到不存在的例外：<檔>:<行> <標籤>（<那份檔> 的例外流程有：…；主流程用 @<編號>-main）」
- 「步驟標籤標在 Feature 層不算：<檔>:<行> <標籤>（…）」；「步驟標籤要寫成半形、編號大寫、後綴小寫：<檔>:<行> <標籤>（改成 …）」

範例檔在 `tests/fixtures/scenario-coverage/`。

README 查兩件事。一是「目錄」標題在不在。二是宣告了 `acceptance-docs` 時，要有一行同時含「驗收文件」字樣與一個相對連結，且連結目標是存在的檔（目錄不算）；不用另開一節，例如：

```md
- 產驗收文件：[docs/acceptance/README.md](docs/acceptance/README.md)
```

連結相對 README 所在目錄解析，先去掉 `#` 之後的錨點與 `?` 之後的查詢字串，再做 URL 解碼（中文檔名寫成 `%E9%A9%97...` 也查得到）。`http:` 這類網址、`/` 開頭的路徑、只有錨點的連結、code fence 裡的行不算。路徑含括號時只認一層成對括號，更複雜的用 `<>` 包起來。只有「驗收文件」標題、內文沒有連結的舊寫法會被擋。這支 hook 只在項目的 `.pre-commit-config.yaml` 寫了 `- id: project-skeleton` 才跑。

### story-map-diagram

故事地圖的功能表是系統範圍的唯一來源。這支 hook 從它與 use case 檔產生兩層圖，給項目其他人看，也放進交付文件。圖會拿去列印，所以只用黑白灰。圖只由程式產生，手改會被擋。

讀這些東西：

- `docs/product/story-map.md` 的 H1 標題
- 功能表：第一張表頭同時含「編號」「模組」「功能」「版本」「對應 use case」的表。每列取功能編號、功能、版本，與「對應 use case」欄裡所有 `<大寫字母>-UC<數字>` 形式的編號。抓不到 use case 編號的列（例如寫「未展開」）算未展開。功能表另要有「活動」欄，給下面的漏列檢查用，沒有這一欄算失敗
- 角色地圖：每個標題寫「<角色>的地圖」的段落底下第一張表。表頭第一欄是角色，其後是活動；每列第一欄是版本，其後每格寫功能編號（`AC-F03`，多個用頓號或逗號分開）。圖只畫第一張，漏列檢查看全部
- `docs/product/use-cases/`：檔名 `<編號>-<名稱>.md` 的名稱部分當卡片名稱，找不到檔就用功能欄。第二層另讀每份檔的「前置條件」「完成後狀態」兩行、「## 主流程」與「## 例外流程」
- `git ls-files '*.feature'` 的每個場景：tag 的算法跟 project-skeleton 一樣（Feature、Rule、場景自己的，Scenario Outline 另加 Examples 的）。場景數是 tag 含該編號的場景個數，場景大綱算一個；沒追蹤的 feature 檔不算

#### 第一層：故事地圖

寫成 `docs/product/story-map.svg`，story-map.md 的圖區塊只放 `![故事地圖](story-map.svg)` 一行。

- 欄是活動，照角色地圖表頭的順序；列是版本，照表的列。活動標題黑底白字，寬度跟著該欄最多的卡片數延展
- 格內每個功能編號換成功能表的 use case，一個 use case 一張卡片。卡片兩行：「<編號> <名稱>」與「<N> 個場景」。同一功能有多個 use case 時依編號排序，前綴相同時比數字（UC09 在 UC10 前）。格內的功能照格內寫的順序
- 第一列與第二列之間畫一條虛線，標「第一版範圍線」
- 框線看功能表的版本欄，版本只取第一個詞（遇到逗號、括號、分號、頓號、冒號或空白就切）：

  | 版本欄 | 框線 | 第二行 |
  |---|---|---|
  | 第一版 | 黑 2px | `<N> 個場景` |
  | 其他「第N版」 | 黑 1px | `<N> 個場景` |
  | 不是「第N版」開頭（例「未經版本線，…」） | 黑 1px 虛線 | `<N> 個場景（版本未定）` |
  | 沒有 use case（未展開） | 淺灰點線，字灰色 | `未展開`，第一行寫功能名 |

- 卡片 230×62、間距 14。字太長放不下時壓縮字距，不換行也不截字。字型寫 `Noto Sans CJK TC, Heiti TC, PingFang TC, sans-serif`，畫面上的字形看開圖的機器
- 任一張角色地圖寫了功能表沒有的功能編號（不只畫圖的第一張），或找不到角色地圖表，都算失敗

#### 角色地圖漏列

功能表新增一列，角色地圖忘了加，圖上就少一張卡。所以反過來查：功能表每一列，用「活動」欄與版本欄的第一個詞（切法同上）找格子，所有角色地圖裡表頭有這個活動、列名是這個版本的格子，至少一格要列這個功能編號。一格都沒有就失敗，印出功能編號、活動、版本與該加進哪裡，例如：

```text
- PJ-F05（活動「管理平台」、版本「第一版」）角色地圖沒列：加進「平台管理者的地圖」第一版列「管理平台」格
```

| 情況 | 怎麼算 |
|---|---|
| 有這個活動的地圖裡，有這個版本的列 | 這些格子任一格列了才過；列在同一欄的別的版本列不算 |
| 有這個活動的地圖都沒有這個版本的列（版本寫「未定」「已下架」「未經版本線，…」，或還沒開列的「第三版」） | 這個活動那一欄任一列列了就過；哪一列都沒有就失敗，請它加進那一欄 |
| 活動不在任何角色地圖的表頭 | 失敗：把活動加進某張角色地圖並列進格子，或改功能表的活動欄 |
| 活動欄空白 | 失敗 |

已下架、版本未定的功能也要列，地圖上用虛線框表示它們。同一編號在功能表出現兩次只看第一列，跟畫圖一致。

#### 第二層：use case 流程圖

每份有「## 主流程」的 use case 檔，在「## 主流程」之前放圖區塊，內容是 Mermaid `flowchart TD`。沒有主流程段的檔不動。

- 開頭是圓角框「**<編號> <名稱>**」，第二行「前置：<前置條件>」；結尾是圓角框「完成：<完成後狀態>」
- 主流程的每一步（`1. …`）一個粗框，依序連
- 例外流程的每一條（`- 4a. <原因> → <結果>`）照活動圖畫成分岔：第 4 步與下一步（或完成）之間放一個菱形，寫「<原因>？」（原因已經以問號結尾就不再加）。「是」的線接灰框「4a <結果>」，「否」的線接下一步。同一步有多個例外時依字母串菱形，前一個的「否」接下一個菱形，最後一個的「否」接下一步
- 灰框只寫結果，不畫「結束」也不畫接回主流程的線：原稿沒寫例外處理完是停下還是接回
- 圖下一行圖例，說明粗黑框、菱形、灰框各代表什麼。圖例在區塊裡，GitHub 看原稿與渲染後的頁面都看得到
- 例外的步驟編號在主流程裡找不到，或例外編號重複，都算失敗
- 文字裡的 `&`、`<`、`>`、`"` 轉成 `#amp;`、`#lt;`、`#gt;`、`#quot;`，反引號換成單引號

#### 區塊與更新

story-map.md 的區塊第一次寫入時放在 H1 之後第一段之後，之後原地更新。「第一段」是 H1 之後第一個非空白的連續行：H1 後面直接接小標時，區塊會插在小標之後，所以 H1 後先寫一段說明。兩種檔的區塊都長這樣（use case 檔的中間是 Mermaid）：

```md
<!-- story-map-diagram：自動產生，不要手改。更新：STORY_MAP_DIAGRAM_WRITE=1 pre-commit run story-map-diagram --all-files -->
![故事地圖](story-map.svg)
<!-- /story-map-diagram -->
```

預設只比對：SVG 或區塊跟算出來的不同、或還不存在，就失敗，列出是哪些檔，並印出更新指令。更新：

```sh
STORY_MAP_DIAGRAM_WRITE=1 pre-commit run story-map-diagram --all-files
git add docs/product/
```

一定要帶 `--all-files`：不帶時 pre-commit 會先把沒 stage 的改動藏起來，hook 讀到的是舊內容。環境變數 `STORY_MAP_DIAGRAM_WRITE=1` 或參數 `--write` 才寫檔。改了功能表、角色地圖、use case 檔或 feature 檔的 tag 與場景，圖就會過期，commit 時被擋。沒有 `docs/product/story-map.md` 的項目直接通過；有 story-map.md 但找不到功能表、沒有 H1，或區塊沒有結尾標記，都算失敗。檔頭的 BOM 與 CRLF 換行寫回時照原樣保留。

### commit-identity

公開 repo 在沒設 `user.name`、`user.email` 的機器上 commit 時，git 會用本機預設身分（真名、主機名 email），推上去才發現。這支 hook 在 commit 前讀作者與提交者的 email，不在清單就擋下，並印出該設的 `git config user.name`、`git config user.email` 兩行。

```yaml
      - id: commit-identity
        args: [--email, you@example.com, --email, 12345+you@users.noreply.github.com]
```

- 允許的 email 一律由 `--email` 給，可給多次；一個都沒給時當成設定錯誤，回 2
- 身分用 `git var GIT_AUTHOR_IDENT`、`git var GIT_COMMITTER_IDENT` 取，跟 git commit 的算法相同。環境變數 `GIT_AUTHOR_EMAIL` 會蓋過 `user.email`，只讀設定會放過它
- 作者與提交者都查：rebase、cherry-pick 會保留原作者、換上目前的提交者，兩者會不同。提交者是本機預設身分時 GitHub 一樣看得到
- `always_run: true`：只刪檔或空 commit 時沒有檔案交給 hook，少了它就不會跑
- 取不到身分（例如設了 `user.useConfigOnly=true` 卻沒設 email）也算失敗
- CI 跑 `pre-commit run --all-files` 時 commit 已經存在，runner 也沒設身分，所以用 `SKIP=commit-identity` 略過

## 項目怎麼接

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/is7and22/dev-checks
    rev: v0.4.0          # 用 tag，pre-commit autoupdate 升級
    hooks:
      - id: ticket-format
      - id: forbidden-text
        args: [--pattern, "某個不該出現的字串"]
      - id: project-skeleton
      - id: story-map-diagram
      - id: commit-identity
        args: [--email, you@example.com]
      - id: spec-commit-ref
      - id: traceability
```

```sh
pre-commit install                          # 裝成 git pre-commit
pre-commit install --hook-type commit-msg   # spec-commit-ref 用
pre-commit run --all-files                  # CI 與手動全掃
```

接了 `commit-identity` 的項目，CI 跑 pre-commit 的那一步要設環境變數 `SKIP: commit-identity`：CI 的 runner 沒設身分，不略過一定紅。

本 repo 是 private：CI 拉它要有讀取權限的 token（GitHub Actions、Bitbucket Pipelines 各設一次）。

## 開發

- 檢查用 Python 寫，相依登記在 `pyproject.toml`（PyYAML，讀 compose 檔）；pre-commit 裝 hook 時會一起裝
- 新增檢查：寫在 `checks/`，登記在 `.pre-commit-hooks.yaml`，測試放 `tests/`，更新上表
- 工具版本固定在 `mise.toml`（Python、pre-commit）：`mise install`
- 測試：先 `python -m pip install -e .` 裝相依，再 `python -m unittest discover -s tests -t .`。`tests/test_try_repo.py` 在暫存 repo 裡走真的 pre-commit 框架，本機沒裝 pre-commit 時略過，CI 不略過
- `forbidden-text` 不檢 `.pre-commit-config.yaml`：它本身一定含 pattern 的字面。引用端自己寫 `exclude` 會蓋掉這個預設，要把它併進去
- 發版：改完打新 tag，引用的項目跑 `pre-commit autoupdate`
