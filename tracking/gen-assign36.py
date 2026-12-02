#!/usr/bin/env python3
"""第36轮：为每个修订页生成任务清单 tracking/round36-assign/<page>.md。"""
import json, glob, re
from pathlib import Path

WIKI = Path("/home/hatch/workspace/Operit2-wiki")
bad = json.load(open(WIKI / "tracking/baseline-move-bad-9e02bef-2015792.json"))
cls = json.load(open(WIKI / "tracking/unbackticked-classify-36.json"))
changed = set((WIKI / "tracking/diff-9e02bef-2015792.txt").read_text().split())
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)?")

# page -> (batch, facts list, pure-chinese suspects)
info = {}
for f in sorted(glob.glob(str(WIKI / "review/batch-*/*.facts.json"))):
    p = Path(f)
    page = p.name[:-len(".facts.json")]
    facts = json.load(open(f))
    pure = []
    for i, ft in enumerate(facts):
        ref = ft.get("ref") or ""
        m = re.match(r"(.+):(\d+)$", ref)
        if not m or m.group(1) not in changed:
            continue
        text = ft.get("text") or ft.get("fact") or ""
        if "`" in text:
            continue
        terms = [t for t in IDENT.findall(text) if len(t) >= 4] + re.findall(r"\d+(?:\.\d+)+", text)
        if not terms:
            pure.append({"idx": i + 1, "ref": ref, "text": text[:160]})
    info[page] = (p.parent.name, facts, pure)

pages = set(bad) | {x["page"] for k in "ABC" for x in cls.get(k, [])}
pages |= {p for p, (_, _, pure) in info.items() if pure}

outdir = WIKI / "tracking/round36-assign"
outdir.mkdir(exist_ok=True)
for page in sorted(pages):
    batch, facts, pure = info[page]
    b = bad.get(page, {})
    bad_items = b.get("items", [])
    a_items = [x for x in cls.get("A", []) if x["page"] == page]
    b_items = [x for x in cls.get("B", []) if x["page"] == page]
    c_items = [x for x in cls.get("C", []) if x["page"] == page]
    lines = [f"# {page}（{batch}）", "",
             f"事实总数：{len(facts)}，初测坏项：{len(bad_items)}，盲区 A {len(a_items)} / B {len(b_items)} / C {len(c_items)}（C 不动），纯中文无反引号 {len(pure)}。", "",
             "## 初测坏项（机械核验 ±5 窗口未命中）"]
    lines += [f"- {it}" for it in bad_items]
    lines += ["", "## 盲区 A（旧树有术语、映射后新树也有：跟随改 ref 到 mapped 行，落定义行）"]
    lines += [f"- #{x['idx']} {x['ref']} -> mapped {x.get('mapped')} :: {x['text']} | terms: {x.get('terms')}" for x in a_items]
    lines += ["", "## 盲区 B（旧树有、映射后新树无：内容被改动/搬移，人工核对，事实错了就改写文本，事实已不存在且无承接就删事实并注明）"]
    lines += [f"- #{x['idx']} {x['ref']} -> mapped {x.get('mapped')} :: {x['text']} | terms: {x.get('terms')}" for x in b_items]
    lines += ["", "## 盲区 C（旧树就无：本轮前已错位，留待独立修复轮次，不动）"]
    lines += [f"- #{x['idx']} {x['ref']} :: {x['text']}" for x in c_items]
    lines += ["", "## 纯中文无反引号事实（ref 文件在本轮 diff 中：逐条对新树 ref 行内容人工核对，锚点随内容移动，文本过时就改写）"]
    lines += [f"- #{x['idx']} {x['ref']} :: {x['text']}" for x in pure]
    (outdir / f"{page}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

print("wrote", len(pages), "assignment files")
for page in sorted(pages):
    batch, facts, pure = info[page]
    print(page, batch, "bad", len(bad.get(page, {}).get("items", [])),
          "A", len([x for x in cls.get("A", []) if x["page"] == page]),
          "B", len([x for x in cls.get("B", []) if x["page"] == page]),
          "C", len([x for x in cls.get("C", []) if x["page"] == page]),
          "pure", len(pure), "facts", len(facts))
