"""按实拍和卫星图单独做外形的楼：2、4 号宿舍之间的连廊、数学科学学院、立基大厦几栋高楼、少年班学院。
building() 遇到 b['cust'] 就转到这里。照片只看不用，来源写在 docs/places.md。"""
import math
import random
import numpy as np
import geo as G
import layout as L
import inner as I
from hero import column
from inner import Room, STONE, SLAT, PAINT as IPAINT, WARM, DAY
from build import fq, roof, parapet, BLANK, WIN, TEACH, CURTAIN, RIBBON, STONE as STN, TILE, BRICK, GRANITE, CONC, PAINT, METAL
import build

K = L.KERB


def edges(p):
    """沿外轮廓，从外面看由左向右：a, b, 方向, 朝外法线, 长"""
    p = G.pos(p)
    for c, a in zip(p, p[1:] + p[:1]):
        d = math.dist(a, c)
        if d > .05:
            t = ((c[0] - a[0]) / d, (c[1] - a[1]) / d)
            yield a, c, t, (-t[1], t[0]), d


def ring(o, p, y0, y1, ty, bw, fh, tint, layer, n=0, seed=.3, col=True):
    for i, (a, b, t, nn, d) in enumerate(edges(p)):
        k = max(1, round(d / bw))
        fq(o, a, b, y0, y1, ty, d / k, fh, seed + i * .17, tint, layer, 0, y0, n, nn)
        if col:
            o._wall(a, b, y0, y1)


def band(o, p, y0, y1, out, C):
    """绕一圈的线脚"""
    for a, b, t, nn, d in edges(p):
        m = ((a[0] + b[0]) / 2 + nn[0] * out / 2, (a[1] + b[1]) / 2 + nn[1] * out / 2)
        o.s.box('flat', (m[0], (y0 + y1) / 2, m[1]), (d + 2 * out, y1 - y0, out), math.atan2(t[1], t[0]), bottom=True, C=C)


def fins(o, p, y0, y1, step, w, dep, col, skip=lambda m, n: False, mat='flat', **k):
    """竖向线条"""
    for a, b, t, nn, d in edges(p):
        if d < 2:
            continue
        n = max(1, round(d / step))
        for i in range(n + 1):
            u = d * i / n
            c = (a[0] + t[0] * u + nn[0] * dep / 2, a[1] + t[1] * u + nn[1] * dep / 2)
            if not skip(c, nn):
                o.s.box(mat, (c[0], (y0 + y1) / 2, c[1]), (w, y1 - y0, dep), math.atan2(t[1], t[0]), **(k or dict(C=col)))


def occ(o, p, y0, y1):
    for a, b, t, nn, d in edges(p):
        if d > 6:
            i = .4
            o.occ.append(((a[0] - nn[0] * i + t[0] * i, a[1] - nn[1] * i + t[1] * i), (b[0] - nn[0] * i - t[0] * i, b[1] - nn[1] * i - t[1] * i), y0, y1))


def base(o, b):
    p = G.pos(b['p'])
    ys = o.g.y(G.resample(p + p[:1], 2.0)) + K
    b['fp'] = p
    return p, float(np.percentile(ys, 60)) + .3, float(ys.min()) - .6


def sgn(o, key, c, n, h, back=False, mx=30):
    o.signs.append(dict(k=key, c=c, n=n, h=h, max=mx, back=back))


def wk(layer, seed=.5):
    return dict(UV2=(layer, 0), U0=(BLANK, 3, 3, seed))


def steps(*a, **k):
    import rooms
    rooms.steps(*a, **k)


# ---------- 数学科学学院 ----------
def math_(o, b):
    """2024-07 启用的新楼。落成典礼照片：底层赭红石材、转角是圆的，二层往外挑、底面深灰，上面是玻璃和白色竖片；
    平面照 OSM 和 2026-03 卫星图（中间高、两翼低、两翼屋面棕色）；层数照影子估"""
    p, y, lo = base(o, b)
    ctr = G.inter([p], [G.rect(567.6, 580, 614.0, 625)])[0]
    H1, fh = 5.4, 4.0
    b['y0'], b['ytop'] = y, y + H1 + 6 * fh + 1.4
    TC, DG, WT = (.60, .27, .17), (.17, .17, .18, .45), (.90, .91, .91, .45)
    inn = G.grow(G.grow([p], -5.2, 'round'), 2.6, 'round')[0]          # 底层往里收，圆角
    for a, c, t, nn, d in edges(inn):
        fq(o, a, c, lo, y + H1, BLANK, 3, 3, .3, TC, GRANITE, 0, y, 0, nn)
        o._wall(a, c, lo, y + H1)
        if d > 8:                                                      # 长边中段是落地玻璃
            k = int(d / 9)
            for i in range(k):
                u = d * (i + .5) / k
                if d > 20 and abs(u - d / 2) < 7.6:
                    continue
                m = (a[0] + t[0] * u + nn[0] * .05, a[1] + t[1] * u + nn[1] * .05)
                A, B = [(m[0] + t[0] * e, m[1] + t[1] * e) for e in (-2.9, 2.9)]
                fq(o, A, B, y, y + H1 - .3, CURTAIN, 1.45, H1 - .3, .2 + i * .1, (.55, .64, .68), METAL, 0, y, 1, nn)
    v, tr = G.triangulate(p)                                           # 挑檐底面
    o.s.add('facade', [(x, y + H1, z) for x, z in v], (0, -1, 0), v, [(i, k, j) for i, j, k in tr], C=(.24, .24, .25), **wk(METAL))
    for a, c, t, nn, d in edges(p):                                    # 地面平台
        fq(o, a, c, lo, y - .02, BLANK, 3, 3, .3, (.66, .65, .62), GRANITE, 0, y, 0, nn)
    o.s.add('facade', [(x, y - .02, z) for x, z in v], (0, 1, 0), v, tr, C=(.70, .69, .66), **wk(GRANITE))
    o.col.append(np.array([(v[i][0], y - .02, v[i][1]) for q in tr for i in q], float))
    for a, c, t, nn, d in edges(p):                                    # 平台四周缓坡，走得上去
        gy = [o.g.y1(q[0] + nn[0] * 1.6, q[1] + nn[1] * 1.6) + K - .02 for q in (a, c)]
        Q = [(a[0], y - .02, a[1]), (c[0], y - .02, c[1]), (c[0] + nn[0] * 1.6, gy[1], c[1] + nn[1] * 1.6), (a[0] + nn[0] * 1.6, gy[0], a[1] + nn[1] * 1.6)]
        o.s.quad('facade', *Q[::-1], C=(.70, .69, .66), **wk(GRANITE))
        o.col.append(np.array([Q[0], Q[1], Q[2], Q[0], Q[2], Q[3]], float))
    for x, z in G.grow([p], -1.1, 'miter')[0]:
        o.s.box('facade', (x, y + H1 / 2, z), (.7, H1, .7), 0, top=False, C=(.80, .80, .79), **wk(METAL))
        o.solid((x, y + 2, z), (.7, 4, .7))
    band(o, p, y + H1, y + H1 + .7, .15, DG)
    for q, n in ((p, 4), (ctr, 6)):
        y0, y1 = y + H1 + .7, y + H1 + n * fh
        if n == 6:
            y0 = y + H1 + 4 * fh
        ring(o, q, y0, y1, CURTAIN, 1.6, fh, (.60, .70, .76), METAL, n if n == 4 else 2)
        fins(o, q, y0, y1 + .8, 1.6, .16, .42, WT)
        for f in range(int(y1 - y0) // 4 + 1):
            band(o, q, y1 - f * fh - .3, y1 - f * fh + .1, .1, (.78, .79, .80, .5))
        band(o, q, y1, y1 + 1.1, .16, DG)
        occ(o, q, y0, y1)
        roof(o, q, y1, (.44, .30, .22) if n == 4 else (.62, .61, .58))
        parapet(o, q, y1, 1.1, tint=(.4, .4, .41), layer=METAL)
    yt = y + H1 + 6 * fh
    c = np.mean(ctr, 0)
    for i in range(6):                                                 # 屋顶一排设备框架（卫星图）
        o.s.box('flat', (c[0] - 15 + i * 6, yt + 1.6, c[1]), (.2, 3.2, 5.0), -.07, C=(.80, .81, .82, .4))
    for d in (-2.4, 2.4):
        o.s.box('flat', (c[0], yt + 3.2, c[1] + d), (31, .2, .2), -.07, bottom=True, C=(.80, .81, .82, .4))
    # 楼名：北面底层石墙上，南面檐口
    a = math.radians(-3.6)
    for s, dz in ((-1, -5.55), (1, 6.0)):
        n = (math.sin(a) * -s, math.cos(a) * s)
        e = max((q for q in edges(inn) if q[3][1] * s > .9), key=lambda q: q[4])
        m = ((e[0][0] + e[1][0]) / 2 + e[3][0] * .25, (e[0][1] + e[1][1]) / 2 + e[3][1] * .25)
        sgn(o, 'b_e_sx', (m[0], y + 3.4, m[1]), e[3], 1.3, mx=9)


# ---------- 立基大厦 ----------
def gtower(o, b):
    """灰色石材底座，上面玻璃幕墙加竖向线条。照招商网站的实拍（拍摄日期没写，楼顶字是国元证券）"""
    p, y, lo = base(o, b)
    n, nb, tint = b['n'], b['nb'], b['c']
    fh = 3.7
    yb = y + 5.0 + (nb - 1) * 4.0
    yt = yb + (n - nb) * fh
    b['y0'], b['ytop'] = y, yt + 3.4
    ring(o, p, lo, y, BLANK, 3, 3, (.40, .40, .41), GRANITE, col=False)
    ring(o, p, y, y + 5.0, CURTAIN, 1.5, 5.0, (.30, .36, .42), METAL, 1, col=False)
    ring(o, p, y + 5.0, yb, CURTAIN, 1.5, 4.0, tint, METAL, nb - 1, col=False)      # 街景 2022-03-24：幕墙一直落到底，没有石材裙座
    for a, c, t, nn, d in edges(p):
        o._wall(a, c, lo, yt + 3)
    fins(o, p, lo, y + 5.0, 7.5, .5, .14, (.20, .23, .26, .4))
    band(o, p, y + 4.8, y + 5.2, .14, (.30, .33, .36, .4))
    for f in range(1, nb + n - nb):                                    # 每层一道细横缝
        yy = y + 5.0 + f * 4.0 if f < nb else yb + (f - nb + 1) * fh
        if yy < yt:
            band(o, p, yy - .04, yy + .04, .05, (.34, .39, .44, .4))
    ring(o, p, yb, yt + 3.0, CURTAIN, 1.5, fh, tint, METAL, n - nb, seed=b.get('sd', .3), col=False)
    occ(o, p, lo, yt)
    sp = yb + (yt - yb) * b.get('cutf', .62)
    WT = (.82, .84, .86, .4)
    for a, c, t, nn, d in edges(p):
        yaw = math.atan2(t[1], t[0])
        if d < 8:
            continue
        if b.get('blue'):                                              # A、B 座整面深蓝玻璃、细竖梃，零星上悬窗；北面靠西一段是灰墙（东区中门全景 2021-10-09 西望）
            k = max(2, round(d / 1.5))
            for i in range(k + 1):
                u = d * i / k
                m = (a[0] + t[0] * u + nn[0] * .07, a[1] + t[1] * u + nn[1] * .07)
                o.s.box('flat', (m[0], (y + 5 + yt + 3) / 2, m[1]), (.06, yt + 3 - y - 5, .14), yaw, C=(.24, .28, .33, .4))
            if nn[1] < -.7:
                u0, u1 = (0, d * .34) if t[0] > 0 else (d * .66, d)
                m = (a[0] + t[0] * (u0 + u1) / 2 + nn[0] * .12, a[1] + t[1] * (u0 + u1) / 2 + nn[1] * .12)
                o.s.box('facade', (m[0], (yb + yt + 1.5) / 2, m[1]), (u1 - u0, yt + 1.5 - yb, .5), yaw, C=(.50, .51, .53), **wk(PAINT))
                for f in range(n - nb):
                    for q in (.3, .7):
                        v = u0 + (u1 - u0) * q
                        m = (a[0] + t[0] * v + nn[0] * .38, a[1] + t[1] * v + nn[1] * .38)
                        o.s.box('flat', (m[0], yb + f * fh + 2.0, m[1]), (1.5, 1.6, .06), yaw, C=(.10, .13, .18, .2))
            else:
                rg = random.Random(int(d * 10))                        # 零星开着的上悬小窗：航拍里远看是一片小亮点
                for f in range(n - nb):
                    for q in range(1, k, 3):
                        if rg.random() < .34:
                            u = d * (q + .5) / k
                            m = (a[0] + t[0] * u + nn[0] * .16, a[1] + t[1] * u + nn[1] * .16)
                            o.s.box('flat', (m[0], yb + f * fh + 1.5, m[1]), (d / k - .16, .82, .22), yaw, bottom=True, C=(.44, .54, .62, .15))
            continue
        den = abs(nn[0]) > .7                                          # 山墙一侧线条更密、更深
        k = max(2, round(d / (1.5 if den else 4.5)))
        for i in range(k + 1):
            u = d * i / k
            m = (a[0] + t[0] * u + nn[0] * .13, a[1] + t[1] * u + nn[1] * .13)
            o.s.box('flat', (m[0], (yb + (sp if den and .3 < i / k < .8 else yt + 3)) / 2, m[1]), (.12, (sp if den and .3 < i / k < .8 else yt + 3) - yb, .26), yaw, C=(.62, .65, .68, .4))
        if not den:                                                    # 正面分两块：一条通高白边，一道横缝
            u = d * .36
            m = (a[0] + t[0] * u + nn[0] * .2, a[1] + t[1] * u + nn[1] * .2)
            o.s.box('flat', (m[0], (yb + yt + 3) / 2, m[1]), (.5, yt + 3 - yb, .4), yaw, C=WT)
            u = d * .68
            m = (a[0] + t[0] * u + nn[0] * .2, a[1] + t[1] * u + nn[1] * .2)
            o.s.box('flat', (m[0], sp, m[1]), (d * .64, .7, .4), yaw, bottom=True, C=WT)
    roof(o, p, yt)
    parapet(o, p, yt, 3.0, tint=(.5, .53, .56), layer=METAL)
    band(o, p, yt + 2.9, yt + 3.2, .2, WT)
    c = np.mean(p, 0)
    o.s.box('facade', (c[0], yt + 2.4, c[1]), (14, 4.8, 8), .07, C=(.62, .63, .64), **wk(METAL))
    e = max((q for q in edges(p) if q[3][1] > .7), key=lambda q: q[4])
    for key, f in b.get('top_sign', ()):
        m = [e[0][i] + (e[1][i] - e[0][i]) * f + e[3][i] * .45 for i in (0, 1)]
        sgn(o, key, (m[0], yt + 1.4, m[1]), e[3], 2.4, mx=16)
    if b.get('ent'):                                                   # 朝金寨路的雨棚和门头
        e = max((q for q in edges(p) if q[3][0] > .3 or q[3][1] > .7), key=lambda q: q[3][0] * 2 + q[4] * .01)
        m = [(e[0][i] + e[1][i]) / 2 + e[3][i] * 1.6 for i in (0, 1)]
        yaw = math.atan2(e[2][1], e[2][0])
        w = min(9, e[4] * .8)
        o.s.box('flat', (m[0], y + 4.2, m[1]), (w, .5, 3.4), yaw, bottom=True, C=(.30, .31, .33, .4))
        sgn(o, 'b_liji', (m[0] + e[3][0] * 1.75, y + 5.0, m[1] + e[3][1] * 1.75), e[3], .95, mx=w * .8)


def podium(o, b):
    """A、B 座之间的三层裙楼：深色石材，朝路一面一排大屏"""
    p, y, lo = base(o, b)
    yt = y + 14.4
    b['y0'], b['ytop'] = y, yt + 1
    ring(o, p, lo, y + 4.8, CURTAIN, 2.2, 4.8, (.42, .48, .52), METAL, 1)
    ring(o, p, y + 4.8, yt + 1, BLANK, 3, 3, (.34, .35, .37), GRANITE)
    band(o, p, y + 4.6, y + 5.2, .5, (.30, .31, .33, .5))
    e = max((q for q in edges(p) if q[3][0] > .7), key=lambda q: q[4])
    yaw = math.atan2(e[2][1], e[2][0])
    k = 6
    for i in range(k):
        f = (i + .5) / k * .84 + .08
        m = [e[0][j] + (e[1][j] - e[0][j]) * f + e[3][j] * .16 for j in (0, 1)]
        w = e[4] * .84 / k - .5
        o.s.box('flat', (m[0], y + 9.6, m[1]), (w + .3, 6.6, .3), yaw, bottom=True, C=(.70, .72, .74, .4))
        o.s.box('shopin' if False else 'flat', (m[0] + e[3][0] * .17, y + 9.6, m[1] + e[3][1] * .17), (w, 6.2, .04), yaw, C=((.80, .81, .83), (.72, .72, .78), (.84, .84, .85))[i % 3] + (.3,))
    band(o, p, yt + .7, yt + 1.2, .3, (.72, .73, .74, .4))
    m = [(e[0][j] + e[1][j]) / 2 + e[3][j] * .7 for j in (0, 1)]
    sgn(o, 'b_liji', (m[0], yt + 2.0, m[1]), e[3], 2.0, back=True, mx=14)
    roof(o, p, yt)
    parapet(o, p, yt, 1.0, tint=(.4, .41, .42), layer=GRANITE)


# ---------- 少年班学院 ----------
def gifted(o, b):
    """北半高、南半低，东面有架空过道接二教（卫星图）。橙色照官网三维图；窗户和门头没有近照，近似"""
    p, y, lo = base(o, b)
    OR, WT = (.80, .30, .10), (.86, .86, .84)
    N = max(G.inter([p], [G.rect(630, 100, 670, 132.6)]), key=lambda q: abs(G.area(q)))
    S = max(G.inter([p], [G.rect(630, 132.6, 670, 160)]), key=lambda q: abs(G.area(q)))
    fh = 3.8
    b['y0'], b['ytop'] = y, y + 6 * fh
    for q, n in ((N, 5), (S, 3)):
        yt = y + 4.2 + (n - 1) * fh
        ring(o, q, lo, y, BLANK, 3, 3, (.56, .55, .53), GRANITE)
        for i, (a, c, t, nn, d) in enumerate(edges(q)):
            o._wall(a, c, y, yt + 1.2)
            if d < 3:
                fq(o, a, c, y, yt + 1.2, BLANK, 3, 3, .3, OR, TILE, 0, y, 0, nn)
                continue
            m = max(1, round((d - 1.6) / 3.3))
            for u0, u1, ty in ((0, .8, BLANK), (.8, d - .8, TEACH), (d - .8, d, BLANK)):
                A, B = [(a[0] + t[0] * u, a[1] + t[1] * u) for u in (u0, u1)]
                fq(o, A, B, y, y + 4.2, ty, (u1 - u0) / m, 4.2, .2 + i * .1, WT if ty == TEACH else OR, TILE, 0, y, 1, nn)
                fq(o, A, B, y + 4.2, yt + 1.2, ty, (u1 - u0) / m, fh, .3 + i * .1, OR, TILE, 0, y + 4.2, n - 1, nn)
            yaw = math.atan2(t[1], t[0])
            for j in range(m + 1):                                    # 白色窗间竖板
                u = .8 + (d - 1.6) * j / m
                c_ = (a[0] + t[0] * u + nn[0] * .14, a[1] + t[1] * u + nn[1] * .14)
                o.s.box('flat', (c_[0], (y + 4.2 + yt) / 2, c_[1]), (.3, yt - y - 4.2, .28), yaw, C=(*WT, .7))
        band(o, q, y + 3.95, y + 4.35, .3, (*WT, .7))
        band(o, q, yt + .9, yt + 1.3, .35, (*WT, .7))
        occ(o, q, y, yt)
        roof(o, q, yt)
        parapet(o, q, yt, 1.2)
    # 过道：二到四层
    for f in (1, 2, 3):
        yy = y + 4.2 + (f - 1) * fh
        o.s.box('facade', (658.4, yy + 1.9, 121.6), (4.6, fh - .02, 5.0), 0, bottom=True, top=f == 3, UV2=(PAINT, 1), U0=(RIBBON, 2.5, fh, .4), C=WT)
    o.solid((658.4, y + 9.9, 121.6), (4.6, 11.4, 5.0))
    # 西门头和楼名
    e = max((q for q in edges(N) if q[3][0] < -.7), key=lambda q: q[4])
    m = [(e[0][j] + e[1][j]) / 2 for j in (0, 1)]
    yaw = math.atan2(e[2][1], e[2][0])
    o.s.box('flat', (m[0] + e[3][0] * 1.5, y + 3.5, m[1] + e[3][1] * 1.5), (6.4, .4, 3.0), yaw, bottom=True, C=(*WT, .5))
    for s in (-2.8, 2.8):
        c = (m[0] + e[2][0] * s + e[3][0] * 2.6, m[1] + e[2][1] * s + e[3][1] * 2.6)
        gy = o.g.y1(*c) + K
        o.s.box('flat', (c[0], (gy + y + 3.4) / 2, c[1]), (.3, y + 3.4 - gy, .3), yaw, C=(*WT, .5))
        o.solid((c[0], gy + 1.6, c[1]), (.3, 3.4, .3), yaw)
    sgn(o, 'b_e_snb', (m[0] + e[3][0] * 3.06, y + 4.15, m[1] + e[3][1] * 3.06), e[3], .9, mx=6)
    e = max((q for q in edges(S) if q[3][0] < -.7), key=lambda q: q[4])


CUST = dict(link24=lambda o, b: __import__('links').link24(o, b), math=math_, gtower=gtower, podium=podium, gifted=gifted)
