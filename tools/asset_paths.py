# -*- coding: utf-8 -*-
"""tools/asset_paths.py —— 资产路径解析与写入护栏（只用标准库，不 import bpy）。

相对路径一律按项目根目录（ROOT）解析，不按 cwd；'/' 与 '\\' 都接受。
归档后的快照落在同级 _archive/，由 resolve_asset 自动回落。
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def resolve_asset(rel_path, *, must_exist=True) -> str:
    """解析资产路径：先找 ROOT/rel，找不到再找 dirname(候选 1)/_archive/basename。

    绝对路径按原样使用（用于兼容命令行传入的绝对路径）；相对路径一律按 ROOT 解析。
    must_exist=True 且两处都不存在时抛 FileNotFoundError，信息里列出两处尝试路径；
    must_exist=False 时返回候选 1（不会抛异常）。
    """
    raw = os.fspath(rel_path).replace("\\", "/")
    if os.path.isabs(raw):
        cand1 = os.path.realpath(raw)
    else:
        cand1 = os.path.realpath(os.path.join(ROOT, *raw.split("/")))
    cand2 = os.path.join(os.path.dirname(cand1), "_archive", os.path.basename(cand1))
    for cand in (cand1, cand2):
        if os.path.isfile(cand):
            return cand
    if must_exist:
        raise FileNotFoundError(
            "资产不存在: %s\n  尝试 1: %s\n  尝试 2: %s" % (rel_path, cand1, cand2)
        )
    return cand1


def guard_output(path, *, allow_milestone=False) -> str:
    """写盘护栏：只允许写 ROOT 内；默认拒绝 build/epochs/ 与 build/export/。

    相对路径按 ROOT 解析，返回 realpath 规范化后的绝对路径（比较时用 normcase）。
    落在封版目录（build/epochs/、build/export/）且 allow_milestone 不为 True 时抛
    PermissionError；落在 ROOT 之外（含 ../ 与其它盘符的绝对路径）同样抛 PermissionError。
    """
    raw = os.fspath(path)
    if os.path.isabs(raw):
        full = raw
    else:
        full = os.path.join(ROOT, raw.replace("\\", "/"))
    real = os.path.normcase(os.path.realpath(full))
    root_real = os.path.normcase(os.path.realpath(ROOT))
    try:
        common = os.path.normcase(os.path.commonpath([real, root_real]))
    except ValueError:
        common = ""
    if common != root_real:
        raise PermissionError("拒绝写入项目根目录之外的路径: %s" % os.path.realpath(full))
    if not allow_milestone:
        for rel in ("build/epochs", "build/export"):
            guarded = os.path.normcase(os.path.realpath(os.path.join(ROOT, *rel.split("/"))))
            if real == guarded or real.startswith(guarded + os.sep):
                raise PermissionError("拒绝覆盖封版目录 %s 下的文件: %s" % (rel, os.path.realpath(full)))
    return os.path.realpath(full)
