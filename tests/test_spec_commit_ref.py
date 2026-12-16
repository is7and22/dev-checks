import contextlib
import io
import os
import shutil
import subprocess
import tempfile
import unittest

from checks import spec_commit_ref

FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "spec-commit-ref")
USE_CASE = "docs/product/use-cases/PR-UC03-以工作項目看進度.md"
FEATURE = "agent/tests/features/work_items.feature"

GIT_ENV = dict(
    {k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
    GIT_AUTHOR_NAME="test",
    GIT_AUTHOR_EMAIL="test@example.invalid",
    GIT_COMMITTER_NAME="test",
    GIT_COMMITTER_EMAIL="test@example.invalid",
)


class SpecCommitRefTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = os.path.join(self._tmp.name, "repo")
        shutil.copytree(FIXTURES, self.repo)
        os.remove(os.path.join(self.repo, "README.md"))
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "初始")
        self._env = {k: os.environ[k] for k in os.environ if k.startswith("GIT_")}
        for k in self._env:
            del os.environ[k]

    def tearDown(self):
        os.environ.update(self._env)
        self._tmp.cleanup()

    def git(self, *args):
        return subprocess.run(
            ["git", "-c", "commit.gpgsign=false", *args], cwd=self.repo, check=True,
            env=GIT_ENV, capture_output=True, text=True,
        ).stdout

    def edit(self, rel, old, new):
        path = os.path.join(self.repo, rel)
        with open(path, encoding="utf-8") as f:
            text = f.read()
        self.assertIn(old, text)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text.replace(old, new))
        self.git("add", rel)

    def append(self, rel, text):
        path = os.path.join(self.repo, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(text)
        self.git("add", rel)

    def run_hook(self, message, *extra):
        msg = os.path.join(self._tmp.name, "COMMIT_EDITMSG")
        with open(msg, "w", encoding="utf-8") as f:
            f.write(message)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = spec_commit_ref.main(["--root", self.repo, *extra, msg])
        return code, out.getvalue()

    # 驗收 2

    def test_feature_change_without_reference_fails(self):
        self.edit(FEATURE, "Given 有一列", "Given 有兩列")
        code, out = self.run_hook("改 feature\n")
        self.assertEqual(code, 1)
        self.assertIn(FEATURE, out)
        self.assertIn("R-012", out)

    def test_feature_change_with_rule_reference_passes(self):
        self.edit(FEATURE, "Given 有一列", "Given 有兩列")
        code, out = self.run_hook("改 feature（R-012）\n")
        self.assertEqual(code, 0, out)

    def test_only_generated_block_passes(self):
        self.edit(USE_CASE, 's1["1. 問進度"]', 's1["1. 問各項功能做到哪"]')
        code, out = self.run_hook("重產流程圖\n")
        self.assertEqual(code, 0, out)

    # 其他判定

    def test_reference_forms(self):
        self.edit(USE_CASE, "1. PM 問各項功能做到哪", "1. PM 問各項功能做到哪了")
        ok = (
            "單子：2026-12-17-spec-landing 落點\n",
            "R-070 改寫\n",
            "AIDE-R-024 改寫\n",
            "PR-UC03 第 1 步\n",
            "AB-UC1 改\n",
            "修正\n\n對應 docs/tasks/2026-12-17-spec-landing.md\n",
        )
        for message in ok:
            with self.subTest(message=message):
                self.assertEqual(self.run_hook(message)[0], 0, message)
        bad = (
            "改 use case 2026-12-17\n",
            "XR-070\n",
            "R-\n",
            "PR-UC 改\n",
            "pr-uc03\n",
            "改\n# R-070 寫在註解裡不算\n",
            "改\n# ------------------------ >8 ------------------------\n+R-070\n",
        )
        for message in bad:
            with self.subTest(message=message):
                self.assertEqual(self.run_hook(message)[0], 1, message)

    def test_use_case_text_change_outside_block_fails(self):
        self.edit(USE_CASE, "1. PM 問各項功能做到哪", "1. PM 問進度")
        code, out = self.run_hook("改\n")
        self.assertEqual(code, 1)
        self.assertIn(USE_CASE, out)

    def test_block_and_text_change_together_fails(self):
        self.edit(USE_CASE, 's1["1. 問進度"]', 's1["1. 問"]')
        self.edit(USE_CASE, "1. PM 問各項功能做到哪", "1. PM 問")
        self.assertEqual(self.run_hook("改\n")[0], 1)

    def test_blank_lines_and_trailing_space_do_not_count(self):
        self.edit(FEATURE, "Given 有一列", "Given 有一列   \n\n")
        code, out = self.run_hook("排版\n")
        self.assertEqual(code, 0, out)

    def test_default_rules_tables(self):
        for rel in ("agent/tests/aide/checks.md", "docs/agents/aide/rules.md"):
            with self.subTest(rel=rel):
                self.git("reset", "-q", "--hard")
                self.append(rel, "| X-1 | R-071 |\n")
                code, out = self.run_hook("改表\n")
                self.assertEqual(code, 1, out)
                self.assertIn(rel, out)

    def test_rules_table_option_replaces_defaults(self):
        self.append("docs/agents/aide/rules.md", "| R-071 | 新 |\n")
        self.assertEqual(self.run_hook("改\n", "--rules-table", "docs/rules/*.md")[0], 0)
        self.git("reset", "-q", "--hard")
        self.append("docs/rules/table.md", "| R-071 | 新 |\n")
        self.assertEqual(self.run_hook("改\n", "--rules-table", "docs/rules/*.md")[0], 1)

    def test_new_deleted_and_nested_feature(self):
        self.append("backend/tests/features/sub/new.feature", "Feature: 新\n")
        self.assertEqual(self.run_hook("加\n")[0], 1)
        self.git("reset", "-q", "--hard")
        self.git("rm", "-q", FEATURE)
        self.assertEqual(self.run_hook("刪\n")[0], 1)

    def test_new_use_case_file_counts(self):
        self.append("docs/product/use-cases/PR-UC09-新.md", "# 新\n")
        self.assertEqual(self.run_hook("加\n")[0], 1)

    def test_non_spec_change_passes(self):
        self.append("docs/notes.md", "多一行\n")
        self.append("docs/product/domain-model.md", "## 新實體\n")
        self.assertEqual(self.run_hook("改\n")[0], 0)

    def test_unstaged_change_does_not_count(self):
        with open(os.path.join(self.repo, FEATURE), "a", encoding="utf-8") as f:
            f.write("  Scenario: 沒 add\n")
        self.assertEqual(self.run_hook("改\n")[0], 0)

    def test_staged_version_is_judged_not_working_tree(self):
        path = os.path.join(self.repo, FEATURE)
        # stage 只改空白，工作目錄再改內容：要 commit 的是 staged 版，放行
        self.edit(FEATURE, "Given 有一列", "Given 有一列  ")
        with open(path, "a", encoding="utf-8") as f:
            f.write("  Scenario: 沒 stage 的內容\n")
        self.assertEqual(self.run_hook("排版\n")[0], 0)
        # 反過來：stage 改內容，工作目錄改回原樣，照樣擋
        self.git("reset", "-q", "--hard")
        self.edit(FEATURE, "Given 有一列", "Given 有兩列")
        with open(path, encoding="utf-8") as f:
            text = f.read()
        with open(path, "w", encoding="utf-8") as f:
            f.write(text.replace("Given 有兩列", "Given 有一列"))
        self.assertEqual(self.run_hook("改\n")[0], 1)

    def test_merge_in_progress_is_skipped(self):
        self.edit(FEATURE, "Given 有一列", "Given 有兩列")
        git_dir = os.path.join(self.repo, ".git")
        with open(os.path.join(git_dir, "MERGE_HEAD"), "w") as f:
            f.write(self.git("rev-parse", "HEAD"))
        self.assertEqual(self.run_hook("Merge branch 'main'\n")[0], 0)

    def test_first_commit_without_head(self):
        shutil.rmtree(os.path.join(self.repo, ".git"))
        self.git("init", "-q")
        self.git("add", "-A")
        self.assertEqual(self.run_hook("初始\n")[0], 1)
        self.assertEqual(self.run_hook("初始 2026-12-17-spec-landing\n")[0], 0)

    def test_without_message_file_is_config_error(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = spec_commit_ref.main(["--root", self.repo])
        self.assertEqual(code, 2)
        self.assertIn("commit-msg", out.getvalue())


class GlobTest(unittest.TestCase):
    def test_glob(self):
        g = spec_commit_ref.glob_regex
        self.assertTrue(g("**/*.feature").match("a.feature"))
        self.assertTrue(g("**/*.feature").match("a/b/c.feature"))
        self.assertFalse(g("**/*.feature").match("a/b/c.feature.md"))
        self.assertTrue(g("docs/agents/*/rules*.md").match("docs/agents/aide/rules-and-nodes.md"))
        self.assertFalse(g("docs/agents/*/rules*.md").match("docs/agents/aide/spec/rules.md"))
        self.assertTrue(g("docs/product/use-cases/**").match("docs/product/use-cases/x/y.md"))


if __name__ == "__main__":
    unittest.main()
