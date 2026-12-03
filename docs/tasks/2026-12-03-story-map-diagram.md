# 新 hook story-map-diagram：從故事地圖產生範圍思維導圖（Mermaid mindmap）

主題歸：dave-ba（協調 session 名稱，回報與提問用 SendMessage 傳給它）
角色：backend

authorized: 「要」（2026-12-03，使用者對 dave-ba，回「story-map-diagram hook 放 dev-checks、faninsights 接上、交付轉 PNG 記待辦」的方案）；前一則「導圖的節點可以用 案例名稱排序就可以有順序了. 主要是圖表要自動化.才能真實表達系統做法. 要和項目其他人溝通.也要作為交付的結果一部分」

## 一句話

項目 `docs/product/story-map.md` 的功能表是系統範圍的唯一來源。新 hook 從它、`use-cases/` 檔名與 feature 檔的 use case tag 產生一張 Mermaid `mindmap`，寫進 story-map.md 的標記區塊；commit 時重算，跟檔裡不同就紅。圖要給項目其他人看，之後也進交付的規格書，所以只能由程式產生。

## 已經做完

- v0.3.4 的 `project-skeleton` 已會解析 feature 檔的 use case tag（`checks/project_skeleton.py` 的 `feature_scenarios`、`line_tags`、`use_case_exists`，含 zh-TW 關鍵字與 Feature/Rule/Examples 繼承）。場景計數重用它，不另寫一套解析

## 這一步要改

1. 新增 `checks/story_map_diagram.py` 與 `.pre-commit-hooks.yaml` 的 `id: story-map-diagram`（`pass_filenames: false`，`always_run: true`）。沒有 `docs/product/story-map.md` 的項目直接通過
2. 讀 story-map.md 第一張表頭含「編號」「模組」「功能」「版本」「對應 use case」的表（faninsights 叫「功能清單」）。每列取：模組、功能、版本、對應 use case 編號（欄內的 `[A-Z]+-UC\d+`；寫「未展開」的列沒有編號）
3. 產生的樹：根是 story-map.md 的 H1 標題（冒號前的部分）→ 模組（照表中第一次出現的順序）→ 節點。有 use case 的節點寫「<編號> <use case 檔名的名稱部分>（<版本的第一個詞>，<N> 個場景）」，依編號排序；沒有 use case 的寫「<功能>（<版本的第一個詞>，未展開）」，排在該模組最後。版本欄例「第二版，2026-12-01 提前做…」只取「第二版」
4. 場景數 N：全 repo 的 `*.feature`（`git ls-files`）裡，有效 tag 含該編號的場景數，場景大綱算一個
5. 寫進 story-map.md 的標記區塊，區塊放在 H1 之後第一段之後：

   ```
   <!-- story-map-diagram：自動產生，不要手改。更新：python -m checks.story_map_diagram --write -->
   ```mermaid
   mindmap
     root((…))
       …
   ```
   <!-- /story-map-diagram -->
   ```

   hook 預設 check 模式：重算後跟區塊比對，不同就紅並印出更新指令；沒有區塊也紅。`--write` 才寫檔。更新指令要寫成項目裡跑得到的形式（例 `pre-commit run story-map-diagram` 搭配環境變數或參數切成寫入，由你定，README 寫清楚）
6. Mermaid 節點文字裡的括號、冒號要能正常顯示：用 `["…"]` 形式包，或轉義；以 Mermaid 官方 mindmap 語法為準
7. README 加這個 hook 一節：讀什麼、產什麼、怎麼更新、順序規則
8. 測試：表的解析、排序（UC10 排在 UC09 之後，不是字串序）、未展開列、場景數含繼承、區塊不同時紅、`--write` 後再跑綠、沒有 story-map 時通過

實際路徑：項目 commit → pre-commit 跑 story-map-diagram → 比對 story-map.md 的圖區塊
寫入端：只有 `--write` 寫 story-map.md 的標記區塊
驗收分派：執行者自驗，不開 qa
手冊：不適用（開發者工具）

資源：手機 無；頻道 無；併主幹 執行端照收尾規則；閘門 無；等 無

## 驗收

1. `python -m unittest discover -s tests` 綠，含上面第 8 步每一項
2. 對 faninsights（`~/projects/faninsights`，唯讀）跑 `--write` 到暫存副本：產出 AC-UC01–04、QA-UC01 五個節點加「接續過去的對話（第二版，未展開）」，場景數與 `grep` 計數一致；貼產出的 Mermaid 到進度
3. 把該 Mermaid 用 `npx -y @mermaid-js/mermaid-cli`（或 mermaid.live）轉一次確認語法沒錯；轉不了就寫明原因
4. 手改區塊裡一個數字，check 模式紅；改回綠

## 最容易漏的地方

- 編號排序用字串會把 UC10 排在 UC02 前，不會有錯誤訊息
- Mermaid mindmap 對縮排敏感、節點文字含括號會被當成形狀語法，圖整個不顯示，hook 自己不會報錯；驗收 3 就是防這個

## 不要做

- 不改 project-skeleton 的行為
- 不改 faninsights（接上是另一張單）
- 不打 tag（協調打）
- 發現要改的不只這些，停下來回報 dave-ba

## 進度

14:34 backend-dc-story-map-diagram：實作與測試完成，`python -m unittest discover -s tests -t .` 134 個綠（含 REQUIRE_PRE_COMMIT=1 的框架測試）

- 新增 `checks/story_map_diagram.py`、`.pre-commit-hooks.yaml` 的 `story-map-diagram`、pyproject 指令；版本 0.4.0（tag 由協調打）
- 更新指令：`STORY_MAP_DIAGRAM_WRITE=1 pre-commit run story-map-diagram --all-files`（環境變數穿過 pre-commit 到 hook，`tests/test_try_repo.py` 驗過）；直接跑可用 `--write`
- 節點一律 `id["…"]`，根 `root(("…"))`；文字裡的 `"` 轉 `#quot;`
- 驗收 2：faninsights clone 到暫存目錄跑 `--write`，產出下列；場景數逐檔 grep 對過（AC-UC01 4、AC-UC02 11、AC-UC03 6、AC-UC04 13、QA-UC01 34+6+6+3+5=54）

  ```
  mindmap
    root(("faninsights 後台"))
      m1["帳號"]
        n1["AC-UC01 登入後台（第一版，4 個場景）"]
        n2["AC-UC02 建立帳號（第一版，11 個場景）"]
        n3["AC-UC03 查看帳號列表（第二版，6 個場景）"]
        n4["AC-UC04 停用啟用帳號與重設密碼（未經版本線，13 個場景）"]
      m2["問答"]
        n5["QA-UC01 與LLM問答（第一版，54 個場景）"]
        n6["接續過去的對話（第二版，未展開）"]
  ```

- 驗收 3：沒做。`npx -y @mermaid-js/mermaid-cli` 被本機權限擋下（auto mode 不准下載執行 npm 套件），本機也沒有 mmdc。要請人在 mermaid.live 貼上面那段確認，或放行 npx 後我再跑
- 驗收 4：暫存副本把「11 個場景」改成 12，check 模式紅（印「跟功能表算出來的不同」與更新指令）；改回綠

14:39 backend-dc-story-map-diagram：diff 審查的必修已修，138 個測試綠，faninsights 副本重跑 `--write` 後 check 綠，節點與場景數跟上面相同

diff 審查：開了唯讀子代理，只給單子路徑與 `origin/main..HEAD`。本項目沒有指定的審查 skill（收尾規則寫「技術 skill：無」），所以照 README「開發」一節與既有檢查的寫法審。結果是必修 2、可修 8。

- 必修 1，已修：檔頭有 BOM 時第一次 `--write` 會拋 StopIteration。改成讀檔時把 BOM 拆出來、寫回時接回；找不到 H1 改成報錯；補了測試
- 必修 2，已修：更新指令沒帶 `--all-files` 時，pre-commit 會先 stash 沒 stage 的改動，hook 讀到舊內容卻顯示 Passed。更新指令改成帶 `--all-files`。這條指令會寫進各項目的區塊開頭，所以趁打 tag 前改
- 已修的可修：CRLF 照原檔保留；同一個編號寫在多列只取第一列；空格子寫「（空）」，反引號換成單引號；README 的「未展開」與「第一段」寫法跟程式對齊；通用句「每支檢查都附會紅的測試」移回表格下面；`test_try_repo.py` 的空行
- 不修：Examples 層 tag 繼承的場景數測試不另補，`feature_scenarios` 是重用的，project-skeleton 已經測過；use case 檔找不到時退回功能欄，因為對不到的編號已由 project-skeleton 擋；`find_block` 不略過 code fence
- 給協調參考：faninsights 的 AC-F04 版本欄寫「未經版本線，…」，圖上顯示「未經版本線」，跟它版本對照表把 AC-F04 放在第二版不一致。這是 faninsights 的資料問題，這張單不改
- Mermaid 語法：審查子代理依 mindmap.jison 判斷 `id["…"]`、`root(("…"))` 與 `#quot;` 都支援，但沒有實際轉圖，驗收 3 仍未完成，原因見上

14:56 backend-dc-story-map-diagram：圖區塊加上 Mermaid frontmatter `layout: tidy-tree`（協調指示），139 個測試綠

- 驗收 3：協調在使用者放行 npx 後代跑。用 49a7a1a 對 faninsights 副本的產出，`mise x node@24.22.3 -- npx -y @mermaid-js/mermaid-cli` 轉圖成功，六個節點、括號與場景數（4、11、6、13、54）都正常顯示
- 版面：預設的放射狀版面會把 UC01–04 散在四周。改成在 `mindmap` 前加 `---`／`config:`／`  layout: tidy-tree`／`---`，協調實測轉圖後由上到下依序是 UC01→UC04。補了測試：少了這段 frontmatter 的區塊算過期，會紅。README 也補了一句
- faninsights 副本重跑 `--write` 後，check 綠

15:17 backend-dc-story-map-diagram：畫法改向，改成兩層（協調轉述使用者看過草稿後的決定：「先這樣吧,後面再修正成希望的版本」）

- 經過：mindmap 版使用者覺得不美觀、排列不直覺，先改成 flowchart LR（4dbeff3），後來因「看不出系統的主要 use case」整個重定。mindmap 與 flowchart LR 的產圖都拿掉；BOM、CRLF、`--all-files`、比對與 `STORY_MAP_DIAGRAM_WRITE` 的機制留著
- 第一層：讀 story-map.md 的「<角色>的地圖」表（欄是活動、列是版本），格內的功能編號換成功能表的 use case 卡片，寫成 `docs/product/story-map.svg`。story-map.md 的圖區塊只剩 `![故事地圖](story-map.svg)` 一行。活動標題的寬度跟著該欄最多的卡片數延展；第一、二列之間畫「第一版範圍線」，字放在左側，草稿放右端會壓到卡片。框線依版本分：第一版、其他「第N版」、版本未定、未展開。字太長就壓縮字距
- 第二層：有「## 主流程」的 use case 檔，在主流程之前放 Mermaid flowchart TD：開頭寫前置條件，結尾寫完成後狀態，例外從對應步驟用虛線岔出。例外的步驟編號對不到、或編號重複就報錯
- 測試 150 個綠（REQUIRE_PRE_COMMIT=1）。涵蓋欄序照表頭、標題延展寬度、版本未定與未展開的樣式、例外對到步驟、例外對不到時報錯、兩層都是 check 紅 → WRITE → 綠
- 驗收（faninsights 副本）：`--write` 產出 SVG、更新 story-map.md 與 2 份 use case 檔，再跑 check 綠。SVG 用 macOS `qlmanage` 轉 PNG 目視：欄序是登入、管理帳號、問答；「管理帳號」標題蓋住兩張卡；AC-UC04 是虛線，第二行寫「（版本未定）」；「接續過去的對話」是灰色點線、寫「未展開」；場景數 4、11、6、13、54
- 第二層只產出 2 份，不是 5 份：faninsights 只有 AC-UC02、AC-UC03 有「## 主流程」，AC-UC01、AC-UC04、QA-UC01 照規則略過。`npx` 轉圖在本 session 仍被 auto mode 擋，請協調代跑
