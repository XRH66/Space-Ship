import bpy
ng = bpy.data.node_groups.new('t','GeometryNodeTree')
cand = [n for n in dir(bpy.types) if 'Transpose' in n or 'Matrix' in n]
print('TYPES', [c for c in cand if c.startswith('FunctionNode') or c.startswith('GeometryNode')])
for t in ['FunctionNodeTransposeMatrix','FunctionNodeInvertMatrix','FunctionNodeTransformDirection','FunctionNodeMatrixMultiply']:
    try:
        n = ng.nodes.new(t)
        print('OK', t, [(s.name,s.type) for s in n.inputs], '->', [(s.name,s.type) for s in n.outputs])
    except Exception as e:
        print('MISSING', t)