"""几何小工具：多边形布尔运算、折线加宽、三角化。坐标单位米，x 向东，z 向南。"""
import math
import numpy as np
import pyclipper as pc
from scipy.spatial import cKDTree

S = 1000.0


def up(p):
    return [(int(round(x * S)), int(round(z * S))) for x, z in p]


def dn(p):
    return [(x / S, z / S) for x, z in p]


def area(p):
    a = 0.0
    for i in range(len(p)):
        x0, z0 = p[i - 1]
        x1, z1 = p[i]
        a += x0 * z1 - x1 * z0
    return a / 2


def area_of(ps):
    return abs(sum(area(q) for q in ps))


def tree(op, subj, clip):
    """返回 [(外圈, [洞...])]，外圈为正面积"""
    c = pc.Pyclipper()
    s = [q for q in (up(p) for p in subj) if len(q) > 2]
    k = [q for q in (up(p) for p in clip) if len(q) > 2]
    if not s:
        return []
    ok = False
    for q in s:
        try:
            c.AddPath(q, pc.PT_SUBJECT, True)
            ok = True
        except pc.ClipperException:
            pass
    if not ok:
        return []
    for q in k:
        try:
            c.AddPath(q, pc.PT_CLIP, True)
        except pc.ClipperException:
            pass
    t = c.Execute2(op, pc.PFT_NONZERO, pc.PFT_NONZERO)
    out = []

    def walk(n):
        for ch in n.Childs:
            if not ch.IsHole:
                out.append((dn(ch.Contour), [dn(h.Contour) for h in ch.Childs if len(h.Contour) > 2]))
                for h in ch.Childs:
                    walk(h)
    walk(t)
    return [(o, h) for o, h in out if len(o) > 2 and abs(area(o)) > 1e-5]


def flat(t):
    """把 (外圈, 洞) 展开成非零绕向的路径表"""
    r = []
    for o, hs in t:
        r.append(o if area(o) > 0 else o[::-1])
        for h in hs:
            r.append(h if area(h) < 0 else h[::-1])
    return r


def pos(p):
    return p if area(p) > 0 else p[::-1]


def union(ps):
    """洞必须已经是负面积；单个轮廓先用 pos() 理顺"""
    return flat(tree(pc.CT_UNION, ps, []))


def sub(a, b):
    return flat(tree(pc.CT_DIFFERENCE, a, b)) if b else a


def inter(a, b):
    return flat(tree(pc.CT_INTERSECTION, a, b))


def grow(ps, d, join='miter'):
    o = pc.PyclipperOffset(2.5, 0.02 * S)
    j = {'miter': pc.JT_MITER, 'round': pc.JT_ROUND, 'square': pc.JT_SQUARE}[join]
    for p in ps:
        q = up(p)
        if len(q) > 2:
            o.AddPath(q, j, pc.ET_CLOSEDPOLYGON)
    return [dn(p) for p in o.Execute(d * S)]


def strip(line, w, cap='butt'):
    """折线加宽成带子，w 为总宽"""
    o = pc.PyclipperOffset(2.0, 0.02 * S)
    o.AddPath(up(line), pc.JT_ROUND, {'butt': pc.ET_OPENBUTT, 'round': pc.ET_OPENROUND, 'square': pc.ET_OPENSQUARE}[cap])
    return [dn(p) for p in o.Execute(w / 2 * S)]


def rect(x0, z0, x1, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def orect(cx, cz, w, d, ang):
    """中心、宽、深、角度（度，从 +x 朝 +z）"""
    a = math.radians(ang)
    c, s = math.cos(a), math.sin(a)
    return [(cx + x * c - z * s, cz + x * s + z * c) for x, z in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]


def disc(cx, cz, r, n=48):
    return [(cx + r * math.cos(2 * math.pi * i / n), cz + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def smooth(pts, step=4.0, r=10.0):
    """折角按半径 r 倒圆，再按 step 重采样"""
    pts = [np.array(p, float) for p in pts]
    q = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        u, v = a - b, c - b
        lu, lv = np.hypot(*u), np.hypot(*v)
        u, v = u / lu, v / lv
        cs = float(np.clip(np.dot(u, v), -1, 1))
        turn = math.pi - math.acos(cs)
        if turn < 0.02:
            q.append(b)
            continue
        t = min(r * math.tan(turn / 2), lu * 0.45, lv * 0.45)
        p0, p1 = b + u * t, b + v * t
        n = max(2, int(math.degrees(turn) / 7))
        for k in range(n + 1):
            s = k / n
            q.append((1 - s) ** 2 * p0 + 2 * s * (1 - s) * b + s * s * p1)
    q.append(pts[-1])
    return resample(q, step)


def resample(q, step):
    q = np.array(q, float)
    d = np.hypot(*np.diff(q, axis=0).T)
    keep = np.r_[True, d > 1e-6]
    q = q[keep]
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    n = max(1, int(round(s[-1] / step)))
    t = np.linspace(0, s[-1], n + 1)
    return [(float(np.interp(v, s, q[:, 0])), float(np.interp(v, s, q[:, 1]))) for v in t]


def normals(line):
    """每点的单位切向和右手法向（前进方向的右侧）"""
    q = np.array(line, float)
    t = np.gradient(q, axis=0)
    t /= np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-9)[:, None]
    return t, np.stack([-t[:, 1], t[:, 0]], 1)


def shift(line, d):
    """向右平移 d（负数向左）"""
    q = np.array(line, float)
    _, n = normals(line)
    return [tuple(p) for p in (q + n * d)]


def cum(line):
    q = np.array(line, float)
    return np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]


def at(line, s):
    q = np.array(line, float)
    c = cum(line)
    s = min(max(s, 0), c[-1])
    i = int(min(np.searchsorted(c, s, side='right') - 1, len(q) - 2))
    f = (s - c[i]) / max(c[i + 1] - c[i], 1e-9)
    p = q[i] * (1 - f) + q[i + 1] * f
    t = (q[i + 1] - q[i]) / max(c[i + 1] - c[i], 1e-9)
    return (float(p[0]), float(p[1])), (float(t[0]), float(t[1]))


_pc = {}


def _prep(line):
    k = id(line)
    if k in _pc and _pc[k][0] is line:
        return _pc[k][1:]
    q = np.array(line, float)
    c = cum(line)
    m = len(q) - 1
    n = np.maximum(1, np.ceil(np.diff(c) / 1.5).astype(int))
    idx = np.repeat(np.arange(m), n)
    fr = np.concatenate([(np.arange(k) + 0.5) / k for k in n])
    _pc[k] = (line, q, c, idx, cKDTree(q[idx] + (q[idx + 1] - q[idx]) * fr[:, None]))
    return _pc[k][1:]


def project(line, P):
    """点集 P(n,2) 到折线：返回 距离、带符号横向(右正)、里程"""
    P = np.atleast_2d(np.array(P, float))
    q, c, idx, tree_ = _prep(line)
    m = len(q) - 1
    # 先用加密后的点找最近的一段，再在前后三段里精算
    _, near = tree_.query(P)
    best = np.full(len(P), 1e18)
    lat = np.zeros(len(P))
    arc = np.zeros(len(P))
    for o in (-1, 0, 1):
        i = np.clip(idx[near] + o, 0, m - 1)
        a, ab = q[i], q[i + 1] - q[i]
        L = np.maximum(np.hypot(ab[:, 0], ab[:, 1]), 1e-9)
        t = ((P - a) * ab).sum(1) / (L * L)
        tc = np.clip(t, 0, 1)
        d2 = ((P - (a + tc[:, None] * ab)) ** 2).sum(1)
        k = d2 < best - 1e-12
        te = np.where((i == 0) & (t < 0) | (i == m - 1) & (t > 1), t, tc)
        lt = ((P - a) * np.stack([-ab[:, 1], ab[:, 0]], 1)).sum(1) / L
        best = np.where(k, d2, best)
        lat = np.where(k, lt, lat)
        arc = np.where(k, c[i] + te * L, arc)
    return np.sqrt(best), lat, arc


def inside(ps, P):
    """点集是否落在（非零绕向）路径表内"""
    P = np.atleast_2d(np.array(P, float))
    wn = np.zeros(len(P), int)
    x, z = P[:, 0], P[:, 1]
    for p in ps:
        q = np.array(p, float)
        a, b = q, np.roll(q, -1, 0)
        for (x0, z0), (x1, z1) in zip(a, b):
            if z0 == z1:
                continue
            cr = (x1 - x0) * (z - z0) - (x - x0) * (z1 - z0)
            wn += ((z0 <= z) & (z1 > z) & (cr > 0)).astype(int)
            wn -= ((z0 > z) & (z1 <= z) & (cr < 0)).astype(int)
    return wn != 0


class Mask:
    """多边形的栅格查表，0.25 米一格"""
    BOX = (-1302.0, -438.0, 1014.0, 878.0)          # 要盖住 layout.FULL

    def __init__(s, ps, res=0.25):
        from PIL import Image, ImageDraw
        x0, z0, x1, z1 = s.BOX
        s.r = res
        im = Image.new('L', (int((x1 - x0) / res), int((z1 - z0) / res)))
        d = ImageDraw.Draw(im)
        T = lambda p: [((x - x0) / res, (z - z0) / res) for x, z in p]
        for o, hs in sorted(tree(pc.CT_UNION, ps, []), key=lambda q: -abs(area(q[0]))):
            d.polygon(T(o), fill=1)
            for h in hs:
                d.polygon(T(h), fill=0)
        s.a = np.asarray(im)

    def __call__(s, P):
        P = np.atleast_2d(np.asarray(P, float))
        i = np.clip(((P[:, 0] - s.BOX[0]) / s.r).astype(int), 0, s.a.shape[1] - 1)
        j = np.clip(((P[:, 1] - s.BOX[1]) / s.r).astype(int), 0, s.a.shape[0] - 1)
        return s.a[j, i] > 0


def seg_dist_open(ln, p):
    """点到折线的距离"""
    b = 1e9
    for (x0, z0), (x1, z1) in zip(ln, ln[1:]):
        dx, dz = x1 - x0, z1 - z0
        t = min(1, max(0, ((p[0] - x0) * dx + (p[1] - z0) * dz) / max(dx * dx + dz * dz, 1e-9)))
        b = min(b, math.hypot(p[0] - x0 - dx * t, p[1] - z0 - dz * t))
    return b


def seg_dist(ps, P):
    """点到多边形边界的距离"""
    P = np.atleast_2d(np.array(P, float))
    best = np.full(len(P), 1e18)
    for p in ps:
        q = np.array(p, float)
        for a, b in zip(q, np.roll(q, -1, 0)):
            ab = b - a
            L2 = ab @ ab
            if L2 < 1e-12:
                continue
            t = np.clip(((P - a) @ ab) / L2, 0, 1)
            best = np.minimum(best, ((P - (a + t[:, None] * ab)) ** 2).sum(1))
    return np.sqrt(best)


# ---------- 三角化 ----------

def _bridge(o, holes):
    o = list(o)
    for h in sorted(holes, key=lambda q: -max(p[0] for p in q)):
        k = max(range(len(h)), key=lambda i: h[i][0])
        hx, hz = h[k]
        best = None
        for i in range(len(o)):
            (x0, z0), (x1, z1) = o[i], o[(i + 1) % len(o)]
            if (z0 > hz) != (z1 > hz):
                x = x0 + (hz - z0) * (x1 - x0) / (z1 - z0)
                if x >= hx - 1e-9 and (best is None or x < best[0]):
                    best = (x, i)
        if best is None:
            continue
        i = best[1]
        cand = i if o[i][0] > o[(i + 1) % len(o)][0] else (i + 1) % len(o)
        # 三角形里有凹点时，换成夹角最小的那个
        px = (best[0], hz)
        c = o[cand]
        tri = ((hx, hz), px, c)
        m = None
        for j, p in enumerate(o):
            if p == c or p[0] < hx:
                continue
            if _intri(p, *tri):
                a = abs(math.atan2(p[1] - hz, p[0] - hx))
                if m is None or a < m[0]:
                    m = (a, j)
        if m:
            cand = m[1]
        ring = h[k:] + h[:k]
        o = o[:cand + 1] + ring + [ring[0]] + o[cand:]
    return o


def _cr(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _intri(p, a, b, c):
    d1, d2, d3 = _cr(a, b, p), _cr(b, c, p), _cr(c, a, p)
    return (d1 >= -1e-12 and d2 >= -1e-12 and d3 >= -1e-12) or (d1 <= 1e-12 and d2 <= 1e-12 and d3 <= 1e-12)


def triangulate(outer, holes=()):
    """耳切。返回点表和三角形下标（正面积绕向）"""
    o = outer if area(outer) > 0 else outer[::-1]
    if holes:
        o = _bridge(o, [h if area(h) < 0 else h[::-1] for h in holes])
    v = list(o)
    n = len(v)
    if n == 3:
        return v, [(0, 1, 2)]
    idx = list(range(n))
    out = []
    guard = 0
    i = 0
    while len(idx) > 3 and guard < 4 * n * n:
        m = len(idx)
        a, b, c = idx[(i - 1) % m], idx[i % m], idx[(i + 1) % m]
        A, B, C = v[a], v[b], v[c]
        cr = _cr(A, B, C)
        ear = cr > 1e-12
        if ear:
            for j in idx:
                if j in (a, b, c):
                    continue
                p = v[j]
                if p == A or p == B or p == C:
                    continue
                if _intri(p, A, B, C):
                    ear = False
                    break
        if ear:
            out.append((a, b, c))
            idx.pop(i % m)
            i = max(0, i % m - 1)
            guard = 0
        elif abs(cr) <= 1e-12 and guard > m:
            idx.pop(i % m)
            guard = 0
        else:
            i = (i + 1) % m
            guard += 1
            if guard > 2 * m + 4:
                # 退化图形，强行切掉一个
                out.append((a, b, c))
                idx.pop(i % m)
                guard = 0
    if len(idx) == 3 and _cr(v[idx[0]], v[idx[1]], v[idx[2]]) > 1e-12:
        out.append(tuple(idx))
    return v, out
