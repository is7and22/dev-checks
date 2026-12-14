import contextlib
import io
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from checks import project_skeleton

FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "use-case-goal-level")
CONFIRMED_FIXTURES = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "fixtures", "use-case-confirmed-open"
)
TEST_DATA_FIXTURES = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "fixtures", "use-case-test-data"
)
ENTITIES_FIXTURES = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "fixtures", "use-case-entities"
)
# 已確認的 use case 引用的實體要在領域模型；前面幾組測試的範例檔都只引用「帳號」
ACCOUNT_MODEL = (
    "# 領域模型\n\n## 帳號\n\n- 狀態：啟用、停用\n"
    "- 建立：不由 use case 建立：測試範例\n- 結束：不會結束：測試範例\n"
)

GIT_ENV = dict(
    {k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
    GIT_AUTHOR_NAME="test",
    GIT_AUTHOR_EMAIL="test@example.invalid",
    GIT_COMMITTER_NAME="test",
    GIT_COMMITTER_EMAIL="test@example.invalid",
)


def git(cwd, *args):
    return subprocess.run(
        ["git", "-c", "commit.gpgsign=false", "-c", "protocol.file.allow=always", *args],
        cwd=cwd, check=True, env=GIT_ENV, capture_output=True, text=True,
    ).stdout


REQUIRED_FILES = {
    "README.md": "# 項目\n\n## 目錄\n\n## 驗收文件\n",
    "CLAUDE.md": "# 規則\n",
    "mise.toml": "[tools]\n",
    ".env.example": "A=1\n",
    ".gitignore": ".env\n",
    ".pre-commit-config.yaml": "repos: []\n",
    "compose.yaml": "services: {}\n",
    "scripts/check_all.sh": "#!/bin/sh\n",
    "project-skeleton.toml": "optional = []\n",
}
REQUIRED_DIRS = (".claude/skills", ".github/workflows", "docs/tasks", "docs/adr")


def run(root):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = project_skeleton.main(["--root", root])
    return code, out.getvalue()


class SkeletonTestCase(unittest.TestCase):
    def setUp(self):
        # 在 git hook 裡跑測試時環境帶著上層 repo 的 GIT_DIR 等，被測程式會讀到上層的 index
        patcher = mock.patch.dict(os.environ)
        patcher.start()
        self.addCleanup(patcher.stop)
        for k in project_skeleton.REPO_ENV:
            os.environ.pop(k, None)
        # 在 pre-commit run --from-ref 底下跑測試時，已確認 use case 的變更檢查會拿它當基準版
        os.environ.pop("PRE_COMMIT_FROM_REF", None)
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = self._tmp.name
        self.root = os.path.join(self.tmp, "proj")
        os.makedirs(self.root)
        git(self.root, "init", "-q")
        for rel, text in REQUIRED_FILES.items():
            self.write(rel, text)
        for rel in REQUIRED_DIRS:
            self.mkdir(rel)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def mkdir(self, rel):
        os.makedirs(os.path.join(self.root, rel), exist_ok=True)

    def remove(self, rel):
        path = os.path.join(self.root, rel)
        if os.path.isdir(path):
            shutil.rmtree(path)
        else:
            os.remove(path)

    def assertPasses(self):
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        return out

    def assertFailsWith(self, *texts):
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        for text in texts:
            self.assertIn(text, out)
        return out


class RequiredTest(SkeletonTestCase):
    def test_complete_skeleton_passes(self):
        self.assertEqual(self.assertPasses(), "")

    def test_each_missing_file(self):
        for rel in REQUIRED_FILES:
            if rel in ("project-skeleton.toml", "compose.yaml"):
                continue
            with self.subTest(rel=rel):
                self.remove(rel)
                self.assertFailsWith("缺：{}（".format(rel))
                self.write(rel, REQUIRED_FILES[rel])

    def test_each_missing_dir(self):
        for rel in (".claude/skills", "docs/tasks", "docs/adr"):
            with self.subTest(rel=rel):
                self.remove(rel)
                self.assertFailsWith("缺：{}（".format(rel))
                self.mkdir(rel)

    def test_compose_either_name(self):
        self.remove("compose.yaml")
        self.assertFailsWith("缺：compose.yaml 或 compose.yml（")
        self.write("compose.yml", "services: {}\n")
        self.assertPasses()

    def test_ci_missing(self):
        self.remove(".github/workflows")
        self.assertFailsWith("缺：.github/workflows 或 bitbucket-pipelines.yml（")
        self.write("bitbucket-pipelines.yml", "pipelines: {}\n")
        self.assertPasses()

    def test_ci_both(self):
        self.write("bitbucket-pipelines.yml", "pipelines: {}\n")
        self.assertFailsWith("CI 兩個都有：.github/workflows、bitbucket-pipelines.yml")


class DeclarationTest(SkeletonTestCase):
    def test_missing_declaration_shows_example(self):
        self.remove("project-skeleton.toml")
        self.assertFailsWith("缺：project-skeleton.toml（", "optional = [")

    def test_declaration_without_optional_key(self):
        self.write("project-skeleton.toml", "# 空\n")
        self.assertFailsWith("要有 optional = [...]")

    def test_declaration_invalid_toml(self):
        self.write("project-skeleton.toml", "optional = [\n")
        self.assertFailsWith("不是合法的 TOML")

    def test_unknown_optional(self):
        self.write("project-skeleton.toml", 'optional = ["契約"]\n')
        self.assertFailsWith("不認得的選配：契約")


class OptionalTest(SkeletonTestCase):
    def test_contracts(self):
        self.write("project-skeleton.toml", 'optional = ["contracts"]\n')
        self.assertFailsWith(
            "缺：docs/contracts（契約）",
            "缺：docs/product/story-map.md（",
            "缺：docs/product/use-cases（",
        )
        self.mkdir("docs/contracts")
        self.mkdir("docs/product/use-cases")
        self.assertFailsWith("缺：docs/product/story-map.md（")
        self.write("docs/product/story-map.md", "# 故事地圖\n")
        self.assertPasses()

    def test_design(self):
        self.write("project-skeleton.toml", 'optional = ["design"]\n')
        self.assertFailsWith("缺：docs/design（")
        self.mkdir("docs/design")
        self.assertPasses()

    def test_deploy_paths(self):
        self.write("project-skeleton.toml", 'optional = ["deploy"]\n')
        self.assertFailsWith(
            "缺：vendor/infra-kit（",
            "缺：deploy/ansible/inventory（",
            "缺：deploy/ansible/vars/project.yaml（",
        )

    def test_acceptance_paths_and_readme_section(self):
        self.write("project-skeleton.toml", 'optional = ["acceptance-docs"]\n')
        self.write("README.md", "# 項目\n\n## 目錄\n")
        self.assertFailsWith(
            "缺：vendor/acceptance-docs（",
            "缺：docs/acceptance/README.md（",
            "缺：docs/acceptance/figures（",
            "缺：docs/acceptance/records（",
            "缺：scripts/acceptance/make-acceptance.sh（",
            "缺：README.md 指到驗收文件說明的一行（例：`- 產驗收文件：[docs/acceptance/README.md](docs/acceptance/README.md)`）",
        )

    def test_acceptance_old_paths_fail(self):
        # 舊路徑齊全、新路徑沒有：新路徑每條都缺，documents/ 另算放錯
        self.write("project-skeleton.toml", 'optional = ["acceptance-docs"]\n')
        self.mkdir("documents/acceptance/圖")
        self.mkdir("documents/acceptance/紀錄")
        self.write("documents/acceptance/scripts/make-acceptance.sh", "#!/bin/sh\n")
        self.write("documents/acceptance/README.md", "# 驗收文件\n")
        self.write("README.md", "# 項目\n\n## 目錄\n\n- 產驗收文件：[說明](documents/acceptance/README.md)\n")
        self.assertFailsWith(
            "缺：docs/acceptance/README.md（",
            "缺：docs/acceptance/figures（",
            "缺：docs/acceptance/records（",
            "缺：scripts/acceptance/make-acceptance.sh（",
            "放錯：documents/ → docs/",
        )

    def test_acceptance_new_paths_pass(self):
        self.write("project-skeleton.toml", 'optional = ["acceptance-docs"]\n')
        self.write("docs/acceptance/README.md", "# 驗收文件\n")
        self.mkdir("docs/acceptance/figures")
        self.mkdir("docs/acceptance/records")
        self.write("scripts/acceptance/make-acceptance.sh", "#!/bin/sh\n")
        self.write("README.md", "# 項目\n\n## 目錄\n\n- 產驗收文件：[docs/acceptance/README.md](docs/acceptance/README.md)\n")
        upstream = os.path.join(self.tmp, "acceptance-docs")
        os.makedirs(upstream)
        git(upstream, "init", "-q")
        with open(os.path.join(upstream, "a.txt"), "w") as f:
            f.write("a\n")
        git(upstream, "add", "-A")
        git(upstream, "commit", "-q", "-m", "a")
        git(upstream, "tag", "v0.1.0")
        git(self.root, "submodule", "add", "-q", upstream, "vendor/acceptance-docs")
        self.assertPasses()

    def test_optional_not_declared_is_not_checked(self):
        # README 沒有指到驗收文件的行、沒有任何選配目錄，沒宣告就不查
        self.write("README.md", "# 項目\n\n## 目錄\n")
        self.assertPasses()


class ReadmeTest(SkeletonTestCase):
    def test_missing_toc_section(self):
        self.write("README.md", "# 項目\n\n## 本機開發\n")
        self.assertFailsWith("缺：README.md「目錄」一節")

    def test_heading_inside_code_fence_does_not_count(self):
        self.write("README.md", "# 項目\n\n```md\n## 目錄\n```\n")
        self.assertFailsWith("缺：README.md「目錄」一節")

    def test_heading_level_does_not_matter(self):
        self.write("README.md", "# 項目\n\n### 目錄 ###\n")
        self.assertPasses()


class AcceptancePointerTest(SkeletonTestCase):
    """宣告 acceptance-docs 時 README 要有一行指到驗收文件說明。其餘選配路徑先補齊，只看 README。"""

    MISSING = "缺：README.md 指到驗收文件說明的一行（例：`- 產驗收文件：[docs/acceptance/README.md](docs/acceptance/README.md)`）"

    def setUp(self):
        super().setUp()
        self.write("project-skeleton.toml", 'optional = ["acceptance-docs"]\n')
        self.write("docs/acceptance/README.md", "# 驗收文件\n")
        self.mkdir("docs/acceptance/figures")
        self.mkdir("docs/acceptance/records")
        self.write("scripts/acceptance/make-acceptance.sh", "#!/bin/sh\n")
        self.write("docs/驗收文件.md", "# 驗收文件\n")

    def readme(self, body):
        self.write("README.md", "# 項目\n\n## 目錄\n\n" + body)

    def run_readme(self):
        # submodule 不在本組測，只取 README 相關的輸出
        code, out = run(self.root)
        return [line for line in out.splitlines() if "README" in line]

    def assertReadmePasses(self):
        self.assertEqual(self.run_readme(), [])

    def assertReadmeFails(self, *texts):
        lines = self.run_readme()
        self.assertTrue(lines, "README 應該被擋")
        out = "\n".join(lines)
        for text in texts:
            self.assertIn(text, out)

    def test_no_pointer_line(self):
        self.readme("## 本機開發\n")
        self.assertReadmeFails(self.MISSING)

    def test_word_without_link(self):
        self.readme("- 產驗收文件：見 docs/驗收文件.md\n")
        self.assertReadmeFails(self.MISSING)

    def test_link_target_missing(self):
        self.readme("- 產驗收文件：[docs/沒有.md](docs/沒有.md)\n")
        self.assertReadmeFails("README.md 的連結指到不存在的檔：docs/沒有.md")

    def test_pointer_line_without_heading_passes(self):
        self.readme("- 產驗收文件：[docs/acceptance/README.md](docs/acceptance/README.md)\n")
        self.assertReadmePasses()

    def test_old_heading_without_link_fails(self):
        self.readme("## 驗收文件\n\n跑 scripts/acceptance/make-acceptance.sh。\n")
        self.assertReadmeFails(self.MISSING)

    def test_url_encoded_target_and_anchor(self):
        self.readme("- 驗收文件：[說明](docs/%E9%A9%97%E6%94%B6%E6%96%87%E4%BB%B6.md#產文件)\n")
        self.assertReadmePasses()

    def test_angle_brackets_and_title(self):
        self.readme('- 驗收文件：[說明](<docs/驗收文件.md> "說明")\n')
        self.assertReadmePasses()

    def test_absolute_url_does_not_count(self):
        self.readme("- 驗收文件：[說明](https://example.invalid/docs/驗收文件.md)\n")
        self.assertReadmeFails(self.MISSING)

    def test_link_on_another_line_does_not_count(self):
        self.write("docs/acceptance.md", "# 產文件\n")
        self.readme("- 產驗收文件見下一行\n- [說明](docs/acceptance.md)\n")
        self.assertReadmeFails(self.MISSING)

    def test_pointer_inside_code_fence_does_not_count(self):
        self.readme("```md\n- 驗收文件：[說明](docs/驗收文件.md)\n```\n")
        self.assertReadmeFails(self.MISSING)

    def test_link_to_directory_does_not_count(self):
        self.readme("- 驗收文件：[目錄](docs/acceptance/records)\n")
        self.assertReadmeFails("README.md 的連結指到不存在的檔：docs/acceptance/records")

    def test_root_absolute_path_does_not_count(self):
        self.readme("- 驗收文件：[說明](/docs/驗收文件.md)\n")
        self.assertReadmeFails(self.MISSING)

    def test_anchor_only_does_not_count(self):
        self.readme("- 驗收文件：[說明](#驗收文件)\n")
        self.assertReadmeFails(self.MISSING)

    def test_parentheses_in_target(self):
        self.write("docs/驗收(1).md", "# 驗收文件\n")
        self.readme("- 驗收文件：[說明](docs/驗收(1).md)\n")
        self.assertReadmePasses()

    def test_one_good_link_is_enough(self):
        self.readme("- 驗收文件：[舊](docs/沒有.md)、[新](docs/驗收文件.md)\n")
        self.assertReadmePasses()


class MisplacedTest(SkeletonTestCase):
    def test_each_misplaced_dir(self):
        cases = (
            ("tests/e2e", "放錯：tests/e2e/ → e2e/"),
            ("automated-tests", "放錯：automated-tests/ → e2e/"),
            ("doc", "放錯：doc/ → docs/"),
            ("docs/decisions", "放錯：docs/decisions/ → docs/adr/"),
            ("documents", "放錯：documents/ → docs/（驗收文件放 docs/acceptance/）"),
        )
        for rel, text in cases:
            with self.subTest(rel=rel):
                self.mkdir(rel)
                self.assertFailsWith(text)
                self.remove(rel)
        self.assertPasses()

    def test_docker_compose_files(self):
        for name in ("docker-compose.yml", "docker-compose.dev.yaml"):
            with self.subTest(name=name):
                self.write(name, "services: {}\n")
                self.assertFailsWith("放錯：{} → compose.yaml 或 compose.yml".format(name))
                self.remove(name)
        # compose 的其他名字不算放錯
        self.write("compose.dev.yml", "services: {}\n")
        self.assertPasses()

    def test_submodule_outside_vendor(self):
        # git 寫 .gitmodules 時 key 前面是 tab
        self.write(
            ".gitmodules",
            '[submodule "lib/kit"]\n\tpath = lib/kit\n\turl = https://example.invalid/kit.git\n',
        )
        self.assertFailsWith("放錯：lib/kit（.gitmodules 的 submodule lib/kit） → vendor/kit")


class OtelServiceNameTest(SkeletonTestCase):
    """compose 主檔裡有 build: 的服務，environment 要有 OTEL_SERVICE_NAME。"""

    def compose(self, body, name="compose.yaml"):
        if name != "compose.yaml":
            self.remove("compose.yaml")
        self.write(name, body)

    def assertMissing(self, *services, absent=()):
        out = self.assertFailsWith(
            *("缺 OTEL_SERVICE_NAME：compose.yaml 的服務 {}（".format(s) for s in services)
        )
        for s in absent:
            self.assertNotIn("的服務 {}（".format(s), out)
        self.assertIn("opentelemetry-instrument", out)
        self.assertIn("--require @opentelemetry/auto-instrumentations-node/register", out)
        self.assertIn("--experimental-loader=@opentelemetry/instrumentation/hook.mjs", out)
        self.assertIn("--import @opentelemetry/auto-instrumentations-node/register", out)
        self.assertIn("@opentelemetry/instrumentation 與 @opentelemetry/auto-instrumentations-node 都列為直接依賴", out)
        return out

    def test_mapping_missing(self):
        self.compose(
            "services:\n"
            "  api:\n"
            "    build: ./api\n"
            "    environment:\n"
            "      LOG_LEVEL: info\n"
        )
        self.assertMissing("api")

    def test_list_missing(self):
        self.compose(
            "services:\n"
            "  web:\n"
            "    build: { context: ./web }\n"
            "    environment:\n"
            "      - LOG_LEVEL=info\n"
        )
        self.assertMissing("web")

    def test_no_environment(self):
        self.compose("services:\n  api:\n    build: ./api\n")
        self.assertMissing("api")

    def test_both_forms_set_pass(self):
        self.compose(
            "services:\n"
            "  api:\n"
            "    build: ./api\n"
            "    environment:\n"
            "      OTEL_SERVICE_NAME: proj-api\n"
            "  web:\n"
            "    build: ./web\n"
            "    environment:\n"
            "      - OTEL_SERVICE_NAME=proj-web\n"
        )
        self.assertPasses()

    def test_anchor_merge_counts(self):
        # 跟 faninsights 不同：服務名也放在 anchor 裡，合併進來的要算
        self.compose(
            "x-otel: &otel\n"
            "  OTEL_SERVICE_NAME: proj-api\n"
            "  OTEL_EXPORTER_OTLP_ENDPOINT: http://otel-collector:4318\n"
            "services:\n"
            "  api:\n"
            "    build: ./api\n"
            "    environment:\n"
            "      <<: *otel\n"
            "      LOG_LEVEL: info\n"
        )
        self.assertPasses()

    def test_anchor_without_name_does_not_count(self):
        # faninsights 的寫法：anchor 只帶共用的 OTEL_*，服務名各自寫
        body = (
            "x-otel: &otel\n"
            "  OTEL_EXPORTER_OTLP_ENDPOINT: http://otel-collector:4318\n"
            "services:\n"
            "  api:\n"
            "    build: ./api\n"
            "    environment:\n"
            "      <<: *otel\n"
            "      OTEL_SERVICE_NAME: proj-api\n"
            "  runtime:\n"
            "    build: ./runtime\n"
            "    environment:\n"
            "      <<: *otel\n"
        )
        self.compose(body)
        self.assertMissing("runtime", absent=("api",))

    def test_without_build_not_checked(self):
        self.compose(
            "services:\n"
            "  postgres:\n"
            "    image: postgres:17\n"
            "    environment:\n"
            "      POSTGRES_PASSWORD: x\n"
            "  otel-collector:\n"
            "    image: otel/opentelemetry-collector-contrib:0.120.0\n"
        )
        self.assertPasses()

    def test_name_without_value_does_not_count(self):
        # 沒給值是從啟動的 shell 帶進來，部署時不一定有
        for env in ("      OTEL_SERVICE_NAME:\n", "      - OTEL_SERVICE_NAME\n", "      - OTEL_SERVICE_NAME=\n"):
            with self.subTest(env=env):
                self.compose("services:\n  api:\n    build: ./api\n    environment:\n" + env)
                self.assertIn("有寫鍵但沒給值", self.assertMissing("api"))

    def test_list_key_with_spaces_does_not_count(self):
        # compose 把 = 前面整串當變數名，含空白就不是 OTEL_SERVICE_NAME
        self.compose(
            "services:\n  api:\n    build: ./api\n    environment:\n"
            "      - 'OTEL_SERVICE_NAME = proj-api'\n"
        )
        self.assertMissing("api")

    def test_overlay_file_does_not_count(self):
        self.compose("services:\n  api:\n    build: ./api\n")
        self.write(
            "compose.dev.yml",
            "services:\n  api:\n    environment:\n      OTEL_SERVICE_NAME: proj-api\n",
        )
        self.assertMissing("api")

    def test_compose_yml_name(self):
        self.compose("services:\n  api:\n    build: ./api\n", name="compose.yml")
        self.assertFailsWith("缺 OTEL_SERVICE_NAME：compose.yml 的服務 api（")

    def test_invalid_yaml(self):
        self.compose("services:\n  api: [\n")
        self.assertFailsWith("compose.yaml 讀不了，OTEL_SERVICE_NAME 沒查")


class SubmoduleTest(SkeletonTestCase):
    def setUp(self):
        super().setUp()
        self.mkdir("deploy/ansible/inventory")
        self.write("deploy/ansible/vars/project.yaml", "a: 1\n")
        self.write("project-skeleton.toml", 'optional = ["deploy"]\n')
        self.upstream = os.path.join(self.tmp, "infra-kit")
        os.makedirs(self.upstream)
        git(self.upstream, "init", "-q")
        with open(os.path.join(self.upstream, "a.txt"), "w") as f:
            f.write("a\n")
        git(self.upstream, "add", "-A")
        git(self.upstream, "commit", "-q", "-m", "a")
        git(self.upstream, "tag", "v0.1.0")

    def add_submodule(self):
        git(self.root, "submodule", "add", "-q", self.upstream, "vendor/infra-kit")

    def test_checked_out_on_tag_passes(self):
        self.add_submodule()
        self.assertPasses()

    def test_on_tag_with_parent_git_dir_in_env(self):
        # linked worktree 裡 commit 時 hook 的環境有 GIT_DIR、GIT_INDEX_FILE 指向上層項目
        self.add_submodule()
        git(self.root, "commit", "-q", "-m", "parent")
        env = {
            "GIT_DIR": os.path.join(self.root, ".git"),
            "GIT_INDEX_FILE": os.path.join(self.root, ".git", "index"),
            "GIT_WORK_TREE": self.root,
        }
        old = {k: os.environ.get(k) for k in env}
        os.environ.update(env)
        try:
            self.assertPasses()
        finally:
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    def test_checked_out_off_tag_fails(self):
        self.add_submodule()
        sub = os.path.join(self.root, "vendor/infra-kit")
        git(sub, "commit", "-q", "--allow-empty", "-m", "untagged")
        self.assertFailsWith("vendor/infra-kit：HEAD ", "不在 tag 上")

    def test_not_checked_out_passes_with_note(self):
        self.add_submodule()
        sub = os.path.join(self.root, "vendor/infra-kit")
        shutil.rmtree(sub)
        os.makedirs(sub)  # CI 不拉 submodule 時留下的空目錄
        out = self.assertPasses()
        self.assertIn("vendor/infra-kit：未 checkout，tag 沒查", out)

    def test_gitlink_without_gitmodules_entry(self):
        sha = git(self.upstream, "rev-parse", "HEAD").strip()
        git(self.root, "update-index", "--add", "--cacheinfo", "160000,{},vendor/infra-kit".format(sha))
        self.assertFailsWith("缺：vendor/infra-kit（", ".gitmodules 沒有登記")

    def test_gitmodules_entry_without_gitlink(self):
        self.write(
            ".gitmodules",
            '[submodule "vendor/infra-kit"]\n\tpath = vendor/infra-kit\n\turl = x\n',
        )
        self.assertFailsWith("缺：vendor/infra-kit（", "不是 submodule（gitlink）")


class DirNameTest(SkeletonTestCase):
    """git 追蹤的路徑，資料夾名有非 ASCII 字元就擋；檔名可以中文。"""

    def track(self, *rels):
        for rel in rels:
            self.write(rel, "x\n")
        git(self.root, "add", "--", *rels)

    def test_chinese_dir_fails(self):
        self.track("docs/開發/x.md")
        out = self.assertFailsWith("資料夾名要用英文：docs/開發（檔名可以中文）")
        self.assertNotIn("x.md", out)

    def test_chinese_subdir_of_ascii_dir_fails(self):
        self.track("docs/acceptance/圖/a.png")
        self.assertFailsWith("資料夾名要用英文：docs/acceptance/圖（")

    def test_same_dir_reported_once(self):
        self.track("docs/開發/a.md", "docs/開發/b.md")
        out = self.assertFailsWith("資料夾名要用英文：docs/開發（")
        self.assertEqual(out.count("docs/開發（"), 1, out)

    def test_nested_chinese_dirs_each_reported(self):
        self.track("文件/子/a.md")
        self.assertFailsWith("資料夾名要用英文：文件（", "資料夾名要用英文：文件/子（")

    def test_gitkeep_only_dir_fails(self):
        self.track("docs/紀錄/.gitkeep")
        self.assertFailsWith("資料夾名要用英文：docs/紀錄（")

    def test_chinese_file_names_pass(self):
        self.track("docs/dev/本機開發.md", "docs/tasks/2026-12-03-中文主題.md", "說明.md")
        self.assertEqual(self.assertPasses(), "")

    def test_untracked_chinese_dir_not_checked(self):
        self.write("docs/草稿/a.md", "x\n")
        self.assertPasses()

    def test_checked_without_declaration_of_optional(self):
        # 不論宣告什麼都查
        self.write("project-skeleton.toml", 'optional = ["contracts"]\n')
        self.mkdir("docs/contracts")
        self.mkdir("docs/product/use-cases")
        self.write("docs/product/story-map.md", "# 故事地圖\n")
        self.track("docs/開發/x.md")
        self.assertFailsWith("資料夾名要用英文：docs/開發（")

    def test_quotepath_true_still_detected(self):
        # 使用者設了 core.quotepath=true（預設）也要抓到
        git(self.root, "config", "core.quotepath", "true")
        self.track("docs/開發/x.md")
        self.assertFailsWith("資料夾名要用英文：docs/開發（")

    def test_submodule_contents_not_listed(self):
        upstream = os.path.join(self.tmp, "kit")
        os.makedirs(os.path.join(upstream, "中文"))
        with open(os.path.join(upstream, "中文", "a.txt"), "w") as f:
            f.write("a\n")
        git(upstream, "init", "-q")
        git(upstream, "add", "-A")
        git(upstream, "commit", "-q", "-m", "a")
        git(self.root, "submodule", "add", "-q", upstream, "vendor/kit")
        self.assertPasses()


class DevNamespaceTest(SkeletonTestCase):
    """git 追蹤的 dev.py 或 dev/__init__.py 會蓋掉 agent-kit 的 dev 命名空間，就擋。"""

    def track(self, *rels):
        for rel in rels:
            self.write(rel, "x\n")
        git(self.root, "add", "--", *rels)

    def test_dev_py_in_subdir_fails(self):
        self.track("scripts/dev.py")
        self.assertFailsWith("會蓋掉 dev 命名空間（agent-kit）：scripts/dev.py，改名")

    def test_dev_py_at_root_fails(self):
        self.track("dev.py")
        self.assertFailsWith("會蓋掉 dev 命名空間（agent-kit）：dev.py，改名")

    def test_dev_package_in_subdir_fails(self):
        self.track("agent/dev/__init__.py")
        self.assertFailsWith("會蓋掉 dev 命名空間（agent-kit）：agent/dev/__init__.py，改名")

    def test_dev_package_at_root_fails(self):
        self.track("dev/__init__.py")
        self.assertFailsWith("會蓋掉 dev 命名空間（agent-kit）：dev/__init__.py，改名")

    def test_dev_dir_without_init_passes(self):
        self.track("docs/dev/readme.md", "agent/dev/chat.py")
        self.assertEqual(self.assertPasses(), "")

    def test_similar_names_pass(self):
        self.track("devtools.py", "dev_utils.py", "scripts/mydev.py", "devx/__init__.py", "dev.pyc.txt")
        self.assertEqual(self.assertPasses(), "")

    def test_non_ascii_dir_path_not_escaped(self):
        # 沒用 -z 時 git 會把路徑加引號跳脫，最後一段變成 dev.py" 就比對不到
        self.track("工具/dev.py")
        self.assertFailsWith("會蓋掉 dev 命名空間（agent-kit）：工具/dev.py，改名")

    def test_untracked_not_checked(self):
        self.write("scripts/dev.py", "x\n")
        self.assertPasses()

    def test_checked_without_declaration_of_optional(self):
        # 不論宣告什麼都查
        self.write("project-skeleton.toml", 'optional = ["design"]\n')
        self.mkdir("docs/design")
        self.track("agent/dev/__init__.py")
        self.assertFailsWith("會蓋掉 dev 命名空間（agent-kit）：agent/dev/__init__.py")


class GitmodulesParseTest(unittest.TestCase):
    def test_tabs_spaces_quotes_and_comments(self):
        with tempfile.TemporaryDirectory() as root:
            with open(os.path.join(root, ".gitmodules"), "w", encoding="utf-8") as f:
                f.write(
                    "# 註解\n"
                    '[submodule "a"]\n\tpath = vendor/a\n'
                    '[submodule "b"]\n    path=vendor/b/\n'
                    '[submodule "c"]\n  path = "vendor/c d"\n'
                    '[Submodule "d"]\n\tpath = vendor/d ; 行尾註解\n'
                )
            self.assertEqual(
                project_skeleton.parse_gitmodules(root),
                {"a": "vendor/a", "b": "vendor/b", "c": "vendor/c d", "d": "vendor/d"},
            )



class UseCaseTagTest(SkeletonTestCase):
    """宣告 contracts 時，feature 檔的每個場景要標 use case 編號，編號要有對應的檔。"""

    def setUp(self):
        super().setUp()
        self.write("project-skeleton.toml", 'optional = ["contracts"]\n')
        self.mkdir("docs/contracts")
        self.write("docs/product/story-map.md", "# 故事地圖\n")
        self.mkdir("docs/product/use-cases")
        self.use_case("AC-UC02-登入.md")

    def use_case(self, name):
        self.write("docs/product/use-cases/" + name, "# use case\n\n- 目標層級：使用者目標（做完）\n- 確認狀態：未確認\n")

    def feature(self, rel, text):
        self.write(rel, text)
        git(self.root, "add", "--", rel)

    # 會紅

    def test_scenario_without_tag(self):
        self.feature("e2e/a.feature", "Feature: 登入\n\n  Scenario: 密碼錯\n    Given x\n")
        self.assertFailsWith("缺 use case 標記：e2e/a.feature:3 密碼錯")

    def test_feature_tag_without_use_case_file(self):
        self.feature("e2e/a.feature", "@AC-UC9\nFeature: 登入\n  Scenario: 一\n    Given x\n")
        out = self.assertFailsWith("use case 不存在：@AC-UC9（e2e/a.feature:1）")
        self.assertNotIn("缺 use case 標記", out)

    def test_prefix_must_be_whole_number(self):
        # 檔是 AC-UC02-…，打成 AC-UC2 不算
        self.feature("e2e/a.feature", "@AC-UC2\nFeature: 登入\n  Scenario: 一\n    Given x\n")
        self.assertFailsWith("use case 不存在：@AC-UC2（")

    def test_number_prefix_does_not_match_longer_number(self):
        self.use_case("AC-UC10-匯出.md")
        self.feature("e2e/a.feature", "@AC-UC1\nFeature: 登入\n  Scenario: 一\n    Given x\n")
        self.assertFailsWith("use case 不存在：@AC-UC1（")

    def test_missing_story_map(self):
        self.remove("docs/product/story-map.md")
        self.assertFailsWith("缺：docs/product/story-map.md（故事地圖）")

    def test_scenario_level_typo_checked(self):
        # Feature 層對，場景層另標的打錯也要抓到
        self.feature(
            "e2e/a.feature",
            "@AC-UC02\nFeature: 登入\n  @QA-UC01\n  Scenario: 一\n    Given x\n",
        )
        self.assertFailsWith("use case 不存在：@QA-UC01（e2e/a.feature:3）")

    def test_same_code_reported_once(self):
        self.feature("e2e/a.feature", "@AC-UC9\nFeature: 一\n  Scenario: 一\n    Given x\n")
        self.feature("e2e/b.feature", "@AC-UC9\nFeature: 二\n  Scenario: 二\n    Given x\n")
        out = self.assertFailsWith("use case 不存在：@AC-UC9（e2e/a.feature:1）")
        self.assertEqual(out.count("@AC-UC9"), 1, out)

    def test_only_other_tags(self):
        self.feature("e2e/a.feature", "@wip @slow\nFeature: 登入\n  Scenario: 一\n    Given x\n")
        self.assertFailsWith("缺 use case 標記：e2e/a.feature:3 一")

    def test_zh_tw_scenario_without_tag(self):
        self.feature(
            "e2e/a.feature",
            "# language: zh-TW\n功能: 登入\n\n  場景: 密碼錯\n    假設 x\n"
            "  劇本：全形冒號\n    假設 x\n  場景大綱: 大綱\n    假設 <a>\n    例子:\n      | a |\n      | 1 |\n",
        )
        self.assertFailsWith(
            "缺 use case 標記：e2e/a.feature:4 密碼錯",
            "缺 use case 標記：e2e/a.feature:6 全形冒號",
            "缺 use case 標記：e2e/a.feature:8 大綱",
        )

    def test_scenario_after_untagged_rule_does_not_inherit_previous_rule(self):
        self.feature(
            "e2e/a.feature",
            "Feature: 登入\n  @AC-UC02\n  Rule: 甲\n    Scenario: 一\n      Given x\n"
            "  Rule: 乙\n    Scenario: 二\n      Given x\n",
        )
        out = self.assertFailsWith("缺 use case 標記：e2e/a.feature:7 二")
        self.assertNotIn(":4 一", out)

    # 會綠

    def test_feature_tag_covers_all_scenarios(self):
        self.feature(
            "e2e/a.feature",
            "@AC-UC02\nFeature: 登入\n"
            "  Scenario: 一\n    Given x\n  Scenario: 二\n    Given x\n  Example: 三\n    Given x\n",
        )
        self.assertEqual(self.assertPasses(), "")

    def test_extra_scenario_tag_with_both_files(self):
        self.use_case("QA-UC01.md")
        self.feature(
            "e2e/a.feature",
            "@AC-UC02 @wip\nFeature: 登入\n  Scenario: 一\n    Given x\n"
            "  @QA-UC01 @slow\n  Scenario: 二\n    Given x\n",
        )
        self.assertPasses()

    def test_rule_tag_inherited(self):
        self.feature(
            "e2e/a.feature",
            "Feature: 登入\n  @AC-UC02\n  Rule: 規則\n    Scenario: 一\n      Given x\n",
        )
        self.assertPasses()

    def test_examples_line_is_not_a_scenario(self):
        self.feature(
            "e2e/a.feature",
            "@AC-UC02\nFeature: 登入\n  Scenario Outline: 大綱\n    Given <a>\n"
            "    @wip\n    Examples:\n      | a |\n      | 1 |\n",
        )
        self.assertPasses()

    def test_use_case_tag_on_examples_counts(self):
        self.feature(
            "e2e/a.feature",
            "Feature: 登入\n  Scenario Outline: 大綱\n    Given <a>\n"
            "    @AC-UC02\n    Examples:\n      | a |\n      | 1 |\n",
        )
        self.assertPasses()

    def test_zh_tw_feature_tag(self):
        self.feature(
            "e2e/a.feature",
            "# language: zh-TW\n@AC-UC02\n功能：登入\n"
            "  場景: 一\n    假設 x\n  劇本: 二\n    假設 x\n"
            "  劇本大綱: 三\n    假設 <a>\n    例子：\n      | a |\n      | 1 |\n"
            "  規則: 甲\n    場景: 四\n      假設 x\n",
        )
        self.assertEqual(self.assertPasses(), "")

    def test_docstring_content_ignored(self):
        self.feature(
            "e2e/a.feature",
            '@AC-UC02\nFeature: 登入\n  Scenario: 一\n    Given 內容\n      """\n'
            '      @AC-UC99\n      Scenario: 不是場景\n      """\n',
        )
        self.assertPasses()

    def test_docstring_fences_must_match(self):
        # """ 包住的內容裡有 ``` 不算關閉
        self.feature(
            "e2e/a.feature",
            '@AC-UC02\nFeature: 登入\n  Scenario: 一\n    Given x\n      """\n      ```\n      """\n'
            '  Scenario: 二\n    Given y\n      """\n      @AC-UC99\n      Scenario: 不是場景\n      """\n',
        )
        self.assertEqual(self.assertPasses(), "")

    def test_use_case_dot_md(self):
        self.use_case("BE-UC03.md")
        self.feature("e2e/a.feature", "@BE-UC03\nFeature: 一\n  Scenario: 一\n    Given x\n")
        self.assertPasses()

    def test_untracked_feature_not_checked(self):
        self.write("e2e/a.feature", "Feature: 登入\n  Scenario: 一\n    Given x\n")
        self.assertPasses()

    def test_not_checked_without_contracts(self):
        self.write("project-skeleton.toml", "optional = []\n")
        self.feature("e2e/a.feature", "Feature: 登入\n  Scenario: 一\n    Given x\n")
        self.assertPasses()

class UseCaseGoalLevelTest(SkeletonTestCase):
    """docs/product/use-cases/ 的每份 use case，檔頭要有「- 目標層級：使用者目標（理由）」。"""

    DIR = "docs/product/use-cases/"

    def fixture(self, name):
        with open(os.path.join(FIXTURES, name), encoding="utf-8") as f:
            self.write(self.DIR + name, f.read())
        return self.DIR + name

    # 範例檔：會紅

    def test_missing_line(self):
        rel = self.fixture("XX-UC02-沒有這行.md")
        self.assertFailsWith("缺目標層級：{}，在檔頭".format(rel))

    def test_blank_reason(self):
        rel = self.fixture("XX-UC03-理由空白.md")
        self.assertFailsWith("目標層級的理由是空的：{}".format(rel))

    def test_sub_function(self):
        rel = self.fixture("XX-UC04-寫成子功能.md")
        self.assertFailsWith("目標層級要寫「使用者目標」開頭：{}（寫的是「子功能（".format(rel))

    def test_line_after_first_h2_does_not_count(self):
        rel = self.fixture("XX-UC05-寫在主流程段.md")
        self.assertFailsWith("缺目標層級：{}".format(rel))

    def test_no_parentheses(self):
        rel = self.fixture("XX-UC06-沒有括號.md")
        self.assertFailsWith("目標層級要在「使用者目標」後面用全形括號寫理由：{}".format(rel))

    # 範例檔：會過

    def test_good(self):
        self.fixture("XX-UC01-寫對.md")
        self.assertEqual(self.assertPasses(), "")

    def test_half_width_colon(self):
        self.fixture("XX-UC07-半形冒號.md")
        self.assertPasses()

    def test_every_fixture_classified(self):
        # 新增範例檔要歸到會紅或會過，不然它沒被測到
        names = set(os.listdir(FIXTURES))
        self.assertEqual(names, {
            "XX-UC01-寫對.md", "XX-UC02-沒有這行.md", "XX-UC03-理由空白.md",
            "XX-UC04-寫成子功能.md", "XX-UC05-寫在主流程段.md", "XX-UC06-沒有括號.md",
            "XX-UC07-半形冒號.md",
        })

    # 其他邊界

    def test_full_width_space_reason(self):
        self.write(self.DIR + "XX-UC01-一.md", "# 一\n\n- 目標層級：使用者目標（\u3000）\n")
        self.assertFailsWith("目標層級的理由是空的：")

    def test_half_width_parentheses(self):
        self.write(self.DIR + "XX-UC01-一.md", "# 一\n\n- 目標層級：使用者目標(做完)\n")
        self.assertFailsWith("用全形括號寫理由：")

    def test_each_file_reported(self):
        self.fixture("XX-UC01-寫對.md")
        a = self.fixture("XX-UC02-沒有這行.md")
        b = self.fixture("XX-UC03-理由空白.md")
        out = self.assertFailsWith(a, b)
        self.assertNotIn("XX-UC01", out)

    def test_readme_and_other_names_not_checked(self):
        self.write(self.DIR + "README.md", "# use case 說明\n")
        self.write(self.DIR + "BE-UC03.md", "# 沒有名稱的不查\n")
        self.write(self.DIR + "notes.md", "# 筆記\n")
        self.assertPasses()

    def test_heading_inside_fence_does_not_end_header(self):
        self.write(
            self.DIR + "XX-UC01-一.md",
            "# 一\n\n```\n## 不是標題\n```\n- 目標層級：使用者目標（做完）\n- 確認狀態：未確認\n",
        )
        self.assertPasses()

    def test_checked_without_contracts_declared(self):
        # 只看目錄在不在，不看宣告
        self.write(self.DIR + "XX-UC01-一.md", "# 一\n")
        self.assertFailsWith("缺目標層級：")

    def test_no_use_case_dir_passes(self):
        self.assertFalse(os.path.isdir(os.path.join(self.root, self.DIR)))
        self.assertPasses()


class UseCaseConfirmedOpenTest(SkeletonTestCase):
    """「確認狀態：已確認」的 use case 不能還有「## 未決問題」一節或內文的「未定」。"""

    DIR = "docs/product/use-cases/"
    GOAL = "- 目標層級：使用者目標（做完）\n"

    def setUp(self):
        super().setUp()
        self.write("docs/product/domain-model.md", ACCOUNT_MODEL)

    def fixture(self, name):
        with open(os.path.join(CONFIRMED_FIXTURES, name), encoding="utf-8") as f:
            self.write(self.DIR + name, f.read())
        return self.DIR + name

    # 範例檔：會紅

    def test_open_section(self):
        rel = self.fixture("XX-UC01-已確認有未決一節.md")
        out = self.assertFailsWith("已確認的 use case 還有未決問題一節：{}:13".format(rel))
        self.assertNotIn("未定", out)

    def test_undecided_in_body(self):
        rel = self.fixture("XX-UC02-已確認內文未定.md")
        out = self.assertFailsWith("已確認的 use case 內文有「未定」：{}:12".format(rel))
        self.assertNotIn("未決問題一節", out)

    def test_both(self):
        rel = self.fixture("XX-UC03-已確認兩者都有.md")
        self.assertFailsWith(
            "已確認的 use case 內文有「未定」：{}:7".format(rel),
            "已確認的 use case 還有未決問題一節：{}:13".format(rel),
        )

    # 範例檔：會過

    def test_confirmed_clean(self):
        # 檔頭與確認狀態行本身寫到「未定」不算
        self.fixture("XX-UC04-已確認乾淨.md")
        self.assertEqual(self.assertPasses(), "")

    def test_unconfirmed_not_checked(self):
        self.fixture("XX-UC05-未確認有未決一節.md")
        self.assertEqual(self.assertPasses(), "")

    def test_undecided_only_in_fence(self):
        self.fixture("XX-UC06-已確認未定只在fence.md")
        self.assertEqual(self.assertPasses(), "")

    def test_every_fixture_classified(self):
        # 新增範例檔要歸到會紅或會過，不然它沒被測到
        self.assertEqual(set(os.listdir(CONFIRMED_FIXTURES)), {
            "XX-UC01-已確認有未決一節.md", "XX-UC02-已確認內文未定.md", "XX-UC03-已確認兩者都有.md",
            "XX-UC04-已確認乾淨.md", "XX-UC05-未確認有未決一節.md", "XX-UC06-已確認未定只在fence.md",
        })

    # 其他邊界

    def test_value_must_start_with_confirmed(self):
        # 不是「已確認」開頭的不查未決問題；「尚未已確認」這類寫法另由確認狀態白名單擋
        for value in ("未確認", "尚未已確認", "部分已確認"):
            with self.subTest(value=value):
                self.write(
                    self.DIR + "XX-UC01-一.md",
                    "# 一\n\n" + self.GOAL + "- 確認狀態：" + value + "\n\n## 未決問題\n",
                )
                code, out = run(self.root)
                self.assertNotIn("未決問題一節", out)
                if value == "未確認":
                    self.assertEqual((code, out), (0, ""))
                else:
                    self.assertIn("確認狀態要寫「已確認」或「未確認」或「待確認」開頭：", out)

    def test_status_line_inside_fence_ignored(self):
        self.write(
            self.DIR + "XX-UC01-一.md",
            "# 一\n\n" + self.GOAL + "```\n確認狀態：已確認\n```\n確認狀態：未確認\n\n## 未決問題\n",
        )
        self.assertPasses()

    def test_half_width_colon_and_bullet(self):
        self.write(
            self.DIR + "XX-UC01-一.md",
            "# 一\n\n" + self.GOAL + "* 確認狀態 : 已確認\n\n## 主流程\n\n1. 未定\n",
        )
        self.assertFailsWith("內文有「未定」：")

    def test_each_file_reported(self):
        a = self.fixture("XX-UC01-已確認有未決一節.md")
        b = self.fixture("XX-UC02-已確認內文未定.md")
        self.fixture("XX-UC04-已確認乾淨.md")
        out = self.assertFailsWith(a, b)
        self.assertNotIn("XX-UC04", out)

    def test_other_names_not_checked(self):
        text = "# 一\n\n確認狀態：已確認\n\n## 未決問題\n"
        self.write(self.DIR + "README.md", text)
        self.write(self.DIR + "BE-UC03.md", text)
        self.assertPasses()

    def test_no_use_case_dir_passes(self):
        self.assertFalse(os.path.isdir(os.path.join(self.root, self.DIR)))
        self.assertPasses()


class UseCaseConfirmedTestDataTest(SkeletonTestCase):
    """「確認狀態：已確認」的 use case 要有「## 測試資料」一節，而且不是空的。"""

    DIR = "docs/product/use-cases/"
    HEAD = "# 一\n\n- 目標層級：使用者目標（做完）\n- 確認狀態：已確認\n- 動到的實體與規則：帳號\n\n## 主流程\n\n1. 做事（不會失敗：測試範例）\n"
    HINT = "寫主流程與每個例外流程用到的資料、由哪支腳本建、建在哪個環境"

    def setUp(self):
        super().setUp()
        self.write("docs/product/domain-model.md", ACCOUNT_MODEL)

    def fixture(self, name):
        with open(os.path.join(TEST_DATA_FIXTURES, name), encoding="utf-8") as f:
            self.write(self.DIR + name, f.read())
        return self.DIR + name

    # 範例檔：會紅

    def test_missing_section(self):
        # fence 裡的「## 測試資料」不算
        rel = self.fixture("XX-UC01-已確認缺測試資料.md")
        self.assertFailsWith("已確認的 use case 缺測試資料一節：{}（加「## 測試資料」，{}）".format(rel, self.HINT))

    def test_empty_section(self):
        # 只有小標題不算有內容，下一個 `## ` 之後的內容不算這一節的
        rel = self.fixture("XX-UC02-已確認測試資料空.md")
        self.assertFailsWith("已確認的 use case 測試資料一節是空的：{}:10（{}）".format(rel, self.HINT))

    # 範例檔：會過

    def test_confirmed_with_data(self):
        self.fixture("XX-UC03-已確認有測試資料.md")
        self.assertEqual(self.assertPasses(), "")

    def test_unconfirmed_not_checked(self):
        self.fixture("XX-UC04-未確認缺測試資料.md")
        self.assertEqual(self.assertPasses(), "")

    def test_every_fixture_classified(self):
        self.assertEqual(set(os.listdir(TEST_DATA_FIXTURES)), {
            "XX-UC01-已確認缺測試資料.md", "XX-UC02-已確認測試資料空.md",
            "XX-UC03-已確認有測試資料.md", "XX-UC04-未確認缺測試資料.md",
        })

    # 其他邊界

    def test_section_at_end_of_file_empty(self):
        self.write(self.DIR + "XX-UC01-一.md", self.HEAD + "\n## 測試資料\n\n   \n")
        self.assertFailsWith("測試資料一節是空的：")

    def test_fence_counts_as_content(self):
        self.write(self.DIR + "XX-UC01-一.md", self.HEAD + "\n## 測試資料\n\n```\nseed: 1\n```\n")
        self.assertPasses()

    def test_subheading_then_content(self):
        self.write(self.DIR + "XX-UC01-一.md", self.HEAD + "\n## 測試資料\n\n### 主流程\n\n- 帳號一個\n")
        self.assertPasses()

    def test_h1_ends_section(self):
        self.write(self.DIR + "XX-UC01-一.md", self.HEAD + "\n## 測試資料\n\n# 附錄\n\n- 帳號一個\n")
        self.assertFailsWith("測試資料一節是空的：")

    def test_status_line_inside_fence_ignored(self):
        self.write(self.DIR + "XX-UC01-一.md", "# 一\n\n- 目標層級：使用者目標（做完）\n```\n確認狀態：已確認\n```\n確認狀態：未確認\n")
        self.assertPasses()

    def test_each_file_reported(self):
        a = self.fixture("XX-UC01-已確認缺測試資料.md")
        b = self.fixture("XX-UC02-已確認測試資料空.md")
        self.fixture("XX-UC03-已確認有測試資料.md")
        out = self.assertFailsWith(a, b)
        self.assertNotIn("XX-UC03", out)

    def test_other_names_not_checked(self):
        self.write(self.DIR + "README.md", self.HEAD)
        self.write(self.DIR + "BE-UC03.md", self.HEAD)
        self.assertPasses()

    def test_no_use_case_dir_passes(self):
        self.assertFalse(os.path.isdir(os.path.join(self.root, self.DIR)))
        self.assertPasses()


class UseCaseEntitiesTest(SkeletonTestCase):
    """「確認狀態：已確認」的 use case 要有「動到的實體與規則：」一行，列的實體都在 domain-model.md。"""

    DIR = "docs/product/use-cases/"
    MODEL = "docs/product/domain-model.md"
    HEAD = "# 一\n\n- 目標層級：使用者目標（做完）\n- 確認狀態：已確認\n"
    TAIL = "\n## 主流程\n\n1. 做事（不會失敗：測試範例）\n\n## 測試資料\n\n- 帳號一個\n"

    def fixture(self, name, rel=None):
        with open(os.path.join(ENTITIES_FIXTURES, name), encoding="utf-8") as f:
            self.write(rel or self.DIR + name, f.read())
        return rel or self.DIR + name

    def model(self):
        self.fixture("domain-model.md", self.MODEL)

    def use_case(self, line):
        self.write(self.DIR + "XX-UC01-一.md", self.HEAD + line + self.TAIL)
        return self.DIR + "XX-UC01-一.md"

    # 範例檔：會紅

    def test_missing_line(self):
        self.model()
        rel = self.fixture("XX-UC01-已確認缺實體一行.md")
        self.assertFailsWith(
            "已確認的 use case 缺動到的實體一行：{}（加一行「- 動到的實體與規則：項目、工作項目、R-012」，"
            "實體用 docs/product/domain-model.md 的 ## 標題）".format(rel)
        )

    def test_unknown_entity(self):
        # 規則編號不當實體；括號裡的頓號不切；標題「工作項目（Project 的一列）」寫「工作項目」也認
        self.model()
        rel = self.fixture("XX-UC02-已確認引用模型沒有的實體.md")
        out = self.assertFailsWith(
            "use case 引用的實體不在領域模型：{}:5 的「報表」（docs/product/domain-model.md 有："
            "帳號、項目、工作項目（Project 的一列））".format(rel)
        )
        self.assertEqual(out.count("不在領域模型"), 1, out)

    def test_no_domain_model(self):
        rel = self.fixture("XX-UC03-已確認實體都在模型.md")
        out = self.assertFailsWith("缺：docs/product/domain-model.md（", rel)
        self.assertNotIn("不在領域模型", out)

    # 範例檔：會過

    def test_all_entities_in_model(self):
        self.model()
        self.fixture("XX-UC03-已確認實體都在模型.md")
        self.assertEqual(self.assertPasses(), "")

    def test_unconfirmed_without_line(self):
        self.fixture("XX-UC04-未確認缺實體一行.md")
        self.assertEqual(self.assertPasses(), "")

    def test_every_fixture_classified(self):
        self.assertEqual(set(os.listdir(ENTITIES_FIXTURES)), {
            "domain-model.md",
            "XX-UC01-已確認缺實體一行.md", "XX-UC02-已確認引用模型沒有的實體.md",
            "XX-UC03-已確認實體都在模型.md", "XX-UC04-未確認缺實體一行.md",
        })

    # 其他邊界

    def test_empty_line(self):
        self.model()
        rel = self.use_case("- 動到的實體與規則：  \n")
        self.assertFailsWith("已確認的 use case 動到的實體一行是空的：{}:5（".format(rel))

    def test_separators_and_backticks(self):
        self.model()
        self.use_case("動到的實體與規則: `帳號`,項目；工作項目;AIDE-R-024\n")
        self.assertPasses()

    def test_rules_only_fails(self):
        # 每份 use case 至少動到一個實體
        self.model()
        rel = self.use_case("- 動到的實體與規則：R-001、AIDE-R-002\n")
        out = self.assertFailsWith("已確認的 use case 動到的實體一行只有規則編號：{}:5（至少列一個實體".format(rel))
        self.assertNotIn("不在領域模型", out)

    def test_rule_like_but_not_rule_is_entity(self):
        self.model()
        self.use_case("- 動到的實體與規則：R-、r-001\n")
        out = self.assertFailsWith("的「R-」", "的「r-001」")
        self.assertEqual(out.count("不在領域模型"), 2, out)

    def test_line_inside_fence_ignored(self):
        self.model()
        self.use_case("```\n動到的實體與規則：帳號\n```\n")
        self.assertFailsWith("缺動到的實體一行：")

    def test_line_in_section_counts(self):
        self.model()
        self.write(self.DIR + "XX-UC01-一.md", self.HEAD + self.TAIL + "\n動到的實體與規則：帳號\n")
        self.assertPasses()

    def test_model_heading_inside_fence_ignored(self):
        self.write(self.MODEL, "# 模型\n\n```\n## 帳號\n```\n")
        rel = self.use_case("- 動到的實體與規則：帳號\n")
        self.assertFailsWith("{}:5 的「帳號」（docs/product/domain-model.md 有：沒有任何 ## 標題）".format(rel))

    def test_h3_in_model_not_entity(self):
        self.write(self.MODEL, "# 模型\n\n## 帳號\n\n### 狀態\n")
        self.use_case("- 動到的實體與規則：狀態\n")
        self.assertFailsWith("的「狀態」")

    def test_no_confirmed_use_case_no_model_needed(self):
        self.fixture("XX-UC04-未確認缺實體一行.md")
        self.assertFalse(os.path.exists(os.path.join(self.root, self.MODEL)))
        self.assertPasses()

    def test_each_file_reported(self):
        self.model()
        a = self.fixture("XX-UC01-已確認缺實體一行.md")
        b = self.fixture("XX-UC02-已確認引用模型沒有的實體.md")
        self.fixture("XX-UC03-已確認實體都在模型.md")
        out = self.assertFailsWith(a, b)
        self.assertNotIn("XX-UC03", out)

    def test_other_names_not_checked(self):
        self.write(self.DIR + "README.md", self.HEAD + self.TAIL)
        self.write(self.DIR + "BE-UC03.md", self.HEAD + self.TAIL)
        self.assertPasses()


class UseCaseStatusValueTest(SkeletonTestCase):
    """「確認狀態：」的值只能是「已確認」或「未確認」或「待確認」開頭，其他寫法會繞過已確認的檢查。"""

    DIR = "docs/product/use-cases/"
    GOAL = "- 目標層級：使用者目標（做完）\n"

    def use_case(self, status, name="XX-UC01-一.md"):
        self.write(self.DIR + name, "# 一\n\n" + self.GOAL + status + "\n\n## 主流程\n\n1. 做事（不會失敗：測試範例）\n")
        return self.DIR + name

    def test_other_values_fail(self):
        for value in ("內容已確認（2026-12-09 使用者「好」）", "由協調依 feature 檔寫成", "確認中", "部分已確認", ""):
            with self.subTest(value=value):
                rel = self.use_case("- 確認狀態：" + value)
                self.assertFailsWith(
                    "確認狀態要寫「已確認」或「未確認」或「待確認」開頭：{}:4（寫的是「{}」）".format(rel, value)
                )

    def test_allowed_values_pass(self):
        for value in ("未確認", "未確認（使用者還沒看）", "待確認（變更：第 2 步改寫）", "已確認（2026-12-10 使用者「可以」）"):
            with self.subTest(value=value):
                self.use_case("確認狀態: " + value)
                self.write("docs/product/domain-model.md", ACCOUNT_MODEL)
                if value.startswith("已確認"):
                    self.write(self.DIR + "XX-UC01-一.md", "# 一\n\n" + self.GOAL + "確認狀態：" + value
                               + "\n- 動到的實體與規則：帳號\n\n## 測試資料\n\n- 帳號一個\n")
                self.assertEqual(self.assertPasses(), "")

    def test_long_value_truncated(self):
        value = "內容已確認" + "很長" * 30
        self.use_case("確認狀態：" + value)
        out = self.assertFailsWith("（寫的是「{}…」）".format(value[:30]))
        self.assertNotIn(value, out)

    def test_no_status_line_fails(self):
        rel = self.use_case("")
        self.assertFailsWith(
            "缺確認狀態：{}（code fence 外加一行「- 確認狀態：未確認」，值用「已確認」或「未確認」或「待確認」開頭）".format(rel)
        )

    def test_only_first_line_counts(self):
        # 第一行決定，後面的確認狀態行不查（同已確認檢查的認法）
        self.use_case("- 確認狀態：未確認\n確認狀態：內容已確認")
        self.assertPasses()

    def test_line_inside_fence_ignored(self):
        rel = self.use_case("```\n確認狀態：內容已確認\n```")
        out = self.assertFailsWith("缺確認狀態：{}".format(rel))
        self.assertNotIn("寫的是", out)

    def test_each_file_reported(self):
        a = self.use_case("確認狀態：內容已確認", "XX-UC01-一.md")
        b = self.use_case("確認狀態：確認中", "XX-UC02-二.md")
        self.use_case("確認狀態：未確認", "XX-UC03-三.md")
        out = self.assertFailsWith(a, b)
        self.assertNotIn("XX-UC03", out)

    def test_other_names_not_checked(self):
        self.write(self.DIR + "README.md", "確認狀態：內容已確認\n")
        self.write(self.DIR + "BE-UC03.md", "確認狀態：內容已確認\n")
        self.assertPasses()


if __name__ == "__main__":
    unittest.main()
