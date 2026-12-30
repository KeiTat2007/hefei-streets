"""单独建模的地标。造型参照公开的航拍图和街景目测，尺寸为近似值。"""
import json
import math
import os
import random
import numpy as np
from scipy.ndimage import gaussian_filter1d
import geo as G
import layout as L
from build import fq, building, roof, parapet, BLANK, WIN, RIBBON, CURTAIN, TEACH, STONE, PLASTER, TILE, BRICK, GRANITE, CONC, PAINT, RTILE, METAL

K = L.KERB
SIGN = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/signs.json', encoding='utf8'))
STEEL = (.52, .54, .56, .45)
DARK = (.12, .125, .13, .5)
WHITE = (.84, .84, .82, .6)


def rock(o, x, y, z, r, h, rng):
    """一块不规则的石头：y 是底，r 半径，h 高"""
    n, rows = 7, ((1.0, 0), (1.05, .35), (.78, .72), (.30, 1.0))
    c = rng.uniform(.20, .33)
    sq, a0 = rng.uniform(.6, 1.0), rng.uniform(0, 6.28)
    dx, dz = rng.uniform(-.25, .25) * r, rng.uniform(-.25, .25) * r
    P = []
    for f, t in rows:
        P.append([])
        for i in range(n):
            a = math.tau * i / n
            k = r * f * rng.uniform(.78, 1.18)
            u, v = k * math.cos(a), k * math.sin(a) * sq
            P[-1].append(np.array([x + dx * t + u * math.cos(a0) - v * math.sin(a0), y + h * min(1.05, t * rng.uniform(.85, 1.12)), z + dz * t + u * math.sin(a0) + v * math.cos(a0)]))
    m = np.array([x, y + h * .4, z])

    def tri(*q):
        nn = np.cross(q[2] - q[0], q[1] - q[0])
        if nn @ (sum(q) / 3 - m) < 0:
            q, nn = q[::-1], -nn
        nn = nn / max(np.linalg.norm(nn), 1e-9)
        t = c * rng.uniform(.86, 1.12)
        o.s.add('flat', q, nn, (0, 0), [(0, 1, 2)], C=(t, t * .98, t * .92, .9))
    for j in range(len(rows) - 1):
        for i in range(n):
            a, b, d, e = P[j][i], P[j][(i + 1) % n], P[j + 1][(i + 1) % n], P[j + 1][i]
            tri(a, b, d)
            tri(a, d, e)
    for i in range(1, n - 1):
        tri(P[-1][0], P[-1][i], P[-1][i + 1])


def column(o, x, z, y0, y1, r, C, n=16):
    """圆柱"""
    A = [math.tau * i / n for i in range(n + 1)]
    P, N, T = [], [], []
    for a in A:
        for y in (y1, y0):
            P.append((x + r * math.cos(a), y, z + r * math.sin(a)))
            N.append((math.cos(a), 0, math.sin(a)))
    for i in range(n):
        T += [(2 * i, 2 * i + 1, 2 * i + 2), (2 * i + 1, 2 * i + 3, 2 * i + 2)]
    nn = np.cross(np.subtract(P[T[0][2]], P[T[0][0]]), np.subtract(P[T[0][1]], P[T[0][0]]))
    if nn @ np.array(N[0]) < 0:
        T = [(a, c, b) for a, b, c in T]
    o.s.add('flat', P, N, (0, 0), T, C=C)


def sign(o, key, c, n, h, maxw=None, fill=None, mat='sign'):
    """贴一块招牌。c 中心，n 朝外方向，h 高；fill 为总宽时两侧用底色补齐"""
    u0, v0, u1, v1, asp, _ = SIGN[key]
    w = h * asp
    if maxw and w > maxw:
        h, w = maxw / asp, maxw
    if fill and w > fill:
        h2 = h
        w = fill
    t = (n[1], -n[0])
    y0, y1 = c[1] - h / 2, c[1] + h / 2

    def q(a, b, ua, ub):
        A, B = (c[0] + t[0] * a, c[2] + t[1] * a), (c[0] + t[0] * b, c[2] + t[1] * b)
        o.s.quad(mat, (A[0], y1, A[1]), (B[0], y1, B[1]), (B[0], y0, B[1]), (A[0], y0, A[1]), uv=((ua, v0), (ub, v0), (ub, v1), (ua, v1)), n=(n[0], 0, n[1]))
    q(-w / 2, w / 2, u0, u1)
    if fill and fill > w + .02:
        e = (u1 - u0) * .012
        q(-fill / 2, -w / 2, u0 + e, u0 + e * 1.2)
        q(w / 2, fill / 2, u1 - e * 1.2, u1 - e)
    return w, h


def frustum(o, mat, c, yaw, a, b, y0, y1, **k):
    """下底 a=(宽,深)，上底 b"""
    cs, sn = math.cos(yaw), math.sin(yaw)
    P = lambda x, z, y: (c[0] + x * cs - z * sn, y, c[1] + x * sn + z * cs)
    lo = [P(sx * a[0] / 2, sz * a[1] / 2, y0) for sx, sz in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    hi = [P(sx * b[0] / 2, sz * b[1] / 2, y1) for sx, sz in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    for i in range(4):
        j = (i + 1) % 4
        w = math.dist(lo[i], lo[j])
        o.s.quad(mat, hi[i], hi[j], lo[j], lo[i], uv=((0, y1 - y0), (w, y1 - y0), (w, 0), (0, 0)), **k)
    o.s.quad(mat, hi[3], hi[2], hi[1], hi[0], n=(0, 1, 0), **k)


CK = dict(UV2=(CONC, 0), U0=(BLANK, 3, 3, .5))


def wallk(layer, seed=.5):
    return dict(UV2=(layer, 0), U0=(BLANK, 3, 3, seed))


# ---------- 高架 ----------
def viaduct(o, info, axis=None, medk='medJ', hw=11.6):
    g = o.g
    ax = G.resample(axis or L.JAX, 7.0)
    P = np.array(ax)
    y = gaussian_filter1d(g.y(P), 9, mode='nearest') + 8.9
    y = np.maximum(y, gaussian_filter1d(np.maximum(y, g.y(P) + 8.3), 3))
    t, n = G.normals(ax)
    sec = [(11.6, 1.05), (11.6, -.35), (5.6, -.95), (4.5, -2.3), (-4.5, -2.3), (-5.6, -.95), (-11.6, -.35), (-11.6, 1.05), (-11.25, 1.05), (-11.25, 0), (-.3, 0), (-.3, .8), (.3, .8), (.3, 0), (11.25, 0), (11.25, 1.05)]
    HW = [hw] * len(ax) if axis else [float(L.jhw(p[1])) for p in ax]
    HE = HW if axis else [float(L.jhe(p[1])) for p in ax]                   # 负的一侧（东）：匝道另做
    SEC = [[(a + math.copysign((h if a > 0 else e) - 11.6, a) if abs(a) > 5 else a, b) for a, b in sec] for h, e in zip(HW, HE)]      # 桥面宽窄不一：两边往外挪
    s = G.cum(ax)
    m = len(sec)
    for i in range(len(ax) - 1):
        if not (L.FULL[1] + 4 < ax[i][1] < L.FULL[3] - 4):
            continue
        for j in range(m):
            (a, da), (b, db) = SEC[i][j], SEC[i][(j + 1) % m]
            a1, b1 = SEC[i + 1][j][0], SEC[i + 1][(j + 1) % m][0]
            q = [(P[i] + n[i] * a, y[i] + da), (P[i + 1] + n[i + 1] * a1, y[i + 1] + da), (P[i + 1] + n[i + 1] * b1, y[i + 1] + db), (P[i] + n[i] * b, y[i] + db)]
            V = [(p[0], h, p[1]) for p, h in q]
            top = da == 0 and db == 0
            w = math.hypot(a - b, da - db)
            c = (.50, .50, .51) if top else (.80, .80, .78)
            o.s.quad('facade', *V[::-1], uv=((s[i], w), (s[i + 1], w), (s[i + 1], 0), (s[i], 0)), C=c, UV2=(CONC, 0), U0=(BLANK, 3, 3, .5))
        # 栏杆
        for sd in (-1, 1):
            H_ = HW if sd > 0 else HE
            a = P[i] + n[i] * sd * (H_[i] - .18)
            b = P[i + 1] + n[i + 1] * sd * (H_[i + 1] - .18)
            m_ = (a + b) / 2
            o.s.box('flat', (m_[0], (y[i] + y[i + 1]) / 2 + 1.42, m_[1]), (math.dist(a, b) + .05, .07, .07), math.atan2(b[1] - a[1], b[0] - a[0]), bottom=True, C=(.72, .76, .80, .5))
    # 桥墩
    med = G.Mask(G.grow(info[medk], -1.6))
    if not axis:
        o.viad = [(float(p[0]), float(h), float(p[1])) for p, h in zip(P, y)]
    last = -99
    for i in range(len(ax)):
        if s[i] - last < 27 or not (L.FULL[1] + 20 < ax[i][1] < L.FULL[3] - 20):
            continue
        c = ax[i]
        yaw = math.atan2(n[i][1], n[i][0])
        if not all(med([(c[0] + n[i][0] * d, c[1] + n[i][1] * d)])[0] for d in (-2.5, 0, 2.5)):
            continue
        last = s[i]
        g0 = g.y1(*c)
        top = y[i] - 2.3
        if not axis and HW[i] > 13.5:                         # 宽的地方一排三根柱子
            for d in (-.62, .62):
                h_ = HW[i] if d > 0 else HE[i]
                q = (c[0] + n[i][0] * h_ * d, c[1] + n[i][1] * h_ * d)
                if med([q])[0]:
                    h0 = g.y1(*q)
                    frustum(o, 'facade', q, yaw, (2.2, 1.8), (2.2, 1.8), h0 - .4, y[i] - .55, C=(.78, .78, .76), **CK)
                    o.solid((q[0], h0 + 3, q[1]), (2.2, 6.5, 1.8), yaw)
        frustum(o, 'facade', c, yaw, (3.4, 2.0), (3.4, 2.0), g0 - .4, top - 2.4, C=(.78, .78, .76), **CK)
        frustum(o, 'facade', c, yaw, (3.4, 2.0), (8.4, 2.2), top - 2.4, top - .25, C=(.78, .78, .76), **CK)
        for k in range(3):
            o.s.box('flat', (c[0], g0 + .45 + k * .5, c[1]), (3.46, .25, 2.06), yaw, top=False, C=(.86, .66, .06, .7) if k % 2 == 0 else (.08, .08, .08, .7))
        o.solid((c[0], g0 + 3, c[1]), (3.4, 6.5, 2.0), yaw)
        # 墩边绿篱
        for d in (-6, 6):
            q = (c[0] + n[i][0] * d, c[1] + n[i][1] * d)
            if med([q])[0]:
                o.put('hedge', q[0], g.y1(*q) + K, q[1], math.atan2(-t[i][1], t[i][0]), (5, 1.1, 1.3), (.9, 1, .85))


def jramp(o):
    """金寨路高架东侧的下桥匝道。只是远景（走不到）：前半截两边挡土墙，抬高以后是单柱的窄桥。
    位置和宽度照 2026-03-13 卫星图；坡度和挡土墙到哪儿为止是推断"""
    g = o.g
    ax = G.resample([p for p in G.resample(L.JAX, 1.0) if L.JR[0] - 6 < p[1] < L.JR[1] + 4], 5.0)
    _, n = G.normals(ax)
    P = np.array(ax) - np.array(n) * L.JRO
    s = np.array(G.cum(ax))
    vx, vh = np.array([(p[0], p[2]) for p in o.viad]), np.array([p[1] for p in o.viad])
    top = float(vh[np.argmin(np.hypot(*(vx - np.array(ax[-1])).T))])
    gy = np.array([g.y1(*p) for p in P])
    u = np.clip(s / s[-1], 0, 1)
    e = .08                                                          # 两头的竖曲线
    r = np.where(u < e, u * u / (2 * e), np.where(u > 1 - e, 1 - e - (1 - u) ** 2 / (2 * e), u - e / 2)) / (1 - e)
    y = gy[0] + .06 + (top - .02 - gy[0] - .06) * r
    y = np.maximum(y, gy + .06)
    w = L.JRW / 2
    C, D, wall = (.80, .80, .78), (.50, .50, .51), y - gy < 4.6
    for i in range(len(ax) - 1):
        lo = [gy[j] - .4 for j in (i, i + 1)] if wall[i] else [y[j] - 1.15 for j in (i, i + 1)]
        sec = [(w, .9), (w, None), (-w, None), (-w, .9), (-w + .3, .9), (-w + .3, 0), (w - .3, 0), (w - .3, .9)]
        for j in range(8):
            (a, da), (b, db) = sec[j], sec[(j + 1) % 8]
            if da is None and db is None and wall[i]:
                continue
            h = lambda d, k: lo[k] if d is None else y[i + k] + d
            V = [(P[i] + n[i] * a, h(da, 0)), (P[i + 1] + n[i + 1] * a, h(da, 1)), (P[i + 1] + n[i + 1] * b, h(db, 1)), (P[i] + n[i] * b, h(db, 0))]
            V = [(float(p[0]), float(q), float(p[1])) for p, q in V]
            v = max(math.hypot(a - b, V[0][1] - V[3][1]), .1)
            o.s.quad('facade', *V[::-1], uv=((s[i], v), (s[i + 1], v), (s[i + 1], 0), (s[i], 0)), C=D if da == 0 and db == 0 else C, UV2=(CONC, 0), U0=(BLANK, 3, 3, .5))
        a, b = P[i], P[i + 1]
        yaw = math.atan2(b[1] - a[1], b[0] - a[0])
        for sd in (-1, 1):                                           # 边线
            q = (a + b) / 2 + np.array(n[i]) * sd * (w - .62)
            o.s.box('flat', (q[0], (y[i] + y[i + 1]) / 2 + .012, q[1]), (math.dist(a, b), .012, .13), yaw, C=(.85, .85, .83, .8))
        if not wall[i] and i % 5 == 0 and P[i][1] < 455:             # 单柱；再往南底下是车道，挑在主桥上
            frustum(o, 'facade', P[i], yaw, (1.4, 1.6), (1.4, 1.6), gy[i] - .4, y[i] - 1.1, C=(.78, .78, .76), **CK)
        if P[i][1] < 455 and i:                                      # 墙脚的绿篱，抬高以后种在桥底下
            q = P[i] - np.array(n[i]) * (w + .8 if wall[i] else 0)
            o.put('hedge', float(q[0]), g.y1(*q) + (.02 if wall[i] else K), float(q[1]), yaw, (5, 1.1, 1.3), (.9, 1, .85))


def brt(o, info):
    g = o.g
    for k, p in (('JE', (279, 168)), ('JW', (237, 163))):
        ln = L.ROADS[k]['line']
        _, _, a = G.project(ln, [p])
        (x, z), t = G.at(ln, float(a[0]))
        off = -(L.ROADS[k]['w'] / 2 + 2.0)
        nn = (t[1], -t[0])           # 朝分隔带里侧
        yaw = math.atan2(t[1], t[0])
        for i in range(-3, 4):
            (x, z), _ = G.at(ln, float(a[0]) + i * 6)
            c = (x - t[1] * off, z + t[0] * off)
            y = g.y1(*c) + K
            o.s.box('facade', (c[0], y + .02, c[1]), (6.05, .5, 3.4), yaw, C=(.80, .79, .76), **wallk(GRANITE))
            o.s.box('flat', (c[0], y + 3.45, c[1]), (6.05, .16, 4.0), yaw, bottom=True, C=(.88, .89, .90, .4))
            o.s.box('flat', (c[0] - t[1] * 1.98, y + 3.40, c[1] + t[0] * 1.98), (6.05, .42, .08), yaw, bottom=True, C=(.10, .28, .56, .4))
            o.s.box('flat', (c[0] + nn[0] * 1.3, y + 1.8, c[1] + nn[1] * 1.3), (.16, 3.3, .16), yaw, C=STEEL)
            q = (c[0] + nn[0] * 1.35, c[1] + nn[1] * 1.35)
            if i < 3:
                r = (q[0] + t[0] * 3, q[1] + t[1] * 3)
                o.s.box('glass', (r[0], y + 1.5, r[1]), (5.6, 1.9, .05), yaw)
            if i % 2 == 0:
                o.put('bench', c[0] + nn[0] * .7, y + .26, c[1] + nn[1] * .7, math.atan2(-nn[0], -nn[1]), 1)
        (x, z), _ = G.at(ln, float(a[0]))
        c = (x - t[1] * off, z + t[0] * off)
        y = g.y1(*c) + K
        o.solid((c[0], y + .12, c[1]), (42, .5, 3.4), yaw)
        o.solid((c[0] + nn[0] * 1.35, y + 1.4, c[1] + nn[1] * 1.35), (42, 2.6, .1), yaw)
        sign(o, 'brt', (c[0] - nn[0] * 2.06, y + 3.0, c[1] - nn[1] * 2.06), (-nn[0], -nn[1]), .7)


# ---------- 门 ----------
def boom(o, x, z, y, yaw, ln, up=True):
    """道闸：箱体加横杆。整个做成一件，车撞得倒"""
    o.piece('boom_%d_%d' % (round(ln * 10), up), 'boom', (x, y, z), yaw, lambda: _boom(o, x, z, y, yaw, ln, up))


def _boom(o, x, z, y, yaw, ln, up):
    cs, sn = math.cos(yaw), math.sin(yaw)
    o.s.box('flat', (x, y + .5, z), (.34, 1.0, .30), yaw, C=(.90, .42, .06, .5))
    if up:
        for i in range(int(ln / .5)):
            a = 1.25
            d = .3 + i * .5
            o.s.box('flat', (x + cs * d * math.cos(a), y + .95 + d * math.sin(a), z + sn * d * math.cos(a)), (.12, .5, .05), yaw, C=(.92, .92, .90, .5) if i % 2 else (.85, .12, .08, .5))
    else:
        for i in range(int(ln / .5)):
            d = .4 + i * .5
            o.s.box('flat', (x + cs * d, y + .95, z + sn * d), (.5, .10, .05), yaw, bottom=True, C=(.92, .92, .90, .5) if i % 2 else (.85, .12, .08, .5))


def booth(o, c, yaw, w=3.4, d=2.4):
    """蓝白岗亭"""
    y = o.g.y1(*c) + K
    cs, sn = math.cos(yaw), math.sin(yaw)
    o.s.box('flat', (c[0], y + .55, c[1]), (w, 1.1, d), yaw, top=False, C=(.86, .88, .90, .5))
    o.s.box('glass', (c[0], y + 1.7, c[1]), (w - .06, 1.2, d - .06), yaw, top=False)
    for sx in (-1, 1):
        for sz in (-1, 1):
            q = (c[0] + cs * sx * (w / 2 - .05) - sn * sz * (d / 2 - .05), c[1] + sn * sx * (w / 2 - .05) + cs * sz * (d / 2 - .05))
            o.s.box('flat', (q[0], y + 1.6, q[1]), (.12, 1.3, .12), yaw, C=(.86, .88, .90, .5))
    o.s.box('flat', (c[0], y + 2.45, c[1]), (w + .6, .34, d + .6), yaw, bottom=True, C=(.10, .28, .58, .5))
    o.s.box('flat', (c[0], y + 2.30, c[1]), (w - .4, .02, d - .4), yaw, bottom=True, top=False, sides=False, C=(1, 1, 1, .5))
    o.solid((c[0], y + 1.2, c[1]), (w, 2.6, d), yaw)


def pylon(o, c, yaw, w, d, h, tint=(.70, .70, .69), top=.72):
    y = o.g.y1(*c) + K
    frustum(o, 'facade', c, yaw, (w + .5, d + .5), (w + .5, d + .5), y - .3, y + .5, C=(.52, .52, .51), **wallk(GRANITE))
    frustum(o, 'facade', c, yaw, (w, d), (w * top, d * top), y + .5, y + h, C=tint, **wallk(GRANITE))
    o.solid((c[0], y + h / 2, c[1]), (w, h, d), yaw)
    return y


def courts(o):
    """户外球场。2026-03-13 的卫星图：北块三片南北向篮球场，罚球区和中圈刷黄；南块三片排球场"""
    g = o.g
    WH, YE = (.90, .92, .90, .8), (.88, .72, .20, .85)

    def pad(x0, z0, x1, z1, c, h=.02):
        nx, nz = max(1, round((x1 - x0) / 2)), max(1, round((z1 - z0) / 2))
        for i in range(nx):
            for j in range(nz):
                a, b = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
                p, q = z0 + (z1 - z0) * j / nz, z0 + (z1 - z0) * (j + 1) / nz
                o.s.quad('flat', *[(u, g.y1(u, v) + K + h, v) for u, v in ((a, p), (b, p), (b, q), (a, q))], n=(0, 1, 0), C=c)

    def line(x0, z0, x1, z1):
        w = .035
        pad(min(x0, x1) - w, min(z0, z1) - w, max(x0, x1) + w, max(z0, z1) + w, WH, .03)

    def arc(cx, cz, r, t0, t1, n=20):
        for i in range(n):
            a, b = t0 + (t1 - t0) * i / n, t0 + (t1 - t0) * (i + 1) / n
            Q = [(cx + q * math.cos(t), cz + q * math.sin(t)) for t, q in ((a, r - .035), (b, r - .035), (b, r + .035), (a, r + .035))]
            o.s.quad('flat', *[(u, g.y1(u, v) + K + .03, v) for u, v in Q], n=(0, 1, 0), C=WH)
    x0, z0, x1, z1 = -99, 47, -51, 74
    zc, hl = (z0 + z1) / 2, 12.7
    for i in range(3):
        x = x0 + 8 + 16 * i
        a, b = x - 7.2, x + 7.2
        for u in (a, b):
            line(u, zc - hl, u, zc + hl)
        for v in (zc - hl, zc, zc + hl):
            line(a, v, b, v)
        for k in range(18):
            t, w = 2 * math.pi * k / 18, 2 * math.pi * (k + 1) / 18
            P = [(x + r * math.cos(q), zc + r * math.sin(q)) for q, r in ((t, 0), (w, 0), (w, 1.8), (t, 1.8))]
            o.s.quad('flat', *[(u, g.y1(u, v) + K + .02, v) for u, v in P], n=(0, 1, 0), C=YE)
        arc(x, zc, 1.8, 0, 2 * math.pi, 28)
        for s in (-1, 1):
            e = zc + s * hl
            pad(x - 2.45, min(e, e - s * 5.8), x + 2.45, max(e, e - s * 5.8), YE)
            for u in (-2.45, 2.45):
                line(x + u, e, x + u, e - s * 5.8)
            line(x - 2.45, e - s * 5.8, x + 2.45, e - s * 5.8)
            rim = e - s * 1.575
            arc(x, e - s * 5.8, 1.8, 0 if s < 0 else math.pi, math.pi if s < 0 else 2 * math.pi, 14)
            t = math.asin(1.2 / 6.75) if False else .02
            arc(x, rim, 6.6, t if s < 0 else math.pi + t, math.pi - t if s < 0 else 2 * math.pi - t, 26)
            for u in (-6.6, 6.6):
                line(x + u, e, x + u, rim)
            y = g.y1(x, e) + K
            o.put('hoop', x, y, rim + s * .42, math.pi if s > 0 else 0, 1)
            o.solid((x, y + 1.2, rim + s * 1.6), (1.0, 2.4, 1.4))
            o.spots.append(('ball', x, round(y, 2), round(rim + s * .42 - s * 5.0, 2), 0.0 if s < 0 else math.pi))
    # 三片排球场（KeiTat 2026-12-23 确认）。间距 12 米、浅色场地和深色走道照卫星图；线按标准 9×18 米；网高 2.43 米、网柱样式是近似
    zc = 86.5
    NW = (.05, .05, .055, .8)
    for x in (-93.6, -81.6, -69.6):
        pad(x - 4.7, zc - 9.4, x + 4.7, zc + 9.4, (.30, .46, .34, .85), .012)
        for u in (-4.5, 4.5):
            line(x + u, zc - 9, x + u, zc + 9)
        for v in (-9, -3, 0, 3, 9):
            line(x - 4.5, zc + v, x + 4.5, zc + v)
        y = g.y1(x, zc) + K
        for s in (-1, 1):
            o.s.box('flat', (x + s * 5.3, y + 1.28, zc), (.10, 2.56, .10), 0, C=(.10, .20, .42, .5))
            o.s.box('flat', (x + s * 5.3, y + .5, zc), (.26, 1.0, .26), 0, C=(.10, .20, .42, .8))
            o.solid((x + s * 5.3, y + 1.28, zc), (.26, 2.56, .26))
        for h, w, c in ((2.40, .07, (.92, .92, .90, .6)), (1.43, .05, (.92, .92, .90, .6)), (2.02, .012, NW)):
            o.s.box('flat', (x, y + h, zc), (10.5, w, .02), 0, bottom=True, C=c)
        for k in range(9):
            o.s.box('flat', (x, y + 1.53 + k * .1, zc), (9.6, .010, .010), 0, C=NW)
        for k in range(65):
            o.s.box('flat', (x - 4.8 + k * .15, y + 1.92, zc), (.010, .96, .010), 0, C=NW)
        for s in (-1, 1):
            z = zc + s * 9.35
            o.spots.append(('volley', x + 1.5 * s, round(g.y1(x, z) + K, 2), z, math.pi if s < 0 else 0.0))


def gates(o):
    g = o.g
    # 北门：照 2022 年新生家长的照片。直上直下的浅灰石砌墩、深色压顶，墩上一块白底金字竖牌；东侧矮一截的深灰石墩刻门牌
    x, z = 48.8, -254
    y = g.y1(x, z) + K
    H = 6.4
    o.s.box('facade', (x, y + H / 2 - .2, z), (2.0, H + .4, 1.4), 0, C=(.74, .74, .73), **wallk(GRANITE))
    for i in range(1, 8):
        o.s.box('flat', (x, y + i * .8, z), (2.02, .03, 1.42), 0, C=(.42, .42, .42, .9))
    o.s.box('flat', (x, y + H + .12, z), (2.5, .26, 1.9), 0, bottom=True, C=(.10, .10, .11, .5))
    o.solid((x, y + H / 2, z), (2.0, H, 1.4))
    u0, v0, u1, v1, asp, _ = SIGN['ustc_v']
    hh, ww = 4.9, 4.9 * asp
    for sg in (-1, 1):
        o.s.box('flat', (x, y + .95 + hh / 2, z + sg * .74), (ww + .14, hh + .14, .08), 0, bottom=True, C=(.92, .92, .90, .4))
        a, b = x - sg * ww / 2, x + sg * ww / 2
        zz = z + sg * .79
        o.s.quad('sign', (a, y + .95 + hh, zz), (b, y + .95 + hh, zz), (b, y + .95, zz), (a, y + .95, zz), uv=((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
    x = 66.8
    y = g.y1(x, z) + K
    o.s.box('facade', (x, y + 1.4, z), (2.6, 3.2, 1.0), 0, C=(.40, .40, .41), **wallk(GRANITE))
    o.s.box('flat', (x, y + 3.06, z), (2.9, .16, 1.3), 0, bottom=True, C=(.10, .10, .11, .5))
    o.solid((x, y + 1.5, z), (2.6, 3.0, 1.0))
    y = g.y1(57, -250)
    booth(o, (63.4, -248), 0)
    boom(o, 61.4, -250, y + K, math.pi, 4.0)
    boom(o, 52.6, -250, y + K, 0, 4.0)
    for x0, x1 in ((40, 47.8), (68.1, 76)):                             # 黑铁栏杆坐在矮石台上
        m = (x0 + x1) / 2
        yy = g.y1(m, -254) + K
        o.s.box('facade', (m, yy + .1, -254), (x1 - x0, .7, .4), 0, C=(.66, .66, .64), **wallk(GRANITE))
        o.solid((m, yy + 1.1, -254), (x1 - x0, 2.4, .4))
        for h in (.62, 1.95):
            o.s.box('flat', (m, yy + h, -254), (x1 - x0, .05, .05), 0, bottom=True, C=(.02, .02, .022, .5))
        for i in range(int((x1 - x0) / .16)):
            o.s.box('flat', (x0 + .08 + i * .16, yy + 1.3, -254), (.022, 1.7, .022), 0, C=(.02, .02, .022, .5))
    sign(o, 'num373', (66.8, g.y1(66.8, -254) + 2.2, -254.52), (0, -1), .6)
    for x in (52.3, 53.2, 60.8, 61.8):
        o.put('cone', x, g.y1(x, -246), -246, 0, 1)
    # 西门：样式照 2020、2022 年的照片（南侧一段米色抹灰矮墙和墙垛，垛上挂竖牌，2022 年是木色底深色字）。
    # 位置照 2026-03-13 卫星图：门线在 x≈−293.5，北侧有一片白顶棚盖着人行道和门卫，槽郢路和科学大道之间到这里才有空地立墙
    gx = -294.0
    BG = (.86, .76, .56)
    z = 47.0
    yy = g.y1(gx, z) + K
    o.s.box('facade', (gx, yy + 1.7, z), (1.1, 3.8, 1.2), 0, C=BG, **wallk(PLASTER))
    o.s.box('flat', (gx, yy + 3.68, z), (1.4, .16, 1.5), 0, bottom=True, C=(.62, .52, .36, .7))
    o.solid((gx, yy + 1.8, z), (1.1, 3.6, 1.2))
    z2, zl = 49.2, 3.2
    yw = g.y1(gx, z2) + K
    o.s.box('facade', (gx, yw + 1.0, z2), (.36, 2.6, zl), 0, C=BG, **wallk(PLASTER))
    o.s.box('flat', (gx, yw + 2.36, z2), (.56, .12, zl + .1), 0, bottom=True, C=(.62, .52, .36, .7))
    o.solid((gx, yw + 1.2, z2), (.36, 2.6, zl))
    u0, v0, u1, v1, asp, _ = SIGN['gate_w']
    h, q = 2.7, 2.7 * asp / 2
    o.s.box('flat', (gx - .59, yy + .6 + h / 2, z), (.07, h + .08, q * 2 + .08), 0, bottom=True, C=(.30, .19, .11, .5))
    sx = gx - .64
    o.s.quad('sign', (sx, yy + .6 + h, z - q), (sx, yy + .6 + h, z + q), (sx, yy + .6, z + q), (sx, yy + .6, z - q), uv=((u0, v0), (u1, v0), (u1, v1), (u0, v1)), n=(-1, 0, 0))
    # 白顶棚：卫星图上看得清轮廓（西北角是斜的），离地高度和柱子是推断的
    yc = g.y1(-296, 30) + K + 3.5
    top = [(-300.0, 30.0), (-296.8, 24.2), (-291.8, 23.4), (-291.8, 33.4), (-300.0, 33.4)]
    WH = (.90, .91, .92, .6)
    for (a0, b0), (a1, b1) in zip(top, top[1:] + top[:1]):
        n_ = (b1 - b0, -(a1 - a0))
        ln = math.hypot(*n_)
        n_ = (n_[0] / ln, n_[1] / ln)
        if (n_[0] * ((a0 + a1) / 2 + 295.5) + n_[1] * ((b0 + b1) / 2 - 29)) < 0:
            n_ = (-n_[0], -n_[1])
        q4 = [(a0, yc + .28, b0), (a1, yc + .28, b1), (a1, yc, b1), (a0, yc, b0)]
        w_ = np.cross(np.subtract(q4[3], q4[0]), np.subtract(q4[1], q4[0]))
        o.s.quad('flat', *(q4 if w_[0] * n_[0] + w_[2] * n_[1] > 0 else q4[::-1]), n=(n_[0], 0, n_[1]), C=WH)
    for y_, up in ((yc + .28, 1), (yc, -1)):
        for q4 in ((top[0], top[1], (-296.8, 33.4), top[4]), (top[1], top[2], top[3], (-296.8, 33.4))):
            q4 = [(u, y_, v) for u, v in q4]
            w_ = np.cross(np.subtract(q4[3], q4[0]), np.subtract(q4[1], q4[0]))
            o.s.quad('flat', *(q4 if w_[1] * up > 0 else q4[::-1]), n=(0, up, 0), C=WH)
    for px, pz in ((-299.4, 30.7), (-292.2, 30.7), (-296.7, 24.8), (-292.2, 24.0)):
        gy = g.y1(px, pz) + K
        o.s.box('flat', (px, (gy + yc) / 2, pz), (.18, yc - gy, .18), 0, top=False, C=(.80, .81, .82, .4))
        o.solid((px, gy + 1.6, pz), (.2, 3.2, .2))
    booth(o, (-293.8, 27.4), 0, 2.6, 3.4)
    boom(o, -293, 43.5, g.y1(-293, 43.5) + K, -math.pi / 2, 4.0)
    boom(o, -293, 32.9, g.y1(-293, 32.9) + K, math.pi / 2, 4.0)         # 车能随便进出，两根都抬着；原来北边一根横着，车会从杆子里穿过去
    o.gatebar = [(-293, 35.0, 90)]
    # 槽郢路校门：照 2020-08/09 家长照片。土黄色门柱，柱面嵌黑白斜纹浮雕，柱头挑出一圈
    OC = (.80, .58, .24)
    zc = 195.3
    for x in (-41.4, -30.6):
        y = g.y1(x, zc) + K
        o.s.box('facade', (x, y + 1.35, zc), (.95, 2.9, .95), 0, C=OC, **wallk(PLASTER))
        o.s.box('facade', (x, y + 2.88, zc), (1.25, .22, 1.25), 0, bottom=True, C=(.86, .66, .32), **wallk(PLASTER))
        o.s.box('facade', (x, y + 3.05, zc), (1.0, .14, 1.0), 0, C=OC, **wallk(PLASTER))
        o.solid((x, y + 1.5, zc), (.95, 3.0, .95))
        for sg in (-1, 1):
            zf = zc + sg * .49
            o.s.box('flat', (x, y + 1.55, zf), (.42, 1.9, .03), 0, C=(.05, .05, .05, .8))
            for i in range(5):
                for d in (-1, 1):
                    h = y + .78 + i * .38
                    q = [(x, h, zf + sg * .02), (x + d * .19, h + .17, zf + sg * .02), (x + d * .19, h + .29, zf + sg * .02), (x, h + .12, zf + sg * .02)]
                    n_ = np.cross(np.subtract(q[3], q[0]), np.subtract(q[1], q[0]))
                    o.s.quad('flat', *(q if n_[2] * sg > 0 else q[::-1]), n=(0, 0, sg), C=(.80, .74, .60, .8))
    boom(o, -40.4, zc - .6, g.y1(-40.4, zc) + K, 0, 4.4)
    o.put('ironcy', -42.6, g.y1(-42.6, 194.9) + K, 194.9, -.077, (1.9, 1, 1))
    # 外卖架：外卖员不能进校，放在西门和北门(2024 级新生文章)。只查到文字，样式和位置是近似
    rng = random.Random(11)
    for cx, cz, ax in ((-291.0, 47.6, 0), (69.4, -247.4, 1)):
        for k in range(3):
            c = (cx + k * 1.9, cz) if ax == 0 else (cx, cz + k * 1.9)
            y = g.y1(*c) + K
            w, d = (1.8, .5) if ax == 0 else (.5, 1.8)
            for sx in (-1, 1):
                for sz in (-1, 1):
                    o.s.box('flat', (c[0] + sx * (w / 2 - .02), y + .9, c[1] + sz * (d / 2 - .02)), (.04, 1.8, .04), 0, C=(.40, .42, .45, .4))
            for h in (.18, .62, 1.06, 1.50):
                o.s.box('flat', (c[0], y + h, c[1]), (w, .03, d), 0, bottom=True, C=(.62, .64, .66, .4))
                for i in range(5):
                    if rng.random() < .55:
                        e = (i - 2) * .34
                        o.s.box('flat', (c[0] + (e if ax == 0 else 0), y + h + .14, c[1] + (0 if ax == 0 else e)), (.24, rng.uniform(.18, .27), .22), rng.uniform(-.3, .3), C=(*rng.choice(((.86, .62, .10), (.82, .84, .82), (.70, .50, .32), (.12, .40, .66), (.78, .16, .10))), .7))
            o.s.box('flat', (c[0], y + 1.95, c[1]), (w, .28, .05) if ax == 0 else (.05, .28, d), 0, bottom=True, C=(.10, .30, .60, .5))
            o.solid((c[0], y + .95, c[1]), (w, 1.9, d))
    # 东校区西大门
    for z, w in ((99.5, 1), (114.5, 1)):
        pylon(o, (349, z), 0, 1.6, 1.8, 5.6)
    y = g.y1(349, 107) + 5.4
    o.s.box('facade', (349, y + .9, 107), (1.5, 1.7, 17.4), 0, bottom=True, C=(.70, .70, .68), **wallk(GRANITE))
    sign(o, 'gate_e', (348.2, y + .9, 107), (-1, 0), 1.25, 14)
    y = g.y1(349, 107)
    booth(o, (352.5, 116.6), 0)
    boom(o, 351, 111.2, y + K, -math.pi / 2, 3.6)
    boom(o, 351, 102.8, y + K, math.pi / 2, 3.6)


# ---------- 体育中心 ----------
def arena(o):
    g = o.g
    x0, z0, x1, z1 = -24, 98, 54, 164
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    hx, hz = (x1 - x0) / 2, (z1 - z0) / 2
    y = L.SPORT_Y + K
    RED = (.62, .27, .19)
    side = [((-hx, -hz), (hx, -hz), (0, -1)), ((hx, -hz), (hx, hz), (1, 0)), ((hx, hz), (-hx, hz), (0, 1)), ((-hx, hz), (-hx, -hz), (-1, 0))]

    def W(p):
        return (cx + p[0], cz + p[1])
    for (a, b, n) in side:
        # 从外面看由左向右
        a, b = W(b), W(a)
        ln = math.dist(a, b)
        t = ((b[0] - a[0]) / ln, (b[1] - a[1]) / ln)
        door = n in ((-1, 0), (0, -1))
        # 石材基座，深浅竖条
        k = int(ln / 1.5)
        for i in range(k):
            u0, u1 = ln * i / k, ln * (i + 1) / k
            m = (u0 + u1) / 2 - ln / 2
            if door and abs(m + (0 if n[0] else 14)) < 9:
                continue
            A, B = (a[0] + t[0] * u0, a[1] + t[1] * u0), (a[0] + t[0] * u1, a[1] + t[1] * u1)
            fq(o, A, B, y - .6, y + 4.4, BLANK, 3, 3, .3, (.86, .86, .84) if i % 2 else (.56, .56, .57), GRANITE, u0, y, 0, n)
        dr = L.ARENA_DOORS[0 if n[1] else 1]
        o.cuts = (a, t, [(*sorted(abs(v - (a[0] if n[1] else a[1])) for v in dr), y - 1.5, y + 3.2)]) if door else None
        o.wallcol(a, b, y - 1, y + 16)
        o.cuts = None
        # 玻璃带、第二道红檐
        fq(o, a, b, y + 4.4, y + 7.6, CURTAIN, ln / round(ln / 1.5), 3.2, .4, (.24, .36, .42), METAL, 0, y + 4.4, 1, n)
        fq(o, a, b, y + 7.6, y + 12.0, CURTAIN, ln / round(ln / 1.5), 4.4, .7, (.22, .30, .34), METAL, 0, y + 7.6, 1, n)
        c = (cx + n[0] * (hx + 1.1), cz + n[1] * (hz + 1.1))
        yaw = math.atan2(t[1], t[0])
        o.s.box('facade', (c[0], y + 7.4, c[1]), (ln + 4.4, 1.5, 2.2), yaw, bottom=True, C=RED, **wallk(METAL))
        # 红色梭形格栅，向外斜撑到屋檐
        k = int(ln / 1.9)
        for i in range(k + 1):
            f = i / k
            lift = 4.6 * abs(2 * f - 1) ** 3
            u = ln * f
            lo = (a[0] + t[0] * u + n[0] * 2.0, a[1] + t[1] * u + n[1] * 2.0)
            out = 5.2 + 1.6 * abs(2 * f - 1) ** 3
            sp = (f - .5) * 5
            hi = (a[0] + t[0] * (u + sp) + n[0] * out, a[1] + t[1] * (u + sp) + n[1] * out)
            yl, yh = y + 8.1, y + 12.6 + lift
            md = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)
            for w0, s_ in ((t, .16),):
                L_, R_ = (md[0] - t[0] * s_, (yl + yh) / 2, md[1] - t[1] * s_), (md[0] + t[0] * s_, (yl + yh) / 2, md[1] + t[1] * s_)
                T_, B_ = (hi[0], yh, hi[1]), (lo[0], yl, lo[1])
                F_ = (md[0] + n[0] * .30, (yl + yh) / 2 - .1, md[1] + n[1] * .30)
                for tri in ((T_, F_, L_), (T_, R_, F_), (L_, F_, B_), (F_, R_, B_)):
                    P = np.array(tri, float)
                    nn = np.cross(P[2] - P[0], P[1] - P[0])
                    nn /= max(np.linalg.norm(nn), 1e-6)
                    if nn[0] * n[0] + nn[2] * n[1] < 0:
                        nn, P = -nn, P[[0, 2, 1]]
                    o.s.add('flat', P, nn, [(0, 0)] * 3, [(0, 1, 2)], C=(.55, .19, .13, .6))
        if door:
            sh = 0 if n[0] else -14
            c = (cx + n[0] * hx + t[0] * sh, cz + n[1] * hz + t[1] * sh)
            o.s.box('facade', (c[0], y + 4.15, c[1]), (18.4, .5, 1.0), yaw, bottom=True, C=(.8, .8, .78), **wallk(GRANITE))
            A, B = (c[0] - t[0] * 9 - n[0] * .5, c[1] - t[1] * 9 - n[1] * .5), (c[0] + t[0] * 9 - n[0] * .5, c[1] + t[1] * 9 - n[1] * .5)
            o.cuts = (A, t, [(*sorted(abs(v - (A[0] if n[1] else A[1])) for v in L.ARENA_DOORS[0 if n[1] else 1]), y - 1, y + 3.0)])
            fq(o, A, B, y, y + 4.0, CURTAIN, 1.5, 4.0, .9, (.30, .38, .40), METAL, 0, y, 1, n)
            o.cuts = None
            for i in range(7):
                q = (c[0] + t[0] * (i - 3) * 3 + n[0] * .1, c[1] + t[1] * (i - 3) * 3 + n[1] * .1)
                o.s.box('facade', (q[0], y + 2, q[1]), (.42, 4.0, .7), yaw, C=(.80, .80, .78), **wallk(GRANITE))
            c2 = (c[0] + n[0] * 3.0, c[1] + n[1] * 3.0)
            o.s.box('flat', (c2[0], y + 4.3, c2[1]), (20, .22, 6.0), yaw, bottom=True, C=(.80, .80, .78, .5))
            for i in (-9, -3, 3, 9):
                q = (c2[0] + t[0] * i + n[0] * 2.4, c2[1] + t[1] * i + n[1] * 2.4)
                o.s.box('flat', (q[0], y + 2.1, q[1]), (.26, 4.3, .26), yaw, C=(.80, .80, .78, .5))
                o.post.append((q[0], y, q[1], .18, 4))
            sign(o, 'gym', (cx + n[0] * (hx + 2.26) + t[0] * sh, y + 7.42, cz + n[1] * (hz + 2.26) + t[1] * sh), n, 1.35)
            o.lights.append((c2[0], y + 3.6, c2[1], 9, 1.2, 0))
    # 四坡起翘屋面
    N, M = 20, 8
    ix, iz = 14, 11
    for (a, b, n) in side:
        a, b = (b, a)
        ln = math.dist(a, b)
        t = ((b[0] - a[0]) / ln, (b[1] - a[1]) / ln)
        P = np.zeros((N + 1, M + 1, 3))
        for i in range(N + 1):
            f = i / N
            e = abs(2 * f - 1) ** 3
            corner = 6.2
            p0 = (a[0] + t[0] * ln * f + t[0] * (2 * f - 1) * corner + n[0] * corner, a[1] + t[1] * ln * f + t[1] * (2 * f - 1) * corner + n[1] * corner)
            half = ix if n[0] == 0 else iz
            dep = iz if n[0] == 0 else ix
            p1 = (t[0] * (2 * f - 1) * half + n[0] * dep, t[1] * (2 * f - 1) * half + n[1] * dep)
            for j in range(M + 1):
                v = j / M
                yy = y + 12.6 + 4.8 * e * (1 - v) ** 2 + (19.6 - 12.6) * (v ** 1.25)
                P[i, j] = (cx + p0[0] * (1 - v) + p1[0] * v, yy, cz + p0[1] * (1 - v) + p1[1] * v)
        for up in (0, 1):
            nr = np.zeros_like(P)
            for i in range(N + 1):
                for j in range(M + 1):
                    du = P[min(i + 1, N), j] - P[max(i - 1, 0), j]
                    dv = P[i, min(j + 1, M)] - P[i, max(j - 1, 0)]
                    q = np.cross(du, dv)
                    q = q / np.linalg.norm(q)
                    if q[1] < 0:
                        q = -q
                    nr[i, j] = q if not up else -q
            T, UV = [], []
            for i in range(N + 1):
                for j in range(M + 1):
                    UV.append((ln * (i / N - .5) * (1 - .6 * j / M), j / M * 26))
            for i in range(N):
                for j in range(M):
                    q = [i * (M + 1) + j, (i + 1) * (M + 1) + j, (i + 1) * (M + 1) + j + 1, i * (M + 1) + j + 1]
                    for tr in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                        A = P.reshape(-1, 3)[list(tr)]
                        k = np.cross(A[2] - A[0], A[1] - A[0])
                        if np.dot(k, nr.reshape(-1, 3)[tr[0]]) < 0:
                            tr = tr[::-1]
                        T.append(tr)
            Q = P.reshape(-1, 3).copy()
            if up:
                Q[:, 1] -= .35
            o.s.add('facade', Q, nr.reshape(-1, 3), UV, T, C=RED if not up else (.46, .20, .15), UV2=(METAL, 0), U0=(13 if not up else BLANK, 3, 3, .5))
        # 檐口白边、斜脊天沟
        for i in range(N):
            A, B = P[i, 0], P[i + 1, 0]
            o.s.quad('flat', tuple(A + (0, .12, 0)), tuple(B + (0, .12, 0)), tuple(B - (0, .45, 0)), tuple(A - (0, .45, 0)), C=(.50, .19, .13, .6))
        for j in range(M):
            A, B = P[0, j] + (0, .10, 0), P[0, j + 1] + (0, .10, 0)
            d = np.array([t[0], 0, t[1]]) * .55
            nn = np.array([-n[0], 0, -n[1]]) * 0
            e2 = np.array([n[0], 0, n[1]]) * -.55
            Q = [tuple(A + d), tuple(B + d), tuple(B - d), tuple(A - d)]
            k = np.cross(np.subtract(Q[3], Q[0]), np.subtract(Q[1], Q[0]))
            if k[1] < 0:
                Q = Q[::-1]
            o.s.quad('flat', *Q, n=(0, 1, 0), C=(.84, .80, .74, .5))
    # 中央采光顶
    o.s.box('flat', (cx, y + 19.7, cz), (2 * ix + .8, .7, 2 * iz + .8), 0, C=(.82, .80, .76, .5))
    for i in range(7):
        for j in range(5):
            c = (cx + (i - 3) * 3.8, y + 20.4, cz + (j - 2) * 4.0)
            frustum(o, 'facade', (c[0], c[2]), 0, (3.5, 3.7), (.5, .5), y + 20.05, y + 21.2, C=(.34, .48, .56), UV2=(METAL, 0), U0=(CURTAIN, 1.2, 1.2, .3))


def drum(o):
    """训练馆：深灰竖肋的碗形馆，圆形天窗"""
    (cx, cz), R_, f, h_ = L.DRUM, 24, L.DRUM_F, L.DRUM_H
    y = L.SPORT_Y + K
    prof = [(24.5, 0), (25.5, 3.2), (27.6, 6.6), (28.8, 9.8), (28.4, 12.0), (26.0, 13.6), (18, 15.2), (7.2, 16.2)]
    prof = [(a * f, b * h_) for a, b in prof]
    N = 60
    for k in range(len(prof) - 1):
        (r0, h0), (r1, h1) = prof[k], prof[k + 1]
        P, NN, UV, T = [], [], [], []
        dr, dh = r1 - r0, h1 - h0
        l = math.hypot(dr, dh)
        for i in range(N + 1):
            a = 2 * math.pi * i / N
            c, s = math.cos(a), math.sin(a)
            n = (c * dh / l, -dr / l, s * dh / l)
            for r, h in ((r1, h1), (r0, h0)):
                P.append((cx + c * r, y + h, cz + s * r))
                NN.append(n)
                UV.append((i * 2 * math.pi * R_ / N, h))
        for i in range(N):
            a, b, c, d = i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 3
            T += [(a, b, c), (c, b, d)]
        if k == 0:
            T = [q for q in T if 2 <= min(q) // 2 * 2 and min(q) // 2 < N - 1]       # 东门洞
        A = np.array(P)[list(T[0])]
        if np.dot(np.cross(A[2] - A[0], A[1] - A[0]), NN[T[0][0]]) < 0:
            T = [t[::-1] for t in T]
        o.s.add('facade', P, NN, UV, T, C=(.34, .35, .37) if k < 5 else (.42, .43, .45), UV2=(METAL, 0), U0=(BLANK, 3, 3, .5), at=(cx, cz))
    # 竖肋
    for i in range(72):
        a = 2 * math.pi * i / 72
        if abs(math.atan2(math.sin(a), math.cos(a))) < .20:
            continue
        for k in range(4):
            (r0, h0), (r1, h1) = prof[k], prof[k + 1]
            c, s = math.cos(a), math.sin(a)
            t = (-s * .09, c * .09)
            p = lambda r, h, sg: (cx + c * r + t[0] * sg, y + h, cz + s * r + t[1] * sg)
            q = [p(r1 + .35, h1, -1), p(r1 + .35, h1, 1), p(r0 + .35, h0, 1), p(r0 + .35, h0, -1)]
            n = np.cross(np.subtract(q[3], q[0]), np.subtract(q[1], q[0]))
            if n[0] * c + n[2] * s < 0:
                q = [q[1], q[0], q[3], q[2]]
            o.s.quad('flat', *q, C=(.46, .47, .49, .4))
            for sg in (-1, 1):
                q = [p(r1 + .35, h1, sg), p(r1, h1, sg), p(r0, h0, sg), p(r0 + .35, h0, sg)]
                n = np.cross(np.subtract(q[3], q[0]), np.subtract(q[1], q[0]))
                if n[0] * t[0] * sg + n[2] * t[1] * sg < 0:
                    q = [q[1], q[0], q[3], q[2]]
                o.s.quad('flat', *q, C=(.26, .27, .28, .5))
    v, t = G.triangulate(G.disc(cx, cz, 7.2 * f, 32))
    o.s.add('facade', [(a, y + 16.9 * h_, b) for a, b in v], (0, 1, 0), v, t, C=(.36, .50, .58), UV2=(METAL, 0), U0=(CURTAIN, 1.4, 1.4, .2))
    ring = G.disc(cx, cz, 7.3 * f, 32)
    for a, b in zip(ring, ring[1:] + ring[:1]):
        fq(o, b, a, y + 16.0 * h_, y + 16.0 * h_ + .8, BLANK, 3, 3, .5, (.84, .84, .82), PAINT, 0, y, 0)
    cyl = G.disc(cx, cz, 25.2 * f, 28)
    for a, b in zip(cyl, cyl[1:] + cyl[:1]):
        if (a[0] + b[0]) / 2 < cx + 24.2 * f:
            o.wallcol(b, a, y - 1, y + 11.5)
    # 东侧入口
    x = cx + 24 * f
    for sg in (-1, 1):
        o.s.box('facade', (x + 1.6, y + 1.7, cz + sg * 3.0), (5.2, 3.5, 2.2), 0, C=(.30, .38, .42), UV2=(METAL, 1), U0=(CURTAIN, 1.3, 3.5, .6))
        o.solid((x + 1.6, y + 1.8, cz + sg * 3.75), (5.2, 3.6, 3.7))
    o.s.box('flat', (x + 4.1, y + 3.0, cz), (.2, .9, 3.8), 0, bottom=True, C=(.30, .32, .34, .4))
    o.s.box('flat', (x + 2.2, y + 3.6, cz), (6.6, .3, 9.0), 0, bottom=True, C=(.80, .80, .78, .5))
    sign(o, 'drum', (x + 5.56, y + 4.4, cz), (1, 0), 1.2)
    o.s.box('flat', (x + 5.4, y + 4.3, cz), (.12, 1.2, 3.9), 0, C=STEEL)
    o.lights.append((x + 5, y + 3.2, cz, 8, 1.0, 0))


def stripes(o, a, b, y0, y1, n, w=1.0):
    """训练馆石台的石墙：深灰和灰白竖条。从外面看由左到右"""
    ln = math.dist(a, b)
    k = max(1, round(ln / w))
    P = lambda i: (a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k)
    for i in range(k):
        fq(o, P(i), P(i + 1), y0, y1, BLANK, 3, 3, .3, (.88, .88, .86) if i * 7 % 5 in (0, 3) else (.30, .31, .33), GRANITE, i * w, y0, 0, n)
    o.wallcol(a, b, y0 - .5, y1)


def lowwall(o, a, b, y, h=.95, w=.3):
    """石台边的矮墙，白色压顶"""
    ln = math.dist(a, b)
    m, yaw = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), math.atan2(b[1] - a[1], b[0] - a[0])
    o.s.box('facade', (m[0], y + h / 2, m[1]), (ln, h, w), yaw, C=(.80, .80, .78), **wallk(GRANITE))
    o.s.box('flat', (m[0], y + h + .04, m[1]), (ln + .06, .08, w + .1), yaw, C=(.86, .86, .84, .6))
    o.solid((m[0], y + h / 2, m[1]), (ln, h + .1, w), yaw)


def podium(o):
    """训练馆石台：南侧石墙和台阶、弧形车道口、下沉场地、采光井。照 2020-11 航拍；车道口里面没有资料，只做到卷帘门"""
    g = o.g
    Y, y = L.SPORT_Y + K, L.GARDEN_Y + K
    S = (0, 0, 1)
    pave = lambda x0, z0, x1, z1, h, c=(.86, .85, .82): (o.s.quad('ground', (x0, h, z0), (x1, h, z0), (x1, h, z1), (x0, h, z1), uv=((x0, z0), (x1, z0), (x1, z1), (x0, z1)), n=(0, 1, 0), C=c, U0=(5, 0, 0, 0)),
                                                         o.col.append(np.array([(x0, h, z0), (x1, h, z0), (x1, h, z1), (x0, h, z0), (x1, h, z1), (x0, h, z1)], float)))
    # 南侧：墙、墙脚、台阶
    zs, sx0, sx1 = 164.0, -46.2, -41.4
    lx0, lz0, lx1, lz1 = L.LANE
    pave(-102.5, zs, lx0, 168.0, y)
    stripes(o, (-102.5, zs), (sx0, zs), y, Y, (0, 1))
    stripes(o, (sx1, zs), (lx0, zs), y, Y, (0, 1))
    stripes(o, (-102.5, 168.0), (-102.5, zs), y, Y, (1, 0))
    lowwall(o, (-102.3, zs - .15), (sx0 - .1, zs - .15), Y)
    lowwall(o, (sx1 + .1, zs - .15), (lx0 - .1, zs - .15), Y)
    n = 19
    dz = .32
    for i in range(n):
        h = Y - (Y - y) * (i + 1) / n + (Y - y) / n
        o.s.box('facade', ((sx0 + sx1) / 2, h - .3 - (Y - y) / n, zs + (i + .5) * dz), (sx1 - sx0, .6, dz), 0, C=(.84, .83, .80), **wallk(GRANITE))
    ze = zs + n * dz
    o.col.append(np.array([(sx0, Y, zs), (sx1, Y, zs), (sx1, y - .02, ze + .2), (sx0, Y, zs), (sx1, y - .02, ze + .2), (sx0, y - .02, ze + .2)], float))
    for x in (sx0 - .15, sx1 + .15):
        for i in range(6):
            a, b = zs + n * dz * i / 6, zs + n * dz * (i + 1) / 6
            t = Y + .95 - (Y - y) * i / 6
            o.s.box('facade', (x, (t + y - .3) / 2, (a + b) / 2), (.3, t - y + .3, b - a), 0, C=(.84, .84, .82), **wallk(GRANITE))
        o.solid((x, (Y + y) / 2 + .3, (zs + ze) / 2), (.3, Y - y + 1.4, ze - zs))
    # 弧形车道口：南端接校内路，往北下到石台底下
    yb = y - .75
    P0 = 164.0
    e = g.y1((lx0 + lx1) / 2, lz1) + K
    prof = [(lz1, e), (lz1 - 4, e - .15), (P0 + 2, yb + .1), (P0 - 2, yb), (140.0, yb)]
    for (za, ya), (zb, yb_) in zip(prof, prof[1:]):
        e0, e1 = (g.y1(lx0, lz1) + K, g.y1(lx1, lz1) + K) if za == lz1 else (ya, ya)
        Q = [(lx0, yb_, zb), (lx1, yb_, zb), (lx1, e1, za), (lx0, e0, za)]
        o.s.quad('ground', *Q, uv=[(p[0], p[2]) for p in Q], n=(0, 1, 0), C=(1.35, 1.32, 1.25), U0=(1, 0, 0, 0))
        o.col.append(np.array([Q[0], Q[1], Q[2], Q[0], Q[2], Q[3]], float))
    fl = lambda z: float(np.interp(-z, [-p[0] for p in prof], [p[1] for p in prof]))
    apse = 152.0
    r_ = (lx1 - lx0) / 2
    mx = (lx0 + lx1) / 2
    ring = [(mx - r_ * math.cos(t), apse - r_ * math.sin(t)) for t in np.linspace(0, math.pi, 13)]     # 西 → 北 → 东
    arc = [(lx0, P0)] + ring + [(lx1, P0)]
    # 石台里面这一圈：墙到车道顶，墙脚下是洞口
    top = yb + 3.0
    for (a, b) in zip(ring, ring[1:]):
        c = ((a[0] + b[0]) / 2 - mx, (a[1] + b[1]) / 2 - apse)
        d = math.hypot(*c)
        nn = (-c[0] / d, -c[1] / d)
        stripes(o, a, b, top, Y, nn, .8)
        o.cuts = None
    for x, nx in ((lx0, 1), (lx1, -1)):
        A, B = ((x, P0), (x, apse)) if nx > 0 else ((x, apse), (x, P0))
        stripes(o, A, B, yb, Y, (nx, 0))
    for A, B in zip(arc, arc[1:]):
        lowwall(o, A, B, Y)
    # 弧顶外面补回石台面
    for i in range(12):
        a, b = ring[i], ring[i + 1]
        k_ = (lx0, lz0) if i < 6 else (lx1, lz0)
        T = [(k_[0], Y, k_[1]), (a[0], Y, a[1]), (b[0], Y, b[1])]
        N_ = np.cross(np.subtract(T[2], T[0]), np.subtract(T[1], T[0]))
        if N_[1] < 0:
            T = [T[0], T[2], T[1]]
        o.s.add('ground', T, (0, 1, 0), [(p[0], p[2]) for p in T], [(0, 1, 2)], C=(1, 1, 1), U0=(4, 0, 0, 0))
        o.col.append(np.array(T, float))
    T = [(lx0, Y, lz0), (mx, Y, apse - r_), (lx1, Y, lz0)]
    # 车道洞里：顶、两壁、卷帘门
    o.s.box('facade', (mx, top + .15, 146.0), (lx1 - lx0, .3, 12.0), 0, top=False, bottom=True, C=(.42, .42, .41), **wallk(CONC))
    for x, nx in ((lx0, 1), (lx1, -1)):
        A, B = ((x, apse), (x, 141.0)) if nx > 0 else ((x, 141.0), (x, apse))
        fq(o, A, B, yb, top, BLANK, 3, 3, .5, (.60, .60, .58), PAINT, 0, yb, 0, (nx, 0))
        o.wallcol(A, B, yb - .5, Y)
        o.s.box('flat', (x + nx * .03, yb + 1.0, (apse + 141) / 2), (.03, .16, apse - 141), 0, C=(.80, .60, .08, .6))
    o.s.box('flat', (mx, (yb + top) / 2, 141.0), (lx1 - lx0, top - yb, .12), 0, C=(.52, .54, .56, .35))
    for i in range(14):
        o.s.box('flat', (mx, yb + .1 + i * .21, 141.08), (lx1 - lx0, .03, .05), 0, C=(.34, .35, .37, .4))
    o.solid((mx, yb + 1.6, 140.9), (lx1 - lx0, 3.6, .3))
    for z in (143.5, 148.0):
        o.s.box('glow_white', (mx, top - .06, z), (2.4, .05, .2), 0, bottom=True, top=False)
        o.lights.append((mx, top - .4, z, 7, 1.1, 0))
    # 南段两侧的护墙，跟着坡走
    zz = [P0, 168.0, 172.0, 176.0, 180.0, lz1]
    for a, b in zip(zz, zz[1:]):
        for x, nx in ((lx0, 1), (lx1, -1)):
            hi = max(g.y1(x - nx * .6, a), g.y1(x - nx * .6, b)) + K
            if nx < 0 or a >= 168:
                hi = max(hi, y)
            A, B = ((x, b), (x, a)) if nx > 0 else ((x, a), (x, b))
            if hi > min(fl(a), fl(b)) + .05:
                stripes(o, A, B, min(fl(a), fl(b)) - .1, hi, (nx, 0))
            lowwall(o, (x, a), (x, b), hi - .02, .8)
            if nx > 0 and a < 168:
                fq(o, (x, a), (x, b), y - .2, hi, BLANK, 3, 3, .3, (.8, .8, .78), GRANITE, 0, y, 0, (-1, 0))
    o.under.append(dict(k='ramp', open=1, x0=lx0, x1=lx1, z=[p[0] for p in prof[::-1]], y=[round(p[1], 2) for p in prof[::-1]], cov=lz0))
    # 圆形采光井
    wx, wz = -36.2, 143.4
    pts = G.disc(wx, wz, 2.2, 24)
    for a, b in zip(pts, pts[1:] + pts[:1]):
        c = ((a[0] + b[0]) / 2 - wx, (a[1] + b[1]) / 2 - wz)
        n2 = (c[0] / 2.2, c[1] / 2.2)
        fq(o, b, a, Y - .1, Y + 1.15, BLANK, 3, 3, .4, (.52, .53, .54), GRANITE, 0, Y, 0, n2)
        i0, i1 = [(wx + (q[0] - wx) * .86, wz + (q[1] - wz) * .86) for q in (a, b)]
        fq(o, i0, i1, Y + .1, Y + 1.15, BLANK, 3, 3, .4, (.40, .41, .42), GRANITE, 0, Y, 0, (-n2[0], -n2[1]))
        Q = [(a[0], Y + 1.15, a[1]), (b[0], Y + 1.15, b[1]), (i1[0], Y + 1.15, i1[1]), (i0[0], Y + 1.15, i0[1])]
        if np.cross(np.subtract(Q[3], Q[0]), np.subtract(Q[1], Q[0]))[1] < 0:
            Q = Q[::-1]
        o.s.quad('flat', *Q, n=(0, 1, 0), C=(.72, .72, .70, .6))
    v, t = G.triangulate(G.disc(wx, wz, 1.92, 24))
    o.s.add('flat', [(a, Y + .12, b) for a, b in v], (0, 1, 0), v, t, C=(.03, .035, .04, .9))
    o.solid((wx, Y + .6, wz), (3.3, 1.3, 3.3))
    o.solid((wx, Y + .6, wz), (3.3, 1.3, 3.3), math.pi / 4)
    # 下沉场地：蓝紫色单片场，四周石墙；北头的台阶是为了走得下去加的
    x0, z0, x1, z1 = L.WELL_COURT
    yc = y
    o.s.quad('ground', (x0, yc, z0), (x1, yc, z0), (x1, yc, z1), (x0, yc, z1), uv=((x0, z0), (x1, z0), (x1, z1), (x0, z1)), n=(0, 1, 0), C=(.42, .60, .62), U0=(9, 0, 0, 0))
    o.col.append(np.array([(x0, yc, z0), (x1, yc, z0), (x1, yc, z1), (x0, yc, z0), (x1, yc, z1), (x0, yc, z1)], float))
    q = lambda a, b, c, d, C, h=.012: o.s.quad('flat', (a, yc + h, b), (c, yc + h, b), (c, yc + h, d), (a, yc + h, d), n=(0, 1, 0), C=C)
    q(x0 + 1.0, z0 + 5.5, x1 - 1.0, z1 - 4.5, (.22, .20, .46, .8))
    a, b, c, d = x0 + 1.4, z0 + 6.0, x1 - 1.4, z1 - 5.0
    for u in ((a, b, c, b + .06), (a, d - .06, c, d), (a, b, a + .06, d), (c - .06, b, c, d), (a, (b + d) / 2 - .03, c, (b + d) / 2 + .03), (a, b + 6, c, b + 6.06), (a, d - 6.06, c, d - 6), ((a + c) / 2 - .03, b + 6, (a + c) / 2 + .03, d - 6)):
        q(*u, (.88, .88, .86, .7), .018)
    stripes(o, (x1, z0), (x0, z0), yc, Y, (0, 1)) if False else None
    stripes(o, (x0, z0), (x1, z0), yc, Y, (0, 1))
    stripes(o, (x1, z1), (x0, z1), yc, Y, (0, -1))
    stripes(o, (x0, z1), (x0, z0), yc, Y, (1, 0))
    stripes(o, (x1, z0), (x1, z1), yc, Y, (-1, 0))
    for A, B in (((x0, z1), (x1, z1)), ((x0, z0), (x0, z1)), ((x1, z0), (x1, z1)), ((x0 + 2.2, z0), (x1, z0))):
        lowwall(o, A, B, Y)
    m = 18
    for i in range(m):
        h = Y - (Y - yc) * i / m
        o.s.box('facade', (x0 + 1.1, (h + yc) / 2 - (Y - yc) / m / 2, z0 + (i + .5) * .3), (2.2, h - yc - (Y - yc) / m + .001, .3), 0, C=(.82, .82, .80), **wallk(GRANITE)) if h - yc > (Y - yc) / m + .01 else None
    o.col.append(np.array([(x0, Y, z0), (x0 + 2.2, Y, z0), (x0 + 2.2, yc - .02, z0 + m * .3), (x0, Y, z0), (x0 + 2.2, yc - .02, z0 + m * .3), (x0, yc - .02, z0 + m * .3)], float))
    o.solid((x0 + 2.3, yc + .9, z0 + 2.4), (.12, Y - yc - .2, 4.4))
    o.under.append(dict(k='room', open=1, r=[x0, z0, x1, z1], y=yc, h=Y - yc))
    # 石台面：浅色大方砖，褐色分格线
    dcx, dcz = L.DRUM
    far = lambda x, z, m_: math.hypot(x - dcx, z - dcz) > 20.6 + m_
    inrect = lambda x, z, R_: R_[0] - .2 < x < R_[2] + .2 and R_[1] - .2 < z < R_[3] + .2
    good = lambda x, z: far(x, z, .2) and not inrect(x, z, L.WELL_COURT) and not inrect(x, z, L.LANE)
    for ax in (0, 1):
        for u in np.arange(-100.5, -26, 4.0) if ax == 0 else np.arange(106.5, 164, 4.0):
            for w in np.arange(105, 164, 1.0) if ax == 0 else np.arange(-102.4, -26, 1.0):
                x, z = (u, w + .5) if ax == 0 else (w + .5, u)
                if not good(x, z) or z > 163.6 or x > -26:
                    continue
                Q = (x - .09, z - .5, x + .09, z + .5) if ax == 0 else (x - .5, z - .09, x + .5, z + .09)
                o.s.quad('flat', (Q[0], Y + .012, Q[1]), (Q[2], Y + .012, Q[1]), (Q[2], Y + .012, Q[3]), (Q[0], Y + .012, Q[3]), n=(0, 1, 0), C=(.58, .47, .38, .9))
    # 玻璃罩出入口（西南角）
    gx, gz = -88.0, 172.5
    yg = g.y1(gx, gz) + K
    k = 10
    for i in range(k):
        a, b = math.pi * i / k, math.pi * (i + 1) / k
        P = lambda t, z: (gx - 2.6 * math.cos(t), yg + 2.9 * math.sin(t) ** .7, z)
        o.s.quad('glass', P(a, gz - 3.5), P(b, gz - 3.5), P(b, gz + 3.5), P(a, gz + 3.5), n=(-math.cos((a + b) / 2), math.sin((a + b) / 2), 0))
    for z in np.linspace(gz - 3.5, gz + 3.5, 5):
        for i in range(k):
            a, b = P(math.pi * i / k, z), P(math.pi * (i + 1) / k, z)
            m_ = [(p + q_) / 2 for p, q_ in zip(a, b)]
            o.s.box('flat', m_, (max(.08, abs(b[0] - a[0])), max(.08, abs(b[1] - a[1])), .08), 0, bottom=True, C=(.80, .82, .84, .3))
    o.solid((gx, yg + 1.4, gz), (5.2, 2.9, 7.0))
    # 墙脚的绿篱
    for x in np.arange(-98, -50, 4.8):
        if abs(x + 2.4 - gx) > 5:
            o.put('hedge', x + 2.4, g.y1(x + 2.4, 170.2) + K, 170.2, 0, (4.8, .7, 1.0), (.95, 1, .85))


def dorm_roofs(o):
    """宿舍楼顶：北侧橙红色楼梯间，南半边架在半空的玻璃棚和光伏板。照 2020-11 航拍和 2026-03-13 卫星图"""
    for b in L.BLD:
        if not b.get('no'):
            continue
        q = np.array(b['p'])
        x0, x1 = q[:, 0].min(), q[:, 0].max()
        z1 = q[:, 1].max()
        z0 = -33.1 if b['no'] == '1' else q[:, 1].min()
        if b['no'] == '1':
            z0 = -11.9
        y = b['ytop']
        import mid_ext
        mid_ext.dorm_ext(o, b)
        o.s.box('facade', (x0 + 3.3, y + 1.7, z1 - 11.4), (5.6, 3.4, 5.2), 0, C=L.DORM_C, **wallk(BRICK))      # 西头小楼梯间
        o.solid((x0 + 3.3, y + 1.7, z1 - 11.4), (5.6, 3.4, 5.2))
        cx, cz = x1 - 7.6, z0 + 3.9
        o.s.box('facade', (cx, y + 2.6, cz), (13.0, 5.2, 6.2), 0, C=L.DORM_C, **wallk(BRICK))
        o.s.box('flat', (cx, y + 5.3, cz), (13.5, .2, 6.7), 0, bottom=True, C=(.66, .64, .60, .8))
        o.solid((cx, y + 2.6, cz), (13.0, 5.2, 6.2))
        for i in range(3):
            o.s.box('flat', (cx - 4 + i * 4, y + 3.6, cz - 3.12), (1.6, 1.2, .06), 0, C=(.12, .15, .18, .2))
        za, zb, h = z1 - 8.6, z1 - .9, y + 3.5
        xa, xb = x0 + 1.0, x1 - 1.0
        n = int((xb - xa) / 4.6)
        for i in range(n + 1):
            x = xa + (xb - xa) * i / n
            for z in (za, zb):
                o.s.box('flat', (x, (y + h) / 2, z), (.16, h - y, .16), 0, C=(.74, .76, .78, .4))
                o.post.append((x, y, z, .12, 3.5))
            o.s.box('flat', (x, h, (za + zb) / 2), (.12, .2, zb - za), 0, bottom=True, C=(.74, .76, .78, .4))
        for z in (za, (za + zb) / 2, zb):
            o.s.box('flat', ((xa + xb) / 2, h + .02, z), (xb - xa, .16, .12), 0, bottom=True, C=(.74, .76, .78, .4))
        xm = xa + (xb - xa) * .48
        o.s.box('glass', ((xa + xm) / 2, h + .16, (za + zb) / 2), (xm - xa, .05, zb - za), 0, bottom=True)
        if b['no'] in '24':                                      # 2、4 号楼光伏铺满整个屋面，3 号楼没有（2026-03-13 卫星图）
            for i in range(int((x1 - 15.5 - x0 - 10) / 2.1)):
                for z in np.arange(z0 + 2.4, za - 5.4 if b['no'] == '9' else za - 1.8, 3.6):
                    if x0 + 9.5 + i * 2.1 < x0 + 7 and z > z1 - 15:
                        continue
                    o.s.box('flat', (x0 + 10.5 + i * 2.1, y + 1.0, z), (1.96, .06, 3.2), 0, bottom=True, C=(.05, .07, .13, .15))
                    if i % 2 == 0:
                        o.s.box('flat', (x0 + 10.5 + i * 2.1, y + .5, z), (.08, 1.0, .08), 0, C=(.74, .76, .78, .4))
        for i in range(int((xb - xm) / 2.1) if b['no'] != '3' else 0):
            for z in (za + 2.0, zb - 2.0):
                o.s.box('flat', (xm + 1.2 + i * 2.1, h + .22, z), (1.96, .06, 3.3), 0, bottom=True, C=(.05, .07, .13, .15))


def pool(o):
    x0, z0, x1, z1 = -12, 51, 59, 82                              # 卫星图屋面约 72.5×34 米（原先 78×32）
    y = L.YARD_Y + .1 + K
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    for a, b, n in (((x1, z0), (x0, z0), (0, -1)), ((x0, z0), (x0, z1), (-1, 0)), ((x0, z1), (x1, z1), (0, 1)), ((x1, z1), (x1, z0), (1, 0))):
        ln = math.dist(a, b)
        k = int(ln / 1.4)
        t = ((b[0] - a[0]) / ln, (b[1] - a[1]) / ln)
        glass = n == (-1, 0)
        o.cuts = (a, t, [(x1 - L.POOL_DOOR[1], x1 - L.POOL_DOOR[0], y - 1.5, y + 2.7)]) if n == (0, -1) else None
        # 深浅两种灰石板竖条，宽窄不一；临路两面还有一道道竖棱（学校街景全景 2021-10-13）
        rng, u, i = random.Random(int(a[0] * 7 + a[1])), 0.0, 0
        while u < ln - .01:
            w = min(ln - u, rng.choice((.9, 1.2, 1.5, 2.1)) if i % 2 == 0 else rng.choice((.35, .6, .9)))
            A, B = (a[0] + t[0] * u, a[1] + t[1] * u), (a[0] + t[0] * (u + w), a[1] + t[1] * (u + w))
            fq(o, A, B, y - .8, y + (1.1 if glass else 8.2), BLANK, 3, 3, .3, (.50, .50, .51) if i % 2 == 0 else (.17, .17, .18), GRANITE, u, y, 0, n)
            u, i = u + w, i + 1
        yw = math.atan2(t[1], t[0])
        if n == (0, -1):
            for i in range(int(ln / .62)):
                u = .3 + i * .62
                if x1 - L.POOL_DOOR[1] - .3 < u < x1 - L.POOL_DOOR[0] + .3:
                    continue
                c = (a[0] + t[0] * u + n[0] * .13, a[1] + t[1] * u + n[1] * .13)
                o.s.box('facade', (c[0], y + 3.75, c[1]), (.20, 8.6, .26), yw, C=(.52, .52, .53) if i % 5 else (.30, .30, .31), **wallk(GRANITE))
        if glass:
            w = ln / round(ln / 1.6)
            fq(o, a, b, y + 1.1, y + 5.6, CURTAIN, w, 2.25, .35, (.24, .40, .46), METAL, 0, y + 1.1, 2, n)
            fq(o, a, b, y + 5.6, y + 8.2, BLANK, 3, 3, .3, (.50, .50, .51), GRANITE, 0, y, 0, n)
        o.wallcol(a, b, y - 1, y + 8)
        o.cuts = None
    # 平屋面，矮女儿墙；中西段两排设备板，东头三分之一空着（2026-03-13 卫星图）
    q = G.pos([(x0, z0), (x1, z0), (x1, z1), (x0, z1)])
    roof(o, q, y + 7.5)
    parapet(o, q, y + 7.5, .7, tint=(.50, .50, .51), layer=GRANITE)
    for i in range(5):
        for z in (57.0, 63.5):
            cx = x0 + 9 + i * 9.4
            o.s.box('facade', (cx, y + 7.75, z), (8.4, .5, 4.6), 0, C=(.55, .50, .47), **wallk(METAL))
            for k in range(6):
                o.s.box('flat', (cx - 3.5 + k * 1.4, y + 8.06, z), (1.2, .12, 4.3), 0, C=(.46, .40, .38, .4))
    o.s.box('flat', (x1 - 4.5, y + 7.54, (z0 + z1) / 2), (7.5, .06, z1 - z0 - 3), 0, C=(.30, .42, .40, .8))
    sign(o, 'pool', (x1 - 20, y + 5.6, z0 - .29), (0, -1), 1.1)


def plaza(o):
    g = o.g
    # 大台阶：自广场上到场馆平台
    xa, xb = -45.0, -18.5
    y0, y1 = L.YARD_Y + K + .02, L.SPORT_Y + K + .02
    n = 16
    for i in range(n):
        z = 84.0 + i * .5
        y = y0 + (y1 - y0) * (i + 1) / n
        o.s.box('facade', ((xa + xb) / 2, y - .5, z + .5), (xb - xa, 1.0, 1.0), 0, C=(.80, .79, .76), **wallk(GRANITE))
    o.col.append(np.array([(xa, y0 - .02, 83.7), (xb, y0 - .02, 83.7), (xb, y1, 92), (xa, y0 - .02, 83.7), (xb, y1, 92), (xa, y1, 92)], float))
    for x in (xa - .25, xb + .25, (xa + xb) / 2):
        for i in range(5):
            z = 84.6 + i * 1.7
            y = y0 + (y1 - y0) * min(1, (z - 84) / 8)
            o.s.box('flat', (x, y + .5, z), (.05, 1.0, .05), 0, C=(.72, .73, .75, .25))
        A, B = (x, y0 + 1.0, 84.4), (x, y1 + 1.0, 91.8)
        o.s.quad('flat', (x - .03, A[1] + .03, A[2]), (x - .03, B[1] + .03, B[2]), (x + .03, B[1] + .03, B[2]), (x + .03, A[1] + .03, A[2]), n=(0, 1, 0), C=(.72, .73, .75, .25))
        for sg in (-1, 1):
            q = [(x + sg * .03, A[1] + .03, A[2]), (x + sg * .03, B[1] + .03, B[2]), (x + sg * .03, B[1] - .04, B[2]), (x + sg * .03, A[1] - .04, A[2])]
            o.s.quad('flat', *(q if sg < 0 else [q[1], q[0], q[3], q[2]]), n=(sg, 0, 0), C=(.66, .67, .69, .25))
    # 接单牌
    bx, bz = L.POI['board']
    y = g.y1(bx, bz) + K
    o.s.box('facade', (bx, y + .15, bz), (5.0, .3, 1.0), 0, C=(.66, .66, .64), **wallk(GRANITE))
    for d in (-2.2, 2.2):
        o.s.box('flat', (bx + d, y + 1.7, bz), (.16, 3.4, .22), 0, C=(.16, .17, .18, .4))
    o.s.box('flat', (bx, y + 1.95, bz), (4.3, 2.3, .16), 0, bottom=True, C=(.90, .89, .86, .5))
    for sg in (-1, 1):
        sign(o, 'board', (bx, y + 2.72, bz + sg * .09), (0, sg), .72, fill=4.2)
        sign(o, 'board_info', (bx, y + 2.05, bz + sg * .09), (0, sg), .42, 4.1)
    o.s.box('flat', (bx, y + 3.42, bz), (4.9, .12, .9), 0, bottom=True, C=(.70, .20, .10, .5))
    o.solid((bx, y + 1.2, bz), (4.8, 2.6, .5))
    o.lights.append((bx, y + 3.0, bz - 1.4, 6, 1.0, 1))
    # 花坛、旗杆
    for x, z in ((-46.6, 62), (-20.2, 61)):
        y = g.y1(x, z) + K
        o.s.box('facade', (x, y + .24, z), (2.0, .5, 9), 0, C=(.74, .73, .70), **wallk(GRANITE))
        o.put('hedge', x, y + .4, z, math.pi / 2, (8.4, .8, 1.5), (1, 1, .9))
        o.solid((x, y + .5, z), (2, 1.0, 9))
    # 场馆平台北缘的绿篱坡
    for x in np.arange(-97, -51, 4.6):
        o.put('hedge', x + 2.3, g.y1(x + 2.3, 103) + K, 103, 0, (4.6, .8, 1.2), (.9, 1, .85))


# ---------- 桃李苑 ----------
def canteen(o):
    import m19
    g = o.g
    y = next(f['yy'] for f in L.FLAT if f['k'] == 'canteen') + K
    L.HERO['canteen']['y'] = y
    D = 17.5                                   # 0.19.0：正楼按实景退到内院南边，室内整体南移
    x0, x1, z0, z1 = m19.X0, m19.X1, 52.3 + D, 79.6 + D
    H = 4.2
    zf = m19.ZF
    m19.front(o, y, H, y + 4.7)
    m19.shell(o, y)
    # 门厅和餐厅之间：玻璃隔断，两个敞开的入口；西段背后是艺术教学中心，东段背后是台阶，都是实墙
    yf = y + .02
    doors = [(-225.0, 3.0), (-217.0, 3.4)]
    gx = (-213.0, -228.5)
    for a, b in ((x1, gx[0]), (gx[1], x0)):
        fq(o, (b, zf + .2), (a, zf + .2), y, y + H, BLANK, 3, 3, .4, (.90, .88, .83), TILE, 0, y, 0, (0, 1))
        o._wall((a, zf), (b, zf), y - 1, y + H)
    xs = [gx[0]] + [v_ for d, w in doors[::-1] for v_ in (d + w / 2, d - w / 2)] + [gx[1]]
    for i in range(0, len(xs), 2):
        a, b = xs[i], xs[i + 1]       # 朝北，从外面看由左(东)到右(西)
        fq(o, (a, zf), (b, zf), y - .5, y + .55, BLANK, 3, 3, .4, (.62, .60, .58), GRANITE, 0, y, 0, (0, -1))
        o.s.box('flat', ((a + b) / 2, y + .57, zf + .05), (a - b, .06, .34), 0, C=(.72, .71, .68, .5))
        fq(o, (b, zf + .2), (a, zf + .2), y, y + .55, BLANK, 3, 3, .4, (.86, .85, .82), TILE, 0, y, 0, (0, 1))
        k = max(1, round((a - b) / 2.2))
        o.s.box('glass', ((a + b) / 2, y + 2.05, zf + .1), (a - b, 2.9, .03), 0, top=False)
        for j in range(k + 1):
            o.s.box('flat', (b + (a - b) * j / k, y + 2.05, zf + .1), (.09, 2.95, .12), 0, C=(.36, .37, .38, .4))
        o.s.box('flat', ((a + b) / 2, y + 2.65, zf + .1), (a - b, .06, .10), 0, bottom=True, C=(.36, .37, .38, .4))
        o.solid(((a + b) / 2, y + 1.6, zf + .1), (a - b, 4.0, .3))
    fq(o, (gx[0], zf), (gx[1], zf), y + 3.5, y + H, BLANK, 3, 3, .4, (.60, .59, .57), GRANITE, 0, y, 0, (0, -1))
    fq(o, (gx[1], zf + .2), (gx[0], zf + .2), y + 3.4, y + H, BLANK, 3, 3, .4, (.92, .91, .88), PAINT, 0, y, 0, (0, 1))
    o.s.box('flat', (sum(gx) / 2, y + 3.46, zf + .1), (gx[0] - gx[1], .1, .3), 0, bottom=True, C=(.36, .37, .38, .4))
    for d, w in doors:
        for x in (d - w / 2, d + w / 2):
            o.s.box('flat', (x, y + 1.75, zf + .1), (.16, 3.4, .30), 0, C=(.36, .37, .38, .4))
        o.s.box('flat', (d, y + .03, zf - 1.4), (w, .02, 1.8), 0, C=(.40, .10, .08, 1.0))
    # 室内
    o.s.quad('facade', (x0, yf, z0 - .2), (x1, yf, z0 - .2), (x1, yf, z1), (x0, yf, z1), uv=((x0, z0), (x1, z0), (x1, z1), (x0, z1)), n=(0, 1, 0), C=(.80, .78, .74), UV2=(TILE, 0), U0=(14, 3, 3, .5))
    from inner import Room
    R_ = Room(o, .55)                          # 吊顶按室内灯算亮度，以前黑乎乎的
    R_.ceil(x0, z0 - .2, x1, z1, y + H)
    R_.lamp((x0 + x1) / 2, y + 1.0, (z0 + z1) / 2, 60)
    R_.flush()
    ps = dict(C=(.90, .88, .83), UV2=(TILE, 0), U0=(BLANK, 3, 3, .2))
    for a, b, n in (((x0, z1), (x0, z0 - .2), (1, 0)), ((x1, z0 - .2), (x1, z1), (-1, 0))):
        o.cuts = ((x1, z0 - .2), (0, 1), [(63.3 + D - z0 + .2, 65.3 + D - z0 + .2, y - 1.5, y + 2.6)]) if n[0] < 0 else None        # 通楼梯间
        fq(o, a, b, y, y + H, BLANK, 3, 3, .2, (.90, .88, .83), TILE, 0, y, 0, n)
        fq(o, (a[0] + n[0] * .01, a[1]), (b[0] + n[0] * .01, b[1]), y, y + 1.1, BLANK, 3, 3, .2, (.50, .22, .16), TILE, 0, y, 0, n)
        o.wallcol(a, b, y - 1, y + H)
    o.cuts = None
    zk = z1 - 5.2           # 窗口线
    o.L_canteen = dict(x0=x0, x1=x1, z0=z0, z1=z1, y=y, zk=zk)
    # 后厨隔墙：窗口以上是菜单灯箱
    fq(o, (x1, zk), (x0, zk), y + 2.5, y + H, BLANK, 3, 3, .2, (.80, .30, .20), PAINT, 0, y, 0, (0, -1))
    o.s.box('flat', ((x0 + x1) / 2, y + 2.48, zk + .1), (x1 - x0, .06, .3), 0, bottom=True, C=(.7, .7, .68, .3))
    o.s.box('facade', ((x0 + x1) / 2, y + .52, zk - .1), (x1 - x0, 1.04, .7), 0, C=(.82, .80, .76), UV2=(TILE, 0), U0=(BLANK, 3, 3, .4))
    o.s.box('flat', ((x0 + x1) / 2, y + 1.07, zk - .15), (x1 - x0, .06, .95), 0, C=(.72, .73, .74, .2))
    o.solid(((x0 + x1) / 2, y + 1.2, zk), (x1 - x0, 3.0, .8))
    fq(o, (x1, z1), (x0, z1), y, y + H, BLANK, 3, 3, .2, (.84, .85, .85), TILE, 0, y, 0, (0, -1))
    n = 5
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        o.s.box('facade', (x, y + H / 2, zk), (.5, H, .5), 0, C=(.90, .88, .83), UV2=(TILE, 0), U0=(BLANK, 3, 3, .4))
    for i, k in enumerate(('menu1', 'menu2', 'pickup', 'menu3', 'banner1')):
        x = x0 + (x1 - x0) * (i + .5) / n
        o.s.box('flat', (x, y + 3.25, zk - .12), (6.2, 1.1, .2), 0, bottom=True, C=(.85, .85, .83, .5))
        sign(o, k, (x, y + 3.25, zk - .235), (0, -1), 1.0, 6.0)
        # 保温台、灯、餐具
        for j in range(4):
            o.s.box('flat', (x - 2.4 + j * 1.6, y + 1.14, zk - .1), (1.2, .12, .55), 0, C=(.55, .56, .57, .15))
            o.s.box('flat', (x - 2.4 + j * 1.6, y + 1.17, zk - .1), (1.0, .10, .42), 0, C=((.62, .22, .08, .7), (.30, .42, .12, .7), (.72, .52, .20, .7), (.56, .14, .10, .7))[(i + j) % 4])
        o.s.box('glass', (x, y + 1.55, zk - .5), (6.4, .7, .02), 0)
        o.s.box('glow_warm', (x, y + 2.42, zk - .1), (5.6, .05, .16), 0, bottom=True)
        o.solid((x, y + .95, z1 - 1.0), (6.4, 1.9, .9))
        o.s.box('flat', (x, y + .95, z1 - 1.0), (6.4, 1.9 if i % 2 else 1.0, .9), 0, C=(.62, .63, .64, .2))
        o.s.box('flat', (x, y + 2.9, z1 - 1.1), (6.0, .7, 1.4), 0, bottom=True, C=(.66, .67, .68, .2))
        o.lights.append((x, y + 2.9, zk - 2.2, 7.5, 1.1, 0))
    # 柱、灯盘、吊扇、桌椅
    for i in range(1, 5):
        for z in (60.5 + D, 68.5 + D):
            x = x0 + (x1 - x0) * i / 5
            o.s.box('facade', (x, y + H / 2, z), (.6, H, .6), 0, C=(.88, .86, .82), UV2=(TILE, 0), U0=(BLANK, 3, 3, .4))
            o.s.box('flat', (x, y + .6, z), (.64, 1.2, .64), 0, top=False, C=(.50, .16, .12, .4))
            o.solid((x, y + 1.6, z), (.6, 3.4, .6))
    for i in range(6):
        for z in (55.5 + D, 61 + D, 66.5 + D, 72 + D):
            x = x0 + (x1 - x0) * (i + .5) / 6
            o.s.box('glow_white', (x, y + H - .03, z), (1.2, .05, .3), 0, bottom=True, top=False)
    o.seats = []
    for i in range(10):
        for j, z in enumerate(D + q for q in (55.6, 58.0, 63.0, 65.4, 70.4)):
            x = x0 + 3.0 + i * 3.45
            if any(abs(x - d) < w * .75 for d, w in doors) and z < 57 + D or abs(x + 228.6) < 1.2:
                continue
            o.put('table', x, yf, z, 0, 1)
            o.solid((x, y + .55, z), (1.6, 1.0, 1.5))
            o.seats.append((x, z))
    sign(o, 'banner2', (x0 + .03, y + 3.2, 63 + D), (1, 0), .8, 9)
    sign(o, 'banner1', (x1 - .03, y + 3.62, 63 + D), (-1, 0), .8, 9)
    o.lights += [(x0 + (x1 - x0) * f, y + 3.6, 62 + D, 13, 1.4, 0) for f in (.2, .5, .8)]


# ---------- 其他 ----------
def misc(o, st):
    g = o.g
    R = L.ROADS
    # 修车铺，朝槽郢路敞开
    x, z = L.POI['garage']
    a = math.radians(7)
    y = g.y1(x, z + 4) + K
    cs, sn = math.cos(a), math.sin(a)
    P = lambda u, w: (x + cs * u - sn * w, z + sn * u + cs * w)
    for u, w, ex, ez in ((0, -4.4, 12, .25), (-6, 0, .25, 9), (6, 0, .25, 9)):
        c = P(u, w)
        o.s.box('facade', (c[0], y + 1.9, c[1]), (ex, 4.6, ez), a, C=(.80, .78, .72), **wallk(PLASTER))
        o.solid((c[0], y + 1.9, c[1]), (ex, 4.4, ez), a)
    c = P(0, .4)
    o.s.box('facade', (c[0], y + 4.3, c[1]), (12.8, .24, 10.4), a, bottom=True, C=(.34, .42, .52), **wallk(METAL))
    c = P(0, .3)
    o.s.box('facade', (c[0], y - .2, c[1]), (12, .44, 9.2), a, C=(.58, .57, .55), **CK)
    c = P(0, 5.78)
    n = (-sn, cs)
    o.s.box('flat', (c[0] - n[0] * .1, y + 4.15, c[1] - n[1] * .1), (12.6, 1.2, .16), a, bottom=True, C=(.12, .24, .46, .5))
    sign(o, 'garage', (c[0], y + 4.15, c[1]), n, 1.1, fill=12.4)
    for u in (-4.6, -3.7):
        for k in range(4):
            c = P(u, -3.5)
            o.put('tyre', c[0], y + .12 + k * .23, c[1], 0, 1)
    c = P(4.6, -3.6)
    o.s.box('flat', (c[0], y + .55, c[1]), (1.8, 1.1, .7), a, C=(.62, .10, .08, .4))
    c = P(5.0, 2.5)
    o.put('crate', c[0], y + .03, c[1], a, 1)
    c = P(0, 0)
    o.lights.append((c[0], y + 3.6, c[1], 9, 1.4, 0))
    c = P(0, 0)
    o.s.box('glow_white', (c[0], y + 4.12, c[1]), (6, .05, .25), a, bottom=True)
    # 公交站
    for (px, pz), k, key in (((-151, -257), 'HS', 'bus1'), ((-10, -300), 'HN', 'bus2'), ((313, -271), 'HS', 'bus3'), ((-168, -297), 'HN', 'bus1'), ((-60, -262), 'HS', 'bus2'), ((-314, -96), 'FX', 'bus1'), ((-333, -60), 'FXL', 'bus1'),
                             # OSM 标了站点、以前漏掉的三处
                             ((366.2, -303.3), 'HN', 'bus3'), ((701.9, -280.1), 'HS', 'bus4'), ((454.7, -214.1), 'JW', 'bus4')):
        d = 1
        if k == 'FXL':
            k, d = 'FX', -1
        ln = R[k]['line']
        _, _, s = G.project(ln, [(px, pz)])
        f = st.local(k, float(s[0]), d * (R[k]['w'] / 2 + 2.3), d)
        c = f(0, 0)
        o1 = f(0, 1)
        n = (o1[0] - c[0], o1[1] - c[1])       # 背向道路
        shelter(o, c, (-n[0], -n[1]), key)
        o.bus.append((c[0], c[1], -n[0], -n[1]))
    # 路名牌
    for (px, pz), yaw, key in (((-309, -256), 0, 'road_hs'), ((-311, -250), 90, 'road_fx'), ((44, -259), 0, 'road_hs'), ((-313.5, 24), 90, 'road_fx'), ((-303.3, 45.0), 45, 'road_cy'), ((-303.4, 30.6), 0, 'road_dx'), ((-124, 47.5), 0, 'road_dx'), ((61, 47.5), 0, 'road_dx'), ((196, 223), 8, 'road_cy'), ((215, 216), -62, 'road_jz'), ((478, -262), 0, 'road_hs'), ((490, -262), -58, 'road_jz'), ((-139, 187), 10, 'road_cy')):
        px, pz = o.off((px, pz))
        y = g.y1(px, pz) + K
        a = math.radians(yaw)

        def board():
            o.s.box('flat', (px, y + 1.3, pz), (.08, 2.6, .08), a, C=(.80, .81, .82, .4))
            n = (-math.sin(a), math.cos(a))
            o.s.box('flat', (px, y + 2.35, pz), (1.75, .56, .05), a, bottom=True, C=(.80, .81, .82, .4))
            for sg in (-1, 1):
                sign(o, key, (px + n[0] * sg * .03, y + 2.35, pz + n[1] * sg * .03), (n[0] * sg, n[1] * sg), .52)
        o.piece('rs_' + key, 'rsign', (px, y, pz), a, board)
        o.pole(px, y, pz, .08, 2.6)
    # 龙门架指路牌
    for k, back, key in (('JW', 70, 'gant1'), ('JW', 190, 'gant2'), ('JE', 90, 'gant1'), ('HS', 520, 'gant2'), ('HN', 780, 'gant1'), ('HS', 960, 'gant3'), ('JE', 700, 'gant3')):
        ln = R[k]['line']
        tot = G.cum(ln)[-1]
        v = back if k[0] == 'J' else back
        if k == 'JW':
            v = 260 + back
        if k == 'JE':
            v = 230 + back * .5
        f = st.local(k, v, 0)
        w = R[k]['w'] / 2 + .8
        a, b = f(0, w), f(0, -.5)
        if not st.inplay(*a, m=30):
            continue
        y = max(g.y1(*a), g.y1(*b)) + K
        t = (f(1, 0)[0] - f(0, 0)[0], f(1, 0)[1] - f(0, 0)[1])
        yaw = math.atan2(b[1] - a[1], b[0] - a[0])
        o.s.box('flat', (a[0], y + 3.3, a[1]), (.32, 7.0, .32), yaw, C=(.74, .76, .78, .4))
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        o.s.box('flat', (m[0], y + 6.5, m[1]), (math.dist(a, b), .22, .22), yaw, bottom=True, C=(.74, .76, .78, .4))
        c = f(-.2, 1.6)
        o.s.box('flat', (c[0] + t[0] * .06, y + 6.1, c[1] + t[1] * .06), (6.2, 1.7, .08), yaw, bottom=True, C=(.60, .62, .64, .4))
        sign(o, key, (c[0], y + 6.1, c[1]), (-t[0], -t[1]), 1.6, 6.1, )
        o.post.append((a[0], y, a[1], .2, 6))
    # 槽郢路的电线杆和电线
    ln = R['CY']['line']
    pole = []
    for v in np.arange(22, G.cum(ln)[-1] - 18, 29):
        c = st.local('CY', float(v), 5.4)(0, 0)
        if not st.free(c[0], c[1], .3):
            c = st.local('CY', float(v) + 2, 5.4)(0, 0)
        if st.road_near([c])[0] or st.block([c])[0]:
            continue
        pole.append(c)
        y = g.y1(*c) + K
        _, t = G.at(ln, float(v))
        yw = math.atan2(-t[1], t[0])
        o.put('epole', c[0], y, c[1], yw, 1)
        o.post.append((c[0], y, c[1], .16, 6))
        st.take(c[0], c[1], .5)
    for a, b in zip(pole, pole[1:]):
        d = math.dist(a, b)
        if d > 70:
            continue
        ya, yb = g.y1(*a) + K, g.y1(*b) + K
        t = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        for lat, h in ((-.8, 7.9), (0, 8.0), (.8, 7.9), (.15, 6.6), (-.1, 6.45), (.05, 6.2)):
            pts = []
            for i in range(9):
                f = i / 8
                pts.append((a[0] + (b[0] - a[0]) * f - t[1] * lat, ya + (yb - ya) * f + h - (.9 if h > 7 else 1.1) * 4 * f * (1 - f), a[1] + (b[1] - a[1]) * f + t[0] * lat))
            r = .012 if h > 7 else .028
            for p, q in zip(pts, pts[1:]):
                o.s.quad('wire', (p[0], p[1] + r, p[2]), (q[0], q[1] + r, q[2]), (q[0], q[1] - r, q[2]), (p[0], p[1] - r, p[2]), C=(.05, .05, .055, 1))
    # 红棚报刊亭
    for (px, pz) in L.POI['kiosk']:
        k = 'CY'
        _, lat, s = G.project(R[k]['line'], [(px, pz)])
        _, t = G.at(R[k]['line'], float(s[0]))
        yaw = math.atan2(t[1], t[0])
        n = (t[1], -t[0]) if lat[0] > 0 else (-t[1], t[0])
        y = g.y1(px, pz) + K
        o.s.box('flat', (px, y + .55, pz), (3.0, 1.1, 1.8), yaw, C=(.24, .42, .40, .6))
        o.s.box('flat', (px, y + 1.6, pz), (2.9, 1.1, 1.66), yaw, C=(.24, .42, .40, .6))
        o.s.box('shopin', (px + n[0] * .80, y + 1.6, pz + n[1] * .80), (2.7, .98, .10), yaw, C=(1, 1, 1))
        o.s.box('flat', (px, y + 2.3, pz), (3.2, .3, 2.0), yaw, bottom=True, C=(.24, .42, .40, .6))
        c = (px + n[0] * 1.0, pz + n[1] * 1.0)
        o.put('awning', c[0], y + 2.3, c[1], math.atan2(n[0], n[1]), (3.2, 1, 1), (.72, .10, .07))
        sign(o, 'kiosk', (px + n[0] * 1.03, y + 2.55, pz + n[1] * 1.03), n, .42)
        o.solid((px, y + 1.2, pz), (3.0, 2.6, 1.8), yaw)
    # 边界：水马和绕行牌
    for k, v in L.CLOSE:
        ln = R[k]['line']
        f = st.local(k, v, 0)
        w = R[k]['w']
        w += 1.2
        for i in range(int(w / 1.9) + 1):                                 # 从路沿到路沿排满，车钻不过去
            c = f(0, (i - int(w / 1.9) / 2) * 1.9)
            _, t = G.at(ln, v)
            o.solid((c[0], g.y1(*c) + .5, c[1]), (1.9, 1.3, .5), math.atan2(t[1], t[0]) + math.pi / 2)
            o.put('wbar', c[0], g.y1(*c), c[1], math.atan2(t[1], -t[0]) + math.pi / 2, 1, (.90, .24, .06) if i % 2 else (.90, .90, .88))
        c = f(0, 0)
        _, t = G.at(ln, v)
        y = g.y1(*c)
        yaw = math.atan2(t[1], t[0]) + math.pi / 2
        o.s.box('flat', (c[0], y + 1.7, c[1]), (3.4, .8, .06), yaw, bottom=True, C=(.7, .7, .7, .5))
        for sg in (-1, 1):
            sign(o, 'dir_close', (c[0] + t[0] * sg * .04, y + 1.7, c[1] + t[1] * sg * .04), (t[0] * sg, t[1] * sg), .72, 3.3)
        for d in (-1.5, 1.5):
            q = f(0, d)
            o.s.box('flat', (q[0], y + .8, q[1]), (.07, 1.7, .07), yaw, C=(.7, .7, .7, .5))


AD = [0]


def shelter(o, c, n, key):
    """公交站亭，n 朝向道路"""
    y = o.g.y1(*c) + K
    t = (n[1], -n[0])
    yaw = math.atan2(t[1], t[0])
    W = lambda u, w: (c[0] + t[0] * u + n[0] * w, c[1] + t[1] * u + n[1] * w)
    p = W(0, .1)
    o.s.box('flat', (p[0], y + 2.75, p[1]), (8.4, .14, 2.0), yaw, bottom=True, C=(.30, .33, .36, .4))
    p = W(0, 1.05)
    o.s.box('flat', (p[0], y + 2.80, p[1]), (8.4, .34, .1), yaw, bottom=True, C=(.10, .42, .30, .4))
    for u in (-3.9, -1.3, 1.3, 3.9):
        p = W(u, -.7)
        o.s.box('flat', (p[0], y + 1.35, p[1]), (.12, 2.7, .12), yaw, C=STEEL)
    for u in (-2.6, 2.6):
        p = W(u, -.72)
        o.s.box('glass', (p[0], y + 1.35, p[1]), (2.4, 1.9, .03), yaw)
    p = W(0, -.72)
    o.s.box('flat', (p[0], y + 1.35, p[1]), (2.44, 1.94, .16), yaw, bottom=True, C=STEEL)
    AD[0] += 1
    for sg in (-1, 1):
        q = W(0, -.72 + sg * .088)
        sign(o, 'ad%d' % ((AD[0] + (sg > 0)) % 3), (q[0], y + 1.35, q[1]), (n[0] * sg, n[1] * sg), 1.78)
    p = W(0, -.1)
    o.s.box('flat', (p[0], y + .45, p[1]), (3.0, .06, .36), yaw, bottom=True, C=(.62, .63, .65, .25))
    p = W(5.0, .7)
    o.s.box('flat', (p[0], y + 1.4, p[1]), (.09, 2.8, .09), yaw, C=STEEL)
    for sg in (-1, 1):
        q = W(5.0 + sg * .02, .7)
        a = W(5.0 + sg, .7)
        q0 = W(5.0, .7)
        nn = ((a[0] - q0[0]), (a[1] - q0[1]))
        sign(o, key, (q[0] + nn[0] * .03, y + 2.5, q[1] + nn[1] * .03), nn, .42)
    p = W(0, -.7)
    o.solid((p[0], y + 1.3, p[1]), (8.0, 2.6, .2), yaw)


def signs(o):
    """楼名"""
    for q in o.signs:
        c, n, h = q['c'], q['n'], q['h']
        w, hh = sign(o, q['k'], c, n, h, q['max'])
        if q.get('back'):
            t = (n[1], -n[0])
            yaw = math.atan2(t[1], t[0])
            for u in np.linspace(-w * .45, w * .45, max(2, int(w / 2.4))):
                o.s.box('flat', (c[0] + t[0] * u - n[0] * .25, c[1] - .3, c[2] + t[1] * u - n[1] * .25), (.07, h * 1.3, .07), yaw, C=(.36, .37, .38, .5))
            for d in (-.3, .3):
                o.s.box('flat', (c[0] - n[0] * .12, c[1] + h * d, c[2] - n[1] * .12), (w, .07, .07), yaw, C=(.36, .37, .38, .5))


def ramps(o):
    """两处真实存在的台阶：裙楼下穿到院子"""
    pass
