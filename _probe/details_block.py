
# ============================================================ D021 细节层（D1–D11）
def cap_zt_zb(y):
    "端盖在 y 处的上下边界（与 build_cap 同一套收分）"
    zt2 = spec.z_of_px(524.0)
    zb2 = spec.z_of_px(620.0)
    Yta = spec.y_of(spec.t_of_px(656.0))
    Ytl = spec.y_of(spec.t_of_px(666.0))
    Ybb = spec.y_of(spec.t_of_px(653.0))
    zt = ZT if y <= Yta else ZT + (y - Yta) / (Ytl - Yta) * (zt2 - ZT)
    zb = ZB if y <= Ybb else ZB + (y - Ybb) / (Ytl - Ybb) * (zb2 - ZB)
    return zt, zb


def detail_frame(y, z):
    "像素换算点 -> 表面点上的局部坐标系（原点在表面，+Z 外法向，+X = 船 +Y）"
    if y > Y_CAP0:
        zt, zb = cap_zt_zb(y)
        k = (zt - zb) / (ZT - ZB)
        zs = ZB + (z - zb) / max(k, 1e-6)
        f = SEC.facet_at(zs)
        m = place_on(f, y, zs, 0.0)
        m.translation.z = z
        return m, f
    f = SEC.facet_at(z)
    return place_on(f, y, z, 0.0), f


def parent_of(y, z):
    if y > Y_CAP0:
        return "MID_cap_01"
    if z <= ZBAND:
        return "MID_armor_band_01" if y < YB else "MID_armor_band_02"
    if z >= ZS:
        return "MID_armor_shoulder_01"
    if z >= ZSTRIPE:
        return "MID_armor_up_01"
    return "MID_armor_mid_01"


def local_prism(sb, m4, pts_xz, y0, y1, mat):
    "局部 (x,z) 多边形沿局部 Y 拉伸"
    A = [tuple(m4 @ Vector((x, y0, z))) for x, z in pts_xz]
    B = [tuple(m4 @ Vector((x, y1, z))) for x, z in pts_xz]
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    n = len(pts_xz)
    for i in range(n):
        j = (i + 1) % n
        sb.quad(A[i], A[j], B[j], B[i], mat)


def cyl_local_x(sb, m4, r, x0, x1, seg, mat):
    A = []; B = []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        A.append(tuple(m4 @ Vector((x0, r * math.cos(a), r * math.sin(a)))))
        B.append(tuple(m4 @ Vector((x1, r * math.cos(a), r * math.sin(a)))))
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    for k in range(seg):
        k2 = (k + 1) % seg
        sb.quad(A[k], A[k2], B[k2], B[k], mat)


def cut_box(m4, w, h, depth, sb):
    lbox(sb, -w * 0.5, w * 0.5, -h * 0.5, h * 0.5, -depth, WELD, OR, m4)


def gen_round_cap(sb, m4, w, h, size, mat):
    d = size["d"]; hh = size["h"]
    b = min(EDGE_T * 0.4, hh * 0.3)
    hr = size.get("hole", 0.03)
    prof = [(d * 0.5, 0.0), (d * 0.5, hh - b), (d * 0.5 - b, hh), (hr, hh), (hr, 0.0)]
    revolve_z(sb, m4, prof, 24, mat)


def gen_ring_decal(sb, m4, w, h, size, mat):
    d = size["d"]; bw = size["w"]
    r0, r1 = d * 0.5 - bw, d * 0.5
    revolve_z(sb, m4, [(r0, 0.0), (r1, 0.0), (r1, DECAL_T), (r0, DECAL_T)], 28, mat)
    revolve_z(sb, m4 @ Matrix.Translation((0.0, 0.0, DECAL_T * 0.15)),
              [(0.004, 0.0), (0.03, 0.0), (0.03, DECAL_T * 0.9), (0.004, DECAL_T * 0.9)], 18, BK)


def gen_louver(sb, m4, w, h, size, mat):
    n = int(size.get("slats", 5))
    d = size.get("depth", 0.04)
    t = d * 0.28
    step = (h - t) / n
    for i in range(n):
        yc = -h * 0.5 + t * 0.5 + i * step
        local_prism(sb, m4, [(-w * 0.5 + t, 0.0), (w * 0.5 - t, 0.0),
                             (w * 0.5 - t, t * 1.6), (-w * 0.5 + t, t * 1.6)],
                    yc - t * 0.5, yc + t * 0.5, mat)


def gen_slot(sb, m4, w, h, size, mat):
    t = EDGE_T * 0.4
    lbox(sb, -w * 0.5 + t, w * 0.5 - t, -h * 0.5 + t, h * 0.5 - t, 0.0, t, mat, m4)


def gen_label(sb, m4, w, h, size, mat):
    t = EDGE_T * 0.5
    lbox(sb, -w * 0.5 + t, w * 0.5 - t, -h * 0.5 + t, h * 0.5 - t, 0.0, t, mat, m4)
    lbox(sb, -w * 0.34, w * 0.34, -h * 0.16, h * 0.16, t, t * 1.8, LG, m4)


def gen_label_framed(sb, m4, w, h, size, mat):
    t = EDGE_T * 0.5
    fw = size.get("frame", 0.03)
    lbox(sb, -w * 0.5 + t, w * 0.5 - t, -h * 0.5 + t, h * 0.5 - t, 0.0, t, mat, m4)
    lbox(sb, -w * 0.34, w * 0.34, -h * 0.18, h * 0.18, t, t * 1.8, WH, m4)
    for (x0, x1, y0, y1) in ((-w * 0.5, w * 0.5, -h * 0.5, -h * 0.5 + fw),
                             (-w * 0.5, w * 0.5, h * 0.5 - fw, h * 0.5),
                             (-w * 0.5, -w * 0.5 + fw, -h * 0.5, h * 0.5),
                             (w * 0.5 - fw, w * 0.5, -h * 0.5, h * 0.5)):
        lbox(sb, x0, x1, y0, y1, t, t + EDGE_T, mat, m4)


def gen_pocket(sb, m4, w, h, size, mat):
    d = size.get("depth", 0.15)
    z0 = d * 0.42
    r = 0.06
    cyl_local_x(sb, m4, r, -w * 0.5 + d * 0.3, w * 0.5 - d * 0.3, 16, mat)
    for xs in (-w * 0.5 + d * 0.3 + 0.02, w * 0.5 - d * 0.3 - 0.02 - 0.04):
        cyl_local_x(sb, m4, 0.10, xs, xs + 0.04, 18, mat)
    for xs in (-0.35, 0.35):
        lbox(sb, xs - 0.03, xs + 0.03, -0.10, 0.10, 0.0, r * 2.2, mat, m4)
    hx0 = -w * 0.26
    hx1 = hx0 + d * 0.9
    for xs in (hx0, hx1 - 0.05):
        lbox(sb, xs, xs + 0.05, 0.12, 0.19, 0.0, 0.08 + 0.05, mat, m4)
    lbox(sb, hx0, hx1, 0.12, 0.19, 0.08, 0.13, mat, m4)


GEN = {"round_cap": gen_round_cap, "ring_decal": gen_ring_decal, "louver": gen_louver,
       "slot": gen_slot, "label": gen_label, "label_framed": gen_label_framed, "pocket": gen_pocket}


def resolve(px, size):
    out = []
    if isinstance(px, tuple):
        x0, y0, x1, y1 = px
        y = spec.y_of(spec.t_of_px(0.5 * (x0 + x1)))
        z = spec.z_of_px(0.5 * (y0 + y1))
        w = abs(spec.y_of(spec.t_of_px(x1)) - spec.y_of(spec.t_of_px(x0)))
        h = abs(spec.z_of_px(y0) - spec.z_of_px(y1))
        out.append((y, z, w, h))
    else:
        for (x, yy) in px:
            w = size.get("w", size.get("d", 0.2))
            h = size.get("h", size.get("d", 0.2))
            out.append((spec.y_of(spec.t_of_px(x)), spec.z_of_px(yy), w, h))
    return out


def cutter_for(mode, kind, m4, w, h, size, col):
    sb = SB()
    if kind == "round_cap":
        d = size["d"]
        revolve_z(sb, m4, [(0.002, -size.get("depth", 0.02)), (d * 0.5, -size.get("depth", 0.02)),
                           (d * 0.5, WELD), (0.002, WELD)], 24, OR)
    elif kind == "ring_decal":
        d = size["d"]; bw = size["w"]
        dep = DECAL_T + 0.001
        revolve_z(sb, m4, [(d * 0.5 - bw, -dep), (d * 0.5, -dep), (d * 0.5, WELD),
                           (d * 0.5 - bw, WELD)], 28, OR)
    else:
        cut_box(m4, w, h, size.get("depth", 0.02), sb)
    return finish("CUT_det", sb, col, 0.0, True)


def build_details(col):
    made = []
    skipped = []
    for (did, kind, px, size, mode, mat, note) in spec.MID08_DETAILS:
        sb = SB()
        ok = True
        for (y, z, w, h) in resolve(px, size):
            m4, facet = detail_frame(y, z)
            parent = parent_of(y, z)
            par = bpy.data.objects.get(parent)
            if par is None:
                ok = False
                skipped.append((did, "父件不存在:" + parent))
                continue
            if mode in ("inset", "decal"):
                depth = size.get("depth", 0.02) if mode == "inset" else DECAL_T + 0.001
                cut(par, cutter_for(mode, kind, m4, w, h, size, col))
                mm = m4 @ Matrix.Translation((0.0, 0.0, -depth))
            else:
                mm = m4
            GEN[kind](sb, mm, w, h, size, mat)
        if not ok:
            continue
        ob = finish("MID_det_" + did, sb, col, 0.0, True)
        made.append(ob)
    return made, skipped

