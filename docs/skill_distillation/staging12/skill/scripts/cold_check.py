"""构建脚本的静态检查（在 Blender 外用普通 Python 跑）。

    python cold_check.py <dir_or_file> [...]
    python -B cold_check.py --selftest

为什么需要：在 Blender 会话里 importlib.reload 不会清掉模块旧属性，被误删的函数仍在内存里，
热构建照样通过，直到重开 Blender 才报"未定义"。这一步在提交 / 交付前把这类问题提前抓出来。

检查：
  1. 语法（compile）。
  2. 未定义名字（有 pyflakes 用 pyflakes；没有则用 AST 粗查：模块里调用但未定义 / 未导入的顶层函数名）。
  3. 同一模块里重复定义的顶层函数（补丁拼接常见）。
  4. 同目录兄弟模块的 import 与 __all__ 核对：`from <同目录模块> import 名字`（函数体内的也算）
     里那个名字必须在对方模块的顶层真的定义过；本模块 `__all__` 列的名字也必须真存在。
     pyflakes 不跨模块核对 import 的名字，所以这条必须自己做；有没有 pyflakes 都跑。
     只查同目录的兄弟模块——标准库、第三方包和 bpy 不在目录里，不查（强查只会误报）。
     星号转出口、PEP 562 的 __getattr__、外层 try 捕获 ImportError 的可选导入，都按「不可判定」放行。
仍需做：重开 Blender 后完整构建一次。本脚本不能替代冷启动构建。
"""
import ast
import builtins
import os
import subprocess
import sys


def files(paths):
    for p in paths:
        if os.path.isdir(p):
            for root, _, fs in os.walk(p):
                if "__pycache__" in root:
                    continue
                for f in fs:
                    if f.endswith(".py"):
                        yield os.path.join(root, f)
        elif p.endswith(".py"):
            yield p


def ast_check(path, src, tree=None):
    tree = ast.parse(src, path) if tree is None else tree
    issues, defined, seen = [], set(dir(builtins)), {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.name in seen:
                issues.append("%s:%d: 顶层重复定义 %r（首次在第 %d 行）" % (path, node.lineno, node.name, seen[node.name]))
            seen[node.name] = node.lineno
            defined.add(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for a in node.names:
                defined.add((a.asname or a.name).split(".")[0])
        elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            for t in ast.walk(node):
                if isinstance(t, ast.Name) and isinstance(t.ctx, ast.Store):
                    defined.add(t.id)
    has_star = any(isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names) for n in tree.body)
    local = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            local.add(n.id)
        elif isinstance(n, ast.arg):
            local.add(n.arg)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            local.add(n.name)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names:
                local.add((a.asname or a.name).split(".")[0])
    if not has_star:
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
                nm = n.func.id
                if nm not in defined and nm not in local:
                    issues.append("%s:%d: 调用了未定义的 %r" % (path, n.lineno, nm))
    return issues


# ---------------------------------------------------------------- siblings
def _top_level_names(tree):
    """模块顶层真正定义的名字：函数 / 类 / 顶层赋值 / import 别名（if / try 里的也算）。"""
    names, stack = set(), list(tree.body)
    while stack:
        n = stack.pop()
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(n.name)
        elif isinstance(n, ast.Assign):
            for t in ast.walk(n):
                if isinstance(t, ast.Name) and isinstance(t.ctx, ast.Store):
                    names.add(t.id)
        elif isinstance(n, ast.AnnAssign):
            if isinstance(n.target, ast.Name):
                names.add(n.target.id)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names:
                if a.name != "*":
                    names.add((a.asname or a.name).split(".")[0])
        elif isinstance(n, (ast.If, ast.Try, ast.With)):
            stack.extend(n.body)
            stack.extend(getattr(n, "orelse", []))
            stack.extend(getattr(n, "finalbody", []))
            stack.extend(getattr(n, "handlers", []))
    return names


def _sibling_file(here, module):
    """同目录下这个模块的文件，没有则 None（没有就不查）。"""
    p = os.path.join(here, module + ".py")
    if os.path.isfile(p):
        return p
    pkg = os.path.join(here, module, "__init__.py")
    return pkg if os.path.isfile(pkg) else None


_IMPORT_GUARDS = ("ImportError", "ModuleNotFoundError", "Exception")


def _has_module_getattr(tree):
    """顶层定义了 ``__getattr__``（PEP 562）——任何名字都可能被接走，名字集合不可判定。"""
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == "__getattr__":
            return True
    return False


def _literal_all(tree):
    """顶层 ``__all__``：返回 (是否声明, 字面量列表 或 None(不可判定))。"""
    for n in tree.body:
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__"
                                             for t in n.targets):
            if not isinstance(n.value, (ast.List, ast.Tuple)):
                return (True, None)
            return (True, [e.value for e in n.value.elts
                           if isinstance(e, ast.Constant) and isinstance(e.value, str)])
    return (False, None)


def _module_info(path, cache, stack=frozenset()):
    """这个模块能被 ``from <mod> import 名字`` 解到的名字集合。

    返回 ``(names, all_list)``；``names is None`` 表示**不可判定**，调用方跳过不报：
    PEP 562 的 ``__getattr__``、非字面量的 ``__all__``、把非同目录模块 ``import *`` 进来、
    或星号转出口互指成环。
    """
    if path in cache:
        return cache[path]
    if path in stack:                       # 星号转出口互相引用：不可判定
        return (None, None)
    try:
        tree = ast.parse(open(path, encoding="utf-8").read(), path)
    except (SyntaxError, OSError):
        return (None, None)
    if _has_module_getattr(tree):
        return (None, None)
    has_all, all_list = _literal_all(tree)
    if has_all and all_list is None:        # __all__ 不是字面量
        return (None, None)
    names = _top_level_names(tree)
    here = os.path.dirname(os.path.abspath(path))
    for node in tree.body:
        if not isinstance(node, ast.ImportFrom) or node.level or not node.module:
            continue
        if not any(a.name == "*" for a in node.names):
            continue
        sib = _sibling_file(here, node.module.split(".")[0])
        if sib is None:                     # 不知道 * 带进来什么
            return (None, None)
        sub, sub_all = _module_info(sib, cache, stack | {path})
        if sub is None:
            return (None, None)
        # 星号展开：对方有 __all__ 就按 __all__，没有就取不以下划线开头的顶层名
        names |= set(sub_all) if sub_all is not None else {n for n in sub if not n.startswith("_")}
    cache[path] = (names, all_list)
    return cache[path]


def _handler_is_import_guard(handler):
    """这个 except 分支是不是「我知道它可能不在」那一种。"""
    if handler.type is None:                # 裸 except
        return True
    kinds = handler.type.elts if isinstance(handler.type, ast.Tuple) else [handler.type]
    return any(isinstance(k, ast.Name) and k.id in _IMPORT_GUARDS for k in kinds)


def _iter_imports(node, guarded=False):
    """产 ``(ImportFrom, guarded)``；guarded = 位于「捕获 ImportError 的 try 体」里。

    只有 try 的 ``body`` 算：那里抛 ImportError 会被接住，说明作者明知它可能不在。
    ``try … except ValueError`` 包着的照样要查。
    """
    if isinstance(node, ast.ImportFrom):
        yield node, guarded
    try_kinds = (ast.Try, ast.TryStar) if hasattr(ast, "TryStar") else (ast.Try,)
    if isinstance(node, try_kinds):
        inner = guarded or any(_handler_is_import_guard(h) for h in node.handlers)
        for ch in node.body:
            yield from _iter_imports(ch, inner)
        for ch in list(node.orelse) + list(node.finalbody):
            yield from _iter_imports(ch, guarded)
        for h in node.handlers:
            for ch in h.body:
                yield from _iter_imports(ch, guarded)
        return
    for ch in ast.iter_child_nodes(node):
        yield from _iter_imports(ch, guarded)


def sibling_check(path, tree, cache):
    """同目录模块的 import 与 __all__ 核对。

    只查 `from <同目录模块> import 名字`（函数体内的也算）与本模块的 `__all__`。
    标准库 / 第三方 / bpy 不在目录里，不查——强查只会误报。

    下面几种写法一律放行（名字集合不可判定，不是错）：
    ``from <同目录模块> import *`` 的星号转出口（递归展开，环则放行）、
    PEP 562 的顶层 ``__getattr__``、
    外层 ``try`` 捕获 ImportError / ModuleNotFoundError / Exception / 裸 except 的可选导入。
    ``try … except ValueError`` 包着的照样要查。
    """
    issues = []
    here = os.path.dirname(os.path.abspath(path))
    for node, guarded in _iter_imports(tree):        # 函数体里的也算
        if guarded or node.level or not node.module:
            continue
        mod = node.module.split(".")[0]
        sib = _sibling_file(here, mod)
        if sib is None:
            continue
        names, _ = _module_info(sib, cache)
        if names is None:
            continue
        for a in node.names:
            if a.name == "*" or a.name in names:
                continue
            issues.append("%s:%d: 从同目录模块 %r 导入的 %r 在 %s 顶层没有定义"
                          % (path, node.lineno, mod, a.name, os.path.basename(sib)))
    own = _top_level_names(tree)
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if not any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
            continue
        if not isinstance(node.value, (ast.List, ast.Tuple)):
            continue                                   # 计算出来的 __all__ 不查
        for elt in node.value.elts:
            if isinstance(elt, ast.Constant) and isinstance(elt.value, str) and elt.value not in own:
                issues.append("%s: __all__ 列了 %r，但本模块顶层没有定义它" % (path, elt.value))
    return issues

def check_targets(targets, use_pyflakes=True):
    """跑全部检查，返回 (issues, mode)。main 与 --selftest 共用同一份逻辑。

    ``use_pyflakes=False`` 强制走 AST 后备路径 —— 自检用它证明「没装 pyflakes 时
    第 4 项同样会查」。
    """
    issues, cache = [], {}
    for f in targets:
        try:
            src = open(f, encoding="utf-8").read()
        except OSError as e:
            issues.append("%s: 读不了（%s）" % (f, e))
            continue
        try:
            compile(src, f, "exec")
        except SyntaxError as e:
            issues.append("%s:%s: 语法错误 %s" % (f, e.lineno, e.msg))
            continue
        tree = ast.parse(src, f)
        issues += [i for i in ast_check(f, src, tree) if "重复定义" in i]
        issues += sibling_check(f, tree, cache)
    mode, notes = "ast", []
    if use_pyflakes:
        r = subprocess.run([sys.executable, "-m", "pyflakes", *targets], capture_output=True, text=True)
        if "No module named pyflakes" not in r.stderr:
            mode = "pyflakes"
            for ln in r.stdout.splitlines():
                # 只认「undefined name 'x'」；pyflakes 还会说
                # 'from x import *' used; unable to detect undefined names —— 那是提示，不是错
                if "undefined name '" in ln:
                    issues.append(ln)
                elif "unable to detect undefined names" in ln:
                    notes.append(ln)
    if mode == "ast":
        for f in targets:
            try:
                issues += [i for i in ast_check(f, open(f, encoding="utf-8").read()) if "未定义" in i]
            except (SyntaxError, OSError):
                pass
    return issues, mode, notes


def selftest():
    """自检：临时目录里造一组小模块，确认新判据抓得住断引用、又不误伤合法写法。

    两类场景都在里面：该报的（__all__ 幽灵名、函数体内断链、只捕 ValueError 的 try）
    与不该报的（干净模块、星号转出口、__getattr__、可选导入、普通转出口）。
    """
    import shutil
    import tempfile
    ok, bad = 0, []

    def check(name, cond, detail=""):
        nonlocal ok
        if cond:
            ok += 1
            print("  ok   %s %s" % (name, detail))
        else:
            bad.append(name)
            print("  FAIL %s %s" % (name, detail))

    d = tempfile.mkdtemp(prefix="cold_check_")
    try:
        open(os.path.join(d, "sib_good.py"), "w", encoding="utf-8").write(
            "def a():\n    return 1\n\n\ndef b():\n    return 2\n\n\n__all__ = ['a', 'b']\n")
        open(os.path.join(d, "bad_all.py"), "w", encoding="utf-8").write(
            "def a():\n    return 1\n\n\n__all__ = ['a', 'ghost']\n")
        open(os.path.join(d, "bad_import.py"), "w", encoding="utf-8").write(
            "def f():\n    from sib_good import a, nope\n    return a()\n")
        # A 星号转出口：star 把 base 的 real 带出来，user_star 从 star 取它
        open(os.path.join(d, "base.py"), "w", encoding="utf-8").write("real = 1\n")
        open(os.path.join(d, "star.py"), "w", encoding="utf-8").write("from base import *\n")
        open(os.path.join(d, "user_star.py"), "w", encoding="utf-8").write(
            "def f():\n    from star import real\n    return real\n")
        # B PEP 562：模块级 __getattr__ 什么名字都能接
        open(os.path.join(d, "lazy.py"), "w", encoding="utf-8").write(
            "def __getattr__(name):\n    return None\n")
        open(os.path.join(d, "user_lazy.py"), "w", encoding="utf-8").write("from lazy import dyn\n")
        # C 可选导入：捕 ImportError 的 try 里，明知它可能不在
        open(os.path.join(d, "opt.py"), "w", encoding="utf-8").write(
            "try:\n    from base import newer\nexcept ImportError:\n    newer = None\n")
        # C' 只捕 ValueError：没有兜住 ImportError，照样要查
        open(os.path.join(d, "opt_bad.py"), "w", encoding="utf-8").write(
            "try:\n    from base import newer2\nexcept ValueError:\n    newer2 = None\n")
        # E 普通转出口
        open(os.path.join(d, "reexp.py"), "w", encoding="utf-8").write("from base import real\n")
        open(os.path.join(d, "user_reexp.py"), "w", encoding="utf-8").write("from reexp import real\n")
        paths = [os.path.join(d, n) for n in (
            "sib_good.py", "bad_all.py", "bad_import.py", "base.py", "star.py",
            "user_star.py", "lazy.py", "user_lazy.py", "opt.py", "opt_bad.py",
            "reexp.py", "user_reexp.py")]
        for label, use in (("pyflakes 优先", True), ("强制 AST 后备", False)):
            issues, mode, notes = check_targets(paths, use_pyflakes=use)

            def issues_of(name):      # 按「报告的文件」筛，不按消息里提到的文件名筛
                p = os.path.join(d, name)
                return [i for i in issues if i.startswith(p)]

            clean = issues_of("sib_good.py")
            bad_all = issues_of("bad_all.py")
            bad_imp = issues_of("bad_import.py")
            check(label + "：干净模块通过", not clean, str(clean[:1]))
            check(label + "：__all__ 里的幽灵名被拦", any("ghost" in i for i in bad_all), str(bad_all[:1]))
            check(label + "：函数体内的 import 断链被拦", any("nope" in i for i in bad_imp), str(bad_imp[:1]))
            check(label + "：A 星号转出口不报", not issues_of("user_star.py"), str(issues_of("user_star.py")[:1]))
            check(label + "：B __getattr__ 不报", not issues_of("user_lazy.py"), str(issues_of("user_lazy.py")[:1]))
            check(label + "：C 可选导入（捕 ImportError）不报", not issues_of("opt.py"), str(issues_of("opt.py")[:1]))
            check(label + "：C' 只捕 ValueError 仍报", any("newer2" in i for i in issues_of("opt_bad.py")),
                  str(issues_of("opt_bad.py")[:1]))
            check(label + "：E 普通转出口不报", not issues_of("reexp.py") and not issues_of("user_reexp.py"),
                  str(issues_of("user_reexp.py")[:1]))
            if mode == "pyflakes":
                check(label + "：pyflakes 的 star 提示只算注意、不算 fail",
                      any("unable to detect undefined names" in n for n in notes) and not issues_of("star.py"),
                      str(notes[:1]))
            print("  (mode=%s, notes=%d)" % (mode, len(notes)))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    print("[self-test] cold_check: %d/%d pass" % (ok, ok + len(bad)))
    return ok, len(bad)


def main(argv):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    targets = list(files(argv or ["."]))
    issues, mode, notes = check_targets(targets)
    print("COLD_CHECK", "pass" if not issues else "fail", "(%d files, %s)" % (len(targets), mode))
    for i in issues:
        print("  " + i)
    for n in notes:                                  # star 导入的提示，不计入 fail
        print("  [注意] " + n)
    print("下一步：重开 Blender，完整构建一次，才算验证。")
    return 1 if issues else 0


if __name__ == "__main__":
    try:                                     # --selftest 分支不走 main()，这里也得设一次
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if "--selftest" in sys.argv:
        p, f = selftest()
        sys.exit(0 if f == 0 else 1)
    sys.exit(main(sys.argv[1:]))
