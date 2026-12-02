# -*- coding: utf-8 -*-
'''blender_exit_code.py -- 无头 Blender 的退出码是否反映脚本异常（探针，跑完删临时目录）。

测法：同一个会抛异常的小脚本，分五种跑法比较退出码：
  1. 不加 --python-exit-code
  2. --python-exit-code 1 **放在 --python 之前**
  3. --python-exit-code 7（放在 --python 之前，确认这个数字就是退出码本身）
  4. --python-exit-code 1 **放在 --python 之后**（查参数顺序有没有影响）
  5. 干净脚本 + --python-exit-code 1（确认不会误报）

用法（Blender 路径从环境变量取，不写死）：
    BLENDER_EXE=/path/to/blender python blender_exit_code.py
产物：staging5/_out/exit_code.json / exit_code.md
'''
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.join(os.path.dirname(HERE), '_out')
BLENDER = os.environ.get('BLENDER_EXE', 'blender')

BAD = 'raise RuntimeError("probe: intentional failure")'
GOOD = 'print("probe: clean run")'


def run(body, pre, post):
    d = tempfile.mkdtemp(prefix='bl_probe_')
    try:
        p = os.path.join(d, 'probe_script.py')
        with open(p, 'w', encoding='utf-8') as f:
            f.write(body + chr(10))
        cmd = [BLENDER, '-b', '--factory-startup'] + pre + ['--python', p] + post
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180)
        out = r.stdout.decode('utf-8', 'replace')
        return r.returncode, out
    finally:
        shutil.rmtree(d, ignore_errors=True)


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    cases = [
        ('exception_no_flag', BAD, [], [], 0),
        ('exception_flag_before', BAD, ['--python-exit-code', '1'], [], 1),
        ('exception_flag_before_7', BAD, ['--python-exit-code', '7'], [], 7),
        ('exception_flag_after', BAD, [], ['--python-exit-code', '1'], 0),
        ('clean_flag_before', GOOD, ['--python-exit-code', '1'], [], 0),
    ]
    rows = []
    for name, body, pre, post, expect in cases:
        code, out = run(body, pre, post)
        flags = (' '.join(pre + ['--python', '<script>'] + post) if (pre or post) else '(none)')
        rows.append(dict(case=name, flags=flags, exit=code,
                         expected=expect, ok=(code == expect),
                         saw_traceback=('Traceback (most recent call last)' in out),
                         tail=out.strip().splitlines()[-1] if out.strip() else ''))
    res = dict(blender=os.path.basename(BLENDER), rows=rows,
               conclusion=('脚本异常时默认退出码仍是 %d；--python-exit-code N 必须写在 --python 之前，'
                           '写在后面不生效（仍退出 %d）' % (rows[0]['exit'], rows[3]['exit'])))
    with open(os.path.join(OUTDIR, 'exit_code.json'), 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    nl = chr(10)
    md = ['# 无头 Blender 的退出码与脚本异常' + nl,
          '| 跑法 | 退出码 | 期望 | 看到 Traceback | 末行 |', '|---|---|---|---|---|']
    for r in rows:
        md.append('| %s `%s` | %d | %d | %s | %s |' % (r['case'], r['flags'], r['exit'], r['expected'],
                                                   'yes' if r['saw_traceback'] else 'no', r['tail'][:60]))
    with open(os.path.join(OUTDIR, 'exit_code.md'), 'w', encoding='utf-8') as f:
        f.write(nl.join(md))
    print('DSH_RESULT ' + json.dumps(res, ensure_ascii=True))
    return 0 if all(r['ok'] for r in rows) else 1


if __name__ == '__main__':
    sys.exit(main())