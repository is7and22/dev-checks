"""traceability：從既有連結產生反向索引 docs/product/traceability.md，跟檔案比對。

查一個實體或規則被哪些 use case、feature 場景、規則表的檢查碰到。只讀已經寫在別處的連結，不另外手寫：

- `docs/product/domain-model.md`：fence 外每個 `## ` 標題是一個實體；該節裡出現的規則編號是它的規則
- `docs/product/use-cases/<編號>-<名稱>.md`：「動到的實體與規則：」一行（切法同 project-skeleton）
- `git ls-files '*.feature'` 的場景：tag 含 `@<use case 編號>` 的連到那份 use case，含 `@R-<數字>` 的連到規則
- 規則表（預設 `agent/tests/*/checks.md`、`docs/agents/*/rules*.md`，可用 `--rules-table` 換）：
  表頭有「對應規則」或「承接」欄的表，每列第一欄是檢查編號，那一欄的規則編號連到它；沒有規則表的項目略過

所有清單都排序，換機器跑輸出相同。沒有 domain-model.md 的項目直接通過。
"""

import argparse
import os
import re
import subprocess
import sys

from checks.project_skeleton import (
    DOMAIN_MODEL,
    ENTITIES_LINE,
    FENCE,
    H2,
    HEADING,
    OPEN_PARENS,
    RULE_ID,
    USE_CASES,
    feature_scenarios,
    split_entities,
)
from checks.spec_commit_ref import DEFAULT_RULES_TABLES, glob_regex

OUTPUT = "docs/product/traceability.md"
WRITE_ENV = "TRACEABILITY_WRITE"
UPDATE_COMMAND = "{}=1 pre-commit run traceability --all-files".format(WRITE_ENV)

USE_CASE_FILE = re.compile(r"^([A-Z]+-UC[0-9]+)-(.+)\.md$")
RULE_REF = re.compile(r"(?<![A-Za-z0-9-])((?:[A-Z]+-)*R-[0-9]+)(?![0-9])")
UC_TAG = re.compile(r"^@([A-Z]+-UC[0-9]+)$")
RULE_TAG = re.compile(r"^@((?:[A-Z]+-)*R-[0-9]+)$")
LINK_COLUMNS = ("對應規則", "承接")
CODE_KEY = re.compile(r"(\d+)")


def code_key(code):
    """PR-UC9 排在 PR-UC10 前；R-9 排在 R-10 前。數字相同（R-012 與 R-12）再比原字串，不讓 set 的順序決定。"""
    return [int(p) if p.isdigit() else p for p in CODE_KEY.split(code)], code


def unfenced(text):
    out, fence = [], None
    for line in text.lstrip("﻿").splitlines():
        m = FENCE.match(line)
        if fence is not None:
            if m and line.strip().startswith(fence):
                fence = None
            continue
        if m:
            fence = m.group(1)
            continue
        out.append(line)
    return out


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def git_files(root, *patterns):
    result = subprocess.run(
        ["git", "-c", "core.quotepath=off", "ls-files", "-z", "--", *patterns],
        cwd=root, capture_output=True, check=False,
    )
    if result.returncode != 0:
        return []
    return sorted(p for p in result.stdout.decode("utf-8", "surrogateescape").split("\0") if p)


def short_name(title):
    for paren in OPEN_PARENS:
        title = title.split(paren, 1)[0]
    return title.strip()


def parse_domain_model(text):
    """回傳 [(標題, 規則編號集合)]，照出現順序。"""
    entities = []
    for line in unfenced(text):
        if H2.match(line):
            m = HEADING.match(line)
            title = m.group(1).replace("`", "").strip() if m else ""
            if title:
                entities.append((title, set()))
                continue
        if entities and re.match(r"^ {0,3}#(\s|$)", line):
            entities.append((None, set()))  # H1 結束上一節
            continue
        if entities and entities[-1][0] is not None:
            entities[-1][1].update(RULE_REF.findall(line))
    return [(t, r) for t, r in entities if t is not None]


def parse_use_cases(root):
    """回傳 {編號: (名稱, 相對路徑, [實體或規則項目])}。"""
    uc_dir = os.path.join(root, USE_CASES)
    out = {}
    if not os.path.isdir(uc_dir):
        return out
    for n in sorted(os.listdir(uc_dir)):
        m = USE_CASE_FILE.match(n)
        path = os.path.join(uc_dir, n)
        if not m or not os.path.isfile(path):
            continue
        items = []
        for line in unfenced(read(path)):
            em = ENTITIES_LINE.match(line)
            if em:
                items = split_entities(em.group(1))
                break
        out.setdefault(m.group(1), (m.group(2), "{}/{}".format(USE_CASES, n), items))
    return out


def parse_scenarios(root):
    """回傳 [(檔, 場景名, use case 編號集合, 規則編號集合)]，照檔名再照行號。"""
    out = []
    for rel in git_files(root, "*.feature"):
        path = os.path.join(root, rel)
        if not os.path.isfile(path):
            continue
        for _, name, tags in feature_scenarios(read(path)):
            ucs = {m.group(1) for t, _ in tags for m in [UC_TAG.match(t)] if m}
            rules = {m.group(1) for t, _ in tags for m in [RULE_TAG.match(t)] if m}
            out.append((rel, name, ucs, rules))
    return out


def split_row(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def is_separator(cells):
    return all(re.match(r"^:?-+:?$", c) for c in cells if c) and any(cells)


def parse_rules_tables(root, patterns):
    """回傳 [(檢查編號, 規則表相對路徑, 規則編號集合)]。"""
    regexes = [glob_regex(p) for p in patterns]
    out = []
    for rel in git_files(root):
        if not any(r.match(rel) for r in regexes):
            continue
        path = os.path.join(root, rel)
        if not os.path.isfile(path):
            continue
        lines = unfenced(read(path))
        i = 0
        while i < len(lines):
            if "|" in lines[i] and i + 1 < len(lines) and "|" in lines[i + 1] and is_separator(split_row(lines[i + 1])):
                header = split_row(lines[i])
                cols = [k for k, h in enumerate(header) if h.replace("*", "").strip() in LINK_COLUMNS]
                i += 2
                while i < len(lines) and "|" in lines[i] and lines[i].strip():
                    cells = split_row(lines[i])
                    if cols and cells and cells[0]:
                        rules = set()
                        for k in cols:
                            if k < len(cells):
                                rules.update(RULE_REF.findall(cells[k]))
                        if rules:
                            out.append((cells[0].replace("`", ""), rel, rules))
                    i += 1
                continue
            i += 1
    return out


def build(root, rules_tables):
    model = parse_domain_model(read(os.path.join(root, DOMAIN_MODEL)))
    by_name = {}
    for title, _ in model:
        by_name.setdefault(title, title)
        by_name.setdefault(short_name(title), title)
    use_cases = parse_use_cases(root)
    scenarios = parse_scenarios(root)
    checks = parse_rules_tables(root, rules_tables)

    entity_ucs = {title: set() for title, _ in model}
    entity_rules = {title: set(rules) for title, rules in model}
    rule_ucs, rule_entities, rule_scenarios, rule_checks = {}, {}, {}, {}

    for title, rules in model:
        for r in rules:
            rule_entities.setdefault(r, set()).add(title)
    for code, (_, _, items) in use_cases.items():
        for item in items:
            if RULE_ID.match(item):
                rule_ucs.setdefault(item, set()).add(code)
            elif item in by_name:
                entity_ucs[by_name[item]].add(code)
    uc_scenarios = {}
    for rel, name, ucs, rules in scenarios:
        for code in ucs:
            uc_scenarios.setdefault(code, []).append((rel, name))
        for r in rules:
            rule_scenarios.setdefault(r, []).append((rel, name))
    for check_id, rel, rules in checks:
        for r in rules:
            rule_checks.setdefault(r, set()).add((check_id, rel))

    order = {title: i for i, (title, _) in enumerate(model)}
    all_rules = set(rule_entities) | set(rule_ucs) | set(rule_scenarios) | set(rule_checks)

    def uc_label(code):
        return "use case：{} {}".format(code, use_cases[code][0])

    def scenario_lines(items, indent):
        return ["{}- 場景：{}「{}」".format(indent, rel, name) for rel, name in dedupe(items)]

    lines = [
        "# 反向索引",
        "",
        "<!-- traceability：自動產生，不要手改。更新：{} -->".format(UPDATE_COMMAND),
        "",
        "查一個實體或規則被哪些 use case、場景、檢查碰到。來源：{}、{}/ 的「動到的實體與規則：」、"
        "feature 檔的 @use case 與 @規則 標籤、規則表的「對應規則」或「承接」欄。".format(DOMAIN_MODEL, USE_CASES),
        "",
        "## 實體",
    ]
    for title, _ in model:
        lines += ["", "### " + title, ""]
        rules = sorted(entity_rules[title], key=code_key)
        ucs = sorted(entity_ucs[title], key=code_key)
        if rules:
            lines.append("- 規則：" + "、".join(rules))
        if not ucs:
            lines.append("- use case：無")
        for code in ucs:
            lines.append("- " + uc_label(code))
            lines += scenario_lines(uc_scenarios.get(code, []), "  ")
    lines += ["", "## 規則"]
    if not all_rules:
        lines += ["", "（沒有規則編號）"]
    for r in sorted(all_rules, key=code_key):
        lines += ["", "### " + r, ""]
        ents = sorted(rule_entities.get(r, ()), key=order.__getitem__)
        if ents:
            lines.append("- 實體：" + "、".join(ents))
        for code in sorted(rule_ucs.get(r, ()), key=code_key):
            lines.append("- " + uc_label(code))
        lines += scenario_lines(rule_scenarios.get(r, []), "")
        for check_id, rel in sorted(rule_checks.get(r, ()), key=lambda c: (c[1], code_key(c[0]))):
            lines.append("- 檢查：{} {}".format(rel, check_id))
    lines += ["", "<!-- /traceability -->", ""]
    return "\n".join(lines)


def dedupe(items):
    seen, out = set(), []
    for item in sorted(items, key=lambda x: x[0]):
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def run(root, write, rules_tables):
    if not os.path.isfile(os.path.join(root, DOMAIN_MODEL)):
        return 0
    expected = build(root, rules_tables)
    path = os.path.join(root, OUTPUT)
    current = None
    if os.path.isfile(path):
        with open(path, encoding="utf-8", newline="") as f:
            current = f.read()
    if current == expected:
        return 0
    if write:
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(expected)
        print("已更新 {}".format(OUTPUT))
        return 0
    print("{} {}".format(OUTPUT, "不存在" if current is None else "跟領域模型、use case、feature 與規則表算出來的不同"))
    print("更新：{}".format(UPDATE_COMMAND))
    return 1


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="traceability",
        description="從領域模型、use case、feature 與規則表產生 {}，跟檔案比對。".format(OUTPUT),
    )
    parser.add_argument("--root", default=".", help="項目根目錄，預設目前目錄")
    parser.add_argument("--write", action="store_true", help="寫回 {}".format(OUTPUT))
    parser.add_argument(
        "--rules-table", action="append", default=None, metavar="GLOB",
        help="規則表的路徑（glob，可給多次）；給了就取代預設的 {}".format("、".join(DEFAULT_RULES_TABLES)),
    )
    args = parser.parse_args(argv)
    write = args.write or os.environ.get(WRITE_ENV) == "1"
    tables = args.rules_table if args.rules_table else list(DEFAULT_RULES_TABLES)
    return run(args.root, write, tables)


if __name__ == "__main__":
    sys.exit(main())
