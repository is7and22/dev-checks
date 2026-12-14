"""project-skeleton 的場景涵蓋檢查：已確認 use case 的主流程與每個例外，都要對到一個標了步驟標籤的場景。

宣告 contracts 才查（跟 feature 檔的 use case 標記同一個條件）。格式見 README 的 project-skeleton 一節。

步驟標籤（feature 檔，場景、Rule 或 Examples 那一層）：

- `@<use case 編號>-main`：主流程
- `@<use case 編號>-<例外編號>`：例外，例 `@AC-UC02-2a`

1. 已確認的 use case：主流程要有場景標 `-main`，例外流程的每一條要有場景標對應的標籤；
   不做自動測試的在那一行結尾寫「（不自動測：<理由>）」，主流程寫在「## 主流程」標題結尾
2. 標籤指到不存在的 use case 或例外要紅，不看確認狀態
3. 標在 Feature 層的步驟標籤不算，要紅：它套到整份檔的每個場景，等於沒對
4. 全形或大寫的步驟標籤（`@AC-UC02-2Ａ`）要紅，訊息寫出該怎麼寫
"""

import os
import re
import unicodedata

from checks.project_skeleton import H2, USE_CASES, feature_scenarios, git
from checks.use_case_logic import load_use_cases

# 先做 NFKC，再不分大小寫認編號與後綴；後綴認得的是 main 或 數字加字母（2、2ab 也收，拿去比對才會報不存在）
STEP_TAG = re.compile(r"^@([A-Z]+-UC[0-9]+)-([0-9]+[A-Z]*|MAIN)$", re.IGNORECASE)
MAIN = "main"
NOT_TESTED = re.compile(r"[（(]\s*不自動測\s*[：:]([^（()）]*)[）)]\s*[。.]?\s*$")
EMPTY_NOT_TESTED = re.compile(r"[（(]\s*不自動測\s*[：:][\s。；;，,、]*[）)]")
# 理由只寫這些等於沒寫
PLACEHOLDER_REASONS = {"無", "无", "沒有", "没有", "略", "-", "none", "n/a", "na", "todo", "tbd"}
EXEMPT_EXAMPLE = "（不自動測：要真的 Google 帳號才走得到）"


def step_tag(token):
    """回傳 (use case 編號, 後綴, 正規寫法)；不是步驟標籤回傳 None。編號轉成半形大寫，後綴轉成半形小寫。"""
    m = STEP_TAG.match(unicodedata.normalize("NFKC", token))
    if not m:
        return None
    code, suffix = m.group(1).upper(), m.group(2).lower()
    return code, suffix, "@{}-{}".format(code, suffix)


def exemption(line):
    """回傳 None（沒寫）、""（寫了但沒理由）或理由。"""
    m = NOT_TESTED.search(line)
    if m:
        text = unicodedata.normalize("NFKC", m.group(1)).strip(" \t。；;，,、()")
        return "" if text.lower() in PLACEHOLDER_REASONS else text
    if EMPTY_NOT_TESTED.search(line):
        return ""
    return None


def main_heading(uc):
    """「## 主流程」標題的 (行號索引, 行)；沒有回傳 None。"""
    for i, line in uc.rows:
        if H2.match(line) and line.lstrip(" #").startswith("主流程"):
            return i, line
    return None


def tagged_features(root, report):
    """回傳 [(檔, 行號, tag, 是否 Feature 層)]；同一個 tag 同一行只收一次。讀不到 git 回傳 None。"""
    r = git(root, "ls-files", "-z", "--", "*.feature")
    if r.returncode != 0:
        report.note("讀不到 git ls-files，場景涵蓋沒查：{}".format(r.stderr.strip()))
        return None
    found = {}
    for rel in sorted(p for p in r.stdout.split("\0") if p):
        path = os.path.join(root, rel)
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
        for (_, _, every), (_, _, own) in zip(feature_scenarios(text), feature_scenarios(text, feature_level=False)):
            own = set(own)
            for tag, at in every:
                found.setdefault((rel, at, tag), (tag, at) not in own)
    return [(rel, at, tag, feature) for (rel, at, tag), feature in sorted(found.items(), key=lambda kv: kv[0][:2])]


def tag_problems(tags, use_cases):
    """規則 2、3、4；回傳 (問題, {use case 編號: 有場景的後綴})。"""
    problems = []
    covered = {}
    for rel, at, token, feature_level in tags:
        parsed = step_tag(token)
        if parsed is None:
            continue
        code, suffix, canonical = parsed
        where = "{}:{} {}".format(rel, at, token)
        if token != canonical:
            problems.append("步驟標籤要寫成半形、編號大寫、後綴小寫：{}（改成 {}）".format(where, canonical))
        target = use_cases.get(code)
        if target is None:
            problems.append("步驟標籤指到不存在的 use case：{}（{}/ 沒有 {}-<名稱>.md）".format(where, USE_CASES, code))
            continue
        if suffix != MAIN:
            ids = ["{}{}".format(n, x) for _, n, x in target.exceptions]
            if suffix not in ids:
                have = "、".join("@{}-{}".format(code, s) for s in ids) or "沒有例外"
                problems.append("步驟標籤指到不存在的例外：{}（{} 的例外流程有：{}；主流程用 @{}-main）".format(
                    where, target.rel, have, code))
                continue
        if feature_level:
            problems.append(
                "步驟標籤標在 Feature 層不算：{}（Feature 層的標籤套到整份檔的每個場景，等於沒對；"
                "移到測這一條的場景或 Rule 上一行）".format(where)
            )
            continue
        covered.setdefault(code, set()).add(suffix)
    return problems, covered


def coverage_problems(uc, code, covered):
    """規則 1：已確認的 use case，主流程與每個例外都有場景或寫了不自動測。"""
    problems = []
    hint = "不做自動測試就在{}結尾寫「（不自動測：<理由>）」，例「{}」"

    heading = main_heading(uc)
    if heading is not None and uc.steps:
        i, line = heading
        exempt = exemption(line)
        if exempt == "":
            problems.append("use case 的「不自動測：」沒寫理由：{}:{} 主流程（寫成「（不自動測：<理由>）」，例「{}」）".format(
                uc.rel, i + 1, EXEMPT_EXAMPLE))
        elif exempt is None and MAIN not in covered:
            problems.append("已確認的 use case 主流程沒有場景：{}:{} {}（測主流程的場景上一行標 @{}-main；{}）".format(
                uc.rel, i + 1, code, code, hint.format("「## 主流程」標題", EXEMPT_EXAMPLE)))

    for i, n, x in uc.exceptions:
        suffix = "{}{}".format(n, x)
        exempt = exemption(uc.lines[i])
        if exempt == "":
            problems.append("use case 的「不自動測：」沒寫理由：{}:{} {}（寫成「（不自動測：<理由>）」，例「{}」）".format(
                uc.rel, i + 1, suffix, EXEMPT_EXAMPLE))
        elif exempt is None and suffix not in covered:
            problems.append("已確認的 use case 例外沒有場景：{}:{} {}（測這一條的場景上一行標 @{}-{}；{}）".format(
                uc.rel, i + 1, suffix, code, suffix, hint.format("這一行", EXEMPT_EXAMPLE)))
    return problems


def check(root, report):
    tags = tagged_features(root, report)
    if tags is None:
        return
    use_cases = load_use_cases(root)
    problems, covered = tag_problems(tags, use_cases)
    for problem in problems:
        report.error(problem)
    for code in sorted(use_cases):
        uc = use_cases[code]
        if not uc.confirmed:
            continue
        for problem in coverage_problems(uc, code, covered.get(code, set())):
            report.error(problem)
