"""story-map-diagram：從故事地圖的功能表產生範圍樹狀圖（Mermaid flowchart，由左往右）。

讀 `docs/product/story-map.md` 的功能表、`docs/product/use-cases/` 的檔名與 feature 檔的
use case tag，算出一張樹狀圖，跟 story-map.md 裡的標記區塊比對。

預設 check 模式：不同或沒有區塊就失敗，印出更新指令。`--write`（或環境變數
STORY_MAP_DIAGRAM_WRITE=1）才寫回 story-map.md。沒有 story-map.md 的項目直接通過。
"""

import argparse
import os
import re
import sys

from checks.project_skeleton import (
    FENCE,
    STORY_MAP,
    USE_CASE_TAG,
    USE_CASES,
    feature_scenarios,
    git,
)

WRITE_ENV = "STORY_MAP_DIAGRAM_WRITE"
# 帶 --all-files：不帶時 pre-commit 先 stash 沒 stage 的改動，hook 讀到舊內容
UPDATE_COMMAND = "{}=1 pre-commit run story-map-diagram --all-files".format(WRITE_ENV)
BEGIN = "<!-- story-map-diagram：自動產生，不要手改。更新：{} -->".format(UPDATE_COMMAND)
BEGIN_PREFIX = "<!-- story-map-diagram"
END = "<!-- /story-map-diagram -->"

COLUMNS = ("編號", "模組", "功能", "版本", "對應 use case")
CODE = re.compile(r"[A-Z]+-UC\d+")
H1 = re.compile(r"^ {0,3}#\s+(.*?)\s*#*\s*$")
# 版本欄只取第一個詞：「第二版，2026-12-01 提前做…」→「第二版」
VERSION_SPLIT = re.compile(r"[，,（(；;、：:\s]")
TITLE_SPLIT = re.compile(r"[：:]")
INDENT = "  "
# 會放進文件列印：黑白灰，版本靠框線區分，不靠顏色
FRONTMATTER = (
    "---",
    "config:",
    "  theme: base",
    "  themeVariables:",
    "    fontSize: 15px",
    '    primaryColor: "#ffffff"',
    '    primaryBorderColor: "#525252"',
    '    lineColor: "#525252"',
    '    primaryTextColor: "#000000"',
    "  flowchart:",
    "    curve: step",
    "    wrappingWidth: 420",
    "    nodeSpacing: 14",
    "    rankSpacing: 40",
    "---",
)
CLASS_DEFS = (
    ("root", "fill:#000000,color:#ffffff,stroke:#000000"),
    ("mod", "fill:#e5e5e5,stroke:#000000,color:#000000"),
    ("v1", "fill:#ffffff,stroke:#000000,stroke-width:2px,color:#000000"),
    ("v2", "fill:#ffffff,stroke:#737373,stroke-width:1px,color:#000000"),
    ("unset", "fill:#ffffff,stroke:#000000,stroke-width:1px,stroke-dasharray:6 3,color:#000000"),
    ("todo", "fill:#ffffff,stroke:#a3a3a3,stroke-width:1px,stroke-dasharray:2 2,color:#737373"),
)
FIRST_VERSION = "第一版"
LATER_VERSION = re.compile(r"^第\S+版$")
BOM = "\ufeff"


class StoryMapError(Exception):
    pass


def split_row(line):
    """表格列切成格；`\\|` 不算分隔。"""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", s)]


def is_separator(cells):
    return bool(cells) and all(re.fullmatch(r":?-+:?", c) for c in cells)


def unfenced(lines):
    """回傳 [(行號索引, 行)]，略過 code fence 裡的行與 fence 本身。"""
    out = []
    fence = None
    for i, line in enumerate(lines):
        m = FENCE.match(line)
        if m:
            if fence is None:
                fence = m.group(1)
                continue
            if line.strip().startswith(fence):
                fence = None
                continue
        if fence is None:
            out.append((i, line))
    return out


def parse_title(lines):
    for _, line in unfenced(lines):
        m = H1.match(line)
        if m:
            return TITLE_SPLIT.split(m.group(1), maxsplit=1)[0].strip()
    raise StoryMapError("{} 沒有 H1 標題".format(STORY_MAP))


def parse_features(lines):
    """回傳 [(模組, 功能, 版本, [use case 編號])]，取第一張表頭含 COLUMNS 的表。"""
    rows = unfenced(lines)
    for k, (_, line) in enumerate(rows):
        if not line.lstrip().startswith("|"):
            continue
        header = split_row(line)
        if not all(c in header for c in COLUMNS):
            continue
        if k + 1 >= len(rows) or not is_separator(split_row(rows[k + 1][1])):
            continue
        col = {name: header.index(name) for name in COLUMNS}
        features = []
        for _, body in rows[k + 2:]:
            if not body.lstrip().startswith("|"):
                break
            cells = split_row(body)
            cells += [""] * (len(header) - len(cells))
            codes = list(dict.fromkeys(CODE.findall(cells[col["對應 use case"]])))
            features.append((
                cells[col["模組"]],
                cells[col["功能"]],
                cells[col["版本"]],
                codes,
            ))
        return features
    raise StoryMapError(
        "{} 找不到功能表：表頭要含 {}".format(STORY_MAP, "、".join("「{}」".format(c) for c in COLUMNS))
    )


def first_word(version):
    return VERSION_SPLIT.split(version.strip(), maxsplit=1)[0] or "未定"


def code_key(code):
    prefix, number = code.rsplit("-UC", 1)
    return prefix, int(number)


def use_case_name(code, names):
    """use case 檔名 `<編號>-<名稱>.md` 的名稱部分；找不到回傳 None。"""
    for n in sorted(names):
        if n.endswith(".md") and n.startswith(code + "-"):
            return n[len(code) + 1:-3]
    return None


def scenario_counts(root):
    """回傳 {編號: 場景數}。一個場景有某編號的有效 tag 就算一次；場景大綱算一個。"""
    r = git(root, "ls-files", "-z", "--", "*.feature")
    if r.returncode != 0:
        raise StoryMapError("讀不到 git ls-files：{}".format(r.stderr.strip()))
    counts = {}
    for rel in sorted(p for p in r.stdout.split("\0") if p):
        path = os.path.join(root, rel)
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
        for _, _, tags in feature_scenarios(text):
            for code in {t[1:] for t, _ in tags if USE_CASE_TAG.match(t)}:
                counts[code] = counts.get(code, 0) + 1
    return counts


def version_class(word):
    """第一版 v1；其他「第N版」v2；不是「第N版」的（例「未經版本線」）unset。"""
    if word == FIRST_VERSION:
        return "v1"
    if LATER_VERSION.match(word):
        return "v2"
    return "unset"


def build_tree(title, features, names, counts):
    """回傳 (根, [(模組, [(標題, 第二行, class)])])。"""
    modules = {}
    for module, feature, version, codes in features:
        nodes = modules.setdefault(module, ([], []))
        word = first_word(version)
        if not codes:
            nodes[1].append((feature, "{} · 未展開".format(word), "todo"))
        for code in codes:
            name = use_case_name(code, names) or feature
            card = (
                "{} {}".format(code, name),
                "{} · {} 個場景".format(word, counts.get(code, 0)),
                version_class(word),
            )
            nodes[0].append((code_key(code), card))
    tree = []
    for module, (with_uc, without_uc) in modules.items():
        first = {}
        for key, text in with_uc:
            first.setdefault(key, text)  # 同一個編號寫在多列，取第一列
        texts = [t for _, t in sorted(first.items())] + without_uc
        tree.append((module, texts))
    return title, tree


def escape(text):
    """欄位來的文字轉成 Mermaid 實體：& < > " 不會被當成 HTML 或字串結尾。

    反引號換成單引號（["` 開頭會被當成 markdown 字串）；空字串換成佔位字。
    """
    for ch, entity in (("&", "#amp;"), ("<", "#lt;"), (">", "#gt;"), ('"', "#quot;")):
        text = text.replace(ch, entity)
    return text.replace("`", "'") or "（空）"


def card(title, second=None):
    """節點文字：第一行粗體，第二行一般字；包在 ["…"] 裡。"""
    text = "<b>{}</b>".format(escape(title))
    if second is not None:
        text += "<br/>{}".format(escape(second))
    return '["{}"]'.format(text)


def render(title, tree):
    lines = ["```mermaid"] + list(FRONTMATTER) + ["flowchart LR"]
    lines.append(INDENT + "root{}".format(card(title)))
    for i, (module, _) in enumerate(tree, 1):
        lines.append(INDENT + "m{}{}".format(i, card(module)))
    for i in range(1, len(tree) + 1):
        lines.append(INDENT + "root --- m{}".format(i))
    classes = {}
    n = 0
    for i, (_, cards) in enumerate(tree, 1):
        for head, second, cls in cards:
            n += 1
            lines.append(INDENT + "m{} --- n{}{}".format(i, n, card(head, second)))
            classes.setdefault(cls, []).append("n{}".format(n))
    for name, style in CLASS_DEFS:
        lines.append(INDENT + "classDef {} {}".format(name, style))
    lines.append(INDENT + "class root root")
    if tree:
        lines.append(INDENT + "class {} mod".format(",".join("m{}".format(i) for i in range(1, len(tree) + 1))))
    for name, _ in CLASS_DEFS:
        if name in classes:
            lines.append(INDENT + "class {} {}".format(",".join(classes[name]), name))
    lines.append("```")
    return "\n".join([BEGIN] + lines + [END])


def find_block(lines):
    """回傳區塊的 (起, 迄) 行索引（含迄）；沒有回傳 None。"""
    start = None
    for i, line in enumerate(lines):
        if start is None and line.strip().startswith(BEGIN_PREFIX):
            start = i
        elif start is not None and line.strip() == END:
            return start, i
    if start is not None:
        raise StoryMapError("{} 的圖區塊沒有結尾 {}".format(STORY_MAP, END))
    return None


def insert_at(lines):
    """沒有區塊時插在 H1 之後第一段之後；回傳插入的行索引。"""
    h1 = next((i for i, line in unfenced(lines) if H1.match(line)), None)
    if h1 is None:
        raise StoryMapError("{} 沒有 H1 標題".format(STORY_MAP))
    i = h1 + 1
    while i < len(lines) and not lines[i].strip():
        i += 1
    while i < len(lines) and lines[i].strip():
        i += 1
    return i


def updated_text(text, block):
    lines = text.split("\n")
    span = find_block(lines)
    if span is not None:
        start, end = span
        new = lines[:start] + block.split("\n") + lines[end + 1:]
    else:
        at = insert_at(lines)
        new = lines[:at] + [""] + block.split("\n") + ([""] if at < len(lines) and lines[at].strip() else []) + lines[at:]
    return "\n".join(new)


def current_block(text):
    lines = text.split("\n")
    span = find_block(lines)
    if span is None:
        return None
    return "\n".join(lines[span[0]:span[1] + 1])


def generate(root, text):
    lines = text.split("\n")
    title = parse_title(lines)
    features = parse_features(lines)
    uc_dir = os.path.join(root, USE_CASES)
    names = os.listdir(uc_dir) if os.path.isdir(uc_dir) else []
    return render(*build_tree(title, features, names, scenario_counts(root)))


def run(root, write):
    path = os.path.join(root, STORY_MAP)
    if not os.path.isfile(path):
        return 0
    # BOM 與換行符號拆出來，內部一律用無 BOM、LF 的文字，寫回時照原樣接回
    with open(path, encoding="utf-8", newline="") as f:
        raw = f.read()
    bom = BOM if raw.startswith(BOM) else ""
    newline = "\r\n" if "\r\n" in raw else "\n"
    text = raw[len(bom):].replace("\r\n", "\n")
    try:
        block = generate(root, text)
        existing = current_block(text)
    except StoryMapError as e:
        print(e)
        return 1
    if existing == block:
        return 0
    if write:
        try:
            new = updated_text(text, block)
        except StoryMapError as e:
            print(e)
            return 1
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(bom + new.replace("\n", newline))
        print("已更新 {} 的圖區塊".format(STORY_MAP))
        return 0
    if existing is None:
        print("{} 沒有圖區塊。".format(STORY_MAP))
    else:
        print("{} 的圖區塊跟功能表算出來的不同。".format(STORY_MAP))
    print("更新：{}".format(UPDATE_COMMAND))
    print("算出來的應該是：")
    print(block)
    return 1


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="story-map-diagram",
        description="從 {} 的功能表產生範圍思維導圖，跟檔裡的區塊比對。".format(STORY_MAP),
    )
    parser.add_argument("--root", default=".", help="項目根目錄，預設目前目錄")
    parser.add_argument("--write", action="store_true", help="寫回 story-map.md 的圖區塊")
    args = parser.parse_args(argv)
    write = args.write or os.environ.get(WRITE_ENV) == "1"
    return run(args.root, write)


if __name__ == "__main__":
    sys.exit(main())
