"""0.29.0 西区生医楼（生命科学学院）照实景重做，正门朝西。
依据：学校三维地图 node69“生命科学大楼”和 node75 空中机位（2021-10-13，真实较旧）、2026-03-13 卫星图的屋顶（扣掉倾斜）、
贝时璋像前的活动照片（2017-03、2024-04）。照片只看不用，尺寸按比例估；东面和北面没有照片，照西面推断。"""
import math
import numpy as np
import geo as G
import layout as L

R = G.rect
RED = (.56, .37, .30)                        # 红褐条砖
CR = (.78, .76, .70)                         # 米灰石材
GLB, GLD = (.16, .36, .72), (.16, .22, .26)  # 蓝玻璃、深色玻璃

N_ = '生命科学学院'
_o = lambda k, c, **w: dict(face='life28', ext='life28', nohid=True, mat=1, part=k, h1=4.6, fh=3.9, **w)
BLD = [
    ([(-444.5, -73.5), (-390.5, -73.5), (-390.5, -56), (-434.8, -56), (-434.8, -58), (-444.5, -58)], N_ + '北翼', 4, 'teach', RED, _o('nw', RED, bare=True)),
    (R(-444.5, -58, -434.8, -47), N_ + '北翼角楼', 5, 'teach', RED, _o('nt', RED, bare=True)),
    ([(-434.8, -56), (-382, -56), (-382, -37.6), (-406, -37.6), (-406, -2), (-433, -2), (-433, -20.4), (-437.3, -20.4), (-437.3, -47), (-434.8, -47)], N_ + '裙楼', 2, 'teach', CR, _o('pd', CR, y0up=.30)),
    ([(-435, -2), (-400.7, -2), (-369, 4), (-369, 13), (-443.4, 17), (-443.4, 4.5), (-435, 4.5)], N_ + '南翼', 6, 'teach', RED, _o('sw', RED)),
    (R(-443.4, -4, -435, 4.5), N_ + '南翼角楼', 8, 'teach', RED, _o('st', RED, bare=True)),
    ([(-406, -37.6), (-349.3, -38.2), (-349.3, -16.2), (-365.3, -16.2), (-366, -2.2), (-400, -2.2), (-406, -2.2)], N_ + '主楼南段', 11, 'teach', CR, _o('ms', CR)),
    ([(-380.3, -101.2), (-351.3, -101.2), (-351.3, -52.2), (-378.3, -52.2)], N_ + '主楼北段', 11, 'teach', CR, _o('mn', CR)),
]


def _zs(e, *z):
    """按南北坐标在这面墙上定位"""
    return [min(max(e.u(e.a[0], q), 0), e.d) for q in z]


def face(b, e):
    from build import BLANK, WIN, TEACH, CURTAIN, TILE, GRANITE, METAL, SMALL
    k, west, d = b['part'], e.nn[0] < -.8, e.d
    red, cr = lambda a, c, t=BLANK, w=3: (a, c, t, w, RED, TILE), lambda a, c, t=BLANK, w=3: (a, c, t, w, CR, GRANITE)
    if d < 3:
        return [red(0, d) if b['c'] == RED else cr(0, d)]
    W = lambda a, c, w: (c - a) / max(1, round((c - a) / w))
    if k == 'pd':
        return [cr(0, d)]
    if k in ('nt', 'st') or k == 'nw' and west:
        return [red(0, d)]
    if k == 'nw':
        return [red(0, 1.2), red(1.2, d - 1.2, TEACH, W(1.2, d - 1.2, 3.8)), red(d - 1.2, d)]
    if k == 'sw':
        if west:                                                     # 实墙，中间一列小窗
            return [red(0, d * .45), red(d * .45, d * .45 + 2.4, SMALL, 2.4), red(d * .45 + 2.4, d)]
        if e.nn[1] > .8:                                             # 南面米白竖墩
            return [cr(0, d, WIN, W(0, d, 3.4))]
        return [red(0, d, WIN, W(0, d, 3.6))]
    if k == 'ms' and west:                                           # 从外面看由左（北）往右：红褐墙、通高蓝玻璃、米灰墙带一列小窗
        z = sorted(_zs(e, -37.6, -33.6, -20.6, -15.6, -9.0, -6.6, -2.2))
        q = [red, red, None, cr, cr, cr]
        o = []
        for i in range(6):
            a, c = z[i], z[i + 1]
            if c - a < .2:
                continue
            if i == 0:
                o.append(red(a, c, SMALL, c - a))
            elif i == 2:
                o.append((a, c, CURTAIN, W(a, c, 1.25), GLB, METAL))
            elif i == 4:
                o.append(cr(a, c, SMALL, c - a))
            else:
                o.append(q[i](a, c))
        return o
    if k == 'mn' and (west or e.nn[1] < -.8):                        # 西北角整面深色横条玻璃
        m = 16 if west else 12
        lead = e.P(0)[1] < e.P(d)[1] if west else e.P(0)[0] < e.P(d)[0]      # 靠西北角的那一头在不在 u=0
        g = (0, m) if lead else (d - m, d)
        s = [(g[0], g[1], CURTAIN, W(*g, 1.5), GLD, METAL)]
        r = (g[1], d) if g[0] < .1 else (0, g[0])
        return sorted(s + [cr(*r)] if west else s + [cr(*r, WIN, W(*r, 3.8))])
    return [cr(0, d, WIN, W(0, d, 3.8))]


def ext(o, b):
    from build import CURTAIN, BLANK, TILE, GRANITE, METAL, TEACH
    from east_ext import eds
    from m19 import slabs
    from hero import sign
    p, k, y, yt = G.pos(b['p']), b['part'], b['y0'], b['ytop']
    WT, DK = (.90, .90, .88, .6), (.05, .07, .09, .12)
    E = eds(p, lambda e: e.d > 3)
    if k in ('ms', 'mn'):                                            # 顶上两道厚檐，夹一条蓝窗带
        for e in E:
            e.pan(o, .3, e.d - .3, yt - 4.3, yt - 1.5, CURTAIN, 1.4, 2.8, GLB, METAL, 1, off=.06)
        slabs(o, p, yt - 5.5, yt - 4.4, 1.3, CR + (.8,))
        slabs(o, p, yt - 1.3, yt + .3, 1.3, CR + (.8,))
        if k == 'mn':                                                # 深色玻璃上一层一道白线
            for e in E:
                if e.nn[0] < -.8 or e.nn[1] < -.8:
                    m = 16 if e.nn[0] < -.8 else 12
                    u0 = 0 if (e.P(0)[1] < e.P(e.d)[1] if e.nn[0] < -.8 else e.P(0)[0] < e.P(e.d)[0]) else e.d - m
                    for f in range(9):
                        e.box(o, u0, u0 + m, y + 4.4 + f * 3.9, y + 4.9 + f * 3.9, .18, WT, bottom=True)
        else:                                                        # 东南角高出屋面的楼梯间
            q = R(-357.6, -24.4, -349.5, -16.4)
            o.s.box('facade', (-353.5, yt + 2.4, -20.4), (8.1, 4.8, 8.0), 0, C=RED, **_wk(TILE))
    if k in ('nt', 'st'):
        for e in E:
            if e.nn[0] < -.8:                                        # 西面挂一个米白大方框窗
                m, w, h = e.d / 2, 3.2, 4.8
                y0 = y + (3.4 if k == 'st' else 5.4)
                e.box(o, m - w / 2, m + w / 2, y0, y0 + h, 1.0, WT, bottom=True)
                e.box(o, m - 1.0, m + 1.0, y0 + 1.0, y0 + h - 1.0, .04, (.16, .26, .36, .12), 1.0)
            if k == 'st':                                            # 塔顶四面开口
                e.box(o, e.d / 2 - 1.6, e.d / 2 + 1.6, yt - 4.6, yt - 1.6, .05, DK, .02)
            elif e.nn[1] > .8:
                e.box(o, e.d / 2 - 1.4, e.d / 2 + 1.4, yt - 4.4, yt - 2.4, .06, (.16, .26, .36, .12), .02)
    if k == 'nw':                                                    # 屋顶的白钢架玻璃温室
        h, x0, x1, z0, z1 = yt - 1.1, -441.5, -393.5, -72, -58.6
        F = (.88, .89, .90, .4)
        o.s.box('glass', ((x0 + x1) / 2, h + 1.5, (z0 + z1) / 2), (x1 - x0, 3.0, z1 - z0), 0)
        n = 14
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            o.s.box('flat', (x, h + 3.2, (z0 + z1) / 2), (.14, .3, z1 - z0 + .3), 0, bottom=True, C=F)
            for z in (z0, z1):
                o.s.box('flat', (x, h + 1.6, z), (.14, 3.2, .14), 0, C=F)
        for z in np.linspace(z0, z1, 6):
            o.s.box('flat', ((x0 + x1) / 2, h + 3.3, z), (x1 - x0 + .3, .14, .14), 0, bottom=True, C=F)
        o.solid(((x0 + x1) / 2, h + 1.6, (z0 + z1) / 2), (x1 - x0, 3.2, z1 - z0))
    if k == 'sw':
        for e in E:
            if e.nn[1] > .8 and e.d > 20:
                n = round(e.d / 3.4)
                for i in range(n + 1):
                    u = min(max(e.d * i / n, .4), e.d - .4)
                    e.st(o, u - .4, u + .4, y, yt, .5, CR, GRANITE)
    if k == 'pd':
        w = [e for e in E if e.nn[0] < -.8]
        for e in w:
            if e.a[0] > -434 or e.d < 12:
                continue
            u = 1.8                                                  # 高高低低的窄窗
            while u + 1.5 < e.d - 1:
                e.pan(o, u, u + 1.4, y + 1.2, y + 5.4, CURTAIN, 1.4, 1.4, (.46, .58, .48), METAL, 3, .2, .04)
                u += 2.9 if int(u * 7) % 2 else 5.6
        # 正门：厚檐从裙楼外墙拉平，压在四根方柱上，后面是深色玻璃门厅
        z0, z1, x0, x1 = -20.4, -4.0, -438.2, -433.0
        for a, c, f in ((y + 5.2, y + 8.9, CR),):
            o.s.box('facade', ((x0 + x1) / 2, (a + c) / 2, (z0 + z1) / 2), (x1 - x0, c - a, z1 - z0), 0, bottom=True, C=f, **_wk(GRANITE))
            o.solid(((x0 + x1) / 2, (a + c) / 2, (z0 + z1) / 2), (x1 - x0, c - a, z1 - z0))
        for z in (-19.8, -14.9, -9.6, -4.7):
            g = o.g.y1(-437.4, z) - .2
            o.s.box('facade', (-437.4, (g + y + 5.2) / 2, z), (1.0, y + 5.2 - g, 1.0), 0, C=CR, **_wk(GRANITE))
            o.solid((-437.4, (g + y + 5.2) / 2, z), (1.0, y + 5.2 - g, 1.0))
        for z in (-14.9, -9.6):                                      # 檐口上两个米白小灯箱
            o.s.box('flat', (-438.35, y + 6.9, z), (.35, 1.7, .8), 0, bottom=True, C=(.84, .83, .78, .7))
        o.lights.append((-435.2, y + 4.6, -12.2, 9, 1.0, 0))
        sign(o, 'b_w_sm', (-437.95, y + 2.2, -14.9), (-1, 0), .26, .86)


def _wk(layer):
    from builds import wk
    return wk(layer)


def build(o, st):
    """门前：三根黄顶升降柱、草坪上几块大石头、绿篱、南边棕榈（node69）"""
    import green
    from hero import K
    from west_27 import rock
    for z in (-17.7, -11.6, -5.5):                                  # 两边各一根、中间一根，让开两条行车线
        x = -457.5
        y = o.g.y1(x, z) + K
        o.put('bollard', x, y, z, 0, 1)
    for i, (x, z, w, h) in enumerate(((-454.6, -22.4, 2.4, 1.0), (-452.6, -23.4, 1.7, .8), (-456.4, -23.6, 1.8, .7))):
        rock(o, (x, z), .4 * i, w, h, 1.3, (.66, .66, .64), 40 + i)
        st.take(x, z, 1.4)
    for line in ([(-457, -26.4), (-449, -26.8), (-444, -25.2)], [(-458, -1.8), (-452, -1.4), (-446.4, -2.6)]):
        green.hedge(st, line, .8, 1.1, solid=False)
    for x, z in ((-447.4, .6), (-449.6, 3.4), (-447.2, 6.6), (-450.4, 8.2)):
        if st.free(x, z, 1.0, canopy=True):
            st.tree('palm', x, z, 1.0, False)
            st.take(x, z, 1.5)


import west_30
FACE, EXT = dict(life28=face, **west_30.FACE), dict(life28=ext)
