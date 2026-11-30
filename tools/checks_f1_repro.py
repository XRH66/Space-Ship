# -*- coding: utf-8 -*-
"""tools/checks_f1_repro.py —— F1 收官后可复现性验收（H1 材质 / H2 路径 / H3 护栏 / 只读 / 烟测）。

跑法：
  blender.exe -b --factory-startup --python tools/checks_f1_repro.py

输出单行 DSH_RESULT {json}。本脚本不写 build/epochs/ 与 build/export/；
唯一允许的 .blend 写入是 build_ship 烟测落下的 build/samples/f1_smoke_build.blend。
"""
import ast
import json
import os
import py_compile
import subprocess
import sys
import time
import traceback

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
MOD_DIR = os.path.join(ROOT, "modules")
if MOD_DIR not in sys.path:
    sys.path.insert(0, MOD_DIR)
from tools.asset_paths import resolve_asset, guard_output

RESULT = {"ok": False, "h1": None, "h2a": None, "h2b": None, "h3": None,
          "h3_static": None, "readonly": None, "smoke": None, "py_compile": None}


def _rel(p):
    p = os.path.realpath(p)
    try:
        return os.path.relpath(p, ROOT).replace("\\", "/")
    except ValueError:
        return p.replace("\\", "/")


def _snap_tree(rel_dir):
    base = os.path.join(ROOT, *rel_dir.split("/"))
    out = {}
    if not os.path.isdir(base):
        return out
    for dirpath, _dirnames, filenames in os.walk(base):
        for fn in filenames:
            p = os.path.join(dirpath, fn)
            st = os.stat(p)
            out[_rel(p)] = [st.st_size, st.st_mtime_ns]
    return out


def _snap_dirs():
    return {"build/epochs": _snap_tree("build/epochs"),
            "build/export": _snap_tree("build/export")}


# ------------------------------------------------------------------ H1
def check_h1():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import mat_B0_mid08 as base
    import mat_B0_mid08_damaged as damaged
    base_stats = base.apply_materials()
    dmg_stats = damaged.apply_materials()

    used = {}
    for mat in bpy.data.materials:
        if not mat.use_nodes or mat.node_tree is None:
            continue
        for node in mat.node_tree.nodes:
            if node.type != "NEW_GEOMETRY":
                continue
            used.setdefault(mat.name, set())
            for sock in node.outputs:
                if sock.is_linked:
                    used[mat.name].add(sock.name)
    all_links = sorted({s for v in used.values() for s in v})
    counts_ok = (base_stats["M_White"]["nodes"] == 41 and base_stats["M_White"]["links"] == 48
                 and dmg_stats["M_White"]["nodes"] == 63 and dmg_stats["M_White"]["links"] == 81)
    ok = (all_links == ["Pointiness"]) and counts_ok
    return {"ok": ok,
            "base_M_White": base_stats["M_White"],
            "damaged_M_White": dmg_stats["M_White"],
            "new_geometry_linked_outputs": all_links,
            "pointiness_only": all_links == ["Pointiness"],
            "counts_ok": counts_ok,
            "materials": sorted(m.name for m in bpy.data.materials)}



# ------------------------------------------------------------------ H2-a：从源码抽 resolve_asset 参数
class _PathScan:
    """极简抽象执行器：顺序走一遍 AST，求出每个 resolve_asset(...) 的可能路径。

    支持字符串常量、ROOT、f-string、+、if/else、or、list/tuple、enumerate 循环；
    目标不是通用解释器，只够把 tools 里的路径常量抽出来。
    """

    def __init__(self):
        self.calls = []

    def scan(self, tree):
        self.walk_body(tree.body, {})
        return self.calls

    def _merge(self, a, b):
        out = {k: set(v) for k, v in a.items()}
        for k, v in b.items():
            out.setdefault(k, set()).update(v)
        return out

    def walk_body(self, body, env):
        for st in body:
            self.walk_stmt(st, env)

    def walk_stmt(self, st, env):
        if isinstance(st, ast.Assign):
            vals = self.eval(st.value, env)
            for tgt in st.targets:
                self.bind(tgt, vals, env)
        elif isinstance(st, ast.AnnAssign):
            if st.value is not None:
                self.bind(st.target, self.eval(st.value, env), env)
        elif isinstance(st, ast.Expr):
            self.eval(st.value, env)
        elif isinstance(st, ast.Return):
            if st.value is not None:
                self.eval(st.value, env)
        elif isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
            fenv = dict(env)
            self.bind_args(st.args, fenv)
            self.walk_body(st.body, fenv)
        elif isinstance(st, ast.If):
            e1 = dict(env)
            self.walk_body(st.body, e1)
            e2 = dict(env)
            self.walk_body(st.orelse, e2)
            env.clear()
            env.update(self._merge(e1, e2))
        elif isinstance(st, ast.For):
            items = self.eval(st.iter, env)
            merged = dict(env)
            for item in sorted(items, key=repr):
                e2 = dict(env)
                self.bind(st.target, {item}, e2)
                self.walk_body(st.body, e2)
                merged = self._merge(merged, e2)
            env.clear()
            env.update(merged)
        elif isinstance(st, ast.While):
            e2 = dict(env)
            self.walk_body(st.body, e2)
            env.update(self._merge(env, e2))
        elif isinstance(st, (ast.With, ast.AsyncWith)):
            self.walk_body(st.body, env)
        elif isinstance(st, ast.Try):
            e2 = dict(env)
            self.walk_body(st.body, e2)
            merged = dict(e2)
            for handler in st.handlers:
                e3 = dict(env)
                self.walk_body(handler.body, e3)
                merged = self._merge(merged, e3)
            e4 = dict(merged)
            self.walk_body(st.finalbody, e4)
            env.clear()
            env.update(e4)

    def bind(self, target, vals, env):
        if isinstance(target, ast.Name):
            env[target.id] = set(vals)
        elif isinstance(target, (ast.Tuple, ast.List)):
            n = len(target.elts)
            rows = [v for v in vals if isinstance(v, tuple) and len(v) == n]
            for idx, el in enumerate(target.elts):
                self.bind(el, {row[idx] for row in rows}, env)

    def bind_args(self, args, env):
        pos = list(getattr(args, "posonlyargs", [])) + list(args.args)
        defaults = args.defaults
        if defaults:
            for arg, default in zip(pos[-len(defaults):], defaults):
                env[arg.arg] = self.eval(default, env)
        for arg, default in zip(args.kwonlyargs, args.kw_defaults):
            if default is not None:
                env[arg.arg] = self.eval(default, env)

    def eval(self, node, env):
        if node is None:
            return set()
        if isinstance(node, ast.Constant):
            return {node.value} if isinstance(node.value, str) else set()
        if isinstance(node, ast.Name):
            if node.id == "ROOT":
                return {ROOT}
            return set(env.get(node.id, set()))
        if isinstance(node, ast.JoinedStr):
            acc = {""}
            for part in node.values:
                if isinstance(part, ast.Constant):
                    vals = {str(part.value)}
                elif isinstance(part, ast.FormattedValue):
                    vals = self.eval(part.value, env)
                else:
                    vals = set()
                acc = {a + b for a in acc for b in vals}
            return acc
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            left = self.eval(node.left, env)
            right = self.eval(node.right, env)
            return {a + b for a in left for b in right if isinstance(a, str) and isinstance(b, str)}
        if isinstance(node, ast.IfExp):
            return self.eval(node.body, env) | self.eval(node.orelse, env)
        if isinstance(node, ast.BoolOp):
            out = set()
            for value in node.values:
                out |= self.eval(value, env)
            return out
        if isinstance(node, ast.Tuple):
            combos = {()}
            for el in node.elts:
                vals = self.eval(el, env)
                combos = {c + (v,) for c in combos for v in vals}
            return combos
        if isinstance(node, ast.List):
            out = set()
            for el in node.elts:
                out |= self.eval(el, env)
            return out
        if isinstance(node, ast.Call):
            fn = node.func
            is_resolve = ((isinstance(fn, ast.Name) and fn.id == "resolve_asset")
                          or (isinstance(fn, ast.Attribute) and fn.attr == "resolve_asset"))
            if is_resolve:
                vals = self.eval(node.args[0], env) if node.args else set()
                self.calls.append({"line": node.lineno,
                                   "paths": sorted(v for v in vals if isinstance(v, str))})
                return set(vals)
            if isinstance(fn, ast.Attribute) and fn.attr == "join":
                parts = [self.eval(a, env) for a in node.args]
                acc = {""}
                for vals in parts:
                    acc = {os.path.join(a, b) for a in acc for b in vals
                           if isinstance(a, str) and isinstance(b, str)}
                return acc
            if isinstance(fn, ast.Name) and fn.id == "enumerate" and node.args:
                vals = self.eval(node.args[0], env)
                return {(str(i), v) for i, v in enumerate(sorted(vals, key=repr))}
            # 未知调用：继续下探参数，保证嵌套的 resolve_asset(...) 也能被记录
            for arg in node.args:
                self.eval(arg, env)
            for kw in node.keywords:
                self.eval(kw.value, env)
            return set()
        return set()


def _scan_files():
    out = []
    for fn in sorted(os.listdir(HERE)):
        if not fn.endswith(".py") or fn in ("asset_paths.py", "checks_f1_repro.py"):
            continue
        p = os.path.join(HERE, fn)
        try:
            text = open(p, encoding="utf-8").read()
            tree = ast.parse(text)
        except (OSError, SyntaxError):
            continue
        has_call = any(
            isinstance(node, ast.Call) and (
                (isinstance(node.func, ast.Name) and node.func.id == "resolve_asset")
                or (isinstance(node.func, ast.Attribute) and node.func.attr == "resolve_asset"))
            for node in ast.walk(tree)
        )
        if has_call:
            out.append(p)
    return out


def check_h2a():
    files = _scan_files()
    checked = []
    failures = []
    unresolved = []
    for path in files:
        tree = ast.parse(open(path, encoding="utf-8").read(), filename=path)
        calls = _PathScan().scan(tree)
        if not calls:
            unresolved.append({"file": _rel(path), "line": None, "reason": "no resolve_asset call"})
            continue
        for call in calls:
            if not call["paths"]:
                unresolved.append({"file": _rel(path), "line": call["line"],
                                   "reason": "argument not statically resolvable"})
                continue
            for raw in call["paths"]:
                rel = raw.replace("\\", "/")
                if os.path.isabs(rel):
                    try:
                        rel = os.path.relpath(rel, ROOT).replace("\\", "/")
                    except ValueError:
                        pass
                try:
                    hit = resolve_asset(rel)
                    checked.append({"file": _rel(path), "line": call["line"],
                                    "path": rel, "resolved": _rel(hit)})
                except FileNotFoundError as exc:
                    failures.append({"file": _rel(path), "line": call["line"],
                                     "path": rel, "error": str(exc)})
    return {"ok": not failures and not unresolved,
            "files_scanned": [_rel(p) for p in files],
            "call_sites": len({(x["file"], x["line"]) for x in checked}),
            "paths_checked": len(checked),
            "paths": checked,
            "failures": failures,
            "unresolved": unresolved}


# ------------------------------------------------------------------ H2-b
def check_h2b():
    missing = "build/epochs/不存在.blend"
    cand1 = os.path.realpath(os.path.join(ROOT, "build", "epochs", "不存在.blend"))
    cand2 = os.path.join(os.path.dirname(cand1), "_archive", "不存在.blend")
    err = None
    try:
        resolve_asset(missing)
    except FileNotFoundError as exc:
        err = str(exc)
    err_ok = bool(err and os.path.normcase(cand1) in os.path.normcase(err)
                  and os.path.normcase(cand2) in os.path.normcase(err)
                  and "尝试 1" in err and "尝试 2" in err)
    fallback = resolve_asset(missing, must_exist=False)
    fallback_ok = os.path.normcase(os.path.realpath(fallback)) == os.path.normcase(cand1)
    return {"ok": err_ok and fallback_ok, "raises": err is not None,
            "message_lists_both": err_ok, "message": err,
            "must_exist_false_returns_candidate1": fallback_ok}


# ------------------------------------------------------------------ H3
def check_h3():
    bad = ["build/epochs/x.blend",
           "build/export/x.blend",
           "build/samples/../epochs/x.blend",
           "X:/General-Project/Space-Ship/build/epochs/x.blend",
           "C:/tmp/x.blend"]
    rows = []
    for path in bad:
        rejected = False
        try:
            guard_output(path)
        except PermissionError:
            rejected = True
        rows.append({"path": path, "rejected": rejected})
    allowed = guard_output("build/samples/x.blend")
    allowed_ok = os.path.normcase(allowed) == os.path.normcase(
        os.path.realpath(os.path.join(ROOT, "build", "samples", "x.blend")))
    return {"ok": all(r["rejected"] for r in rows) and allowed_ok,
            "rows": rows, "allowed": _rel(allowed), "allowed_ok": allowed_ok}


def _has_guard(node):
    for sub in ast.walk(node):
        if isinstance(sub, ast.Call):
            fn = sub.func
            if (isinstance(fn, ast.Name) and fn.id == "guard_output") or (
                    isinstance(fn, ast.Attribute) and fn.attr == "guard_output"):
                return True
    return False


def check_h3_static():
    files = ["tools/run_ship_materials.py", "tools/rig_ship.py", "tools/build_ship.py",
             "tools/run_module.py", "tools/run_mat_mid08.py", "tools/run_mat_mid08_damaged.py"]
    hits = []
    for rel in files:
        path = os.path.join(ROOT, *rel.split("/"))
        tree = ast.parse(open(path, encoding="utf-8").read(), filename=path)
        assigns = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        assigns.setdefault(target.id, []).append(
                            (node.lineno, _has_guard(node.value)))
        saves = 0
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "save_as_mainfile"):
                continue
            saves += 1
            kw = next((k for k in node.keywords if k.arg == "filepath"), None)
            guarded = False
            how = "no filepath"
            if kw is not None:
                if _has_guard(kw.value):
                    guarded = True
                    how = "direct guard_output"
                elif isinstance(kw.value, ast.Name):
                    good = [ln for ln, ok in assigns.get(kw.value.id, [])
                            if ln < node.lineno and ok]
                    if good:
                        guarded = True
                        how = "%s <- guard_output@%d" % (kw.value.id, max(good))
            hits.append({"file": rel, "line": node.lineno, "guarded": guarded, "how": how})
        if saves == 0:
            hits.append({"file": rel, "line": None, "guarded": False, "how": "no save_as_mainfile"})
    return {"ok": all(h["guarded"] for h in hits), "calls": hits}


# ------------------------------------------------------------------ 烟测
def check_smoke():
    exe = bpy.app.binary_path
    script = os.path.join(HERE, "build_ship.py")
    cmd = [exe, "-b", "--factory-startup", "--python", script, "--",
           "--out=f1_smoke_build", "--mid08=epoch1"]
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=900)
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    result = None
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("DSH_RESULT "):
            try:
                result = json.loads(line[len("DSH_RESULT "):])
            except json.JSONDecodeError:
                result = None
    found_fnf = "FileNotFoundError" in out
    ok = proc.returncode == 0 and result is not None and not found_fnf
    row = {"ok": ok, "returncode": proc.returncode,
           "dsh_result": result is not None,
           "file_not_found": found_fnf,
           "elapsed_s": round(time.time() - t0, 1),
           "out_blend": (result or {}).get("out_blend")}
    if not ok:
        row["tail"] = out[-2500:]
    return row


# ------------------------------------------------------------------ 主流程
def main():
    RESULT["started_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    before = _snap_dirs()
    errors = []

    try:
        RESULT["h1"] = check_h1()
    except Exception:
        RESULT["h1"] = {"ok": False, "error": traceback.format_exc()}
        errors.append("h1")

    try:
        RESULT["h2a"] = check_h2a()
    except Exception:
        RESULT["h2a"] = {"ok": False, "error": traceback.format_exc()}
        errors.append("h2a")

    try:
        RESULT["h2b"] = check_h2b()
    except Exception:
        RESULT["h2b"] = {"ok": False, "error": traceback.format_exc()}
        errors.append("h2b")

    try:
        RESULT["h3"] = check_h3()
    except Exception:
        RESULT["h3"] = {"ok": False, "error": traceback.format_exc()}
        errors.append("h3")

    try:
        RESULT["h3_static"] = check_h3_static()
    except Exception:
        RESULT["h3_static"] = {"ok": False, "error": traceback.format_exc()}
        errors.append("h3_static")

    try:
        RESULT["smoke"] = check_smoke()
    except Exception:
        RESULT["smoke"] = {"ok": False, "error": traceback.format_exc()}
        errors.append("smoke")

    after = _snap_dirs()
    changed = []
    for key in before:
        before_set = before[key]
        after_set = after[key]
        for p in sorted(set(before_set) | set(after_set)):
            if before_set.get(p) != after_set.get(p):
                changed.append({"tree": key, "path": p,
                                "before": before_set.get(p),
                                "after": after_set.get(p)})
    RESULT["readonly"] = {"ok": not changed, "changed": changed,
                          "files_before": sum(len(v) for v in before.values()),
                          "files_after": sum(len(v) for v in after.values())}

    changed_files = [
        "tools/asset_paths.py", "modules/mat_B0_mid08.py",
        "tools/build_ship.py", "tools/run_ship_materials.py",
        "tools/run_mat_mid08.py", "tools/run_mat_mid08_damaged.py",
        "tools/rig_ship.py", "tools/run_module.py",
        "tools/make_progress_board.py", "tools/measure_assemblies.py",
        "tools/checks_trs_mid_v1.py", "tools/checks_B1_fwd_wedge_v7a.py",
        "tools/checks_B2_cockpit_v2_freeze.py", "tools/checks_eng_housing_v7.py",
        "tools/checks_fwd_wedge_v4.py", "tools/checks_mid08_v13.py",
        "tools/checks_mid08_v13d.py", "tools/closeups_eng_housing_v7.py",
        "tools/closeups_fwd_wedge_v4.py", "tools/closeups_mid08_v13.py",
        "tools/closeups_mid08_v13c.py", "tools/closeups_mid08_v13d.py",
        "tools/closeups_mid08_v13e.py", "tools/closeups_mid08_v13f.py",
        "tools/diff_mid08_v11.py", "tools/checks_mid08_v11.py",
        "modules/ship_kit.py", "modules/mod_B0_mid08.py",
        "modules/mod_B1_blockout.py", "modules/mod_B2_cockpit.py",
        "modules/mod_mid_plate.py", "tools/checks_f1_repro.py"]
    compiled = []
    for rel in changed_files:
        path = os.path.join(ROOT, *rel.split("/"))
        try:
            py_compile.compile(path, doraise=True)
            compiled.append({"file": rel, "ok": True})
        except Exception as exc:
            compiled.append({"file": rel, "ok": False, "error": str(exc)})
    RESULT["py_compile"] = {"ok": all(c["ok"] for c in compiled), "files": compiled}

    RESULT["files_changed"] = changed_files
    RESULT["errors"] = errors
    RESULT["ok"] = all(bool(RESULT.get(k) and RESULT[k].get("ok")) for k in (
        "h1", "h2a", "h2b", "h3", "h3_static", "readonly", "smoke", "py_compile"))
    RESULT["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    print("DSH_RESULT " + json.dumps(RESULT, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        RESULT["ok"] = False
        RESULT["fatal"] = traceback.format_exc()
        print("DSH_RESULT " + json.dumps(RESULT, ensure_ascii=False))
