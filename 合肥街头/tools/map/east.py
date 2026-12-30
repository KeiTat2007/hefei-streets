"""东校区里单独建的东西：校门、湖、操场和球场、广场、雕像、图书馆门厅、停车。
样子照学校官网三维校园地图（2026-12-22 查看）和 2026-03-13 卫星图，尺寸是照图估的。"""
import math
import random
import numpy as np
import geo as G
import layout as L
import hero as H
from build import GRANITE, CONC, PAINT, PLASTER, TILE, METAL
from hero import sign, frustum, wallk, booth, boom, K
from rooms import item

E = L.E
WH = (.90, .91, .90, .8)


def seg(o, a, b, w, C=WH, h=.03, step=2.5):
    """贴着地面的一条带子"""
    g = o.g
    d = math.dist(a, b)
    if d < .02:
        return
    t = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    n = (-t[1] * w / 2, t[0] * w / 2)
    k = max(1, math.ceil(d / step))
    for i in range(k):
        p, q = [(a[0] + t[0] * d * v / k, a[1] + t[1] * d * v / k) for v in (i, i + 1)]
        Q = [(p[0] - n[0], p[1] - n[1]), (q[0] - n[0], q[1] - n[1]), (q[0] + n[0], q[1] + n[1]), (p[0] + n[0], p[1] + n[1])]
        if G.area(Q) < 0:
            Q = Q[::-1]
        P = [(x, g.y1(x, z) + K + h, z) for x, z in Q]
        if np.cross(np.subtract(P[3], P[0]), np.subtract(P[1], P[0]))[1] < 0:
            P = P[::-1]
        o.s.quad('flat', *P, n=(0, 1, 0), C=C)


def ring(o, p, w, C=WH, h=.03):
    for a, b in zip(p, p[1:] + p[:1]):
        seg(o, a, b, w, C, h)


class Fr:
    """局部坐标：中心、长轴方向角（度，从 +x 朝 +z）"""

    def __init__(s, cx, cz, ang):
        a = math.radians(ang)
        s.c, s.t, s.a = (cx, cz), (math.cos(a), math.sin(a)), a

    def __call__(s, u, v):
        return s.c[0] + s.t[0] * u - s.t[1] * v, s.c[1] + s.t[1] * u + s.t[0] * v

    def arc(s, o, u, v, r, a0, a1, w=.08, n=24, C=WH):
        P = [s(u + r * math.cos(a0 + (a1 - a0) * i / n), v + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
        for a, b in zip(P, P[1:]):
            seg(o, a, b, w, C)

    def rect(s, o, u0, v0, u1, v1, w=.08, C=WH):
        P = [s(u0, v0), s(u1, v0), s(u1, v1), s(u0, v1)]
        for a, b in zip(P, P[1:] + P[:1]):
            seg(o, a, b, w, C)

    def fill(s, o, u0, v0, u1, v1, C, h=.02):
        seg(o, s(u0, (v0 + v1) / 2), s(u1, (v0 + v1) / 2), abs(v1 - v0), C, h)


def ponds(o):
    g = o.g
    rng = random.Random(3)
    for p in L.PONDS:
        p = G.pos(p)
        wl = min(g.y1(*q) for q in p) - .45
        v, t = G.triangulate(p)
        o.s.add('pond', [(x, wl, z) for x, z in v], (0, 1, 0), [(x, z) for x, z in v], t)
        for a, b in zip(p, p[1:] + p[:1]):
            d = math.dist(a, b)
            if d < .05:
                continue
            n = (-(b[1] - a[1]) / d, (b[0] - a[0]) / d)          # 朝湖里
            ya, yb = g.y1(*a) + K, g.y1(*b) + K
            Q = [(a[0], ya, a[1]), (b[0], yb, b[1]), (b[0], wl - .3, b[1]), (a[0], wl - .3, a[1])]
            if np.dot(np.cross(np.subtract(Q[3], Q[0]), np.subtract(Q[1], Q[0])), (n[0], 0, n[1])) < 0:
                Q = [Q[1], Q[0], Q[3], Q[2]]
            o.s.quad('facade', *Q, uv=((0, 1), (d, 1), (d, 0), (0, 0)), n=(n[0], 0, n[1]), C=(.60, .59, .55), **wallk(GRANITE))
            m = max(1, math.ceil(d / .5))                         # 不让走进水里；接桥的地方留口子
            u = [(a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m) for i in range(m + 1)]
            j = None
            for i in range(m + 1):
                op = i == m or any(G.seg_dist_open(ln, ((u[i][0] + u[i + 1][0]) / 2, (u[i][1] + u[i + 1][1]) / 2)) < 1.12 for ln, *_ in BRIDGE + L.WW.WS.BRIDGES)
                if not op and j is None:
                    j = i
                if op and j is not None:
                    o._wall(u[j], u[i], wl - 1, max(ya, yb) + 3)
                    j = None
            k = max(1, round(d / 1.3))
            for i in range(k):                                    # 岸边一圈石头
                f = (i + .5) / k
                x, z = a[0] + (b[0] - a[0]) * f - n[0] * .2, a[1] + (b[1] - a[1]) * f - n[1] * .2
                c = rng.uniform(.40, .56)
                o.s.box('facade', (x, g.y1(x, z) + K - .12 + rng.uniform(-.02, .02), z), (d / k * rng.uniform(.8, 1.02), .3, rng.uniform(.45, .8)), math.atan2(b[1] - a[1], b[0] - a[0]) + rng.uniform(-.2, .2), C=(c, c * .98, c * .93), **wallk(GRANITE))
    for ln, w in BRIDGE:
        bridge(o, ln, w)
    islands(o)


# 西湖：石板曲桥从东岸和南岸通到湖心亭；东湖：西岸的桥、东岸的桥都通到小岛。走向照 OSM 和 2026-03-13 卫星图
BRIDGE = [([(525.5, -77), (520.5, -73.5), (515, -72), (510, -70), (503.6, -68.2), (498.5, -67.6)], 1.9), ([(495.8, -64.6), (496.4, -60.5), (496.8, -57), (495.4, -52), (498, -42)], 1.9),
          ([(560, -118), (565, -116.2), (569, -114.8), (571.5, -113), (576.5, -110.5)], 2.1), ([(604.5, -110), (595, -110), (593, -108.6), (588.5, -107)], 1.9)]
PAV_W, ISLE = (495.2, -67.6), [(574.5, -108), (577.5, -111.5), (583.5, -112.5), (588.5, -109.5), (590, -105), (587, -99.5), (581, -97.5), (575.5, -100.5), (573.6, -104.5)]


def lakey(o, p):
    return min(o.g.y1(*q) for q in G.pos(p)) - .45


def bridge(o, ln, w):
    g = o.g
    lk = min(L.PONDS, key=lambda p: G.seg_dist([G.pos(p)], [ln[len(ln) // 2]])[0])
    hi = lakey(o, lk) + .62
    ST = dict(C=(.70, .69, .65), **wallk(GRANITE))
    ys = []
    wet = G.grow([G.pos(lk)], .5, 'round')
    for p in ln:
        ys.append(hi if G.inside(wet, [p])[0] else g.y1(*p) + K + .02)
    for i, (a, b) in enumerate(zip(ln, ln[1:])):
        d = math.dist(a, b)
        t = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        n = (-t[1], t[0])
        e0, e1 = (.35 if i else 0), (.35 if i < len(ln) - 2 else 0)
        A, B = (a[0] - t[0] * e0, a[1] - t[1] * e0), (b[0] + t[0] * e1, b[1] + t[1] * e1)
        ya, yb = ys[i], ys[i + 1]
        h = w / 2
        P = [(A[0] + n[0] * h, ya, A[1] + n[1] * h), (B[0] + n[0] * h, yb, B[1] + n[1] * h), (B[0] - n[0] * h, yb, B[1] - n[1] * h), (A[0] - n[0] * h, ya, A[1] - n[1] * h)]
        if np.cross(np.subtract(P[3], P[0]), np.subtract(P[1], P[0]))[1] < 0:
            P = P[::-1]
        o.s.quad('facade', *P, uv=((0, 0), (d, 0), (d, w), (0, w)), **ST)
        o.col.append(np.array([P[0], P[1], P[2], P[0], P[2], P[3]], float))
        for s in (1, -1):
            q0, q1 = (A[0] + n[0] * h * s, A[1] + n[1] * h * s), (B[0] + n[0] * h * s, B[1] + n[1] * h * s)
            if s < 0:
                q0, q1 = q1, q0
            y0, y1 = (ya, yb) if s > 0 else (yb, ya)
            o.s.quad('facade', (q0[0], y0, q0[1]), (q1[0], y1, q1[1]), (q1[0], y1 - .4, q1[1]), (q0[0], y0 - .4, q0[1]), uv=((0, .4), (d, .4), (d, 0), (0, 0)), n=(n[0] * s, 0, n[1] * s), **ST)
            if ya == hi or yb == hi:
                k = max(1, round(d / 1.5))
                for j in range(k + 1):                            # 矮石栏
                    f = j / k
                    x, z, y = a[0] + (b[0] - a[0]) * f + n[0] * (h - .09) * s, a[1] + (b[1] - a[1]) * f + n[1] * (h - .09) * s, ya + (yb - ya) * f
                    o.s.box('facade', (x, y + .3, z), (.16, .62, .16), math.atan2(t[1], t[0]), **ST)
                c = ((a[0] + b[0]) / 2 + n[0] * (h - .09) * s, (a[1] + b[1]) / 2 + n[1] * (h - .09) * s)
                o.s.box('facade', (c[0], (ya + yb) / 2 + .46, c[1]), (d, .1, .11), math.atan2(t[1], t[0]), bottom=True, **ST)
                o.solid((c[0], (ya + yb) / 2 + .5, c[1]), (d + .1, 1.4 + abs(ya - yb), .12), math.atan2(t[1], t[0]))
        for f in (0, 1) if i == len(ln) - 2 else (0,):            # 桥墩
            x, z = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
            if G.inside([G.pos(lk)], [(x, z)])[0]:
                o.s.box('facade', (x, hi - .9, z), (.5, 1.3, w - .3), math.atan2(t[1], t[0]), **ST)


def pavilion(o, c, y, r=2.5, n=6, shut=(), tile=(.50, .075, .085)):
    """一鉴亭：六角攒尖，红瓦、翘角、白色檐板、浅粉柱子、矮靠栏。照中国新闻网 2026-04-07 刊出的实拍，尺寸目测"""
    from build import RTILE
    RED, COL, WT = tile, (.78, .58, .50, .55), (.86, .85, .83, .6)
    W = lambda a, q, h: (c[0] + q * math.cos(a), y + h, c[1] + q * math.sin(a))
    ca = [math.tau * i / n for i in range(n)]
    for a in ca:
        x, _, z = W(a, r * .86, 0)
        for t in (0, math.pi / 4):
            o.s.box('flat', (x, y + 1.5, z), (.19, 3.0, .19), t, C=COL)
        o.post.append((x, y, z, .13, 3))
    R0, NR, NA = r * 1.34, 6, 6

    def pt(i, u, v):
        """i 面、u 沿檐口 0–1、v 从尖顶 0 到檐口 1；越靠角越长越翘"""
        e = abs(2 * u - 1)
        a, b = ca[i], ca[i] + math.tau / n
        x, z = math.cos(a) * (1 - u) + math.cos(b) * u, math.sin(a) * (1 - u) + math.sin(b) * u
        q = R0 * v * (1 + .13 * e ** 4 * v ** 3)
        return (c[0] + x * q, y + 2.86 + 2.75 * (1 - v) ** 1.75 + .72 * e ** 4 * v ** 4, c[1] + z * q)
    for i in range(n):
        for j in range(NR):
            for k in range(NA):
                v0, v1, u0, u1 = .03 + .97 * j / NR, .03 + .97 * (j + 1) / NR, k / NA, (k + 1) / NA
                q = [pt(i, u0, v0), pt(i, u1, v0), pt(i, u1, v1), pt(i, u0, v1)]
                nn = np.cross(np.subtract(q[2], q[0]), np.subtract(q[1], q[3]))
                if nn[1] < 0:
                    q, nn = q[::-1], -nn
                nn = nn / np.linalg.norm(nn)
                uv = [((p[0] - c[0]) * -math.sin(ca[i] + math.pi / n) + (p[2] - c[1]) * math.cos(ca[i] + math.pi / n), math.dist(p, (c[0], y + 5.6, c[1]))) for p in q]
                o.s.quad('facade', *q, uv=uv, n=tuple(nn), UV2=(RTILE, 0), C=RED, U0=(10, 3, 3, .5))
                o.s.quad('flat', *q[::-1], n=tuple(-nn), C=(.62, .60, .58, .8))
        for j in range(NR):                                       # 六条戗脊，一直挑到翘角外
            a, b = pt(i, 0, .05 + .95 * j / NR), pt(i, 0, .05 + .95 * (j + 1) / NR)
            t = (-math.sin(ca[i]) * .075, math.cos(ca[i]) * .075)
            top = [(p[0], p[1] + .15, p[2]) for p in (a, b)]
            for sg in (1, -1):
                L0, L1 = (a[0] + t[0] * sg, a[1], a[2] + t[1] * sg), (b[0] + t[0] * sg, b[1], b[2] + t[1] * sg)
                q = [top[0], top[1], L1, L0] if sg < 0 else [L0, L1, top[1], top[0]]
                o.s.quad('flat', *q, n=(t[0] * sg * 9, .7, t[1] * sg * 9), C=(.42, .06, .07, .6))
                o.s.quad('flat', *q[::-1], n=(t[0] * sg * 9, .7, t[1] * sg * 9), C=(.42, .06, .07, .6))
    for i in range(n):
        a, b = W(ca[i], r * .9, 0), W(ca[(i + 1) % n], r * .9, 0)
        m, d, yw = ((a[0] + b[0]) / 2, (a[2] + b[2]) / 2), math.dist(a, b), math.atan2(b[2] - a[2], b[0] - a[0])
        o.s.box('flat', (m[0], y + 2.86, m[1]), (d, .42, .08), yw, bottom=True, C=WT)
        o.s.box('flat', (m[0], y + 2.52, m[1]), (d, .07, .07), yw, bottom=True, C=(.45, .16, .13, .6))
        if i in shut:                                             # 坐凳和靠栏
            o.s.box('flat', (m[0], y + .42, m[1]), (d * .86, .09, .36), yw, bottom=True, C=(.70, .67, .63, .7))
            o.s.box('flat', (m[0], y + .20, m[1]), (d * .80, .40, .10), yw, C=(.70, .67, .63, .7))
            o.s.box('flat', (m[0], y + .86, m[1]), (d * .92, .07, .08), yw, bottom=True, C=(.74, .60, .55, .6))
            for k in range(7):
                f = (k + .5) / 7 - .5
                o.s.box('flat', (m[0] + math.cos(yw) * f * d * .9, y + .64, m[1] + math.sin(yw) * f * d * .9), (.045, .40, .045), yw, C=(.74, .60, .55, .6))
            o.solid((m[0], y + .5, m[1]), (d, 1.0, .3), yw)
    for w, h, q in ((.30, .22, 5.55), (.20, .45, 5.85), (.27, .10, 6.1)):
        for t in (0, math.pi / 4):
            o.s.box('flat', (c[0], y + q, c[1]), (w, h, w), t, bottom=True, C=(.46, .06, .07, .5))


def islands(o):
    ST = dict(C=(.70, .69, .65), **wallk(GRANITE))
    rng = random.Random(8)

    def land(p, y, mat):
        p = G.pos(p)
        wl = y - .62
        v, t = G.triangulate(p)
        if mat == 'grass':
            o.s.add('ground', [(x, y, z) for x, z in v], (0, 1, 0), v, t, U0=(7, 0, K, 0))
        else:
            o.s.add('facade', [(x, y, z) for x, z in v], (0, 1, 0), v, t, **ST)
        o.col.append(np.array([(v[i][0], y, v[i][1]) for q in t for i in q], float))
        for c, a in zip(p, p[1:] + p[:1]):
            d = math.dist(a, c)
            nn = (-(c[1] - a[1]) / d, (c[0] - a[0]) / d)
            o.s.quad('facade', (a[0], y, a[1]), (c[0], y, c[1]), (c[0], wl - .3, c[1]), (a[0], wl - .3, a[1]), uv=((0, .9), (d, .9), (d, 0), (0, 0)), n=(nn[0], 0, nn[1]), **ST)
            m = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
            if not any(G.seg_dist_open(ln, m) < 1.5 for ln, _ in BRIDGE):
                o._wall(a, c, wl - 1, y + 3)
    # 湖心亭的台子
    y = lakey(o, L.PONDS[0]) + .62
    P = [(PAV_W[0] + 3.4 * math.cos(math.tau * i / 12), PAV_W[1] + 3.4 * math.sin(math.tau * i / 12)) for i in range(12)]
    land(P, y, 'stone')
    # 西湖的台子上没有亭子（2025-03-30 新华社航拍）；一鉴亭在东湖
    # 东湖的岛：西南角是石台和亭子，其余种树
    y = lakey(o, L.PONDS[1]) + .62
    land(ISLE, y, 'grass')
    c = (578.4, -103.2)
    v = [(c[0] + 3.3 * math.cos(math.tau * i / 6 + .5), c[1] + 3.3 * math.sin(math.tau * i / 6 + .5)) for i in range(6)]
    o.s.add('facade', [(x, y + .03, z) for x, z in v], (0, 1, 0), v, [(0, i, i + 1) if np.cross((v[i + 1][0] - v[0][0], 0, v[i + 1][1] - v[0][1]), (v[i][0] - v[0][0], 0, v[i][1] - v[0][1]))[1] < 0 else (0, i + 1, i) for i in range(1, 5)], **ST)
    for a, b in (((576.5, -110.5), (578.5, -105)), ((588.5, -107), (580.5, -104.2))):
        d = math.dist(a, b)
        o.s.box('facade', ((a[0] + b[0]) / 2, y - .03, (a[1] + b[1]) / 2), (d, .1, 1.5), math.atan2(b[1] - a[1], b[0] - a[0]), C=(.66, .62, .56), **wallk(GRANITE))
    pavilion(o, c, y + .03, 2.4, shut=(0, 1, 2, 3))
    T = [('osm', 585.5, -110, .95), ('camphor', 586.5, -103.4, .8), ('osm', 583, -100, 1.0), ('osm', 581.5, -110.3, .9)]
    for k, x, z, s in T:
        o.put('t_' + k, x, y, z, rng.uniform(0, 6), s, (.9, .98, .82))
        o.post.append((x, y, z, .16, 2.4))
    for _ in range(16):
        x, z = rng.uniform(581, 589), rng.uniform(-111.5, -98.5)
        if G.inside(G.grow([G.pos(ISLE)], -.8), [(x, z)])[0] and G.seg_dist_open([(588.5, -107), (580.5, -104.2)], (x, z)) > 1.3 and G.seg_dist_open([(576.5, -110.5), (578.5, -105)], (x, z)) > 1.4:
            o.put('bush', x, y - .05, z, rng.uniform(0, 3), (rng.uniform(.8, 1.4), rng.uniform(.5, .9), 1.0), (.85, 1, .7))
    # 东湖中间的小石岛（人上不去）
    x0, z0 = 568.5, -89.5
    for i in range(22):
        a, d = rng.uniform(0, 6.28), 2.6 * math.sqrt(rng.random())
        s = rng.uniform(.7, 1.6)
        g_ = rng.uniform(.40, .55)
        H.rock(o, x0 + math.cos(a) * d, y - .9, z0 + math.sin(a) * d * 1.2, s * .8, .9 + (2.6 - d) * .4, rng)
    for i in range(6):
        o.put('bush', x0 + rng.uniform(-1.4, 1.4), y - .1, z0 + rng.uniform(-1.6, 1.6), rng.uniform(0, 3), (1.2, rng.uniform(.8, 1.3), 1.1), (.85, 1, .7))


def track(o):
    g = o.g
    r = [tuple(p) for p in L.TRACK_IN]
    r = G.pos(r[:-1] if r[0] == r[-1] else r)
    for k in range(9):                                            # 8 条道，每道 1.22 米
        for p in G.grow([r], .3 + 1.22 * k, 'round')[:1]:
            ring(o, G.resample(p + p[:1], 3.0)[:-1], .06)
    F = Fr(334.5, 289.3, 86.1)                                    # 长轴朝南
    a, b = 52.3, 32.8                                             # 场地约 105×66 米，2026-03-13 卫星图上量
    LW = .12
    F.rect(o, -a, -b, a, b, LW)
    seg(o, F(0, -b), F(0, b), LW)
    F.arc(o, 0, 0, 9.15, 0, 2 * math.pi, LW, 40)
    for s in (-1, 1):
        F.rect(o, s * a, -20.16, s * (a - 16.5), 20.16, LW)
        F.rect(o, s * a, -9.16, s * (a - 5.5), 9.16, LW)
        t = math.acos(5.5 / 9.15)
        c = 0 if s < 0 else math.pi
        F.arc(o, s * (a - 11), 0, 9.15, c - t, c + t, LW, 14)
        y = g.y1(*F(s * a, 0)) + K
        for e in (-3.66, 3.66):                                   # 球门 7.32×2.44
            x, z = F(s * a, e)
            o.s.box('flat', (x, y + 1.22, z), (.12, 2.44, .12), F.a, C=(.92, .92, .92, .4))
            o.post.append((x, y, z, .08, 2.44))
            x, z = F(s * (a + .9), e)
            o.s.box('flat', (x, y + .06, z), (1.8, .06, .06), F.a, C=(.86, .86, .86, .4))
        x, z = F(s * a, 0)
        o.s.box('flat', (x, y + 2.44, z), (.12, .12, 7.44), F.a, bottom=True, C=(.92, .92, .92, .4))
    import family
    family.stand(o)


def courts(o):
    g = o.g

    def basket(F, C):
        F.fill(o, -14, -7.5, 14, 7.5, C, .018)
        F.rect(o, -14, -7.5, 14, 7.5)
        seg(o, F(0, -7.5), F(0, 7.5), .06)
        F.arc(o, 0, 0, 1.8, 0, 2 * math.pi)
        for s in (-1, 1):
            F.fill(o, s * 14, -2.45, s * 8.2, 2.45, (.60, .14, .10, .85), .024)
            F.rect(o, s * 14, -2.45, s * 8.2, 2.45)
            c = 0 if s < 0 else math.pi
            t = math.acos(.02)
            F.arc(o, s * 12.42, 0, 6.6, c - t, c + t)
            x, z = F(s * 12.84, 0)
            y = g.y1(x, z) + K
            q = F(s * 12.84 - s, 0)
            o.put('hoop', x, y, z, math.atan2(-(q[0] - x), -(q[1] - z)) + math.pi, 1)
            b = F(s * 7.84, 0)
            o.spots.append(('ball', round(b[0], 2), round(y, 2), round(b[1], 2), math.atan2(-(x - b[0]), -(z - b[1]))))
            c = F(s * 14.0, 0)
            o.solid((c[0], y + 1.2, c[1]), (1.4, 2.4, 1.0), F.a)

    def net(F, ln, h, post):
        x, z = F(0, 0)
        y = g.y1(x, z) + K
        yaw = F.a + math.pi / 2
        o.s.box('flat', (x, y + h, z), (ln, .06, .03), yaw, bottom=True, C=(.92, .92, .90, .6))
        for k in range(5):
            o.s.box('flat', (x, y + h * (k + .5) / 5.5, z), (ln, .012, .012), yaw, C=(.03, .03, .03, .8))
        for k in range(int(ln / .4)):
            c = F(0, -ln / 2 + (k + .5) * .4)
            o.s.box('flat', (c[0], y + h / 2, c[1]), (.012, h, .012), yaw, C=(.03, .03, .03, .8))
        for s in (-1, 1):
            c = F(0, s * ln / 2)
            o.s.box('flat', (c[0], y + post / 2, c[1]), (.08, post, .08), yaw, C=(.06, .22, .16, .5))
        o.solid((x, y + h / 2, z), (ln, h, .1), yaw)

    def tennis(F):
        F.fill(o, -11.9, -5.5, 11.9, 5.5, (.05, .16, .34, .8), .018)
        F.rect(o, -11.885, -5.485, 11.885, 5.485)
        for v in (-4.115, 4.115):
            seg(o, F(-11.885, v), F(11.885, v), .06)
        for u in (-6.4, 6.4):
            seg(o, F(u, -4.115), F(u, 4.115), .06)
        seg(o, F(-6.4, 0), F(6.4, 0), .06)
        net(F, 12.4, .95, 1.07)

    def badminton(F):
        F.rect(o, -6.7, -3.05, 6.7, 3.05, .05)
        for v in (-2.59, 2.59):
            seg(o, F(-6.7, v), F(6.7, v), .05)
        for u in (-5.94, -1.98, 1.98, 5.94):
            seg(o, F(u, -3.05), F(u, 3.05), .05)
        for s in (-1, 1):
            seg(o, F(s * 1.98, 0), F(s * 6.7, 0), .05)
        net(F, 6.1, 1.5, 1.55)
    GR = (.05, .24, .13, .85)
    for x in (316.4, 332.8):
        basket(Fr(x, 402.8, 90), GR)
    for x in (346.0, 363.0, 380.0):
        basket(Fr(x, 442.0 - (x - 346) * .06, 87), GR)
    for x, z in ((404.8, 424), (421.6, 423), (408.6, 461.5), (425.4, 460.5)):
        tennis(Fr(x, z, 86))
    tennis(Fr(376, 474.5, -4))
    basket(Fr(738, 536, -4), GR)                                  # 物质科学教研楼 B、C 之间的场地，画线是推断的
    for i in range(4):
        badminton(Fr(361.5 + i * 10.4, 181.6 + i * 2.8, 105))


def gates(o):
    import east_art
    east_art.build(o)
    east_art.press(o)
    g = o.g
    WT = (.84, .84, .82)
    # 老北门：浅米色门架，朝北（颜色见 2026-09-11 光明网“浅米色……复刻老北门”；已是文物，不走机动车）
    CR = (.88, .82, .69)
    zc, y = -177.5, max(g.y1(519, -177.5), g.y1(538, -177.5)) + K
    for x in (519.2, 522.6, 534.6, 538.0):
        yy = g.y1(x, zc) + K
        o.s.box('facade', (x, (yy + y + 5.2) / 2 - .2, zc), (1.1, y + 5.2 - yy + .4, 1.5), 0, C=CR, **wallk(TILE))
        o.solid((x, yy + 2.5, zc), (1.1, 5.4, 1.5))
    o.s.box('facade', (528.6, y + 5.9, zc), (21.4, 1.5, 1.9), 0, bottom=True, C=CR, **wallk(TILE))
    o.s.box('flat', (528.6, y + 6.72, zc), (22.2, .18, 2.5), 0, bottom=True, C=(.60, .60, .58, .6))
    sign(o, 'gate', (528.6, y + 5.9, zc - .97), (0, -1), 1.15, 12)
    # 爬墙藤：梁顶一溜，东头两根柱之间垂到地（家长论坛 2021-07-20 照片 82、83；字直接贴在梁上，没有匾）
    rng = random.Random(82)
    for i in range(13):
        x = 518.6 + i * 1.72
        k = 1.0 if x > 532 else .45
        for sg, yw in ((-1, math.pi), (1, 0)):
            if rng.random() < k:
                o.put('ivy', x, y + 6.55 - (.35 if x > 533 else 0), zc + sg * 1.0, yw, (1.0, .42 + .5 * (x > 533), 1), (.85, 1, .75))
    for i in range(3):
        for j in range(4):
            for yw in (0, math.pi):
                if rng.random() < .85:
                    o.put('ivy', 535.5 + i * .85, y + .7 + j * 1.45, zc + (.12 if yw == 0 else -.12), yw, (.62, .85, 1), (.8, 1, .75))
    # 北门（黄山路）
    zc = -270
    for x in (628.5, 643.0):
        yy = g.y1(x, zc) + K
        o.s.box('facade', (x, yy + 2.2, zc), (2.2, 5.2, 1.4), 0, C=(.70, .70, .68), **wallk(GRANITE))
        o.s.box('flat', (x, yy + 4.9, zc), (2.6, .2, 1.8), 0, bottom=True, C=(.16, .16, .17, .5))
        o.solid((x, yy + 2.4, zc), (2.2, 5, 1.4))
    yy = g.y1(643, zc) + K
    sign(o, 'num_e', (643.0, yy + 3.2, zc - .72), (0, -1), .8, 2.0)
    booth(o, (643.6, -263), 0)
    boom(o, 641.0, -265, g.y1(641, -265) + K, math.pi, 4.4)
    # 行政楼南门廊：六根方柱
    F = Fr(619.2, 277.6, -4)
    y = g.y1(619, 279) + K
    for i in range(6):
        x, z = F(-5.0 + i * 2.0, 0)
        o.s.box('facade', (x, y + 5.2, z), (.6, 10.8, .6), F.a, C=WT, **wallk(TILE))
        o.solid((x, y + 2, z), (.6, 4, .6), F.a)
    x, z = F(0, -.2)
    o.s.box('facade', (x, y + 11.0, z), (12.4, 1.2, 1.8), F.a, bottom=True, C=WT, **wallk(TILE))
    for i in range(3):
        x, z = F(0, 1.6 - i * .4)
        o.s.box('facade', (x, y - .2 + i * .16, z), (13.2, .5, 2.4), F.a, C=(.74, .73, .70), **wallk(GRANITE))
    # 校史馆北门：灰墙、深红木门、门上一块匾（2023 年前后的照片，尺寸近似）
    F = Fr(624.8, 347.4, -4)
    x, z = F(0, -8.4)
    y = g.y1(x, z) + K
    GR = dict(C=(.52, .51, .48), **wallk(GRANITE))
    for u in (-4.2, -1.9, 1.9, 4.2):
        x, z = F(u, -8.9)
        o.s.box('facade', (x, y + 1.7, z), (.55, 3.8, .55), F.a, **GR)
        o.solid((x, y + 1.7, z), (.55, 3.8, .55), F.a)
    x, z = F(0, -8.3)
    o.s.box('facade', (x, y + 3.75, z), (9.6, .5, 1.9), F.a, bottom=True, **GR)
    for u, w in ((-3.05, 1.7), (-.62, 1.2), (.62, 1.2), (3.05, 1.7)):
        x, z = F(u, -7.62)
        o.s.box('flat', (x, y + 1.6, z), (w, 2.9, .12), F.a, C=(.26, .03, .04, .4))
    for i in range(2):
        x, z = F(0, -9.2 - i * .4)
        o.s.box('facade', (x, y + .05 - i * .15, z), (10.4, .3, 1.6), F.a, C=(.66, .65, .62), **wallk(GRANITE))
    x, z = F(0, -9.28)
    sign(o, 'xsg', (x, y + 3.75, z), (math.sin(math.radians(-4)), -math.cos(math.radians(-4))), .46, 3)
    from m19 import gate_se
    gate_se(o)
    # 中直路下去的通道口：指路牌
    for (x, z), key, n in (((461.0, 47.4), 'to_mid', (1, 0)),):
        y = g.y1(x, z) + K
        for d in (-1.1, 1.1):
            o.s.box('flat', (x, y + 1.3, z + d), (.08, 2.6, .08), 0, C=(.55, .57, .60, .4))
        o.s.box('flat', (x, y + 2.1, z), (.06, .8, 2.7), 0, bottom=True, C=(.07, .24, .50, .5))
        sign(o, key, (x + .04, y + 2.1, z), n, .62, 2.6)
        o.solid((x, y + 1.3, z), (.2, 2.6, 2.4))


def carport(o, st):
    """西北角一长排白色膜结构车棚：每 6 米一顶，中间起尖（2026-03-13 卫星图；高度目测）"""
    g = o.g
    W = (.90, .90, .88, .7)
    z0, z1, n, d = -105.6, -99.6, 11, 6.05
    zc = (z0 + z1) / 2
    for i in range(n):
        x0, x1 = -161 + i * d, -161 + (i + 1) * d
        y = max(g.y1(x, z) for x in (x0, x1) for z in (z0, z1)) + K
        A = [(x0, y + 2.5, z0), (x1, y + 2.5, z0), (x1, y + 2.5, z1), (x0, y + 2.5, z1)]
        t = ((x0 + x1) / 2, y + 3.7, zc)
        for j in range(4):
            p, q = A[j], A[(j + 1) % 4]
            m = tuple((p[k] + q[k]) / 2 for k in range(3))
            nn = np.cross(np.subtract(q, p), np.subtract(t, p))
            nn = nn / np.linalg.norm(nn) * (1 if nn[1] > 0 else -1)
            for f in ((p, m, t, t), (m, q, t, t)):
                f = f if np.dot(np.cross(np.subtract(f[2], f[0]), np.subtract(f[1], f[0])), nn) > 0 else (f[1], f[0], f[2], f[3])
                o.s.quad('flat', *f, n=tuple(nn), C=W)
                o.s.quad('flat', f[1], f[0], f[2], f[3], n=tuple(-nn), C=(.74, .74, .73, .8))
        for x in (x0, x1) if i == n - 1 else (x0,):
            yy = g.y1(x, z0 + .4) + K
            o.s.box('flat', (x, (yy + y + 2.5) / 2, z0 + .4), (.14, y + 2.5 - yy, .14), 0, C=(.80, .80, .80, .5))
            o.solid((x, yy + 1.2, z0 + .4), (.16, 2.5, .16))
        for x in ((x0 * 3 + x1) / 4, (x0 + 3 * x1) / 4):
            if (i * 7 + int(x)) % 5 < 3 and st.free(x, zc, .9):
                st.car(x, zc + .2, 0, K)


def parking(o, st):
    """停车场：照卫星图成排停。官方三维图和卫星图里这两块都是满的，这里停六成"""
    rng = random.Random(21)
    g = o.g
    PW = (.86, .87, .86, .6)

    def row(x0, z0, x1, z1, yaw, p):
        d = math.dist((x0, z0), (x1, z1))
        n = int(d / 2.6)
        t = ((x1 - x0) / d, (z1 - z0) / d)
        f = (math.sin(yaw), math.cos(yaw))
        for i in range(n + 1):
            c = (x0 + t[0] * i * 2.6, z0 + t[1] * i * 2.6)
            seg(o, (c[0] - f[0] * 2.5, c[1] - f[1] * 2.5), (c[0] + f[0] * 2.5, c[1] + f[1] * 2.5), .1, PW, .012)
            if i < n and rng.random() < p:
                c = (c[0] + t[0] * 1.3, c[1] + t[1] * 1.3)
                if st.free(c[0], c[1], 1.0):
                    st.car(c[0], c[1], yaw + (math.pi if rng.random() < .4 else 0), K)
    a = math.radians(4)
    # 行列位置和停放比例照 2026-03-13 卫星图：中间六排几乎停满，两头零星
    for z, x0, x1, p in ((136.4, 380, 459, .35), (150.0, 380, 404, .75), (143.6, 409, 457, .92), (149.2, 409, 457, .92), (159.4, 411, 457, .92), (165.0, 411, 457, .92), (176.0, 412, 458, .92), (181.6, 412, 458, .92)):
        row(x0, z + (424 - x0) * .07, x1, z - (x1 - 424) * .07, a, p)
    for z, p in ((205.0, .85), (210.6, .85), (219.4, .7)):
        row(418, z + 1.6, 453, z - .9, a, p)
    row(459.6, 199, 460.6, 214.5, a + math.pi / 2, .8)
    for i in range(16):                                           # 北门两块工地中间的小路，南边靠一排车
        if i not in (4, 9, 14):
            st.car(77 + i * 5.7, -198.4, math.pi / 2, K)
    for xa, za, xb, zb in ((543, -235, 605, -249), (555, -226.5, 605, -237.8), (555, -221, 605, -232.3), (552, -206, 605, -218)):      # 北门停车场（2026-03-13 卫星图）
        row(xa, za, xb, zb, .222, .75)
    for z in (505.5, 518.5):                                      # 理化一带：中央草坪北、西、东三块（排法近似）
        row(504, z, 567, z, 0, .55)
    for x in (489.4, 505.0):                                      # 礼堂东门外两排（2026-03-13 卫星图）
        row(x, 512, x, 564, math.pi / 2, .7)
    for x in (573.6, 587.9):
        row(x, 535, x, 562, math.pi / 2, .5)
    row(555, -35.7, 602, -39.0, .07, .75)                            # 瀚海路北侧两段垂直停车位（2026-03-13 卫星图）
    row(638, -41.9, 688, -45.4, .06, .75)
    # 中校区西北角的停车场和医学楼东边的小停车场（2026-03-13 卫星图）
    for z in (-166, -150, -143.5, -133.5):
        row(-90, z, -58, z, 0, .6)
    row(-97, -73, -84, -75, 0, .6)
    carport(o, st)
    for z in (-19.5, -11.5, -7, -3.4, .4, 5.4, 9.2, 13.2):         # 校车：一排停在车库东门口（2026-03-13 卫星图）
        c = (429.6, z)
        x = c[0]
        y = g.y1(*c) + K
        z = c[1]
        dk = (.05, .07, .09, .1)
        o.s.box('flat', (x, y + 1.72, z), (10.4, 2.5, 2.36), 0, bottom=True, C=(.86, .87, .88, .3))
        o.s.box('flat', (x, y + 3.03, z), (9.9, .14, 2.1), 0, C=(.82, .83, .84, .4))
        o.s.box('flat', (x - 1.4, y + 3.16, z), (2.6, .2, 1.5), 0, C=(.78, .79, .80, .5))      # 车顶空调
        o.s.box('flat', (x, y + .95, z), (10.42, .22, 2.38), 0, C=(.10, .24, .56, .4))
        for i in range(7):                                       # 侧窗一格一格的
            o.s.box('flat', (x - 4.2 + i * 1.32, y + 2.14, z), (1.24, .88, 2.39), 0, C=dk)
        o.s.box('flat', (x + 5.2, y + 2.05, z), (.05, 1.3, 2.1), 0, C=dk)                    # 风挡、后窗、大灯、尾灯
        o.s.box('flat', (x - 5.2, y + 2.25, z), (.05, .8, 1.9), 0, C=dk)
        for u in (-.85, .85):
            o.s.box('flat', (x + 5.21, y + .85, z + u), (.05, .22, .42), 0, C=(.92, .92, .86, .15))
            o.s.box('flat', (x - 5.21, y + 1.0, z + u), (.05, .4, .2), 0, C=(.60, .05, .04, .3))
        for v in (-3.1, 3.2):                                    # 轮子
            for sd in (-1, 1):
                for q in range(16):
                    a0, a1 = q * math.pi / 8, (q + 1) * math.pi / 8
                    e = (x + v, y + .48, z + sd * 1.205)
                    P0 = (e[0] + .48 * math.cos(a0), e[1] + .48 * math.sin(a0), e[2])
                    P1 = (e[0] + .48 * math.cos(a1), e[1] + .48 * math.sin(a1), e[2])
                    h0 = (e[0] + .24 * math.cos(a0), e[1] + .24 * math.sin(a0), e[2])
                    h1 = (e[0] + .24 * math.cos(a1), e[1] + .24 * math.sin(a1), e[2])
                    o.s.quad('flat', *((P1, P0, h0, h1) if sd > 0 else (P0, P1, h1, h0)), n=(0, 0, sd), C=(.03, .03, .03, .9))
                    o.s.quad('flat', *((h1, h0, e, e) if sd > 0 else (h0, h1, e, e)), n=(0, 0, sd), C=(.45, .46, .47, .4))
        o.solid((x, y + 1.6, c[1]), (10.6, 3.0, 2.4))


def science(o):
    """理化大楼屋顶：两个中庭的白色屋面、南楼上的小圆顶（都照卫星图，高度近似）"""
    a = math.radians(-3.98)
    W = lambda x, z: (594 + (x - 594) * math.cos(a) - (z - 654) * math.sin(a), 654 + (x - 594) * math.sin(a) + (z - 654) * math.cos(a))
    y0 = next(b['y0'] for b in L.BLD if b['name'] == '理化大楼')
    top = next(b['ytop'] for b in L.BLD if b['n'] == 2 and b['c'] == (.74, .73, .70)) - .4
    for x0, x1 in ((556, 579), (610, 633)):
        n = 6
        for i in range(n):
            x, z = W(x0 + (i + .5) * (x1 - x0) / n, 640.0)
            o.s.box('flat', (x, top + .9 + (.5 if i % 2 else 0), z), ((x1 - x0) / n - .15, .5, 31), a, bottom=True, C=(.90, .91, .92, .35))
            o.s.box('glass', (x, top + .55, z), ((x1 - x0) / n - .3, .5, 30.6), a)
    y = y0 + 4.4 + 17 * 3.8
    c = W(590, 672)
    for i in range(6):                                            # 圆顶
        t0, t1 = i * math.pi / 12, (i + 1) * math.pi / 12
        r = 4.2 * math.cos((t0 + t1) / 2)
        for k in range(8):
            o.s.box('flat', (c[0], y + 2.0 + 4.2 * (math.sin(t0) + math.sin(t1)) / 2, c[1]), (r * 2, 4.2 * (math.sin(t1) - math.sin(t0)) + .02, r * 2 * math.tan(math.pi / 16)), k * math.pi / 8, C=(.90, .91, .92, .3))
    for k in range(8):
        o.s.box('flat', (c[0], y + 1.0, c[1]), (7.6, 2.0, 7.6 * math.tan(math.pi / 16)), k * math.pi / 8, C=(.76, .76, .75, .6))


def build(o, st):
    science(o)
    ponds(o)
    track(o)
    courts(o)
    import monument
    monument.square(o)
    import family
    family.build(o)
    import plaza
    plaza.build(o, st)
    import shops
    shops.build(o, st)
    gates(o)
    parking(o, st)
