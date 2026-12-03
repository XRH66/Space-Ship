# -*- coding: utf-8 -*-
"""
gate：流程闸门（方法层，领域无关）。每步必须留下交付物，下一步开工前先过闸；不过就停，并列出缺什么。
只查"做没做、有没有依据、字段自洽"，查不了"做得对不对"——那靠自检（selfcheck）里的粗模对比和用户过目。

    python gate.py init <项目目录>              写模板：ident.json / selfcheck.json / measure.json / accept.json / material.json（已有不覆盖）
    python gate.py <步> <项目目录>              步 ∈ ident / selfcheck / measure / accept / material；退出码 0 = 过，1 = 不过
    python gate.py all <项目目录>               依次检查，停在第一个不过的
    python -B gate.py --selftest

各步交付物（项目目录下 gate/ 子目录）。字段语义见 references/levels.md §1c（字段表）。
  ident.json      参考清点（classification 五类、views 视图表，至少一个 primary）、歧义清单（ambiguities）、构件树：
                  根节点 id = "root"、role = "assembly"（整件本身）；其余节点 parent = 它坐在 / 装在哪个件上；
                  每个节点：角色（support 支承 / part 件 / mount 件上的安装件 / detail 小件）、数量、初定级、证据图（参考局部放大，不能是原图）；
                  出独立几何的 L0–L3 节点再答八问：接口、对称、重复、轮廓、高度、装配、面型、跟不跟所坐的面（conform + 枚举理由）、
                  两向截面（curve / polyline + 段数）、做法是否沿用旧案例；
                  detail 与 L4 节点写去向 route；support 写外形来源 profile_source（拟合方法 + 用哪些视图）与是否交付 deliver
  selfcheck.json  先重跑 ident（改了树就要重过）；每个出几何的 L0–L3 节点逐项写核查结论（含"件上的件""支承"）、发现、改动；
                  粗模（L0 / L1）同视角对比图（不能是参考原图）；冷读结论（可选）；用户过目结论（ok / 跳过：理由）
  measure.json    每个形状参数的值与来源（参考上的哪处读数）；阶段 1 量到的数字可以先写进来
  accept.json     先重查 selfcheck（含用户过目）；同视角对比图（不能是参考原图）、剪影 IoU 与及格线（及格线的理由，看结果前定；
                  多视图可写 ious 逐视图）、逐件对照（每个 mount 节点和有特征的件：模型特写 + 参考局部放大（两张不同）+ 结论，
                  结论以"像 / 不像 / 缺失"开头）、差异清单（每条 {node, what, class, back_to, status}；每个"不像 / 缺失"的件都要有一条；
                  status ∈ 已修 / 用户接受，"待改"不过闸）、三项审计全部 pass
  material.json   检查点 C 前（references/materials.md §1 的 ⓪–⑨）：问询单（每题带推荐答案）、每个材质槽一份 slots[]、
                  每个出细节的节点一份 details[]。查：字段齐、不是模板原文、痕迹有来源与走势场、参数有来源或标估计、
                  中 / 低置信语义有核对图、随机化绑定成因场或件名哈希、金属度与反照率在物理范围内（越界须写理由）。
                  没有 material.json 判不过；只做白模 / 剪影的项目写 "skipped": "用户原话 / 理由"。
跳步：只有用户明说才行，且要在对应交付物里写 "skipped": "用户原话 / 理由"。
[实测：由两个硬表面项目反推——识别时漏了"面型 / 跟形 / 绕轴截面"，审计全过但做成了软的柱状环；本闸门由此而来。
 之后又漏了"件上的件"（安装件被当成板的一段）和"支承体从参考拟合"（支承用直管 / 写死解剖比例）→ 加 role、profile_source、逐件对照。
 冷读审查（多视图参考）：模板原文 / 关键词能蒙过闸、证据可用原图、id 可重复成环、没有视图表 → 改为结构化校验]
"""
import os
import sys
import json
import math

ROLES = ("assembly", "support", "part", "mount", "detail")
SURFACES = ("curved", "hard", "mixed")
LEVELS = ("L0", "L1", "L2", "L3", "L4", "skip")
CONFORM_REASONS = ("thin", "soft", "small", "rigid")           # 跟形只允许 thin / soft / small；rigid = 自有截面
ROUTES = ("separate", "relief", "normal", "material", "asset")  # 独立网格 / 父件上的几何浮雕 / 法线 / 材质 / 外部资产
PROFILE_METHODS = ("silhouette_fit", "known_shape", "measured")  # 先验只当初值，不算外形来源
VIEW_USES = ("primary", "aux", "ignore")
CLASSES = ("主体", "插图", "标注", "干扰物", "存疑")
CHECKS = ("拆到底", "面型", "跟形", "两向截面", "惯性", "件上的件", "支承")
DIFF_CLASSES = ("遗漏", "识别", "族参数", "构造", "相机")       # 遗漏 = ident 有、模型没做；识别 = ident 本身错 / 缺
DIFF_STATUS = ("已修", "用户接受")
VERDICTS = ("像", "不像", "缺失")
AUDITS = ("eval_audit", "audit_objects", "audit_instances")
TRACE_SOURCES = ("ref", "mechanism", "invented")               # 参考上看到的 / 机制推出的 / 按规制自创（materials.md §1 ④）
FIELDS = ("manufacture", "slope", "flow", "motion", "convex", "heat", "top", "none")  # flow-fields.md §1 七行 + none（要写 field_why）
BOUND_TO = ("cause_field", "part_hash")                          # 随机化只许绑成因场或件名哈希，全局白噪不算
CONFIDENCE = ("高", "中", "低")
DETAIL_ROUTES = ("geometry", "normal", "material", "none")
METAL_ALBEDO_MIN = 0.40   # 金属度 1 时线性反照率最大通道下限：导体色板里常用金属最暗约 0.5（铁 0.53–0.57），
                          # 低于 0.40 多半是「深色表层盖在金属上」被误做成金属（mechanisms/_pbr_table.md、materials.md §1 ⑧）
DIELECTRIC_ALBEDO = (0.01, 0.95)  # 电介质线性反照率常见范围：炭黑约 0.02–0.04，新雪约 0.8–0.9
WEAK = {"—", "-", "/", "ok", "OK", "无", "是", "否", "对", "n/a", "N/A"}
FULL = ["interface", "symmetry", "repeat", "outline", "height", "assembly", "surface", "conform", "conform_reason", "conform_why",
        "section_along", "section_around", "inherited"]

NODE_T = dict(
    id="<节点 id；根节点必须是 root>", name="<名称>", parent="<坐在 / 装在哪个件上（节点 id）；根节点为 null>",
    role="<assembly（仅根）/ support 支承 / part 件 / mount 件上的安装件（安装座、凸台、带扣、成组的紧固件）/ detail 小件（刻线、小卷纹、缝线）>",
    count=1, level="<初定级 L0–L4 / skip；阶段 2 复核>", evidence=["<参考局部放大图路径（ref_trace.py crop），不能是参考原图>"],
    interface="<坐在谁上、朝哪（原点放这里）>", symmetry="<镜像 / n 次旋转 / 平移 / 无>", repeat="<出现几次、哪些参数在变>",
    outline="<能否少参数曲线写出>", height="<台地 / 拱起 / 自由面；有无倒扣>", assembly="<支承 / 贴合 / 搭接 / 净距 / 斜接；压着谁 / 被谁压>",
    surface="<curved | hard | mixed —— 渐变 = 曲面，成块 + 亮棱暗缝 = 硬表面；mixed 另写 surface_note>",
    conform=False, conform_reason="<thin | soft | small | rigid —— 跟不跟所坐的面（parent 的面）；跟形只能因为薄 / 软 / 小>",
    conform_why="<一句话依据>",
    section_along=dict(type="<curve | polyline>", segments=None, note="<沿主轴一刀>"),
    section_around=dict(type="<curve | polyline>", segments=None, note="<绕主轴一刀>"),
    inherited="<做法沿用自哪个旧案例？理由在此是否成立？无则写 none>",
    route="<仅 detail / L4：separate | relief | normal | material | asset>",
    profile_source=dict(method="<仅 support：silhouette_fit | known_shape | measured>", views=["<用哪些视图 id>"], note=""),
    deliver="<仅 support：true / false（如人的手臂只作支承不交付）>",
    skip_why="<仅 skip：为什么不做>")

TEMPLATES = {
    "ident.json": dict(
        object="", refs=[],
        anchor=dict(what="<主锚是什么量：一个资产只允许一个主锚（fitting.md §0b）>", value=None, unit="<mm | m | px>",
                    how="<怎么测：哪张视图、哪条线、什么方法>",
                    basis="<换算基准：px/mm 比与它的来源；或已知长度的出处>", error_budget=None, checks=[]),
        classification={k: ["<参考里哪样东西 / 哪块区域>"] for k in CLASSES},
        views=[dict(id="<v1>", ref="<refs 里的哪张>", region="<x0 y0 x1 y1 或 全图>", facing="<正视 / 转约 20° / 仰视；有无强透视>",
                    use="<primary | aux | ignore>", note="<与其他视图对不上的地方>")],
        ambiguities=["<检查点 A 要用户定的歧义；能用另一视图消掉的不算>"],
        nodes=[dict(id="root", name="<整件名称>", parent=None, role="assembly", count=1, level="<整件目标级>",
                    evidence=["<整件局部放大 / 子视图切图>"]), dict(NODE_T)]),
    "selfcheck.json": dict(nodes={"<节点 id>": dict(checked={k: "<结论>" for k in CHECKS}, found="", changed="")},
                           blockout_compare="<粗模同视角对比图路径>", cold_read="<可选：冷读（没参与本任务的读者）的结论>", user_review="pending"),
    "measure.json": {"<参数名>": dict(value=None, source="<参考上的哪处读数（图 / 像素坐标 / 比例）>")},
    "accept.json": dict(compare_image="", iou=None, iou_min=None, iou_min_note="<及格线的理由（看结果前定；口径见 fitting.md §0）>",
                        ious=[dict(view="<可选：多视图逐视图>", iou=None, iou_min=None)],
                        pieces=[dict(node="<节点 id>", closeup="<模型特写路径>", ref_crop="<参考同部位放大图路径>",
                                     verdict="<像 / 不像 / 缺失：差在哪>")],
                        differences=[{"node": "<节点 id>", "what": "<差在哪>", "class": "<遗漏 | 识别 | 族参数 | 构造 | 相机>",
                                      "back_to": "<回到哪步：§1 / §3 / §4 …>", "status": "<已修 | 用户接受>"}],
                        no_diff_basis="<差异清单为空时写依据>",
                        audits={k: "" for k in ("eval_audit", "audit_objects", "audit_instances")}),
    "material.json": dict(
        qa=[dict(q="<⓪ 问题：会改变做法的分岔，如服役状态 / 观看距离 / 会不会动 / 色彩管理>",
                 recommended="<推荐答案>", reason="<一句理由>", answer="<用户答复；未答写 pending>")],
        slots=[dict(
            slot="<材质槽名>",
            observe=dict(ref_traces=[dict(where="<参考上哪处>", form="<形态>", direction="<方向>", scale="<尺度>",
                                          cause="<候选成因>", evidence="<局部放大图路径>")],
                         no_ref_traces_basis="<参考上确实看不到痕迹时写依据；有痕迹则留空>",
                         samples=[dict(what="<固有色 / 高光形状 / 高光颜色 / 纹理尺度>", value="<读数>",
                                       method="<怎么量>", label="<实测 / 目测 / 推断>")]),
            semantics=dict(candidates=[dict(what="<候选语义>", confidence="<高 / 中 / 低>", basis="<依据>")],
                           check_image="<中 / 低置信时必填：标注在图上的核对图路径>"),
            history=["<底材>", "<制造工艺>", "<表面处理（几层）>", "<使用>", "<环境>"],
            traces=[dict(name="<痕迹>", source="<ref | mechanism | invented>",
                         card="<mechanism 必填：references/mechanisms/ 下的卡片文件名>",
                         ref_evidence="<ref 必填：参考局部放大图路径>", reason="<invented 必填：按什么规制自创>",
                         field="<manufacture | slope | flow | motion | convex | heat | top | none>",
                         field_why="<field = none 时必填>", channels=["<改哪些通道>"])],
            randomization=[dict(what="<什么在变>", range="<幅度 + 单位>", bound_to="<cause_field | part_hash>",
                                reason="<为什么是这个幅度>")],
            means=[dict(layer="<哪一层>", method="<纯色 / 噪波 / 程序结构纹理 / 贴图 / 几何 / 烘焙>", why="<理由>")],
            params=dict(metallic=None, albedo_linear=[None, None, None], blend_reason="", override_reason="",
                        items=[dict(name="<参数>", value=None, source="<来源；没有就写 estimate=true>", estimate=False)]),
            verify=dict(neutral_render="<中性灰棚单看材质的图>", compare="<与参考同机位对比图>",
                        field_view="<走势场单独显示图>"))],
        details=[dict(node="<节点 id>", semantics="<它是什么、为什么在这里>", kinds="<细节种类>",
                      density="<70 / 20 / 10 里属于哪一档>", route="<geometry | normal | material | none>",
                      distance="<观看距离>", reason="<为什么走这条路>")]),
}


def _load(d, name):
    p = os.path.join(d, "gate", name)
    if not os.path.exists(p):
        return None, ["缺少 gate/%s（先 python gate.py init）" % name]
    try:
        return json.load(open(p, encoding="utf-8")), []
    except ValueError as e:
        return None, ["gate/%s 不是合法 JSON：%s" % (name, e)]


def _num(v, lo=None, lo_open=False):
    """有限实数（NaN / inf 不算数），可选下界。bool 不算数字。"""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return False
    if not math.isfinite(v):
        return False
    if lo is None:
        return True
    return v > lo if lo_open else v >= lo


def _blank(v, tmpl=None):
    """空、等于模板原值、或仍是 <占位> 都算没填。"""
    if tmpl is not None and v == tmpl:
        return True
    if v is None:
        return True
    if isinstance(v, str):
        return not v.strip() or v.strip().startswith("<")
    if isinstance(v, (list, dict)):
        return not v or all(_blank(x) for x in (v.values() if isinstance(v, dict) else v))
    return False


def _exists(d, p):
    return isinstance(p, str) and os.path.exists(p if os.path.isabs(p) else os.path.join(d, p))


def _norm(d, p):
    return os.path.normcase(os.path.abspath(p if os.path.isabs(p) else os.path.join(d, p)))


def _digest(d, p):
    import hashlib
    try:
        return hashlib.md5(open(p if os.path.isabs(p) else os.path.join(d, p), "rb").read()).hexdigest()
    except OSError:
        return None


def _is_ref(d, p, refs):
    """路径相同，或内容与某张参考相同（换名拷贝也算原图）。"""
    if _norm(d, p) in {_norm(d, r) for r in refs}:
        return True
    h = _digest(d, p)
    return h is not None and h in {_digest(d, r) for r in refs}


def _posint(v):
    return isinstance(v, int) and not isinstance(v, bool) and v > 0


def _geo(n):
    """出独立几何、要答八问的节点。"""
    return n.get("id") != "root" and n.get("level") in ("L0", "L1", "L2", "L3") and not (
        n.get("role") == "detail" and n.get("route") in ("normal", "material", "asset"))


def check_ident(d):
    J, err = _load(d, "ident.json")
    if J is None:
        return err
    if J.get("skipped"):
        return []
    if _blank(J.get("object")):
        err.append("object 未填")
    refs = [r for r in (J.get("refs") or []) if isinstance(r, str)]
    if not refs or not all(_exists(d, r) for r in refs):
        err.append("refs 为空或文件不存在")
    # —— 锚点声明（全资产一个主锚；旧项目没有它从此过不了闸，补齐方式见 levels.md §1c）——
    AN = J.get("anchor")
    if not isinstance(AN, dict):
        err.append("anchor 缺失：ident.json 顶层要写主锚声明（what / value / unit / how / basis / error_budget）")
    else:
        for k in ("what", "unit", "how", "basis"):
            if _blank(AN.get(k)):
                err.append("anchor.%s 没填或还是模板占位" % k)
        v, eb = AN.get("value"), AN.get("error_budget")
        if not _num(v, 0.0, lo_open=True):           # 正数，且必须是有限数（NaN / inf 拦）
            err.append("anchor.value 须为有限正数（实测值，不是占位；NaN / Infinity 不算数）")
        if not _num(eb, 0.0):
            err.append("anchor.error_budget 须为有限非负数（NaN / Infinity 不算数）")
        CH = AN.get("checks")
        if not isinstance(CH, list):
            err.append("anchor.checks 须为列表（没有校核量就写 []）")
        else:
            for c in CH:
                if not isinstance(c, dict) or _blank(c.get("what")) or _blank(c.get("source")):
                    err.append("anchor.checks 每项要有 what / value / source（只校核主锚，不参与定尺寸）")
                    break
                if not _num(c.get("value")):
                    err.append("anchor.checks 的 value 要是有限数字（NaN / Infinity 不算数）")
                    break
    # —— 参考清点 ——
    C = J.get("classification")
    if not isinstance(C, dict) or set(C) - set(CLASSES) or _blank(C.get("主体")):
        err.append("classification 须按 %s 分，主体不能空（其余类没有写 []）" % " / ".join(CLASSES))
    else:
        for k, v in C.items():
            if v and _blank(v):
                err.append("classification.%s 还是模板占位（没有写 []）" % k)
    V = [v for v in (J.get("views") or []) if isinstance(v, dict) and not _blank(v.get("id"))]
    vids = {v["id"] for v in V}
    if len(vids) < len(V):
        err.append("视图 id 重复")
    if not V:
        err.append("views 视图表没填（一张参考里有几个视图就列几个；单视图也列一个）")
    for v in V:
        if v.get("use") not in VIEW_USES:
            err.append("视图 %s：use 须为 %s" % (v["id"], " / ".join(VIEW_USES)))
        if _blank(v.get("facing")) or _blank(v.get("region")):
            err.append("视图 %s：facing / region 未填" % v["id"])
        if v.get("ref") not in refs:
            err.append("视图 %s：ref 不在 refs 里" % v["id"])
    if V and not any(v.get("use") == "primary" for v in V):
        err.append("没有 primary 视图（选一个主对位视角）")
    A = J.get("ambiguities")
    if not isinstance(A, list) or not A or any(_blank(x) for x in A):
        err.append("ambiguities 歧义清单没填（没有写 [\"无\"]）")
    elif isinstance(C, dict) and C.get("存疑") and not _blank(C["存疑"]):
        real = [x for x in A if str(x).strip() not in ("无", "none")]
        if len(real) < len(C["存疑"]):
            err.append("classification.存疑 有 %d 项，歧义清单只有 %d 条——存疑的东西要逐条请用户定" % (len(C["存疑"]), len(real)))
    # —— 树结构 ——
    nodes = [n for n in (J.get("nodes") or []) if isinstance(n, dict)]
    if len(nodes) < 2:
        err.append("构件树只有 %d 个节点：没拆件" % len(nodes))
    ids = [n.get("id") for n in nodes]
    dup = sorted({str(i) for i in ids if ids.count(i) > 1})
    if dup:
        err.append("节点 id 重复：%s" % ", ".join(dup))
    byid = {n.get("id"): n for n in nodes}
    root = byid.get("root")
    if root is None or root.get("parent") is not None or root.get("role") != "assembly":
        err.append("根节点须为 id = \"root\"、parent = null、role = \"assembly\"（整件本身；支承体是它下面的 support 节点）")
    for n in nodes:
        i, seen = n.get("id"), set()
        while i is not None and i not in seen and i in byid:
            seen.add(i)
            i = byid[i].get("parent")
        if i is not None and i in seen:
            err.append("节点 %s：父链成环" % n.get("id"))
    parents = {n.get("parent") for n in nodes}
    for n in nodes:
        tag = "节点 %s" % n.get("id")
        role, lvl = n.get("role"), n.get("level")
        if n.get("id") != "root" and n.get("parent") not in byid:
            err.append("%s：父节点 %s 不在树里" % (tag, n.get("parent")))
        if role not in ROLES or (role == "assembly") != (n.get("id") == "root"):
            err.append("%s：role 须为 %s（assembly 只给根）" % (tag, " / ".join(ROLES[1:])))
        if lvl not in LEVELS:
            err.append("%s：level 须为 %s" % (tag, " / ".join(LEVELS)))
        if not _posint(n.get("count")):
            err.append("%s：count 须为正整数" % tag)
        if _blank(n.get("name")):
            err.append("%s：name 未填" % tag)
        ev = n.get("evidence") or []
        if n.get("id") not in parents:
            if _blank(ev) or not all(_exists(d, e) for e in ev):
                err.append("%s：叶节点没有证据图或文件不存在" % tag)
            elif any(_is_ref(d, e, refs) for e in ev):
                err.append("%s：证据图是参考原图——切局部放大（ref_trace.py crop），描述要在图上对得上" % tag)
        if role == "mount" and n.get("parent") in (None, "root"):
            err.append("%s：安装件要挂在它坐的那个件下面" % tag)
        if role == "support":
            ps = n.get("profile_source")
            if not isinstance(ps, dict) or ps.get("method") not in PROFILE_METHODS:
                err.append("%s：支承外形来源 profile_source.method 须为 %s（先验只当初值，不算来源）" % (tag, " / ".join(PROFILE_METHODS)))
            elif ps["method"] == "silhouette_fit" and (not ps.get("views") or not set(ps["views"]) <= vids):
                err.append("%s：剪影拟合要写用哪些视图（views 里的 id）" % tag)
            if not isinstance(n.get("deliver"), bool):
                err.append("%s：deliver 须为 true / false（支承交不交付）" % tag)
        if lvl == "skip":
            if _blank(n.get("skip_why")):
                err.append("%s：skip 要写 skip_why" % tag)
            continue
        if (role == "detail" or lvl == "L4") and n.get("route") not in ROUTES:
            err.append("%s：detail / L4 要写去向 route ∈ %s" % (tag, " / ".join(ROUTES)))
        if not _geo(n):
            continue                                       # 根、L4、不出几何的 detail 不答八问
        for f in FULL:
            if f not in n or (f != "conform" and _blank(n[f], NODE_T.get(f))):
                err.append("%s：%s 未填" % (tag, f))
        if n.get("surface") not in SURFACES:
            err.append("%s：surface 须为 %s" % (tag, " / ".join(SURFACES)))
        if n.get("surface") == "mixed" and _blank(n.get("surface_note")):
            err.append("%s：mixed 要写 surface_note（哪部分硬、哪部分曲；哪一向是折线）" % tag)
        if not isinstance(n.get("conform"), bool):
            err.append("%s：conform 须为 true / false" % tag)
        cr = n.get("conform_reason")
        if cr not in CONFORM_REASONS:
            err.append("%s：conform_reason 须为 %s" % (tag, " / ".join(CONFORM_REASONS)))
        elif n.get("conform") is True and cr == "rigid":
            err.append("%s：刚性件跟所坐的面——刚性件应有自己的截面" % tag)
        elif n.get("conform") is True and n.get("surface") == "hard" and cr not in ("thin", "soft"):
            err.append("%s：硬表面件跟形只能因为薄 / 软" % tag)
        for k in ("section_along", "section_around"):
            s = n.get(k) or {}
            if s.get("type") not in ("curve", "polyline"):
                err.append("%s：%s.type 须为 curve / polyline" % (tag, k))
            elif s["type"] == "polyline" and not _posint(s.get("segments")):
                err.append("%s：%s 是折线但段数不是正整数" % (tag, k))
        if n.get("surface") == "hard" and all((n.get(k) or {}).get("type") == "curve" for k in ("section_along", "section_around")):
            err.append("%s：标了硬表面，两个方向截面却都是曲线——要么面型判错，要么截面没设计" % tag)
    return err


def check_selfcheck(d):
    J, err = _load(d, "selfcheck.json")
    if J is None:
        return err
    if J.get("skipped"):
        return []
    I, e2 = _load(d, "ident.json")
    if I is None:
        return err + e2
    ei = check_ident(d)
    if ei:
        err.append("ident 现在不过闸（自检改了树要重跑 gate.py ident）：%s" % "；".join(ei[:3]))
    nodes = J.get("nodes") or {}
    for n in I.get("nodes", []):
        if not _geo(n):
            continue
        c = nodes.get(n["id"])
        if not c:
            err.append("节点 %s 没自检" % n["id"])
            continue
        ck = c.get("checked")
        if not isinstance(ck, dict):
            err.append("节点 %s：checked 须为 {核查项: 结论}" % n["id"])
            continue
        for k in CHECKS:
            v = str(ck.get(k) or "").strip()
            if _blank(ck.get(k)) or v == k or v in WEAK or len(v) < 4:
                err.append("节点 %s：%s 没写结论（不适用也写\"不适用：理由\"）" % (n["id"], k))
        if _blank(c.get("found")):
            err.append("节点 %s：found 未填（没发现问题也写\"无\"及依据）" % n["id"])
    bc = J.get("blockout_compare")
    if _blank(bc) or not _exists(d, bc):
        err.append("缺粗模同视角对比图（preview.py 不开 Blender 也能出）")
    elif _is_ref(d, bc, I.get("refs") or []):
        err.append("粗模对比图不能是参考原图")
    ur = str(J.get("user_review", ""))
    if not (ur == "ok" or ur.startswith("跳过")):
        err.append("用户还没过目（user_review = %s）" % ur)
    return err


def check_measure(d):
    J, err = _load(d, "measure.json")
    if J is None:
        return err
    if J.get("skipped"):
        return []
    real = {k: v for k, v in J.items() if not k.startswith("<")}
    if not real:
        err.append("measure.json 没有参数")
    for k, v in real.items():
        if not isinstance(v, dict) or v.get("value") is None or _blank(v.get("source")):
            err.append("参数 %s：缺值或来源" % k)
    return err


def check_accept(d):
    J, err = _load(d, "accept.json")
    if J is None:
        return err
    if J.get("skipped"):
        return []
    es = check_selfcheck(d)
    if es:
        err.append("selfcheck 现在不过闸（检查点 A 没过或改了树）：%s" % "；".join(es[:3]))
    I, _ = _load(d, "ident.json")
    refs = (I or {}).get("refs") or []
    ci = J.get("compare_image")
    if _blank(ci) or not _exists(d, ci):
        err.append("缺同视角对比图")
    elif _is_ref(d, ci, refs):
        err.append("对比图不能是参考原图")
    ious = [x for x in (J.get("ious") or []) if isinstance(x, dict) and not _blank(x.get("view"))]
    rows = ious or [dict(view="主视图", iou=J.get("iou"), iou_min=J.get("iou_min"))]
    for x in rows:
        if not isinstance(x.get("iou"), (int, float)) or not isinstance(x.get("iou_min"), (int, float)) or x["iou"] < x["iou_min"]:
            err.append("剪影 IoU 未达及格线（%s：%s / %s）" % (x.get("view"), x.get("iou"), x.get("iou_min")))
    if _blank(J.get("iou_min_note")):
        err.append("及格线没写理由（iou_min_note，看结果前定）")
    pieces = [p for p in (J.get("pieces") or []) if isinstance(p, dict) and not _blank(p.get("node"))]
    if not pieces:
        err.append("没有逐件对照（pieces：模型特写 + 参考局部放大 + 结论）")
    bad_nodes = set()
    for p in pieces:
        for k in ("closeup", "ref_crop"):
            if _blank(p.get(k)) or not _exists(d, p[k]):
                err.append("逐件对照 %s：%s 缺或文件不存在" % (p.get("node"), k))
        if not _blank(p.get("closeup")) and not _blank(p.get("ref_crop")) and _exists(d, p["closeup"]) and _exists(d, p["ref_crop"])                 and _digest(d, p["closeup"]) == _digest(d, p["ref_crop"]):
            err.append("逐件对照 %s：模型特写和参考放大是同一张图" % p.get("node"))
        v = str(p.get("verdict") or "").strip()
        head = next((h for h in ("不像", "缺失", "像") if v.startswith(h)), None)
        if _blank(p.get("verdict")) or head is None:
            err.append("逐件对照 %s：结论须以 像 / 不像 / 缺失 开头" % p.get("node"))
        elif head != "像":
            bad_nodes.add(p.get("node"))
    if I is not None and not I.get("skipped"):
        done = {p.get("node") for p in pieces}
        for n in I.get("nodes", []):
            if n.get("role") == "mount" and n.get("level") not in ("skip", "L4") and n.get("id") not in done:
                err.append("安装件 %s 没有逐件对照" % n.get("id"))
    if any(not isinstance(x, dict) for x in (J.get("differences") or [])):
        err.append("differences 每条须为 {node, what, class, back_to, status}，不是一句话")
    diffs = [x for x in (J.get("differences") or []) if isinstance(x, dict) and not _blank(x.get("what"))]
    for x in diffs:
        tag = "差异 %s" % (x.get("node") or x.get("what"))
        if x.get("class") not in DIFF_CLASSES:
            err.append("%s：class 须为 %s" % (tag, " / ".join(DIFF_CLASSES)))
        if _blank(x.get("back_to")):
            err.append("%s：没写回到哪步" % tag)
        if x.get("status") not in DIFF_STATUS:
            err.append("%s：status = %s——差异没修也没经用户接受，不能验收" % (tag, x.get("status")))
    covered = {x.get("node") for x in diffs}
    for nd in sorted(bad_nodes - covered, key=str):
        err.append("逐件对照 %s 判了不像 / 缺失，差异清单里没有它" % nd)
    if not diffs and _blank(J.get("no_diff_basis")):
        err.append("差异清单为空，又没写依据（no_diff_basis）")
    A = J.get("audits") or {}
    for k in AUDITS:
        if A.get(k) != "pass":
            err.append("审计 %s：%s" % (k, A.get(k) or "未跑"))
    return err



def _albedo(v):
    return isinstance(v, list) and len(v) == 3 and all(_num(x) and 0.0 <= x <= 1.0 for x in v)


def _cards_dirs(d):
    """机制卡片的查找位置：skill 自带的 references/mechanisms/，项目自己补的 mechanisms/，以及项目目录本身。"""
    here = os.path.dirname(os.path.abspath(__file__))
    return [os.path.join(here, "..", "references", "mechanisms"), os.path.join(d, "mechanisms"), d]


def check_material(d):
    J, err = _load(d, "material.json")
    if J is None:
        return [e + '；只做白模 / 剪影的项目写 {"skipped": "用户原话 / 理由"}' for e in err]
    if J.get("skipped"):
        return []
    T = TEMPLATES["material.json"]
    I, _ = _load(d, "ident.json")
    refs = (I or {}).get("refs") or []
    qa = [x for x in (J.get("qa") or []) if isinstance(x, dict)]
    if not qa:
        err.append("没有需求问询单（qa）")
    for i, x in enumerate(qa):
        if _blank(x.get("q"), T["qa"][0]["q"]):
            err.append("qa[%d]：问题没写" % i)
        if _blank(x.get("recommended"), T["qa"][0]["recommended"]):
            err.append("qa[%d]：问了却没给推荐答案" % i)
        if _blank(x.get("reason"), T["qa"][0]["reason"]):
            err.append("qa[%d]：推荐答案没写理由" % i)
    slots = [x for x in (J.get("slots") or []) if isinstance(x, dict)]
    if not slots:
        err.append("没有材质槽规划（slots）")
    for s in slots:
        tag = "槽 %s" % (s.get("slot") or "?")
        if _blank(s.get("slot"), T["slots"][0]["slot"]):
            err.append("有一个槽没写名字")
        ob = s.get("observe") or {}
        rt = [x for x in (ob.get("ref_traces") or []) if isinstance(x, dict) and not _blank(x.get("where"))]
        if not rt and _blank(ob.get("no_ref_traces_basis")):
            err.append("%s：① 参考痕迹清单为空，又没写依据" % tag)
        for x in rt:
            if _blank(x.get("evidence")) or not _exists(d, x["evidence"]):
                err.append("%s：参考痕迹「%s」缺局部放大图" % (tag, x.get("where")))
        smp = [x for x in (ob.get("samples") or []) if isinstance(x, dict) and not _blank(x.get("what"))]
        if not smp:
            err.append("%s：① 没有取样表" % tag)
        for x in smp:
            if x.get("label") not in ("实测", "目测", "推断"):
                err.append("%s：取样「%s」须标 实测 / 目测 / 推断" % (tag, x.get("what")))
            elif x.get("label") == "实测" and _blank(x.get("method")):
                err.append("%s：取样「%s」标实测却没写方法" % (tag, x.get("what")))
        se = s.get("semantics") or {}
        cands = [x for x in (se.get("candidates") or []) if isinstance(x, dict) and not _blank(x.get("what"))]
        if not cands:
            err.append("%s：② 没有语义候选" % tag)
        for x in cands:
            if x.get("confidence") not in CONFIDENCE:
                err.append("%s：语义「%s」置信度须为 高 / 中 / 低" % (tag, x.get("what")))
            if _blank(x.get("basis")):
                err.append("%s：语义「%s」没写依据" % (tag, x.get("what")))
        if any(x.get("confidence") in ("中", "低") for x in cands):
            ci = se.get("check_image")
            if _blank(ci) or not _exists(d, ci):
                err.append("%s：有中 / 低置信语义，缺标注在图上的核对图" % tag)
            elif _is_ref(d, ci, refs):
                err.append("%s：核对图不能是参考原图（要画上标注）" % tag)
        hist = [x for x in (s.get("history") or []) if not _blank(x)]
        if len(hist) < 2:
            err.append("%s：③ 成因链少于两步（底材 → 工艺 → 处理 → 使用 → 环境）" % tag)
        trs = [x for x in (s.get("traces") or []) if isinstance(x, dict) and not _blank(x.get("name"))]
        if not trs:
            err.append("%s：④ 没有痕迹清单" % tag)
        for x in trs:
            t2 = "%s：痕迹「%s」" % (tag, x.get("name"))
            src = x.get("source")
            if src not in TRACE_SOURCES:
                err.append("%s source 须为 ref / mechanism / invented" % t2)
            elif src == "mechanism":
                c = x.get("card")
                if _blank(c) or not any(os.path.isfile(os.path.join(p, c)) for p in _cards_dirs(d)):
                    err.append("%s 引用的机制卡片不存在：%s" % (t2, c))
            elif src == "ref":
                if _blank(x.get("ref_evidence")) or not _exists(d, x["ref_evidence"]):
                    err.append("%s 来自参考，缺参考局部放大图" % t2)
            elif _blank(x.get("reason")):
                err.append("%s 自创却没写按什么规制" % t2)
            if x.get("field") not in FIELDS:
                err.append("%s 没写走势场（field 须为 %s）" % (t2, " / ".join(FIELDS)))
            elif x.get("field") == "none" and _blank(x.get("field_why")):
                err.append("%s 走势场为 none 却没写理由（噪波只能调制，不能决定位置和方向）" % t2)
            if not [c for c in (x.get("channels") or []) if not _blank(c)]:
                err.append("%s 没写改哪些通道" % t2)
        for x in [x for x in (s.get("randomization") or []) if isinstance(x, dict) and not _blank(x.get("what"))]:
            if x.get("bound_to") not in BOUND_TO:
                err.append("%s：随机项「%s」须绑定 cause_field / part_hash（全局白噪不算随机化）" % (tag, x.get("what")))
            if _blank(x.get("range")) or _blank(x.get("reason")):
                err.append("%s：随机项「%s」缺幅度或理由" % (tag, x.get("what")))
        ms = [x for x in (s.get("means") or []) if isinstance(x, dict) and not _blank(x.get("layer"))]
        if not ms or any(_blank(x.get("method")) or _blank(x.get("why")) for x in ms):
            err.append("%s：⑦ 手段缺失或没写理由" % tag)
        pa = s.get("params") or {}
        met, alb = pa.get("metallic"), pa.get("albedo_linear")
        if not _num(met) or not 0.0 <= met <= 1.0:
            err.append("%s：⑧ metallic 须为 0–1 的数" % tag)
        elif not _albedo(alb):
            err.append("%s：⑧ albedo_linear 须为三个 0–1 的线性值" % tag)
        else:
            if met not in (0, 1) and _blank(pa.get("blend_reason")):
                err.append("%s：金属度 %.2f 是中间值，没写 blend_reason（金属度只取 0 或 1，中间值只用于过渡 / 亚像素混合）"
                           % (tag, met))
            if met == 1 and max(alb) < METAL_ALBEDO_MIN and _blank(pa.get("override_reason")):
                err.append("%s：金属度 1 而线性反照率最大通道 %.3f < %.2f——暗色多半是电介质表层，拆成两层或写 override_reason"
                           % (tag, max(alb), METAL_ALBEDO_MIN))
            if met == 0 and not (DIELECTRIC_ALBEDO[0] <= max(alb) <= DIELECTRIC_ALBEDO[1]) \
                    and _blank(pa.get("override_reason")):
                err.append("%s：电介质线性反照率 %.3f 超出 %s，没写 override_reason" % (tag, max(alb), DIELECTRIC_ALBEDO))
        for x in [x for x in (pa.get("items") or []) if isinstance(x, dict) and not _blank(x.get("name"))]:
            if _blank(x.get("source")) and x.get("estimate") is not True:
                err.append("%s：参数「%s」没有来源，也没标 estimate" % (tag, x.get("name")))
        vf = s.get("verify") or {}
        for k in ("neutral_render", "compare", "field_view"):
            if _blank(vf.get(k)) or not _exists(d, vf[k]):
                err.append("%s：⑨ 缺 %s 图" % (tag, k))
        if not _blank(vf.get("compare")) and _exists(d, vf["compare"]) and _is_ref(d, vf["compare"], refs):
            err.append("%s：对比图不能是参考原图" % tag)
    for x in [x for x in (J.get("details") or []) if isinstance(x, dict)]:
        if _blank(x.get("node"), T["details"][0]["node"]):
            continue
        tag = "细节 %s" % x.get("node")
        if x.get("route") not in DETAIL_ROUTES:
            err.append("%s：route 须为 %s" % (tag, " / ".join(DETAIL_ROUTES)))
        for k in ("semantics", "kinds", "density", "reason"):
            if _blank(x.get(k), T["details"][0].get(k)):
                err.append("%s：%s 没写" % (tag, k))
    return err


STEPS = dict(ident=check_ident, selfcheck=check_selfcheck, measure=check_measure, accept=check_accept,
             material=check_material)


def init(d):
    g = os.path.join(d, "gate")
    os.makedirs(g, exist_ok=True)
    out = []
    for nm, T in TEMPLATES.items():
        p = os.path.join(g, nm)
        if not os.path.exists(p):
            json.dump(T, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            out.append(nm)
    return out


def run(step, d):
    steps = list(STEPS) if step == "all" else [step]
    for s in steps:
        err = STEPS[s](d)
        print("[%s] %s" % (s, "过" if not err else "不过"))
        for e in err:
            print("   -", e)
        if err:
            return 1
    return 0


def selftest():
    import copy
    import tempfile
    d = tempfile.mkdtemp()
    init(d)
    assert check_ident(d), "模板不该过闸"
    for f in ("ref.png", "ev.png", "bo.png", "cl.png"):
        open(os.path.join(d, f), "wb").write(f.encode())
    open(os.path.join(d, "ref_copy.png"), "wb").write(b"ref.png")
    W = lambda J, name="ident.json": json.dump(J, open(os.path.join(d, "gate", name), "w", encoding="utf-8"), ensure_ascii=False)

    def n(i, p, **k):
        b = dict(id=i, name=i, parent=p, role="part", count=1, interface="i", symmetry="无", repeat="1", outline="o", height="h",
                 assembly="a", surface="hard", conform=False, conform_reason="rigid", conform_why="刚性大件",
                 section_along=dict(type="polyline", segments=4), section_around=dict(type="polyline", segments=3),
                 level="L3", evidence=["ev.png"], inherited="none")
        b.update(k)
        return b
    AN = dict(what="整件高", value=1200.0, unit="mm", how="front 图顶边到底边 × 标定",
              basis="0.62 px/mm，由 ref.png 的 2 m 标尺回代", error_budget=6.0,
              checks=[dict(what="底宽", value=1800.0, source="side 图最外两点")])
    good = dict(object="x", refs=["ref.png"], anchor=copy.deepcopy(AN),
                classification={"主体": ["主视图里的甲片"], "插图": [], "标注": [], "干扰物": [], "存疑": []},
                views=[dict(id="v1", ref="ref.png", region="全图", facing="正视", use="primary")], ambiguities=["无"],
                nodes=[dict(id="root", name="x", parent=None, role="assembly", count=1, level="L3", evidence=["ev.png"]),
                       n("arm", "root", role="support", surface="curved", section_along=dict(type="curve"), section_around=dict(type="curve"),
                         profile_source=dict(method="silhouette_fit", views=["v1"]), deliver=False),
                       n("plate", "arm"), n("hinge", "plate", role="mount"),
                       n("line", "plate", role="detail", level="L4", route="normal")])
    W(good)
    assert check_ident(d) == [], check_ident(d)

    def bad(msg, key, mut):
        J = copy.deepcopy(good)
        mut(J)
        W(J)
        e = check_ident(d)
        assert any(key in x for x in e), (msg, e)
    bad("模板原文应拦", "interface", lambda J: J["nodes"][2].update(interface=NODE_T["interface"]))
    bad("证据是原图应拦", "参考原图", lambda J: J["nodes"][3].update(evidence=["ref.png"]))
    bad("id 重复应拦", "重复", lambda J: J["nodes"].append(n("plate", "arm")))
    bad("成环应拦", "成环", lambda J: J["nodes"].extend([n("a", "b"), n("b", "a")]))
    bad("先验当来源应拦", "profile_source", lambda J: J["nodes"][1].update(profile_source=dict(method="prior")))
    bad("支承不写交付应拦", "deliver", lambda J: J["nodes"][1].pop("deliver"))
    bad("段数字符串应拦", "段数", lambda J: J["nodes"][2].update(section_along=dict(type="polyline", segments="4")))
    bad("count 负数应拦", "count", lambda J: J["nodes"][2].update(count=-1))
    bad("刚性跟形应拦", "刚性件", lambda J: J["nodes"][2].update(conform=True))
    bad("硬表面两向曲线应拦", "硬表面", lambda J: J["nodes"][2].update(section_along=dict(type="curve"), section_around=dict(type="curve")))
    bad("mixed 无说明应拦", "surface_note", lambda J: J["nodes"][2].update(surface="mixed"))
    bad("无 primary 视图应拦", "primary", lambda J: J["views"][0].update(use="aux"))
    bad("根不是 assembly 应拦", "根节点", lambda J: J["nodes"][0].update(role="support"))
    bad("detail 不写去向应拦", "route", lambda J: J["nodes"][4].pop("route"))
    bad("安装件挂根应拦", "安装件", lambda J: J["nodes"][3].update(parent="root"))
    bad("原图换名当证据应拦", "参考原图", lambda J: J["nodes"][3].update(evidence=["ref_copy.png"]))
    bad("视图 id 重复应拦", "视图 id 重复", lambda J: J["views"].append(dict(J["views"][0])))
    bad("存疑不进歧义应拦", "存疑", lambda J: J["classification"].update({"存疑": ["顶板下细板"]}))
    # —— 锚点声明：1 个正例（上面 good 已含）+ 4 个反例 ——
    bad("缺 anchor 应拦", "anchor 缺失", lambda J: J.pop("anchor"))
    bad("anchor 留模板原文应拦", "anchor.what",
        lambda J: J["anchor"].update(what=TEMPLATES["ident.json"]["anchor"]["what"]))
    bad("anchor.value 不是数应拦", "anchor.value", lambda J: J["anchor"].update(value="1200mm"))
    bad("anchor.value 为 NaN 应拦", "anchor.value", lambda J: J["anchor"].update(value=float("nan")))
    bad("anchor.value 为 inf 应拦", "anchor.value", lambda J: J["anchor"].update(value=float("inf")))
    bad("anchor.error_budget 为负应拦", "error_budget", lambda J: J["anchor"].update(error_budget=-1.0))
    bad("anchor.error_budget 为 NaN 应拦", "error_budget", lambda J: J["anchor"].update(error_budget=float("nan")))
    bad("anchor.checks 的 value 为 inf 应拦", "anchor.checks", lambda J: J["anchor"]["checks"].append(dict(what="底宽", value=float("inf"), source="x")))
    bad("anchor.checks 缺 source 应拦", "anchor.checks", lambda J: J["anchor"]["checks"].append(dict(what="底宽", value=1.0)))
    W(good)
    S = dict(nodes={k: dict(checked={c: "核过：无问题" for c in CHECKS}, found="无") for k in ("arm", "plate", "hinge")},
             blockout_compare="bo.png", user_review="pending")
    W(S, "selfcheck.json")
    assert any("过目" in e for e in check_selfcheck(d)), "用户未过目应拦"
    S["user_review"] = "ok"
    S["nodes"]["plate"]["checked"]["面型"] = "面型"
    W(S, "selfcheck.json")
    assert any("面型 没写结论" in e for e in check_selfcheck(d)), "照抄清单应拦"
    S["nodes"]["plate"]["checked"]["面型"] = "—"
    W(S, "selfcheck.json")
    assert any("面型 没写结论" in e for e in check_selfcheck(d)), "单字符结论应拦"
    S["nodes"]["plate"]["checked"]["面型"] = "成块亮棱，硬表面"
    W(S, "selfcheck.json")
    assert check_selfcheck(d) == [], check_selfcheck(d)
    J = copy.deepcopy(good)
    J["nodes"][2]["interface"] = ""
    W(J)
    assert any("ident 现在不过闸" in e for e in check_selfcheck(d)), "改坏树后自检应拦"
    W(good)
    S["blockout_compare"] = "ref.png"
    W(S, "selfcheck.json")
    assert any("参考原图" in e for e in check_selfcheck(d)), "粗模对比用原图应拦"
    S["blockout_compare"] = "bo.png"
    W(S, "selfcheck.json")
    AU = {k: "pass" for k in AUDITS}
    A = dict(compare_image="bo.png", iou=0.7, iou_min=0.8, iou_min_note="合成同机位", pieces=[], differences=[], audits=AU)
    W(A, "accept.json")
    e = check_accept(d)
    assert any("IoU" in x for x in e) and any("逐件" in x for x in e) and any("依据" in x for x in e), ("IoU 不够、没逐件对照、空差异无依据应拦", e)
    A.update(iou=0.96, no_diff_basis="逐件都像", pieces=[dict(node="plate", closeup="cl.png", ref_crop="ev.png", verdict="像")])
    W(A, "accept.json")
    assert any("安装件 hinge" in x for x in check_accept(d)), "安装件没逐件对照应拦"
    A["pieces"].append(dict(node="hinge", closeup="cl.png", ref_crop="ev.png", verdict="缺失：模型里没有安装座"))
    W(A, "accept.json")
    assert any("差异清单里没有它" in x for x in check_accept(d)), "IoU 过线但件缺失、差异没列应拦"
    A["differences"] = [{"node": "hinge", "what": "安装座漏做", "class": "遗漏", "back_to": "§4", "status": "待改"}]
    W(A, "accept.json")
    assert any("不能验收" in x for x in check_accept(d)), "差异待改应拦"
    A["differences"][0]["status"] = "已修"
    A["pieces"][1]["verdict"] = "像：补做后扁宽、长槽"
    A["pieces"][0]["closeup"] = "ev.png"
    W(A, "accept.json")
    assert any("同一张图" in x for x in check_accept(d)), "特写与参考同图应拦"
    A["pieces"][0]["closeup"] = "cl.png"
    A["audits"] = {}
    W(A, "accept.json")
    assert any("audit_objects" in x for x in check_accept(d)), "审计空字典应拦"
    A["audits"] = AU
    A["compare_image"] = "ref_copy.png"
    W(A, "accept.json")
    assert any("参考原图" in x for x in check_accept(d)), "对比图用原图应拦"
    A["compare_image"] = "bo.png"
    W(A, "accept.json")
    assert check_accept(d) == [], check_accept(d)
    S["user_review"] = "pending"
    W(S, "selfcheck.json")
    assert any("selfcheck" in x for x in check_accept(d)), "检查点 A 没过，accept 应拦"
    # —— material（检查点 C）：模板不过；1 个正例 + 反例 ——
    assert check_material(d), "material 模板不该过闸"
    os.remove(os.path.join(d, "gate", "material.json"))
    assert any("skipped" in x for x in check_material(d)), "缺 material.json 应拦并提示 skipped 写法"
    W(dict(skipped="用户：只要白模"), "material.json")
    assert check_material(d) == [], "写了 skipped 应放行"
    for f in ("nr.png", "cmp.png", "fv.png", "chk.png", "tr.png"):
        open(os.path.join(d, f), "wb").write(f.encode())
    MG = dict(
        qa=[dict(q="服役状态", recommended="轻中度服役", reason="先封干净底版再叠重损", answer="按推荐")],
        slots=[dict(
            slot="hull_paint",
            observe=dict(ref_traces=[dict(where="左舷前缘", form="细长成簇", direction="沿航向", scale="2–8 mm",
                                          cause="迎流擦伤", evidence="tr.png")],
                         samples=[dict(what="固有色", value="sRGB 0.80/0.32/0.10", method="受光中性面 9 块中位数", label="实测")]),
            semantics=dict(candidates=[dict(what="外壳涂装板", confidence="中", basis="成块亮棱 + 分缝")], check_image="chk.png"),
            history=["铝合金板", "冲压", "底漆 + 面漆两层", "迎流擦伤", "真空"],
            traces=[dict(name="迎流划痕", source="mechanism", card="scratch.md", field="flow", channels=["color", "metallic", "roughness"]),
                    dict(name="前缘擦痕", source="ref", ref_evidence="tr.png", field="flow", channels=["roughness"]),
                    dict(name="检修盖磨亮", source="invented", reason="检修盖四角工具接触", field="motion", channels=["roughness"])],
            randomization=[dict(what="逐板色差", range="±2% 明度", bound_to="part_hash", reason="同批次漆")],
            means=[dict(layer="底色", method="纯色 + 逐件色差", why="大面")],
            params=dict(metallic=0, albedo_linear=[0.6, 0.08, 0.01],
                        items=[dict(name="粗糙度", value=0.4, source="_pbr_table.md 工业漆"),
                               dict(name="清漆厚度", value=0.5, estimate=True)]),
            verify=dict(neutral_render="nr.png", compare="cmp.png", field_view="fv.png"))],
        details=[dict(node="plate", semantics="外壳检修盖", kinds="分缝 + 四角螺栓", density="20", route="normal",
                      distance="2 m", reason="缝宽 2 mm，几何不划算")])
    W(MG, "material.json")
    assert check_material(d) == [], check_material(d)

    def badm(msg, key, mut):
        J = copy.deepcopy(MG)
        mut(J)
        W(J, "material.json")
        e = check_material(d)
        assert any(key in x for x in e), (msg, e)
    SL = lambda J: J["slots"][0]
    badm("问了不给推荐应拦", "推荐答案", lambda J: J["qa"][0].update(recommended=""))
    badm("留模板原文应拦", "推荐答案", lambda J: J["qa"][0].update(recommended=TEMPLATES["material.json"]["qa"][0]["recommended"]))
    badm("痕迹清单为空无依据应拦", "参考痕迹清单为空", lambda J: SL(J)["observe"].update(ref_traces=[]))
    badm("实测取样无方法应拦", "没写方法", lambda J: SL(J)["observe"]["samples"][0].update(method=""))
    badm("中置信无核对图应拦", "核对图", lambda J: SL(J)["semantics"].update(check_image=""))
    badm("核对图用参考原图应拦", "参考原图", lambda J: SL(J)["semantics"].update(check_image="ref_copy.png"))
    badm("成因链一步应拦", "成因链", lambda J: SL(J).update(history=["铝"]))
    badm("卡片不存在应拦", "卡片不存在", lambda J: SL(J)["traces"][0].update(card="no_such_card.md"))
    badm("痕迹无来源类别应拦", "source 须为", lambda J: SL(J)["traces"][0].update(source="noise"))
    badm("自创不写规制应拦", "自创却没写", lambda J: SL(J)["traces"][2].update(reason=""))
    badm("没有走势场应拦", "走势场", lambda J: SL(J)["traces"][0].pop("field"))
    badm("走势场 none 无理由应拦", "噪波只能调制", lambda J: SL(J)["traces"][0].update(field="none"))
    badm("随机绑全局噪波应拦", "全局白噪", lambda J: SL(J)["randomization"][0].update(bound_to="global_noise"))
    badm("金属度中间值无理由应拦", "blend_reason", lambda J: SL(J)["params"].update(metallic=0.56))
    badm("暗金属应拦", "电介质表层", lambda J: SL(J)["params"].update(metallic=1, albedo_linear=[0.05, 0.048, 0.046]))
    badm("电介质反照率越界应拦", "超出", lambda J: SL(J)["params"].update(albedo_linear=[0.98, 0.98, 0.98]))
    badm("反照率不是线性三元组应拦", "albedo_linear", lambda J: SL(J)["params"].update(albedo_linear=[0.5, 0.5]))
    badm("参数无来源未标估计应拦", "没有来源", lambda J: SL(J)["params"]["items"][1].update(estimate=False))
    badm("缺走势场显示图应拦", "field_view", lambda J: SL(J)["verify"].update(field_view="missing.png"))
    badm("细节去向非法应拦", "route 须为", lambda J: J["details"][0].update(route="decal"))
    J2 = copy.deepcopy(MG)
    SL(J2)["params"].update(metallic=1, albedo_linear=[0.05, 0.048, 0.046], override_reason="用户指定的风格化暗钢，已告知非物理")
    W(J2, "material.json")
    assert check_material(d) == [], ("写了 override_reason 应放行", check_material(d))
    print("gate material selftest ok：模板不过；缺文件拦并提示 skipped；skipped 放行；正例过；20 个反例各拦；override 放行")
    print("gate selftest ok：模板不过；填全过（含 anchor 正例）；anchor 缺 / 留模板原文 / value 非数 / error_budget 为负 / checks 缺来源 各拦；模板原文 / 证据用原图 / id 重复 / 成环 / 先验当来源 / 支承不写交付 / 段数非整数 / "
          "count 非正 / 刚性跟形 / 硬表面两向曲线 / mixed 无说明 / 无主视图 / 根角色错 / detail 无去向 / 安装件挂根 各拦；"
          "原图换名 / 视图 id 重复 / 存疑不进歧义 各拦；未过目、照抄清单、单字符结论、改树后未重过、粗模用原图拦；"
          "IoU 不够、无逐件对照、空差异无依据、安装件漏对照、不像 / 缺失没进差异、差异待改、特写与参考同图、审计不全、对比图用原图、A 没过 各拦")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if not a:
        print(__doc__)
    elif a[0] in ("--selftest", "selftest"):
        selftest()
    elif a[0] == "init":
        print("写模板：", init(a[1]))
    else:
        sys.exit(run(a[0], a[1]))
