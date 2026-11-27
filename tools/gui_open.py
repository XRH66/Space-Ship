"""把验收通过的版本送进 GUI Blender 显示（只显示，不在 GUI 里建模）。

用法：python tools/gui_open.py build/samples/mid08_v9.blend
流程：
  1. ping 9876（10 s 超时）——不通就退出，按 AGENTS.md「重启」节处理，本脚本不强杀
  2. GUI 当前场景另存一份 build/gui/before_<时间>.blend（copy=True，不改 GUI 当前文件名）
  3. 把样件复制成 build/gui/view_<名>.blend 再打开——GUI 里任何保存只会写到副本，不会覆盖 build/samples/ 的原件
  4. 等 addon 重新上线，回读文件名与对象数，打印一行 DSH_RESULT
"""
import json, os, shutil, socket, sys, time

HOST, PORT = "127.0.0.1", 9876
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def call(cmd, params=None, timeout=10.0):
    s = socket.create_connection((HOST, PORT), timeout=timeout)
    s.settimeout(timeout)
    try:
        s.sendall(json.dumps({"type": cmd, "params": params or {}}).encode("utf-8"))
        buf = b""
        while True:
            chunk = s.recv(65536)
            if not chunk:
                break
            buf += chunk
            try:
                return json.loads(buf.decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue
        return json.loads(buf.decode("utf-8"))
    finally:
        s.close()


def code(src, timeout=10.0):
    r = call("execute_code", {"code": src}, timeout)
    if r.get("status") != "success":
        raise RuntimeError(r)
    return r["result"]["result"]


def main():
    src = os.path.abspath(sys.argv[1])
    if not os.path.isfile(src):
        sys.exit("no such file: " + src)
    out = {"source": src}
    t0 = time.time()
    try:
        call("ping")
    except Exception as e:
        print("DSH_RESULT " + json.dumps({"ok": False, "stage": "ping", "error": str(e)}))
        sys.exit(1)

    gui_dir = os.path.join(ROOT, "build", "gui")
    os.makedirs(gui_dir, exist_ok=True)
    stamp = time.strftime("%Y%m%d%H%M")
    before = os.path.join(gui_dir, "before_%s.blend" % stamp).replace("\\", "/")
    code("import bpy\nbpy.ops.wm.save_as_mainfile(filepath=%r, copy=True)\nprint('saved')" % before)
    out["gui_backup"] = before

    view = os.path.join(gui_dir, "view_" + os.path.basename(src)).replace("\\", "/")
    shutil.copy2(src, view)
    out["opened"] = view
    # 在主线程定时器里打开：避免在命令回调中途替换整个 bpy.data
    code("import bpy\n"
         "def _go():\n"
         "    bpy.ops.wm.open_mainfile(filepath=%r)\n"
         "    return None\n"
         "bpy.app.timers.register(_go, first_interval=0.3)\nprint('scheduled')" % view)

    info = None
    for _ in range(40):  # 最多 ~40 s 等 addon 在新文件里重新上线
        time.sleep(1.0)
        try:
            r = code("import bpy, json\n"
                     "print(json.dumps({'file': bpy.data.filepath, 'objects': len(bpy.data.objects),"
                     " 'meshes': sum(1 for o in bpy.data.objects if o.type=='MESH')}))", timeout=5.0)
            info = json.loads(r.strip().splitlines()[-1])
            if os.path.normcase(os.path.abspath(info["file"])) == os.path.normcase(os.path.abspath(view)):
                break
        except Exception:
            continue
    # 3D 视口全部显示（找到 VIEW_3D 区域后带上下文执行 view_all）
    try:
        code("import bpy\n"
             "for w in bpy.context.window_manager.windows:\n"
             "    for a in w.screen.areas:\n"
             "        if a.type == 'VIEW_3D':\n"
             "            r = next(x for x in a.regions if x.type == 'WINDOW')\n"
             "            with bpy.context.temp_override(window=w, area=a, region=r):\n"
             "                bpy.ops.view3d.view_all(center=False)\n"
             "            a.spaces.active.shading.type = 'SOLID'\n"
             "print('framed')", timeout=5.0)
        out["framed"] = True
    except Exception as e:
        out["framed"] = "failed: %s" % e
    out.update(info or {})
    out["ok"] = bool(info) and os.path.normcase(os.path.abspath(info.get("file", ""))) == os.path.normcase(os.path.abspath(view))
    out["seconds"] = round(time.time() - t0, 1)
    print("DSH_RESULT " + json.dumps(out, ensure_ascii=False))
    sys.exit(0 if out["ok"] else 2)


if __name__ == "__main__":
    main()
