# project-skeleton：擋會蓋掉 dev 命名空間的 dev.py 與 dev/__init__.py

主題歸：mini-16（協調 session 名稱，回報與提問用 SendMessage 傳給它）
角色：backend
範圍：`checks/project_skeleton.py` 加一條檢查、測試、README

## 一句話

agent 共用層 agent-kit 的 import 前綴是 `dev`，是沒有 `__init__.py` 的命名空間套件。項目裡只要有 `dev.py`，或帶 `__init__.py` 的 `dev/` 資料夾，落在 Python 的搜尋路徑上，`from dev.chat import …` 就整個失敗，錯誤只寫 `No module named 'dev.chat'`，看不出是被蓋掉。project-skeleton 加一條：git 追蹤的檔案裡有這兩種就紅。

authorized: 「可以，照方案做」（2026-12-07，使用者對協調 mini-16；方案第 6 步）。前綴裁定原話：「用 dev,用is7and22 很多時候看起來怪怪的」
範圍解讀（可駁回）：不論項目有沒有用 agent-kit 都查，因為之後才接上的項目不會記得先查。

## 已經做完

- 本機各 repo 掃過：目前沒有 `dev.py` 或 `dev/__init__.py`（faninsights 有 `docs/dev/`，沒有 `__init__.py`，不算）

## 這一步要改

1. `checks/project_skeleton.py`：仿 `check_dir_names` 讀 `git ls-files -z`，檔名是 `dev.py`（任何深度），或路徑是 `dev/__init__.py`、`*/dev/__init__.py`，各報一行錯誤：「會蓋掉 dev 命名空間（agent-kit）：<路徑>，改名」
2. 掛進 `main` 的檢查序列，與其他檢查一樣不論宣告什麼都查
3. 測試：違規兩種各一份要紅、`docs/dev/readme.md`（沒有 `__init__.py` 的 dev 資料夾）與 `devtools.py`、`dev_utils.py` 不紅
4. README 的 project-skeleton 一節補一句

實際路徑：項目 `pre-commit run project-skeleton` → `project_skeleton.main` → 新檢查讀 `git ls-files` → 違規時結束碼 1
寫入端：無，只讀 git 追蹤的路徑
驗收分派：執行者做驗收 1 到 3（規則與檔案，不開 qa）
手冊：不適用（開發者工具）
資源：手機 無；頻道 無；併主幹 執行端照收尾規則；閘門 無；等 無

## 驗收

1. 假項目有 `scripts/dev.py`：紅，訊息列出路徑。只查根目錄就紅
2. 假項目有 `agent/dev/__init__.py`：紅；只有 `docs/dev/readme.md`：不紅。把條件寫成「有 dev 資料夾就紅」就會誤報
3. 既有測試全綠；`pre-commit run --all-files` 綠

## 最容易漏的地方

- 只查根目錄不夠：Python 專案的搜尋路徑常是子目錄（例：`agent/`、`src/`），蓋掉命名空間的檔可能在任何一層
- `devtools.py`、`dev_utils.py` 這類名字不能誤報，比對要用完整檔名
- 打 tag 由協調做，不要打

## 不要做

- 不改其他檢查
- 發現要改的不只這些，停下來回報 mini-16

## 進度

12:44 backend-dc-dev-namespace-guard：完成，待併 main。

- 檢查：`checks/project_skeleton.py` 加 `check_dev_namespace`，讀 `git ls-files -z`，路徑最後一段是 `dev.py`，或最後兩段是 `dev/__init__.py` 就報「會蓋掉 dev 命名空間（agent-kit）：<路徑>，改名」。掛在 `check_dir_names` 後面，不論宣告什麼都查；其他檢查沒動
- 驗收 1：`scripts/dev.py`、根目錄 `dev.py` 都紅，訊息列出路徑
- 驗收 2：`agent/dev/__init__.py`、根目錄 `dev/__init__.py` 紅；`docs/dev/readme.md`、`agent/dev/chat.py` 不紅；`devtools.py`、`dev_utils.py`、`scripts/mydev.py`、`devx/__init__.py` 不紅
- 驗收 3：`python -m unittest discover -s tests -t .` 171 個全綠（含 try-repo，pre-commit 有跑沒略過）；`pre-commit run --all-files` 綠
- README：工具表與 project-skeleton 一節各補一句
- 版本與 tag 沒動

diff 審查：唯讀子代理。本 repo 沒有指定審查 skill（收尾規則寫「技術 skill：無」），所以沒載 skill，改對照既有檢查與測試的寫法。

- 必修 0。子代理逐一改壞條件（只查根目錄、有 dev 資料夾就紅、子字串比對、拿掉 `__init__.py` 條件、不掛進 `check()`），各有測試轉紅
- 可修，已修：拿掉 `-z` 沒有測試會紅，補 `工具/dev.py` 的測試（沒用 `-z` 時 git 把路徑加引號跳脫，比對不到）；README「結尾是 `dev/__init__.py`」改成「最後兩段是」，免得讀成 `mydev/__init__.py` 也算
- 不修：任何深度的 `dev.py` 都紅，含不在搜尋路徑上的（單子明訂任何深度）；`Dev.py`、`.pyc` 不查（import 分大小寫，編譯產物不進 git，單子只列兩種）；ruff 的 UP032 照既有 `.format` 寫法
