# 新 hook `project-skeleton`：項目骨架缺了或放錯地方，commit 時就擋

主題歸：dave-ba（協調 session 名稱，回報與提問用 SendMessage 傳給它）
角色：backend

## 一句話

新項目的骨架（固定檔案與目錄、選配部分、共用 repo 的引用方式）已經定了，但現在只有協調手動跑一支腳本檢查，而且只查「有沒有」，不查「放錯地方」。改成本 repo 的一個 hook，項目 commit 時與 CI 跑 pre-commit 時就擋。裁定見協調紀錄。

## 已經做完

- 骨架清單目前在協調那邊的一支腳本，下面「清單」一節就是它的全部內容，照搬進本 repo，之後本 repo 是唯一來源
- 第一個照骨架補齊的項目：`~/projects/faninsights`（main @ da34afb），可以拿它實測，預期除了本單新加的規則外全過

## 清單（照搬）

每個項目都要有：

| 位置 | 種類 | 放什麼 |
|---|---|---|
| `README.md` | 檔 | 怎麼起、怎麼測；要有「目錄」一節（新規則，見下）|
| `CLAUDE.md` | 檔 | 項目規則、技術 skill 指標 |
| `.claude/skills` | 目錄 | 技術 skill |
| `mise.toml` | 檔 | 工具版本 |
| `.env.example` | 檔 | 設定範例；`.env` 不進版控 |
| `.gitignore` | 檔 | 至少排除 `.env` |
| `.pre-commit-config.yaml` | 檔 | 引用本 repo |
| `compose.yaml` 或 `compose.yml` | 其一 | 本機與部署共用的服務 |
| `scripts/check_all.sh` | 檔 | 全套檢查，CI 只呼叫它 |
| `.github/workflows` 或 `bitbucket-pipelines.yml` | 恰好一個 | CI，兩個都有算錯 |
| `docs/tasks`、`docs/adr` | 目錄 | 派工單、決定紀錄 |

選配（項目宣告了才要有）：

| 選配 | 要有 |
|---|---|
| 契約 | `docs/contracts/` |
| 介面 | `docs/design/` |
| 部署 | submodule `vendor/infra-kit`（釘 tag）、`deploy/ansible/inventory/`、`deploy/ansible/vars/project.yaml` |
| 驗收文件 | submodule `vendor/acceptance-docs`（釘 tag）、`documents/acceptance/圖/`、`documents/acceptance/紀錄/`、`documents/acceptance/scripts/make-acceptance.sh`；README 要有「驗收文件」一節 |

只定位置、用到才建：劇本測試放 `e2e/`。

## 這一步要改

1. 選配的宣告改在項目 repo 裡：項目根目錄一個小檔（檔名與格式你定，只用標準函式庫讀得了，例 TOML），列出選了哪些；沒有選配也要有這個檔並明寫空。沒有這個檔就擋，訊息給出範例
2. `checks/project_skeleton.py`：照「清單」查缺的，每一項印「缺：位置（放什麼）」
3. 放錯地方也擋，第一批：`tests/e2e/`、`automated-tests/`（劇本要放 `e2e/`）；`docker-compose*.yml`、`docker-compose*.yaml`（用 `compose.yaml`／`compose.yml`）；`.gitmodules` 裡不在 `vendor/` 底下的 submodule；`doc/`、`docs/decisions/`（決定紀錄放 `docs/adr/`）。每一條印「放錯：路徑 → 應該放哪」
4. README 標題：要有「目錄」一節；宣告驗收文件時另要「驗收文件」一節。只查標題在不在，不查內容
5. submodule「釘 tag」：`.gitmodules` 有登記、git index 裡是 gitlink。submodule 有 checkout 時再查 HEAD 正好是一個 tag；沒有 checkout 時（CI 不拉 private 的 acceptance-docs）只查前兩項，並印一行「未 checkout，tag 沒查」，不算失敗
6. `.pre-commit-hooks.yaml` 登記 `project-skeleton`：`always_run: true`、`pass_filenames: false`
7. README「有哪些檢查」表加一列，寫明宣告檔的格式與範例；「放錯地方」清單也寫在 README 的同一處

實際路徑：項目 `.pre-commit-config.yaml` 加 `- id: project-skeleton` → `git commit` 與 CI 的 `pre-commit run --all-files` 跑 `checks/project_skeleton.py` → 讀項目根目錄的宣告檔與檔案樹
寫入端：無（只讀檔案樹與 git index）
驗收分派：執行者做驗收 1 到 4（規則與檔案，不開 qa）
手冊：不適用（開發者工具）

資源：手機 無；頻道 無；併主幹 執行端照收尾規則；閘門 無；等 無

## 驗收

1. 每條規則各一份會紅的假項目測試（缺檔、缺目錄、選配缺、CI 兩個都有、每一條放錯地方、README 缺標題、submodule 沒登記、submodule checkout 了但不在 tag 上、沒有宣告檔），訊息說出缺什麼或該放哪。拿掉任一條規則對應的測試會紅
2. submodule 沒有 checkout 時不失敗、印「tag 沒查」；有 checkout 且在 tag 上時過
3. 拿 faninsights（da34afb）實跑：加上宣告檔（介面、契約、部署、驗收文件）後，只剩 README 缺「目錄」一節這類本單新規則的項目，進度列出實際輸出
4. 測試綠、`pre-commit run --all-files` 綠；`pre-commit try-repo` 對一個假項目跑得起來（既有 `test_try_repo.py` 的做法）

## 最容易漏的地方

- CI 環境沒有 private submodule 的 checkout，tag 檢查若當成失敗，所有用驗收文件的項目 CI 會全紅
- 只用標準函式庫：pre-commit 用項目的 Python 跑，讀宣告檔不能靠 PyYAML
- 「放錯地方」誤判既有項目的合理路徑：hook 只在項目自己加了 `- id: project-skeleton` 才跑，沒加的項目不受影響；不要把規則做成預設全開
- `.gitmodules` 的 path 解析要照 git 的格式（`path = ...` 前可能有 tab）

## 不要做

- 不改既有兩支檢查
- 不打 tag（協調打）
- 發現要改的不只這些，停下來回報 dave-ba

## 進度

11:55 backend-skeleton-hook：完成，待併 main。

- 宣告檔：項目根目錄 `project-skeleton.toml`，`optional = [...]`，可選 `contracts`、`design`、`deploy`、`acceptance-docs`；用標準函式庫 `tomllib` 讀，所以 pre-commit 的 Python 要 3.11 以上（README 寫明）。選配名拼錯也擋
- 版本：`pyproject.toml` 與 README 範例改成 0.3.0，tag 沒打
- 驗收 1：`tests/test_project_skeleton.py` 每條規則各有會紅的案例；另把每條規則逐一拿掉（20 處）跑測試，全部轉紅
- 驗收 2：submodule 沒 checkout 時過，印「未 checkout，tag 沒查」；checkout 在 tag 上過；不在 tag 上紅
- 驗收 3：faninsights da34afb 的 clone 加上 `optional = ["design", "contracts", "deploy", "acceptance-docs"]`。submodule 沒 checkout 時輸出：

  ```
  vendor/infra-kit：未 checkout，tag 沒查
  vendor/acceptance-docs：未 checkout，tag 沒查
  缺：README.md「目錄」一節（標題要有這一節）
  ```

  submodule 從本機 checkout（v0.4.0、v0.1.0）後只剩「缺：README.md「目錄」一節」。沒加宣告檔時另多一行「缺：project-skeleton.toml」並附範例
- 驗收 4：`python -m unittest discover -s tests -t .` 72 個全綠（含 try-repo，pre-commit 4.7.0 有跑沒略過）；`pre-commit run --all-files` 綠；新增 `test_project_skeleton_try_repo_red_then_green` 走 `try-repo`

diff 審查：唯讀子代理。本 repo 沒有指定審查 skill（收尾規則寫「技術 skill：無」），所以沒載 skill，改對照既有檢查與測試的寫法。

- 必修 1，已修：在 linked worktree 裡 commit 時，git 給 hook 設了 `GIT_DIR`，進 submodule 查 tag 會查到上層項目的 HEAD，submodule 明明在 tag 上也判紅。子代理用真的 pre-commit 重現過。修法是進 submodule 查詢時拿掉 repo 定位變數，根目錄的 `ls-files` 照舊繼承（partial commit 的暫存 index）。補了帶 `GIT_DIR` 的測試，拿掉修法會紅；重跑重現腳本已不紅
- 可修，已修：`.gitmodules` 的 section 名不分大小寫、沒加引號時去掉行尾 `;`／`#` 註解；README 補「pre-commit 只在失敗時顯示輸出，要看 tag 沒查那行用 `pre-commit run -v`」與 Python 3.11 的要求
- 不修：選配名拼錯就擋（這是檢查宣告檔格式，不是新骨架規則，靜靜通過更糟）；`docker-compose*` 只查根目錄，README 寫明；放錯地方看檔案樹，未追蹤的 `tests/e2e/` 也會紅，hook 只在項目登記後才跑
