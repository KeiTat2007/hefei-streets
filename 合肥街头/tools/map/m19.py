"""0.19.0：桃李苑和艺术教学中心整组重做。

依据：学校三维地图的实拍全景 mid_0016（2021-10-13）看立面和材料；2026-03-13 卫星图看平面，屋顶位移按影子量出的高度扣掉；
同一网站的三维地图看背面和屋顶。照片只看不用，不进游戏。
推断：各层层高、东翼窗子的分格、西面和南面的窗。内院、台阶、平台的位置误差约 3 米。"""
import math
import random
import numpy as np
import geo as G
import layout as L
import inner as I
from inner import Room, STONE, PAINT as IPAINT, WARM, DAY
from inner import TILE as ITILE
from build import fq, roof, parapet, BLANK, WIN, SMALL, TEACH, RIBBON, CURTAIN, TILE, BRICK, PAINT, GRANITE, METAL, CONC
from builds import base, occ, sgn, wk, band
from lcenter import wall
from east_ext import Ed, eds

K = L.KERB
WHT = (.93, .94, .95)                      # 白灰色大板墙，横缝里嵌一道深色线
WC = (.80, .81, .82, .5)
RED = (.62, .13, .075)                     # 红面砖
RC = (.40, .075, .045, .6)
ORP = (.60, .20, .085)                     # 台阶边花池的橙红墙
WOOD = (.42, .20, .10, .7)
FRM = (.24, .27, .31, .4)
BLU = (.20, .34, .50)
JNT = (.33, .37, .42, .5)

X0, X1 = -246.2, -209.0                    # 正楼里的餐厅
ZF = 69.4                                  # 正楼北墙
TZ = 62.5                                  # 平台前沿
CT = (-228.5, -213.0, -205.5)              # 内院西边、台阶两边
WING = [(-185.0, 46.5), (-172.5, 59.5), (-196.0, 85.5), (-203.3, 85.5), (-203.3, 69.4), (-205.8, 69.4)]


def win(o, e, u0, u1, y0, y1, nx, ny=2, tint=BLU, dep=.05):
    """一樘大窗：玻璃一片，竖横窗框"""
    e.pan(o, u0, u1, y0, y1, CURTAIN, (u1 - u0) / nx, y1 - y0, tint, METAL, 1, off=dep)
    for i in range(nx + 1):
        u = u0 + (u1 - u0) * i / nx
        e.box(o, u - .04, u + .04, y0, y1, .10, FRM, dep)
    for i in range(ny + 1):
        y = y0 + (y1 - y0) * i / ny
        e.box(o, u0, u1, y - .04, y + .04, .10, FRM, dep, bottom=True)
    e.box(o, u0 - .1, u1 + .1, y0 - .14, y0 - .02, .18, WC, bottom=True)


def joints(o, e, y0, y1, step=2.4, u0=0, u1=None):
    """板墙上的深色横线"""
    y = y0
    while y < y1:
        e.box(o, u0, e.d if u1 is None else u1, y - .05, y + .05, .012, JNT)
        y += step


def prism(o, e, q, d0, d1, C, mat='flat', **k):
    """立面上的一块多边形（u, y），沿外法线拉出厚度"""
    P = lambda u, y, d: (*(lambda c: (c[0], y, c[1]))(e.P(u, d)),)
    n3 = (e.nn[0], 0, e.nn[1])
    o.s.quad(mat, *I.orient([P(u, y, d1) for u, y in q], n3), n=n3, C=C, **k)
    c = np.mean(q, 0)
    for (ua, ya), (ub, yb) in zip(q, q[1:] + q[:1]):
        l = math.hypot(ub - ua, yb - ya)
        nu, ny = (yb - ya) / l, -(ub - ua) / l
        if (ua + ub) / 2 * nu + (ya + yb) / 2 * ny < c[0] * nu + c[1] * ny:
            nu, ny = -nu, -ny
        n = (e.t[0] * nu, ny, e.t[1] * nu)
        o.s.quad(mat, *I.orient([P(ua, ya, d0), P(ub, yb, d0), P(ub, yb, d1), P(ua, ya, d1)], n), n=n, C=C, **k)


# ---------- 艺术教学中心 ----------
def f_art(b, e):
    ty = BLANK
    if e.nn[1] > .5 or e.nn[0] < -.5:
        ty = TEACH if e.d > 8 else BLANK
    return [(0, e.d, ty, max(3, e.d / max(1, round(e.d / 3.8))), WHT, GRANITE)]


def x_art(o, b):
    """白板墙，朝路一面挑出一个歪斜的大框，里面衬木色板、带阳台"""
    y, yt = b['y0'], b['ytop']
    for e in eds(b['fp']):
        if e.d < 1:
            continue
        joints(o, e, y + 5.2, yt - .4)
        x, z = e.P(e.d / 2)
        if e.nn[1] < -.9 and abs(z - 46.9) < 1 and e.d > 12:          # 朝北，从外面看左手是东
            D, w = 2.4, e.d
            top = lambda u: yt - .3 - 4.2 * u / w
            A, B = 4.3, 5.1
            prism(o, e, [(0, y + A), (0, top(0)), (.8, top(.8)), (.8, y + A)], 0, D, WC)
            prism(o, e, [(.8, top(.8) - .9), (.8, top(.8)), (w - 1.0, top(w - 1.0)), (w - 1.0, top(w - 1.0) - .9)], 0, D, WC)
            prism(o, e, [(w - 1.0, top(w - 1.0)), (w - .2, top(w - .2)), (w - 2.4, y + A), (w - 3.2, y + A)], 0, D, WC)
            prism(o, e, [(.8, y + A), (.8, y + B), (w - 2.9, y + B), (w - 3.2, y + A)], 0, D, WC)
            in_ = [(.82, y + B), (.82, top(.8) - .9), (w - 1.1, top(w - 1.0) - .9), (w - 3.0, y + B)]
            n3 = (e.nn[0], 0, e.nn[1])
            P = lambda u, yy, d=.03: (*(lambda c: (c[0], yy, c[1]))(e.P(u, d)),)
            o.s.quad('flat', *I.orient([P(*q) for q in in_], n3), n=n3, C=WOOD)
            for i in range(1, 9):                                     # 木板竖缝
                u = .8 + (w - 3.8) * i / 9
                e.box(o, u - .02, u + .02, y + B, top(u) - .9, .02, (.22, .10, .05, .8), .03)
            for u0, u1 in ((2.0, 6.2), (7.6, 13.6)):
                win(o, e, u0, u1, y + B + .1, y + B + 2.7, round((u1 - u0) / 1.2), 2, dep=.06)
                win(o, e, u0, u1, y + B + 3.9, min(top(u1) - 1.4, y + B + 6.4), round((u1 - u0) / 1.2), 2, dep=.06)
            ym = y + B + 3.5                                          # 上面一层阳台板和栏板
            e.box(o, .8, w - 2.1, ym - .3, ym, D - .4, (.52, .26, .13, .7), bottom=True)
            for yy, u1 in ((y + B, w - 3.0), (ym, w - 2.2)):
                e.box(o, .8, u1, yy + 1.0, yy + 1.08, .07, (.62, .30, .13, .5), D - .5, bottom=True)
                e.box(o, .8, u1, yy + .06, yy + .98, .03, (0, 0, 0), D - .48, 'glass')
            for u in (1.0, 7.0, w - 3.8):                             # 挑出来的部分落两排方柱
                c = e.P(u, D - .45)
                o.s.box('flat', (c[0], y + 1.8, c[1]), (.5, 5.2, .5), e.yaw, top=False, C=WC)
                o.solid((c[0], y + 1.8, c[1]), (.5, 5.2, .5), e.yaw)
            c = e.P(w / 2, D / 2)
            o.solid((c[0], y + A + .35, c[1]), (w - 2, .8, D), e.yaw)
            o.lights.append((e.P(w / 2, 1.2)[0], y + A - .4, e.P(w / 2, 1.2)[1], 9, 1.0, 0))
            sgn(o, 'b_art', (*(lambda c: (c[0], y + A + .42, c[1]))(e.P(5.2, D + .05)),), e.nn, .62)
        elif e.nn[0] > .9 and abs(x + 236.7) < .5 and z < 56:         # 朝东一面，露在外面的只有北头 7.6 米
            for u0, u1 in (((e.d - 6.3), e.d - 4.4), (e.d - 3.1, e.d - 1.2)):
                for h in (5.4, 9.3):
                    win(o, e, u0, u1, y + h, y + h + 2.6, 2, 2)
        elif e.nn[0] > .9 and abs(x + 236.7) < .5:
            for i in range(3):                                        # 高出红楼的那一截
                win(o, e, 1.6 + i * 4.4, 4.6 + i * 4.4, y + 12.6, y + 15.0, 3, 2)


# ---------- 红楼 ----------
def redbox(o, b):
    """内院西边的红面砖楼：东北角一整片大玻璃，东面两排竖窗"""
    p, y, lo = base(o, b)
    yt = y + 9.4
    b['y0'], b['ytop'] = y, yt + 1.1
    for e in eds(p):
        fq(o, e.a, e.c, lo, yt + 1.1, BLANK, 3, 3, .3, RED, TILE, 0, y, 0, e.nn)
        o._wall(e.a, e.c, lo, yt + 1.1)
        if e.nn[1] < -.9:
            win(o, e, 1.1, e.d - .4, y + .9, y + 8.2, 6, 6, (.15, .22, .28))
        elif e.nn[0] > .9:                                            # 朝东，从外面看左手是南
            for i, u in enumerate((e.d - 3.0, e.d - 6.2)):
                win(o, e, u, u + 1.5, y + 1.0, y + 3.7, 2, 3)
                win(o, e, u, u + 1.5, y + 5.4, y + 8.1, 2, 3)
            for u in (e.d - 1.2, e.d - 4.5):                          # 百叶
                e.box(o, u, u + .9, y + 1.4, y + 3.6, .05, (.74, .75, .75, .5), bottom=True)
                for q in range(9):
                    e.box(o, u + .05, u + .85, y + 1.5 + q * .23, y + 1.6 + q * .23, .03, (.55, .56, .57, .5), .05)
            win(o, e, .9, e.d - 7.4, y + 5.4, y + 7.6, 6, 2)
    occ(o, p, lo, yt)
    roof(o, p, yt)
    parapet(o, p, yt, 1.1, tint=RED, layer=TILE)


# ---------- 东翼 ----------
def wing(o, b):
    """斜着的白色长楼，朝路的一头底层架空立圆柱，两长边是整开间的带形大窗（mid_0016）"""
    p, y, lo = base(o, b)
    y1, yt = y + 4.4, y + 13.4
    b['y0'], b['ytop'] = y, yt + 1.3
    a, c = np.array(WING[0]), np.array(WING[1])
    ax = np.array((-20.8, 22.9)) / math.hypot(20.8, 22.9)
    low = G.pos([tuple(a + ax * 9 + (c - a) * .06), tuple(c + ax * 9 - (c - a) * .06)] + WING[2:])
    for e in eds(low):
        fq(o, e.a, e.c, lo, y1, BLANK, 3, 3, .3, (.62, .63, .64), GRANITE, 0, y, 0, e.nn)
        o._wall(e.a, e.c, lo, y1)
        if e.d > 10:
            n = round((e.d - 3) / 4.2)
            for i in range(n):
                u = 1.5 + (e.d - 3) * i / n
                win(o, e, u + .3, u + (e.d - 3) / n - .3, y + .5, y + 3.7, 4, 2, (.13, .18, .22))
    v, t = G.triangulate(p)                                          # 架空层的顶
    o.s.add('facade', [(x, y1, z) for x, z in v], (0, -1, 0), v, [q[::-1] for q in np.asarray(t).reshape(-1, 3).tolist()], C=(.80, .81, .82), **wk(GRANITE))
    o.col.append(np.array([(v[i][0], y1, v[i][1]) for q in np.asarray(t).reshape(-1, 3) for i in q], float))
    for s in (1.2, 6.6):
        for f in (.09, .5, .91):
            q = a + ax * s + (c - a) * f
            o.s.box('flat', (q[0], (lo + y1) / 2, q[1]), (.62, y1 - lo, .62), math.atan2(ax[1], ax[0]), top=False, C=WC)
            o.post.append((q[0], y, q[1], .38, 4.4))
    m = a + ax * 4 + (c - a) * .5
    o.lights.append((m[0], y1 - .4, m[1], 11, 1.2, 0))
    for e in eds(p):
        fq(o, e.a, e.c, y1, yt + 1.3, BLANK, 3, 3, .3, WHT, GRANITE, 0, y1, 0, e.nn)
        o._wall(e.a, e.c, y1, yt + 1.3)
        joints(o, e, y1 + .9, yt + 1.1)
        if e.d < 22:
            continue
        nw = e.nn[0] < 0                                             # 从外面看，西北面左手是临路一头，东南面右手是
        s0, s1 = (7.6, e.d - .8) if nw else (.8, e.d - 7.6)
        n = 3
        w = (s1 - s0) / n
        for i in range(n):
            u0, u1 = s0 + w * i + .35, s0 + w * (i + 1) - .35
            win(o, e, u0, u1, y1 + .9, y1 + 3.3, 6, 2)
            e.box(o, u0, u1, y1 + 1.75, y1 + 1.80, .07, (.75, .77, .79, .3), .16)
            win(o, e, u0, u1, y1 + 4.0, y1 + 4.6, 6, 1)
            win(o, e, u0, u1, y1 + 5.4, y1 + 8.1, 6, 2)
        for i in range(n + 1):
            e.st(o, s0 + w * i - .32, s0 + w * i + .32, y1 + .7, y1 + 8.3, .16, WHT, GRANITE)
    occ(o, p, y1, yt)
    roof(o, p, yt)
    parapet(o, p, yt, 1.3, tint=WHT, layer=GRANITE)
    for s in (12, 19):                                               # 屋顶设备（卫星图）
        q = a + ax * s + (c - a) * .55
        o.s.box('flat', (q[0], yt + .7, q[1]), (3.0, 1.4, 1.8), math.atan2(ax[1], ax[0]), C=(.62, .64, .66, .5))


# ---------- 正楼外壳、平台、大台阶、塔 ----------
def front(o, y, H, y2):
    """hero.canteen 里调用：餐厅北边的门厅、二楼平台、室外大台阶、红砖塔楼、内院花池"""
    rng = random.Random(1905)
    W, C1, E1 = CT
    R = Room(o, .30)
    FL = (.62, .62, .60)
    # 一层门厅，顶上就是平台
    R.floor(W, TZ, C1, ZF + .1, y + .02, STONE, FL, .3)
    R.ceil(W, TZ, C1, ZF, y + H - .1, IPAINT, (.88, .88, .86))
    R.face('e', C1 - .02, TZ, ZF, y, y + H, STONE, (.70, .69, .66))
    R.face('w', W + .02, TZ, ZF, y, y + H, STONE, (.70, .69, .66))
    dr = (-219.6, -214.4)
    op = [(*dr, y - 2, y + 3.2), (-227.4, -220.8, y + .9, y + 3.3)]
    R.face('n', TZ + .30, W, C1, y, y + H, IPAINT, (.88, .87, .84), op)
    for x in (-225, -220.5, -216):
        R.strip(x, 66, y + H - .1, 1.2, .3, 6, WARM)
    # 平台
    for q in ((W, TZ, C1, ZF + .1), (C1, 64.5, E1, ZF + .1)):
        R.floor(*q, y2, STONE, (.66, .65, .62), .1)
        o.solid(((q[0] + q[2]) / 2, y2 - .15, (q[1] + q[3]) / 2), (q[2] - q[0], .3, q[3] - q[1]))
    R.lamp(-218, y2 + 9, 60, 260, DAY)
    # 大台阶
    I.stairs(R, 'z', 54.0, 64.5, C1, E1, y, y2, col=(.60, .59, .57), rail=False)
    R.lamp(-209, y + 9, 52, 220, DAY)
    R.flush()
    o.solid(((C1 + E1) / 2, (y + y2) / 2 - .3, 67.2), (E1 - C1, y2 - y - .2, 4.6))
    # 红墙：一层正面，出平台一截当栏板
    e = Ed((C1, TZ), (W, TZ), (-1, 0), (0, -1), C1 - W)
    o.cuts = ((C1, TZ), (-1, 0), [(C1 - b, C1 - a, c, d) for a, b, c, d in op])
    fq(o, e.a, e.c, y - 1.2, y2 + 1.1, BLANK, 3, 3, .3, RED, TILE, 0, y, 0, e.nn)
    o.wallcol(e.a, e.c, y - 1.2, y2 + 1.1)
    o.cuts = None
    fq(o, (W, TZ + .3), (C1, TZ + .3), y2, y2 + 1.1, BLANK, 3, 3, .3, RED, TILE, 0, y, 0, (0, 1))
    o.s.box('flat', ((W + C1) / 2, y2 + 1.14, TZ + .15), (C1 - W, .08, .42), 0, bottom=True, C=(.70, .69, .66, .6))
    for a, b, c, d in op:                                            # 洞口侧壁
        c = max(c, y)
        for x in (a, b):
            o.s.box('flat', (x, (c + d) / 2, TZ + .15), (.08, d - c, .34), 0, C=RC)
        o.s.box('flat', ((a + b) / 2, d, TZ + .15), (b - a, .08, .34), 0, bottom=True, C=RC)
    I.window(o, 'n', TZ, -227.4, -220.8, y + .9, y + 3.3, pane=1.1)
    # 正楼上面几层
    for k, (a, b) in enumerate(((X1 + .1, X0 - .4),)):
        E = Ed((a, ZF), (b, ZF), (-1, 0), (0, -1), a - b)
        yb, yt = y + 8.5, y + 18.0
        fq(o, E.a, E.c, yb, yt, BLANK, 3, 3, .3, WHT, GRANITE, 0, y, 0, E.nn)
        o._wall(E.a, E.c, yb, yt)
        joints(o, E, yb + 6.2, yt, 1.2)
        n = 5
        for i in range(n):                                           # 三层竖窗，两扇一组
            u = 2.0 + 3.38 * i
            for j in (0, 1):
                win(o, E, u + j * 1.62, u + j * 1.62 + 1.2, yb + 1.7, yb + 4.7, 2, 3)
            E.st(o, u - .36, u - .06, yb + 1.0, yb + 5.2, .22, WHT, GRANITE)
        E.st(o, 1.4, 2.0 + 3.38 * n, yb + .5, yb + .9, .5, (.46, .48, .50), GRANITE)       # 二层顶上一道深色雨棚
        E.box(o, 1.4, 2.0 + 3.38 * n, y2 + 3.55, y2 + 3.7, 1.5, (.30, .36, .38, .3), bottom=True)
        for i in range(9):
            E.box(o, 1.6 + i * 2.1, 1.68 + i * 2.1, y2 + 3.7, y2 + 3.9, 1.5, (.55, .57, .58, .4))
    # 塔楼：红砖一片直通到顶，旁边一条蓝玻璃，顶上白框架亭子
    tx0, tx1, tz1, tt = -208.9, -203.3, 78.2, y + 20.6
    for a, b, nn in (((tx1, ZF), (tx0, ZF), (0, -1)), ((tx0, ZF), (tx0, tz1), (-1, 0)), ((tx0, tz1), (tx1, tz1), (0, 1)), ((tx1, tz1), (tx1, ZF), (1, 0))):
        fq(o, a, b, y - 1, tt, BLANK, 3, 3, .3, RED, TILE, 0, y, 0, nn)
        o._wall(a, b, y - 1, tt)
        o.occ.append((a, b, y, tt - .5))
    q = G.pos(G.rect(tx0, ZF, tx1, tz1))
    roof(o, q, tt)
    for x in (tx0 + .3, tx1 - .3):
        for z in (ZF + .3, (ZF + tz1) / 2, tz1 - .3):
            o.s.box('flat', (x, tt + 1.6, z), (.5, 3.2, .5), 0, C=WC)
    o.s.box('flat', ((tx0 + tx1) / 2, tt + 3.4, (ZF + tz1) / 2), (tx1 - tx0 + .3, .5, tz1 - ZF + .3), 0, bottom=True, C=WC)
    e = Ed((X1 + 1.0, ZF), (X1 - .8, ZF), (-1, 0), (0, -1), 1.8)
    e.pan(o, .9, 1.8, y2 + 2.9, y + 19, CURTAIN, .9, 2.4, (.16, .32, .55), METAL, 6, off=.10)
    # 名字立在平台栏板上，一层门头挂牌
    sgn(o, 'tly', (-217.2, y2 + 1.95, TZ + .02), (0, -1), 1.5)
    for x in (-219.6, -217.2, -214.8):
        o.s.box('flat', (x, y2 + 1.5, TZ + .16), (.06, .7, .06), 0, C=(.4, .4, .4, .4))
    sgn(o, 'yecan', (-217.0, y + 3.62, TZ - .03), (0, -1), .5)
    # 台阶两边的矮墙和花池
    OC = (.46, .13, .05, .7)
    wall(o, (C1, 53.6), (C1, 64.5), (y - .8, y - .8), (y + .95, y2 + 1.05), .28, OC)
    wall(o, (E1, 53.6), (E1, 64.5), (y - .8, y - .8), (y + .95, y2 + 1.05), .34, OC)
    wall(o, (E1, 64.5), (E1, ZF), y - .8, y2 + 1.05, .34, OC)
    lx = lambda z: WING[0][0] - (z - WING[0][1]) * 20.8 / 22.9 - .5
    bed = G.pos([(E1, 53.8), (lx(53.8), 53.8), (E1, 68.4)])
    wall(o, (E1, 53.8), (lx(53.8), 53.8), y - .8, y + 1.0, .3, OC)
    v, t = G.triangulate(bed)
    o.s.add('flat', [(a, y + .85, b) for a, b in v], (0, 1, 0), v, t, C=(.10, .12, .05, 1.0))
    o.col.append(np.array([(v[i][0], y + .85, v[i][1]) for q in np.asarray(t).reshape(-1, 3) for i in q], float))
    for i in range(26):
        z = rng.uniform(54.6, 65.0)
        x = rng.uniform(E1 + .7, max(E1 + .8, lx(z) - .8))
        if x < lx(z) - .5:
            s = rng.uniform(.8, 1.35)
            o.put('bush', x, y + .8, z, rng.uniform(0, 6), (s, s * rng.uniform(.8, 1.2), s), (rng.uniform(.8, 1), 1, .8))
    for i in range(int((C1 - W) / .9)):                              # 平台边垂下来的绿植
        x = W + .5 + i * .9
        if not -220.2 < x < -214.2:
            o.put('bush', x, y2 + .92, TZ + .45, i, (.8, .55, .6), (.8, 1.0, .7))
    for z in np.arange(55.5, 64, 1.0):
        f = (z - 53.6) / 10.9
        o.put('bush', E1 + .45, y + .95 + f * (y2 - y) - .25, z, z, (.7, .6, .8), (.85, 1.0, .7))
    # 内院：红楼跟前停的电动车和自行车，窗下绿篱
    for i in range(7):
        o.put('scooter' if i % 3 else 'bike', W + 1.35, y, 55.6 + i * .95, math.pi / 2 + rng.uniform(-.12, .12), 1)
    for x in (-226.2, -223.4):
        o.put('hedge', x, y + .02, TZ - .75, 0, (2.7, .75, 1.0), (.85, 1.0, .8))
    for x, z in ((-223.6, 50.6), (-223.6, 56.2)):    # 树池
        gy = o.g.y1(x, z) + K
        o.s.box('facade', (x, gy + .22, z), (2.0, .5, 2.0), 0, C=(.52, .50, .47), **wk(GRANITE))
        o.solid((x, gy + .22, z), (2.0, .5, 2.0))
        o.put('t_camphor', x, gy + .3, z, x, (.62, .66, .62), (.92, 1.0, .8))
    for x, z in ((-222.5, 57.5), (-216.5, 49.5)):
        o.lights.append((x, y + 5, z, 12, .9, 0))


def shell(o, y):
    """正楼东、南、西三面和屋顶"""
    p = G.pos([(X0 - .4, ZF), (X1 + .1, ZF), (-208.9, 78.2), (-203.3, 78.2), (-203.3, 97.5), (X0 - .4, 97.5)])
    yt = y + 16.8
    lo = min(float(o.g.y1(*q)) for q in p) - .8
    for e in eds(p):
        if e.nn[1] < -.9 and e.a[1] < 75 or e.d < .5:
            continue
        n = max(1, round(e.d / 3.8))
        ty = TEACH if e.d > 12 else BLANK
        fq(o, e.a, e.c, lo, y + 4.7, BLANK, 3, 3, .3, (.70, .71, .72), GRANITE, 0, y, 0, e.nn)
        fq(o, e.a, e.c, y + 4.7, yt, ty, e.d / n, 4.03, .4, WHT, GRANITE, 0, y + 4.7, 3 if ty == TEACH else 0, e.nn)
        fq(o, e.a, e.c, yt, yt + 1.2, BLANK, 3, 3, .3, WHT, GRANITE, 0, y, 0, e.nn)
        o._wall(e.a, e.c, lo, yt + 1.2)
        if e.nn[1] > .9:                                             # 后厨：货门、排烟管
            for u in (8, 24):
                e.box(o, u, u + 2.4, y, y + 2.7, .05, (.42, .45, .47, .4))
            for u in (15, 33):
                e.box(o, u, u + .8, y + 3, yt + .6, .7, (.66, .68, .70, .3), .1)
    occ(o, p, lo, yt)
    roof(o, p, yt)
    parapet(o, p, yt, 1.2, tint=WHT, layer=GRANITE)
    # 屋顶：四排太阳能板、两组白色设备（卫星图）
    for r in range(4):
        for i in range(6):
            o.s.box('flat', (-228 + i * 2.7, yt + .75, 76.0 + r * 2.7), (2.4, .08, 1.5), 0, bottom=True, C=(.06, .09, .16, .15))
            o.s.box('flat', (-228 + i * 2.7, yt + .36, 76.0 + r * 2.7), (.08, .72, .08), 0, C=(.5, .5, .5, .4))
    for x in (-227, -216):
        o.s.box('flat', (x, yt + 1.1, 91.5), (9, 2.0, 3.4), 0, C=(.80, .81, .82, .4))
    o.s.box('facade', (-242, yt + 1.5, 92), (4.4, 3.0, 5.2), 0, C=WHT, **wk(GRANITE))


# ==================== 东校区：原来是白盒子的楼 ====================
# 依据：学校实拍全景（各函数里注了编号和日期）、同一网站的三维地图、2026-03-13 卫星图。东面和北面多半没有照片，按同一栋楼的做法推断。
DGL = (.10, .13, .16)
BLW = (.10, .30, .62)


def slabs(o, p, y0, y1, out, C, mat='flat'):
    """挑檐：比墙面宽出 out 的一块平板"""
    q = G.grow([p], out)[0]
    o.s.add(mat, *(lambda v, T: ([(a, y1, b) for a, b in v], (0, 1, 0), v, T))(*G.triangulate(G.pos(q))), C=C)
    v, T = G.triangulate(G.pos(q))
    o.s.add(mat, [(a, y0, b) for a, b in v], (0, -1, 0), v, [t[::-1] for t in np.asarray(T).reshape(-1, 3).tolist()], C=C)
    for e in eds(G.pos(q)):
        c = e.P(e.d / 2, -.05)
        o.s.box(mat, (c[0], (y0 + y1) / 2, c[1]), (e.d, y1 - y0, .1), e.yaw, C=C)


def cutwall(o, b, e, y):
    """这面墙上有没有室内房间开的门窗洞（plan.py 的 b['cut']）"""
    sd = 's' if e.nn[1] > .95 else 'n' if e.nn[1] < -.95 else 'e' if e.nn[0] > .95 else 'w' if e.nn[0] < -.95 else ''
    k, cs = 0 if sd in ('n', 's') else 1, []
    for q in b.get('cut') or ():
        if q[0] == sd and abs(q[1] - e.a[1 - k]) < .3:
            v = sorted((w - e.a[k]) * e.t[k] for w in q[2:4])
            cs.append((v[0], v[1], y + q[4], y + q[5]))
    o.cuts = (e.a, e.t, cs) if cs else None


def simple(o, b, h1, fh, n, bands, par=1.0, small=5.0, end=None):
    """成片的规则立面。bands: [(从第几层, 到第几层, 窗型, 开间, 颜色, 材质)]，短边画实墙"""
    p, y, lo = base(o, b)
    yt = y + h1 + (n - 1) * fh
    b['y0'], b['ytop'] = y, yt + par
    Y = lambda f: y if f == 0 else y + h1 + (f - 1) * fh
    for i, e in enumerate(eds(p)):
        cutwall(o, b, e, y)
        (o.wallcol if o.cuts else o._wall)(e.a, e.c, lo, yt + par)
        fq(o, e.a, e.c, lo, y, BLANK, 3, 3, .3, bands[0][4], bands[0][5], 0, y, 0, e.nn)
        for f0, f1, ty, bw, C, ly in bands:
            y0, y1 = Y(f0), Y(f1) if f1 < n else yt
            fq(o, e.a, e.c, y0, y1, BLANK if e.d < small else ty, e.d / max(1, round(e.d / bw)), (y1 - y0) / (f1 - f0), .2 + i * .1, C, ly, 0, y0, f1 - f0, e.nn)
        fq(o, e.a, e.c, yt, yt + par, BLANK, 3, 3, .3, bands[-1][4], bands[-1][5], 0, y, 0, e.nn)
        o.cuts = None
    occ(o, p, y, yt)
    roof(o, p, yt)
    parapet(o, p, yt, par, tint=bands[-1][4], layer=PAINT)
    return p, y, lo, yt


def south(p, k=None):
    """朝南最长的一条边；k 给定时取离 k 最近的"""
    E = eds(p, lambda e: e.nn[1] > .9 and e.d > 4)
    return max(E, key=lambda e: e.d) if k is None else min(E, key=lambda e: math.dist(e.P(e.d / 2), k))


def door(o, e, u, w, y, h=3.0, dep=1.6, C=(.80, .80, .78), n=2, k0=False):
    """玻璃门、平雨篷、几级台阶"""
    e.box(o, u - w / 2, u + w / 2, y + .02, y + h, .08, (.07, .09, .11, .15), .02)
    k = max(2, round(w / 1.2))
    for i in range(k + 1):
        q = u - w / 2 + w * i / k
        e.box(o, q - .04, q + .04, y + .02, y + h, .07, (.60, .62, .64, .3), .09)
    e.box(o, u - w / 2, u + w / 2, y + 2.25, y + 2.33, .07, (.60, .62, .64, .3), .09)
    e.box(o, u - w / 2, u + w / 2, y + 1.02, y + 1.10, .02, (.05, .22, .62, .5), .10)
    if dep:
        e.st(o, u - w / 2 - .5, u + w / 2 + .5, y + h + .06, y + h + .42, dep, C, CONC)
    g = o.g.y1(*e.P(u, dep + 1.2)) + K
    k = max(1, math.ceil((y - g) / .17))
    d0, d1 = (.7, .28) if k0 else (1.5, .36)                            # k0：门前就是路，台阶收窄
    for i in range(k):
        e.st(o, u - w / 2 - .6, u + w / 2 + .6, g - .5, y - .01 - (y - g) * i / k, d0 + i * d1, (.62, .61, .58), GRANITE)
        e.solid(o, u - w / 2 - .6, u + w / 2 + .6, g - .5, y - .02 - (y - g) * i / k, d0 + i * d1)
    L.KEEP2.append([e.P(u - w / 2 - 1, 0), e.P(u + w / 2 + 1, 0), e.P(u + w / 2 + 1, 5), e.P(u - w / 2 - 1, 5)])


# ---------- 化材学院的红砖小楼 ----------
def brick2(o, b):
    """全景 east_0039（2021-10-09）：两层，红砖墩和灰窗下墙相间，深色窗带防盗栅；二楼一道铁栏杆阳台；
    东头灰墙嵌一块竖匾、两个白框小方窗；西头三层楼梯间。竖匾末尾几个字被绿篱挡住，按通行的那句标语补全"""
    p, y, lo = base(o, b)
    GR, BK = (.47, .44, .40), (.66, .16, .12)
    yt = y + 7.9
    b['y0'], b['ytop'] = y, yt + .5
    W0 = 5.0                                                        # 楼梯间占的宽度
    for e in eds(p):
        o._wall(e.a, e.c, lo, yt)
        fq(o, e.a, e.c, lo, yt, BLANK, 3, 3, .3, GR, PAINT, 0, y, 0, e.nn)
        ns = abs(e.nn[1]) > .9
        s = e.nn[1] > .9
        if not ns:
            for f in (1.0, 4.9):
                win(o, e, e.d / 2 - .8, e.d / 2 + .8, y + f, y + f + 1.9, 2, 2, DGL)
            continue
        U = (lambda v: e.d - v) if s else (lambda v: v)             # v 从东头量起；朝南时东在右手
        rng = lambda a, c: tuple(sorted((U(a), U(c))))
        bars = lambda u0, u1, a, c: [e.box(o, u0 + .12 + i * .17, u0 + .145 + i * .17, a, c, .03, (.62, .63, .62, .4), .10) for i in range(int((u1 - u0 - .1) / .17))]
        e.box(o, 0, e.d, y - .1, y + .95, .06, (.42, .40, .37, .8))
        for v0, v1 in ((5.85, 6.2), (9.3, 10.05), (13.1, 14.1), (14.5, 14.9), (16.3, 18.1), (20.0, 21.8), (23.4, 24.6)):
            u0, u1 = rng(v0, v1)
            e.st(o, u0, u1, y + .9, yt - .35, .16, BK, BRICK)
        for k, (v0, v1) in enumerate(((6.2, 9.3), (10.05, 13.1), (14.9, 16.3), (18.1, 20.0), (21.8, 23.4))):
            u0, u1 = rng(v0, v1)
            for a, c in ((1.05, 3.45), (5.1, 7.35)):
                if s and k == 1 and a < 2:
                    continue
                win(o, e, u0 + .06, u1 - .06, y + a, y + c, max(2, round((u1 - u0) / .95)), 2, DGL, .03)
                bars(u0, u1, y + a, y + c)
        if s:
            u0, u1 = rng(5.85, 14.0)
            e.st(o, u0, u1, y + 3.95, y + 4.12, 1.0, (.74, .70, .62), CONC)       # 阳台
            for i in range(int((u1 - u0) / .16)):
                e.box(o, u0 + i * .16, u0 + i * .16 + .025, y + 4.1, y + 5.0, .03, (.45, .32, .30, .5), .93)
            e.box(o, u0, u1, y + 5.0, y + 5.06, .06, (.45, .32, .30, .5), .92, bottom=True)
            door(o, e, U(11.55), 3.1, y, 3.1, 1.5, (.72, .66, .50))
            u0, u1 = rng(3.35, 4.85)                                       # 竖匾
            for a, c in ((u0, u0 + .1), (u1 - .1, u1)):
                e.box(o, a, c, y + 1.9, y + 7.3, .10, (.84, .84, .82, .6))
            for a in (1.9, 7.2):
                e.box(o, u0, u1, y + a, y + a + .1, .10, (.84, .84, .82, .6), bottom=True)
            sgn(o, 'zcjy', (*(lambda q: (q[0], y + 4.55, q[1]))(e.P((u0 + u1) / 2, .04)),), e.nn, 4.9, mx=1.2)
            for a in (4.6, 6.5):
                u0, u1 = rng(1.5, 2.4)
                e.box(o, u0, u1, y + a, y + a + .85, .16, (.86, .86, .84, .6), bottom=True)
                e.box(o, u0 + .15, u1 - .15, y + a + .15, y + a + .70, .02, (.10, .12, .14, .2), .16)
    slabs(o, p, yt - .32, yt - .02, .65, (.66, .62, .55, .8))
    n = south(p)                                                        # 西头高起来的楼梯间
    q = [n.P(-.3, .5), n.P(W0, .5), n.P(W0, -10.6), n.P(-.3, -10.6)]
    for e in eds(G.pos(q)):
        fq(o, e.a, e.c, lo, y + 11.2, BLANK, 3, 3, .3, GR, PAINT, 0, y, 0, e.nn)
        o._wall(e.a, e.c, lo, y + 11.2)
        if e.nn[1] > .9:
            e.st(o, .5, 3.2, y + 1, y + 10.8, .10, BK, BRICK)
            for a in (1.6, 5.0, 8.4):
                win(o, e, .7, 3.0, y + a, y + a + 1.7, 3, 1, DGL, .12)
    slabs(o, G.pos(q), y + 11.2, y + 11.5, .6, (.66, .62, .55, .8))


# ---------- 网络信息中心（科研楼） ----------
def netc(o, b):
    """全景 east_0080（2021-09-30）和学校三维地图：浅灰小方砖裙房，成对的竖缝窗；西头斜门头挂两行金字，玻璃雨篷；
    上面五层分四段，灰框里浅蓝板配白窗，层间一道褐色线，段间凹进去"""
    p, y, lo = base(o, b)
    y += .5
    LG, FR, LB = (.77, .76, .73), (.56, .57, .58), (.56, .76, .80)
    H, fh, n = 7.0, 3.9, 5
    yt = y + H + n * fh
    b['y0'], b['ytop'] = y, yt + 1.2
    S_ = max(eds(p, lambda e: e.nn[1] > .9), key=lambda e: e.d)
    for i, e in enumerate(eds(p)):
        o._wall(e.a, e.c, lo, yt + 1.2)
        fq(o, e.a, e.c, lo, y + H, BLANK, 3, 3, .3, LG, TILE, 0, y, 0, e.nn)
        if e.a == S_.a:
            continue
        fq(o, e.a, e.c, y + H, yt, TEACH if e.d > 5 else BLANK, e.d / max(1, round(e.d / 3.8)), fh, .2 + i * .1, LG, TILE, 0, y + H, n, e.nn)
        fq(o, e.a, e.c, yt, yt + 1.2, BLANK, 3, 3, .3, LG, TILE, 0, y, 0, e.nn)
    e = S_
    fq(o, e.a, e.c, y + H, yt + 1.2, CURTAIN, 1.5, fh, .4, (.22, .24, .26), METAL, 0, y + H, n, e.nn)
    w, gap = (e.d - 1.0 - 3 * 2.4) / 4, 2.4
    for k in range(4):
        a = .5 + k * (w + gap)
        for u0, u1, y0, y1 in ((a, a + .7, y + H + 1.2, yt + 1.2), (a + w - .7, a + w, y + H + 1.2, yt + 1.2), (a, a + w, yt - .2, yt + 1.2), (a, a + w, y + H + .9, y + H + 1.7)):
            e.st(o, u0, u1, y0, y1, 1.5, FR, TILE)
        e.pan(o, a + .7, a + w - .7, y + H + 1.7, yt - .2, BLANK, 3, 3, LB, PAINT, 0, off=1.0)
        for f in range(n):
            yy = y + H + 1.7 + f * (yt - y - H - 1.9) / n
            if f:
                e.box(o, a + .7, a + w - .7, yy - .12, yy + .12, .22, (.36, .29, .19, .6), 1.0, bottom=True)
            for j in range(3):
                u = a + .7 + (w - 1.4) * (j + .5) / 3
                e.box(o, u - .95, u + .95, yy + .9, yy + 2.5, .05, (.88, .89, .89, .4), 1.0)
                e.box(o, u - .85, u - .06, yy + 1.0, yy + 2.4, .02, (.13, .20, .28, .12), 1.05)
                e.box(o, u + .06, u + .85, yy + 1.0, yy + 2.4, .02, (.13, .20, .28, .12), 1.05)
    e.box(o, 0, e.d, y + H - .1, y + H + .1, .25, (.60, .60, .58, .7), bottom=True)
    for i in range(int((e.d - 32) / 3.4)):                                # 成对竖缝窗
        u = 17.5 + i * 3.4
        for s in (-.45, .45):
            e.box(o, u + s - .2, u + s + .2, y + 1.2, y + 4.6, .05, (.05, .14, .16, .2))
            e.box(o, u + s - .2, u + s + .2, y + 4.6, y + 5.2, .05, (.48, .36, .10, .5))
    for u, w, main in ((8.0, 10.5, True), (e.d - 7.0, 9.0, False)):
        e.box(o, u - w / 2, u + w / 2, y, y + 3.6, .04, (.05, .06, .07, .15))
        for i in range(round(w / 1.7) + 1):
            q = u - w / 2 + w * i / round(w / 1.7)
            e.box(o, q - .05, q + .05, y, y + 3.6, .08, (.56, .58, .60, .3), .04)
        for s in (-1, 1):
            e.st(o, u + s * (w / 2 + .5) - .5, u + s * (w / 2 + .5) + .5, y - 1.2, y + 6.4, 2.6, LG, TILE)
            e.solid(o, u + s * (w / 2 + .5) - .5, u + s * (w / 2 + .5) + .5, y - 1.2, y + 4, 2.6)
        e.st(o, u - w / 2 - 1, u + w / 2 + 1, y + 4.2, y + 6.4, 2.6, LG, TILE)
        e.box(o, u - w / 2, u + w / 2, y + 4.02, y + 4.08, 1.7, (.50, .66, .64, .12), 2.4, bottom=True)
        for i in range(6):
            q = u - w / 2 + .5 + (w - 1) * i / 5
            e.box(o, q - .05, q + .05, y + 4.08, y + 4.3, 1.7, (.30, .32, .33, .4), 2.4)
        g = o.g.y1(*e.P(u, 6)) + K
        for i in range(4):
            e.st(o, u - w / 2 - 1, u + w / 2 + 1, g - .5, y - (y - g) * i / 4, 3.4 + i * .38, (.58, .54, .50), GRANITE)
        ul, ur = u - w / 2 - 1, u + w / 2 + 1                          # 台阶的碰撞：平台一块，前面一个斜面，两侧封住
        e.solid(o, ul, ur, g - .5, y, 3.4)
        V = lambda q, d, h: (e.P(q, d)[0], h, e.P(q, d)[1])
        for q in ([V(ul, 3.38, y), V(ur, 3.38, y), V(ur, 4.9, g - .03), V(ul, 4.9, g - .03)],
                  *([V(k, 3.4, y), V(k, 4.9, g), V(k, 4.9, g - .8), V(k, 3.4, g - .8)] for k in (ul, ur))):
            o.col.append(np.array([q[0], q[1], q[2], q[0], q[2], q[3]], float))
        if main:
            for k, yy in (('nic1', 5.75), ('nic2', 4.85)):
                sgn(o, k, (*(lambda q: (q[0], y + yy, q[1]))(e.P(u, 2.63)),), e.nn, .72, mx=w)
    occ(o, p, y, yt)
    roof(o, p, yt)
    parapet(o, p, yt, 1.2, tint=LG, layer=TILE)


# ---------- 地球和空间科学学院 ----------
ESO, ESG = (.72, .22, .10), (.72, .72, .71)


def ess(o, b):
    """三维地图（建成后）：北边九层灰白高楼，转角满开间蓝玻璃，屋顶一颗白色雷达罩；南边低楼，西南角整块砖橙色，
    挑出一个蓝玻璃大方窗，墙顶白字学院名。2021-09-30 的全景 east_001 里它还在搭脚手架"""
    p, y, lo = base(o, b)
    tall = b['n'] > 5
    fh = 4.1 if tall else 4.4
    n = b['n']
    yt = y + n * fh
    b['y0'], b['ytop'] = y, yt + 1.3
    for i, e in enumerate(eds(p)):
        o._wall(e.a, e.c, lo, yt + 1.3)
        west, so = e.nn[0] < -.8, e.nn[1] > .8
        low_o = e.d > 5 and (west or not tall)                            # 底层橙色
        fq(o, e.a, e.c, lo, y + fh, BLANK, 3, 3, .3, ESO if low_o else ESG, METAL if low_o else GRANITE, 0, y, 0, e.nn)
        fq(o, e.a, e.c, y + fh, yt + 1.3, BLANK, 3, 3, .3, ESG, GRANITE, 0, y, 0, e.nn)
        if e.d < 6:
            continue
        a0 = 0.0
        if not tall and so and e.d > 30:                                  # 南立面西头 17 米橙墙，后段上面退进去
            a0 = 17.0
            e.pan(o, 0, a0, y + fh, yt + 1.3, BLANK, 3, 3, ESO, METAL, off=.08)
            u0, u1 = 4.6, 13.4
            for a, c, h0, h1 in ((u0 - .4, u0, 7.4, 15.6), (u1, u1 + .4, 7.4, 15.6), (u0 - .4, u1 + .4, 15.2, 15.6), (u0 - .4, u1 + .4, 7.4, 7.8)):
                e.st(o, a, c, y + h0, y + h1, 1.5, ESO, METAL)
            e.pan(o, u0, u1, y + 7.8, y + 15.2, CURTAIN, 1.76, 3.7, BLW, METAL, 2, off=1.3)
            sgn(o, 'ess1', (*(lambda q: (q[0], yt + .72, q[1]))(e.P(8.5, .14)),), e.nn, .95, mx=15.5)
            sgn(o, 'ess2', (*(lambda q: (q[0], yt - .05, q[1]))(e.P(8.5, .14)),), e.nn, .36, mx=15.5)
        if not tall and west and e.d > 25:                                # 西面南头跟着橙，正门在这里，对着广场
            a1 = e.d - 9.0
            e.pan(o, a1, e.d, y + fh, yt + 1.3, BLANK, 3, 3, ESO, METAL, off=.08)
            door(o, e, a1 - 9, 9.0, y, 3.9, 4.6, (.72, .72, .71))
            for s in (-5.0, 5.0):
                e.st(o, a1 - 9 + s - .35, a1 - 9 + s + .35, y - .8, y + 4.0, .7, ESG, GRANITE, 3.8)
                e.solid(o, a1 - 9 + s - .35, a1 - 9 + s + .35, y - .8, y + 4.0, .7, 3.8)
            e_end = a1
        else:
            e_end = e.d
        if tall:
            c = min(8.0, e.d * .3)
            for f in range(n):
                yy = y + f * fh + 1.0
                e.pan(o, .8, c, yy, yy + 2.4, CURTAIN, 1.4, 2.4, BLW, METAL, 1)
                e.pan(o, e.d - c, e.d - .8, yy, yy + 2.4, CURTAIN, 1.4, 2.4, BLW, METAL, 1)
                m = max(1, round((e.d - 2 * c - 1.4) / 2.3))
                bw = (e.d - 2 * c - 1.4) / m
                if f == n - 1:
                    e.pan(o, c + .8, e.d - c - .8, yy, yy + 2.2, CURTAIN, 1.6, 2.2, BLW, METAL, 1)
                    continue
                for j in range(m):
                    u = c + .7 + bw * (j + .5)
                    e.pan(o, u - .5, u + .5, yy + .1, yy + 2.1, CURTAIN, 1.0, 2.0, BLW, METAL, 1)
        else:
            m = max(1, round((e_end - a0) / 9.0))
            bw = (e_end - a0) / m
            for j in range(m):
                u0, u1 = a0 + j * bw + .7, a0 + (j + 1) * bw - .7
                for f in range(1, n):
                    yy = y + f * fh + .9
                    e.pan(o, u0, u1, yy, yy + 2.5, CURTAIN, bw / 5, 2.5, BLW, METAL, 1)
                    e.box(o, u0 - .1, u1 + .1, yy - .18, yy, .16, (.62, .62, .61, .7), bottom=True)
                if not (west and e.d > 25 and j == m - 1):
                    e.pan(o, u0, u1, y + 1.2, y + 3.2, CURTAIN, bw / 5, 2.0, (.12, .26, .46), METAL, 1)
            for j in range(m + 1):
                u = a0 + j * bw
                e.st(o, max(u - .45, a0), min(u + .45, e_end), y + fh, yt + .4, .42, ESG, GRANITE)
            e.st(o, a0, e_end, yt + .1, yt + .7, .42, ESG, GRANITE)
    occ(o, p, y, yt)
    roof(o, p, yt, tint=(.82, .83, .84))
    parapet(o, p, yt, 1.3, tint=ESG, layer=GRANITE)
    x0, x1, z0, z1 = min(q[0] for q in p), max(q[0] for q in p), min(q[1] for q in p), max(q[1] for q in p)
    if tall:
        from monument import ball
        c = (x0 + (x1 - x0) * .42, (z0 + z1) / 2)
        for sx in (-2.4, 2.4):
            for sz in (-2.4, 2.4):
                o.s.box('flat', (c[0] + sx, yt + 2.6, c[1] + sz), (.7, 5.2, .7), 0, C=(.66, .65, .63, .7))
        o.s.box('flat', (c[0], yt + 5.3, c[1]), (6.0, .5, 6.0), 0, bottom=True, C=(.72, .71, .69, .7))
        ball(o, (c[0], yt + 8.0, c[1]), 2.8, (.90, .91, .92, .35))
        o.s.box('facade', (c[0] + 13, yt + 1.8, c[1]), (15, 3.6, 8), 0, C=ESG, **wk(GRANITE))
    else:
        rng = random.Random(7)
        for q in ((727, 690), (745, 662), (762, 690), (783, 650), (770, 640)):
            o.s.box('facade', (q[0], yt + 1.5, q[1]), (rng.uniform(5, 9), 3.0, rng.uniform(4, 6)), -.05, C=ESG, **wk(GRANITE))


# ---------- 化材学院（理化路南）：五块，三种层高 ----------
WT_ = (.88, .89, .89)


def chem5(o, b):
    """三维地图：白色小方砖，深色小方窗；南楼西段是连着的深色横窗，北楼四层压一圈挑檐，东北角六层"""
    n = b['n']
    if b.get('rib'):
        p, y, lo, yt = simple(o, b, 3.6, 3.5, n, [(0, n, TEACH, 3.6, WT_, TILE)], par=.9)
        for e in eds(p, lambda e: abs(e.nn[1]) > .9 and e.d > 12):
            for f in range(n):
                yy = y + f * 3.5 + 1.0
                e.pan(o, .5, e.d - .5, yy, yy + 1.8, CURTAIN, 1.5, 1.8, (.12, .15, .18), METAL, 1, off=.05)
    else:
        p, y, lo, yt = simple(o, b, 3.6, 3.5, n, [(0, n, WIN, 3.1, WT_, TILE)], par=.4 if n == 4 else 1.0, small=3)
        if n == 4:
            slabs(o, p, yt + .1, yt + .42, .5, (.74, .74, .71, .8))
    if b.get('go'):
        e = max(eds(p, lambda e: e.nn[0] > .9), key=lambda e: e.d)
        for f in range(1, n):                                            # 东头外挂的楼梯平台
            e.st(o, 1.5, e.d - 1.5, y + f * 3.5 - .15, y + f * 3.5 + 1.0, 1.5, WT_, TILE)
        door(o, e, e.d / 2, 4.2, y, 3.0, 3.0, WT_)


def lab4(o, b):
    """化学实验楼（三维地图）：米色大板墙，四层，深色方窗；东头挂着开敞楼梯"""
    p, y, lo, yt = simple(o, b, 3.9, 3.7, 4, [(0, 4, BLANK, 3, (.88, .81, .68), GRANITE)], par=1.1)
    for e in eds(p, lambda e: e.d > 12):
        m = round(e.d / 4.6)
        for j in range(m):
            u = e.d * (j + .5) / m
            for f in range(4):
                win(o, e, u - 1.15, u + 1.15, y + f * 3.72 + 1.0, y + f * 3.72 + 2.6, 2, 1, DGL)
    E = eds(p, lambda e: e.nn[0] > .9 and e.d > 5)
    if E:
        e = max(E, key=lambda e: e.d)
        for f in range(1, 4):
            e.st(o, 2.0, e.d - 3.5, y + f * 3.72 - .2, y + f * 3.72 + .95, 1.9, (.86, .80, .68), PAINT)
        e.st(o, 2.0, 2.3, y, yt, 1.9, (.86, .80, .68), PAINT)
        e.solid(o, 2.0, 2.3, y - .5, y + 4, 1.9)
        door(o, e, e.d - 2.2, 2.2, y, 2.6, 1.6)


def arch(o, b):
    """档案馆（三维地图）：白墙，窗子连成一条条深灰带；门厅三开间通高玻璃、一排台阶；东头是矮一截的附楼"""
    main = b['n'] == 3
    W = (.92, .92, .92)
    p, y, lo, yt = simple(o, b, 4.2, 3.9, b['n'], [(0, b['n'], BLANK, 3, W, PAINT)], par=.8)
    n = b['n']
    for e in eds(p, lambda e: abs(e.nn[1]) > .9 and e.d > 8):
        s = e.nn[1] > 0
        a, c = (.8, e.d - .8)
        if s and main and e.d > 20:
            c = e.d - 11.0
        for f in range(n):
            yy = y + f * 4.0 + 1.1
            if main:
                e.box(o, a, c, yy, yy + 1.9, .05, (.10, .10, .11, .6))
            m = round((c - a) / 3.6)
            for j in range(m):
                u = a + (c - a) * (j + .5) / m
                win(o, e, u - .55 if main else u - 1.1, u + .55 if main else u + 1.1, yy + .1, yy + 1.8, 1 if main else 2, 1, DGL if main else BLU, .07)
        if s and main and e.d > 20:
            for j in range(4):
                u = c + .8 + j * 3.1
                e.st(o, u - .28, u + .28, y - .3, yt - .6, .5, W, PAINT)
            win(o, e, c + 1.1, c + 9.8, y + 3.6, yt - 1.0, 6, 5, (.42, .52, .58))
            door(o, e, c + 5.45, 8.4, y, 3.2, 1.2, W)
    slabs(o, p, yt + .5, yt + .82, .45, (.90, .90, .90, .6))


def dorm2(o, b):
    """东区老宿舍（三维地图、全景 east_0064）：229、221 号楼上面四层暗红面砖、下面两层米黄；
    中间一段米黄门厅通到顶，门口两根圆柱。230、222 号楼米黄墙、白窗带、白挑檐、暗红勒脚"""
    from hero import column
    CR_, BR = (.90, .82, .58), (.40, .13, .12)
    red = b['n'] == 6
    if red:
        p, y, lo, yt = simple(o, b, 3.5, 3.4, 6, [(0, 2, WIN, 3.4, CR_, TILE), (2, 6, WIN, 3.4, BR, TILE)], par=.8, small=4)
        slabs(o, p, yt + .5, yt + .82, .35, (.74, .74, .72, .8))
    else:
        p, y, lo, yt = simple(o, b, 3.6, 3.4, 4, [(0, 4, WIN, 3.4, (.84, .86, .88), PAINT)], par=.5, small=4)
        slabs(o, p, yt + .2, yt + .55, .7, (.93, .93, .92, .6))
    e = south(p)
    if red:
        c = e.d * .62
        a, d = c - 5.2, c + 5.2
        e.st(o, a, d, y - .4, yt + .82, .7, CR_, TILE)
        for f in range(1, 6):
            yy = y + f * 3.4 + 1.0
            E = Ed(e.P(0, .7), e.P(e.d, .7), e.t, e.nn, e.d)
            win(o, E, a + 1.6, d - 1.6, yy, yy + 1.7, 6, 1, DGL)
        E = Ed(e.P(0, .7), e.P(e.d, .7), e.t, e.nn, e.d)
        e.solid(o, a, d, y - .5, y + 4, .7)
        near = b.get('sign') == 'e229'                                   # 229 号楼南门紧挨着芳草路
        door(o, E, c, 6.0, y, 3.0, .9 if near else 2.2, CR_, k0=near)
        for s in (-3.9, 3.9):
            q = E.P(c + s, .45 if near else 1.6)
            column(o, q[0], q[1], y - .9, y + 3.1, .38, (.80, .73, .55, .8))
            o.post.append((q[0], y - .5, q[1], .4, 3.4))
        cg = E.P(c, .16)
    else:
        for E in eds(p, lambda e: e.d > 9 and abs(e.nn[1]) > .9):
            m = max(1, round(E.d / 3.4))
            for j in range(m + 1):
                u = min(max(E.d * j / m, .45), E.d - .45)
                E.st(o, u - .45, u + .45, y, yt, .12, CR_, PAINT)
            E.box(o, 0, E.d, y - .6, y + .3, .08, (.36, .08, .07, .7))
        c = e.d - 6.0
        for f in range(1, 4):                                            # 门厅上面一摞阳台
            e.st(o, c - 4.4, c + 4.4, y + f * 3.42 - .1, y + f * 3.42 + 1.0, 1.5, CR_, PAINT)
        door(o, e, c, 5.0, y, 3.0, 1.5, CR_)
        cg = e.P(c, 1.56)
    if b.get('sign'):
        sgn(o, 'b_' + b['sign'], (cg[0], y + (3.75 if red else 4.0), cg[1]), e.nn, .62, mx=8)


def x_grad(o, b):
    """研究生公寓（三维地图）：灰粉色面砖，窗下一格格棕色板，底下两层并成大窗"""
    for e in eds(b['fp'], lambda e: abs(e.nn[1]) > .9 and e.d > 12):
        m = round(e.d / 3.3)
        for j in range(m):
            u = e.d * (j + .5) / m
            for f in range(2, b['n']):
                yy = b['y0'] + f * 3.3
                e.box(o, u - .95, u + .95, yy - .1, yy + .72, .10, (.36, .16, .07, .7), bottom=True)
        for j in range(m + 1):
            u = min(max(e.d * j / m, .3), e.d - .3)
            e.st(o, u - .3, u + .3, b['y0'], b['ytop'], .18, (.62, .55, .52), TILE)


def retire(o, b):
    """退休教职工活动中心（全景 east_0070，2021-09-30）：米黄楼，朝路的墙鼓出一道弧，二楼通长白框玻璃窗，
    底下橙褐色面砖门脸、几级台阶；窗上小块绿色遮阳篷。门前红色木平台，两把绿伞"""
    p, y, lo = base(o, b)
    CR_ = (.90, .74, .44)
    yt = y + 7.6
    b['y0'], b['ytop'] = y, yt + .9
    for e in eds(p):
        o._wall(e.a, e.c, lo, yt + .9)
        fq(o, e.a, e.c, lo, yt + .9, BLANK, 3, 3, .3, CR_, PAINT, 0, y, 0, e.nn)
        for j in range(int(e.d // 4)):
            u = e.d * (j + .5) / int(e.d // 4)
            if e.nn[0] < -.8 and 3 < u < e.d - 3:
                continue
            for f in (1.0, 4.8):
                win(o, e, u - .7, u + .7, y + f, y + f + 1.6, 2, 1, BLU)
                e.box(o, u - .85, u + .85, y + f + 1.7, y + f + 1.78, .7, (.06, .36, .33, .6), bottom=True)
    w = max(eds(p, lambda e: e.nn[0] < -.7), key=lambda e: e.d)          # 朝西对着路
    u0, u1, B = 2.2, w.d - 1.2, 1.5
    m = 8
    A = [(u0 + (u1 - u0) * i / m, B * math.sin(math.pi * i / m) + .12) for i in range(m + 1)]
    for (a, d0), (c, d1) in zip(A, A[1:]):
        P, Q = w.P(a, d0), w.P(c, d1)
        t = ((Q[0] - P[0]), (Q[1] - P[1]))
        l = math.hypot(*t)
        t = (t[0] / l, t[1] / l)
        nn = (-t[1], t[0]) if (-t[1]) * w.nn[0] + t[0] * w.nn[1] > 0 else (t[1], -t[0])
        fq(o, P, Q, y, y + 3.2, BLANK, 3, 3, .3, (.52, .23, .08), TILE, 0, y, 0, nn)
        fq(o, P, Q, y + 3.2, y + 4.6, BLANK, 3, 3, .3, CR_, PAINT, 0, y, 0, nn)
        fq(o, P, Q, y + 4.6, y + 6.6, CURTAIN, l / 2, 2.0, .3, (.62, .68, .72), METAL, 0, y, 1, nn)
        fq(o, P, Q, y + 6.6, y + 7.5, BLANK, 3, 3, .3, CR_, PAINT, 0, y, 0, nn)
        o._wall(P, Q, y - 1, y + 7.5)
        E = Ed(P, Q, t, nn, l)
        for yy in (4.6, 5.9, 6.6):
            E.box(o, 0, l, y + yy - .04, y + yy + .04, .08, (.92, .92, .91, .5), bottom=True)
        E.box(o, 0, l, y + 3.15, y + 3.32, .9, (.62, .61, .58, .7), bottom=True)
        if a >= u0 + (u1 - u0) * .24 and c <= u0 + (u1 - u0) * .76:
            E.box(o, .08, l - .08, y + .05, y + 2.7, .05, (.08, .10, .12, .15))
            E.box(o, .08, l - .08, y + 1.0, y + 1.1, .02, (.05, .22, .62, .5), .05)
    v = [w.P(a, d) for a, d in A]
    vv, T = G.triangulate(G.pos(v))
    o.s.add('facade', [(a, y + 7.5, c) for a, c in vv], (0, 1, 0), vv, T, UV2=(CONC, 0), C=(.6, .59, .56), U0=(BLANK, 3, 3, .5))
    c, g = (u0 + u1) / 2, o.g.y1(*w.P((u0 + u1) / 2, 5)) + K
    for i in range(3):
        w.st(o, c - 3.4, c + 3.4, g - .5, y - (y - g) * i / 3, B + 1.3 + i * .36, (.60, .60, .58), GRANITE)
        w.solid(o, c - 3.4, c + 3.4, g - .5, y - .02 - (y - g) * i / 3, B + 1.3 + i * .36)
    L.KEEP2.append([w.P(u0, 0), w.P(u1, 0), w.P(u1, 5), w.P(u0, 5)])
    occ(o, p, y, yt)
    roof(o, p, yt)
    parapet(o, p, yt, .9, tint=CR_, layer=PAINT)


# ---------- 物质科研楼 A 座南门 ----------
def rod(o, P, Q, t, r, C):
    """斜拉的方杆：t 是水平的侧向"""
    d = np.subtract(Q, P)
    d = d / np.linalg.norm(d)
    s = np.array([t[0], 0, t[1]], float)
    v = np.cross(d, s)
    for n, w in ((s, v), (-s, v), (v, s), (-v, s)):
        n3 = tuple(float(c) for c in n)
        q = [np.add(P, r * n + r * w), np.add(Q, r * n + r * w), np.add(Q, r * n - r * w), np.add(P, r * n - r * w)]
        o.s.quad('flat', *I.orient(q, n3), n=n3, C=C)


def physdoor(o, e, u, y):
    """全景 east_0054（2021-09-30）和三维地图：通高玻璃门厅，深灰钢框玻璃大雨篷，斜拉杆，四级通长台阶，两头石花池"""
    W = 17.0
    a, c = u - W / 2, u + W / 2
    e.box(o, a, c, y + .02, y + 5.0, .5, (.05, .07, .08, .1))
    for i in range(12):
        q = a + W * i / 11
        e.box(o, q - .05, q + .05, y, y + 5.0, .08, (.30, .31, .32, .35), .5)
    for yy in (2.7, 5.0):
        e.box(o, a, c, y + yy - .05, y + yy + .05, .08, (.30, .31, .32, .35), .5, bottom=True)
    e.box(o, a, c, y + 1.02, y + 1.12, .02, (.04, .12, .62, .5), .5)
    e.solid(o, a, c, y - .5, y + 5, .55)
    D = 5.2
    for q0, q1, d0, d1 in ((a - 1.6, c + 1.6, D - .4, D), (a - 1.6, a - 1.2, 0, D), (c + 1.2, c + 1.6, 0, D)):
        e.box(o, q0, q1, y + 5.2, y + 6.0, d1 - d0, (.16, .16, .165, .45), d0, bottom=True)
    for i in range(1, 9):
        q = a - 1.6 + (W + 3.2) * i / 9
        e.box(o, q - .08, q + .08, y + 5.3, y + 5.7, D - .4, (.16, .16, .165, .45), bottom=True)
    e.box(o, a - 1.4, c + 1.4, y + 5.62, y + 5.66, D - .4, (.42, .56, .56, .1), bottom=True)
    for q in (a + 2.0, c - 2.0):                                        # 斜拉杆
        P, Q = e.P(q, .1), e.P(q, D - .5)
        rod(o, (P[0], y + 9.6, P[1]), (Q[0], y + 5.95, Q[1]), e.t, .05, (.80, .81, .82, .35))
    g = o.g.y1(*e.P(u, 7)) + K
    n = max(2, round((y - g) / .15))
    for i in range(n):
        e.st(o, a - .4, c + .4, g - .5, y - (y - g) * i / n, 3.6 + i * .38, (.62, .61, .59), GRANITE)
        e.solid(o, a - .4, c + .4, g - .5, y - .02 - (y - g) * i / n, 3.6 + i * .38)
    for s in (a - 3.6, c + .5):
        e.st(o, s, s + 3.1, g - .5, y + .5, 2.6, (.66, .66, .64), GRANITE)
        e.solid(o, s, s + 3.1, g - .5, y + .5, 2.6)
        for i in range(3):
            q = e.P(s + .7 + i * .85, 1.3)
            o.put('bush', q[0], y + .45, q[1], i, (.9, 1.0, .9), (.85, 1, .7))
    o.lights.append((*(lambda q: (q[0], y + 5.0, q[1]))(e.P(u, 2.4)), 12, 1.2, 0))
    L.KEEP2.append([e.P(a - 4, 0), e.P(c + 4, 0), e.P(c + 4, 9), e.P(a - 4, 9)])


# ---------- 东南门（太湖路） ----------
def gate_se(o):
    """全景 east_001（2021-09-30）、三维地图、2026-03-13 卫星图：西边一间灰石板门卫房带人行闸机，东边一段刻金字的石墙，
    中间两道栏杆，外面两片浅灰石板地"""
    from hero import boom
    g = o.g
    ST = dict(C=(.50, .48, .45), **wk(GRANITE))
    x, z = 683.6, 689.0
    y = g.y1(x, z) + K
    o.s.box('facade', (x, y + 1.5, z), (7.4, 3.6, 4.6), -.07, **ST)
    o.solid((x, y + 1.5, z), (7.4, 3.6, 4.6), -.07)
    o.s.box('facade', (x - .3, y + 3.55, z), (9.4, .55, 6.0), -.07, bottom=True, C=(.58, .56, .53), **wk(GRANITE))
    o.s.box('facade', (x - 4.4, y + 1.6, z), (.8, 3.8, 5.6), -.07, **ST)
    o.solid((x - 4.4, y + 1.6, z), (.8, 3.8, 5.6), -.07)
    for dz, w in ((2.32, 4.6), (-2.32, 4.6)):
        o.s.box('flat', (x + .3, y + 1.75, z + dz), (w, 1.5, .06), -.07, C=(.06, .08, .10, .12))
        for i in range(4):
            o.s.box('flat', (x + .3 - w / 2 + i * w / 3, y + 1.75, z + dz * 1.01), (.08, 1.6, .08), -.07, C=(.72, .73, .74, .3))
    for i in range(6):                                                    # 闸机
        q = (677.4 - i * 1.75, 692.6 + i * .1)
        yy = g.y1(*q) + K
        o.s.box('flat', (q[0], yy + .5, q[1]), (.28, 1.0, 1.5), 0, C=(.62, .64, .66, .2))
        o.s.box('flat', (q[0], yy + 1.02, q[1]), (.30, .05, 1.52), 0, C=(.86, .66, .10, .4))
        o.solid((q[0], yy + .5, q[1]), (.28, 1.0, 1.5))
        if i < 5:
            o.s.box('glass', (q[0] - .87, yy + .62, q[1]), (1.2, .7, .03), 0)
    a = (700.4, 690.4)                                                      # 校名石墙
    yy = g.y1(*a) + K
    o.s.box('facade', (706.2, yy + .95, 690.9), (11.6, 2.5, .8), .05, **ST)
    o.solid((706.2, yy + .95, 690.9), (11.6, 2.5, .8), .05)
    sgn(o, 'ustc_g', (706.2, yy + 1.4, 691.36), (-.05, .999), .95, mx=9)
    c = (693.9, 694.5)
    y = g.y1(*c) + K
    boom(o, 689.9, 694.2, y, 0, 3.2, up=False)
    boom(o, 697.7, 694.6, y, math.pi, 3.2, up=True)
    for z in (705, 706.4):
        o.put('cone', 698.5, g.y1(698.5, z) + K, z, 0, 1)
    from east import seg
    for i in range(9):                                                    # 门内广场的深红石条
        z = 659 + i * 3.4
        seg(o, (695.5 + (z - 656) * .06, z), (711.5, z - .8), .55, (.30, .13, .12, .8), h=.028)


def x_medstep(o, b):
    """医学楼前厅的大台阶（全景 mid_0010，2021-10-13）"""
    from east_ext import stairs
    e = max(eds(G.pos(b['p']), lambda e: abs(e.nn[0]) > .3 and abs(e.nn[1]) > .3), key=lambda e: e.d)
    y = b['y0']
    stairs(o, e, .4, e.d - .4, y + 1.05, 6.6, (.60, .54, .49))
    e.box(o, 1.5, e.d - 1.5, y + 1.05, y + 1.35, .12, (.20, .20, .21, .5), .04)
    e.box(o, e.d / 2 - 2.4, e.d / 2 + 2.4, y + 1.05, y + 3.6, .10, (.09, .10, .11, .15), .06)
    for i in range(7):
        q = e.d / 2 - 2.4 + .8 * i
        e.box(o, q - .05, q + .05, y + 1.05, y + 3.6, .06, (.62, .52, .34, .35), .16)
    for i in range(8):                                                    # 玻璃外面一道道横向银色百叶
        e.box(o, 1.6, e.d - 1.6, y + 3.8 + i * .36, y + 3.87 + i * .36, .10, (.74, .75, .77, .3), .06, bottom=True)
    for u in (1.2, e.d * .36):
        e.st(o, u - .45, u + .45, y + .8, y + 6.8, .9, (.52, .15, .06), GRANITE, 1.9)
        e.solid(o, u - .45, u + .45, y + .8, y + 6.8, .9, 1.9)
    e.st(o, 0, e.d, y + 6.7, y + 8.6, 2.9, (.60, .20, .085), GRANITE, .05)
    sgn(o, 'm_med', (*(lambda q: (q[0], y + 7.65, q[1]))(e.P(e.d * .27, 2.98)),), e.nn, .95, mx=e.d * .42)
    sgn(o, 'm_med_en', (*(lambda q: (q[0], y + 7.55, q[1]))(e.P(e.d * .73, 2.98)),), e.nn, .62, mx=e.d * .46)


FACE = dict(art=f_art)
EXT = dict(art=x_art, grad=x_grad)
CUST = dict(redbox=redbox, tlwing=wing, brick2=brick2, netc=netc, ess=ess, chem5=chem5, lab4=lab4, arch=arch, dorm2=dorm2, retire=retire)
