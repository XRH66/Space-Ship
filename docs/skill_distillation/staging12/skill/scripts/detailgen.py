# -*- coding: utf-8 -*-
"""detailgen.py -- small detail generators, each tagged with its purpose.

A detail layer built by copy-pasting primitives ends up as decoration: the same
bolt ring and the same louvre appear everywhere because they are one function
call away.  These generators take a **required** ``purpose`` keyword, so the
call site has to say what the part is for before it can be built.  The purpose
does not change the geometry -- it is carried into the returned record so an
audit can count detail density by purpose instead of by face count.

Purpose vocabulary (``PURPOSES``): ``cap`` (closes an opening), ``fasten``
(carries a load through a joint), ``mark`` (identifies), ``vent`` (moves
air/heat), ``recess`` (sunk for access or clearance), ``identify`` (a plate to
be read).  Anything else passes ``'other:<one sentence>'`` -- an open escape
hatch beats forcing a wrong label, and the audit still sees the sentence.

Every generator:

* takes ``(e, frame, ..., slot, *, purpose, ...)``; ``e`` is a
  ``meshbuild.Collector``-like object (needs ``face``/``quad``),
  ``frame`` is a 4x4 given as 16 floats (or ``None`` for identity);
* returns ``{'purpose', 'slot', 'faces': (first, last), 'params': {...}}``;
* appends that same dict to ``e.marks`` when the collector has a ``marks``
  list (so a build can dump its detail inventory without threading returns).

Defaults are the kit's **detail proportions** (centimetre-scale fasteners, a
20 mm edge stock), not coordinates of any particular asset; a project working
at another scale passes its own ``edge_t`` / ``weld`` / ``decal_t``.

Run ``python -B detailgen.py --selftest``.
"""
import math
import sys

from meshbuild import Collector, box_local, m4_apply
from prims import revolve_closed

__all__ = [
    "PURPOSES", "check_purpose",
    "hex_head", "hex_frustum", "round_cap", "ring_bolt", "ring_decal",
    "louver", "slot", "label", "label_framed",
]

PURPOSES = ('cap', 'fasten', 'mark', 'vent', 'recess', 'identify')


def check_purpose(purpose):
    """Validate and normalise a purpose tag.

    Accepts one of ``PURPOSES`` or ``'other:<one sentence>'``.  Returns the tag
    unchanged so call sites can echo it; raises ``ValueError`` otherwise -- an
    unknown purpose means the part was not argued for.
    """
    if not isinstance(purpose, str) or not purpose:
        raise ValueError('purpose is required (one of %s or "other:<why>")' % (PURPOSES,))
    if purpose in PURPOSES:
        return purpose
    if purpose.startswith('other:') and len(purpose) > len('other:'):
        return purpose
    raise ValueError('unknown purpose %r (use %s or "other:<why>")' % (purpose, PURPOSES))


def _rec(e, purpose, slot, start, **params):
    rec = {
        'purpose': check_purpose(purpose),
        'slot': slot,
        'faces': (start, len(e.f)),
        'params': params,
    }
    marks = getattr(e, 'marks', None)
    if isinstance(marks, list):
        marks.append(rec)
    return rec


def _local_prism(e, frame, pts2d, a0, a1, slot):
    """Prism along local Y inside ``frame`` (n-gon caps, no triangulation)."""
    A = [m4_apply(frame, (x, a0, z)) for x, z in pts2d]
    B = [m4_apply(frame, (x, a1, z)) for x, z in pts2d]
    e.face(A[::-1], slot)
    e.face(B, slot)
    n = len(pts2d)
    for i in range(n):
        j = (i + 1) % n
        e.quad(A[i], A[j], B[j], B[i], slot)


# ---------------------------------------------------------------- fasteners
def hex_head(e, frame, af, rise, slot, *, purpose):
    """典型用途：fasten -- 螺栓 / 销的六角头。

    ``af`` = across flats, ``rise`` = height.
    """
    start = len(e.f)
    check_purpose(purpose)
    r = af * 0.5 / math.cos(math.radians(30.0))
    A, B = [], []
    for k in range(6):
        a = math.radians(60.0 * k + 30.0)
        A.append(m4_apply(frame, (r * math.cos(a), r * math.sin(a), 0.0)))
        B.append(m4_apply(frame, (r * math.cos(a), r * math.sin(a), rise)))
    e.face(A[::-1], slot)
    e.face(B, slot)
    for k in range(6):
        j = (k + 1) % 6
        e.quad(A[k], A[j], B[j], B[k], slot)
    return _rec(e, purpose, slot, start, af=af, rise=rise)


def hex_frustum(e, frame, af, z0, z1, chamfer, slot, *, purpose):
    """典型用途：fasten -- 带顶倒棱的六角柱（受光处的螺栓头）。

    A hex prism with a 45-degree top chamfer.
    """
    start = len(e.f)
    check_purpose(purpose)
    R = af * 0.5 / math.cos(math.radians(30.0))
    loops = []
    for (r, z) in ((R, z0), (R, z1 - chamfer), (R - chamfer, z1)):
        loops.append([
            m4_apply(frame, (r * math.cos(math.radians(60.0 * k)),
                             r * math.sin(math.radians(60.0 * k)), z))
            for k in range(6)
        ])
    e.face(loops[0][::-1], slot)
    e.face(loops[-1], slot)
    for a, b in zip(loops, loops[1:]):
        for k in range(6):
            k2 = (k + 1) % 6
            e.quad(a[k], a[k2], b[k2], b[k], slot)
    return _rec(e, purpose, slot, start, af=af, z0=z0, z1=z1, chamfer=chamfer)


# ---------------------------------------------------------------- caps and marks
def round_cap(e, frame, d, h, slot, *, purpose, edge_t, hole=0.03, seg=24):
    """典型用途：cap -- 端盖 / 盖帽（带中心孔）。

    A revolved closed profile, so there are no flat caps to triangulate.
    """
    start = len(e.f)
    check_purpose(purpose)
    b = min(edge_t * 0.4, h * 0.3)
    hr = hole
    prof = [(d * 0.5, 0.0), (d * 0.5, h - b), (d * 0.5 - b, h), (hr, h), (hr, 0.0)]
    revolve_closed(e, prof, seg, slot, frame=frame)
    return _rec(e, purpose, slot, start, d=d, h=h, hole=hr, seg=seg)


def ring_bolt(e, frame, slot, *, purpose, bolt=0.08, seg=24,
              bore=0.012, washer=0.05, washer_t=0.006, rise=0.035, sink=0.001):
    """典型用途：fasten -- 法兰 / 圆环上的一颗紧固件。

    Washer plus a chamfered hex head, standing at the origin of ``frame``.
    """
    start = len(e.f)
    check_purpose(purpose)
    af = bolt * math.cos(math.radians(30.0))
    revolve_closed(e, [(bore, 0.0), (washer, 0.0), (washer, washer_t), (bore, washer_t)],
                   seg, slot, frame=_shift(frame, -sink))
    hex_frustum(e, _shift(frame, -sink + washer_t - 0.001), af, 0.0, rise, washer_t, slot,
                purpose=purpose)
    return _rec(e, purpose, slot, start, bolt=bolt, bore=bore, washer=washer, rise=rise)


def ring_decal(e, frame, d, w, slot, *, purpose, decal_t, bolt_slot=None,
               bolt=0.08, seg=28, sink=0.001):
    """典型用途：mark -- 环形标识带（其上的螺栓同属一个用途）。

    Annular decal of thickness ``decal_t`` with a bolt ring on it.
    """
    start = len(e.f)
    check_purpose(purpose)
    r0, r1 = d * 0.5 - w, d * 0.5
    revolve_closed(e, [(r0, 0.0), (r1, 0.0), (r1, decal_t), (r0, decal_t)],
                   seg, slot, frame=frame)
    ring_bolt(e, _shift(frame, decal_t + sink), bolt_slot if bolt_slot is not None else slot,
              purpose=purpose, bolt=bolt)
    return _rec(e, purpose, slot, start, d=d, w=w, decal_t=decal_t)


# ---------------------------------------------------------------- vents and recesses
def louver(e, frame, w, h, slot, *, purpose, slats=5, depth=0.04):
    """典型用途：vent -- 散热 / 进气口。

    Bank of angled slats across a rectangular opening.
    """
    start = len(e.f)
    check_purpose(purpose)
    n = int(slats)
    t = depth * 0.28
    step = (h - t) / max(1, n)
    for i in range(n):
        yc = -h * 0.5 + t * 0.5 + i * step
        _local_prism(e, frame,
                     [(-w * 0.5 + t, 0.0), (w * 0.5 - t, 0.0),
                      (w * 0.5 - t, t * 1.6), (-w * 0.5 + t, t * 1.6)],
                     yc - t * 0.5, yc + t * 0.5, slot)
    return _rec(e, purpose, slot, start, w=w, h=h, slats=n, depth=depth)


def slot(e, frame, w, h, slot, *, purpose, edge_t):
    """典型用途：recess -- 沉槽 / 排气窄槽。

    Shallow sunk slot (depth = 0.4 edge stock).
    """
    start = len(e.f)
    check_purpose(purpose)
    t = edge_t * 0.4
    box_local(e, frame, -w * 0.5 + t, w * 0.5 - t, -h * 0.5 + t, h * 0.5 - t, 0.0, t, slot)
    return _rec(e, purpose, slot, start, w=w, h=h)


# ---------------------------------------------------------------- labels
def label(e, frame, w, h, slot, plate_slot, *, purpose, edge_t):
    """典型用途：identify -- 铭牌。

    A base pad with a raised lighter plate on it.
    """
    start = len(e.f)
    check_purpose(purpose)
    t = edge_t * 0.5
    box_local(e, frame, -w * 0.5 + t, w * 0.5 - t, -h * 0.5 + t, h * 0.5 - t, 0.0, t, slot)
    box_local(e, frame, -w * 0.34, w * 0.34, -h * 0.16, h * 0.16, t, t * 1.8, plate_slot)
    return _rec(e, purpose, slot, start, w=w, h=h)


def label_framed(e, frame, w, h, slot, plate_slot, *, purpose, edge_t, weld,
                 frame_w=0.03):
    """典型用途：identify -- 带框铭牌。

    A name plate with a raised border frame around it.
    """
    start = len(e.f)
    check_purpose(purpose)
    t = edge_t * 0.5
    box_local(e, frame, -w * 0.5 + t, w * 0.5 - t, -h * 0.5 + t, h * 0.5 - t, 0.0, t, slot)
    box_local(e, frame, -w * 0.34, w * 0.34, -h * 0.18, h * 0.18, t, t * 1.8, plate_slot)
    fw = frame_w
    e2 = weld * 2.0
    ox0, ox1 = -w * 0.5, w * 0.5
    oy0, oy1 = -h * 0.5, h * 0.5
    for (x0, x1, y0, y1) in (
        (ox0, ox1, oy0, oy0 + fw),
        (ox0, ox1, oy1 - fw, oy1),
        (ox0, ox0 + fw, oy0 + e2, oy1 - e2),
        (ox1 - fw, ox1, oy0 + e2, oy1 - e2),
    ):
        box_local(e, frame, x0, x1, y0, y1, t, t + edge_t, slot)
    return _rec(e, purpose, slot, start, w=w, h=h, frame_w=fw)


def _shift(frame, dz):
    """``frame`` translated along its local Z (identity frame -> pure Z shift)."""
    if frame is None:
        return (1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, float(dz), 0.0, 0.0, 0.0, 1.0)
    r = [float(x) for x in frame] if len(frame) == 16 and not isinstance(frame[0], (list, tuple)) else None
    if r is None:
        rows = [list(row) for row in frame[:4]]
    else:
        rows = [r[0:4], r[4:8], r[8:12], r[12:16]]
    rows[0][3] += rows[0][2] * dz
    rows[1][3] += rows[1][2] * dz
    rows[2][3] += rows[2][2] * dz
    return tuple(v for row in rows for v in row)


# ---------------------------------------------------------------- selftest
def _faces_key(e):
    return sorted(tuple(sorted(f)) for f in e.f)


def selftest(verbose=False):
    """Synthetic checks; returns (passed, failed)."""
    ok = 0
    bad = []

    def check(name, cond, detail=''):
        nonlocal ok
        if cond:
            ok += 1
            if verbose:
                print('  ok   %s %s' % (name, detail))
        else:
            bad.append(name)
            print('  FAIL %s %s' % (name, detail))

    for p in PURPOSES:
        check('purpose %s' % p, check_purpose(p) == p)
    check('purpose other', check_purpose('other:shade for a sensor') == 'other:shade for a sensor')
    rejected = 0
    for bad_p in ('nope', '', 'other:', None):
        try:
            check_purpose(bad_p)
        except ValueError:
            rejected += 1
    check('purpose rejects junk', rejected == 4, str(rejected))

    # purpose is a required keyword: forgetting it must fail at the call site,
    # not fall back to a label nobody argued for
    probes = (
        lambda c: hex_head(c, None, 0.02, 0.01, 's'),
        lambda c: hex_frustum(c, None, 0.02, 0.0, 0.01, 0.002, 's'),
        lambda c: round_cap(c, None, 0.1, 0.02, 's', edge_t=0.02),
        lambda c: ring_bolt(c, None, 's'),
        lambda c: ring_decal(c, None, 0.2, 0.03, 's', decal_t=0.003),
        lambda c: louver(c, None, 0.1, 0.1, 's'),
        lambda c: slot(c, None, 0.1, 0.1, 's', edge_t=0.02),
        lambda c: label(c, None, 0.1, 0.1, 's', 't', edge_t=0.02),
        lambda c: label_framed(c, None, 0.1, 0.1, 's', 't', edge_t=0.02, weld=0.0015),
    )
    refused = 0
    for probe in probes:
        try:
            probe(Collector())
        except TypeError as exc:
            if 'purpose' in str(exc):
                refused += 1
    check('purpose required', refused == len(probes), '%d/%d generators refuse' % (refused, len(probes)))

    e = Collector()
    e.marks = []
    r = hex_head(e, None, 0.024, 0.012, 's', purpose='fasten')
    check('hex_head counts', e.stats() == (12, 8, 1), str(e.stats()))
    check('hex_head record', r['purpose'] == 'fasten' and r['faces'] == (0, 8) and len(e.marks) == 1, str(r))
    check('hex_head across flats', abs(max(p[0] for p in e.v) - 0.012) < 1e-12 and abs(max(p[0] for p in e.v) * 2 - 0.024) < 1e-12,
          '%.6f' % (max(p[0] for p in e.v) * 2))

    e = Collector()
    hex_frustum(e, None, 0.024, 0.0, 0.02, 0.006, 's', purpose='fasten')
    check('hex_frustum counts', e.stats() == (18, 14, 1), str(e.stats()))
    check('hex_frustum top lower', abs(max(p[2] for p in e.v) - 0.02) < 1e-12)

    e = Collector()
    round_cap(e, None, 0.2, 0.05, 's', purpose='cap', edge_t=0.02)
    check('round_cap counts', e.stats() == (120, 120, 1), str(e.stats()))
    check('round_cap bore', min(math.hypot(p[0], p[1]) for p in e.v) > 0.0299)

    e = Collector()
    ring_bolt(e, None, 's', purpose='fasten')
    check('ring_bolt counts', e.stats() == (114, 110, 1), str(e.stats()))
    check('ring_bolt sunk', abs(min(p[2] for p in e.v) + 0.001) < 1e-12, '%.6f' % min(p[2] for p in e.v))

    e = Collector()
    r = ring_decal(e, None, 0.4, 0.06, 's', purpose='mark', decal_t=0.003, bolt_slot='t')
    check('ring_decal counts', e.stats() == (226, 222, 2), str(e.stats()))
    check('ring_decal two slots', sorted(set(e.fm)) == ['s', 't'], str(sorted(set(e.fm))))
    check('ring_decal record', r['params']['decal_t'] == 0.003)

    e = Collector()
    louver(e, None, 0.3, 0.2, 's', purpose='vent', slats=3, depth=0.04)
    check('louver counts', e.stats() == (24, 18, 1), str(e.stats()))
    ys = sorted(set(round(p[1], 6) for p in e.v))
    check('louver inside opening', min(ys) >= -0.1 - 1e-9 and max(ys) <= 0.1 + 1e-9 and len(ys) == 6, str(ys))
    louver(e, None, 0.3, 0.2, 's', purpose='vent', slats=0, depth=0.04)
    check('louver zero slats safe', len(e.f) == 18)

    e = Collector()
    slot(e, None, 0.1, 0.08, 's', purpose='recess', edge_t=0.02)
    check('slot counts', e.stats() == (8, 6, 1), str(e.stats()))
    check('slot depth', abs(max(p[2] for p in e.v) - 0.008) < 1e-12)

    e = Collector()
    label(e, None, 0.2, 0.1, 's', 't', purpose='identify', edge_t=0.02)
    check('label counts', e.stats() == (16, 12, 2), str(e.stats()))

    e = Collector()
    label_framed(e, None, 0.2, 0.1, 's', 't', purpose='identify', edge_t=0.02, weld=0.0015)
    check('label_framed counts', e.stats() == (48, 36, 2), str(e.stats()))
    check('label_framed frame height', abs(max(p[2] for p in e.v) - 0.03) < 1e-12)

    # purpose must not change geometry
    e1 = Collector()
    e2 = Collector()
    louver(e1, None, 0.3, 0.2, 's', purpose='vent', slats=2)
    louver(e2, None, 0.3, 0.2, 's', purpose='other:dump heat', slats=2)
    check('purpose is geometry-neutral', e1.v == e2.v and _faces_key(e1) == _faces_key(e2))

    # a translated+rotated frame lands where m4_apply says it should
    m = (0.0, -1.0, 0.0, 1.0, 1.0, 0.0, 0.0, 2.0, 0.0, 0.0, 1.0, 3.0, 0.0, 0.0, 0.0, 1.0)
    e = Collector()
    slot(e, m, 0.1, 0.08, 's', purpose='recess', edge_t=0.02)
    cx = sum(p[0] for p in e.v) / len(e.v)
    cy = sum(p[1] for p in e.v) / len(e.v)
    cz = sum(p[2] for p in e.v) / len(e.v)
    want = m4_apply(m, (0.0, 0.0, 0.004))
    check('frame applied', abs(cx - want[0]) < 1e-12 and abs(cy - want[1]) < 1e-12 and abs(cz - want[2]) < 1e-12,
          '%.4f,%.4f,%.4f vs %.4f,%.4f,%.4f' % (cx, cy, cz, want[0], want[1], want[2]))

    total = ok + len(bad)
    print('[self-test] detailgen: %d/%d pass' % (ok, total))
    if bad:
        print('[self-test] failing: ' + ', '.join(bad))
    return ok, len(bad)


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        p, f = selftest(verbose='--verbose' in sys.argv)
        sys.exit(0 if f == 0 else 1)
    print(__doc__)