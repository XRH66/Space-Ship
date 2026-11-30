"""P01 / doc03 #1: 4.2.x 是否真的缺少 sm_120 CUDA kernel。
只读文件系统，不实例化 Blender 场景。"""
import json, os, glob, re

ROOTS = [
    "X:/Blender_Version/blender-4.2.9-windows-x64",
    "X:/Blender_Version/blender-4.5.12-windows-x64",
]
out = {}
for r in ROOTS:
    ks = sorted(glob.glob(os.path.join(r, "**", "kernel_sm_*.cubin.zst"), recursive=True))
    arch = []
    for k in ks:
        m = re.search(r"kernel_sm_(\d+)\.cubin", os.path.basename(k))
        if m:
            arch.append(int(m.group(1)))
    out[os.path.basename(r)] = {"kernel_count": len(ks), "arch": sorted(arch), "has_sm_120": 120 in arch}
print("PROBE_JSON " + json.dumps({"id": "P01", "result": out}, ensure_ascii=False))
