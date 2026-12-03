# -*- coding: utf-8 -*-
'''逐件色差探针：默认参数下改前 / 改后的节点图必须逐项相同；inst_var > 0 时出现 Object Info 的 Random 链路。

用法：BLENDER_EXE=<blender> python -B probes/inst_var_probe.py
产物：_out/inst_var.txt / _out/inst_var.json
'''
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
OFFICIAL = 'X:/Document/deepseek-harness/skills/blender-reference-modeling/scripts/layered_material.py'
STAGED = os.path.join(BASE, 'scripts', 'layered_material.py')
BLENDER = os.environ.get('BLENDER_EXE', 'blender')
ENV = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')
BODY = "import importlib.util, json, os, sys\ndef load(name, path):\n    spec = importlib.util.spec_from_file_location(name, path)\n    m = importlib.util.module_from_spec(spec)\n    sys.modules[name] = m\n    spec.loader.exec_module(m)\n    return m\ndef ser(nt):\n    nodes = []\n    for n in nt.nodes:\n        ins = []\n        for s in n.inputs:\n            v = getattr(s, 'default_value', None)\n            if isinstance(v, bool) or isinstance(v, (int, float, str)):\n                ins.append([s.name, v if not isinstance(v, bool) else int(v)])\n            elif hasattr(v, '__len__'):\n                ins.append([s.name, [round(float(x), 9) for x in v]])\n            else:\n                ins.append([s.name, None])\n        nodes.append([n.type, n.name, ins])\n    links = [[l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name] for l in nt.links]\n    return dict(nodes=nodes, links=links)\nLM = load('LM_x', MOD_PATH)\nout = {}\nfor kind in ('lacquer', 'plaster', 'stone', 'ground'):\n    m = LM.build(kind, 'T_' + kind)\n    out[kind] = ser(m.node_tree)\niv = LM.build('lacquer', 'T_iv', inst_var=0.3)\nrand_links = [[l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name]\n              for l in iv.node_tree.links if l.from_node.type == 'OBJECT_INFO' and l.from_socket.name == 'Random']\nout['_inst_var'] = dict(lacquer_random_links=rand_links, lacquer_nodes=len(iv.node_tree.nodes))\nprint('DSH_RESULT ' + json.dumps(out))"


def graph(path):
    tmp = tempfile.mkdtemp(prefix='sk5_iv_')
    p = os.path.join(tmp, 'g.py')
    open(p, 'w', encoding='utf-8').write('MOD_PATH = %r' % path + chr(10) + BODY)
    r = subprocess.run([BLENDER, '-b', '--factory-startup', '--python-exit-code', '1',
                        '--python-expr', 'import sys; sys.dont_write_bytecode=True', '--python', p],
                       capture_output=True, env=ENV, timeout=900)
    out = (r.stdout + r.stderr).decode('utf-8', 'replace')
    line = [l for l in out.splitlines() if l.startswith('DSH_RESULT ')]
    return json.loads(line[0][len('DSH_RESULT '):]) if line else {}


def diff(a, b):
    if a == b:
        return []
    d = []
    na, nb = a['nodes'], b['nodes']
    if len(na) != len(nb):
        d.append('节点数 %d vs %d' % (len(na), len(nb)))
    for i, (x, y) in enumerate(zip(na, nb)):
        if x != y:
            d.append('节点 %d 不同：%s' % (i, x[1]))
    if a['links'] != b['links']:
        d.append('连线不同：%d vs %d 条' % (len(a['links']), len(b['links'])))
    return d


def main():
    A, B = graph(OFFICIAL), graph(STAGED)
    lines, rec = [], {}
    lines.append('逐件色差探针（SK5-fix）')
    lines.append('对照：正式版 layered_material.py vs 本单改动版；默认参数（不传 inst_var）')
    lines.append('')
    same = []
    for kind in ('lacquer', 'plaster', 'stone', 'ground'):
        d = diff(A.get(kind, {}), B.get(kind, {}))
        n = len(A.get(kind, {}).get('nodes', []))
        lines.append('## %s：%d 个节点，%d 条连线 → %s' % (kind, n, len(A.get(kind, {}).get('links', [])),
                                                     '完全相同' if not d else '不同'))
        lines.extend('    ' + x for x in d[:6])
        if not d:
            same.append(kind)
    rec['default_graph_identical'] = same
    lines.append('')
    iv = B.get('_inst_var', {})
    lines.append('## inst_var=0.3 的 lacquer：Object Info.Random 链路 %d 条' % len(iv.get('lacquer_random_links', [])))
    for l in iv.get('lacquer_random_links', [])[:4]:
        lines.append('    %s.%s → %s.%s' % tuple(l))
    lines.append('    节点数 %s（默认 lacquer 是 %s）' % (iv.get('lacquer_nodes'), len(A.get('lacquer', {}).get('nodes', []))))
    rec['random_link_when_on'] = bool(iv.get('lacquer_random_links'))
    open(os.path.join(BASE, '_out', 'inst_var.txt'), 'w', encoding='utf-8').write(chr(10).join(lines) + chr(10))
    json.dump(rec, open(os.path.join(BASE, '_out', 'inst_var.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    ok = len(same) == 4 and rec['random_link_when_on']
    print('DSH_RESULT ' + json.dumps(dict(same=same, random=rec['random_link_when_on'], ok=ok), ensure_ascii=True))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())