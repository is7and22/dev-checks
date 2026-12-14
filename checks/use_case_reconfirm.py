"""已確認的 use case 改了需求段落，確認的那一行也要改。

由 project-skeleton 呼叫。比的是基準版與工作區檔：
- 基準版：有 PRE_COMMIT_FROM_REF（`pre-commit run --from-ref <ref> --to-ref <ref>`）用它，否則用 HEAD
- 工作區檔：pre-commit 跑 hook 前會把沒 staged 的改動先收起來，工作區就是要 commit 的版本

兩道關，各管各的節（`## ` 標題以節名開頭，到下一個 `# ` 或 `## ` 為止）：
- 「確認狀態：」管主流程、例外流程、業務規則；基準版沒有「畫面確認：」那一行時也管畫面
- 「畫面確認：」管畫面
「畫面」一節只比 markdown 表格（表頭、分隔列、資料列）與 code fence；表格外的說明段落講的是怎麼讀表，不算需求。
基準版那一行是「已確認」開頭、它管的節有變，而那一行的值沒變 → 擋；值改了但仍是「已確認」開頭，
卻沒有新的日期 → 擋。基準版那一行是「待確認」開頭、新值改回「已確認」開頭，卻沒有新的日期 → 擋
（不看節有沒有變：這一步是使用者確認的紀錄）。
新的日期：新值裡某個 YYYY-MM-DD 出現的次數比基準版那一行多（同一天再確認，同一個日期多寫一次就算）。
比之前去掉 story-map-diagram 自動產生的區塊、空行、行尾空白，以及兩道關的那一行本身。
基準版沒有這個檔（新 use case、改名）與還沒有 commit 的 repo 不適用；不在 git、或 PRE_COMMIT_FROM_REF
找不到，印一行說沒比（不算失敗）。
"""

import os
import re
from collections import Counter

from checks.project_skeleton import (
    CONFIRMED,
    CONFIRMED_VALUE,
    FENCE,
    HEADING,
    USE_CASE_FILE,
    USE_CASES,
    git,
)
from checks.story_map_diagram import BEGIN_PREFIX, END

FROM_REF_ENV = "PRE_COMMIT_FROM_REF"
SCREEN_STATUS = re.compile(r"^ {0,3}(?:[-*]\s+)?畫面確認\s*[：:]\s*(.*?)\s*$")
# (那一行的名稱, 認那一行的式子, 它管的節)
GATES = (
    ("確認狀態", CONFIRMED, ("主流程", "例外流程", "業務規則")),
    ("畫面確認", SCREEN_STATUS, ("畫面",)),
)
REQUIREMENT_SECTIONS = tuple(name for _, _, sections in GATES for name in sections)
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
PENDING_VALUE = "待確認"
SCREEN_SECTION = "畫面"
# 表格的分隔列：每格是 `---`（可帶 `:` 對齊）；還要帶 `|`，由呼叫端查
TABLE_DELIMITER = re.compile(r"^ {0,3}\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")
PENDING_EXAMPLE = "待確認（變更：<改了什麼>）"
RECONFIRMED_EXAMPLE = "已確認（<日期> 使用者「<原話>」）"


def strip_generated(lines):
    """去掉 story-map-diagram 自動產生的區塊（BEGIN 到 END 兩行都算）。"""
    out = []
    inside = False
    for line in lines:
        stripped = line.strip()
        if not inside and stripped.startswith(BEGIN_PREFIX):
            inside = True
            continue
        if inside:
            if stripped == END:
                inside = False
            continue
        out.append(line)
    return out


def requirement_sections(text):
    """回傳 {節名: [正規化後的行]}，只收需求段落；同名取第一個。fence 裡的行算內容，fence 裡的標題不算標題。"""
    lines = strip_generated(text.lstrip("﻿").splitlines())
    out = {}
    current = None
    in_fence = False
    for line in lines:
        fence = FENCE.match(line)
        if not in_fence and not fence:
            m = HEADING.match(line)
            level = len(line.lstrip(" ")) - len(line.lstrip(" ").lstrip("#"))
            if m and level <= 2:
                current = None
                if level == 2:
                    title = m.group(1)
                    name = next((s for s in REQUIREMENT_SECTIONS if title.startswith(s)), None)
                    if name is not None and name not in out:
                        out[name] = []
                        current = out[name]
                continue
            if current is not None and any(pattern.match(line) for _, pattern, _ in GATES):
                continue
        if fence:
            in_fence = not in_fence
        if current is not None:
            current.append(line.rstrip())
    if SCREEN_SECTION in out:
        out[SCREEN_SECTION] = table_lines(out[SCREEN_SECTION])
    return {name: [line for line in lines if line.strip()] for name, lines in out.items()}


def table_lines(lines):
    """只留 markdown 表格（表頭、分隔列、資料列）與 code fence 的行；表格外的說明段落不比。

    表格：一行帶 `|`、下一行是分隔列，到空行或不帶 `|` 的行為止。
    """
    out = []
    in_fence = False
    in_table = False
    for i, line in enumerate(lines):
        if FENCE.match(line):
            in_fence = not in_fence
            in_table = False
            out.append(line)
            continue
        if in_fence:
            out.append(line)
            continue
        if in_table and line.strip() and "|" in line:
            out.append(line)
            continue
        following = lines[i + 1] if i + 1 < len(lines) else ""
        in_table = "|" in line and "|" in following and TABLE_DELIMITER.match(following) is not None
        if in_table:
            out.append(line)
    return out


def gate_line(lines, pattern):
    """fence 外第一行符合 pattern 的 (行號從 0 起, 值)；沒有回傳 (None, None)。"""
    in_fence = False
    for i, line in enumerate(lines):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            m = pattern.match(line)
            if m:
                return i, m.group(1)
    return None, None


def has_new_date(old_value, new_value):
    """新值裡有某個日期出現的次數比基準版多。"""
    return bool(Counter(DATE.findall(new_value)) - Counter(DATE.findall(old_value)))


def reconfirm_problems(rel, old_text, new_text):
    """每道關各回傳一行：
    - 基準版已確認、管的節有變，而那一行沒改，或改了仍是已確認卻沒有新日期
    - 基準版待確認、新值改回已確認卻沒有新日期
    """
    old_lines = old_text.lstrip("\ufeff").splitlines()
    new_lines = new_text.lstrip("\ufeff").splitlines()
    old_sections, new_sections = requirement_sections(old_text), requirement_sections(new_text)
    # 基準版沒有畫面確認那一行：畫面退回由確認狀態管
    no_screen_status = gate_line(old_lines, SCREEN_STATUS)[1] is None
    problems = []
    for label, pattern, names in GATES:
        if pattern is CONFIRMED and no_screen_status:
            names = names + (SCREEN_SECTION,)
        _, old_value = gate_line(old_lines, pattern)
        if old_value is None:
            continue
        i, new_value = gate_line(new_lines, pattern)
        pending = "「{}：{}」".format(label, PENDING_EXAMPLE)
        reconfirmed = "「{}：{}」".format(label, RECONFIRMED_EXAMPLE)
        if old_value.startswith(PENDING_VALUE):
            if (new_value is not None and new_value.startswith(CONFIRMED_VALUE)
                    and not has_new_date(old_value, new_value)):
                problems.append("{}從待確認改回已確認卻沒有新的日期：{}:{}（附使用者確認的日期與原話，寫成{}）".format(
                    label, rel, i + 1, reconfirmed))
            continue
        if not old_value.startswith(CONFIRMED_VALUE):
            continue
        changed = [s for s in names if old_sections.get(s) != new_sections.get(s)]
        if not changed:
            continue
        where = "use case 改了{}，{}".format("、".join(changed), label)
        if new_value is None:
            # 確認狀態那一行不見了由確認狀態的檢查擋，這裡不重複報；畫面確認沒有別的檢查
            if label == "畫面確認":
                problems.append("{}那一行拿掉了：{}（改成{}，不要拿掉）".format(where, rel, pending))
        elif new_value == old_value:
            problems.append("{}是已確認卻沒改：{}:{}（先改成{}，使用者確認後再改成{}）".format(
                where, rel, i + 1, pending, reconfirmed))
        elif new_value.startswith(CONFIRMED_VALUE) and not has_new_date(old_value, new_value):
            problems.append("{}仍是已確認卻沒有新的日期：{}:{}（附使用者確認的日期與原話，寫成{}；"
                            "還沒確認先改成{}）".format(where, rel, i + 1, reconfirmed, pending))
    return problems


def check(root, report):
    use_cases_dir = os.path.join(root, USE_CASES)
    if not os.path.isdir(use_cases_dir):
        return
    if git(root, "rev-parse", "--git-dir").returncode != 0:
        report.note("不在 git，已確認 use case 的變更沒比")
        return
    from_ref = os.environ.get(FROM_REF_ENV)
    ref = from_ref or "HEAD"
    if git(root, "rev-parse", "--verify", "--quiet", ref + "^{commit}").returncode != 0:
        # 還沒有 commit 的 repo：每份都是新 use case，不適用
        if from_ref:
            report.note("找不到 {}={}，已確認 use case 的變更沒比".format(FROM_REF_ENV, from_ref))
        return
    # 只看跟基準版不同的檔；工作區新加、沒進 git 的檔不會列出，正好是不適用的新 use case
    r = git(root, "diff", "--name-only", "--relative", "-z", ref, "--", USE_CASES)
    if r.returncode != 0:
        report.note("讀不到 git diff，已確認 use case 的變更沒比：{}".format(r.stderr.strip()))
        return
    for rel in sorted(p for p in r.stdout.split("\0") if p):
        name = os.path.basename(rel)
        path = os.path.join(root, rel)
        if os.path.dirname(rel) != USE_CASES or not USE_CASE_FILE.match(name) or not os.path.isfile(path):
            continue
        old = git(root, "show", "{}:./{}".format(ref, rel))
        if old.returncode != 0:
            continue
        with open(path, encoding="utf-8", errors="replace") as f:
            for problem in reconfirm_problems(rel, old.stdout, f.read()):
                report.error(problem)
