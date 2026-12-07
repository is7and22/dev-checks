"""在暫存 git repo 裡跑 commit-identity，不碰本 repo 與使用者的 git 設定。"""

import os
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OK = "ok@example.invalid"


class CommitIdentityTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = self._tmp.name
        # 隔開全域與系統設定；EMAIL 也是 git 的退路，一併拿掉
        self.env = {
            k: v for k, v in os.environ.items()
            if not k.startswith("GIT_") and k != "EMAIL"
        }
        self.env.update(
            HOME=self.repo,
            GIT_CONFIG_NOSYSTEM="1",
            GIT_CONFIG_GLOBAL=os.devnull,
            PYTHONPATH=REPO_ROOT,
        )
        self.git("init", "-q")

    def tearDown(self):
        self._tmp.cleanup()

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.repo, env=self.env, check=True,
                       capture_output=True)

    def run_check(self, *args, **env):
        result = subprocess.run(
            [sys.executable, "-m", "checks.commit_identity", *args],
            cwd=self.repo, env=dict(self.env, **env), capture_output=True, text=True, check=False,
        )
        return result.returncode, result.stdout + result.stderr

    def set_identity(self, email):
        self.git("config", "user.name", "test")
        self.git("config", "user.email", email)

    def test_allowed_identity_passes(self):
        self.set_identity(OK)
        code, out = self.run_check("--email", "other@example.invalid", "--email", OK)
        self.assertEqual(code, 0, out)
        self.assertEqual(out, "")

    def test_wrong_author_fails_with_email_and_fix(self):
        self.set_identity(OK)
        code, out = self.run_check("--email", OK, GIT_AUTHOR_EMAIL="x@host.local")
        self.assertEqual(code, 1, out)
        self.assertIn("作者 email 是 x@host.local，不在允許清單", out)
        self.assertIn("git config user.name", out)
        self.assertIn("git config user.email " + OK, out)
        self.assertNotIn("提交者 email", out)

    def test_right_author_wrong_committer_fails(self):
        # rebase、cherry-pick 留下的提交者身分跟作者不同
        self.set_identity(OK)
        code, out = self.run_check("--email", OK, GIT_COMMITTER_EMAIL="x@host.local")
        self.assertEqual(code, 1, out)
        self.assertIn("提交者 email 是 x@host.local，不在允許清單", out)
        self.assertNotIn("作者 email", out)

    def test_no_email_is_a_config_error(self):
        self.set_identity(OK)
        code, out = self.run_check()
        self.assertEqual(code, 2, out)
        self.assertIn("設定錯誤", out)

    def test_git_var_failure_reports_missing_identity(self):
        self.git("config", "user.useConfigOnly", "true")
        code, out = self.run_check("--email", OK)
        self.assertEqual(code, 1, out)
        self.assertIn("身分取不到", out)
        self.assertIn("git config user.email " + OK, out)


if __name__ == "__main__":
    unittest.main()
