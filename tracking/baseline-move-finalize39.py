#!/usr/bin/env python3
"""基线前移收尾（第39轮）：116 个 .status.json source_commit 改 70439c7、
updated 保持 2026-12-05（同日）；AGENTS/AI_USAGE/SCHEMA 基线表述同步；
site/index.html 哈希改 70439c7，事实数 13581 不变。"""
import glob, json, re
OLD="1b293ce"; NEW="70439c7"; TODAY="2026-12-05"
n=0
for f in sorted(glob.glob("review/*/*.status.json")):
    d=json.load(open(f)); assert d["source_commit"]==OLD, f; assert d["status"]=="approved", f
    s=open(f).read()
    s2=s.replace(f'"source_commit": "{OLD}"', f'"source_commit": "{NEW}"',1)
    assert f'"updated": "{TODAY}"' in s2, f
    if "edge-acceptance-v1" in f:
        assert f"其余内容仍按基线 {OLD}" in s2, f
        s2=s2.replace(f"其余内容仍按基线 {OLD}", f"其余内容仍按基线 {NEW}",1)
    assert s2!=s, f; open(f,"w").write(s2); n+=1
print(f"status.json updated: {n}"); assert n==116
bad=[]
for f in sorted(glob.glob("review/*/*.md")):
    if f.endswith(".critic.md"): continue
    m=re.search(r"^date: (.+)$", open(f).read(), re.M)
    if not m or m.group(1)!="2026-11-11": bad.append((f,m.group(1) if m else None))
assert not bad, bad; print("frontmatter dates: all 2026-11-11")
for f,old,new in [
 ("AGENTS.md", f"源码基线：`AAswordman/Operit2 @ {OLD}`（{TODAY}）", f"源码基线：`AAswordman/Operit2 @ {NEW}`（{TODAY}）"),
 ("wiki/AI_USAGE.md", f"行号以源码钉住的 commit（`{OLD}`）为准", f"行号以源码钉住的 commit（`{NEW}`）为准"),
 ("SCHEMA.md", f"钉住 `{OLD}`（{TODAY}）", f"钉住 `{NEW}`（{TODAY}）"),
]:
    s=open(f).read(); assert old in s, f; open(f,"w").write(s.replace(old,new,1)); print(f"baseline text fixed: {f}")
f="site/index.html"; s=open(f).read()
for old,new in [
 (f'data-copy="{OLD}"', f'data-copy="{NEW}"'),
 (f">{OLD} ⧉<", f">{NEW} ⧉<"),
 ('data-count="13581"', 'data-count="13581"'),
]:
    assert old in s, old; s=s.replace(old,new,1)
open(f,"w").write(s); print("index.html fixed: hash 70439c7, facts 13581 unchanged")
