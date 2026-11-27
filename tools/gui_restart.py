# -*- coding: utf-8 -*-
"""
tools/gui_restart.py —— 安全重启 GUI Blender 并重连 9876 桥接插件（遵循 AGENTS.md）

用法：
  python tools/gui_restart.py [目标样件.blend，默认 build/samples/ship_assembly_v1.blend]

流程：
  1. 确认无 build/render.lock 活跃渲染任务
  2. 若 9876 仍通：先 copy=True 备份 GUI 当前场景到 build/gui/before_restart_<时间>.blend
  3. 优雅调用 bpy.ops.wm.quit_blender()，等全部 blender.exe 退出；若卡死超 12s（且无进行中任务），按 AGENTS.md 已知故障模式兜底结束残留进程
  4. 复制目标样件到 build/gui/view_<名>.blend，以原桥接启动脚本拉起 GUI Blender 4.5.12
  5. 轮询等待 9876 上线，复验对象数、全显视口，打印 DSH_RESULT
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import time

HOST, PORT = "127.0.0.1", 9876
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLENDER = r"X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe"
BOOT = r"C:\Users\13179\AppData\Local\dsh-blender-rt\dsh_headless_mwxu0ees.py"


def call(cmd, params=None, timeout=8.0):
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


def exec_code(src, timeout=8.0):
    r = call("execute_code", {"code": src}, timeout)
    if r.get("status") != "success":
        raise RuntimeError(r)
    return r["result"]["result"]


def blender_pids():
    out = subprocess.check_output(
        ["powershell", "-NoProfile", "-Command",
         "(Get-Process blender -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id) -join ','"],
        text=True,
    ).strip()
    return [int(x) for x in out.split(",") if x.strip().isdigit()]


def main():
    t0 = time.time()
    src = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(
        ROOT, "build", "samples", "ship_assembly_v1.blend"
    )
    if not os.path.isfile(src):
        print("DSH_RESULT " + json.dumps({"ok": False, "error": "missing source blend: " + src}))
        sys.exit(1)

    lock_path = os.path.join(ROOT, "build", "render.lock")
    if os.path.exists(lock_path):
        print("DSH_RESULT " + json.dumps({"ok": False, "error": "render.lock active, deferring restart"}))
        sys.exit(2)

    gui_dir = os.path.join(ROOT, "build", "gui")
    os.makedirs(gui_dir, exist_ok=True)
    stamp = time.strftime("%Y%m%d%H%M")
    bak = os.path.join(gui_dir, f"before_restart_{stamp}.blend").replace("\\", "/")

    # 1. Backup current GUI scene if addon responds
    backup_ok = False
    backup_note = ""
    try:
        r = exec_code(
            f"import bpy\nbpy.ops.wm.save_as_mainfile(filepath={bak!r}, copy=True)\n"
            f"print('BAK_OK', len(bpy.data.objects))",
            timeout=8.0,
        )
        backup_ok = True
        backup_note = r.strip()
    except Exception as e:
        backup_note = f"skip ({e})"

    # 2. Graceful quit via bpy.ops.wm.quit_blender()
    quit_method = "none"
    old_pids = blender_pids()
    if old_pids:
        try:
            exec_code(
                "import bpy\n"
                "def _q():\n"
                "    bpy.ops.wm.quit_blender()\n"
                "    return None\n"
                "bpy.app.timers.register(_q, first_interval=0.15)\n"
                "print('QUIT_SCHEDULED')",
                timeout=6.0,
            )
            quit_method = "graceful_quit_blender"
        except Exception:
            quit_method = "addon_unresponsive"

        exited = False
        for _ in range(12):
            time.sleep(1.0)
            if not blender_pids():
                exited = True
                break
        if not exited:
            # 优雅关闭未退（卡死 / 残留子进程），此时已确认无渲染任务，按 AGENTS.md 兜底结束
            quit_method += "+force_stop"
            subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "Get-Process blender -ErrorAction SilentlyContinue | Stop-Process -Force"],
                check=False,
            )
            for _ in range(10):
                time.sleep(0.5)
                if not blender_pids():
                    exited = True
                    break
        if not exited:
            print("DSH_RESULT " + json.dumps({"ok": False, "error": "failed to terminate blender", "pids": blender_pids()}))
            sys.exit(3)

    # 3. Copy verified source blend to GUI view copy and relaunch via 9877 bridge backend (visible user desktop!)
    view = os.path.join(gui_dir, "view_" + os.path.basename(src))
    shutil.copy2(src, view)

    t_launch = time.time()
    import urllib.request
    req = urllib.request.Request(
        "http://127.0.0.1:9877/launch",
        data=json.dumps({"file": view}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        launch_resp = json.loads(resp.read().decode("utf-8"))

    # 4. Wait for port 9876 addon to come back online and verify object count
    info = None
    ping_ms = None
    for _ in range(50):
        time.sleep(0.5)
        try:
            tp = time.time()
            r = exec_code(
                "import bpy, json\n"
                "print(json.dumps({'file': bpy.data.filepath, 'objects': len(bpy.data.objects), "
                "'meshes': sum(1 for o in bpy.data.objects if o.type=='MESH')}))",
                timeout=4.0,
            )
            ping_ms = round((time.time() - tp) * 1000.0, 1)
            info = json.loads(r.strip().splitlines()[-1])
            if info.get("objects", 0) > 0:
                break
        except Exception:
            continue

    # 5. Frame viewport in SOLID mode
    framed = False
    if info:
        try:
            exec_code(
                "import bpy\n"
                "for w in bpy.context.window_manager.windows:\n"
                "    for a in w.screen.areas:\n"
                "        if a.type == 'VIEW_3D':\n"
                "            r = next(x for x in a.regions if x.type == 'WINDOW')\n"
                "            with bpy.context.temp_override(window=w, area=a, region=r):\n"
                "                bpy.ops.view3d.view_all(center=False)\n"
                "            a.spaces.active.shading.type = 'SOLID'\n"
                "print('FRAMED')",
                timeout=5.0,
            )
            framed = True
        except Exception:
            framed = False

    res = {
        "ok": bool(info and info.get("objects", 0) > 0),
        "old_pids": old_pids,
        "new_pids": blender_pids(),
        "quit_method": quit_method,
        "backup_ok": backup_ok,
        "backup": bak if backup_ok else None,
        "backup_note": backup_note,
        "opened": view,
        "launch_s": round(time.time() - t_launch, 1),
        "total_s": round(time.time() - t0, 1),
        "ping_ms": ping_ms,
        "framed": framed,
        "info": info,
    }
    print("DSH_RESULT " + json.dumps(res, ensure_ascii=False))
    sys.exit(0 if res["ok"] else 4)


if __name__ == "__main__":
    main()
