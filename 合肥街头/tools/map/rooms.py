"""校内建筑的室内：宿舍架空层和居室层、教学科研楼、桃李苑二楼、体育馆。"""
import math
import random
import numpy as np
import geo as G
import layout as L
from build import fq, BLANK, TEACH, DORM, STAIR, BRICK, TILE as WT, PAINT as WP, GRANITE, CONC as WC, PLASTER
import inner as I
from inner import *
from hero import sign, wallk

K = L.KERB
STEEL = (.72, .73, .75, .25)
SIZE = {'bed': (2.0, 2.2, .95), 'desk2': (1.3, .8, 1.0), 'labbench': (3.0, 1.0, 1.3), 'shelfb': (1.6, 1.9, .4), 'locker': (1.8, 1.9, .5), 'washer': (.62, .9, .62), 'vend': (1.1, 1.85, .8), 'sofa': (1.9, .8, .85), 'pingpong': (2.74, .8, 1.53),
        'tread': (.85, 1.3, 1.8), 'wrack': (1.8, 1.4, .8), 'lectern': (.8, 1.1, .6), 'wtable': (2.2, .8, 1.9), 'office': (1.5, .8, 1.5), 'piano': (1.5, 1.2, 1.4), 'easel': (.6, 1.4, .6), 'printer3d': (1.4, 1.5, .7), 'xshelf': (2.0, 2.1, .6), 'table': (1.6, 1.0, 1.5), 'msofa': (.9, .75, .9), 'pouf': (.5, .42, .5), 'barstool': (.4, .9, .4), 'rtable': (.7, .75, .7), 'spin': (.6, 1.2, 1.3), 'rower': (.6, .9, 2.3), 'col': (.4, 3, .4)}


def item(o, key, x, y, z, yaw=0.0, c=(1, 1, 1), hard=True):
    o.put(key, x, y, z, yaw, 1, c)
    if hard:
        e = SIZE[key]
        o.solid((x, y + e[1] / 2, z), e, -yaw)


def fview(sd, at, u0, u1):
    """外墙从外面看的左右端点和朝向"""
    return {'s': ((u0, at), (u1, at), (0, 1)), 'n': ((u1, at), (u0, at), (0, -1)), 'e': ((at, u1), (at, u0), (1, 0)), 'w': ((at, u0), (at, u1), (-1, 0))}[sd]


def skin(o, b, sd, at, u0, u1, y0, y1, ops=(), ty=BLANK, bw=3.5, tint=None, layer=None, th=.3):
    """自己砌一段外墙：真洞口、墙厚、碰撞"""
    layer = b['lay'] if layer is None else layer
    tint = b['tin'] if tint is None else tint
    base = y0 if ty != BLANK else b['y0']
    for p, q, r, s in I.cells(u0, u1, y0, y1, ops):
        A, B, n = fview(sd, at, p, q)
        off = (p - u0) if sd in 'sw' else (u1 - q)
        fq(o, A, B, r, s, ty, bw, y1 - y0, .3, tint, layer, off, base, 1 if ty != BLANK else 0, n)
        o._wall(A, B, r, s)
    sg = {'n': 1, 'w': 1, 's': -1, 'e': -1}[sd]
    a2 = at + sg * th
    for p, q, r, s in ops:          # 洞口侧壁
        for u, k in ((p, 1), (q, -1)):
            Q = [(at, r), (a2, r), (a2, s), (at, s)]
            P = [(u, y, v) if sd in 'ns' else (v, y, u) for v, y in Q]
            n = (k, 0, 0) if sd in 'ns' else (0, 0, k)
            o.s.quad('facade', *I.orient(P, n), n=n, UV2=(WP, 0), C=(.80, .79, .76), U0=(BLANK, 3, 3, .5))
        for y, k in ((r, 1), (s, -1)):
            P = [(u, y, v) if sd in 'ns' else (v, y, u) for u, v in ((p, at), (q, at), (q, a2), (p, a2))]
            o.s.quad('facade', *I.orient(P, (0, k, 0)), n=(0, k, 0), UV2=(WP, 0), C=(.70, .69, .66), U0=(BLANK, 3, 3, .5))


def steps(o, sd, at, u0, u1, y, col=(.72, .71, .68)):
    """门外台阶：从外面地坪上到 y，附带碰撞斜面"""
    s = {'n': -1, 's': 1, 'w': -1, 'e': 1}[sd]
    P = lambda u, d: (u, at + s * d) if sd in 'ns' else (at + s * d, u)
    m = (u0 + u1) / 2
    W_ = getattr(o, 'w', None) or (lambda x, z: (x, z))
    if any(q.get('fp') and not q.get('top') and not q.get('cust') and G.inside([q['fp']], [W_(*P(m, 1.9))])[0] for q in L.BLD):
        rail(o, *P(u0, -.1), *P(u1, -.1), y, glass=True)             # 门外就是别的楼，不修台阶
        return
    n, k = 1, 1
    for k in range(1, 12):
        gy = min(o.g.y1(*P(u, 1.4 + k * .34)) for u in (u0, m, u1)) + K
        n = max(1, math.ceil((y - gy) / .155))
        if n <= k:
            break
    h = (y - gy) / n
    land = 1.4
    B = lambda d0, d1, y0, y1: o.s.box('facade', (*((m, (y0 + y1) / 2, at + s * (d0 + d1) / 2) if sd in 'ns' else (at + s * (d0 + d1) / 2, (y0 + y1) / 2, m)),), (u1 - u0, y1 - y0, d1 - d0) if sd in 'ns' else (d1 - d0, y1 - y0, u1 - u0), 0, C=col, **wallk(GRANITE))
    B(0, land, gy - .8, y)
    o.solid((*((m, (gy + y) / 2 - .4, at + s * land / 2) if sd in 'ns' else (at + s * land / 2, (gy + y) / 2 - .4, m)),), (u1 - u0, y - gy + .8, land) if sd in 'ns' else (land, y - gy + .8, u1 - u0))
    for i in range(n - 1):
        B(land + i * .34, land + (i + 1) * .34, gy - .5, y - (i + 1) * h)
    e = land + (n - 1) * .34 + .3
    q = [(*P(u0, land - .02), y), (*P(u1, land - .02), y), (*P(u1, e), gy - .03), (*P(u0, e), gy - .03)]
    q = [(a, c, b) for a, b, c in q]
    o.col.append(np.array([q[0], q[1], q[2], q[0], q[2], q[3]], float))
    for u in (u0, u1):                                               # 侧面也挡住，免得钻进台阶底下
        A, C_ = P(u, land), P(u, e)
        v = [(A[0], y, A[1]), (C_[0], gy, C_[1]), (C_[0], gy - .8, C_[1]), (A[0], gy - .8, A[1])]
        o.col.append(np.array([v[0], v[1], v[2], v[0], v[2], v[3]], float))
    L.KEEP2.append([P(u0 - .5, 0), P(u1 + .5, 0), P(u1 + .5, e + 1.5), P(u0 - .5, e + 1.5)])


def rail(o, x0, z0, x1, z1, y, h=1.05, glass=False, solid=True):
    d = math.hypot(x1 - x0, z1 - z0)
    t = math.atan2(z1 - z0, x1 - x0)
    m = ((x0 + x1) / 2, (z0 + z1) / 2)
    o.s.box('flat', (m[0], y + h, m[1]), (d, .05, .07), t, bottom=True, C=STEEL)
    if glass:
        o.s.box('glass', (m[0], y + h / 2, m[1]), (d, h - .1, .02), t, top=False)
    else:
        n = max(1, int(d / .14))
        for i in range(n + 1):
            f = i / n
            o.s.box('flat', (x0 + (x1 - x0) * f, y + h / 2, z0 + (z1 - z0) * f), (.022, h, .022) if i % 9 else (.05, h, .05), t, top=False, C=(.30, .31, .33, .4))
        o.s.box('flat', (m[0], y + .12, m[1]), (d, .03, .03), t, C=(.30, .31, .33, .4))
    if solid:
        o.solid((m[0], y + h / 2 + .1, m[1]), (d, h + .3, .1), t)


def door(o, ax, at, u0, u1, y, h=2.15, col=(.46, .32, .20), shut=True, side=1, glass=False):
    """门扇。开着的门贴墙放，不挡路"""
    w = u1 - u0
    mat, C = ('glass', {}) if glass else ('flat', dict(C=tuple(col) + (.5,)))
    P = lambda u, d: (u, at + d) if ax == 'x' else (at + d, u)
    if shut:
        x, z = P((u0 + u1) / 2, 0)
        o.s.box(mat, (x, y + h / 2, z), (w, h, .05) if ax == 'x' else (.05, h, w), 0, **C)
        for sg in (-1, 1):
            x, z = P(u1 - .12, sg * .05)
            o.s.box('flat', (x, y + 1.02, z), (.14, .03, .05) if ax == 'x' else (.05, .03, .14), 0, C=STEEL)
    else:
        x, z = P(u0 + .03, side * w / 2)
        o.s.box(mat, (x, y + h / 2, z), (.05, h, w) if ax == 'x' else (w, h, .05), 0, **C)


# ---------- 房间陈设 ----------
def furnish(kind, o, R, r, y, h, sd, rng):
    """r=(x0,z0,x1,z1) 内净；sd 走廊在哪边(n/s)。u 从左到右，d 从走廊往窗边"""
    x0, z0, x1, z1 = r
    W, D = x1 - x0, z1 - z0
    f = 1 if sd == 'n' else -1
    zc = z0 if sd == 'n' else z1
    P = lambda u, d: (x0 + u, zc + f * d)
    IN, OUT = (0.0, math.pi) if f > 0 else (math.pi, 0.0)        # 朝窗、朝走廊
    LF, RT = math.pi / 2, -math.pi / 2                           # 靠左墙的朝右、靠右墙的朝左
    put = lambda k, u, d, yaw=0, c=(1, 1, 1), hard=True: item(o, k, *(P(u, d)[0], y, P(u, d)[1]), yaw, c, hard)
    if kind == 'dorm':
        for d in (1.9, 4.05):
            for u, yw in ((.52, LF), (W - .52, RT)):
                put('bed', u, d + .2, yw, rng.choice(((.45, .62, .86), (.86, .62, .60), (.60, .76, .60), (.84, .82, .74))))
        put('plantpot', W - .3, D - .4, 0, hard=False)
        for u0, u1 in ((.12, .62), (W - .62, W - .12)):                 # 窗帘拉在两边
            for i in range(5):
                a = u0 + (u1 - u0) * i / 5
                q = sorted((P(0, D - .16 - .05 * (i % 2))[1], P(0, D - .06)[1]))
                R.box(x0 + a, y + .25, q[0], x0 + a + (u1 - u0) / 5, y + h - .25, q[1], PAINT, (.66, .52, .36))
        R.box(P(0, 0)[0] + .05, y, min(P(0, .25)[1], P(0, .8)[1]), P(.55, 0)[0], y + 2.0, max(P(0, .25)[1], P(0, .8)[1]), METAL, (.30, .46, .68), solid=True)
    elif kind == 'class':
        n, m = int((D - 3.2) / 1.05), max(1, int((W - 1.2) / 1.75))
        # 黑板在左墙，座位朝左
        n, m = int((W - 3.4) / 1.05), max(1, int((D - 1.0) / 1.6))
        for i in range(n):
            for j in range(m):
                put('desk2', 3.2 + i * 1.05, .9 + (j + .5) * (D - 1.4) / m, -LF, hard=False)
        o.solid((x0 + 3.2 + (n - 1) * .525, y + .4, (z0 + z1) / 2 + f * .2), (0.01, .1, .01))
        for j in range(m):
            u, d = P(3.2 + (n - 1) * .525, .9 + (j + .5) * (D - 1.4) / m)
            o.solid((u, y + .4, d), (n * 1.05, .8, 1.15))
        put('lectern', 1.5, D * .72, LF)
        zc_ = (z0 + z1) / 2
        o.s.box('flat', (x0 + .10, y + 1.75, zc_), (.05, 1.3, min(4.4, D - 1.2)), 0, bottom=True, C=(.05, .16, .12, .6))
        o.s.box('flat', (x0 + .10, y + 1.06, zc_), (.10, .05, min(4.4, D - 1.2)), 0, C=(.7, .7, .7, .3))
        sign(o, 'screen', (x0 + .15, y + 2.0, zc_ + .9), (1, 0), 1.05, 1.9, mat='signlit')
    elif kind == 'lab':
        n = max(1, int((D - 1.6) / 2.2))
        for j in range(n):
            d = 1.3 + (j + .5) * (D - 1.6) / n
            for i in range(max(1, int((W - 1.4) / 3.4))):
                put('labbench', 2.1 + i * 3.4, d, 0)
        for u in np.arange(1.0, W - 1.0, 1.9):
            if u > 2.2:
                put('shelfb', u, .30, IN)
        sign(o, 'lab_rule', (*((x1 - .02, y + 2.35, (z0 + z1) / 2)),), (-1, 0), .3)
    elif kind == 'office':
        for i in range(max(1, int((W - .6) / 2.2))):
            for j in range(max(1, int((D - 1.8) / 2.3))):
                put('office', 1.3 + i * 2.2, 2.4 + j * 2.3, IN if (i + j) % 2 else OUT)
        put('shelfb', W - 1.0, .30, IN)
        put('plantpot', W - .4, D - .5, 0, hard=False)
    elif kind == 'study':
        for i in range(max(1, int((W - .6) / 3.0))):
            for j in range(max(1, int((D - 1.6) / 2.6))):
                put('wtable', 1.6 + i * 3.0, 2.3 + j * 2.6, 0)
        for u in np.arange(2.8, W - .8, 1.7):
            put('shelfb', u, .30, IN)
    elif kind == 'dstudy':
        # 绿墙自习室：单人桌、六边形灯、靠墙一条白色长台
        for i in range(max(1, int((W - 1.0) / 1.7))):
            for j in range(max(1, int((D - 2.6) / 1.5))):
                put('desk2', 1.2 + i * 1.7, 1.7 + j * 1.5, OUT)
        q = sorted((P(0, D - .5)[1], P(0, D - .04)[1]))
        R.box(x0 + .4, y + 1.0, q[0], x1 - .4, y + 1.05, q[1], PAINT, (.92, .92, .91), bottom=True, solid=True)
        for u in np.arange(.9, W - .6, .9):
            put('barstool', u, D - .85, IN, (.86, .86, .85), hard=False)
        for i in range(max(1, int(W / 2.6))):
            c = P((i + .5) * W / max(1, int(W / 2.6)), D * .5)
            for a in range(6):
                t = a * math.pi / 3
                o.s.box('glow_white', (c[0] + .52 * math.cos(t), y + h - .22, c[1] + .52 * math.sin(t)), (.05, .04, .60), t, bottom=True)
    elif kind == 'clobby':
        # 楼层休息厅：亮白地砖，红白两色圆角沙发，绿植
        for i in range(max(1, int((W - 1.0) / 2.3))):
            put('msofa', 1.0 + i * 2.3, D - .75, OUT, (.86, .85, .82))
            put('msofa', 1.9 + i * 2.3, D - .75, OUT, (.66, .10, .09))
            put('rtable', 1.45 + i * 2.3, D - 2.1, 0, hard=False)
        for u in (.4, W - .4):
            put('plantpot', u, D - 1.6, 0, hard=False)
        for i in range(int(W / .5)):
            a = x0 + (i + .5) * .5
            R.box(a - .05, y + h - .22, z0 + .3, a + .05, y + h - .02, z1 - .3, PAINT, (.72, .60, .44), bottom=True)
    elif kind == 'meet':
        put('wtable', W / 2 - 1.1, D * .5, 0)
        put('wtable', W / 2 + 1.1, D * .5, 0)
        sign(o, 'screen', (x0 + .10, y + 1.75, (z0 + z1) / 2), (1, 0), 1.0, 2.0, mat='signlit')
        put('plantpot', W - .4, D - .5, 0, hard=False)
    elif kind == 'laundry':
        for i in range(int((W - .4) / .68)):
            put('washer', .5 + i * .68, D - .45, OUT)
            if D > 5 and i * .68 > 1.6:
                put('washer', .5 + i * .68, .42, IN)
        put('wtable', W / 2, D / 2, 0)
    elif kind == 'gym':
        for i in range(int((W - 1) / 1.3)):
            put('tread', .9 + i * 1.3, D - 1.2, IN)
        for i in range(int((W - 3) / 2.4)):
            put('wrack', 3.4 + i * 2.4, .6, IN)
        R.floor(x0 + .4, min(P(0, 1.6)[1], P(0, D - 2.6)[1]), x1 - .4, max(P(0, 1.6)[1], P(0, D - 2.6)[1]), y + .012, CARPET, (.12, .14, .16))
    elif kind == 'music':
        put('piano', W / 2, D - 1.1, OUT)
        put('sofa', 1.2, 2.2, LF)
    elif kind == 'art':
        for i in range(max(1, int((W - 1) / 1.7))):
            for j in range(max(1, int((D - 2) / 2.0))):
                put('easel', 1.1 + i * 1.7, 2.1 + j * 2.0, (.3 * ((i + j) % 3) - .3) + OUT)
        put('shelfb', W - 1.0, .30, IN)
    elif kind == 'make':
        for i in range(max(1, int((W - 1) / 3.4))):
            put('labbench', 2.1 + i * 3.4, D * .55, 0)
        for i in range(max(1, int((W - 1) / 1.6))):
            put('printer3d', 1.0 + i * 1.6, D - .5, OUT)
        put('shelfb', W - 1.0, .30, IN)
    elif kind == 'serv':
        n = int((W - 1) / 2.0)
        for i in range(n):
            put('office', 1.4 + i * 2.0, D - 2.0, OUT)
        put('sofa', 3.4, 1.5, IN)
        put('sofa', 5.8, 1.5, IN)
        put('plantpot', W - .5, .8, 0, hard=False)
    elif kind == 'store':
        for i in range(int((W - .4) / 2.1)):
            put('xshelf', 1.3 + i * 2.1, D - .5, OUT)


FL = {'dorm': (TILE, (.84, .79, .68), .34), 'dstudy': (TILE, (.80, .80, .78), .4), 'clobby': (TILE, (.87, .87, .85), .7), 'class': (TILE, (.76, .75, .71), .35), 'lab': (EPOXY, (.50, .60, .60), .35), 'office': (TILE, (.72, .72, .70), .3), 'study': (WOOD, (.60, .44, .28), .12), 'meet': (CARPET, (.24, .28, .34)), 'laundry': (TILE, (.70, .76, .78), .4),
      'gym': (EPOXY, (.20, .22, .24), .3), 'music': (WOOD, (.56, .38, .24), .12), 'art': (CONC, (.80, .80, .78)), 'make': (EPOXY, (.42, .46, .50), .35), 'serv': (TILE, (.82, .81, .78), .45), 'store': (CONC, (.7, .7, .68)), 'lobby': (TILE, (.84, .83, .80), .55)}
WALL = {'dorm': (PAINT, (.88, .88, .86)), 'study': (PAINT, (.86, .84, .78)), 'dstudy': (PAINT, (.50, .68, .52)), 'clobby': (PAINT, (.90, .90, .89)), 'music': (WOOD, (.60, .46, .34)), 'lab': (PAINT, (.88, .90, .90)), 'gym': (PAINT, (.74, .76, .78))}
PLATE = {'class': 'r_class', 'lab': 'r_lab', 'office': 'r_office', 'study': 'r_study', 'dstudy': 'r_study', 'meet': 'r_meet', 'music': 'r_music', 'art': 'r_art', 'make': 'r_make', 'serv': 'r_serv', 'laundry': 'laundry', 'gym': 'fitness'}


def wing(o, b, X0, X1, zn, zs, cz, y, h, fh, north, south, cw=2.6, seed=1, ends=(None, None), out=('n', 's'), cor=(TILE, (.76, .75, .72), .4), fine=True, wy=None, th=.3):
    """一层：东西向走廊，两侧房间。north/south = [(宽, 种类, 开门)]，宽按比例铺满；种类 None 为空(留给楼梯等)。
    zn/zs 外墙面；out 里没有的一侧不砌外墙(挨着别的房间)。返回各房间的范围"""
    rng = random.Random(seed)
    ca, cb = cz - cw / 2, cz + cw / 2
    rooms = []
    gap = {'n': [], 's': []}
    for sd, lst, zo, zi in (('n', north, zn, ca), ('s', south, zs, cb)):
        if not lst:
            continue
        k = (X1 - X0) / sum(q[0] for q in lst)
        u = X0
        ext = sd in out
        for w, kind, op in lst:
            u0, u1 = u, u + w * k
            u = u1
            lo, hi = sorted((zo + (th if sd == 'n' else -th) * ext, zi))
            rooms.append((kind, sd, u0, u1, lo, hi, op))
            if kind is None:
                gap[sd].append((u0 + .1, u1 - .1, y, y + h))
                continue
            # 外窗
            n = max(1, round((u1 - u0) / 3.4))
            bw = (u1 - u0) / n
            sill, head = (wy or (.92, min(h - .35, 2.75)))
            ops = []
            if isinstance(kind, tuple):                                # 通连廊的过道：外墙开门洞，朝走廊整面敞开
                ops = [(kind[1], kind[2], y, y + 2.6)]
            elif op:
                for i in range(n):
                    a, c = u0 + i * bw + bw * .18, u0 + (i + 1) * bw - bw * .18
                    ops.append((a, c, y + sill, y + head))
            if ext:
                skin(o, b, sd, zo, u0, u1, y, y + fh, ops, ty=BLANK if op else b['fty'], bw=bw, th=th)
                for a, c, p, q in ops if not isinstance(kind, tuple) else ():
                    I.window(o, sd, zo, a, c, p, q, pane=.85)
            dw = 1.0 if kind in ('dorm', 'music', 'office', 'store') else 1.3
            dx = u0 + (.35 if kind == 'dorm' else .5) + (0 if kind != 'dorm' else (u1 - u0) / 2 - .85)
            dop = (dx, dx + dw, y, y + 2.15)
            if isinstance(kind, tuple):
                dop = (u0 + .15, u1 - .15, y, y + 2.55)
            gap[sd].append(dop) if op else None
            ax = zi
            if op:
                inner = {'n': [], 's': []}
                far, near = (('n', 's') if sd == 'n' else ('s', 'n'))
                inner[far] = [(a, c, p - y, q - y) for a, c, p, q in ops]
                inner[near] = [(dop[0], dop[1], 0, dop[3] - y)]
                R = I.room(o, u0, lo, u1, hi, y, h, fl=FL.get(kind, FL['class']), wl=WALL.get(kind, (PAINT, (.88, .87, .83))), op=inner, amb=.20, dado=(PAINT, (.42, .58, .52), 1.1) if kind == 'class' else None)
                for a, c, p, q in ops:
                    R.lamp((a + c) / 2, (p + q) / 2, (zo + (.7 if sd == 'n' else -.7)) if ext else (lo + hi) / 2, 5.5 if sd == 's' else 3.5, DAY)
                if not isinstance(kind, tuple):
                    furnish(kind, o, R, (u0 + .1, lo + .1, u1 - .1, hi - .1), y + .005, h, near, rng)
                    door(o, 'x', ax, dop[0], dop[1], y, shut=False, side=-1 if sd == 'n' else 1)
                R.flush()
                I.partition(o, 'z', u0, lo, hi, y, y + h, th=.12, frame=(.5, .4, .3))
                I.partition(o, 'z', u1, lo, hi, y, y + h, th=.12, frame=(.5, .4, .3))
            else:
                door(o, 'x', ax + (.05 if sd == 'n' else -.05), dop[0], dop[1], y)
            I.partition(o, 'x', ax, u0, u1, y, y + h, [dop] if op else [])
            nn = (0, 1) if sd == 'n' else (0, -1)
            if kind in PLATE:
                sign(o, PLATE[kind], (dop[1] + .55, y + 1.75, ax + nn[1] * .09), nn, .24, .8)
    # 走廊
    C = Room(o, .22)
    C.floor(X0, ca, X1, cb, y, *cor, h=h)
    C.ceil(X0, ca, X1, cb, y + h)
    dd = {'n': [], 's': []}
    for sd, at in (('n', ca), ('s', cb)):
        d2 = .08 if sd == 'n' else -.08
        q = [(a, c, p, v) for a, c, p, v in gap[sd]]
        if (sd == 'n' and north) or (sd == 's' and south):
            dm = b['st'] == 'dorm'
            C.face(sd, at + d2, X0, X1, y, y + 1.2, WTILE if dm else PAINT, (.80, .72, .56) if dm else (.60, .70, .70), q)
            if dm:                                                      # 红色消火栓箱
                for u in np.arange(X0 + 9.4, X1 - 6, 19.0):
                    if not any(a - .6 < u < c + .6 for a, c, p, v in q):
                        o.s.box('flat', (u, y + 1.15, at + d2 * 1.6), (.7, .9, .16), 0, bottom=True, C=(.70, .05, .04, .4))
                        o.s.box('flat', (u, y + 1.15, at + d2 * 2.65), (.56, .70, .02), 0, C=(.50, .16, .14, .2))
            C.face(sd, at + d2, X0, X1, y + 1.2, y + h, PAINT, (.90, .89, .85), q)
    for sd, at, e in (('w', X0, ends[0]), ('e', X1, ends[1])):
        s2 = 1 if sd == 'w' else -1
        if e == 'win':
            q = [(ca + .4, cb - .4, y + .9, y + min(h - .3, 2.6))]
            skin(o, b, sd, at, ca - .2, cb + .2, y, y + fh, q, th=th)
            I.window(o, sd, at, *q[0], pane=.9)
            C.face(sd, at + s2 * th, ca, cb, y, y + h, PAINT, (.90, .89, .85), q)
            C.lamp(at + s2 * .8, y + 1.7, cz, 5, DAY)
        elif e == 'wall':
            C.face(sd, at + s2 * .08, ca, cb, y, y + h, PAINT, (.90, .89, .85))
            o.solid((at, y + h / 2, cz), (.2, h, cw))
    n = max(1, int((X1 - X0) / 4.2))
    for i in range(n):
        C.strip(X0 + (X1 - X0) * (i + .5) / n, cz, y + h, 1.2, .3, 5.0, COOL)
    C.flush()
    for i in range(int((X1 - X0) / 18) + 1):
        x = X0 + 4 + i * 18
        if x < X1 - 2:
            o.s.box('glow_green', (x, y + h - .32, cz), (.5, .18, .05), math.pi / 2, bottom=True)
    return rooms


def shell(o, b, rows):
    """把某几层整圈外墙挖掉，换成自己砌的。rows=[(y0,y1)] 相对一层地面"""
    p = G.pos(b['p'])
    for a, c in zip(p, p[1:] + p[:1]):
        hz = abs(a[1] - c[1]) < .05
        vt = abs(a[0] - c[0]) < .05
        if not (hz or vt):
            continue
        m = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
        n = (0, .3) if hz else (.3, 0)
        out = not G.inside([p], [(m[0] + n[0], m[1] + n[1])])[0]
        sd = ('s' if out else 'n') if hz else ('e' if out else 'w')
        u = sorted((a[0], c[0]) if hz else (a[1], c[1]))
        for y0, y1 in rows:
            b.setdefault('cut', []).append((sd, a[1] if hz else a[0], u[0], u[1], y0, y1))


def lift(o, x, z, sd, stops, name):
    """电梯间：不锈钢门朝 sd。stops=[(标签, 地面高)]"""
    n = {'n': (0, -1), 's': (0, 1), 'w': (-1, 0), 'e': (1, 0)}[sd]
    yaw = math.atan2(n[0], n[1])
    x_, z_, n_ = x, z, n
    out = []
    for k, st in enumerate(stops):
        lab, y = st[:2]
        x, z, n = st[2:] if len(st) > 2 else (x_, z_, n_)        # 车库层的门可以开在别处
        out.append([lab, round(y, 2), round(x + n[0] * 1.3, 2), round(z + n[1] * 1.3, 2), round(math.atan2(-n[0], -n[1]), 3)])
        c = (x + n[0] * .02, z + n[1] * .02)
        ew = lambda a, b_: (a, 0, b_) if n[0] == 0 else (b_, 0, a)
        for s in (-1, 1):
            q = ew(s * .46, 0)
            o.s.box('flat', (c[0] + q[0], y + 1.08, c[1] + q[2]), (.9, 2.1, .05) if n[0] == 0 else (.05, 2.1, .9), 0, C=(.66, .67, .69, .22))
        for s in (-1, 1):
            q = ew(s * 1.0, 0)
            o.s.box('flat', (c[0] + q[0], y + 1.15, c[1] + q[2]), (.16, 2.3, .14) if n[0] == 0 else (.14, 2.3, .16), 0, C=(.50, .51, .53, .25))
        o.s.box('flat', (c[0], y + 2.25, c[1]), (2.16, .2, .14) if n[0] == 0 else (.14, .2, 2.16), 0, bottom=True, C=(.50, .51, .53, .25))
        sign(o, 'lift', (c[0] + n[0] * .09, y + 2.52, c[1] + n[1] * .09), n, .26)
        q = ew(1.28, 0)
        o.s.box('glow_amber' if k == 0 else 'glow_white', (c[0] + q[0] + n[0] * .06, y + 1.2, c[1] + q[2] + n[1] * .06), (.07, .07, .04), 0)
    o.lifts.append(dict(n=name, x=round(x_ + n_[0] * 1.3, 2), z=round(z_ + n_[1] * 1.3, 2), yaw=round(math.atan2(-n_[0], -n_[1]), 3), s=out))


# ---------- 宿舍 ----------
DORMS = {'2': dict(core='n', feat=('lounge', 'vend'), b1=True), '4': dict(core='s', feat=('pp', 'laundry'), b1=True), '1': dict(core='n', feat=('youth', 'lounge')), '3': dict(core='s', feat=('laundry', 'lounge')),
         '5': dict(core='n', feat=('bike', 'vend'), shut=(2, 5)), '6': dict(core='s', feat=('vend', 'express'))}


DARKF = (.05, .05, .055)
ORG = (.86, .26, .10)


def shopfront(o, at, a, c, y0, y1, dr):
    """架空层封起来的那几跨：黑框大玻璃，能进的一跨中间留门"""
    m = (a + c) / 2
    if dr:
        for u0, u1 in ((a, m - 1.0), (m + 1.0, c)):
            I.window(o, 's', at, u0, u1, y0, y1, pane=1.2, frame=DARKF)
        I.window(o, 's', at, m - 1.0, m + 1.0, y0 + 2.5, y1, pane=1.0, frame=DARKF, transom=0)
        for u in (m - .96, m + .96):
            o.s.box('glass', (u, y0 + 1.22, at + .35), (.05, 2.4, .9), 0)
    else:
        I.window(o, 's', at, a, c, y0, y1, pane=1.2, frame=DARKF)


def plinth(o, x, at, key, w=5.2):
    """门外橙红底座上立着白字"""
    z = at + 1.5
    y = o.g.y1(x, z) + K
    o.s.box('flat', (x, y + .28, z), (w, .75, .7), 0, C=(*ORG, .5))
    o.solid((x, y + .5, z), (w, 1.0, .7))
    for u in (-w * .3, w * .3):
        o.s.box('flat', (x + u, y + 1.0, z - .06), (.05, .8, .05), 0, C=(.3, .3, .32, .4))
    sign(o, key, (x, y + 1.22, z + .02), (0, 1), 1.05)


def pipes(R, o, x0, z0, x1, z1, y, h):
    """刷白的顶和管线"""
    R.ceil(x0, z0, x1, z1, y + h - .02, PAINT, (.90, .90, .89))
    n = int((z1 - z0) / 1.3)
    for i in range(n):
        z = z0 + (i + .5) * (z1 - z0) / n
        r = (.05, .09, .06, .13)[i % 4]
        bar(o, (x0 + .1, y + h - .28 - .12 * (i % 3), z), (x1 - .1, y + h - .28 - .12 * (i % 3), z), r, (.88, .88, .87, .5), R=R)
    for i in range(3):
        x = x0 + (i + .5) * (x1 - x0) / 3
        bar(o, (x, y + h - .7, z0 + .1), (x, y + h - .7, z1 - .1), .07, (.88, .88, .87, .5), R=R)


def gridshelf(R, x, y, z, ax, w, hh=2.1):
    """黑网格架，夹着木盒子。ax='x' 沿 x 展开"""
    n = round(w / .5)
    B = lambda u0, u1, d0, d1, h0, h1, c: R.box(*((x + u0, y + h0, z + d0, x + u1, y + h1, z + d1) if ax == 'x' else (x + d0, y + h0, z + u0, x + d1, y + h1, z + u1)), PAINT, c, bottom=True)
    for i in range(n + 1):
        B(i * .5 - .015, i * .5 + .015, -.17, .17, 0, hh, DARKF)
    for j in range(5):
        B(0, n * .5, -.17, .17, j * hh / 4 - .015 if j else 0, j * hh / 4 + .015, DARKF)
    for i in range(n):
        for j in range(4):
            if (i * 3 + j * 5) % 4 == 0:
                B(i * .5 + .03, i * .5 + .47, -.15, .15, j * hh / 4 + .02, (j + 1) * hh / 4 - .03, (.68, .50, .32))


YDOOR = (85.15, 86.75)                          # 北墙通连廊的门


def youth(o, x0, z0, x1, z1, y, h):
    """青年之家（2021 年 4 月启用，1 号楼架空层）。功能区和用色照学校新闻里的照片；会议室在最西头是 KeiTat 确认的(2026-12-23)，舞台和水吧的位置是推断"""
    R = Room(o, .30)
    a, b, c, d = x0 + .02, z0 + .5, x1 - .12, z1 - .5
    CR = (.90, .89, .86)
    R.floor(a, b, c, d, y + .012, TILE, (.66, .66, .65), .45, h)
    pipes(R, o, a, b, c, d, y, h)
    R.face('w', a + .01, b, d, y, y + h, PAINT, CR)
    R.face('n', b + .01, a, c, y, y + h, PAINT, CR, [(*YDOOR, y, y + 2.5)])
    I.partition(o, 'x', z0 + .3, *YDOOR, y, y + 2.5, [(*YDOOR, y, y + 2.5)], frame=DARKF)
    dz = (z1 - 6.2, z1 - 4.2)
    I.partition(o, 'z', x1, z0 + .3, z1 - .3, y, y + h, [(*dz, y, y + 2.5)], frame=DARKF)
    R.face('e', c, b, d, y, y + h, PAINT, CR, [(*dz, y, y + 2.5)])
    for i in range(3):
        for j in range(4):
            R.strip(a + (i + .5) * (c - a) / 3, b + (j + .5) * (d - b) / 4, y + h - .75, 1.6, .16, 6.5, WARM if j > 1 else COOL)
    for u in (x0 + 3.7, x0 + 11.2):
        R.lamp(u, y + 2.2, z1 - 1.0, 14, DAY)
    # 吧台：靠东墙，黑白灰立方花砖
    bx, bz0, bz1 = c - 2.4, z1 - 13.6, z1 - 7.4
    R.box(bx - .3, y, bz0, bx + .3, y + 1.05, bz1, PAINT, (.92, .92, .90), solid=True)
    R.box(bx - .42, y + 1.05, bz0 - .1, bx + .34, y + 1.10, bz1 + .1, WOOD, (.62, .44, .28), bottom=True)
    n = int((bz1 - bz0) / .3)
    for i in range(n):
        for j in range(3):
            q = bz0 + i * .3
            R.box(bx - .315, y + .1 + j * .3, q, bx - .3, y + .4 + j * .3, q + .3, PAINT, ((.93, .93, .92), (.05, .05, .055), (.5, .5, .5))[(i + j) % 3], top=False)
    for i in range(5):
        item(o, 'barstool', bx - .8, y, bz0 + .8 + i * 1.15, math.pi / 2, (.70, .50, .30), hard=False)
    R.box(c - .55, y, bz0, c - .02, y + .9, bz1, PAINT, (.86, .86, .85), solid=True)
    for i, (w_, h_, cc) in enumerate(((.7, .45, (.12, .12, .13)), (.35, .5, (.6, .61, .63)), (.35, .38, (.1, .1, .11)), (.5, .3, (.75, .1, .08)))):      # 咖啡机、磨豆机
        q = bz0 + .7 + i * 1.35
        R.box(c - .5, y + .9, q, c - .12, y + .9 + h_, q + w_, PAINT, cc)
    for i in range(3):
        o.s.box('flat', (bx, y + 2.5, bz0 + 1.2 + i * 1.9), (.26, .22, .26), 0, bottom=True, C=(.04, .04, .045, .4))
        o.s.box('glow_warm', (bx, y + 2.38, bz0 + 1.2 + i * 1.9), (.2, .03, .2), 0, bottom=True, top=False)
        bar(o, (bx, y + 2.6, bz0 + 1.2 + i * 1.9), (bx, y + h - .5, bz0 + 1.2 + i * 1.9), .01, (.03, .03, .03, .5))
    o.spots.append(('vend', round(bx - 1.1, 2), round(y, 2), round((bz0 + bz1) / 2, 2), math.pi / 2))
    # 靠西墙一长条褐色皮沙发、圆桌
    for i in range(8):
        item(o, 'msofa', a + .52, y, z1 - 2.6 - i * .9, math.pi / 2, (.52, .30, .15))
    for i in range(4):
        item(o, 'rtable', a + 1.75, y, z1 - 3.1 - i * 1.8, 0, hard=False)
    # 中间几组：灰、珊瑚红
    for x, z, yw, cc in ((x0 + 6.3, z1 - 3.4, 0, (.45, .46, .48)), (x0 + 7.2, z1 - 3.4, 0, (.45, .46, .48)), (x0 + 8.1, z1 - 3.4, 0, (.45, .46, .48)), (x0 + 6.0, z1 - 8.6, math.pi / 2, (.84, .32, .24)), (x0 + 6.0, z1 - 9.5, math.pi / 2, (.84, .32, .24)), (x0 + 6.9, z1 - 10.4, 0, (.84, .32, .24))):
        item(o, 'msofa', x, y, z, yw, cc)
    for i, (x, z) in enumerate(((x0 + 6.6, z1 - 2.0), (x0 + 7.9, z1 - 1.9), (x0 + 7.4, z1 - 8.7), (x0 + 8.3, z1 - 9.4))):
        item(o, 'pouf', x, y, z, 0, ((.86, .66, .2), (.3, .5, .56), (.80, .80, .78), (.45, .46, .48))[i])
    gridshelf(R, x0 + 4.6, y, z1 - 6.4, 'x', 4.0)
    o.solid((x0 + 6.6, y + 1.05, z1 - 6.4), (4.0, 2.1, .36))
    # 舞台：靠北墙东段（会议室占了西头，推断），蓝光玻璃台阶和大屏
    s0, s1 = YDOOR[1] + .25, c - .4
    R.box(s0, y, b, s1, y + .36, b + 3.4, WOOD, (.30, .22, .16), solid=True)
    R.box(s0, y, b + 3.4, s1, y + .18, b + 3.8, PAINT, (.55, .70, .85), solid=True)
    for q, hh in ((b + 3.42, .30), (b + 3.82, .12)):
        R.face('n', q, s0, s1, y + hh - .05, y + hh, PAINT, (.15, .45, 1.0), glow=1.0)
    m = (s0 + s1) / 2
    o.s.box('flat', (m, y + 2.05, b + .12), (4.4, 2.5, .16), 0, bottom=True, C=(.02, .02, .025, .3))
    sign(o, 'screen', (m, y + 2.05, b + .21), (0, 1), 2.3, 4.1, mat='signlit')
    # 玻璃隔出来的会议室：最西头，门朝东
    mx, mz = x0 + 5.8, b + 6.0
    M = [(mx, b, mx, mz - 1.5), (a, mz, mx, mz)]
    for u0, v0, u1, v1 in M:
        L_ = math.dist((u0, v0), (u1, v1))
        t = math.atan2(v1 - v0, u1 - u0)
        o.s.box('glass', ((u0 + u1) / 2, y + 1.35, (v0 + v1) / 2), (L_, 2.7, .03), t, top=False)
        o.solid(((u0 + u1) / 2, y + 1.35, (v0 + v1) / 2), (L_, 2.7, .08), t)
        for hh in (.03, 2.7):
            o.s.box('flat', ((u0 + u1) / 2, y + hh, (v0 + v1) / 2), (L_, .06, .07), t, bottom=True, C=(*DARKF, .4))
        k = max(1, round(L_ / 1.4))
        for i in range(k + 1):
            o.s.box('flat', (u0 + (u1 - u0) * i / k, y + 1.35, v0 + (v1 - v0) * i / k), (.05, 2.7, .05), 0, C=(*DARKF, .4))
    item(o, 'wtable', (mx + a) / 2, y, b + 2.7, math.pi / 2)
    sign(o, 'screen', (a + .04, y + 1.7, b + 2.7), (1, 0), 1.0, 1.8, mat='signlit')
    for x, z in ((a + .5, z1 - 1.2), (c - .6, z1 - 1.3), (x0 + 7.0, b + 4.7), (c - .5, bz0 - .7)):
        item(o, 'plantpot', x, y, z, 0, hard=False)
    R.flush()
    plinth(o, x0 + 9.2, z1, 'youth')


def yuedong(o, x0, z0, x1, z1, y, h):
    """悦动空间（2021 年 4 月启用，5 号楼架空层南侧）。器材种类、朝南进门、水吧和卫生间的方位照学校公布的平面图和照片"""
    R = Room(o, .30)
    a, b, c, d = x0 + .12, z0 + .12, x1 - .12, z1 - .5
    G_ = (.62, .63, .64)
    R.floor(a, b, c, d, y + .012, EPOXY, (.34, .35, .36), .35, h)
    pipes(R, o, a, b, c, d, y, h)
    dr = (x1 - 8.6, x1 - 6.8)
    for sd, at in (('w', x0), ('e', x1)):
        I.partition(o, 'z', at, z0, z1 - .3, y, y + h)
        R.face(sd, a if sd == 'w' else c, b, d, y, y + h, PAINT, G_)
    I.partition(o, 'x', z0, x0, x1, y, y + h, [(*dr, y, y + 2.4)], frame=DARKF)
    R.face('n', b, a, c, y, y + h, PAINT, G_, [(*dr, y, y + 2.4)])
    E = Room(o, .26)                                                    # 朝架空层的一面
    E.face('s', z0 - .10, x0, x1, y, y + h, PAINT, (.90, .90, .88), [(*dr, y, y + 2.4)])
    E.face('e', x0 - .10, z0, z1 - .5, y, y + h, PAINT, (.90, .90, .88))
    E.face('w', x1 + .10, z0, z1 - .5, y, y + h, PAINT, (.90, .90, .88))
    E.lamp((x0 + x1) / 2, y + 2.4, z0 - 2.4, 9)
    E.flush()
    sign(o, 'yuedong', ((dr[0] + dr[1]) / 2, y + 2.95, z0 - .12), (0, -1), .7)
    for i in range(5):
        R.strip(a + (i + .5) * (c - a) / 5, (b + d) / 2, y + h - .75, 1.8, .16, 7, COOL)
    for u in (x0 + 3.4, x0 + 10.4, x0 + 17.4):
        R.lamp(u, y + 2.2, z1 - 1.0, 13, DAY)
    for z in (b + 3.3, d - 2.7):                                        # 地上的黄线
        R.floor(a, z, c, z + .07, y + .018, PAINT, (.92, .72, .06))
    for i in range(5):
        item(o, 'tread', x0 + 1.3 + i * 1.15, y, d - 1.35, 0)
    for i in range(6):
        item(o, 'spin', x0 + 7.9 + i * .92, y, d - 1.2, 0)
    for i in range(3):
        item(o, 'rower', x0 + 1.4 + i * 1.2, y, b + 1.6, 0)
    for i in range(3):
        item(o, 'wrack', x0 + 6.1 + i * 2.1, y, b + .55, 0)
    gridshelf(R, x1 - 6.0, y, b + .25, 'x', 2.0)
    o.solid((x1 - 5.0, y + 1.05, b + .25), (2.0, 2.1, .36))
    # 水吧，东南角
    R.box(x1 - 3.2, y, d - 2.9, x1 - 2.7, y + 1.05, d - .5, PAINT, (*ORG,), solid=True)
    R.box(x1 - 3.3, y + 1.05, d - 3.0, x1 - 2.6, y + 1.10, d - .4, WOOD, (.62, .44, .28), bottom=True)
    item(o, 'vend', x1 - .6, y, d - 1.8, -math.pi / 2, (.10, .30, .62))
    # 卫生间，东北角（不开放）
    R.box(x1 - 3.4, y, b, c, y + h - .02, b + 2.8, PAINT, (.80, .81, .82), top=False, solid=True)
    door(o, 'x', b + 2.84, x1 - 2.6, x1 - 1.7, y, col=(.70, .52, .34))
    for x, z in ((a + .4, b + .5), (x1 - 4.0, d - .5)):
        item(o, 'plantpot', x, y, z, 0, hard=False)
    o.spots.append(('gym', round(x0 + 1.3, 2), round(y, 2), round(d - 2.6, 2), 0.0))
    R.flush()
    plinth(o, x0 + 9.0, z1, 'yuedong')


def dorm_plan(b):
    """挖洞要在砌墙之前定。底层整圈自己砌，二层也自己砌"""
    no = b['no']
    d = b['dp'] = dict(DORMS[no])
    p = b['p']
    x0, x1, z0, z1 = min(q[0] for q in p), max(q[0] for q in p), min(q[1] for q in p), max(q[1] for q in p)
    if no == '1':
        z0 = -11.9
    d['r'] = (x0, z0, x1, z1)
    if no == '1':                                    # 青年之家占的两跨
        d['shut'] = (1, 3)
    b['cut'] = []
    for sd, at, u0, u1 in (('n', z0, x0, x1), ('s', z1, x0, x1), ('w', x0, z0, z1), ('e', x1, z0, z1)):
        b['cut'].append((sd, at, u0, u1, 0, 8.0))


def dorm(o, b):
    d = b['dp']
    x0, z0, x1, z1 = d['r']
    y, y2 = b['y0'], b['y0'] + 4.6
    b['lay'], b['tin'], b['fty'] = WP, (1.12, .87, .52), DORM         # 二层是米黄底座（2021-10 街景全景）
    W, D = x1 - x0, z1 - z0
    cz = (z0 + z1) / 2
    H1, H2 = 4.15, 3.05
    rng = random.Random(int(b['no']))
    x_c = d['cx'] = (3.6 if b['no'] == '2' else 10.6 if b['no'] == '4' else (x0 + x1) / 2)
    cn = d['core'] == 'n'
    cw = 8.4                                         # 楼电梯间半宽在内的总宽
    c0, c1 = x_c - cw / 2, x_c + cw / 2
    # ---- 架空层 ----
    n = max(6, round(W / 7.2))
    bw = W / n
    cols = [x0 + i * bw for i in range(n + 1)]
    ent = {'n': [], 's': []}
    for sd, at in (('n', z0), ('s', z1)):
        ops = []
        for i in range(n):
            a, c = cols[i] + .45, cols[i + 1] - .45
            if b['no'] == '1' and sd == 'n' and i in (1, 2):
                if i == 2:                           # 青年之家的北墙，只对着连廊开一道门
                    ops.append((*YDOOR, y, y + 2.5))
                continue
            if i in (0, n - 1):
                continue                             # 两头各一跨是设备间
            if (cn if sd == 'n' else not cn) and a < c1 + .4 and c > c0 - .4:
                continue                             # 楼电梯间那几跨不开
            ops.append((a, c, y, y + 3.7))
        skin(o, b, sd, at, x0, x1, y, y + 4.6, ops, tint=(1.08, .86, .54), layer=WP, th=.5)
        import links
        pas = links.passes(b, sd, at)
        lk = [j for j, q in enumerate(ops) if any(min(q[1], v) - max(q[0], u) > .9 for u, v in pas)]
        k = len(ops)
        pick = {0, k // 2, k - 1} if k > 4 else {0, k - 1}
        if lk:
            pick = set([j for j in range(k) if j not in lk][:1])
        for j, (a, c, p, q) in enumerate(ops):
            if j in lk:                                # 直接走进连廊，连廊以外的一截装栏杆
                zz = at + (.25 if sd == 'n' else -.25)
                for u, v, *_ in I.cells(a, c, 0, 1, [(max(a, u), min(c, v), 0, 1) for u, v in pas if min(c, v) - max(a, u) > .9]):
                    if v - u > .2:
                        rail(o, u, zz, v, zz, y)
                continue
            if j in pick:
                steps(o, sd, at, a, c, y)
                ent[sd].append((a + c) / 2)
            if sd == 's' and d.get('shut') and cols[d['shut'][0]] - .1 < a < cols[d['shut'][1]]:
                shopfront(o, at, a, c, p, q, j in pick)
            elif j not in pick:
                rail(o, a, at + (.25 if sd == 'n' else -.25), c, at + (.25 if sd == 'n' else -.25), y)
    for sd, at in (('w', x0), ('e', x1)):
        skin(o, b, sd, at, z0, z1, y, y + 4.6, tint=(1.08, .86, .54), layer=WP)
    # 米色底座上的灰色腰线
    for sd, at in (('n', z0), ('s', z1)):
        if True:
            o.s.box('flat', ((x0 + x1) / 2, y + 4.45, at), (W + .5, .34, .34), 0, bottom=True, C=(.30, .29, .29, .7))
    R = Room(o, .30)
    e0, e1 = cols[1], cols[-2]
    R.floor(e0, z0 + .02, e1, z1 - .02, y, EPOXY, (.10, .26, .19), .75, H1)
    R.ceil(e0, z0 + .3, e1, z1 - .3, y + H1, CONC, (.80, .81, .80))
    I.slab(o, x0, z0, x1, z1, y, .4)
    o.solid(((x0 + x1) / 2, y + 4.4, cz), (W, .3, D)) if False else None
    for sd, at in (('w', e0), ('e', e1)):
        q = []
        R.face(sd, at, z0 + .3, z1 - .3, y, y + H1, PAINT, (.90, .90, .88))
        o.solid((at, y + 2.2, cz), (.2, 4.4, D - .4))
        for zz in (cz - 3, cz + 3):
            door(o, 'z', at + (.06 if sd == 'w' else -.06), zz - .7, zz + .7, y, 2.2, (.78, .62, .16))
    if d.get('shut'):
        (youth if b['no'] == '1' else yuedong)(o, cols[d['shut'][0]], z0 if b['no'] == '1' else cz + .9, cols[d['shut'][1]], z1, y, H1)
    for i in range(1, n):
        x = cols[i]
        for z in ([z0 + .55, z0 + D * .36, z1 - D * .36, z1 - .55]):
            if c0 - .6 < x < c1 + .6 and (z < cz + .5 if cn else z > cz - .5):
                continue
            w = .45
            if i in (1, n - 1) and abs(z - cz) > D * .3:
                pass
            R.box(x - w, y + .32, z - w, x + w, y + H1 - .5, z + w, PAINT, (.92, .92, .91), top=False)
            R.box(x - w, y, z - w, x + w, y + .32, z + w, PAINT, (.05, .05, .055), top=False, gloss=.2)
            o.solid((x, y + 2.1, z), (2 * w, 4.2, 2 * w))
        R.box(x - .2, y + H1 - .5, z0 + .5, x + .2, y + H1, z1 - .5, PAINT, (.80, .81, .80), top=False, bottom=True)
    for z in (z0 + D * .36, z1 - D * .36):
        R.box(e0, y + H1 - .45, z - .18, e1, y + H1, z + .18, PAINT, (.80, .81, .80), top=False, bottom=True)
    for z, r, c in ((cz - 1.2, .16, (.62, .10, .08, .5)), (cz + .6, .2, (.66, .68, .70, .3)), (cz + 1.1, .1, (.30, .46, .30, .5))):
        o.s.box('flat', ((e0 + e1) / 2, y + H1 - .66, z), (e1 - e0, r, r), 0, bottom=True, C=c)
    for i in range(1, n - 1):
        for z in (z0 + D * .2, cz, z1 - D * .2):
            x = (cols[i] + cols[i + 1]) / 2
            if c0 < x < c1 and (z < cz if cn else z > cz):
                continue
            R.strip(x, z, y + H1 - .1, 1.3, .24, 6.5, COOL)
    for sd, z in (('n', z0 - .5), ('s', z1 + .5)):
        for x in ent[sd]:
            R.lamp(x, y + 2.2, z, 13 if sd == 's' else 8, DAY)
    # ---- 楼电梯间 ----
    za, zb = (z0 + .3, cz - 1.3) if cn else (cz + 1.3, z1 - .3)      # 占北半边或南半边
    front = zb if cn else za                                           # 朝走廊的一面
    fs = 's' if cn else 'n'                                            # 从里看，墙在哪边
    k = 1 if cn else -1
    lx = c0 + 1.7                                                      # 电梯中线
    sx0, sx1 = c0 + 3.4, c1                                            # 楼梯间
    op1 = [(sx0 + .5, sx1 - .4, y, y + 2.9)]
    for yy, hh, op in ((y, H1, op1), (y2, H2, [(sx0 + .5, sx1 - .4, y2, y2 + 2.4)])):
        E = Room(o, .26)
        # 外面(朝大厅)的墙
        E.face('n' if cn else 's', front + k * .01, c0, c1, yy, yy + hh, WTILE if yy == y else PAINT, (.86, .84, .78), op)
        E.lamp((c0 + c1) / 2, yy + 2.2, front + k * 2.0, 7, WARM)
        E.flush()
        I.partition(o, 'x', front - k * .1, c0, c1, yy, yy + hh, op, frame=(.55, .56, .58))
        for x, sd in ((c0, 'e'), (c1, 'w')):
            if yy == y:
                R.face(sd, x - (.01 if sd == 'e' else -.01), za, zb, yy, yy + hh, PAINT, (.90, .90, .88))
            o.solid((x, yy + 2.2, (za + zb) / 2), (.16, 4.4, zb - za))
    # 楼梯：折返跑。宽 sx0..sx1，进深 za..zb
    S = Room(o, .28)
    mid_ = (sx0 + sx1) / 2
    zf = front - k * 1.5                     # 起步
    zt = zf - k * min(5.0, abs(zb - za) - 3.2)                        # 休息平台
    zr = za if cn else zb
    ym = (y + y2) / 2
    I.stairs(S, 'z', zf, zt, sx0 + .1, mid_ - .1, y, ym)
    I.stairs(S, 'z', zt, zf, mid_ + .1, sx1 - .1, ym, y2)
    q0, q1 = sorted((zt, zr))
    S.floor(sx0, q0, sx1, q1, ym, STONE, (.72, .71, .68))
    S.ceil(sx0, q0, sx1, q1, ym - .2, PAINT, (.84, .84, .82))
    I.slab(o, sx0, q0, sx1, q1, ym, .2)
    q0, q1 = sorted((zf, front))
    S.floor(sx0, q0, sx1, q1, y2, TILE, (.78, .77, .74), .3)
    S.ceil(sx0, q0, sx1, q1, y2 - .25, PAINT, (.84, .84, .82))
    I.slab(o, sx0, q0, sx1, q1, y2, .25)
    rail(o, sx0 + .1, zf, mid_ - .1, zf, y2)
    S.floor(sx0, za, sx1, zb, y + .004, TILE, (.78, .77, .74), .3)
    S.ceil(sx0, za, sx1, zb, y2 + H2, PAINT, (.88, .88, .86))
    for sd, at in (('w', sx0 + .02), ('e', sx1 - .02)):
        S.face(sd, at, za, zb, y, y2 + H2, PAINT, (.90, .89, .85))
    o.solid((sx0, (y + y2) / 2 + 1.5, (za + zb) / 2), (.16, 7.8, zb - za))
    S.face('n' if cn else 's', zr, sx0, sx1, y, y2 + H2, PAINT, (.90, .89, .85))
    S.face(fs, front - k * .18, sx0, sx1, y, y + 4.4, PAINT, (.90, .89, .85), op1)
    S.face(fs, front - k * .18, sx0, sx1, y2, y2 + H2, PAINT, (.90, .89, .85), [(sx0 + .5, sx1 - .4, y2, y2 + 2.4)])
    for yy in (y + 3.9, y2 + H2 - .05):
        S.lamp(mid_, yy - .3, zf - k * 2.0 if yy > y2 else zt - k * .8, 9)
    S.strip(mid_, zf - k * 2.2, y2 + H2, 1.2, .3, 5)
    S.strip(mid_, zf + k * .7, y2 - .25, 1.0, .3, 5)
    S.flush()
    sign(o, 'stair', ((sx0 + sx1) / 2, y + 3.2, front + k * .03), (0, k), .34)
    top = b['ytop'] - 1.2
    stops = [('一层架空层', y), ('二层宿舍', y2), ('天台', top)]
    if d.get('b1'):
        far = front > L.GAR[3] - 3                              # 2 号楼在车库南墙外，车库层的门开在南墙上
        stops = [('地下车库', L.GAR_Y, lx, L.GAR[3] - .04, (0, -1)) if far else ('地下车库', L.GAR_Y)] + stops
    lift(o, lx, front + k * .04, fs, stops, b['name'])
    sign(o, 'hall_up', (lx, y + 3.0, front + k * .03), (0, k), .34, 3.0)
    # 天台：电梯小屋和护栏
    I.slab(o, x0, z0, x1, z1, top, .4)
    hz = front - k * 1.6
    o.s.box('facade', (lx, top + 1.5, hz), (3.6, 3.0, 3.0), 0, C=(.72, .70, .66), **wallk(WP))
    o.solid((lx, top + 1.5, hz), (3.6, 3.0, 3.0))
    if d.get('b1') and not far:
        B = Room(o, .3)
        gy = L.GAR_Y
        ax, az = lx, front - k * 1.6
        B.box(ax - 1.8, gy, az - 1.5, ax + 1.8, gy + L.GAR_H, az + 1.5, WTILE, (.80, .84, .86), top=False)
        B.lamp(ax, gy + 2.6, front + k * 2.2, 8, WARM)
        B.flush()
        o.solid((ax, gy + 1.7, az), (3.6, 3.4, 3.0))
        L.LIFT_B1.append((ax, az, k))                           # 车库照这个留空，不再另外手写位置
    # ---- 架空层里的东西 ----
    zz = cz + k * D * .22
    span = (e0 + 1.2, c0 - 1.0), (c1 + 1.0, e1 - 1.2)
    for (a, c), ft in zip(span, d['feat']):
        m = (a + c) / 2
        if ft == 'pp':
            for x in np.arange(a + 2.4, c - 1, 5.0):
                item(o, 'pingpong', x, y, cz - 2.6)
                item(o, 'pingpong', x, y, cz + 2.8)
            sign(o, 'pp', (a - 1.15, y + 2.8, cz), (1, 0), .6)
            o.spots.append(('pingpong', round(a + 2.4, 2), round(y, 2), round(cz - 2.6 + 1.5, 2), 0.0))
        elif ft == 'lounge':
            for x in np.arange(a + 1.6, c - 1, 4.2):
                item(o, 'wtable', x, y, cz - 2.8, 0)
                item(o, 'sofa', x, y, cz + 3.0, 0)
                item(o, 'plantpot', x + 1.7, y, cz + 3.0, 0, hard=False)
            sign(o, 'lounge', (a - 1.15 if a < x_c - 5 else c + 1.15, y + 2.8, cz), (1 if a < x_c - 5 else -1, 0), .6)
        elif ft == 'vend':
            for i in range(3):
                item(o, 'vend', a + 1.0 + i * 1.3, y, cz - k * .4 - k * 3.0, 0 if cn else math.pi, ((.80, .10, .08), (.10, .30, .62), (.10, .46, .34))[i])
            o.spots.append(('vend', round(a + 1.0, 2), round(y, 2), round(cz - k * 3.4 + (.9 if cn else -.9), 2), 0.0))
            for i in range(int((c - a - 6) / 1.9)):
                item(o, 'locker', a + 6 + i * 1.9, y, cz + k * 3.6, math.pi if cn else 0)
        elif ft == 'laundry':
            for i in range(int((c - a - 1) / .7)):
                item(o, 'washer', a + .8 + i * .7, y, cz - .32, math.pi)
                item(o, 'washer', a + .8 + i * .7, y, cz + .32, 0)
            sign(o, 'laundry', (a - 1.15 if a < x_c - 5 else c + 1.15, y + 2.8, cz), (1 if a < x_c - 5 else -1, 0), .6)
            o.spots.append(('washer', round(m, 2), round(y, 2), round(cz + 1.3, 2), 0.0))
        elif ft == 'fitness':
            for i in range(int((c - a - 1) / 1.35)):
                item(o, 'tread', a + 1.0 + i * 1.35, y, cz - 3.4, 0)
            for i in range(int((c - a - 1) / 2.4)):
                item(o, 'wrack', a + 1.4 + i * 2.4, y, cz + 3.6, math.pi)
            R.floor(a, cz - 1.6, c, cz + 2.4, y + .012, CARPET, (.10, .12, .14))
            sign(o, 'fitness', (a - 1.15, y + 2.8, cz), (1, 0), .6)
            o.spots.append(('gym', round(a + 1.0, 2), round(y, 2), round(cz - 2.0, 2), 0.0))
        elif ft == 'express':
            for i in range(int((c - a - 1) / 2.2)):
                for zq in (-3.4, -1.2, 1.4):
                    item(o, 'xshelf', a + 1.6 + i * 2.2, y, cz + zq, 0)
            o.s.box('flat', (m, y + .55, cz + 4.2), (min(8, c - a - 2), 1.1, .7), 0, C=(.90, .50, .10, .5))
            o.solid((m, y + .55, cz + 4.2), (min(8, c - a - 2), 1.1, .7))
            sign(o, 'express', (m, y + 3.0, cz + 4.6), (0, 1), .7)
            o.s.box('flat', (m, y + 3.0, cz + 4.5), (4.4, .8, .1), 0, bottom=True, C=(.90, .50, .10, .5))
            o.spots.append(('express', round(m, 2), round(y, 2), round(cz + 5.4, 2), math.pi))
        elif ft == 'bike':
            for i in range(int((c - a - .5) / .66)):
                for zq, yw in ((-3.6, 0), (3.0, math.pi)):
                    if zq > 0 and d.get('shut') and a + .6 + i * .66 > cols[d['shut'][0]] - .6:
                        continue
                    if rng.random() < .85:
                        o.put('bike' if rng.random() < .5 else 'scooter', a + .6 + i * .66, y, cz + zq, yw + rng.uniform(-.1, .1), 1, rng.choice(((.1, .45, .75), (.2, .2, .22), (.5, .1, .1), (.9, .75, .1))))
            for zq in (-3.6, 3.0):
                e = min(c, cols[d['shut'][0]] - .6) if zq > 0 and d.get('shut') else c
                o.solid(((a + e) / 2, y + .5, cz + zq), (e - a - .8, 1.0, 1.6))
    R.flush()
    # ---- 二层：走廊和居室 ----
    m = max(8, round((W - 2) / 3.6))
    def side(core):
        lst = []
        w = W / m
        i = 0
        x = x0
        while x < x1 - .1:
            if core and x + w > c0 and x < c1:
                if x < c0 - .05:
                    lst.append((c0 - x, 'store', False))
                lst.append((cw, None, False))
                x = c1
                rest = x1 - c1
                r = max(1, round(rest / w))
                lst += [(rest / r, 'dorm', (j % 3) == 0) for j in range(r)]
                break
            lst.append((w, 'dorm', (i % 3 == 1 or (not core and i in (2,)))))
            x += w
            i += 1
        return lst
    N_, S_ = side(cn), side(not cn)
    import links
    for sd, lst in (('n', N_), ('s', S_)):                              # 接连廊的那间打通成过道
        tot = W / sum(q[0] for q in lst)
        for rg in links.passes(b, sd, 0, True):
            u, best = x0, None
            for i, q in enumerate(lst):
                dr = links.door_at(b, rg, u, u + q[0] * tot)
                u += q[0] * tot
                if dr and q[1]:                                         # 离连廊正中最近的一间，口子窄于两米的往后排
                    sc = abs(sum(dr) / 2 - sum(rg) / 2) + (20 if dr[1] - dr[0] < 2 else 0)
                    if best is None or sc < best[2]:
                        best = (i, dr, sc)
            lst[best[0]] = (lst[best[0]][0], ('pass', *best[1]), True)
    pub = [i for i, q in enumerate(N_ if not cn else S_)]
    tgt = N_ if not cn else S_
    j = len(tgt) // 2
    tgt[j - 1:j + 1] = [(tgt[j - 1][0] + tgt[j][0], 'dstudy', True)]
    tgt[j:j + 2] = [(tgt[j][0] + tgt[j + 1][0], 'clobby', True)]
    tgt[1] = (tgt[1][0], 'laundry', True)
    wing(o, b, x0, x1, z0, z1, cz, y2, H2, 3.4, N_, S_, cw=2.6, seed=int(b['no']), ends=('win', 'win'), out=('n', 's'), cor=(TILE, (.82, .79, .72), .45))
    # 二层楼板和天花：楼梯井处留空
    for a, c, p, q in I.cells(x0, x1, z0, z1, [(sx0, sx1, *sorted((zr, zf)))]):
        o.solid(((a + c) / 2, y2 - .15, (p + q) / 2), (c - a, .3, q - p))
    # 楼梯间、山墙外皮
    sd, at = ('n', z0) if cn else ('s', z1)
    q = [(sx0 + .8, sx1 - .8, y2 + .6, y2 + 2.6)]
    skin(o, b, sd, at, c0, c1, y2, y2 + 3.4, q)
    I.window(o, sd, at, *q[0])
    for sd, at in (('w', x0), ('e', x1)):
        skin(o, b, sd, at, z0, cz - 1.5, y2, y2 + 3.4)
        skin(o, b, sd, at, cz + 1.5, z1, y2, y2 + 3.4)
    if b['no'] == '1':
        pass
    # 顶层下面的深色檐口、米色窗间墙在立面里；山墙挂楼号
    o.spots.append(('bed', round(x0 + W / m * 1.5, 2), round(y2, 2), round(cz + 4.2, 2), 0.0))


# ---------- 教学科研楼：一层可进 ----------
HALLS = [
    # 名称, 走廊范围 X0,X1, 外墙 zn,zs, 走廊中线, 入口(边, 中线, 宽), 北侧, 南侧
    dict(n='创新实践基地', r=(-68.2, -46.5, -37.5, -13.0), cz=-25.2, ent=('e', -25.2, 3.0), north=[(11, 'make', 1), (10.7, 'meet', 1)], south=[(9.1, 'make', 1), (3.0, ('pass', -58.9, -56.3), 1), (9.6, 'study', 1)]),
    dict(n='医学楼', r=(-164.2, -105.1, -73.1, -58.1), cz=-65.1, ent=('e', -65.1, 2.6), north=[(9, 'office', 1), (14, 'lab', 1), (12, 'class', 1), (12, 'lab', 0), (12, 'meet', 1)], south=[(17.2, 'lab', 1), (10, 'office', 0), (14, 'class', 1), (17.9, 'study', 1)], out=('n',)),
    dict(n='理化科学实验中心', r=(-213.9, -163.5, -26.9, -11.2), cz=-19.0, ent=('e', -19.0, 2.6), north=[(12, 'lab', 1), (12, 'class', 1), (12, 'lab', 1), (8, 'office', 1), (6.4, 'lab', 0)], south=[(12, 'lab', 1), (14, 'class', 1), (10, 'meet', 1), (14.4, 'lab', 1)], west='wall'),
    dict(n='应用化学楼', r=(-280.1, -244.8, 7.8, 22.5), cz=15.2, ent=('e', 15.2, 2.6), north=[(5.3, 'store', 0), (8.6, 'lab', 0), (10.4, 'lab', 1), (11, 'class', 1)], south=[(5.3, 'store', 0), (12, 'lab', 1), (9, 'meet', 1), (9, 'lab', 1)], west='wall'),
    dict(n='艺术教学中心', r=(-255.4, -236.7, 46.9, 56.45), cz=51.75, cw=2.2, ent=('e', 51.75, 2.0), north=[(9.4, 'art', 1), (9.3, 'music', 1)], south=[(9.4, 'music', 1), (9.3, 'art', 1)], out=('n',)),
    dict(n='本科生院', r=(92.0, 140.7, 60.9, 80.7), cz=70.6, ent=('n', 104.0, 3.2), north=[(9.5, 'office', 1), (5.2, None, 0), (17, 'serv', 1), (17, 'office', 1)], south=[(14, 'class', 1), (12, 'meet', 1), (12, 'study', 1), (10.7, 'office', 0)], west='wall'),
]


def hall_plan():
    for h in HALLS:
        b = next(q for q in L.BLD if q['name'] == h['n'])
        h['b'] = b
        x0, x1, zn, zs = h['r']
        if h['n'] == '艺术教学中心':                                # 北墙原来被路边裁进去 1.4 米，外墙穿过了屋里
            b['snap'] = False
        b['cut'] = b.get('cut', [])
        for sd, at, u0, u1 in (('n', zn, x0, x1), ('s', zs, x0, x1), ('w', x0, zn, zs), ('e', x1, zn, zs)):
            b['cut'].append((sd, at, u0, u1, 0, 4.4))


def halls(o):
    for h in HALLS:
        b = h['b']
        x0, x1, zn, zs = h['r']
        y = b['y0']
        from build import STYLE
        b['lay'], b['tin'], b['fty'] = STYLE[b['st']]['layer'], b['c'], TEACH
        if 'mat' in b:
            b['lay'], b['tin'] = b['mat'], b['c']
        elif b['c'][0] > b['c'][2] * 1.4:
            b['lay'], b['tin'] = BRICK, tuple(min(1.1, c / t) for c, t in zip(b['c'], (.62, .46, .38)))
        H, FH = 3.7, 4.4
        sd, u, w = h['ent']
        cw = h.get('cw', 3.0)
        cz = h['cz']
        ends = ['win', 'win']
        if sd == 'e':
            ends[1] = None
        P = G.pos(b['p'])
        # 哪些外墙真的在外面(转角楼的一边可能挨着自家另一翼)
        ex = lambda a, z: not G.inside([P], [(a, z)])[0]
        wing(o, b, x0, x1, zn, zs, cz, y, H, FH, h['north'], h['south'], cw=cw, seed=len(h['n']), ends=(h.get('west', 'win'), ends[1]), out=h.get('out', ('n', 's')))
        if h['n'] == '创新实践基地':                          # 南头过道接 3 号楼架空层，地面高差做成斜坡
            y3 = next(q['y0'] for q in L.BLD if q.get('no') == '3')
            Q = [(-59.0, y + .01, zs - 3.2), (-56.2, y + .01, zs - 3.2), (-56.2, y3, zs + .5), (-59.0, y3, zs + .5)]
            R = Room(o, .5)
            R.quad(Q, (0, 1, 0), TILE, (.70, .68, .64), gloss=.3)
            R.flush()
            o.col.append(np.array([Q[0], Q[1], Q[2], Q[0], Q[2], Q[3]], float))
        I.slab(o, x0, zn, x1, zs, y, .4)
        o.solid(((x0 + x1) / 2, y + H + .2, (zn + zs) / 2), (x1 - x0, .3, zs - zn))
        for s2, at in (('w', x0), ('e', x1)):
            skin(o, b, s2, at, zn, cz - cw / 2 - .2, y, y + FH)
            skin(o, b, s2, at, cz + cw / 2 + .2, zs, y, y + FH)
        # 大门：玻璃门斗、雨棚、台阶
        if sd == 'e':
            op = [(cz - w / 2, cz + w / 2, y, y + 2.7)]
            skin(o, b, 'e', x1, cz - cw / 2 - .2, cz + cw / 2 + .2, y, y + FH, op)
            C = Room(o, .3)
            C.face('e', x1 - .3, cz - cw / 2, cz + cw / 2, y, y + H, PAINT, (.90, .89, .85), op)
            C.lamp(x1 + .4, y + 1.6, cz, 14, DAY)
            C.flush()
            steps(o, 'e', x1, cz - w / 2 - .6, cz + w / 2 + .6, y)
            o.s.box('flat', (x1 + 1.5, y + 3.25, cz), (3.2, .22, w + 2.0), 0, bottom=True, C=(.80, .80, .78, .5))
            for s in (-1, 1):
                o.s.box('glass', (x1 - .75, y + 1.3, cz + s * (w / 2 - .05)), (1.2, 2.5, .04), 0)
            o.s.box('flat', (x1 - .15, y + 2.66, cz), (.1, .1, w), 0, bottom=True, C=(.3, .31, .32, .4))
        else:
            i = next(k for k, q in enumerate(h['north']) if q[1] is None)
            tot = sum(q[0] for q in h['north'])
            a = x0 + (x1 - x0) * sum(q[0] for q in h['north'][:i]) / tot
            c = a + (x1 - x0) * h['north'][i][0] / tot
            m = (a + c) / 2
            op = [(m - w / 2, m + w / 2, y, y + 2.7)]
            skin(o, b, 'n', zn, a, c, y, y + FH, op)
            C = I.room(o, a, zn + .3, c, cz - cw / 2, y, H, fl=FL['lobby'], op={'n': [(m - w / 2, m + w / 2, 0, 2.7)], 's': [(a, c, 0, H)]}, amb=.25, warm=True)
            C.lamp(m, y + 1.6, zn - .4, 14, DAY)
            C.flush()
            for x in (a, c):
                I.partition(o, 'z', x, zn + .3, cz - cw / 2, y, y + H, th=.12)
            steps(o, 'n', zn, m - w / 2 - .6, m + w / 2 + .6, y)
            o.s.box('flat', (m, y + 3.25, zn - 1.5), (w + 2.0, .22, 3.2), 0, bottom=True, C=(.80, .80, .78, .5))
            for s in (-1, 1):
                o.s.box('glass', (m + s * (w / 2 - .05), y + 1.3, zn + .8), (.04, 2.5, 1.2), 0)
        o.lights.append((x1 + 1.6 if sd == 'e' else u, y + 2.9, cz if sd == 'e' else zn - 1.5, 7, 1.0, 0))


# ---------- 桃李苑二楼 ----------
DOOR = 8                                        # 二楼通平台的门在第几间


def canteen2(o):
    """二楼餐厅，从一楼东头的楼梯间上去"""
    c = o.L_canteen
    D = 17.5
    zf = c['z0'] - .4
    x0, x1, z0, z1, y = c['x0'], c['x1'], c['z0'] + .1, c['z1'], c['y']
    y2, H = y + 4.7, 3.3
    sx0, sx1, sz0, sz1 = x1 + .25, x1 + 5.4, 63.0 + D, 76.4 + D        # 楼梯间
    hole = [(sx0, sx1, sz0 + 2.2, sz0 + 11.4)]
    S = Room(o, .26)
    dop = (sz0 + .3, sz0 + 2.3, y, y + 2.6)
    S.floor(x1, sz0, sx1, sz1, y + .02, TILE, (.78, .76, .72), .35)
    m = (sx0 + sx1) / 2
    ym, za, zb = (y + y2) / 2, sz0 + 2.6, sz0 + 7.8
    I.stairs(S, 'z', za, zb, sx0 + .1, m - .1, y + .02, ym)
    I.stairs(S, 'z', zb, za, m + .1, sx1 - .1, ym, y2)
    S.floor(sx0, zb, sx1, sz1, ym, STONE, (.72, .71, .68))
    S.ceil(sx0, zb, sx1, sz1, ym - .2, PAINT, (.84, .84, .82))
    I.slab(o, sx0, zb, sx1, sz1, ym, .2)
    S.floor(sx0 - .3, sz0, sx1, za, y2, TILE, (.78, .76, .72), .35)
    S.ceil(sx0, sz0, sx1, za, y2 - .3, PAINT, (.84, .84, .82))
    I.slab(o, x1 - .1, sz0, sx1, za, y2, .3)
    rail(o, sx0, za, m - .1, za, y2)
    S.ceil(sx0, sz0, sx1, sz1, y2 + H, PAINT, (.88, .88, .86))
    for sd, at, a, b_, op in (('w', sx0, sz0, sz1, [dop, (sz0 + .2, za - .1, y2, y2 + 2.6)]), ('e', sx1, sz0, sz1, []), ('n', sz0, sx0, sx1, []), ('s', sz1, sx0, sx1, [])):
        S.face(sd, at, a, b_, y, y + 1.2, PAINT, (.62, .30, .22), op)
        S.face(sd, at, a, b_, y + 1.2, y2 + H, PAINT, (.90, .88, .83), op)
    o.solid((sx1 + .05, (y + y2 + H) / 2, (sz0 + sz1) / 2), (.1, y2 + H - y, sz1 - sz0))
    for z in (sz0 - .05, sz1 + .05):
        o.solid((m, (y + y2 + H) / 2, z), (sx1 - sx0, y2 + H - y, .1))
    S.strip(m, sz0 + 1.2, y2 - .3, 1.2, .3, 7, WARM)
    S.strip(m, zb - 2, y2 + H, 1.2, .3, 9, WARM)
    S.lamp(m, ym + 2.2, zb + 1.5, 7, WARM)
    S.flush()
    sign(o, 'canteen2', (x1 - .05, y + 2.82, sz0 + 1.3), (-1, 0), .46)
    sign(o, 'yecan', (x1 - .05, y + 3.2, sz0 - 8.2), (-1, 0), .46)              # 一楼叫夜餐部(2025-07 校园卡报道、2026 年通知)，挂牌位置是近似
    o.c2door = dop
    # 餐厅
    b = dict(y0=y, lay=GRANITE, tin=(.93, .94, .95), fty=TEACH, st='teach')
    R = Room(o, .24)
    zk = z1 - 4.2
    R.floor(x0, z0, x1, z1, y2, TILE, (.80, .74, .64), .5, H)
    R.ceil(x0, z0, x1, zk, y2 + H, PANEL, (.88, .87, .84))
    n = 11
    w = (x1 - x0) / n
    # 西边几间背后是艺术教学中心，没有窗；平台中间一间是门，从室外大台阶上来直接进二楼
    ops = [(x0 + i * w + .45, x0 + (i + 1) * w - .45, y2 + (0 if i == DOOR else .9), y2 + 2.75) for i in range(n) if x0 + i * w > -228.6]
    door2 = x0 + DOOR * w + .45
    R.face('n', z0 + .1, x0, x1, y2, y2 + H, PAINT, (.90, .88, .82), ops)
    for sd, at, op in (('w', x0 + .1, []), ('e', x1 - .1, [(sz0 + .2, za - .1, y2, y2 + 2.6)])):
        R.face(sd, at, z0, z1, y2, y2 + 1.0, WOOD, (.58, .40, .24), op)
        R.face(sd, at, z0, z1, y2 + 1.0, y2 + H, PAINT, (.90, .88, .82), op)
        o.solid((at, y2 + H / 2, (z0 + z1) / 2), (.2, H, z1 - z0)) if not op else [o.solid((at, y2 + H / 2, (p + q) / 2), (.2, H, q - p)) for p, q in ((z0, op[0][0]), (op[0][1], z1))]
    for a, c_, p, q in ops:
        if abs(a - door2) > .1:
            I.window(o, 'n', zf, a, c_, p, q, pane=.8)
        else:
            for x in (a, c_):
                o.s.box('flat', (x, (p + q) / 2, zf + .12), (.1, q - p, .3), 0, C=(.30, .31, .32, .4))
        R.lamp((a + c_) / 2, y2 + 1.8, z0 + .8, 4, DAY)
    b2 = dict(b)
    skin(o, b2, 'n', zf, x0, x1, y2 - .5, y2 + 3.8, ops)
    # 窗口线
    R.box(x0, y2, zk - .4, x1, y2 + 1.05, zk + .3, WTILE, (.84, .82, .76))
    o.s.box('flat', ((x0 + x1) / 2, y2 + 1.08, zk - .05), (x1 - x0, .05, .9), 0, C=(.72, .73, .74, .2))
    o.solid(((x0 + x1) / 2, y2 + 1.3, zk), (x1 - x0, 2.6, .8))
    R.face('s', zk + .3, x0, x1, y2 + 2.45, y2 + H, PAINT, (.30, .22, .18))
    R.face('s', z1 - .1, x0, x1, y2, y2 + H, WTILE, (.86, .88, .88))
    R.ceil(x0, zk, x1, z1, y2 + H, PANEL, (.80, .82, .82))
    for i, k in enumerate(('m2a', 'm2b', 'm2c', 'm2d', 'm2e')):
        x = x0 + (x1 - x0) * (i + .5) / 5
        sign(o, k, (x, y2 + 2.86, zk + .27), (0, -1), .62, 5.0)
        o.s.box('glow_warm', (x, y2 + 2.4, zk), (5.2, .05, .14), 0, bottom=True)
        R.lamp(x, y2 + 2.2, zk - .9, 6, WARM)
        R.strip(x, z1 - 1.8, y2 + H, 1.2, .3, 5, COOL)
        for j in range(4):
            o.s.box('flat', (x - 2.4 + j * 1.6, y2 + 1.16, zk - .05), (1.1, .12, .5), 0, C=((.62, .22, .08, .7), (.30, .42, .12, .7), (.72, .52, .20, .7), (.56, .14, .10, .7))[(i + j) % 4])
        o.s.box('glass', (x, y2 + 1.5, zk - .42), (6.2, .7, .02), 0)
        o.solid((x, y2 + .95, z1 - .6), (6.0, 1.9, .8))
        o.s.box('flat', (x, y2 + .95, z1 - .6), (6.0, 1.7 if i % 2 else 1.0, .8), 0, C=(.62, .63, .64, .2))
        o.solid((x, y2 + 1, z1 - .6), (6.0, 2.0, .8))
    for i in range(1, 5):
        for z in (60.5 + D, 68.5 + D):
            x = x0 + (x1 - x0) * i / 5
            R.box(x - .3, y2, z - .3, x + .3, y2 + H, z + .3, WOOD, (.56, .40, .26), top=False)
            o.solid((x, y2 + 1.6, z), (.6, 3.2, .6))
    for i in range(7):
        for z in (55.0 + D, 59.0 + D, 63.2 + D, 67.4 + D, 71.6 + D):
            R.strip(x0 + (x1 - x0) * (i + .5) / 7, z, y2 + H, 1.2, .3, 4.2, WARM)
    for i in range(10):
        for z in (54.4 + D, 57.2 + D, 63.0 + D, 65.8 + D, 71.2 + D):
            x = x0 + 2.6 + i * 3.5
            if x > x1 - 3.4 and 62 < z - D < 67 or abs(x - door2 - 1.2) < 1.9 and z - D < 56:
                continue
            item(o, 'table', x, y2, z)
    R.flush()
    for a, c_, p, q in I.cells(x0 - .2, x1 + .1, z0 - .2, z1 + .2, []):
        o.solid(((a + c_) / 2, y2 - .15, (p + q) / 2), (c_ - a, .3, q - p))
    sign(o, 'banner1', (x0 + .13, y2 + 2.5, 62 + D), (1, 0), .7, 8)
    o.spots.append(('food2', round((x0 + x1) / 2, 2), round(y2, 2), round(zk - 1.4, 2), math.pi))
    o.L_canteen['y2'] = y2


# ---------- 综合馆、训练馆、游泳馆 ----------
def court(R, x0, z0, x1, z1, y, col=(.90, .90, .88)):
    M = lambda a, b, c, d: R.quad([(a, y, b), (c, y, b), (c, y, d), (a, y, d)], (0, 1, 0), PAINT, col, step=4)
    w = .06
    for z in (z0, z1):
        M(x0, z - w / 2, x1, z + w / 2)
    for x in (x0, x1, (x0 + x1) / 2):
        M(x - w / 2, z0, x + w / 2, z1)
    c = ((x0 + x1) / 2, (z0 + z1) / 2)
    for q, r, a0, a1 in ((c, 1.8, 0, 2 * math.pi), ((x0 + 1.5, c[1]), 6.6, -math.pi / 2, math.pi / 2), ((x1 - 1.5, c[1]), 6.6, math.pi / 2, 1.5 * math.pi)):
        n = 28
        for i in range(n):
            a, b = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
            p = lambda t, d: (q[0] + math.cos(t) * (r + d), y, q[1] + math.sin(t) * (r + d))
            R.quad([p(a, -w / 2), p(b, -w / 2), p(b, w / 2), p(a, w / 2)], (0, 1, 0), PAINT, col, step=4)
    for x, s in ((x0, 1), (x1, -1)):
        M(min(x, x + s * 5.8), c[1] - 2.45, max(x, x + s * 5.8), c[1] - 2.39)
        M(min(x, x + s * 5.8), c[1] + 2.39, max(x, x + s * 5.8), c[1] + 2.45)
        M(x + s * 5.77, c[1] - 2.4, x + s * 5.83, c[1] + 2.4)


class _Turn:
    """把水平的线画转 90 度"""
    def __init__(s, R, cx, cz):
        s.R, s.c = R, (cx, cz)

    def quad(s, Q, n, *a, **k):
        cx, cz = s.c
        s.R.quad([(cx + p[2] - cz, p[1], cz + p[0] - cx) for p in Q][::-1], n, *a, **k)


def bar(o, p, q, r=.05, C=(.86, .87, .87, .4), m='flat', R=None):
    """任意方向的细杆，三棱。给了 R 就按室内灯光算，从下往上看也是亮的"""
    p, q = np.array(p, float), np.array(q, float)
    d = q - p
    d /= np.linalg.norm(d)
    a = np.cross(d, (0, 1.0, 0) if abs(d[1]) < .9 else (1.0, 0, 0))
    a /= np.linalg.norm(a)
    b = np.cross(d, a)
    v = [r * (math.cos(t) * a + math.sin(t) * b) for t in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)]
    for i in range(3):
        u, w = v[i], v[(i + 1) % 3]
        n = u + w
        n = n / np.linalg.norm(n)
        if R:
            R.quad(I.orient([p + u, q + u, q + w, p + w], n), tuple(n), PAINT, C[:3], step=99, glow=.42)
        else:
            o.s.quad(m, *I.orient([p + u, q + u, q + w, p + w], n), n=tuple(n), C=C)


SEATC = ((.07, .16, .52), (.72, .07, .09), (.66, .66, .66))


def arena_in(o):
    """综合馆。照 2022 年看台厂家发布的实景：满铺浅木地板，四面固定看台架在上层，下层是收起的伸缩看台和蓝色出入口，
    米色吸声条吊顶、白色网架，正中一条采光顶"""
    x0, z0, x1, z1 = -23.4, 98.6, 53.4, 163.4
    fx0, fz0, fx1, fz1 = -9.0, 113.5, 39.0, 148.5
    y = L.SPORT_Y + K + .02
    cx, cz = 15, 131
    HW, TOP = 11.6, 4.4
    yb, N, RI, TR = y + 3.6, 12, .42, .95
    BEI, GRY = (.80, .69, .50), (.58, .59, .61)
    rng = random.Random(9)
    R = Room(o, .24)
    hc = lambda x, z: y + HW + TOP * min(1.0, max(0.0, min(x - x0, x1 - x, z - z0, z1 - z)) / 24)
    for i in range(7):
        for j in range(5):
            R.lamp(x0 + 6.5 + i * 10.6, y + 10.6, z0 + 7 + j * 12.7, 30, COOL)
    for i in range(4):
        R.lamp(cx - 12 + i * 8, y + 13, cz, 40, DAY)
    I.slab(o, x0, z0, x1, z1, y, .4)
    R.floor(fx0, fz0, fx1, fz1, y, COURT, (.84, .68, .46), .5, 9)
    court(R, cx - 14, cz - 7.5, cx + 14, cz + 7.5, y + .014, (.94, .94, .92))
    for a in (-7.6, 31.6):                                             # 羽毛球地胶
        q = lambda u0, v0, u1, v1, h, c: R.quad([(a + u0, y + h, cz - 6.7 + v0), (a + u1, y + h, cz - 6.7 + v0), (a + u1, y + h, cz - 6.7 + v1), (a + u0, y + h, cz - 6.7 + v1)], (0, 1, 0), PAINT, c, gloss=.2, step=4)
        q(-.4, -.6, 6.5, 14.0, .012, (.05, .50, .34))
        for u in (0, .46, 3.03, 5.6, 6.06):
            q(u, 0, u + .04, 13.4, .018, (.92, .94, .92))
        for v in (0, .76, 4.68, 8.68, 12.6, 13.36):
            q(0, v, 6.1, v + .04, .018, (.92, .94, .92))
    dn, dw = L.ARENA_DOORS
    tn, tw = (dn[0] - .3, dn[1] + .3), (dw[0] - .3, dw[1] + .3)
    # ---- 四面看台。u 沿看台，d 从场边往外 ----
    sides = {'n': (fx0, fx1, lambda u, d: (u, fz0 - d), tn), 's': (fx0, fx1, lambda u, d: (u, fz1 + d), None), 'w': (fz0, fz1, lambda u, d: (fx0 - d, u), tw), 'e': (fz0, fz1, lambda u, d: (fx1 + d, u), None)}
    for sd, (a, b, P, hole) in sides.items():
        def bx(u0, u1, d0, d1, h0, h1, kind, col, **k):
            p, q = P(u0, d0), P(u1, d1)
            R.box(min(p[0], q[0]), h0, min(p[1], q[1]), max(p[0], q[0]), h1, max(p[1], q[1]), kind, col, **k)

        def sol(u0, u1, d0, d1, h0, h1):
            p, q = P(u0, d0), P(u1, d1)
            o.solid(((p[0] + q[0]) / 2, (h0 + h1) / 2, (p[1] + q[1]) / 2), (abs(p[0] - q[0]), h1 - h0, abs(p[1] - q[1])))
        dep = abs((z0 - fz0) if sd == 'n' else (z1 - fz1) if sd == 's' else (x0 - fx0) if sd == 'w' else (x1 - fx1))
        s0, s1 = a + 1.6, a + 8.8                                       # 上看台的楼梯，往场地一角升，角上是平台
        spans = [(s1 + 1.4, hole[0] - .2), (hole[1] + .2, b - .2)] if hole else [(s1 + 1.4, b - .2)]
        # 下层：收起来的伸缩看台，一层层深色台板，露出彩色椅背
        for u0, u1 in spans:
            for r in range(9):
                h = y + .05 + r * .35
                bx(u0, u1, -.75 + r * .05, 0, h, h + .19, PAINT, (.07, .07, .08), gloss=.2)
                u = u0
                while u < u1 - .05:
                    w = min(u1 - u, rng.choice((1.1, 1.65, 2.2)))
                    bx(u + .03, u + w - .03, -.66 + r * .05, 0, h + .19, h + .33, PAINT, tuple(v * .8 for v in SEATC[0 if rng.random() < .45 else 1 if rng.random() < .75 else 2]), top=False)
                    u += w
            sol(u0, u1, -.75, .1, y, yb)
        for u0, u1 in ([(a, hole[0]), (hole[1], b)] if hole else [(a, b)]):
            bx(u0, u1, 0, .25, y, yb - .5, PAINT, GRY)
            sol(u0, u1, 0, .3, y, yb)
        bx(a, b, -.12, .25, yb - .5, yb + .38, PAINT, BEI, bottom=True)
        # 楼梯沿看台前沿往上，到头接上层走道
        p, q = P(s0, -.15), P(s0, -1.55)
        v0, v1 = sorted((p[1], q[1]) if sd in 'ns' else (p[0], q[0]))
        I.stairs(R, 'x' if sd in 'ns' else 'z', s1, s0, v0, v1, y, yb, (.70, .70, .69))
        bx(a, s0, -1.55, 0, y, yb, PAINT, (.70, .70, .69))
        sol(a, s0, -1.55, 0, y, yb)
        for (e0, f0), (e1, f1) in [((s0, .1), (b, .1))] + ([((a, -1.52), (s0, -1.52))] if sd in 'se' else []):      # 西北角两部楼梯共用一个平台
            p, q = P(e0, f0), P(e1, f1)
            rail(o, p[0], p[1], q[0], q[1], yb, 1.05)
        # 上层：前走道、十二排固定座椅、后走道
        g0, g1 = P(a, 0), P(b, 1.6)
        R.floor(min(g0[0], g1[0]), min(g0[1], g1[1]), max(g0[0], g1[0]), max(g0[1], g1[1]), yb, PAINT, (.60, .60, .60))
        sol(a, b, 0, 1.6, yb - .3, yb)
        m = max(2, round((b - a) / 9.5))
        L_ = (b - a) / m
        ais = [a + i * L_ for i in range(m + 1)]
        for r in range(N):
            h = yb + RI * (r + 1)
            bx(a, b, 1.6 + r * TR, 1.6 + (r + 1) * TR, h - RI - .02, h, PAINT, (.62, .63, .64))
            for i in range(m):
                u0, u1 = ais[i] + .6, ais[i + 1] - .6
                sol(u0, u1, 1.6 + r * TR, 1.6 + (r + 1) * TR, h - .5, h)
                k = int((u1 - u0) / .56)
                for j in range(k):
                    u = u0 + (u1 - u0) * (j + .5) / k
                    p = P(u, 1.6 + (r + .62) * TR)
                    t = rng.random()
                    c = SEATC[0] if t < (.42 if r < 7 else .93) else SEATC[1] if t < (.86 if r < 7 else .97) else SEATC[2]
                    o.put('seat', p[0], h, p[1], {'n': 0, 's': math.pi, 'w': math.pi / 2, 'e': -math.pi / 2}[sd], 1, c)
            for v in ais:                                               # 过道中间加半级
                u0, u1 = max(a, v - .55), min(b, v + .55)
                bx(u0, u1, 1.6 + r * TR - .47, 1.6 + r * TR, h - RI, h - RI / 2, PAINT, (.72, .72, .70))
        for v in ais:
            u0, u1 = max(a, v - .6), min(b, v + .6)
            q = [(*P(u0, 1.0), yb), (*P(u1, 1.0), yb), (*P(u1, 1.6 + N * TR), yb + N * RI), (*P(u0, 1.6 + N * TR), yb + N * RI)]
            q = [(p[0], p[2], p[1]) for p in q]
            o.col.append(np.array([q[0], q[1], q[2], q[0], q[2], q[3]], float))
        yt = yb + N * RI
        g0, g1 = P(a, 1.6 + N * TR), P(b, dep)
        R.floor(min(g0[0], g1[0]), min(g0[1], g1[1]), max(g0[0], g1[0]), max(g0[1], g1[1]), yt, PAINT, (.60, .60, .60))
        sol(a, b, 1.6 + N * TR, dep, yt - .3, yt)
        # 外墙：灰墙、米色壁柱、高侧窗
        at = {'n': z0, 's': z1, 'w': x0, 'e': x1}[sd]
        k = round((b - a) / 6.0)
        ops = [(a + (i + .5) * (b - a) / k - 2.0, a + (i + .5) * (b - a) / k + 2.0, yt + .9, y + HW - .55) for i in range(k)]
        R.face(sd, at, a, b, yt, y + HW, PAINT, (.52, .53, .55), ops)
        for q in ops:
            R.face(sd, at + (.02 if sd in 'nw' else -.02), *q, PAINT, (.80, .88, .94), glow=.75)
            for i in range(1, 4):
                u = q[0] + (q[1] - q[0]) * i / 4
                bx(u - .04, u + .04, dep - .12, dep - .02, q[2], q[3], PAINT, (.30, .31, .32))
        for i in range(k + 1):
            u = a + i * (b - a) / k
            bx(max(a, u - .5), min(b, u + .5), dep - .5, dep, yt, y + HW, PAINT, BEI)
        bx(a, b, dep - .6, dep, y + HW - .5, y + HW, PAINT, BEI, bottom=True)
    # ---- 四角：米色实体，封住看台两端 ----
    for a, b in ((x0, fx0), (fx1, x1)):
        for c, d in ((z0, fz0), (fz1, z1)):
            R.box(a, y, c, b, y + HW, d, PAINT, BEI, solid=True)
            ex, ez = (b if a == x0 else a), (d if c == z0 else c)
            sx, sz = (-1 if a == x0 else 1), (-1 if c == z0 else 1)
            for u in (3.4, 7.2):
                o.s.box('flat', (ex + sx * u, y + 7.4, ez - sz * .03), (2.4, 1.5, .06), 0, bottom=True, C=(.05, .06, .08, .15))
    # ---- 出入口：蓝色门套 ----
    for sd, (a, b), n, key in (('n', tn, (0, 1), 'gate_a1'), ('w', tw, (1, 0), 'gate_g1')):
        T = Room(o, .30)
        if sd == 'n':
            r = (a, z0, b, fz0)
            T.floor(*r, y, TILE, (.70, .70, .68), .4)
            T.ceil(*r, y + 3.1, PANEL, (.84, .85, .85))
            T.face('w', a, z0, fz0, y, y + 3.1, PAINT, (.80, .81, .82)); T.face('e', b, z0, fz0, y, y + 3.1, PAINT, (.80, .81, .82))
            T.face('n', z0, a, b, y, y + 3.1, PAINT, (.80, .81, .82), [(*dn, y - .1, y + 3.0)])
            for u in (a, b):
                o.solid((u, y + 1.7, (z0 + fz0) / 2), (.2, 3.4, fz0 - z0))
            for i in range(4):
                T.strip((a + b) / 2, z0 + 2 + i * 3.6, y + 3.1, 1.2, .24, 6)
            for u in (a - .15, b + .15):
                R.box(u - .35, y, fz0 - .1, u + .35, y + 3.12, fz0 + .85, PAINT, (.03, .22, .56), solid=True)
            R.box(a - .5, y + 3.0, fz0 - .1, b + .5, y + 4.0, fz0 + .85, PAINT, (.03, .22, .56), bottom=True)
            sign(o, key, ((a + b) / 2, y + 3.5, fz0 + .87), n, .7)
        else:
            r = (x0, a, fx0, b)
            T.floor(*r, y, TILE, (.70, .70, .68), .4)
            T.ceil(*r, y + 3.1, PANEL, (.84, .85, .85))
            T.face('n', a, x0, fx0, y, y + 3.1, PAINT, (.80, .81, .82)); T.face('s', b, x0, fx0, y, y + 3.1, PAINT, (.80, .81, .82))
            T.face('w', x0, a, b, y, y + 3.1, PAINT, (.80, .81, .82), [(*dw, y - .1, y + 3.0)])
            for u in (a, b):
                o.solid(((x0 + fx0) / 2, y + 1.7, u), (fx0 - x0, 3.4, .2))
            for i in range(4):
                T.strip(x0 + 2 + i * 3.4, (a + b) / 2, y + 3.1, .24, 1.2, 6)
            for u in (a - .15, b + .15):
                R.box(fx0 - .1, y, u - .35, fx0 + .85, y + 3.12, u + .35, PAINT, (.03, .22, .56), solid=True)
            R.box(fx0 - .1, y + 3.0, a - .5, fx0 + .85, y + 4.0, b + .5, PAINT, (.03, .22, .56), bottom=True)
            sign(o, key, (fx0 + .87, y + 3.5, (a + b) / 2), n, .7)
        T.flush()
    # ---- 吊顶 ----
    sky = lambda x, z: abs(x - cx) < 14 and abs(z - cz) < 11
    nx, nz = 24, 20
    gx, gz = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)], [z0 + (z1 - z0) * j / nz for j in range(nz + 1)]
    for i in range(nx):
        for j in range(nz):
            q = [(a, hc(a, b) + .5, b) for a, b in ((gx[i], gz[j]), (gx[i + 1], gz[j]), (gx[i + 1], gz[j + 1]), (gx[i], gz[j + 1]))]
            g = sky((gx[i] + gx[i + 1]) / 2, (gz[j] + gz[j + 1]) / 2)
            R.quad(q, (0, -1, 0), PAINT, (.80, .90, .98) if g else (.24, .25, .27), step=9, glow=.95 if g else 0)
    mz = 12
    pz = (z1 - z0) / mz
    kx = int((x1 - x0) / 1.25)
    for i in range(kx):
        for j in range(mz):
            u, v = x0 + (i + .5) * 1.25, z0 + (j + .5) * pz
            if sky(u, v) and i % 2:
                continue
            q = [(u + s * .43, hc(u + s * .43, v + t * (pz / 2 - .3)), v + t * (pz / 2 - .3)) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            R.quad(q, (0, -1, 0), PAINT, (.70, .63, .53), step=9)
    # ---- 白色网架 ----
    def truss(p, q, seg):
        k = max(2, int(math.dist(p, q) / seg))
        A = [np.array((p[0] + (q[0] - p[0]) * i / k, 0, p[1] + (q[1] - p[1]) * i / k)) for i in range(k + 1)]
        T_ = [np.array((a[0], hc(a[0], a[2]) - .12, a[2])) for a in A]
        B = [t - (0, 1.15, 0) for t in T_]
        for i in range(k):
            bar(o, T_[i], T_[i + 1], .06, R=R)
            bar(o, B[i], B[i + 1], .07, R=R)
            bar(o, T_[i] if i % 2 else B[i], B[i + 1] if i % 2 else T_[i + 1], .04, R=R)
    for j in range(1, mz):
        truss((x0 + .5, z0 + j * pz), (x1 - .5, z0 + j * pz), 3.0)
    for i in range(1, 7):
        u = x0 + (x1 - x0) * i / 7
        truss((u, z0 + .5), (u, z1 - .5), 3.4)
    for i in range(12):
        for s in (-1, 1):
            o.s.box('flat', (cx - 16.5 + i * 3, hc(cx - 16.5 + i * 3, cz + s * 9) - 1.55, cz + s * 9), (.5, .4, .4), 0, bottom=True, C=(.05, .05, .06, .4))
            o.s.box('glow_white', (cx - 16.5 + i * 3, hc(cx - 16.5 + i * 3, cz + s * 9) - 1.77, cz + s * 9), (.4, .03, .3), 0, bottom=True, top=False)
    for x, z in ((cx - 9, cz - 6), (cx - 9, cz + 6), (cx + 9, cz - 6), (cx + 9, cz + 6)):      # 吊挂音箱
        for i in range(5):
            o.s.box('flat', (x + .05 * i, y + 11.6 - i * .42, z), (.5, .38, .9), 0, bottom=True, C=(.04, .04, .045, .5))
    for s in (-1, 1):
        o.put('hoop', cx + s * 14.6, y + .02, cz, -s * math.pi / 2, 1)
        o.solid((cx + s * 15.6, y + 1.2, cz), (1.6, 2.4, 1.0))
        o.spots.append(('ball', round(cx + s * 9.6, 2), round(y, 2), cz, round(s * -math.pi / 2, 3)))
    o.s.box('flat', (x1 - .55, y + 10.0, cz), (.3, 3.0, 5.4), 0, bottom=True, C=(.03, .03, .035, .4))
    sign(o, 'screen', (x1 - .72, y + 10.0, cz), (-1, 0), 2.8, mat='signlit')
    sign(o, 'gymhall', (cx, y + HW - 1.0, z1 - .62), (0, -1), .8)
    R.flush()


def drum_in(o):
    """训练馆。照 2020 年实景：整圆木地板，深灰墙，圆形网架下吊着蓝、浅褐两色吸声板，正中圆天窗"""
    (cx, cz), r, f, k_ = L.DRUM, 23.6, L.DRUM_F, L.DRUM_H
    y, H = L.SPORT_Y + K + .02, 12.0
    R = Room(o, .20)
    for i in range(12):
        a = 2 * math.pi * i / 12
        for q, s in ((8, 22), (17, 22)):
            R.lamp(cx + math.cos(a) * q * f, y + 9.5 * k_, cz + math.sin(a) * q * f, s if i % 2 == (q > 9) else 0, COOL)
    R.lamp(cx, y + 11 * k_, cz, 56, DAY)
    dc = G.disc(cx, cz, r * f, 48)
    S = 3.0
    for i in range(-8, 8):
        for j in range(-8, 8):
            for q in G.inter([G.pos(dc)], [G.rect(cx + i * S, cz + j * S, cx + i * S + S, cz + j * S + S)]):
                w, tt = G.triangulate(q)
                R.F.append((np.array([(a, y, b) for a, b in w], float), np.array([0, 1.0, 0]), np.array(w, float), np.array(tt), COURT, 9, (.80, .62, .40), .45, 0))
    p = lambda t, q, h: (cx + math.cos(t) * q * f, y + h * k_, cz + math.sin(t) * q * f)
    DARK, TAN = (.075, .08, .095), (.72, .60, .42)
    gal = lambda t: abs(math.atan2(math.sin(t - math.pi), math.cos(t - math.pi))) < math.radians(72)      # 西侧看台
    slope = lambda q: H + 2.6 * (r - q) / (r - 6.8)
    for i in range(48):
        a, b = 2 * math.pi * i / 48, 2 * math.pi * (i + 1) / 48
        m = (a + b) / 2
        n = (-math.cos(m), 0, -math.sin(m))
        door_ = abs(math.atan2(math.sin(m), math.cos(m))) < .14
        uv = [(i * 3.1, 0), (i * 3.1 + 3.1, 0), (i * 3.1 + 3.1, 3), (i * 3.1, 3)]
        if not door_:
            R.quad([p(a, r, 0), p(b, r, 0), p(b, r, 3.4), p(a, r, 3.4)], n, WTILE, DARK, uv=uv)
        R.quad([p(a, r, 3.4), p(b, r, 3.4), p(b, r, H), p(a, r, H)], n, PAINT, (.20, .21, .23))
        R.quad([p(a, r, H), p(b, r, H), p(b, 6.8, H + 2.6), p(a, 6.8, H + 2.6)], (0, -1, 0), PAINT, (.20, .205, .215))
        # 送风管，沿墙一圈
        bar(o, p(a, r - .8, 5.6), p(b, r - .8, 5.6), .52, (.66, .54, .38, .5))
        if gal(m):
            q = 19.4
            R.quad([p(a, q, 0), p(b, q, 0), p(b, q, 2.7), p(a, q, 2.7)], n, WTILE, DARK, uv=uv)
            R.quad([p(a, q - .1, 2.6), p(b, q - .1, 2.6), p(b, q - .1, 3.5), p(a, q - .1, 3.5)], n, PAINT, TAN)
            for h_, z_ in ((2.6, -1), (3.5, 1)):
                R.quad([p(a, q - .1, h_), p(b, q - .1, h_), p(b, q + .1, h_), p(a, q + .1, h_)], (0, z_, 0), PAINT, TAN)
            o.wallcol((p(a, q, 0)[0], p(a, q, 0)[2]), (p(b, q, 0)[0], p(b, q, 0)[2]), y - .5, y + 5)
            for k in range(4):
                h, d0, d1 = 3.0 + k * .36, q + .1 + k * .95, q + .1 + (k + 1) * .95
                R.quad([p(a, d0, h), p(b, d0, h), p(b, d1, h), p(a, d1, h)], (0, 1, 0), PAINT, (.5, .5, .52))
                R.quad([p(a, d0, h - .36), p(b, d0, h - .36), p(b, d0, h), p(a, d0, h)], n, PAINT, (.4, .4, .42))
                for j in range(5):
                    t = a + (b - a) * (j + .5) / 5
                    if j == 4 and i % 4 == 0:
                        continue
                    w = p(t, d0 + .55, h)
                    o.put('seat', w[0], w[1], w[2], -t - math.pi / 2, 1, SEATC[(i // 3 + (k > 1)) % 2])
    # 吸声板：三圈，蓝四块、褐四块交替
    for n_, d0, d1 in ((40, 8.4, 11.4), (40, 13.0, 17.0), (40, 18.4, 22.6)):
        for i in range(n_):
            t, w = 2 * math.pi * i / n_, 2 * math.pi / n_ * .33
            R.quad([p(t - w, d0, slope(d0) - .5), p(t + w, d0, slope(d0) - .5), p(t + w, d1, slope(d1) - .5), p(t - w, d1, slope(d1) - .5)], (0, -1, 0), PAINT, (.035, .07, .46) if (i // 4) % 2 else (.42, .33, .24))
    # 白色圆形网架
    for q in (7.0, 12.2, 17.7, 22.9):
        for i in range(40):
            a, b = 2 * math.pi * i / 40, 2 * math.pi * (i + 1) / 40
            u, w = np.array(p(a, q, slope(q) - .75)), np.array(p(b, q, slope(q) - .75))
            bar(o, u, w, .055, R=R)
            bar(o, u - (0, .8, 0), w - (0, .8, 0), .055, R=R)
            bar(o, u if i % 2 else u - (0, .8, 0), w - (0, .8, 0) if i % 2 else w, .035, R=R)
    for i in range(20):
        t = 2 * math.pi * i / 20
        for a, b in ((7.0, 12.2), (12.2, 17.7), (17.7, 22.9)):
            bar(o, np.array(p(t, a, slope(a) - .75)), np.array(p(t, b, slope(b) - 1.55)), .05, R=R)
            bar(o, np.array(p(t, a, slope(a) - 1.55)), np.array(p(t, b, slope(b) - .75)), .05, R=R)
    v, t = G.triangulate(G.disc(cx, cz, 6.8 * f, 24))
    o.s.add('glow_white', [(a, y + (H + 2.6) * k_, b) for a, b in v], (0, -1, 0), v, [(i, k, j) for i, j, k in t])
    for q, h, c in ((3.3, .75, (.04, .10, .40)), (2.6, .78, (.80, .72, .58))):      # 天窗下的圆牌(图案不照搬校徽)
        v, t = G.triangulate(G.disc(cx, cz, q * f, 28))
        o.s.add('flat', [(a, y + (H + 2.6 - h) * k_, b) for a, b in v], (0, -1, 0), v, [(i, k, j) for i, j, k in t], C=(*c, .6))
    I.slab(o, cx - r * f, cz - r * f, cx + r * f, cz + r * f, y, .4)
    court(_Turn(R, cx, cz), cx - 14, cz - 7.5, cx + 14, cz + 7.5, y + .014)       # 南北向
    for s in (-1, 1):
        o.put('hoop', cx, y, cz + s * 14.6, math.pi if s > 0 else 0.0, 1)
        o.solid((cx, y + 1.2, cz + s * 15.6), (1.0, 2.4, 1.6))
        o.spots.append(('ball', round(cx, 2), round(y, 2), round(cz + s * 9.6, 2), 0.0 if s > 0 else round(math.pi, 3)))
    # 门斗
    V = I.room(o, cx + 18.9, cz - 1.9, cx + 23.4, cz + 1.9, y, 2.66, fl=FL['lobby'], op={'w': [(cz - 1.9, cz + 1.9, 0, 2.66)], 'e': [(cz - 1.6, cz + 1.6, 0, 2.5)]}, warm=True)
    V.lamp(cx + 24.2, y + 1.6, cz, 14, DAY)
    V.flush()
    R.flush()


def pool_in(o):
    x0, z0, x1, z1 = -11.6, 51.4, 58.6, 81.6
    y, H = L.YARD_Y + .1 + K + .02, 6.6
    a, c, b, d = -4, 54.0, 46, 75.0                               # 50×21 米八条道，学校 2021-05 公布的尺寸
    R = Room(o, .26)
    for i in range(8):
        for z in (55, 65, 75):
            R.lamp(x0 + 5 + i * 9, y + 5.8, z, 14, COOL)
    for x in np.arange(x0 + 4, x1, 8):
        R.lamp(x, y + 3, z0 + .8, 12, DAY)
    for u0, u1, v0, v1 in I.cells(x0, x1, z0, z1, [(a, b, c, d)]):
        R.floor(u0, v0, u1, v1, y, WTILE, (.78, .82, .82), .35, 6)
        o.solid(((u0 + u1) / 2, y - .2, (v0 + v1) / 2), (u1 - u0, .4, v1 - v0))
    bh = lambda x: y - .22 - 2.0 + .8 * (x - a) / (b - a)            # 水深西头 2.0 米、东头 1.2 米
    bt = bh(a)
    q = [(a, bh(a), c), (b, bh(b), c), (b, bh(b), d), (a, bh(a), d)]
    R.quad(q, (0, 1, 0), WTILE, (.36, .66, .74), uv=[(p[0], p[2]) for p in q])
    o.col.append(np.array([q[0], q[1], q[2], q[0], q[2], q[3]], float))
    for sd, at, u0, u1 in (('n', c, a, b), ('s', d, a, b), ('w', a, c, d), ('e', b, c, d)):
        R.face(sd, at, u0, u1, bt, y, WTILE, (.50, .74, .80))
        o._wall((u0, at), (u1, at), bt, y) if sd in 'ns' else o._wall((at, u0), (at, u1), bt, y)
    P = [(a, y - .22, c), (b, y - .22, c), (b, y - .22, d), (a, y - .22, d)]
    o.s.quad('water', *P, uv=[(p[0], p[2]) for p in P], n=(0, 1, 0))
    for i in range(1, 8):
        z = c + (d - c) * i / 8
        o.s.box('flat', ((a + b) / 2, y - .2, z), (b - a, .09, .09), 0, C=(.86, .20, .12, .5) if i % 2 else (.94, .84, .20, .5))
        R.quad([(a, bh(a) + .012, z + 1.13), (b, bh(b) + .012, z + 1.13), (b, bh(b) + .012, z + 1.37), (a, bh(a) + .012, z + 1.37)], (0, 1, 0), PAINT, (.06, .16, .34))
    for i in range(8):
        z = c + (d - c) * (i + .5) / 8
        R.box(a - .75, y, z - .3, a - .15, y + .5, z + .3, PAINT, (.30, .52, .74), solid=True)
        o.s.box('flat', (b + .02, y - .3, z), (.05, .04, 1.2), 0, C=STEEL)
    # 从浅端走下去的台阶
    I.stairs(R, 'x', b - 2.8, b, d - 1.6, d - .2, bh(b - 2.8), y, (.6, .8, .84), WTILE, rail=False)
    op = L.POOL_DOOR
    for sd, at, u0, u1 in (('n', z0, x0, x1), ('s', z1, x0, x1), ('w', x0, z0, z1), ('e', x1, z0, z1)):
        q = [(*op, y - .1, y + 2.7)] if sd == 'n' else []
        if sd == 'n':                                               # 北面是石材实墙，没有窗（全景 2）
            R.face(sd, at, u0, u1, y, y + 2.4, WTILE, (.30, .56, .70), q)
            R.face(sd, at, u0, u1, y + 2.4, y + H, PAINT, (.88, .89, .89), q)
        elif sd == 'w':
            R.face(sd, at, u0, u1, y, y + 1.1, WTILE, (.80, .84, .84), q)
            R.face(sd, at, u0, u1, y + 1.1, y + 5.4, PAINT, (.56, .70, .76), q, glow=.55)
            R.face(sd, at, u0, u1, y + 5.4, y + H, PAINT, (.88, .89, .89))
            n = int((u1 - u0) / 1.8)
            for i in range(n + 1):
                u = u0 + (u1 - u0) * i / n
                if q and op[0] - .1 < u < op[1] + .1:
                    continue
                o.s.box('flat', (u, y + 3.2, at + .05) if sd == 'n' else (at + .05, y + 3.2, u), (.08, 4.4, .1) if sd == 'n' else (.1, 4.4, .08), 0, C=(.80, .81, .82, .4))
        else:
            R.face(sd, at, u0, u1, y, y + 2.4, WTILE, (.30, .56, .70))
            R.face(sd, at, u0, u1, y + 2.4, y + H, PAINT, (.88, .89, .89))
    # 蓝白波浪吊顶
    n = 26
    for i in range(n):
        u0, u1 = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        h0, h1 = y + H - .5 + .35 * math.sin(i * .8), y + H - .5 + .35 * math.sin((i + 1) * .8)
        R.quad([(u0, h0, z0), (u1, h1, z0), (u1, h1, z1), (u0, h0, z1)], (0, -1, 0), PAINT, (.88, .90, .91) if i % 2 else (.36, .58, .78))
    for i in range(8):
        for z in (55, 65, 75):
            o.s.box('glow_white', (x0 + 5 + i * 9, y + 5.65, z), (1.6, .06, .3), 0, bottom=True)
    sign(o, 'swim', (x1 - .05, y + 3.2, 65), (-1, 0), .6)
    for x in np.arange(a + 3, b, 9):
        item(o, 'bench', x, y, d + 2.1, math.pi, hard=False)
        o.solid((x, y + .4, d + 2.1), (1.6, .8, .5))
    R.flush()
    o.spots.append(('swim', round(b + 2.0, 2), round(y, 2), 66.0, -math.pi / 2))
