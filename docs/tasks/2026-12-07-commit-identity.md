# commit-identity：commit 的作者與提交者 email 不對就擋

主題歸：mini-16（協調 session 名稱，回報與提問用 SendMessage 傳給它）
角色：backend
範圍：新增 `checks/commit_identity.py`、`.pre-commit-hooks.yaml` 一個 hook、測試、README 一節

## 一句話

公開 repo 在沒設 `user.name`、`user.email` 的機器上 commit 時，git 會用本機預設身分（真名、主機名 email），推上去才發現。加一個 pre-commit hook：commit 當下讀作者與提交者身分，email 不在允許清單就失敗，並印出該設的兩行指令。

authorized: 「做」（2026-12-07，使用者對協調 mini-16；回答「開一張 dev-checks 的單，作者或提交者 email 不是允許的就擋，三個公開 repo 接上，要做嗎？」）
範圍解讀（可駁回）：本單只做 dev-checks 的 hook 與測試；三個公開 repo 接上 hook 由協調在打 tag 後做。

## 已經做完

- 既有 hook 的寫法可照 `checks/forbidden_text.py`（參數由 `args` 給、`.pre-commit-hooks.yaml` 宣告）
- 事件：2026-12-07 一個執行 session 在沒設身分的 worktree commit，三個 commit 的作者是本機預設身分，已推上公開分支，事後改寫歷史並 force-push

## 這一步要改

1. `checks/commit_identity.py`：用 `git var GIT_AUTHOR_IDENT` 與 `git var GIT_COMMITTER_IDENT` 取身分（commit 時環境變數與設定都算進去），解析出 email。不在 `--email`（可給多次）清單裡就印「作者／提交者 email 是 <值>，不在允許清單」並附 `git config user.name …`、`git config user.email …` 兩行，回 1。沒給 `--email` 視為設定錯誤，回 2
2. `.pre-commit-hooks.yaml`：id `commit-identity`，`always_run: true`、`pass_filenames: false`，stage 用 `pre-commit`（commit 前）
3. 測試（在暫存 git repo 裡跑，不碰本 repo 設定）：
   - 身分 email 在清單 → 0
   - 作者 email 是 `x@host.local` → 1，訊息含該 email 與修正指令
   - 作者對、提交者錯（`GIT_COMMITTER_EMAIL` 設成別的）→ 1
   - 沒給 `--email` → 2
   - `git var` 失敗（沒有任何身分且 `user.useConfigOnly=true`）→ 1，訊息指出沒設身分
4. README 加一節：用途、`args` 範例、為什麼查提交者（rebase、cherry-pick 時兩者會不同）

實際路徑：開發者或執行 session 在 worktree `git commit` → pre-commit 跑 `commit-identity` → 失敗則 commit 不產生
寫入端：無（只讀 git 身分）
驗收分派：執行者做驗收 1 到 2（測試，不開 qa）
手冊：不適用（開發工具）
資源：手機 無；頻道 無；併主幹 照收尾規則；閘門 無；等 無

## 驗收

1. 第 3 步五支測試綠；把比對改成永遠通過時，第 2、3 支紅（進度貼紅的那一行）
2. 本 repo 的 `.pre-commit-config.yaml` 以 `repo: local` 或 `language: python` 方式接上本 hook、允許 `is7and22@gmail.com`，`pre-commit run --all-files` 綠；臨時設 `GIT_AUTHOR_EMAIL=x@host.local` 跑一次會紅

## 最容易漏的地方

- 只查作者不查提交者：改寫作者欄的 rebase 會留下本機身分的提交者，GitHub 一樣看得到。不會有錯誤訊息
- 讀 `git config user.email` 而不是 `git var`：環境變數 `GIT_AUTHOR_EMAIL` 會蓋過設定，讀設定會放過它
- pre-commit 只在有檔案變動時跑 hook，`always_run` 漏了的話只改刪除或空 commit 時會放過

## 不要做

- 不改其他 hook；不打 tag（協調打）
- 不在 hook 裡寫死任何 email，一律由 `--email` 給

## 進度

15:01 backend-dc-commit-identity：完成
- 新增 `checks/commit_identity.py`、`tests/test_commit_identity.py`；`.pre-commit-hooks.yaml` 加 `commit-identity`（`always_run`、`pass_filenames: false`、`stages: [pre-commit]`）；`pyproject.toml` 加 entry point；README 加一節與表格列
- 驗收 1：五支綠。比對改成永遠通過時紅的兩行：
  - `FAIL: test_right_author_wrong_committer_fails`
  - `FAIL: test_wrong_author_fails_with_email_and_fix`
- 驗收 2：`.pre-commit-config.yaml` 以 `repo: local` 接上、允許 `is7and22@gmail.com`，`pre-commit run --all-files` 綠；`GIT_AUTHOR_EMAIL=x@host.local` 時 commit-identity Failed（exit 1），印出該 email 與兩行修正指令
- 全部測試：`REQUIRE_PRE_COMMIT=1 python -m unittest discover -s tests -t .` 176 支綠
- 範圍外連帶改動：`.github/workflows/test.yml` 跑 pre-commit 那一步設 `SKIP: commit-identity`。CI runner 沒設身分，不略過本 repo CI 一定紅。三個公開 repo 接上時，它們的 CI 也要設這個 SKIP（README「項目怎麼接」已寫）

diff 審查：唯讀子代理，本項目沒有審查 skill（技術 skill：無），照單子與既有寫法審。必修 0。可修兩項已修：README「項目怎麼接」補 CI 要設 SKIP；作者與提交者都失敗時修正指令只印一次。不修：try-repo 框架測試（單子沒要求，驗收 2 已實跑）；email 比對分大小寫（清單由使用者給，精確比對好預期）。子代理實測 `git commit --author=…` 時 hook 讀得到該值、名字含角括號時解析不會錯
