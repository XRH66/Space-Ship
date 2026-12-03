# -*- coding: utf-8 -*-
'''设计接触白名单探针（audit_instances --allow）。

场景用 GN 实例造：载体 DESIGNED 两件压 0.4（设计接触）、载体 REAL 两件压 0.3（真穿插）。
用法：BLENDER_EXE=<blender> python -B probes/audit_allow_probe.py
'''
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
SCRIPT = os.path.join(BASE, 'scripts', 'audit_instances.py')
BLENDER = os.environ.get('BLENDER_EXE', 'blender')
GUARD = 'import sys; sys.dont_write_bytecode=True'
ENV = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')
MK = "import bpy, sys\nOUT = sys.argv[sys.argv.index('--') + 1:]\nsc = bpy.context.scene\nm = bpy.data.meshes.new('CUBE_SRC')\nh = 0.5\nv = [(-h,-h,-h),(h,-h,-h),(h,h,-h),(-h,h,-h),(-h,-h,h),(h,-h,h),(h,h,h),(-h,h,h)]\nf = [(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]\nm.from_pydata(v, [], f)\nsrc = bpy.data.objects.new('CUBE_SRC', m)\nkit = bpy.data.collections.new('KIT')\nkit.objects.link(src)\ndef inst(name, x, y=0.0):\n    e = bpy.data.objects.new(name, None)\n    e.instance_type = 'COLLECTION'\n    e.instance_collection = kit\n    e.location = (x, y, 0)\n    sc.collection.objects.link(e)\n    return e\ninst('D1', 0.0); inst('D2', 0.4, 0.4)      # 设计接触：两件对角压进去（轴对轴压不进去，BVH 只报真穿面）\ninst('R1', 5.0); inst('R2', 5.4, 0.4)      # 真穿插：同样对角压进去，另起一组\nbpy.ops.wm.save_as_mainfile(filepath=OUT[0])\nfor n in ('R1', 'R2'):\n    bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)\nbpy.ops.wm.save_as_mainfile(filepath=OUT[1])\nprint('SCENE_OK')"


def main():
    tmp = tempfile.mkdtemp(prefix='sk5_allow_')
    mk = os.path.join(tmp, 'mk.py')
    open(mk, 'w', encoding='utf-8').write(MK)
    mixed, designed = os.path.join(tmp, 'mixed.blend'), os.path.join(tmp, 'designed.blend')
    subprocess.run([BLENDER, '-b', '--factory-startup', '--python-exit-code', '1', '--python-expr', GUARD,
                    '--python', mk, '--', mixed, designed], capture_output=True, env=ENV, timeout=900)
    lines, rec = [], {}
    lines.append('设计接触白名单探针（SK5-fix）')
    lines.append('场景：集合实例 D1/D2 两件压 0.4（设计接触）；R1/R2 两件压 0.4（真穿插）')
    lines.append('')

    def case(label, blend, args, expect_exit):
        cmd = [BLENDER, '--factory-startup', '-b', blend, '--python-exit-code', '1', '--python-expr', GUARD,
               '--python', SCRIPT]
        if args:
            cmd += ['--'] + args
        rr = subprocess.run(cmd, cwd=tmp, capture_output=True, env=ENV, timeout=900)
        out = (rr.stdout + rr.stderr).decode('utf-8', 'replace')
        data, msgs = {}, []
        for l in out.splitlines():
            if l.startswith('INSTANCES'):
                data = json.loads(l[len('INSTANCES'):])
            elif '不认识的参数' in l or '缺值' in l:
                msgs.append(l.strip())
        lines.append('## ' + label)
        lines.append('    exit=%d（判据看 verdict，脚本本身不按 verdict 改退出码）' % rr.returncode)
        if data:
            lines.append('    verdict=%s overlap_pairs=%s allowed_total=%s' % (data.get('verdict'), data.get('overlap_pairs'), data.get('allowed_total')))
            lines.append('    by_pair=' + json.dumps(data.get('by_pair'), ensure_ascii=False))
            lines.append('    allowed_contacts=' + json.dumps(data.get('allowed_contacts'), ensure_ascii=False))
        lines.extend('    ' + m for m in msgs)
        lines.append('')
        return rr.returncode, data

    c1, d1 = case('两组都不带 --allow', mixed, ['D1', 'D2', 'R1', 'R2'], 'fail')
    c2, d2 = case('两组，--allow D1,D2', mixed, ['D1', 'D2', 'R1', 'R2', '--allow', 'D1,D2'], 'fail')
    c3, d3 = case('只有设计接触，不带 --allow', designed, ['D1', 'D2'], 'fail')
    c4, d4 = case('只有设计接触，--allow D1,D2', designed, ['D1', 'D2', '--allow', 'D1,D2'], 'pass')
    c5, _ = case('--allow 缺值', designed, ['D1', '--allow'], 2)
    rec.update(no_allow_reports=d1.get('overlap_pairs'), verdicts=[d1.get('verdict'), d2.get('verdict'), d3.get('verdict'), d4.get('verdict')],
               allowed_contacts=sum((d2.get('allowed_contacts') or {}).values()),
               real_hits_still_fail=bool(d2.get('verdict') == 'fail' and d2.get('by_pair')),
               only_designed_pass=bool(d4.get('verdict') == 'pass' and d4.get('overlap_pairs') == 0),
               bad_allow_exit=c5)
    open(os.path.join(BASE, '_out', 'audit_allow.txt'), 'w', encoding='utf-8').write(chr(10).join(lines) + chr(10))
    json.dump(rec, open(os.path.join(BASE, '_out', 'audit_allow.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    ok = (d1.get('verdict') == 'fail' and rec['real_hits_still_fail'] and rec['only_designed_pass'] and c5 == 2)
    print('DSH_RESULT ' + json.dumps(dict(rec, ok=ok), ensure_ascii=True))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())