"""project-skeleton：已確認的 use case 改了需求段落，確認的那一行也要改（checks/use_case_reconfirm.py）。"""

import os
import shutil
import unittest

from tests.test_project_skeleton import ACCOUNT_MODEL, SkeletonTestCase, git, run

REL = "docs/product/use-cases/XX-UC01-一.md"
STATUS = "確認狀態：已確認（2026-12-10 使用者「可以」）"
PENDING = "確認狀態：待確認（變更：第 2 步改寫）"
SCREEN_OPEN = "畫面確認：未確認"
SCREEN = "畫面確認：已確認（2026-12-11 使用者「好」）"
SCREEN_PENDING = "畫面確認：待確認（變更：選人加搜尋）"
DIAGRAM = (
    "<!-- story-map-diagram：自動產生，不要手改。更新：STORY_MAP_DIAGRAM_WRITE=1 pre-commit run story-map-diagram --all-files -->\n"
    "```mermaid\nflowchart TD\n  s1[\"1 選人\"]\n```\n\n圖例：粗黑框是主流程的步驟\n"
    "<!-- /story-map-diagram -->\n"
)
USE_CASE = (
    "# XX-UC01 一\n\n"
    "- 目標層級：使用者目標（做完）\n"
    "- 動到的實體與規則：帳號\n\n"
    + DIAGRAM
    + "\n## 主流程\n\n"
    "1. 選人\n"
    "2. 送出（不會失敗：測試範例）\n\n"
    "## 例外流程\n\n"
    + STATUS + "\n\n"
    "- 1a. 找不到人 → 提示建帳號\n\n"
    "## 業務規則\n\n"
    "- 只有 PM 能加人\n\n"
    "## 畫面\n\n"
    + SCREEN_OPEN + "\n\n"
    "| 畫面 | 內容 |\n|---|---|\n| 選人 | 帳號清單 |\n\n"
    "## 測試資料\n\n"
    "- 帳號一個\n"
)
SCREEN_CONFIRMED = USE_CASE.replace(SCREEN_OPEN, SCREEN)
PENDING_HINT = "「{0}：待確認（變更：<改了什麼>）」"
RECONFIRMED_HINT = "「{0}：已確認（<日期> 使用者「<原話>」）」"
UNCHANGED = "use case 改了{sections}，{label}是已確認卻沒改：" + REL + ":{line}（先改成" + PENDING_HINT + "，使用者確認後再改成" + RECONFIRMED_HINT + "）"
NO_DATE = ("use case 改了{sections}，{label}仍是已確認卻沒有新的日期：" + REL + ":{line}（附使用者確認的日期與原話，寫成"
           + RECONFIRMED_HINT + "；還沒確認先改成" + PENDING_HINT + "）")


def line_of(text, line):
    return text.splitlines().index(line) + 1


def message(template, sections, text, label="確認狀態", line=STATUS):
    return template.format(label, sections=sections, label=label, line=line_of(text, line))


class ReconfirmTest(SkeletonTestCase):
    def setUp(self):
        super().setUp()
        self.write("docs/product/domain-model.md", ACCOUNT_MODEL)
        self.commit(USE_CASE)

    def commit(self, text):
        self.write(REL, text)
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "c")

    def edit(self, old, new, text=None):
        text = USE_CASE if text is None else text
        self.assertIn(old, text)
        self.write(REL, text.replace(old, new, 1))
        return text.replace(old, new, 1)

    def assertRedThenGreen(self, sections, text, label="確認狀態", line=STATUS, pending=PENDING):
        """改了需求段落而那一行沒動 → 紅；同一份把那一行改成待確認 → 綠。"""
        self.assertFailsWith(message(UNCHANGED, sections, text, label, line))
        self.edit(line, pending, text)
        self.assertEqual(self.assertPasses(), "")

    # 確認狀態：會紅（每條都接著看它改成待確認後轉綠）

    def test_main_flow_step_changed(self):
        text = self.edit("2. 送出（", "2. 確認後送出（")
        self.assertRedThenGreen("主流程", text)

    def test_main_flow_step_added(self):
        text = USE_CASE.replace("1. 選人\n", "1. 選人\n2. 選角色（不會失敗：測試範例）\n").replace("2. 送出", "3. 送出")
        self.write(REL, text)
        self.assertRedThenGreen("主流程", text)

    def test_exception_changed(self):
        text = self.edit("提示建帳號", "提示同步帳號")
        self.assertRedThenGreen("例外流程", text)

    def test_business_rule_changed(self):
        text = self.edit("只有 PM 能加人", "PM 與平台管理者能加人")
        self.assertRedThenGreen("業務規則", text)

    def test_several_sections_listed(self):
        text = self.edit("提示建帳號", "提示同步帳號")
        text = self.edit("只有 PM 能加人", "PM 與平台管理者能加人", text)
        text = self.edit("1. 選人", "1. 選人（例 陳顧問）", text)
        self.assertRedThenGreen("主流程、例外流程、業務規則", text)

    def test_fenced_content_in_section_counts(self):
        # 改的那一行在 fence 裡的假標題之後：fence 裡的標題不算標題，改動仍算在主流程
        base = USE_CASE.replace("2. 送出（不會失敗：測試範例）\n", "2. 送出（不會失敗：測試範例）\n\n```\n## 不是標題\n草圖 A\n```\n")
        self.commit(base)
        text = self.edit("草圖 A", "草圖 B", base)
        self.assertRedThenGreen("主流程", text)

    def test_from_ref_compares_range(self):
        # CI：pre-commit run --from-ref <主幹> --to-ref HEAD，抓得到用 --no-verify 繞過 commit 的
        changed = USE_CASE.replace("提示建帳號", "提示同步帳號")
        self.commit(changed)
        os.environ["PRE_COMMIT_FROM_REF"] = "HEAD~1"
        self.assertFailsWith(message(UNCHANGED, "例外流程", changed))
        self.commit(changed.replace(STATUS, PENDING))
        self.assertEqual(self.assertPasses(), "")

    def test_partial_commit_uses_working_tree(self):
        # pre-commit 會先收起沒 staged 的改動；工作區已是要 commit 的版本，staged 與否不影響
        text = self.edit("提示建帳號", "提示同步帳號")
        git(self.root, "add", "-A")
        self.assertFailsWith(message(UNCHANGED, "例外流程", text))

    # 確認狀態改了但仍是已確認：要有新的日期

    def test_still_confirmed_without_new_date(self):
        for value in (
            "確認狀態：已確認（2026-12-10 使用者「可以」）；變更：送出改寫",
            "確認狀態：已確認（2026-12-10 使用者「好」）",
            "確認狀態：已確認",
        ):
            with self.subTest(value=value):
                text = self.edit("提示建帳號", "提示同步帳號")
                text = self.edit(STATUS, value, text)
                self.assertFailsWith(message(NO_DATE, "例外流程", text, line=value))
                self.edit(value, "確認狀態：已確認（2026-12-14 使用者「好」）", text)
                self.assertEqual(self.assertPasses(), "")

    def test_reconfirmed_with_new_date_passes(self):
        text = self.edit("提示建帳號", "提示同步帳號")
        self.edit(STATUS, "確認狀態：已確認（2026-12-10 使用者「可以」；2026-12-14 使用者「好」，1a 改寫）", text)
        self.assertEqual(self.assertPasses(), "")

    def test_status_without_change_needs_no_date(self):
        # 需求段落沒變，確認狀態怎麼改都不查
        self.edit(STATUS, "確認狀態：已確認（2026-12-10 使用者「可以」，補走過的例子）")
        self.assertEqual(self.assertPasses(), "")

    def test_same_day_reconfirm_counts_occurrences(self):
        # 基準版已有今天的日期：同一個日期多寫一次才算新的
        base = USE_CASE.replace(STATUS, "確認狀態：已確認（2026-12-14 使用者「可以」）")
        self.commit(base)
        text = self.edit("提示建帳號", "提示同步帳號", base)
        value = "確認狀態：已確認（2026-12-14 使用者「可以」，1a 改寫）"
        text = self.edit("確認狀態：已確認（2026-12-14 使用者「可以」）", value, text)
        self.assertFailsWith(message(NO_DATE, "例外流程", text, line=value))
        self.edit(value, "確認狀態：已確認（2026-12-14 使用者「可以」；2026-12-14 使用者「好」，1a 改寫）", text)
        self.assertEqual(self.assertPasses(), "")

    # 待確認改回已確認：要有新的日期（不看節有沒有變）

    def test_pending_back_to_confirmed_needs_new_date(self):
        base = USE_CASE.replace(STATUS, PENDING)
        self.commit(base)
        for value in ("確認狀態：已確認", "確認狀態：已確認（使用者「好」）"):
            with self.subTest(value=value):
                text = self.edit(PENDING, value, base)
                self.assertFailsWith(
                    "確認狀態從待確認改回已確認卻沒有新的日期：{}:{}（附使用者確認的日期與原話，寫成{}）".format(
                        REL, line_of(text, value), RECONFIRMED_HINT.format("確認狀態")))
        self.edit(PENDING, "確認狀態：已確認（2026-12-14 使用者「好」）", base)
        self.assertEqual(self.assertPasses(), "")

    def test_pending_with_date_back_to_confirmed(self):
        # 待確認那一行已寫了日期：同一個日期要多出現一次
        old = "確認狀態：待確認（變更：2026-12-14 第 2 步改寫）"
        base = USE_CASE.replace(STATUS, old)
        self.commit(base)
        value = "確認狀態：已確認（2026-12-14 使用者「好」）"
        text = self.edit(old, value, base)
        self.assertFailsWith("確認狀態從待確認改回已確認卻沒有新的日期：{}:{}".format(REL, line_of(text, value)))
        self.edit(old, "確認狀態：已確認（2026-12-14 第 2 步改寫；2026-12-14 使用者「好」）", base)
        self.assertEqual(self.assertPasses(), "")

    def test_screen_pending_back_to_confirmed_needs_new_date(self):
        base = USE_CASE.replace(SCREEN_OPEN, SCREEN_PENDING)
        self.commit(base)
        text = self.edit(SCREEN_PENDING, "畫面確認：已確認", base)
        self.assertFailsWith("畫面確認從待確認改回已確認卻沒有新的日期：{}:{}".format(REL, line_of(text, "畫面確認：已確認")))
        self.edit(SCREEN_PENDING, "畫面確認：已確認（2026-12-14 使用者「好」）", base)
        self.assertEqual(self.assertPasses(), "")

    def test_unconfirmed_to_confirmed_not_checked(self):
        # 只管待確認改回已確認；未確認第一次標已確認不在這條
        base = USE_CASE.replace(STATUS, "確認狀態：未確認")
        self.commit(base)
        self.edit("確認狀態：未確認", "確認狀態：已確認", base)
        self.assertEqual(self.assertPasses(), "")

    # 畫面：由畫面確認管，不看確認狀態；沒有畫面確認那一行時退回由確認狀態管

    def test_no_screen_status_falls_back_to_status(self):
        base = USE_CASE.replace(SCREEN_OPEN + "\n\n", "")
        self.commit(base)
        text = self.edit("| 選人 | 帳號清單 |", "| 選人 | 帳號清單與搜尋 |", base)
        self.assertRedThenGreen("畫面", text)

    def test_no_screen_status_and_unconfirmed_passes(self):
        base = USE_CASE.replace(SCREEN_OPEN + "\n\n", "").replace(STATUS, "確認狀態：未確認")
        self.commit(base)
        self.edit("| 選人 | 帳號清單 |", "| 選人 | 帳號清單與搜尋 |", base)
        self.assertEqual(self.assertPasses(), "")

    # 畫面：由畫面確認管，不看確認狀態

    def test_screen_unconfirmed_table_changed_passes(self):
        self.edit("| 選人 | 帳號清單 |", "| 選人 | 帳號清單與搜尋 |")
        self.assertEqual(self.assertPasses(), "")

    def test_screen_confirmed_table_changed(self):
        self.commit(SCREEN_CONFIRMED)
        text = self.edit("| 選人 | 帳號清單 |", "| 選人 | 帳號清單與搜尋 |", SCREEN_CONFIRMED)
        self.assertRedThenGreen("畫面", text, "畫面確認", SCREEN, SCREEN_PENDING)

    def test_screen_confirmed_even_if_use_case_unconfirmed(self):
        base = SCREEN_CONFIRMED.replace(STATUS, "確認狀態：未確認")
        self.commit(base)
        text = self.edit("| 選人 | 帳號清單 |", "| 選人 | 帳號清單與搜尋 |", base)
        self.assertRedThenGreen("畫面", text, "畫面確認", SCREEN, SCREEN_PENDING)

    def test_screen_fenced_content_counts(self):
        base = SCREEN_CONFIRMED.replace("| 選人 | 帳號清單 |\n", "| 選人 | 帳號清單 |\n\n```\n## 不是標題\n草圖 A\n```\n")
        self.commit(base)
        text = self.edit("草圖 A", "草圖 B", base)
        self.assertRedThenGreen("畫面", text, "畫面確認", SCREEN, SCREEN_PENDING)

    # 畫面：只比表格（表頭、分隔列、資料列）與 code fence；表格外的說明段落不比

    def test_screen_description_changed_passes(self):
        base = SCREEN_CONFIRMED.replace(SCREEN + "\n\n", SCREEN + "\n\n一步一列，給預覽版的地圖頁用。\n\n")
        self.commit(base)
        self.edit("給預覽版的地圖頁用", "給文件區的實際畫面用", base)
        self.assertEqual(self.assertPasses(), "")

    def test_screen_description_after_table_changed_passes(self):
        # 說明句寫了「第 2 步畫的是…」也不比：需求要寫進表格
        base = SCREEN_CONFIRMED.replace("| 選人 | 帳號清單 |\n", "| 選人 | 帳號清單 |\n\n第 2 步畫的是重讀的表。\n")
        self.commit(base)
        self.edit("第 2 步畫的是重讀的表。", "第 2 步畫的是送出前的表。", base)
        self.assertEqual(self.assertPasses(), "")

    def test_screen_description_added_and_removed_passes(self):
        self.commit(SCREEN_CONFIRMED)
        text = self.edit(SCREEN + "\n\n", SCREEN + "\n\n新加的說明。\n\n", SCREEN_CONFIRMED)
        self.assertEqual(self.assertPasses(), "")
        self.commit(text)
        self.edit("新加的說明。\n\n", "", text)
        self.assertEqual(self.assertPasses(), "")

    def test_screen_table_header_changed(self):
        self.commit(SCREEN_CONFIRMED)
        text = self.edit("| 畫面 | 內容 |", "| 畫面 | 顯示內容 |", SCREEN_CONFIRMED)
        self.assertRedThenGreen("畫面", text, "畫面確認", SCREEN, SCREEN_PENDING)

    def test_screen_table_delimiter_changed(self):
        self.commit(SCREEN_CONFIRMED)
        text = self.edit("|---|---|", "|---|---|---|", SCREEN_CONFIRMED)
        self.assertRedThenGreen("畫面", text, "畫面確認", SCREEN, SCREEN_PENDING)

    def test_screen_table_row_added(self):
        self.commit(SCREEN_CONFIRMED)
        text = self.edit("| 選人 | 帳號清單 |\n", "| 選人 | 帳號清單 |\n| 送出 | 結果 |\n", SCREEN_CONFIRMED)
        self.assertRedThenGreen("畫面", text, "畫面確認", SCREEN, SCREEN_PENDING)

    def test_screen_second_table_changed(self):
        base = SCREEN_CONFIRMED.replace(
            "| 選人 | 帳號清單 |\n", "| 選人 | 帳號清單 |\n\n例外的畫面：\n\n| 例外 | 畫面 |\n| --- | --- |\n| 1a | 建帳號 |\n")
        self.commit(base)
        text = self.edit("| 1a | 建帳號 |", "| 1a | 建帳號頁 |", base)
        self.assertRedThenGreen("畫面", text, "畫面確認", SCREEN, SCREEN_PENDING)

    def test_screen_table_without_outer_pipes(self):
        base = SCREEN_CONFIRMED.replace("| 畫面 | 內容 |\n|---|---|\n| 選人 | 帳號清單 |", "畫面 | 內容\n:--- | ---\n選人 | 帳號清單")
        self.commit(base)
        text = self.edit("選人 | 帳號清單", "選人 | 帳號清單與搜尋", base)
        self.assertRedThenGreen("畫面", text, "畫面確認", SCREEN, SCREEN_PENDING)

    def test_screen_pipe_in_description_not_table(self):
        # 說明句帶 `|` 但下一行不是分隔列：不算表格
        base = SCREEN_CONFIRMED.replace(SCREEN + "\n\n", SCREEN + "\n\n欄位用 `a | b` 分開。\n\n")
        self.commit(base)
        self.edit("欄位用 `a | b` 分開。", "欄位用 `a | c` 分開。", base)
        self.assertEqual(self.assertPasses(), "")

    def test_main_flow_prose_still_counts(self):
        # 主流程、例外流程、業務規則照舊整節比
        base = USE_CASE.replace("## 主流程\n\n", "## 主流程\n\n說明句。\n\n")
        self.commit(base)
        text = self.edit("說明句。", "改過的說明句。", base)
        self.assertRedThenGreen("主流程", text)

    def test_screen_reconfirmed_without_new_date(self):
        self.commit(SCREEN_CONFIRMED)
        text = self.edit("| 選人 | 帳號清單 |", "| 選人 | 帳號清單與搜尋 |", SCREEN_CONFIRMED)
        value = "畫面確認：已確認（2026-12-11 使用者「好」，加搜尋）"
        text = self.edit(SCREEN, value, text)
        self.assertFailsWith(message(NO_DATE, "畫面", text, "畫面確認", value))
        self.edit(value, "畫面確認：已確認（2026-12-14 使用者「可以」）", text)
        self.assertEqual(self.assertPasses(), "")

    def test_screen_status_line_removed(self):
        self.commit(SCREEN_CONFIRMED)
        text = self.edit("| 選人 | 帳號清單 |", "| 選人 | 帳號清單與搜尋 |", SCREEN_CONFIRMED)
        self.edit(SCREEN + "\n\n", "", text)
        self.assertFailsWith("use case 改了畫面，畫面確認那一行拿掉了：{}（改成{}，不要拿掉）".format(
            REL, PENDING_HINT.format("畫面確認")))

    def test_main_flow_change_not_blocked_by_screen(self):
        # 畫面確認只管畫面：確認狀態是待確認時改主流程，畫面確認已確認也不擋
        base = SCREEN_CONFIRMED.replace(STATUS, PENDING)
        self.commit(base)
        self.edit("2. 送出（", "2. 確認後送出（", base)
        self.assertEqual(self.assertPasses(), "")

    def test_both_gates_reported(self):
        self.commit(SCREEN_CONFIRMED)
        text = self.edit("| 選人 | 帳號清單 |", "| 選人 | 帳號清單與搜尋 |", SCREEN_CONFIRMED)
        text = self.edit("提示建帳號", "提示同步帳號", text)
        self.assertFailsWith(
            message(UNCHANGED, "例外流程", text),
            message(UNCHANGED, "畫面", text, "畫面確認", SCREEN),
        )

    # 會過

    def test_unchanged_passes(self):
        self.assertEqual(self.assertPasses(), "")

    def test_only_diagram_regenerated(self):
        self.edit('s1["1 選人"]', 's1["1 選人（例 陳顧問）"]')
        self.assertEqual(self.assertPasses(), "")

    def test_diagram_inside_section_regenerated(self):
        # 圖被搬進「## 主流程」裡，重產也不算主流程變更
        base = USE_CASE.replace(DIAGRAM, "").replace("1. 選人\n", "1. 選人\n\n" + DIAGRAM + "\n")
        self.commit(base)
        self.edit('s1["1 選人"]', 's1["1 選人（例 陳顧問）"]', base)
        self.assertEqual(self.assertPasses(), "")

    def test_diagram_block_removed(self):
        self.edit(DIAGRAM, "")
        self.assertEqual(self.assertPasses(), "")

    def test_other_sections_changed(self):
        text = self.edit("- 帳號一個", "- 帳號兩個")
        self.edit("- 動到的實體與規則：帳號\n", "- 動到的實體與規則：帳號\n- 觸發事件：要加人\n", text)
        self.assertEqual(self.assertPasses(), "")

    def test_screen_status_line_changed(self):
        # 畫面確認那一行本身的改動不算畫面變更：基準版已確認、只改那一行（沒有新日期）也不擋
        self.edit(SCREEN_OPEN, SCREEN)
        self.assertEqual(self.assertPasses(), "")
        self.commit(SCREEN_CONFIRMED)
        self.edit(SCREEN, "畫面確認：已確認（2026-12-11 使用者「好」，補說明）", SCREEN_CONFIRMED)
        self.assertEqual(self.assertPasses(), "")

    def test_screen_status_in_header(self):
        # 畫面確認寫在檔頭也認
        base = USE_CASE.replace(SCREEN_OPEN + "\n\n", "").replace(
            "- 動到的實體與規則：帳號\n", "- 動到的實體與規則：帳號\n- " + SCREEN + "\n")
        self.commit(base)
        text = self.edit("| 選人 | 帳號清單 |", "| 選人 | 帳號清單與搜尋 |", base)
        self.assertRedThenGreen("畫面", text, "畫面確認", "- " + SCREEN, "- " + SCREEN_PENDING)

    def test_blank_lines_and_trailing_spaces(self):
        self.edit("1. 選人\n", "1. 選人  \n\n")
        self.assertEqual(self.assertPasses(), "")

    def test_head_unconfirmed_not_checked(self):
        for value in ("未確認", "待確認（變更：第 2 步改寫）"):
            with self.subTest(value=value):
                base = USE_CASE.replace(STATUS, "確認狀態：" + value)
                self.commit(base)
                self.edit("提示建帳號", "提示同步帳號", base)
                self.assertEqual(self.assertPasses(), "")

    def test_new_file_not_applicable(self):
        rel = "docs/product/use-cases/XX-UC02-二.md"
        self.write(rel, USE_CASE.replace("XX-UC01", "XX-UC02"))
        self.assertEqual(self.assertPasses(), "")
        git(self.root, "add", "-A")
        self.assertEqual(self.assertPasses(), "")

    def test_renamed_file_not_applicable(self):
        git(self.root, "mv", REL, "docs/product/use-cases/XX-UC01-改名.md")
        self.write("docs/product/use-cases/XX-UC01-改名.md", USE_CASE.replace("提示建帳號", "提示同步帳號"))
        self.assertEqual(self.assertPasses(), "")

    def test_bad_from_ref_noted(self):
        os.environ["PRE_COMMIT_FROM_REF"] = "no-such-ref"
        self.edit("提示建帳號", "提示同步帳號")
        code, out = run(self.root)
        self.assertEqual((code, out), (0, "找不到 PRE_COMMIT_FROM_REF=no-such-ref，已確認 use case 的變更沒比\n"))

    def test_not_in_git_noted(self):
        shutil.rmtree(os.path.join(self.root, ".git"))
        os.environ["GIT_CEILING_DIRECTORIES"] = os.path.dirname(self.root)
        self.edit("提示建帳號", "提示同步帳號")
        code, out = run(self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("不在 git，已確認 use case 的變更沒比\n", out)


if __name__ == "__main__":
    unittest.main()
