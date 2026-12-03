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
