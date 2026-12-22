# 小提琴谱库 — AGENTS 桥接

> **这是一份薄桥接，不是第二部法律。**
> 权威规则留在 `$MEMEX_ROOT/CONSTITUTION.md`、本仓 `LAW.md`、`CLAUDE.md`
> 与各 skill / lifecycle step 正文里。本文件只做三件事：
> **指路 · 声明续跑契约 · 给非 Claude harness 一个启动配方。**

---

## 1. 先读什么（顺序不可颠倒）

| # | 文件 | 是什么 |
|---|---|---|
| 1 | `$MEMEX_ROOT/CONSTITUTION.md` | L1 宪法，跨 wiki 不可违背 |
| 2 | `LAW.md` | L2 本地法律 |
| 3 | `CLAUDE.md` | L3 实施条例（入口说明，与 harness 无关的部分同样适用） |
| 4 | 当前 skill / lifecycle step 的正文 | 这一轮到底该做什么 |

⛔ **不要把上面四份的内容复制到本文件里。**

---

## 2. 续跑契约（`ref/spec/agent-context-continuity.md`）

1. **磁盘状态优先** —— compact summary 是提示，与磁盘冲突时以文件、`git status --short` 和刚跑出来的命令输出为准。
2. **只在安全 checkpoint 压缩或换会话** —— 写操作已结束、状态已落盘、验证结果已记录。
3. **compact 必须保住这七项** —— ① 用户的范围/禁止项/授权边界 ② 当前 step/phase/round 与 `exit_when` ③ 已完成的证据与未完成的 DoD ④ git 三分类 ⑤ 下一条可验证命令、真实 blocker、待决策项 ⑥ 轮号/实例标识与锁 ⑦ 应重新读取的文件清单。
4. **恢复顺序固定** —— 重读定义 → 读业务状态 → 查 git 三分类 → 复核未完成的验证 → 才继续写入。
5. **能力不存在就不伪造** —— 没有 `/compact`、`/goal`、`/loop` 时，走完一个安全 checkpoint、输出可复制的恢复提示、干净停止。

---

## 3. 长流程启动配方

### 3.1 lifecycle 推进

```text
推进 /life --auto，直到 lifecycle 链到达终点或出现真正需要用户决策的阻塞；
逐 step 落盘并验证，不吸收用户既有 git 改动，结束前运行 lifecycle_state.py check。
遵守 ref/spec/agent-context-continuity.md 的五条。
```

### 3.2 Bee 建页

```text
BRH78 结束后运行 /bee --auto（配合 /loop），一轮只做一个实体，直到队列排空。
```

---

## 4. 本 wiki 的参数

| 参数 | 值 |
|---|---|
| Wiki 名称 | 小提琴谱库 |
| `MEMEX_ROOT` | `$HOME/memex` |
| Python 入口 | 见 `local/config.md` 的 `PYTHON_BIN` |
| 本地端口 | 见 `local/config.md` 的 `PORT`（1685） |

---

## 5. 这份文件不该长成什么样

| ⛔ 不要 | 为什么 |
|---|---|
| 复制 `CLAUDE.md` / `LAW.md` / lifecycle 正文进来 | 三份真相源必然漂移 |
| 在这里新立规则 | 规则归 L1–L4，本文件是桥接不是法源 |
| 写成某个 harness 专用 | 它存在的理由就是 harness 中立 |
| 让它长过两屏 | 长过两屏说明已经在复述别处的内容了 |
