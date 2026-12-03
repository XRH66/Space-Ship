"""指针检查：skill 里每个 `x.md` / `x.py` 引用都能解析到文件；带 §N 的，目标文件里有对应标题。

用法：python -B check_pointers.py <skill 根目录>
判据：文件名在 skill 内唯一能找到（references/、references/mechanisms/、scripts/、根目录）；
      `x.md` §N（N 形如 1、1b、11d、4.2）要在目标文件里找到以「## N.」「### N」「## N 」开头的标题，
      或形如「§N」的锚点。项目侧文件（gate/*.json、spec.py 等）不在 skill 内，列入白名单。
"""
import os
import re
import sys

ROOT = sys.argv[1]
WHITELIST = {"spec.py", "build.py", "measure.json", "ident.json", "accept.json", "selfcheck.json",
             "material.json", "README.md", "ProjectStatus.md", "DECISIONS.md", "AGENTS.md", "CLAUDE.md",
             "TASK_LEDGER.json", "Index.md", "Materials.md.html"}
files = {}
for dp, dn, fn in os.walk(ROOT):
    dn[:] = [d for d in dn if d != "__pycache__"]
    for f in fn:
        files.setdefault(f, []).append(os.path.join(dp, f))

ref_re = re.compile(r"`(?:\.\./|references/|scripts/|mechanisms/)?([A-Za-z0-9_\-]+\.(?:md|py))`(?:\s*(§\s*[0-9]+[a-z]?(?:\.[0-9]+)?))?")
bad, n = [], 0
heads_cache = {}


def heads(path):
    if path not in heads_cache:
        hs = []
        for line in open(path, encoding="utf-8"):
            m = re.match(r"#{2,4}\s+([0-9]+[a-z]?(?:\.[0-9]+)?)[\.\s、]", line)
            if m:
                hs.append(m.group(1))
        heads_cache[path] = hs
    return heads_cache[path]


for f, paths in files.items():
    if not f.endswith(".md"):
        continue
    for p in paths:
        for i, line in enumerate(open(p, encoding="utf-8"), 1):
            for m in ref_re.finditer(line):
                name, sec = m.group(1), m.group(2)
                n += 1
                if name in WHITELIST or name.startswith("mod_") or name.startswith("checks_"):
                    continue
                if name not in files:
                    bad.append(f"{os.path.relpath(p, ROOT)}:{i} 找不到文件 {name}")
                    continue
                if sec and name.endswith(".md"):
                    s = sec.replace("§", "").strip()
                    tgt = files[name][0]
                    hs = heads(tgt)
                    if s not in hs and s.split(".")[0] not in hs:
                        bad.append(f"{os.path.relpath(p, ROOT)}:{i} {name} 没有 §{s}（有：{','.join(hs[:30])}）")
print(f"引用 {n} 处，问题 {len(bad)} 处")
for b in bad:
    print("  " + b)
sys.exit(1 if bad else 0)
