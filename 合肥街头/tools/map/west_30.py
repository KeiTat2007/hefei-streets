"""0.30.0 医学前沿科学中心（西校区西北角 22 层）照近照重做外墙。
依据：合肥市重点局航拍（合肥发布 2026-11-19，澎湃 34508974，从南边看，真实近期）；楼的位置沿用 2026-03-13 卫星图。
北面、西面照卫星图斜着看到的一点和南面推断。照片只看不用。"""
import math
import geo as G

OR = (.66, .26, .13)                         # 橙红
CM = (.88, .76, .56)                         # 米黄
GB, GD = (.10, .22, .38), (.12, .16, .20)    # 蓝玻璃、深色玻璃
_n = '医学前沿科学中心'


def face(b, e):
    from build import BLANK, CURTAIN, PLASTER, METAL
    d, nm = e.d, b['name']
    if d < 3:
        return [(0, d, BLANK, 3, OR, PLASTER)]
    if '塔楼' in nm:
        if d > 40:                                                   # 南面西头、北面西头：实墙加一条通高蓝玻璃
            s = [(0, 4.6, BLANK, 3, OR, PLASTER), (4.6, 12.6, CURTAIN, 2.0, GB, METAL), (12.6, d, CURTAIN, 1.8, GD, METAL)]
            return s if e.nn[1] > 0 else [(d - c, d - a, *q) for a, c, *q in s[::-1]]
        w = (1.4, 6.0) if e.nn[0] > 0 else (d - 6.0, d - 1.4)        # 东西两头：靠南两列窄窗
        return [(0, w[0], BLANK, 3, OR, PLASTER), (*w, CURTAIN, 2.3, GD, METAL), (w[1], d, BLANK, 3, OR, PLASTER)]
    return [(0, d, CURTAIN, 2.4, GB, METAL)]


def tower(o, b):
    from east_ext import eds
    y, yt, f = b['y0'], b['ytop'], 4.1
    C = OR + (.85,)
    for e in eds(G.pos(b['p']), lambda e: e.d > 8):
        s = e.nn[1] > 0
        if e.d > 40:
            a, c = (12.6, e.d) if s else (0, e.d - 12.6)
            n = round((c - a) / 3.7)
            for i in range(n + 1):
                u = min(max(a + (c - a) * i / n, a + .5), c - .5)
                e.box(o, u - .5, u + .5, y, yt + .9, .5, C)
            for k in range(0, b['n'] + 1, 2):                        # 两层一道横框
                h = y + 5.0 + k * f
                if h < yt - 2:
                    e.box(o, a, c, h - .55, h + .55, .5, C, bottom=True)
            for k in range(1, b['n']):                               # 层间深灰板
                h = y + 5.0 + k * f
                if k % 2 and h < yt - 1:
                    e.box(o, a, c, h - .4, h + .4, .12, (.24, .26, .28, .6))
            g = (4.6, 12.6) if s else (e.d - 12.6, e.d - 4.6)
            for k in range(1, b['n']):
                h = y + 5.0 + k * f
                if h < yt - 1:
                    e.box(o, *g, h - .35, h + .35, .1, (.26, .32, .38, .5))
        else:
            w = (1.4, 6.0) if e.nn[0] > 0 else (e.d - 6.0, e.d - 1.4)
            e.box(o, sum(w) / 2 - .4, sum(w) / 2 + .4, y, yt, .3, C)
            for k in range(b['n']):
                h = y + 5.0 + k * f
                if h < yt - 1:
                    e.box(o, *w, h - .7, h + .7, .25, C, bottom=True)
        e.box(o, 0, e.d, yt - 1.6, yt + 1.6, .55, C, bottom=True)     # 女儿墙框


def bay(o, e, u0, u1, y0, y1, w=2.7, c=CM):
    """一个凸出来的米黄方框，里面一排竖墩"""
    C = c + (.85,)
    n = max(2, round((u1 - u0) / w))
    for i in range(n + 1):
        u = min(max(u0 + (u1 - u0) * i / n, u0 + .45), u1 - .45)
        e.box(o, u - .45, u + .45, y0, y1, .9, C, bottom=True)
    e.box(o, u0, u1, y1 - 1.7, y1, .95, C, bottom=True)
    e.box(o, u0, u1, y0, y0 + .8, .95, C, bottom=True)


def base(o, e, u0, u1, y, h):
    """底层：橙红柱子托着一道横梁，后面是玻璃"""
    C = OR + (.85,)
    n = max(1, round((u1 - u0) / 5.4))
    for i in range(n + 1):
        u = min(max(u0 + (u1 - u0) * i / n, u0 + .5), u1 - .5)
        e.box(o, u - .5, u + .5, y - .6, y + h, .5, C)
    e.box(o, u0, u1, y + h - .5, y + h + .5, .55, C, bottom=True)


def bands(o, e, u0, u1, y, yt, n):
    fh = (yt - y) / n
    for k in range(1, n):
        h = y + k * fh
        e.box(o, u0, u1, h - .55, h + .55, .14, (.36, .38, .40, .6))


def wings(o, bw, be):
    from east_ext import eds
    C = OR + (.85,)
    for b in (bw, be):
        y, yt, n = b['y0'], b['ytop'], b['n']
        h = (yt - y) / n
        west = b is bw
        for e in eds(G.pos(b['p']), lambda e: e.d > 5):
            south, side = e.nn[1] > .6, abs(e.nn[0]) > .75
            top = lambda a, c, k=1.6: e.box(o, a, c, yt - k, yt + 1.0, .7, C, bottom=True)
            if west and south and e.d > 40:                          # 正南：米黄竖墩、橙红竖框、转角一层层横带玻璃
                m, q = e.d * .62, e.d * .76
                base(o, e, 0, e.d, y, h)
                bay(o, e, .2, m, y + h * 1.75, yt + 1.0)
                e.box(o, q - 3.6, q, y, yt + 1.0, .75, C)
                e.solid(o, q - 3.6, q, y - .6, yt, .75)
                top(q, e.d)
                bands(o, e, q, e.d, y, yt, n)
            elif not west and (south or e.nn[1] > .3) and e.d > 8:   # 东裙楼南面和斜角：米黄竖墩，顶层蓝窗带，厚橙红檐口
                base(o, e, 0, e.d, y, h)
                bay(o, e, .2, e.d - .2, y + h * 1.15, yt - h * .95)
                top(0, e.d, 1.4)
            else:
                base(o, e, 0, e.d, y, h)
                if side and e.d > 20:
                    bay(o, e, .4, e.d - .4, y + h * 1.4, yt - (0 if west else h * .95), 2.9)
                else:
                    bands(o, e, 0, e.d, y, yt, n)
                top(0, e.d, 1.2)


def hall(o):
    """主楼南面的圆门厅：橙红柱子和一圈厚檐，蓝灰玻璃，深蓝圆顶；朝南一片玻璃雨篷"""
    from builds import ring
    from build import CURTAIN, METAL, BLANK, PLASTER, GRANITE
    from west_26 import flat
    from hero import K
    c = (-1018, -169)
    P = lambda r: G.pos([(c[0] + r * math.cos(math.tau * i / 32), c[1] + r * math.sin(math.tau * i / 32)) for i in range(32)])
    p = P(11.2)
    g = [o.g.y1(*q) for q in p]
    y = max(g) + K + .05
    ring(o, p, min(g) - .3, y, BLANK, 3, 3, (.62, .60, .57), GRANITE)
    ring(o, p, y, y + 6.6, CURTAIN, 1.6, 3.3, (.26, .38, .46), METAL, 2)
    q = P(11.9)
    ring(o, q, y + 6.4, y + 9.6, BLANK, 3, 3, OR, PLASTER)
    flat(o, P(11.5), y + 9.0, (.14, .24, .42), METAL)
    flat(o, P(3.4), y + 9.06, (.20, .32, .52), METAL)
    for i in range(16):
        t = math.tau * (i + .5) / 16
        o.s.box('flat', (c[0] + 11.6 * math.cos(t), y + 3.2, c[1] + 11.6 * math.sin(t)), (.7, 6.6, .7), -t, C=OR + (.85,))


def build(o):
    from west_26 import bld
    tower(o, bld(_n + '塔楼'))
    wings(o, bld(_n + '西裙楼'), bld(_n + '东裙楼'))
    hall(o)


FACE = dict(med30=face)
