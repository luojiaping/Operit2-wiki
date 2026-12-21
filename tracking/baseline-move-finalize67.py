#!/usr/bin/env python3
"""基线前移收尾（第67轮）：116 个 .status.json source_commit 改 5ef8a4e、
updated 改 2026-12-19；AGENTS/AI_USAGE/SCHEMA 基线表述同步；
site/index.html 哈希改 47bbc9c，事实数与各批里程碑按实测重写。"""
import glob, json, re
OLD = "d88d9aa"; NEW = "d0b6abf"; TODAY = "2026-12-22"; PREV = "2026-12-21"
n = 0
for f in sorted(glob.glob("review/*/*.status.json")):
    d = json.load(open(f)); assert d["source_commit"] == OLD, f; assert d["status"] == "approved", f
    s = open(f).read()
    s2 = s.replace(f'"source_commit": "{OLD}"', f'"source_commit": "{NEW}"', 1)
    assert f'"updated": "{PREV}"' in s2, f
    s2 = s2.replace(f'"updated": "{PREV}"', f'"updated": "{TODAY}"', 1)
    if "edge-acceptance-v1" in f:
        assert f"其余内容仍按基线 {OLD}" in s2, f
        s2 = s2.replace(f"其余内容仍按基线 {OLD}", f"其余内容仍按基线 {NEW}", 1)
    assert s2 != s, f; open(f, "w").write(s2); n += 1
print(f"status.json updated: {n}"); assert n == 116
bad = []
for f in sorted(glob.glob("review/*/*.md")):
    if f.endswith(".critic.md"): continue
    m = re.search(r"^date: (.+)$", open(f).read(), re.M)
    if not m or m.group(1) != "2026-11-11": bad.append((f, m.group(1) if m else None))
assert not bad, bad; print("frontmatter dates: all 2026-11-11")
for f, old, new in [
 ("AGENTS.md", f"源码基线：`AAswordman/Operit2 @ {OLD}`（{PREV}）", f"源码基线：`AAswordman/Operit2 @ {NEW}`（{TODAY}）"),
 ("wiki/AI_USAGE.md", f"行号以源码钉住的 commit（`{OLD}`）为准", f"行号以源码钉住的 commit（`{NEW}`）为准"),
 ("SCHEMA.md", f"钉住 `{OLD}`（{PREV}）", f"钉住 `{NEW}`（{TODAY}）"),
]:
    s = open(f).read(); assert old in s, f; open(f, "w").write(s.replace(old, new, 1)); print(f"baseline text fixed: {f}")
# per-batch fact counts batch-01..11 in index milestone order
counts = []
for b in range(1, 12):
    total = 0
    for f in glob.glob(f"review/batch-{b:02d}/*.facts.json"):
        total += len(json.load(open(f)))
    counts.append(total)
grand = sum(counts)
print("per-batch facts:", counts, "total:", grand)
f = "site/index.html"; s = open(f).read()
for old, new in [
 (f'data-copy="{OLD}"', f'data-copy="{NEW}"'),
 (f">{OLD} ⧉<", f">{NEW} ⧉<"),
]:
    assert old in s, old; s = s.replace(old, new, 1)
assert f"<span>{PREV}</span>" in s; s = s.replace(f"<span>{PREV}</span>", f"<span>{TODAY}</span>", 1)
s, k = re.subn(r'data-count="\d+" data-comma="1"', f'data-count="{grand}" data-comma="1"', s, count=1)
assert k == 1
# milestone tl-meta lines in order
metas = list(re.finditer(r'(<div class="tl-meta">\d+ 页 · )\d+( 原子事实</div>)', s))
assert len(metas) == 11, len(metas)
out = []
last = 0
for m, c in zip(metas, counts):
    out.append(s[last:m.start()]); out.append(f"{m.group(1)}{c}{m.group(2)}"); last = m.end()
out.append(s[last:])
open(f, "w").write("".join(out))
print(f"index.html fixed: hash {NEW}, facts {grand}")
