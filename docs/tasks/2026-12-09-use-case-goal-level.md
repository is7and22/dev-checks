---
type: ticket
status: closed
session: backend-use-case-goal-level
repo: dev-checks
dispatched_at: 2026-12-09T22:23:07
closed_at: 2026-12-09T22:25:46
closed_sha: 13d7908
---
# project-skeleton：每份 use case 要有「目標層級：」行

主題歸：dave-99（協調 session 名稱，回報與提問用 SendMessage 傳給它）
角色：backend
範圍：`checks/project_skeleton.py` 加一條檢查、`tests/test_project_skeleton.py`、故意寫壞的範例檔、README 的 project-skeleton 一節

## 一句話

use case 要寫在使用者目標層級（參與者做完會滿意離開的一件事）；登入、選角色、看列表這類子功能併進上層。對不對由人判，機器只擋「有沒有答」：`docs/product/use-cases/*.md` 每份都要有一行 `- 目標層級：使用者目標（<理由>）`，沒有這行或括號裡是空的就紅。

authorized: 「要」（2026-12-09，回答「讓機器擋『有沒有答』，讓人判『答得對不對』：dev-checks 加 hook，每份 use case 要有『目標層級：使用者目標（理由）』，沒有或理由空白就擋，只檢查格式」）
範圍解讀（可駁回）：放進 project-skeleton，不另開 hook id。project-skeleton 每個項目都已經掛著、`always_run`，項目只要升 tag 就生效，不必改各項目的 `.pre-commit-config.yaml`；它也已經在查 use case 標記，同一類檢查。

## 已經做完

- faninsights 的 use case 已全部補上這一行（faninsights main 5706a5c，15 份），格式見下

## 這一步要改

1. 格式：檔頭（第一個 `## ` 之前）有一行 `- 目標層級：使用者目標（理由）`。冒號全形半形都收（照 story_map_diagram 的 `field` 寫法）；括號用全形；理由去掉空白後不能是空的
2. `checks/project_skeleton.py`：`docs/product/use-cases/` 存在時，逐份檢查（只看檔名形如 `<編號>-<名稱>.md` 的，`README.md` 不查）。缺行報「缺目標層級：<路徑>，在檔頭加一行『- 目標層級：使用者目標（理由）』」；有行但不是「使用者目標」開頭、沒有括號或理由空白，各報一行說明哪裡不對。只看格式，不判斷理由寫得對不對，不比對關鍵字
3. 掛進 `main` 的檢查序列。沒有 `docs/product/use-cases/` 的項目直接通過
4. 故意寫壞的範例檔：放 `tests/` 底下的固定資料（例 `tests/fixtures/use-case-goal-level/`），至少三份會紅（沒有這行、括號空白、寫成「子功能（…）」）、一份會過；測試對它們跑檢查，紅的要紅、過的要過
5. README 的 project-skeleton 一節補一句

實際路徑：項目 `pre-commit run project-skeleton` → `project_skeleton.main` → 新檢查讀 `docs/product/use-cases/*.md` 的檔頭 → 違規時結束碼 1
寫入端：無，只讀 use case 檔
驗收分派：執行者自驗（格式檢查，不開 qa）
手冊：不適用（開發者工具）
風險：低（只加一條格式檢查，不改既有檢查）
資源：手機 無；頻道 無；併主幹 執行端照收尾規則；閘門 無；等 無

## 驗收

1. 範例檔三份壞的各紅一次、錯誤訊息指出檔案與哪裡不對；好的那份過。會紅：檢查沒掛進 main，或只查檔案存在不查理由
2. 理由只有空白（`（ ）`）也紅。會紅：只比對括號存在
3. 用 `pre-commit try-repo` 對 faninsights main 跑 project-skeleton，綠；把其中一份的目標層級行拿掉再跑，紅。結果寫進進度
4. 全部測試綠

## 最容易漏的地方

- 「目標層級」寫在第一個 `## ` 之後（例如寫進主流程段）也算有，會讓格式不一致的檔通過，不會有錯誤訊息。只認檔頭
- use case 目錄裡的 README 或非 `<編號>-<名稱>.md` 的檔被查到，正常項目反而紅
- 冒號只收全形，faninsights 以外的項目寫半形就紅

## 不要做

- 不判斷理由寫得對不對，不用關鍵字或模型判斷語意
- 不打 tag（收尾規則：協調決定），不改任何項目的設定
- 發現非改既有檢查不可，停下來回報

## 進度
- 22:23 session-window：派出 backend-use-case-goal-level
- 22:25 backend-use-case-goal-level：完成。`checks/project_skeleton.py` 加 `check_use_case_goal_level`，掛在 `check()` 裡、不看宣告，有 `docs/product/use-cases/` 就查；只認檔頭（第一個 `## ` 之前、fence 外）、檔名 `<大寫字母>-UC<數字>-<名稱>.md`。範例檔 `tests/fixtures/use-case-goal-level/`：會紅 4 份（沒有這行、理由空白、寫成子功能、寫在主流程段），沒有括號 1 份，會過 2 份（含半形冒號）；另測全形空白理由、半形括號、README 與不合檔名的不查。既有 `UseCaseTagTest` 的 use case 範例內容補上目標層級行（原本只有標題，加了新檢查會紅），測的東西沒變
  - 驗收 1、2：`UseCaseGoalLevelTest` 各案例綠；訊息含檔案路徑與哪裡不對（例「目標層級的理由是空的：docs/product/use-cases/XX-UC03-理由空白.md（寫的是「使用者目標（ ）」）」）
  - 驗收 3：faninsights main 5706a5c 的 clone 上 `pre-commit try-repo <本分支> project-skeleton --all-files` → Passed；刪掉 AC-UC02 的目標層級行再跑 → exit 1，「缺目標層級：docs/product/use-cases/AC-UC02-建立帳號.md，在檔頭（第一個 ## 之前）加一行『- 目標層級：使用者目標（理由）』」
  - 驗收 4：`python -m unittest discover -s tests -t .` 191 個綠
  - diff 審查：風險低，不做
- 22:25 session-window：結案 backend-use-case-goal-level @ 13d7908
