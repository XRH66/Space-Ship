#!/usr/bin/env python3
"""通道契约门禁 [自检].

用途：贴图接入着色器之前，按「每通道中性值 + 容差」检查通道中位数，
不达标的文件不许进节点。契约只描述中性值与容差，具体阈值由项目按
自己的材质语言定（见 references/detail-maps.md）。

用法：
  python -B texture_gate.py --selftest
  python texture_gate.py --contract contract.json a.png b.png ...
  python texture_gate.py --neutral B=0 --tol B=2 --alpha-max 95 a.png

契约 JSON：
  {"channels": {"R": {"neutral": 128, "tol": 12},
                "G": {"neutral": 255, "tol": 4},
                "B": {"neutral": 0,   "tol": 2}},
   "alpha_max": 95}

退出码：0 = 全部通过；1 = 有失败；2 = 用法错误。
依赖：numpy；读图需要 Pillow。
"""

from __future__ import annotations

import argparse
import json
import os
import sys


def channel_stats(array):
    """返回每通道中位数与 0..255 取值。array 形状 (H, W) 或 (H, W, C)。"""
    import numpy as np

    a = np.asarray(array, dtype=np.float64)
    if a.ndim == 2:
        a = a[:, :, None]
    names = "RGBA"[: a.shape[2]]
    out = {}
    for i, name in enumerate(names):
        out[name] = float(np.median(a[:, :, i]))
    return out


def check(stats, contract):
    """按契约检查一组中位数；返回失败原因列表（空表示通过）。"""
    fails = []
    channels = (contract or {}).get("channels", {})
    for name, rule in channels.items():
        if name not in stats:
            fails.append(f"缺少通道 {name}")
            continue
        neutral = float(rule.get("neutral", 0))
        tol = float(rule.get("tol", 0))
        value = float(stats[name])
        if abs(value - neutral) > tol:
            fails.append(
                f"{name} 中位数 {value:.1f} 偏离中性值 {neutral:g} 超过容差 {tol:g}"
            )
    alpha_max = (contract or {}).get("alpha_max")
    if alpha_max is not None and "A" in stats:
        alpha = float(stats["A"])
        if alpha > float(alpha_max):
            fails.append(
                f"A 中位数 {alpha:.1f} 高于上限 {float(alpha_max):g}（不透明底会盖掉下层）"
            )
    return fails


def read_image(path):
    """读图成 RGBA 数组；没有 Pillow 时报错而不是静默返回。"""
    try:
        from PIL import Image
    except ImportError as exc:  # pragma: no cover - 环境问题
        raise SystemExit("需要 Pillow 才能读图：pip install pillow") from exc
    import numpy as np

    with Image.open(path) as im:
        return np.asarray(im.convert("RGBA"))


def audit_files(paths, contract):
    """对文件列表逐个检查；返回 [(path, stats, fails)]。"""
    results = []
    for path in paths:
        stats = channel_stats(read_image(path))
        results.append((path, stats, check(stats, contract)))
    return results


def _selftest():
    import numpy as np

    rng = np.random.default_rng(7)
    good = np.zeros((32, 32, 4), dtype=np.uint8)
    good[:, :, 0] = np.clip(128 + rng.integers(-4, 5, (32, 32)), 0, 255)
    good[:, :, 1] = 255
    good[:, :, 2] = 0
    good[:, :, 3] = 40
    bad_b = good.copy()
    bad_b[:, :, 2] = 128
    opaque = good.copy()
    opaque[:, :, 3] = 255
    grey = good[:, :, 0]  # 单通道图

    contract = {
        "channels": {
            "R": {"neutral": 128, "tol": 12},
            "G": {"neutral": 255, "tol": 4},
            "B": {"neutral": 0, "tol": 2},
        },
        "alpha_max": 95,
    }
    checks = [
        ("合格图通过", check(channel_stats(good), contract) == []),
        ("B 通道偏离被拒", any("B" in f for f in check(channel_stats(bad_b), contract))),
        ("不透明底被拒", any("A" in f for f in check(channel_stats(opaque), contract))),
        ("单通道图不崩", set(channel_stats(grey)) == {"R"}),
        ("缺少 G 被拒", any("缺少通道 G" in f for f in check(channel_stats(grey), contract))),
    ]
    failed = [name for name, ok in checks if not ok]
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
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
    ap = argparse.ArgumentParser(description="贴图通道契约门禁")
    ap.add_argument("--selftest", action="store_true", help="跑合成数据自检")
    ap.add_argument("--contract", help="契约 JSON 路径")
    ap.add_argument("--neutral", action="append", default=[], metavar="CH=VALUE",
                    help="直接给中性值，可重复，如 B=0")
    ap.add_argument("--tol", action="append", default=[], metavar="CH=VALUE",
                    help="直接给容差，可重复，如 B=2")
    ap.add_argument("--alpha-max", type=float, default=None)
    ap.add_argument("images", nargs="*")
    # 在 Blender 里 --python 之后没有 -- 时，sys.argv 会带上 Blender 自己的参数；
    # 用 parse_known_args 忽略它们，脚本才能同时用「python」和「blender --python」两种方式跑。
    args, _unknown = ap.parse_known_args(argv)

    if args.selftest:
        return _selftest()

    contract = {}
    if args.contract:
        with open(args.contract, "r", encoding="utf-8") as fh:
            contract = json.load(fh)
    if args.neutral or args.tol:
        chans = contract.setdefault("channels", {})
        for item in args.neutral:
            name, _, value = item.partition("=")
            chans.setdefault(name, {})["neutral"] = float(value)
        for item in args.tol:
            name, _, value = item.partition("=")
            chans.setdefault(name, {})["tol"] = float(value)
    if args.alpha_max is not None:
        contract["alpha_max"] = args.alpha_max

    if not args.images:
        ap.error("没有输入图；或用 --selftest")
    if not contract.get("channels"):
        ap.error("没有契约；用 --contract 或 --neutral/--tol")

    rc = 0
    for path, stats, fails in audit_files(args.images, contract):
        label = "PASS" if not fails else "FAIL"
        shown = " ".join(f"{k}={v:.1f}" for k, v in stats.items())
        print(f"{label} {os.path.basename(path)} {shown}")
        for reason in fails:
            print(f"  - {reason}")
            rc = 1
    return rc


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.exit(main())
