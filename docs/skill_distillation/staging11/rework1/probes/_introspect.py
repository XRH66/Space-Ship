import bpy
ng = bpy.data.node_groups.new('probe','GeometryNodeTree')
def dump(idname):
    try:
        n = ng.nodes.new(idname)
    except Exception as e:
        print('NODE_MISSING', idname, e); return
    ins = [(s.name, s.type, s.bl_idname) for s in n.inputs]
    outs = [(s.name, s.type, s.bl_idname) for s in n.outputs]
    print('NODE', idname, '| IN', ins, '| OUT', outs)
for t in ['GeometryNodeObjectInfo','GeometryNodeSelfObject','GeometryNodeInputNormal',
          'FunctionNodeTransformDirection','FunctionNodeTransformPoint','FunctionNodeInvertMatrix',
          'FunctionNodeMatrixMultiply','FunctionNodeSeparateMatrix','FunctionNodeCombineMatrix',
          'ShaderNodeVectorRotate','GeometryNodeInputPosition','FunctionNodeRotationToEuler']:
    dump(t)
print('HAS_MATRIX_SOCKET', hasattr(bpy.types,'NodeSocketMatrix'))
print('BLENDER', bpy.app.version_string)