# project-skeleton：驗收文件收進 docs/驗收文件/，documents/ 算放錯地方

主題歸：dave-ba（協調 session 名稱，回報與提問用 SendMessage 傳給它）
角色：backend

authorized: 「照建議」（2026-12-03，使用者對 dave-ba，回答「同時有 docs 和 documents，只能用一個」的建議：只留 docs/，驗收文件全部收進 docs/驗收文件/（說明 README.md、圖、紀錄、三份產物），產生腳本搬出文件資料夾；dev-checks 清單改路徑並把 documents/ 列為放錯地方，打 v0.3.2；acceptance-docs README 改 1 處）

## 一句話

項目同時有 `docs/` 與 `documents/`，驗收文件的說明在前者、產物在後者。定案只留 `docs/`：驗收文件的說明、圖、紀錄、產物都在 `docs/驗收文件/`，產生腳本放 `scripts/acceptance/`。hook 的清單跟著改，`documents/` 列進放錯地方。

## 已經做完

- v0.3.1（1f9f814）：宣告 acceptance-docs 時查 `documents/acceptance/圖`、`documents/acceptance/紀錄`、`documents/acceptance/scripts/make-acceptance.sh`，README 查指到驗收文件說明的一行

## 這一步要改

1. `checks/project_skeleton.py` 宣告 acceptance-docs 時改查：`docs/驗收文件/README.md`（說明）、`docs/驗收文件/圖/`、`docs/驗收文件/紀錄/`、`scripts/acceptance/make-acceptance.sh`
2. 放錯地方加一條，不論宣告什麼都查：`documents/` → `docs/`（驗收文件放 `docs/驗收文件/`）
3. README 指標行的規則不變；README 範例與「有哪些檢查」表同步，範例連結改成 `docs/驗收文件/README.md`
4. pyproject 版本 0.3.2，README 範例 `rev` 同步

實際路徑：項目 commit → pre-commit 跑 `project-skeleton` → 查新路徑、遇到 `documents/` 就擋
寫入端：無（只讀檔）
驗收分派：執行者自驗，不開 qa
手冊：不適用（開發者工具）

資源：手機 無；頻道 無；併主幹 執行端照收尾規則；閘門 無；等 無

## 驗收

1. 會紅的測試：有 `documents/` 目錄（未宣告驗收文件也紅）；宣告驗收文件但缺 `docs/驗收文件/README.md`、`圖/`、`紀錄/`、`scripts/acceptance/make-acceptance.sh` 各一條。舊路徑齊全、新路徑沒有的假項目要紅
2. 新路徑齊全的假項目綠
3. 測試綠、`pre-commit run --all-files` 綠

## 最容易漏的地方

- 只改清單沒加放錯地方：舊項目留著 `documents/` 又補了新路徑，兩份並存照樣過，不會有錯誤訊息
- 測試裡寫死的舊路徑要一起改，否則舊測試照舊綠而新規則沒被測到

## 不要做

- 不改其他規則，不打 tag（協調打）
- 發現要改的不只這些，停下來回報 dave-ba

## 進度
