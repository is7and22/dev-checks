---
type: ticket
status: closed
session: backend-dc-role-map-missing-feature
repo: dev-checks
maps_to: [賦能]
dispatched_at: 2026-12-11T12:27:36
closed_at: 2026-12-11T12:33:54
closed_sha: 399dfd6
---
# story-map-diagram：功能表有版本與活動的功能，角色地圖對應的格子漏列就擋

主題歸：mini-16（協調 session 名稱，回報與提問用 SendMessage 傳給它）
角色：backend
範圍：`checks/story_map_diagram.py` 加一條反向檢查、`tests/` 對應測試與故意寫壞的範例檔、README 的 story-map-diagram 一節
對應：賦能（開發者工具，使用者看不到）
風險：低（只加一條格式檢查，不改既有檢查與產出的圖）

## 一句話

現在只驗一個方向：角色地圖寫了的功能編號，功能表要有（`StoryMapError`「功能表沒有這個編號」）。反方向沒有人驗：功能表新增一列（有「活動」與「版本」），角色地圖對應的格子忘了加，地圖上就少一張卡，而且沒有任何東西會紅。2026-12-11 faninsights 實例：PJ-F05 加進功能表，「平台管理者的地圖」第一版「管理平台」格沒列，預覽版地圖少了 PJ-UC05，做驗收截圖時才發現。

authorized: 「做項目中樞小助手九步和圖泳道缺功能的守衛」（2026-12-11 12:27）
範圍解讀（可駁回）：放進 story-map-diagram（它已經讀功能表與角色地圖），不放 project-skeleton

## 要做的

- 功能表每一列，以「活動」欄與「版本」欄的第一個詞（照既有 `first_word`）找格子：所有「<角色>的地圖」表裡，表頭有這個活動、列名是這個版本的那一格，至少一格列了這個功能編號；一格都沒有就擋，訊息寫出功能編號、活動、版本，以及「加進哪張角色地圖的哪一格」
- 現在 `parse_role_map` 只取第一張角色地圖。反向檢查要看全部角色地圖（faninsights 有平台管理者、PM、工程師三張），產圖照舊只用第一張，不改輸出
- 版本是「未定」或沒有對應版本列的、活動在任何角色地圖都不存在的，怎麼處理由你定，寫進 README；不要讓它靜默通過

實際路徑：項目 pre-commit → story-map-diagram → `docs/product/story-map.md`
寫入端：無
驗收分派：執行者自驗
手冊：不適用（開發者工具）
資源：手機 無；頻道 無；併主幹 自己的分支併 main；閘門 無；等 無

## 驗收

1. 範例檔：功能表有、角色地圖對應格沒列（紅）；列在第二張角色地圖而不是第一張（過）；列在同活動但別的版本列（紅）。會紅：只看第一張角色地圖，或只比編號存在不比格子
2. 把 faninsights 主幹的 `docs/product/story-map.md` 複製一份跑這條檢查（不改 faninsights），進度列出紅了哪幾個功能；0 個也寫
3. 測試綠，README 補上說明

## 最容易漏的地方

- 只解析第一張角色地圖：PM、工程師的功能全部被判成漏列，一上 faninsights 就一片紅
- 這條上了 tag，faninsights 升版前要先補齊；不要打 tag（打 tag 由協調決定）

## 不要做

- 不改產出的 SVG 與流程圖
- 不改 faninsights
- 12:27 session-window：派出 backend-dc-role-map-missing-feature
- 12:32 backend-dc-role-map-missing-feature：story-map-diagram 加反向檢查。功能表每一列用活動與版本第一個詞找格子，所有角色地圖任一格列了才過；圖仍只畫第一張
  - 暫定：版本在有這個活動的地圖都沒有對應的列（未定、已下架、未經版本線、沒開列的第三版），該活動欄任一列列了就過，一列都沒有就擋；活動不在任何地圖表頭、活動欄空白都擋（理由：既有的圖本來就讓這類卡放在任一列、畫虛線框，所以只要求出現在對的欄；寫進 README）
  - 暫定：功能表沒有「活動」欄就擋（理由：沒有這欄做不了反向檢查，不讓它靜默通過）。現在只有 faninsights 用這支 hook，它有這欄。既有測試的輸入資料因此補上活動欄：test_story_map_diagram 的 STORY_MAP 與 test_try_repo 的 story-map 串接測試，斷言都沒動
  - 範例檔 tests/fixtures/role-map-missing-feature/：對應格沒列（紅）、列在第二張角色地圖（過）、列在同活動別的版本列（紅）。只看第一張地圖時第二份會紅，只比編號存在時第三份會過，兩種錯法測試都抓得到
  - faninsights origin/main 的 story-map.md 複製出來跑：0 個功能漏列。把 PJ-F05 從平台管理者的地圖拿掉，印「PJ-F05（活動「管理平台」、版本「第一版」）角色地圖沒列：加進「平台管理者的地圖」第一版列「管理平台」格」
  - 沒做：第二張以後的地圖寫了功能表沒有的編號，現在不擋（原本的正向檢查只看畫圖的第一張，單子沒要求改）
  - 風險低，沒開 diff 審查子代理。251 個測試綠；ruff 預設規則只剩既有的一條 E741（story_map_diagram.py 例外流程的變數 l，不是這次改的）
- 12:33 backend-dc-role-map-missing-feature：協調決定兩項暫定照做，並把正向檢查擴到所有角色地圖：第二張以後寫了功能表沒有的編號也擋，印「docs/product/story-map.md 的「<角色>的地圖」寫了 <編號>，功能表沒有這個編號」。第一張的訊息照舊
  - 範例檔加一份「第二張地圖寫了功能表沒有的編號」（紅）；正向檢查只看第一張時這份會過，測試抓得到
  - faninsights origin/main 的 story-map.md 再跑一次：兩個方向都 0 個問題。把工程師的地圖的 PR-F02 改成 PR-F09 會印「「工程師的地圖」寫了 PR-F09，功能表沒有這個編號」
  - README 失敗條件改成任一張角色地圖。252 個測試綠；ruff 預設規則只剩既有的 E741
- 12:33 session-window：結案 backend-dc-role-map-missing-feature @ 399dfd6
