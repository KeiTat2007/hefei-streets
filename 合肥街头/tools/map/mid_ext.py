"""中校区各楼按实拍重做外观。

依据：学校三维地图里的街景全景（map.ustc.edu.cn/qj/mid_001、002、009、0017，拍摄于 2021-05 到 2021-10，下面写“全景 N”），
同一网站的三维地图（2026-12-23 查看，出图日期不明），2026-03-13 卫星图。照片只看不用，不进游戏。
全景没拍到的面（北面、宿舍之间）照同一栋楼和三维地图推断。"""
import math
import random
import numpy as np
import geo as G
import layout as L
from build import fq, roof, parapet, BLANK, WIN, SMALL, TEACH, CURTAIN, RIBBON, DORM, STAIR, STONE as STN, TILE, BRICK, GRANITE, CONC, PAINT, METAL
from builds import edges, band, occ, base, sgn, wk
from east_ext import Ed, eds, glassbox

K = L.KERB
CRM = (1.12, .87, .52)                             # 宿舍底座、裙楼的米黄（贴图层的乘色）
CF = (.78, .61, .36)                               # 同一颜色，纯色构件用
ORB = (.60, .20, .085)                             # 理化中心、医学楼的橙红砖
CR2 = (1.14, .88, .58)
GRY = (.33, .34, .35, .6)
BLU = (.16, .26, .40)
SILV = (.56, .60, .65)


def shut(b, e, u0, u1, y=1.0):
    """这一段底层是不是室内部分自己砌的墙（门窗都在那里）"""
    for sd, at, p, q, *_ in b.get('cut', []):
        if abs({'n': -e.nn[1], 's': e.nn[1], 'w': -e.nn[0], 'e': e.nn[0]}[sd]) > .9 and abs((e.a[1] if sd in 'ns' else e.a[0]) - at) < .4:
            v = [e.u(x, e.a[1]) if sd in 'ns' else e.u(e.a[0], x) for x in (p, q)]
            if min(v) < u1 and max(v) > u0:
                return True
    return False


def split(d, w):
    n = max(1, round(d / w))
    return n, d / n


def _segs(e, ty, w, tint, layer, end=(ORB, GRANITE), m=1.2):
    """长边排窗，短边一面实墙中间一列小窗"""
    if e.d < 3:
        return [(0, e.d, BLANK, 3, *end)]
    if e.d < 17:
        a = e.d / 2 - 1.2
        return [(0, a, BLANK, 3, *end), (a, a + 2.4, SMALL, 2.4, *end), (a + 2.4, e.d, BLANK, 3, *end)]
    n, bw = split(e.d - 2 * m, w)
    return [(0, m, BLANK, 3, *end), (m, e.d - m, ty, bw, tint, layer), (e.d - m, e.d, BLANK, 3, *end)]


# ---------- 理化科学实验中心（全景 9） ----------
def f_lab(b, e):
    return _segs(e, WIN, 2.45, CR2, PAINT)


def _grid(o, b, w, pil, lou, m=1.2, box=1.0):
    """窗格外面的竖条和窗下的百叶空调罩"""
    fh, y1 = b.get('fh', 3.8), b['y0'] + 4.4
    fl = round((b['ytop'] - 1.2 - y1) / fh)
    for e in eds(G.pos(b['p'])):
        if e.d < 17:
            continue
        n, bw = split(e.d - 2 * m, w)
        g = not shut(b, e, 0, e.d)
        for i in range(n + 1):
            u = m + i * bw
            e.box(o, u - pil[0] / 2, u + pil[0] / 2, b['y0'] if g else y1, b['ytop'] - .5, pil[1], pil[2])
        if e.nn[1] < -.5:
            continue
        for i in range(n):
            for f in range(fl):
                if lou and (box >= 1 or random.Random(i * 31 + f * 7 + int(e.d)).random() < box):
                    y = y1 + f * fh - .22
                    u = m + (i + .5) * bw
                    h = bw * .38
                    e.box(o, u - h, u + h, y, y + .82, .46, lou, bottom=True)
                    for q in range(3):
                        e.box(o, u - h, u + h, y + .16 + q * .24, y + .21 + q * .24, .02, tuple(c * .55 for c in lou[:3]) + (.8,), .46)


def x_lab(o, b):
    _grid(o, b, 2.45, (.42, .24, (.44, .33, .37, .7)), (.62, .52, .39, .8))
    y, yt = b['y0'], b['ytop']
    band(o, G.pos(b['p']), yt - .45, yt + .05, .22, (.46, .10, .055, .7))
    if b['name'] != '理化科学实验中心':
        return
    q = G.pos(b['p'])
    e = max(eds(q, lambda e: e.nn[1] > .8), key=lambda e: e.d)      # 南面靠西：白框大玻璃，下面是室内部分的墙，从二层起
    u0 = e.u(-212.6, 0)
    u1 = u0 + 13.5
    WT = (.76, .78, .80, .4)
    e.box(o, u0, u1, y + 4.4, yt - 3.6, .9, WT, bottom=True)
    e.pan(o, u0 + 2.3, u1 - 2.3, y + 4.5, yt - 5.6, CURTAIN, 1.5, 3.8, (.30, .42, .52), METAL, 9, off=.95)
    for i in range(5):
        e.box(o, u0 + 2.2, u1 - 2.2, y + 4.5 + i * 3.4, y + 4.62 + i * 3.4, .10, WT, .95)
    for u in (u0, u1 - .5):
        e.box(o, u, u + .5, y, y + 4.4, .9, WT)
        e.solid(o, u, u + .5, y, y + 4, .9)


def louver(o, b):
    """东头的银灰百叶塔（全景 9、三维地图、卫星图）。底层架空，楼门从塔底下进"""
    p, y, lo = base(o, b)
    yt = y + 24.5
    b['y0'], b['ytop'] = y, yt
    y1 = y + 4.3
    for e in eds(p):
        fq(o, e.a, e.c, y1, yt, BLANK, 3, 3, .3, SILV, METAL, 0, y1, 0, e.nn)
        o._wall(e.a, e.c, y1, yt)
        for i in range(int((yt - y1) / .62)):
            e.box(o, 0, e.d, y1 + .1 + i * .62, y1 + .34 + i * .62, .09, (.66, .70, .74, .35), bottom=True)
        if abs(e.nn[1]) > .9:                                         # 南北两面落地，东面留一个大门洞
            parts = [(0, e.d)]
        elif e.nn[0] > .9:
            q = sorted(e.u(e.a[0], z) for z in (-21.4, -16.4))
            parts = [(0, q[0]), (q[1], e.d)]
        else:
            continue
        for u0, u1 in parts:
            if u1 - u0 > .3:
                e.st(o, u0, u1, lo, y1 + .1, .30, SILV, METAL, -.30, bottom=False)
                e.solid(o, u0, u1, lo, y1, .30, -.30)
                for i in range(6):
                    e.box(o, u0, u1, y + .1 + i * .7, y + .34 + i * .7, .09, (.66, .70, .74, .35), bottom=True)
    v, t = G.triangulate(p)
    o.s.add('facade', [(x, y1, z) for x, z in v], (0, -1, 0), v, [q[::-1] for q in np.asarray(t).reshape(-1, 3).tolist()], C=(.5, .52, .55), **wk(METAL))
    roof(o, p, yt - 2.6)
    for e in eds(p):                                                 # 顶上空框的里侧
        fq(o, e.P(e.d, -.02), e.P(0, -.02), yt - 2.6, yt, BLANK, 3, 3, .3, SILV, METAL, 0, 0, 0, (-e.nn[0], -e.nn[1]))
    c = np.mean(p, 0)
    o.lights.append((c[0], y1 - .5, c[1], 10, 1.2, 0))


def fanhall(o, b):
    """理化中心前面的扇形矮厅：橙红墙，弧边（卫星图、全景 9）"""
    p, y, lo = base(o, b)
    yt = y + 6.0
    b['y0'], b['ytop'] = y, yt
    for e in eds(p):
        fq(o, e.a, e.c, lo, yt + .7, BLANK, 3, 3, .3, (.62, .15, .07), GRANITE, 0, y, 0, e.nn)
        o._wall(e.a, e.c, lo, yt + .7)
        if e.nn[1] > .3 and e.d > 12:
            for i in range(9):
                u = e.d * (i + .5) / 9
                e.box(o, u - .32, u + .32, y + .9, y + 4.4, .03, (.05, .065, .08, .15), .01)
    occ(o, p, lo, yt)
    roof(o, p, yt)
    parapet(o, p, yt, .7, tint=(.62, .15, .07), layer=GRANITE)


# ---------- 医学楼 ----------
def f_med(b, e):
    if e.nn[0] > .9:                                                  # 东头是百叶塔
        return [(0, e.d, BLANK, 3, SILV, METAL)]
    if e.d < 17:
        return _segs(e, WIN, 3, ORB, GRANITE)
    ta = min(e.d, e.u(-121, 0)) if e.nn[1] > 0 and b['n'] > 4 else e.d if e.nn[1] > 0 else 0
    q = [(0, ta, WIN, ta / max(1, round(ta / 3.6)), ORB, GRANITE), (ta, e.d, BLANK, 3, SILV, METAL)]
    if e.nn[1] < 0:
        tb = e.u(-121, 0)
        q = [(0, tb, BLANK, 3, SILV, METAL), (tb, e.d, WIN, (e.d - tb) / round((e.d - tb) / 3.6), ORB, GRANITE)]
    return [s for s in q if s[1] - s[0] > .2]


def x_med(o, b):
    y, yt = b['y0'], b['ytop']
    CC = (.76, .69, .58, .8)
    fh = b.get('fh', 3.8)
    for e in eds(G.pos(b['p'])):
        if e.d < 17 or b['n'] <= 4 and abs(e.nn[0]) > .3 and abs(e.nn[1]) > .3:      # 斜面是玻璃门厅，没有窗套
            continue
        for s in f_med(b, e):
            if s[2] == BLANK:
                for i in range(int((yt - y - 4.4) / .7)):
                    e.box(o, s[0], s[1], y + 4.6 + i * .7, y + 4.84 + i * .7, .1, (.66, .70, .74, .35), bottom=True)
                continue
            n = round((s[1] - s[0]) / s[3])
            for i in range(n):                                       # 米色窗套和窗下罩
                u = s[0] + (i + .5) * s[3]
                for f in range(b['n'] - 1):
                    yy = y + 4.4 + f * fh
                    if e.nn[1] > 0 and yy < y + 8.5 and b['n'] > 4:
                        continue
                    for a in (-1.08, .90):
                        e.box(o, u + a, u + a + .18, yy + .3, yy + 2.6, .14, CC)
                    e.box(o, u - .8, u + .8, yy + .02, yy + .8, .42, CC, bottom=True)
    if b['n'] > 4:
        return
    e = max(eds(G.pos(b['p']), lambda e: abs(e.nn[0]) > .3 and abs(e.nn[1]) > .3), key=lambda e: e.d)      # 斜面：玻璃门厅和台阶
    e.pan(o, 1.5, e.d - 1.5, y, y + 6.6, CURTAIN, 1.6, 3.3, (.10, .14, .18), METAL, 2)
    from m19 import x_medstep
    x_medstep(o, b)


# ---------- 应用化学楼（全景 17） ----------
def f_chem(b, e):
    return _segs(e, WIN, 2.9, (1.12, .92, .64), PAINT, ((.62, .22, .10), GRANITE))


def x_chem(o, b):
    _grid(o, b, 2.9, (.12, .08, (.55, .14, .08, .7)), (.70, .62, .50, .8), box=.55)
    band(o, G.pos(b['p']), b['ytop'] - .3, b['ytop'] + .06, .16, (.62, .24, .16, .7))
    yt = b['ytop']
    for e in eds(G.pos(b['p'])):
        if e.d > 17 and e.nn[1] > .8:
            for f in range(b['n'] - 1):
                e.box(o, 0, e.d, b['y0'] + 4.36 + f * 3.8, b['y0'] + 4.46 + f * 3.8, .12, (.80, .72, .58, .8), bottom=True)
            if e.a[1] > 15:                                            # 西南角红色圆弧楼梯间
                c = e.P(1.3, -1.0)
                for i in range(10):
                    a, d = math.pi * i / 9, math.pi * (i + 1) / 9
                    p = [(c[0] - 1.9 * math.cos(q), c[1] + 1.9 * math.sin(q)) for q in (a, d)]
                    nn = (-math.cos((a + d) / 2), math.sin((a + d) / 2))
                    fq(o, p[0], p[1], b['y0'] - 1, yt + .5, BLANK, 3, 3, .3, (.62, .20, .09), GRANITE, 0, 0, 0, nn)
                o.post.append((c[0], b['y0'] - 1, c[1], 1.9, 6))
                v = [(c[0] + 1.9 * math.cos(math.tau * i / 14), c[1] + 1.9 * math.sin(math.tau * i / 14)) for i in range(14)]
                roof(o, G.pos(v), yt + .5)


# ---------- 本科生院一栋（全景 1、2）：红色面砖横带、米色窗间带、东北角和西北角红色楼梯间 ----------
RD, CB = (.40, .055, .04), (.72, .56, .33)


def f_bsy(b, e):
    if e.nn[1] < -.8 and e.d > 20:
        m = 6.4
        n, w = split(e.d - 2 * m, 3.3)
        return [(0, m, BLANK, 3, RD, TILE), (m, e.d - m, TEACH, w, RD, TILE), (e.d - m, e.d, BLANK, 3, RD, TILE)]
    if e.d < 6:
        return [(0, e.d, BLANK, 3, RD, TILE)]
    if e.nn[0] > .8:
        return [(0, e.d, BLANK, 3, (.66, .28, .10), PAINT)]
    n, w = split(e.d, 3.3)
    return [(0, e.d, WIN, w, (1.10, .92, .60), PAINT)]


def x_bsy(o, b):
    y, yt = b['y0'], b['ytop']
    for e in eds(G.pos(b['p'])):
        if not (e.nn[1] < -.8 and e.d > 20):
            continue
        for f in range(b['n'] - 1):
            yy = y + 4.4 + f * 3.8
            e.box(o, 5.6, e.d - 5.6, yy + .55, yy + .90, .10, (*CB, .8))
            e.box(o, 5.6, e.d - 5.6, yy + 3.2, yy + 3.45, .10, (*CB, .8))
        n, w = split(e.d - 12.8, 3.3)
        for i in range(n + 1):                                       # 窗间深色百叶
            e.box(o, 6.4 + i * w - .42, 6.4 + i * w + .42, y + 4.9, yt - 1.3, .05, (.16, .13, .12, .6))
        for u0, u1 in ((.6, 5.4), (e.d - 5.4, e.d - .6)):
            for f in range(b['n'] - 1):
                yy = y + 4.4 + f * 3.8
                e.pan(o, u0, u1, yy + .9, yy + 3.2, CURTAIN, 1.2, 2.3, BLU, METAL, 1, off=.04)
                e.box(o, u0 - .3, u1 + .3, yy + .4, yy + .88, .12, (*CB, .8))
        for u0, u1, h in ((0, 5.4, 2.4), (e.d - 5.4, e.d, 2.4)):         # 两头高出屋面的楼梯间
            c = e.P((u0 + u1) / 2, -2.8)
            o.s.box('facade', (c[0], yt + h / 2 - .2, c[1]), (u1 - u0, h + .4, 5.6), e.yaw, C=RD, **wk(TILE))


# ---------- 裙楼、创新实践基地：米黄框架，中间整片玻璃 ----------
def f_annex(b, e):
    if e.d < 9:
        return [(0, e.d, BLANK, 3, CRM, PAINT)]
    m = 2.4
    return [(0, m, BLANK, 3, CRM, PAINT), (m, e.d - m, CURTAIN, (e.d - 2 * m) / round((e.d - 2 * m) / 1.6), (.20, .30, .36), METAL), (e.d - m, e.d, BLANK, 3, CRM, PAINT)]


def x_annex(o, b):
    y, yt = b['y0'], b['ytop']
    h1 = 4.4 if b['st'] == 'teach' else 3.8
    for e in eds(G.pos(b['p'])):
        if e.d < 9:
            continue
        n, w = split(e.d - 4.8, 4.2)
        for i in range(n + 1):
            u = 2.4 + i * w
            e.st(o, u - .26, u + .26, y + h1, yt, .34, CRM, PAINT)
        e.st(o, 0, e.d, yt - 1.5, yt + .1, .42, CRM, PAINT)
        e.st(o, 0, e.d, y + h1 - .3, y + h1 + .3, .38, CRM, PAINT)


# ---------- 宿舍 ----------
def dorm_seq(b, e_d, nn):
    """山墙：西头两块实墙夹一条玻璃缝，东头一列窗（全景 9、2）"""
    if nn[0] < -.9:
        return [(BLANK, e_d, 1)]
    return [(BLANK, e_d - 7.4, 1), (BLANK, 7.4, 1)]


def dorm_ext(o, b):
    q = np.array(b['p'])
    x0, x1, z1 = q[:, 0].min(), q[:, 0].max(), q[:, 1].max()
    z0 = q[:, 1].min()
    zn = -11.9 if b['no'] == '1' else z0
    y2, top, fh = b['y0'] + 4.6, b['ytop'], 3.4
    nf = b['n'] - 1
    pts = {'w': Ed((x0, zn), (x0, z1), (0, 1), (-1, 0), z1 - zn), 'e': Ed((x1, z1), (x1, zn), (0, -1), (1, 0), z1 - zn), 's': Ed((x0, z1), (x1, z1), (1, 0), (0, 1), x1 - x0)}
    # 西山墙：高出屋面的一道墙，中间通高玻璃，北边一条深缝带小窗
    w = pts['w']
    u = 8.2
    w.st(o, u, u + 6.2, b['y0'] - .6, top + 3.4, .55, b['c'], BRICK)
    w.solid(o, u, u + 6.2, b['y0'] - .6, top, .55)
    w.pan(o, u + 1.0, u + 2.3, b['y0'] + .4, top + 1.0, CURTAIN, .65, 1.7, (.18, .26, .34), METAL, 30, off=.58)
    for i in range(nf):
        w.box(o, u - .75, u - .05, y2 + i * fh + .9, y2 + i * fh + 2.3, .03, (.10, .15, .22, .2), .01)
        w.box(o, u - .75, u - .05, y2 + i * fh - .1, y2 + i * fh + .9, .03, (.30, .10, .06, .8), .01)
    # 东南角的转角窗：米黄和灰的窗间墙一层隔一层
    for e, a, c in ((pts['s'], x1 - x0 - 3.6, x1 - x0 + .22), (pts['e'], -.22, 5.0)):
        for i in range(nf):
            yy = y2 + i * fh
            e.box(o, a, c, yy + .02, yy + .96, .22, (*CF, .8) if i % 2 == 0 else (.40, .41, .43, .7), bottom=True)
            e.pan(o, a, c, yy + .96, yy + 3.05, CURTAIN, 1.2, 2.1, (.14, .30, .52), METAL, 1, off=.18)
            e.box(o, a, c, yy + 3.05, yy + 3.42, .22, (.40, .41, .43, .7), bottom=True)
            e.box(o, a, c, yy + 1.5, yy + 1.56, .24, (.10, .14, .22, .4))
    # 西南角一开间灰墙
    s = pts['s']
    for i in range(nf):
        yy = y2 + i * fh
        s.box(o, -.05, 2.9, yy, yy + .9, .16, GRY, bottom=True)
        s.pan(o, 0, 2.9, yy + .9, yy + 2.8, CURTAIN, 1.45, 1.9, (.14, .24, .38), METAL, 1, off=.05)
        s.box(o, -.05, 2.9, yy + 2.8, yy + 3.4, .16, GRY, bottom=True)
        for a in (-.05, 2.6):
            s.box(o, a, a + .3, yy, yy + 3.4, .16, GRY)
    # 二层米黄底座：灰色立柱通到地面
    n = max(6, round((x1 - x0) / 7.2))
    for i in range(1, n):
        u = (x1 - x0) * i / n
        s.box(o, u - .30, u + .30, b['y0'], y2 + 3.35, .30, GRY)
    band(o, [(x0, zn), (x0, z1), (x1, z1), (x1, zn)], y2 + 3.28, y2 + 3.50, .14, GRY)
    if b['no'] in '24':                                                # 仲英书院（三维地图：2 号楼东头竖排金字）
        e = pts['e']
        p = e.P(e.d - 3.6, .05)
        sgn(o, 'zy_v', (p[0], top - 7.4, p[1]), (1, 0), 7.0)


def yard(o):
    """2、4 号楼之间院子北头的米黄花架（三维地图、卫星图 (-6..10,-50..-45)）"""
    x0, x1, z0, z1 = -5.9, 11.7, -50.0, -45.2
    y = max(o.g.y1(x, z) for x in (x0, x1) for z in (z0, z1)) + K
    C = (*CF, .8)
    for x in (x0, x0 + 5.6, x1 - 5.6, x1):
        for z in (z0 + .3, z1):
            o.s.box('flat', (x, y + 1.7, z), (.38, 4.0, .38), 0, C=C)
            o.post.append((x, y, z, .24, 3.6))
    for z in (z0 + .3, z1):
        o.s.box('flat', ((x0 + x1) / 2, y + 3.85, z), (x1 - x0 + .6, .5, .34), 0, bottom=True, C=C)
    for i in range(12):
        x = x0 + (x1 - x0) * i / 11
        o.s.box('flat', (x, y + 4.02, (z0 + z1) / 2), (.14, .22, z1 - z0 + .4), 0, bottom=True, C=C)


FACE = dict(lab=f_lab, med=f_med, chem=f_chem, bsy=f_bsy, annex=f_annex)
def x_frame(o, b):
    """屋顶一圈白框架，分格，中间一块凹下去（2026-03-13 卫星图）；墙上通高的竖棱。框架高矮是推断"""
    p, y, yt = G.pos(b['p']), b['y0'], b['ytop']
    W = (.88, .89, .89, .5)
    x0, z0, x1, z1 = min(q[0] for q in p), min(q[1] for q in p), max(q[0] for q in p), max(q[1] for q in p)
    for e in eds(p):
        n = round(e.d / 3.6)
        for i in range(n + 1):
            u = min(max(e.d * i / n, .25), e.d - .25)
            e.box(o, u - .25, u + .25, y + 5, yt + 3.4, .45, W)
        for h in (yt + 1.6, yt + 3.2):
            e.box(o, 0, e.d, h, h + .4, .5, W, bottom=True)
    for d in (4.5, 11.0):                                            # 里面两圈，和外圈之间有横梁
        for a, c in zip(q := [(x0 + d, z0 + d), (x1 - d, z0 + d), (x1 - d, z1 - d), (x0 + d, z1 - d)], q[1:] + q[:1]):
            m, w = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2), math.dist(a, c)
            o.s.box('flat', (m[0], yt + 3.3, m[1]), (w, .4, .4) if a[1] == c[1] else (.4, .4, w), 0, bottom=True, C=W)
        for a in q:
            o.s.box('flat', (a[0], yt + 1.6, a[1]), (.4, 3.4, .4), 0, C=W)
    for i in range(1, 6):
        z = z0 + (z1 - z0) * i / 6
        for x in (x0 + 5.5, x1 - 5.5):
            o.s.box('flat', (x, yt + 3.3, z), (11, .35, .35), 0, bottom=True, C=W)
    o.s.box('flat', ((x0 + x1) / 2, yt + .12, (z0 + z1) / 2), (13, .16, 21), 0, C=(.13, .15, .17, .4))


def x_lattice(o, b):
    """外墙一层白格子：竖条三米多一根，横条每层一根（卫星图上斜着看得到西面）。宽窄是推断"""
    y, yt, fh = b['y0'], b['ytop'], (b['ytop'] - b['y0'] - 5) / (b['n'] - 1)
    W = (.90, .90, .88, .5)
    for e in eds(G.pos(b['p'])):
        n = round(e.d / 3.4)
        for i in range(n + 1):
            u = min(max(e.d * i / n, .14), e.d - .14)
            e.box(o, u - .14, u + .14, y + 5, yt, .5, W)
        for f in range(b['n']):
            h = y + 5 + f * fh
            if h < yt - .2:
                e.box(o, 0, e.d, h - .14, h + .14, .5, W, bottom=True)


EXT = dict(frame=x_frame, lattice=x_lattice, lab=x_lab, med=x_med, chem=x_chem, bsy=x_bsy, annex=x_annex)
CUST = dict(louver=louver, fanhall=fanhall)


def plaza(o):
    """理化中心、医学楼前广场的深色石条：一宽一窄成对，往东南斜（全景 9、三维地图）"""
    from east import seg
    area = [[(-160, -37), (-119, -37), (-116, -14), (-124, 4), (-124, 12), (-190, 12), (-216, -2), (-216, -11), (-156, -11)]]
    bad = [G.pos(q) for q in [b['p'] for b in L.BLD if -245 < b['p'][0][0] < -90 and -80 < b['p'][0][1] < 45] + [G.rect(*q) for q in L.FRONT_BED]]
    d = (.53, .848)
    n = (d[1], -d[0])
    C = (.17, .18, .20, .75)
    for i in range(-16, 22):
        for off, w in ((0, .85), (1.35, .30)):
            c = (-150 + n[0] * (i * 3.6 + off), -10 + n[1] * (i * 3.6 + off))
            for j in range(-26, 26):
                a, b = [(c[0] + d[0] * q * 1.5, c[1] + d[1] * q * 1.5) for q in (j, j + 1)]
                if G.inside(area, [a, b]).all() and not G.inside(bad, [a, b]).any():
                    seg(o, a, b, w, C, .012)
