"""project-skeleton：項目骨架缺了、或放錯地方就失敗。

pre-commit 用 `always_run: true`、`pass_filenames: false` 呼叫，工作目錄是項目根目錄。
只讀檔案樹、`.gitmodules` 與 git index，不寫任何東西。

選配由項目根目錄的 `project-skeleton.toml` 宣告（格式見 DECLARATION_EXAMPLE）。
沒有這個檔就失敗：選配一律從宣告來，不從檔案樹猜。
"""

import argparse
import os
import re
import subprocess
import sys
import urllib.parse

import yaml

DECLARATION = "project-skeleton.toml"
DECLARATION_EXAMPLE = """\
# project-skeleton.toml：本項目選了哪些選配；沒有選配就寫 optional = []
# 可選：contracts（契約）、design（介面）、deploy（部署）、acceptance-docs（驗收文件）
optional = ["contracts", "deploy"]
"""

# (位置, 種類, 放什麼)。種類：file、dir
REQUIRED = (
    ("README.md", "file", "怎麼起、怎麼測；要有「目錄」一節"),
    ("CLAUDE.md", "file", "項目規則、技術 skill 指標"),
    (".claude/skills", "dir", "技術 skill"),
    ("mise.toml", "file", "工具版本"),
    (".env.example", "file", "設定範例；.env 不進版控"),
    (".gitignore", "file", "至少排除 .env"),
    (".pre-commit-config.yaml", "file", "引用 dev-checks"),
    ("scripts/check_all.sh", "file", "全套檢查，CI 只呼叫它"),
    ("docs/tasks", "dir", "派工單"),
    ("docs/adr", "dir", "決定紀錄"),
)
COMPOSE = ("compose.yaml", "compose.yml")
# compose 裡有 build: 的服務（自建映像），environment 要設這個；第三方映像不查
OTEL_SERVICE_NAME = "OTEL_SERVICE_NAME"
OTEL_HOWTO = (
    "environment 加 {key}: <項目>-{service}；啟動也要做零程式注入："
    "Python 用 opentelemetry-instrument 包住啟動指令，"
    "Node 設 NODE_OPTIONS：CommonJS 用 --require @opentelemetry/auto-instrumentations-node/register；"
    "ESM（package.json 有 \"type\": \"module\"）用 "
    "--experimental-loader=@opentelemetry/instrumentation/hook.mjs "
    "--import @opentelemetry/auto-instrumentations-node/register，"
    "且 @opentelemetry/instrumentation 與 @opentelemetry/auto-instrumentations-node 都列為直接依賴"
    "（只寫 --import 不報錯，但收請求沒有 span）"
)
CI = (".github/workflows", "bitbucket-pipelines.yml")

INFRA_KIT = "vendor/infra-kit"
ACCEPTANCE_DOCS = "vendor/acceptance-docs"
STORY_MAP = "docs/product/story-map.md"
USE_CASES = "docs/product/use-cases"
DOMAIN_MODEL = "docs/product/domain-model.md"

# 選配名 → (路徑, 種類, 放什麼)；種類 submodule 另查釘 tag
OPTIONAL = {
    "contracts": (
        ("docs/contracts", "dir", "契約"),
        (STORY_MAP, "file", "故事地圖"),
        (USE_CASES, "dir", "use case，檔名 <編號>-<名稱>.md"),
    ),
    "design": (
        ("docs/design", "dir", "介面設計"),
    ),
    "deploy": (
        (INFRA_KIT, "submodule", "部署共用 repo，釘 tag"),
        ("deploy/ansible/inventory", "dir", "部署主機清單"),
        ("deploy/ansible/vars/project.yaml", "file", "項目的部署變數"),
    ),
    "acceptance-docs": (
        (ACCEPTANCE_DOCS, "submodule", "驗收文件共用 repo，釘 tag"),
        ("docs/acceptance/README.md", "file", "驗收文件說明"),
        ("docs/acceptance/figures", "dir", "驗收文件用的圖"),
        ("docs/acceptance/records", "dir", "驗收紀錄"),
        ("scripts/acceptance/make-acceptance.sh", "file", "產生驗收文件"),
    ),
}

README_SECTIONS = ("目錄",)
# 宣告 acceptance-docs 時，README 要有一行同時含這個字樣與一個相對連結，連結目標存在
README_ACCEPTANCE_WORD = "驗收文件"
README_ACCEPTANCE_EXAMPLE = "- 產驗收文件：[docs/acceptance/README.md](docs/acceptance/README.md)"

# (路徑, 種類, 應該放哪)
MISPLACED_DIRS = (
    ("tests/e2e", "e2e/（劇本測試）"),
    ("automated-tests", "e2e/（劇本測試）"),
    ("doc", "docs/"),
    ("docs/decisions", "docs/adr/（決定紀錄）"),
    ("documents", "docs/（驗收文件放 docs/acceptance/）"),
)
DOCKER_COMPOSE = re.compile(r"^docker-compose.*\.ya?ml$")

HEADING = re.compile(r"^ {0,3}#{1,6}\s+(.*?)\s*#*\s*$")
FENCE = re.compile(r"^ {0,3}(```|~~~)")
# .gitmodules 是 git config 格式：section 行與 key = value，行首可能有 tab 或空白
SECTION = re.compile(r'^\s*\[\s*submodule\s+"(.*)"\s*\]\s*$', re.IGNORECASE)
KEY_VALUE = re.compile(r"^\s*([A-Za-z][A-Za-z0-9-]*)\s*=\s*(.*?)\s*$")
# Markdown 行內連結 [文字](目標) 或 [文字](目標 "標題")；目標可用 <> 包起來
# 目標可含一層成對括號（docs/a(1).md）
LINK = re.compile(r'\[[^\]]*\]\(\s*(<[^>]*>|[^()\s]+(?:\([^()\s]*\)[^()\s]*)*)(?:\s+(?:"[^"]*"|\'[^\']*\'))?\s*\)')
URL_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")


# feature 檔：只認行首（去空白後）的 tag 與這幾種關鍵字，不做完整 Gherkin 解析。
# 英文與 zh-TW；冒號全形半形都收。長的寫前面（場景大綱 先於 場景、Examples 先於 Example）
GHERKIN_KEYWORDS = (
    ("feature", ("Feature", "功能")),
    ("rule", ("Rule", "規則")),
    ("outline", ("Scenario Outline", "場景大綱", "劇本大綱")),
    ("examples", ("Examples", "例子")),
    ("scenario", ("Scenario", "Example", "場景", "劇本")),
)
DOCSTRING = re.compile(r"^(\"\"\"|```)")
USE_CASE_TAG = re.compile(r"^@[A-Z]+-UC[0-9]+$")

# use case 檔頭（第一個 `## ` 之前）要有「- 目標層級：使用者目標（理由）」。只查格式，不判斷理由
USE_CASE_FILE = re.compile(r"^[A-Z]+-UC[0-9]+-.+\.md$")
H2 = re.compile(r"^ {0,3}##(\s|$)")
GOAL_LEVEL = re.compile(r"^ {0,3}[-*]\s+目標層級\s*[：:]\s*(.*?)\s*$")
GOAL_LEVEL_VALUE = "使用者目標"
GOAL_LEVEL_EXAMPLE = "- 目標層級：使用者目標（理由）"
# 「確認狀態：已確認…」的 use case 表示可以開工，不能還有「## 未決問題」一節或「未定」字樣
CONFIRMED = re.compile(r"^ {0,3}(?:[-*]\s+)?確認狀態\s*[：:]\s*(.*?)\s*$")
CONFIRMED_VALUE = "已確認"
# 確認狀態的值只收這些開頭；其他寫法（例「內容已確認」）會繞過三條已確認檢查，一律擋。
# 「待確認」：已確認的 use case 改了需求段落、等使用者再確認（use_case_reconfirm）
STATUS_VALUES = (CONFIRMED_VALUE, "未確認", "待確認")
STATUS_SHOWN = 30
OPEN_SECTION = re.compile(r"^ {0,3}##\s+未決問題\s*#*\s*$")
UNDECIDED = "未定"
# 已確認的 use case 也要有「## 測試資料」一節，而且不是空的（驗收要用的資料先設計好）
TEST_DATA_SECTION = re.compile(r"^ {0,3}##\s+測試資料\s*#*\s*$")
# 一節到下一個 `# ` 或 `## ` 為止；`### ` 以下的小標題算在節裡，但小標題本身不算內容
SECTION_END = re.compile(r"^ {0,3}#{1,2}(\s|$)")
TEST_DATA_HINT = "寫主流程與每個例外流程用到的資料、由哪支腳本建、建在哪個環境"
# 已確認的 use case 要有「動到的實體與規則：」一行，列的實體都要是領域模型裡的一節（`## ` 標題）
ENTITIES_LINE = re.compile(r"^ {0,3}(?:[-*]\s+)?動到的實體與規則\s*[：:]\s*(.*?)\s*$")
ENTITIES_EXAMPLE = "- 動到的實體與規則：項目、工作項目、R-012"
# 頓號、逗號、分號分隔；括號裡的分隔符不算（例「工作項目（目標日、改期理由）」）
ENTITY_SEPARATORS = "、，,；;"
OPEN_PARENS, CLOSE_PARENS = "（(", "）)"
# 規則編號不當實體：R-012、AIDE-R-024
RULE_ID = re.compile(r"^(?:[A-Z]+-)*R-[0-9]+$")


class Report:
    def __init__(self):
        self.failed = False

    def missing(self, path, what):
        self.failed = True
        print("缺：{}（{}）".format(path, what))

    def misplaced(self, path, where):
        self.failed = True
        print("放錯：{} → {}".format(path, where))

    def error(self, text):
        self.failed = True
        print(text)

    def note(self, text):
        print(text)


def read_declaration(root, report):
    """回傳宣告的選配 list；宣告檔沒有或寫錯時印出原因並回傳 []。"""
    path = os.path.join(root, DECLARATION)
    if not os.path.isfile(path):
        report.error(
            "缺：{}（宣告本項目選了哪些選配；沒有選配也要有這個檔）。範例：\n{}".format(
                DECLARATION, DECLARATION_EXAMPLE
            )
        )
        return []
    try:
        import tomllib
    except ImportError:  # Python 3.10 以前
        report.error("{} 要用 Python 3.11 以上讀（標準函式庫 tomllib）".format(DECLARATION))
        return []
    try:
        with open(path, "rb") as f:
            data = tomllib.load(f)
    except tomllib.TOMLDecodeError as e:
        report.error("{} 不是合法的 TOML：{}。範例：\n{}".format(DECLARATION, e, DECLARATION_EXAMPLE))
        return []
    optional = data.get("optional")
    if not isinstance(optional, list) or not all(isinstance(x, str) for x in optional):
        report.error(
            "{} 要有 optional = [...]（字串清單，沒有選配寫 []）。範例：\n{}".format(
                DECLARATION, DECLARATION_EXAMPLE
            )
        )
        return []
    unknown = [x for x in optional if x not in OPTIONAL]
    if unknown:
        report.error(
            "{} 的 optional 有不認得的選配：{}。可選：{}".format(
                DECLARATION, "、".join(unknown), "、".join(OPTIONAL)
            )
        )
    return [x for x in optional if x in OPTIONAL]


def exists(root, rel, kind):
    p = os.path.join(root, rel)
    return os.path.isdir(p) if kind == "dir" else os.path.isfile(p)


def parse_gitmodules(root):
    """回傳 {name: path}；沒有 .gitmodules 時回傳 {}。"""
    path = os.path.join(root, ".gitmodules")
    if not os.path.isfile(path):
        return {}
    result = {}
    name = None
    with open(path, encoding="utf-8") as f:
        for line in f:
            stripped = line.strip()
            if not stripped or stripped[0] in "#;":
                continue
            m = SECTION.match(line)
            if m:
                name = m.group(1)
                continue
            if stripped.startswith("["):
                name = None
                continue
            m = KEY_VALUE.match(line)
            if m and name is not None and m.group(1).lower() == "path":
                value = m.group(2)
                if value.startswith('"'):
                    end = value.find('"', 1)
                    value = value[1:end] if end > 0 else value[1:]
                else:
                    # 沒加引號時 ; 與 # 起是行尾註解
                    value = re.split(r"[;#]", value, maxsplit=1)[0].strip()
                result[name] = value.rstrip("/")
    return result


# 定位 repo 的變數。在 linked worktree 裡 commit 時 git 會給 hook 設 GIT_DIR 等，
# 進 submodule 查時不拿掉，查到的會是上層項目
REPO_ENV = (
    "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_COMMON_DIR", "GIT_PREFIX",
)


def git(root, *args, own_repo=False):
    """own_repo=True：在 root 自己的 repo 查（submodule），不繼承上層的 repo 定位變數。

    根目錄的查詢照舊繼承：partial commit 時 GIT_INDEX_FILE 指向暫存 index 才對。
    """
    env = None
    if own_repo:
        env = {k: v for k, v in os.environ.items() if k not in REPO_ENV}
    return subprocess.run(
        ["git", *args], cwd=root, capture_output=True, text=True, env=env,
        encoding="utf-8", errors="replace",
    )


def is_gitlink(root, rel):
    r = git(root, "ls-files", "--stage", "--", rel)
    return r.returncode == 0 and any(
        line.split(None, 1)[0] == "160000" for line in r.stdout.splitlines() if line
    )


def check_submodule(root, rel, what, gitmodule_paths, report):
    if rel not in gitmodule_paths:
        report.missing(rel, "{}；.gitmodules 沒有登記 path = {}".format(what, rel))
        return
    if not is_gitlink(root, rel):
        report.missing(rel, "{}；git index 裡不是 submodule（gitlink）".format(what))
        return
    sub = os.path.join(root, rel)
    if not os.path.exists(os.path.join(sub, ".git")):
        report.note("{}：未 checkout，tag 沒查".format(rel))
        return
    r = git(sub, "tag", "--points-at", "HEAD", own_repo=True)
    if r.returncode != 0:
        report.error("{}：讀不到 submodule 的 tag：{}".format(rel, r.stderr.strip()))
    elif not r.stdout.strip():
        head = git(sub, "rev-parse", "--short", "HEAD", own_repo=True).stdout.strip()
        report.error("{}：HEAD {} 不在 tag 上（submodule 要釘 tag）".format(rel, head))


def non_ascii_dirs(paths):
    """回傳路徑裡名字有非 ASCII 字元的資料夾（不含最後一段的檔名），依序去重。"""
    found = {}
    for path in paths:
        parts = path.split("/")[:-1]
        for i, part in enumerate(parts):
            if not part.isascii():
                found["/".join(parts[: i + 1])] = None
    return list(found)


def check_dir_names(root, report):
    """git 追蹤的路徑，資料夾名要全是 ASCII；檔名可以中文。

    用 -z：預設輸出會把非 ASCII 跳脫成 "\\346..."，看起來全是 ASCII。
    submodule 只列掛點本身，不展開內容。
    """
    r = git(root, "ls-files", "-z")
    if r.returncode != 0:
        report.note("讀不到 git ls-files，資料夾名沒查：{}".format(r.stderr.strip()))
        return
    paths = [p for p in r.stdout.split("\0") if p]
    for d in sorted(non_ascii_dirs(paths)):
        report.error("資料夾名要用英文：{}（檔名可以中文）".format(d))


def dev_namespace_shadows(paths):
    """回傳會蓋掉 dev 命名空間套件的路徑：任何一層的 dev.py，或 dev/__init__.py。

    比對完整檔名與資料夾名：devtools.py、dev_utils.py、沒有 __init__.py 的 dev/ 不算。
    """
    return [
        p for p in paths
        if p.split("/")[-1] == "dev.py" or p.split("/")[-2:] == ["dev", "__init__.py"]
    ]


def check_dev_namespace(root, report):
    """agent-kit 的 import 前綴 dev 是命名空間套件，項目裡的 dev.py 或 dev/__init__.py 會蓋掉它。"""
    r = git(root, "ls-files", "-z")
    if r.returncode != 0:
        report.note("讀不到 git ls-files，dev 命名空間沒查：{}".format(r.stderr.strip()))
        return
    paths = [p for p in r.stdout.split("\0") if p]
    for p in sorted(dev_namespace_shadows(paths)):
        report.error("會蓋掉 dev 命名空間（agent-kit）：{}，改名".format(p))


def readme_lines(root):
    """回傳 README.md 在 code fence 以外的行；沒有 README 時回傳 None。"""
    path = os.path.join(root, "README.md")
    if not os.path.isfile(path):
        return None
    lines = []
    in_fence = False
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.rstrip("\n").lstrip("\ufeff")
            if FENCE.match(line):
                in_fence = not in_fence
                continue
            if not in_fence:
                lines.append(line)
    return lines


def readme_headings(lines):
    return {m.group(1) for m in map(HEADING.match, lines) if m}


def relative_link_targets(line):
    """回傳一行裡相對連結的檔案路徑：去掉 <>、錨點與查詢字串，URL 解碼。

    有 scheme（http:、mailto:）、以 / 開頭、只有錨點的連結不算。
    """
    targets = []
    for raw in LINK.findall(line):
        if raw.startswith("<"):
            raw = raw[1:-1].strip()
        if not raw or URL_SCHEME.match(raw) or raw.startswith(("/", "#")):
            continue
        target = urllib.parse.unquote(re.split(r"[#?]", raw, maxsplit=1)[0])
        if target:
            targets.append(target)
    return targets


def check_acceptance_pointer(root, lines, report):
    """README 要有一行含「驗收文件」與相對連結，且連結目標存在（相對 README 所在目錄）。"""
    broken = []
    for line in lines:
        if README_ACCEPTANCE_WORD not in line:
            continue
        for target in relative_link_targets(line):
            if os.path.isfile(os.path.join(root, target)):
                return
            broken.append(target)
    if broken:
        for target in dict.fromkeys(broken):
            report.error("README.md 的連結指到不存在的檔：{}".format(target))
        return
    report.missing(
        "README.md 指到{}說明的一行".format(README_ACCEPTANCE_WORD),
        "例：`{}`".format(README_ACCEPTANCE_EXAMPLE),
    )


def gherkin_keyword(stripped):
    """回傳 (種類, 冒號後的名稱)；不是認得的關鍵字行回傳 None。"""
    for kind, words in GHERKIN_KEYWORDS:
        for word in words:
            if stripped.startswith(word):
                rest = stripped[len(word):].lstrip(" \t")
                if rest[:1] in (":", "："):
                    return kind, rest[1:].strip()
    return None


def line_tags(stripped, lineno):
    """tag 行回傳 [(tag, 行號)]；`#` 起是註解。"""
    tags = []
    for token in stripped.split():
        if token.startswith("#"):
            break
        if token.startswith("@"):
            tags.append((token, lineno))
    return tags


def feature_scenarios(text, feature_level=True):
    """回傳 [(行號, 場景名, [(tag, tag 所在行號)])]。

    場景的 tag = Feature 層 + Rule 層 + 場景自己的；Scenario Outline 另加它底下 Examples 的 tag。
    feature_level=False 時不含 Feature 層的 tag。
    """
    scenarios = []
    feature_tags, rule_tags, pending = [], [], []
    fence = None  # doc string 用哪種符號開頭；只有同一種才關閉
    current = None
    for lineno, line in enumerate(text.lstrip("\ufeff").splitlines(), 1):
        stripped = line.strip()
        if fence is not None:
            if stripped.startswith(fence):
                fence = None
            continue
        m = DOCSTRING.match(stripped)
        if m:
            fence = m.group(1)
            continue
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("@"):
            pending.extend(line_tags(stripped, lineno))
            continue
        found = gherkin_keyword(stripped)
        if found is None:
            continue
        kind, name = found
        if kind == "feature":
            feature_tags, rule_tags, current = (pending if feature_level else []), [], None
        elif kind == "rule":
            rule_tags, current = pending, None
        elif kind == "examples":
            if current is not None:
                current[2].extend(pending)
        else:
            current = (lineno, name, feature_tags + rule_tags + pending)
            scenarios.append(current)
        pending = []
    return scenarios


def use_case_exists(code, names):
    return any(
        n.endswith(".md") and (n.startswith(code + "-") or n.startswith(code + "."))
        for n in names
    )


def check_use_case_tags(root, report):
    """每個場景要有 @<前綴>-UC<數字> 的 tag，且 docs/product/use-cases/ 有對應的檔。"""
    r = git(root, "ls-files", "-z", "--", "*.feature")
    if r.returncode != 0:
        report.note("讀不到 git ls-files，use case 標記沒查：{}".format(r.stderr.strip()))
        return
    use_cases_dir = os.path.join(root, USE_CASES)
    names = os.listdir(use_cases_dir) if os.path.isdir(use_cases_dir) else []
    reported = set()
    for rel in sorted(p for p in r.stdout.split("\0") if p):
        path = os.path.join(root, rel)
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
        for lineno, name, tags in feature_scenarios(text):
            codes = [(t[1:], at) for t, at in tags if USE_CASE_TAG.match(t)]
            if not codes:
                report.error("缺 use case 標記：{}:{} {}".format(rel, lineno, name))
            for code, at in codes:
                if code in reported or use_case_exists(code, names):
                    continue
                reported.add(code)
                report.error("use case 不存在：@{}（{}:{}）".format(code, rel, at))


def header_lines(text):
    """回傳第一個 `## ` 之前、code fence 以外的行。"""
    lines = []
    in_fence = False
    for line in text.lstrip("\ufeff").splitlines():
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if H2.match(line):
            break
        lines.append(line)
    return lines


def goal_level_problem(rel, text):
    """回傳目標層級行哪裡不對；格式對回傳 None。只看格式，不判斷理由寫得對不對。"""
    value = None
    for line in header_lines(text):
        m = GOAL_LEVEL.match(line)
        if m:
            value = m.group(1)
            break
    if value is None:
        return "缺目標層級：{}，在檔頭（第一個 ## 之前）加一行『{}』".format(rel, GOAL_LEVEL_EXAMPLE)
    if not value.startswith(GOAL_LEVEL_VALUE):
        return "目標層級要寫「{}」開頭：{}（寫的是「{}」）".format(GOAL_LEVEL_VALUE, rel, value)
    rest = value[len(GOAL_LEVEL_VALUE):].strip()
    if not (rest.startswith("（") and rest.endswith("）")):
        return "目標層級要在「{}」後面用全形括號寫理由：{}（寫的是「{}」）".format(
            GOAL_LEVEL_VALUE, rel, value
        )
    if not rest[1:-1].strip():
        return "目標層級的理由是空的：{}（寫的是「{}」）".format(rel, value)
    return None


def check_use_case_goal_level(root, report):
    """docs/product/use-cases/ 裡檔名 <編號>-<名稱>.md 的每份，檔頭要有目標層級行。"""
    use_cases_dir = os.path.join(root, USE_CASES)
    if not os.path.isdir(use_cases_dir):
        return
    for name in sorted(os.listdir(use_cases_dir)):
        path = os.path.join(use_cases_dir, name)
        if not USE_CASE_FILE.match(name) or not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8", errors="replace") as f:
            problem = goal_level_problem("{}/{}".format(USE_CASES, name), f.read())
        if problem:
            report.error(problem)


def status_line(lines):
    """fence 外第一行確認狀態的 (行號從 0 起, 值)；沒有這行回傳 (None, None)。"""
    in_fence = False
    for i, line in enumerate(lines):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            m = CONFIRMED.match(line)
            if m:
                return i, m.group(1)
    return None, None


def confirmed_status_at(lines):
    """fence 外第一行確認狀態的行號（從 0 起）；沒有這行或值不是「已確認」開頭回傳 None。"""
    i, value = status_line(lines)
    return i if value is not None and value.startswith(CONFIRMED_VALUE) else None


def status_value_problem(rel, text):
    """沒有確認狀態行、或值不是白名單裡的開頭，回傳一行；值對回傳 None。"""
    i, value = status_line(text.lstrip("\ufeff").splitlines())
    if value is None:
        return "缺確認狀態：{}（code fence 外加一行「- 確認狀態：{}」，值用「{}」開頭）".format(
            rel, STATUS_VALUES[1], "」或「".join(STATUS_VALUES)
        )
    if value.startswith(STATUS_VALUES):
        return None
    shown = value if len(value) <= STATUS_SHOWN else value[:STATUS_SHOWN] + "…"
    return "確認狀態要寫「{}」開頭：{}:{}（寫的是「{}」）".format(
        "」或「".join(STATUS_VALUES), rel, i + 1, shown
    )


def check_use_case_status_value(root, report):
    """docs/product/use-cases/ 裡檔名 <編號>-<名稱>.md 的每份都要有確認狀態行，值只能是白名單開頭。"""
    use_cases_dir = os.path.join(root, USE_CASES)
    if not os.path.isdir(use_cases_dir):
        return
    for name in sorted(os.listdir(use_cases_dir)):
        path = os.path.join(use_cases_dir, name)
        if not USE_CASE_FILE.match(name) or not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8", errors="replace") as f:
            problem = status_value_problem("{}/{}".format(USE_CASES, name), f.read())
        if problem:
            report.error(problem)


def confirmed_open_problems(rel, text):
    """已確認的 use case 還有未決問題一節或「未定」字樣時，每處回傳一行；未確認的回傳空串列。

    確認狀態行取 fence 外的第一行（項目把它寫在檔頭或例外流程一節都認）。
    「未定」只查第一個 `## ` 之後、fence 外，且跳過確認狀態那行本身（它可能寫「原本未定，已定案」）。
    """
    lines = text.lstrip("\ufeff").splitlines()
    status_at = confirmed_status_at(lines)
    if status_at is None:
        return []
    problems = []
    in_fence = False
    in_body = False
    for i, line in enumerate(lines):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if H2.match(line):
            in_body = True
        if OPEN_SECTION.match(line):
            problems.append("已確認的 use case 還有未決問題一節：{}:{}".format(rel, i + 1))
        elif in_body and i != status_at and UNDECIDED in line:
            problems.append("已確認的 use case 內文有「{}」：{}:{}".format(UNDECIDED, rel, i + 1))
    return problems


def check_use_case_confirmed_open(root, report):
    """docs/product/use-cases/ 裡檔名 <編號>-<名稱>.md 且已確認的，不能還有未決問題。"""
    use_cases_dir = os.path.join(root, USE_CASES)
    if not os.path.isdir(use_cases_dir):
        return
    for name in sorted(os.listdir(use_cases_dir)):
        path = os.path.join(use_cases_dir, name)
        if not USE_CASE_FILE.match(name) or not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8", errors="replace") as f:
            for problem in confirmed_open_problems("{}/{}".format(USE_CASES, name), f.read()):
                report.error(problem)


def confirmed_test_data_problem(rel, text):
    """已確認的 use case 缺「## 測試資料」一節或這一節是空的，回傳一行；其餘回傳 None。

    確認狀態行的認法同 confirmed_open_problems。fence 裡的標題不算。
    節內有任何一行不是空白也不是標題就算有內容（code fence 與表格都算），不判斷內容對不對。
    """
    lines = text.lstrip("\ufeff").splitlines()
    if confirmed_status_at(lines) is None:
        return None
    section_at = None
    has_content = False
    in_fence = False
    for i, line in enumerate(lines):
        fence = FENCE.match(line)
        if not in_fence and not fence:
            if section_at is not None and SECTION_END.match(line):
                break
            if section_at is None:
                if TEST_DATA_SECTION.match(line):
                    section_at = i
                continue
        if fence:
            in_fence = not in_fence
        if section_at is not None and line.strip() and (in_fence or fence or not HEADING.match(line)):
            has_content = True
            break
    if section_at is None:
        return "已確認的 use case 缺測試資料一節：{}（加「## 測試資料」，{}）".format(rel, TEST_DATA_HINT)
    if not has_content:
        return "已確認的 use case 測試資料一節是空的：{}:{}（{}）".format(rel, section_at + 1, TEST_DATA_HINT)
    return None


def check_use_case_confirmed_test_data(root, report):
    """docs/product/use-cases/ 裡檔名 <編號>-<名稱>.md 且已確認的，要有不是空的測試資料一節。"""
    use_cases_dir = os.path.join(root, USE_CASES)
    if not os.path.isdir(use_cases_dir):
        return
    for name in sorted(os.listdir(use_cases_dir)):
        path = os.path.join(use_cases_dir, name)
        if not USE_CASE_FILE.match(name) or not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8", errors="replace") as f:
            problem = confirmed_test_data_problem("{}/{}".format(USE_CASES, name), f.read())
        if problem:
            report.error(problem)


def split_entities(value):
    """把「動到的實體與規則：」的值切成項目；括號裡的分隔符不切，項目去掉括號以後的說明與反引號。"""
    items, buf, depth = [], [], 0
    for ch in value + ENTITY_SEPARATORS[0]:
        if ch in OPEN_PARENS:
            depth += 1
        elif ch in CLOSE_PARENS:
            depth = max(depth - 1, 0)
        elif ch in ENTITY_SEPARATORS and depth == 0:
            item = "".join(buf)
            for paren in OPEN_PARENS:
                item = item.split(paren, 1)[0]
            item = item.replace("`", "").strip()
            if item:
                items.append(item)
            buf = []
            continue
        buf.append(ch)
    return items


def domain_model_entities(text):
    """領域模型 fence 外每個 `## ` 標題是一個實體；標題寫成「名稱（說明）」時名稱本身也認。

    回傳 (標題照出現順序, 認得的名稱集合)。
    """
    titles, names = [], set()
    in_fence = False
    for line in text.lstrip("\ufeff").splitlines():
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence or not H2.match(line):
            continue
        m = HEADING.match(line)
        title = m.group(1).replace("`", "").strip() if m else ""
        if not title:
            continue
        titles.append(title)
        names.add(title)
        short = title
        for paren in OPEN_PARENS:
            short = short.split(paren, 1)[0]
        names.add(short.strip())
    return titles, names


def confirmed_entities(text):
    """已確認的 use case 回傳 (行號從 0 起或 None, 列的實體)；未確認的回傳 None。

    確認狀態行的認法同 confirmed_open_problems；「動到的實體與規則：」取 fence 外第一行，檔頭或某一節裡都認。
    規則編號（R-、AIDE-R- 這類）不算實體。
    """
    lines = text.lstrip("\ufeff").splitlines()
    if confirmed_status_at(lines) is None:
        return None
    in_fence = False
    for i, line in enumerate(lines):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            m = ENTITIES_LINE.match(line)
            if m:
                return i, split_entities(m.group(1))
    return None, []


def check_use_case_entities(root, report):
    """docs/product/use-cases/ 裡檔名 <編號>-<名稱>.md 且已確認的，要有「動到的實體與規則：」一行，
    列的實體都要是 docs/product/domain-model.md 的一節。沒有已確認的 use case 就不查模型。"""
    use_cases_dir = os.path.join(root, USE_CASES)
    if not os.path.isdir(use_cases_dir):
        return
    found = []
    for name in sorted(os.listdir(use_cases_dir)):
        path = os.path.join(use_cases_dir, name)
        if not USE_CASE_FILE.match(name) or not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8", errors="replace") as f:
            result = confirmed_entities(f.read())
        if result is not None:
            found.append(("{}/{}".format(USE_CASES, name), result))
    if not found:
        return

    model_path = os.path.join(root, DOMAIN_MODEL)
    titles = names = None
    if os.path.isfile(model_path):
        with open(model_path, encoding="utf-8", errors="replace") as f:
            titles, names = domain_model_entities(f.read())
    else:
        report.missing(DOMAIN_MODEL, "領域模型，一個實體一節 `## `；已確認的 use case 引用的實體要在這裡：{}".format(
            "、".join(rel for rel, _ in found)
        ))

    for rel, (line_at, items) in found:
        if line_at is None:
            report.error("已確認的 use case 缺動到的實體一行：{}（加一行「{}」，實體用 {} 的 ## 標題）".format(
                rel, ENTITIES_EXAMPLE, DOMAIN_MODEL
            ))
            continue
        if not items:
            report.error("已確認的 use case 動到的實體一行是空的：{}:{}（照「{}」列出實體）".format(
                rel, line_at + 1, ENTITIES_EXAMPLE
            ))
            continue
        entities = [item for item in items if not RULE_ID.match(item)]
        if not entities:
            report.error("已確認的 use case 動到的實體一行只有規則編號：{}:{}（至少列一個實體，照「{}」）".format(
                rel, line_at + 1, ENTITIES_EXAMPLE
            ))
            continue
        if names is None:
            continue
        have = "、".join(titles) if titles else "沒有任何 ## 標題"
        for item in entities:
            if item in names:
                continue
            report.error("use case 引用的實體不在領域模型：{}:{} 的「{}」（{} 有：{}）".format(
                rel, line_at + 1, item, DOMAIN_MODEL, have
            ))


def environment_keys(env):
    """回傳 (有值的鍵, 只寫鍵沒給值的鍵)。mapping 與 KEY=value 清單兩種寫法都認。

    沒給值（`KEY:`、清單裡只寫 `KEY` 或 `KEY=`）是從啟動的 shell 帶進來，部署時不一定有，不算。
    `<<: *anchor` 由 yaml.safe_load 展開，帶進來的鍵算。
    """
    keys, empty = set(), set()
    if isinstance(env, dict):
        for k, v in env.items():
            (keys if v is not None and str(v) != "" else empty).add(str(k))
    elif isinstance(env, list):
        for item in env:
            if not isinstance(item, str):
                continue
            k, sep, v = item.partition("=")
            (keys if sep and v != "" else empty).add(k)
    return keys, empty


def check_otel_service_name(root, report):
    """主 compose 檔裡有 build: 的服務，environment 要有 OTEL_SERVICE_NAME。

    只讀主檔，compose.dev.yml 這類疊加檔裡補的不算：避免本機有、部署沒有。
    extends: 不展開：繼承來的 environment 不算，靠 extends 繼承 build: 的服務不查。
    """
    rel = next((c for c in COMPOSE if exists(root, c, "file")), None)
    if rel is None:
        return
    try:
        with open(os.path.join(root, rel), encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except (yaml.YAMLError, UnicodeDecodeError) as e:
        report.error("{} 讀不了，OTEL_SERVICE_NAME 沒查：{}".format(rel, e))
        return
    services = data.get("services") if isinstance(data, dict) else None
    if not isinstance(services, dict):
        return
    for name, service in services.items():
        if not isinstance(service, dict) or "build" not in service:
            continue
        keys, empty = environment_keys(service.get("environment"))
        if OTEL_SERVICE_NAME in keys:
            continue
        if OTEL_SERVICE_NAME in empty:
            why = "environment 有寫鍵但沒給值；從 shell 帶入的不算"
        else:
            why = "environment 沒設"
        report.error(
            "缺 {key}：{rel} 的服務 {service}（有 build:，{why}）。補法：{howto}".format(
                key=OTEL_SERVICE_NAME, rel=rel, service=name, why=why,
                howto=OTEL_HOWTO.format(key=OTEL_SERVICE_NAME, service=name),
            )
        )


def check(root):
    report = Report()
    optional = read_declaration(root, report)

    for rel, kind, what in REQUIRED:
        if not exists(root, rel, kind):
            report.missing(rel, what)
    if not any(exists(root, c, "file") for c in COMPOSE):
        report.missing(" 或 ".join(COMPOSE), "本機與部署共用的服務")
    check_otel_service_name(root, report)
    ci = [c for c, kind in zip(CI, ("dir", "file")) if exists(root, c, kind)]
    if not ci:
        report.missing(" 或 ".join(CI), "CI，兩者恰好一個")
    elif len(ci) > 1:
        report.error("CI 兩個都有：{}（只能留一個）".format("、".join(ci)))

    gitmodules = parse_gitmodules(root)
    gitmodule_paths = set(gitmodules.values())
    for name in optional:
        for rel, kind, what in OPTIONAL[name]:
            if kind == "submodule":
                check_submodule(root, rel, what, gitmodule_paths, report)
            elif not exists(root, rel, kind):
                report.missing(rel, what)

    if "contracts" in optional:
        check_use_case_tags(root, report)
    check_use_case_goal_level(root, report)
    check_use_case_status_value(root, report)
    check_use_case_confirmed_open(root, report)
    check_use_case_confirmed_test_data(root, report)
    check_use_case_entities(root, report)
    # 延後載入：use_case_logic 從本模組取常數與函式
    from checks import scenario_coverage, use_case_logic, use_case_reconfirm
    use_case_logic.check(root, report)
    use_case_reconfirm.check(root, report)
    if "contracts" in optional:
        scenario_coverage.check(root, report)

    lines = readme_lines(root)
    if lines is not None:
        headings = readme_headings(lines)
        for title in README_SECTIONS:
            if title not in headings:
                report.missing("README.md「{}」一節".format(title), "標題要有這一節")
        if "acceptance-docs" in optional:
            check_acceptance_pointer(root, lines, report)

    check_dir_names(root, report)
    check_dev_namespace(root, report)

    for rel, where in MISPLACED_DIRS:
        if os.path.isdir(os.path.join(root, rel)):
            report.misplaced(rel + "/", where)
    for entry in sorted(os.listdir(root)):
        if DOCKER_COMPOSE.match(entry) and os.path.isfile(os.path.join(root, entry)):
            report.misplaced(entry, "compose.yaml 或 compose.yml")
    for name, rel in sorted(gitmodules.items()):
        if not rel.startswith("vendor/"):
            report.misplaced(
                "{}（.gitmodules 的 submodule {}）".format(rel, name),
                "vendor/{}".format(os.path.basename(rel)),
            )

    return 1 if report.failed else 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="project-skeleton",
        description="項目骨架缺了或放錯地方就失敗。選配在 {} 宣告。".format(DECLARATION),
    )
    parser.add_argument("--root", default=".", help="項目根目錄，預設目前目錄")
    args = parser.parse_args(argv)
    return check(args.root)


if __name__ == "__main__":
    sys.exit(main())
