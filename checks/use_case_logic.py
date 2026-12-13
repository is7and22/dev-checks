"""project-skeleton 的 use case 邏輯檢查：拿領域模型對 use case，只驗結構，不判斷寫得合不合理。

四條（格式見 README 的 project-skeleton 一節）：

1. 轉換有觸發者：模型每節「狀態與轉換：」裡含 → 或 ↔ 的每一項，要引用 use case 編號，
   或寫「不由 use case 觸發：<理由>」；只引規則編號不算
2. 實體有生命週期：模型每節要有「建立：」「結束：」兩行，引用 use case 編號與步驟，
   或寫「不由 use case 建立：<理由>」「不會結束：<理由>」
3. 每一步想過失敗：已確認 use case 主流程的每一步 n，例外流程要有 na.、nb.…，
   或那一步句尾寫「（不會失敗：<理由>）」
4. 引用存在：模型與已確認 use case 引用的 use case 編號要有那份檔，帶步驟的步驟要在那份裡；
   例外流程 na. 的 n 要是主流程的步驟

模型的兩條（1、2）在有 docs/product/domain-model.md 時查，不看 use case 的確認狀態；
use case 的兩條（3、4 的 use case 那半）只查已確認的。
"""

import os
import re

from checks.project_skeleton import (
    DOMAIN_MODEL,
    H2,
    HEADING,
    USE_CASE_FILE,
    USE_CASES,
    confirmed_status_at,
)
from checks.story_map_diagram import EXCEPTION, STEP, unfenced

ARROWS = ("→", "↔")
# 標籤可以加粗：「**狀態與轉換**：」「**建立：**」
TRANSITIONS = re.compile(r"^ {0,3}(?:[-*]\s+)?(?:\*\*)?狀態與轉換(?:\*\*)?\s*[：:](?:\*\*)?\s*(.*?)\s*$")
BULLET = re.compile(r"^\s*[-*]\s+(.*?)\s*$")
LABEL = re.compile(r"^ {0,3}(?:[-*]\s+)?(?:\*\*)?(建立|結束)(?:\*\*)?\s*[：:](?:\*\*)?\s*(.*?)\s*$")
H1_OR_H2 = re.compile(r"^ {0,3}#{1,2}(\s|$)")

# use case 編號；前後不能黏著英數或 -（避免 AIDE-R-、XX-UC01-名稱.md 這類被誤切）
UC_REF = re.compile(r"(?<![A-Za-z0-9-])([A-Z]+-UC[0-9]+)(?![0-9A-Za-z])")
# 編號後面的步驟：「第 3 步」「第 3、4 步」「3」「3a」，多個用頓號或逗號接（PJ-UC03 第 3 步、3a）。
# 「第 N 步」前面可以有括號或冒號（XX-UC01（第 2 步））。空一格的裸數字後面要是行尾或標點，
# 「XX-UC02 3 天後」「# PR-UC03 2 階段審核」不當步驟
NUMBERS = r"([0-9]+(?:\s*[、，,]\s*[0-9]+)*)"
BARE_END = r"(?=$|[）)、，,；;。:：])"
FIRST_STEP = re.compile(r"[\s（(：:]*第\s*" + NUMBERS + r"\s*步|\s+([0-9]+[a-z]?)" + BARE_END)
NEXT_STEP = re.compile(r"\s*[、，,]\s*(?:第\s*" + NUMBERS + r"\s*步|([0-9]+[a-z]?)" + BARE_END + ")")
NUMBER_SPLIT = re.compile(r"\s*[、，,]\s*")
FULLWIDTH_DIGITS = str.maketrans("０１２３４５６７８９", "0123456789")
MD_LINK = re.compile(r"\[([^\]]*)\]\(([^)]*)\)")

NOT_TRIGGERED = re.compile(r"不由\s*use case\s*觸發\s*[：:]\s*(.*)$")
NOT_CREATED = re.compile(r"^不由\s*use case\s*建立\s*[：:]\s*(.*)$")
NEVER_ENDS = re.compile(r"^不會結束\s*[：:]\s*(.*)$")
# 理由不能含括號：「（不會失敗：）（R-004）」的理由是空的，不是「）（R-004」。句尾可以多一個句號
CANNOT_FAIL = re.compile(r"[（(]\s*不會失敗\s*[：:]([^（()）]*)[）)]\s*[。.]?\s*$")
# 「（不會失敗：）」寫在句中（後面還有字）也算寫了空理由，報空理由而不是沒想過
EMPTY_CANNOT_FAIL = re.compile(r"[（(]\s*不會失敗\s*[：:][\s。；;，,]*[）)]")
REASON_TRIM = " \t（()）。；;，,"

TRANSITION_EXAMPLE = "- 啟用 → 停用：平台管理者停用（PJ-UC03 第 3 步、3a）"
TRANSITION_EXEMPT = "- 啟用 → 停用：不由 use case 觸發：每晚排程同步 Workspace"
LIFECYCLE_EXAMPLE = {
    "建立": ("- 建立：PJ-UC01 第 4 步", "- 建立：不由 use case 建立：<理由>"),
    "結束": ("- 結束：PJ-UC06 第 2 步", "- 結束：不會結束：<理由>"),
}
LIFECYCLE_EXEMPT = {"建立": NOT_CREATED, "結束": NEVER_ENDS}
SHOWN = 40


def reason(text):
    return text.strip(REASON_TRIM)


def shorten(text):
    return text if len(text) <= SHOWN else text[:SHOWN] + "…"


def link_text(match):
    """Markdown 連結換成連結文字；文字裡沒有編號而目標檔名有，換成目標的編號（[停用帳號](XX-UC02-停用帳號.md)）。"""
    text, target = match.group(1), match.group(2)
    if UC_REF.search(text):
        return text
    m = UC_REF.search(os.path.basename(target))
    return m.group(1) if m else text


def plain(line):
    return MD_LINK.sub(link_text, line.translate(FULLWIDTH_DIGITS))


def references(line):
    """回傳一行裡的 [(use case 編號, [步驟])]；步驟寫成「3」或「3a」。"""
    text = plain(line)
    refs = []
    for m in UC_REF.finditer(text):
        steps = []
        pos = m.end()
        pattern = FIRST_STEP
        while True:
            s = pattern.match(text, pos)
            if not s:
                break
            if s.group(1):
                steps += NUMBER_SPLIT.split(s.group(1))
            else:
                steps.append(s.group(2))
            pos = s.end()
            pattern = NEXT_STEP
        refs.append((m.group(1), steps))
    return refs


# --- use case 檔 ---


def h2_sections(rows):
    """rows 是 unfenced 的 [(行號索引, 行)]；回傳 {二級標題文字: [(行號索引, 行)]}，同名取第一個。"""
    out = {}
    current = None
    for i, line in rows:
        if H1_OR_H2.match(line):
            current = None
            if H2.match(line):
                m = HEADING.match(line)
                title = m.group(1) if m else ""
                if title not in out:
                    out[title] = []
                    current = out[title]
            continue
        if current is not None:
            current.append((i, line))
    return out


def section(sections, prefix):
    """標題以 prefix 開頭的第一節（認法同 story-map-diagram）；沒有回傳空串列。"""
    return next((rows for title, rows in sections.items() if title.startswith(prefix)), [])


class UseCase:
    def __init__(self, rel, text):
        self.rel = rel
        self.lines = text.lstrip("﻿").splitlines()
        self.rows = unfenced(self.lines)
        self.confirmed = confirmed_status_at(self.lines) is not None
        sections = h2_sections(self.rows)
        self.steps = []  # [(行號索引, 步驟號, 內文)]
        for i, line in section(sections, "主流程"):
            m = STEP.match(line)
            if m:
                self.steps.append((i, int(m.group(1)), m.group(2)))
        self.exceptions = []  # [(行號索引, 步驟號, 字母)]
        for i, line in section(sections, "例外流程"):
            m = EXCEPTION.match(line)
            if m:
                self.exceptions.append((i, int(m.group(1)), m.group(2)))

    def step_ids(self):
        ids = [str(n) for _, n, _ in self.steps]
        ids += ["{}{}".format(n, x) for _, n, x in self.exceptions]
        return ids


def load_use_cases(root):
    """回傳 {編號: UseCase}；檔名不合 <編號>-<名稱>.md 的不收。同一編號有兩份取檔名排序的第一份。"""
    use_cases_dir = os.path.join(root, USE_CASES)
    found = {}
    if not os.path.isdir(use_cases_dir):
        return found
    for name in sorted(os.listdir(use_cases_dir)):
        path = os.path.join(use_cases_dir, name)
        if not USE_CASE_FILE.match(name) or not os.path.isfile(path):
            continue
        code = UC_REF.match(name).group(1)
        with open(path, encoding="utf-8", errors="replace") as f:
            found.setdefault(code, UseCase("{}/{}".format(USE_CASES, name), f.read()))
    return found


def step_problems(uc):
    """規則 3 與規則 4 的例外流程那半：主流程每一步想過失敗、例外流程對得到主流程。"""
    problems = []
    numbers = {n for _, n, _ in uc.steps}
    covered = {n for _, n, _ in uc.exceptions}
    for i, n, text in uc.steps:
        if n in covered:
            continue
        m = CANNOT_FAIL.search(text)
        if m and reason(m.group(1)):
            continue
        if m or EMPTY_CANNOT_FAIL.search(text):
            problems.append(
                "use case 主流程的「不會失敗：」沒寫理由：{}:{} 第 {} 步（寫成「（不會失敗：<理由>）」，"
                "例「{}. 系統記下時間（不會失敗：只寫本機記憶體）」）".format(uc.rel, i + 1, n, n)
            )
            continue
        problems.append(
            "use case 主流程這一步沒想過會失敗：{}:{} 第 {} 步（例外流程加一行「- {}a. <會怎麼失敗> → <怎麼處理>」，"
            "或在這一步句尾寫「（不會失敗：<理由>）」）".format(uc.rel, i + 1, n, n)
        )
    have = "、".join(str(n) for n in sorted(numbers)) or "沒有編號步驟"
    for i, n, x in uc.exceptions:
        if n not in numbers:
            problems.append(
                "use case 例外流程對不到主流程的步驟：{}:{} 的 {}{}（主流程有：{}；例外寫成「- <主流程步驟號>a. …」）".format(
                    uc.rel, i + 1, n, x, have
                )
            )
    return problems


def reference_problems(rel, rows, use_cases):
    """規則 4：rows 裡引用的 use case 編號要有檔，帶的步驟要在那份的主流程或例外流程。"""
    problems = []
    for i, line in rows:
        for code, steps in references(line):
            target = use_cases.get(code)
            if target is None:
                problems.append(
                    "引用的 use case 不存在：{}:{} 的 {}（{}/ 沒有 {}-<名稱>.md；編號寫錯就改，還沒寫就先建那份 use case）".format(
                        rel, i + 1, code, USE_CASES, code
                    )
                )
                continue
            ids = target.step_ids()
            for step in steps:
                if step in ids:
                    continue
                problems.append(
                    "引用的 use case 步驟不存在：{}:{} 的 {} {}（{} 的主流程與例外流程有：{}）".format(
                        rel, i + 1, code, step, target.rel, "、".join(ids) or "沒有編號步驟"
                    )
                )
    return problems


# --- 領域模型 ---


def model_sections(rows):
    """回傳 [(標題行索引, 標題, [(行號索引, 行)])]；只收 `## `，到下一個 `#`／`##` 為止。"""
    out = []
    current = None
    for i, line in rows:
        if H1_OR_H2.match(line):
            current = None
            if H2.match(line):
                m = HEADING.match(line)
                title = m.group(1).replace("`", "").strip() if m else ""
                if title:
                    current = []
                    out.append((i, title, current))
            continue
        if current is not None:
            current.append((i, line))
    return out


def transition_items(body):
    """「狀態與轉換：」的項目 [(行號索引, 文字)]：同一行冒號後的值，加上緊接著的清單項（中間可隔空行）。

    縮排的非清單行是上一項的續行，併進上一項；其他不是清單的行結束這一段。只取該節第一個「狀態與轉換：」。
    """
    items = []
    for k, (i, line) in enumerate(body):
        m = TRANSITIONS.match(line)
        if not m:
            continue
        if m.group(1):
            items.append((i, m.group(1)))
        for j, nxt in body[k + 1:]:
            if not nxt.strip():
                continue
            b = BULLET.match(nxt)
            if b:
                items.append((j, b.group(1)))
            elif items and nxt[0] in " \t":
                at, text = items[-1]
                items[-1] = (at, text + " " + nxt.strip())
            else:
                break
        break
    return items


def transition_problems(rel, entity, body):
    problems = []
    for i, text in transition_items(body):
        if not any(a in text for a in ARROWS):
            continue
        exempt = NOT_TRIGGERED.search(text)
        if exempt and not reason(exempt.group(1)):
            problems.append(
                "領域模型的「不由 use case 觸發：」沒寫理由：{}:{}「{}」的「{}」（例「{}」）".format(
                    rel, i + 1, entity, shorten(text), TRANSITION_EXEMPT
                )
            )
            continue
        if exempt or UC_REF.search(plain(text)):
            continue
        problems.append(
            "領域模型的狀態轉換沒有 use case 觸發：{}:{}「{}」的「{}」（引用觸發它的 use case，例「{}」；"
            "不是 use case 觸發的寫「{}」；只引規則編號不算）".format(
                rel, i + 1, entity, shorten(text), TRANSITION_EXAMPLE, TRANSITION_EXEMPT
            )
        )
    return problems


def lifecycle_problems(rel, heading_at, entity, body):
    problems = []
    found = {}
    for i, line in body:
        m = LABEL.match(line)
        if m and m.group(1) not in found:
            found[m.group(1)] = (i, m.group(2))
    for label in ("建立", "結束"):
        example, exempt_example = LIFECYCLE_EXAMPLE[label]
        hint = "例「{}」，不是 use case {}的寫「{}」".format(example, label, exempt_example)
        if label not in found:
            problems.append("領域模型的實體缺「{}：」一行：{}:{}「{}」（加一行，{}）".format(
                label, rel, heading_at + 1, entity, hint
            ))
            continue
        i, value = found[label]
        exempt = LIFECYCLE_EXEMPT[label].match(value)
        if exempt:
            if not reason(exempt.group(1)):
                problems.append("領域模型的「{}：」沒寫理由：{}:{}「{}」（{}）".format(
                    label, rel, i + 1, entity, hint
                ))
            continue
        refs = references(value)
        if any(steps for _, steps in refs):
            continue
        why = "只寫了 use case 編號，沒帶步驟" if refs else "沒引用 use case"
        problems.append("領域模型的「{}：」{}：{}:{}「{}」（{}）".format(
            label, why, rel, i + 1, entity, hint
        ))
    return problems


def check(root, report):
    use_cases = load_use_cases(root)

    model_path = os.path.join(root, DOMAIN_MODEL)
    if os.path.isfile(model_path):
        with open(model_path, encoding="utf-8", errors="replace") as f:
            rows = unfenced(f.read().lstrip("﻿").splitlines())
        for heading_at, entity, body in model_sections(rows):
            for problem in transition_problems(DOMAIN_MODEL, entity, body):
                report.error(problem)
            for problem in lifecycle_problems(DOMAIN_MODEL, heading_at, entity, body):
                report.error(problem)
        for problem in reference_problems(DOMAIN_MODEL, rows, use_cases):
            report.error(problem)

    for code in sorted(use_cases):
        uc = use_cases[code]
        if not uc.confirmed:
            continue
        for problem in step_problems(uc):
            report.error(problem)
        for problem in reference_problems(uc.rel, uc.rows, use_cases):
            report.error(problem)
