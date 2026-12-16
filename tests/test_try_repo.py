"""用 pre-commit 框架走一次真的路徑。

直接呼叫 script 驗不到 `.pre-commit-hooks.yaml` 的 `files` 寫錯：那時 hook
根本不會被呼叫，結果一律通過，不會有錯誤訊息。這裡在暫存 repo 裡讓框架
自己挑檔、自己傳參數。

本機沒有 pre-commit 時略過；CI 設 REQUIRE_PRE_COMMIT=1，沒有就失敗。
"""

import os
import shutil
import subprocess
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRE_COMMIT = shutil.which("pre-commit")

COMPLETE = "# 單\n\n實際路徑：不適用（無）\n寫入端：不適用（無）\n驗收分派：自驗\n"

GIT_ENV = dict(
    {k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
    GIT_AUTHOR_NAME="test",
    GIT_AUTHOR_EMAIL="test@example.invalid",
    GIT_COMMITTER_NAME="test",
    GIT_COMMITTER_EMAIL="test@example.invalid",
)


def git(cwd, *args):
    return subprocess.run(
        ["git", "-c", "commit.gpgsign=false", *args], cwd=cwd, check=True, env=GIT_ENV,
        capture_output=True, text=True,
    ).stdout


def snapshot_repo(dest):
    """把本 repo 的工作區（含未提交、未追蹤的檔）提交成 dest 的一個 commit，回傳 rev。

    帶 args 要寫 config 指定 repo 與 rev，而 rev 必須是 commit；
    這樣測的是工作區現況，不是上一個 commit。
    """
    files = git(REPO_ROOT, "ls-files", "-co", "--exclude-standard").splitlines()
    git(dest, "init", "-q")
    for rel in files:
        src = os.path.join(REPO_ROOT, rel)
        if os.path.isfile(src):
            dst = os.path.join(dest, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
    git(dest, "add", "-A")
    git(dest, "commit", "-q", "-m", "snapshot")
    return git(dest, "rev-parse", "HEAD").strip()


@unittest.skipIf(
    PRE_COMMIT is None and not os.environ.get("REQUIRE_PRE_COMMIT"),
    "pre-commit 不在 PATH",
)
class PreCommitFrameworkTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if PRE_COMMIT is None:
            raise AssertionError("REQUIRE_PRE_COMMIT=1 但 pre-commit 不在 PATH")
        cls._snap_tmp = tempfile.TemporaryDirectory()
        cls.snapshot = cls._snap_tmp.name
        cls.snapshot_rev = snapshot_repo(cls.snapshot)

    @classmethod
    def tearDownClass(cls):
        cls._snap_tmp.cleanup()

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = self._tmp.name
        git(self.repo, "init", "-q")

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, rel, text):
        path = os.path.join(self.repo, rel)
        os.makedirs(os.path.dirname(path) or self.repo, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        git(self.repo, "add", rel)

    def pre_commit(self, *args):
        result = subprocess.run(
            [PRE_COMMIT, *args], cwd=self.repo, env=GIT_ENV,
            capture_output=True, text=True,
        )
        return result.returncode, result.stdout + result.stderr

    def test_ticket_format_try_repo_red_then_green(self):
        rel = "docs/tasks/2026-11-19-中文單.md"
        self.write(rel, COMPLETE.replace("驗收分派：自驗\n", ""))
        code, out = self.pre_commit("try-repo", self.snapshot, "ticket-format", "--files", rel)
        self.assertNotEqual(code, 0, out)
        self.assertIn("「驗收分派：」", out)

        self.write(rel, COMPLETE)
        code, out = self.pre_commit("try-repo", self.snapshot, "ticket-format", "--files", rel)
        self.assertEqual(code, 0, out)

    def test_ticket_format_try_repo_manual_red_then_green(self):
        rel = "docs/tasks/2026-11-23-缺手冊.md"
        base = COMPLETE + "\n## 最容易漏的地方\n\n- 某件事\n"
        self.write(rel, base)
        code, out = self.pre_commit("try-repo", self.snapshot, "ticket-format", "--files", rel)
        self.assertNotEqual(code, 0, out)
        self.assertIn("缺 「手冊：」", out)

        self.write(rel, base + "手冊：不適用（沒有使用者手冊）\n")
        code, out = self.pre_commit("try-repo", self.snapshot, "ticket-format", "--files", rel)
        self.assertEqual(code, 0, out)

    def test_ticket_format_files_scope(self):
        # 框架要把 docs/tasks/ 的單交給 hook；範圍外的檔不交。README 有 hook exclude 與程式兩層，這條只驗結果
        # 中文檔名走 git 列檔的路徑（git 預設把非 ASCII 印成八進位轉義）
        self.write("docs/tasks/中文缺行.md", "# 缺三行\n")
        self.write("docs/tasks/README.md", "# 目錄\n")
        self.write("docs/other/b.md", "# 範圍外\n")
        code, out = self.pre_commit("try-repo", self.snapshot, "ticket-format", "--all-files")
        self.assertNotEqual(code, 0, out)
        self.assertIn("docs/tasks/中文缺行.md", out)
        self.assertNotIn("README.md: 缺", out)
        self.assertNotIn("docs/other/b.md", out)

    def test_forbidden_text_try_repo_without_pattern_fails(self):
        # try-repo 不能帶 args，正好是「設定漏了 --pattern」的情形
        self.write("notes.md", "乾淨\n")
        code, out = self.pre_commit("try-repo", self.snapshot, "forbidden-text", "--files", "notes.md")
        self.assertNotEqual(code, 0, out)
        self.assertIn("設定錯誤", out)

    def test_forbidden_text_with_pattern_red_then_green(self):
        self.write(
            ".pre-commit-config.yaml",
            "repos:\n"
            "  - repo: {}\n"
            "    rev: {}\n"
            "    hooks:\n"
            "      - id: forbidden-text\n"
            "        args: [--pattern, \"secret-repo/\"]\n".format(
                self.snapshot, self.snapshot_rev
            ),
        )
        self.write("中文筆記.md", "第一行\n引用了 secret-repo/x\n")
        code, out = self.pre_commit("run", "--all-files")
        self.assertNotEqual(code, 0, out)
        self.assertIn("中文筆記.md:2: 引用了 secret-repo/x", out)
        # config 本身含 pattern 字面，不能被當成違規
        self.assertNotIn(".pre-commit-config.yaml:", out)

        self.write("中文筆記.md", "第一行\n乾淨\n")
        code, out = self.pre_commit("run", "--all-files")
        self.assertEqual(code, 0, out)

    def test_project_skeleton_try_repo_red_then_green(self):
        # always_run、pass_filenames: false：沒有相關檔案改動也要跑，且不接檔名
        skeleton = {
            "README.md": "# 假項目\n\n## 目錄\n",
            "CLAUDE.md": "# 規則\n",
            ".claude/skills/a/SKILL.md": "# skill\n",
            "mise.toml": "[tools]\n",
            ".env.example": "A=1\n",
            ".gitignore": ".env\n",
            ".pre-commit-config.yaml": "repos: []\n",
            "compose.yaml": "services: {}\n",
            "scripts/check_all.sh": "#!/bin/sh\n",
            ".github/workflows/ci.yml": "on: push\n",
            "docs/tasks/README.md": "# 單\n",
            "docs/adr/0001.md": "# 決定\n",
        }
        for rel, text in skeleton.items():
            self.write(rel, text)
        code, out = self.pre_commit("try-repo", self.snapshot, "project-skeleton", "--all-files")
        self.assertNotEqual(code, 0, out)
        self.assertIn("缺：project-skeleton.toml", out)

        self.write("project-skeleton.toml", "optional = []\n")
        code, out = self.pre_commit("try-repo", self.snapshot, "project-skeleton", "--all-files")
        self.assertEqual(code, 0, out)

        self.write("tests/e2e/a.spec.ts", "// 劇本\n")
        code, out = self.pre_commit("try-repo", self.snapshot, "project-skeleton", "--files", "README.md")
        self.assertNotEqual(code, 0, out)
        self.assertIn("放錯：tests/e2e/ → e2e/", out)

    def test_story_map_diagram_red_then_write_via_env_then_green(self):
        # 更新指令靠環境變數切成寫入：驗它真的穿過 pre-commit 框架到 hook
        self.write(
            "docs/product/story-map.md",
            "# 示範：故事地圖\n\n範圍。\n\n"
            "| 編號 | 模組 | 功能 | 活動 | 版本 | 對應 use case |\n|---|---|---|---|---|---|\n"
            "| A-F01 | 帳號 | 登入 | 登入 | 第一版 | A-UC01 |\n\n"
            "## 管理員的地圖\n\n| 管理員 | 登入 |\n|---|---|\n| 第一版 | A-F01 |\n",
        )
        self.write("docs/product/use-cases/A-UC01-登入.md", "# uc\n\n## 主流程\n\n1. 登入\n")
        self.write("a.feature", "@A-UC01\nFeature: 登入\n  Scenario: 成功\n    Given x\n")
        code, out = self.pre_commit("try-repo", self.snapshot, "story-map-diagram", "--all-files")
        self.assertNotEqual(code, 0, out)
        self.assertIn("docs/product/story-map.svg 不存在", out)

        env = dict(GIT_ENV, STORY_MAP_DIAGRAM_WRITE="1")
        r = subprocess.run(
            [PRE_COMMIT, "try-repo", self.snapshot, "story-map-diagram", "--all-files"],
            cwd=self.repo, env=env, capture_output=True, text=True,
        )
        with open(os.path.join(self.repo, "docs/product/story-map.svg"), encoding="utf-8") as f:
            self.assertIn(">A-UC01 登入</text>", f.read(), r.stdout + r.stderr)
        with open(os.path.join(self.repo, "docs/product/use-cases/A-UC01-登入.md"), encoding="utf-8") as f:
            self.assertIn('s1["1 登入"]', f.read(), r.stdout + r.stderr)

        git(self.repo, "add", "-A")
        code, out = self.pre_commit("try-repo", self.snapshot, "story-map-diagram", "--all-files")
        self.assertEqual(code, 0, out)

    def test_ticket_format_landing_path_relative_to_repo_root(self):
        # 框架在 repo 根目錄跑 hook，落點的路徑相對根目錄
        rel = "docs/tasks/2026-12-17-結案.md"
        head = "---\nstatus: closed\n---\n" + COMPLETE + "手冊：無\n最容易漏：無\n"
        self.write(rel, head + "落點：\n- 改名 → docs/product/rules.md#R-1\n")
        code, out = self.pre_commit("try-repo", self.snapshot, "ticket-format", "--files", rel)
        self.assertNotEqual(code, 0, out)
        self.assertIn("落點的檔不存在：docs/product/rules.md", out)

        self.write("docs/product/rules.md", "# 規則\n")
        code, out = self.pre_commit("try-repo", self.snapshot, "ticket-format", "--files", rel)
        self.assertEqual(code, 0, out)

    def test_spec_commit_ref_blocks_real_commit(self):
        # 走真的 git commit：pre-commit install --hook-type commit-msg 後，訊息檔由 git 經框架傳給 hook
        self.write(
            ".pre-commit-config.yaml",
            "repos:\n"
            "  - repo: {}\n"
            "    rev: {}\n"
            "    hooks:\n"
            "      - id: spec-commit-ref\n"
            "      - id: forbidden-text\n"
            "        args: [--pattern, SECRETX]\n"
            "      - id: traceability\n".format(self.snapshot, self.snapshot_rev),
        )
        self.write("a.feature", "Feature: x\n")
        git(self.repo, "commit", "-q", "--no-verify", "-m", "初始")
        code, out = self.pre_commit("install", "--hook-type", "pre-commit", "--hook-type", "commit-msg")
        self.assertEqual(code, 0, out)

        self.write("a.feature", "Feature: y\n")
        r = subprocess.run(
            ["git", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "改 feature"],
            cwd=self.repo, env=GIT_ENV, capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("a.feature", r.stdout + r.stderr)

        # 其他 hook 不在 commit-msg 階段跑：forbidden-text 不掃 commit 訊息
        r = subprocess.run(
            ["git", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "改 feature（R-012）SECRETX"],
            cwd=self.repo, env=GIT_ENV, capture_output=True, text=True, check=False,
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

        # 不動規格的 commit 不用帶編號
        self.write("notes.md", "x\n")
        r = subprocess.run(
            ["git", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "筆記"],
            cwd=self.repo, env=GIT_ENV, capture_output=True, text=True, check=False,
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_traceability_red_then_write_via_env_then_green(self):
        self.write("docs/product/domain-model.md", "# 模型\n\n## 項目\n")
        self.write("docs/product/use-cases/A-UC01-註冊.md", "# uc\n\n- 動到的實體與規則：項目、R-1\n")
        self.write("a.feature", "@A-UC01\nFeature: 註冊\n  Scenario: 成功\n    Given x\n")
        code, out = self.pre_commit("try-repo", self.snapshot, "traceability", "--all-files")
        self.assertNotEqual(code, 0, out)
        self.assertIn("docs/product/traceability.md 不存在", out)

        env = dict(GIT_ENV, TRACEABILITY_WRITE="1")
        r = subprocess.run(
            [PRE_COMMIT, "try-repo", self.snapshot, "traceability", "--all-files"],
            cwd=self.repo, env=env, capture_output=True, text=True, check=False,
        )
        with open(os.path.join(self.repo, "docs/product/traceability.md"), encoding="utf-8") as f:
            self.assertIn("a.feature「成功」", f.read(), r.stdout + r.stderr)

        git(self.repo, "add", "-A")
        code, out = self.pre_commit("try-repo", self.snapshot, "traceability", "--all-files")
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
