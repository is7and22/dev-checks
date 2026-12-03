# project-skeleton：資料夾名只用英文，驗收文件路徑改 docs/acceptance/

主題歸：dave-ba（協調 session 名稱，回報與提問用 SendMessage 傳給它）
角色：backend

authorized: 「資料夾用英文.檔名可以中文」（2026-12-03，使用者對 faninsights 執行 session backend-acceptance-under-docs，轉回協調）；「照建議」（2026-12-03，使用者對 dave-ba，回答四點：faninsights docs/開發→docs/dev、docs/驗收文件→docs/acceptance、圖→figures、紀錄→records，檔名維持中文；dev-checks v0.3.3 改英文路徑並加「資料夾名有非英文字元就擋」；acceptance-docs README 路徑跟著改；只管項目 repo，dave wiki 與 tp1999 不改）

## 一句話

使用者定了項目 repo 的資料夾名只用英文，檔名可以中文。hook 現在查的驗收文件路徑是中文資料夾（`docs/驗收文件/`、`圖/`、`紀錄/`），改成英文；另加一條規則：git 追蹤的路徑裡，任何一層資料夾名有非 ASCII 字元就擋。

## 已經做完

- v0.3.2（f75b40b）：宣告 acceptance-docs 時查 `docs/驗收文件/README.md`、`docs/驗收文件/圖/`、`docs/驗收文件/紀錄/`、`scripts/acceptance/make-acceptance.sh`；`documents/` 算放錯

## 這一步要改

1. 驗收文件路徑改查：`docs/acceptance/README.md`、`docs/acceptance/figures/`、`docs/acceptance/records/`、`scripts/acceptance/make-acceptance.sh`（不變）
2. 新規則（不論宣告什麼都查）：`git ls-files` 列出的每個路徑，除了最後一段（檔名）以外，任何一段有非 ASCII 字元就印「資料夾名要用英文：<資料夾路徑>（檔名可以中文）」，同一個資料夾只印一次
3. README「有哪些檢查」與放錯表同步，範例指標行改 `docs/acceptance/README.md`；pyproject 與 README 範例 `rev` 改 0.3.3

實際路徑：項目 commit → pre-commit 跑 `project-skeleton` → 讀 `git ls-files` 查資料夾名、查驗收文件新路徑
寫入端：無（只讀）
驗收分派：執行者自驗，不開 qa
手冊：不適用（開發者工具）

資源：手機 無；頻道 無；併主幹 執行端照收尾規則；閘門 無；等 無

## 驗收

1. 會紅的測試：追蹤了 `docs/開發/x.md`（紅，訊息指 `docs/開發`）；`docs/acceptance/圖/a.png`（紅）；宣告驗收文件時缺 `docs/acceptance/README.md`、`figures/`、`records/` 各一條
2. 會綠的：`docs/dev/本機開發.md`、`docs/tasks/2026-12-03-中文主題.md` 這類只有檔名中文的
3. 測試綠、`pre-commit run --all-files` 綠

## 最容易漏的地方

- `git ls-files` 預設把非 ASCII 路徑印成 `"\346\226..."` 的跳脫形式，看起來全是 ASCII，規則永遠綠、不會有錯誤訊息；要加 `-z` 或 `-c core.quotepath=false`
- 空資料夾（只有 `.gitkeep`）也在 ls-files 裡，照樣查
- submodule 在 ls-files 只出現掛點本身，不展開內容，不要遞迴進 `vendor/`

## 不要做

- 不改其他規則，不打 tag（協調打）
- 發現要改的不只這些，停下來回報 dave-ba

## 進度
