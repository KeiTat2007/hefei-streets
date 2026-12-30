"""西校区能进去的楼：三教 A、C 楼，学生食堂，图书馆（未来学习中心），研究生食堂，1、2、7、8 号宿舍一楼，三座宿舍裙楼。

三教的教室编号和相对位置照教务处的教室示意图（2020-11 上传，没有比例尺，没标门窗楼梯）；
图书馆 1–3 层的用途和大厅、共享空间、自习室的样子照图书馆网站“未来学习中心简介”（2025-09-07 更新）；
食堂各家餐厅在几层照学生指南。其余的尺寸、门、楼梯、桌椅位置都是推断。坐标是各楼摆正以后的局部坐标。"""
import math
import numpy as np
import geo as G
import layout as L
from plan import *
from hero import sign, wallk

PLANS = []
LINKS = 'xqlink'


def plates(p, ks, items):
    """items: (编号，# 换成楼层, 轴, 墙, 门左, 门右, 走廊侧)"""
    for n, ax, at, a, c, sd in items:
        for k in ks:
            p.door(k, ax, at, a, c, 'wood', side=sd, key='r' + n.replace('#', str(k + 1)))


def teach3a():
    """三教 A 楼中段：大厅、走廊、南北两排教室，开一到三层。东头斜出去的一段和 B 楼关着门"""
    p = Plan('第三教学楼A、B楼', -761, 85.1, 0)
    F = (0, 1, 2)
    dado = (PAINT, (.42, .56, .60), 1.1)
    zn, zs, x1 = 75.25, 88.9, -727.5
    a, c = 80.6, 83.2                                                # 走廊
    p.room(F, 'cls', -758.6, zn, -746.9, a, f=classroom('w'), dado=dado)
    p.room(F, 'cls', -746.9, zn, -734.6, a, f=classroom('w'), dado=dado)
    p.room(F, 'cls', -758.6, c, -752.4, zs, f=classroom('w'), dado=dado)
    p.room(F, 'cls', -752.4, c, -740.0, zs, f=classroom('w'), dado=dado)
    p.room(F, 'cls', -740.0, c, x1, zs, f=classroom('w'), dado=dado)
    p.room(F, 'hall', -758.6, a, x1, c, f=bench_hall(), dado=dado)
    plates(p, F, [('3A#10', 'x', a, -756.6, -755.4, 1), ('3A#09', 'x', a, -744.9, -743.7, 1), ('3A#02', 'x', c, -756.4, -755.2, -1), ('3A#03', 'x', c, -750.2, -749.0, -1), ('3A#04', 'x', c, -737.8, -736.6, -1)])
    p.door(F, 'z', x1, a + .5, c - .5, 'shut', side=-1, key='r_wk')
    # 大厅：北边过道进来，南门出去；往西南顺着斜楼退两级
    p.room(F, 'lobby', -772.1, zn, -758.6, zs, f=t3_lobby, warm=True, sp=4.2)
    p.door(F, 'z', -758.6, a + .1, c - .1, 'open')
    p.door(0, 'x', zs, -763.6, -760.0, 'ext', side=1, h=2.9)
    p.room(F, 'hall', -778.0, 80.7, -772.1, 94.6, f=t3_side, sp=4.0)
    p.door(F, 'z', -772.1, 81.4, 88.4, 'open')
    p.well(F, -784.6, 86.6, -778.0, 98.6, 'e', 88.4, 90.8)
    return p


def t3_lobby(s, o, R, r, y, H, rng):
    """旧资料说大厅地上有太极八卦图案、顶上是灯笼状的灯；没有近照，图案画成八边形套圆"""
    c = ((r[0] + r[2]) / 2, 82.0)
    if y < s.y0 + 1:
        for i in range(8):
            t = math.tau * (i + .5) / 8
            o.s.box('flat', (c[0] + 2.7 * math.cos(t), y + .006, c[1] + 2.7 * math.sin(t)), (.34, .012, 2.0), -t if False else t, top=True, C=(.30, .20, .16, .6))
        for i in range(24):
            t = math.tau * i / 24
            o.s.box('flat', (c[0] + 1.6 * math.cos(t), y + .006, c[1] + 1.6 * math.sin(t)), (.10, .012, .43), t, C=(.16, .16, .17, .5))
        sign(o, 'b_w_3j', (r[0] + .14, y + 2.7, 77.9), (1, 0), .5, 4)
    for dx, dz in ((-3.4, -3.2), (3.4, -3.2), (-3.4, 3.2), (3.4, 3.2)):
        for h, w in ((H - .35, .5), (H - .62, .72), (H - .89, .5)):
            o.s.box('glow_warm', (c[0] + dx, y + h, c[1] + dz), (w, .24, w), .78, bottom=True)
    for x in (r[0] + .8, r[2] - .8):
        item(o, 'plantpot', x, y, r[1] + .8, 0, hard=False)
    for i in range(3):
        item(o, 'bench', r[0] + 3.2 + i * 2.6, y, r[1] + .7, 0, hard=False)


def t3_side(s, o, R, r, y, H, rng):
    item(o, 'vend', r[0] + .7, y, r[1] + 1.4, math.pi / 2, (.2, .4, .8))
    for z in (91.6, 93.4):
        item(o, 'bench', r[2] - .5, y, z, -math.pi / 2, hard=False)


def teach3c():
    """三教 C 楼：三个往西伸的大教室，东边一条宽走廊"""
    p = Plan('第三教学楼C楼', -843.6, 112.6, 0)
    F = (0, 1, 2)
    dado = (PAINT, (.42, .56, .60), 1.1)
    p.room(F, 'cls', -853.95, 82.45, -838.1, 95.25, f=classroom('w', step=0), dado=dado)
    p.room(F, 'cls', -860.5, 107.8, -843.8, 119.95, f=classroom('w'), dado=dado)
    p.room(F, 'cls', -860.5, 132.75, -844.0, 145.7, f=classroom('w'), dado=dado)
    p.well(F, -838.1, 82.3, -829.2, 89.6, 's', -835.4, -832.8)
    p.room(F, 'hall', -838.1, 89.6, -829.2, 104.6, f=t3_side2, dado=dado)
    p.room(F, 'hall', -840.4, 104.6, -834.8, 107.9, dado=dado, nowin=True)
    p.room(F, 'hall', -843.8, 107.9, -837.1, 122.9, f=bench_hall('z'), dado=dado)
    p.room(F, 'hall', -843.9, 122.9, -841.4, 132.7, dado=dado, nowin=True)
    p.room(F, 'lobby', -844.0, 132.7, -834.6, 145.6, f=t3_side2, sp=4.2)
    p.door(F, 'x', 104.6, -838.0, -834.9, 'open')
    p.door(F, 'x', 107.9, -840.3, -837.2, 'open')
    p.door(F, 'x', 122.9, -843.8, -841.5, 'open')
    p.door(F, 'x', 132.7, -843.8, -841.5, 'open')
    plates(p, F, [('3C#04', 'z', -838.1, 92.4, 94.0, 1), ('3C#03', 'z', -843.8, 116.6, 118.2, 1), ('3C#02', 'z', -844.0, 142.4, 144.0, 1)])
    p.door(F, 'z', -834.6, 134.6, 136.2, 'shut', side=-1, key='r3C101')
    p.door(0, 'z', -829.2, 97.6, 101.0, 'ext', side=1, h=2.9)
    p.door(0, 'x', 145.6, -840.6, -837.4, 'ext', side=1, h=2.9)
    return p


def t3_side2(s, o, R, r, y, H, rng):
    for z in np.arange(r[1] + 2.2, r[3] - 1.0, 3.2):
        if not s.near_door(r[2] - .5, z, 2.4):
            item(o, 'bench', r[2] - .5, y, z, -math.pi / 2, hard=False)


def canteen():
    """C 区的西区学生食堂：一层学生食堂和金桔园（清真），二层西三餐厅和正阳楼。
    各家在几层、卖什么照学生写的入学指南（erictianc.github.io/USTCGUIDE_mkdocs 西区一页）；哪一家在东、哪一家在西是推断"""
    p = Plan('西区学生食堂', -888.9, -183.7, -1.46)
    CR = dict(warm=True, dado=(WTILE, (.86, .84, .78), 1.2), sp=4.2, win=(.8, 3.1), mg=.1)
    X, zn, zs = -893.7, -194.45, -174.3
    p.room(0, 'canteen', X, zn, -858.45, zs, f=jinju, **CR)
    p.room(1, 'canteen', X, zn, -858.45, zs, f=zhengyang, **CR)
    p.room(0, 'canteen', -919.3, -188.2, X, -135.0, f=xuesheng, **CR)
    p.room(1, 'canteen', -919.3, -188.2, X, -135.0, f=xisan, **CR)
    p.door((0, 1), 'z', X, -186.6, -177.0, 'open')
    p.well((0, 1), X, -204.2, -886.9, zn, 's', -892.2, -889.6)
    p.door(0, 'x', zs, -870.0, -865.6, 'ext', side=1, h=2.9)
    p.door(0, 'z', X, -156.0, -152.0, 'ext', side=1, h=2.9)
    return p


def _food(names, x0, x1, zw, zf, tab, spot, col, cols, name=None, more=()):
    def f(s, o, R, r, y, H, rng):
        stalls(o, R, x0, x1, zw(r), zf(r), y, H, names, col=col)
        d = 1 if zf(r) > zw(r) else -1
        if name:                                                       # 店名挂在柜台正中上方
            sign(o, name, ((x0 + x1) / 2 + ((x1 - x0) / len(names) / 2 if len(names) % 2 else 0), y + min(2.72, H - .32), zf(r) - d * .17), (0, d), .62, 5)
        columns(o, R, *cols, y, H, .55)
        skip = [(x - 1.6, z - 1.5, x + 1.6, z + 1.5) for x in cols[0] for z in cols[1]]
        tables(o, tab, y, 3.15, 2.8, skip=skip + [(-896, -188, -888, -175.5), (-872.5, -180, -863, -174), (-899, -158, -893, -150), *more])
        o.spots.append((spot, round((x0 + x1) / 2 + 1.5, 2), round(y, 2), round(zf(r) + d * 1.1, 2), math.pi if d > 0 else 0.0))
    return f


_E = dict(x0=-885.6, x1=-859.0, zw=lambda r: r[1], zf=lambda r: r[1] + 3.8, tab=(-887.6, -188.6, -859.4, -174.8), cols=((-882.0, -873.0, -864.0), (-181.8,)))
_W = dict(x0=-918.6, x1=-894.4, zw=lambda r: r[3], zf=lambda r: r[3] - 3.8, tab=(-917.6, -186.4, -895.4, -141.4), cols=((-911.0, -902.0), (-180.0, -170.0, -160.0, -150.0)))
jinju = _food(('xz_mian', 'xz_cai', 'w_hs', 'st_zs'), name='w_jj', spot='food', col=(.46, .14, .10), **_E)
zhengyang = _food(('xz_cai', 'w_pp', 'ms_gz'), name='w_zy', spot='food2', col=(.20, .34, .28), **_E)
xuesheng = _food(('st_kc', 'st_ts', 'st_mx', 'st_zc'), name='w_xt', spot='food', col=(.46, .14, .10), **_W)
xisan = _food(('w_zc', 'w_mg', 'w_db', 'w_gj'), name='w_xs', spot='food2', col=(.34, .22, .14), **_W)


def grad():
    """B 区：一楼西苑餐厅，二楼芳华餐厅，从西北角外面那座楼梯上去。楼层和各窗口卖什么照入学指南（同上），
    芳华的窗口从左到右照指南写的顺序；桌椅、柱子的位置是推断"""
    p = Plan('西区研究生食堂', -440.4, 213.2, -.54)
    zn = max(e[1] for e in p.E if e[0] == 'n' and e[2] > -453 and e[3] - e[2] > 3)
    CR = dict(warm=True, dado=(WTILE, (.86, .84, .78), 1.2), sp=4.2, win=(.8, 3.1), mg=.1)
    p.room(0, 'canteen', -452.9, 206.0, -398.5, 231.4, f=gradhall, **CR)
    p.room(1, 'canteen', -452.9, 206.0, -398.5, 231.4, f=fanghua, **CR)
    p.door(0, 'x', 231.4, -428.0, -424.0, 'ext', side=1, h=2.9)
    p.door(1, 'z', -452.9, 217.3, 219.9, 'ext', side=-1, steps=False, canopy=False)
    return p


GR_ = dict(x0=-446.0, x1=-399.6, zw=lambda r: r[1], zf=lambda r: r[1] + 3.8, 
                 tab=(-451.0, 212.4, -400.4, 228.4), cols=((-440.0, -430.0, -420.0, -410.0), (217.0, 224.4)))
gradhall = _food(('st_nr', 'w_hb', 'ms_xg', 'w_bf', 'w_tb', 'w_zd', 'st_kc'), name='w_xy', spot='food', col=(.46, .14, .10), **GR_)
fanghua = _food(('st_mx', 'w_hm', 'w_hb', 'w_gj', 'w_mm', 'w_cz', 'w_kb'), name='w_fh', spot='food2', col=(.20, .34, .28), more=((-453, 214, -447.5, 222),), **GR_)


LA = (-570.2, -29.6, -557.6, -16.4)                                    # 中庭


def library():
    """西区图书馆一到三层：三层高的中庭，正对大门一面深色格栅墙，金字校训、大屏；两边白栏板、米色石柱；顶上玻璃天窗。
    照图书馆网站的大厅照片（2024-07 上传）；共享空间的绿黑拼色圆沙发、自习室的红木色长桌也照那里。各间在哪一头是推断"""
    p = Plan('西区图书馆', -547.9, -17.6, -38.61)
    F = (0, 1, 2)
    xw = min(e[1] for e in p.E if e[0] == 'w' and e[3] - e[2] > 4 and e[1] < -574)
    x0, x1, x2 = -575.6, -552.0, -538.75
    ST = dict(fl=(STONE, (.84, .80, .72), .7), warm=True)
    p.room(0, 'lobby', x0, -33.0, x1, -12.4, f=lib_hall, chole=LA, sp=4.4, **ST)
    p.room(1, 'lobby', x0, -33.0, x1, -12.4, f=lib_ring, chole=LA, fhole=LA, sp=4.4, **ST)
    p.room(2, 'lobby', x0, -33.0, x1, -12.4, f=lib_ring, fhole=LA, sp=4.4, **ST)
    p.door(0, 'z', x0, -24.3, -20.1, 'ext', side=-1, h=3.0, canopy=False)
    p.room(F, 'study', x0, -48.6, x1, -33.0, f=lib_study, sp=4.4, fl=(TILE, (.62, .70, .72), .35))
    p.door(F, 'x', -33.0, -566.0, -563.0, 'glass', side=1, key='wl_zx', sh=.42)
    p.room(F, 'lobby', x1, -54.6, x2, -26.6, f=lib_share, sp=4.2, **ST)
    p.door(F, 'z', x1, -32.2, -27.4, 'open')
    p.well(F, x1, -26.0, -542.6, -19.2, 'w', -24.4, -22.0)
    p.door(F, 'x', -12.4, -561.0, -559.6, 'shut', side=-1, key='wl_yt')
    p.extra.append(lib_porch)
    return p


def lib_porch(s, o):
    """大门外的玻璃雨棚：钢架、弧形玻璃顶（图书馆网站的外景照片，较旧）"""
    a, b, z0, z1 = -587.6, -575.9, -24.4, -19.4
    y = s.y0 + 3.5
    ST = (.30, .34, .38, .4)
    n = 8
    for i in range(n):
        t0, t1 = math.pi * i / n, math.pi * (i + 1) / n
        p = [((z0 + z1) / 2 - (z1 - z0) / 2 * math.cos(t), y + 1.1 * math.sin(t)) for t in (t0, t1)]
        m = ((p[0][0] + p[1][0]) / 2, (p[0][1] + p[1][1]) / 2)
        nn = (0, (p[1][0] - p[0][0]), -(p[1][1] - p[0][1]))
        k = math.hypot(*nn)
        for q in (1, -1):
            o.s.quad('glass', *I.orient([(a, p[0][1], p[0][0]), (b, p[0][1], p[0][0]), (b, p[1][1], p[1][0]), (a, p[1][1], p[1][0])], tuple(q * v / k for v in nn)), n=tuple(q * v / k for v in nn))
        o.s.box('flat', ((a + b) / 2, p[0][1], p[0][0]), (b - a, .07, .07), 0, bottom=True, C=ST)
    for i in range(5):
        x = a + (b - a) * i / 4
        for t0, t1 in ((math.pi * j / n, math.pi * (j + 1) / n) for j in range(n)):
            p = [((z0 + z1) / 2 - (z1 - z0) / 2 * math.cos(t), y + 1.1 * math.sin(t)) for t in (t0, t1)]
            dz, dy = p[1][0] - p[0][0], p[1][1] - p[0][1]
            q = math.hypot(dz, dy)
            u, v = (dz / q, dy / q), (-dy / q, dz / q)                  # 沿弧、垂直弧
            c = [(p[i_][0] + u[0] * e_ + v[0] * h_, p[i_][1] + u[1] * e_ + v[1] * h_) for i_, e_, h_ in ((0, -.03, -.09), (1, .03, -.09), (1, .03, .09), (0, -.03, .09))]
            for sx in (-.05, .05):
                o.s.quad('flat', *I.orient([(x + sx, b_, a_) for a_, b_ in c], (1 if sx > 0 else -1, 0, 0)), n=(1 if sx > 0 else -1, 0, 0), C=ST)
            for i_, sg in ((0, -1), (2, 1)):
                e_, f_ = c[i_], c[i_ + 1]
                nn = (0, v[1] * sg, v[0] * sg)
                o.s.quad('flat', *I.orient([(x - .05, e_[1], e_[0]), (x + .05, e_[1], e_[0]), (x + .05, f_[1], f_[0]), (x - .05, f_[1], f_[0])], nn), n=nn, C=ST)
        if i in (0, 2):
            for z in (z0, z1):
                g = o.g.y1(x, z)
                o.s.box('flat', (x, (y + g) / 2, z), (.16, y - g, .16), 0, top=False, C=ST)
                o.solid((x, (y + g) / 2, z), (.2, y - g, .2))
    sign(o, 'b_w_tsg', (a - .10, y + 1.75, (z0 + z1) / 2), (-1, 0), .95, 4.6)


def lib_hall(s, o, R, r, y, H, rng):
    hh = s.yo(2) + s.H(2)
    x = LA[2] - .25
    z0, z1 = LA[1] + 1.6, LA[3] - 1.6
    m = (z0 + z1) / 2
    R.box(x - .2, y, z0, x + .2, y + hh - .4, z1, PAINT, (.86, .80, .66), solid=True)       # 米色边框
    o.s.box('flat', (x - .22, y + hh / 2 - .2, m), (.06, hh - 1.0, z1 - z0 - .5), 0, C=(.07, .07, .08, .4))
    for z in np.arange(z0 + .4, z1 - .3, .22):                         # 竖格栅
        for a, c in ((.9, hh * .30), (hh * .72, hh - .8)):
            o.s.box('flat', (x - .29, y + (a + c) / 2, z), (.08, c - a, .07), 0, C=(.13, .13, .14, .35))
    o.s.box('flat', (x - .28, y + hh * .51, m), (.05, hh * .34, z1 - z0 - .9), 0, C=(.05, .16, .38, .25))                  # 大屏
    sign(o, 'wl_led', (x - .32, y + hh * .53, m), (-1, 0), 1.0, z1 - z0 - 2)
    sign(o, 'wl_xx', (x - .36, y + hh * .84, m), (-1, 0), 1.3, 7.2)
    sign(o, 'wl_wl', (x - .36, y + hh * .25, m), (-1, 0), .72, 6)
    for i in range(7):                                                # 屏前一排花
        z = z0 + .7 + i * (z1 - z0 - 1.4) / 6
        item(o, 'plantpot', x - 1.0, y, z, 0, hard=False)
        o.s.box('flat', (x - 1.75, y + .16, z), (.34, .32, .34), .2 * i, C=(.62, .40, .24, .7))
        o.s.box('flat', (x - 1.75, y + .42, z), (.44, .22, .44), .4 * i, C=(.74, .12, .16, .8))
    for z in (LA[1], LA[3]):
        for u in (LA[0], LA[2]):
            R.box(u - .4, y, z - .4, u + .4, y + hh, z + .4, STONE, (.86, .80, .66), solid=True)
    for z in (r[1] + 1.0, r[3] - 1.0):
        item(o, 'plantpot', r[0] + 1.0, y, z, 0, hard=False)
    for i in range(3):                                                # 闸机
        o.s.box('flat', (-572.6, y + .5, -24.6 + i * 2.2), (1.3, 1.0, .22), 0, C=(.74, .76, .78, .2))
        o.solid((-572.6, y + .5, -24.6 + i * 2.2), (1.3, 1.0, .22))
    bench_hall('x')(s, o, R, r, y, H, rng)


def lib_ring(s, o, R, r, y, H, rng):
    for q in ((LA[0] - .1, LA[1] - .1, LA[2] + .1, LA[1]), (LA[0] - .1, LA[3], LA[2] + .1, LA[3] + .1), (LA[0] - .1, LA[1], LA[0], LA[3]), (LA[2], LA[1], LA[2] + .1, LA[3])):
        R.box(q[0], y - .5, q[1], q[2], y + .25, q[3], PAINT, (.92, .90, .84), bottom=True)
    for z in (r[1] + 1.1, r[3] - 1.1):
        for x in (-567.4, -561.0):
            if not s.near_door(x, z, 2.6):
                item(o, 'rtable', x, y, z, 0, hard=False)
    if y > s.y0 + s.yo(2) - .5:                                        # 天窗：深灰钢框分格
        a, b, c, d = LA
        o.s.box('glow_white', ((a + c) / 2, y + H - .03, (b + d) / 2), (c - a - 1, .05, d - b - 1), 0, bottom=True, top=False)
        for i in range(5):
            o.s.box('flat', (a + .5 + (c - a - 1) * i / 4, y + H - .10, (b + d) / 2), (.12, .12, d - b - 1), 0, bottom=True, C=(.24, .26, .28, .4))
            o.s.box('flat', ((a + c) / 2, y + H - .10, b + .5 + (d - b - 1) * i / 4), (c - a - 1, .12, .12), 0, bottom=True, C=(.24, .26, .28, .4))
        for t in (.2, .5, .8):
            R.lamp(a + (c - a) * t, y + H - .6, (b + d) / 2, 22, DAY)


def lib_study(s, o, R, r, y, H, rng):
    study('n', 3.1, 2.9)(s, o, R, r, y, H, rng)
    for x, z in ((-568.0, -41.0), (-560.0, -41.0)):                    # 白圆柱、三角灯
        for i in range(4):
            o.s.box('flat', (x, y + H / 2, z), (.62, H, .26), i * math.pi / 4, top=False, C=(.92, .92, .91, .5))
        o.solid((x, y + H / 2, z), (.62, H, .62))
        for i in range(3):
            t = math.tau * i / 3 + .3
            o.s.box('glow_white', (x + 2.6 + .52 * math.cos(t), y + H - .06, z + .52 * math.sin(t)), (.12, .05, 1.8), t, bottom=True)


def lib_share(s, o, R, r, y, H, rng):
    cx = (r[0] + r[2]) / 2
    for z in (-50.4, -43.6, -36.8):                                    # 绿黑拼色的圆沙发，中间一盆绿植
        for i in range(12):
            t = math.tau * i / 12
            col = (.48, .62, .10) if i % 6 < 3 else (.07, .07, .08)
            o.s.box('flat', (cx + 1.25 * math.cos(t), y + .22, z + 1.25 * math.sin(t)), (.74, .44, .68), t, C=(*col, .5))
        o.solid((cx, y + .22, z), (3.0, .44, 3.0))
        item(o, 'plantpot', cx, y + .1, z, 0, hard=False)
    columns(o, R, (r[0] + 3.0, r[2] - 3.0), (-47.0, -40.2, -33.4), y, H, .7, STONE, (.84, .78, .66))
    for z in np.arange(-52.6, -29, 3.4):
        for x in (r[0] + 1.3, r[2] - 1.4):
            if not s.near_door(x, z, 3.0):
                item(o, 'rtable', x, y, z, 0, hard=False)


def dormlobby(name, cx, cz, deg, cor, lob, ds, side):
    """宿舍一楼：门厅、值班台、走廊，两边是关着的房门。没有内部资料，是推断"""
    def f():
        p = Plan(name, cx, cz, deg)
        x0, z0, x1, z1 = cor
        inner = lob[1] if side == 's' else lob[3]
        out = lob[3] if side == 's' else lob[1]
        p.room(0, 'hall', x0, z0, x1, z1, dado=(PAINT, (.52, .66, .56), 1.1), sp=5.0, blind='nswe')
        p.room(0, 'lobby', *lob, f=desk(side), sp=3.6, warm=True)
        p.door(0, 'x', inner, lob[0] + 1.0, lob[2] - 1.0, 'open')
        m = (lob[0] + lob[2]) / 2
        p.door(0, 'x', out, m - 1.4, m + 1.4, 'ext', side=1 if side == 's' else -1, h=2.6)
        for at, sd in ((z0, 1), (z1, -1)):
            for u, v in ((x0 + 1, lob[0] - .6), (lob[2] + .6, x1 - 1)) if abs(at - inner) < .1 else ((x0 + 1, x1 - 1),):
                if v - u > 4:
                    p.shuts(0, 'x', at, u, v, sd, 3.8, 'r_off', w=.95)
        return p
    return f


def desk(side):
    def f(s, o, R, r, y, H, rng):
        k = -1 if side == 's' else 1
        z = (r[3] if side == 's' else r[1]) + k * 1.6
        x = r[0] + 1.7
        R.box(x - 1.3, y, z - .3, x + 1.3, y + 1.05, z + .3, WOOD, (.56, .40, .26), solid=True)
        sign(o, 'dorm_desk', (r[0] + .14, y + 2.2, z), (1, 0), .34)
        item(o, 'vend', r[2] - .5, y, z, -math.pi / 2, (.2, .45, .75))
        item(o, 'plantpot', r[2] - .6, y, z + k * 1.7, 0, hard=False)
        if side == 'n':                                              # 7、8 号楼（同一位宿管布置）：珠帘隔出的小会客厅、茶几、金鱼缸（江淮晨报 2017-04-01，学校新闻网转载，只有文字）
            zi = r[3] - 1.5
            for i in range(26):
                c = ((.80, .30, .34), (.86, .72, .36), (.40, .62, .72))[i % 3]
                R.box(r[0] + 3.5 - .012, y + .75, r[3] - 2.9 + i * .1, r[0] + 3.5 + .012, y + 2.45, r[3] - 2.876 + i * .1, PAINT, c)
            R.box(r[0] + 1.4, y, zi - .3, r[0] + 2.3, y + .45, zi + .3, WOOD, (.48, .32, .20), solid=True)
            R.box(r[0] + .2, y, zi - .55, r[0] + .62, y + .72, zi + .55, WOOD, (.36, .26, .20), solid=True)
            R.box(r[0] + .22, y + .72, zi - .53, r[0] + .60, y + 1.18, zi + .53, PAINT, (.46, .68, .74))
            for i, c in enumerate(((.92, .42, .12), (.95, .55, .16), (.90, .36, .10))):
                R.box(r[0] + .60, y + .86 + .08 * (i % 2), zi - .3 + i * .27, r[0] + .612, y + .91 + .08 * (i % 2), zi - .2 + i * .27, PAINT, c)
    return f


def link(i):
    """宿舍之间的两层裙楼：一层是穿堂，东西两头都能进出"""
    def f():
        b = [q for q in L.BLD if q['name'] == '宿舍裙楼'][i]
        b['id'] = LINKS + str(i)
        P = np.array(G.pos(b['p']))
        c = P.mean(0)
        p = Plan(b['id'], float(c[0]), float(c[1]), (-1.30, -1.52, -1.17)[i], '宿舍裙楼')
        w = max((e for e in p.E if e[0] == 'w'), key=lambda e: e[3] - e[2])
        e = max((e for e in p.E if e[0] == 'e'), key=lambda e: e[3] - e[2])
        z0, z1 = max(w[2], e[2]), min(w[3], e[3])
        p.room(0, 'lobby', w[1], z0, e[1], z1, f=link_in, sp=4.0, win=(.6, 3.0))
        m = (z0 + z1) / 2
        p.door(0, 'z', w[1], m - 1.6, m + 1.6, 'ext', side=-1, h=2.7)
        p.door(0, 'z', e[1], m - 1.6, m + 1.6, 'ext', side=1, h=2.7)
        return p
    return f


def link78(s, o, R, r, y, H, rng):
    """7、8 号楼之间：一面照片墙、一面手印墙，另一边两个吊篮藤椅和茶几（江淮晨报 2017-04-01）。墙上是色块示意，不是真照片；尺寸是推断"""
    x0, z = r[0] + 1.2, r[1] + .30
    n = int(min((r[2] - r[0] - 2.4) / 2 - .4, 4.2) / .42)
    for i in range(n):
        for j in range(4):
            c = [rng.uniform(.35, .85) for _ in range(3)]
            a, h = x0 + i * .42, y + .95 + j * .36
            R.box(a, h, z - .02, a + .36, h + .28, z, PAINT, (.95, .95, .93))
            R.box(a + .03, h + .03, z, a + .33, h + .25, z + .006, PAINT, c)
    x0 = r[2] - 1.2 - n * .42
    R.box(x0, y + .85, z - .02, x0 + n * .42, y + 2.45, z, PAINT, (.97, .96, .92))
    for i in range(n * 3):                                           # 手印：一块手掌、四根指头
        c = ((.86, .24, .22), (.20, .46, .78), (.94, .70, .16), (.26, .62, .36), (.60, .34, .66))[i % 5]
        a, h = x0 + .1 + rng.random() * (n * .42 - .3), y + .95 + rng.random() * 1.2
        R.box(a, h, z, a + .085, h + .085, z + .006, PAINT, c)
        for k in range(4):
            R.box(a + .003 + k * .022, h + .09, z, a + .018 + k * .022, h + .15 + (.012 if k in (1, 2) else 0), z + .006, PAINT, c)
    zc, m = r[3] - 1.1, (r[0] + r[2]) / 2
    RT = (.66, .48, .28)
    for x in (m - 1.7, m + 1.7):
        R.box(x - .5, y, zc + .1, x + .5, y + .06, zc + .7, WOOD, RT, solid=True)
        R.box(x - .04, y + .06, zc + .55, x + .04, y + 2.0, zc + .63, WOOD, RT, solid=True)
        R.box(x - .04, y + 1.94, zc, x + .04, y + 2.0, zc + .6, WOOD, RT)
        R.box(x - .015, y + 1.5, zc - .01, x + .015, y + 1.94, zc + .02, WOOD, RT)
        R.box(x - .45, y + .42, zc - .4, x + .45, y + .52, zc + .4, WOOD, RT, solid=True)
        R.box(x - .45, y + .52, zc + .3, x + .45, y + 1.5, zc + .4, WOOD, RT)
        for q in (-.45, .39):
            R.box(x + q, y + .52, zc - .4, x + q + .06, y + 1.05, zc + .3, WOOD, RT)
        R.box(x - .38, y + .52, zc - .36, x + .38, y + .62, zc + .28, PAINT, (.78, .30, .28))
    R.box(m - .4, y, zc - .3, m + .4, y + .45, zc + .3, WOOD, (.48, .32, .20), solid=True)
    item(o, 'vend', r[2] - 1.4, y, r[3] - .5, math.pi, (.8, .2, .2))


def link_in(s, o, R, r, y, H, rng):
    if 398 < (r[1] + r[3]) / 2 < 416:
        return link78(s, o, R, r, y, H, rng)
    for x in np.arange(r[0] + 2.0, r[2] - 1.5, 3.4):
        item(o, 'rtable', x, y, r[1] + 1.8, 0, hard=False)
    for i in range(3):
        item(o, 'locker', r[0] + 2.4 + i * 1.9, y, r[3] - .4, math.pi, (.70, .78, .84))
    item(o, 'vend', r[2] - 2.2, y, r[3] - .5, math.pi, (.8, .2, .2))


def bio():
    """生医楼一楼：正门门厅和报告厅。报告厅的样子照学校新闻配图（2024-04-29、2025-04-18，真实近期）：
    木格栅墙、深蓝台口、拼接大屏、绿面木背座椅、灰蓝地毯。在哪个角、多大、门厅里面什么样没查到，是推断；实景地面往台前缓缓降，这里做成平的"""
    p = Plan('生命科学学院裙楼', -420, -28, 0)
    ST = dict(fl=(STONE, (.70, .68, .64), .7), warm=True)
    p.room(0, 'lobby', -433, -20.4, -417.0, -2, f=bio_lobby, sp=4.4, win=(.15, 3.9), mg=.04, pane=1.4, bw=3.7, frame=(.16, .18, .20), blind='s', wl=(STONE, (.80, .77, .71)), **ST)
    p.door(0, 'z', -433, -14.6, -9.9, 'ext', side=-1, h=3.0, canopy=False)
    p.room(0, 'cls', -437.3, -47, -420.0, -20.4, f=bio_hall, blind='wns', sp=3.6, wl=(PAINT, (.74, .76, .76)), fl=(PAINT, (.20, .23, .27)))
    p.door(0, 'x', -20.4, -431.4, -428.6, 'glass', side=1, key='bio_bg', sh=.42)
    p.door(0, 'z', -417.0, -13.6, -11.0, 'shut', side=-1, key='stair')
    return p


def bio_hall(s, o, R, r, y, H, rng):
    """台子在北头，门在南头"""
    x0, z0, x1, z1 = r
    W1, W2, NAVY, GR = (.50, .31, .20), (.42, .25, .16), (.03, .05, .13), (.46, .66, .14)
    zs = z0 + 4.6                                                     # 台口
    R.box(x0 + .1, y, z0 + .1, x1 - .1, y + .6, zs, WOOD, (.16, .11, .09), solid=True)
    for i in range(2):                                                # 上台的踏步，过道正对着
        R.box(-431.0, y, zs + .3 * (1 - i), -429.0, y + .2 * (i + 1), zs + .3 * (2 - i), WOOD, (.22, .15, .11), solid=True)
    n = 24                                                            # 台后和两侧的木格栅墙
    for i in range(n):
        a = x0 + .1 + (x1 - x0 - .2) * i / n
        c = a + (x1 - x0 - .2) / n
        R.box(a, y + .6, z0 + .08, c, y + H - .25, z0 + .2 + .05 * (i % 2), WOOD, W1 if i % 2 else W2)
    for x, k in ((x0, 1), (x1, -1)):
        for i in range(9):
            z = z0 + .3 + i * .8
            a, c = sorted((x + k * .08, x + k * (.2 + .05 * (i % 2))))
            R.box(a, y, z, c, y + H - .25, z + .8, WOOD, W1 if i % 2 else W2)
        a, c = sorted((x + k * .3, x + k * 1.9))                      # 深蓝边幕
        R.box(a, y + .6, z0 + .5, c, y + H - .25, z0 + .62, PAINT, NAVY)
    m = (x0 + x1) / 2 + .6
    R.box(m - 4.2, y + 1.0, z0 + .3, m + 4.2, y + 3.75, z0 + .36, PAINT, (.03, .03, .04))
    o.s.box('glow_white', (m, y + 2.38, z0 + .38), (8.2, 2.6, .03), 0, bottom=True)
    item(o, 'lectern', x0 + 4.0, y + .6, z0 + 3.2, math.pi)
    R.box(x0 + .1, y + H - .5, zs - .3, x1 - .1, y + H - .05, zs + .1, PAINT, (.80, .81, .80))
    for i in range(5):                                                # 吊顶一格格的深蓝灯带
        z = zs + 3 + i * 3.6
        R.box(x0 + .4, y + H - .1, z, x1 - .4, y + H - .06, z + .22, PAINT, NAVY)
    for i in range(7):                                                # 西墙一条条的暖光灯槽
        z = zs + 3.4 + i * 2.4
        R.box(x0 + .08, y + .1, z, x0 + .16, y + H - .3, z + .22, PAINT, (.98, .90, .78))
    rows = int((z1 - 3.0 - (zs + 2.2)) / 1.05)
    for a, c in ((x0 + .5, -430.9), (-429.1, x1 - 1.4)):
        k = int((c - a) / .6)
        for j in range(rows):
            z = zs + 2.2 + j * 1.05                                   # 椅背在南边，人朝北坐
            R.box(a, y + .36, z, c, y + .46, z + .46, PAINT, GR)
            for i in range(k):
                u = a + (c - a) * (i + .5) / k
                R.box(u - .26, y + .34, z + .46, u + .26, y + .84, z + .53, WOOD, (.72, .42, .14))
                R.box(u - .26, y + .84, z + .44, u + .26, y + 1.02, z + .55, PAINT, GR)
            for u in (a - .04, c - .02):
                R.box(u, y, z, u + .06, y + .64, z + .5, PAINT, (.06, .06, .07))
            o.solid(((a + c) / 2, y + .5, z + .28), (c - a, 1.0, .55))


def bio_lobby(s, o, R, r, y, H, rng):
    columns(o, R, (-425.0,), (-16.6, -6.4), y, H, .8, STONE, (.78, .75, .69))
    x = r[2] - 1.4                                                    # 正对大门的服务台和院名墙
    R.box(x - .4, y, -9.6, x + .4, y + 1.05, -5.4, WOOD, (.46, .32, .22), solid=True)
    sign(o, 'b_w_sm', (r[2] - .14, y + 2.7, -7.5), (-1, 0), .5, 4.4)
    for z in (r[1] + 1.0, r[3] - 1.0):
        item(o, 'plantpot', r[0] + 1.0, y, z, 0, hard=False)
    for i in range(3):
        item(o, 'msofa', -423.6 + i * 1.3, y, r[3] - 1.1, math.pi, (.24, .30, .38))


ALL = [teach3a, teach3c, canteen, grad, library, bio, __import__('hosp_30').lobby_plan,
       dormlobby('西区1号学生公寓', -779, -214.3, -.80, (-817.6, -216.6, -741.2, -214.2), (-776.9, -214.2, -764.5, -209.0), 0, 's'),
       dormlobby('西区2号学生公寓', -776.7, -180.8, -1.72, (-816.4, -182.2, -741.0, -179.8), (-784.0, -179.8, -772.0, -174.5), 0, 's'),
       dormlobby('西区7号学生公寓', -500.9, 428.5, -1.80, (-543.0, 428.6, -448.0, 431.0), (-510.0, 422.85, -498.0, 428.6), 0, 'n'),
       dormlobby('西区8号学生公寓', -496.1, 384.6, -1.84, (-546.0, 382.0, -437.0, 384.4), (-500.0, 375.1, -488.0, 382.0), 0, 'n'),
       link(0), link(1), link(2)]


def plans():
    for f in ALL:
        p = f()
        p.cuts()
        PLANS.append(p)


def build(o):
    for p in PLANS:
        p.build(o)
