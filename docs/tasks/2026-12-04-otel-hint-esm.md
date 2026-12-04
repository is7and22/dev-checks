# project-skeleton 缺 OTEL_SERVICE_NAME 的補法改成 ESM 也成立的寫法

主題歸：mini-16（協調 session 名稱，回報與提問用 SendMessage 傳給它）
角色：backend

authorized: 「可以，兩處都改」（2026-12-04，使用者對 mini-16；本單修正同一項檢查的錯誤訊息）

## 一句話

`checks/project_skeleton.py:45` 的補法寫 `NODE_OPTIONS=--require …/register`。ESM 專案（`"type": "module"`）照這樣補不會報錯，但收請求沒有 span、送出的 fetch 另起一條 trace。改成實測可行的寫法。

## 已經做完

- 2b3d588 加了這項檢查
- faninsights 3175c89 實測：ESM 的 Node 服務要 `NODE_OPTIONS=--experimental-loader=@opentelemetry/instrumentation/hook.mjs --import @opentelemetry/auto-instrumentations-node/register`，且 `@opentelemetry/instrumentation` 列為直接依賴

## 這一步要改

1. 錯誤訊息的 Node 補法改成：CommonJS 用 `--require …/register`；ESM 用上面那串，並註明兩個套件都要是直接依賴
2. 有斷言舊字串的測試跟著改

實際路徑：`checks/project_skeleton.py` 的錯誤訊息常數
寫入端：無（只改訊息字串）
驗收分派：執行者自驗，不開 qa
手冊：不適用（開發者工具）

資源：手機 無；頻道 無；併主幹 執行端照收尾規則；閘門 無；等 無

## 驗收

1. 拿一份缺 `OTEL_SERVICE_NAME` 的 compose 跑，輸出含 `--experimental-loader` 與 `--import`；全套測試綠

## 最容易漏的地方

- 只寫 `--import` 不寫 loader：補完照樣不報錯，span 仍出不來

## 不要做

- 不改檢查邏輯；不打 tag

## 進度

13:43 backend-otel-hint-esm：`OTEL_HOWTO` 的 Node 補法分成 CommonJS（`--require …/register`）與 ESM（`--experimental-loader=@opentelemetry/instrumentation/hook.mjs --import …/register`，兩個套件列為直接依賴，並註明只寫 `--import` 不報錯但沒有 span）。檢查邏輯沒動。測試斷言 loader、`--import`、直接依賴三段；README 同步一句。

驗收：缺 `OTEL_SERVICE_NAME` 的 compose（`services: api: build: .`）跑 `project-skeleton --root`，輸出含 `--experimental-loader` 與 `--import`。全套 162 個測試綠，pre-commit 綠。

diff 審查：唯讀子代理，本 repo 沒有指定的技術 skill，照 ruff 與既有測試審。結論是訊息、`.format()`、README、檢查邏輯都沒問題。兩項小問題已處理：跑測試產生的 `uv.lock` 不提交；補上「直接依賴」那句的斷言。
