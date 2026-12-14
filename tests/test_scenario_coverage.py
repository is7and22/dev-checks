"""project-skeleton 的場景涵蓋檢查（checks/scenario_coverage.py）。

範例檔在 tests/fixtures/scenario-coverage/，use case 用 tests/fixtures/use-case-logic/寫對/。
"""

import os
import shutil
import unittest

from checks import scenario_coverage
from tests.test_project_skeleton import SkeletonTestCase, git, run

FIXTURES = os.path.dirname(os.path.abspath(__file__)) + "/fixtures/"
COVERAGE_FIXTURES = FIXTURES + "scenario-coverage"
LOGIC_CORRECT = FIXTURES + "use-case-logic/寫對"
UC = "docs/product/use-cases/"
UC01 = UC + "XX-UC01-建立帳號.md"
UC02 = UC + "XX-UC02-停用帳號.md"
UC03 = UC + "XX-UC03-登出.md"
DEACTIVATE = "e2e/deactivate-account.feature"
EXEMPT_HINT = "例「（不自動測：要真的 Google 帳號才走得到）」"


class StepTagTest(unittest.TestCase):
    def test_forms(self):
        tag = scenario_coverage.step_tag
        self.assertEqual(tag("@AC-UC02-main"), ("AC-UC02", "main", "@AC-UC02-main"))
        self.assertEqual(tag("@AC-UC02-2a"), ("AC-UC02", "2a", "@AC-UC02-2a"))
        self.assertEqual(tag("@AC-UC02-2Ａ"), ("AC-UC02", "2a", "@AC-UC02-2a"))
        self.assertEqual(tag("@AC-UC02-２a"), ("AC-UC02", "2a", "@AC-UC02-2a"))
        self.assertEqual(tag("@AC-UC02-Main"), ("AC-UC02", "main", "@AC-UC02-main"))
        self.assertEqual(tag("@AC-UC02-2"), ("AC-UC02", "2", "@AC-UC02-2"))
        self.assertEqual(tag("@ac-uc02-2a"), ("AC-UC02", "2a", "@AC-UC02-2a"))
        self.assertEqual(tag("@ＡＣ-UC02-MAIN"), ("AC-UC02", "main", "@AC-UC02-main"))

    def test_not_step_tags(self):
        tag = scenario_coverage.step_tag
        for token in ("@AC-UC02", "@wip", "@AC-UC02-smoke", "@AC-UC02-2a-x", "@AC-R-2a"):
            with self.subTest(token=token):
                self.assertIsNone(tag(token))

    def test_exemption(self):
        exemption = scenario_coverage.exemption
        self.assertEqual(exemption("- 2b. 擋下（不自動測：要真的 Google 帳號）"), "要真的 Google 帳號")
        self.assertEqual(exemption("- 2b. 擋下(不自動測: 要真的 Google 帳號)。"), "要真的 Google 帳號")
        self.assertIsNone(exemption("- 2b. 擋下"))
        for line in ("- 2b. 擋下（不自動測：）", "- 2b. 擋下（不自動測：  ）", "- 2b. 擋下（不自動測：無）",
                     "- 2b. 擋下（不自動測：N/A）", "- 2b. 擋下（不自動測：）再說",
                     "- 2b. 擋下（不自動測：ＮＡ）", "- 2b. 擋下（不自動測：、）"):
            with self.subTest(line=line):
                self.assertEqual(exemption(line), "")


class ScenarioCoverageTest(SkeletonTestCase):
    def setUp(self):
        super().setUp()
        self.write("project-skeleton.toml", 'optional = ["contracts"]\n')
        self.mkdir("docs/contracts")
        self.write("docs/product/story-map.md", "# 故事地圖\n")
        shutil.copytree(LOGIC_CORRECT, os.path.join(self.root, "docs", "product"), dirs_exist_ok=True)
        self.overlay("寫對")

    def overlay(self, name):
        src = os.path.join(COVERAGE_FIXTURES, name)
        shutil.copytree(src, self.root, dirs_exist_ok=True)
        for dirpath, _, files in os.walk(src):
            for f in files:
                if f.endswith(".feature"):
                    git(self.root, "add", "--", os.path.relpath(os.path.join(dirpath, f), src))

    def feature(self, rel, text):
        self.write(rel, text)
        git(self.root, "add", "--", rel)

    def read(self, rel):
        with open(os.path.join(self.root, rel), encoding="utf-8") as f:
            return f.read()

    def replace(self, rel, old, new):
        text = self.read(rel)
        self.assertIn(old, text)
        self.write(rel, text.replace(old, new, 1))

    def assertOnly(self, *lines):
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertEqual(out.splitlines(), list(lines))

    # 範例檔

    def test_fixture_list(self):
        self.assertEqual(set(os.listdir(COVERAGE_FIXTURES)), {
            "README.md", "寫對", "漏標例外", "不自動測", "不自動測空理由", "只標Feature層", "例外不存在",
        })

    def test_fixture_correct_passes(self):
        # 也是驗收 5：XX-UC03 未確認，沒有任何步驟標籤
        self.assertEqual(self.assertPasses(), "")

    def test_fixture_missing_exception(self):
        self.overlay("漏標例外")
        self.assertOnly(
            "已確認的 use case 例外沒有場景：{}:17 2b（測這一條的場景上一行標 @XX-UC02-2b；"
            "不做自動測試就在這一行結尾寫「（不自動測：<理由>）」，{}）".format(UC02, EXEMPT_HINT)
        )

    def test_fixture_not_tested_with_reason(self):
        self.overlay("漏標例外")
        self.overlay("不自動測")
        self.assertEqual(self.assertPasses(), "")

    def test_fixture_not_tested_empty_reason(self):
        self.overlay("漏標例外")
        self.overlay("不自動測空理由")
        self.assertOnly(
            "use case 的「不自動測：」沒寫理由：{}:17 2b（寫成「（不自動測：<理由>）」，{}）".format(UC02, EXEMPT_HINT)
        )

    def test_fixture_feature_level_only(self):
        self.overlay("只標Feature層")
        self.assertOnly(
            "步驟標籤標在 Feature 層不算：{}:1 @XX-UC02-2b（Feature 層的標籤套到整份檔的每個場景，等於沒對；"
            "移到測這一條的場景或 Rule 上一行）".format(DEACTIVATE),
            "已確認的 use case 例外沒有場景：{}:17 2b（測這一條的場景上一行標 @XX-UC02-2b；"
            "不做自動測試就在這一行結尾寫「（不自動測：<理由>）」，{}）".format(UC02, EXEMPT_HINT),
        )

    def test_fixture_exception_not_found_in_unconfirmed(self):
        self.overlay("例外不存在")
        self.assertOnly(
            "步驟標籤指到不存在的例外：e2e/logout.feature:4 @XX-UC03-9z（{} 的例外流程有：沒有例外；"
            "主流程用 @XX-UC03-main）".format(UC03)
        )

    # 其他寫法

    def test_main_missing(self):
        self.replace("e2e/create-account.feature", "  @XX-UC01-main\n", "")
        self.assertOnly(
            "已確認的 use case 主流程沒有場景：{}:7 XX-UC01（測主流程的場景上一行標 @XX-UC01-main；"
            "不做自動測試就在「## 主流程」標題結尾寫「（不自動測：<理由>）」，{}）".format(UC01, EXEMPT_HINT)
        )

    def test_main_not_tested_on_heading(self):
        self.replace("e2e/create-account.feature", "  @XX-UC01-main\n", "")
        self.replace(UC01, "## 主流程\n", "## 主流程（不自動測：要真的 Google 帳號才走得到）\n")
        self.assertEqual(self.assertPasses(), "")

    def test_main_not_tested_empty_reason(self):
        self.replace(UC01, "## 主流程\n", "## 主流程（不自動測：無）\n")
        self.assertOnly(
            "use case 的「不自動測：」沒寫理由：{}:7 主流程（寫成「（不自動測：<理由>）」，{}）".format(UC01, EXEMPT_HINT)
        )

    def test_no_features_at_all(self):
        git(self.root, "rm", "-q", "--cached", "e2e/create-account.feature", "e2e/deactivate-account.feature")
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("已確認的 use case 主流程沒有場景：{}:7 XX-UC01".format(UC01), out)
        self.assertIn("已確認的 use case 例外沒有場景：{}:16 2a".format(UC02), out)
        self.assertNotIn("XX-UC03", out)

    def test_use_case_not_found(self):
        self.feature("e2e/x.feature", "@XX-UC01\nFeature: x\n  @XX-UC09-main\n  Scenario: x\n    Given x\n")
        self.assertOnly(
            "步驟標籤指到不存在的 use case：e2e/x.feature:3 @XX-UC09-main（{} 沒有 XX-UC09-<名稱>.md）".format(UC)
        )

    def test_exception_not_found_in_confirmed(self):
        self.replace(DEACTIVATE, "@XX-UC02-2a\n", "@XX-UC02-2a @XX-UC02-2\n")
        self.assertOnly(
            "步驟標籤指到不存在的例外：{}:12 @XX-UC02-2（{} 的例外流程有：@XX-UC02-1a、@XX-UC02-2a、@XX-UC02-2b、"
            "@XX-UC02-3a；主流程用 @XX-UC02-main）".format(DEACTIVATE, UC02)
        )

    def test_fullwidth_and_uppercase(self):
        self.replace(DEACTIVATE, "@XX-UC02-2a\n", "@XX-UC02-2Ａ\n")
        self.assertOnly("步驟標籤要寫成半形、編號大寫、後綴小寫：{}:12 @XX-UC02-2Ａ（改成 @XX-UC02-2a）".format(DEACTIVATE))

    def test_lowercase_code(self):
        self.replace(DEACTIVATE, "@XX-UC02-2a\n", "@xx-uc02-2a\n")
        self.assertOnly("步驟標籤要寫成半形、編號大寫、後綴小寫：{}:12 @xx-uc02-2a（改成 @XX-UC02-2a）".format(DEACTIVATE))

    def test_tag_on_examples_counts(self):
        self.replace(DEACTIVATE, "  @XX-UC02-2b @XX-UC02-3a\n", "  @XX-UC02-2b\n")
        self.replace(DEACTIVATE, "      Examples:\n", "      @XX-UC02-3a\n      Examples:\n")
        self.assertEqual(self.assertPasses(), "")

    def test_rule_does_not_leak_past_next_rule(self):
        self.replace(DEACTIVATE, "  @XX-UC02-2b @XX-UC02-3a\n", "  @XX-UC02-2b\n")
        self.write(DEACTIVATE, self.read(DEACTIVATE).replace(
            "    Scenario Outline:", "  Rule: 另一條\n\n    Scenario Outline:", 1))
        git(self.root, "add", "--", DEACTIVATE)
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("已確認的 use case 例外沒有場景：{}:18 3a".format(UC02), out)

    def test_untracked_feature_not_counted(self):
        self.replace(DEACTIVATE, "@XX-UC02-2a\n", "@XX-UC02-1a\n")
        self.write("e2e/untracked.feature", "@XX-UC02\nFeature: x\n  @XX-UC02-2a\n  Scenario: x\n    Given x\n")
        self.assertFailsWith("已確認的 use case 例外沒有場景：{}:16 2a".format(UC02))

    def test_unconfirmed_missing_tags_pass(self):
        self.replace(UC02, "- 確認狀態：已確認（2026-12-13 使用者「可以」）", "- 確認狀態：未確認")
        git(self.root, "rm", "-q", "--cached", DEACTIVATE)
        self.assertEqual(self.assertPasses(), "")

    def test_without_contracts_not_checked(self):
        self.write("project-skeleton.toml", "optional = []\n")
        git(self.root, "rm", "-q", "--cached", DEACTIVATE)
        self.assertEqual(self.assertPasses(), "")
