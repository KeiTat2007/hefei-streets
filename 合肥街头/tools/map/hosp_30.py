"""0.30.0 科大医院的门（KeiTat 2026-12-26 指出）。
太湖路校门：百度街景 2022-09-20（真实较旧），位置照 2026-03-13 卫星图；现实里伸缩门关着、行人走西边小门，游戏里收到一边让车进出。
主楼朝校园的北门：校医院官网照片（拍摄时间不详），在北面是按楼顶白框架和中间一块的位置推断的。
门诊大厅没有照片，是推断。照片只看不用。"""
import math
import geo as G
from build import GRANITE, CONC, METAL, CURTAIN, PAINT
from hero import sign, wallk, K

GATE = (322.6, 665.2, 6.2)                   # 围墙开口：圆心、半径
SAND = (.72, .58, .42)
ROAD = dict(hyg=('科大医院东门', [(322.6, 669.6), (322.4, 655.6)], 7.6, 0, '', 9))
CUT_LHG = [(327, 583), (329, 636), (329.3, 655.8)]


def gate(o, st):
    from west_gates import folded
    g, (x, z, r) = o.g, GATE
    ST = dict(C=SAND, **wallk(GRANITE))
    for sx, h in ((-1, 3.3), (1, 3.1)):
        c = (x + sx * 5.0, z)
        y = g.y1(*c) + K
        o.s.box('facade', (c[0], y + h / 2 - .1, c[1]), (.95, h + .2, .95), 0, **ST)
        o.s.box('flat', (c[0], y + h + .05, c[1]), (1.08, .12, 1.08), 0, bottom=True, C=(.50, .44, .36, .9))
        o.solid((c[0], y + h / 2, c[1]), (.95, h, .95))
        if sx < 0:                                                   # 西柱：白底黑字竖牌，顶上一个黄圆球灯
            o.s.box('flat', (c[0] - .05, y + 1.72, c[1] + .51), (.44, 2.5, .06), 0, bottom=True, C=(.93, .93, .91, .6))
            sign(o, 'hgate', (c[0] - .05, y + 1.72, c[1] + .55), (0, 1), 2.4)
            for i in range(5):
                a, b = math.pi * i / 5, math.pi * (i + 1) / 5
                from hero import frustum
                frustum(o, 'flat', c, 0, (.52 * math.sin(a) + .02,) * 2, (.52 * math.sin(b) + .02,) * 2, y + h + .40 - .26 * math.cos(a), y + h + .40 - .26 * math.cos(b), C=(.92, .70, .20, .4))
        else:
            o.s.box('flat', (c[0], y + h + .35, c[1]), (.22, .5, .22), 0, C=(.12, .12, .13, .5))
    folded(o, (x + 4.75, z - 1.1), 0, 9, (.62, .62, .60, .35))
    # 西边里面的灰色岗亭，檐口上“治安岗亭 POLICE”蓝字
    c = (x - 9.6, z - 3.4)
    y = g.y1(*c) + K
    o.s.box('flat', (c[0], y + .5, c[1]), (4.6, 1.2, 2.6), 0, C=(.20, .23, .30, .6))
    o.s.box('glass', (c[0], y + 1.75, c[1]), (4.54, 1.3, 2.54), 0)
    for sx in (-1, 0, 1):
        for sz in (-1, 1):
            o.s.box('flat', (c[0] + sx * 2.25, y + 1.7, c[1] + sz * 1.25), (.14, 1.4, .14), 0, C=(.74, .75, .76, .5))
    o.s.box('flat', (c[0], y + 2.7, c[1]), (5.4, .62, 3.4), 0, bottom=True, C=(.70, .71, .72, .5))
    sign(o, 'hbooth', (c[0], y + 2.7, c[1] + 1.72), (0, 1), .42)
    o.solid((c[0], y + 1.4, c[1]), (4.6, 2.9, 2.6))
    st.take(c[0], c[1], 3.4)


def north(o, b, e, y, yt):
    """主楼北面（朝校园）：中间一块凸出来的白墙，竖排红字；旁边通高玻璃；底下石材门廊、玻璃门"""
    from m19 import door
    W, BE = (.94, .94, .92, .7), (.74, .70, .58)
    x0 = min(q[0] for q in G.pos(b['p']))
    u = e.u(x0 + 38.5, e.a[1])
    e.box(o, u - 2.4, u + 2.4, y + 3.9, yt + 4.4, .9, W, bottom=True)
    c = e.P(u, .93)
    sign(o, 'h_v', (c[0], (y + 4.2 + yt + 2.4) / 2, c[1]), e.nn, yt - y - 3.4)
    e.pan(o, u - 9.0, u - 2.5, y + 4.4, yt - .6, CURTAIN, 1.6, 1.2, (.40, .50, .48), METAL, 4, .2, .06)
    door(o, e, u - 3.0, 5.0, y, 2.9, 0, k0=False)
    e.st(o, u - 7.6, u + 1.8, y + 3.5, y + 4.3, 4.2, BE, GRANITE)
    for q in (u - 7.0, u + 1.2):
        e.st(o, q - .55, q + .55, y - .8, y + 3.5, .9, BE, GRANITE, 3.2)
        e.solid(o, q - .55, q + .55, y - .8, y + 3.5, .9, 3.2)


def lobby_plan():
    from plan import Plan
    from west_rooms import STONE
    p = Plan('科大医院门诊楼', 265.5, 642, 0)
    p.room(0, 'lobby', 258.5, 636, 272.5, 653, f=lobby, sp=4.0, win=(.4, 2.9), mg=.5, pane=1.4, blind='nwe', wl=(STONE, (.86, .85, .81)), fl=(STONE, (.80, .79, .75), .7))
    p.door(0, 'x', 653, 264.0, 267.0, 'ext', side=1, h=2.7, canopy=False)
    p.door(0, 'x', 636, 260.4, 262.4, 'shut', side=1, key='h_mz')
    p.door(0, 'x', 636, 268.6, 270.6, 'shut', side=1, key='h_yk')
    return p


def lobby(s, o, R, r, y, H, rng):
    from west_rooms import WOOD
    from rooms import item
    a, c = r[1] + 5.0, r[1] + 11.0                                    # 西边一排窗口：挂号收费、药房
    x = r[0] + 1.6
    R.box(x - .35, y, a - 1.5, x + .35, y + 1.05, c + 1.5, WOOD, (.78, .80, .80), solid=True)
    R.box(x - .04, y + 1.05, a - 1.5, x + .04, y + 2.1, c + 1.5, PAINT, (.55, .68, .72))
    R.box(x - .12, y + 2.1, a - 1.5, x + .12, y + 2.75, c + 1.5, PAINT, (.10, .42, .40))
    sign(o, 'h_gh', (x + .15, y + 2.42, a + .6), (1, 0), .42)
    sign(o, 'h_yf', (x + .15, y + 2.42, c - .4), (1, 0), .42)
    for i in range(3):                                               # 候诊的排椅
        item(o, 'bench', r[2] - 1.6, y, r[1] + 5.0 + i * 2.4, -math.pi / 2, hard=False)
    for z in (r[1] + .9, r[3] - 1.0):
        item(o, 'plantpot', r[2] - .8, y, z, 0, hard=False)
