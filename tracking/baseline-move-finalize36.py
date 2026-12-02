#!/usr/bin/env python3
"""基线前移收尾（第36轮）：116 个 .status.json 的 source_commit 改为 2015792、
updated 改 2026-12-03（status/approved_by/水位线不动；edge-acceptance-v1
summary 基线表述同步）；AGENTS.md / wiki/AI_USAGE.md / SCHEMA.md 基线表述
同步；site/index.html 哈希按钮、日期、事实数 data-count、里程碑各批事实数
按实测改（总 13584，batch-02 1535，batch-03 2006）。全部行内替换。"""
import glob
import json
import re

OLD = "9e02bef"
NEW = "2015792"
TODAY = "2026-12-03"
OLD_DATE = "2026-12-02"

n = 0
for f in sorted(glob.glob("review/*/*.status.json")):
    d = json.load(open(f))
    assert d["source_commit"] == OLD, f
    assert d["status"] == "approved", f
    s = open(f).read()
    s2 = s.replace(f'"source_commit": "{OLD}"', f'"source_commit": "{NEW}"', 1)
    s2 = s2.replace(f'"updated": "{OLD_DATE}"', f'"updated": "{TODAY}"', 1)
    if "edge-acceptance-v1" in f:
        assert f"其余内容仍按基线 {OLD}" in s2, f
        s2 = s2.replace(f"其余内容仍按基线 {OLD}", f"其余内容仍按基线 {NEW}", 1)
    assert s2 != s, f
    open(f, "w").write(s2)
    n += 1
print(f"status.json updated: {n}")

bad = []
for f in sorted(glob.glob("review/*/*.md")):
    if f.endswith(".critic.md"):
        continue
    m = re.search(r"^date: (.+)$", open(f).read(), re.M)
    if not m or m.group(1) != "2026-11-11":
        bad.append((f, m.group(1) if m else None))
assert not bad, bad
print("frontmatter dates: all 2026-11-11")

for f, old, new in [
    ("AGENTS.md",
     f"源码基线：`AAswordman/Operit2 @ {OLD}`（{OLD_DATE}）",
     f"源码基线：`AAswordman/Operit2 @ {NEW}`（{TODAY}）"),
    ("wiki/AI_USAGE.md",
     f"行号以源码钉住的 commit（`{OLD}`）为准",
     f"行号以源码钉住的 commit（`{NEW}`）为准"),
    ("SCHEMA.md",
     f"钉住 `{OLD}`（{OLD_DATE}）",
     f"钉住 `{NEW}`（{TODAY}）"),
]:
    s = open(f).read()
    assert old in s, f
    open(f, "w").write(s.replace(old, new, 1))
    print(f"baseline text fixed: {f}")

f = "site/index.html"
s = open(f).read()
for old, new in [
    (f'data-copy="{OLD}"', f'data-copy="{NEW}"'),
    (f">{OLD} ⧉<", f">{NEW} ⧉<"),
    (f"<span>{OLD_DATE}</span>", f"<span>{TODAY}</span>"),
    ('data-count="13598"', 'data-count="13584"'),
    ("10 页 · 1539 原子事实", "10 页 · 1535 原子事实"),
    ("13 页 · 2016 原子事实", "13 页 · 2006 原子事实"),
]:
    assert old in s, old
    s = s.replace(old, new, 1)
open(f, "w").write(s)
print("index.html fixed: baseline hash + date + facts 13598 -> 13584, batch-02 1539->1535, batch-03 2016->2006")
