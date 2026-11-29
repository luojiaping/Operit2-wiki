#!/usr/bin/env python3
"""基线前移收尾（第 30 轮）：全部 .status.json 的 source_commit 改为 abb0515，
edge-acceptance-v1 summary 里的基线表述同步，AGENTS.md / AI_USAGE.md /
SCHEMA.md / 首页基线同步更新。只改这些，不动 status /
approved_by / 水位线；各页 .md 正文本身的基线提及按惯例不动（由各页
修订员维护）。事实总数 13603 不变，各批里程碑数字与实测一致，不动；
首页日期 2026-11-29 → 2026-11-30。"""
import glob
import json
import re

OLD = "48f7887"
NEW = "abb0515"
TODAY = "2026-11-30"
YESTERDAY = "2026-11-29"

# 1. 116 个 .status.json
n = 0
for f in sorted(glob.glob("review/*/*.status.json")):
    d = json.load(open(f))
    assert d["source_commit"] in (OLD, NEW), f
    if d["source_commit"] == NEW and d["updated"] == TODAY:
        n += 1
        continue
    assert d["status"] == "approved", f
    d["source_commit"] = NEW
    d["updated"] = TODAY
    if "summary" in d and OLD in d["summary"]:
        d["summary"] = d["summary"].replace(OLD, NEW)
        print(f"summary fixed: {f}")
    json.dump(d, open(f, "w"), ensure_ascii=False, indent=2)
    open(f, "a").write("\n")
    n += 1
print(f"status.json updated: {n}")

# 2. 条目 .md frontmatter date 必须全是 2026-11-11（本轮无人改过）
bad = []
for f in sorted(glob.glob("review/*/*.md")):
    if f.endswith(".critic.md"):
        continue
    m = re.search(r"^date: (.+)$", open(f).read(), re.M)
    if not m or m.group(1) != "2026-11-11":
        bad.append((f, m.group(1) if m else None))
assert not bad, bad
print("frontmatter dates: all 2026-11-11, nothing to fix")

# 3. 基线表述
for f, old, new in [
    ("AGENTS.md",
     "源码基线：`AAswordman/Operit2 @ 48f7887`（2026-11-29）",
     "源码基线：`AAswordman/Operit2 @ abb0515`（2026-11-30）"),
    ("wiki/AI_USAGE.md",
     "行号以源码钉住的 commit（`48f7887`）为准",
     "行号以源码钉住的 commit（`abb0515`）为准"),
    ("SCHEMA.md",
     "钉住 `48f7887`（2026-11-29）",
     "钉住 `abb0515`（2026-11-30）"),
]:
    s = open(f).read()
    if old not in s:
        assert new in s, f
        print(f"baseline text already new: {f}")
        continue
    open(f, "w").write(s.replace(old, new, 1))
    print(f"baseline text fixed: {f}")

# 4. 首页：改基线 hash 按钮 + 日期（事实数 13603 不变，各批里程碑数字与实测一致，不动）
f = "site/index.html"
s = open(f).read()
if 'data-copy="abb0515"' in s and ">abb0515 ⧉<" in s:
    print("index.html baseline hash already abb0515")
else:
    assert 'data-copy="48f7887"' in s and ">48f7887 ⧉<" in s
    s = s.replace('data-copy="48f7887"', 'data-copy="abb0515"', 1)
    s = s.replace(">48f7887 ⧉<", ">abb0515 ⧉<", 1)
    print("index.html fixed: baseline hash 48f7887 -> abb0515 (facts 13603 unchanged)")
assert "<span>2026-11-29</span>" in s or "<span>2026-11-30</span>" in s
if "<span>2026-11-30</span>" in s:
    print("index.html date already 2026-11-30")
else:
    s = s.replace("<span>2026-11-29</span>", "<span>2026-11-30</span>", 1)
    print("index.html fixed: date 2026-11-29 -> 2026-11-30")
assert 'data-count="13603"' in s
# 里程碑数字逐项核对（实测各批事实数）
for batch, pages, facts in [
    ("batch-01", 10, 878), ("batch-02", 10, 1539), ("batch-03", 13, 2016),
    ("batch-04", 8, 860), ("batch-05", 14, 2209), ("batch-06", 11, 1194),
    ("batch-07", 8, 1053), ("batch-08", 4, 382), ("batch-09", 3, 274),
    ("batch-10", 16, 1398), ("batch-11", 18, 1800),
]:
    assert f">{pages} 页 · {facts} 原子事实<" in s, batch
print("index.html milestones: all 11 match measured counts, unchanged")
open(f, "w").write(s)
print("index.html done")
