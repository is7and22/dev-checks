import contextlib
import io
import os
import tempfile
import unittest

from checks import ticket_format

LANDING_FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "ticket-landing")

COMPLETE = """# 某張單

實際路徑：不適用（沒有使用者畫面）
寫入端：不適用（沒有資料）
驗收分派：執行者自驗
手冊：不適用（沒有使用者手冊）

## 最容易漏的地方

- 某件事
"""

# 範圍含後端、內文提到新欄位，缺「舊版 app 相容：」
BACKEND_NEW_FIELD = COMPLETE + """
範圍：後端加欄位
回應多一個新欄位
"""


def run(paths, root=None):
    out = io.StringIO()
    argv = (["--root", root] if root else []) + list(paths)
    with contextlib.redirect_stdout(out):
        code = ticket_format.main(argv)
    return code, out.getvalue()


def closed(body, status="closed"):
    return "---\ntype: ticket\nstatus: {}\n---\n".format(status) + COMPLETE + "\n" + body


class TicketFormatTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, name, text):
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def test_complete_ticket_passes(self):
        code, out = run([self.write("ok.md", COMPLETE)])
        self.assertEqual(code, 0, out)
        self.assertEqual(out, "")

    def test_each_label_is_required(self):
        # 三個標籤逐一拿掉，各自要紅並點名。程式裡拿掉任何一個標籤，這裡對應的子測試會紅
        for label in ("實際路徑：", "寫入端：", "驗收分派："):
            with self.subTest(label=label):
                text = "\n".join(
                    line for line in COMPLETE.splitlines() if not line.startswith(label)
                )
                path = self.write("missing.md", text)
                code, out = run([path])
                self.assertNotEqual(code, 0)
                self.assertIn("「{}」".format(label), out)
                self.assertIn(path, out)

    def test_missing_acceptance_dispatch_names_it(self):
        text = COMPLETE.replace("驗收分派：執行者自驗\n", "")
        code, out = run([self.write("no-dispatch.md", text)])
        self.assertEqual(code, 1)
        self.assertIn("缺 「驗收分派：」", out)
        self.assertNotIn("「實際路徑：」", out)
        self.assertNotIn("「寫入端：」", out)

    def test_halfwidth_colon_does_not_count(self):
        text = COMPLETE.replace("寫入端：", "寫入端:")
        code, out = run([self.write("halfwidth.md", text)])
        self.assertEqual(code, 1)
        self.assertIn("「寫入端：」", out)

    def test_label_must_start_the_line(self):
        text = COMPLETE.replace("驗收分派：執行者自驗", "要寫「驗收分派：」這行")
        code, out = run([self.write("inline.md", text)])
        self.assertEqual(code, 1)
        self.assertIn("「驗收分派：」", out)

    def test_label_without_value_does_not_count(self):
        text = COMPLETE.replace("實際路徑：不適用（沒有使用者畫面）", "實際路徑：  ")
        code, out = run([self.write("empty.md", text)])
        self.assertEqual(code, 1)
        self.assertIn("「實際路徑：」", out)

    def test_bom_on_first_line_is_ignored(self):
        text = "\ufeff實際路徑：無\n寫入端：無\n驗收分派：自驗\n手冊：無\n最容易漏：無\n"
        code, out = run([self.write("bom.md", text)])
        self.assertEqual(code, 0, out)

    def test_non_utf8_fails_with_message(self):
        path = os.path.join(self.dir, "big5.md")
        with open(path, "wb") as f:
            f.write("實際路徑：無".encode("big5"))
        code, out = run([path])
        self.assertEqual(code, 1)
        self.assertIn("不是 UTF-8", out)

    def test_chinese_filename(self):
        bad = self.write("2026-11-19-中文單.md", "# 只有標題\n")
        code, out = run([bad])
        self.assertEqual(code, 1)
        self.assertIn("2026-11-19-中文單.md", out)
        self.assertIn("「實際路徑：」、「寫入端：」、「驗收分派：」", out)

        good = self.write("2026-11-19-完整單.md", COMPLETE)
        self.assertEqual(run([good])[0], 0)

    def test_readme_is_skipped(self):
        code, out = run([self.write("README.md", "# 單子目錄\n")])
        self.assertEqual(code, 0, out)

    def test_reports_every_failing_file(self):
        a = self.write("a.md", "# a\n")
        b = self.write("b.md", COMPLETE)
        c = self.write("c.md", "# c\n")
        code, out = run([a, b, c])
        self.assertEqual(code, 1)
        self.assertIn(a, out)
        self.assertIn(c, out)
        self.assertNotIn(b + ":", out)

    # 以下是 2026-11-23 起的新三項

    def test_new_labels_are_required(self):
        # 程式裡拿掉「手冊：」或「最容易漏」的檢查，對應子測試會紅
        cases = {
            "手冊：": COMPLETE.replace("手冊：不適用（沒有使用者手冊）\n", ""),
            "最容易漏": COMPLETE.replace("## 最容易漏的地方\n", ""),
        }
        for label, text in cases.items():
            with self.subTest(label=label):
                path = self.write("2026-11-23-缺{}.md".format(label.rstrip("：")), text)
                code, out = run([path])
                self.assertEqual(code, 1)
                self.assertIn("缺 「{}」".format(label), out)
                self.assertIn(path, out)
                self.assertIn(ticket_format.NEW_REASONS[label], out)

    def test_manual_label_fixed_passes(self):
        text = COMPLETE.replace("手冊：不適用（沒有使用者手冊）\n", "")
        self.assertEqual(run([self.write("2026-11-23-a.md", text)])[0], 1)
        text += "手冊：不適用（沒有使用者手冊）\n"
        code, out = run([self.write("2026-11-23-a.md", text)])
        self.assertEqual(code, 0, out)

    def test_manual_halfwidth_colon_does_not_count(self):
        text = COMPLETE.replace("手冊：", "手冊:")
        code, out = run([self.write("2026-11-23-half.md", text)])
        self.assertEqual(code, 1)
        self.assertIn("「手冊：」", out)

    def test_manual_without_value_does_not_count(self):
        text = COMPLETE.replace("手冊：不適用（沒有使用者手冊）", "手冊：")
        code, out = run([self.write("2026-11-23-empty.md", text)])
        self.assertEqual(code, 1)
        self.assertIn("「手冊：」", out)

    def test_easy_to_miss_forms(self):
        base = COMPLETE.replace("## 最容易漏的地方\n", "")
        ok = ("## 最容易漏的地方", "# 最容易漏", "最容易漏：日期門檻", "  ### 最容易漏的", "## 最容易漏：寫反")
        for line in ok:
            with self.subTest(line=line):
                code, out = run([self.write("2026-11-23-ok.md", base + line + "\n")])
                self.assertEqual(code, 0, out)
        bad = ("最容易漏：", "## 最容易漏：  ", "最容易漏:日期", "要寫最容易漏的地方", "## 注意最容易漏")
        for line in bad:
            with self.subTest(line=line):
                code, out = run([self.write("2026-11-23-bad.md", base + line + "\n")])
                self.assertEqual(code, 1, line)
                self.assertIn("「最容易漏」", out)

    def test_old_app_required_for_backend_response_change(self):
        path = self.write("2026-11-23-後端.md", BACKEND_NEW_FIELD)
        code, out = run([path])
        self.assertEqual(code, 1)
        self.assertIn("缺 「舊版 app 相容：」", out)
        self.assertIn(ticket_format.NEW_REASONS["舊版 app 相容："], out)

        fixed = BACKEND_NEW_FIELD + "舊版 app 相容：舊 app 忽略多的欄位\n"
        code, out = run([self.write("2026-11-23-後端.md", fixed)])
        self.assertEqual(code, 0, out)

    def test_old_app_trigger_words(self):
        for word in ("OpenAPI", "回傳", "新欄位"):
            with self.subTest(word=word):
                text = COMPLETE + "範圍：backend\n改" + word + "\n"
                self.assertEqual(run([self.write("2026-11-23-w.md", text)])[0], 1)

    def test_old_app_backend_word_is_case_insensitive(self):
        text = BACKEND_NEW_FIELD.replace("範圍：後端加欄位", "範圍：Backend 加欄位")
        self.assertEqual(run([self.write("2026-11-23-c.md", text)])[0], 1)

    def test_old_app_scope_line_prefixes(self):
        # 引用、清單、標題記號後面的「範圍：」也算
        for prefix in ("> ", "- ", "* ", "### ", "> - ", "  >"):
            with self.subTest(prefix=prefix):
                text = BACKEND_NEW_FIELD.replace("範圍：後端加欄位", prefix + "範圍：後端加欄位")
                code, out = run([self.write("2026-11-23-p.md", text)])
                self.assertEqual(code, 1, out)
                self.assertIn("「舊版 app 相容：」", out)

    def test_old_app_scope_halfwidth_colon_does_not_count(self):
        text = BACKEND_NEW_FIELD.replace("範圍：後端加欄位", "> 範圍:後端加欄位")
        code, out = run([self.write("2026-11-23-h.md", text)])
        self.assertEqual(code, 0, out)

    def test_old_app_not_required_for_frontend_only(self):
        text = BACKEND_NEW_FIELD.replace("範圍：後端加欄位", "範圍：frontend")
        code, out = run([self.write("2026-11-23-前端.md", text)])
        self.assertEqual(code, 0, out)

    def test_old_app_backend_only_judged_on_scope_line(self):
        # 範圍只有前端，內文別處提到後端與新欄位：不要求
        text = BACKEND_NEW_FIELD.replace("範圍：後端加欄位", "範圍：frontend\n後端那邊已經有這個新欄位")
        code, out = run([self.write("2026-11-23-前端提後端.md", text)])
        self.assertEqual(code, 0, out)

    def test_old_app_not_required_without_response_words(self):
        text = COMPLETE + "範圍：後端改排程\n"
        code, out = run([self.write("2026-11-23-排程.md", text)])
        self.assertEqual(code, 0, out)

    def test_date_threshold(self):
        # 缺新三項的單：11-22 通過（舊單不被新規則弄紅），改名 11-23 就失敗
        text = BACKEND_NEW_FIELD.replace("手冊：不適用（沒有使用者手冊）\n", "").replace(
            "## 最容易漏的地方\n", ""
        )
        code, out = run([self.write("2026-11-22-舊單.md", text)])
        self.assertEqual(code, 0, out)

        code, out = run([self.write("2026-11-23-舊單.md", text)])
        self.assertEqual(code, 1)
        self.assertIn("「最容易漏」、「手冊：」、「舊版 app 相容：」", out)

        code, out = run([self.write("2026-12-01-新單.md", text)])
        self.assertEqual(code, 1)
        code, out = run([self.write("2025-12-31-舊單.md", text)])
        self.assertEqual(code, 0, out)

    def test_old_ticket_still_needs_original_labels(self):
        code, out = run([self.write("2026-11-22-缺.md", "# 只有標題\n")])
        self.assertEqual(code, 1)
        self.assertIn("缺 「實際路徑：」、「寫入端：」、「驗收分派：」\n", out)

    def test_undated_filename_uses_new_rules(self):
        text = COMPLETE.replace("手冊：不適用（沒有使用者手冊）\n", "")
        code, out = run([self.write("no-date.md", text)])
        self.assertEqual(code, 1)
        self.assertIn("「手冊：」", out)

    def test_date_in_directory_name_is_ignored(self):
        # 只看檔名，不看目錄
        text = COMPLETE.replace("手冊：不適用（沒有使用者手冊）\n", "")
        os.makedirs(os.path.join(self.dir, "2026-11-01-x"))
        code, out = run([self.write(os.path.join("2026-11-01-x", "單.md"), text)])
        self.assertEqual(code, 1)



class LandingFixtureTest(unittest.TestCase):
    """驗收 1：tests/fixtures/ticket-landing/ 的六份單。"""

    def run_fixture(self, name):
        path = os.path.join(LANDING_FIXTURES, "docs", "tasks", name)
        return run([path], root=LANDING_FIXTURES)

    def test_closed_without_landing_fails(self):
        code, out = self.run_fixture("2026-12-17-缺落點.md")
        self.assertEqual(code, 1)
        self.assertIn("結案的單缺「落點：」", out)
        self.assertIn("落點：無", out)

    def test_landing_none_passes(self):
        code, out = self.run_fixture("2026-12-17-落點無.md")
        self.assertEqual(code, 0, out)

    def test_landing_with_existing_path_and_not_placed_passes(self):
        code, out = self.run_fixture("2026-12-17-落點對.md")
        self.assertEqual(code, 0, out)

    def test_landing_path_missing_fails(self):
        code, out = self.run_fixture("2026-12-17-落點路徑不存在.md")
        self.assertEqual(code, 1)
        self.assertIn("落點的檔不存在：agent/tests/features/不存在.feature", out)

    def test_ticket_closed_before_threshold_passes(self):
        code, out = self.run_fixture("2026-12-16-舊單.md")
        self.assertEqual(code, 0, out)

    def test_not_closed_passes(self):
        code, out = self.run_fixture("2026-12-17-還沒結案.md")
        self.assertEqual(code, 0, out)


class LandingRulesTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = self._tmp.name
        os.makedirs(os.path.join(self.dir, "docs", "product"))
        with open(os.path.join(self.dir, "docs", "product", "規則.md"), "w", encoding="utf-8") as f:
            f.write("# 規則\n")
        os.makedirs(os.path.join(self.dir, "docs", "tasks"))

    def tearDown(self):
        self._tmp.cleanup()

    def check(self, text, name="2026-12-17-單.md"):
        path = os.path.join(self.dir, "docs", "tasks", name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return run([path], root=self.dir)

    def test_forms_that_pass(self):
        ok = {
            "一行": "落點：改名 → docs/product/規則.md#R-012\n",
            "清單": "落點：\n\n- 改名 → docs/product/規則.md\n- 顏色 → 不放：實作細節\n",
            "標題無": "## 落點：無\n",
            "標題下寫無": "## 落點\n\n無\n",
            "清單項前綴": "- 落點：無\n",
            "反引號": "落點：\n- 改名 → `docs/product/規則.md`#R-012\n",
            "連結": "落點：\n- 改名 → [規則](docs/product/規則.md#R-012)\n",
            "路徑後接括號說明": "落點：\n- 改名 → docs/product/規則.md（第 3 條）\n",
            "句子裡有箭頭": "落點：\n- 狀態 A → B 只往前推 → docs/product/規則.md#R-071\n",
            "落點後是進度行": "落點：無\n\n## 進度\n- 10:00 結案\n",
            "空行後的清單不算": "落點：改名 → docs/product/規則.md\n\n- 10:00 結案：不是落點\n",
            "code fence 裡的不算": "```\n落點：\n```\n落點：無\n",
            "無加句號": "落點：無。\n",
            "無加括號": "落點：無（這張沒有暫定）\n",
            "標題下清單無": "## 落點\n\n- 無\n",
            "路徑後接中文標點": "落點：\n- 改名 → docs/product/規則.md。\n- 改色 → docs/product/規則.md，第 2 條\n- 改字 → docs/product/規則.md、另一份\n",
            "子清單是說明": "落點：\n- 改名 → docs/product/規則.md\n  - 理由：使用者說的\n- 改色 → 不放：實作\n",
        }
        for label, body in ok.items():
            with self.subTest(label=label):
                code, out = self.check(closed(body))
                self.assertEqual(code, 0, out)

    def test_forms_that_fail(self):
        bad = {
            "空的": ("落點：\n", "沒有「→」"),
            "沒有箭頭": ("落點：改名寫進規則\n", "沒有「→」"),
            "不放沒理由": ("落點：\n- 顏色 → 不放：\n", "「不放：」沒寫理由"),
            "箭頭後空": ("落點：\n- 顏色 → \n", "箭頭後沒寫檔路徑"),
            "箭頭前空": ("落點：\n- → docs/product/規則.md\n", "箭頭前沒寫"),
            "路徑不存在": ("落點：\n- 改名 → docs/product/沒有.md#R-1\n", "落點的檔不存在：docs/product/沒有.md"),
            "半形冒號不算": ("落點:無\n", "結案的單缺「落點：」"),
            "只在 fence 裡": ("```\n落點：無\n```\n", "結案的單缺「落點：」"),
            "標題下空的": ("## 落點\n\n## 進度\n", "沒有「→」"),
            "句中提到不算": ("要寫「落點：無」\n", "結案的單缺「落點：」"),
            "無後面接別的話": ("落點：無法落地\n", "沒有「→」"),
            "絕對路徑": ("落點：\n- 改名 → /etc/hosts\n", "要相對 repo 根目錄、在 repo 裡：/etc/hosts"),
            "跑出 repo": ("落點：\n- 改名 → ../外面.md\n", "要相對 repo 根目錄、在 repo 裡：../外面.md"),
        }
        for label, (body, expected) in bad.items():
            with self.subTest(label=label):
                code, out = self.check(closed(body))
                self.assertEqual(code, 1, out)
                self.assertIn(expected, out)

    def test_every_bad_entry_is_reported_with_line(self):
        body = "## 落點\n\n- a → docs/x.md\n- b → docs/product/規則.md\n- c → docs/y.md\n"
        code, out = self.check(closed(body))
        self.assertEqual(code, 1)
        self.assertIn("docs/x.md", out)
        self.assertIn("docs/y.md", out)
        self.assertNotIn("規則.md（", out)
        self.assertRegex(out, r"2026-12-17-單\.md:\d+ 落點的檔不存在：docs/x\.md")

    def test_threshold_and_status(self):
        cases = {
            ("2026-12-17-a.md", "closed"): 1,
            ("2027-01-02-a.md", "closed"): 1,
            ("2026-12-16-a.md", "closed"): 0,
            ("沒有日期.md", "closed"): 0,
            ("2026-12-17-a.md", "dispatched"): 0,
            ("2026-12-17-a.md", "Closed"): 1,
            ("2026-12-17-a.md", '"closed"'): 1,
        }
        for (name, status), expected in cases.items():
            with self.subTest(name=name, status=status):
                code, out = self.check(closed("## 進度\n", status), name)
                self.assertEqual(code, expected, out)

    def test_label_hint_only_when_labels_missing(self):
        code, out = self.check(closed("## 進度\n"))
        self.assertEqual(code, 1)
        self.assertNotIn("每行寫在行首", out)

    def test_status_outside_front_matter_does_not_count(self):
        text = "# 單\n\nstatus: closed\n" + COMPLETE
        code, out = self.check(text)
        self.assertEqual(code, 0, out)

    def test_landing_and_missing_labels_both_reported(self):
        text = "---\nstatus: closed\n---\n# 只有標題\n"
        code, out = self.check(text)
        self.assertEqual(code, 1)
        self.assertIn("結案的單缺「落點：」", out)
        self.assertIn("「實際路徑：」", out)


if __name__ == "__main__":
    unittest.main()
