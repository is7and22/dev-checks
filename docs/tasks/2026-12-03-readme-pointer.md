# project-skeleton：README 的「驗收文件」一節改成一行指標就算過

主題歸：dave-ba（協調 session 名稱，回報與提問用 SendMessage 傳給它）
角色：backend

authorized: 「照這個拆法」（2026-12-03，使用者對 dave-ba，回答「README 縮到約 40 行，只留是什麼、怎麼起、目錄、細節在哪四段，細節拆到 docs/ 分篇；hook 的「驗收文件」一節改成 README 有一行指過去就算過」）

## 一句話

項目 README 改成只當入口（是什麼、怎麼起、目錄、細節在哪），細節拆到 `docs/` 分篇。`project-skeleton` 現在要求宣告 acceptance-docs 的項目 README 有「驗收文件」標題，拆完後那一節不存在，hook 會誤擋。改成：README 有一行同時含「驗收文件」字樣與一個相對連結，且連結指到的檔存在，就算過。

## 已經做完

- v0.3.0（8fc71a7）：`checks/project_skeleton.py` 的 `README_SECTIONS_ACCEPTANCE` 查標題

## 這一步要改

1. `checks/project_skeleton.py`：宣告 acceptance-docs 時，README 要有一行含「驗收文件」與 Markdown 相對連結（`[...](相對路徑)`），連結目標存在；不成立就印「缺：README.md 指到驗收文件說明的一行（例：`- 產驗收文件：[docs/驗收文件.md](docs/驗收文件.md)`）」。連結目標不存在另印「README.md 的連結指到不存在的檔：<路徑>」
2. 「目錄」一節照舊查標題
3. README「有哪些檢查」表與範例同步；pyproject 版本改 0.3.1

實際路徑：項目 commit → pre-commit 跑 `project-skeleton` → 讀 README 找指標行 → 檢查連結目標存在
寫入端：無（只讀檔）
驗收分派：執行者自驗，不開 qa
手冊：不適用（開發者工具）

資源：手機 無；頻道 無；併主幹 執行端照收尾規則；閘門 無；等 無

## 驗收

1. 會紅的測試各一：沒有指標行、有「驗收文件」字樣但沒連結、連結目標不存在；會綠的一條：只有指標行沒有該標題
2. 舊寫法（有「驗收文件」標題、內文沒有連結）改成紅，訊息給出範例行
3. 測試綠、`pre-commit run --all-files` 綠

## 最容易漏的地方

- 連結路徑相對 README 所在目錄解析；含中文檔名時 Markdown 連結可能被 URL 編碼（`%E9%A9%97...`），要先解碼再查檔，否則存在的檔也報不存在，不會有別的錯誤訊息
- 連結帶錨點（`docs/x.md#產文件`）要去掉 `#` 之後再查

## 不要做

- 不改其他規則，不打 tag（協調打）
- 發現要改的不只這些，停下來回報 dave-ba

## 進度

12:08 backend-readme-pointer：完成。`project-skeleton` 宣告 acceptance-docs 時改查 README 指標行：同一行含「驗收文件」與相對連結，且目標是存在的檔。連結先去錨點與查詢字串再 URL 解碼，相對 README 所在目錄解析；`http:`、`/` 開頭、純錨點、code fence 內不算，目標可含一層成對括號。舊寫法（只有標題沒連結）改紅並給範例行。版本 0.3.1，README 表格、說明與 `rev:` 範例同步。unittest 87 條綠，`pre-commit run --all-files` 綠。

diff 審查：唯讀子代理。本項目沒有審查 skill（寫法照 ruff 與既有測試），所以沒載。必修 1 已修：README 範例 `rev:` 跟著升到 v0.3.1，照前兩次升版的做法。可修已修三項：連結指到目錄不算（單子寫的是「檔存在」），補了會紅的測試；`/` 開頭、純錨點補了會紅的測試；路徑含成對括號可以解析。不修：連結文字含 `]`、reference-style 連結、Windows 反斜線，這幾種一律擋下不放行，訊息附範例行，維持現狀。子代理確認，新測試換回舊碼跑有 12 條紅。
