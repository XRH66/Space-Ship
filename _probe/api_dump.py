import ast, os
BASE = os.path.join('C:', 'Users', '13179', '.dsh', 'skills', 'blender-reference-modeling', 'scripts')
for f in ['parts', 'facets', 'arrange', 'support', 'instancing', 'bodies', 'polys_bpy']:
    p = os.path.join(BASE, f + '.py')
    t = ast.parse(open(p, encoding='utf-8').read())
    print('=== ' + f + ' ===')
    for n in t.body:
        if isinstance(n, ast.FunctionDef) and not n.name.startswith('_'):
            a = n.args
            names = [x.arg for x in a.args]
            nd = len(a.defaults)
            parts_out = names[:len(names) - nd] + [names[len(names) - nd + i] + '=' + ast.unparse(x) for i, x in enumerate(a.defaults)]
            print('  %s(%s)' % (n.name, ', '.join(parts_out)))
        elif isinstance(n, ast.ClassDef):
            meths = [m.name for m in n.body if isinstance(m, ast.FunctionDef)]
            print('  class %s: %s' % (n.name, ', '.join(meths)))