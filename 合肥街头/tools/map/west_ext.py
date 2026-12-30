"""0.23.0 西校区单独做外形的东西：同步辐射实验室、图书馆塔楼、气膜馆、学术交流空间、北门、湖心岛和桥、栏杆、亭子。

依据：2026-03-13 卫星图（平面、屋面颜色）；学校三维校园地图（2026-12-25 看，颜色和体块）；学术交流空间照片的公开页面说明（弧形外墙、朝湖的露台）。
推断：各处的高度、窗的分格、看不到的立面、北门校名碑的尺寸。国家实验室只做外形，不做里面。"""
import math
import random
import numpy as np
import geo as G
import layout as L
import hero as H
import east as EA
from east_ext import eds as EA_EDS
from build import fq, roof, parapet, BLANK, WIN, TEACH, RIBBON, CURTAIN, TILE, CONC, PAINT, GRANITE, METAL
from builds import base, ring, band, occ, edges, fins, wk, sgn
from hero import frustum, wallk

K = L.KERB
D = L.WW.WS
WB = L.WW.WB
WT = (.90, .90, .88)


def shell(o, c, prof, C, n=48, mat='facade', col=True, k=None):
    """绕竖轴一圈的曲面：prof = [(半径, 高)]，从外往里、从低往高"""
    k = k or wk(METAL)
    A = [math.tau * i / n for i in range(n + 1)]
    s = 0.0
    for (r0, y0), (r1, y1) in zip(prof, prof[1:]):
        d = math.hypot(r0 - r1, y1 - y0)
        nr, ny = (y1 - y0) / d, (r0 - r1) / d
        for a, b in zip(A, A[1:]):
            P = [(c[0] + r * math.cos(t), y, c[1] + r * math.sin(t)) for r, t, y in ((r0, a, y0), (r0, b, y0), (r1, b, y1), (r1, a, y1))]
            m = (a + b) / 2
            nn = (nr * math.cos(m), ny, nr * math.sin(m))
            if np.dot(np.cross(np.subtract(P[3], P[0]), np.subtract(P[1], P[0])), nn) < 0:
                P = P[::-1]
            o.s.quad(mat, *P, uv=((r0 * a, s), (r0 * b, s), (r0 * b, s + d), (r0 * a, s + d)), n=nn, C=C, **(k if mat == 'facade' else {}))
        s += d


def synch(o, b):
    """国家同步辐射实验室：一圈两层的灰白环楼，中间深色圆屋面（只做外形）"""
    p, y, lo = base(o, b)
    yt = y + 9.6
    b['y0'], b['ytop'] = y, yt + 6
    GRY = (.84, .85, .84)
    ring(o, p, lo, y + .9, BLANK, 3, 3, (.58, .57, .55), GRANITE)
    ring(o, p, y + .9, yt + 1.0, RIBBON, 3.6, 4.35, GRY, TILE, 2)
    band(o, p, y + 4.9, y + 5.3, .16, (*WT, .7))
    band(o, p, yt + .7, yt + 1.15, .3, (*WT, .7))
    roof(o, p, yt, (.80, .80, .78))
    parapet(o, p, yt, 1.0, tint=GRY)
    occ(o, p, y, yt)
    c, r = WB.RING_DOME
    n = 60
    A = [(c[0] + r * math.cos(math.tau * i / n), c[1] + r * math.sin(math.tau * i / n)) for i in range(n)]
    ring(o, A, yt - .1, yt + 1.7, RIBBON, 3.0, 1.8, GRY, METAL, 1, col=False)
    shell(o, c, [(r + .5, yt + 1.6), (r + .5, yt + 1.85)], (*WT, 1), n)
    q = [(r * math.cos(t), yt + 1.85 + 5.2 * math.sin(t)) for t in np.linspace(0, math.pi / 2 - .12, 8)]
    shell(o, c, [(r + .5, yt + 1.85)] + q[1:], (.30, .32, .34), n)
    x = q[-1]
    shell(o, c, [x, (x[0], x[1] + .7), (.05, x[1] + 1.1)], (.62, .64, .66), 24)
    # 屋面上的放射线肋
    for i in range(24):
        a = math.tau * i / 24
        for (r0, y0), (r1, y1) in zip(q, q[1:]):
            m = (r0 + r1) / 2
            if m > 6:
                o.s.box('flat', (c[0] + m * math.cos(a), (y0 + y1) / 2 + .05, c[1] + m * math.sin(a)), (.12, abs(y1 - y0) + .12, r0 - r1 + .1), a - math.pi / 2, C=(.40, .42, .44, .5))
    # 南边门厅的雨篷和柱子
    e = max((q_ for q_ in edges(p) if q_[3][1] > .75 and -990 < q_[0][0] < -930), key=lambda q_: q_[4], default=None)
    if e:
        m = [(e[0][i] + e[1][i]) / 2 for i in (0, 1)]
        yaw = math.atan2(e[2][1], e[2][0])
        w = min(16, e[4] * .8)
        o.s.box('flat', (m[0] + e[3][0] * 2.4, y + 4.4, m[1] + e[3][1] * 2.4), (w, .5, 4.8), yaw, bottom=True, C=(*WT, .5))
        for u in (-.42, 0, .42):
            q_ = (m[0] + e[2][0] * w * u + e[3][0] * 4.3, m[1] + e[2][1] * w * u + e[3][1] * 4.3)
            gy = o.g.y1(*q_) + K
            H.column(o, *q_, gy, y + 4.2, .24, (.80, .80, .78, .6))
            o.post.append((*q_[:1], gy, q_[1], .26, 3.6))
        sgn(o, 'b_w_tb', (m[0] + e[3][0] * 4.86, y + 5.2, m[1] + e[3][1] * 4.86), e[3], .95, mx=w)


def libtower(o, b):
    """图书馆塔楼：褐色小方砖、一格格的窗；每面正中一段凸出来、再高一层，两边顶上是白墙圆拱窗，最上面两级退台机房。
    照图书馆网站的外景照片（2017 年上传，真实较旧）；从裙房屋面往上"""
    p = G.pos(b['p'])
    b['fp'] = p
    low = next(q for q in L.BLD if q['name'] == '西区图书馆')
    y0 = low['ytop'] - 1.6
    n = b['n']
    fh = 3.6
    yt = y0 + n * fh
    b['y0'], b['ytop'] = y0, yt + 10
    TY = WB.BROWN
    WH = (.90, .90, .88)
    Q = lambda A, B, u, v, ty, w, h, tn, ly, f, nn: fq(o, A, B, u, v, ty, w, h, .3 + A[0] % 1, tn, ly, 0, u, f, nn)
    for a, c, t, nn, d in edges(p):
        o._wall(a, c, y0, yt + 1.4)
        P = lambda u, e=0.0: (a[0] + t[0] * u + nn[0] * e, a[1] + t[1] * u + nn[1] * e)
        yaw = math.atan2(t[1], t[0])
        w = d * .33

        def pleat(u0, u1, off, u, v, k):                             # 竖向折面：一格一扇窗，窗面斜着，像手风琴（全景 west_0041）
            m = round((u1 - u0) / 2.5)
            b_ = (u1 - u0) / m
            for i in range(m):
                A, B, C_ = P(u0 + i * b_, off), P(u0 + (i + .8) * b_, off + .62), P(u0 + (i + 1) * b_, off)
                for s_, t_, ty, f in ((A, B, WIN, k), (B, C_, BLANK, 0)):
                    ln = math.dist(s_, t_)
                    tt = ((t_[0] - s_[0]) / ln, (t_[1] - s_[1]) / ln)
                    n2 = (tt[1], -tt[0])
                    if n2[0] * nn[0] + n2[1] * nn[1] < 0:
                        n2 = (-n2[0], -n2[1])
                    Q(s_, t_, u, v, ty, ln if f else 3, fh, TY, TILE, f, n2)
                q = [P(u0 + i * b_, off - .05), B, C_]
                for h, up in ((v, 1), (u, -1)):                          # 折面顶上、底下的小三角
                    o.s.add('facade', [(x, h, z) for x, z in q], (0, up, 0), q, [0, 1, 2, 0, 2, 1], C=(.80, .79, .76), **wk(PAINT))
        for u0, u1 in ((0, w), (d - w, d)):                          # 两边：到顶层以下是方格窗，顶层白墙圆拱
            pleat(u0 + .05, u1 - .05, .02, y0, yt - fh, n - 1)
            Q(P(u0), P(u1), yt - fh, yt + .5, BLANK, 3, 3, WH, PAINT, 0, nn)
            Q(P(u0), P(u1), yt + .5, yt + 1.4, BLANK, 3, 3, TY, TILE, 0, nn)
            for k in range(3):
                x = P(u0 + (u1 - u0) * (k + .5) / 3, .04)
                o.s.box('flat', (x[0], yt - fh + 1.5, x[1]), (.95, 1.5, .08), yaw, C=(.10, .13, .16, .15))
                for j in range(6):                                   # 拱头
                    h = (j + .5) / 6
                    o.s.box('flat', (x[0], yt - fh + 2.25 + h * .475, x[1]), (.95 * math.sqrt(1 - h * h), .085, .08), yaw, C=(.10, .13, .16, .15))
        e = 1.1                                                      # 正中凸出的一段，高一层
        Q(P(w, e), P(d - w, e), y0, yt + fh, WIN, (d - 2 * w) / 3, fh, TY, TILE, n + 1, nn)
        Q(P(w, e), P(d - w, e), yt + fh, yt + fh + 1.0, BLANK, 3, 3, TY, TILE, 0, nn)
        Q(P(w), P(w, e), y0, yt + fh + 1.0, BLANK, 3, 3, TY, TILE, 0, (-t[0], -t[1]))
        Q(P(d - w, e), P(d - w), y0, yt + fh + 1.0, BLANK, 3, 3, TY, TILE, 0, t)
    roof(o, p, yt)
    parapet(o, p, yt, 1.4, tint=TY)
    occ(o, p, y0, yt)
    c = tuple(np.mean(p, 0))
    e = max(edges(p), key=lambda q: q[4])
    d, yaw = e[4], math.atan2(e[2][1], e[2][0])
    s_ = d * .36
    for u, v in ((d + 2.2, s_), (s_, d + 2.2)):                      # 十字形的高出部分
        o.s.box('facade', (c[0], yt + fh / 2 + .5, c[1]), (u - .02, fh + 1.0 - .04, v - .02), yaw, C=TY, **wk(TILE))
    o.s.box('facade', (c[0], yt + fh + 2.6, c[1]), (8.4, 4.2, 8.4), yaw, C=TY, **wk(TILE))
    o.s.box('facade', (c[0], yt + fh + 5.6, c[1]), (5.0, 2.0, 5.0), yaw, C=TY, **wk(TILE))
    o.s.box('flat', (c[0], yt + fh + 8.6, c[1]), (.12, 4.0, .12), yaw, C=(.7, .7, .7, .4))


def bubble(o, b):
    """北门东边的白色气膜馆：四角圆、鼓起来的白膜，网格状拉索。用途没有查到，不写名字"""
    p, y, lo = base(o, b)
    b['y0'], b['ytop'] = y, y + 11
    x0, z0, x1, z1 = L.WW.WB.W.DOME
    c = ((x0 + x1) / 2, (z0 + z1) / 2)
    a, d = (x1 - x0) / 2, (z1 - z0) / 2
    y = lo + .4
    N, M = 48, 9

    def pt(i, j):
        t = math.tau * i / N
        f = math.pi / 2 * j / M
        s = lambda v, e: math.copysign(abs(v) ** e, v)
        q = math.cos(f) ** .62
        return (c[0] + a * s(math.cos(t), .62) * q, y + .7 + 10.4 * math.sin(f) ** .85, c[1] + d * s(math.sin(t), .62) * q)
    WM = (.93, .94, .94)
    for i in range(N):
        for j in range(M):
            q = [pt(i, j), pt(i + 1, j), pt(i + 1, j + 1), pt(i, j + 1)]
            nn = np.cross(np.subtract(q[2], q[0]), np.subtract(q[3], q[1]))
            m = np.mean(q, 0) - np.array([c[0], y, c[1]])
            if np.dot(nn, m) < 0:
                nn = -nn
            nn = nn / max(np.linalg.norm(nn), 1e-9)
            if np.dot(np.cross(np.subtract(q[3], q[0]), np.subtract(q[1], q[0])), nn) < 0:
                q = q[::-1]
            o.s.quad('flat', *q, n=tuple(nn), C=(*WM, .8))
            o.col.append(np.array([q[0], q[1], q[2], q[0], q[2], q[3]], float))
    B = [(pt(i, 0)[0], pt(i, 0)[2]) for i in range(N)]
    ring(o, G.pos(B), lo, y + .72, BLANK, 3, 3, (.60, .60, .58), CONC)
    # 拉索
    for i in range(0, N, 3):
        for j in range(M - 1):
            u, v = pt(i, j), pt(i, j + 1)
            m = [(s + t) / 2 for s, t in zip(u, v)]
            ln = math.hypot(v[0] - u[0], v[2] - u[2])
            o.s.box('flat', (m[0], m[1] + .03, m[2]), (max(ln, .1), max(.07, abs(v[1] - u[1])) * .9, .05), math.atan2(v[2] - u[2], v[0] - u[0]), C=(.70, .72, .74, .5))
    # 南头的旋转门厅
    q = (c[0], z1 + 1.6)
    gy = o.g.y1(*q) + K
    o.s.box('glass', (q[0], gy + 1.35, q[1]), (3.4, 2.7, 3.2), 0)
    o.s.box('flat', (q[0], gy + 2.8, q[1]), (3.7, .2, 3.5), 0, bottom=True, C=(.72, .74, .76, .4))
    o.solid((q[0], gy + 1.4, q[1]), (3.4, 2.8, 3.2))


def forum(o, b):
    """西区学术交流空间：也西湖东南角两个圆，弧形玻璃墙，一个顶上是露台（朝湖），一个是环形屋面"""
    p, y, lo = base(o, b)
    yt = y + 4.5
    b['y0'], b['ytop'] = y, yt + 1.1
    ring(o, p, lo, y, BLANK, 3, 3, (.64, .62, .58), GRANITE)
    ring(o, p, y, yt, CURTAIN, 1.5, 4.5, (.42, .48, .50), METAL, 1)
    band(o, p, yt - .35, yt + .15, .9, (*WT, .6))
    band(o, p, y - .05, y + .16, .5, (*WT, .6))
    fins(o, p, y, yt - .3, 3.0, .10, .22, (.62, .46, .30, .6))
    c = tuple(np.mean(p, 0))
    r = math.dist(c, p[0])
    if b['part'] == 'deck':                                          # 屋顶露台：木地板、玻璃栏板、几张桌椅
        roof(o, p, yt + .1, (.56, .42, .28), PAINT)
        q = G.grow([p], -.4)[0]
        for a, d_, t, nn, d in edges(q):
            m = ((a[0] + d_[0]) / 2, (a[1] + d_[1]) / 2)
            yaw = math.atan2(t[1], t[0])
            o.s.box('glass', (m[0], yt + .65, m[1]), (d, 1.0, .04), yaw)
            o.s.box('flat', (m[0], yt + 1.17, m[1]), (d + .04, .06, .08), yaw, bottom=True, C=(.70, .72, .74, .35))
        occ(o, p, y, yt)
        # 木色螺旋楼梯，绕在两圆之间
        s, hs = (c[0] + (r + 1.9) * math.cos(-.95), c[1] + (r + 1.9) * math.sin(-.95)), 18
        gy = o.g.y1(*s) + K
        for i in range(hs):
            a = -2.4 + i * .30
            o.s.box('flat', (s[0] + .85 * math.cos(a), gy + (yt - gy) * (i + 1) / hs - .05, s[1] + .85 * math.sin(a)), (1.3, .08, .46), a, bottom=True, C=(.58, .40, .24, .6))
        H.column(o, *s, gy, yt + 1.1, .16, (.58, .40, .24, .6))
        o.solid((s[0], (gy + yt) / 2, s[1]), (2.6, yt - gy, 2.6))
    else:                                                            # 环形屋面，中间一个圆天窗
        roof(o, p, yt + .1, (.86, .86, .84), PAINT)
        shell(o, c, [(r * .42, yt + .1), (r * .42, yt + .75), (r * .36, yt + .85), (.05, yt + 1.35)], (.42, .50, .54), 32)
        for i in range(16):
            a = math.tau * i / 16
            o.s.box('flat', (c[0] + r * .70 * math.cos(a), yt + .16, c[1] + r * .70 * math.sin(a)), (r * .52, .1, .1), a, C=(.74, .74, .73, .6))
        occ(o, p, y, yt)


def lifew(o, b):
    """生命科学学院西廊：米白小条砖，两层高的窄长绿玻璃窗，南头一个往里收的大玻璃门厅
    （科大新闻网 2017-03-31、生医部网页 2024-04-10 照片）；东面和两头没有照片，照西面做"""
    p, y, lo = base(o, b)
    yt = y + 8.4
    b['y0'], b['ytop'] = y, yt + .9
    CR = (.86, .81, .72)
    for e in EA_EDS(p, lambda e: e.d > 1):
        o._wall(e.a, e.c, lo, yt + .9)
        fq(o, e.a, e.c, lo, yt + .9, BLANK, 3, 3, .3, CR, TILE, 0, y, 0, e.nn)
        if abs(e.nn[0]) < .8:
            continue
        west = e.nn[0] < 0
        south = max((e.a, e.c), key=lambda q: q[1])
        s0 = e.u(*south)
        g0, g1 = sorted((abs(s0 - 1.2), abs(s0 - 8.6)))
        if west:
            e.pan(o, g0, g1, y, y + 5.2, CURTAIN, 1.85, 5.2, (.16, .20, .20), METAL, 1, .3, .05)
            e.st(o, g0 - .35, g1 + .35, y + 5.2, y + 5.75, 1.6, CR, TILE)
            for u in (g0 - .2, g1 + .2):
                e.st(o, u - .2, u + .2, y - .2, y + 5.2, .5, CR, TILE)
        u = 1.8
        while u + 1.5 < e.d - .8:
            if not (west and g0 - 1.6 < u < g1 + .6):
                e.pan(o, u, u + 1.4, y + 1.0, y + 5.6, CURTAIN, 1.4, 1.55, (.46, .58, .48), METAL, 2, .2, .04)
                e.st(o, u - .08, u + 1.48, y + .88, y + 1.0, .12, (.74, .72, .68), TILE)
            u += 2.9 if int(u * 7) % 2 else 2.4
    occ(o, p, y, yt)
    roof(o, p, yt, (.80, .74, .64))
    parapet(o, p, yt, .9, tint=CR, layer=TILE)


CUST = dict(lifew=lifew, ring=synch, libtower=libtower, bubble=bubble, forum=forum, act26=lambda o, b: __import__('west_26').act(o, b), dome26=lambda o, b: __import__('west_26').dome(o, b))


# ---------- 栏杆 ----------
def rails(o, ln, h=1.0, C=(.72, .71, .67), step=1.8):
    """石栏杆：方柱、横条、栏板。沿一条线贴地"""
    q = G.resample(ln, step)
    ST = dict(C=C, **wallk(GRANITE))
    g = o.g
    for i, a in enumerate(q):
        y = g.y1(*a) + K
        b = q[min(i + 1, len(q) - 1)] if i < len(q) - 1 else q[i - 1]
        yaw = math.atan2(b[1] - a[1], b[0] - a[0])
        o.s.box('facade', (a[0], y + h * .56, a[1]), (.20, h * 1.12, .20), yaw, **ST)
        if i < len(q) - 1:
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            ym = (y + g.y1(*b) + K) / 2
            d = math.dist(a, b)
            o.s.box('facade', (m[0], ym + h * .88, m[1]), (d, .13, .15), yaw, bottom=True, **ST)
            o.s.box('facade', (m[0], ym + h * .42, m[1]), (d - .2, h * .56, .09), yaw, bottom=True, **ST)
            o.solid((m[0], ym + h * .55, m[1]), (d, h * 1.1, .2), yaw)


# ---------- 湖心岛 ----------
def isle(o):
    ST = dict(C=(.62, .60, .55), **wallk(GRANITE))
    y = EA.lakey(o, D.LAKE) + .62
    p = G.pos(G.smooth(D.ISLE + D.ISLE[:1], 2.0, 4)[:-1])
    v, t = G.triangulate(p)
    o.s.add('ground', [(x, y, z) for x, z in v], (0, 1, 0), v, t, U0=(7, 0, K, 0))
    o.col.append(np.array([(v[i][0], y, v[i][1]) for q in t for i in q], float))
    for c, a in zip(p, p[1:] + p[:1]):
        d = math.dist(a, c)
        if d < .02:
            continue
        nn = (-(c[1] - a[1]) / d, (c[0] - a[0]) / d)
        o.s.quad('facade', (a[0], y, a[1]), (c[0], y, c[1]), (c[0], y - 1, c[1]), (a[0], y - 1, a[1]), uv=((0, 1), (d, 1), (d, 0), (0, 0)), n=(nn[0], 0, nn[1]), **ST)
        m = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
        if not any(G.seg_dist_open(ln, m) < 1.5 for ln, _ in D.BRIDGES):
            o._wall(a, c, y - 2, y + 3)
    c = D.YIXIN
    r = 3.6
    q = [(c[0] + r * math.cos(math.tau * i / 6), c[1] + r * math.sin(math.tau * i / 6)) for i in range(6)]
    v, t = G.triangulate(G.pos(q))
    o.s.add('facade', [(x, y + .04, z) for x, z in v], (0, 1, 0), v, t, C=(.70, .69, .65), **wallk(GRANITE))
    EA.pavilion(o, c, y + .04, 2.7, 6, (1, 2, 4, 5), (.30, .30, .31))
    # 岛上小路：桥头到亭子
    a, b = D.BRIDGES[0][0][-1], c
    d = math.dist(a, b)
    k = round(d / .8)
    for i in range(k):
        f = (i + .5) / k
        o.s.box('facade', (a[0] + (b[0] - a[0]) * f, y + .02, a[1] + (b[1] - a[1]) * f), (.55, .06, 1.2), math.atan2(b[1] - a[1], b[0] - a[0]), C=(.70, .69, .65), **wallk(GRANITE))
    rng = random.Random(23)
    im = G.Mask(G.grow([p], -1.6))
    path = [a, b]
    n = 0
    for _ in range(900):                                             # 岛上树很密，水杉最多（空中实拍 2021-09-30）
        x, z = rng.uniform(-753, -711), rng.uniform(-64, -34)
        if n < 58 and im([(x, z)])[0] and math.dist((x, z), c) > 5 and G.seg_dist_open(path, (x, z)) > 2 and all(math.dist((x, z), w) > 2.7 for w in isle.at):
            kd = rng.choice(('meta', 'meta', 'meta', 'meta', 'cherry', 'osm', 'camphor'))
            k = rng.uniform(.85, 1.15) if kd == 'meta' else rng.uniform(.7, .95)
            o.put('t_' + kd, x, y - .05, z, rng.uniform(0, 6.28), (k, k, k), (.95, 1.0, .85))
            o.post.append((x, y, z, .14, 4))
            isle.at.append((x, z))
            n += 1


isle.at = []


# ---------- 水边 ----------
def shore(st):
    """也西湖、两个小池塘、二里河：岸边灌木、一圈水杉桃柳，留几处看水的口子；长椅和灯"""
    import green as GR
    rng, n = st.rng, 0
    # 图书馆门前和济慈路边的雪松（图书馆网站外景照片，2017 年上传；现在还在不在没有核实，株距是推断）
    for ln in ([(-645, -112), (-645, -58)], [(-644, -40), (-644, 8)], [(-606, -112), (-606, -58)], [(-606, -40), (-606, 6)], [(-596, 28), (-566, 25)]):
        n += GR.row(st, ln, 'cedar', 7.0, (.85, 1.15))
    view = ((-657, -30), (-700, -74), (-722, -12), (-783, -44), (-742, -18), (-480, -100), (-545, -89), (-388, -100))
    for p, out in ((D.LAKE, 10), (D.POND_N, 7), (D.POND_S, 6), (D.RIVER, 4), (D.POOL, 4)):
        for c in G.resample(G.grow([G.pos(p)], 1.5, 'round')[0], 1.8):
            if any(math.dist(c, v) < 6 for v in view) or rng.random() < .35 or any(G.seg_dist_open(ln, c) < 2.4 for ln, _ in D.BRIDGES):
                continue
            if GR.okb(st, *c, .4):
                GR.bush(st, *c, rng.uniform(1.0, 1.9), rng.uniform(.5, 1.05))
        for q in GR.ringzone(p, 2.6, out):
            if G.area(q) > 0:
                n += GR.wood(st, q, 5.2, 'lake', (.75, 1.12), 1.2, .8)
    for x, z in ((-654, -36), (-700, -78), (-722, -8), (-789, -40), (-760, -80), (-480, -96), (-545, -85), (-400, -94), (-700, -1)):
        q = min(((G.seg_dist([G.pos(p)], [(x, z)])[0], p) for p in D.PONDS), key=lambda v: v[0])[1]
        c = np.mean(q, 0)
        GR.bench(st, x, z, math.atan2(c[0] - x, c[1] - z))
    for x, z in ((-652, -52), (-690, -80), (-740, -92), (-790, -56), (-770, -14), (-712, -4), (-470, -95), (-520, -76), (-572, -106)):
        GR.lamp(st, x, z)
    return n


# ---------- 北门 ----------
def ngate(o):
    g = o.g
    ST = dict(C=(.60, .56, .50), **wallk(GRANITE))
    for sd, x0, x1 in ((-1, -662, -645), (1, -608, -592)):            # 两边弧形矮墙
        q = []
        for i in range(13):
            f = i / 12
            x = x0 + (x1 - x0) * f
            q.append((x, -219 - 7.5 * math.sin(math.pi / 2 * (1 - f if sd < 0 else f)) ** 1.5))
        for i, (a, b) in enumerate(zip(q, q[1:])):
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            y = min(g.y1(*a), g.y1(*b)) + K
            d, yaw = math.dist(a, b), math.atan2(b[1] - a[1], b[0] - a[0])
            o.s.box('facade', (m[0], y + 1.0, m[1]), (d + .08, 2.3, .55), yaw, **ST)
            o.s.box('facade', (m[0], y + 2.22, m[1]), (d + .12, .16, .75), yaw, bottom=True, C=(.74, .72, .67), **wallk(GRANITE))
            o.solid((m[0], y + 1.1, m[1]), (d, 2.4, .6), yaw)


def median(o, st):
    """济慈路正中：三段绿岛，里面是修剪过的一片灌木；第一、二段之间一个圆花坛，二、三段之间一个半圆花坛
    （尺寸、弯曲的高绿篱、第二段里一小块草坪照 2026-03-13 卫星图；学校新闻网 2015-04-20 的照片里绿岛是红绿相间的
    弯带，新的卫星图上已经看不到红色，照新的做；灌木品种和高矮是推断）"""
    import green as GR
    import west_data as WD
    g, rng = o.g, random.Random(41)
    ST = dict(C=(.70, .69, .65), **wallk(GRANITE))

    def kerb(p, h):
        for a, b in zip(p, p[1:] + p[:1]):
            d = math.dist(a, b)
            if d > .05:
                m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                o.s.box('facade', (m[0], g.y1(*m) + K + h / 2 - .1, m[1]), (d + .06, h + .2, .24), math.atan2(b[1] - a[1], b[0] - a[0]), **ST)

    def soil(p):
        v, t = G.triangulate(p)
        o.s.add('ground', [(x, g.y1(x, z) + K + .05, z) for x, z in v], (0, 1, 0), v, t, U0=(7, 0, K, 0))

    n = 0
    for x0, z0, x1, z1 in WD.ISLAND:
        c, r = (x0 + x1) / 2, (x1 - x0) / 2
        p = [(c + r * math.cos(math.pi * i / 10), z1 - r + r * math.sin(math.pi * i / 10)) for i in range(11)]
        q = 2.2 if z0 < -150 else r                                  # 第一段北头是方的，放校名碑
        p += [(c - (r - q) + q * math.cos(math.pi * (1 + i / 10)), z0 + q + q * math.sin(math.pi * (1 + i / 10))) for i in range(6)]
        p += [(c + (r - q) + q * math.cos(math.pi * (1.5 + i / 10)), z0 + q + q * math.sin(math.pi * (1.5 + i / 10))) for i in range(6)]
        p = G.pos(p)
        soil(p)
        kerb(p, .16)
        im = G.Mask(G.grow([p], -.75))
        z = z0
        while z < z1:
            x = x0
            while x < x1:
                w = (x + (.72 if round((z - z0) / 1.3) % 2 else 0) + rng.uniform(-.38, .38), z + rng.uniform(-.34, .34))
                if im([w])[0] and not (abs(w[0] + 627) < 4.6 and w[1] < -175.8):
                    s = c - r * .38 + 1.3 * math.sin(w[1] / 5.2)              # 弯弯的一道高绿篱
                    if -86 < w[1] < -78.5 and -630.7 < w[0] < -624:
                        pass
                    elif abs(w[0] - s) < .75:
                        GR.bush(st, *w, 1.7, rng.uniform(.92, 1.05), (.66, .90, .66), rng.uniform(0, 3.1))
                        n += 1
                    else:
                        GR.bush(st, *w, rng.uniform(1.8, 2.4), rng.uniform(.44, .62), (rng.uniform(.78, .92), rng.uniform(.96, 1.06), rng.uniform(.64, .74)), rng.uniform(0, 3.1))
                        n += 1
                x += 1.45
            z += 1.3
    for (cx, cz), r, half in ((*WD.ROUND, False), ((-626.3, -47.6), 5.9, True)):
        k = 14 if half else 28
        p = [(cx + r * math.cos(math.tau * i / 28), cz - r * abs(math.sin(math.tau * i / 28)) if half else cz + r * math.sin(math.tau * i / 28)) for i in range(k + (1 if half else 0))]
        p = G.pos(p)
        soil(p)
        kerb(p, .34)
        for a, b in zip(p, p[1:] + p[:1]):
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            o.solid((m[0], g.y1(*m) + K + .07, m[1]), (math.dist(a, b) + .06, .54, .24), math.atan2(b[1] - a[1], b[0] - a[0]))
        for rr in [r - .8 - 1.2 * i for i in range(int((r - .8) / 1.2) + 1)]:            # 整片修平的橄榄绿
            h, cl = .52, (1.02, 1.0, .62)
            m = max(1, int(math.tau * max(rr, .1) / 1.15))
            for i in range(m):                                               # 一圈一圈种会看出圈来：半径、角度、高矮、颜色都错开一点
                U = [rng.random() for _ in range(5)]
                a = math.tau * (i + .8 * (U[0] - .5) + rr * .618) / m
                q = min(max(rr + (U[1] - .5) * .9, 0), r - .75)
                if half and math.sin(a) > -.12:
                    continue
                f = .86 + .26 * U[4]
                GR.bush(st, cx + q * math.cos(a), cz + q * math.sin(a), 1.2 + .4 * U[2], h * (.85 + .35 * U[3]), tuple(c * f for c in cl), math.tau * U[2])
                n += 1
    return n


def track(o):
    """西区田径场：8 条道、足球场线、球门。场地的位置照 2026-03-13 卫星图，道宽按标准 1.22 米"""
    g = o.g
    cx, cz = D.TRACK_C
    hs, r = 41.0, 34.8                                               # 直道半长、内圈半径
    for k in range(9):
        q = r + 1.22 * k
        ln = [(cx + q * math.cos(a), cz + hs + q * math.sin(a)) for a in np.linspace(0, math.pi, 34)] + [(cx - q * math.cos(a), cz - hs - q * math.sin(a)) for a in np.linspace(0, math.pi, 34)]
        EA.ring(o, G.resample(ln + ln[:1], 3.0)[:-1], .06)
    F = EA.Fr(cx + 3.5, cz - .5, 90)
    a, b, LW = 51.0, 32.0, .12
    F.rect(o, -a, -b, a, b, LW)
    EA.seg(o, F(0, -b), F(0, b), LW)
    F.arc(o, 0, 0, 9.15, 0, 2 * math.pi, LW, 40)
    for s in (-1, 1):
        F.rect(o, s * a, -20.16, s * (a - 16.5), 20.16, LW)
        F.rect(o, s * a, -9.16, s * (a - 5.5), 9.16, LW)
        t = math.acos(5.5 / 9.15)
        c = 0 if s < 0 else math.pi
        F.arc(o, s * (a - 11), 0, 9.15, c - t, c + t, LW, 14)
        y = g.y1(*F(s * a, 0)) + K
        for e in (-3.66, 3.66):
            x, z = F(s * a, e)
            o.s.box('flat', (x, y + 1.22, z), (.12, 2.44, .12), F.a, C=(.92, .92, .92, .4))
            o.post.append((x, y, z, .08, 2.44))
        x, z = F(s * a, 0)
        o.s.box('flat', (x, y + 2.44, z), (.12, .12, 7.44), F.a, bottom=True, C=(.92, .92, .92, .4))


GATEHOUSE = ((-348.8, 48.7), (-649, -217), (-597, -218))


def gatehouses(o):
    """东门、北门的三间门房：平屋顶挑檐、带框的大窗、朝路开门。轮廓照 OSM 和卫星图，窗的分法是推断"""
    for c0 in GATEHOUSE:
        b = min((b for b in L.BLD if b.get('fp') and b['n'] == 1), key=lambda b: math.dist(np.mean(b['fp'], 0), c0))
        p = G.pos(b['fp'])
        y, top = b['y0'], b['ytop']
        E_ = [(p[i], p[(i + 1) % len(p)]) for i in range(len(p))]
        best = max(range(len(E_)), key=lambda i: math.dist(*E_[i]) - .2 * math.dist(np.mean(E_[i], 0), (c0[0], 31) if c0[0] > -400 else (-627, c0[1])))
        for i, (a, e) in enumerate(E_):
            d = math.dist(a, e)
            if d < 1.6:
                continue
            t = ((e[0] - a[0]) / d, (e[1] - a[1]) / d)
            n = (t[1], -t[0])
            m = ((a[0] + e[0]) / 2, (a[1] + e[1]) / 2)
            if G.inside([p], [(m[0] + n[0] * .2, m[1] + n[1] * .2)])[0]:
                n = (-n[0], -n[1])
            yaw = math.atan2(t[1], t[0])
            A = lambda u, h, k: (a[0] + t[0] * u + n[0] * k, h, a[1] + t[1] * u + n[1] * k)
            north = c0[1] < -200                                     # 北门：厚厚一圈浅褐色混凝土檐板；东门：米色圆角檐（2020-09-04 照片）
            o.s.box('facade', A(d / 2, top + (.0 if north else .1), .45 if north else .2), (d + (1.7 if north else .8), 1.05 if north else .5, .95 if north else .5), yaw, bottom=True, C=(.60, .55, .48) if north else (.80, .74, .62), **wallk(CONC))
            door = i == best and d > 3.4
            u0 = 1.7 if door else .45
            k = max(1, round((d - u0 - .45) / 2.4))
            w = (d - u0 - .45) / k
            for j in range(k if d > 2.2 else 0):
                u = u0 + (j + .5) * w
                o.s.box('flat', A(u, y + 1.72, .03), (w - .3, 1.62, .06), yaw, bottom=True, C=(.80, .82, .84, .4))
                for s_ in (-1, 1):
                    o.s.box('flat', A(u + s_ * (w - .3) / 4, y + 1.72, .045), ((w - .3) / 2 - .09, 1.48, .07), yaw, C=(.10, .14, .17, .12))
            if door:
                o.s.box('flat', A(1.05, y + 1.08, .03), (1.0, 2.16, .08), yaw, C=(.55, .57, .60, .35))
                H.sign(o, 'mfang', A(1.05, y + 2.42, .08), n, .26, .9)

def hoops(o):
    """西校区两块篮球场：各两片南北向的场子，绿底，罚球区、中圈和两片之间的一条是红的（2026-03-13 卫星图量的）"""
    RED, GRN = (.52, .17, .12, .85), (.10, .27, .15, .85)

    def fill(F, u0, v0, u1, v1, C, h):                           # 地面有起伏：切成一米见方的小块贴着地铺，不然一半会埋进地里
        n = max(1, math.ceil(abs(v1 - v0) / 1.2))
        for i in range(n):
            a, b = v0 + (v1 - v0) * i / n, v0 + (v1 - v0) * (i + 1) / n
            EA.seg(o, F(u0, (a + b) / 2), F(u1, (a + b) / 2), abs(b - a), C, h, 1.2)
    for cx, zc, z0, z1, xs, st_ in ((-1015, 105.7, 91.6, 119.8, (-1024.6, -1004.9), (-1017.3, -1012.3)), (-697, 358.3, 344.2, 372.6, (-706.1, -686.6), (-698.8, -693.7))):
        hl = min(zc - z0, z1 - zc)
        F = EA.Fr(sum(st_) / 2, zc, 90)
        fill(F, -hl, -(st_[1] - st_[0]) / 2, hl, (st_[1] - st_[0]) / 2, RED, .018)
        for x in xs:
            F = EA.Fr(x, zc, 90)
            fill(F, -hl, -7.2, hl, 7.2, GRN, .018)
            F.rect(o, -hl, -7.2, hl, 7.2)
            EA.seg(o, F(0, -7.2), F(0, 7.2), .06)
            for k in range(6):                                   # 中圈刷红：六条横条拼出来
                u = -1.8 + .6 * k
                w = math.sqrt(1.8 ** 2 - (u + .3) ** 2)
                fill(F, u, -w, u + .6, w, RED, .024)
            F.arc(o, 0, 0, 1.8, 0, 2 * math.pi)
            for s in (-1, 1):
                fill(F, s * hl, -2.6, s * (hl - 5.8), 2.6, RED, .024)
                F.rect(o, s * hl, -2.6, s * (hl - 5.8), 2.6)
                c = 0 if s < 0 else math.pi
                F.arc(o, s * (hl - 1.58), 0, 6.7, c - 1.55, c + 1.55)
                p, q = F(s * (hl - 1.2), 0), F(0, 0)
                y = o.g.y1(*p) + K
                o.put('hoop', p[0], y, p[1], math.atan2(-(q[0] - p[0]), -(q[1] - p[1])) + math.pi, 1)
                b = F(s * (hl - 6.2), 0)
                o.spots.append(('ball', round(b[0], 2), round(y, 2), round(b[1], 2), math.atan2(-(p[0] - b[0]), -(p[1] - b[1]))))
                e = F(s * hl, 0)
                o.solid((e[0], y + 1.2, e[1]), (1.4, 2.4, 1.0), F.a)


def build(o, st):
    hoops(o)
    ngate(o)
    print('      济慈路绿岛', median(o, st))
    import west_gates, west_facade
    west_facade.build(o)
    west_gates.build(o, st)
    gatehouses(o)
    track(o)
    import west_statue
    west_statue.build(o, st)
    import west_26
    west_26.build(o, st)
    isle(o)
    for ln, w in D.BRIDGES:
        EA.bridge(o, ln, w)
    # 寰宇东路北段从两片水中间穿过去，两边石栏杆
    r = L.ROADS['whd']
    for sd in (1, -1):
        wk_ = r['wr'] if sd > 0 else r['wl']
        ln = G.shift(r['line'], sd * (r['w'] / 2 + wk_ + .35))
        rd = G.Mask(G.grow([q for k, v in L.ROADS.items() if k != 'whd' for q in G.strip(v['line'], v['w'])], 1.0))
        run = []
        for q in G.resample(ln, 1.8) + [None]:
            near = q is not None and min(G.seg_dist([G.pos(pd)], [q])[0] for pd in D.PONDS[1:3]) < 9 and not rd([q])[0]
            if near:
                run.append(q)
            elif len(run) > 4:
                rails(o, run)
                run = []
            else:
                run = []
    # 八角亭：二里河南岸
    c = (-793, 322)
    y = o.g.y1(*c) + K
    q = [(c[0] + 5.2 * math.cos(math.tau * i / 8), c[1] + 5.2 * math.sin(math.tau * i / 8)) for i in range(8)]
    o.s.add('facade', *(lambda v, t: ([(x, y + .06, z) for x, z in v], (0, 1, 0), v, t))(*G.triangulate(G.pos(q))), C=(.70, .69, .65), **wallk(GRANITE))
    EA.pavilion(o, c, y + .06, 4.2, 8, (0, 2, 4, 6), (.44, .10, .09))
    # 科技之花雕塑移到 west_27.sculpt（学校实景地图机位 61：两片弯月托着圆环，不是莫比乌斯环）
