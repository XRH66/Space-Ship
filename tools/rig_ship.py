# -*- coding: utf-8 -*-
"""
tools/rig_ship.py —— 全船绑定级分组、粘连件无损拆分与世界镜像枢轴装配器

功能：
  1. 按连通面岛（connected components）空间质心无损拆分 5 个跨子总成粘连对象：
     - POD_bolts_01 / POD_mounts_01 -> POD_a1a_* + POD_waist_*
     - POD_waist_blocks_01          -> POD_waist_upper_01 + POD_cargo_01 / 02 / 03
     - ENG_bolts_01 / ENG_seam_collar_01 -> ENG_upper_* / ENG_pod_* / ENG_lower_*
  2. 建立全局总控 SHIP_ROOT + 世界对称面 MIRROR_ORIGIN_X0（全船所有 Mirror_X 绑定 mirror_object），
     旋转任何右舷 PIVOT_* 时左舷镜像严格沿 X=0 同步对称，绝不飞偏。
  3. 整理 Outliner 为 7 个清晰功能大集合 + 15 个真实挂点枢轴空物体（PIVOT_*）。
  4. 将 FX_THRUSTER_PLUMES 统一为右舷 6 件 + Mirror_X(MIRROR_ORIGIN_X0) 并挂入对应引擎枢轴，
     旋转引擎时左右体积等离子喷焰同步跟随。
"""
import bpy
import bmesh
import json
import math
import os
import sys
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools.asset_paths import guard_output


def _split_mesh_by_islands(ob, classify_fn):
    """按连通面岛质心将 ob 无损拆分为多个新对象，保留全部材质槽与修改器。返回 {new_name: new_ob}。"""
    if ob is None or ob.type != "MESH" or len(ob.data.polygons) == 0:
        return {}
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    visited = set()
    groups = {}  # target_name -> list of face indices

    for f in bm.faces:
        if f.index in visited:
            continue
        stack = [f]
        comp = []
        while stack:
            cur = stack.pop()
            if cur.index in visited:
                continue
            visited.add(cur.index)
            comp.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf.index not in visited:
                        stack.append(nf)
        vs = {v for cf in comp for v in cf.verts}
        xs = [v.co.x for v in vs]
        ys = [v.co.y for v in vs]
        zs = [v.co.z for v in vs]
        cx = 0.5 * (min(xs) + max(xs))
        cy = 0.5 * (min(ys) + max(ys))
        cz = 0.5 * (min(zs) + max(zs))
        tname = classify_fn(cx, cy, cz, (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs)))
        groups.setdefault(tname, []).extend(cf.index for cf in comp)
    bm.free()

    if len(groups) <= 1:
        only_name = next(iter(groups.keys()))
        ob.name = only_name
        ob.data.name = only_name
        return {only_name: ob}

    orig_cols = list(ob.users_collection)
    created = {}
    for tname, keep_idx in groups.items():
        keep_set = set(keep_idx)
        new_me = ob.data.copy()
        new_me.name = tname
        bm2 = bmesh.new()
        bm2.from_mesh(new_me)
        del_faces = [f for f in bm2.faces if f.index not in keep_set]
        if del_faces:
            bmesh.ops.delete(bm2, geom=del_faces, context="FACES")
        loose_e = [e for e in bm2.edges if len(e.link_faces) == 0]
        if loose_e:
            bmesh.ops.delete(bm2, geom=loose_e, context="EDGES")
        loose_v = [v for v in bm2.verts if len(v.link_edges) == 0]
        if loose_v:
            bmesh.ops.delete(bm2, geom=loose_v, context="VERTS")
        bm2.to_mesh(new_me)
        bm2.free()

        new_ob = ob.copy()
        new_ob.name = tname
        new_ob.data = new_me
        for c in orig_cols:
            c.objects.link(new_ob)
        created[tname] = new_ob

    bpy.data.objects.remove(ob, do_unlink=True)
    return created


def _ensure_col(parent_col, name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
    if c.name not in [ch.name for ch in parent_col.children]:
        parent_col.children.link(c)
    return c


def _move_to_col(ob, target_col):
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    if ob.name not in target_col.objects:
        target_col.objects.link(ob)


def _make_empty(name, loc, target_col, parent=None, display="PLAIN_AXES", size=0.8):
    ob = bpy.data.objects.get(name)
    if ob is None:
        ob = bpy.data.objects.new(name, None)
    ob.empty_display_type = display
    ob.empty_display_size = size
    ob.location = Vector(loc)
    ob.rotation_euler = (0.0, 0.0, 0.0)
    ob.scale = (1.0, 1.0, 1.0)
    _move_to_col(ob, target_col)
    if parent is not None:
        ob.parent = parent
        ob.matrix_parent_inverse = parent.matrix_world.inverted()
    return ob


def _parent_keep_world(ob, pivot):
    mw = ob.matrix_world.copy()
    ob.parent = pivot
    ob.matrix_parent_inverse = pivot.matrix_world.inverted()
    ob.matrix_world = mw


def _split_shared_objects():
    """拆分 5 个跨子总成粘连件。"""
    counts = {}
    # 1. POD_waist_blocks_01 -> upper + 3 independent ventral cargo pods
    ob = bpy.data.objects.get("POD_waist_blocks_01")
    if ob:
        def _cls_waist(cx, cy, cz, xb, yb, zb):
            if cz >= 0.42:
                return "POD_waist_upper_01"
            if cy < -6.15:
                return "POD_cargo_01"
            if cy < -2.30:
                return "POD_cargo_02"
            return "POD_cargo_03"
        counts["POD_waist_blocks_01"] = sorted(_split_mesh_by_islands(ob, _cls_waist).keys())

    # 2. POD_mounts_01 -> a1a + waist
    ob = bpy.data.objects.get("POD_mounts_01")
    if ob:
        counts["POD_mounts_01"] = sorted(_split_mesh_by_islands(
            ob, lambda cx, cy, cz, *_: "POD_a1a_mounts_01" if cy < -9.80 else "POD_waist_mounts_01"
        ).keys())

    # 3. POD_bolts_01 -> a1a + waist
    ob = bpy.data.objects.get("POD_bolts_01")
    if ob:
        counts["POD_bolts_01"] = sorted(_split_mesh_by_islands(
            ob, lambda cx, cy, cz, *_: "POD_a1a_bolts_01" if cy < -9.80 else "POD_waist_bolts_01"
        ).keys())

    # 4. ENG_seam_collar_01 -> upper + pod
    ob = bpy.data.objects.get("ENG_seam_collar_01")
    if ob:
        counts["ENG_seam_collar_01"] = sorted(_split_mesh_by_islands(
            ob, lambda cx, cy, cz, *_: "ENG_pod_seam_01" if (cx >= 6.20 and cz < 2.80) else "ENG_upper_seam_01"
        ).keys())

    # 5. ENG_bolts_01 -> upper + pod + lower
    ob = bpy.data.objects.get("ENG_bolts_01")
    if ob:
        def _cls_eng_bolts(cx, cy, cz, xb, yb, zb):
            if cz > 2.65:
                return "ENG_upper_bolts_01"
            if cx > 6.05:
                return "ENG_pod_bolts_01"
            return "ENG_lower_bolts_01"
        counts["ENG_bolts_01"] = sorted(_split_mesh_by_islands(ob, _cls_eng_bolts).keys())

    return counts


# 归组规则：对象名 -> (大集合名, 枢轴名)
def _route_object(name):
    if name.startswith("MID_"):
        return ("05_MID_08", "PIVOT_MID_08")
    if name in ("SPD_ring", "SPD_ring_bridge", "SPD_ring_bridge_detail"):
        return ("01_HULL_CORE", "PIVOT_SPD_DOCK_RING")
    if name.startswith(("SPD_", "TRS_")) or name in ("LDG_belly_rails_01", "ENG_pylon_01"):
        return ("01_HULL_CORE", "PIVOT_HULL_CORE")
    if name == "FWD_sensor_01":
        return ("02_COCKPIT", "PIVOT_FWD_SENSOR")
    if name == "FWD_aux_pod_01":
        return ("02_COCKPIT", "PIVOT_FWD_AUX_POD")
    if name.startswith("CPK_") or name == "FWD_jaw_01":
        return ("02_COCKPIT", "PIVOT_CPK_CANOPY")
    if name.startswith("FWD_"):
        return ("01_HULL_CORE", "PIVOT_HULL_CORE")
    if name.startswith(("POD_a1a_", "DUC_")):
        return ("03_POD_A1A_FWD", "PIVOT_POD_A1A")
    if name in ("POD_waist_upper_01", "POD_waist_mounts_01", "POD_waist_bolts_01"):
        return ("04_WAIST_CARGO", "PIVOT_WAIST_UPPER")
    if name == "POD_cargo_01":
        return ("04_WAIST_CARGO", "PIVOT_CARGO_01")
    if name == "POD_cargo_02":
        return ("04_WAIST_CARGO", "PIVOT_CARGO_02")
    if name == "POD_cargo_03":
        return ("04_WAIST_CARGO", "PIVOT_CARGO_03")
    if name.startswith(("ENG_pod_", "ENG_front_ducts", "ENG_aft_")) or name.startswith("FX_plume_aft_R"):
        return ("06_ENG_CLUSTER", "PIVOT_ENG_A1A")
    if name.startswith(("ENG_upper_", "ENG_intake_", "ENG_top_grille", "ENG_pipes")) or name.startswith("FX_plume_upper_R"):
        return ("06_ENG_CLUSTER", "PIVOT_ENG_UPPER")
    if name.startswith("ENG_lower_") or name.startswith("FX_plume_lower_R"):
        return ("06_ENG_CLUSTER", "PIVOT_ENG_LOWER")
    if name.startswith("LDG_"):
        return ("07_LANDING_GEAR", "PIVOT_LDG_FWD")
    return None


PIVOT_SPECS = {
    # 枢轴名: (所属集合, 世界坐标挂点/质心, 显示大小)
    "PIVOT_HULL_CORE":     ("01_HULL_CORE",    (0.00,   0.00,  0.00), 1.5),
    "PIVOT_SPD_DOCK_RING": ("01_HULL_CORE",    (0.00,  -7.50,  5.65), 1.2),
    "PIVOT_CPK_CANOPY":    ("02_COCKPIT",      (0.00, -19.50,  2.95), 1.2),
    "PIVOT_FWD_SENSOR":    ("02_COCKPIT",      (0.00, -18.50,  0.30), 0.7),
    "PIVOT_FWD_AUX_POD":   ("02_COCKPIT",      (3.30, -16.45, -1.35), 0.8),
    "PIVOT_POD_A1A":       ("03_POD_A1A_FWD",  (4.35, -13.00,  0.00), 1.4),
    "PIVOT_WAIST_UPPER":   ("04_WAIST_CARGO",  (4.35,  -7.00,  1.75), 1.0),
    "PIVOT_CARGO_01":      ("04_WAIST_CARGO",  (5.55,  -8.10, -1.95), 0.9),
    "PIVOT_CARGO_02":      ("04_WAIST_CARGO",  (5.55,  -4.20, -1.95), 0.9),
    "PIVOT_CARGO_03":      ("04_WAIST_CARGO",  (5.55,  -0.40, -1.95), 0.9),
    "PIVOT_MID_08":        ("05_MID_08",       (7.25,   2.50,  0.40), 1.6),
    "PIVOT_ENG_A1A":       ("06_ENG_CLUSTER",  (6.25,  17.50, -0.25), 1.6),
    "PIVOT_ENG_UPPER":     ("06_ENG_CLUSTER",  (4.89,  16.50,  4.48), 1.3),
    "PIVOT_ENG_LOWER":     ("06_ENG_CLUSTER",  (4.65,  16.00, -3.10), 1.2),
    "PIVOT_LDG_FWD":       ("07_LANDING_GEAR", (0.00, -14.20, -3.30), 1.2),
}


def _lock_materials_to_object_space():
    """将所有材质中世界坐标 NewGeometry.Position/Normal 改接为局部坐标 TexCoord.Object/Normal，
    保证旋转 PIVOT_* 或移动 SHIP_ROOT 时 A1.A 贴花、拉丝、战损与热回火纹路严格跟随物体旋转。"""
    patched = 0
    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.node_tree:
            continue
        nt = mat.node_tree
        geo_nodes = [n for n in nt.nodes if n.type == "NEW_GEOMETRY"]
        if not geo_nodes:
            continue
        need_patch = any(
            lk.from_node in geo_nodes and lk.from_socket.name in ("Position", "Normal")
            for lk in nt.links
        )
        if not need_patch:
            continue
        tc = next((n for n in nt.nodes if n.type == "TEX_COORD"), None)
        if tc is None:
            tc = nt.nodes.new("ShaderNodeTexCoord")
            tc.location = (geo_nodes[0].location.x, geo_nodes[0].location.y - 180)
        for lk in list(nt.links):
            if lk.from_node in geo_nodes and lk.from_socket.name == "Position":
                to_sock = lk.to_socket
                nt.links.remove(lk)
                nt.links.new(tc.outputs["Object"], to_sock)
                patched += 1
            elif lk.from_node in geo_nodes and lk.from_socket.name == "Normal":
                to_sock = lk.to_socket
                nt.links.remove(lk)
                nt.links.new(tc.outputs["Normal"], to_sock)
                patched += 1
    return patched


def apply_ship_rig(scene, verify_symmetry=True):
    """将当前场景重构为完整绑定级分组 + 世界镜像枢轴体系。"""
    split_report = _split_shared_objects()
    mat_links_patched = _lock_materials_to_object_space()

    # 1. 建顶层集合与全局根/镜像原点
    rig_col = _ensure_col(scene.collection, "00_SHIP_RIG")
    cols = {
        cname: _ensure_col(scene.collection, cname)
        for cname in (
            "01_HULL_CORE", "02_COCKPIT", "03_POD_A1A_FWD",
            "04_WAIST_CARGO", "05_MID_08", "06_ENG_CLUSTER", "07_LANDING_GEAR",
        )
    }
    ship_root = _make_empty("SHIP_ROOT", (0.0, 0.0, 0.0), rig_col, display="CUBE", size=2.2)
    mirror_origin = _make_empty("MIRROR_ORIGIN_X0", (0.0, 0.0, 0.0), rig_col, parent=ship_root, display="PLAIN_AXES", size=1.0)
    mirror_origin.lock_location = (True, True, True)
    mirror_origin.lock_rotation = (True, True, True)
    mirror_origin.lock_scale = (True, True, True)

    bpy.context.view_layer.update()

    # 2. 建 15 个枢轴空物体
    pivots = {}
    for pname, (cname, loc, sz) in PIVOT_SPECS.items():
        pivots[pname] = _make_empty(pname, loc, cols[cname], parent=ship_root, display="ARROWS", size=sz)
    bpy.context.view_layer.update()

    # 3. 喷焰去重：删除 6 个 _L_ 喷焰，给 6 个 _R_ 喷焰加 Mirror_X(mirror_object=MIRROR_ORIGIN_X0)
    removed_l_plumes = 0
    for ob in list(bpy.data.objects):
        if ob.name.startswith("FX_plume_") and "_L_" in ob.name:
            bpy.data.objects.remove(ob, do_unlink=True)
            removed_l_plumes += 1
    for ob in list(bpy.data.objects):
        if ob.name.startswith("FX_plume_") and "_R_" in ob.name:
            m = next((md for md in ob.modifiers if md.type == "MIRROR"), None)
            if m is None:
                m = ob.modifiers.new("Mirror_X", "MIRROR")
            m.use_axis = (True, False, False)
            m.mirror_object = mirror_origin

    # 4. 全船对象归组 + 绑定枢轴 + 所有 Mirror_X 指向 MIRROR_ORIGIN_X0
    assigned = {}
    unassigned = []
    for ob in list(bpy.data.objects):
        if ob.type != "MESH":
            continue
        if ob.name.startswith("REF_"):
            continue
        route = _route_object(ob.name)
        if route is None:
            unassigned.append(ob.name)
            continue
        cname, pname = route
        _move_to_col(ob, cols[cname])
        _parent_keep_world(ob, pivots[pname])
        for m in ob.modifiers:
            if m.type == "MIRROR":
                m.mirror_object = mirror_origin
        assigned.setdefault(pname, 0)
        assigned[pname] += 1

    # 5. 清理空掉的旧 ASM_* / FX_THRUSTER_PLUMES 集合
    for c in list(bpy.data.collections):
        if (c.name.startswith("ASM_") or c.name == "FX_THRUSTER_PLUMES") and len(c.objects) == 0 and len(c.children) == 0:
            bpy.data.collections.remove(c)

    # 6. 自动化对称旋转测试（旋转 3 个核心枢轴验证左舷严格对称于 X=0，随后归零）
    sym_errors = {}
    if verify_symmetry:
        dg = bpy.context.evaluated_depsgraph_get()
        for pname, sample_obj in (
            ("PIVOT_POD_A1A", "POD_a1a_shell_01"),
            ("PIVOT_MID_08",  "MID_armor_up_01"),
            ("PIVOT_ENG_A1A", "ENG_pod_upper_01"),
        ):
            pv = pivots.get(pname)
            so = bpy.data.objects.get(sample_obj)
            if not pv or not so:
                continue
            pv.rotation_euler = Euler((math.radians(8.0), math.radians(6.0), math.radians(5.0)), "XYZ")
            bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            obe = so.evaluated_get(dg)
            me = obe.to_mesh()
            xs = [(obe.matrix_world @ v.co).x for v in me.vertices]
            obe.to_mesh_clear()
            sym_errors[pname] = round(abs(min(xs) + max(xs)), 6) if xs else -1.0
            pv.rotation_euler = (0.0, 0.0, 0.0)
        bpy.context.view_layer.update()

    return {
        "ok": (not unassigned and all(v < 1e-3 for v in sym_errors.values())),
        "splits": split_report,
        "pivots": assigned,
        "removed_l_plumes": removed_l_plumes,
        "mat_links_patched": mat_links_patched,
        "unassigned": unassigned,
        "symmetry_test_max_err_m": sym_errors,
    }


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(argv) < 2:
        print("usage: blender -b --python tools/rig_ship.py -- <in.blend> <out.blend>")
        sys.exit(2)
    in_path = argv[0]
    out_path = guard_output(argv[1])
    prev_undo = bpy.context.preferences.edit.use_global_undo
    bpy.context.preferences.edit.use_global_undo = False
    try:
        bpy.ops.wm.open_mainfile(filepath=in_path)
        res = apply_ship_rig(bpy.context.scene, verify_symmetry=True)
        bpy.ops.wm.save_as_mainfile(filepath=out_path)
        res["file"] = out_path
        print("DSH_RESULT " + json.dumps(res, ensure_ascii=False))
    finally:
        bpy.context.preferences.edit.use_global_undo = prev_undo


if __name__ == "__main__":
    main()
