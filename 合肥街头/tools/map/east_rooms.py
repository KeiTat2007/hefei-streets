"""东校区能进去的楼：一教、二教、五教、图书馆、学生食堂（含星座餐厅）、活动中心（美食广场）、理化大楼。

轮廓取自 OpenStreetMap；教室编号和相对位置照教务处的教室示意图（没有比例尺，也没标门窗楼梯），
图书馆各层用途照图书馆简介和读者指南，星座餐厅照 2024-12-30 饮食服务集团发布的翻新照片。
房间尺寸、走廊、楼梯、电梯、家具的位置都是近似。坐标是各楼摆正以后的局部坐标。"""
import math
import numpy as np
import inner as I
import geo as G
import layout as L
from plan import *
from hero import sign, wallk, K
from build import TILE as P_TILE

PLANS = []


def room_plates(p, ks, items):
    """items: (编号后两位, 轴, 墙, 门左, 门右, 走廊侧)"""
    for n, ax, at, a, c, sd in items:
        for k in ks:
            p.door(k, ax, at, a, c, 'wood', side=sd, key='r%s' % n.replace('*', str(k + 1)))


def teach1():
    """一教：凹字形，中段凸出，两翼朝南。三层（KeiTat 2026-12-24、公开教室平面图只有一到三层）；
    其余是物理实验教学中心，门关着。正门在北面，对着樱花大道（2026-03-13 卫星图：门廊顶棚、门前禁停黄格、樱花大道在一条线上）"""
    p = Plan(265575551, 544, 12, -3.92)
    F3 = (0, 1, 2)
    hall = bench_hall()
    p.room(F3, 'hall', 492.7, -4.6, 595.6, -1.8, f=hall, dado=(PAINT, (.42, .58, .52), 1.2))
    p.room(F3, 'hall', 492.7, -1.8, 495.75, 26.7, f=bench_hall('z'), dado=(PAINT, (.42, .58, .52), 1.2))
    p.room(F3, 'hall', 592.35, -1.8, 595.6, 27.75, f=bench_hall('z'), dado=(PAINT, (.42, .58, .52), 1.2))
    p.door(F3, 'x', -1.8, 492.8, 495.65, 'open')
    p.door(F3, 'x', -1.8, 592.45, 595.5, 'open')
    p.room(F3, 'cls', 482.1, 26.7, 502.6, 39.1, f=classroom('w'), dado=(PAINT, (.42, .58, .52), 1.1))
    p.room(F3, 'cls', 585.65, 27.75, 605.5, 40.0, f=classroom('e'), dado=(PAINT, (.42, .58, .52), 1.1))
    p.room(0, 'cls', 482.1, 14.3, 492.7, 26.7, f=classroom('n'), dado=(PAINT, (.42, .58, .52), 1.1))
    p.room(0, 'cls', 482.1, 1.9, 492.7, 14.3, f=classroom('n'), dado=(PAINT, (.42, .58, .52), 1.1))
    room_plates(p, F3, [('1*01', 'x', 26.7, 493.0, 494.6, -1), ('1*02', 'x', 27.75, 593.3, 594.9, -1)])
    room_plates(p, (0,), [('1*09', 'z', 492.7, 24.2, 25.4, 1), ('1*15', 'z', 492.7, 11.8, 13.0, 1)])
    p.shuts((1, 2), 'z', 492.7, 0, 26, 1, 8.6)
    p.shuts(F3, 'z', 595.6, 0, 27, -1, 9)
    p.shuts(F3, 'x', -4.6, 494, 530, 1, 8.4)
    p.shuts(F3, 'x', -4.6, 547, 594, 1, 8.4)
    p.shuts(F3, 'x', -1.8, 497, 526, -1, 8.4)
    p.shuts(F3, 'x', -1.8, 562, 591, -1, 8.4)
    # 门厅（近似）：北面大门进，南面出到三合院
    p.room(0, 'lobby', 531.6, -14.1, 545.6, -4.6, sp=3.6, warm=True, fl=(STONE, (.70, .66, .60), .6), f=e1_lobby)
    p.door(0, 'x', -4.6, 532.6, 544.6, 'open')
    p.door(0, 'x', -14.1, 535.4, 541.8, 'ext', side=-1, h=3.0, canopy=False, steps=False)
    p.room(0, 'hall', 537.75, -1.8, 551.0, 5.05, f=lounge)
    p.door(0, 'x', -1.8, 542.0, 546.0, 'open')
    p.door(0, 'x', 5.05, 542.6, 545.4, 'ext', side=1)
    p.room((1, 2), 'hall', 537.75, -1.8, 551.0, 5.05, f=lounge)
    p.door((1, 2), 'x', -1.8, 541.0, 547.0, 'open')
    p.shuts((1, 2), 'x', -4.6, 531, 546, 1, 7)
    p.well(F3, 528.6, -1.8, 535.6, 8.3, 'n', 529.6, 531.8)
    p.well(F3, 552.0, -1.8, 559.0, 8.2, 'n', 553.0, 555.2)
    p.extra.append(e1_out)
    return p


def e1_lobby(s, o, R, r, y, H, rng):
    columns(o, R, (535.2, 542.0), (-11.0, -7.4), y, H, .55, STONE, (.74, .72, .68))
    sign(o, 'e1_hall', (r[0] + .13, y + 2.2, (r[1] + r[3]) / 2), (1, 0), .7, 5)
    for z in (-12.2, -6.2):
        item(o, 'plantpot', r[0] + .7, y, z, 0, hard=False)
        item(o, 'plantpot', r[2] - .7, y, z, 0, hard=False)


def lounge(s, o, R, r, y, H, rng):
    for x in (r[0] + 1.8, r[2] - 1.8):
        item(o, 'bench', x, y, r[3] - 1.0, 0, hard=False)
    for x in (r[0] + .5, r[2] - .5):
        item(o, 'plantpot', x, y, r[3] - .6, 0, hard=False)


def e1_out(s, o):
    """北面正门的门廊（全景 east_0099，2021-10-09）：两边各一根灰花岗大方柱，上面一道宽横梁，刻金字“第一教学楼”，
    横梁和墙之间是玻璃顶，门前平台和四级通宽台阶。中心对着樱花大道；玻璃顶位置照 2026-03-13 卫星图，高度是目测"""
    y, X = s.y0, 538.6
    GG = dict(C=(.60, .60, .59), **wallk(GRANITE))
    z0, z1, hw = -14.1, -20.4, 8.6                                       # 墙面、平台前沿、半宽
    gy = min(o.g.y1(X + d, z1 - 1.5) for d in (-8, 0, 8)) + K
    o.s.box('facade', (X, (gy + y) / 2 - .4, (z0 + z1) / 2), (2 * hw, y - gy + .8, z0 - z1), 0, C=(.66, .66, .65), **wallk(GRANITE))
    o.solid((X, (gy + y) / 2 - .4, (z0 + z1) / 2), (2 * hw, y - gy + .8, z0 - z1))
    n = max(2, math.ceil((y - gy) / .155))
    h = (y - gy) / n
    for i in range(n - 1):
        o.s.box('facade', (X, (gy - .5 + y - (i + 1) * h) / 2, z1 - (i + .5) * .36), (2 * hw, y - (i + 1) * h - gy + .5, .36), 0, C=(.70, .70, .69), **wallk(GRANITE))
    ze = z1 - (n - 1) * .36 - .3
    q = [(X - hw, y, z1 + .02), (X + hw, y, z1 + .02), (X + hw, gy - .03, ze), (X - hw, gy - .03, ze)]
    o.col.append(np.array([q[0], q[1], q[2], q[0], q[2], q[3]], float))
    for sg in (-1, 1):
        u = X + sg * (hw - .8)
        o.s.box('facade', (u, y + 2.7, z1 + .9), (1.5, 5.4, 1.5), 0, top=False, **GG)
        o.solid((u, y + 2.7, z1 + .9), (1.5, 5.4, 1.5))
        o.s.box('facade', (u, y + 6.1, (z0 + z1) / 2 + .55), (1.1, 1.0, z0 - z1 - 1.2), 0, bottom=True, **GG)
        v = X + sg * hw                                                   # 台阶两头也挡住，免得钻进去
        o.col.append(np.array([(v, y, z1), (v, gy, ze), (v, gy - .8, ze), (v, y, z1), (v, gy - .8, ze), (v, gy - .8, z1)], float))
    o.s.box('facade', (X, y + 6.4, z1 + .9), (2 * hw + .2, 2.0, 1.7), 0, bottom=True, **GG)
    o.s.box('flat', (X, y + 7.47, z1 + .9), (2 * hw + .5, .14, 2.0), 0, bottom=True, C=(.50, .50, .50, .7))
    sign(o, 'b_e1', (X, y + 6.4, z1 + .9 - .87), (0, -1), 1.15, 9)
    # 玻璃顶：三道主梁、七道次梁
    ya, d = y + 6.72, z0 - z1 - 1.9
    o.s.box('glass', (X, ya + .12, (z0 + z1) / 2 + .9), (2 * hw - 2.4, .03, d), 0, bottom=True)
    for i in range(8):
        x = X - hw + 1.5 + (2 * hw - 3.0) * i / 7
        o.s.box('flat', (x, ya, (z0 + z1) / 2 + .9), (.10, .20, d), 0, bottom=True, C=(.80, .81, .82, .4))
    for i in range(3):
        o.s.box('flat', (X, ya - .06, z1 + 2.4 + i * (d - .9) / 2), (2 * hw - 2.4, .12, .10), 0, bottom=True, C=(.80, .81, .82, .4))
    L.KEEP2.append(list(G.rect(X - hw - 1, ze - 2.5, X + hw + 1, z0)))


def teach2():
    """二教：长条主楼，中间走廊。做了 1、2 层"""
    p = Plan(271958257, 693, 131, -3.63)
    F2 = (0, 1)
    DD = (PAINT, (.52, .62, .70), 1.1)
    p.room(0, 'lobby', 656.65, 111.2, 660.7, 116.1, nowin=True)      # 西面紧贴少年班学院。正门在南面（全景 east_0082），北面这个是后门
    p.door(0, 'x', 107.8, 662.4, 666.2, 'ext', side=-1)
    p.door(0, 'z', 660.7, 111.6, 115.7, 'open')
    p.room(F2, 'lobby', 660.7, 107.8, 668.0, 117.4, f=lambda s, o, R, r, y, H, g: item(o, 'plantpot', r[0] + .6, y, r[1] + .6, 0, hard=False))
    p.door(F2, 'z', 668.0, 114.65, 117.35, 'open')
    p.room(F2, 'hall', 668.0, 114.6, 712.4, 117.4, f=bench_hall(), dado=DD)
    p.well(F2, 661.0, 117.4, 667.6, 124.7, 'n', 662.0, 664.0)
    p.lift = (667.92, 110.6, 'w', [(0, '一层'), (1, '二层')])
    C = dict(dado=DD)
    # 一层
    p.room(0, 'cls', 668.0, 107.8, 687.2, 114.6, f=classroom('w'), **C)
    p.room(0, 'cls', 687.2, 107.8, 706.5, 114.6, f=classroom('w'), **C)
    p.room(0, 'cls', 676.0, 117.4, 692.0, 124.7, f=classroom('w'), **C)
    room_plates(p, (0,), [('2*02', 'x', 114.6, 668.9, 670.1, 1), ('2*04', 'x', 114.6, 688.1, 689.3, 1), ('2*03', 'x', 117.4, 676.9, 678.1, -1)])
    p.room(0, 'lobby', 668.4, 117.4, 675.6, 124.7, nowin=True)        # 南门厅
    p.door(0, 'x', 124.7, 670.2, 673.8, 'ext', side=1, h=2.6, canopy=False)
    p.door(0, 'x', 117.4, 670.0, 674.0, 'open')
    p.shuts(0, 'x', 117.4, 692.6, 705.2, -1, 6, 'r_office')
    p.room(F2, 'hall', 706.5, 107.8, 712.4, 114.6, f=lambda s, o, R, r, y, H, g: item(o, 'plantpot', r[0] + .6, y, r[1] + .6, 0, hard=False))
    p.door(F2, 'x', 114.6, 707.0, 711.9, 'open')
    p.room(0, 'cls', 712.4, 104.6, 730.55, 115.7, f=classroom('e'), **C)
    room_plates(p, (0,), [('2*21', 'z', 712.4, 111.9, 113.5, -1)])
    # 二层
    for i, n in enumerate(('2*02', '2*04', '2*06', '2*08')):
        a = 668.0 + 38.5 / 4 * i
        p.room(1, 'cls', a, 107.8, a + 38.5 / 4, 114.6, f=classroom('w'), **C)
        room_plates(p, (1,), [(n, 'x', 114.6, a + .8, a + 1.9, 1)])
    w = 37.6 / 6
    for i, n in enumerate((None, '2*01', '2*03', '2*05', '2*07', '2*09')):
        a = 668.0 + w * i
        if n is None:
            p.room(1, 'cls', a, 117.4, a + w, 124.7, f=teacher_room)
            p.door(1, 'x', 117.4, a + .8, a + 1.9, 'wood', side=-1, key='r_rest')
        elif n == '2*01':
            p.door(1, 'x', 117.4, a + .8, a + 1.9, 'shut', side=-1, key='r2201')
        else:
            p.room(1, 'cls', a, 117.4, a + w, 124.7, f=classroom('w'), **C)
            room_plates(p, (1,), [(n, 'x', 117.4, a + .8, a + 1.9, -1)])
    # 连廊和附楼
    p.room(F2, 'hall', 705.6, 117.4, 709.7, 134.3, f=bench_hall('z'))
    p.door(F2, 'x', 117.4, 705.9, 709.5, 'open')
    p.room(F2, 'hall', 702.0, 134.3, 709.7, 141.4, f=lounge)
    p.door(F2, 'x', 134.3, 706.0, 709.3, 'open')
    p.room(F2, 'hall', 706.7, 141.4, 708.8, 147.7)
    p.door(F2, 'x', 141.4, 706.9, 708.7, 'open')
    p.room(F2, 'cls', 709.7, 134.1, 724.2, 145.9, f=classroom('e'), **C)
    p.room(F2, 'cls', 692.4, 147.7, 708.8, 160.0, f=classroom('w'), **C)
    for k, a, c in ((0, '2106', '2105'), (1, '2210', '2211')):
        p.door(k, 'z', 709.7, 136.2, 137.7, 'wood', side=-1, key='r' + a)
        p.door(k, 'x', 147.7, 707.0, 708.4, 'wood', side=-1, key='r' + c)
    return p


def teacher_room(s, o, R, r, y, H, rng):
    item(o, 'wtable', (r[0] + r[2]) / 2 + .4, y, r[3] - 2.4, 0)
    item(o, 'sofa', r[2] - .7, y, r[1] + 2.2, -math.pi / 2)
    item(o, 'plantpot', r[0] + .5, y, r[3] - .5, 0, hard=False)


def teach5():
    """五教：两条楼体夹一条狭长空间。做了一层；5105 按智慧教室布置"""
    p = Plan(265575547, 752, -205, -2.87)
    S = sorted((e for e in p.E if e[0] == 's'), key=lambda e: e[2])
    big = [e for e in S if e[3] - e[2] > 14]                         # 四间大教室
    lo = [e for e in S if 3 < e[3] - e[2] < 6]                      # 教室之间的间隔
    t = -203.4
    for e, n in zip(big, ('5*04', '5*03', '5*02', '5*01')):
        p.room(0, 'cls', e[2], t, e[3], e[1], f=classroom('w'), dado=(PAINT, (.60, .62, .60), 1.0))
        room_plates(p, (0,), [(n, 'x', t, e[2] + .9, e[2] + 2.3, -1)])
    x0, x1 = big[0][2], big[-1][3]
    p.room(0, 'lobby', x0, -209.9, x1, t, f=e5_hall, sp=4.6)
    top = min(e[1] for e in p.E if e[0] == 'n' and e[3] - e[2] > 5) if any(e[0] == 'n' and e[3] - e[2] > 5 for e in p.E) else -220.6
    for i, (n, f, kd) in enumerate((('5*05', smart('n'), 'smart'), ('5*06', classroom('n'), 'cls'), ('5*07', classroom('n'), 'cls'))):
        a = x0 + i * 10.2
        p.room(0, kd, a, top, a + 10.2, -209.9, f=f)
        room_plates(p, (0,), [(n, 'x', -209.9, a + 1.0, a + 2.3, 1)])
    p.shuts(0, 'x', -209.9, x0 + 32, x1 - 2, 1, 9, 'r_class')
    g = lo[-1]                                                      # 南面从最东的间隔进
    p.room(0, 'lobby', g[2], t, g[3], g[1])
    p.door(0, 'x', t, g[2] + .3, g[3] - .3, 'open')
    m = (g[2] + g[3]) / 2
    p.door(0, 'x', g[1], m - 1.5, m + 1.5, 'ext', side=1)
    g = lo[0]
    p.door(0, 'x', t, (g[2] + g[3]) / 2 - .7, (g[2] + g[3]) / 2 + .7, 'shut', side=-1, key='stair')
    return p


def e5_hall(s, o, R, r, y, H, rng):
    z = (r[1] + r[3]) / 2
    x = r[0] + 5
    i = 0
    while x < r[2] - 6:                                             # 中间一条花池和长椅，近似
        R.box(x, y, z - .5, x + 5.0, y + .45, z + .5, WOOD, (.60, .46, .32), solid=True)
        for d in (1.0, 2.5, 4.0):
            item(o, 'plantpot', x + d, y + .30, z, 0, hard=False)
        item(o, 'msofa', x + 6.3, y, z, math.pi / 2 * (i % 2 * 2 - 1), (.30, .46, .62))
        x += 8.5
        i += 1


GLS = (.06, .16, .13)
LCX, LCZ = (552.5, 563.4, 581.6), (228.0, 238.4)


ORG, PALE, SALM = (.74, .31, .14), (.80, .80, .78), (.80, .60, .48)


def library():
    """东区图书馆：二层大厅和英才书苑、三层借阅室、五层自习室"""
    p = Plan(284161541, 563, 231, -3.68)
    s_ = lambda x: next(e[1] for e in p.E if e[0] == 's' and e[2] <= x <= e[3])
    nz = lambda x: next(e[1] for e in p.E if e[0] == 'n' and e[2] <= x <= e[3])
    U = (1, 2, 3, 4)
    x0, x1 = 543.5, 592.4
    zs = s_(563)
    p.lib_z = zs
    # 南面照新闻网 2020-03 航拍：两翼是突出的浅红面砖大框，四跨四层，每跨三扇窗、白窗间墙；顶层浅灰退后；中间两座橙色塔楼高出屋面
    p.b['tone'] = lambda x, z: PALE if z > 246 else None
    wing = {'w': (512.9, 543.3), 'e': (582.2, 613.1)}

    def bays(w):
        a, c = wing[w]
        q = []
        for i in range(4):
            u, d = a + 1.1 + i * (c - a - 1.1) / 4, (c - a - 1.1) / 4 - 1.1
            for s0, s1 in ((.02, .24), (.29, .71), (.76, .98)):
                q.append((u + d * s0, u + d * s1, .85, 3.25))
        return q
    p.wing, p.bays = wing, bays
    WW, WE = (dict(bays=lambda sd, w=w: bays(w) if sd == 's' else None, tint=lambda sd: PALE if sd == 's' else ORG, layer=P_TILE) for w in 'we')
    GL = dict(win=(.12, 3.45), pane=1.3, frame=GLS, mg=.03, bw=3.4)
    A_ = (564.0, 228.6, 581.0, 237.8)                              # 中庭：有没有、多大都没查到平面图，近似
    p.room(1, 'lobby', x0, 222.0, x1, zs, f=lib_hall, sp=4.4, warm=True, chole=A_, **GL)
    p.room((2, 3), 'lobby', x0, 222.0, x1, zs, f=lib_lounge, sp=4.6, chole=A_, fhole=A_, **GL)
    p.room(4, 'lobby', x0, 222.0, x1, zs, f=lib_lounge, sp=4.6, fhole=A_, **GL)
    p.door(1, 'x', zs, 560.6, 565.4, 'ext', side=1, h=2.9, steps=False, canopy=False)
    p.well(U, 551.2, nz(554), 557.6, 222.0, 's', 552.2, 554.4)
    p.lift = (563.0, 221.92 + .16, 's', [(1, '二层 大厅'), (2, '三层 社科借阅'), (4, '五层 自习室')])
    p.shuts(U, 'x', 222.0, 567, 591, 1, 8, 'r_wc')
    # 西侧
    xw, ze = 510.75, s_(520)
    BK = dict(fl=(WOOD, (.72, .56, .38), .2), sp=4.6)
    zn = nz(520)
    p.room(1, 'book', xw, zn, x0, ze, f=yingcai, warm=True, **BK, **WW)
    p.door(1, 'z', x0, 231.0, 235.0, 'glass', side=1, key='lib_yc', sh=.55, h=2.8)
    p.room(4, 'study', xw, zn, x0, ze, f=study('n'), sp=4.6, **WW)
    p.door(4, 'z', x0, 231.0, 233.4, 'glass', side=1, key='lib_zxw', sh=.42)
    # 东侧
    xe = max(e[3] for e in p.E if e[0] == 's' and e[2] > 575 and e[3] - e[2] > 20)
    ze2 = s_(600)
    zn2 = nz(605)
    p.room(2, 'read', x1, zn2, xe, ze2, f=rows_books('n'), sp=4.6, **WE)
    p.door(2, 'z', x1, 231.0, 233.4, 'glass', side=-1, key='lib_sk', sh=.42)
    p.room(4, 'study', x1, zn2, xe, ze2, f=study('n'), sp=4.6, **WE)
    p.door(4, 'z', x1, 231.0, 233.4, 'glass', side=-1, key='lib_zxe', sh=.42)
    p.door(2, 'z', x0, 231.0, 233.0, 'shut', side=1, key='lib_skw', sh=.42)
    p.door(3, 'z', x0, 231.0, 233.0, 'shut', side=1, key='lib_wai', sh=.42)
    p.door(3, 'z', x1, 231.0, 233.0, 'shut', side=-1, key='lib_kj', sh=.42)
    p.door(1, 'z', x1, 231.0, 233.0, 'shut', side=-1, key='r_office')
    for w, ks, z in (('w', (2, 3), s_(520)), ('e', (1, 3), s_(600))):     # 没开放的几层：同样的窗，后面是黑的
        for k in ks:
            p.b.setdefault('cut', []).append(('s', z, wing[w][0], wing[w][1], p.yo(k), p.yo(k) + p.fh(k)))
    p.extra += [portico, lib_front]
    return p


def lib_hall(s, o, R, r, y, H, rng):
    """二层大厅：服务台、自助借还机、预约柜（有依据），摆放是近似"""
    x, z = 577.0, 225.6
    R.box(x - 4.2, y, z - .4, x + 4.2, y + 1.08, z + .4, WOOD, (.62, .46, .30), solid=True)
    o.s.box('flat', (x, y + 1.11, z), (8.7, .06, 1.0), 0, C=(.86, .86, .84, .3))
    sign(o, 'lib_desk', (x, y + 2.75, r[1] + .14), (0, 1), .6, 5)
    for i in range(4):                                              # 自助借还机
        u = 547.2 + i * 1.3
        if 551.0 < u < 555.6:
            continue
        o.s.box('flat', (u, y + .72, r[1] + .5), (.62, 1.44, .5), 0, C=(.84, .86, .88, .3))
        o.s.box('glow_white', (u, y + 1.22, r[1] + .76), (.40, .30, .02), 0)
        o.solid((u, y + .8, r[1] + .5), (.62, 1.6, .5))
    sign(o, 'lib_self', (548.0, y + 2.3, r[1] + .14), (0, 1), .34)
    for i in range(3):                                              # 预约柜
        item(o, 'locker', r[2] - .4, y, 236.6 + i * 1.9, -math.pi / 2, (.70, .78, .84))
    columns(o, R, LCX, LCZ, y, H, .6, STONE, (.80, .78, .74))
    bench_hall('z')(s, o, R, r, y, H, rng)
    for x in (568.0, 572.5, 577.0):                                 # 中庭底下的休息区
        R.box(x - 1.5, y + .005, 231.0, x + 1.5, y + .02, 235.4, CARPET, (.34, .42, .40))
        for d in (-1, 1):
            for z in (232.4, 234.0):
                item(o, 'msofa', x + d * 1.0, y, z, -d * math.pi / 2, (.80, .46, .20))
        item(o, 'rtable', x, y, 233.2, 0, hard=False)
    for x in (549.0, 554.0):                                        # 新书展台
        R.box(x - 1.3, y, 232.6, x + 1.3, y + .85, 233.8, WOOD, (.62, .46, .30), solid=True)
        for t in range(6):
            o.s.box('flat', (x - 1.05 + t * .42, y + .88, 233.2 + .22 * (t % 2 * 2 - 1)), (.26, .05, .36), .1 * (t % 3 - 1), C=((.60, .16, .12), (.14, .30, .50), (.20, .44, .30), (.80, .66, .30))[t % 4] + (.6,))
    for x in (563.0, 582.0):
        for z in (228.0, 238.4):
            item(o, 'plantpot', x + (.75 if x > 570 else -.75), y, z, 0, hard=False)
    for x, z in ((544.4, 242.2), (591.4, 242.2), (558.4, 242.3), (567.6, 242.3)):
        item(o, 'plantpot', x, y, z, 0, hard=False)


def lib_lounge(s, o, R, r, y, H, rng):
    columns(o, R, LCX, LCZ, y, H, .6, STONE, (.80, .78, .74))
    bench_hall('z')(s, o, R, r, y, H, rng)
    if y > s.y0 + s.yo(4):                                          # 中庭顶上的采光天窗
        for i in range(4):
            o.s.box('glow_white', (566.2 + i * 4.2, y + H - .03, 233.2), (3.6, .05, 8.4), 0, bottom=True, top=False)
            R.lamp(566.2 + i * 4.2, y + H - .5, 233.2, 22, DAY)
    for x in (548.0, 558.4, 568.0, 577.0, 587.0):
        item(o, 'wtable', x, y, 240.9, 0)
    for x in (549.0, 556.0, 587.0):
        for d in (-1, 1):
            item(o, 'msofa', x + d, y, 233.2, -d * math.pi / 2, (.34, .50, .62))
        item(o, 'rtable', x, y, 233.2, 0, hard=False)
    item(o, 'vend', 589.8, y, r[1] + .5, 0, (.8, .2, .2))


def yingcai(s, o, R, r, y, H, rng):
    """英才书苑：教材展示、教学研讨、出版社专区、报刊阅览（2013 年报道）。分区位置是近似"""
    x0, z0, x1, z1 = r
    for i, k in enumerate(('yc_book', 'yc_press', 'yc_paper', 'yc_talk')):
        sign(o, k, (x0 + 4 + i * 8.0, y + H - .42, 233.0), (0, 1), .42)
        sign(o, k, (x0 + 4 + i * 8.0, y + H - .42, 232.92), (0, -1), .42)
        for d in (-1.3, 1.3):
            o.s.box('flat', (x0 + 4 + i * 8.0 + d * .6, y + H - .1, 232.96), (.02, .24, .02), 0, C=(.3, .3, .3, .4))
    for z in np.arange(z0 + 2.2, 231.0, 2.3):                       # 北半：教材书架
        for t in range(16):
            x = x0 + 2.2 + t * 1.62
            if 8 <= t < 9 or x > x1 - 3.4:
                continue
            for d, yw in ((-.21, math.pi), (.21, 0.0)):
                item(o, 'shelfb', x, y, z + d, yw)
    for i in range(9):                                              # 南半：桌子
        for j in range(4):
            x, z = x0 + 2.4 + i * 3.15, 236.0 + j * 2.7
            if z > z1 - 1.0 or x > x1 - 3.2:
                continue
            item(o, 'wtable', x, y, z, 0)
    for z in np.arange(z0 + 1.6, z1 - 1, 1.8):                      # 西墙报刊架
        if not 231 < z < 234:
            item(o, 'shelfb', x0 + .35, y, z, math.pi / 2)
    columns(o, R, (519.0, 527.0, 535.0), (234.2,), y, H, .6, WOOD, (.66, .50, .34))


def portico(s, o):
    """南门厅：照 2015 年图书馆网站的外景照片。三层套叠的石框架，左右两部直上二层平台的大台阶，中间底层有门"""
    y1 = s.y0 + s.yo(1)
    ys = s.y0
    zs = s.lib_z
    cx = 563.0
    LG = dict(C=(.70, .70, .69), **wallk(GRANITE))
    ST = dict(C=(.76, .74, .70), **wallk(GRANITE))
    z1, z2 = zs + 2.9, zs + 10.2                                    # 平台外沿、台阶脚
    yb = min(o.g.y1(x, z2) for x in (cx - 8, cx + 8)) + K
    W = 7.0                                                         # 平台半宽
    o.s.box('facade', (cx, y1 - .16, (zs + z1) / 2), (W * 2, .32, z1 - zs), 0, bottom=True, **ST)
    o.solid((cx, y1 - .16, (zs + z1) / 2), (W * 2, .32, z1 - zs))
    n = math.ceil((y1 - yb) / .165)
    for sg in (-1, 1):
        a, c = sorted((cx + sg * 2.3, cx + sg * (W - .1)))
        m, w = (a + c) / 2, c - a
        for i in range(n):
            z = z2 + (z1 - z2) * (i + .5) / n
            h = yb + (y1 - yb) * (i + 1) / n
            o.s.box('facade', (m, h - .45, z), (w, .9, (z2 - z1) / n + .01), 0, bottom=True, **ST)
        q = [(a, yb - .02, z2 + .25), (c, yb - .02, z2 + .25), (c, y1, z1), (a, y1, z1)]
        o.col.append(np.array([q[0], q[1], q[2], q[0], q[2], q[3]], float))
        for u in (a, c):                                            # 两侧石栏板
            for i in range(6):
                f = (i + .5) / 6
                zz, hh = z2 + (z1 - z2) * f, yb + (y1 - yb) * f
                o.s.box('facade', (u, hh + .10, zz), (.22, 1.9, (z2 - z1) / 6 + .02), 0, **LG)
                o.solid((u, hh + .25, zz), (.22, 2.2, (z2 - z1) / 6))
        rail(o, cx + sg * W, zs + .05, cx + sg * W, z1, y1, glass=True)
    rail(o, cx - 2.2, z1, cx + 2.2, z1, y1, glass=True)
    # 平台下的底层门
    o.s.box('glass', (cx, ys + 1.35, zs + .10), (3.4, 2.5, .05), 0)
    for u in (-1.7, 0, 1.7):
        o.s.box('flat', (cx + u, ys + 1.35, zs + .12), (.08, 2.6, .08), 0, C=(.18, .19, .20, .4))
    sign(o, 'lib_1f', (cx, ys + 2.85, zs + .14), (0, 1), .34)
    # 三层框架，越往外越高、越宽
    for i, (hw, top, z, d) in enumerate(((8.6, 12.4, zs + 1.4, 2.4), (10.0, 14.0, zs + 3.3, 2.2), (11.4, 15.6, zs + 5.0, 2.0))):
        for sg in (-1, 1):
            x = cx + sg * hw
            g = o.g.y1(x, z) + K
            o.s.box('facade', (x, (g + yb + top) / 2 - .3, z), (1.5, yb + top - g + .6, d), 0, **LG)
            o.solid((x, yb + 3, z), (1.2, 9, d))
        o.s.box('facade', (cx, yb + top + .6, z), (hw * 2 + 1.5, 1.7, d), 0, bottom=True, **LG)
    # 花池
    for sg in (-1, 1):
        o.s.box('facade', (cx + sg * 5.6, y1 + .25, zs + .6), (1.8, .5, .7), 0, **ST)
        o.s.box('flat', (cx + sg * 5.6, y1 + .62, zs + .6), (1.6, .3, .5), 0, C=(.10, .24, .07, .9))
        o.solid((cx + sg * 5.6, y1 + .4, zs + .6), (1.8, .8, .7))
    # 门廊上方：一条玻璃带，再往上白墙板挂馆名
    o.s.box('facade', (563.15, ys + 22.4, zs + .06), (13.4, 6.4, .16), 0, C=(.90, .90, .88), **wallk(P_TILE))
    o.s.box('glass', (563.15, ys + 18.2, zs + .5), (13.4, 1.6, .06), 0)
    o.s.box('flat', (563.15, ys + 19.05, zs + .5), (13.4, .08, .1), 0, C=(.5, .52, .54, .3))
    sign(o, 'e_lib', (563.15, ys + 22.4, zs + .17), (0, 1), 2.6, 9)
    o.lights.append((cx, y1 + 3.0, zs + 1.5, 9, 1.1, 0))
    L.KEEP2.append(list(G.rect(cx - 13, zs, cx + 13, z2 + 2.5)))


PINK = (.86, .50, .46)


def lib_front(s, o):
    """图书馆南面的大框、塔楼。尺寸照航拍比例估"""
    Y = lambda k: s.y0 + s.yo(k)
    top = s.b['ytop']
    TL = lambda c: dict(C=c, **wallk(P_TILE))
    for w, open_ in (('w', (1, 4)), ('e', (2, 4))):
        a, c = s.wing[w]
        z = next(e[1] for e in s.E if e[0] == 's' and e[2] < (a + c) / 2 < e[3])
        for k in range(1, 5):
            if k in open_:
                continue
            skin(o, s.b, 's', z, a, c, Y(k), Y(k + 1), [], tint=PALE, layer=P_TILE)
            for u0, u1, h0, h1 in s.bays(w):
                m = (u0 + u1) / 2
                o.s.box('flat', (m, Y(k) + (h0 + h1) / 2, z + .02), (u1 - u0, h1 - h0, .04), 0, C=(.07, .09, .11, .12))
                n = 2 if u1 - u0 > 2 else 1
                for i in range(n + 1):
                    o.s.box('flat', (u0 + (u1 - u0) * i / n, Y(k) + (h0 + h1) / 2, z + .05), (.07, h1 - h0, .07), 0, C=(.20, .21, .22, .4))
                for h in (h0, h0 + 1.6, h1):
                    o.s.box('flat', (m, Y(k) + h, z + .05), (u1 - u0, .07, .07), 0, C=(.20, .21, .22, .4))
        d = (c - a - 1.1) / 4
        zc = z + .5
        for i in range(5):
            o.s.box('facade', (a + .55 + d * i, (Y(1) + Y(5)) / 2, zc), (1.1, Y(5) - Y(1), 1.0), 0, **TL(SALM))
        o.s.box('facade', ((a + c) / 2, Y(1) - .35, zc), (c - a, 1.1, 1.02), 0, bottom=True, **TL(SALM))
        o.s.box('facade', ((a + c) / 2, Y(5) + .35, zc), (c - a, 1.6, 1.02), 0, bottom=True, **TL(SALM))
        o.s.box('flat', ((a + c) / 2, Y(5) + 1.2, zc + .05), (c - a + .2, .14, 1.2), 0, bottom=True, C=(.88, .88, .86, .6))
        for i in range(5):                                          # 底层退在后面，框下面有柱子
            x = a + .55 + d * i
            g = o.g.y1(x, zc) + K
            o.s.box('facade', (x, (g + Y(1)) / 2 - .3, zc), (.8, Y(1) - g + .2, .8), 0, **TL(SALM))
            o.solid((x, g + 1.6, zc), (.8, 3.4, .8))
    for a, c, z, u in ((543.5, 556.2, 244.9, 552.8), (570.1, 582.0, 245.1, 573.5)):
        hi, zc = top + 4.6, z + .17
        for p, q in ((a, u - .45), (u + .45, c)):
            o.s.box('facade', ((p + q) / 2, (s.y0 + hi) / 2 - .4, zc), (q - p, hi - s.y0 + .8, .34), 0, **TL(ORG))
        lo = s.y0 - .8
        for k in range(1, 6):
            o.s.box('facade', (u, (lo + Y(k) + .9) / 2, zc), (.9, Y(k) + .9 - lo, .34), 0, **TL(ORG))
            o.s.box('flat', (u, Y(k) + 2.05, z + .06), (.9, 2.3, .1), 0, C=(.08, .10, .12, .15))
            lo = Y(k) + 3.2
        o.s.box('facade', (u, (lo + hi) / 2, zc), (.9, hi - lo, .34), 0, **TL(ORG))
        o.s.box('facade', ((a + c) / 2, (top - 1.4 + hi) / 2, z - 4.6), (c - a, hi - top + 1.4, 9.2), 0, **TL(ORG))
        o.s.box('facade', ((a + c) / 2, hi + .7, z - 5.0), (4.6, 1.6, 4.0), 0, **TL((.88, .88, .86)))


def canteen():
    """东区学生食堂楼：一层西北部是星座餐厅，中部是学生食堂；二层东苑餐厅、沁园春、东苑风味餐厅；三层蜗壳时光。

    各家在几层、在楼的哪一头照 2020-09 少年班学院学生会的示意图，星座餐厅在一楼 KeiTat 确认过(2026-12-23)。
    外墙红白面砖、北面直上二层的大台阶、学生餐厅的白门洞和蓝匾照招生网站 2024-11 的照片，朝哪边是推断。
    学生食堂外区只有窗口、没有桌椅，吃饭都在内区（入学指南）。东苑风味餐厅 2026-09-30 通知停业。门、楼梯、窗口的位置近似"""
    p = Plan(284161542, 697, 222, -3.98)
    p.b['tone'] = lambda x, z: PALE if z < 225.5 and x < 676.5 or 677 < x < 689.6 and z < 206 else None
    CR = dict(warm=True, dado=(WOOD, (.58, .40, .24), 1.0), sp=4.0)
    X0, X1 = 678.14, 689.7
    a = math.radians(-3.98)                       # 只有中间这条是三层：2026-03-13 卫星图的窄条屋面、学校三维地图都是这样
    p.b['rcut'] = [(697 + (x - 697) * math.cos(a) - (z - 222) * math.sin(a), 222 + (x - 697) * math.sin(a) + (z - 222) * math.cos(a)) for x, z in ((X0 - .5, 205.2), (X1 + .5, 205.2), (X1 + .5, 241.1), (X0 - .5, 241.1))]
    p.room(0, 'star', 660.19, 205.66, X0, 225.28, f=star, warm=True, sp=3.6, win=(.35, 3.2), mg=.06, frame=(.12, .09, .08), wl=(PAINT, (.93, .91, .87)), cl=(PAINT, (.94, .93, .91)), tint=PALE, layer=GRANITE)
    p.door(0, 'z', 660.19, 220.6, 222.8, 'ext', side=-1, cc=(.05, .24, .18, .5), key='xz', off=.06, sh=.9, sy=4.05, max=3.4)
    p.room(0, 'canteen', X0, 205.66, X1, 225.3, f=st_outer, **CR)
    p.room(0, 'canteen', 685.0, 225.3, X1, 232.0, **CR)
    p.room(0, 'canteen', X0, 232.0, X1, 240.63, f=st_gate, **CR)
    p.door(0, 'z', X0, 234.4, 238.4, 'ext', side=-1, canopy=False)
    p.room(0, 'canteen', X1, 206.5, 726.6, 246.4, f=st_inner, **CR)
    p.door(0, 'z', X1, 213.0, 223.0, 'open')
    p.well((0, 1, 2), X0, 225.3, 685.0, 232.0, 's', 679.4, 681.6)
    p.room(1, 'canteen', X0, 205.66, X1, 225.3, f=st_up, warm=True, sp=4.0, tint=PALE, layer=GRANITE)
    p.room(1, 'canteen', 685.0, 225.3, X1, 232.0, warm=True, sp=4.0)
    p.room((1, 2), 'canteen', X0, 232.0, X1, 240.63, f=st_gate, warm=True, sp=4.0)
    for k in (0, 1):
        for z in (225.3, 232.0):
            p.door(k, 'x', z, 685.1, 689.6, 'open')
    p.door(1, 'x', 205.66, 681.0, 685.6, 'ext', side=-1, steps=False, canopy=False)
    p.door(1, 'z', X1, 210.0, 212.8, 'shut', side=-1, key='dy_main', sh=.5, h=2.4)
    p.door(1, 'z', X1, 217.6, 220.0, 'shut', side=-1, key='qyc', sh=.5, h=2.4)
    p.door(1, 'z', X0, 213.0, 215.8, 'shut', side=1, key='dy_fw', sh=.5, h=2.4)
    p.room(2, 'canteen', 685.0, 225.3, X1, 232.0, warm=True, sp=4.0)
    p.room(2, 'canteen', X0, 205.66, X1, 225.3, f=st_tea, warm=True, sp=4.6, wl=(PAINT, (.90, .86, .76)), tint=PINK, layer=GRANITE)
    p.door(2, 'x', 232.0, 685.1, 689.6, 'open')
    p.door(2, 'x', 225.3, 686.0, 688.8, 'gap', key='wk', sh=.6, side=1)
    p.door(0, 'z', 734.0, 236.8, 238.2, 'shut', side=1, h=2.3)
    p.extra.append(st_out)
    return p


def st_out(s, o):
    """外面：北面大台阶、学生餐厅的白门洞、东侧科大糕点的门头"""
    y0, y1 = s.y0, s.y0 + s.yo(1)
    ST = dict(C=(.62, .61, .58), **wallk(GRANITE))
    BG = dict(C=(.82, .74, .60), **wallk(GRANITE))
    a, c, zw = 679.2, 687.4, 205.66
    m, w, zl = (a + c) / 2, c - a, zw - 2.0
    n0 = 29
    zf = zl - n0 * .31
    yb = min(o.g.y1(x, zf) for x in (a, m, c)) + K
    n = math.ceil((y1 - yb) / .155)
    zf = zl - n * .31
    o.s.box('facade', (m, (y1 + yb) / 2 - .3, (zw + zl) / 2), (w, y1 - yb + .6, zw - zl), 0, **ST)
    o.solid((m, (y1 + yb) / 2, (zw + zl) / 2), (w, y1 - yb, zw - zl))
    for i in range(n):
        h = yb + (y1 - yb) * (i + 1) / n
        z = zf + (zl - zf) * (i + .5) / n
        o.s.box('facade', (m, h - .45, z), (w, .9, (zl - zf) / n + .01), 0, bottom=True, **ST)
        o.s.box('flat', (m, h + .004, z - .13), (w, .012, .04), 0, C=(.30, .30, .29, .8))
    q = [(a, yb - .02, zf - .25), (c, yb - .02, zf - .25), (c, y1, zl), (a, y1, zl)]
    o.col.append(np.array([q[0], q[2], q[1], q[0], q[3], q[2]], float))
    for u in (a - .25, c + .25):                                    # 两侧米色砌块栏板，上面不锈钢扶手
        for i in range(40):
            f = (i + .5) / 40
            z, h = zf + (zl - zf) * f, yb + (y1 - yb) * f
            o.s.box('facade', (u, (h + yb) / 2 + .25, z), (.5, h - yb + 1.3, (zl - zf) / 40 + .02), 0, **BG)
            o.s.box('flat', (u, h + 1.05, z), (.06, .06, (zl - zf) / 40 + .12), 0, bottom=True, C=(.70, .71, .72, .2))
            o.solid((u, (h + yb) / 2 + .35, z), (.5, h - yb + 1.6, (zl - zf) / 40))
        o.s.box('facade', (u, (y1 + yb) / 2 + .4, (zw + zl) / 2), (.5, y1 - yb + 1.2, zw - zl), 0, **BG)
        o.solid((u, (y1 + yb) / 2 + .5, (zw + zl) / 2), (.5, y1 - yb + 1.3, zw - zl))
    sign(o, 'dy_gold', (m, y1 + 3.25, zw - .08), (0, -1), 1.05, 6)
    L.KEEP2.append(list(G.rect(a - 1, zf - 2.5, c + 1, zw)))
    # 学生餐厅：白门洞夹在两根红面砖柱中间，门上一块深蓝匾
    x = 678.14
    for z in (233.7, 239.1):
        o.s.box('facade', (x - .75, y0 + 1.75, z), (1.5, 4.1, .8), 0, C=PINK, **wallk(GRANITE))
        o.solid((x - .75, y0 + 1.75, z), (1.5, 4.1, .8))
        d = .42 if z < 236 else -.42
        o.s.box('facade', (x - .72, y0 + 1.55, z + d), (1.4, 3.7, .06), 0, C=(.93, .93, .91), **wallk(PAINT))
    o.s.box('facade', (x - .75, y0 + 3.95, 236.4), (1.5, .5, 6.2), 0, bottom=True, C=PINK, **wallk(GRANITE))
    o.s.box('facade', (x - .30, y0 + 3.2, 236.4), (.6, 1.0, 4.6), 0, bottom=True, C=(.93, .93, .91), **wallk(PAINT))
    sign(o, 'st_plate', (x - .64, y0 + 3.2, 236.4), (-1, 0), .86, 4)
    # 科大糕点
    x = 734.0
    o.s.box('flat', (x + .10, y0 + 3.0, 238.6), (.20, .95, 6.0), 0, bottom=True, C=(.03, .03, .04, .4))
    o.s.box('facade', (x + .05, y0 + 1.2, 240.3), (.10, 2.6, 2.9), 0, C=(.72, .30, .14), **wallk(GRANITE))
    o.s.box('glass', (x + .13, y0 + 1.55, 240.3), (.04, 1.1, 2.0), 0)
    sign(o, 'kdgd', (x + .22, y0 + 3.0, 238.6), (1, 0), .66, 4)


def st_gate(s, o, R, r, y, H, rng):
    for x in (r[0] + .7, r[2] - .7):
        item(o, 'plantpot', x, y, r[3] - .7, 0, hard=False)
    if y < s.y0 + 1:
        sign(o, 'canteen_in', (r[2] - .13, y + 2.9, 236.4), (-1, 0), .46)


def st_outer(s, o, R, r, y, H, rng):
    stalls(o, R, r[0] + .3, r[2] - .2, r[1], r[1] + 3.6, y, H, ('st_nr', 'st_mx', 'st_ts', 'st_sj'))
    sign(o, 'canteen_in', (r[2] - .13, y + 3.3, 211.6), (-1, 0), .40)
    o.spots.append(('food', 684.0, round(y, 2), round(r[1] + 4.7, 2), math.pi))


def st_inner(s, o, R, r, y, H, rng):
    stalls(o, R, r[0] + .2, r[2] - .2, r[1], r[1] + 4.0, y, H, ('st_kc', 'st_dl', 'st_sc', 'st_zs', 'st_zc'))
    columns(o, R, (698.5, 707.5, 717.0), (217.5, 226.5, 236.0), y, H, .55)
    # 打饭窗口到西门之间留一条走得开的过道：最北一排往南挪，西北角不摆（原来桌角会把人卡住）
    tables(o, (690.8, 217.0, 725.6, 245.0), y, 3.1, 2.75, skip=[(689, 212, 700.4, 220.6)] + [(x - 1.5, z - 1.4, x + 1.5, z + 1.4) for x in (698.5, 707.5, 717.0) for z in (217.5, 226.5, 236.0)] + [(689, 212, 692.5, 224)])
    sign(o, 'banner1', (r[2] - .13, y + 2.9, 232), (-1, 0), .7, 8)
    o.spots.append(('food', 708.0, round(y, 2), round(r[1] + 5.1, 2), math.pi))


def st_tea(s, o, R, r, y, H, rng):
    """三楼蜗壳时光茶餐厅（家长论坛 tid=62347 的照片，2020-08-03 上传）：木格栅吊顶中间一朵白色花形灯盘，北头和东边两面
    米黄大理石柜台，绿头白底的菜单屏，红字屏，黑桌面、深棕椅子。在三楼哪一头照三层只有这一条推断，菜名是推断"""
    x0, z0, x1, z1 = r
    RD, MB = (.40, .09, .07), (.86, .74, .55)
    xe = x1 - 2.3
    stalls(o, R, x0 + .3, xe - 1.9, z0, z0 + 3.0, y, H, ('wk_1', 'wk_2', 'wk_3'), col=RD, key_h=.52)
    sign(o, 'wk_led', ((x0 + xe - 1.6) / 2, y + min(3.15, H - .12), z0 + 2.84), (0, 1), .34, 5.6)
    R.box(xe - 1.8, y, z0 + 2.3, xe, y + 1.1, z0 + 3.0, STONE, MB)                       # 餐具回收处
    R.box(xe - 1.8, y + 2.2, z0 + 2.5, xe, y + H, z0 + 2.8, PAINT, (.90, .86, .76), bottom=True)
    o.solid((xe - .9, y + 1.3, z0 + 2.65), (1.8, 2.6, .7))
    sign(o, 'wk_hs', (xe - .9, y + 2.42, z0 + 2.83), (0, 1), .36, 1.6)
    zc = z0 + 11.0                                                                    # 东边一溜柜台
    R.box(xe, y, z0 + 2.3, xe + .7, y + 1.1, zc, STONE, MB)
    o.s.box('flat', (xe + .35, y + 1.12, (z0 + 2.3 + zc) / 2), (.8, .05, zc - z0 - 2.3), 0, C=(.90, .84, .70, .2))
    R.box(xe + .2, y + 2.35, z0 + 2.3, xe + .5, y + H, zc, WOOD, RD, bottom=True)
    R.box(xe, y, zc, x1, y + H, zc + .14, PAINT, (.90, .86, .76))
    o.solid((xe + .35, y + 1.3, (z0 + 2.3 + zc) / 2), (.7, 2.6, zc - z0 - 2.3))
    o.solid(((xe + x1) / 2, y + H / 2, zc + .07), (x1 - xe, H, .14))
    o.s.box('glass', (xe + .04, y + 1.55, (z0 + 2.3 + zc) / 2), (.02, .8, zc - z0 - 2.6), 0)
    for i, z in enumerate((z0 + 4.6, z0 + 8.6)):
        sign(o, 'wk_4' if i else 'wk_3', (xe + .17, y + 2.72, z), (-1, 0), .52, 2.8)
        R.lamp(xe - .6, y + 2.2, z, 6, WARM)
    for i in range(9):                                                                # 柜台上的瓶装饮料
        o.s.box('flat', (xe + .3, y + 1.27, zc - .6 - i * .24), (.10, .26, .10), 0, C=((.80, .12, .10, .3), (.86, .70, .12, .3), (.24, .52, .16, .3))[i % 3])
    # 吊顶：深色底、木格栅，正中一朵五瓣的白灯盘
    c, yb = ((x0 + xe) / 2, z0 + 11.2), y + H
    o.s.box('flat', (c[0], yb - .03, c[1]), (6.4, .04, 9.0), 0, bottom=True, C=(.05, .07, .10, .8))
    for i in range(27):
        o.s.box('facade', (c[0], yb - .15, c[1] - 4.3 + i * .33), (6.0, .16, .09), 0, bottom=True, C=(.72, .55, .36), **wallk(WOOD))
    P = [(c[0] + (1.62 + .30 * math.cos(5 * a)) * math.cos(a), c[1] + (1.62 + .30 * math.cos(5 * a)) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 50, endpoint=False)]
    v, t = G.triangulate(P)
    W = np.array([(q[0], yb - .46, q[1]) for q in v])
    T = []
    for k in np.asarray(t).reshape(-1, 3):
        T.append(tuple(k) if np.cross(W[k[2]] - W[k[0]], W[k[1]] - W[k[0]])[1] < 0 else tuple(k[::-1]))
    o.s.add('flat', W, (0, -1, 0), W[:, ::2], T, C=(.95, .95, .93, .6), at=c)
    for a, b in zip(P, P[1:] + P[:1]):
        n = (a[0] + b[0] - 2 * c[0], 0, a[1] + b[1] - 2 * c[1])
        d = math.hypot(n[0], n[2])
        n = (n[0] / d, 0, n[2] / d)
        o.s.quad('flat', *I.orient([(a[0], yb - .46, a[1]), (b[0], yb - .46, b[1]), (b[0], yb - .2, b[1]), (a[0], yb - .2, a[1])], n), n=n, C=(.95, .95, .93, .6))
    o.s.box('glow_warm', (c[0], yb - .475, c[1]), (1.5, .02, 1.1), 0, bottom=True)
    for i in range(5):
        a = 2 * math.pi * i / 5
        o.s.box('glow_warm', (c[0] + 1.5 * math.cos(a), yb - .475, c[1] + 1.5 * math.sin(a)), (.18, .02, .18), 0, bottom=True)
    R.lamp(c[0], yb - .9, c[1], 9, WARM)
    for z in (z0 + 5.6, z0 + 8.0, z0 + 10.4, z0 + 12.8, z0 + 15.2):
        for x in (x0 + 2.0, x0 + 5.6):
            wood_table(o, R, x, y, z, (.05, .045, .045), (.17, .10, .07))
            o.solid((x, y + .38, z), (2.4, .76, .84))
    item(o, 'plantpot', x0 + .7, y, z1 - .7, 0, hard=False)
    o.spots.append(('food', x0 + 4.0, round(y, 2), round(z0 + 3.9, 2), math.pi))


def st_up(s, o, R, r, y, H, rng):
    """二层过厅：东苑风味餐厅 2026-09-30 通知写明停业"""
    sign(o, 'dy_shut', (r[0] + .13, y + 1.6, 218.0), (1, 0), .7)
    for z in (208.0, 223.6):
        item(o, 'plantpot', r[0] + .7, y, z, 0, hard=False)


HD_A = (687.6, 289.6, 696.2, 303.4)          # 中庭


def activity():
    """学生活动中心：和食堂是两栋楼。进门是挑空中庭，二层一圈白栏板，正面“科大美食广场”红字（招生网站 2024-11 照片）；中庭尺寸近似"""
    p = Plan(267624861, 715, 294, -3.42)
    p.room(0, 'lobby', 684.3, 285.25, 700.0, 307.2, f=hd_lobby, chole=HD_A)
    p.room(1, 'lobby', 684.3, 285.25, 700.0, 307.2, f=hd_lobby, fhole=HD_A)
    p.door(0, 'z', 684.3, 294.0, 298.4, 'ext', side=-1, h=2.9)
    p.well((0, 1), 700.0, 286.0, 709.6, 292.4, 'w', 289.6, 291.8)
    p.room(1, 'canteen', 700.0, 293.0, 744.15, 319.15, f=plaza2, warm=True, sp=4.2, dado=(WOOD, (.58, .40, .24), 1.0))
    p.door(1, 'z', 700.0, 297.6, 303.4, 'gap', h=2.4)
    p.shuts(0, 'x', 285.25, 685, 699, 1, 6, 'r_office')
    p.door(0, 'z', 700.0, 298.0, 300.0, 'shut', side=-1, key='hd_shop', sh=.42)
    return p


def hd_lobby(s, o, R, r, y, H, rng):
    bench_hall('z')(s, o, R, r, y, H, rng)
    bench_hall('x')(s, o, R, r, y, H, rng)
    for z in (294.0, 298.0) if y < s.y0 + 1 else ():
        item(o, 'msofa', 692.0, y, z, 0, (.30, .44, .62))
        item(o, 'msofa', 693.1, y, z, 0, (.30, .44, .62))
    for z in (287.0, 305.6):
        item(o, 'plantpot', r[0] + .7, y, z, 0, hard=False)
    if y < s.y0 + 1:
        sign(o, 'ms_up', (r[2] - .13, y + 2.9, 290.7), (-1, 0), .46)
        item(o, 'bench', 688.0, y, r[1] + .8, 0, hard=False)
    else:
        a, b, c, d = HD_A
        for q in ((a - .1, b - .1, c + .1, b), (a - .1, d, c + .1, d + .1), (a - .1, b, a, d), (c, b, c + .1, d)):
            R.box(q[0], y - .5, q[1], q[2], y + 1.12, q[3], WTILE, (.90, .88, .84), bottom=True)
        sign(o, 'kdms', (r[2] - .13, y + 2.98, 300.5), (-1, 0), .62, 6)


def plaza2(s, o, R, r, y, H, rng):
    """美食广场：窗口名照入学指南（2022 年情况，现在换过一些）"""
    stalls(o, R, r[0] + 1.0, r[2] - .2, r[1], r[1] + 3.8, y, H, ('ms_ky', 'ms_yf', 'ms_tb', 'ms_xg', 'ms_xm', 'ms_bm', 'ms_tc', 'ms_gz'), col=(.46, .14, .10))
    columns(o, R, (709.0, 718.0, 727.0, 736.0), (303.6, 312.0), y, H, .55, WOOD, (.62, .46, .30))
    tables(o, (703.4, 300.6, 743.4, 318.6), y, 3.1, 2.8, skip=[(x - 1.4, z - 1.3, x + 1.4, z + 1.3) for x in (709.0, 718.0, 727.0, 736.0) for z in (303.6, 312.0)])
    sign(o, 'ms', (r[0] + .13, y + 2.9, 311.5), (1, 0), .6, 6)
    o.spots.append(('food2', 722.0, round(y, 2), round(r[1] + 4.9, 2), math.pi))


def wood_table(o, R, x, y, z, DK=(.30, .15, .09), CR=(.86, .83, .75)):
    """深木长桌，两边各三把米白椅"""
    R.box(x - 1.2, y + .70, z - .42, x + 1.2, y + .76, z + .42, WOOD, DK, bottom=True, gloss=.3)
    for u in (-1.1, 1.1):
        for v in (-.34, .34):
            o.s.box('flat', (x + u, y + .35, z + v), (.07, .70, .07), 0, top=False, C=(*DK, .5))
    for i in (-1, 0, 1):
        for d in (-1, 1):
            c = (x + i * .78, z + d * .72)
            o.s.box('flat', (c[0], y + .45, c[1]), (.46, .07, .44), 0, bottom=True, C=(*CR, .8))
            o.s.box('flat', (c[0], y + .74, c[1] + d * .23), (.48, .13, .06), 0, bottom=True, C=(*CR, .8))
            for u in (-.19, .19):
                o.s.box('flat', (c[0] + u, y + .40, c[1] + d * .20), (.04, .80, .04), 0, top=False, C=(*DK, .5))
                o.s.box('flat', (c[0] + u, y + .21, c[1] - d * .18), (.04, .42, .04), 0, top=False, C=(*DK, .5))
    o.solid((x, y + .4, z), (2.4, .8, 1.7))


def star(s, o, R, r, y, H, rng):
    """照 2024 年翻新照片：连续拱门隔出靠窗卡座，拱内铜色带灯带；深木长桌、米白椅；吊顶一圈绿纱帷幕；北面一排古铜色窗口"""
    x0, z0, x1, z1 = r
    stalls(o, R, x0 + .4, x1 - .2, z0, z0 + 2.4, y, H, ('xz_mian', 'xz_pan', 'xz_chao', 'xz_cai'), col=(.36, .20, .13), key_h=.5)
    zq, th = z1 - 3.1, .42
    CP, WL = (.62, .32, .17), (.93, .91, .87)
    n = 3
    a0, a1 = x0 + 4.2, x1
    w = (a1 - a0) / n
    for i in range(n):
        u0, u1 = a0 + w * i, a0 + w * (i + 1)
        c, hw = (u0 + u1) / 2, w / 2 - .32
        sp, ry = 1.35, 1.35                                         # 起拱高、矢高
        pt = [(c - hw, y), (c - hw, y + sp)] + [(c - hw * math.cos(t), y + sp + ry * math.sin(t)) for t in [math.pi * j / 12 for j in range(1, 12)]] + [(c + hw, y + sp), (c + hw, y)]
        for z, nz in ((zq, -1), (zq + th, 1)):
            for sg in (-1, 1):
                e = sorted((c + sg * hw, c + sg * w / 2))
                R.face('s' if nz < 0 else 'n', z, e[0], e[1], y, y + H, PAINT, WL)
            for (ax, ay), (bx, by) in zip(pt[1:-1], pt[2:-1]):
                R.quad([(ax, ay, z), (bx, by, z), (bx, y + H, z), (ax, y + H, z)], (0, 0, nz), PAINT, WL, step=4)
            for (ax, ay), (bx, by) in zip(pt, pt[1:]):              # 拱边的灯带
                d = math.dist((ax, ay), (bx, by))
                m = ((ax + bx) / 2, (ay + by) / 2)
                q = [(ax, ay, z + nz * .012), (bx, by, z + nz * .012)]
                k = .035
                nn = (-(by - ay) / d * k, (bx - ax) / d * k)
                o.s.quad('glow_warm', *I.orient([q[0], q[1], (bx + nn[0], by + nn[1], q[1][2]), (ax + nn[0], ay + nn[1], q[0][2])], (0, 0, nz)), n=(0, 0, nz))
        for (ax, ay), (bx, by) in zip(pt, pt[1:]):
            d = math.dist((ax, ay), (bx, by))
            nn = ((by - ay) / d, -(bx - ax) / d, 0)
            R.quad([(ax, ay, zq), (bx, by, zq), (bx, by, zq + th), (ax, ay, zq + th)], nn, METAL, CP, step=4, glow=.10)
        for sg in (-1, 1):
            o.solid((c + sg * (w / 2 - .16), y + H / 2, zq + th / 2), (.32, H, th))
        if i:                                      # 矮木栏和绿萝
            R.box(c - hw, y, zq + .1, c + hw, y + .78, zq + .32, SLAT, (.68, .58, .46), solid=True)
            for u in np.arange(c - hw + .15, c + hw, .22):
                o.s.box('flat', (u, y + .92, zq + .21), (.05, .28, .05), 0, C=(.52, .38, .26, .5))
            o.s.box('flat', (c, y + 1.08, zq + .21), (hw * 2, .06, .14), 0, bottom=True, C=(.52, .38, .26, .5))
            for d in (-1, 1):
                o.put('plantpot', c + d * hw * .6, y + 1.08, zq + .21, 0, .42)
    for i in range(8):                                              # 靠窗卡座：深木桌，两侧灰沙发
        c = a0 + 1.6 + i * 3.5
        if c > x1 - 1.6:
            break
        R.box(c - .62, y + .70, z1 - 1.75, c + .62, y + .75, z1 - .35, WOOD, (.38, .20, .12), bottom=True)
        R.box(c - .06, y, z1 - 1.1, c + .06, y + .70, z1 - .98, METAL, (.2, .2, .2), top=False)
        o.solid((c, y + .38, z1 - 1.05), (1.24, .76, 1.4))
        for d in (-1, 1):
            for z in (z1 - .60, z1 - 1.52):
                item(o, 'msofa', c + d * 1.25, y, z, -d * math.pi / 2, (.42, .43, .45))
    # 大厅长桌
    for i in range(5):
        for j in range(5):
            x, z = x0 + 1.9 + i * 3.5, z0 + 4.7 + j * 2.45
            if x < x1 - 1.3 and z < zq - 1.5:
                wood_table(o, R, x, y, z)
    # 椭圆绿纱帷幕，两层
    c = ((x0 + x1) / 2, z0 + 7.6)
    for k, (ra, rb, h) in enumerate(((7.2, 2.6, .62), (6.7, 2.2, .5))):
        N = 40
        P = [(c[0] + ra * math.cos(2 * math.pi * t / N), c[1] + rb * math.sin(2 * math.pi * t / N)) for t in range(N)]
        for p, q in zip(P, P[1:] + P[:1]):
            m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            o.s.box('flat', (m[0], y + H - h / 2 - .02, m[1]), (math.dist(p, q) + .02, h, .012), math.atan2(q[1] - p[1], q[0] - p[0]), bottom=True, C=(.10 + .05 * k, .36 + .1 * k, .27 + .06 * k, .7))
            if k == 0:
                o.s.box('glow_warm', (m[0], y + H - .03, m[1]), (math.dist(p, q), .03, .05), math.atan2(q[1] - p[1], q[0] - p[0]), bottom=True)
    o.spots.append(('food2', round((x0 + x1) / 2, 2), round(y, 2), round(z0 + 3.4, 2), math.pi))


def lihua():
    """理化大楼：门厅和十层地学展厅（学院网站写了十层有一百多平方米的展厅，布置没找到照片）"""
    p = Plan('理化大楼', 594, 654, -3.98)
    zn, zs = min(q[1] for q in p.P), max(q[1] for q in p.P)
    p.room(0, 'lobby', 584.0, zn, 606.0, zs, f=lh_lobby, sp=4.0, fl=(STONE, (.66, .64, .62), .7), win=(.2, 3.5), mg=.05, pane=1.3, wl=(STONE, (.80, .78, .74)))
    p.door(0, 'x', zn, 592.4, 597.4, 'ext', side=-1, h=2.9)
    p.room(9, 'show', 584.0, zn, 606.0, zs, f=lh_show, board='s', sp=4.0, wl=(PAINT, (.20, .24, .32)), cl=(PAINT, (.14, .15, .17)), amb=.18, warm=True)
    p.lift = (605.90, zs - 4.0, 'w', [(0, '一层 门厅'), (9, '十层 地学展厅')])
    p.shuts(0, 'z', 584.0, zn + 5, zs - 1, 1, 6, 'r_lab')
    p.shuts(9, 'z', 584.0, zn + 5, zs - 1, 1, 6, 'r_lab')
    p.door(0, 'x', zs, 594.0, 596.4, 'shut', side=-1, key='stair')
    return p


def lh_lobby(s, o, R, r, y, H, rng):
    columns(o, R, (589.5, 600.5), (r[1] + 5.0, r[3] - 4.4), y, H, .7, STONE, (.72, .70, .66))
    sign(o, 'lh_wall', ((r[0] + r[2]) / 2, y + 2.6, r[3] - .14), (0, -1), .8, 9)
    R.box(586.4, y, r[3] - 3.6, 591.0, y + 1.05, r[3] - 2.9, WOOD, (.46, .34, .24), solid=True)
    for x in (586.0, 604.0):
        item(o, 'plantpot', x, y, r[1] + 1.0, 0, hard=False)
    for i in range(3):
        item(o, 'msofa', 597.0 + i * 1.3, y, r[3] - 1.1, math.pi, (.24, .30, .38))


def lh_show(s, o, R, r, y, H, rng):
    """展柜、岩石标本、地球剖面：内容是自编的示意"""
    sign(o, 'dx_t', ((r[0] + r[2]) / 2, y + H - .55, r[3] - .14), (0, -1), .62, 8)
    COL = ((.56, .28, .20), (.32, .40, .34), (.62, .56, .44), (.24, .25, .29), (.70, .62, .50), (.44, .32, .46))
    k = 0
    for z in (r[1] + 4.0, r[1] + 7.6, r[1] + 11.0):
        for x in np.arange(r[0] + 3.2, r[2] - 3.4, 3.2):
            if abs(x - (r[0] + r[2]) / 2) < 1.4 and z == r[1] + 7.6:
                continue
            R.box(x - .8, y, z - .35, x + .8, y + .82, z + .35, PAINT, (.88, .88, .86))
            o.solid((x, y + .75, z), (1.6, 1.5, .7))
            o.s.box('glass', (x, y + 1.08, z), (1.56, .50, .66), 0)
            for d in (-.45, 0, .45):
                c = COL[k % 6]
                k += 1
                h = rng.uniform(.10, .22)
                o.s.box('flat', (x + d, y + .82 + h / 2, z), (rng.uniform(.2, .32), h, rng.uniform(.16, .3)), rng.uniform(0, 1.5), C=c + (.9,))
            R.lamp(x, y + 2.0, z, 3.5, WARM)
    c = ((r[0] + r[2]) / 2, r[1] + 7.6)                             # 地球剖面：一圈圈同心柱
    for i, (ra, h, cl) in enumerate(((1.15, .30, (.16, .34, .52)), (.95, .42, (.52, .30, .16)), (.70, .54, (.74, .34, .10)), (.42, .66, (.92, .62, .16)))):
        for t in range(10):
            a = math.pi * t / 10
            o.s.box('flat', (c[0], y + h / 2, c[1]), (ra * 2, h, ra * .32), a, C=cl + (.6,))
    o.solid((c[0], y + .5, c[1]), (2.1, 1.0, 2.1))
    for x in (r[0] + 5.5, r[0] + 11, r[2] - 5.5):
        for j, h in enumerate((.35, .5, .3, .45, .4)):              # 地层柱挂图
            o.s.box('flat', (x, y + .8 + sum((.35, .5, .3, .45, .4)[:j]) + h / 2, r[3] - .12), (1.5, h - .01, .04), 0, C=COL[(j + int(x)) % 6] + (.8,))


def plans():
    """盖楼之前：归整轮廓、在外墙上开洞"""
    for f in (teach1, teach2, teach5, library, canteen, activity, lihua):
        p = f()
        p.cuts()
        PLANS.append(p)


def build(o):
    for p in PLANS:
        p.build(o)
