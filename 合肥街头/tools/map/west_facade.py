"""西校区几栋楼的外立面细节。样子照“步行丈量中国科大-校内篇001-西校区”（2021-07-20 拍，
http://www.ustcjz.cn/forum.php?mod=viewthread&tid=64760 ，真实较旧），位置照 2026-03-13 卫星图。照片只看不用，尺寸按比例估"""
import math
import random
import numpy as np
import geo as G
import layout as L
from build import GRANITE, BRICK, TILE, METAL, CONC
from builds import band, edges
from east_ext import eds
from hero import wallk, sign, K
from monument import tube

WT = (.90, .90, .88, .6)


def bld(name, near=None):
    q = [b for b in L.BLD if b['name'] == name]
    return min(q, key=lambda b: math.dist(np.mean(b['p'], 0), near)) if near else q[0]


def fanghua(o):
    """芳华餐厅：褐红面砖，西北角外挂一个白框、木色竖条的楼梯间，一跑白栏板楼梯往西下到地面。
    照片没写是哪栋；按拍照先后（2 分多钟后到信院草坪）、卫星图的凹角和入学指南“B 区二楼为芳华”认定是东南的这座食堂"""
    b = bld('西区研究生食堂')
    y = o.g.y1(-458, 219) + K
    fl = max(b['y0'] + 4.4, y + 3.6)
    x0, x1, z0, z1 = -457.9, -453.1, 216.6, 221.7
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    o.s.box('flat', (cx, fl - .15, cz), (x1 - x0, .34, z1 - z0), 0, bottom=True, C=WT)
    o.solid((cx, fl - .15, cz), (x1 - x0, .34, z1 - z0))
    o.s.box('flat', (cx, fl + 3.7, cz), (x1 - x0 + .2, .36, z1 - z0 + .2), 0, bottom=True, C=WT)
    for x, z in ((x0 + .15, z0 + .15), (x0 + .15, z1 - 2.2), (x1 - .15, z0 + .15)):
        o.s.box('flat', (x, (fl + 3.6 + y) / 2, z), (.3, fl + 3.6 - y, .3), 0, C=WT)
        o.solid((x, (fl + 3.6 + y) / 2, z), (.3, fl + 3.6 - y, .3))
    WD = (.80, .62, .28, .35)
    n = 7
    for i in range(n):
        o.s.box('flat', (x0 + .6 + i * (x1 - x0 - 1.2) / (n - 1), fl + 1.75, z0 + .12), (.16, 3.5, .26), 0, C=WD)
    for i in range(5):
        o.s.box('flat', (x0 + .12, fl + 1.75, z0 + .5 + i * .5), (.26, 3.5, .16), 0, C=WD)
    o.s.box('glass', (cx, fl + 1.75, z0 + .3), (x1 - x0 - .5, 3.4, .05), 0)
    o.solid((cx, fl + 1.2, z0 + .2), (x1 - x0, 2.4, .3))
    m = 18                                                           # 楼梯
    run, w = 9.2, 3.2
    zc = z1 - 1.7
    for i in range(m):
        h = y + (fl - y) * (m - i) / (m + 1)
        x = x0 - run * (i + .5) / m
        o.s.box('flat', (x, h - .09, zc), (run / m + .03, .18, w), 0, bottom=True, C=(.70, .70, .68, .8))
        for s in (-1, 1):
            o.s.box('flat', (x, h + .38, zc + s * (w / 2 + .07)), (run / m + .03, 1.25, .14), 0, bottom=True, C=WT)
            o.solid((x, h + .38, zc + s * (w / 2 + .07)), (run / m + .03, 1.25, .14))
    q = [(x0 - run - .2, y - .02, zc - w / 2), (x0 - run - .2, y - .02, zc + w / 2), (x0, fl + .02, zc + w / 2), (x0, fl + .02, zc - w / 2)]
    o.col.append(np.array([q[0], q[2], q[1], q[0], q[3], q[2]], float))      # 走的是斜面
    o.solid((cx, fl + .55, z1 - .08), (x1 - x0, 1.1, .14))
    o.s.box('flat', (cx, fl + .5, z1 - .08), (x1 - x0, 1.1, .14), 0, C=WT)
    o.s.box('flat', (x0 - run - .1, y + .45, zc - w / 2 - .07), (.3, 1.1, .16), 0, C=WT)
    e = min(eds(G.pos(b['p']), lambda e: e.nn[1] < -.8 and e.d > 6), key=lambda e: math.dist(e.P(e.d / 2), (-457.5, 221.8)))
    c = e.P(min(max(e.u(-460.6, 221.8), 1), e.d - 1), .07)
    sign(o, 'fanghua', (c[0], b['y0'] + 7.0, c[1]), e.nn, 3.4)


def fire(o):
    """火灾科学国家重点实验室主楼：浅灰褐条砖，南面一道银灰大门头；西边一道矮墙刻着名字"""
    b = bld('火灾科学国家重点实验室主楼')
    e = max(eds(G.pos(b['p']), lambda e: e.nn[1] > .8), key=lambda e: e.d)
    y = o.g.y1(*e.P(e.d / 2, 2)) + K
    u = e.u(e.P(e.d)[0] if e.P(e.d)[0] > e.P(0)[0] else e.P(0)[0], e.P(0)[1])
    u = min(max(u - 5.2 if u > e.d / 2 else u + 5.2, 4.4), e.d - 4.4)
    e.box(o, u - 4.2, u + 4.2, y + 3.5, y + 4.9, 2.7, (.72, .73, .74, .35), bottom=True)
    c = e.P(u, 2.73)
    sign(o, 'fire', (c[0], y + 4.2, c[1]), e.nn, .82, 7.6)
    for s in (-1, 1):
        e.st(o, u + s * 3.3 - .45, u + s * 3.3 + .45, y - .3, y + 3.5, 2.3, (.74, .70, .64), GRANITE)
        e.solid(o, u + s * 3.3 - .45, u + s * 3.3 + .45, y, y + 3.5, 2.3)
    e.box(o, u - 2.7, u + 2.7, y + .1, y + 3.3, .06, (.07, .09, .10, .1), off=.05)
    for x in (-1.35, 0, 1.35):
        e.box(o, u + x - .04, u + x + .04, y + .1, y + 3.3, .1, (.62, .64, .66, .3), off=.05)
    band(o, G.pos(b['p']), b['ytop'] - .1, b['ytop'] + .25, .25, WT)


def ktx(o):
    """反场箍缩磁约束聚变实验室（科大一环）：朝东。照学校实景地图机位 25（2021-10-13，真实较旧）：
    南边长厅：南头凸出一道框，里面浅灰名牌墙，高处一排横窗，挨着北楼一扇白卷帘门、白雨棚；
    北楼：二三层两大块玻璃夹一条百叶，底层南头是架空门洞和伸缩门，北边三扇小窗；门前一整排台阶，北头接坡道花池"""
    from east_ext import stairs
    from west_gates import folded
    R_, SV, GL = (.72, .30, .18), (.80, .81, .81, .5), (.16, .25, .30, .10)
    b, n = bld('大型反场箍缩实验装置'), bld('反场箍缩实验室北楼')
    e = max(eds(G.pos(b['p']), lambda e: e.nn[0] > .8), key=lambda e: e.d)          # 从外面（东边）看，左手是南
    f = max(eds(G.pos(n['p']), lambda e: e.nn[0] > .8), key=lambda e: e.d)
    fy = max(o.g.y1(*f.P(u, 5)) for u in (0, f.d / 2, f.d)) + K + .85                # 台阶上面的地坪
    y = min(o.g.y1(*e.P(u, 1)) for u in (2, 14)) + K
    top = b['ytop']
    # 名牌墙
    e.st(o, .6, 15.4, y - .3, y + 4.5, .9, R_, BRICK)
    e.solid(o, .6, 15.4, y, y + 4.5, .9)
    e.st(o, 1.1, 14.9, y + .1, y + 4.0, .06, (.78, .77, .74), CONC, .9)
    c = e.P(8.0, .985)
    sign(o, 'ktx', (c[0], y + 2.95, c[1]), e.nn, .95, 11.4)
    sign(o, 'ktx_e', (c[0], y + 1.95, c[1]), e.nn, .62, 8.0)
    for i in range(5):                                                               # 高窗
        u = 2.6 + i * (e.d - 5.2) / 4
        e.box(o, u - 1.9, u + 1.9, top - 2.7, top - 1.5, .05, (.10, .13, .15, .15), off=.03)
        e.box(o, u - .8, u + .8, top - 2.7, top - 1.5, .07, (.62, .62, .60, .6), off=.03)
        e.box(o, u - 2.0, u + 2.0, top - 2.85, top - 2.7, .16, SV)
    for u in (.35, 16.4):
        e.box(o, u - .06, u + .06, y + .2, top, .14, (.66, .58, .54, .5))
    a, d = e.d - 6.4, e.d - 1.6                                                      # 卷帘门
    e.box(o, a, d, fy, fy + 4.0, .07, SV, off=.03)
    for k in range(12):
        e.box(o, a, d, fy + .32 * k + .28, fy + .32 * k + .31, .09, (.62, .63, .63, .5), off=.03)
    e.box(o, a - 1.2, d + 1.4, fy + 4.35, fy + 4.6, 1.7, (.74, .72, .68, .8), bottom=True)
    # 北楼
    t2 = n['ytop']
    h1 = fy + 3.5
    f.st(o, 0, f.d, h1 - .1, h1 + .8, .55, R_, BRICK)
    f.st(o, 0, f.d, t2 - 1.0, t2 + .3, .55, R_, BRICK)
    for u0, u1, gl in ((.7, 5.3, 1), (5.3, 7.7, 0), (7.7, f.d - .5, 1)):
        f.box(o, u0, u1, h1 + .8, t2 - 1.0, .42, GL if gl else (.60, .59, .56, .6))
        if gl:
            m = max(2, round((u1 - u0) / 1.35))
            for i in range(m + 1):
                u = u0 + (u1 - u0) * i / m
                f.box(o, u - .035, u + .035, h1 + .8, t2 - 1.0, .47, (.36, .38, .40, .35))
            for i in range(1, 6):
                h = h1 + .8 + (t2 - 1.8 - h1) * i / 6
                f.box(o, u0, u1, h - .03, h + .03, .47, (.36, .38, .40, .35), bottom=True)
        else:
            for i in range(24):
                h = h1 + .8 + (t2 - 1.8 - h1) * i / 24
                f.box(o, u0, u1, h, h + .06, .46, (.44, .43, .41, .6), bottom=True)
    for u in (.35, 5.3, 7.7, f.d - .25):
        f.st(o, u - .3, u + .3, h1 + .7, t2 - .9, .55, R_, BRICK)
    f.box(o, .7, 5.6, fy, h1 - .1, .06, (.10, .07, .06, .8), off=.02)                # 架空门洞，里面暗
    f.box(o, 1.6, 3.4, fy + .1, fy + 2.5, .08, (.30, .34, .34, .2), off=.02)
    f.st(o, 0, .75, fy - .8, h1, .5, R_, BRICK)
    f.st(o, 5.6, 6.3, fy - .8, h1, .3, R_, BRICK)
    c = f.P(3.1, .75)
    folded(o, c, f.yaw, 12)
    for u in (7.6, 9.6, 11.4):
        f.box(o, u - .55, u + .55, fy + .9, fy + 2.5, .06, (.10, .12, .14, .15), off=.02)
        f.box(o, u - .55, u + .55, fy + 2.5, h1 - .1, .07, (.86, .86, .84, .7), off=.02)
    # 平台连着台阶：从卷帘门前一直到北楼门洞，北头一个石墩、一条矮挡墙带花池
    dn = abs(f.P(0)[0] - e.P(0)[0])
    e.st(o, e.d - 9.0, e.d + .1, fy - 1.6, fy, dn, (.70, .68, .64), GRANITE)
    e.solid(o, e.d - 9.0, e.d + .1, fy - 1.6, fy - .02, dn)
    from east_ext import Ed
    A, B = f.P(-9.0), f.P(6.4)
    w = Ed(A, B, f.t, f.nn, math.dist(A, B))
    stairs(o, w, 0, w.d, fy, 3.7, (.66, .65, .62))
    f.st(o, 6.4, 7.1, fy - 1.5, fy + .55, 3.7, (.62, .61, .58), GRANITE)
    f.solid(o, 6.4, 7.1, fy - 1.5, fy + .55, 3.7)
    f.st(o, 7.1, f.d - .2, fy - 1.5, fy - .1, .3, (.62, .61, .58), GRANITE, off=1.6)
    f.solid(o, 7.1, f.d - .2, fy - 1.5, fy - .1, .3, 1.6)
    for i in range(5):
        c = f.P(7.7 + i * .95, 2.5)
        o.put('bush', c[0], o.g.y1(*c) + K, c[1], i * 1.3, (1.0, .7, 1.0), (.85, 1.0, .8))


def ledges(o):
    """电学楼、力学楼：褐色马赛克墙，每层一道白色窄台，上面一排空调外机"""
    rng, n = random.Random(77), 0
    for nm in ('第三教学楼A、B楼', '第三教学楼C楼', '电三楼', '电二楼', '电一楼', '电四楼', '力一楼', '力二楼', '力三楼', '力四楼'):
        b = bld(nm)
        y, top, f = b['y0'], b['ytop'], b['n']
        fh = (top - y) / f
        for a, c, t, nn, d in edges(G.pos(b['p'])):
            if d < 11:
                continue
            yaw = math.atan2(t[1], t[0])
            m = ((a[0] + c[0]) / 2 + nn[0] * .3, (a[1] + c[1]) / 2 + nn[1] * .3)
            for k in range(1, f):
                h = y + k * fh - .12
                o.s.box('flat', (m[0], h, m[1]), (d - 1.2, .16, .6), yaw, bottom=True, C=(.70, .67, .62, .85))
                u = 1.6
                while u < d - 1.6:
                    if rng.random() < .62:
                        q = (a[0] + t[0] * u + nn[0] * .32, a[1] + t[1] * u + nn[1] * .32)
                        o.put('ac', q[0], h + .07, q[1], math.atan2(nn[0], nn[1]), 1, (rng.uniform(.88, 1),) * 3)
                        n += 1
                    u += 3.4
    return n


def bands(o):
    """7–11 号宿舍之间白裙楼的红横带"""
    for b in L.BLD:
        if b['name'] == '宿舍裙楼':
            for h in (b['ytop'] - .5, b['y0'] + 4.15):
                band(o, G.pos(b['p']), h, h + .32, .08, (.58, .27, .22, .8))


WING = [(640, 420), (560, 440), (400, 505), (200, 590), (50, 655), (130, 672), (195, 700), (130, 770), (40, 885), (-60, 1080), (60, 1112), (200, 1112), (330, 1000), (385, 885), (400, 760), (487, 755), (482, 600), (540, 510), (600, 455)]
BIRD = [(600, 440), (720, 412), (790, 420), (835, 445), (780, 360), (700, 290), (545, 255), (640, 250), (740, 268), (830, 310), (790, 262), (700, 238), (800, 212), (900, 205), (1000, 220), (1165, 262), (1090, 280), (960, 300), (915, 330), (935, 400), (980, 510), (1050, 590), (1075, 680), (1060, 770), (1000, 850), (900, 880), (800, 850), (745, 790), (745, 720), (800, 680), (800, 740), (830, 770), (880, 755), (920, 700), (935, 640), (905, 560), (850, 500), (780, 470), (700, 465), (620, 480)]
CURL = [(470, 340), (480, 300), (560, 350), (622, 430), (575, 437), (540, 365)]


def plate(o, c, y, q, z0, z1, C):
    """照片上描的轮廓（像素，260 像素约 1 米）→ 立着的厚板。人站在北边往南看，照片右边是西"""
    P = G.pos([((u - 533) / 260, (1112 - v) / 260) for u, v in q])
    v, t = G.triangulate(P)
    for z, nz in ((z0, -1), (z1, 1)):
        W = np.array([(c[0] - a, y + b, c[1] + z) for a, b in v])
        T = []
        for k in np.asarray(t).reshape(-1, 3):
            nn = np.cross(W[k[2]] - W[k[0]], W[k[1]] - W[k[0]])
            T.append(tuple(k) if nn[2] * nz >= 0 else tuple(k[::-1]))
        o.s.add('flat', W, (0, 0, nz), W[:, :2], T, C=C, at=c)
    m = np.mean(P, 0)
    for a, b in zip(P, P[1:] + P[:1]):
        W = np.array([(c[0] - a[0], y + a[1], c[1] + z0), (c[0] - b[0], y + b[1], c[1] + z0), (c[0] - b[0], y + b[1], c[1] + z1), (c[0] - a[0], y + a[1], c[1] + z1)])
        n = np.array((-(b[1] - a[1]), -(b[0] - a[0]), 0.0))                   # 轮廓逆时针时朝外
        n = n / max(np.linalg.norm(n), 1e-6)
        nn = np.cross(W[2] - W[0], W[1] - W[0])
        T = [(0, 1, 2), (0, 2, 3)] if np.dot(nn, n) >= 0 else [(0, 2, 1), (0, 3, 2)]
        o.s.add('flat', W, n, W[:, :2], T, C=C, at=c)


def phoenix(o):
    """特种实验楼北边圆形小广场上的红色雕塑：一只回头的凤鸟，尾羽拖在左边，站在一块圆石上；名字不详（2021-07-20 照片）"""
    x, z = -881, 3
    y = o.g.y1(x, z) + K
    ST = dict(C=(.50, .40, .34), **wallk(GRANITE))
    for w, h0, h1 in ((6.0, -.2, .18), (5.0, .18, .36), (3.9, .36, 1.35)):
        o.s.box('facade', (x, y + (h0 + h1) / 2, z), (w, h1 - h0, w * .6), 0, **ST)
    o.solid((x, y + .08, z), (6.0, .36, 3.6))
    o.solid((x, y + 1.6, z), (3.9, 3.2, 2.3))
    y += 1.35
    tube(o, (x - 1.38, y + .30, z), (x - 1.34, y + .52, z), .50, .47, (.40, .42, .38, .7), m=14)
    R1, R2 = (.70, .03, .04, .22), (.56, .02, .03, .22)
    plate(o, (x, z), y, BIRD, -.19, .19, R1)
    plate(o, (x, z), y, WING, -.30, -.08, R1)                            # 尾羽前后两层，颜色一深一浅
    plate(o, (x + .06, z), y - .05, [(533 + (u - 533) * .93, 1112 - (1112 - v) * .95) for u, v in WING], .02, .30, R2)
    plate(o, (x, z), y, CURL, -.06, .06, R1)


def build(o):
    fanghua(o)
    fire(o)
    ktx(o)
    bands(o)
    phoenix(o)
    print('      电学楼、力学楼空调外机', ledges(o))
