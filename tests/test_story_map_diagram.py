import contextlib
import io
import os
import re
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

| 編號 | 模組 | 功能 | 說明 | 活動 | 版本 | 優先 | 對應 use case |
|---|---|---|---|---|---|---|---|
| AC-F10 | 帳號 | 匯出帳號 | 說明 | 管理帳號 | 第二版，2026-12-01 提前做（某人「好」） | P1 | [AC-UC10](use-cases/AC-UC10-匯出帳號.md) |
| AC-F09 | 帳號 | 登入 | 說明 | 登入 | 第一版（已上線） | P0 | [AC-UC09](use-cases/AC-UC09-登入後台.md) |
| AC-F11 | 帳號 | 刪除帳號 | 說明 | 管理帳號 | 第三版 | P2 | 未展開 |
| AC-F12 | 帳號 | 停用帳號 | 說明 | 管理帳號 | 未經版本線，2026-12-01 補登 | 未定 | [AC-UC12](use-cases/AC-UC12-停用帳號.md) |
| QA-F01 | 問答 | 與 LLM 問答 | 說明 | 問答 | 第一版 | P0 | [QA-UC01](use-cases/QA-UC01-與LLM問答.md) |
| AC-F02 | 帳號 | 建立帳號 | 說明 | 管理帳號 | 第一版 | P0 | [AC-UC02](use-cases/AC-UC02-建立帳號.md) |

### 管理員的地圖

| 管理員 | 問答 | 登入 | 管理帳號 |
|---|---|---|---|
| 第一版 | QA-F01 | AC-F09 | AC-F02 |
| 第二版 | | | AC-F10、AC-F12、AC-F11 |

## 後面
"""

UC02 = """\
# AC-UC02 管理員建立帳號

- 前置條件：管理員已登入
- 完成後狀態：新帳號能登入

## 主流程

1. 管理員開啟建立帳號
2. 管理員填帳號 <名稱> 與密碼
3. 管理員送出
4. 系統建立帳號

## 例外流程

- 4a. 帳號名稱已存在 → 不建立，提示「帳號 X 已經存在」
- 2a. 兩次密碼不同 → 不能送出
- 2b. email 不是公司網域（例 "a@b.com"）→ 提示 <換一個>

## 業務規則

- BR1：帳號名稱不可重複
"""

USE_CASE_FILES = {
    "AC-UC02-建立帳號.md": UC02,
    # 沒有主流程段：略過
    "AC-UC09-登入後台.md": "# AC-UC09 登入後台\n\n## 測試案例\n\n- TC1\n",
    "AC-UC10-匯出帳號.md": "# uc\n",
    "AC-UC12-停用帳號.md": "# uc\n",
    "QA-UC01-與LLM問答.md": "# uc\n",
}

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

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")
SM = "docs/product/story-map.md"
SVG = "docs/product/story-map.svg"
UC02_REL = "docs/product/use-cases/AC-UC02-建立帳號.md"
BLOCK = (
    "<!-- story-map-diagram：自動產生，不要手改。更新：STORY_MAP_DIAGRAM_WRITE=1 pre-commit run story-map-diagram --all-files -->\n"
    "![故事地圖](story-map.svg)\n"
    "<!-- /story-map-diagram -->"
)

FLOW = """\
flowchart TD
  S(["<b>AC-UC02 建立帳號</b><br/>前置：管理員已登入"])
  s1["1 管理員開啟建立帳號"]
  s2["2 管理員填帳號 #lt;名稱#gt; 與密碼"]
  s3["3 管理員送出"]
  s4["4 系統建立帳號"]
  E(["完成：新帳號能登入"])
  d2a{"兩次密碼不同？"}
  x2a["2a 不能送出"]
  d2b{"email 不是公司網域（例 #quot;a@b.com#quot;）？"}
  x2b["2b 提示 #lt;換一個#gt;"]
  d4a{"帳號名稱已存在？"}
  x4a["4a 不建立，提示「帳號 X 已經存在」"]
  S --> s1
  s1 --> s2
  s2 --> d2a
  d2a -->|是| x2a
  d2a -->|否| d2b
  d2b -->|是| x2b
  d2b -->|否| s3
  s3 --> s4
  s4 --> d4a
  d4a -->|是| x4a
  d4a -->|否| E
  classDef main stroke:#000,stroke-width:2px
  classDef ex fill:#f2f2f2,stroke:#737373
  class s1,s2,s3,s4 main
  class x2a,x2b,x4a ex
```

圖例：粗黑框是主流程的步驟；菱形是例外的條件，「是」走到灰框，「否」往下接下一個條件或下一步；灰框是例外的處理，前面是例外編號
<!-- /story-map-diagram -->

## 主流程
"""


def edges(flow):
    """flowchart 裡的邊：{(起點, 標籤, 終點)}。"""
    out = set()
    for line in flow.split("\n"):
        m = re.fullmatch(r"\s*(\w+) -->(?:\|(.+?)\|)? (\w+)", line)
        if m:
            out.add(m.groups())
    return out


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


def card(svg, head):
    """回傳某張卡片的 (框, 第一行, 第二行) 三行。"""
    lines = svg.split("\n")
    for i, line in enumerate(lines):
        if line.startswith("<text") and ">{}</text>".format(head) in line:
            return lines[i - 1], line, lines[i + 1]
    raise AssertionError("找不到卡片 {}：\n{}".format(head, svg))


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
        self.write(SM, STORY_MAP)
        for name, text in USE_CASE_FILES.items():
            self.write("docs/product/use-cases/" + name, text)
        for rel, text in FEATURES.items():
            self.write(rel, text)
        git(self.root, "add", "-A")

    def write(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def read(self, rel=SM):
        with open(os.path.join(self.root, rel), encoding="utf-8") as f:
            return f.read()

    def svg(self):
        self.assertEqual(run(self.root, "--write")[0], 0)
        return self.read(SVG)

    # ---------- 解析 ----------

    def test_no_story_map_passes(self):
        os.remove(os.path.join(self.root, SM))
        self.assertEqual(run(self.root), (0, ""))

    def test_parse_features_table(self):
        features = story_map_diagram.parse_features(STORY_MAP.split("\n"))
        self.assertEqual(len(features), 6)
        self.assertEqual(
            features["AC-F10"],
            ("匯出帳號", "第二版，2026-12-01 提前做（某人「好」）", ["AC-UC10"]),
        )
        self.assertEqual(features["AC-F11"][2], [])

    def test_parse_role_map_keeps_header_order(self):
        role, activities, grid = story_map_diagram.parse_role_map(STORY_MAP.split("\n"))
        self.assertEqual(role, "管理員")
        self.assertEqual(activities, ["問答", "登入", "管理帳號"])
        self.assertEqual(grid[1], ("第二版", [[], [], ["AC-F10", "AC-F12", "AC-F11"]]))

    def test_first_word_of_version(self):
        self.assertEqual(story_map_diagram.first_word("第二版，2026-12-01 提前做"), "第二版")
        self.assertEqual(story_map_diagram.first_word("第一版（已上線）"), "第一版")
        self.assertEqual(story_map_diagram.first_word("第三版"), "第三版")

    def test_missing_feature_table_fails(self):
        self.write(SM, "# 標題\n\n| 編號 | 模組 |\n|---|---|\n")
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("找不到功能表", out)

    def test_missing_role_map_fails(self):
        self.write(SM, STORY_MAP.replace("### 管理員的地圖", "### 地圖"))
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("找不到「<角色>的地圖」表", out)

    def test_unknown_feature_in_map_fails(self):
        self.write(SM, STORY_MAP.replace("| 第一版 | QA-F01 |", "| 第一版 | QA-F09 |"))
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("寫了 QA-F09，功能表沒有這個編號", out)

    # ---------- 反向：功能表的功能，角色地圖要列 ----------

    def fixture(self, name):
        path = os.path.join(FIXTURES, "role-map-missing-feature", name)
        with open(path, encoding="utf-8") as f:
            self.write(SM, f.read())
        return run(self.root, "--write")

    def test_fixture_cell_missing_fails(self):
        code, out = self.fixture("對應格沒列.md")
        self.assertEqual(code, 1, out)
        self.assertIn(
            "XX-F03（活動「管理平台」、版本「第一版」）角色地圖沒列：加進「平台管理者的地圖」第一版列「管理平台」格"
            "或「PM的地圖」第一版列「管理平台」格", out)
        self.assertNotIn("XX-F01", out)
        self.assertNotIn("XX-F02", out)

    def test_fixture_listed_in_second_map_passes(self):
        code, out = self.fixture("列在第二張角色地圖.md")
        self.assertEqual(code, 0, out)
        self.assertNotIn("沒列", out)

    def test_fixture_listed_in_other_version_row_fails(self):
        code, out = self.fixture("列在同活動別的版本列.md")
        self.assertEqual(code, 1, out)
        self.assertIn("XX-F03（活動「管理平台」、版本「第一版」）角色地圖沒列", out)

    def test_fixture_unknown_feature_in_second_map_fails(self):
        code, out = self.fixture("第二張地圖寫了功能表沒有的編號.md")
        self.assertEqual(code, 1, out)
        self.assertIn("「PM的地圖」寫了 XX-F09，功能表沒有這個編號", out)

    def test_no_version_row_any_row_in_column_passes(self):
        # AC-F11 第三版、AC-F12 未經版本線：地圖沒有這兩列，列在「管理帳號」欄的第二版列就算
        self.assertEqual(run(self.root, "--write")[0], 0)

    def test_no_version_row_and_not_in_column_fails(self):
        self.write(SM, STORY_MAP.replace("AC-F10、AC-F12、AC-F11", "AC-F10、AC-F12"))
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("AC-F11（活動「管理帳號」、版本「第三版」）角色地圖沒列：沒有「第三版」列，"
                      "加進「管理員的地圖」「管理帳號」欄任一列", out)

    def test_activity_not_in_any_map_fails(self):
        self.write(SM, STORY_MAP.replace("| 刪除帳號 | 說明 | 管理帳號 |", "| 刪除帳號 | 說明 | 清理帳號 |"))
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("AC-F11（活動「清理帳號」、版本「第三版」）的活動不在任何角色地圖的表頭", out)

    def test_empty_activity_fails(self):
        self.write(SM, STORY_MAP.replace("| 刪除帳號 | 說明 | 管理帳號 |", "| 刪除帳號 | 說明 |  |"))
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("功能表的 AC-F11 活動欄空白", out)

    def test_no_activity_column_fails(self):
        self.write(SM, STORY_MAP.replace("| 活動 |", "| 活 動 |"))
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("功能表沒有「活動」欄", out)

    def test_second_map_checked_but_not_drawn(self):
        svg = self.svg()
        second = "\n### 客服的地圖\n\n| 客服 | 問答 |\n|---|---|\n| 第一版 | QA-F01 |\n"
        self.write(SM, self.read().replace("\n## 後面", second + "\n## 後面"))
        self.assertEqual(run(self.root), (0, ""))
        self.assertEqual(self.read(SVG), svg)

    # ---------- 第一層：SVG ----------

    def test_columns_follow_map_header(self):
        svg = self.svg()
        headers = re.findall(r'fill="#fff" text-anchor="middle"[^>]*>([^<]+)</text>', svg)
        self.assertEqual(headers, ["問答", "登入", "管理帳號"])

    def test_header_width_follows_most_cards(self):
        svg = self.svg()
        # 管理帳號第二版三張卡：3×230 + 2×14
        self.assertRegex(svg, r'<rect x="\d+" y="42" width="718" height="40" fill="#000"/>')
        self.assertEqual(len(re.findall(r'y="42" width="230" height="40"', svg)), 2)

    def test_card_styles_by_version(self):
        svg = self.svg()
        rect, _, second = card(svg, "AC-UC09 登入後台")
        self.assertIn('stroke="#000" stroke-width="2"', rect)
        self.assertIn(">3 個場景</text>", second)
        rect, _, second = card(svg, "AC-UC10 匯出帳號")
        self.assertIn('stroke="#000" stroke-width="1"/>', rect)
        self.assertIn(">2 個場景</text>", second)

    def test_unset_version_card(self):
        rect, _, second = card(self.svg(), "AC-UC12 停用帳號")
        self.assertIn('stroke="#000" stroke-width="1" stroke-dasharray="7 4"', rect)
        self.assertIn(">0 個場景（版本未定）</text>", second)

    def test_not_expanded_card(self):
        rect, head, second = card(self.svg(), "刪除帳號")
        self.assertIn('stroke="#999" stroke-width="1" stroke-dasharray="3 3"', rect)
        self.assertIn('fill="#777"', head)
        self.assertIn(">未展開</text>", second)

    def test_cards_in_cell_follow_map_order(self):
        svg = self.svg()
        xs = [int(re.search(r'x="(\d+)"', card(svg, h)[0]).group(1))
              for h in ("AC-UC10 匯出帳號", "AC-UC12 停用帳號", "刪除帳號")]
        self.assertEqual(xs, sorted(xs))
        self.assertEqual(xs[1] - xs[0], 230 + 14)

    def test_scope_line_between_first_and_second_row(self):
        svg = self.svg()
        self.assertIn('<line x1="20" y1="175" ', svg)
        self.assertIn(">第一版範圍線</text>", svg)

    def test_numeric_order_not_string_order(self):
        features = {"X-F01": ("f", "第一版", ["X-UC10", "X-UC9", "X-UC02"])}
        cards = story_map_diagram.build_cards(["X-F01"], features, [], {})
        self.assertEqual([h.split()[0] for h, _, _ in cards], ["X-UC02", "X-UC9", "X-UC10"])

    def test_long_text_is_compressed_not_cut(self):
        line = story_map_diagram.svg_text(0, 0, "AC-UC04 停用啟用帳號與重設密碼而且更長", 14, max_width=206)
        self.assertIn('textLength="206" lengthAdjust="spacingAndGlyphs"', line)
        self.assertIn(">AC-UC04 停用啟用帳號與重設密碼而且更長<", line)

    # ---------- 第二層：use case 流程圖 ----------

    def test_flow_block_before_main_flow(self):
        run(self.root, "--write")
        text = self.read(UC02_REL)
        self.assertIn("- 完成後狀態：新帳號能登入\n\n<!-- story-map-diagram：", text)
        self.assertIn(FLOW, text)
        # 同一步兩個例外依字母串菱形，沒有例外的步直接接下一步；少一條或接錯都會紅
        self.assertEqual(edges(text), {
            ("S", None, "s1"), ("s1", None, "s2"),
            ("s2", None, "d2a"), ("d2a", "是", "x2a"), ("d2a", "否", "d2b"),
            ("d2b", "是", "x2b"), ("d2b", "否", "s3"),
            ("s3", None, "s4"),
            ("s4", None, "d4a"), ("d4a", "是", "x4a"), ("d4a", "否", "E"),
        })
        # 沒有主流程段的 use case 不動
        self.assertEqual(self.read("docs/product/use-cases/AC-UC09-登入後台.md"), USE_CASE_FILES["AC-UC09-登入後台.md"])

    def test_exception_step_not_found_fails(self):
        self.write(UC02_REL, UC02.replace("- 2a. 兩次", "- 7a. 兩次"))
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("的例外 7a 對不到主流程步驟 7", out)

    def test_duplicate_exception_fails(self):
        self.write(UC02_REL, UC02.replace("- 2a. 兩次", "- 4a. 兩次"))
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("例外流程編號重複", out)

    def test_escape(self):
        self.assertEqual(story_map_diagram.escape('a "b" <c> & `d`'), "a #quot;b#quot; #lt;c#gt; #amp; 'd'")
        self.assertEqual(story_map_diagram.escape(""), "（空）")

    def test_question_mark_not_doubled(self):
        self.assertEqual(story_map_diagram.question("帳號已存在"), "帳號已存在？")
        self.assertEqual(story_map_diagram.question("帳號已存在？"), "帳號已存在？")
        self.assertEqual(story_map_diagram.question("exists?"), "exists?")

    # ---------- check 與 write ----------

    def test_check_red_then_write_then_green(self):
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("{} 不存在".format(SVG), out)
        self.assertIn("{} 跟故事地圖與 use case 算出來的不同".format(SM), out)
        self.assertIn("{} 跟故事地圖與 use case 算出來的不同".format(UC02_REL), out)
        self.assertNotIn("AC-UC09", out)
        self.assertIn("更新：STORY_MAP_DIAGRAM_WRITE=1 pre-commit run story-map-diagram --all-files", out)

        code, out = run(self.root, "--write")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.read().startswith(
            "# 示範後台：全貌與故事地圖\n\n範圍：示範用。\n第二行還是第一段。\n\n" + BLOCK + "\n\n## 故事地圖"
        ))
        self.assertEqual(run(self.root), (0, ""))
        # 再寫一次不重複插入
        self.assertEqual(run(self.root, "--write"), (0, ""))
        self.assertEqual(self.read().count("<!-- /story-map-diagram -->"), 1)
        self.assertEqual(self.read(UC02_REL).count("<!-- /story-map-diagram -->"), 1)

    def test_write_via_env(self):
        os.environ[story_map_diagram.WRITE_ENV] = "1"
        self.assertEqual(run(self.root)[0], 0)
        os.environ.pop(story_map_diagram.WRITE_ENV)
        self.assertEqual(run(self.root), (0, ""))

    def test_hand_edited_svg_fails_then_rewrite_passes(self):
        good = self.svg()
        self.write(SVG, good.replace(">3 個場景<", ">4 個場景<"))
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("{} 跟故事地圖與 use case 算出來的不同".format(SVG), out)
        self.write(SVG, good)
        self.assertEqual(run(self.root), (0, ""))

    def test_hand_edited_flow_fails(self):
        run(self.root, "--write")
        self.write(UC02_REL, self.read(UC02_REL).replace("d2a -->|否| d2b", "d2a -->|否| s3"))
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn(UC02_REL, out)

    def test_editing_main_flow_turns_block_stale(self):
        run(self.root, "--write")
        self.write(UC02_REL, self.read(UC02_REL).replace("3. 管理員送出", "3. 管理員按送出"))
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn(UC02_REL, out)

    def test_new_scenario_turns_svg_stale(self):
        run(self.root, "--write")
        self.write("b/export.feature", FEATURES["b/export.feature"].replace("@slow", "@slow @AC-UC02"))
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn(SVG, out)

    def test_untracked_feature_not_counted(self):
        run(self.root, "--write")
        self.write("d/new.feature", "@AC-UC02\nFeature: x\n  Scenario: y\n    Given z\n")
        self.assertEqual(run(self.root), (0, ""))

    def test_bom_and_crlf_kept(self):
        self.write(SM, "﻿" + STORY_MAP)
        path = os.path.join(self.root, UC02_REL)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(UC02.replace("\n", "\r\n"))
        self.assertEqual(run(self.root, "--write")[0], 0)
        self.assertTrue(self.read().startswith("﻿# 示範後台"))
        self.assertIn("第二行還是第一段。\n\n" + BLOCK + "\n\n## 故事地圖", self.read())
        with open(path, "rb") as f:
            data = f.read()
        self.assertEqual(data.count(b"\n"), data.count(b"\r\n"))
        self.assertIn(FLOW.replace("\n", "\r\n").encode("utf-8"), data)
        self.assertEqual(run(self.root), (0, ""))

    def test_unterminated_block_fails(self):
        self.write(SM, STORY_MAP + "\n<!-- story-map-diagram 壞掉\n")
        code, out = run(self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("沒有結尾", out)


if __name__ == "__main__":
    unittest.main()
