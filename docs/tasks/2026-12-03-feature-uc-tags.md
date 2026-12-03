# project-skeleton：feature 檔要標 use case 編號，編號要對得到 use case 檔

主題歸：dave-ba（協調 session 名稱，回報與提問用 SendMessage 傳給它）
角色：backend

authorized: 「feature 檔照這樣標 use case 編號，並加上這條檢查」（2026-12-03，使用者對 dave-ba，回答「Feature 層標 use case 編號、例外的才標在場景上；檢查做成 dev-checks 的一條規則，項目宣告了契約就查」）

## 一句話

項目的故事地圖與 use case 放在 `docs/product/`（`story-map.md`、`use-cases/<編號>-<名稱>.md`），驗收例子在 feature 檔。為了從測試追回需求，feature 檔用 Gherkin tag 標 use case 編號（標在 Feature 上就涵蓋底下所有場景）。只寫 tag 時打錯字不會有任何錯誤訊息，所以要檢查：宣告了契約的項目，每個場景都要有 use case tag，tag 要對得到存在的 use case 檔。

## 已經做完

- v0.3.3（46ad27c）：資料夾名英文、驗收文件路徑
- 第一個項目 faninsights 正在把地圖與 use case 搬進 `docs/product/`，搬完由協調替它的 7 個 feature 檔加 tag

## 這一步要改

1. 宣告 `contracts` 時，清單加：`docs/product/story-map.md`、`docs/product/use-cases/`
2. 新規則（宣告 `contracts` 時）：`git ls-files '*.feature'` 的每個檔，逐個 `Scenario`／`Scenario Outline`／`Example`（含中文關鍵字 `場景`、`劇本` 不必支援，只認英文關鍵字），算出它的 tag（Feature 層 tag 加上場景自己的 tag，`Rule` 層 tag 也繼承）
   - 沒有任何符合 `@[A-Z]+-UC[0-9]+` 的 tag → 「缺 use case 標記：<檔>:<行> <場景名>」
   - 有這種 tag 但 `docs/product/use-cases/` 底下沒有以「<編號>-」或「<編號>.」開頭的 .md → 「use case 不存在：@<編號>（<檔>:<行>）」，同一個編號只報一次
3. 其他 tag（`@wip`、`@slow`）不管
4. README「有哪些檢查」同步，附 feature 檔範例；pyproject 與 README 範例 rev 改 0.3.4

實際路徑：項目 commit → pre-commit 跑 `project-skeleton` → 讀 feature 檔與 `docs/product/use-cases/` 比對
寫入端：無（只讀）
驗收分派：執行者自驗，不開 qa
手冊：不適用（開發者工具）

資源：手機 無；頻道 無；併主幹 執行端照收尾規則；閘門 無；等 無

## 驗收

1. 會紅的測試：場景沒有 use case tag；Feature 層 tag 是 `@AC-UC9` 而沒有對應檔；打錯成 `@AC-UC2` 而檔是 `AC-UC02-…`（紅，因為前綴比對要完整編號加「-」或「.」）；宣告契約但缺 `docs/product/story-map.md`
2. 會綠的：Feature 層標 `@AC-UC02`、底下三個場景都沒自己的 tag；某個場景另標 `@QA-UC01` 且兩個檔都在；Rule 層 tag 繼承；沒宣告契約的項目有沒標的 feature 檔也綠
3. 測試綠、`pre-commit run --all-files` 綠

## 最容易漏的地方

- 只查 Feature 層：場景層另標的編號沒驗到存在，打錯字照樣綠，不會有錯誤訊息
- `AC-UC1` 用字首比對會誤配 `AC-UC10-…`；要比到「編號後面接 - 或 .」
- Scenario Outline 底下的 `Examples:` 也可以有 tag，不要把 Examples 的 tag 當成場景沒標而誤報

## 不要做

- 不改其他規則，不打 tag（協調打）
- 不寫 Gherkin 完整解析器：只認行首（去空白後）的 `@`、`Feature:`、`Rule:`、`Scenario:`、`Scenario Outline:`、`Example:`、`Examples:`
- 發現要改的不只這些，停下來回報 dave-ba

## 進度

- 14:03 backend-dc-uc-tags：完成。宣告 `contracts` 時加查 `docs/product/story-map.md`、`docs/product/use-cases/`，並逐個場景查 use case tag（Feature／Rule／場景／Outline 底下 Examples 的 tag 合併）；依協調更正，英文與 zh-TW 關鍵字都認，冒號全形半形都收。README 補說明與範例，pyproject 與 README 範例 rev 改 0.3.4。`python3 -m unittest discover -s tests -t .` 120 條綠，`pre-commit run --all-files` 綠
- diff 審查：唯讀子代理，本 repo 沒有專屬審查 skill，照一般正確性審。必修 0。可修 2 條都已修：doc string 開頭與結尾符號要配對（補測試）、`UseCaseTagTest` 原本在 `if __name__ == "__main__"` 之後，移回檔尾之前。不修：不認 `Scenario Template:`、`Scenarios:`（單子限定關鍵字）；use case 檔看工作目錄、不查子資料夾（與既有 `exists()` 一致）；描述文字行首 `@` 會被當 tag（Gherkin 本來就不該這樣寫）
