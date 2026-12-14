# 場景涵蓋檢查的範例

use case 用 `../use-case-logic/寫對/`（XX-UC01、XX-UC02 已確認，XX-UC03 未確認）。`寫對/` 是項目根目錄底下的 feature 檔，已確認的兩份 use case 主流程與每個例外都有場景，XX-UC03 沒有標籤也綠。其他目錄各疊在 `寫對/` 上：

| 目錄 | 換掉或加上的檔 | 結果 |
|---|---|---|
| `漏標例外/` | `e2e/deactivate-account.feature` | 紅：XX-UC02 的 2b 沒有場景 |
| `不自動測/` | 跟 `漏標例外/` 一起疊；`docs/product/use-cases/XX-UC02-停用帳號.md` 的 2b 寫了「（不自動測：要真的 Google 帳號）」 | 綠 |
| `不自動測空理由/` | 跟 `漏標例外/` 一起疊；同一份 use case，2b 寫「（不自動測：）」 | 紅：沒寫理由 |
| `只標Feature層/` | `e2e/deactivate-account.feature`，`@XX-UC02-2b` 只標在 Feature 層 | 紅：Feature 層不算，2b 沒有場景 |
| `例外不存在/` | 加 `e2e/logout.feature`，標 `@XX-UC03-9z` | 紅：XX-UC03 沒有 9z，未確認也查 |
