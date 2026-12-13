"""project-skeleton 的 use case 邏輯檢查（checks/use_case_logic.py）。

範例檔在 tests/fixtures/use-case-logic/：`寫對/` 是完整的 docs/product/，其他目錄各換掉一份檔，
疊在 `寫對/` 上只紅在一條規則。
"""

import os
import shutil
import unittest

from checks import use_case_logic
from tests.test_project_skeleton import SkeletonTestCase, run

LOGIC_FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "use-case-logic")
PRODUCT = "docs/product/"
MODEL = PRODUCT + "domain-model.md"
UC = PRODUCT + "use-cases/"
UC01 = UC + "XX-UC01-建立帳號.md"
UC02 = UC + "XX-UC02-停用帳號.md"


class ReferencesTest(unittest.TestCase):
    def test_steps_after_code(self):
        refs = use_case_logic.references
        self.assertEqual(refs("（PJ-UC03 第 3 步、3a）"), [("PJ-UC03", ["3", "3a"])])
        self.assertEqual(refs("PJ-UC02 第 2 步、2a。"), [("PJ-UC02", ["2", "2a"])])
        self.assertEqual(refs("（PJ-UC03 4）"), [("PJ-UC03", ["4"])])
        self.assertEqual(refs("見 [PR-UC03](PR-UC03-以工作項目看進度.md) 2b"), [("PR-UC03", ["2b"])])

    def test_not_steps(self):
        refs = use_case_logic.references
        self.assertEqual(refs("PR-UC03、PR-UC04"), [("PR-UC03", []), ("PR-UC04", [])])
        self.assertEqual(refs("PR-UC03 2026-12-10 確認"), [("PR-UC03", [])])
        self.assertEqual(refs("PJ-UC01 業務規則"), [("PJ-UC01", [])])
        self.assertEqual(refs("R-011、AIDE-R-024、XUC01"), [])
        # 後面接的數字不是步驟（XX-UC02 3 天後、標題「# PR-UC03 2 階段審核」）
        self.assertEqual(refs("（XX-UC02 3 天後自動停用）"), [("XX-UC02", [])])
        self.assertEqual(refs("# PR-UC03 2 階段審核"), [("PR-UC03", [])])

    def test_step_forms(self):
        refs = use_case_logic.references
        self.assertEqual(refs("XX-UC01（第 2 步）"), [("XX-UC01", ["2"])])
        self.assertEqual(refs("XX-UC01：第 2 步"), [("XX-UC01", ["2"])])
        self.assertEqual(refs("XX-UC01 第３步"), [("XX-UC01", ["3"])])
        self.assertEqual(refs("XX-UC01 第 3、4 步、4a"), [("XX-UC01", ["3", "4", "4a"])])

    def test_link_target_counts_when_text_has_no_code(self):
        refs = use_case_logic.references
        self.assertEqual(refs("[停用帳號](use-cases/XX-UC02-停用帳號.md) 第 2 步"), [("XX-UC02", ["2"])])
        self.assertEqual(refs("[故事地圖](../story-map.md#功能清單) 第 2 步"), [])


class UseCaseLogicTest(SkeletonTestCase):
    def setUp(self):
        super().setUp()
        self.overlay("寫對")

    def overlay(self, name):
        shutil.copytree(os.path.join(LOGIC_FIXTURES, name), os.path.join(self.root, "docs", "product"),
                        dirs_exist_ok=True)

    def read(self, rel):
        with open(os.path.join(self.root, rel), encoding="utf-8") as f:
            return f.read()

    def replace(self, rel, old, new):
        text = self.read(rel)
        self.assertIn(old, text)
        self.write(rel, text.replace(old, new, 1))

    def assertOnly(self, *lines):
        """失敗，且輸出剛好是這幾行（只紅在那一條）。"""
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertEqual(out.splitlines(), list(lines))

    # 範例檔：寫對的是綠的

    def test_fixture_correct_passes(self):
        self.assertEqual(self.assertPasses(), "")

    def test_fixture_list(self):
        self.assertEqual(set(os.listdir(LOGIC_FIXTURES)), {
            "README.md", "寫對", "轉換只引規則編號", "實體缺結束", "步驟沒想過失敗", "不會失敗空理由", "引用的步驟不存在",
        })

    # 範例檔：每條各一份，只紅在那一條

    def test_fixture_rule1_transition_only_rule_ids(self):
        self.overlay("轉換只引規則編號")
        self.assertOnly(
            "領域模型的狀態轉換沒有 use case 觸發：{}:12「帳號」的「啟用 → 停用：平台管理者停用（R-011、R-016）」"
            "（引用觸發它的 use case，例「- 啟用 → 停用：平台管理者停用（PJ-UC03 第 3 步、3a）」；"
            "不是 use case 觸發的寫「- 啟用 → 停用：不由 use case 觸發：每晚排程同步 Workspace」；只引規則編號不算）".format(MODEL)
        )

    def test_fixture_rule2_missing_end(self):
        self.overlay("實體缺結束")
        self.assertOnly(
            "領域模型的實體缺「結束：」一行：{}:5「帳號」（加一行，例「- 結束：PJ-UC06 第 2 步」，"
            "不是 use case 結束的寫「- 結束：不會結束：<理由>」）".format(MODEL)
        )

    def test_fixture_rule3_step_without_failure(self):
        self.overlay("步驟沒想過失敗")
        self.assertOnly(
            "use case 主流程這一步沒想過會失敗：{}:10 第 2 步（例外流程加一行「- 2a. <會怎麼失敗> → <怎麼處理>」，"
            "或在這一步句尾寫「（不會失敗：<理由>）」）".format(UC01)
        )

    def test_fixture_rule3_empty_reason(self):
        self.overlay("不會失敗空理由")
        self.assertOnly(
            "use case 主流程的「不會失敗：」沒寫理由：{}:10 第 2 步（寫成「（不會失敗：<理由>）」，"
            "例「2. 系統記下時間（不會失敗：只寫本機記憶體）」）".format(UC01)
        )

    def test_fixture_rule4_step_not_found(self):
        self.overlay("引用的步驟不存在")
        self.assertOnly(
            "引用的 use case 步驟不存在：{}:15 的 XX-UC01 5（{} 的主流程與例外流程有：1、2、1a）".format(UC02, UC01)
        )

    # 規則 1 其他邊界

    def test_rule1_bidirectional_without_use_case(self):
        self.replace(MODEL, "- 一般 ↔ 平台管理者：R-017（XX-UC02 3）", "- 一般 ↔ 平台管理者：R-017")
        self.assertFailsWith("領域模型的狀態轉換沒有 use case 觸發：{}:14「帳號」的「一般 ↔ 平台管理者：R-017」".format(MODEL))

    def test_rule1_inline_value(self):
        self.replace(MODEL, "狀態與轉換：已登入 → 已登出（XX-UC03 第 1 步；XX-UC03 還沒確認也算有觸發者）",
                     "狀態與轉換：已登入 → 已登出（R-020）")
        self.assertFailsWith("領域模型的狀態轉換沒有 use case 觸發：{}:25「登入紀錄」".format(MODEL))

    def test_rule1_no_arrow_not_checked(self):
        self.replace(MODEL, "狀態與轉換：已登入 → 已登出（XX-UC03 第 1 步；XX-UC03 還沒確認也算有觸發者）",
                     "狀態與轉換：沒有狀態，建立後就存在")
        self.assertPasses()

    def test_rule1_exempt_empty_reason(self):
        self.replace(MODEL, "不由 use case 觸發：每晚排程跟 Workspace 同步", "不由 use case 觸發：")
        self.assertFailsWith("領域模型的「不由 use case 觸發：」沒寫理由：{}:13「帳號」".format(MODEL))

    def test_rule1_continuation_line(self):
        self.replace(MODEL, "- 啟用 → 停用：平台管理者停用（R-011；[XX-UC02](use-cases/XX-UC02-停用帳號.md) 第 2 步、2a）",
                     "- 啟用 → 停用：平台管理者停用\n  （XX-UC02 第 2 步）")
        self.assertPasses()
        self.replace(MODEL, "- 一般 ↔ 平台管理者：R-017（XX-UC02 3）", "- 一般 ↔ 平台管理者：R-017")
        self.assertFailsWith("領域模型的狀態轉換沒有 use case 觸發：{}:15「帳號」的「一般 ↔ 平台管理者：R-017」".format(MODEL))

    def test_rule1_link_without_code_in_text(self):
        self.replace(MODEL, "[XX-UC02](use-cases/XX-UC02-停用帳號.md)", "[停用帳號](use-cases/XX-UC02-停用帳號.md)")
        self.assertPasses()

    def test_rule1_bold_label(self):
        self.replace(MODEL, "\n狀態與轉換：\n", "\n**狀態與轉換**：\n")
        self.replace(MODEL, "- 一般 ↔ 平台管理者：R-017（XX-UC02 3）", "- 一般 ↔ 平台管理者：R-017")
        self.assertFailsWith("領域模型的狀態轉換沒有 use case 觸發：{}:14「帳號」".format(MODEL))

    def test_rule1_only_first_transitions_line(self):
        self.replace(MODEL, "不變量：\n", "狀態與轉換：\n\n- 甲 → 乙：R-001\n\n不變量：\n")
        self.assertPasses()

    def test_model_h1_ends_section(self):
        # 一級標題之後的行不屬於前一個實體：帳號的建立、結束兩行跟著跑到附錄裡
        self.replace(MODEL, "## 帳號\n\n", "## 帳號\n\n# 附錄\n\n")
        self.assertFailsWith("領域模型的實體缺「建立：」一行：{}:5「帳號」".format(MODEL))

    # 規則 2 其他邊界

    def test_rule2_first_line_counts(self):
        self.replace(MODEL, "- 建立：XX-UC01 第 2 步\n", "- 建立：XX-UC01 第 2 步\n- 建立：R-004\n")
        self.assertPasses()

    def test_rule2_missing_create(self):
        self.replace(MODEL, "- 建立：XX-UC01 第 2 步\n", "")
        self.assertFailsWith("領域模型的實體缺「建立：」一行：{}:5「帳號」（加一行，例「- 建立：PJ-UC01 第 4 步」".format(MODEL))

    def test_rule2_code_without_step(self):
        self.replace(MODEL, "- 建立：XX-UC01 第 2 步", "- 建立：XX-UC01")
        self.assertFailsWith("領域模型的「建立：」只寫了 use case 編號，沒帶步驟：{}:7「帳號」".format(MODEL))

    def test_rule2_only_rule_id(self):
        self.replace(MODEL, "- 建立：XX-UC01 第 2 步", "- 建立：R-004")
        self.assertFailsWith("領域模型的「建立：」沒引用 use case：{}:7「帳號」".format(MODEL))

    def test_rule2_exempt_empty_reason(self):
        self.replace(MODEL, "- 結束：不會結束：停用後保留身分與追溯，不刪", "- 結束：不會結束：  ")
        self.assertFailsWith("領域模型的「結束：」沒寫理由：{}:8「帳號」".format(MODEL))
        self.replace(MODEL, "- 結束：不會結束：  ", "- 結束：不會結束：（）")
        self.assertFailsWith("領域模型的「結束：」沒寫理由：{}:8「帳號」".format(MODEL))

    # 規則 3 其他邊界

    def test_rule3_halfwidth_parens(self):
        self.replace(UC01, "（不會失敗：名稱重複已在第 1 步擋下）", "(不會失敗: 名稱重複已在第 1 步擋下)")
        self.assertPasses()

    def test_rule3_fullwidth_parens_empty(self):
        self.replace(UC01, "（不會失敗：名稱重複已在第 1 步擋下）", "（不會失敗：）")
        self.assertFailsWith("use case 主流程的「不會失敗：」沒寫理由：{}:10 第 2 步".format(UC01))

    def test_rule3_empty_reason_then_parens(self):
        self.replace(UC01, "（不會失敗：名稱重複已在第 1 步擋下）", "（不會失敗：）（R-004）")
        self.assertFailsWith("use case 主流程的「不會失敗：」沒寫理由：{}:10 第 2 步".format(UC01))

    def test_rule3_trailing_period(self):
        self.replace(UC01, "（不會失敗：名稱重複已在第 1 步擋下）", "（不會失敗：名稱重複已在第 1 步擋下）。")
        self.assertPasses()

    def test_use_case_fence_not_checked(self):
        self.replace(UC02, "## 測試資料\n", "## 測試資料\n\n```\n見 XX-UC09 第 7 步\n```\n")
        self.assertPasses()

    def test_rule3_unconfirmed_not_checked(self):
        self.replace(UC01, "- 確認狀態：已確認（2026-12-13 使用者「可以」）", "- 確認狀態：未確認")
        self.replace(UC01, "（不會失敗：名稱重複已在第 1 步擋下）", "")
        self.assertPasses()

    # 規則 4 其他邊界

    def test_rule4_use_case_not_found_in_model(self):
        self.replace(MODEL, "- 建立：XX-UC01 第 2 步", "- 建立：XX-UC08 第 2 步")
        self.assertFailsWith(
            "引用的 use case 不存在：{}:7 的 XX-UC08（docs/product/use-cases/ 沒有 XX-UC08-<名稱>.md".format(MODEL)
        )

    def test_rule4_step_not_found_in_model(self):
        self.replace(MODEL, "（XX-UC02 3）", "（XX-UC02 3c）")
        self.assertFailsWith(
            "引用的 use case 步驟不存在：{}:14 的 XX-UC02 3c（{} 的主流程與例外流程有：1、2、3、1a、2a、2b、3a）".format(
                MODEL, UC02
            )
        )

    def test_rule4_model_step_in_unconfirmed_use_case(self):
        self.replace(MODEL, "結束：XX-UC03 第 1 步", "結束：XX-UC03 第 3 步")
        self.assertFailsWith("引用的 use case 步驟不存在：{}:23 的 XX-UC03 3".format(MODEL))

    def test_rule4_exception_without_main_step(self):
        self.replace(UC01, "- 1a. 帳號名稱已存在", "- 4a. 帳號名稱已存在")
        out = self.assertFailsWith(
            "use case 例外流程對不到主流程的步驟：{}:14 的 4a（主流程有：1、2；例外寫成「- <主流程步驟號>a. …」）".format(UC01)
        )
        self.assertIn("use case 主流程這一步沒想過會失敗：{}:9 第 1 步".format(UC01), out)

    def test_rule4_use_case_reference_not_found(self):
        self.replace(UC02, "（[XX-UC01](XX-UC01-建立帳號.md) 第 1 步）", "（XX-UC07）")
        self.assertFailsWith("引用的 use case 不存在：{}:15 的 XX-UC07".format(UC02))

    def test_no_model_use_case_rules_still_run(self):
        self.remove(MODEL)
        self.replace(UC01, "（不會失敗：名稱重複已在第 1 步擋下）", "")
        self.assertFailsWith("use case 主流程這一步沒想過會失敗：{}:10 第 2 步".format(UC01))


if __name__ == "__main__":
    unittest.main()
