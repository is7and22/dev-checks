import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from checks import traceability

FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "traceability")
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPECTED = "expected-traceability.md"
OUTPUT = traceability.OUTPUT

GIT_ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def run(root, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = traceability.main(["--root", root, *args])
    return code, out.getvalue()


class TraceabilityTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = os.path.join(self._tmp.name, "repo")
        shutil.copytree(FIXTURES, self.repo)
        for name in ("README.md", EXPECTED):
            os.remove(os.path.join(self.repo, name))
        self.git("init", "-q")
        self.git("add", "-A")
        with open(os.path.join(FIXTURES, EXPECTED), encoding="utf-8") as f:
            self.expected = f.read()

    def tearDown(self):
        self._tmp.cleanup()

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.repo, check=True, env=GIT_ENV, capture_output=True)

    def path(self, rel):
        return os.path.join(self.repo, rel)

    def read(self, rel):
        with open(self.path(rel), encoding="utf-8") as f:
            return f.read()

    def write(self, rel, text):
        os.makedirs(os.path.dirname(self.path(rel)), exist_ok=True)
        with open(self.path(rel), "w", encoding="utf-8") as f:
            f.write(text)

    def test_missing_then_write_then_green(self):
        code, out = run(self.repo)
        self.assertEqual(code, 1)
        self.assertIn(OUTPUT + " 不存在", out)
        self.assertIn(traceability.UPDATE_COMMAND, out)

        code, out = run(self.repo, "--write")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.read(OUTPUT), self.expected)
        self.assertEqual(run(self.repo), (0, ""))

    def test_write_via_env(self):
        os.environ[traceability.WRITE_ENV] = "1"
        try:
            code, _ = run(self.repo)
        finally:
            del os.environ[traceability.WRITE_ENV]
        self.assertEqual(code, 0)
        self.assertEqual(self.read(OUTPUT), self.expected)

    def test_hand_edit_is_red(self):
        run(self.repo, "--write")
        self.write(OUTPUT, self.read(OUTPUT).replace("PJ-UC10 封存項目", "PJ-UC10 手改"))
        code, out = run(self.repo)
        self.assertEqual(code, 1)
        self.assertIn("跟領域模型、use case、feature 與規則表算出來的不同", out)

    def test_source_change_makes_it_stale(self):
        run(self.repo, "--write")
        uc = "docs/product/use-cases/PJ-UC10-封存項目.md"
        self.write(uc, self.read(uc).replace("項目、成員角色（項目裡的一個人）", "項目"))
        self.assertEqual(run(self.repo)[0], 1)
        run(self.repo, "--write")
        section = self.read(OUTPUT).split("### 成員角色", 1)[1].split("###", 1)[0]
        self.assertNotIn("PJ-UC10", section)

    def test_untracked_feature_does_not_count(self):
        run(self.repo, "--write")
        self.write("e2e/new.feature", "@PJ-UC02\nFeature: x\n  Scenario: 沒追蹤\n    Given x\n")
        self.assertEqual(run(self.repo), (0, ""))
        self.git("add", "e2e/new.feature")
        self.assertEqual(run(self.repo)[0], 1)

    def test_same_output_regardless_of_order_and_hash_seed(self):
        # 驗收 3 的「連跑兩次輸出相同」：不同 PYTHONHASHSEED 的行程各產生一次
        outputs = set()
        for seed in ("0", "1", "12345"):
            env = dict(GIT_ENV, PYTHONHASHSEED=seed, PYTHONPATH=REPO_ROOT)
            subprocess.run(
                [sys.executable, "-m", "checks.traceability", "--root", self.repo, "--write"],
                cwd=REPO_ROOT, env=env, check=True, capture_output=True,
            )
            outputs.add(self.read(OUTPUT))
            os.remove(self.path(OUTPUT))
        self.assertEqual(outputs, {self.expected})

    def test_tied_codes_sort_the_same_across_hash_seeds(self):
        # R-012 與 R-12、PJ-UC2 與 PJ-UC02 的數字相同：排序不能落回 set 的順序
        self.write("docs/product/domain-model.md", self.read("docs/product/domain-model.md").replace(
            "（R-102）", "（R-102、R-012、R-12、R-0012）"))
        self.write("agent/tests/aide/checks.md", self.read("agent/tests/aide/checks.md")
                   + "\n| 檢查 ID | 對應規則 |\n|---|---|\n| C-1 | R-12 |\n| C-01 | R-12 |\n| C-001 | R-12 |\n")
        outputs = set()
        for seed in ("1", "2", "3", "4", "5", "6"):
            env = dict(GIT_ENV, PYTHONHASHSEED=seed, PYTHONPATH=REPO_ROOT)
            subprocess.run(
                [sys.executable, "-m", "checks.traceability", "--root", self.repo, "--write"],
                cwd=REPO_ROOT, env=env, check=True, capture_output=True,
            )
            outputs.add(self.read(OUTPUT))
            os.remove(self.path(OUTPUT))
        self.assertEqual(len(outputs), 1)
        self.assertIn("- 規則：R-0012、R-012、R-12、R-102", outputs.pop())

    def test_project_without_rules_table_or_features(self):
        os.remove(self.path("agent/tests/aide/checks.md"))
        self.git("rm", "-q", "--cached", "-r", ".")
        code, out = run(self.repo, "--write")
        self.assertEqual(code, 0, out)
        text = self.read(OUTPUT)
        self.assertNotIn("檢查：", text)
        self.assertNotIn("場景：", text)
        self.assertIn("use case：PJ-UC02", text)

    def test_rules_table_option(self):
        self.write("docs/rules/table.md", "| 檢查 | 承接 |\n|---|---|\n| T-1 | R-102 |\n")
        self.git("add", "docs/rules/table.md")
        run(self.repo, "--write", "--rules-table", "docs/rules/*.md")
        text = self.read(OUTPUT)
        self.assertIn("- 檢查：docs/rules/table.md T-1", text)
        self.assertNotIn("C-042", text)

    def test_no_domain_model_passes(self):
        os.remove(self.path("docs/product/domain-model.md"))
        self.assertEqual(run(self.repo), (0, ""))
        self.assertFalse(os.path.exists(self.path(OUTPUT)))

    def test_unknown_entity_is_ignored(self):
        # 引用模型沒有的實體由 project-skeleton 擋，這裡不重複報
        uc = "docs/product/use-cases/PJ-UC02-加成員與改角色.md"
        self.write(uc, self.read(uc).replace("帳號、", "不存在的實體、"))
        code, out = run(self.repo, "--write")
        self.assertEqual(code, 0, out)
        self.assertNotIn("不存在的實體", self.read(OUTPUT))


if __name__ == "__main__":
    unittest.main()
