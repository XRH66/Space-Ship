# diff：`scripts/roofkit.py`（SK3-leftover，完整副本在 `staging8/scripts/roofkit.py`）

> 与正式版逐行 unified diff（3 行上下文）。行为一行未变：新旧名的等价探针见 probes/alias_equivalence.py。

```diff
--- a/scripts/roofkit.py
+++ b/scripts/roofkit.py
@@ -391,7 +391,7 @@
 
 # ==================================================================== 刀锋族（axis_beam False / True）
 class BladeCorner(CornerBase):
-    """角在翼尖（中轴上），角梁轴 = +x。axis_beam=False：E1 原样（椽按 span_cap 截，不放角梁）。"""
+    """角在翼尖（中轴上），角梁轴 = +x。axis_beam=False：不放角梁，椽按 span_cap 截断。"""
 
     def __init__(self, body, dims, par):
         _need(par, BLADE_KEYS, "BladeCorner")
@@ -418,8 +418,8 @@
     def th(self, x):
         return float(np.interp(x, self.Ux, self.Uth)) if x <= self.xT else self.thT
 
-    def e1_items(self, x_from=None):
-        """E1 原样的椽：头同序列，法向指向中轴，长度按 span_cap（离中轴 raft_min_y），不足 0.4 倍不放。"""
+    def midaxis_rafter_items(self, x_from=None):
+        """不放角梁时的椽（`axis_beam=False`）：头同序列，法向指向中轴，长度按 `span_cap`（离中轴 `raft_min_y`）截，不足 0.4 倍不放。"""
         d, off, out = self.d, self.offsets(), []
         zf = lambda q: self.b["z_under"](q[0])
         for (p, Nn) in self.heads:
@@ -434,6 +434,9 @@
             if Ly >= 0.4 * d["yc_l"]:
                 out.append((h, Nn, d["yc_set"], d["yc_set"] + Ly, zf, -d["fc_h"] + d["raft_embed"], 2 * d["yc_r"], 2 * d["yc_r"], off["yc_bot"], "yc"))
         return out
+
+    # 旧名，来自 case-xiuxian 的批次号，保留兼容；新代码用 midaxis_rafter_items
+    e1_items = midaxis_rafter_items
 
     def tails(self):
         return self.xT - self.P["x_cut"], self.P["zjl_tail"]
@@ -474,8 +477,8 @@
         self.w = P["side_blend"]
         self.sag = float(P["sag"])
         U = body["U"]
-        self.E1 = np.array([(u[0], body["plan_y"](u[0]), u[1]) for u in U])
-        self.E1th = np.array([u[2] for u in U])
+        self.eave_pts = np.array([(u[0], body["plan_y"](u[0]), u[1]) for u in U])    # 前檐下皮的本体点 (x, y, z)
+        self.eave_th = np.array([u[2] for u in U])                                  # 同上的切线角
         self.Zfix = None
         xT, xw, it = float(U[-1][0]), None, 0
         for it in range(12):
@@ -504,6 +507,24 @@
                           for ss in (self.side_station(float(xu)) for xu in np.linspace(self.xs, self.xT, 60)))
             self.Zfix = (np.array([r[0] for r in rows]), np.array([r[1] for r in rows]))
 
+    # ---------------------------------------------------------------- 旧名兼容
+    # 旧名，来自 case-xiuxian 的批次号，保留兼容；新代码用 eave_pts / eave_th
+    @property
+    def E1(self):
+        return self.eave_pts
+
+    @E1.setter
+    def E1(self, v):
+        self.eave_pts = v
+
+    @property
+    def E1th(self):
+        return self.eave_th
+
+    @E1th.setter
+    def E1th(self, v):
+        self.eave_th = v
+
     # ---------------------------------------------------------------- 平面 / 前檐
     def _setup(self, xT, xw):
         self.xT = xT
@@ -533,12 +554,12 @@
         return self.yT - self.sT * (x - self.xT)
 
     def _profile(self):
-        """前檐下皮：有相机 → 本体各点沿视线滑到 y = Yf(x)；否则本体原样（C1 旧做法，翼尖不动）。"""
+        """前檐下皮：有相机 → 本体各点沿视线滑到 y = Yf(x)；否则本体原样（不做视线对位，翼尖不动）。"""
         if self.cam is None:
-            self.Ux, self.Uz, self.Uth = self.E1[:, 0], self.E1[:, 2], self.E1th
+            self.Ux, self.Uz, self.Uth = self.eave_pts[:, 0], self.eave_pts[:, 2], self.eave_th
             self.zT, self.thT = float(self.Uz[-1]), float(self.Uth[-1])
             return
-        Q = np.array([self.cam.slide(p, lambda q: q[1] - self.Yf(q[0]), 0.8, 1.2) for p in self.E1])
+        Q = np.array([self.cam.slide(p, lambda q: q[1] - self.Yf(q[0]), 0.8, 1.2) for p in self.eave_pts])
         Q = Q[np.r_[True, np.diff(Q[:, 0]) > 1e-6]]
         self.Ux, self.Uz = Q[:, 0], Q[:, 2]
         self.Uth = np.arctan(np.gradient(self.Uz, self.Ux))
@@ -590,7 +611,7 @@
         return nat + (self.thT - natT) * wgt
 
     def soffit_z(self, x, y):
-        """檐底：sag = 0 一整片 z = zu(x)（C2）；sag = 1 前檐 / 山面两片取低者、交出折线（C1）；中间按 sag 插值。
+        """檐底：sag = 0 一整片 z = zu(x)；sag = 1 前檐 / 山面两片取低者、交出折线；中间按 sag 插值。
         在山面檐线上两者都等于 zus(y)，檐底与檐带下皮咬合。"""
         z = self.zu(x)
         if self.sag == 0.0:
@@ -714,7 +735,7 @@
 
     def tails(self, seq, k0):
         """老角梁尾：首根扇椽尾内 add，至少 min_len，不超过轴长 − margin；仔角梁尾 zjl_tail。"""
-        if self.P.get("jl_tail_fixed") is not None:          # 回归核对旧方案用（如旧 C1 固定 2800）
+        if self.P.get("jl_tail_fixed") is not None:          # 回归核对旧方案用（读数见 case-xiuxian.md）
             return float(self.P["jl_tail_fixed"]), self.P["zjl_tail"]
         add, mn, margin = self.P["tail_auto"]
         lam0 = -float(seq[k0]["lam"])
@@ -756,7 +777,7 @@
             chk = K.checks(seq, k0)
         else:
             seq, k0, tl, chk = None, None, None, None
-            items = K.e1_items()
+            items = K.midaxis_rafter_items()
             polys += rafter_polys([it for it in items if it[0][0] >= xc])
             lows += rafter_bottoms(items)
         summ = dict(family="blade", axis_beam=bool(par["axis_beam"]), T=[round(K.xT, 1), 0.0, round(K.zT, 1)])
```
