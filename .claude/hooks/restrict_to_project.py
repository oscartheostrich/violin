#!/usr/bin/env python3
"""
PreToolUse hook: 拒绝 Edit / Write / NotebookEdit 操作项目目录之外的文件，
以及 Bash 命令中对项目目录之外路径的写操作。

由 init_security.py 生成到 <wiki_root>/.claude/hooks/restrict_to_project.py。

退出码:
  0  = 放行（路径在项目内或无写操作）
  2  = 拒绝（路径超出项目目录或检测到外部写操作）

Claude Code 规范: exit code 2 阻止工具执行，错误信息写入 stderr。
"""
from __future__ import annotations

import json
import os
import re
import shlex
import sys

PROJECT_ROOT = os.path.realpath(os.path.join(os.path.dirname(__file__), "..", ".."))

# Claude Code 为每个项目分配的私有存储目录（记忆、会话状态等）：
#   ~/.claude/projects/<slug>/    slug = 项目绝对路径的 "/" 全部替换为 "-"
#
# 该目录在 PROJECT_ROOT 之外，此前被无条件拒绝，导致装了本 hook 的 wiki
# 无法写入或订正自己的记忆——且 matcher 含 Bash，改用 shell 同样被拦，
# 没有合规绕行路径（RFC-shengjing-0014）。它不属于本 hook 想防的风险类别：
# hook 防的是越界改**他人**源码，而这是本项目自己的私有存储。
#
# 只放行**本项目自己**那一个 slug 目录，不放行 ~/.claude/projects/ 全体——
# 否则一个 wiki 就能改另一个 wiki 的记忆。
_PROJECT_SLUG = PROJECT_ROOT.replace(os.sep, "-")
PROJECT_STORAGE = os.path.realpath(
    os.path.join(os.path.expanduser("~"), ".claude", "projects", _PROJECT_SLUG)
)

# 允许写入的系统目录白名单（除项目目录之外）：
# /tmp 是系统级临时区，脚本常用作暂存（gitmsg、备份、测试 fixture 等），
# 限制它会让常规工作流（如 git commit -F /tmp/gitmsg_*、tmpfile 测试）失效。
#
# 前缀必须先 realpath 再比对：_in_allowed() 收到的路径已经过 realpath，
# 而 macOS 的 /tmp、/var 都是符号链接（→ /private/tmp、/private/var），
# 拿 /private/tmp/x 去匹配字面量 "/tmp/" 永远为假——白名单在 macOS 上
# 一条都不生效，两个 wiki 各报了一次（RFC-iliad-0003 #1161、
# RFC-sleepwalkers-0002 #589）。Linux 上 realpath 是恒等变换，行为不变。
#
# 原字面前缀一并保留：realpath 只解析本机的链接状况，而调用方也可能直接
# 传入未解析的字面路径；两者去重后同时放行，不依赖某一侧的形态。
_ALLOWED_EXTERNAL_PREFIXES = tuple(dict.fromkeys(
    p + os.sep
    for base in ("/tmp", "/var/tmp")
    for p in (base, os.path.realpath(base))
))

_ALLOWED_ROOTS = (PROJECT_ROOT, PROJECT_STORAGE)


def _in_allowed(real: str) -> bool:
    """real（须已 realpath）是否落在放行根目录或白名单系统前缀内。

    Bash 与 Edit/Write 两条分支共用本函数。此前两条路径各自实现越界判定，
    白名单只加在 _is_external() 一侧，导致同一个 /tmp/x.md「Bash 写得进、
    Write 写不进」——判定分散必然漂移（RFC-shengjing-0014）。

    根目录匹配必须带 os.sep 边界：~/.claude/projects/ 下 slug 互为字符串
    前缀（如 -home-baojie-work-knowledge 是 -home-baojie-work-knowledge-memex
    的前缀），裸 startswith(root) 会让父目录项目误得子项目的写权限。
    """
    if any(real == root or real.startswith(root + os.sep) for root in _ALLOWED_ROOTS):
        return True
    return real.startswith(_ALLOWED_EXTERNAL_PREFIXES)

# `$MEMEX_ROOT` / `${MEMEX_ROOT}` / `~/memex` 在 hook 执行前未必已展开；
# 这里只匹配**紧跟在重定向操作符后的目标操作数**。不得退回 settings.json 的
# 全串通配——那会把 heredoc 正文或 --note 里的 `>` 与脚本路径拼成假写入
# （#1534/#1810）。
_MEMEX_ROOT_EXPR = r"(?:\$(?:MEMEX_ROOT|\{MEMEX_ROOT\})|~/memex)"
_MEMEX_REDIRECT_RE = re.compile(
    r">>?\s*(?:"
    rf'"(?P<double>{_MEMEX_ROOT_EXPR}(?:/[^"\n]*)?)"|'
    rf"'(?P<single>{_MEMEX_ROOT_EXPR}(?:/[^'\n]*)?)'|"
    rf"(?P<bare>{_MEMEX_ROOT_EXPR}(?:/[^\s;|&'\"\n>]*)?)"
    r")"
)

# Bash 写操作静态检测。每条规则从命令中提取写目标，按「该位置的 cwd」解析后判越界。
#
# 相对路径不再一律视为项目内（#2526 第二班）：旧版对相对路径直接放行，于是
# `cd /outside && echo x > f`、`p='/outside/f'; open(p, 'w')` 都能写到项目外。
# 现在相对路径按 hook 输入里的 cwd 解析，并跟踪命令里的 `cd`；`cd` 到无法静态
# 解析的目录（`cd "$(...)"`、`cd -`）之后，相对写目标一律拒绝——agent 改用绝对
# 路径即可自行通过，不会死锁。
#
# 已知边界（静态扫描做不到，hook 只是纵深防御，不是沙箱）：运行时才算出的路径
# （os.path.join(os.environ[...]) 、mktemp 结果）、子 shell `( cd x; ... )` 结束后
# cwd 的恢复（按仍在 x 处理，偏保守）、脚本文件内部的写入。

_QUOTED_TARGET = r"""(?:"(?P<dq>[^"\n]+)"|'(?P<sq>[^'\n]+)'"""
_TARGET = _QUOTED_TARGET + r"""|(?P<bare>[^\s;|&'"\n<>()=][^\s;|&'"\n<>()]*))"""

# 目标由正则的 dq/sq/bare 组给出的规则
_TARGET_PATTERNS: list[tuple[re.Pattern, str]] = [
    # Shell 重定向写入（含 2> / >>）；排除 >&2、=>、->、<>
    (re.compile(r"(?<![<=\-])>>?(?!&)\s*" + _TARGET), "shell redirect"),
    # Python open() 写/追加/独占创建模式，目标为字面量
    (re.compile(r"""\bopen\s*\(\s*[rbf]{0,2}""" + _QUOTED_TARGET + r""")\s*,\s*(?:mode\s*=\s*)?[rbf]{0,2}["'][wax]"""),
     "Python open() write/append"),
    # Path('...').write_text / write_bytes
    (re.compile(r"""\bPath\s*\(\s*[rbf]{0,2}""" + _QUOTED_TARGET + r""")\s*\)\s*\.\s*write_(?:text|bytes)\s*\("""),
     "Python Path.write_*"),
    # dd of=
    (re.compile(r"\bdd\b[^\n;|&]*\bof=" + _TARGET), "dd of="),
]

# 参数列表型命令：目标从参数里挑（cp/mv/install 取 -t 或末参，tee 取全部，sed -i 取末参）
_ARGLIST_RE = re.compile(r"(?:^|(?<=[\s;&|(]))(cp|mv|install|tee|sed)\b([^;&|\n]*)")

# cd / pushd；目标可为引号串、裸词或省略（= $HOME）
_CD_RE = re.compile(
    r"(?:^|(?<=[;&|(\n])|(?<=\bthen)|(?<=\bdo))\s*(?:cd|pushd)(?=[\s;&|)]|$)[ \t]*"
    r"""(?:"(?P<dq>[^"\n]*)"|'(?P<sq>[^'\n]*)'|(?P<bare>[^\s;&|)]+))?"""
)

# 命令内的 shell 赋值 VAR=... 与 Python 赋值 var = '...' / Path('...')，用于一跳变量追踪
_SHELL_ASSIGN_RE = re.compile(
    r"""(?:^|(?<=[\s;&|(]))(?:export\s+)?([A-Za-z_]\w*)=(?:"([^"\n]*)"|'([^'\n]*)'|([^\s;&|'"()]+))"""
)
_PY_ASSIGN_RE = re.compile(
    r"""\b([A-Za-z_]\w*)\s*=\s*(?:Path\s*\(\s*)?[rbf]{0,2}(?:"([^"\n]+)"|'([^'\n]+)')"""
)

_VAR_RE = re.compile(r"\$(?:\{(\w+)\}|(\w+))")

_UNKNOWN = object()  # cwd 无法静态解析

# heredoc 正文是数据不是命令：shell 层规则（重定向、cd、cp/tee…）扫描前先抹成等长空白，
# 否则 XML 的 `<b>x</b>`、提交消息里的 `a > b` 都会被当成重定向。Python 规则仍扫全文。
_HEREDOC_RE = re.compile(r"<<-?[ \t]*(['\"]?)(\w+)\1[^\n]*\n(.*?)(?:\n[ \t]*\2[ \t]*(?=\n|$)|\Z)", re.S)


def _blank_heredocs(command: str) -> str:
    def blank(m: re.Match) -> str:
        body_start, body_end = m.span(3)
        body = re.sub(r"[^\n]", " ", m.group(3))
        return command[m.start():body_start] + body + command[body_end:m.end()]
    return _HEREDOC_RE.sub(blank, command)


def _quoted_spans(text: str) -> list[tuple[int, int]]:
    """引号串的 [起, 止) 区间。引号里的 `>`、`cd`、`cp` 是参数文本（sed 脚本、echo 文本），
    不是 shell 操作；但引号串本身可以是操作数（`> "/x"`），所以只按「操作符位置」判。"""
    spans: list[tuple[int, int]] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        if ch in "'\"":
            j = i + 1
            while j < n and text[j] != ch:
                j += 2 if ch == '"' and text[j] == "\\" else 1
            spans.append((i, j + 1))
            i = j + 1
            continue
        i += 1
    return spans


def _inside(spans: list[tuple[int, int]], pos: int) -> bool:
    return any(a < pos < b for a, b in spans)


def _group(m: re.Match) -> str | None:
    for name in ("dq", "sq", "bare"):
        v = m.groupdict().get(name)
        if v is not None:
            return v
    return None


def _expand(token: str, shell_vars: dict[str, str]) -> str | None:
    """展开 $VAR / ${VAR} / ~；有变量展不开（运行时值）则返回 None。"""
    missing = False

    def sub(m: re.Match) -> str:
        nonlocal missing
        name = m.group(1) or m.group(2)
        if name in shell_vars:
            return shell_vars[name]
        if name in os.environ:
            return os.environ[name]
        missing = True
        return ""

    out = _VAR_RE.sub(sub, token)
    if missing or "`" in out or "$" in out:
        return None
    return os.path.expanduser(out)


def _shell_vars(command: str) -> dict[str, str]:
    found: dict[str, str] = {}
    for m in _SHELL_ASSIGN_RE.finditer(command):
        value = next(v for v in m.groups()[1:] if v is not None)
        expanded = _expand(value, found)
        if expanded is not None:
            found[m.group(1)] = expanded
    return found


def _cd_timeline(command: str, cwd: str, shell_vars: dict[str, str]) -> list[tuple[int, object]]:
    """[(命令内位置, 此后的 cwd)]，cwd 可能是 _UNKNOWN。"""
    timeline: list[tuple[int, object]] = [(0, cwd)]
    current: object = cwd
    quoted = _quoted_spans(command)
    for m in _CD_RE.finditer(command):
        if _inside(quoted, m.start() + len(m.group(0)) - len(m.group(0).lstrip())):
            continue
        target = _group(m)
        if target is None:
            target = "~"
        if target == "-" or current is _UNKNOWN and not target.startswith(("/", "~", "$")):
            current = _UNKNOWN
        else:
            expanded = _expand(target, shell_vars)
            if expanded is None:
                current = _UNKNOWN
            else:
                base = current if current is not _UNKNOWN else "/"
                current = os.path.realpath(os.path.join(base, expanded))
        timeline.append((m.end(), current))
    return timeline


def _cwd_at(timeline: list[tuple[int, object]], pos: int) -> object:
    cwd = timeline[0][1]
    for at, value in timeline:
        if at > pos:
            break
        cwd = value
    return cwd


def _arglist_targets(cmd: str, args: str) -> list[str]:
    try:
        tokens = shlex.split(args, comments=False)
    except ValueError:
        tokens = args.split()
    tokens = [t for t in tokens if not re.match(r"\d*[<>]", t)]  # 2>/dev/null 等重定向不是操作数
    if cmd == "sed":
        if not any(t == "-i" or (t.startswith("-") and not t.startswith("--") and "i" in t[1:])
                   or t.startswith("--in-place") for t in tokens):
            return []
        files = [t for t in tokens if not t.startswith("-")]
        return files[-1:] if len(files) >= 2 else []
    if cmd == "tee":
        return [t for t in tokens if not t.startswith("-")]
    # cp / mv / install
    for i, t in enumerate(tokens):
        if t in ("-t", "--target-directory") and i + 1 < len(tokens):
            return [tokens[i + 1]]
        if t.startswith("--target-directory="):
            return [t.split("=", 1)[1]]
    operands = [t for t in tokens if not t.startswith("-")]
    return operands[-1:] if len(operands) >= 2 else []


def _py_var_targets(command: str) -> list[tuple[int, str, str]]:
    """Python 一跳变量：p = '/x'；随后 open(p, 'w') / p.write_text(...) / open(p / 'y', 'w')。"""
    assigned: dict[str, list[str]] = {}
    for m in _PY_ASSIGN_RE.finditer(command):
        assigned.setdefault(m.group(1), []).append(m.group(2) or m.group(3))
    hits: list[tuple[int, str, str]] = []
    for var, values in assigned.items():
        v = re.escape(var)
        uses = (
            (re.compile(rf"""\bopen\s*\(\s*\(?\s*{v}\b[^,\n]*,\s*(?:mode\s*=\s*)?[rbf]{{0,2}}["'][wax]"""),
             "Python open() via variable"),
            (re.compile(rf"""\b{v}\b(?:\s*/\s*[^\n()]+?)?\s*\)?\s*\.\s*write_(?:text|bytes)\s*\("""),
             "Python write_* via variable"),
        )
        for pattern, label in uses:
            for m in pattern.finditer(command):
                for value in values:
                    hits.append((m.start(), value, label))
    return hits


def _is_external(path: str, cwd: object = PROJECT_ROOT) -> bool:
    """如果 path 解析后不在任何放行范围内，返回 True。

    放行范围见 _in_allowed()：项目目录、本项目私有存储、/tmp 与 /var/tmp。
    相对路径按 cwd 解析；cwd 未知（_UNKNOWN）时相对路径视为越界。
    """
    if not path:
        return False
    path = os.path.expanduser(path)
    if path.startswith("/dev/"):
        return False  # /dev/* 是内核设备节点，写入无副作用，不属于越界文件写
    if not os.path.isabs(path):
        if cwd is _UNKNOWN:
            return True
        path = os.path.join(str(cwd), path)
    return not _in_allowed(os.path.realpath(path))


def _scan_bash_writes(command: str, cwd: str | None = None) -> list[str]:
    """扫描 Bash 命令中对外部路径的写操作，返回违规描述列表。

    cwd 是命令开始执行时的工作目录（hook 输入的 cwd 字段），缺省为项目根。
    """
    violations: list[str] = []
    for match in _MEMEX_REDIRECT_RE.finditer(command):
        target = next(
            value
            for value in (match.group("double"), match.group("single"), match.group("bare"))
            if value is not None
        )
        violations.append(f"shell redirect to memex: {target}")
    memex_reported = bool(violations)

    shell_text = _blank_heredocs(command)
    shell_vars = _shell_vars(shell_text)
    timeline = _cd_timeline(shell_text, os.path.realpath(cwd or PROJECT_ROOT), shell_vars)
    quoted = _quoted_spans(shell_text)

    candidates: list[tuple[int, str, str]] = []
    for pattern, label in _TARGET_PATTERNS:
        shell_level = label in ("shell redirect", "dd of=")
        for m in pattern.finditer(shell_text if shell_level else command):
            if shell_level and _inside(quoted, m.start()):
                continue
            target = _group(m)
            if target is not None:
                candidates.append((m.start(), target, label))
    for m in _ARGLIST_RE.finditer(shell_text):
        if _inside(quoted, m.start(1)):
            continue
        for target in _arglist_targets(m.group(1), m.group(2)):
            candidates.append((m.start(), target, f"{m.group(1)} to external"))
    candidates.extend(_py_var_targets(command))

    seen: set[tuple[str, str]] = set()
    for pos, raw, label in candidates:
        if memex_reported and label == "shell redirect" and "memex" in raw.lower():
            continue  # 已由 _MEMEX_REDIRECT_RE 报过
        expanded = _expand(raw, shell_vars)
        if expanded is None:
            continue  # 运行时才知道的目标（mktemp 结果等），静态无法判定
        here = _cwd_at(timeline, pos)
        if _is_external(expanded, here):
            if here is _UNKNOWN and not os.path.isabs(expanded):
                desc = f"{label}: {raw}（cd 到无法静态解析的目录后写相对路径，请改用绝对路径）"
            else:
                desc = f"{label}: {raw}"
            if (desc, label) not in seen:
                seen.add((desc, label))
                violations.append(desc)
    return violations


# 裸 git commit 检测：settings.json 的 deny 规则只会给 agent 一句 "has been denied"，
# 拿不到纠正指引，只能反复试错烧轮次。hook 先于权限层运行，在这里拦截并给出确切的
# 替代命令，让 agent 当轮自我纠正（教学式 deny）。
_GIT_COMMIT_RE = re.compile(
    r"(?:^|[;&|]\s*|\benv\s+[^;&|]*\s)"
    r"git\s+(?:-[a-zA-Z]\s+\S+\s+|-[-a-zA-Z=]+\s+)*commit\b"
)


# 引号里的内容是参数（grep 的模式、echo 的文本），不是命令：先抹掉再判，
# 否则 `grep -E "a|git commit" x.md` 里的 `|git commit` 会被当成管道后的 git commit（#2522）
_QUOTED_RE = re.compile(r"'[^']*'|\"(?:\\.|[^\"\\])*\"")


def _detect_bare_git_commit(command: str) -> bool:
    """True 当命令直接调用 git commit（未经 skill_commit.sh 授权包装器）。"""
    if "skill_commit.sh" in command or "wiki_commit.sh" in command:
        return False  # 授权包装器内部的 git commit 由 allow 规则放行
    return bool(_GIT_COMMIT_RE.search(_QUOTED_RE.sub('""', command)))


def main() -> int:
    data = json.load(sys.stdin)
    tool_input = data.get("tool_input", {})
    tool_name = data.get("tool_name", "")

    if tool_name == "Bash":
        command = tool_input.get("command", "")
        # 教学式拦截：裸 git commit → 给出确切替代命令（agent 当轮自我纠正）
        if _detect_bare_git_commit(command):
            print(
                "[restrict_to_project] 已拒绝：直接调用 git commit 被项目权限禁止。\n"
                "  ✅ 请改用授权提交包装器（与 git commit 参数完全兼容）：\n"
                '     bash wiki/scripts/skill_commit.sh -m "<提交消息>"\n'
                "     bash wiki/scripts/skill_commit.sh -F <消息文件>\n"
                "  先 git add 需要提交的文件（禁止 git add -A / git add .），再调用包装器。\n"
                "  依据：CONSTITUTION 授权提交路径条款。",
                file=sys.stderr,
            )
            return 2
        violations = _scan_bash_writes(command, data.get("cwd") or os.getcwd())
        if violations:
            print(
                "[restrict_to_project] 已拒绝 Bash 命令：检测到对项目外路径的写操作\n"
                + "\n".join(f"  {v}" for v in violations)
                + f"\n  项目目录: {PROJECT_ROOT}",
                file=sys.stderr,
            )
            return 2
        return 0

    # Edit / Write / NotebookEdit：检查文件路径
    path = tool_input.get("file_path") or tool_input.get("notebook_path", "")
    if not path:
        return 0

    # expanduser 不可省：realpath 不展开 "~"，会把 "~/x" 当相对路径拼到 cwd 之后，
    # 从而落进 PROJECT_ROOT 内被判放行——而工具随后展开 "~" 实际写到项目外。
    # 这是 false-allow 绕过，不只是与 Bash 分支不一致（RFC-shengjing-0014 P3）。
    path = os.path.expanduser(path)
    if not os.path.isabs(path):
        path = os.path.join(data.get("cwd") or os.getcwd(), path)
    real_path = os.path.realpath(path)
    if not _in_allowed(real_path):
        print(
            f"[restrict_to_project] 已拒绝 {tool_name}：\n"
            f"  路径: {real_path}\n"
            f"  超出项目目录: {PROJECT_ROOT}\n"
            f"  （项目私有存储 {PROJECT_STORAGE} 亦放行）",
            file=sys.stderr,
        )
        return 2

    return 0


if __name__ == "__main__":
    sys.exit(main())
