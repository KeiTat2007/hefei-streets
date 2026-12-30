"""中校区宿舍楼之间的连廊：底层架空走通，二楼是一层高玻璃大厅，两头接宿舍二楼走廊。"""
import math
import numpy as np
import geo as G
import layout as L
from hero import column
from inner import Room, STONE, SLAT, TILE as ITILE, PANEL, PAINT as IPAINT, WARM, DAY, COOL
from build import fq, roof, parapet, BLANK, CURTAIN, GRANITE, CONC, PAINT, METAL
from builds import wk, sgn, band as build_band

K = L.KERB
LINKS = L.LINKS


def steps(*a, **k):
    import rooms
    rooms.steps(*a, **k)


def passes(b, sd, at, up=False):
    """宿舍楼 b 的 sd 面上接了哪些连廊：每条的左右边界。up 只要二楼也通的"""
    r = []
    for k in LINKS:
        if up and k.get('low'):
            continue
        if k['s' if sd == 'n' else 'n'] == b['no']:
            q = k.get('neck') if sd == 'n' else None
            r.append((q[0], q[1]) if q else (k['r'][0], k['r'][2]))
    return r


def door_at(b, rg, u0, u1):
    """二楼从走廊进连廊的口子开在哪：这间屋子、连廊、外面灰柱之间都让得开的一段，最宽 2.6 米"""
    x0, x1 = min(q[0] for q in b['p']), max(q[0] for q in b['p'])
    n = max(6, round((x1 - x0) / 7.2))
    best = None
    for a, c in (rg,):
        lo, hi = max(a + .35, u0 + .25), min(c - .35, u1 - .25)
        xs = [lo] + [q for i in range(n + 1) for q in (x0 + (x1 - x0) * i / n,) if lo - .4 < q < hi + .4] + [hi]
        for p, q in zip(xs, xs[1:]):
            p, q = p + (.42 if p > lo or len(xs) > 2 and p != lo else 0), q - (.42 if q < hi else 0)
            if q - p > 1.5 and (best is None or q - p > best[1] - best[0]):
                best = (p, q)
    if best and best[1] - best[0] > 2.6:
        m = sum(best) / 2
        best = (m - 1.3, m + 1.3)
    return best


def link24(o, b):
    """底层架空，和两头宿舍楼的架空层同一层地面，直接走通；上面一层高玻璃大厅，两头接宿舍二楼的走廊，也走得通。
    几条连廊的位置都照 2026-03-13 卫星图；米黄框架、中间玻璃照 5、6 号之间那条的实拍（2019-08-25），其余按同款做"""
    k_ = LINKS[b['lk']]
    x0, z0, x1, z1 = k_['r']
    neck = k_.get('neck')
    zE = neck[2] if neck else z1
    b['fp'] = G.pos(b['p'])
    yo = lambda n: next(q['y0'] for q in L.BLD if q.get('no') == n)
    y2 = yo(k_['s'])
    y4 = yo(k_['n']) if k_['n'] else y2
    Y = lambda z: y4 + (y2 - y4) * min(1, max(0, (z - z0) / (zE - z0)))
    SOF = min(y4, y2) + 4.3                            # 架空层吊顶
    b['y0'], b['ytop'] = min(y4, y2), SOF + 6.5
    U = lambda z: Y(z) + 4.6                           # 二楼地面，和两头宿舍二楼一样高
    GY = lambda x, z: o.g.y1(x, z) + K
    CRM = (1.0, .93, .74)
    R = Room(o, .36)
    W = x1 - x0
    # 地面：浅色石材，两边深色收边
    for a, c, col in ((x0, x0 + .5, (.34, .34, .35)), (x0 + .5, x1 - .5, (.74, .72, .67)), (x1 - .5, x1, (.34, .34, .35))):
        for i in range(6):
            p, q = z0 + (z1 - z0) * i / 6, z0 + (z1 - z0) * (i + 1) / 6
            R.quad([(a, Y(p), p), (c, Y(p), p), (c, Y(q), q), (a, Y(q), q)], (0, 1, 0), STONE, col, gloss=.35)
    e0, e1 = .4 if k_['n'] else 0, 0 if neck else .4
    P = [(x0, Y(z0), z0 - e0), (x1, Y(z0), z0 - e0), (x1, Y(z1), z1 + e1), (x0, Y(z1), z1 + e1)]
    o.col.append(np.array([P[0], P[1], P[2], P[0], P[2], P[3]], float))
    zm = k_.get('gz', (z0 + z1) / 2)
    gap = (zm - 2.4, zm + 2.4)
    high = [x for x, s in ((x0, -1), (x1, 1)) if GY(x + s * 1.6, zm) > Y(zm) + .12]      # 外面比里头高的一边：矮墙挡土，不开台阶
    for sd, x, nn in (('w', x0, (-1, 0)), ('e', x1, (1, 0))):
        n = 6
        for i in range(n):
            p, q = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
            A, B = ((x, p), (x, q)) if sd == 'w' else ((x, q), (x, p))
            fq(o, A, B, -2.2, min(Y(p), Y(q)), BLANK, 3, 3, .4, (.52, .51, .49), GRANITE, 0, 0, 0, nn)
            o.s.box('facade', (x, (Y(p) + Y(q)) / 2 - .06, (p + q) / 2), (.24, .2, q - p + .05), 0, C=(.66, .65, .62), **wk(GRANITE))
            o._wall(A, B, -2.2, Y(zm) - .1)
        ys = Y(zm)
        s = 1 if sd == 'w' else -1
        if x in high:
            yy = max(GY(x - s * 1.6, z) for z in (z0, zm, z1)) + .55
            o.s.box('facade', (x, (Y(zm) + yy) / 2 - .3, (z0 + z1) / 2), (.3, yy - Y(zm) + .6, z1 - z0), 0, C=CRM, **wk(PAINT))
            o.solid((x, (Y(zm) + yy) / 2, (z0 + z1) / 2), (.3, yy - Y(zm) + .6, z1 - z0))
        else:
            steps(o, sd, x, gap[0], gap[1], ys)
        for p, q in () if x in high else ((z0 + .1, gap[0]), (gap[1], z1 - .1)):
            BK = (.05, .05, .055, .4)
            m = max(1, round((q - p) / .28))
            for i in range(m + 1):                  # 黑色细杆栏杆
                z = p + (q - p) * i / m
                y = Y(z)
                big = i % 7 == 0
                o.s.box('flat', (x + s * .22, y + .54, z), (.05 if big else .02, 1.08 if big else .94, .05 if big else .02), 0, C=BK)
            for h, w in ((1.07, .06), (.12, .04)):
                k = max(1, round((q - p) / 4))
                for i in range(k):
                    a, c = p + (q - p) * i / k, p + (q - p) * (i + 1) / k
                    o.s.box('flat', (x + s * .22, Y((a + c) / 2) + h, (a + c) / 2), (w, .05, c - a + .02), 0, bottom=True, C=BK)
            o.solid((x + s * .22, Y((p + q) / 2) + .6, (p + q) / 2), (.1, 1.5, q - p))
    # 圆柱、木格栅吊顶、灯带
    rows = (x0 + 1.5, x1 - 1.5) if W < 16 else (x0 + 1.5, (x0 + x1) / 2, x1 - 1.5)
    nz = 7 if z1 - z0 > 30 else 5                  # 单数间，正对台阶的中间一跨是空的
    for i in range(nz + 1):
        z = z0 + 1.0 + (z1 - z0 - 2.0) * i / nz
        if gap[0] < z < gap[1]:
            z = gap[0] - .3 if z < zm else gap[1] + .3
        for x in rows:
            if i == 0 and not k_['n'] and abs(x - (x0 + x1) / 2) < 2:      # 北头台阶正对着的不立柱子
                continue
            y = Y(z)
            column(o, x, z, y, SOF, .33, (.88, .88, .86, .7))
            column(o, x, z, y, y + .22, .36, (.20, .20, .21, .4))
            o.post.append((x, y, z, .36, 4.2))
    R.ceil(x0, z0, x1, z1, SOF, SLAT, (.58, .40, .24))
    k = 2 if W < 16 else 4
    for j in range(k):
        x = x0 + W * (j + .5) / k
        for i in range(8):
            z = z0 + (z1 - z0) * (i + .5) / 8
            R.strip(x, z, SOF - .02, .16, 3.2, 5.0, WARM)
    for z in (z0 + 5, zm, z1 - 5):
        o.lights.append((x0 + W / 2, SOF - .5, z, 13, 1.3, 0))
        for x in (x0 + 1, x1 - 1):
            R.lamp(x, 3.0, z, 14, DAY)
    R.flush()
    # 长椅和花箱
    for z in (z0 + 7, z0 + 13, z1 - 13, z1 - 7) if z1 - z0 > 30 else (z0 + 5.4, z1 - 5.4):
        for x in ((x0 + x1) / 2,) if W < 16 else (x0 + W * .27, x0 + W * .73):
            y = Y(z)
            o.put('bench', x, y, z, math.pi / 2, 1)
            o.solid((x, y + .4, z), (.5, .8, 1.6))
            for e in (-1.5, 1.5):
                o.s.box('facade', (x, y + .25, z + e), (.7, .5, .7), 0, C=(.30, .30, .31), **wk(CONC))
                o.put('bush', x, y + .42, z + e, z, (1.0, .8, .95), (.9, 1.05, .8))
                o.solid((x, y + .5, z + e), (.7, 1.0, .7))
    # 上面两层：米黄方盒子，两头转角整面深色方格花格，中间大片深色格子窗，檐口一道宽板写字（2019-08-25 实拍的同款连廊）
    p = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    p = G.pos(p)
    t = SOF + .5
    yt = t + 5.0
    FR, LT = (.16, .16, .165, .35), (.20, .19, .185, .6)
    for x_ in (x0 - .15, x1 + .15):                      # 只绕没接楼的几面；接楼的门洞里不能横着一道
        o.s.box('flat', (x_, (SOF + t) / 2 + .24, (z0 + z1) / 2), (.30, t + .52 - SOF, z1 - z0), 0, bottom=True, C=(1.12 * .70, .87 * .72, .52 * .74, .8))
    for z_, xs in (((z0 - .15, ((x0 - .3, x1 + .3),)),) if not k_['n'] else ()) + (((z1 + .15, ((x0 - .3, neck[0]), (neck[1], x1 + .3))),) if neck else ()):
        for u, v in xs:
            if v - u > .1:
                o.s.box('flat', ((u + v) / 2, (SOF + t) / 2 + .24, z_), (v - u, t + .52 - SOF, .30), 0, bottom=True, C=(1.12 * .70, .87 * .72, .52 * .74, .8))
    d = z1 - z0
    # 从左到右：花格、实墙、大窗、壁柱、大窗、实墙、花格、竖板
    seg = [('lat', 5.6), ('wall', 1.5), ('win', 8.2), ('wall', 1.1), ('win', 8.2), ('wall', 1.5), ('lat', 5.6), ('fin', 0)]
    seg[-1] = ('fin', 35.9 - sum(q[1] for q in seg))
    fs = d / 35.9
    seg = [(q, w * fs) for q, w in seg]
    cuts = [0]
    for q, w in seg[:-1]:
        cuts.append(cuts[-1] + w)
    cuts = cuts[:-1] + [d]
    for sd, x, nn in (('w', x0, (-1, 0)), ('e', x1, (1, 0))):
        A, B = ((x, z0), (x, z1)) if sd == 'w' else ((x, z1), (x, z0))
        tz = 1 if sd == 'w' else -1
        Z = lambda u: A[1] + tz * u
        X = lambda out: x + nn[0] * out
        bx = lambda m, u0, u1, y0, y1, o0, o1, bot=False, **k: o.s.box(m, (X((o0 + o1) / 2), (y0 + y1) / 2, Z((u0 + u1) / 2)), (abs(o1 - o0), y1 - y0, u1 - u0), 0, bottom=bot, **k)
        cream = lambda u0, u1, y0, y1, o0, o1, bot=False: bx('facade', u0, u1, y0, y1, o0, o1, bot, C=CRM, **wk(PAINT))
        o._wall(A, B, SOF, yt + 1.3)
        u = 0.0
        for k, w in seg:
            a, c = u, u + w
            u = c
            if k == 'wall':
                cream(a, c, t, yt, 0, .32)
            elif k == 'win':                                           # 六列五行的格子窗，中间几扇上悬开着
                fq(o, (x, Z(a)), (x, Z(c)), t, yt, CURTAIN, w / 6, 5.0, .37, (.20, .28, .33), METAL, 0, t, 1, nn)
                cream(a, c, t, t + .75, 0, .22)
                for i in range(7):
                    q = a + w * i / 6
                    bx('flat', max(a, q - .055), min(c, q + .055), t + .75, yt, 0, .16, C=FR)
                for i in range(6):
                    h = t + .75 + (yt - t - .75) * i / 5
                    bx('flat', a, c, h - .05, h + .05, 0, .14, True, C=FR)
                for i, r in ((1, 2), (4, 3), (3, 1)):
                    q = a + w * (i + .5) / 6
                    h = t + .75 + (yt - t - .75) * (r + .5) / 5
                    bx('glass', q - w / 12 + .1, q + w / 12 - .1, h - .30, h + .36, .26, .30)
            elif k == 'lat':
                fq(o, (x, Z(a)), (x, Z(c)), t, yt, BLANK, 3, 3, .3, (.07, .07, .075), METAL, 0, t, 0, nn)
                n = round(w / .62)
                for i in range(n + 1):
                    q = min(max(a + w * i / n, a + .06), c - .06)
                    bx('flat', q - .06, q + .06, t, yt, .02, .26, C=LT)
                n = round((yt - t) / .62)
                for i in range(n + 1):
                    h = min(max(t + (yt - t) * i / n, t + .06), yt - .06)
                    bx('flat', a, c, h - .06, h + .06, .04, .24, True, C=LT)
            else:
                fq(o, (x, Z(a)), (x, Z(c)), t, yt, CURTAIN, w / 3, 5.0, .4, (.20, .28, .33), METAL, 0, t, 1, nn)
                n = max(3, round(w / .45))
                for i in range(n + 1):
                    q = min(max(a + w * i / n, a + .08), c - .08)
                    cream(q - .08, q + .08, t, yt, 0, .42)
        for j_, q in enumerate(cuts):                                  # 通高方柱落到地面，正对台阶的一跨空着
            z = Z(min(max(q, .35), d - .35))
            if gap[0] - .5 < z < gap[1] + .5 or j_ in (1, 6):
                continue
            cream(min(max(q, .35), d - .35) - .3, min(max(q, .35), d - .35) + .3, Y(z) - 1.2, t, -.12, .48)
            o.solid((X(.18), Y(z) + 1.8, z), (.6, 5.5, .6))
        cream(-.05, d + .05, yt - .15, yt + 1.3, 0, .52, True)         # 檐口宽板
        for a, c in ((.1, 1.7), (d - 1.7, d - .1)) if not (neck or not k_['n']) else ():                    # 靠宿舍楼的两头：竖条灰石板
            z = Z((a + c) / 2)
            for i in range(9):
                q = a + (c - a) * (i + .5) / 9
                bx('facade', q - .055, q + .055, Y(z) - 1.0, SOF, .02, .16, C=(.62, .60, .55), **wk(GRANITE))
            bx('facade', a, c, Y(z) - 1.0, SOF, -.14, .03, C=(.70, .68, .62), **wk(GRANITE))
            o.solid((x, Y(z) + 2, z), (.3, 5.5, c - a))
        if sd in k_.get('word', ''):                                                # 朝外的两面写字，朝院子的不写
            sgn(o, 'zy_j', (X(.55), yt + .58, (z0 + z1) / 2), nn, 1.0, mx=16)
        bx('flat', 0, d, yt + 1.3, yt + 1.42, -.1, .6, True, C=(.62, .60, .55, .7))
    roof(o, p, yt)
    parapet(o, p, yt, 1.3, tint=(.9, .74, .5), layer=PAINT)
    o.s.box('glass', ((x0 + x1) / 2, yt + .75, (z0 + z1) / 2), (min(4.4, W * .3), .5, z1 - z0 - 6), 0)
    o.s.box('facade', ((x0 + x1) / 2, yt + .25, (z0 + z1) / 2), (min(4.8, W * .33), .5, z1 - z0 - 5.4), 0, C=(.62, .61, .58), **wk(CONC))
    o.solid(((x0 + x1) / 2, SOF + .02, (z0 + z1) / 2), (W, .1, z1 - z0))
    upper(o, k_, SOF, U, t, yt, cuts, CRM)
    ends(o, b, k_, SOF, Y, U, t, yt, CRM)


def upper(o, k_, SOF, U, t, yt, cuts, CRM):
    """二楼里面：地面、吊顶、内墙面、坐的地方。外面那层玻璃是单面的，从里看出去是透的"""
    x0, z0, x1, z1 = k_['r']
    W, d = x1 - x0, z1 - z0
    R = Room(o, .34)
    C = (.92, .90, .84)
    a, c = z0 - (.32 if k_['n'] else 0), z1 + (0 if k_.get('neck') else .32)
    n = max(4, round(d / 5))
    zs = [a] + [z0 + d * i / n for i in range(1, n)] + [c]
    for p, q in zip(zs, zs[1:]):
        R.quad([(x0, U(p), p), (x1, U(p), p), (x1, U(q), q), (x0, U(q), q)], (0, 1, 0), ITILE, (.80, .78, .73), gloss=.45)
    P = [(x0, U(a), a), (x1, U(a), a), (x1, U(c), c), (x0, U(c), c)]
    o.col.append(np.array([P[0], P[1], P[2], P[0], P[2], P[3]], float))
    H = yt - .35
    R.ceil(x0, z0, x1, z1, H, PANEL, (.88, .88, .86))
    ops = [(z0 + cuts[2], z0 + cuts[3]), (z0 + cuts[4], z0 + cuts[5])]
    for sd, x in (('w', x0 + .04), ('e', x1 - .04)):
        g = ops if sd == 'w' else [(z1 - (q - z0), z1 - (p - z0)) for p, q in ops]
        R.face(sd, x, z0, z1, min(U(z0), U(z1)) - .02, H, IPAINT, C, [(p, q, t + .75, H) for p, q in g])
        o.solid((x0 - .02 if sd == 'w' else x1 + .02, (SOF + yt) / 2 + .2, (z0 + z1) / 2), (.2, yt - SOF, d))
    for i in range(max(2, round(W / 5))):
        for j in range(max(3, round(d / 4.5))):
            R.strip(x0 + W * (i + .5) / max(2, round(W / 5)), z0 + d * (j + .5) / max(3, round(d / 4.5)), H, 1.4, .3, 6, COOL)
    for p, q in ops:
        for x in (x0 + 1, x1 - 1):
            R.lamp(x, U((p + q) / 2) + 2, (p + q) / 2, 16, DAY)
    o.lights.append(((x0 + x1) / 2, H - .5, (z0 + z1) / 2, 15, 1.0, 0))
    # 靠窗的桌椅，中间留出走道
    import rooms
    for z in (z0 + d * .30, z0 + d * .42, z0 + d * .60, z0 + d * .72):
        for x in (x0 + 1.5, x1 - 1.5):
            rooms.item(o, 'wtable', x, U(z), z, math.pi / 2)
    R.flush()


def ends(o, b, k_, SOF, Y, U, t, yt, CRM):
    """南北两头：没有接楼的一头做山墙，底层开口带台阶；南头细的一段接到宿舍楼"""
    x0, z0, x1, z1 = k_['r']
    neck = k_.get('neck')
    FR = (.16, .16, .165, .35)
    todo = []
    if not k_['n']:
        todo.append(('n', z0, (0, -1), None))
    if neck:
        todo.append(('s', z1, (0, 1), (neck[0], neck[1])))
    for sd, z, nn, hole in todo:
        s = nn[1]
        R = Room(o, .34)
        for a, c in ((x0, hole[0]), (hole[1], x1)) if hole else ((x0, x1),):
            if c - a < .3:
                continue
            A, B = ((a, z), (c, z)) if sd == 's' else ((c, z), (a, z))
            w = c - a
            win = w > 4
            m = 1.1
            if win:                                             # 上面：两边实墙，中间大窗
                for p, q in ((a, a + m), (c - m, c)):
                    fq(o, *(((p, z), (q, z)) if sd == 's' else ((q, z), (p, z))), t, yt, BLANK, 3, 3, .3, CRM, PAINT, 0, t, 0, nn)
                fq(o, *(((a + m, z), (c - m, z)) if sd == 's' else ((c - m, z), (a + m, z))), t, yt, CURTAIN, 1.4, 5, .4, (.20, .28, .33), METAL, 0, t, 1, nn)
                n = max(2, round((w - 2 * m) / 1.4))
                for i in range(n + 1):
                    o.s.box('flat', (a + m + (w - 2 * m) * i / n, (t + yt) / 2, z + s * .06), (.11, yt - t, .14), 0, C=FR)
                for i in range(6):
                    o.s.box('flat', ((a + c) / 2, t + .75 + (yt - t - .75) * i / 5, z + s * .06), (w - 2 * m, .1, .14), 0, bottom=True, C=FR)
                o.s.box('facade', ((a + c) / 2, t + .37, z + s * .08), (w, .75, .2), 0, C=CRM, **wk(PAINT))
            else:
                fq(o, A, B, t, yt, BLANK, 3, 3, .3, CRM, PAINT, 0, t, 0, nn)
            R.face(sd, z - s * .04, a, c, min(U(z0), U(z1)) - .02, yt - .35, IPAINT, (.92, .90, .84), [(a + m, c - m, t + .75, yt - .35)] if win else [])
            o.solid(((a + c) / 2, (SOF + yt) / 2 + .2, z), (w, yt - SOF, .2))
            y = Y(z)                                            # 底层：台基、栏杆
            fq(o, A, B, -2.2, y, BLANK, 3, 3, .4, (.52, .51, .49), GRANITE, 0, 0, 0, nn)
            o._wall(A, B, -2.2, y - .1)
            mid = (a + c) / 2
            gate = (mid - 1.6, mid + 1.6) if sd == 'n' else None
            for p, q in ((a + .1, gate[0]), (gate[1], c - .1)) if gate else ((a + .1, c - .1),):
                k = max(1, round((q - p) / .28))
                for i in range(k + 1):
                    o.s.box('flat', (p + (q - p) * i / k, y + .54, z - s * .2), (.02, .94, .02), 0, C=(.05, .05, .055, .4))
                for h, e in ((1.07, .06), (.12, .04)):
                    o.s.box('flat', ((p + q) / 2, y + h, z - s * .2), (q - p, .05, e), 0, bottom=True, C=(.05, .05, .055, .4))
                o.solid(((p + q) / 2, y + .6, z - s * .2), (q - p, 1.5, .1))
            if gate:
                steps(o, sd, z, *gate, y)
        # 檐口宽板
        o.s.box('facade', ((x0 + x1) / 2, yt + .57, z + s * .26), (x1 - x0 + 1.0, 1.45, .52), 0, bottom=True, C=(1.0, .93, .74), **wk(PAINT))
        o._wall(*(((x0, z), (x1, z)) if sd == 's' else ((x1, z), (x0, z))), yt, yt + 1.3)
        if hole:                                                # 通进细段的门洞上面补齐
            top = t + 2.8
            fq(o, (hole[0], z), (hole[1], z), top, yt, BLANK, 3, 3, .3, CRM, PAINT, 0, top, 0, nn)
            R.face(sd, z - s * .04, *hole, top, yt - .35, IPAINT, (.92, .90, .84))
            o.solid(((hole[0] + hole[1]) / 2, (top + yt) / 2, z), (hole[1] - hole[0], yt - top, .2))
        R.lamp((x0 + x1) / 2, yt - 1.5, z - s * 3, 14, DAY)
        R.flush()
    if not neck:
        return
    a, c, zE = neck
    top = t + 3.0
    m, l = (z1 + zE) / 2, zE - z1
    R = Room(o, .36)
    for h, col, e in ((Y, (.74, .72, .67), .5), (U, (.80, .78, .73), .32)):
        Q = [(a, h(z1), z1), (c, h(z1), z1), (c, h(zE), zE + e), (a, h(zE), zE + e)]
        R.quad(Q, (0, 1, 0), STONE if h is Y else ITILE, col, gloss=.35)
        o.col.append(np.array([Q[0], Q[1], Q[2], Q[0], Q[2], Q[3]], float))
    R.ceil(a, z1, c, zE, SOF, SLAT, (.58, .40, .24))
    o.solid(((a + c) / 2, SOF + .02, m), (c - a, .1, l))
    R.ceil(a, z1, c, zE, top - .2, PANEL, (.88, .88, .86))
    R.strip((a + c) / 2, m, top - .2, .3, 1.4, 6, COOL)
    R.strip((a + c) / 2, m, SOF - .02, .16, 1.6, 5, WARM)
    P = G.pos([(a, z1), (c, z1), (c, zE), (a, zE)])
    roof(o, P, top)
    parapet(o, P, top, .4, tint=(.9, .74, .5), layer=PAINT)
    for sd, x, s in (('w', a, -1), ('e', c, 1)):
        A, B = ((x, z1), (x, zE)) if sd == 'w' else ((x, zE), (x, z1))
        nn = (s, 0)
        fq(o, A, B, -2.2, min(Y(z1), Y(zE)), BLANK, 3, 3, .4, (.52, .51, .49), GRANITE, 0, 0, 0, nn)
        o._wall(A, B, -2.2, Y(m) - .1)
        fq(o, A, B, SOF - .02, t + .75, BLANK, 3, 3, .3, CRM, PAINT, 0, SOF, 0, nn)
        fq(o, A, B, t + .75, top + .4, CURTAIN, 1.3, 2.7, .4, (.20, .28, .33), METAL, 0, t, 1, nn)
        n = max(2, round(l / 1.3))
        for i in range(n + 1):
            z = min(max(z1 + l * i / n, z1 + .06), zE - .06)
            o.s.box('flat', (x + s * .05, (t + .75 + top) / 2, z), (.12, top - t - .75, .1), 0, C=FR)
        for h in (t + .8, top - .3):
            o.s.box('flat', (x + s * .05, h, m), (.12, .1, l), 0, bottom=True, C=FR)
        R.face(sd, x - s * .04, z1, zE, min(U(z1), U(zE)) - .02, t + .75, IPAINT, (.92, .90, .84))
        o.solid((x, (SOF + top) / 2 + .2, m), (.2, top - SOF, l))
        y = Y(m)
        k = max(1, round(l / .28))
        for i in range(k + 1):
            o.s.box('flat', (x - s * .2, y + .54, z1 + l * i / k), (.02, .94, .02), 0, C=(.05, .05, .055, .4))
        o.s.box('flat', (x - s * .2, y + 1.07, m), (.06, .05, l), 0, bottom=True, C=(.05, .05, .055, .4))
        o.solid((x - s * .2, y + .6, m), (.1, 1.5, l))
    R.lamp((a + c) / 2, U(m) + 1.8, m, 10, DAY)
    R.lamp((a + c) / 2, Y(m) + 2, m, 10, DAY)
    R.flush()
