# -*- coding: utf-8 -*-
'''设计接触白名单探针（SK5-fix-rework1）：集合实例空物体 与 GN Instance on Points 两种方式各造一个场景，
验 --allow（套内，按源对象名）与 --allow-cross（跨套）。'''
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
SCRIPT = os.path.join(BASE, 'scripts', 'audit_instances.py')
BLENDER = os.environ.get('BLENDER_EXE', 'blender')
GUARD = 'import sys; sys.dont_write_bytecode=True'
ENV = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')
MK = "import bpy, sys\nOUT = sys.argv[sys.argv.index('--') + 1:]\ncoll_mixed, coll_single, gn_mixed, gn_single = OUT\nsc = bpy.context.scene\ndef box(name, s=1.0):\n    m = bpy.data.meshes.new(name)\n    h = s / 2.0\n    v = [(-h,-h,-h),(h,-h,-h),(h,h,-h),(-h,h,-h),(-h,-h,h),(h,-h,h),(h,h,h),(-h,h,h)]\n    f = [(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]\n    m.from_pydata(v, [], f)\n    o = bpy.data.objects.new(name, m)\n    sc.collection.objects.link(o)\n    return o\ndou, gong = box('DOU'), box('GONG')\ngong.location = (0.4, 0.4, 0)\nkit = bpy.data.collections.new('KIT')\nfor o in (dou, gong):\n    kit.objects.link(o)\n    sc.collection.objects.unlink(o)\ndef empty_set(name, x, y):\n    e = bpy.data.objects.new(name, None)\n    e.instance_type = 'COLLECTION'\n    e.instance_collection = kit\n    e.location = (x, y, 0)\n    sc.collection.objects.link(e)\n    return e\n# 集合实例：两套（SET2 偏移到与 SET1 跨套相撞）\nempty_set('SET1', 0.0, 0.0)\nempty_set('SET2', 0.8, 0.8)\nbpy.ops.wm.save_as_mainfile(filepath=coll_mixed)\nbpy.data.objects.remove(bpy.data.objects['SET2'], do_unlink=True)\nbpy.ops.wm.save_as_mainfile(filepath=coll_single)\n# GN：Instance on Points + Collection Info\npm = bpy.data.meshes.new('PTS')\npm.from_pydata([(0,0,0),(0.8,0.8,0)], [], [])\ncar = bpy.data.objects.new('CARRIER', pm)\nsc.collection.objects.link(car)\nmod = car.modifiers.new('GN', 'NODES')\nng = bpy.data.node_groups.new('g', 'GeometryNodeTree')\nng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')\nng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')\ngi = ng.nodes.new('NodeGroupInput'); go = ng.nodes.new('NodeGroupOutput')\niop = ng.nodes.new('GeometryNodeInstanceOnPoints')\nci = ng.nodes.new('GeometryNodeCollectionInfo')\nci.inputs['Collection'].default_value = kit\nng.links.new(gi.outputs[0], iop.inputs['Points'])\nng.links.new(ci.outputs['Instances'], iop.inputs['Instance'])\nng.links.new(iop.outputs[0], go.inputs[0])\nmod.node_group = ng\nbpy.ops.wm.save_as_mainfile(filepath=gn_mixed)\npm2 = bpy.data.meshes.new('PTS1')\npm2.from_pydata([(0,0,0)], [], [])\ncar.data = pm2\nbpy.ops.wm.save_as_mainfile(filepath=gn_single)\nprint('SCENE_OK')"


def run(blend, args, tmp):
    cmd = [BLENDER, '--factory-startup', '-b', blend, '--python-exit-code', '1', '--python-expr', GUARD,
           '--python', SCRIPT, '--'] + args
    r = subprocess.run(cmd, cwd=tmp, capture_output=True, env=ENV, timeout=900)
    out = (r.stdout + r.stderr).decode('utf-8', 'replace')
    data, msgs = {}, []
    for l in out.splitlines():
        if l.startswith('INSTANCES'):
            data = json.loads(l[len('INSTANCES'):])
        elif l.startswith('OBJECTS'):
            data = json.loads(l[len('OBJECTS'):])
        elif '不认识的参数' in l or '缺值' in l or '的格式要' in l:
            msgs.append(l.strip())
    return r.returncode, data, msgs


def main():
    tmp = tempfile.mkdtemp(prefix='sk5_allow_')
    mkp = os.path.join(tmp, 'mk.py')
    open(mkp, 'w', encoding='utf-8').write(MK)
    P = {k: os.path.join(tmp, k + '.blend') for k in ('coll_mixed', 'coll_single', 'gn_mixed', 'gn_single')}
    subprocess.run([BLENDER, '-b', '--factory-startup', '--python-exit-code', '1', '--python-expr', GUARD,
                    '--python', mkp, '--', P['coll_mixed'], P['coll_single'], P['gn_mixed'], P['gn_single']],
                   capture_output=True, env=ENV, timeout=900)
    lines, rec = [], {}
    lines += ['设计接触白名单探针（SK5-fix-rework1）',
              '套内设计接触：KIT 里的 DOU 与 GONG 互相压进；第二套偏移到与第一套跨套相撞。', '']

    def case(blend, args, tag):
        code, data, msgs = run(blend, args, tmp)
        lines.append('## ' + tag)
        lines.append('    args: ' + ' '.join(args))
        lines.append('    exit=%d' % code)
        if data:
            lines.append('    verdict=%s instances=%s overlap_pairs=%s allowed_total=%s'
                         % (data.get('verdict'), data.get('instances'), data.get('overlap_pairs'), data.get('allowed_total')))
            lines.append('    by_pair=' + json.dumps(data.get('by_pair'), ensure_ascii=False))
            lines.append('    allowed_contacts=' + json.dumps(data.get('allowed_contacts'), ensure_ascii=False))
            if data.get('warnings'):
                lines.append('    warnings=' + json.dumps(data['warnings'], ensure_ascii=False))
        lines.extend('    ' + m for m in msgs)
        lines.append('')
        return code, data

    for tag, mixed, single, carriers in (('集合实例空物体', 'coll_mixed', 'coll_single', ['SET1', 'SET2']),
                                        ('GN Instance on Points', 'gn_mixed', 'gn_single', ['CARRIER'])):
        lines += ['=' * 56, '## ' + tag, '']
        c0, d0 = case(P[mixed], carriers, '1 不带白名单')
        c1, d1 = case(P[mixed], carriers + ['--allow', 'DOU,GONG'], '2 --allow DOU,GONG（套内）')
        c2, d2 = case(P[mixed], carriers + ['--allow', 'GONG,DOU'], '3 --allow GONG,DOU（顺序反过来）')
        cross = [','.join(k.replace('（跨套）', '').split(' × ')) for k in (d1.get('by_pair') or {}) if '跨套' in k]
        args = carriers + ['--allow', 'DOU,GONG']
        for k in cross:
            args += ['--allow-cross', k]
        c3, d3 = case(P[mixed], args, '4 套内 + 跨套（' + str(len(cross)) + ' 条）全覆盖')
        c4, d4 = case(P[single], carriers[:1] + ['--allow', 'DOU,GONG'], '5 只有一套 + --allow DOU,GONG')
        c5, _ = case(P[single], carriers[:1] + ['--allow', 'DOU'], '6 --allow 缺后半段')
        c6, _ = case(P[single], carriers[:1] + ['--allow-cross'], '7 --allow-cross 缺值')
        rec[tag] = dict(no_allow=d0.get('verdict'), allow_same=d1.get('verdict'),
                        same_allowed=d1.get('allowed_contacts'), cross_left=sorted(d1.get('by_pair') or {}),
                        reversed_equal=bool(d1.get('by_pair') == d2.get('by_pair')
                                           and d1.get('allowed_contacts') == d2.get('allowed_contacts')),
                        allow_plus_cross=d3.get('verdict'), single_set=d4.get('verdict'),
                        bad_allow_exit=c5, bad_cross_exit=c6)
    c7, d7 = case(P['coll_mixed'], ['--objects', 'DOU', 'GONG', '--allow', 'DOU,GONG'],
                  '8 对象模式：--objects DOU GONG --allow DOU,GONG')
    rec['objects_mode'] = dict(verdict=d7.get('verdict'), allowed=d7.get('allowed_contacts'))
    open(os.path.join(BASE, '_out', 'allow.txt'), 'w', encoding='utf-8').write(chr(10).join(lines) + chr(10))
    json.dump(rec, open(os.path.join(BASE, '_out', 'allow.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    ok = all((v['no_allow'] == 'fail' and v['allow_same'] == 'fail' and v['reversed_equal']
              and v['allow_plus_cross'] == 'pass' and v['single_set'] == 'pass'
              and v['bad_allow_exit'] == 2 and v['bad_cross_exit'] == 2) for v in rec.values() if isinstance(v, dict) and 'no_allow' in v)
    ok = ok and rec['objects_mode']['verdict'] == 'pass'
    print('DSH_RESULT ' + json.dumps(dict(rec, ok=ok), ensure_ascii=True))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())