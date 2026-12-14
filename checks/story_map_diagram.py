"""story-map-diagram：從故事地圖與 use case 產生兩層範圍圖。

第一層：`docs/product/story-map.md` 的「<角色>的地圖」表（欄＝活動、列＝版本）配上功能表、
use case 檔名與 feature 檔的場景數，畫成故事地圖格子，寫成 `docs/product/story-map.svg`；
story-map.md 的圖區塊只放指到它的一行。

第二層：每份 use case 檔的主流程與例外流程畫成 Mermaid flowchart TD（活動圖畫法：例外畫成菱形分岔），
寫進該檔「## 主流程」之前的圖區塊，圖下一行圖例。沒有主流程段的 use case 檔略過。

預設 check 模式：算出來的跟檔案不同、或區塊與 SVG 不在，就失敗並印出更新指令。`--write`
（或環境變數 STORY_MAP_DIAGRAM_WRITE=1）才寫檔。沒有 story-map.md 的項目直接通過。
"""

import argparse
import html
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
STORY_MAP_SVG = "docs/product/story-map.svg"
SVG_LINK = "![故事地圖](story-map.svg)"
MAIN_FLOW = "## 主流程"

COLUMNS = ("編號", "模組", "功能", "版本", "對應 use case")
ACTIVITY = "活動"
UC_CODE = re.compile(r"[A-Z]+-UC\d+")
FEATURE_CODE = re.compile(r"[A-Z]+-F\d+")
H1 = re.compile(r"^ {0,3}#\s+(.*?)\s*#*\s*$")
HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
ROLE_MAP = re.compile(r"^(.+?)的地圖$")
# 版本欄只取第一個詞：「第二版，2026-12-01 提前做…」→「第二版」
VERSION_SPLIT = re.compile(r"[，,（(；;、：:\s]")
TITLE_SPLIT = re.compile(r"[：:]")
FIRST_VERSION = "第一版"
NUMBERED_VERSION = re.compile(r"^第\S+版$")
STEP = re.compile(r"^ {0,3}(\d+)\.\s+(.+?)\s*$")
EXCEPTION = re.compile(r"^ {0,3}[-*]\s+(\d+)([a-z])\.\s*(.+?)\s*$")
BOM = "﻿"
INDENT = "  "

# 第一層的版面（照草稿）
FONT = "Noto Sans CJK TC, Heiti TC, PingFang TC, sans-serif"
CARD_W, CARD_H, CARD_GAP = 230, 62, 14
COL_GAP = 44
LEFT, LABEL_X = 110, 20
HEADER_Y, HEADER_H = 42, 40
ROW_Y, ROW_STEP = 100, 88
RIGHT_PAD, BOTTOM_PAD = 34, 30
PAD_X = 12

# 第二層的版面與樣式（黑白灰，要能列印）
FLOW_FRONTMATTER = (
    "---",
    "config:",
    "  theme: base",
    "  themeVariables:",
    "    fontSize: 14px",
    '    primaryColor: "#ffffff"',
    '    primaryBorderColor: "#000000"',
    '    lineColor: "#525252"',
    '    primaryTextColor: "#000000"',
    "  flowchart:",
    "    curve: linear",
    "    wrappingWidth: 300",
    "---",
)
FLOW_CLASS_DEFS = (
    ("main", "stroke:#000,stroke-width:2px"),
    ("ex", "fill:#f2f2f2,stroke:#737373"),
)
FLOW_LEGEND = ("圖例：粗黑框是主流程的步驟；菱形是例外的條件，「是」走到灰框，「否」往下接下一個條件或下一步；"
               "灰框是例外的處理，前面是例外編號")


class StoryMapError(Exception):
    pass


# ---------- 共用：表格、fence、區塊 ----------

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


def table_at(rows, k):
    """rows[k] 是表頭時回傳 (表頭, [列])；不是表回傳 None。"""
    if not rows[k][1].lstrip().startswith("|"):
        return None
    if k + 1 >= len(rows) or not is_separator(split_row(rows[k + 1][1])):
        return None
    header = split_row(rows[k][1])
    body = []
    for _, line in rows[k + 2:]:
        if not line.lstrip().startswith("|"):
            break
        cells = split_row(line)
        body.append(cells + [""] * (len(header) - len(cells)))
    return header, body


def find_block(lines, rel):
    """回傳區塊的 (起, 迄) 行索引（含迄）；沒有回傳 None。"""
    start = None
    for i, line in enumerate(lines):
        if start is None and line.strip().startswith(BEGIN_PREFIX):
            start = i
        elif start is not None and line.strip() == END:
            return start, i
    if start is not None:
        raise StoryMapError("{} 的圖區塊沒有結尾 {}".format(rel, END))
    return None


def put_block(text, block, rel, insert_at):
    """有區塊就原地換掉；沒有就在 insert_at(lines) 回傳的位置插入，前後留空行。"""
    lines = text.split("\n")
    span = find_block(lines, rel)
    if span is not None:
        start, end = span
        new = lines[:start] + block.split("\n") + lines[end + 1:]
    else:
        at = insert_at(lines)
        before = [""] if at > 0 and lines[at - 1].strip() else []
        after = [""] if at < len(lines) and lines[at].strip() else []
        new = lines[:at] + before + block.split("\n") + after + lines[at:]
    return "\n".join(new)


def wrap_block(body):
    return "\n".join([BEGIN] + body + [END])


def read_doc(path):
    """回傳 (BOM, 換行符號, 無 BOM 且換成 LF 的文字)；寫回時照原樣接回。"""
    with open(path, encoding="utf-8", newline="") as f:
        raw = f.read()
    bom = BOM if raw.startswith(BOM) else ""
    newline = "\r\n" if "\r\n" in raw else "\n"
    return bom, newline, raw[len(bom):].replace("\r\n", "\n")


def write_doc(path, bom, newline, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(bom + text.replace("\n", newline))


# ---------- 來源：功能表、角色地圖、use case 檔、場景數 ----------

def parse_title(lines):
    for _, line in unfenced(lines):
        m = H1.match(line)
        if m:
            return TITLE_SPLIT.split(m.group(1), maxsplit=1)[0].strip()
    raise StoryMapError("{} 沒有 H1 標題".format(STORY_MAP))


def feature_table(lines):
    """回傳功能表的 (表頭, [列])：第一張表頭含 COLUMNS 的表。"""
    rows = unfenced(lines)
    for k in range(len(rows)):
        table = table_at(rows, k)
        if table is not None and all(c in table[0] for c in COLUMNS):
            return table
    raise StoryMapError(
        "{} 找不到功能表：表頭要含 {}".format(STORY_MAP, "、".join("「{}」".format(c) for c in COLUMNS))
    )


def parse_features(lines):
    """回傳 {功能編號: (功能, 版本, [use case 編號])}。"""
    header, body = feature_table(lines)
    col = {name: header.index(name) for name in COLUMNS}
    features = {}
    for cells in body:
        code = cells[col["編號"]]
        codes = list(dict.fromkeys(UC_CODE.findall(cells[col["對應 use case"]])))
        features.setdefault(code, (cells[col["功能"]], cells[col["版本"]], codes))
    return features


def parse_feature_places(lines):
    """回傳 [(功能編號, 活動, 版本欄第一個詞)]，照功能表的列序；同一編號只取第一列。"""
    header, body = feature_table(lines)
    if ACTIVITY not in header:
        raise StoryMapError("{} 的功能表沒有「{}」欄：要靠它檢查角色地圖有沒有漏列功能".format(STORY_MAP, ACTIVITY))
    code_col, act_col, ver_col = header.index("編號"), header.index(ACTIVITY), header.index("版本")
    places = []
    seen = set()
    for cells in body:
        code = cells[code_col]
        if code in seen:
            continue
        seen.add(code)
        places.append((code, cells[act_col], first_word(cells[ver_col])))
    return places


def parse_role_maps(lines):
    """回傳每張角色地圖 [(角色, [活動], [(版本列名, [[功能編號] 每個活動一格])])]，照出現順序。

    角色地圖是標題寫「<角色>的地圖」的段落底下第一張表；表頭第一欄是角色，其後是活動。
    """
    rows = unfenced(lines)
    maps = []
    for k, (_, line) in enumerate(rows):
        m = HEADING.match(line)
        if not m or not ROLE_MAP.match(m.group(2)):
            continue
        for j in range(k + 1, len(rows)):
            if HEADING.match(rows[j][1]):
                break
            table = table_at(rows, j)
            if table is None:
                continue
            header, body = table
            activities = header[1:]
            grid = [
                (cells[0], [FEATURE_CODE.findall(c) for c in cells[1:len(header)]])
                for cells in body
            ]
            maps.append((header[0], activities, grid))
            break
    if not maps:
        raise StoryMapError("{} 找不到「<角色>的地圖」表：標題寫「<角色>的地圖」，底下放一張表".format(STORY_MAP))
    return maps


def parse_role_map(lines):
    """第一張角色地圖；第一層的圖只畫這張。"""
    return parse_role_maps(lines)[0]


def missing_from_role_maps(places, maps):
    """功能表每個功能，角色地圖至少要有一格列它；回傳漏列的說明行。

    格子由功能的活動（表頭）與版本（列名）決定，任一張角色地圖有就算。版本在有這個活動的
    地圖都沒有對應的列（「未定」「已下架」、沒開列的「第三版」）時，這個活動欄任一列都算。
    活動不在任何角色地圖的表頭、或活動欄空白，都算漏列。
    """
    problems = []
    for code, activity, version in places:
        what = "{}（活動「{}」、版本「{}」）".format(code, activity, version)
        if not activity:
            problems.append("功能表的 {} 活動欄空白：寫上它在角色地圖的哪個活動".format(code))
            continue
        columns = [(role, activities.index(activity), grid)
                   for role, activities, grid in maps if activity in activities]
        if not columns:
            problems.append("{}的活動不在任何角色地圖的表頭：加進某張「<角色>的地圖」的表頭並列進格子，"
                            "或改功能表的活動欄".format(what))
            continue
        cells = [(role, label, row[k]) for role, k, grid in columns for label, row in grid if label == version]
        if cells:
            if not any(code in codes for _, _, codes in cells):
                where = "或".join("「{}的地圖」{}列「{}」格".format(role, label, activity) for role, label, _ in cells)
                problems.append("{}角色地圖沒列：加進{}".format(what, where))
            continue
        if not any(code in row[k] for _, k, grid in columns for _, row in grid):
            where = "或".join("「{}的地圖」「{}」欄".format(role, activity) for role, _, _ in columns)
            problems.append("{}角色地圖沒列：沒有「{}」列，加進{}任一列".format(what, version, where))
    return problems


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


# ---------- 第一層：故事地圖 SVG ----------

def card_style(version):
    """回傳 (樣式, 第二行附註)。第一版粗框；其他「第N版」細框；不是「第N版」開頭的虛線框。"""
    word = first_word(version)
    if word == FIRST_VERSION:
        return "v1", ""
    if NUMBERED_VERSION.match(word):
        return "v2", ""
    return "unset", "（版本未定）"


def build_cards(feature_codes, features, names, counts):
    """一格的卡片：[(第一行, 第二行, 樣式)]。照格內功能的順序，同一功能的 use case 照編號數字序。"""
    cards = []
    for fcode in feature_codes:
        if fcode not in features:
            raise StoryMapError("{} 的地圖寫了 {}，功能表沒有這個編號".format(STORY_MAP, fcode))
        name, version, codes = features[fcode]
        if not codes:
            cards.append((name, "未展開", "todo"))
            continue
        style, note = card_style(version)
        for code in sorted(codes, key=code_key):
            title = "{} {}".format(code, use_case_name(code, names) or name)
            cards.append((title, "{} 個場景{}".format(counts.get(code, 0), note), style))
    return cards


def text_width(text, size):
    """估字寬：全形字一個字級寬，半形約 0.6。"""
    return sum(size if ord(ch) > 0x2E7F else size * 0.6 for ch in text)


def svg_text(x, y, text, size, bold=False, fill="#000", anchor=None, max_width=None):
    attrs = ['x="{}"'.format(x), 'y="{}"'.format(y), 'font-family="{}"'.format(FONT),
             'font-size="{}"'.format(size)]
    if bold:
        attrs.append('font-weight="bold"')
    attrs.append('fill="{}"'.format(fill))
    if anchor:
        attrs.append('text-anchor="{}"'.format(anchor))
    if max_width is not None and text_width(text, size) > max_width:
        # 放不下就壓縮字距與字形，不換行、不截字
        attrs.append('textLength="{}" lengthAdjust="spacingAndGlyphs"'.format(max_width))
    return "<text {}>{}</text>".format(" ".join(attrs), html.escape(text, quote=False))


CARD_STROKE = {
    "v1": 'stroke="#000" stroke-width="2"',
    "v2": 'stroke="#000" stroke-width="1"',
    "unset": 'stroke="#000" stroke-width="1" stroke-dasharray="7 4"',
    "todo": 'stroke="#999" stroke-width="1" stroke-dasharray="3 3"',
}


def render_svg(title, role, activities, grid):
    """grid：[(版本列名, [[卡片] 每個活動一格])]。"""
    # 每欄寬度跟著該欄最多的卡片數延展，活動標題跟著同寬
    per_col = [max([len(cells[k]) for _, cells in grid] + [1]) for k in range(len(activities))]
    widths = [n * CARD_W + (n - 1) * CARD_GAP for n in per_col]
    xs = []
    x = LEFT
    for w in widths:
        xs.append(x)
        x += w + COL_GAP
    width = (xs[-1] + widths[-1] if xs else LEFT) + RIGHT_PAD
    height = ROW_Y + len(grid) * ROW_STEP - (ROW_STEP - CARD_H) + BOTTOM_PAD

    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="{}" height="{}" viewBox="0 0 {} {}">'.format(
        width, height, width, height)]
    out.append('<rect width="100%" height="100%" fill="#fff"/>')
    out.append(svg_text(LABEL_X, 30, "{}：故事地圖（{}）".format(title, role), 18, bold=True))
    for x, w, name in zip(xs, widths, activities):
        out.append('<rect x="{}" y="{}" width="{}" height="{}" fill="#000"/>'.format(x, HEADER_Y, w, HEADER_H))
        out.append(svg_text(x + w // 2, HEADER_Y + 26, name, 15, fill="#fff", anchor="middle",
                            max_width=w - 2 * PAD_X))
    for r, (label, cells) in enumerate(grid):
        y = ROW_Y + r * ROW_STEP
        if r == 1:
            line_y = y - (ROW_STEP - CARD_H) // 2
            out.append('<line x1="{}" y1="{}" x2="{}" y2="{}" stroke="#000" stroke-dasharray="10 5"/>'.format(
                LABEL_X, line_y, width - 10, line_y))
            # 字放左側空白處，放右端會壓到最右欄的卡片
            out.append(svg_text(LABEL_X, line_y - 6, "第一版範圍線", 11))
        out.append(svg_text(LABEL_X, y + 36, label, 14, bold=True, max_width=LEFT - LABEL_X - 8))
        for x, cards in zip(xs, cells):
            for i, (head, second, style) in enumerate(cards):
                cx = x + i * (CARD_W + CARD_GAP)
                fill = "#777" if style == "todo" else "#000"
                out.append('<rect x="{}" y="{}" width="{}" height="{}" fill="#fff" {}/>'.format(
                    cx, y, CARD_W, CARD_H, CARD_STROKE[style]))
                out.append(svg_text(cx + PAD_X, y + 26, head, 14, bold=True, fill=fill,
                                    max_width=CARD_W - 2 * PAD_X))
                out.append(svg_text(cx + PAD_X, y + 48, second, 12, fill=fill,
                                    max_width=CARD_W - 2 * PAD_X))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def story_map_insert_at(lines):
    """story-map.md 沒有區塊時插在 H1 之後第一段之後。"""
    h1 = next((i for i, line in unfenced(lines) if H1.match(line)), None)
    if h1 is None:
        raise StoryMapError("{} 沒有 H1 標題".format(STORY_MAP))
    i = h1 + 1
    while i < len(lines) and not lines[i].strip():
        i += 1
    while i < len(lines) and lines[i].strip():
        i += 1
    return i


# ---------- 第二層：use case 流程圖 ----------

def escape(text):
    """欄位來的文字轉成 Mermaid 實體：& < > " 不會被當成 HTML 或字串結尾。

    反引號換成單引號（["` 開頭會被當成 markdown 字串）；空字串換成佔位字。
    """
    for ch, entity in (("&", "#amp;"), ("<", "#lt;"), (">", "#gt;"), ('"', "#quot;")):
        text = text.replace(ch, entity)
    return text.replace("`", "'") or "（空）"


def section(lines, prefix):
    """回傳標題以 prefix 開頭的二級段落內容行（到下一個同級或更高標題為止）；沒有回傳 None。"""
    rows = unfenced(lines)
    for k, (_, line) in enumerate(rows):
        m = HEADING.match(line)
        if m and len(m.group(1)) == 2 and ("## " + m.group(2)).startswith(prefix):
            body = []
            for _, nxt in rows[k + 1:]:
                h = HEADING.match(nxt)
                if h and len(h.group(1)) <= 2:
                    break
                body.append(nxt)
            return body
    return None


def field(lines, name):
    """use case 開頭的「- <名稱>：<值>」；沒有回傳 None。"""
    pattern = re.compile(r"^ {0,3}[-*]\s+" + re.escape(name) + r"\s*[：:]\s*(.+?)\s*$")
    for _, line in unfenced(lines):
        m = pattern.match(line)
        if m:
            return m.group(1)
    return None


def use_case_flow(rel, code, name, lines):
    """回傳 flowchart 的行；沒有主流程段回傳 None。"""
    main = section(lines, MAIN_FLOW)
    if main is None:
        return None
    steps = [(int(m.group(1)), m.group(2)) for m in map(STEP.match, main) if m]
    if not steps:
        raise StoryMapError("{} 的主流程沒有編號步驟（寫成「1. …」）".format(rel))
    numbers = {n for n, _ in steps}
    exceptions = []
    for line in section(lines, "## 例外流程") or []:
        m = EXCEPTION.match(line)
        if not m:
            continue
        step, letter, text = int(m.group(1)), m.group(2), m.group(3)
        if step not in numbers:
            raise StoryMapError("{} 的例外 {}{} 對不到主流程步驟 {}".format(rel, step, letter, step))
        cause, _, result = (part.strip() for part in text.partition("→"))
        exceptions.append((step, letter, cause, result))
    exceptions.sort(key=lambda e: (e[0], e[1]))
    ids = ["x{}{}".format(s, l) for s, l, _, _ in exceptions]
    if len(set(ids)) != len(ids):
        raise StoryMapError("{} 的例外流程編號重複".format(rel))

    start = "<b>{} {}</b>".format(escape(code), escape(name))
    pre = field(lines, "前置條件")
    if pre:
        start += "<br/>前置：{}".format(escape(pre))
    done = field(lines, "完成後狀態")
    end = "完成：{}".format(escape(done)) if done else "完成"

    out = ["```mermaid"] + list(FLOW_FRONTMATTER) + ["flowchart TD"]
    out.append(INDENT + 'S(["{}"])'.format(start))
    for n, text in steps:
        out.append(INDENT + 's{}["{} {}"]'.format(n, n, escape(text)))
    out.append(INDENT + 'E(["{}"])'.format(end))
    for (step, letter, cause, result), xid in zip(exceptions, ids):
        out.append(INDENT + 'd{}{}{{"{}"}}'.format(step, letter, question(cause)))
        label = "{}{}".format(step, letter)
        if result:
            label += " {}".format(escape(result))
        out.append(INDENT + '{}["{}"]'.format(xid, label))
    # 步 n 之後依字母串菱形：是→處理框，否→下一個菱形，最後一個否→下一步（或完成）
    nodes = ["s{}".format(n) for n, _ in steps] + ["E"]
    out.append(INDENT + "S --> s{}".format(steps[0][0]))
    for k, (n, _) in enumerate(steps):
        decisions = [(s, l) for s, l, _, _ in exceptions if s == n]
        if not decisions:
            out.append(INDENT + "s{} --> {}".format(n, nodes[k + 1]))
            continue
        out.append(INDENT + "s{} --> d{}{}".format(n, *decisions[0]))
        for j, (s, l) in enumerate(decisions):
            out.append(INDENT + "d{}{} -->|是| x{}{}".format(s, l, s, l))
            nxt = "d{}{}".format(*decisions[j + 1]) if j + 1 < len(decisions) else nodes[k + 1]
            out.append(INDENT + "d{}{} -->|否| {}".format(s, l, nxt))
    for cls, style in FLOW_CLASS_DEFS:
        out.append(INDENT + "classDef {} {}".format(cls, style))
    out.append(INDENT + "class {} main".format(",".join("s{}".format(n) for n, _ in steps)))
    if ids:
        out.append(INDENT + "class {} ex".format(",".join(ids)))
    out.append("```")
    out.append("")
    out.append(FLOW_LEGEND)
    return out


def question(cause):
    """菱形的字：條件加「？」；原本就以問號結尾的不重複加。"""
    text = escape(cause)
    return text if text.endswith(("？", "?")) else text + "？"


def main_flow_insert_at(lines):
    """use case 檔沒有區塊時插在「## 主流程」之前。"""
    for i, line in unfenced(lines):
        m = HEADING.match(line)
        if m and len(m.group(1)) == 2 and ("## " + m.group(2)).startswith(MAIN_FLOW):
            return i
    raise StoryMapError("找不到「{}」".format(MAIN_FLOW))


# ---------- 組起來 ----------

def expected_files(root):
    """回傳 [(相對路徑, 絕對路徑, BOM, 換行, 現在的文字或 None, 應該的文字)]。"""
    sm_path = os.path.join(root, STORY_MAP)
    bom, newline, text = read_doc(sm_path)
    lines = text.split("\n")
    title = parse_title(lines)
    features = parse_features(lines)
    maps = parse_role_maps(lines)
    role, activities, rows = maps[0]
    uc_dir = os.path.join(root, USE_CASES)
    names = sorted(os.listdir(uc_dir)) if os.path.isdir(uc_dir) else []
    counts = scenario_counts(root)

    grid = [(label, [build_cards(codes, features, names, counts) for codes in cells]) for label, cells in rows]
    for other_role, _, other_rows in maps[1:]:
        for _, cells in other_rows:
            for fcode in (c for codes in cells for c in codes):
                if fcode not in features:
                    raise StoryMapError("{} 的「{}的地圖」寫了 {}，功能表沒有這個編號".format(STORY_MAP, other_role, fcode))
    missing = missing_from_role_maps(parse_feature_places(lines), maps)
    if missing:
        raise StoryMapError("\n".join(["{} 的角色地圖漏列功能表的功能：".format(STORY_MAP)]
                                       + ["- " + p for p in missing]))
    files = []
    svg_path = os.path.join(root, STORY_MAP_SVG)
    current_svg = None
    if os.path.isfile(svg_path):
        with open(svg_path, encoding="utf-8", newline="") as f:
            current_svg = f.read()
    files.append((STORY_MAP_SVG, svg_path, "", "\n", current_svg, render_svg(title, role, activities, grid)))
    block = wrap_block([SVG_LINK])
    files.append((STORY_MAP, sm_path, bom, newline, text, put_block(text, block, STORY_MAP, story_map_insert_at)))

    for n in names:
        m = re.match(r"^({})-(.+)\.md$".format(UC_CODE.pattern), n)
        if not m:
            continue
        rel = "{}/{}".format(USE_CASES, n)
        path = os.path.join(uc_dir, n)
        if not os.path.isfile(path):
            continue
        ubom, unl, utext = read_doc(path)
        flow = use_case_flow(rel, m.group(1), m.group(2), utext.split("\n"))
        if flow is None:
            continue
        files.append((rel, path, ubom, unl, utext, put_block(utext, wrap_block(flow), rel, main_flow_insert_at)))
    return files


def run(root, write):
    if not os.path.isfile(os.path.join(root, STORY_MAP)):
        return 0
    try:
        files = expected_files(root)
    except StoryMapError as e:
        print(e)
        return 1
    stale = [f for f in files if f[4] != f[5]]
    if not stale:
        return 0
    if write:
        for rel, path, bom, newline, _, new in stale:
            write_doc(path, bom, newline, new)
            print("已更新 {}".format(rel))
        return 0
    for rel, _, _, _, current, _ in stale:
        print("{} {}".format(rel, "不存在" if current is None else "跟故事地圖與 use case 算出來的不同"))
    print("更新：{}".format(UPDATE_COMMAND))
    return 1


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="story-map-diagram",
        description="從 {} 與 use case 產生故事地圖 SVG 與 use case 流程圖，跟檔案比對。".format(STORY_MAP),
    )
    parser.add_argument("--root", default=".", help="項目根目錄，預設目前目錄")
    parser.add_argument("--write", action="store_true", help="寫回 SVG 與各檔的圖區塊")
    args = parser.parse_args(argv)
    write = args.write or os.environ.get(WRITE_ENV) == "1"
    return run(args.root, write)


if __name__ == "__main__":
    sys.exit(main())
