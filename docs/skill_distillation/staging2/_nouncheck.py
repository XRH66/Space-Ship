# -*- coding: utf-8 -*-
"""_nouncheck.py -- 通用篇项目名词自查（派活单 §3）。

扫描范围：`scripts/*.py`、`scripts/merge/*.py`、`diffs/*.md`（**排除** `case-spaceship` 的 diff）、
`REMOVED.md`、`parity/*.py`。字典本身在本文件里，所以本文件排除在自身扫描之外——
要独立复核就直接 grep 上面那些文件。

用法：python _nouncheck.py
"""
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

NOUNS = ['老大', 'D0', 'MID08', 'SPD_', 'FWD_', 'ENG_', 'POD_', 'TRS_', 'A1.A',
         '土星', 'Saturn', '反重力', 'Antigravity', 'DeepSeek', 'X:\\', 'PID',
         '整船', '舰']


def targets():
    out = []
    out += sorted(glob.glob(os.path.join(HERE, 'scripts', '*.py')))
    out += sorted(glob.glob(os.path.join(HERE, 'scripts', 'merge', '*.py')))
    out += sorted(glob.glob(os.path.join(HERE, 'parity', '*.py')))
    for p in sorted(glob.glob(os.path.join(HERE, 'diffs', '*.md'))):
        if 'case-spaceship' in os.path.basename(p):
            continue
        out.append(p)
    out.append(os.path.join(HERE, 'REMOVED.md'))
    return [p for p in out if os.path.basename(p) != '_nouncheck.py' and os.path.isfile(p)]


def main():
    total = 0
    hits = []
    for path in targets():
        with open(path, encoding='utf-8') as f:
            text = f.read()
        for noun in NOUNS:
            n = text.count(noun)
            if n:
                hits.append((os.path.relpath(path, HERE), noun, n))
                total += n
    print('scanned %d files' % len(targets()))
    for rel, noun, n in hits:
        print('  HIT %-40s %-14s x%d' % (rel, noun, n))
    print('project_noun_grep_hits', total)
    return 0 if total == 0 else 1


if __name__ == '__main__':
    sys.exit(main())