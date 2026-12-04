# project-skeleton 加一條：compose 裡自建映像的服務都要設 OTEL_SERVICE_NAME

主題歸：mini-16（協調 session 名稱，回報與提問用 SendMessage 傳給它）
角色：backend

authorized: 「可以，兩處都改」（2026-12-04，使用者對 mini-16；回覆協調提的「技術棧加三種資料收法」與「project-skeleton 檢查 compose 每個服務都設 OTEL_SERVICE_NAME」）
範圍解讀（可被駁回）：「每個服務」限 compose 裡有 `build:` 的服務（自建映像）；資料庫、Collector、OpenObserve 這類第三方映像不查。

## 一句話

規則：收請求的自建服務都要做 OpenTelemetry 零程式注入，漏一個 trace 就在那裡斷成兩條，不會有錯誤訊息。把它做成 `project-skeleton` 的一項：項目的 compose 檔裡，有 `build:` 的服務，`environment` 要有 `OTEL_SERVICE_NAME`。

## 已經做完

- `checks/project_skeleton.py` 已查 compose 檔存在（`compose.yaml` 或 `compose.yml` 其一），本單在同一支加內容檢查
- 實測對象 `~/projects/faninsights`（main）：`backend`、`agent`、`mcp` 有設；`copilot-runtime` 有 `build:` 而沒設，本單的檢查要抓到它

## 這一步要改

1. `checks/project_skeleton.py`：讀根目錄的 compose 檔（只讀主檔，不讀 `compose.dev.yml` 這類疊加檔），列出有 `build:` 而 `environment` 沒有 `OTEL_SERVICE_NAME` 的服務，每個印一行：服務名、缺什麼、怎麼補（Python 用 `opentelemetry-instrument`、Node 用 `NODE_OPTIONS` 載 `@opentelemetry/auto-instrumentations-node`，兩者都設 `OTEL_SERVICE_NAME`）
2. `environment` 有兩種寫法（mapping 與 `KEY=value` 清單）都要認；YAML 合併鍵 `<<: *anchor` 帶進來的也算（faninsights 用 anchor 帶共用的 `OTEL_*`）
3. 讀 YAML 要用解析器，不用正規表示式；要加相依（例 PyYAML）就加在 `pyproject.toml`
4. `tests/test_project_skeleton.py` 加測試：mapping 缺、清單缺、anchor 帶進來算有、沒有 `build:` 的不查、兩種寫法都有設的過
5. README 該 hook 的說明加一行

實際路徑：項目 commit 或 CI 跑 `pre-commit run --all-files` → `project-skeleton` → `checks/project_skeleton.py` 讀根目錄 compose 檔
寫入端：無（只讀檔）
驗收分派：執行者自驗（規則與檔案，不開 qa）
手冊：不適用（開發者工具）

資源：手機 無；頻道 無；併主幹 執行端照收尾規則；閘門 無；等 無

## 驗收

1. 對 faninsights 主 checkout 跑本分支的檢查，失敗且只列 `copilot-runtime`（服務名在輸出裡）；把它加上 `OTEL_SERVICE_NAME` 的暫存副本再跑，這一項過。拿掉 `backend` 的 `OTEL_SERVICE_NAME` 會紅
2. 新測試在本 repo 的全套測試裡綠；把檢查函式改成永遠回「沒問題」時，第 4 步至少一支會紅

## 最容易漏的地方

- anchor 合併沒處理：faninsights 的 `<<: *otel-env` 不含服務名，每個服務自己再寫 `OTEL_SERVICE_NAME`；若解析器沒展開合併鍵，有設的也可能被當成沒設，或反過來
- 檢查只看主 compose 檔：疊加檔裡補的不算，避免本機有、部署沒有
- 本 repo 打新 tag 後，引用它的項目升版就會被這條擋；faninsights 現在會紅

## 不要做

- 不改 faninsights（copilot-runtime 的注入另開單）
- 不打 tag（協調決定）
- 不擴到檢查啟動指令有沒有 `opentelemetry-instrument`；發現非做不可就停下來回報 mini-16

## 進度

13:16 backend-otel-service-name：實作與驗收完成，全套 162 個測試綠（含走 pre-commit 框架的測試）

- `checks/project_skeleton.py` 加 `check_otel_service_name`：讀 `compose.yaml`（優先）或 `compose.yml`，有 `build:` 的服務 `environment` 要有 `OTEL_SERVICE_NAME` 且有值；每個缺的服務印一行，含服務名與補法
- 解析用 `yaml.safe_load`，`<<:` 合併鍵（含 `<<: [*a, *b]`）由它展開；`pyproject.toml` 加 `dependencies = ["PyYAML>=6"]`，pre-commit 裝 hook 時一起裝
- CI 在 unittest 前加 `python -m pip install -e .`：單元測試直接 import 檢查程式，要先有 PyYAML
- 解讀（可被駁回）：只寫鍵不給值（`KEY:`、`- KEY`、`- KEY=`）視為從 shell 帶入，不算有設，訊息另寫「有寫鍵但沒給值」；`extends:` 不展開，README 寫明
- 驗收 1：faninsights 主 checkout（main 6d00725）exit 1，只列 `copilot-runtime`；暫存副本補上後 exit 0；再拿掉 `backend` 的設定，紅且只列 `backend`
- 驗收 2：`check_otel_service_name` 改成直接 return，`OtelServiceNameTest` 11 支紅 10 支（壞 YAML 那支也紅）

diff 審查：唯讀子代理審 `origin/main..HEAD`。項目沒有 CLAUDE.md，也沒指定審查 skill，照「ruff 與既有測試」審。必修 0。可修三項已修：無值的訊息寫清楚；清單寫法的鍵不去空白（`- 'OTEL_SERVICE_NAME = x'` 不算有設，加了測試）；README 註明 `extends:` 不展開。不修：ruff UP032（f-string）4 條，既有程式都用 `.format`，照既有寫法
