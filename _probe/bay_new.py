def build_bay(col):
    "设备舱：bay_px 多边形 × extrude；舱口内侧面开两块检修格（下沉）+ 两格之间 4 道横百叶"
    px = M["bay_px"]
    poly = [(XO - spec.front_frac(a[0]) * D, spec.front_z(a[1])) for a in px]
    sb = SB()
    prism_y(sb, poly, Y_HEAD1, Y_REAR - SHELL_T, GU)
    ob = finish("MID_bay_01", sb, col, 0.0, True)
    xw = XO - spec.front_frac(992.0) * D
    zc1 = sorted((spec.front_z(551.0), spec.front_z(566.0)))
    zc2 = sorted((spec.front_z(587.0), spec.front_z(604.0)))
    ybs = 0.5 * (Y_HEAD1 + Y_REAR - SHELL_T)
    half_y = (Y_REAR - SHELL_T - Y_HEAD1) * 0.5 - LIP_W
    plates = SB()
    for (za, zb_) in (zc1, zc2):
        hz = (zb_ - za) * 0.5
        m = place_at_x(xw, ybs, 0.5 * (za + zb_))
        cutc = SB()
        lbox(cutc, -half_y, half_y, -hz, hz, -WELD, CELL_SINK, OR, m)
        cut(ob, finish("CUT_cell", cutc, col, 0.0, True))
        lbox(plates, -half_y + WELD, half_y - WELD, -hz + WELD, hz - WELD,
             CELL_SINK - WELD, CELL_SINK, BK, m)
        lbox(plates, -half_y * 0.35, -half_y * 0.1, -hz * 0.25, hz * 0.25,
             CELL_SINK, CELL_SINK + CELL_WALL, LG, m)
        lbox(plates, half_y * 0.45, half_y * 0.8, -hz * 0.12, hz * 0.12,
             CELL_SINK, CELL_SINK + CELL_WALL, LG, m)
    z0b, z1b = zc2[1], zc1[0]
    for k in range(4):
        zz = z0b + (z1b - z0b) * (k + 0.5) / 4.0
        m = place_at_x(xw, ybs, zz)
        lbox(plates, -half_y, half_y, -EDGE_T, EDGE_T, 0.0, BLADE_W, GU, m)
    ob2 = finish("MID_bay_02", plates, col, 0.0, True)
    clip_to_silhouette(ob)
    clip_to_silhouette(ob2)
    return [ob, ob2]


