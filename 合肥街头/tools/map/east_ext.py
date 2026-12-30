"""第三批：东校区各楼按实拍单独做外观。

依据：中科大家长论坛“步行丈量中国科大 校内篇002 东校区”2021-07-20 前后拍的 96 张照片（下面写作“照片 N”，N 是帖里的顺序），
新华网 2026-09-06 少年班学院正面照，2026-03-13 卫星图，OSM 轮廓。照片只看不用，不进游戏。
能进的楼仍由 build.building() 出墙（门洞、窗洞照旧避开），这里只管每段墙是什么、外面再加哪些构件；
不能进的整栋在这里做。照片没拍到的面都是照同一栋楼推断的。"""
import math
import numpy as np
import geo as G
import layout as L
from build import fq, roof, parapet, BLANK, WIN, SMALL, TEACH, CURTAIN, RIBBON, STONE as STN, TILE, BRICK, GRANITE, CONC, PAINT, METAL
from builds import edges, ring, band, occ, base, sgn, wk

K = L.KERB
GLZ = (.42, .50, .55)
DK = (.07, .09, .11, .15)                          # 深色玻璃


class Ed:
    """一段外墙：u 从外面看由左向右，out 朝外"""

    def __init__(s, a, c, t, nn, d):
        s.a, s.c, s.t, s.nn, s.d, s.yaw = a, c, t, nn, d, math.atan2(t[1], t[0])

    def P(s, u, out=0.0):
        return s.a[0] + s.t[0] * u + s.nn[0] * out, s.a[1] + s.t[1] * u + s.nn[1] * out

    def u(s, x, z):
        return (x - s.a[0]) * s.t[0] + (z - s.a[1]) * s.t[1]

    def box(s, o, u0, u1, y0, y1, dep, C, off=0.0, mat='flat', bottom=False, **k):
        c = s.P((u0 + u1) / 2, off + dep / 2)
        o.s.box(mat, (c[0], (y0 + y1) / 2, c[1]), (u1 - u0, y1 - y0, dep), s.yaw, bottom=bottom, C=C, **k)

    def st(s, o, u0, u1, y0, y1, dep, C, layer, off=0.0, bottom=True):
        s.box(o, u0, u1, y0, y1, dep, C, off, 'facade', bottom, **wk(layer))

    def pan(s, o, u0, u1, y0, y1, ty, bw, fh, tint, layer, n=0, seed=.3, off=.03):
        fq(o, s.P(u0, off), s.P(u1, off), y0, y1, ty, bw, fh, seed, tint, layer, 0, y0, n, s.nn)

    def solid(s, o, u0, u1, y0, y1, dep, off=0.0):
        c = s.P((u0 + u1) / 2, off + dep / 2)
        o.solid((c[0], (y0 + y1) / 2, c[1]), (u1 - u0, y1 - y0, dep), s.yaw)


def eds(p, f=lambda e: True):
    return [e for e in (Ed(*q) for q in edges(p)) if f(e)]


def glassbox(o, e, u0, u1, y0, y1, dep, step=1.5, fh=3.8, tint=(.52, .62, .62)):
    """突出墙面的玻璃楼梯间"""
    A, B, a, b = e.P(u0, dep), e.P(u1, dep), e.P(u0), e.P(u1)
    n = max(1, round((y1 - y0) / fh))
    for p, q, nn in ((A, B, e.nn), (a, A, (-e.t[0], -e.t[1])), (B, b, e.t)):
        w = math.dist(p, q)
        fq(o, p, q, y0, y1, CURTAIN, w / max(1, round(w / step)), (y1 - y0) / n, .4, tint, METAL, 0, y0, n, nn)
    for i in range(n + 1):
        yy = y0 + (y1 - y0) * i / n
        e.box(o, u0 - .06, u1 + .06, yy - .12, yy + .12, dep + .06, (.80, .82, .83, .4), bottom=True)
    for u in (u0, u1):
        e.box(o, u - .07, u + .07, y0, y1, .14, (.80, .82, .83, .4), dep - .07)
    e.solid(o, u0, u1, y0, y1, dep)


def slits(o, e, u0, u1, ys, n, h=2.2):
    """细长竖窗：深色窗缝，左边一条亮的侧壁（照片 7、10）"""
    for y in ys:
        for i in range(n):
            u = u0 + (u1 - u0) * (i + .5) / n
            e.box(o, u - .36, u + .02, y, y + h, .02, (.80, .77, .71, .9), .01)
            e.box(o, u + .02, u + .42, y, y + h, .03, (.03, .035, .04, .5), .01)


def ivy(o, e, u0, u1, y0, y1, rng, dens=1.0):
    """爬墙藤，从下往上渐稀"""
    k = max(1, round((u1 - u0) / 1.7))
    m = max(1, round((y1 - y0) / 1.7))
    yaw = math.atan2(e.nn[0], e.nn[1])
    for i in range(k):
        top = rng.uniform(.62, 1.0)
        for j in range(m):
            f = (j + .5) / m
            if f > top or rng.random() > dens * (1.15 - .35 * f):
                continue
            c = e.P(u0 + (u1 - u0) * (i + .5) / k + rng.uniform(-.2, .2), .04)
            o.put('ivy', c[0], y0 + (y1 - y0) * f, c[1], yaw, (1.05, 1.05, 1), (rng.uniform(.75, 1), rng.uniform(.85, 1.05), .75))


# ---------- 能进的楼：每段墙怎么排 ----------
ST5 = (.50, .48, .445)


def f_teach5(b, e):
    """五教：灰米色石材。西北斜墙和东头是细长竖窗的实墙，中间大窗"""
    W = [(0, e.d, TEACH, e.d / max(1, round(e.d / 3.7)), ST5, GRANITE)]
    if e.d < 5:
        return [(0, e.d, BLANK, 3, ST5, GRANITE)]
    x = (e.a[0] + e.c[0]) / 2
    if e.nn[1] < -.35 and (x < 717 or x > 782) or abs(e.nn[0]) > .8:
        return [(0, e.d, BLANK, 3, ST5, GRANITE)]
    return W


def x_teach5(o, b):
    import random
    rng = random.Random(55)
    y, yt = b['y0'], b['ytop']
    F = [y + 4.4 + 3.8 * i for i in range(4)]
    for e in eds(b['fp'], lambda e: e.d > 5):
        x = (e.a[0] + e.c[0]) / 2
        if e.nn[1] < -.35:
            if x < 717:                                                # 西北斜墙：从外看玻璃楼梯间在左头
                slits(o, e, e.d * .42, e.d * .88, [q + .7 for q in F], 4)
                glassbox(o, e, .5, 4.6, y, yt - 2.2, 1.5)
            elif x > 782:
                slits(o, e, 1.6, 9.2, [y + .9] + [q + .7 for q in F], 4)
                slits(o, e, 12.0, 18.0, [y + .9] + [q + .7 for q in F], 3)
            else:
                e.box(o, .3, e.d - .3, F[3] + .9, F[3] + 3.3, .06, (.10, .10, .11, .6), .01)       # 顶层凹廊
                for i in range(int(e.d / 3.7) + 1):
                    u = min(e.d - .3, .3 + i * 3.7)
                    e.st(o, u - .3, u + .3, F[3], yt - .5, .30, ST5, GRANITE)
                e.st(o, 0, e.d, F[3] - .1, F[3] + .9, .34, ST5, GRANITE)
                if x < 740:                                            # 爬满藤的一段
                    ivy(o, e, 1.0, e.d - 5.0, y + .8, F[3] + 1.0, rng, .92)
                    glassbox(o, e, e.d * .38, e.d * .38 + 3.8, y, yt - 1.6, 1.6)
                elif x < 765:
                    glassbox(o, e, e.d * .45, e.d * .45 + 4.0, y, yt - 1.6, 1.6)
        elif abs(e.nn[0]) > .8 and e.d > 14:
            slits(o, e, 2, e.d - 2, [q + .7 for q in F], max(3, int(e.d / 3.4)))
        elif e.nn[1] > .8 and e.d > 14:                                # 南面四块：浅蓝窗间墙、灰色竖棱，屋面比走廊高半层（三维地图、卫星图）
            n = max(1, round(e.d / 3.7))
            for f in range(5):
                yy = y + 4.4 + 3.8 * f
                if f < 4:
                    e.box(o, .4, e.d - .4, yy - .35, yy + .85, .10, (.42, .55, .60, .6), bottom=True)
                    e.box(o, .4, e.d - .4, yy + .85, yy + .97, .28, (.62, .62, .60, .7), bottom=True)
            for i in range(n + 1):
                u = min(e.d - .25, max(.25, e.d * i / n))
                e.st(o, u - .22, u + .22, y + 4.4, yt + 1.6, .42, (.62, .61, .58), GRANITE)
            c, dz = e.P(e.d / 2, -5.6), 11.0
            o.s.box('facade', (c[0], yt + .55, c[1]), (e.d - .1, 2.1, dz), e.yaw, C=ST5, **wk(GRANITE))
            o.s.box('facade', (c[0], yt + 1.62, c[1]), (e.d - .8, .1, dz - .8), e.yaw, C=(.60, .59, .57), **wk(CONC))
        band_ = (yt - .45, yt)
        e.st(o, 0, e.d, *band_, .16, (.74, .70, .63), GRANITE)
    e = min(eds(b['fp'], lambda e: e.nn[0] < -.8 and e.d > 4), key=lambda e: e.a[0])          # 门厅右手墙上的金字（全景 east_0076）
    c = e.P(e.d * .5, .36)
    sgn(o, 'pulou', (c[0], y + 8.6, c[1]), e.nn, 1.5, mx=4.2)
    # 西头凹角的玻璃门厅和三角雨篷（学校街景全景 2021-09-30）
    q = [(698.9, -198.2), (709.5, -190.6), (719.3, -195.8)]
    for A, B in zip(q, q[1:]):
        d = math.dist(A, B)
        t = ((B[0] - A[0]) / d, (B[1] - A[1]) / d)
        e = Ed(A, B, t, (-t[1], t[0]), d)
        fq(o, A, B, y + 4.6, yt - 1.0, CURTAIN, d / round(d / 1.7), (yt - y - 5.6) / 4, .4, (.50, .60, .64), METAL, 0, y + 4.6, 4, e.nn)
        fq(o, B, A, y + 4.6, yt - 1.0, CURTAIN, d / round(d / 1.7), (yt - y - 5.6) / 4, .4, (.50, .60, .64), METAL, 0, y + 4.6, 4, (-e.nn[0], -e.nn[1]))
        e.box(o, -.2, d + .2, y + 4.3, y + 4.62, 2.2, (.66, .74, .74, .3), -.2, bottom=True)
        e.box(o, 0, d, yt - 1.0, yt - .7, .3, (.70, .72, .73, .4), bottom=True)
        for u in (.12, d - .12):
            c = e.P(u, -.05)
            o.s.box('flat', (c[0], (y + yt) / 2 - .5, c[1]), (.24, yt - y - 1.0, .24), e.yaw, C=(.70, .72, .73, .4))
            o.post.append((c[0], y, c[1], .16, 4))
    tri = G.pos([q[0], q[1], q[2], (707.1, -202.6)])
    roof(o, tri, yt - .8)
    v, tr = G.triangulate(tri)
    o.s.add('facade', [(x, y + 4.5, z) for x, z in v], (0, -1, 0), v, [w[::-1] for w in np.asarray(tr).reshape(-1, 3).tolist()], C=(.80, .80, .78), **wk(PAINT))


BLU = (.80, .845, .89)


def f_teach2(b, e):
    """二教下面两层：主楼一层赭色石材，附楼浅灰墙"""
    z = (e.a[1] + e.c[1]) / 2
    main = z < 128
    if e.d < 3:
        return [(0, e.d, BLANK, 3, BLU if main else (.82, .83, .83), PAINT)]
    k = e.d / max(1, round(e.d / 3.7))
    return [(0, e.d, TEACH, k, BLU if main else (.82, .83, .83), PAINT, (.80, .52, .38) if main else None)]


def x_teach2(o, b):
    """二教：北面长条主楼八层，其余两层（卫星图屋顶偏移）。南立面照片 27、75：浅蓝灰铝板，白竖条夹双窗，
    六层以上一道深色横带，顶层三段长窗，西头楼梯间高出屋面；西南附楼外一片开方洞的赭色铜板墙"""
    y, y2 = b['y0'], b['ytop'] - 1.2
    q = max(G.inter([b['fp']], [[(657.5, 100), (711.5, 100), (711.5, 123.7), (705.4, 123.95), (660.3, 126.8), (657.5, 127)]]), key=lambda r: abs(G.area(r)))
    q = [v for v in G.pos(q)]
    fh, n = 3.8, 6
    yt = y2 + n * fh
    WT, AL = (.93, .94, .95), BLU
    for i, e in enumerate(eds(q)):
        o._wall(e.a, e.c, y2 - .2, yt + 1.2)
        if e.d < 6 or abs(e.nn[0]) > .7:
            fq(o, e.a, e.c, y2 - .02, yt + 1.2, BLANK, 3, fh, .3, AL, METAL, 0, y2, 0, e.nn)
            continue
        m = max(1, round(e.d / 2.9))
        w = e.d / m
        y5 = y2 + 4 * fh
        fq(o, e.a, e.c, y2 - .02, y5, WIN, w, fh, .2 + i * .1, AL, METAL, 0, y2, 4, e.nn)
        fq(o, e.a, e.c, y5, yt + 1.2, RIBBON, w, fh, .4 + i * .1, WT, METAL, 0, y5, 2, e.nn)
        for j in range(m + 1):                                         # 每两扇窗一条白竖板
            if j % 2 == 0:
                u = min(max(w * j, .25), e.d - .25)
                e.box(o, u - .25, u + .25, y2, y5 + fh - .3, .34, (*WT, .6))
        e.box(o, 0, e.d, y5 - .65, y5 + .55, .42, (.17, .20, .24, .3), bottom=True)
        e.box(o, 0, e.d, y5 + fh - .35, y5 + fh + .75, .46, (*WT, .6), bottom=True)
        e.box(o, 0, e.d, yt - .1, yt + 1.25, .30, (.78, .84, .90, .5), bottom=True)
        for f in (1 / 3, 2 / 3):
            e.box(o, e.d * f - .7, e.d * f + .7, y5 + fh, yt + 1.2, .40, (*WT, .6))
    occ(o, q, y2, yt)
    roof(o, q, yt)
    parapet(o, q, yt, 1.2, tint=AL, layer=METAL)
    a = -.062
    c = (664.6, 121.5)
    o.s.box('facade', (c[0], yt + 2.7, c[1]), (7.5, 5.4, 5.6), a, C=(.72, .77, .80), **wk(METAL))                 # 高出屋面的楼梯间
    # 南门廊：赭红色坡檐、一排细方柱，正对孺子牛路上来的车道（全景 east_0082，2021-09-30）
    e = min(eds(b['fp'], lambda e: e.nn[1] > .8 and e.d > 10), key=lambda e: abs((e.a[1] + e.c[1]) / 2 - 126))
    u = e.u(672.4, 126)
    TC = (.74, .36, .22)
    for i in range(6):
        e.st(o, u - 4.6, u + 4.6, y + 3.75 - i * .15, y + 3.93 - i * .15, .80, TC, TILE, i * .72)
    e.st(o, u - 4.6, u + 4.6, y + 2.75, y + 3.05, .22, TC, TILE, 4.1)
    for s in (-4.4, -2.2, 2.2, 4.4):
        e.st(o, u + s - .15, u + s + .15, y - .6, y + 2.8, .30, TC, TILE, 4.06)
        e.solid(o, u + s - .15, u + s + .15, y - .6, y + 2.8, .30, 4.06)
    o.s.box('flat', (c[0], yt + 5.55, c[1]), (8.3, .3, 6.4), a, bottom=True, C=(.86, .88, .90, .5))
    o.s.box('flat', (c[0], yt + 3.6, c[1] + 2.83), (5.4, 1.1, .05), a, C=DK)
    e = max(eds(b['fp'], lambda e: e.nn[0] < -.8 and e.a[1] > 146), key=lambda e: e.d)                              # 铜板墙
    CU = (.72, .44, .33)
    H = 9.6
    y0 = o.g.y1(*e.P(e.d / 2, 1.4)) + K - .3
    top = y + H
    us = [(-.6, .9), (.9, 2.6), (2.6, 4.6), (4.6, 5.3), (5.3, 7.4), (7.4, 8.1), (8.1, 9.8), (9.8, 10.7), (10.7, 11.9), (11.9, e.d + .6)]
    hole = {(1, 2): 1, (1, 3): 1, (3, 4): 1, (5, 2): 1, (7, 3): 1, (3, 0): 1, (7, 1): 1, (8, 0): 1}
    ys = [y0, y + 1.0, y + 2.1, y + 4.2, y + 6.4, y + 7.1, top]
    for i, (u0, u1) in enumerate(us):
        for j in range(len(ys) - 1):
            if (i, j) not in hole:
                e.st(o, u0, u1, ys[j], ys[j + 1], .26, CU, METAL, 1.25)
    for i in range(9):
        u = -.6 + (e.d + 1.2) * i / 8
        e.box(o, u - .025, u + .025, y0, top, .01, (.42, .25, .19, .7), 1.505)
    for i in range(1, 6):
        yy = y + H * i / 6
        e.box(o, -.6, e.d + .6, yy - .025, yy + .025, .01, (.42, .25, .19, .7), 1.505)
    e.solid(o, -.6, e.d + .6, y0, top, .3, 1.23)
    e.box(o, -.4, e.d + .4, top - .3, top - .1, 1.25, (.40, .22, .16, .7), bottom=True)
    c = (718.5, 153.0)
    o.s.box('facade', (703.5, y2 + 1.6, 154.0), (6.0, 3.2, 5.0), a, C=(.80, .33, .16), **wk(TILE))                 # 附楼屋顶的橙色小间


CRM = (.90, .80, .64)
ACT = (.60, .53, .46)                             # 活动中心灰米色砖（学校街景全景 2021-09-30）


def f_act(b, e):
    """活动中心：米黄色砖墙，北面三层以上开窗，西面实墙（照片 33、71）"""
    if e.d < 4 or e.nn[0] < -.8:
        return [(0, e.d, BLANK, 3, ACT, TILE)]
    return [(0, e.d, RIBBON if e.nn[1] < -.5 else WIN, e.d / max(1, round(e.d / 3.6)), ACT, TILE)]


def act_top(o, b):
    """活动中心往东一层层退台：西头三层，中间四层、五层，东头整条五层；西南角是白墙黑瓦的屋顶花园，西北角是露台。
    块的位置照 2026-03-13 卫星图，样子照学校三维地图；层高没有实测"""
    import random
    rng = random.Random(61)
    a = math.radians(-3.42)
    R = lambda x, z: (715 + (x - 715) * math.cos(a) - (z - 294) * math.sin(a), 294 + (x - 715) * math.sin(a) + (z - 294) * math.cos(a))
    p, y1 = b['fp'], b['ytop'] - 1.3
    b['top3'] = y1
    WT = (.90, .90, .88, .6)
    for x0, z0, x1, z1, n in ((700, 284, 716.5, 306.5, 1), (716.5, 282.5, 728, 308, 2), (728, 255, 760, 330, 2)):
        q = G.inter([p], [[R(x0, z0), R(x1, z0), R(x1, z1), R(x0, z1)]])[0]
        yt = y1 + n * 4.2
        for e in eds(q):
            o._wall(e.a, e.c, y1 - .1, yt + 1.0)
            k = max(1, round(e.d / 3.8))
            fq(o, e.a, e.c, y1, yt + 1.0, RIBBON if e.d > 8 and abs(e.nn[1]) > .5 else WIN if e.d > 6 else BLANK, e.d / k, 4.2, .3, ACT, TILE, 0, y1, n, e.nn)
            if e.nn[1] < -.5 and e.d > 8:
                e.box(o, 0, e.d, yt + .5, yt + .75, .9, WT, .1, bottom=True)
            if x0 > 720 and e.nn[0] > .8 and e.d > 30:                 # 东面一排排白色横向遮阳板
                for f in range(-2, n * 3):
                    e.box(o, 1.5, e.d - 9, y1 + .7 + f * 1.4, y1 + .82 + f * 1.4, 1.0, WT, .02, bottom=True)
                for i in range(12):
                    u = 1.5 + (e.d - 10.5) * i / 11
                    e.box(o, u - .06, u + .06, y1 - 2.2, yt - .4, .95, WT)
        occ(o, q, y1, yt)
        roof(o, q, yt)
        parapet(o, q, yt, 1.0, tint=ACT, layer=TILE)
        if x0 > 720:                                                   # 蓝色彩钢顶、冷却塔
            c = R(741.6, 292)
            o.s.box('flat', (c[0], yt + 1.5, c[1]), (6.0, .16, 36), a, bottom=True, C=(.03, .20, .62, .4))
            for i in range(2):
                c = R(733.5, 290 + i * 6)
                o.s.box('facade', (c[0], yt + 1.5, c[1]), (3.6, 3.0, 4.4), a, C=(.86, .86, .84), **wk(PAINT))
    # 屋顶花园
    WL, TL = dict(C=(1.0, .99, .96), **wk(PAINT)), (.10, .105, .115, .7)
    x0, z0, x1, z1 = 694.2, 307.2, 727, 318.6

    def wall(ax, az, cx, cz, h):
        A, C = R(ax, az), R(cx, cz)
        m, d, yw = ((A[0] + C[0]) / 2, (A[1] + C[1]) / 2), math.dist(A, C), math.atan2(C[1] - A[1], C[0] - A[0])
        o.s.box('facade', (m[0], y1 + h / 2, m[1]), (d, h, .24), yw, **WL)
        o.s.box('flat', (m[0], y1 + h + .10, m[1]), (d + .3, .20, .62), yw, bottom=True, C=TL)
        o.s.box('flat', (m[0], y1 + h + .26, m[1]), (d + .2, .14, .26), yw, C=TL)
    wall(x0, z1, x1, z1, 2.5)
    wall(x0, z0, x0, z1, 2.5)
    wall(x0 + 6, z0, x0 + 13, z0, 3.0)
    wall(x0 + 13, z0, x1, z0, 2.4)
    wall(x0 + 13, z0 - .02, x0 + 17.5, z0 - .02, 3.8)
    m = R(x0 + 15.2, z0 + .16)
    o.s.box('flat', (m[0], y1 + 1.2, m[1]), (1.3, 2.4, .06), a, C=(.10, .09, .08, .6))
    for i in range(16):
        c = R(rng.uniform(x0 + 8, x1 - 1.5), rng.uniform(z0 + 3.5, z1 - 1.5))
        o.put('bush', c[0], y1, c[1], rng.uniform(0, 6), (rng.uniform(1.2, 2.2), rng.uniform(.8, 1.6), rng.uniform(1.2, 2.0)), (1.5, .75, 1.3) if i % 4 == 0 else (.9, 1.05, .8))
    for i in range(7):                                                 # 西、南两边白色花架
        c = R(x0 - 1.2, z0 + .8 + i * 1.75)
        o.s.box('flat', (c[0], y1 + 3.0, c[1]), (2.6, .16, .22), a, bottom=True, C=WT)
    # 西北露台：白框架、一间木屋
    for i in range(9):
        c = R(691.5 + i * 3.0, 271.4)
        o.s.box('flat', (c[0], y1 + 2.7, c[1]), (.18, .22, 3.4), a, bottom=True, C=WT)
        o.s.box('flat', (c[0], y1 + 1.35, c[1] - 1.4), (.2, 2.7, .2), a, C=WT)
    c = R(709, 272.4)
    o.s.box('flat', (c[0], y1 + 1.4, c[1]), (8, 2.8, 3.2), a, C=(.42, .20, .08, .6))
    # 广场两头各三根米色圆柱（学校街景全景 2021-09-30）
    from hero import column
    for z in (272.6, 276.2, 279.8, 325.0, 328.6, 332.2):
        x = 659.6 if z < 300 else 662.0                               # 台阶两头，挨着广场边
        g = o.g.y1(x, z) + K
        column(o, x, z, g - .2, g + 5.4, .36, (.80, .68, .48, .6))
        for h in (1.3, 2.7, 4.1):
            column(o, x, z, g + h, g + h + .10, .38, (.62, .50, .34, .6))
        column(o, x, z, g + 5.4, g + 5.62, .40, (.72, .50, .20, .4))
        o.post.append((x, g, z, .38, 5))


def x_act(o, b):
    act_top(o, b)
    y, yt = b['y0'], b['ytop']
    BR = (.62, .42, .32)
    e = max(eds(b['fp'], lambda e: e.nn[0] < -.8), key=lambda e: e.d)
    y1, D = y + 8.6, 4.2                                               # 上面整块往西挑，下面两层高的柱廊
    PK = (.80, .72, .66)
    e.st(o, 0, e.d, y1, yt, D, PK, TILE)
    e.solid(o, 0, e.d, y1, yt, D)
    for i in range(9):                                                 # 挑檐底下一道道白色吊顶
        a, c = e.d * i / 9 + .1, e.d * (i + 1) / 9 - .1
        e.box(o, a, c, y1 - .78 + .10 * math.sin(i * 1.1), y1 - .58, D - .4, (.84, .84, .82, .7), .2, bottom=True)
    e.st(o, 0, e.d, y1 - .6, y1 + .1, D + .15, (.52, .49, .46), GRANITE)
    e.st(o, 0, e.d, yt - .3, yt + .1, D + .1, (.80, .72, .60), TILE)
    m = 3                                                              # 四根柱，大门在中间两根之间
    for i in range(m + 1):
        u = .7 + (e.d - 1.4) * i / m
        g = o.g.y1(*e.P(u, D - .7)) + K
        for q in range(9):                                             # 一块块红褐花岗石垒起来，中间留缝
            a, c = g + (y1 - g) * q / 9, g + (y1 - g) * (q + 1) / 9
            e.st(o, u - .62, u + .62, a, c - .05, 1.24, (.62, .40, .33), GRANITE, D - 1.32)
        e.st(o, u - .56, u + .56, g - .3, y1 - .5, 1.12, (.40, .25, .20), GRANITE, D - 1.26)
        e.st(o, u - .74, u + .74, g - .3, g + .45, 1.48, (.36, .15, .12), GRANITE, D - 1.44)
        e.solid(o, u - .55, u + .55, g, y1, 1.1, D - 1.25)
    for f in (.28, .72):                                               # 实墙上的凹缝
        e.box(o, e.d * f - .06, e.d * f + .06, y1 + .4, yt - .6, .02, (.55, .47, .37, .9), D + .005)
    for e in eds(b['fp'], lambda e: e.nn[1] < -.5 and e.d > 20):       # 北面屋顶一排白色斜架
        k = int(e.d / 5.5)
        for i in range(k):
            u = e.d * (i + .5) / k
            e.box(o, u - .15, u + .15, yt + .1, yt + .5, 3.2, (.92, .92, .90, .5), -1.9, bottom=True)
        for d in (-1.8, 1.1):
            e.box(o, .5, e.d - .5, yt + .45, yt + .75, .3, (.92, .92, .90, .5), d, bottom=True)
        for i in range(k + 1):
            u = min(max(.3, e.d * i / k), e.d - .3)
            e.st(o, u - .3, u + .3, y + 4.4, yt - .4, .28, ACT, TILE)


def f_teach1(b, e):
    """一教：红褐色墙，横向长窗，白窗下带（照片 89、新华社 2025-03-30）"""
    C = (.80, .40, .29)
    if e.d < 3:
        return [(0, e.d, BLANK, 3, C, PAINT)]
    return [(0, e.d, TEACH, e.d / max(1, round(e.d / 3.3)), C, PAINT)]


def x_teach1(o, b):
    y, yt = b['y0'], b['ytop']
    for e in eds(b['fp'], lambda e: e.d > 9):
        for f in range(1, b['n']):
            yy = y + 4.4 + (f - 1) * 3.8
            e.box(o, 0, e.d, yy - .22, yy + .10, .10, (.60, .33, .25, .9), bottom=True)
        e.box(o, 0, e.d, yt - .55, yt + .15, .45, (.46, .52, .58, .5), bottom=True)                                 # 灰蓝色金属檐口
        k = max(1, round(e.d / 3.3))
        for i in range(k + 1):                                                                                    # 红砖墙垛，隔一间一道（全景 east_0099）
            u = min(e.d - .22, max(.22, e.d * i / k))
            q = e.P(u)
            if abs(e.nn[1]) > .5 and 533.5 < q[0] < 547.5 and (e.nn[1] < 0 or 540 < q[0]):      # 让开南北两个门
                continue
            e.st(o, u - .22, u + .22, y - .3, yt - .55, .20, (.60, .27, .19), BRICK)
    o.s.box('flat', (543.0, yt + 7, -5.0), (.12, 14, .12), 0, C=(.70, .30, .24, .6))                               # 屋顶的天线杆
    o.s.box('flat', (543.0, yt + 9, -5.0), (1.6, .06, .06), 0, C=(.8, .8, .8, .5))


def f_intl(b, e):
    """国际学院（照片 66）：底层橙红面砖，上面整片蓝玻璃、深灰框"""
    if e.d < 3:
        return [(0, e.d, BLANK, 3, (.30, .33, .38), METAL, (.80, .33, .22))]
    k = e.d / max(1, round(e.d / 1.9))
    return [(0, e.d, CURTAIN, k, (.38, .52, .66), METAL, (.80, .33, .22), TEACH, TILE)]


def x_intl(o, b):
    y, yt = b['y0'], b['ytop']
    for e in eds(b['fp'], lambda e: e.d > 3):
        for a, c in ((y + 4.1, y + 4.75), (yt - .5, yt + .05)):
            e.box(o, 0, e.d, a, c, .22, (.17, .20, .25, .4), bottom=True)
    e = max(eds(b['fp']), key=lambda e: e.d)
    c = e.P(e.d / 2, .30)
    sgn(o, 'b_e_gj', (c[0], y + 4.42, c[1]), e.nn, .5, mx=4)
    x_door(o, b)


OFF = (.62, .29, .23)


def f_offc(b, e):
    """东区办公楼（学校街景全景 2021-09-30）：一层灰石配深色玻璃，上面红褐砖墙、蓝窗，顶层拱窗由 x_offc 单独画"""
    if e.d < 3:
        return [(0, e.d, BLANK, 3, OFF, BRICK, (.62, .64, .66), BLANK, GRANITE)]
    return [(0, e.d, WIN, e.d / max(1, round(e.d / 3.3)), OFF, BRICK, (.62, .64, .66), TEACH, GRANITE)]


def x_offc(o, b):
    y, yt = b['y0'], b['ytop']
    BL = (.42, .50, .57, .6)
    y3 = y + 4.4 + 2 * 3.8
    for e in eds(b['fp'], lambda e: e.d > 3):
        e.box(o, -.1, e.d + .1, y + 3.7, y + 4.5, .45, BL, bottom=True)
        e.box(o, -.1, e.d + .1, yt - .35, yt + .55, .70, BL, bottom=True)
        k = max(1, round(e.d / 3.3))
        e.st(o, 0, e.d, y3 + .3, yt - .35, .06, OFF, BRICK)
        for i in range(k + 1):                                         # 通高砖垛
            u = min(e.d - .2, max(.2, e.d * i / k))
            e.st(o, u - .28, u + .28, y + 4.5, yt - .35, .26, (.55, .25, .20), BRICK)
        for i in range(k):                                             # 顶层拱窗
            u, w = e.d * (i + .5) / k, .85
            for r, off, C in ((w + .12, .075, (.86, .86, .84, .6)), (w, .09, (.05, .10, .20, .15))):
                pts = [(-r, y3 + .9 - (r - w)), (r, y3 + .9 - (r - w))] + [(r * math.cos(t), y3 + 2.1 + r * math.sin(t)) for t in np.linspace(0, math.pi, 9)]
                v = []
                for a, h in pts:
                    q = e.P(u + a, off)
                    v.append((q[0], h, q[1]))
                tri = [[0, j, j + 1] for j in range(1, len(v) - 1)]
                n = np.cross(np.subtract(v[1], v[0]), np.subtract(v[2], v[0]))
                if n[0] * e.nn[0] + n[2] * e.nn[1] > 0:                # Godot 正面是顺时针
                    tri = [t[::-1] for t in tri]
                o.s.add('flat', v, (e.nn[0], 0, e.nn[1]), [(a, h) for a, h in pts], tri, C=C)
            for j in range(2):                                         # 层间一块块深色砖花
                e.box(o, u - .8, u + .8, y + 4.4 + 3.8 * (j + 1) - .45, y + 4.4 + 3.8 * (j + 1) + .35, .05, (.40, .17, .13, .9))
    e = max(eds(b['fp'], lambda e: e.nn[1] < -.8 and 545 < (e.a[0] + e.c[0]) / 2 < 572), key=lambda e: e.d)      # 北门：深色玻璃、两边石墩、一排台阶
    u = e.d / 2
    e.box(o, u - 3.2, u + 3.2, y + .05, y + 3.2, .06, DK, .06)
    for s in (-1, 1):
        e.st(o, u + s * 3.7 - .5, u + s * 3.7 + .5, y - 1.0, y + 3.7, .8, (.62, .64, .66), GRANITE)
        e.solid(o, u + s * 3.7 - .5, u + s * 3.7 + .5, y - 1.0, y + 3.7, .8)
    g = o.g.y1(*e.P(u, 4.0)) + K
    k = max(1, math.ceil((y - g) / .16))
    for i in range(k):
        t = y - (i + 1) * (y - g) / (k + 1)
        e.st(o, u - 3.2, u + 3.2, g - .4, t, .36, (.66, .65, .62), GRANITE, .1 + i * .36)
        e.solid(o, u - 3.2, u + 3.2, g - .4, t, .36, .1 + i * .36)


def f_expert(b, e):
    """专家楼（学校街景全景 2021-09-30）：橙色墙，窗间一根根碎拼砖柱，米色窗台和檐口"""
    return [(0, e.d, WIN if e.d > 3 else BLANK, e.d / max(1, round(e.d / 3.6)), (.82, .52, .38), PAINT)]


def x_expert(o, b):
    y, yt = b['y0'], b['ytop']
    CM = (.86, .76, .58, .8)
    for e in eds(b['fp'], lambda e: e.d > 3):
        k = max(1, round(e.d / 3.6))
        for i in range(k + 1):
            u = min(e.d - .35, max(.35, e.d * i / k))
            e.st(o, u - .45, u + .45, y - .2, yt - .3, .30, (.72, .36, .26), BRICK)
        for f in range(b['n']):
            yy = y + (0 if f == 0 else 4.4 + 3.8 * (f - 1))
            e.box(o, 0, e.d, yy + .72, yy + .90, .22, CM, bottom=True)
            e.box(o, 0, e.d, yy + 2.95, yy + 3.15, .22, CM, bottom=True)
        e.box(o, -.2, e.d + .2, yt - .3, yt + .7, .75, CM, bottom=True)
    x_door(o, b)


def f_env(b, e):
    """环境与资源楼、化学与材料科学学院（学校街景全景 2021-10-13）：深灰石材深格子窗"""
    return [(0, e.d, STN if e.d > 6 else BLANK, e.d / max(1, round(e.d / 3.4)), (.36, .36, .365), GRANITE)]


def f_human(b, e):
    """人文与社会科学学院（照片 63）：一层红砖，上面白铝板、蓝灰窗"""
    W = (.86, .89, .93)
    return [(0, e.d, WIN if e.d > 3 else BLANK, e.d / max(1, round(e.d / 3.2)), W, METAL, (.62, .30, .25), None, BRICK)]


def x_human(o, b):
    y, yt = b['y0'], b['ytop']
    for e in eds(b['fp'], lambda e: e.d > 8):
        k = max(1, round(e.d / 3.2))
        for f in range(1, b['n']):                                     # 窗外一片片蓝灰遮阳板
            yy = y + 4.4 + (f - 1) * 3.8
            for j in range(k):
                u = e.d * (j + 1) / k
                if u < e.d - .5:
                    e.box(o, u - .42, u + .42, yy + .85, yy + 2.5, .30, (.26, .36, .50, .5), bottom=True)


def f_badm(b, e):
    """羽毛球馆（照片 62）：白墙蓝窗，隔一段一根红砖墩"""
    if e.d < 6:
        return [(0, e.d, BLANK, 3, (.86, .86, .84), PAINT)]
    k = max(1, round(e.d / 6.0))
    q, w = [], e.d / k
    for i in range(k):
        q += [(w * i, w * i + 1.6, BLANK, 3, (.60, .30, .25), BRICK), (w * i + 1.6, w * (i + 1), TEACH, w - 1.6, (.86, .87, .88), PAINT)]
    return q


def f_phy(b, e):
    """近代物理楼（照片 51）：米白面砖，深凹的方窗"""
    return [(0, e.d, STN if e.d > 4 else BLANK, e.d / max(1, round(e.d / 3.2)), (.86, .83, .78), TILE)]


SAL, PST = (.80, .50, .43), (.80, .79, .75)


def f_canteen(b, e):
    """东区学生食堂（照片 26、30）：西头是整面浅色石板实墙，只有北角二层以上开窗；其余是橙粉石材配大窗。
    中间窄条三层，其余两层"""
    if e.nn[0] < -.9 and e.d > 20:
        return [(0, 6.0, WIN, 3.0, PST, GRANITE, None, BLANK, GRANITE), (6.0, e.d, BLANK, 3, PST, GRANITE)]
    x, z = (e.a[0] + e.c[0]) / 2, (e.a[1] + e.c[1]) / 2
    pale = 676 < x < 689 and z < 208                                   # 大台阶上面那面
    if e.d < 5:
        return [(0, e.d, BLANK, 3, SAL, GRANITE)]
    return [(0, e.d, TEACH, e.d / max(1, round(e.d / 3.7)), PST if pale else SAL, GRANITE)]


def x_canteen(o, b):
    y, yt = b['y0'], b['ytop']
    q = G.pos(b['rcut'])                                               # 三层的窄条
    h2, h3 = y + 8.9, y + 13.4
    for e in eds(q):
        o._wall(e.a, e.c, h2 - .1, h3 + 1.0)
        lg = e.d > 20
        fq(o, e.a, e.c, h2 - .05, h3 + 1.0, WIN if not lg or e.nn[0] < 0 else SMALL, e.d / max(1, round(e.d / 3.4)), 4.5, .4, SAL, GRANITE, 0, h2, 1, e.nn)
    occ(o, q, h2, h3)
    roof(o, q, h3)
    parapet(o, q, h3, 1.0, tint=SAL, layer=GRANITE)
    e = max(eds(q, lambda e: e.nn[0] > .8), key=lambda e: e.d)         # 东边挨墙一条蓝色彩钢棚，两块采光顶（三维地图、卫星图）
    e.box(o, 13, e.d - 1, yt + .05, yt + .30, 2.2, (.10, .30, .62, .5), bottom=True)
    for x, z in ((703.8, 212.5), (720.6, 212.0)):
        o.s.box('flat', (x, y + 9.15, z), (4.0, .5, 11.5), math.radians(-4), C=(.60, .68, .70, .25))
    for e in eds(b['fp'], lambda e: e.d > 5):
        x, z = (e.a[0] + e.c[0]) / 2, (e.a[1] + e.c[1]) / 2
        if e.nn[0] < -.9 and e.d > 20:                                 # 西头：北角窗上一道出檐
            e.st(o, 0, 6.0, yt - 1.7, yt, .35, PST, GRANITE)
            e.st(o, 5.7, 6.1, y + 4.4, yt + .1, .35, SAL, GRANITE)
        elif e.nn[1] < -.9 and x < 676:                                # 北面：橙粉出檐和窗台带
            e.st(o, 0, e.d, yt - 1.7, yt + .1, .7, SAL, GRANITE)
            e.st(o, 0, e.d, y + 4.0, y + 5.1, .35, SAL, GRANITE)


CC = (.70, .69, .66)
LH = ((0, .11), (.11, .18), (.18, .25), (.25, .75), (.75, .82), (.82, .89), (.89, 1))


def cafe(o, b):
    """USTC1958 咖啡馆：一层，白墙长窗，浅青色波浪屋面，西头木架，南边木平台和四把白伞（三维地图、卫星图）"""
    p, y, lo = base(o, b)
    yt = y + 3.7
    b['y0'], b['ytop'] = y, yt + 1.4
    for e in eds(p):
        o._wall(e.a, e.c, lo, yt)
        fq(o, e.a, e.c, lo, yt, BLANK, 3, 3.7, .3, (.88, .89, .88), PAINT, 0, y, 0, e.nn)
        if e.nn[1] > .8:                                               # 朝南一排玻璃，白柱子
            k = max(1, round(e.d / 3.1))
            for i in range(k):
                w = e.d / k
                e.pan(o, w * i + .35, w * (i + 1) - .35, y + .45, y + 3.0, CURTAIN, (w - .7) / 2, 2.55, (.42, .52, .60), METAL, 1)
                e.st(o, w * i - .18, w * i + .18, lo, yt, .22, (.88, .89, .88), PAINT)
    x0, x1 = min(v[0] for v in p) - .9, max(v[0] for v in p) + .9
    z0, z1 = min(v[1] for v in p) - .9, max(v[1] for v in p) + 1.3
    H = lambda x: yt + .45 + .75 * math.sin((x - x0) / (x1 - x0) * math.pi * 1.5 + .3)
    n = 14
    for i in range(n):
        a, c = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        P = [(a, H(a) + .5, z0), (c, H(c) + .5, z0), (c, H(c), z1), (a, H(a), z1)]
        nn = np.cross(np.subtract(P[3], P[0]), np.subtract(P[1], P[0]))
        o.s.quad('flat', *P, n=tuple(nn / np.linalg.norm(nn)), C=(.38, .55, .57, .45))
        o.s.quad('flat', *[(q[0], q[1] - .14, q[2]) for q in P[::-1]], n=(0, -1, 0), C=(.8, .8, .78, .8))
        o.s.box('flat', ((a + c) / 2, (H(a) + H(c)) / 2 - .02, z1), (c - a + .05, .26, .1), math.atan2(0, 1), bottom=True, C=(.80, .84, .84, .5))
        o.s.quad('facade', (c, H(c) + .4, z0 + .9), (a, H(a) + .4, z0 + .9), (a, yt - .1, z0 + .9), (c, yt - .1, z0 + .9), n=(0, 0, -1), C=(.88, .89, .88), **wk(PAINT))
        o.s.quad('facade', (a, H(a) + .05, z1 - 1.3), (c, H(c) + .05, z1 - 1.3), (c, yt - .1, z1 - 1.3), (a, yt - .1, z1 - 1.3), n=(0, 0, 1), C=(.88, .89, .88), **wk(PAINT))
    for x, z in ((499.6, 78.9), (506.0, 83.8), (508.6, 85.6), (505.2, 87.4)):     # 白伞
        g = o.g.y1(x, z) + K

        def para():
            o.s.box('flat', (x, g + 1.25, z), (.06, 2.5, .06), 0, C=(.7, .7, .7, .4))
            for i in range(8):
                a, c = math.tau * i / 8, math.tau * (i + 1) / 8
                P = [(x, g + 2.75, z), (x + 1.45 * math.cos(a), g + 2.3, z + 1.45 * math.sin(a)), (x + 1.45 * math.cos(c), g + 2.3, z + 1.45 * math.sin(c))]
                for t, s in (((0, 1, 2), 1), ((0, 2, 1), -1)):
                    up = np.cross(np.subtract(P[t[2]], P[0]), np.subtract(P[t[1]], P[0]))[1]
                    o.s.add('flat', P, (0, 1 if up > 0 else -1, 0), (0, 0), [t], C=(.90, .90, .88, .8))
        o.piece('para', 'para', (x, g, z), 0, para)
        o.pole(x, g, z, .1, 2.4)


def f_lihua(b, e):
    """理化大楼：中间横向窗带，两边各一条深色玻璃楼梯缝，外侧是实墙板
    （搜狐 2020-09-23 照片 25、家长论坛照片 40 后面的高楼、校园手绘平面图）"""
    if e.d < 6:
        return [(0, e.d, BLANK, 3, CC, CONC)]
    if e.d < 35:                                                       # 山墙：中间一条玻璃缝
        m = e.d / 2
        return [(0, m - 2.2, BLANK, 3, CC, CONC), (m - 2.2, m + 2.2, CURTAIN, 1.47, (.26, .32, .36), METAL), (m + 2.2, e.d, BLANK, 3, CC, CONC)]
    q = []
    for i, (a, c) in enumerate(LH):
        a, c = a * e.d, c * e.d
        ty = CURTAIN if i in (1, 5) else RIBBON if i == 3 else BLANK
        q.append((a, c, ty, (c - a) / max(1, round((c - a) / (1.5 if ty == CURTAIN else 3.2))), (.26, .32, .36) if ty == CURTAIN else CC, METAL if ty == CURTAIN else CONC))
    return q


def x_lihua(o, b):
    y, yt = b['y0'], b['ytop']
    for e in eds(b['fp'], lambda e: e.d > 20):
        if e.d < 35:
            for a, c in ((0, e.d / 2 - 2.2), (e.d / 2 + 2.2, e.d)):
                e.st(o, a, c, y + 4.6, yt + 2.2, .55, CC, CONC)
            continue
        for i in (0, 2, 4, 6):                                         # 实墙板往外凸，冒出屋面
            a, c = LH[i][0] * e.d, LH[i][1] * e.d
            e.st(o, a, c, y + 4.6, yt + (3.4 if i in (2, 4) else 1.6), 1.1 if i in (2, 4) else .7, CC, CONC)
        a, c = .25 * e.d, .75 * e.d
        k = round((c - a) / 3.2)
        for f in range(b['n'] - 1):
            yy = y + 4.4 + f * 3.8
            e.st(o, a, c, yy - .45, yy + .85, .55, CC, CONC)
        e.st(o, a, c, yt - .7, yt + .2, .60, CC, CONC)
        for j in range(k + 1):
            u = min(max(a + (c - a) * j / k, a + .16), c - .16)
            e.st(o, u - .16, u + .16, y + 4.8, yt - .6, .42, CC, CONC)


FACE = dict(ktx=lambda b, e: [(0, e.d, BLANK, 3, (.72, .30, .18), BRICK)], offc=f_offc, expert=f_expert, env=f_env, canteen=f_canteen, lihua=f_lihua, intl=f_intl, human=f_human, badm=f_badm, phy=f_phy, teach5=f_teach5, teach2=f_teach2, act=f_act, teach1=f_teach1)
# 正门：楼心附近一点 -> (朝哪边, 门的位置, 门宽, 雨篷深, 雨篷颜色)。依据都是学校三维地图的实拍全景，方位由拍摄点坐标换算
DOORS = [((459, 390), (1, 0), (479, 396), 8.0, 1.6, (.17, .20, .25)),     # 国际学院 east_0023，2021-10-09
         ((467, 455), (1, 0), (485, 466), 6.0, 3.0, (.88, .87, .83)),     # 学生服务中心 east_0031，2021-10-09
         ((591, -152), (1, 0), (598, -139), 5.0, 3.6, (.93, .92, .90)),   # 专家楼院子里的白门廊 east_0091，2021-10-09
         ((516, 650), (0, -1), (538, 634), 6.0, 3.2, (.72, .71, .68)),    # 计算小楼 east_0030，2021-10-09
         ((495, 594), (0, -1), (516, 579), 7.0, 1.2, (.62, .58, .54)),    # 单分子科学楼 east_0027，2021-10-09
         ((432, 619), (1, 0), (458, 623.5), 9.0, 1.0, (.60, .43, .37)),     # 近代物理楼 east_0029，2021-10-09
         ((334, 547), (0, 1), (377, 556), 9.0, 2.2, (.30, .30, .31))]     # 环境与资源楼凹口里的门 east_0036，2021-10-09


def x_door(o, b):
    """给没做正门的楼补上：深色玻璃门厅、雨篷、几级台阶"""
    p = b['fp']
    cx, cz = (min(q[0] for q in p) + max(q[0] for q in p)) / 2, (min(q[1] for q in p) + max(q[1] for q in p)) / 2
    _, d, at, w, dep, C = min(DOORS, key=lambda q: math.dist(q[0], (cx, cz)))
    y = b['y0']

    def far(e):
        u = min(max(e.u(*at), 0), e.d)
        return math.dist(e.P(u, 0), at)
    e = min(eds(p, lambda e: e.nn[0] * d[0] + e.nn[1] * d[1] > .7 and e.d > w + .6), key=far)
    u = min(max(e.u(*at), w / 2 + .3), e.d - w / 2 - .3)
    a, c = u - w / 2, u + w / 2
    e.box(o, a, c, y + .02, y + 3.25, .10, DK, .02)
    n = max(3, round(w / 1.5))
    for i in range(n + 1):
        q = a + .04 + (w - .08) * i / n
        e.box(o, q - .04, q + .04, y + .02, y + 3.25, .07, (.46, .48, .50, .3), .11)
    e.box(o, a, c, y + 2.3, y + 2.38, .06, (.46, .48, .50, .3), .11)
    e.st(o, a - .5, c + .5, y + 3.3, y + 3.85, dep, C, CONC)
    if dep > 2.4:
        for s in (a, c):
            e.st(o, s - .22, s + .22, y - .6, y + 3.3, .44, C, CONC, dep - .6)
            e.solid(o, s - .22, s + .22, y - .6, y + 3.3, .44, dep - .6)
    g = o.g.y1(*e.P(u, dep + 1.0)) + K
    e.st(o, a - .5, c + .5, min(g, y) - .4, y - .01, dep, (.64, .62, .59), GRANITE)
    e.solid(o, a - .5, c + .5, min(g, y) - .4, y - .02, dep)
    k = max(0, math.ceil((y - g) / .16) - 1)
    for i in range(k):
        t = y - (y - g) * (i + 1) / (k + 1)
        e.st(o, a - .5, c + .5, g - .4, t, .34, (.64, .62, .59), GRANITE, dep + i * .34)
        e.solid(o, a - .5, c + .5, g - .4, t, .34, dep + i * .34)
    L.KEEP2.append([e.P(a - 1, 0), e.P(c + 1, 0), e.P(c + 1, dep + 3), e.P(a - 1, dep + 3)])


EXT = dict(door=x_door, offc=x_offc, expert=x_expert, canteen=x_canteen, lihua=x_lihua, intl=x_intl, human=x_human, teach5=x_teach5, teach2=x_teach2, act=x_act, teach1=x_teach1)


# ---------- 不能进的楼 ----------
ORA, GRY, BGY = (.79, .33, .20), (.60, .57, .54), (.52, .55, .60)


def otower(o, b):
    """教学行政楼、管理科研楼（照片 5、11、80）：南面橙红色深格子窗，靠东一段灰蓝色；西头橙框包一块灰板；
    北面和东西山墙灰米色小窗；底下两层玻璃，西头架空立石柱。层数照影子，和照片里数的层数大致合"""
    p, y, lo = base(o, b)
    n, fh = b['n'] - 2, 3.65
    YB = y + 8.8
    yt = YB + n * fh
    b['y0'], b['ytop'] = y, yt + 1.2
    x0, x1 = min(v[0] for v in p), max(v[0] for v in p)
    xg = x0 + (x1 - x0) * .70                                          # 橙和灰蓝的分界
    IN = 2.6
    low = max(G.inter([p], [[(v[0] + (7.0 if v[0] < x0 + 8 else 0) * 0 + IN, v[1] - IN) for v in p]]), key=lambda r: abs(G.area(r)))
    for i, e in enumerate(eds(low)):
        o._wall(e.a, e.c, lo, YB)
        south = e.nn[1] > .35 or e.nn[0] < -.6
        if e.d < 1.5 or not south:
            fq(o, e.a, e.c, lo, YB, BLANK, 3, 3, .3, GRY, TILE, 0, y, 0, e.nn)
        else:
            fq(o, e.a, e.c, lo, y, BLANK, 3, 3, .3, (.5, .49, .47), GRANITE, 0, y, 0, e.nn)
            fq(o, e.a, e.c, y, YB, CURTAIN, e.d / max(1, round(e.d / 1.5)), 4.4, .2 + i * .1, GLZ, METAL, 0, y, 2, e.nn)
    v, tr = G.triangulate(p)
    o.s.add('facade', [(a, YB, c) for a, c in v], (0, -1, 0), v, [(i, k, j) for i, j, k in tr], C=(.40, .39, .38), **wk(METAL))
    for i, e in enumerate(eds(p)):
        o._wall(e.a, e.c, YB, yt + 1.2)
        mx = (e.a[0] + e.c[0]) / 2
        if e.nn[1] > .35 and e.d > 6 and mx < x1 - 2:                   # 南面深格子
            g0 = min(e.d, max(0, e.u(xg, e.a[1] + (e.c[1] - e.a[1]) * (xg - e.a[0]) / (e.c[0] - e.a[0]))))
            m = max(1, round(e.d / 2.55))
            w = e.d / m
            fq(o, e.a, e.c, YB, yt, CURTAIN, w, fh, .2 + i * .1, (.40, .50, .58), METAL, 0, YB, n, e.nn)
            fq(o, e.a, e.c, yt, yt + 1.2, BLANK, 3, 3, .3, BGY, METAL, 0, yt, 0, e.nn)
            for j in range(m + 1):
                u = min(max(w * j, .4), e.d - .4)
                e.st(o, u - .42, u + .42, YB, yt - fh, .52, ORA if u < g0 else BGY, TILE)
                e.st(o, u - .25, u + .25, yt - fh, yt, .40, BGY, METAL)
            for a, c, C in ((0, g0, ORA), (g0, e.d, BGY)):
                if c - a > .3:
                    for f in range(n):
                        yy = YB + f * fh
                        e.st(o, a, c, yy - (.7 if not f else .45), yy + .75, .46, C, TILE)
            e.st(o, 0, e.d, yt - .5, yt + 1.2, .50, BGY, METAL)
            e.st(o, 0, e.d, y + 4.5, y + 5.6, .30, (.42, .43, .46), METAL, -.4)
        elif e.nn[0] < -.6 and mx < x0 + 6:
            if e.a[1] > -242 or e.d > 14 or b['n'] < 14:               # 西头：橙框里一块灰板
                fq(o, e.a, e.c, YB, yt + 1.2, BLANK, 3, 3, .3, ORA, TILE, 0, YB, 0, e.nn)
                if e.d > 4:
                    e.st(o, 1.5, e.d - .4, YB + 3.6, yt + 1.2, .35, GRY, TILE)
            else:
                fq(o, e.a, e.c, YB, yt + 1.2, SMALL, e.d / max(1, round(e.d / 3.2)), fh, .3, GRY, TILE, 0, YB, n, e.nn)
        else:
            k = e.d / max(1, round(e.d / 3.4))
            fq(o, e.a, e.c, YB, yt + 1.2, SMALL if e.d > 3 else BLANK, k, fh, .3 + i * .1, GRY, TILE, 0, YB, n, e.nn)
    SC = (.76, .73, .68)                                               # 架空处的石柱
    for e in eds(p, lambda e: (e.nn[1] > .35 or e.nn[0] < -.6) and e.d > 5):
        for i in range(int(e.d / 7) + 1):
            u = min(e.d - .8, .8 + i * 7)
            if e.P(u)[0] > x0 + (x1 - x0) * .45:
                continue
            g = o.g.y1(*e.P(u, -.8)) + K
            e.st(o, u - .5, u + .5, g - .3, YB, 1.0, SC, GRANITE, -1.3)
            e.solid(o, u - .5, u + .5, g, YB, 1.0, -1.3)
    occ(o, p, YB, yt)
    roof(o, p, yt)
    parapet(o, p, yt, 1.2, tint=GRY, layer=TILE)
    c = np.mean(p, 0)
    o.s.box('facade', (c[0], yt + 2.0, c[1]), (12, 4.0, 6), .02, C=GRY, **wk(TILE))


def drum(o, b):
    """管理学院（兴证楼）裙房：两层高的弧形 U 型玻璃，腰线和底边深色，顶上一圈栏杆（照片 11、12）"""
    p, y, lo = base(o, b)
    p = G.pos(G.grow(G.grow([p], -3.2, 'round'), 3.2, 'round')[0])
    yb, yt = y + 3.6, y + 14.0
    b['y0'], b['ytop'] = y, yt + 1
    q = G.grow([p], -1.6, 'round')[0]
    ring(o, q, lo, yb, CURTAIN, 1.6, 3.6, (.34, .40, .42), METAL, 1)
    v, tr = G.triangulate(p)
    o.s.add('facade', [(a, yb, c) for a, c in v], (0, -1, 0), v, [(i, k, j) for i, j, k in tr], C=(.30, .31, .32), **wk(METAL))
    ring(o, p, yb, yt, CURTAIN, .62, 5.2, (.40, .56, .52), METAL, 2)
    for a, c in ((yb - .1, yb + .35), (yb + 5.0, yb + 5.35), (yt - .3, yt + .1)):
        band(o, p, a, c, .14, (.13, .16, .17, .4))
    occ(o, p, yb, yt)
    roof(o, p, yt)
    for e in eds(G.grow([p], -.3, 'round')[0]):
        for h in (.35, .7, 1.05):
            e.box(o, 0, e.d, yt + h - .025, yt + h + .025, .05, (.75, .77, .78, .4), bottom=True)
        e.box(o, -.03, .03, yt, yt + 1.05, .06, (.75, .77, .78, .4))


def emba(o, b):
    """五教东边的科研楼（照片 9、10）：转角大玻璃，横向红褐板；一层浅灰石材。南面、东面没有照片，照北面推断"""
    p, y, lo = base(o, b)
    n, fh, h1 = b['n'], 3.9, 4.4
    yt = y + h1 + (n - 1) * fh
    b['y0'], b['ytop'] = y, yt + 1.2
    RB = (.52, .24, .18)
    for i, e in enumerate(eds(p)):
        o._wall(e.a, e.c, lo, yt + 1.2)
        fq(o, e.a, e.c, lo, y + h1, BLANK if e.d < 5 else TEACH, e.d / max(1, round(e.d / 4.2)), h1, .3, (.74, .74, .72), GRANITE, 0, y, 1, e.nn)
        fq(o, e.a, e.c, y + h1, yt + 1.2, CURTAIN, e.d / max(1, round(e.d / 1.7)), fh, .2 + i * .1, (.50, .58, .60), METAL, 0, y + h1, n - 1, e.nn)
        for f in range(n):
            yy = y + h1 + f * fh
            e.st(o, 0, e.d, yy - .5, yy + .45, .12, RB, METAL)
            e.box(o, 0, e.d, yy - .62, yy - .5, .30, (.30, .30, .31, .4), bottom=True)
    occ(o, p, y, yt)
    roof(o, p, yt)
    parapet(o, p, yt, 1.2, tint=(.5, .5, .5), layer=METAL)


def stairs(o, e, u0, u1, y1, dep, C=(.70, .66, .60)):
    """门前一跑宽台阶，两边铁栏杆；地面到 y1"""
    g = o.g.y1(*e.P((u0 + u1) / 2, dep + .3)) + K
    n = max(2, math.ceil((y1 - g) / .16))
    L0 = 1.8                                                           # 台阶上面的平台
    e.st(o, u0, u1, g - .5, y1, L0, C, GRANITE)
    e.solid(o, u0, u1, g - .5, y1 - .02, L0)
    for i in range(n):
        d0 = L0 + (dep - L0) * i / n
        q = y1 - (y1 - g) * (i + 1) / n + .001
        e.st(o, u0, u1, max(g - .5, q - .5), q, (dep - L0) / n, C, GRANITE, d0)
    Q = [(*e.P(u, d), h) for u, d, h in ((u0, 0, y1), (u1, 0, y1), (u1, L0, y1), (u0, L0, y1), (u1, dep, g - .02), (u0, dep, g - .02))]
    V = [(q[0], q[2], q[1]) for q in Q]
    for i, j, k in ((0, 1, 2), (0, 2, 3), (3, 2, 4), (3, 4, 5)):
        o.col.append(np.array([V[i], V[j], V[k]], float))
    for u in (u0 + .08, u1 - .08):
        for i in range(7):
            f = i / 6
            d = L0 + (dep - L0) * f
            h = y1 - (y1 - g) * f
            e.box(o, u - .03, u + .03, h - .1, h + .95, .06, (.34, .35, .36, .4), d - .06)
            if i < 6:
                for r in (.95, .7, .45):
                    hh = h - (y1 - g) / 12
                    e.box(o, u - .03, u + .03, hh + r - .03, hh + r + .03, (dep - L0) / 6, (.34, .35, .36, .4), d, bottom=True)
        e.solid(o, u - .05, u + .05, g, y1 + 1, dep)
    return g


def gifted(o, b):
    """少年班学院：北段五层，南段三层，东北角深蓝玻璃过厅接二教（照片 27、72，新华网 2026-09-06，卫星图）。
    正门朝西，对着天使路（学校街景全景 east_0086，2021-09-30；KeiTat 2026-12-23 指出）：十四五级长台阶，三开间高玻璃，
    浅灰石板框，横梁上红字“少年班”"""
    p, y, lo = base(o, b)
    y += 1.9
    OR, SL, BG = (.86, .40, .22), (.80, .80, .77), (.70, .77, .84)
    N = max(G.inter([p], [G.rect(638, 113.4, 655.2, 132.4)]), key=lambda q: abs(G.area(q)))
    S = max(G.inter([p], [G.rect(638, 132.4, 670, 160)]), key=lambda q: abs(G.area(q)))
    fh = 3.8
    b['y0'], b['ytop'] = y, y + 6 * fh
    for q, n in ((N, 5), (S, 3)):
        yt = y + 4.2 + (n - 1) * fh
        for i, e in enumerate(eds(q)):
            o._wall(e.a, e.c, lo, yt + 1.2)
            fq(o, e.a, e.c, lo, y, BLANK, 3, 3, .3, (.56, .55, .53), GRANITE, 0, y, 0, e.nn)
            if q is N:
                fq(o, e.a, e.c, y, yt + 1.2, SMALL if e.d > 6 and e.nn[1] > -.7 else BLANK, e.d / max(1, round(e.d / 3.0)), fh, .3 + i * .1, OR, TILE, 0, y + .4, n, e.nn)
                for f in (1, 2, 3, 4):
                    e.box(o, 0, e.d, y + 4.1 + (f - 1) * fh, y + 4.2 + (f - 1) * fh, .02, (.93, .90, .86, .8))
            else:
                m = max(1, round(e.d / 3.4))
                fq(o, e.a, e.c, y, yt + 1.2, TEACH if e.d > 4 else BLANK, e.d / m, fh, .3 + i * .1, BG, METAL, 0, y, n, e.nn)
                if e.d > 8 and abs(e.nn[0]) > .7:                      # 窗外的空调栏板
                    for f in range(n):
                        for j in range(m):
                            u = e.d * (j + .5) / m
                            if j % 2 == 0:
                                for r in range(5):
                                    e.box(o, u - 1.5, u + 1.5, y + f * fh + .12 + r * .16, y + f * fh + .2 + r * .16, .06, (.50, .58, .66, .4), .5, bottom=True)
                                e.box(o, u - 1.5, u + 1.5, y + f * fh, y + f * fh + .1, .56, (.62, .68, .74, .5), bottom=True)
        occ(o, q, y, yt)
        roof(o, q, yt)
        parapet(o, q, yt, 1.2, tint=(.80, .78, .74), layer=PAINT)
    yt = y + 4.2 + 4 * fh                                              # 接二教的玻璃过厅
    G2 = [(654.9, 113.2), (661.2, 112.8), (661.6, 118.0), (655.2, 118.4)]
    for i, e in enumerate(eds(G2)):
        o._wall(e.a, e.c, lo, yt)
        if abs(e.nn[1]) > .7:
            fq(o, e.a, e.c, lo, yt, CURTAIN, 1.55, fh, .3, (.20, .30, .42), METAL, 0, lo, 6, e.nn)
    roof(o, G2, yt)
    e = max(eds(N, lambda e: e.nn[0] < -.7), key=lambda e: e.d)        # 正门：浅灰石板，通高柱，深玻璃，挑出的檐体
    u0, u1 = .3, e.d - .2
    y2 = y + 3.9
    e.st(o, u0, u1, y - .3, y2 + 8.4, .10, SL, GRANITE)
    m = 3
    w = (u1 - u0) / m
    for j in range(m):
        a = u0 + w * j
        e.box(o, a + .35, a + w - .35, y + .05, y + 3.1, .03, DK, .10)
        e.box(o, a + .35, a + w - .35, y2 + .5, y2 + 7.4, .03, DK, .10)
        for h in (2.0, 3.6, 5.2):
            e.box(o, a + .35, a + w - .35, y2 + h, y2 + h + .06, .05, (.24, .25, .26, .4), .12)
        e.box(o, a + w / 2 - .03, a + w / 2 + .03, y2 + .5, y2 + 7.4, .05, (.24, .25, .26, .4), .12)
    for j in range(m + 1):
        u = min(max(u0 + w * j, u0 + .3), u1 - .3)
        e.st(o, u - .3, u + .3, y - .3, y2 + 7.6, .55, SL, GRANITE)
        e.solid(o, u - .3, u + .3, y, y + 4, .55)
    e.st(o, u0 - .3, u1 + .1, y2 - .55, y2 + .55, 1.5, SL, METAL)
    c = e.P(u0 + (u1 - u0) * .34, 1.53)
    sgn(o, 'snb', (c[0], y2, c[1]), e.nn, .85, mx=3.4)
    c = e.P(u0 + (u1 - u0) * .76, 1.53)
    sgn(o, 'snb_en', (c[0], y2 - .08, c[1]), e.nn, .5, mx=4.4)
    e.st(o, u0 - .3, u1 + .1, y2 + 7.5, y2 + 13.2, 1.7, (.72, .72, .69), GRANITE)
    for j in range(1, 5):
        u = u0 - .3 + (u1 - u0 + .4) * j / 5
        e.box(o, u - .02, u + .02, y2 + 7.5, y2 + 13.2, .01, (.45, .45, .44, .8), 1.70)
    for j in range(1, 4):
        e.box(o, u0 - .3, u1 + .1, y2 + 7.5 + 5.7 * j / 4 - .02, y2 + 7.5 + 5.7 * j / 4 + .02, .01, (.45, .45, .44, .8), 1.70)
    stairs(o, e, u0 + .2, u1 - .2, y - .02, 6.6)
    L.KEEP2.append([e.P(-.6, 0), e.P(e.d + .6, 0), e.P(e.d + .6, 9.0), e.P(-.6, 9.0)])
    for u in (-.5, e.d + .5):                                          # 台阶脚下两盏庭院灯
        c = e.P(u, 7.4)
        o.put('lampb', c[0], o.g.y1(*c) + K, c[1], 0, 1)


def h2o(o, b):
    """水上报告厅。西边是高半头的主厅：上段橙红陶板、竖缝，下段浅灰墙；东边一块压在湖上：
    清水混凝土上檐，下面通长深色玻璃（四大格、每格几扇平开窗），中间一道薄雨篷带小牛腿，
    底层内凹，外面一条实心栏板的水上平台，架在一排混凝土短柱上。
    依据：人民图片网 2019-10-20 临湖正面照、维基共享资源 2023-11-07 正门照（德川裕，都只看不用）、家长论坛照片 73、74（2021）、学校三维地图、2026-03-13 卫星图。
    正门朝西（KeiTat 2026-12-24 指出）：照片 74 里橙色主厅的南墙往远处收，收到一面和它垂直、朝镜头的混凝土墙，馆名、玻璃和室外楼梯都在这面墙上；
    照片 73 从它南头望过去就是湖；卫星图上浅色铺地也在西南角。东边这块比主厅往南多出约 5 米。
    层高按照片里和已知的 25 米面宽比出来，误差约半米；北面没有照片，照三维地图；南面没拍到，做成素墙"""
    p, y, lo = base(o, b)
    OR, CO, LG = (.60, .22, .12), (.80, .78, .74), (.80, .80, .78)
    FR = (.10, .11, .12, .4)
    HP = [(636.3, 68.3), (653.7, 67.7), (655.6, 67.6), (655.5, 86.4), (637.1, 87.0)]                        # 主厅
    EP = [(653.7, 67.7), (653.5, 62.2), (663.3, 61.9), (663.4, 65.1), (668.2, 64.9), (669.1, 91.6), (655.5, 91.6), (655.5, 67.6)]
    HP, EP = G.pos(HP), G.pos(EP)
    yh, ye = y + 10.9, y + 9.4                                         # 两块屋面
    b['y0'], b['ytop'] = y, yh + .7
    occ(o, [q for q in p if q[0] < 655.45 and q[1] > 62.5], y, ye)      # 玻璃的两面不挡
    for q, yt, h in ((HP, yh, .5), (EP, ye, .4)):
        roof(o, q, yt)
        parapet(o, q, yt, h, tint=CO, layer=CONC)
    for e in eds(HP):                                                  # 主厅四面：东面只有露出矮屋面的一截
        east = e.nn[0] > .8 or min(e.a[0], e.c[0]) > 653.5
        if not east:
            e_lo = y + 3.4
            fq(o, e.a, e.c, lo, e_lo, BLANK, 3, 3, .3, LG, PAINT, 0, y, 0, e.nn)
            e.box(o, 0, e.d, y - .1, y + .35, .05, (.42, .42, .41, .7))
            e.box(o, 0, e.d, e_lo - .10, e_lo + .10, .22, (.50, .50, .49, .5), bottom=True)
        else:
            e_lo = ye
            o._wall(e.a, e.c, ye - .2, yh)
        fq(o, e.P(0, .12 if not east else 0), e.P(e.d, .12 if not east else 0), e_lo, yh + .5, BLANK, 3, 3, .3, OR, TILE, 0, y, 0, e.nn)
        off = .12 if not east else 0
        n = round((yh + .5 - e_lo) / .30)
        for k in range(1, n):                                          # 陶板横缝（2023-11-07 照片），隔几米一道竖缝
            h = e_lo + (yh + .5 - e_lo) * k / n
            e.box(o, 0, e.d, h - .018, h + .018, .015, (.27, .09, .05, .9), off)
        for k in range(1, round(e.d / 3)):
            u = e.d * k / round(e.d / 3)
            e.box(o, u - .015, u + .015, e_lo + .1, yh + .5, .016, (.27, .09, .05, .9), off)
        if e.nn[1] > .8:                                               # 南面靠东头一竖条浅色大板；宽度照片没拍全，按 2.4 米推断
            f = lambda q: e.d - q if e.t[0] > 0 else q
            a_, c_ = sorted((f(2.3), f(4.7)))
            e.box(o, a_, c_, e_lo + 1.7, yh + .42, .05, (*LG, .7), off)
            for k in range(1, 4):
                h = e_lo + 1.7 + (yh - e_lo - 1.3) * k / 4
                e.box(o, a_, c_, h - .02, h + .02, .012, (.25, .26, .27, .8), off + .05)
        e.box(o, -.12, e.d + .12, yh + .42, yh + .56, .16, (.46, .47, .47, .5), .06)
        if e.nn[1] > .8:                                               # 南面西头的小门（三维地图）
            u = e.d - 2.6 if e.t[0] < 0 else 2.6
            e.box(o, u - .85, u + .85, y - .1, y + 2.35, .05, DK, .01)
            for v in (u - .87, u, u + .87):
                e.box(o, v - .04, v + .04, y - .1, y + 2.4, .09, FR, .01)
            e.box(o, u - 1.4, u + 1.4, y + 2.6, y + 2.74, 1.1, (.62, .62, .60, .6), .01, bottom=True)
        elif not east and e.nn[1] < -.8:                               # 北面几扇窄高窗，推断
            for k in range(4):
                u = e.d * (k + 1) / 5
                e.box(o, u - .45, u + .45, y + .9, y + 2.7, .05, DK, .01)
                e.box(o, u - .5, u + .5, y + .82, y + .92, .10, (.6, .6, .58, .6), .01)
    WD = [(86.75, 91.05, y + 3.12, y + 7.2), (89.55, 91.05, y - .1, y + 2.55)]     # 西面：上层通长玻璃（北头两扇是门），下层小门
    for i, e in enumerate(eds(p)):                                     # 碰撞沿轮廓，西面楼上的门口留空
        if e.nn[0] < -.8 and min(e.a[1], e.c[1]) > 86:
            o.cuts = (e.a, e.t, [(*sorted((e.u(655.5, 86.95), e.u(655.5, 88.45))), y + 3.1, y + 5.6)])
        o.wallcol(e.a, e.c, lo, yh)
        o.cuts = None
    lake = max(eds(EP, lambda e: e.nn[0] > .8), key=lambda e: e.d)
    for e in eds(EP):
        ea, ec = e.a, e.c
        if e.nn[0] < -.8 and e.d > 6:                                  # 贴着主厅的一面只有北头 4 米露在外面
            ea, ec = [(q[0], max(q[1], 86.4)) for q in (ea, ec)]
        elif max(ea[0], ec[0]) < 655.7 and abs(ea[1] - ec[1]) < .3 and max(ea[1], ec[1]) < 68:
            continue
        if e is lake:
            o.cuts = (e.a, e.t, [(*((.5, e.d - 1.3) if e.t[1] < 0 else (1.3, e.d - .5)), y + 3.45, y + 7.2)])
        elif e.nn[0] < -.8 and e.d > 6:
            o.cuts = (e.a, e.t, [(*sorted((e.u(655.5, a), e.u(655.5, c))), q0, q1) for a, c, q0, q1 in WD])
        fq(o, ea, ec, lo, ye + .4, BLANK, 3, 3, .3, CO, CONC, 0, y, 0, e.nn)
        o.cuts = None
        if e.nn[0] < -.8 and e.d > 6:
            continue
        for h in (y + 3.55, y + 6.9):
            if e is not lake and e.d > 3:
                e.box(o, 0, e.d, h - .02, h + .02, .02, (.45, .44, .42, .9))
    # ---- 临湖面
    e = lake
    a0, a1 = 1.3, e.d - .5                                             # 北头 1.3 米是实墙和小阳台
    north_u = e.d if e.t[1] < 0 else 0                                 # 北端在哪一头
    if north_u:
        a0, a1 = .5, e.d - 1.3
    y2, y3 = y + 3.1, y + 7.2                                          # 楼面、上层玻璃顶
    e.box(o, a0, a1, y + .05, y2 - .35, .04, DK, .01)                  # 底层玻璃，几块浅色窗帘
    for k in range(10):
        u = a0 + (a1 - a0) * (k + .5) / 10
        if k in (1, 3, 4, 6, 9):
            e.box(o, u - .55, u + .55, y + .1, y2 - .5, .02, (.55, .62, .62, .6), .05)
    e.box(o, a0, a1, y2 + .35, y3, .02, DK, .01, 'glass')
    for k in range(5):                                                 # 四大格的粗框
        u = a0 + (a1 - a0) * k / 4
        e.box(o, u - .09, u + .09, y2 + .3, y3 + .02, .16, FR, .02)
    for k in range(25):
        u = a0 + (a1 - a0) * k / 24
        e.box(o, u - .025, u + .025, y2 + .35, y3, .09, FR, .02)
    for h in (y2 + .35, y2 + 1.25, y2 + 2.1, y3):
        e.box(o, a0, a1, h - .035, h + .035, .10, FR, .02, bottom=True)
    for c in (3, 4, 9, 14, 19, 20):                                    # 推开的窗扇
        u = a0 + (a1 - a0) * (c + .5) / 24
        e.box(o, u - .48, u + .48, y2 + 1.28, y2 + 2.05, .05, (.50, .60, .68, .15), .22)
    e.box(o, 0, e.d, y3, ye + .45, .16, CO, 0, 'facade', True, **wk(CONC))
    for k in range(1, 6):                                              # 上檐的模板缝
        u = e.d * k / 6
        e.box(o, u - .015, u + .015, y3 + .05, ye + .4, .01, (.42, .41, .39, .9), .165)
    e.box(o, 0, e.d, y2 - .35, y2 + .30, .18, CO, 0, 'facade', True, **wk(CONC))
    e.box(o, .3, e.d - .3, y2 - .02, y2 + .06, 1.25, (.42, .43, .43, .5), .18, bottom=True)     # 薄雨篷和小牛腿
    for k in range(17):
        u = .6 + (e.d - 1.2) * k / 16
        e.box(o, u - .05, u + .05, y2 - .20, y2 - .02, .95, (.36, .37, .37, .5), .18, bottom=True)
    for k in range(5):                                                 # 底层柱子
        u = a0 + (a1 - a0) * k / 4
        e.st(o, u - .22, u + .22, y - .1, y2 - .3, .40, CO, CONC, .02)
    # 北头两层小阳台
    n0, n1 = (e.d - 1.25, e.d + .9) if north_u else (-.9, 1.25)
    for h in (y2 + .3, y2 + 2.3):
        e.st(o, n0, n1, h - .15, h + .75, .9, CO, CONC, .05)
        e.box(o, n0 + .3, n1 - .3, h + .8, h + 1.75, .03, DK, .02)
    # 水上平台：楼板、实心栏板、细扶手、一排短柱
    W, L0, L1 = 3.0, (-.8 if north_u else -3.4), (e.d + 3.4 if north_u else e.d + .8)
    e.st(o, L0, L1, y - .30, y, W, (.60, .59, .56), CONC, .02)
    e.st(o, L0, L1, y - .45, y + .95, .16, CO, CONC, W)
    for u in (L0, L1 - .16):
        e.st(o, u, u + .16, y - .45, y + .95, W, CO, CONC, .02)
    e.box(o, L0, L1, y + 1.06, y + 1.12, .05, (.70, .71, .72, .3), W + .05, bottom=True)
    for k in range(13):
        u = L0 + .1 + (L1 - L0 - .2) * k / 12
        e.box(o, u - .02, u + .02, y + .95, y + 1.08, .04, (.70, .71, .72, .3), W + .05)
    for k in range(11):
        u = L0 + .7 + (L1 - L0 - 1.4) * k / 10
        for w in (.4, W - .5):
            e.st(o, u - .17, u + .17, y - 3.2, y - .3, .34, (.48, .47, .44), CONC, w)
    e.solid(o, L0, L1, y - .45, y + 1.1, W + .2)
    h2o_west(o, b, y, WD, FR, CO, DK)
    h2o_in(o, y, WD, yh)


def h2o_west(o, b, y, WD, FR, CO, DK):
    """西面正门（照片 73、74，2021-07；维基共享资源 2023-11-07）：上层五格深框玻璃，北头两扇是门，
    一跑室外楼梯贴着橙色主厅的南墙上来；下层南头一扇双开门，门上方是校名铜牌。
    实景里下层门前要往下走几级；游戏里这块地是平的，下层门做在地面上"""
    X, TOP = 655.5, y + 3.12
    e = max(eds(b['fp'], lambda e: e.nn[0] < -.8 and min(e.a[1], e.c[1]) > 86), key=lambda e: e.d)
    U = lambda z: e.u(X, z)
    z0, z1, q0, q1 = WD[0]
    for i in range(6):                                                 # 上层竖框
        u = U(z0 + (z1 - z0) * i / 5)
        e.box(o, u - .04, u + .04, q0, q1, .12, FR, -.02)
    lo_, hi_ = sorted((U(z0), U(z1)))
    m = TOP + 2.45
    for h in (q1, m):
        e.box(o, lo_, hi_, h - .05, h + .05, .12, FR, -.02, bottom=True)
    e.box(o, lo_, hi_, m, q1, .02, DK, .02, 'glass')
    a, c = sorted((U(z0 + (z1 - z0) * .4), U(z1)))
    e.box(o, a, c, q0, m, .02, DK, .02, 'glass')
    e.box(o, a, c, q0, q0 + .08, .12, FR, -.02)
    e.box(o, a, c, q0 + 1.05, q0 + 1.10, .08, FR, -.01, bottom=True)
    for z in (86.95, 88.43):                                           # 两扇玻璃门往里开着
        o.s.box('glass', (X + .55, TOP + 1.2, z), (.9, 2.3, .03), 0)
        for h in (.05, 2.33):
            o.s.box('flat', (X + .55, TOP + h, z), (.92, .07, .05), 0, bottom=True, C=FR)
        o.s.box('flat', (X + .98, TOP + 1.2, z), (.06, 2.35, .05), 0, C=FR)
    z0, z1, q0, q1 = WD[1]                                              # 下层双开门：深框、横百叶、红拉手
    a, c = sorted((U(z0), U(z1)))
    e.box(o, a, c, q0, q1, .05, (.10, .11, .12, .3), -.10)
    for k in range(9):
        h = q0 + .35 + k * .22
        for s in (-1, 1):
            u = (a + c) / 2 + s * (c - a) / 4
            e.box(o, u - .28, u + .28, h, h + .11, .02, (.52, .54, .55, .3), -.05, bottom=True)
    for u in (a + .03, (a + c) / 2, c - .03):
        e.box(o, u - .04, u + .04, q0, q1, .10, FR, -.06)
    e.box(o, a, c, q1 - .42, q1 - .34, .10, FR, -.06, bottom=True)
    u = (a + c) / 2 - .10
    e.box(o, u - .02, u + .02, q0 + .7, q0 + 1.7, .04, (.62, .06, .05, .4), .05)
    p = e.P(U(89.7), .02)
    sgn(o, 'h2o', (p[0], y + 8.35, p[1]), e.nn, 1.45, mx=3.2)
    p = e.P(U(90.0), .03)
    sgn(o, 'h2o_off', (p[0], y + 2.86, p[1]), e.nn, .42, mx=2.1)
    # 室外楼梯：贴着主厅南墙，从铺地往东上到门口
    zs, ze, LND = 87.0, 88.8, 1.5
    zc, wd = (zs + ze) / 2, ze - zs
    n = 19
    run = .285
    g = o.g.y1(X - LND - n * run - .2, zc) + K
    rise = (TOP - g) / n
    ST = dict(C=(.62, .52, .46), **wk(GRANITE))
    o.s.box('facade', (X - LND / 2, TOP - .16, zc), (LND, .32, wd), 0, bottom=True, **ST)
    o.solid((X - LND / 2, TOP - .16, zc), (LND, .32, wd))
    for i in range(n - 1):
        x, h = X - LND - (i + .5) * run, TOP - rise * (i + 1)
        dn = max(h - .42, g - .3)
        o.s.box('facade', (x, (h + dn) / 2, zc), (run, h - dn, wd), 0, bottom=True, **ST)
    xe = X - LND - (n - 1) * run - .28
    Q = [(X - LND, TOP, zs), (X - LND, TOP, ze), (xe, g - .02, ze), (xe, g - .02, zs)]
    o.col.append(np.array([Q[0], Q[1], Q[2], Q[0], Q[2], Q[3]], float))
    RC = (.70, .71, .72, .3)
    ln = math.hypot(X - LND - xe, TOP - g)
    for z in (ze - .05,):                                              # 外侧灰白铁栏；里侧靠墙
        for i in range(8):
            f = i / 7
            x, h = X - LND - (X - LND - xe) * f, TOP - (TOP - g) * f
            o.s.box('flat', (x, h + .5, z), (.06, 1.05, .06), 0, C=RC)
            if i < 7:
                for r in range(5):
                    for s in range(3):
                        ff = (i + (s + .5) / 3) / 7
                        x, h = X - LND - (X - LND - xe) * ff, TOP - (TOP - g) * ff
                        o.s.box('flat', (x, h + .22 + r * .2, z), ((X - LND - xe) / 21 + .01, .05 if r < 4 else .07, .04), 0, bottom=True, C=RC)
        for r in range(5):
            o.s.box('flat', (X - LND / 2, TOP + .22 + r * .2, z), (LND, .05, .04), 0, bottom=True, C=RC)
        A, B_, C_, D_ = (X, TOP + 1.05, z), (X - LND, TOP + 1.05, z), (xe, g + 1.05, z), (xe, g - .3, z)
        o.col.append(np.array([A, B_, (X, g - .3, z), B_, (X, g - .3, z), D_, B_, C_, D_], float))
    for z, w in ((90.3, 1),):                                          # 下层门前一小圈矮栏杆
        for zz in (89.2, 91.4):
            for r in range(4):
                o.s.box('flat', (X - .95, o.g.y1(X - .95, zz) + K + .28 + r * .24, zz), (1.7, .04, .04), 0, bottom=True, C=RC)
            for x in (X - .15, X - .95, X - 1.75):
                o.s.box('flat', (x, o.g.y1(x, zz) + K + .5, zz), (.05, 1.05, .05), 0, C=RC)
            o.solid((X - .95, o.g.y1(X - .95, zz) + K + .5, zz), (1.7, 1.0, .06))
    o.lights.append((X - 2.0, TOP + 2.6, 88.0, 7, 1.0, 0))
    L.KEEP2.append([(X - 9.5, 86.9), (X, 86.6), (X, 92.6), (X - 9.5, 92.6)])


def h2o_in(o, y, WD, yh):
    """楼上：西门进来是临湖门厅，往里两道双扇门进报告厅。室内没有照片，布置是推断的"""
    import inner as I
    F = y + 3.1
    LB, AU = (655.75, 68.7, 667.75, 91.3), (638.2, 69.2, 655.35, 85.7)
    HL, HA = 3.95, yh - F - .7
    DR = [(71.4, 73.2), (81.4, 83.2)]
    WL, WDN = (I.PAINT, (.90, .89, .86)), (I.WOOD, (.62, .44, .28))
    ga = [(86.75, 91.05, .02, 4.1)] + [(a, c, 0, 2.4) for a, c in DR]
    R = I.room(o, *LB, F, HL, fl=(I.STONE, (.72, .70, .66), .5), wl=WL, op=dict(w=ga, e=[(LB[1] + .5, LB[3] - .5, .35, 4.1)]), amb=.30, warm=True)
    for k in range(6):
        R.lamp(LB[2] - 1.0, F + 2.0, LB[1] + 2 + k * 3.7, 5.0, I.DAY)
    R.lamp(LB[0] + 1.0, F + 2.0, 89, 4.5, I.DAY)
    o.s.box('flat', (LB[2] - .5, F + .17, (LB[1] + LB[3]) / 2), (.9, .34, LB[3] - LB[1] - 1.0), 0, C=(.66, .64, .60, .6))     # 窗下一条矮台
    o.solid((LB[2] - .5, F + .17, (LB[1] + LB[3]) / 2), (.9, .34, LB[3] - LB[1]))
    for z in (74.8, 79.8):
        o.put('bench', LB[0] + .55, F, z, math.pi / 2, 1)
        o.solid((LB[0] + .55, F + .25, z), (.6, .5, 1.6))
    for q in ((LB[2] - 1.5, LB[1] + .8), (LB[2] - 1.5, LB[3] - .7), (LB[0] + .6, 85.4)):
        o.put('plantpot', q[0], F, q[1], 0, 1)
    R.flush()
    # 报告厅：木墙裙，讲台在西头，座位朝西
    A = I.room(o, *AU, F, HA, fl=(I.CARPET, (.34, .20, .18), 0), wl=(I.PAINT, (.82, .77, .70)), cl=(I.PANEL, (.80, .79, .76)), dado=(*WDN, 2.9), op=dict(e=[(a, c, 0, 2.4) for a, c in DR]), amb=.24, warm=True)
    A.box(AU[0] + .1, F, AU[1] + .1, AU[0] + 4.0, F + .5, AU[3] - .1, *WDN)
    o.solid((AU[0] + 2.05, F + .25, (AU[1] + AU[3]) / 2), (3.9, .5, AU[3] - AU[1]))
    A.box(AU[0] + 4.0, F, 72.0, AU[0] + 4.35, F + .25, 82.9, *WDN)
    o.solid((AU[0] + 4.17, F + .12, 77.45), (.35, .25, 10.9))
    o.s.box('flat', (AU[0] + .16, F + 3.3, 77.45), (.06, 3.4, 7.4), 0, bottom=True, C=(.90, .91, .92, .7))
    o.s.box('flat', (AU[0] + .13, F + 3.3, 77.45), (.05, 3.6, 7.6), 0, bottom=True, C=(.08, .08, .09, .5))
    o.put('lectern', AU[0] + 2.6, F + .5, 72.2, math.pi / 2, 1)
    o.solid((AU[0] + 2.6, F + 1.05, 72.2), (.5, 1.1, .7))
    for i in range(8):
        x = AU[0] + 6.6 + i * 1.1
        for a, c in ((AU[1] + 1.4, 76.4), (78.5, AU[3] - 1.4)):
            m = int((c - a) / .58)
            for j in range(m):
                o.put('seat', x, F, a + (j + .5) * (c - a) / m, math.pi / 2, 1, (.50, .12, .10))
            o.solid((x, F + .4, (a + c) / 2), (.5, .8, c - a))
    A.flush()
    for r in (LB, AU):
        I.slab(o, r[0] - .2, r[1] - .1, r[2] + .2, r[3] + .1, F, .4)
        L.INDOOR.append(list(G.rect(*r)))
    for a, c, p, q in I.cells(AU[1], AU[3], F, F + HL, [(u, v, F, F + 2.4) for u, v in DR]):      # 两间之间的墙
        o.solid((655.55, (p + q) / 2, (a + c) / 2), (.3, q - p, c - a))
    for u, v in DR:
        for z0_, z1_ in ((u - .08, u), (v, v + .08)):
            o.s.box('flat', (655.55, F + 1.2, (z0_ + z1_) / 2), (.5, 2.4, .08), 0, C=(.40, .27, .17, .6))
        o.s.box('flat', (655.55, F + 2.44, (u + v) / 2), (.5, .08, v - u + .16), 0, bottom=True, C=(.40, .27, .17, .6))
        o.s.box('flat', (655.55, F + .006, (u + v) / 2), (.5, .012, v - u), 0, C=(.50, .48, .45, .6))
    o.s.box('flat', (655.6, F + .006, 87.7), (.5, .012, 1.6), 0, C=(.50, .48, .45, .6))
    for x0, z0, x1, z1 in ((LB[0], LB[1], LB[2], LB[1]), (LB[0], LB[3], LB[2], LB[3]), (LB[2], LB[1], LB[2], LB[3]), (AU[0], AU[1], AU[2], AU[1]), (AU[0], AU[3], AU[2], AU[3]), (AU[0], AU[1], AU[0], AU[3])):
        o.solid(((x0 + x1) / 2, F + 1.9, (z0 + z1) / 2), (abs(x1 - x0) + .1, 3.8, abs(z1 - z0) + .1))


def bar(o, e, u0, y0, u1, y1, w, C, off):
    """墙面上的斜杆"""
    d = math.hypot(u1 - u0, y1 - y0)
    a, b_ = (u1 - u0) / d * w / 2, (y1 - y0) / d * w / 2
    P = [(u0 - b_, y0 + a), (u1 - b_, y1 + a), (u1 + b_, y1 - a), (u0 + b_, y0 - a)]
    if u1 < u0:
        P = [P[1], P[0], P[3], P[2]]
    q = [(*e.P(u, off), y) for u, y in P]
    o.s.quad('flat', *[(x, y, z) for x, z, y in q], n=(e.nn[0], 0, e.nn[1]), C=C)


def hexnet(o, e, u0, u1, y0, y1, s=1.45, C=(.92, .93, .92, .5)):
    """白色六边形格网（照片 41、44）"""
    h, r3 = s, s * math.sqrt(3)
    j, y = 0, y0
    while y + 2 * h <= y1:
        u = u0 + (r3 / 2 if j % 2 else 0)
        while u <= u1 + .01:
            if u - r3 / 2 >= u0 - .01:
                bar(o, e, u - r3 / 2, y, u, y + h / 2, .26, C, .34)
            if u + r3 / 2 <= u1 + .01:
                bar(o, e, u, y + h / 2, u + r3 / 2, y, .26, C, .34)
            e.box(o, u - .13, u + .13, y + h / 2, y + h * 1.5, .02, C, .33)
            u += r3
        y += h * 1.5
        j += 1


def physroof(o, p, y):
    """屋顶（Esri 2026-03-13 卫星图）：南北两条白色长板，中间一道缝，缝两头是百叶，中段是露天的设备坑；
    南板上两道长天窗。板厚和设备高矮是推断"""
    e = max(eds(p, lambda e: e.nn[1] > .8), key=lambda e: e.d)
    a, c = (e.a, e.c) if e.a[0] < e.c[0] else (e.c, e.a)
    d = math.dist(a, c)
    t = ((c[0] - a[0]) / d, (c[1] - a[1]) / d)
    us = [(q[0] - a[0]) * t[0] + (q[1] - a[1]) * t[1] for q in p]             # 南墙可能分成几段，按整栋的两头算
    a = (a[0] + t[0] * min(us), a[1] + t[1] * min(us))
    d = max(us) - min(us)
    w = max((q[0] - a[0]) * t[1] - (q[1] - a[1]) * t[0] for q in p)
    yaw = math.atan2(t[1], t[0])

    def bx(u0, u1, v0, v1, h0, h1, C):                               # u 从西往东，v 从南往北，都是 0-1
        u, v = (u0 + u1) / 2 * d, (v0 + v1) / 2 * w
        o.s.box('facade', (a[0] + t[0] * u + t[1] * v, y + (h0 + h1) / 2, a[1] + t[1] * u - t[0] * v), ((u1 - u0) * d, h1 - h0, (v1 - v0) * w), yaw, C=C, **wk(METAL))

    W, G1 = (.90, .90, .88), (.50, .52, .53)
    bx(.004, .996, .01, .38, 1.4, 2.2, W)                            # 南板
    for v in (.17, .25):
        bx(.05, .70, v, v + .035, 2.2, 2.45, (.45, .52, .56))
    bx(.004, .28, .52, .99, 1.4, 2.2, W)                             # 北板，中间让出设备坑
    bx(.80, .996, .52, .99, 1.4, 2.2, W)
    bx(.28, .80, .87, .99, 1.4, 2.2, W)
    for u0, u1 in ((.01, .28), (.80, .99)):                          # 百叶
        m = int((u1 - u0) * d / 1.5)
        for i in range(m):
            u = u0 + (u1 - u0) * (i + .5) / m
            bx(u - .003, u + .003, .38, .52, 1.7, 2.1, W)
    for i in range(6):                                               # 机组
        u = .31 + i * .08
        bx(u, u + .055, .60, .80, .1, 1.7, G1)


def phys(o, b):
    """物质科学教研楼（照片 37、41、44、47）：灰褐色石材，一道道竖长窗；朝西的山墙有白色六边形格网，
    A 楼整面，B、C 楼只在南边一条；底层玻璃，二层一道蓝玻璃横带"""
    p, y, lo = base(o, b)
    n, fh = b['n'], 4.0
    yt = y + 5.0 + (n - 1) * fh
    b['y0'], b['ytop'] = y, yt + 1.6
    TA = (.60, .56, .52) if n > 10 else (.46, .45, .45)
    for i, e in enumerate(eds(p)):
        o._wall(e.a, e.c, lo, yt + 1.6)
        fq(o, e.a, e.c, lo, y, BLANK, 3, 3, .3, (.5, .49, .47), GRANITE, 0, y, 0, e.nn)
        if e.d < 9:
            fq(o, e.a, e.c, y, yt + 1.6, BLANK, 3, 3, .3, TA, TILE, 0, y, 0, e.nn)
            continue
        west = e.nn[0] < -.8
        net = (0, e.d) if west and n < 10 else (e.d * .68, e.d - .4) if west else (.4, e.d * .2) if e.nn[1] > .8 and n > 10 else None    # 南立面西角那条见搜狐 2020-09-23 照片 19
        k = max(1, round(e.d / 2.8))
        w = e.d / k
        fq(o, e.a, e.c, y, y + 5.0, CURTAIN, w / 2, 5.0, .2 + i * .1, (.44, .52, .58), METAL, 0, y, 1, e.nn)
        for j in range(k + 1):
            if j % 2 == 0:
                u = min(max(w * j, .5), e.d - .5)
                e.st(o, u - .5, u + .5, y - .3, y + 5.0, .20, TA, TILE)
        fq(o, e.a, e.c, y + 5.0, y + 6.6, CURTAIN, w / 2, 1.6, .5, (.26, .44, .64), METAL, 0, y + 5, 1, e.nn)
        fq(o, e.a, e.c, y + 6.6, yt + 1.6, BLANK, 3, 3, .3, TA, TILE, 0, y, 0, e.nn)
        y1 = y + 9.0
        for j in range(k):                                             # 竖长窗，两层一组
            u = w * (j + .5)
            if net and net[0] - .6 < u < net[1] + .6:
                continue
            f = y1
            while f + 2 * fh - 1.0 <= yt - .4:
                e.pan(o, u - .55, u + .55, f, f + 2 * fh - 1.0, CURTAIN, 1.1, fh - .5, (.34, .42, .50), METAL, 2, .1 * j)
                e.st(o, u - .72, u - .55, f - .1, f + 2 * fh - .9, .24, TA, TILE)
                e.st(o, u + .55, u + .72, f - .1, f + 2 * fh - .9, .24, TA, TILE)
                f += 2 * fh
        if net:
            e.pan(o, *net, y + 6.6, yt + 1.0, CURTAIN, (net[1] - net[0]) / max(1, round((net[1] - net[0]) / 2)), fh, (.30, .40, .50), METAL, n - 1, .5)
            hexnet(o, e, net[0] + .1, net[1] - .1, y + 6.7, yt + 1.0)
        e.st(o, 0, e.d, yt + 1.2, yt + 1.6, .25, TA, TILE)
    if n < 10:                                                       # A 座南门（全景 east_0054，2021-09-30）
        from m19 import physdoor
        e = max(eds(p, lambda e: e.nn[1] > .8), key=lambda e: e.d)
        physdoor(o, e, e.u(646, 515), y)
    occ(o, p, y, yt)
    roof(o, p, yt)
    parapet(o, p, yt, 1.6, tint=TA, layer=TILE)
    physroof(o, p, yt)


def portal(o, b):
    """B、C 楼之间的门厅（照片 41、43、44）：四层，浅灰面，朝西一个橙色大框套住整面玻璃，下面两根圆柱"""
    from hero import column
    p, y, lo = base(o, b)
    n, fh = 4, 4.2
    yt = y + n * fh
    b['y0'], b['ytop'] = y, yt + 1
    OR = (.80, .33, .16)
    for i, e in enumerate(eds(p)):
        o._wall(e.a, e.c, lo, yt + 1)
        fq(o, e.a, e.c, lo, yt + 1, STN if e.d > 5 else BLANK, e.d / max(1, round(e.d / 2.8)), fh, .3, (.74, .72, .69), TILE, 0, y, n, e.nn)
    e = max(eds(p, lambda e: e.nn[0] < -.7), key=lambda e: e.d)
    u0, u1 = e.d * .12, e.d * .88
    e.pan(o, u0, u1, y, yt - .2, CURTAIN, (u1 - u0) / round((u1 - u0) / 1.8), fh, (.40, .52, .62), METAL, n, .4, .05)
    y0 = y + 5.4
    for a, c, h0, h1 in ((u0 - .8, u0 + .6, y0, yt + .4), (u1 - .6, u1 + .8, y0, yt + .4), (u0 - .8, u1 + .8, yt - 1.0, yt + .4), (u0 - .8, u1 + .8, y0 - .9, y0 + .5)):
        e.st(o, a, c, h0, h1, 1.5, OR, METAL)
    for f in (.3, .7):
        c = e.P(u0 + (u1 - u0) * f, 1.0)
        g = o.g.y1(*c) + K
        o.s.box('facade', (c[0], (g + y0 - .9) / 2, c[1]), (.8, y0 - .9 - g, .8), .78, C=(.62, .58, .54), **wk(GRANITE))
        o.s.box('facade', (c[0], (g + y0 - .9) / 2, c[1]), (.8, y0 - .9 - g, .8), 0, C=(.62, .58, .54), **wk(GRANITE))
        o.solid((c[0], g + 2, c[1]), (.8, 4, .8))
    occ(o, p, y, yt)
    roof(o, p, yt)
    parapet(o, p, yt, 1, tint=(.74, .72, .69), layer=TILE)


def hall(o, b):
    """礼堂（照片 49）：浅米色石板，褐色勒脚，一侧三开间两层高的玻璃，中间两根壁柱，上面一圈挑檐。停车场和两排车在东边（卫星图），所以门朝东"""
    p, y, lo = base(o, b)
    yt = y + 13.5
    b['y0'], b['ytop'] = y, yt + 1
    CR = (.80, .75, .68)
    for e in eds(p):
        o._wall(e.a, e.c, lo, yt + 1)
        fq(o, e.a, e.c, lo, y + 1.0, BLANK, 3, 3, .3, (.60, .29, .20), GRANITE, 0, y, 0, e.nn)
        fq(o, e.a, e.c, y + 1.0, yt + 1, BLANK, 3, 3, .3, CR, GRANITE, 0, y, 0, e.nn)
    band(o, p, yt - .5, yt + 1.1, 2.0, (.60, .55, .49, .7))               # 挑檐很深，勒脚和中柱是红石（学校街景全景 2020-12-19）
    band(o, p, yt - 1.0, yt - .8, .15, (.62, .56, .50, .7))
    e = max(eds(p, lambda e: e.nn[0] > .8), key=lambda e: e.d)
    m = e.d / 2
    w = 24
    e.pan(o, m - w / 2, m + w / 2, y + .1, y + 9.6, CURTAIN, 2.0, 3.2, (.44, .56, .60), METAL, 3, .3)
    e.st(o, m - w / 2, m + w / 2, y + 6.2, y + 6.8, .20, (.40, .36, .33), METAL)
    for u in (-w / 2, -w / 6, w / 6, w / 2):
        e.st(o, m + u - .55, m + u + .55, y - .2, y + 10.0, .55, CR if abs(u) > w / 4 else (.60, .29, .20), GRANITE)
        e.solid(o, m + u - .55, m + u + .55, y, y + 5, .55)
    g = o.g.y1(*e.P(m, 4.2)) + K
    if y - g > .1:
        for i in range(2):
            e.st(o, m - w / 2 - 1, m + w / 2 + 1, g - .4, y - .02 - i * (y - g) / 2, 1.8, (.70, .67, .62), GRANITE, i * 1.8)
        e.solid(o, m - w / 2 - 1, m + w / 2 + 1, g - .4, y - .04, 1.8)
    occ(o, p, y, yt)
    roof(o, p, yt)


CUST = dict(cafe=cafe, phys=phys, portal=portal, hall=hall, otower=otower, drum=drum, emba=emba, gifted2=gifted, h2o=h2o)
