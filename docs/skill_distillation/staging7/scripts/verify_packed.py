#!/usr/bin/env python3
"""打包验真 [自检].

用途：交付前确认「单文件打开不依赖外部路径」——所有来自磁盘的贴图都已内嵌、
没有空图、没有外部 .blend 库引用。核心逻辑是纯 Python（可用合成数据自检），
在 Blender 里跑时用适配器采集真实数据。

用法：
  python -B verify_packed.py --selftest
  blender -b <file>.blend --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python verify_packed.py -- --check
  blender -b <file>.blend --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python verify_packed.py -- --check --json out.json

判据（与项目无关，阈值由调用方定）：
  - source == "FILE" 的图：必须 packed，且 size[0] > 0 且 size[1] > 0；
  - external_libraries == 0；
  - 报告「已打包但 filepath 仍是绝对路径」的数量（不影响打开，但不是零依赖）。

退出码：0 = 通过；1 = 有问题；2 = 用法错误。
"""

from __future__ import annotations

import argparse
import json
import sys


def is_absolute_path(path):
    """判断贴图路径是否绝对；以 // 开头的是相对路径写法，不算。"""
    p = str(path or "")
    if p.startswith("//"):
        return False
    return p.startswith("/") or (len(p) > 2 and p[1] == ":" and p[2] in "\\/")


def summarize(records, external_libraries=0):
    """按判据汇总；records 为 dict 列表。返回 (ok, report)。"""
    file_images = [r for r in records if r.get("source") == "FILE"]
    problems = []
    absolute_paths = 0
    for r in file_images:
        name = r.get("name", "<unnamed>")
        size = r.get("size") or (0, 0)
        if not r.get("packed"):
            problems.append(f"{name}: 未打包（source=FILE）")
        if not (size and size[0] > 0 and size[1] > 0):
            problems.append(f"{name}: 空图或尺寸为 0（size={list(size)}）")
        if r.get("packed") and is_absolute_path(r.get("filepath", "")):
            absolute_paths += 1
    if external_libraries:
        problems.append(f"存在外部库引用：{external_libraries} 个")
    report = {
        "file_images": len(file_images),
        "packed_ok": len([r for r in file_images if r.get("packed") and (r.get("size") or (0, 0))[0] > 0]),
        "empty_images": [r.get("name") for r in file_images if not (r.get("size") or (0, 0))[0]],
        "unpacked": [r.get("name") for r in file_images if not r.get("packed")],
        "external_libraries": external_libraries,
        "absolute_filepaths_after_pack": absolute_paths,
        "problems": problems,
        "ok": not problems,
    }
    return report["ok"], report


def collect_from_bpy():
    """在 Blender 内采集；不在 Blender 里时抛 RuntimeError。"""
    try:
        import bpy  # noqa: F401
    except ImportError as exc:  # pragma: no cover - 只在 Blender 内
        raise RuntimeError("collect_from_bpy 只能在 Blender 内调用") from exc
    records = []
    for img in bpy.data.images:
        records.append({
            "name": img.name,
            "source": img.source,
            "packed": bool(img.packed_file),
            "size": tuple(img.size),
            "filepath": img.filepath,
        })
    return records, len(bpy.data.libraries)


def _selftest():
    good = [
        {"name": "a", "source": "FILE", "packed": True, "size": (4096, 2048), "filepath": "//tex/a.png"},
        {"name": "b", "source": "FILE", "packed": True, "size": (2048, 2048), "filepath": "C:/tex/b.png"},
        {"name": "gen", "source": "GENERATED", "packed": False, "size": (64, 64), "filepath": ""},
    ]
    ok, rep = summarize(good)
    checks = [
        ("全打包通过", ok is True),
        ("统计到 2 张磁盘图", rep["file_images"] == 2),
        ("绝对路径只计数不判失败", rep["absolute_filepaths_after_pack"] == 1),
        ("GENERATED 不计入", "gen" not in rep["empty_images"]),
    ]
    bad_unpacked = list(good)
    bad_unpacked[0] = dict(bad_unpacked[0], packed=False)
    ok2, rep2 = summarize(bad_unpacked)
    checks.append(("未打包被判失败", ok2 is False and "a" in rep2["unpacked"]))
    bad_empty = list(good)
    bad_empty[1] = dict(bad_empty[1], size=(0, 0))
    ok3, rep3 = summarize(bad_empty)
    checks.append(("空图被判失败", ok3 is False and "b" in rep3["empty_images"]))
    ok4, rep4 = summarize(good, external_libraries=2)
    checks.append(("外部库被判失败", ok4 is False and rep4["external_libraries"] == 2))
    failed = [n for n, passed in checks if not passed]
    for name, passed in checks:
        print(("PASS " if passed else "FAIL ") + name)
    print(f"SELFTEST {len(checks) - len(failed)}/{len(checks)}")
    return 0 if not failed else 1


def _script_args(argv):
    """取真正给脚本的参数：有 -- 时只取 -- 之后的，忽略宿主程序的参数。"""
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--" in argv:
        return argv[argv.index("--") + 1:]
    return argv


def main(argv=None):
    argv = _script_args(argv)
    ap = argparse.ArgumentParser(description="交付包打包验真")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", help="把结构化结果写到这个路径")
    # 同 texture_gate：容忍 Blender 自带的命令行参数。
    args, _unknown = ap.parse_known_args(argv)

    if args.selftest:
        return _selftest()
    if not args.check:
        ap.error("用 --selftest 或 --check")

    records, libs = collect_from_bpy()
    ok, report = summarize(records, libs)
    print(("PACK_OK " if ok else "PACK_FAIL ") + json.dumps(report, ensure_ascii=False))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(report, fh, ensure_ascii=False, indent=1)
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.exit(main())
