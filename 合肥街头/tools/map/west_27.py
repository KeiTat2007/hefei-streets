"""0.27.0 西校区：照学校实景地图（https://map.ustc.edu.cn/sj/w/index.html，空中 2021-09-30、地面 2021-10-13）补的外观。
墙色分面、钱学森像的石墙、济慈路南头的雕塑、院名石、拱窗商业楼、气膜馆旧址地坪。照片只看不用，尺寸按比例估。"""
import math
import random
import numpy as np
import geo as G
import build as B
from build import GRANITE, PAINT, TILE, BLANK, WIN
from east_ext import Ed, eds
from hero import sign, wallk, K
from monument import fig, tube
import west_data as W

R = G.rect
PINKB, WHT = (.84, .64, .50), (.86, .85, .82)                    # 老公寓：山墙粉米色，阳台面白色（机位 88、89）
ORT, CRM = (.83, .66, .49), (.90, .87, .80)                      # 7–11 号宿舍：橘黄瓷砖；朝西山墙米白格子（机位 79–84，空中）
YEL = (.80, .79, .30)                                            # 2 号宿舍南面两条黄绿色竖条（空中）
STONE_R = (.42, .20, .17)
GOLD = (.80, .62, .24, .4)


# ---------- 墙色分面：m 墙段中点，nn 朝外，返回 (颜色, 材质) 或 None ----------
def c_flat(m, nn, Ln):
    return (PINKB, PAINT) if abs(nn[0]) > .9 and Ln > 5 else (WHT, PAINT)


def c_dorm(m, nn, Ln):
    return (CRM, PAINT) if nn[0] < -.9 and Ln > 9 else None


def c_no2(m, nn, Ln):
    return (YEL, PAINT) if nn[1] > .9 and Ln > 7 and any(abs(m[0] - x) < 2.5 for x in (-758.4, -798.4)) else None


WALLC = {'flat': c_flat, 'dorm': c_dorm, 'no2': c_no2}


# ---------- 不规则的大石头 ----------
def rock(o, c, yaw, w, h, d, C, seed, top=None, nx=14, ny=7, rough=.10):
    """一块正面朝 yaw（0 朝南）的石墙：上沿照 top（0–1 的折线）起伏，正反面凿毛"""
    rng = random.Random(seed)
    top = top or [.72, .86, .97, 1, .98, .93, .80]
    cs, sn = math.cos(yaw), math.sin(yaw)
    y0 = o.g.y1(*c) + K - .15
    W_ = lambda x, y, z: (c[0] + x * cs + z * sn, y0 + y, c[1] - x * sn + z * cs)

    def prof(f):
        q = f * (len(top) - 1)
        i = min(int(q), len(top) - 2)
        return h * (top[i] + (top[i + 1] - top[i]) * (q - i))
    F = [[(-w / 2 + w * i / nx + (rng.uniform(-.05, .05) if 0 < i < nx else rng.uniform(-.12, .12)), prof(i / nx) * j / ny,
           d / 2 - .5 * d * (abs(i / nx * 2 - 1) ** 6) - .25 * d * (j / ny) ** 3 + rng.uniform(-rough, rough) * (1 if .2 < i / nx < .8 else 1.6)) for j in range(ny + 1)] for i in range(nx + 1)]
    V, N, T = [], [], []

    def quad(q):
        q = [np.array(p) for p in q]
        n = np.cross(q[1] - q[0], q[3] - q[0]) + np.cross(q[3] - q[2], q[1] - q[2])
        n = n / (np.linalg.norm(n) + 1e-9)
        k = len(V)
        V.extend(q)
        N.extend([n] * 4)
        T.extend([(k, k + 2, k + 1), (k, k + 3, k + 2)])
    f_ = lambda i, j: W_(*F[i][j])
    b_ = lambda i, j: W_(F[i][j][0], F[i][j][1], -F[i][j][2] * .9)
    for i in range(nx):
        for j in range(ny):
            quad((f_(i, j), f_(i + 1, j), f_(i + 1, j + 1), f_(i, j + 1)))
            quad((b_(i + 1, j), b_(i, j), b_(i, j + 1), b_(i + 1, j + 1)))
        quad((f_(i, ny), f_(i + 1, ny), b_(i + 1, ny), b_(i, ny)))
    for j in range(ny):
        quad((b_(0, j), f_(0, j), f_(0, j + 1), b_(0, j + 1)))
        quad((f_(nx, j), b_(nx, j), b_(nx, j + 1), f_(nx, j + 1)))
    o.s.add('flat', np.array(V), np.array(N), (0, 0), np.array(T), C=(*C, .92), at=c)
    o.solid((c[0], y0 + h * .45, c[1]), (w * .94, h * .9, d * .9), -yaw)
    return lambda x, y, z: W_(x, y, z)


def qxs(o, c):
    """钱学森像（机位 10）：红褐色大石墙，左边刻三枚火箭，墙上刻手写算式，右下一块铜牌；像在石墙右前方，右臂前伸、左手叉腰；前面一圈花。
    尺寸照近代力学系网页：人像 2.55 米，背景高 3 米、长 6 米、厚 1.5 米"""
    from west_26 import blooms
    x, z = c
    y = o.g.y1(x, z) + K
    P = rock(o, (x, z - .35), 0, 6.2, 3.2, 1.4, STONE_R, 7, [.80, .86, .90, 1.0, 1.0, .97, .88, .74], rough=.07)
    for dx, h in ((-2.35, 1.25), (-2.02, 1.75), (-1.55, 1.45)):     # 火箭浮雕
        for f, r in ((.42, .12), (.80, .11), (.95, .07), (1.0, .03)):
            p = P(dx, .75 + h * f / 2, .70)
            o.s.box('flat', p, (r * 2, h * f, .16), 0, C=(.47, .23, .19, .9))
    sign(o, 'qx_f', P(-.35, 2.35, .84), (0, 1), .26, 2.0)
    p = P(-.45, .95, .82)
    o.s.box('flat', p, (1.55, .72, .10), 0, C=(.42, .17, .07, .35))
    sign(o, 'qx_n', (p[0], p[1], p[2] + .06), (0, 1), .26)
    sign(o, 'qx_b', (x, y + 1.6, z - 1.10), (0, -1), .28, 5.0)
    q = (x + 1.35, z + .95)
    o.s.box('facade', (q[0], y + .06, q[1]), (1.2, .3, .9), 0, C=STONE_R, **wallk(GRANITE))
    fig(o, 'qxs27', q, y + .2, 2.55 / 1.80, .10, (.13, .20, .18, .45))
    o.solid((q[0], y + 1.4, q[1]), (1.0, 2.8, .8))
    rng = random.Random(10)                                       # 花：里圈红、中间黄、外圈玫红
    for a_, r0, r1, C, n in (((.80, .06, .05), .62, .74, (.80, .06, .05), 150), ((.95, .78, .06), .74, .92, (.95, .78, .06), 260), ((.78, .08, .22), .92, 1.0, (.78, .08, .22), 130)):
        for _ in range(n):
            a, r = rng.uniform(-.12, math.pi + .12), rng.uniform(r0, r1)
            g = (x + 4.3 * r * math.cos(a), z + .3 + 2.5 * r * math.sin(a))
            if math.dist(g, q) < .55:
                continue
            blooms(o, g[0], o.g.y1(*g) + K + .22, g[1], .16, C, rng)
    for i in range(26):                                            # 花下的绿叶
        a0, a1 = [-.12 + (math.pi + .24) * k / 26 for k in (i, i + 1)]
        a = (a0 + a1) / 2
        for r in (.68, .82, .95):
            g = (x + 4.3 * r * math.cos(a), z + .3 + 2.5 * r * math.sin(a))
            if math.dist(g, q) > .7:
                o.s.box('flat', (g[0], o.g.y1(*g) + K + .09, g[1]), (.62, .2, .42), -a + 1.57, C=(.10, .22, .06, .95))


def ribbon(o, P, ws, th, C, n0):
    """一片弯曲的金属板：P 中线（世界坐标），ws 各点宽，横向沿 n0，厚 th"""
    n0 = np.array(n0, float)
    P = [np.array(p, float) for p in P]
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        t = (b - a) / (np.linalg.norm(b - a) + 1e-9)
        s = np.cross(t, n0)
        q = [a - n0 * ws[i] / 2, a + n0 * ws[i] / 2, b + n0 * ws[i + 1] / 2, b - n0 * ws[i + 1] / 2]
        for k in (1, -1):
            Q = [tuple(v + s * th / 2 * k) for v in q]
            o.s.quad('flat', *(Q if k > 0 else Q[::-1]), n=tuple(s * k), C=C)
        for k in (0, 1):
            e = n0 * (1 if k else -1)
            u = [a + e * ws[i] / 2, b + e * ws[i + 1] / 2]
            Q = [tuple(u[0] - s * th / 2), tuple(u[0] + s * th / 2), tuple(u[1] + s * th / 2), tuple(u[1] - s * th / 2)]
            o.s.quad('flat', *(Q if k else Q[::-1]), n=tuple(e), C=C)


ISLET = [(-656.0, 133.4), (-647.4, 133.0), (-643.6, 137.4), (-651.2, 147.4), (-656.6, 139.6)]        # 济慈路南头的五边形绿岛（2026-03-13 卫星图）


def sculpt(o, st):
    """科技之花（机位 61）：不锈钢，红色方座，一大一小两片弯月相托，中间一根杆顶着圆环，约 4.5 米高"""
    c = np.mean(ISLET, 0)
    x, z = float(c[0]), float(c[1])
    y = o.g.y1(x, z) + K
    o.s.box('flat', (x, y + .55, z), (1.1, 1.3, 1.1), .6, C=(.50, .06, .05, .4))
    o.solid((x, y + 1.0, z), (1.1, 2.2, 1.1), -.6)
    S, ax = (.80, .82, .84, .12), (math.cos(.6), math.sin(.6))
    n0 = (-ax[1], 0, ax[0])
    X = lambda u, h: (x + ax[0] * u, y + 1.2 + h, z + ax[1] * u)
    A = [X(.55 - 1.55 * math.sin(k / 12 * 1.9), 3.7 * k / 12) for k in range(13)]
    ribbon(o, A, [.75 * math.sin(math.pi * min(1, .25 + .75 * k / 12)) + .04 for k in range(13)], .10, S, n0)
    Bq = [X(-.35 + 1.75 * (k / 10) ** 1.1, .15 + 1.75 * (k / 10) ** 1.7) for k in range(11)]
    ribbon(o, Bq, [.95 * math.sin(math.pi * min(1, .25 + .75 * k / 10)) + .04 for k in range(11)], .10, S, n0)
    tube(o, X(.12, .3), X(.12, 2.1), .045, .045, S)
    r = [X(.12 + .55 * math.cos(math.tau * k / 20), 2.62 + .55 * math.sin(math.tau * k / 20)) for k in range(21)]
    ribbon(o, r, [.34 + .20 * math.sin(math.tau * k / 20) for k in range(21)], .09, S, n0)
    import green as GR
    p = G.grow([G.pos(ISLET)], -.7)[0]
    for q in G.resample(p + p[:1], .75):
        if GR.okb(st, *q, .2):
            GR.bush(st, *q, .85, .55)


def namestone(o):
    """工程科学学院院名石（机位 62、63、west_0061）：灰白大石，金字，朝北对着门厅前的路；位置照机位方向推"""
    c = (-588.5, 121.2)
    P = rock(o, c, math.pi, 4.6, 1.75, 1.0, (.50, .48, .45), 61, [.45, .80, .95, 1.0, .96, .97, .82, .55], rough=.05)
    sign(o, 'w27_gc', P(0, 1.0, .62), (0, -1), .46, 3.2)


def arch(o, e, u, y, w, h, C=(.16, .25, .34, .12)):
    """拱窗：长方窗加半圆头，白窗框"""
    n = 10
    for r, off, c in ((w / 2 + .14, .05, (.80, .70, .62, .8)), (w / 2, .08, C)):
        V = [(*e.P(u, off), y + h)] + [(*e.P(u + r * math.cos(math.pi * k / n), off), y + h + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
        V = [(a, b, c_) for a, c_, b in V]
        o.s.add('flat', V, (e.nn[0], 0, e.nn[1]), (0, 0), [(0, k + 1, k + 2) for k in range(n)], C=c)
        o.s.add('flat', V, (e.nn[0], 0, e.nn[1]), (0, 0), [(0, k + 2, k + 1) for k in range(n)], C=c)
        e.box(o, u - r, u + r, y - (r - w / 2), y + h, .02, c, off=off - .02)
    for q in (-w / 4, 0, w / 4):
        e.box(o, u + q - .035, u + q + .035, y, y + h + (w / 2 * (.86 if q else 1)), .05, (.86, .87, .88, .4), off=.08)
    for q in (0, h):
        e.box(o, u - w / 2, u + w / 2, y + q - .035, y + q + .035, .05, (.86, .87, .88, .4), off=.08)


def shopblk(o):
    """老公寓东头的两层商业楼（机位 89、west_0086）：红褐色抹灰，二楼拱窗，底层白铁栏方窗挂外机；西南角凹进去的门厅，里面眼镜店、水果店、复印打印"""
    from west_26 import bld, tread, Y1
    b = bld('', (-366, 62))
    C = b['c']
    y, yt = b['y0'], b['ytop']
    rng = random.Random(86)
    for e in eds(G.pos(b['p']), lambda e: e.d > 8):
        west = e.nn[0] < -.9
        u1 = e.d - (8.6 if west else .8)
        n = max(1, int((u1 - .8) / 4.0))
        w = (u1 - .8) / n
        for i in range(n):
            u = .8 + (i + .5) * w
            arch(o, e, u, y + 4.1, 2.0, 1.2)
            e.box(o, u - 1.25, u + 1.25, y + .9, y + 3.0, .02, (.14, .20, .26, .15), off=.03)
            for q in range(9):
                e.box(o, u - 1.25 + q * .3125 - .02, u - 1.25 + q * .3125 + .02, y + .8, y + 3.1, .03, (.86, .86, .84, .5), off=.12)
            for h in (.8, 1.95, 3.1):
                e.box(o, u - 1.3, u + 1.3, y + h - .025, y + h + .025, .05, (.86, .86, .84, .5), off=.10)
            e.box(o, u - w / 2 - .22, u - w / 2 + .22, y, yt - .3, .14, (*C, .9))
            if west and rng.random() < .8:
                c = e.P(u + 1.55, .02)
                o.put('ac', c[0], y + .5, c[1], math.atan2(e.nn[0], e.nn[1]), 1.1, (.93,) * 3)
        e.box(o, 0, e.d, y + 3.55, y + 3.8, .12, (*[k * 1.12 for k in C], .9))
        if west:
            u = e.d - 4.4
            g = Y1(o, *e.P(u, 1.5))
            e.box(o, u - 3.7, u + 3.7, g + .3, y + 3.5, .04, (.10, .10, .11, .3), off=.02)
            for q in (-3.7, -1.3, 1.3, 3.7):
                e.box(o, u + q - .06, u + q + .06, g + .3, y + 3.5, .12, (.78, .79, .80, .3), off=.03)
            e.box(o, u - 4.3, u + 4.3, y + 3.5, y + 4.6, 2.6, (*C, .9), bottom=True)
            for q in (-4.05, 4.05):
                e.box(o, u + q - .3, u + q + .3, g - .3, y + 3.5, .6, (*C, .9), off=2.0)
                e.solid(o, u + q - .3, u + q + .3, g - .3, y + 3.5, .6, 2.0)
            c = e.P(u, .22)
            sign(o, 'w27_yd', (c[0], y + 3.05, c[1]), e.nn, .55, 5.6)
            tread(o, e, u - 4.4, u + 4.4, .1, 2.9, 2)


def olddome(o, st):
    """气膜馆旧址（2021 年馆在这里，2025 年 9 月迁走，2026-03-13 卫星图只剩地坪）：矮基座一圈，地上隐约的场地线"""
    x0, z0, x1, z1 = -558.4, 300.6, -522.0, 351.4
    gy = lambda x, z: o.g.y1(x, z) + K
    for a, b, ax in (((x0, z0), (x1, z0), 0), ((x0, z1), (x1 - 17.5, z1), 0), ((x1 - 14.5, z1), (x1, z1), 0), ((x0, z0), (x0, z1), 1), ((x1, z0), (x1, z1), 1)):
        n = max(1, round(math.dist(a, b) / 4))
        for i in range(n):
            f0, f1 = i / n, (i + 1) / n
            p, q = [(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f) for f in (f0, f1)]
            m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            if st.onroad([m])[0]:
                continue
            L_ = math.dist(p, q)
            o.s.box('facade', (m[0], gy(*m) + .02, m[1]), (.34, .22, L_) if ax else (L_, .22, .34), 0, C=(.62, .60, .56), **wallk(GRANITE))
    for i in range(1, 6):
        x = x0 + (x1 - x0) * i / 6
        for k in range(12):
            z = z0 + 2 + (z1 - z0 - 4) * (k + .5) / 12
            o.s.box('flat', (x, gy(x, z) + .006, z), (.06, .01, (z1 - z0 - 4) / 12), 0, C=(.80, .79, .75, .9))


def dormdoor(o):
    """7–11 号宿舍：门厅外面一圈粉红色大方框，跨两到五层（机位 82）；朝院子一面的中段，位置照空中照片"""
    from west_26 import bld
    n = 0
    for k in (7, 8, 9, 10, 11):
        b = bld('西区%d号学生公寓' % k)
        es = eds(G.pos(b['p']), lambda e: e.nn[1] < -.9 and e.d > 25)
        if not es:
            continue
        e = max(es, key=lambda e: e.d)
        y, C = b['y0'], (.80, .40, .36, .8)
        u, w = min(9.0, e.d * .3), 5.4
        for a, c in ((u - w, u - w + 1.0), (u + w - 1.0, u + w)):
            e.box(o, a, c, y + 4.2, y + 14.6, .5, C, bottom=True)
        for h in (4.2, 13.6):
            e.box(o, u - w, u + w, y + h, y + h + 1.0, .5, C, bottom=True)
        n += 1
    print('      宿舍粉红门框', n)


def med(o):
    """医算中心（西北角 22 层主楼）：2026-03-13 卫星图斜着看得到北面和西面：红褐墙，密排竖线条，北面西头一条实墙、一条蓝玻璃；
    西裙楼西面整片玻璃加浅色竖板；主楼南面一个两层的圆玻璃门厅。没有建成后的地面照片，窗和层高是推断"""
    from west_26 import bld, flat
    from builds import ring
    from build import CURTAIN, METAL
    b = bld('医学前沿科学中心塔楼')
    y, yt, C = b['y0'], b['ytop'], (.44, .19, .15, .85)
    for e in eds(G.pos(b['p']), lambda e: e.d > 8):
        n = round(e.d / 2.2)
        for i in range(n + 1):
            u = min(max(e.d * i / n, .25), e.d - .25)
            e.box(o, u - .22, u + .22, y + 4.8, yt + .6, .45, C)
        e.box(o, 0, e.d, y + 4.6, y + 5.0, .5, C, bottom=True)
        if e.nn[1] < -.9:
            w = e.d                                                  # 从北边看，右手是西
            e.st(o, w - 5.5, w, y + 5.0, yt + .6, .55, (.60, .30, .21), TILE)
            e.box(o, w - 11, w - 5.5, y + 5.0, yt + .2, .50, (.10, .24, .34, .10))
            for k in range(1, b['n']):
                h = y + 5.0 + k * 4.1
                if h < yt - .5:
                    e.box(o, w - 11, w - 5.5, h - .06, h + .06, .55, (.62, .66, .68, .3))
    b = bld('医学前沿科学中心西裙楼')
    y, yt = b['y0'], b['ytop']
    e = max(eds(G.pos(b['p']), lambda e: e.nn[0] < -.9), key=lambda e: e.d)
    e.box(o, .3, e.d - .3, y + .5, yt - .4, .08, (.12, .28, .32, .10), off=.02)
    n = round(e.d / 2.4)
    for i in range(n + 1):
        u = .3 + (e.d - .6) * i / n
        e.box(o, u - .06, u + .06, y + .5, yt + .3, .6, (.84, .85, .84, .5))
    for k in range(1, b['n']):
        h = y + (yt - y) * k / b['n']
        e.box(o, .3, e.d - .3, h - .1, h + .1, .14, (.70, .72, .72, .5))
    p = G.pos([(-1018 + 11.2 * math.cos(math.tau * i / 28), -169 + 11.2 * math.sin(math.tau * i / 28)) for i in range(28)])
    y = max(o.g.y1(*q) for q in p) + K + .05
    ring(o, p, min(o.g.y1(*q) for q in p) - .3, y, BLANK, 3, 3, (.60, .58, .55), GRANITE)
    ring(o, p, y, y + 8.4, CURTAIN, 1.6, 4.2, (.42, .52, .56), METAL, 2)
    ring(o, p, y + 8.4, y + 9.2, BLANK, 3, 3, (.55, .58, .60), METAL)
    flat(o, p, y + 9.0, (.52, .58, .62), METAL)


def build(o, st):
    import west_30
    west_30.build(o)
    sculpt(o, st)
    namestone(o)
    shopblk(o)
    olddome(o, st)
    dormdoor(o)
