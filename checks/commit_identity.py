"""commit-identity：commit 的作者或提交者 email 不在允許清單就失敗。

身分用 `git var GIT_AUTHOR_IDENT`、`git var GIT_COMMITTER_IDENT` 取，跟 git commit
算法相同：環境變數 GIT_AUTHOR_EMAIL 等會蓋過 user.email，沒設時 git 會用本機預設
身分（主機名 email）。只讀 `git config user.email` 會放過這兩種情形。

允許的 email 由引用的項目用 `--email` 給，可給多次。一個都沒給時當成設定錯誤。
"""

import argparse
import os
import re
import subprocess
import sys

ROLES = (
    ("GIT_AUTHOR_IDENT", "作者", "GIT_AUTHOR_EMAIL"),
    ("GIT_COMMITTER_IDENT", "提交者", "GIT_COMMITTER_EMAIL"),
)

EMAIL_RE = re.compile(r"<([^<>]*)>")


def read_ident(var):
    """回傳 (email, None) 或 (None, 錯誤訊息)。"""
    try:
        result = subprocess.run(
            ["git", "var", var], capture_output=True, text=True, check=False
        )
    except OSError as e:
        return None, str(e)
    if result.returncode != 0:
        return None, (result.stderr or result.stdout).strip()
    m = EMAIL_RE.search(result.stdout)
    if not m:
        return None, "讀不出 email：{}".format(result.stdout.strip())
    return m.group(1), None


def fix_hint(allowed):
    return (
        "  修正：\n"
        "    git config user.name \"<名字>\"\n"
        "    git config user.email {}\n".format(allowed[0])
    )


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="commit-identity",
        description="commit 的作者或提交者 email 不在 --email 清單就失敗。",
    )
    parser.add_argument(
        "--email",
        action="append",
        default=[],
        help="允許的 email，可給多次",
    )
    # pre-commit 可能仍傳檔名進來；本檢查不看檔案
    parser.add_argument("filenames", nargs="*")
    args = parser.parse_args(argv)

    allowed = [e for e in args.email if e]
    if not allowed:
        print(
            "commit-identity 設定錯誤：沒有給任何 --email。"
            "在 .pre-commit-config.yaml 的這支 hook 加 args: [--email, 允許的 email]。"
            "沒有清單時這支檢查什麼都擋不到，所以直接失敗。"
        )
        return 2

    failed = False
    for var, label, env_name in ROLES:
        email, err = read_ident(var)
        if err is not None:
            failed = True
            print("{}身分取不到（沒設 user.name、user.email？）：{}".format(label, err))
            continue
        if email in allowed:
            continue
        failed = True
        print("{} email 是 {}，不在允許清單".format(label, email))
        if os.environ.get(env_name):
            print("  環境變數 {} 會蓋過 git config，先拿掉它".format(env_name))
    if failed:
        print(fix_hint(allowed), end="")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
