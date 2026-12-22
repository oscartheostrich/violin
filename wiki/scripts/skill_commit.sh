#!/usr/bin/env bash
# skill_commit.sh — 授权 git commit 包装器
#
# 直接调用 `git commit` 已被 settings.json deny 列表拦截。
# 所有授权 skill 必须通过本脚本提交。
#
# 用法:
#   bash wiki/scripts/skill_commit.sh -m "消息"       # 模式 A：显式单行
#   bash wiki/scripts/skill_commit.sh -F <msgfile>    # 模式 B：显式消息文件（多行）
#   bash wiki/scripts/skill_commit.sh "消息"           # 模式 C：裸消息，自动补 -m
#   bash wiki/scripts/skill_commit.sh --amend --no-edit  # 模式 D：其他 git 选项透传
#
#   bash wiki/scripts/skill_commit.sh --paths-from <清单> -F <msgfile>
#       范围锁定：只提交清单里的路径（一行一个），对并发写索引免疫。见下方「并发」。
#
# 并发（judge R105 实测）：memex 常有多个实例同时在跑。调用方 `git add` 完、
# 本脚本 `git commit` 之前的那个窗口里，**别的实例可以往同一个索引里 stage 自己的文件**，
# 于是它们被这次 commit 一并带走——等于替一个还在干活的实例发布了它的半成品。
# R105 亲历：staged 21 个文件、提交出来 26 个，多的 5 个是并行 R108 的在途工作。
# 两条防线：
#   ① `--paths-from`：转成 `git commit --only -- <paths>`，索引里的其他文件一律不进；
#   ② 提交后**无条件打印实际提交的文件清单**，超范围当场可见，不必等下一个人发现。
#
# ⚠️ `--paths-from` 锁的是**路径**，不是**内容**：`git commit --only -- <paths>` 提交的是
# 这些路径的**工作区当前版本**，不是你 `git add` 的那份快照。所以它挡得住「别的文件被带走」，
# 挡不住「同一个文件里别人刚写下的改动被带走」——R107 用它提交时就带走了并发的 R112
# 对 `premium_quality_matrix.py` 的 53 行（b7dfd4a）。要挡这一层，提交前对清单里的每个路径
# 核一眼 `git diff --stat <path>`，或者等对方放锁。**工具到此为止，剩下的是纪律**（JDG282）。
#
# 分派判据（RFC-memex-0108）：首参数**是不是可识别的 git commit 选项**，
# 而非「是不是以 - 开头」。commit 消息完全可以以 - 开头（Markdown 列表项、
# 破折号起头的说明），旧判据会把 "-- 移除旧接口" 透传成
# `git commit -- 移除旧接口`——`--` 是 pathspec 分隔符，消息被当成了文件路径。
#
# 不变式：本脚本**任何路径都不会打开 Git 编辑器**，以免 butler / boot --auto
# 等无人值守流程挂起。零参数与模式 D 均有对应校验。
set -euo pipefail

usage() {
  cat >&2 <<'USAGE'
用法:
  bash wiki/scripts/skill_commit.sh -m "消息"          # 显式单行
  bash wiki/scripts/skill_commit.sh -F <消息文件>       # 显式多行
  bash wiki/scripts/skill_commit.sh "裸消息"            # 自动补 -m（消息可以 - 开头）
  bash wiki/scripts/skill_commit.sh --amend --no-edit  # 其他 git 选项（须含消息来源）
  bash wiki/scripts/skill_commit.sh --paths-from <清单> -F <消息文件>
                                                       # 范围锁定：只提交清单里的路径

注意: 本脚本**只做 commit，不做 stage**。调用方必须自己先 `git add <路径>`（或用
      --paths-from 给出路径清单），否则暂存区为空、脚本直接拒绝提交。
      名字里的 commit 就是它的全部职责——自动 `git add` 会破坏提交语义原子性，
      已于 memex#470 明确否决。
USAGE
}

# ── 范围锁定（--paths-from）─────────────────────────────────────────────
# 多实例并发时，索引是共享的：调用方 add 完到本脚本 commit 之间，别的实例 stage 的
# 文件会被一并带走。给出清单即改用 `git commit --only -- <paths>`，只提交这些路径。
PATHS_FILE=""
FILTERED_ARGS=()
while [ "$#" -gt 0 ]; do
  case "$1" in
    --paths-from)
      [ "$#" -ge 2 ] || { echo "错误: --paths-from 需要一个清单文件" >&2; usage; exit 2; }
      PATHS_FILE="$2"; shift 2 ;;
    --paths-from=*)
      PATHS_FILE="${1#--paths-from=}"; shift ;;
    *)
      FILTERED_ARGS+=("$1"); shift ;;
  esac
done
if [ "${#FILTERED_ARGS[@]}" -gt 0 ]; then
  set -- "${FILTERED_ARGS[@]}"
else
  set --
fi

COMMIT_PATHS=()
if [ -n "$PATHS_FILE" ]; then
  [ -f "$PATHS_FILE" ] || { echo "错误: 路径清单不存在: $PATHS_FILE" >&2; exit 2; }
  while IFS= read -r line; do
    [ -n "$line" ] || continue
    case "$line" in \#*) continue ;; esac
    if [ ! -e "$line" ] && ! git ls-files --error-unmatch -- "$line" >/dev/null 2>&1; then
      echo "错误: 清单里的路径既不在工作区也不在版本库: $line" >&2
      echo "      范围锁定拒绝提交不存在的路径——写错一行会静默漏掉整批改动。" >&2
      exit 2
    fi
    COMMIT_PATHS+=("$line")
  done < "$PATHS_FILE"
  [ "${#COMMIT_PATHS[@]}" -gt 0 ] || { echo "错误: 路径清单为空: $PATHS_FILE" >&2; exit 2; }
fi

# 提交后无条件打印实际提交了什么。超出预期范围时当场可见（R105 那次多了 5 个文件，
# 是提交完手动 git show 才发现的）。
report_committed() {
  echo "── 本次实际提交的文件 ──" >&2
  git show --stat --format='%h %s' HEAD >&2 || true
}

# 唯一提交出口。给了 --paths-from 就走 `--only <paths>`（对并发写索引免疫），
# 否则照旧提交当前暂存区；两条路径都在提交后打印实际提交的文件。
# 不用 exec：exec 会让 report_committed 永远跑不到。
do_commit() {
  if [ "${#COMMIT_PATHS[@]}" -gt 0 ]; then
    # `git commit --only -- <path>` 只认 git 已知的路径，未跟踪的新文件会直接报
    # 「未匹配任何 Git 已知文件」并中止。先给这类路径打 intent-to-add：
    # 它只在索引里登记「这个文件将要加入」、不暂存内容，--only 随后照常提交工作区版本，
    # 也不会把别的实例 stage 的东西卷进来。
    local pth
    for pth in "${COMMIT_PATHS[@]}"; do
      git ls-files --error-unmatch -- "$pth" >/dev/null 2>&1 || git add --intent-to-add -- "$pth"
    done
    git commit --only "$@" -- "${COMMIT_PATHS[@]}"
  else
    assert_staged_nonempty "$@"
    git commit "$@"
  fi
  report_committed
  # 各模式此前用 exec 提交，天然不会落到后面的分派逻辑；改成函数调用后必须显式退出，
  # 否则模式 A/B 提交完会继续掉进模式 D 的判定。
  exit 0
}

# 是否为可识别的 git commit 选项。用于把「选项」与「以 - 开头的消息」区分开。
# 未列入者一律视为消息内容——这正是修复 "-- 移除旧接口" 类输入的关键。
is_git_option() {
  case "$1" in
    -m|--message|-F|--file|-C|--reuse-message|-c|--reedit-message) return 0 ;;
    --amend|-a|--all|-s|--signoff|--no-verify|-n|--dry-run) return 0 ;;
    --allow-empty|--allow-empty-message|--no-edit|-e|--edit) return 0 ;;
    --reset-author|-v|--verbose|-q|--quiet|-i|--include|-o|--only|--) return 0 ;;
    --author=*|--date=*|--fixup=*|--squash=*|--message=*|--file=*) return 0 ;;
    -u|-u*|--untracked-files|--untracked-files=*) return 0 ;;
    *) return 1 ;;
  esac
}

# 参数中是否已含消息来源。没有的话 git 会打开编辑器 → 无人值守流程挂起。
has_message_source() {
  local a
  for a in "$@"; do
    case "$a" in
      -m|--message|--message=*|-F|--file|--file=*) return 0 ;;
      -C|--reuse-message|--reuse-message=*|-c|--reedit-message|--reedit-message=*) return 0 ;;
      --no-edit|--fixup=*|--squash=*) return 0 ;;
    esac
  done
  return 1
}

# 暂存区是否为空。无 HEAD（仓库首个提交）时与空树比较。
staged_is_empty() {
  if git rev-parse --verify -q HEAD >/dev/null 2>&1; then
    git diff --cached --quiet
  else
    git diff --cached --quiet "$(git hash-object -t tree /dev/null)"
  fi
}

# 空暂存断言（RFC-frontend-0006）：`git add` 的多个 pathspec 只要一个不匹配就
# 整体 abort、什么都不暂存，而 git commit 在空暂存下的退出码不足以让 butler
# --auto 等无人值守调用方察觉——一整轮工作会静默丢失。
#
# 豁免的是**会改变「commit 时实际暂存内容」的选项**，此时当前暂存区为空是合法的：
#   --amend        只改消息，暂存区本就可以为空（见上方 usage 模式 D 示例）
#   --allow-empty  语义即允许空提交
#   -a/--all       commit 时才自动暂存已跟踪文件的修改
#   -i/--include   与 pathspec 合用，commit 时追加暂存
#   -o/--only、--  只提交指定 pathspec，绕过当前暂存区
assert_staged_nonempty() {
  git rev-parse --git-dir >/dev/null 2>&1 || return 0   # 非 git 仓库：交给 git 自己报错
  local a
  for a in "$@"; do
    case "$a" in
      --amend|--allow-empty|-a|--all|-i|--include|-o|--only|--) return 0 ;;
    esac
  done
  if staged_is_empty; then
    echo "错误: 暂存区为空，拒绝提交。" >&2
    echo "      常见原因：git add 的多个 pathspec 中有一个不匹配，git add 会整体 abort、" >&2
    echo "      什么都不暂存。请先 git status 确认，再重新 git add。" >&2
    exit 1
  fi
}

# 零参数：禁止在无人值守流程中打开 Git 编辑器
if [ "$#" -eq 0 ]; then
  echo "错误: 未提供提交消息" >&2
  usage
  exit 2
fi

case "$1" in
  # ── 模式 A：显式单行 ────────────────────────────────────────────────
  -m|--message)
    if [ "$#" -lt 2 ]; then
      echo "错误: $1 需要一个消息参数" >&2
      usage
      exit 2
    fi
    do_commit "$@"
    ;;
  # ── 模式 B：显式消息文件（多行）─────────────────────────────────────
  -F|--file)
    if [ "$#" -lt 2 ]; then
      echo "错误: $1 需要一个消息文件参数" >&2
      usage
      exit 2
    fi
    if [ ! -f "$2" ]; then
      echo "错误: 消息文件不存在: $2" >&2
      exit 2
    fi
    do_commit "$@"
    ;;
esac

# ── 模式 D：其他可识别的 git 选项 → 透传，但必须自带消息来源 ──────────
if is_git_option "$1"; then
  if ! has_message_source "$@"; then
    echo "错误: 未提供消息来源（-m / -F / -C / --no-edit 等），git 将打开编辑器。" >&2
    echo "      无人值守流程会因此挂起，故拒绝执行。" >&2
    usage
    exit 2
  fi
  do_commit "$@"
fi

# ── 模式 C：裸消息 → 自动补 -m（无论是否以 - 开头）─────────────────────
if [ "$#" -eq 1 ]; then
  do_commit -m "$1"
fi

if is_git_option "$2"; then
  echo "错误: 裸消息模式只接受一个参数，不能附加选项。" >&2
  echo "      需要附加选项时请改用显式形式：-m \"$1\" $2 ..." >&2
else
  echo "错误: 裸消息必须是一个完整参数（请用引号包裹）；多行请使用 -F" >&2
fi
usage
exit 2
