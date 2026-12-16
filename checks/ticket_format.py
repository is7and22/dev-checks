"""ticket-format：派工單要有的幾項。

pre-commit 只把 `docs/tasks/` 下的 `.md`（`README.md` 除外）傳進來，
限定寫在 `.pre-commit-hooks.yaml` 的 `files`／`exclude`。

- 所有單：「實際路徑：」「寫入端：」「驗收分派：」
- 檔名日期 >= NEW_RULES_FROM 的單（檔名沒有日期的也算）再加：
  「最容易漏」、「手冊：」，以及範圍含後端且動到回傳時的「舊版 app 相容：」
- 檔頭 `status: closed` 且檔名日期 >= LANDING_FROM 的單：「落點：」，
  逐條「<一句> → <檔路徑>[#錨點]」或「<一句> → 不放：<理由>」，或整行「落點：無」；
  列的檔路徑要存在（相對 --root）
"""

import argparse
import os
import re
import sys
from urllib.parse import unquote

# 檔名開頭 yyyy-mm-dd-。零補位的日期字串比大小就是比日期，故意用字串比，不轉成別的型別
NEW_RULES_FROM = "2026-11-23"
FILENAME_DATE = re.compile(r"^(\d{4}-\d{2}-\d{2})-")

# 標籤用全形冒號「：」。半形的「:」不算。
REQUIRED_LABELS = (
    ("實際路徑：", "寫明使用者實際走哪條路（哪個畫面、哪個入口）；沒寫的話，測試可能驗的是一條沒人走的路"),
    ("寫入端：", "寫明新資料由誰寫入；只有讀取端沒有寫入端時，測試照樣全綠，正式環境卻走不到"),
    ("驗收分派：", "寫明每條驗收由誰、在哪裡驗；沒寫的話，兩邊都可能以為對方驗過了"),
)

EASY_TO_MISS = "最容易漏"
MANUAL = "手冊："
OLD_APP = "舊版 app 相容："

NEW_REASONS = {
    EASY_TO_MISS: "寫一段「## 最容易漏的地方」或一行「最容易漏：」，連同症狀；接手的人最常栽在沒人提醒的地方",
    MANUAL: "寫明使用者手冊要不要改、改哪篇；沒寫的話，功能上線了手冊還是舊的",
    OLD_APP: "範圍含後端又動到回傳或 OpenAPI 時，寫明還沒更新的舊版 app 收到新回應會怎樣；沒寫的話，舊 app 可能在正式環境壞掉",
}

# 落點：結案的單逐條列暫定與裁定落到哪個檔。檔名沒有日期的不查（只查檔名日期在門檻之後的）
LANDING_FROM = "2026-12-17"
LANDING = "落點："
LANDING_HEADING = re.compile(r"^ {0,3}#{1,6}\s+落點\s*#*\s*$")
NOT_PLACED = re.compile(r"^不放\s*[：:]\s*(.*)$")
ARROW = "→"
BULLET = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.*?)\s*$")
FENCE = re.compile(r"^ {0,3}(```|~~~)")
HEADING_LINE = re.compile(r"^ {0,3}#{1,6}(\s|$)")
MD_LINK = re.compile(r"^\[[^\]]*\]\(\s*<?([^)>\s]+)>?[^)]*\)")
# 路徑到第一個空白、#、括號或中文標點為止
PATH_TOKEN = re.compile(r"^[^\s#（(、，,。；;：]+")
# 「落點：無」：「無」後面可以接句號或括號說明
NONE_VALUE = re.compile(r"^無\s*(?:[。.]|[（(].*[）)])?\s*[。.]?$")
LANDING_EXAMPLE = "- 只有一個 agent 不畫分頁 → agent/tests/features/agent_list.feature#單一 agent"
LANDING_HINT = (
    "結案的單要寫「落點：」，逐條列暫定與裁定落到哪個檔，例「{}」；不落的寫「<一句> → 不放：<理由>」；"
    "沒有暫定與裁定寫一行「落點：無」".format(LANDING_EXAMPLE)
)

BACKEND_WORDS = ("backend", "後端")
# 「範圍：」行前面可能有引用、清單、標題的記號，判斷前去掉
SCOPE_PREFIX = re.compile(r"^(?:\s|>|[-*](?=\s)|#)+")
RESPONSE_WORDS = ("OpenAPI", "回傳", "新欄位")


def _lines(text):
    for line in text.splitlines():
        yield line.lstrip().lstrip("\ufeff")


def _has_label(text, label):
    return any(s.startswith(label) and s[len(label):].strip() for s in _lines(text))


def _has_easy_to_miss(text):
    for s in _lines(text):
        s = s.lstrip("#").strip()
        if not s.startswith(EASY_TO_MISS) or s.startswith(EASY_TO_MISS + ":"):
            # 半形冒號跟其他標籤一樣不算
            continue
        if s.startswith(EASY_TO_MISS + "："):
            if s[len(EASY_TO_MISS) + 1:].strip():
                return True
        else:
            return True
    return False


def _needs_old_app(text):
    """只看以「範圍：」開頭的那一行判斷後端，不看全文。行首的 `>`、`- `、`* `、`#` 不算。"""
    backend = any(
        SCOPE_PREFIX.sub("", s).startswith("範圍：")
        and any(w in s.lower() for w in BACKEND_WORDS)
        for s in _lines(text)
    )
    return backend and any(w in text for w in RESPONSE_WORDS)


def new_rules_apply(filename):
    m = FILENAME_DATE.match(os.path.basename(filename))
    return m is None or m.group(1) >= NEW_RULES_FROM


def front_matter_status(text):
    """檔頭（第一行 `---` 到下一個 `---`）的 status 值，小寫；沒有檔頭或沒有 status 回傳 None。"""
    lines = text.lstrip("\ufeff").splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for line in lines[1:]:
        if line.strip() == "---":
            return None
        key, sep, value = line.partition(":")
        if sep and key.strip() == "status":
            return value.strip().strip("'\"").lower()
    return None


def landing_applies(filename, text):
    m = FILENAME_DATE.match(os.path.basename(filename))
    return m is not None and m.group(1) >= LANDING_FROM and front_matter_status(text) == "closed"


def _unfenced(text):
    """回傳 [(行號, 行)]，跳過 code fence 裡的行（含 fence 本身）。"""
    out, fence = [], None
    for lineno, line in enumerate(text.lstrip("\ufeff").splitlines(), 1):
        m = FENCE.match(line)
        if fence is not None:
            if m and m.group(1) == fence:
                fence = None
            continue
        if m:
            fence = m.group(1)
            continue
        out.append((lineno, line))
    return out


def landing_entries(text):
    """找第一個「落點：」行或「## 落點」標題。

    回傳 None（沒有）或 [(行號, 項目文字)]；「落點：無」回傳 []。
    項目是冒號後的值，加上緊接著的清單項（第一項之前可以隔空行；有項目後遇到空行、
    標題或其他不是清單的行就停；縮排的非清單行併進上一項，比上一項縮排深的子清單略過）。
    「無」後面可以接句號或括號說明；「## 落點」底下只有一項「- 無」也算沒有。
    """
    rows = _unfenced(text)
    for k, (lineno, line) in enumerate(rows):
        if LANDING_HEADING.match(line):
            entries, value = [], None
        else:
            s = SCOPE_PREFIX.sub("", line.lstrip("\ufeff"))
            if not s.startswith(LANDING):
                continue
            value = s[len(LANDING):].strip()
            if NONE_VALUE.match(value):
                return []
            # 第三個值是清單項的縮排；冒號後的值當成縮排 -1，底下的清單都不算子清單
            entries = [(lineno, value, -1)] if value else []
        for lineno2, line2 in rows[k + 1:]:
            if not line2.strip():
                if entries:
                    # 已經有項目後遇到空行就停：落點寫在進度段裡時，後面的進度行不算落點
                    break
                continue
            if HEADING_LINE.match(line2):
                break
            m = BULLET.match(line2)
            indent = len(line2) - len(line2.lstrip())
            if m and entries and 0 <= entries[-1][2] < indent:
                # 比上一條縮排深的子清單是那一條的說明，不算一條落點
                continue
            if m:
                entries.append((lineno2, m.group(1), indent))
            elif entries and line2[:1] in (" ", "\t"):
                entries[-1] = (entries[-1][0], entries[-1][1] + " " + line2.strip(), entries[-1][2])
            else:
                break
        if value is None and len(entries) == 1 and NONE_VALUE.match(entries[0][1]):
            # 「## 落點」底下一項「- 無」
            return []
        if not entries and value is None:
            # 「## 落點」底下只寫「無」
            nxt = [l2.strip() for _, l2 in rows[k + 1:] if l2.strip()]
            if nxt and NONE_VALUE.match(nxt[0]):
                return []
        return [(n, e) for n, e, _ in entries] if entries else [(lineno, "")]
    return None


def landing_target(right):
    """「→」右邊取出路徑；連結看目標，去掉反引號。"""
    right = right.strip().replace("`", "")
    m = MD_LINK.match(right)
    if m:
        return unquote(m.group(1).split("#", 1)[0])
    m = PATH_TOKEN.match(right)
    return m.group(0) if m else ""


def landing_problems(filename, text, root):
    entries = landing_entries(text)
    if entries is None:
        return ["{}: 結案的單缺「落點：」".format(filename), "  " + LANDING_HINT]
    problems = []
    for lineno, entry in entries:
        where = "{}:{}".format(filename, lineno)
        if ARROW not in entry:
            shown = entry if entry else "（空的）"
            problems.append("{} 落點這一條沒有「{}」：{}（寫成「<暫定或裁定一句> → <檔路徑>[#場景或規則編號]」或「<一句> → 不放：<理由>」）".format(where, ARROW, shown))
            continue
        left, right = entry.rsplit(ARROW, 1)
        if not left.strip():
            problems.append("{} 落點這一條箭頭前沒寫是哪個暫定或裁定：{}".format(where, entry))
        m = NOT_PLACED.match(right.strip())
        if m:
            if not m.group(1).strip(" \t。．.；;，,"):
                problems.append("{} 落點的「不放：」沒寫理由：{}".format(where, entry))
            continue
        target = landing_target(right)
        inside = os.path.realpath(os.path.join(root, target)).startswith(os.path.realpath(root) + os.sep)
        if not target:
            problems.append("{} 落點這一條箭頭後沒寫檔路徑：{}".format(where, entry))
        elif os.path.isabs(target) or not inside:
            problems.append("{} 落點的路徑要相對 repo 根目錄、在 repo 裡：{}".format(where, target))
        elif not os.path.exists(os.path.join(root, target)):
            problems.append("{} 落點的檔不存在：{}（路徑相對 repo 根目錄）".format(where, target))
    return problems


def missing_labels(text, new_rules=True):
    """回傳 text 裡缺的項目。標籤要在行首（可有前導空白），且後面有值。"""
    missing = [label for label, _ in REQUIRED_LABELS if not _has_label(text, label)]
    if new_rules:
        if not _has_easy_to_miss(text):
            missing.append(EASY_TO_MISS)
        if not _has_label(text, MANUAL):
            missing.append(MANUAL)
        if _needs_old_app(text) and not _has_label(text, OLD_APP):
            missing.append(OLD_APP)
    return missing


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="ticket-format",
        description="檢查派工單有沒有「實際路徑：」「寫入端：」「驗收分派：」"
        "「最容易漏」「手冊：」，範圍含後端又動到回傳時還要「舊版 app 相容：」；"
        "結案的單另要「落點：」。",
    )
    parser.add_argument("--root", default=".", help="repo 根目錄，落點的路徑相對它；預設目前目錄")
    parser.add_argument("filenames", nargs="*")
    args = parser.parse_args(argv)

    reasons = dict(REQUIRED_LABELS, **NEW_REASONS)
    failed = False
    labels_missing = False
    for filename in args.filenames:
        if os.path.basename(filename) == "README.md":
            continue
        try:
            with open(filename, encoding="utf-8") as f:
                text = f.read()
        except UnicodeDecodeError:
            failed = True
            print("{}: 不是 UTF-8，讀不了".format(filename))
            continue
        if landing_applies(filename, text):
            landing = landing_problems(filename, text, args.root)
            if landing:
                failed = True
                for line in landing:
                    print(line)
        missing = missing_labels(text, new_rules_apply(filename))
        if not missing:
            continue
        failed = labels_missing = True
        print("{}: 缺 {}".format(filename, "、".join("「{}」".format(m) for m in missing)))
        for label in missing:
            print("  {} {}".format(label, reasons[label]))
    if labels_missing:
        print("每行寫在行首、用全形冒號「：」。不適用時寫「不適用（理由）」。")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
