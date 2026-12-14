"""已確認的 use case 改了需求段落，確認狀態那一行也要改。

由 project-skeleton 呼叫。比的是基準版與工作區檔：
- 基準版：有 PRE_COMMIT_FROM_REF（`pre-commit run --from-ref <ref> --to-ref <ref>`）用它，否則用 HEAD
- 工作區檔：pre-commit 跑 hook 前會把沒 staged 的改動先收起來，工作區就是要 commit 的版本

基準版的確認狀態是「已確認」開頭、需求段落有變、確認狀態那一行的值沒變 → 擋。
需求段落：標題以「主流程」「例外流程」「畫面」開頭的 `## ` 節（到下一個 `# ` 或 `## ` 為止）。
比之前去掉 story-map-diagram 自動產生的區塊、空行、行尾空白、確認狀態那行本身與「畫面確認：」那行。
基準版沒有這個檔（新 use case、改名）與還沒有 commit 的 repo 不適用；不在 git、或 PRE_COMMIT_FROM_REF
找不到，印一行說沒比（不算失敗）。
"""

import os
import re

from checks.project_skeleton import (
    CONFIRMED,
    CONFIRMED_VALUE,
    FENCE,
    HEADING,
    USE_CASE_FILE,
    USE_CASES,
    git,
    status_line,
)
from checks.story_map_diagram import BEGIN_PREFIX, END

FROM_REF_ENV = "PRE_COMMIT_FROM_REF"
REQUIREMENT_SECTIONS = ("主流程", "例外流程", "畫面")
# 「畫面確認：」是畫面自己的確認標記，跟確認狀態一樣不算需求內容
SCREEN_STATUS = re.compile(r"^ {0,3}(?:[-*]\s+)?畫面確認\s*[：:]")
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
            if current is not None and (CONFIRMED.match(line) or SCREEN_STATUS.match(line)):
                continue
        if fence:
            in_fence = not in_fence
        if current is not None and line.strip():
            current.append(line.rstrip())
    return out


def changed_sections(old_text, new_text):
    old, new = requirement_sections(old_text), requirement_sections(new_text)
    return [s for s in REQUIREMENT_SECTIONS if old.get(s) != new.get(s)]


def reconfirm_problem(rel, old_text, new_text):
    """基準版已確認、需求段落有變、確認狀態值沒變，回傳一行；其餘回傳 None。"""
    _, old_value = status_line(old_text.lstrip("﻿").splitlines())
    if old_value is None or not old_value.startswith(CONFIRMED_VALUE):
        return None
    i, new_value = status_line(new_text.lstrip("﻿").splitlines())
    # 新版沒有確認狀態行由確認狀態的檢查擋，這裡不重複報
    if new_value is None or new_value != old_value:
        return None
    changed = changed_sections(old_text, new_text)
    if not changed:
        return None
    return (
        "已確認的 use case 改了{}，確認狀態沒改：{}:{}（先改成「確認狀態：{}」，"
        "使用者確認後再改成「確認狀態：{}」）".format(
            "、".join(changed), rel, i + 1, PENDING_EXAMPLE, RECONFIRMED_EXAMPLE
        )
    )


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
            problem = reconfirm_problem(rel, old.stdout, f.read())
        if problem:
            report.error(problem)
