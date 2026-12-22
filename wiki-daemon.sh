#!/usr/bin/env bash
# wiki-daemon.sh — Wiki 守护进程管理（通用 example）
#
# 用法:
#   ./wiki-daemon.sh start     # 启动（端口只取 local/config.md 的 PORT）
#   ./wiki-daemon.sh stop      # 停止（看门狗 + node 整个进程组）
#   ./wiki-daemon.sh restart   # 重启
#   ./wiki-daemon.sh status    # 查看状态（报实际监听端口；未运行时退出码 3）
#   ./wiki-daemon.sh log       # 实时查看日志
#
# 端口契约（#2204；2026-12-01 各站连环端口错位后重写）：
#   - 端口**只从 local/config.md 的 PORT 读**，不接受命令行端口、没有默认值。
#     缺 PORT 即报错退出：任何默认值都会被所有缺配置的站共用，正是串端口的来源。
#   - 端口被占**报错退出，不顺延**（serve.js 退出码 3，看门狗据此停止重启）。
#   - 运行状态记在站内 local/tmp/wiki-daemon/（watchdog.pid / node.pid / port），
#     看门狗以独立进程组启动；stop 按进程组整体终止，不按命令行匹配（那会误杀别的站）。
#   - status 读 serve.js 写的 port 文件，报**实际**监听端口，与配置不一致时告警。

set -euo pipefail

# 站点根 = 本脚本所在目录。下面所有相对路径以它为准，不依赖调用者的 cwd。
SITE_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SITE_ROOT"

# === 根锚点 MEMEX_ROOT：三段解析链 ===
# ref/spec/sys-runtime-environment.md §3 R1 / §8.0 Q1：
#   $MEMEX_ROOT → $HOME/memex（默认寻找项，标准安装要求建的 symlink）→ 两档皆空则终止。
# 「默认寻找项」不是「写死路径」：前者找不到就继续往下走并报出锚点名，
# 后者找不到就崩在死路上（#311）。两档皆空时若不在这里失败，下游只会报
# 「✗ 未找到: /wiki/scripts/build_registry.py」——报的是症状，指不回锚点（§3 R3）。
: "${MEMEX_ROOT:=$([ -d "${HOME}/memex" ] && echo "${HOME}/memex" || true)}"
if [[ -z "${MEMEX_ROOT}" ]]; then
  echo "✗ 锚点 MEMEX_ROOT 未设置，且默认寻找项 ~/memex 不存在" >&2
  echo "  怎么配：建 ~/memex symlink 指向 memex 克隆位置（推荐），" >&2
  echo "         或在 ~/.bashrc / ~/.zshrc 中加一行 export MEMEX_ROOT=/path/to/memex" >&2
  exit 2
fi

# === 项目配置 ===
# WIKI_NAME 只用于识别旧版副本留下的 /tmp/<名>-wiki.pid（见 _stop_legacy）。
WIKI_NAME="violin"

PUBLIC_DIR="docs/wiki"
REGISTRY_SCRIPT="$MEMEX_ROOT/wiki/scripts/build_registry.py"
SERVE_SCRIPT="$MEMEX_ROOT/wiki/server/serve.js"
LOG_FILE="logs/wiki-server.log"
# 运行状态放站内（local/tmp/ 已在 .gitignore 模板里）。旧版放 /tmp/<WIKI_NAME>-wiki.pid，
# 两个站同名或拷了别站的副本时会共用一个 pid 文件。
RUN_DIR="$SITE_ROOT/local/tmp/wiki-daemon"
WATCHDOG_PID_FILE="$RUN_DIR/watchdog.pid"
NODE_PID_FILE="$RUN_DIR/node.pid"
PORT_FILE="$RUN_DIR/port"
LEGACY_PID_FILE="/tmp/${WIKI_NAME}-wiki.pid"
# serve.js 端口被占时的退出码（serve.js 的 EXIT_PORT_IN_USE）
EXIT_PORT_IN_USE=3

# === 解释器锚点 MEMEX_PYTHON（RFC-IceAndFire-0002 → oracle 2026-08-24 裁定）===
# ref/spec/sys-runtime-environment.md §3 R4：**一档都不猜**——不按 PATH 猜、
# 不向目录树查找、不回落系统 python3。解释器位置是这台机器的事实，只有机器主人
# 知道（同一台机器上常有多个都「能跑」而装包位置互不可见的候选）。
#
# 此前这里是「环境变量 PYTHON_BIN → 项目 .venv → 系统 python3」的三档猜测：
# 猜中系统 python3 而依赖装在别处时，build_registry.py 一句 import yaml 就
# ModuleNotFoundError，set -euo pipefail 下 _start 当场中止——node 从未启动，终端
# 只剩下面那行「重建 pages.json...」，用户会往端口占用/node 没装的方向误诊（#763）。
#
# 不读 local/config.md 里的 PYTHON_BIN（那是 BRH5 固化的同一个值的派生副本）：
# shell 侧读该文件要调 config_utils.py，而那本身就需要一个已经能用的解释器（鸡生蛋）。
#
# 必须放在顶层而非 _start 内：_status 也要用（见下方 fts entries 计数）。
PY_HINT="在 ~/.bashrc 或 ~/.zshrc 中加一行 export MEMEX_PYTHON=<python 解释器绝对路径>（需 >= 3.10，且同解释器的 -m pip 可用）"
if [[ -z "${MEMEX_PYTHON:-}" ]]; then
  echo "✗ 锚点 MEMEX_PYTHON 未设置（本项目不猜解释器：不按 PATH 猜、不查目录树、不回落系统 python3）" >&2
  echo "  怎么配：${PY_HINT}" >&2
  exit 2
fi
if [[ ! -x "${MEMEX_PYTHON}" ]]; then
  echo "✗ 锚点 MEMEX_PYTHON 指向的不是可执行文件：${MEMEX_PYTHON}" >&2
  echo "  怎么配：${PY_HINT}" >&2
  exit 2
fi

# ── 内部函数 ──────────────────────────────────────────────────────────────────

# 读 local/config.md 的 PORT。复用 config_utils.read_config_field（KEY=value 与
# 表格两种写法都认），不在 shell 里另写一份解析——两份必漂。
_config_port() {
  "$MEMEX_PYTHON" - "$MEMEX_ROOT/wiki/scripts" "$SITE_ROOT" <<'PORT_PY' 2>/dev/null || true
import sys
sys.path.insert(0, sys.argv[1])
from config_utils import read_config_field
print((read_config_field(sys.argv[2], 'PORT') or '').strip())
PORT_PY
}

# 端口上是否已有监听者（bash 内建 /dev/tcp，不依赖 lsof/ss）
_port_busy() {
  (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null
}

_pgid_of() {
  ps -o pgid= -p "$1" 2>/dev/null | tr -d ' '
}

# pid 是否是本脚本起的看门狗：活着、是自己进程组的组长、命令行里有 _watchdog。
# 只核对这一个 pid 的身份，不按命令行去全机搜（pgrep -f 会误杀别的站）。
_is_our_leader() {
  local pid=$1
  [[ "$pid" =~ ^[0-9]+$ ]] || return 1
  kill -0 "$pid" 2>/dev/null || return 1
  [[ "$(_pgid_of "$pid")" == "$pid" ]] || return 1
  ps -o args= -p "$pid" 2>/dev/null | grep -q '_watchdog'
}

_watchdog_pid() {
  [[ -f "$WATCHDOG_PID_FILE" ]] && cat "$WATCHDOG_PID_FILE"
}

_is_running() {
  local pid
  pid="$(_watchdog_pid)" || return 1
  _is_our_leader "$pid"
}

# 记录的进程组还有成员、组长看门狗却已死（被 kill -9 等）→ 输出 pgid。
# 组长活着则不算：要么正常运行，要么 pid 被系统复用（那个组不是我们的）。
_orphan_group() {
  local wpid
  wpid="$(_watchdog_pid)" || return 1
  [[ "$wpid" =~ ^[0-9]+$ ]] || return 1
  kill -0 "$wpid" 2>/dev/null && return 1
  kill -0 -- "-$wpid" 2>/dev/null && echo "$wpid"
}

# 旧版副本（pid 在 /tmp/<名>-wiki.pid、看门狗不自成进程组）是否还在跑
_legacy_pid() {
  [[ -f "$LEGACY_PID_FILE" ]] || return 1
  local pid; pid="$(cat "$LEGACY_PID_FILE")"
  [[ "$pid" =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null \
    && ps -o args= -p "$pid" 2>/dev/null | grep -q '_watchdog' && echo "$pid"
}

# 端口占用者（尽力而为，只用于报错提示）
_port_owner_hint() {
  if command -v lsof >/dev/null 2>&1; then
    lsof -nP -iTCP:"$1" -sTCP:LISTEN 2>/dev/null | sed 's/^/    /' || true
  elif command -v ss >/dev/null 2>&1; then
    ss -ltnp "sport = :$1" 2>/dev/null | sed 's/^/    /' || true
  fi
}

_start() {
  if _is_running; then
    echo "[wiki] 已在运行 (看门狗 pid=$(_watchdog_pid))，使用 restart 重启"
    return 0
  fi
  local legacy orphan
  if legacy="$(_legacy_pid)"; then
    echo "✗ 旧版守护进程仍在运行 (pid=${legacy} ，记录于 ${LEGACY_PID_FILE} )" >&2
    echo "  先 ./wiki-daemon.sh stop（新版 stop 会一并停掉它），再 start" >&2
    exit 1
  fi
  if orphan="$(_orphan_group)"; then
    echo "✗ 看门狗已退出，但进程组 ${orphan} 仍有残留进程（多半是孤儿 node）" >&2
    echo "  先 ./wiki-daemon.sh stop 收掉，再 start" >&2
    exit 1
  fi

  PORT="$(_config_port)"
  if [[ -z "$PORT" ]]; then
    echo "✗ local/config.md 里没有 PORT（或文件不存在）" >&2
    echo "  端口只从这里读，不设默认值——默认值会被所有缺配置的站共用，互相抢端口。" >&2
    echo "  怎么配：在 local/config.md 加一行 PORT=<端口>，挑一个本机其它站没用的" >&2
    exit 2
  fi
  if ! [[ "$PORT" =~ ^[0-9]+$ ]] || (( PORT < 1 || PORT > 65535 )); then
    echo "✗ local/config.md 的 PORT 不是合法端口：${PORT}" >&2
    exit 2
  fi
  # 1024 以下是特权端口，普通用户绑定即 EACCES；早报比让 node 在看门狗里反复失败好查（buzhu 1022、leishu2 977）。
  if (( PORT < 1024 )); then
    echo "✗ local/config.md 的 PORT=${PORT} 是特权端口（<1024），普通用户绑不上；改到 1024–65535" >&2
    exit 2
  fi
  if _port_busy "$PORT"; then
    echo "✗ 端口 ${PORT} 已被占用（local/config.md 的 PORT），不启动、不顺延" >&2
    _port_owner_hint "$PORT" >&2
    echo "  若占用者是别的站：两站 PORT 撞了，改其中一站的 local/config.md" >&2
    exit 1
  fi

  for f in "$PUBLIC_DIR" "$REGISTRY_SCRIPT" "$SERVE_SCRIPT"; do
    if [[ ! -e "$f" ]]; then
      echo "✗ 未找到: $f" >&2; exit 1
    fi
  done
  if ! command -v node >/dev/null 2>&1; then
    echo "✗ 未找到 node，请先安装 Node.js" >&2; exit 1
  fi
  # 提前把「解释器缺依赖」变成一句可操作的提示。没有这一步时，用户看到的是
  # build_registry.py 内部的 ModuleNotFoundError traceback（还是在日志文件里），
  # 要自己反推「原来 daemon 用的不是我装依赖的那个 python」。
  if ! "$MEMEX_PYTHON" -c "import yaml" >/dev/null 2>&1; then
    echo "✗ 启动失败：${MEMEX_PYTHON} 缺少 PyYAML，build_registry.py 无法运行" >&2
    echo "  装依赖：\"${MEMEX_PYTHON}\" -m pip install -r requirements.txt" >&2
    echo "  不要运行 uv sync：空 pyproject.toml 会把 PyYAML 卸掉（#1153）" >&2
    echo "  换解释器：改 ~/.bashrc 里的 MEMEX_PYTHON，或 MEMEX_PYTHON=/path/to/python $0 start" >&2
    exit 1
  fi

  mkdir -p "$(dirname "$LOG_FILE")"

  # search.html 是独立静态入口；本地 serve.js 的 fallback 会掩盖它在产物中缺失，
  # 直到部署到纯静态主机才暴露为 404（#1542）。只补缺，不覆盖 BRH12 已本地化的成品。
  #
  # 源是 search.html.template（唯一一份源），本步骤自己做占位符替换。引擎侧不再存
  # 「模板 + 成品」两份逐字相同的源——那两份必然有一天不再相同（RFC-memex-0197，#1960；
  # #1957 的 Target 就漏掉了成品那份）。
  if [[ ! -f "$PUBLIC_DIR/search.html" ]]; then
    SEARCH_TPL="$MEMEX_ROOT/wiki/public/search.html.template"
    if [[ ! -f "$SEARCH_TPL" ]]; then
      echo "✗ 未找到搜索页入口模板: $SEARCH_TPL" >&2
      exit 1
    fi
    # wiki 名取自已实例化的 index.html 的 <title>——BRH12 早于本步骤，这个值一定就位。
    # ⛔ 不取 local/config.md 的 WIKI_NAME：那个字段由 BRH63（phase8）才写入，
    #    而 daemon 在建站早期就要启动，此时它多半还是目录名甚至不存在。
    SEARCH_WIKI_NAME=""
    if [[ -f "$PUBLIC_DIR/index.html" ]]; then
      SEARCH_WIKI_NAME=$(sed -n 's/.*<title>\(.*\)<\/title>.*/\1/p' "$PUBLIC_DIR/index.html" | head -1)
    fi
    if [[ -z "$SEARCH_WIKI_NAME" ]]; then
      # 宁可不补，也不把 {{Wiki Name}} 带进产物——docs/wiki/ 下不得存在含 {{ 的 HTML
      # （sys-deploy-url-resolution.md R5 推论 1），而占位符出厂正是 #847 那个原始事故。
      # 产物缺 search.html 由 verify_deploy.py 的 D09 抓，是既有观察点，不是新缺口。
      echo "[wiki] ⚠ 取不到 wiki 名（$PUBLIC_DIR/index.html 无 <title>），跳过补齐 search.html" >&2
    else
      "$MEMEX_PYTHON" - "$SEARCH_TPL" "$PUBLIC_DIR/search.html" "$SEARCH_WIKI_NAME" <<'SEARCH_PY'
import pathlib, sys
src, dest, name = sys.argv[1], sys.argv[2], sys.argv[3]
pathlib.Path(dest).write_text(
    pathlib.Path(src).read_text(encoding='utf-8').replace('{{Wiki Name}}', name),
    encoding='utf-8')
SEARCH_PY
      echo "[wiki] 已补齐搜索页入口 ($PUBLIC_DIR/search.html，源 search.html.template)"
    fi
  fi

  echo "[wiki] 重建 pages.json + pages.lite.json..."
  # 失败时必须自己报错：set -e 下若不接管，脚本会在这里静默 abort，终端只留下
  # 上面那行「重建 pages.json...」，node 从未启动，用户看不到任何原因。
  REG_OUTPUT="$("$MEMEX_PYTHON" "$REGISTRY_SCRIPT" "$PUBLIC_DIR/pages" \
    --out "$PUBLIC_DIR/pages.json" \
    --out-lite "$PUBLIC_DIR/pages.lite.json" 2>&1)" && REG_OK=0 || REG_OK=$?
  echo "$REG_OUTPUT" >> "$LOG_FILE"
  if [[ $REG_OK -ne 0 ]]; then
    echo "✗ 启动失败：build_registry.py 退出码 ${REG_OK} ，registry 未重建" >&2
    # 只挑与失败直接相关的行：[error] 是阻断原因，frontmatter/malformed 警告是最常见根因。
    # 无关的 alias 冲突、字数警告每次都有几十条，混在一起会把真正的原因淹掉。
    REG_CAUSE="$(echo "$REG_OUTPUT" | grep -E '^\[error\]|^\[warn\] (frontmatter|malformed)' || true)"
    [[ -z "$REG_CAUSE" ]] && REG_CAUSE="$(echo "$REG_OUTPUT" | tail -20)"
    echo "  原因：" >&2
    echo "$REG_CAUSE" | sed 's/^/    /' >&2
    echo "  完整输出: $LOG_FILE" >&2
    exit 1
  fi

  echo "[wiki] 重建全文索引 (fts-index.json)..."
  # RFC-tragedy-0006：全文搜索并非首页启动必需。FTS 构建失败时终端明确警告、
  # 不覆盖旧有效索引、不阻断基础网页服务启动。严格索引命令（直接运行脚本）和
  # 发布流程仍然失败，daemon 降级不改变那些契约。
  FTS_OUTPUT="$("$MEMEX_PYTHON" "$MEMEX_ROOT/wiki/scripts/build_fts_index.py" "." 2>&1)" && FTS_OK=0 || FTS_OK=$?
  echo "$FTS_OUTPUT" >> "$LOG_FILE"
  if [[ $FTS_OK -ne 0 ]]; then
    echo "  ⚠ 全文搜索未就绪（build_fts_index.py 退出码 ${FTS_OK} ）"
    echo "    详情见 $LOG_FILE"
    if [[ -f "$PUBLIC_DIR/data/fts-index.json" ]]; then
      echo "    使用磁盘上已有索引（可能过期），待 PN 赋号后重建"
    fi
  else
    echo "  ✓ 全文搜索已就绪"
  fi

  # 站点钩子：registry 与全文索引都写完后跑站内 local/hooks/post-registry.sh（若有）。
  # 必须排在 FTS 重建之后：build_fts_index.py 每次全量重写，排在前面的折字类钩子
  # （*_fts_fold、--single）会被它冲掉。
  # 站点自定义的显示加工（如按 booklist group 给书条加前缀）放这里，不改本副本——
  # 改副本的站会在下一次下发时被冲掉。失败只告警，不阻断启动。
  POST_REGISTRY_HOOK="local/hooks/post-registry.sh"
  if [[ -f "$POST_REGISTRY_HOOK" ]]; then
    echo "[wiki] 站点钩子 $POST_REGISTRY_HOOK ..."
    MEMEX_PYTHON="$MEMEX_PYTHON" PUBLIC_DIR="$PUBLIC_DIR" MEMEX_ROOT="$MEMEX_ROOT" \
      bash "$POST_REGISTRY_HOOK" >>"$LOG_FILE" 2>&1 \
      || echo "⚠ 站点钩子 $POST_REGISTRY_HOOK 退出非零（见 ${LOG_FILE} ），继续启动" >&2
  fi

  # 前端从第一次打开页面起就会 fetch 根目录 backlinks.json。生成器此前直到
  # BRH71（Phase 9）才首次被 lifecycle 调用，使 Phase 2 的“控制台无报错”
  # 长期带一条固定 404（#1530）。这里复用已有生成器；失败可降级启动，但不吞。
  echo "[wiki] 重建反向链接索引 (backlinks.json)..."
  if WIKI_ROOT="$PWD" "$MEMEX_PYTHON" "$MEMEX_ROOT/wiki/scripts/build_backlinks.py" >> "$LOG_FILE" 2>&1; then
    echo "  ✓ 反向链接索引已更新"
  else
    BACKLINKS_OK=$?
    echo "  ⚠ 反向链接索引未更新（build_backlinks.py 退出码 ${BACKLINKS_OK} ）——页面底部的「引用此页」区可能为空"
    echo "    详情见 $LOG_FILE ；修复后跑 OPS8 派生数据重建全套"
  fi

  # 失败不吞：#1089 判例——派生数据重建静默跳过，事后无人知道快照是陈旧的。
  # 启动路径不因此中止（同 FTS 的降级形态），但终端必须报出来。
  echo "[wiki] 重建知识量快照 (data/knowledge_latest.json)..."
  if "$MEMEX_PYTHON" "$MEMEX_ROOT/wiki/scripts/compute_knowledge.py" >> "$LOG_FILE" 2>&1; then
    echo "  ✓ 知识量快照已更新"
  else
    KNOW_OK=$?
    echo "  ⚠ 知识量快照未更新（compute_knowledge.py 退出码 ${KNOW_OK} ）——首页统计面板读的是旧数据"
    echo "    详情见 $LOG_FILE ；修复后跑 OPS8 派生数据重建全套"
  fi

  # ⚠️ RFC-tianlongbabu-0002：变量后紧跟中文标点时必须写 ${VAR} 并加一个空格。
  # macOS 自带 bash 3.2.57 会把多字节字符的首字节（全角逗号 ，= EF BC 8C）并入
  # 变量名，展开的是不存在的 PORT\xEF，set -u 下直接 unbound variable 中止脚本。
  # Linux bash 5.x 严格限定变量名为 [A-Za-z0-9_]，同一行完全正常——所以这类缺陷
  # 只在 macOS 上暴露，且报错指向一个明明赋过值的变量，极难诊断。
  # 全站约定见 ref/spec/sys-shell-conventions.md，回归测试见
  # wiki/tests/test_shell_var_multibyte_adjacency.py
  echo "[wiki] 以守护进程启动 (端口 ${PORT} ，崩溃自动重启)..."

  # 看门狗：node 退出后自动重启，带指数退避（1s → 2s → 4s → ... → 30s cap）
  # 若 node 连续运行超过 60s（说明不是瞬崩），退避重置为 1s。
  # node 以端口被占（退出码 3）或参数错误（2）退出时**不重启**：重试只会是同一个结果，
  # 旧版在这里死循环，配合 serve.js 的 +1 顺延把站点推到了别的站的端口上。
  # node 放后台再 wait：TERM 到达时 trap 立刻收掉 node 再退出，
  # 即使只有看门狗自己被 kill 也不留孤儿 node。
  _watchdog() {
    local backoff=1 last_start=0 uptime=0 rc=0 npid=""
    trap 'if [[ -n "$npid" ]]; then kill "$npid" 2>/dev/null; wait "$npid" 2>/dev/null; fi; rm -f "$NODE_PID_FILE"; exit 0' TERM INT
    while true; do
      last_start=$(date +%s)
      node "$SERVE_SCRIPT" "$PUBLIC_DIR" "$PORT" --fallback "$MEMEX_ROOT/wiki/public" \
        --port-file "$PORT_FILE" >> "$LOG_FILE" 2>&1 &
      npid=$!
      echo "$npid" > "$NODE_PID_FILE"
      rc=0
      wait "$npid" || rc=$?
      npid=""
      rm -f "$NODE_PID_FILE"
      uptime=$(($(date +%s) - last_start))
      if (( rc == EXIT_PORT_IN_USE )); then
        echo "[wiki] $(date '+%H:%M:%S') 端口 ${PORT} 被占用，看门狗退出（不顺延、不重试）" >> "$LOG_FILE"
        exit "$rc"
      fi
      if (( rc == 2 )); then
        echo "[wiki] $(date '+%H:%M:%S') serve.js 参数错误 (code=2)，看门狗退出" >> "$LOG_FILE"
        exit "$rc"
      fi
      # 运行超过 60 秒才退出 → 正常/偶发问题，重置退避
      if (( uptime > 60 )); then backoff=1; fi
      echo "[wiki] $(date '+%H:%M:%S') node 退出 (code=$rc, uptime=${uptime}s)，${backoff}s 后自动重启..." >> "$LOG_FILE"
      sleep $backoff
      (( backoff < 30 )) && (( backoff *= 2 ))
    done
  }

  # export 变量供 subshell 中的 _watchdog 使用
  export SERVE_SCRIPT PUBLIC_DIR PORT LOG_FILE MEMEX_ROOT NODE_PID_FILE PORT_FILE EXIT_PORT_IN_USE

  mkdir -p "$RUN_DIR"
  rm -f "$WATCHDOG_PID_FILE" "$NODE_PID_FILE" "$PORT_FILE"

  # set -m：后台作业自成进程组（pgid = 看门狗 pid），node 与 sleep 都在组内。
  # stop 时 kill 整个组，看门狗被 reparent 到 1 也逃不掉。bash 3.2 同样支持。
  set -m
  nohup bash -c "$(declare -f _watchdog); _watchdog" >> "$LOG_FILE" 2>&1 &
  local wpid=$!
  set +m
  echo "$wpid" > "$WATCHDOG_PID_FILE"

  # 等 serve.js 写出 port 文件（= 真正在监听），而不只看看门狗活着——
  # 旧版只看看门狗，node 因端口被占反复退出时也报「已启动」。
  local i=0 listening=0
  while (( i < 100 )); do
    if [[ -f "$PORT_FILE" ]]; then listening=1; break; fi
    kill -0 "$wpid" 2>/dev/null || break
    sleep 0.2; i=$(( i + 1 ))
  done

  if (( listening )); then
    local actual; actual="$(cut -d' ' -f1 "$PORT_FILE")"
    echo "[wiki] 已启动 (看门狗 pid=${wpid} ，端口 ${actual} )，日志: $LOG_FILE"
    echo "[wiki] 访问: http://localhost:${actual}"
  elif kill -0 "$wpid" 2>/dev/null; then
    echo "[wiki] ⚠ 看门狗在运行 (pid=${wpid} )，但 20s 内 node 未开始监听端口 ${PORT}" >&2
    echo "  查看: ./wiki-daemon.sh status / ./wiki-daemon.sh log" >&2
  else
    echo "✗ 启动失败：看门狗已退出（端口 ${PORT} 被占用或 node 启动即崩）" >&2
    echo "  日志尾部（${LOG_FILE} ）：" >&2
    tail -20 "$LOG_FILE" 2>/dev/null | sed 's/^/    /' >&2 || true
    rm -f "$WATCHDOG_PID_FILE" "$NODE_PID_FILE" "$PORT_FILE"
    exit 1
  fi
}

# 停旧版副本留下的守护进程：旧版看门狗不自成进程组，只能按 pid 停它本身，
# 再按父 pid（-P，不是按命令行 -f）停它的 node/sleep 子进程。
_stop_legacy() {
  local pid
  pid="$(_legacy_pid)" || { rm -f "$LEGACY_PID_FILE"; return 0; }
  echo "[wiki] 停止旧版守护进程 (pid=${pid} ，${LEGACY_PID_FILE} )..."
  # 顺序要紧：先冻结看门狗（不能再拉起新 node），再记下子进程 pid、杀子进程，最后杀看门狗。
  # 先杀看门狗的话子进程立刻被 reparent，-P 就再也找不到它们了（实测会留下孤儿 node）。
  kill -STOP "$pid" 2>/dev/null || true
  local kids k
  kids="$(pgrep -P "$pid" 2>/dev/null || true)"
  for k in $kids; do kill "$k" 2>/dev/null || true; done
  kill -9 "$pid" 2>/dev/null || true
  local i=0
  for k in $kids; do
    while kill -0 "$k" 2>/dev/null && (( i < 20 )); do sleep 0.25; i=$(( i + 1 )); done
    kill -9 "$k" 2>/dev/null || true
  done
  rm -f "$LEGACY_PID_FILE"
}

_stop() {
  _stop_legacy
  local wpid=""
  wpid="$(_watchdog_pid)" || true
  if [[ -z "$wpid" ]] || ! kill -0 -- "-$wpid" 2>/dev/null; then
    echo "[wiki] 未在运行"
    rm -f "$WATCHDOG_PID_FILE" "$NODE_PID_FILE" "$PORT_FILE"
    return 0
  fi
  # 组长还活着却不是看门狗 → pid 被系统复用了，这个组不是我们的，不碰
  if kill -0 "$wpid" 2>/dev/null && ! _is_our_leader "$wpid"; then
    echo "[wiki] ⚠ pid ${wpid} 已不是本站看门狗（pid 被复用），不动它；清理陈旧记录"
    rm -f "$WATCHDOG_PID_FILE" "$NODE_PID_FILE" "$PORT_FILE"
    return 0
  fi
  # 组长已死、组内还有成员 = 看门狗被 kill -9 后留下的 node，同样整组收掉
  echo "[wiki] 停止 (看门狗 pid=${wpid} ，连同进程组内 node)..."
  kill -TERM -- "-$wpid" 2>/dev/null || true
  local i=0
  while kill -0 -- "-$wpid" 2>/dev/null && (( i < 20 )); do
    sleep 0.25; i=$(( i + 1 ))
  done
  if kill -0 -- "-$wpid" 2>/dev/null; then
    echo "[wiki] 未响应，强制终止..."
    kill -KILL -- "-$wpid" 2>/dev/null || true
    sleep 0.5
  fi
  if kill -0 -- "-$wpid" 2>/dev/null; then
    echo "✗ 进程组 ${wpid} 仍有存活进程：" >&2
    ps -eo pid,pgid,args | awk -v g="$wpid" '$2 == g' | sed 's/^/    /' >&2 || true
    exit 1
  fi
  rm -f "$WATCHDOG_PID_FILE" "$NODE_PID_FILE" "$PORT_FILE"
  echo "[wiki] 已停止"
}

_status() {
  local cfg_port; cfg_port="$(_config_port)"
  if ! _is_running; then
    echo "[wiki] 未运行"
    local legacy orphan
    if legacy="$(_legacy_pid)"; then
      echo "  ⚠ 旧版守护进程仍在运行 (pid=${legacy} )，./wiki-daemon.sh stop 会一并停掉"
    fi
    if orphan="$(_orphan_group)"; then
      # 记录留着给 stop 用，不删
      echo "  ⚠ 看门狗已退出，但进程组 ${orphan} 仍有残留进程，./wiki-daemon.sh stop 收掉"
    else
      rm -f "$WATCHDOG_PID_FILE" "$NODE_PID_FILE" "$PORT_FILE"
    fi
    return 3
  fi
  local wpid npid="" actual="" owner=""
  wpid="$(_watchdog_pid)"
  [[ -f "$NODE_PID_FILE" ]] && npid="$(cat "$NODE_PID_FILE")"
  # port 文件是 serve.js 监听成功后写的「端口 pid」；pid 必须是当前这个 node 才算数
  if [[ -f "$PORT_FILE" ]]; then
    read -r actual owner < "$PORT_FILE" || true
    if [[ -z "$npid" || "$owner" != "$npid" ]]; then actual=""; fi
  fi
  echo "[wiki] 运行中 (看门狗 pid=${wpid} ，node pid=${npid:-无} )"
  echo "[wiki] 日志: $LOG_FILE"
  # RFC-tragedy-0006: 分项显示服务与 FTS 状态
  if [[ -n "$actual" ]] && _port_busy "$actual"; then
    echo "  服务    : READY  http://localhost:${actual}"
    if [[ -n "$cfg_port" && "$cfg_port" != "$actual" ]]; then
      echo "  ⚠ 配置端口 ${cfg_port} ≠ 实际端口 ${actual} ：local/config.md 在启动后改过，restart 生效"
    fi
  else
    echo "  服务    : STARTING  (node 尚未监听；配置端口 ${cfg_port:-未配置} ，详见 ./wiki-daemon.sh log)"
  fi
  # 分卷站写的是 data/fts/_index.json 清单（总数在其 entries 字段），单文件站写 fts-index.json
  if [[ -f "$PUBLIC_DIR/data/fts/_index.json" ]]; then
    local entry_count
    entry_count=$("$MEMEX_PYTHON" -c "import json; print(json.load(open('$PUBLIC_DIR/data/fts/_index.json')).get('entries','?'))" 2>/dev/null || echo '?')
    echo "  全文搜索: READY  (${entry_count} entries，分卷)"
  elif [[ -f "$PUBLIC_DIR/data/fts-index.json" ]]; then
    local entry_count
    entry_count=$("$MEMEX_PYTHON" -c "import json; d=json.load(open('$PUBLIC_DIR/data/fts-index.json')); print(len(d.get('entries',[])))" 2>/dev/null || echo '?')
    echo "  全文搜索: READY  (${entry_count} entries)"
  else
    echo "  全文搜索: NOT READY  索引文件不存在，PN 赋号完成后自动重建"
  fi
}

# ── 命令分发 ──────────────────────────────────────────────────────────────────

CMD="${1:-help}"

# 端口只从 local/config.md 读：旧版 `start <port>` 一律拒绝，免得手敲的端口
# 与 status / verify_deploy 读到的配置端口分家。
if [[ $# -gt 1 && ( "$CMD" == start || "$CMD" == restart ) ]]; then
  echo "✗ 不接受命令行端口（收到 ${2} ）：端口只从 local/config.md 的 PORT 读" >&2
  exit 2
fi

case "$CMD" in
  start)    _start ;;
  stop)     _stop ;;
  restart)  _stop; _start ;;
  status)   _status ;;
  log)      exec tail -f "$LOG_FILE" ;;
  *)
    echo "用法: $0 {start|stop|restart|status|log}"
    echo "  start          启动守护进程（端口取 local/config.md 的 PORT）"
    echo "  stop           停止守护进程（看门狗与 node 整组停）"
    echo "  restart        重启守护进程"
    echo "  status         查看运行状态（报实际监听端口；未运行退出码 3）"
    echo "  log            实时查看服务日志"
    exit 1
    ;;
esac
