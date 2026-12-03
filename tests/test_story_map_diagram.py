import contextlib
import io
import os
import subprocess
import tempfile
import unittest
from unittest import mock

from checks import project_skeleton, story_map_diagram

GIT_ENV = dict(
    {k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
    GIT_AUTHOR_NAME="test",
    GIT_AUTHOR_EMAIL="test@example.invalid",
    GIT_COMMITTER_NAME="test",
    GIT_COMMITTER_EMAIL="test@example.invalid",
)

STORY_MAP = """\
# 示範後台：全貌與故事地圖

範圍：示範用。
第二行還是第一段。

## 故事地圖

| 角色 | 說明 |
|---|---|
| 管理員 | 不是功能表 |

### 功能清單

| 編號 | 模組 | 功能 | 說明 | 版本 | 優先 | 對應 use case |
|---|---|---|---|---|---|---|
| AC-F10 | 帳號 | 匯出帳號 | 說明 | 第二版，2026-12-01 提前做（某人「好」） | P1 | [AC-UC10](use-cases/AC-UC10-匯出帳號.md) |
| AC-F09 | 帳號 | 登入 | 說明 | 第一版（已上線） | P0 | [AC-UC09](use-cases/AC-UC09-登入後台.md) |
| AC-F11 | 帳號 | 刪除帳號 | 說明 | 第三版 | P2 | 未展開 |
| QA-F01 | 問答 | 與 LLM 問答 | 說明 | 第一版 | P0 | [QA-UC01](use-cases/QA-UC01-與LLM問答.md) |
| AC-F02 | 帳號 | 建立帳號 | 說明 | 第一版 | P0 | [AC-UC02](use-cases/AC-UC02-建立帳號.md) |

## 後面
"""

FEATURES = {
    "a/login.feature": """\
@AC-UC09
功能: 登入

  場景: 成功
    假設 ...

  規則: 鎖定
    場景: 錯三次
      假設 ...

  @AC-UC10
  場景大綱: 匯出也算登入
    假設 <x>

    例子:
      | x |
      | 1 |
      | 2 |
""",
    "b/export.feature": """\
Feature: 匯出

  @AC-UC10 @slow
  Scenario: 匯出 CSV
    Given ...

  Scenario: 沒標
    Given ...
""",
    "c/qa.feature": """\
@wip
Feature: 問答

  @QA-UC01
  Rule: 問答規則
    Scenario: 一
      Given ...
    Example: 二
      Given 一段文字
        \"\"\"
        @AC-UC02
        Scenario: doc string 裡的不算
        \"\"\"
""",
}

USE_CASES = (
    "AC-UC02-建立帳號.md",
    "AC-UC09-登入後台.md",
    "AC-UC10-匯出帳號.md",
    "QA-UC01-與LLM問答.md",
)

EXPECTED = """\
<!-- story-map-diagram：自動產生，不要手改。更新：STORY_MAP_DIAGRAM_WRITE=1 pre-commit run story-map-diagram --all-files -->
```mermaid
---
config:
  layout: tidy-tree
---
mindmap
  root(("示範後台"))
    m1["帳號"]
      n1["AC-UC02 建立帳號（第一版，0 個場景）"]
      n2["AC-UC09 登入後台（第一版，3 個場景）"]
      n3["AC-UC10 匯出帳號（第二版，2 個場景）"]
      n4["刪除帳號（第三版，未展開）"]
    m2["問答"]
      n5["QA-UC01 與LLM問答（第一版，2 個場景）"]
```
<!-- /story-map-diagram -->"""


def git(cwd, *args):
    return subprocess.run(
        ["git", "-c", "commit.gpgsign=false", *args],
        cwd=cwd, check=True, env=GIT_ENV, capture_output=True, text=True,
    ).stdout


def run(root, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = story_map_diagram.main(["--root", root, *args])
    return code, out.getvalue()


class StoryMapDiagramTest(unittest.TestCase):
    def setUp(self):
        # 在 git hook 裡跑測試時環境帶著上層 repo 的 GIT_DIR 等，被測程式會讀到上層的 index
        patcher = mock.patch.dict(os.environ)
        patcher.start()
        self.addCleanup(patcher.stop)
        for k in project_skeleton.REPO_ENV + (story_map_diagram.WRITE_ENV,):
            os.environ.pop(k, None)
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = self._tmp.name
        git(self.root, "init", "-q")
        self.write("docs/product/story-map.md", STORY_MAP)
        for name in USE_CASES:
            self.write("docs/product/use-cases/" + name, "# uc\n")
        for rel, text in FEATURES.items():
            self.write(rel, text)
        git(self.root, "add", "-A")

    def write(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def read(self):
        with open(os.path.join(self.root, "docs/product/story-map.md"), encoding="utf-8") as f:
            return f.read()

    def test_no_story_map_passes(self):
        os.remove(os.path.join(self.root, "docs/product/story-map.md"))
        self.assertEqual(run(self.root), (0, ""))

    def test_parse_features_table(self):
        features = story_map_diagram.parse_features(STORY_MAP.split("\n"))
        self.assertEqual(len(features), 5)
        self.assertEqual(
            features[0],
            ("帳號", "匯出帳號", "第二版，2026-12-01 提前做（某人「好」）", ["AC-UC10"]),
        )
        self.assertEqual(features[2][3], [])

    def test_first_word_of_version(self):
        self.assertEqual(story_map_diagram.first_word("第二版，2026-12-01 提前做"), "第二版")
        self.assertEqual(story_map_diagram.first_word("第一版（已上線）"), "第一版")
        self.assertEqual(story_map_diagram.first_word("第三版"), "第三版")

    def test_missing_table_fails(self):
        self.write("docs/product/story-map.md", "# 標題\n\n| 編號 | 模組 |\n|---|---|\n")
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("找不到功能表", out)

    def test_missing_block_fails_with_command(self):
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("沒有圖區塊", out)
        self.assertIn("更新：STORY_MAP_DIAGRAM_WRITE=1 pre-commit run story-map-diagram --all-files", out)
        self.assertIn(EXPECTED, out)

    def test_write_then_check_passes(self):
        code, out = run(self.root, "--write")
        self.assertEqual(code, 0, out)
        text = self.read()
        # 排序照編號數字：UC02、UC09、UC10；未展開的排在模組最後
        self.assertIn(EXPECTED, text)
        # 區塊在 H1 之後第一段之後
        self.assertTrue(text.startswith(
            "# 示範後台：全貌與故事地圖\n\n範圍：示範用。\n第二行還是第一段。\n\n" + EXPECTED + "\n\n## 故事地圖"
        ), text[:400])
        self.assertEqual(run(self.root), (0, ""))
        # 再寫一次不重複插入
        self.assertEqual(run(self.root, "--write"), (0, ""))
        self.assertEqual(self.read().count("<!-- /story-map-diagram -->"), 1)

    def test_write_via_env(self):
        os.environ[story_map_diagram.WRITE_ENV] = "1"
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        self.assertIn(EXPECTED, self.read())

    def test_hand_edited_block_fails_then_rewrite_passes(self):
        run(self.root, "--write")
        good = self.read()
        self.write("docs/product/story-map.md", good.replace("3 個場景", "4 個場景"))
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("跟功能表算出來的不同", out)
        self.write("docs/product/story-map.md", good)
        self.assertEqual(run(self.root), (0, ""))

    def test_new_scenario_turns_block_stale(self):
        run(self.root, "--write")
        self.write("b/export.feature", FEATURES["b/export.feature"].replace("@slow", "@slow @AC-UC02"))
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("AC-UC02 建立帳號（第一版，1 個場景）", out)

    def test_untracked_feature_not_counted(self):
        run(self.root, "--write")
        self.write("d/new.feature", "@AC-UC02\nFeature: x\n  Scenario: y\n    Given z\n")
        self.assertEqual(run(self.root), (0, ""))

    def test_numeric_order_not_string_order(self):
        tree = story_map_diagram.build_tree(
            "t",
            [("m", "f", "v", ["X-UC10"]), ("m", "f", "v", ["X-UC9"]), ("m", "f", "v", ["X-UC02"])],
            [], {},
        )[1]
        self.assertEqual([t.split()[0] for t in tree[0][1]], ["X-UC02", "X-UC9", "X-UC10"])

    def test_quote_escapes_double_quote(self):
        self.assertEqual(story_map_diagram.quote('a "b" (c): d'), '["a #quot;b#quot; (c): d"]')

    def test_block_without_tidy_tree_layout_fails(self):
        # 版面設定少了也算過期：放射狀版面看不出順序
        run(self.root, "--write")
        self.write("docs/product/story-map.md", self.read().replace("---\nconfig:\n  layout: tidy-tree\n---\n", ""))
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("layout: tidy-tree", out)

    def test_quote_empty_and_backtick(self):
        self.assertEqual(story_map_diagram.quote(""), '["（空）"]')
        self.assertEqual(story_map_diagram.quote("`x`"), "[\"'x'\"]")

    def test_duplicate_code_keeps_first_row(self):
        tree = story_map_diagram.build_tree(
            "t",
            [("m", "f", "第一版", ["X-UC01"]), ("m", "f", "第二版", ["X-UC01"])],
            [], {},
        )[1]
        self.assertEqual(tree[0][1], ["X-UC01 f（第一版，0 個場景）"])

    def test_bom_kept_and_block_after_first_paragraph(self):
        self.write("docs/product/story-map.md", "﻿" + STORY_MAP)
        self.assertEqual(run(self.root, "--write")[0], 0)
        with open(os.path.join(self.root, "docs/product/story-map.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertTrue(text.startswith("﻿# 示範後台"), text[:40])
        self.assertIn("第二行還是第一段。\n\n" + EXPECTED + "\n\n## 故事地圖", text)
        self.assertEqual(run(self.root), (0, ""))

    def test_crlf_kept(self):
        path = os.path.join(self.root, "docs/product/story-map.md")
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(STORY_MAP.replace("\n", "\r\n"))
        self.assertEqual(run(self.root, "--write")[0], 0)
        with open(path, "rb") as f:
            data = f.read()
        self.assertEqual(data.count(b"\n"), data.count(b"\r\n"))
        self.assertIn(EXPECTED.replace("\n", "\r\n").encode("utf-8"), data)
        self.assertEqual(run(self.root), (0, ""))

    def test_unterminated_block_fails(self):
        self.write("docs/product/story-map.md", STORY_MAP + "\n<!-- story-map-diagram 壞掉\n")
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("沒有結尾", out)


if __name__ == "__main__":
    unittest.main()
