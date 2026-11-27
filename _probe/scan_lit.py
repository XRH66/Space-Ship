import io, re
src = io.open("modules/mod_B0_mid08.py", encoding="utf-8").read().split("\n")
cur = None
hits = []
allowed = {"0.5", "1.0", "2.0"}
for ln, line in enumerate(src, 1):
    mm = re.match(r"def (\w+)\(", line)
    if mm:
        cur = mm.group(1)
    if cur and cur.startswith("build_"):
        for lit in re.findall(r"(?<![\w.])(\d+\.\d+)(?![\w.])", line):
            if lit not in allowed:
                hits.append((ln, cur, lit, line.strip()[:70]))
print("HITS", len(hits))
for h in hits[:12]:
    print("  ", h)
