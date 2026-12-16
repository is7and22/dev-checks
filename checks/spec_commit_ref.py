"""spec-commit-ref：commit 動到規格檔時，訊息要帶單號、規則編號或 use case 編號。

commit-msg 階段跑：pre-commit 把訊息檔的路徑傳進來；要 commit 的檔從 index 取
（`git diff --cached`，`git commit -a` 或帶路徑時 git 讓 GIT_INDEX_FILE 指向暫存 index，照樣對）。

規格檔：
- `docs/product/use-cases/` 底下的檔
- `*.feature`（任何目錄）
- 規則表：預設 `docs/agents/*/rules*.md` 與 `agent/tests/*/checks.md`；給 `--rules-table` 就換成給的

自動產生的區塊（`<!-- <名稱>：自動產生 …` 到 `<!-- /<名稱> -->`）、空行、行尾空白的變化不算動到。
merge commit 不查（帶進來的 commit 各自查過）。
"""

import argparse
import os
import re
import subprocess
import sys

USE_CASES = "docs/product/use-cases/**"
FEATURES = "**/*.feature"
DEFAULT_RULES_TABLES = ("docs/agents/*/rules*.md", "agent/tests/*/checks.md")

# 單子檔名的日期與主題（2026-12-17-spec-landing）、規則編號（R-012、AIDE-R-024）、use case 編號（PR-UC03）
TICKET_REF = re.compile(r"\d{4}-\d{2}-\d{2}-[^\s/，。、；：）)]+")
RULE_REF = re.compile(r"(?<![A-Za-z0-9-])(?:[A-Z]+-)*R-\d+(?![0-9])")
USE_CASE_REF = re.compile(r"(?<![A-Za-z0-9-])[A-Z]+-UC\d+(?![0-9])")

GENERATED_BEGIN = re.compile(r"^<!--\s*([A-Za-z0-9_-]+)\s*[：:]\s*自動產生")
SCISSORS = "# ------------------------ >8 ------------------------"


def glob_regex(pattern):
    """`**` 跨目錄（`**/` 也可以是零層），`*` 不跨 `/`，`?` 一個字。"""
    out, i = [], 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif pattern[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pattern[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return re.compile("^" + "".join(out) + "$")


def is_spec(path, patterns):
    return any(p.match(path) for p in patterns)


def git(root, *args, check=True):
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, check=False)
    if check and result.returncode != 0:
        raise RuntimeError(result.stderr.decode("utf-8", "replace").strip())
    return result


def staged_paths(root):
    out = git(root, "diff", "--cached", "--name-only", "--no-renames", "-z").stdout
    return [p for p in out.decode("utf-8", "surrogateescape").split("\0") if p]


def blob(root, spec):
    result = git(root, "show", spec, check=False)
    if result.returncode != 0:
        return None
    return result.stdout.decode("utf-8", "replace")


def meaningful_lines(text):
    """去掉自動產生的區塊、空行與行尾空白；None（檔不存在）當成空的。"""
    out, inside = [], None
    for line in (text or "").lstrip("﻿").splitlines():
        stripped = line.strip()
        if inside is not None:
            if stripped == "<!-- /{} -->".format(inside):
                inside = None
            continue
        m = GENERATED_BEGIN.match(stripped)
        if m:
            inside = m.group(1)
            continue
        if stripped:
            out.append(line.rstrip())
    return out


def has_head(root):
    return git(root, "rev-parse", "--verify", "-q", "HEAD", check=False).returncode == 0


def changed_specs(root, patterns):
    """動到規格內容的檔（只改自動產生區塊、空行、行尾空白的不算）。"""
    head = has_head(root)
    changed = []
    for path in staged_paths(root):
        if not is_spec(path, patterns):
            continue
        old = blob(root, "HEAD:" + path) if head else None
        new = blob(root, ":" + path)
        if old is None or new is None or meaningful_lines(old) != meaningful_lines(new):
            changed.append(path)
    return changed


def message_body(text):
    """git 會去掉的部分不算：`#` 開頭的註解行、`--verbose` 剪刀線以下的 diff。"""
    lines = []
    for line in text.splitlines():
        if line.rstrip() == SCISSORS:
            break
        if line.startswith("#"):
            continue
        lines.append(line)
    return "\n".join(lines)


def has_reference(message):
    return any(p.search(message) for p in (TICKET_REF, RULE_REF, USE_CASE_REF))


def in_merge(root):
    result = git(root, "rev-parse", "--git-path", "MERGE_HEAD", check=False)
    if result.returncode != 0:
        return False
    path = result.stdout.decode("utf-8", "replace").strip()
    return os.path.exists(os.path.join(root, path))


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="spec-commit-ref",
        description="commit 動到 use case、feature 或規則表時，訊息要帶單子檔名（2026-12-17-xxx）、"
        "規則編號（R-012）或 use case 編號（PR-UC03）。",
    )
    parser.add_argument("--root", default=".", help="repo 根目錄，預設目前目錄")
    parser.add_argument(
        "--rules-table", action="append", default=None, metavar="GLOB",
        help="規則表的路徑（glob，可給多次）；給了就取代預設的 {}".format("、".join(DEFAULT_RULES_TABLES)),
    )
    parser.add_argument("filenames", nargs="*", help="commit 訊息檔（pre-commit 在 commit-msg 階段傳進來）")
    args = parser.parse_args(argv)

    if not args.filenames:
        print("spec-commit-ref 沒收到 commit 訊息檔：要在 commit-msg 階段跑（stages: [commit-msg]），"
              "並裝 commit-msg hook：pre-commit install --hook-type commit-msg")
        return 2
    root = args.root
    try:
        if in_merge(root):
            return 0
        tables = args.rules_table if args.rules_table else list(DEFAULT_RULES_TABLES)
        patterns = [glob_regex(p) for p in (USE_CASES, FEATURES, *tables)]
        changed = changed_specs(root, patterns)
    except (RuntimeError, OSError) as e:
        print("spec-commit-ref 讀不到 git：{}".format(e))
        return 1
    if not changed:
        return 0
    with open(args.filenames[0], encoding="utf-8", errors="replace") as f:
        message = message_body(f.read())
    if has_reference(message):
        return 0
    print("commit 動到規格，訊息要帶單子檔名（例 2026-12-17-spec-landing）、規則編號（例 R-012）或 use case 編號（例 PR-UC03）：")
    for path in changed:
        print("  " + path)
    print("之後改這些檔的人，靠訊息裡的編號找回為什麼改。只重產自動產生的區塊不用帶。")
    return 1


if __name__ == "__main__":
    sys.exit(main())
