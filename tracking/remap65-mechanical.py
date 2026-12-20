#!/usr/bin/env python3
"""第65轮机械重映射：rename 路径 + diff hunk 行号映射 + 符号搜索兜底。
只改 review/*/*.md 与 *.facts.json 的 ref（路径:行号）及重命名路径的纯文本提及。
不改 .status.json。用法: python3 tracking/remap65-mechanical.py [--apply]
默认 dry-run，只打印统计与样例。"""
import json, re, subprocess, sys, glob
from pathlib import Path

WIKI = Path("/home/hatch/workspace/Operit2-wiki")
NEW = Path("/home/hatch/workspace/Operit2-d65368f")
OLDH, NEWH = "5ef8a4e", "d65368f"
APPLY = "--apply" in sys.argv

def git(*args):
    return subprocess.run(["git", "-C", "/home/hatch/workspace/Operit2", *args],
                          capture_output=True, text=True).stdout

renames = {}
for line in git("diff", "--name-status", "-M", OLDH, NEWH).splitlines():
    parts = line.split("\t")
    if parts[0].startswith("R") and len(parts) == 3:
        renames[parts[1]] = parts[2]
changed = set((WIKI / "tracking/diff-5ef8a4e-d65368f.txt").read_text().split())
print(f"renames: {len(renames)}, changed files: {len(changed)}")

_hunks = {}
def hunks(oldpath):
    if oldpath in _hunks:
        return _hunks[oldpath]
    newpath = renames.get(oldpath, oldpath)
    out = git("diff", "-U0", "-M", OLDH, NEWH, "--", oldpath, newpath)
    hs = []
    for line in out.splitlines():
        m = re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", line)
        if m:
            hs.append((int(m.group(1)), int(m.group(2) or 1),
                       int(m.group(3)), int(m.group(4) or 1)))
    _hunks[oldpath] = hs
    return hs

def map_line(oldpath, lineno):
    """(new_lineno|None, approx_new_lineno) ; None 表示旧行落在变更 hunk 内"""
    delta = 0
    for os_, oc, ns_, nc in hunks(oldpath):
        if lineno < os_:
            break
        if oc and os_ <= lineno < os_ + oc:
            return None, ns_
        if oc == 0 and lineno == os_:
            pass
        delta += nc - oc
    return lineno + delta, lineno + delta

_new_lines = {}
def new_lines(newpath):
    if newpath not in _new_lines:
        p = NEW / newpath
        _new_lines[newpath] = p.read_text(encoding="utf-8", errors="replace").splitlines() if p.is_file() else None
    return _new_lines[newpath]

SPAN_RE = re.compile(r"`([^`]+)`")
REF_RE = re.compile(r"([A-Za-z0-9_.\-/]+\.(?:rs|md|json|ts|dart|py|toml|yaml|yml|txt|sh|lock|kt|kts|html|css|js|mjs|gradle|properties|xml|aidl)):(\d+)")

def symbol_search(newpath, spans, approx):
    lines = new_lines(newpath)
    if lines is None:
        return None
    spans = [s for s in spans if not ("<" in s and ">" in s) and re.search(r"[A-Za-z0-9_]", s)
             and not REF_RE.fullmatch(s)]
    if not spans:
        return None
    best = None  # (score, -dist, lineno)
    # candidate lines containing any span
    cand = set()
    for i, ln in enumerate(lines, 1):
        for s in spans:
            if s in ln:
                cand.add(i)
                break
    for i in cand:
        window = "\n".join(lines[max(0, i - 6):i + 5])
        score = sum(1 for s in spans if s in window)
        key = (score, -abs(i - approx))
        if best is None or key > best[0]:
            best = (key, i)
    if best and best[0][0] >= 1:
        return best[1]
    return None

stats = {"ref_total": 0, "ref_unchanged_file": 0, "ref_mapped": 0, "ref_symbol": 0,
         "ref_unresolved": 0, "ref_renamed": 0, "path_mentions": 0}
unresolved = []
samples = []

def remap_ref(path, lineno, context_text):
    stats["ref_total"] += 1
    if path not in changed and path not in renames:
        stats["ref_unchanged_file"] += 1
        return path, lineno
    newpath = renames.get(path, path)
    if newpath != path:
        stats["ref_renamed"] += 1
    mapped, approx = map_line(path, lineno)
    if mapped is not None:
        if mapped != lineno or newpath != path:
            stats["ref_mapped"] += 1
            if len(samples) < 15:
                samples.append(f"{path}:{lineno} -> {newpath}:{mapped}")
        return newpath, mapped
    # in changed hunk: symbol search
    spans = SPAN_RE.findall(context_text)
    if not spans:
        spans = [t for t in re.findall(r"[A-Za-z_][A-Za-z0-9_]{3,}", context_text)
                 if t not in {"Result", "String", "Self", "impl", "async", "await"}]
    found = symbol_search(newpath, spans, approx)
    if found is not None:
        stats["ref_symbol"] += 1
        return newpath, found
    stats["ref_unresolved"] += 1
    unresolved.append(f"{path}:{lineno} -> {newpath}:? :: {context_text[:100]}")
    return newpath, lineno

# facts.json: 保格式——只在原文中按序替换 ref 值与重命名路径提及
for f in sorted(glob.glob(str(WIKI / "review/batch-*/*.facts.json"))):
    raw = Path(f).read_text(encoding="utf-8")
    facts = json.loads(raw)
    new_refs = []
    for ft in facts:
        ref = ft.get("ref", "")
        m = re.match(r"(.+):(\d+)$", ref)
        if not m:
            new_refs.append(ref)
            continue
        np_, nl = remap_ref(m.group(1), int(m.group(2)), ft.get("fact", ""))
        new_refs.append(f"{np_}:{nl}")
    idx = [0]
    def ref_repl(m):
        i = idx[0]; idx[0] += 1
        assert m.group(2) == facts[i].get("ref", ""), (f, i, m.group(2))
        return m.group(1) + new_refs[i] + m.group(3)
    new_raw = re.sub(r'("ref"\s*:\s*")([^"]*)(")', ref_repl, raw)
    assert idx[0] == len(facts), (f, idx[0], len(facts))
    for old_p, new_p in sorted(renames.items(), key=lambda kv: -len(kv[0])):
        if old_p in new_raw:
            stats["path_mentions"] += new_raw.count(old_p)
            new_raw = new_raw.replace(old_p, new_p)
    if new_raw != raw and APPLY:
        Path(f).write_text(new_raw, encoding="utf-8")

# md files: refs with line context; then renamed path mentions
for f in sorted(glob.glob(str(WIKI / "review/batch-*/*.md"))):
    if f.endswith(".critic.md"):
        continue
    lines = Path(f).read_text(encoding="utf-8").splitlines(keepends=True)
    changed_any = False
    out = []
    for line in lines:
        def repl(m):
            np_, nl = remap_ref(m.group(1), int(m.group(2)), line)
            return f"{np_}:{nl}"
        newline = REF_RE.sub(repl, line)
        for old_p, new_p in sorted(renames.items(), key=lambda kv: -len(kv[0])):
            if old_p in newline:
                newline = newline.replace(old_p, new_p)
                stats["path_mentions"] += 1
        if newline != line:
            changed_any = True
        out.append(newline)
    if changed_any and APPLY:
        Path(f).write_text("".join(out), encoding="utf-8")

print(stats)
print("samples:")
for s in samples:
    print(" ", s)
print(f"unresolved: {len(unresolved)}")
for u in unresolved[:40]:
    print("  ?", u)
Path(WIKI / "tracking/remap64-unresolved.txt").write_text("\n".join(unresolved) + "\n", encoding="utf-8")
print("APPLIED" if APPLY else "DRY-RUN")
