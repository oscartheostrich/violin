---
step: EGG5
status: done
at: '2026-12-22T03:07:32-08:00'
receipt:
  artifacts: PASS
  verify: UNCHECKED
  inputs:
    skills/lifecycle/EGG5-python-deps.md: sha256:752e6d5c1b15aebf
  committed: UNCHECKED
  forced: false
filled:
  requirements: PYYAML,pypinyin
---

- requirements.txt 从模板复制，启用 PyYAML 与 pypinyin
- 用 /usr/bin/python3 -m pip 安装成功
