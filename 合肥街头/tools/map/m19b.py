"""0.19.0 第二批：校医院、学生服务中心、环境楼、羽毛球馆、体育教学部、操场西边的拱顶馆。

依据：学校三维地图（看外形、材料、层数）；全景 east_0032、0043（2021-10-09）；平面照 2026-03-13 卫星图的屋顶，扣掉倾斜。
照片和三维地图只看不用，不进游戏。推断：层高、窗的分格、三维地图里看不到的那几面。"""
import math
import random
import numpy as np
import geo as G
import layout as L
import inner as I
from build import fq, roof, parapet, BLANK, WIN, SMALL, RIBBON, CURTAIN, TILE, BRICK, PAINT, GRANITE, METAL, CONC
from builds import base, occ, sgn, wk
from east_ext import Ed, eds, glassbox, x_door
from m19 import win, joints, simple, south, door, slabs, prism

K = L.KERB
WHT = (.93, .94, .95)
DRK = (.05, .06, .07)
FR = (.88, .89, .90, .5)
LINE = (.62, .65, .68, .5)


def grid(o, e, y0, y1, sx=1.5, sy=1.5):
    """白色大方砖的分缝"""
    y = y0 + sy
    while y < y1:
        e.box(o, 0, e.d, y - .025, y + .025, .012, LINE)
        y += sy
    n = round(e.d / sx)
    for i in range(1, n):
        u = e.d * i / n
        e.box(o, u - .025, u + .025, y0, y1, .012, LINE)


def tilewin(o, e, u0, u1, y0, y1, n):
    """一排黑窗，白窗框"""
    e.pan(o, u0, u1, y0, y1, CURTAIN, (u1 - u0) / n, y1 - y0, DRK, METAL, 1, off=.04)
    for i in range(n + 1):
        u = u0 + (u1 - u0) * i / n
        e.box(o, u - .035, u + .035, y0, y1, .08, FR, .04)
    e.box(o, u0, u1, y0 + (y1 - y0) * .62, y0 + (y1 - y0) * .62 + .06, .08, FR, .04, bottom=True)
    e.box(o, u0 - .08, u1 + .08, y0 - .1, y0, .16, FR, bottom=True)


# ---------- 科大医院 ----------
def hosp(o, b):
    """白色大方砖、一排排黑窗。后面五层长楼，楼顶红字和白框架；前面两三层，正门上一块蓝玻璃和绿字；东边玻璃顶棚连着急诊"""
    n, fh = b['n'], 3.6
    part = b['part']
    p, y, lo, yt = simple(o, b, fh, fh, n, [(0, n, BLANK, 3, WHT, GRANITE)], par=1.1, small=0)
    for e in eds(p, lambda e: e.d > 3):
        grid(o, e, y, yt + 1.1)
        m = e.P(e.d / 2, .6)
        if any(q is not b and q.get('cust') == 'hosp' and I_in(m, q['p']) and q['n'] >= n for q in L.BLD):
            continue
        hid = max([q['n'] for q in L.BLD if q is not b and q.get('cust') == 'hosp' and I_in(m, q['p'])] or [0])
        if part == 'gate' and e.nn[1] > .9 and e.P(0)[1] > 652:                # 正门：两层蓝玻璃，底下架空的门廊
            for f in (1, 2):
                win(o, e, 1.0, e.d - 1.0, y + f * fh + .7, y + f * fh + 2.9, 8, 1, (.10, .26, .46))
            sgn(o, 'h_eye', (*(lambda q: (q[0], y + 3 * fh + .35, q[1]))(e.P(e.d / 2, .06)),), e.nn, .95)
            if not b.get('cut'):
                door(o, e, e.d / 2, 6.0, y, 2.9, 2.0, (.90, .90, .88), k0=True)
            e.st(o, .6, e.d - .6, y + 3.0, y + 3.36, 2.0, (.90, .90, .88), GRANITE)
            for u in (e.d / 2 - 3.2, e.d / 2 + 3.2):
                e.st(o, u - .3, u + .3, y - 1, y + 3.0, .5, (.72, .66, .56), GRANITE, 1.3)
                e.solid(o, u - .3, u + .3, y - 1, y + 3.0, .5, 1.3)
            continue
        if part == 'er':
            if e.nn[1] > .9:                                                    # 急诊：木色格栅、蓝窗、玻璃门
                e.box(o, e.d / 2 - 1.8, e.d / 2 + 1.8, y + 3.3, y + 5.6, .3, (.42, .17, .06, .7), bottom=True)
                for i in range(9):
                    u = e.d / 2 - 1.7 + i * .425
                    e.box(o, u - .06, u + .06, y + 3.3, y + 5.7, .14, (.56, .25, .10, .7), .3, bottom=True)
                door(o, e, e.d / 2, 4.6, y, 2.8, 1.6, (.88, .88, .86))
                win(o, e, 2.0, 5.4, y + 1.2, y + 2.0, 3, 1, (.10, .26, .50))
                win(o, e, e.d - 5.4, e.d - 2.0, y + 1.0, y + 3.0, 3, 1, (.10, .26, .50))
                sgn(o, 'h_er', (*(lambda q: (q[0], y + 6.5, q[1]))(e.P(e.d / 2, .06)),), e.nn, .85)
            else:
                k = max(1, int(e.d // 5))
                for j in range(k):
                    u = e.d * (j + .5) / k
                    win(o, e, u - .8, u + .8, y + 1.0, y + 2.8, 2, 1, (.10, .26, .50))
                    for i in range(5):
                        e.box(o, u - 1.5 + i * .7, u - 1.36 + i * .7, y + 3.7, y + 6.6, .16, (.50, .21, .08, .7), bottom=True)
            continue
        k = max(1, round((e.d - 1.2) / 6.6))
        w = (e.d - 1.2) / k
        for f in range(hid, n):
            for j in range(k):
                u = .6 + w * (j + .5)
                h = min(w / 2 - .55, 2.7)
                if h > .5:
                    tilewin(o, e, u - h, u + h, y + f * fh + .95, y + f * fh + 2.85, max(2, round(h * 2 / .9)))
        if part == 'west' and e.nn[1] > .9:
            door(o, e, e.d * .40, 3.2, y, 2.7, 1.5, (.80, .80, .78))
    if part == 'main':
        import hosp_30
        hosp_30.north(o, b, max(eds(p, lambda e: e.nn[1] < -.9), key=lambda e: e.d), y, yt)
    if part == 'main':                                                          # 楼顶：红字、机房、两排白框架
        x0, z0, x1, z1 = min(q[0] for q in p), min(q[1] for q in p), max(q[0] for q in p), max(q[1] for q in p)
        sgn(o, 'h_red', ((x0 + x1) / 2 + 2, yt + 2.4, z1 - .5), (0, 1), 2.0, back=True)
        for i in range(6):
            o.s.box('flat', ((x0 + x1) / 2 - 2.5 + i * 1.8, yt + 1.1, z1 - .62), (.08, 2.6, .08), 0, C=(.4, .4, .42, .4))
        bx = x0 + 38.5
        o.s.box('facade', (bx, yt + 1.9, z0 + 4.2), (7.0, 3.8, 7.4), 0, C=WHT, **wk(GRANITE))
        for a, c in ((bx - 17, bx - 3.5), (bx + 3.5, bx + 17)):
            for z in (z0 + .8, z0 + 4.4, z0 + 8.0):
                o.s.box('flat', ((a + c) / 2, yt + 3.1, z), (c - a, .5, .35), 0, bottom=True, C=(.93, .94, .95, .5))
            for i in range(9):
                o.s.box('flat', (a + (c - a) * i / 8, yt + 3.1, z0 + 4.4), (.3, .45, 7.4), 0, bottom=True, C=(.93, .94, .95, .5))
            for x in (a + .2, c - .2):
                for z in (z0 + .8, z0 + 8.0):
                    o.s.box('flat', (x, yt + 1.4, z), (.4, 3.0, .4), 0, C=(.93, .94, .95, .5))
    if part == 'er':                                                            # 顶棚：四周白梁，中间深色玻璃，底下能走人
        a, c, z0, z1 = 283.0, 293.5, 626.5, 647.5
        for q, s in ((((a + c) / 2, z0), (c - a, .7)), (((a + c) / 2, z1), (c - a, .7)), ((a + .35, (z0 + z1) / 2), (.7, z1 - z0)), ((c - .35, (z0 + z1) / 2), (.7, z1 - z0))):
            o.s.box('flat', (q[0], y + 5.6, q[1]), (s[0], .9, s[1]), 0, bottom=True, C=(.92, .93, .94, .5))
        o.s.box('flat', ((a + c) / 2, y + 5.75, (z0 + z1) / 2), (c - a - 1.4, .08, z1 - z0 - 1.4), 0, bottom=True, C=(.10, .16, .20, .12))
        for i in range(1, 6):
            o.s.box('flat', ((a + c) / 2, y + 5.55, z0 + (z1 - z0) * i / 6), (c - a - 1.4, .22, .12), 0, bottom=True, C=(.80, .82, .84, .4))


# ---------- 学生服务中心 ----------
def fwzx(o, b):
    """白色竖条面砖。南面五层：四道白栏板通长挑出，两头竖着的黑玻璃；西头一座瘦高楼梯间；东面一条蓝玻璃；东南角雨篷大台阶"""
    fh = 3.7
    p, y, lo, yt = simple(o, b, 4.0, fh, 5, [(0, 5, BLANK, 3, (.92, .92, .91), TILE)], par=1.2, small=0)
    Y = lambda f: y + 4.0 + (f - 1) * fh
    s = south(p)
    for f in range(0, 5):
        m = 9
        a, c = s.d * .14, s.d * .70
        for j in range(m):
            u = a + (c - a) * (j + .5) / m
            win(o, s, u - .85, u + .85, (y if f == 0 else Y(f)) + 1.1, (y if f == 0 else Y(f)) + 2.7, 2, 1, DRK)
        if 1 <= f:
            s.st(o, a - .6, c + .6, Y(f) - .15, Y(f) + .95, 1.3, (.93, .93, .92), TILE)
    for u0, u1 in ((s.d * .045, s.d * .10), (s.d * .78, s.d * .90)):
        win(o, s, u0, u1, Y(1) - .2, Y(4) + .4, 4 if u1 - u0 > 3 else 2, 8, DRK)
    for j in (0, 1):
        win(o, s, s.d * .79 + j * 2, s.d * .79 + j * 2 + 1.3, Y(4) + 1.2, Y(4) + 2.7, 2, 1, DRK)
    for e in eds(p, lambda e: e is not s and e.d > 6):
        east = e.nn[0] > .9 and e.d > 20
        k = round(e.d / 3.4)
        for j in range(k):
            u = e.d * (j + .5) / k
            if east and abs(u - e.d * .42) < 2.4 or math.dist(e.P(u), s.P(s.d)) < 3:
                continue
            for f in range(5):
                win(o, e, u - .7, u + .7, (y if f == 0 else Y(f)) + 1.1, (y if f == 0 else Y(f)) + 2.7, 2, 1, DRK)
        if east:
            glassbox(o, e, e.d * .42 - 1.5, e.d * .42 + 1.5, y + .2, yt + 2.6, .5, 1.5, fh, (.24, .44, .66))
            for f in range(1, 5):
                e.st(o, e.d * .55, e.d - 1, Y(f) - .1, Y(f) + .8, .9, (.93, .93, .92), TILE)
    # 西头楼梯间、东南角屋顶上一间
    w = s.P(1.3, -1.8)
    for q, h, d in ((w, 3.4, (4.0, 4.4)), (s.P(s.d - 5.2, -4.2), 3.3, (9.4, 7.4))):
        o.s.box('facade', (q[0], yt + h / 2, q[1]), (d[0], h, d[1]), s.yaw, C=(.92, .92, .91), **wk(TILE))
    b['fp'] = p
    x_door(o, b)
    e = max(eds(p, lambda e: e.nn[0] > .9), key=lambda e: e.d)
    sgn(o, 'b_e_fw', (*(lambda q: (q[0], y + 3.57, q[1]))(e.P(e.u(485, 466), 3.04)),), e.nn, .46, mx=5.6)


# ---------- 环境与资源楼 ----------
def x_env(o, b):
    """三维地图、全景 east_0032：深灰砖墙，一层层横梁和错开的竖墩围成深窗洞；一层是木百叶和落地玻璃相间；
    北面有化学实验教学中心的门：深灰门框、银字、玻璃门"""
    p, y, yt = b['fp'], b['y0'], b['ytop']
    C = (.24, .245, .26)
    fh = (yt - y) / b['n']
    nd = None
    for i, e in enumerate(eds(p, lambda e: e.d > 9)):
        k = max(2, round(e.d / 3.4))
        k -= k % 2
        w = e.d / k
        for f in range(1, b['n']):
            yy = y + f * fh
            e.st(o, 0, e.d, yy - .5, yy + .55, .42, C, TILE)
            for j in range(k // 2 + 1):
                u = min(max((2 * j + (f % 2) - .0) * w, .35), e.d - .35)
                e.st(o, u - .35, u + .35, yy + .55, yy + fh - .5, .42, C, TILE)
        e.st(o, 0, e.d, yt - .9, yt + .3, .42, C, TILE)
        north = e.nn[1] < -.9 and e.d > 40
        for j in range(k // 2):                                                 # 一层：木百叶
            u = (2 * j + 1) * w
            if north and abs(e.P(u)[0] - 379) < 6.5:
                continue
            e.box(o, u - .55, u + .55, y + .4, y + 3.3, .10, (.26, .13, .08, .7), bottom=True)
            for t in range(9):
                e.box(o, u - .55, u + .55, y + .5 + t * .31, y + .62 + t * .31, .10, (.44, .24, .15, .7), .10, bottom=True)
        if north:
            nd = e
    if nd is not None:
        e = nd
        u = min(range(4, int(e.d) - 4), key=lambda q: abs(e.P(q)[0] - 379))
        D = 3.2
        e.st(o, u - 5.2, u - 4.0, y - .6, y + 3.3, D, C, TILE)
        e.st(o, u + 4.0, u + 5.2, y - .6, y + 3.3, D, C, TILE)
        for q in (u - 4.6, u + 4.6):
            e.solid(o, q - .6, q + .6, y - .6, y + 4.3, D)
        e.st(o, u - 5.2, u + 5.2, y + 3.3, y + 4.5, D, C, TILE)
        door(o, e, u, 6.6, y, 3.0, 0)
        sgn(o, 'env_n', (*(lambda q: (q[0], y + 3.9, q[1]))(e.P(u, D + .03)),), e.nn, .55, mx=8)
        L.KEEP2.append([e.P(u - 5, 0), e.P(u + 5, 0), e.P(u + 5, 9), e.P(u - 5, 9)])
        for j in range(14):
            q = e.P(u - 6.4 - j * .62, 6.6)
            o.put('bike', q[0], o.g.y1(*q) + K, q[1], e.yaw + math.pi / 2, 1)
    x_door(o, b)


# ---------- 羽毛球馆 ----------
def badm(o, b):
    """全景 east_0043（2021-10-09）：红砖，山墙尖顶，砖墩夹白墙和蓝窗，浅色勒脚；东头大玻璃门上一块平雨篷，门边蓝底馆名牌"""
    p, y, lo = base(o, b)
    BR, WL = (.50, .20, .16), (.88, .88, .86)
    h, r = 6.4, 10.2
    b['y0'], b['ytop'] = y, y + h
    ends = []
    for i, e in enumerate(eds(p)):
        o._wall(e.a, e.c, lo, y + h)
        fq(o, e.a, e.c, lo, y + .9, BLANK, 3, 3, .3, (.80, .80, .78), CONC, 0, y, 0, e.nn)
        fq(o, e.a, e.c, y + .9, y + h, BLANK, 3, 3, .3, BR, BRICK, 0, y, 0, e.nn)
        gable = abs(e.nn[0]) > .9
        k = 5 if gable else round(e.d / 6)
        w = e.d / k
        for j in range(k):
            u = w * (j + .5)
            if gable and j == 2 and e.nn[0] > 0:
                continue
            e.box(o, u - w / 2 + .9, u + w / 2 - .9, y + 1.0, y + h - .3, .06, (*WL, .7))
            win(o, e, u - w / 2 + 1.0, u + w / 2 - 1.0, y + 1.1, y + 3.3, 3, 2, (.10, .13, .17), .07)
            win(o, e, u - w / 2 + 1.0, u + w / 2 - 1.0, y + 4.2, y + 5.7, 2, 1, (.05, .24, .52), .07)
        if gable:
            ends.append(e)
            V = lambda u, v: (e.P(u)[0], v, e.P(u)[1])
            m = 8
            for t in range(m):                                                  # 一条条竖着铺，砖缝才不会歪
                ua, ub = e.d * t / m, e.d * (t + 1) / m
                ya, yb = (h + (r - h) * (1 - abs(2 * u / e.d - 1)) for u in (ua, ub))
                pt = [V(ua, y + h), V(ub, y + h), V(ub, y + yb), V(ua, y + ya)]
                uv = [(ua, h), (ub, h), (ub, yb), (ua, ya)]
                for tri in ((0, 1, 2), (0, 2, 3)):
                    a_, b_, c_ = (np.array(pt[q]) for q in tri)
                    if np.linalg.norm(np.cross(b_ - a_, c_ - a_)) < 1e-6:
                        continue
                    fl = np.dot(np.cross(c_ - a_, b_ - a_), (e.nn[0], 0, e.nn[1])) < 0
                    T = [(0, 2, 1)] if fl else [(0, 1, 2)]
                    o.s.add('facade', [pt[q] for q in tri], (e.nn[0], 0, e.nn[1]), [uv[q] for q in tri], T, C=BR, **wk(BRICK))
            for j in (1.5, 3.5):
                prism(o, e, [(w * j - .9, y + h), (w * j + .9, y + h), (w * j + .9, y + h + .9), (w * j - .9, y + h + .9)], 0, .05, (*WL, .7))
    A, B = ends[0], ends[1]
    ov = .5
    a0, a1, am = A.P(-ov, ov), A.P(A.d + ov, ov), A.P(A.d / 2, ov)
    b0, b1, bm = B.P(-ov, ov), B.P(B.d + ov, ov), B.P(B.d / 2, ov)
    dy = (r - h) / (A.d / 2) * ov
    for q0, q1 in ((a0, b1), (a1, b0)):
        Q = [(q0[0], y + h - dy, q0[1]), (am[0], y + r, am[1]), (bm[0], y + r, bm[1]), (q1[0], y + h - dy, q1[1])]
        n = np.cross(np.subtract(Q[1], Q[0]), np.subtract(Q[3], Q[0]))
        n = n / np.linalg.norm(n) * (1 if n[1] > 0 else -1)
        n = tuple(float(c) for c in n)
        o.s.quad('flat', *I.orient(Q, n), n=n, C=(.30, .31, .33, .7))
        dn = tuple(-c for c in n)
        o.s.quad('flat', *I.orient([(c[0], c[1] - .16, c[2]) for c in Q], dn), n=dn, C=(.50, .50, .50, .7))
        o.col.append(np.array([Q[0], Q[1], Q[2], Q[0], Q[2], Q[3]], float))
    e = max(ends, key=lambda e: e.nn[0])                                      # 朝东的正门
    u = e.d / 2
    door(o, e, u, 3.2, y, 3.2, 0)
    e.st(o, u - 4.6, u + 4.6, y + 3.5, y + 4.1, 2.4, (.72, .72, .71), CONC)
    win(o, e, u - 1.9, u + 1.9, y + 4.3, y + 5.9, 3, 1, (.05, .24, .52))
    sgn(o, 'badm', (*(lambda q: (q[0], y + 2.6, q[1]))(e.P(u + 2.28, .05)),), e.nn, .34)
    occ(o, p, y, y + h)


# ---------- 体育教学部 ----------
def pe(o, b):
    """三维地图：橙红面砖，蓝框窗，东北角一座圆塔，楼顶凸出几块电梯间和空调"""
    OR, fh, n = (.64, .25, .12), 3.7, b['n']
    p, y, lo, yt = simple(o, b, fh, fh, n, [(0, n, BLANK, 3, OR, TILE)], par=1.0, small=0)
    BL = (.08, .24, .46)
    for e in eds(p, lambda e: e.d > 4):
        k = max(1, round(e.d / 3.3))
        for j in range(k):
            u = e.d * (j + .5) / k
            if math.dist(e.P(u), CEN) < 7.6:
                continue
            for f in range(n):
                win(o, e, u - .8, u + .8, y + f * fh + .9, y + f * fh + 3.0, 2, 2, BL)
        for f in range(1, n + 1):
            e.box(o, 0, e.d, y + f * fh - .10, y + f * fh + .10, .06, (.76, .70, .64, .7), bottom=True)
    # 圆塔
    R, m = 6.2, 28
    T = yt + 2.2
    P = lambda i, r=R: (CEN[0] + r * math.cos(math.tau * i / m), CEN[1] + r * math.sin(math.tau * i / m))
    poly = [P(i) for i in range(m)]
    for i in range(m):
        a, c = P(i + 1), P(i)                                        # 从外面看由左到右，不然墙会被背面剔除
        nn = (math.cos(math.tau * (i + .5) / m), math.sin(math.tau * (i + .5) / m))
        if I_in((a[0] + nn[0] * .4, a[1] + nn[1] * .4), p) and I_in((c[0] + nn[0] * .4, c[1] + nn[1] * .4), p):
            fq(o, a, c, yt, T, BLANK, 3, 3, .3, OR, TILE, 0, y, 0, nn)
            continue
        t = (-nn[1], nn[0])
        d = math.dist(a, c)
        s = 1 if (c[0] - a[0]) * t[0] + (c[1] - a[1]) * t[1] > 0 else -1
        E = Ed(a, c, (t[0] * s, t[1] * s), nn, d)
        fq(o, a, c, lo, T, BLANK, 3, 3, .3, OR, TILE, 0, y, 0, nn)
        o._wall(a, c, lo, T)
        if i % 2 == 0:
            for f in range(n):
                yy = y + f * fh + .9
                E.box(o, .16, d - .16, yy, yy + 2.1, .05, (.05, .12, .22, .1))
                for q in (.16, d - .16):
                    E.box(o, q - .04, q + .04, yy, yy + 2.1, .10, (*BL, .4))
                for q in (yy, yy + 1.3, yy + 2.1):
                    E.box(o, .12, d - .12, q - .04, q + .04, .10, (*BL, .4), bottom=True)
        E.box(o, -.05, d + .05, T - .25, T + .1, .16, (.76, .70, .64, .7), bottom=True)
    occ(o, poly, y, T - .5)
    roof(o, G.pos(poly), T)
    e = max(eds(p, lambda e: e.nn[0] > .9), key=lambda e: e.d)
    door(o, e, e.d * .55, 5.0, y, 3.0, 2.4, (.40, .55, .70))


CEN = (274.2, 336.6)


def I_in(q, p):
    r = False
    for (ax, az), (bx, bz) in zip(p, list(p[1:]) + [p[0]]):
        if (az > q[1]) != (bz > q[1]) and q[0] < (bx - ax) * (q[1] - az) / (bz - az) + ax:
            r = not r
    return r


# ---------- 操场西边的拱顶馆 ----------
def vault(o, b):
    """三维地图和 2026-03-13 卫星图：低墙，上面一整片蓝绿色金属拱顶，南北两头是玻璃山墙。用途没查到，不写名字"""
    p, y, lo = base(o, b)
    h, r, m = 4.2, 3.6, 12
    W = (.88, .88, .86)
    b['y0'], b['ytop'] = y, y + h
    x0, z0, x1, z1 = min(q[0] for q in p), min(q[1] for q in p), max(q[0] for q in p), max(q[1] for q in p)
    for e in eds(p):
        o._wall(e.a, e.c, lo, y + h)
        fq(o, e.a, e.c, lo, y + h, BLANK, 3, 3, .3, W, PAINT, 0, y, 0, e.nn)
        k = max(1, round(e.d / 4))
        for j in range(k):
            u = e.d * (j + .5) / k
            if abs(e.nn[1]) > .9 and e.nn[1] > 0 and j == k // 2:
                continue
            win(o, e, u - 1.3, u + 1.3, y + 1.0, y + 3.2, 3, 1, (.20, .32, .36))
        if abs(e.nn[1]) > .9:
            q = [(e.d * i / m, y + h + r * math.sin(math.pi * i / m)) for i in range(m + 1)]
            for (ua, ya), (ub, yb) in zip(q, q[1:]):
                n3 = (e.nn[0], 0, e.nn[1])
                V = lambda u, v: (e.P(u)[0], v, e.P(u)[1])
                o.s.quad('flat', *I.orient([V(ua, y + h), V(ub, y + h), V(ub, yb), V(ua, ya)], n3), n=n3, C=(.22, .32, .35, .15))
                e.box(o, ua - .04, ua + .04, y + h, max(ya, y + h + .05), .08, FR)
            if e.nn[1] > 0:
                door(o, e, e.d / 2, 3.0, y, 2.8, 1.2)
    cx, hw, ov = (x0 + x1) / 2, (x1 - x0) / 2 + .5, .7
    P = lambda i: (cx - hw * math.cos(math.pi * i / m), y + h - .1 + (r + .25) * math.sin(math.pi * i / m))
    for i in range(m):
        (xa, ya), (xb, yb) = P(i), P(i + 1)
        l = math.hypot(xb - xa, yb - ya)
        n = (-(yb - ya) / l, (xb - xa) / l, 0)
        Q = [(xa, ya, z0 - ov), (xb, yb, z0 - ov), (xb, yb, z1 + ov), (xa, ya, z1 + ov)]
        c = .92 + .08 * (i % 2)
        o.s.quad('flat', *I.orient(Q, n), n=n, C=(.36 * c, .52 * c, .54 * c, .35))
        dn = (-n[0], -n[1], 0)
        o.s.quad('flat', *I.orient([(q[0] - n[0] * .12, q[1] - n[1] * .12, q[2]) for q in Q], dn), n=dn, C=(.6, .62, .62, .6))
        o.col.append(np.array([Q[0], Q[1], Q[2], Q[0], Q[2], Q[3]], float))
    occ(o, p, y, y + h)


# ---------- 路南远处的高楼 ----------
def fartower(o, b):
    """黄山路南侧看得见、走不到的小高层和高层：底下几层石材，上面一单元一单元凸出的阳台带、深浅两色竖条，屋顶机房和框架。
    每栋的颜色、分格按位置随机，外观是推断的"""
    rng = random.Random(int(b['p'][0][0] * 31 + b['p'][0][1] * 17))
    p, y, lo = base(o, b)
    n, fh = b['n'], 3.0
    yt = y + n * fh
    b['y0'], b['ytop'] = y, yt
    c0 = np.array(b['c'][:3]) * rng.uniform(.94, 1.06)
    A = tuple(np.clip(c0, 0, .92))
    B = tuple(np.clip(c0 * np.array(rng.choice(((.72, .60, .50), (.62, .62, .66), (.80, .66, .52), (.55, .40, .34)))), 0, 1))
    ST = tuple(np.clip(c0 * .72, 0, 1))
    nb = rng.choice((2, 3, 4))
    yb = y + nb * fh
    unit = rng.uniform(11.5, 15.0)
    for e in eds(p):
        if any(L.inplay(q[0], q[1], 3) for q in (e.a, e.c, e.P(e.d / 2))):       # 太湖路南侧的走得到楼下
            o._wall(e.a, e.c, lo, yb)
    dep = rng.choice((1.1, 1.5))
    for i, e in enumerate(eds(p)):
        fq(o, e.a, e.c, lo, y, BLANK, 3, 3, .3, ST, GRANITE, 0, y, 0, e.nn)
        k = max(1, round(e.d / unit))
        w = e.d / k
        sd = rng.random()
        fq(o, e.a, e.c, y, yb, WIN, e.d / max(1, round(e.d / 3.4)), fh, sd, ST, GRANITE, 0, y, nb, e.nn)
        fq(o, e.a, e.c, yb, yt + 1.2, WIN if e.d > 18 else SMALL, e.d / max(1, round(e.d / 3.3)), fh, sd + .1, A, PAINT, 0, yb, n - nb, e.nn)
        for j in range(k):
            u0, u1 = w * j + w * .24, w * j + w * .62
            if e.d > 18:
                top = yt + (1.2 if j % 2 else -fh * 2)
                e.box(o, u0, u1, yb, top, dep, (*B, .7), bottom=True)
                e.pan(o, u0 + .3, u1 - .3, yb, top - (1.2 if j % 2 else 0), RIBBON, (u1 - u0 - .6) / 2, fh, B, PAINT, n - nb - (0 if j % 2 else 2), sd + j * .13, dep + .02)
                e.box(o, w * j - .35, w * j + .35, yb, yt + 1.2, .35, (*B, .7))
            else:
                e.box(o, e.d / 2 - 1.5, e.d / 2 + 1.5, yb, yt + 1.2, .3, (*B, .7))
                break
    occ(o, p, y, yt)
    roof(o, p, yt)
    parapet(o, p, yt, 1.2, tint=A, layer=PAINT)
    x0, z0, x1, z1 = min(q[0] for q in p), min(q[1] for q in p), max(q[0] for q in p), max(q[1] for q in p)
    m = max(1, round((x1 - x0) / 26))
    for j in range(m):
        cx, h = x0 + (x1 - x0) * (j + .5) / m, rng.uniform(4.0, 7.0)
        cz = (z0 + z1) / 2 + rng.uniform(-1.5, 1.5)
        o.s.box('facade', (cx, yt + h / 2, cz), (8.0, h, 7.0), 0, C=B, **wk(PAINT))
        o.s.box('flat', (cx, yt + h + .5, cz), (9.6, .4, 8.6), 0, bottom=True, C=(*A, .7))


EXT = dict(env=x_env)
CUST = dict(hosp=hosp, fwzx=fwzx, badm=badm, pe=pe, vault=vault, far=fartower)
