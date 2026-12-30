"""楼房：按轮廓挤出，立面逐开间排布，细节(空调、防盗窗、阳台、水管)给成实例。"""
import math
import random
import numpy as np
import geo as G
import layout as L
import roofs
from inner import cells

# 立面开间类型，和 facade.gdshader 里一致
BLANK, WIN, SMALL, STAIR, BALC, RIBBON, CURTAIN, DORM, STONE, TEACH, ROOFT, PANEL, BALS = range(13)
# 墙面贴图层
PLASTER, TILE, BRICK, GRANITE, CONC, PAINT, RTILE, METAL = range(8)

STYLE = dict(
    old=dict(fh=3.0, layer=PLASTER, front=[(WIN, 3.3), (BALC, 3.1), (BALC, 3.1), (WIN, 3.3)], back=[(SMALL, 2.3), (WIN, 3.0), (STAIR, 2.6), (WIN, 3.0), (SMALL, 2.3)], end=[(BLANK, 4.0), (SMALL, 2.2), (BLANK, 4.0)], par=0.7),
    slab=dict(fh=3.0, layer=TILE, front=[(BALC, 4.0), (WIN, 3.4), (WIN, 3.4), (BALC, 4.0)], back=[(SMALL, 2.4), (WIN, 3.2), (STAIR, 2.6), (WIN, 3.2), (SMALL, 2.4)], end=[(BLANK, 3.0), (WIN, 3.0), (BLANK, 3.0)], par=1.1),
    tower=dict(fh=3.0, layer=TILE, front=[(BALC, 4.2), (WIN, 3.3), (WIN, 3.3), (BALC, 4.2)], back=[(WIN, 3.2), (SMALL, 2.4), (STAIR, 2.6), (SMALL, 2.4), (WIN, 3.2)], end=[(WIN, 3.4), (BLANK, 1.6), (SMALL, 2.2), (WIN, 3.4)], par=1.6),
    dorm=dict(fh=3.5, layer=BRICK, front=[(DORM, 3.5)], back=[(DORM, 3.5)], end=[(BLANK, 3.0), (STAIR, 3.0), (BLANK, 3.0)], par=1.2),
    link=dict(fh=3.8, layer=BRICK, front=[(TEACH, 3.6)], back=[(TEACH, 3.6)], end=[(BLANK, 3.0)], par=0.8),
    teach=dict(fh=3.8, layer=TILE, front=[(TEACH, 3.6)], back=[(TEACH, 3.6)], end=[(BLANK, 2.4), (TEACH, 3.2), (BLANK, 2.4)], par=1.2),
    ribbon=dict(fh=3.5, layer=TILE, front=[(RIBBON, 3.6)], back=[(RIBBON, 3.6)], end=[(RIBBON, 3.6)], par=1.3),
    stone=dict(fh=3.7, layer=GRANITE, front=[(STONE, 3.2)], back=[(STONE, 3.2)], end=[(STONE, 3.2)], par=1.8),
    glass=dict(fh=3.8, layer=METAL, front=[(CURTAIN, 1.5)], back=[(CURTAIN, 1.5)], end=[(CURTAIN, 1.5)], par=2.4),
    mall=dict(fh=3.8, layer=TILE, front=[(PANEL, 7.0), (RIBBON, 3.4), (RIBBON, 3.4)], back=[(RIBBON, 3.6)], end=[(RIBBON, 3.4), (PANEL, 6.0)], par=1.4),
    edorm=dict(fh=3.3, layer=TILE, front=[(WIN, 3.3)], back=[(WIN, 3.3)], end=[(BLANK, 2.6), (WIN, 2.6), (BLANK, 2.6)], par=1.0),
    villa=dict(fh=3.9, layer=TILE, front=[(TEACH, 3.3)], back=[(TEACH, 3.3)], end=[(TEACH, 3.3)], par=0.5),
    strip=dict(fh=3.9, layer=PAINT, front=[(WIN, 3.6)], back=[(WIN, 3.6)], end=[(BLANK, 3.4)], par=0.7),
    gk=dict(fh=4.2, layer=METAL, front=[(RIBBON, 3.3)], back=[(WIN, 3.6)], end=[(BLANK, 3.4)], par=0.9),
    tile=dict(fh=3.6, layer=TILE, front=[(WIN, 3.7)], back=[(WIN, 3.7)], end=[(BLANK, 1.6), (WIN, 3.4), (BLANK, 1.6)], par=1.0),      # 方格瓷砖、单个窗洞的老楼
    low=dict(fh=3.6, layer=PAINT, front=[(WIN, 3.4)], back=[(WIN, 3.4)], end=[(BLANK, 3.4)], par=0.8),
)


class Out:
    """烘焙结果的收集口"""

    def __init__(s, soup, grid):
        s.s = soup
        s.g = grid
        s.inst = {}
        s.col = []        # 碰撞三角形
        s.occ = []        # 遮挡体四边形
        s.post = []       # 柱状碰撞 (x,y,z,r,h)
        s.bx = []         # 盒子碰撞 (cx,cy,cz,ex,ey,ez,yaw)
        s.bus = []        # 公交站 (x,z,朝路方向)
        s.lights = []     # 室内外灯 (x,y,z,半径,亮度,冷暖)
        s.cuts = None     # 当前这面墙上的洞 (起点, 方向, [(u0,u1,y0,y1)])
        s.under = []      # 地下空间，给游戏算脚下高度
        s.lifts = []      # 电梯
        s.spots = []      # 可以互动的东西 (种类, x, y, z, 朝向)
        s.brk = []        # 撞得断的小树 (x, z)
        s.soft = set()    # 树篱、路灯、护栏这类车能压过去或撞倒的：查穿模、排步行路线时照样算，游戏里不放固定碰撞
        s.pieces = {}     # 单独做成一件、能撞倒的牌子和杆子：键 -> (哪一类, 网格)

    def put(s, key, x, y, z, yaw=0.0, sc=(1, 1, 1), c=(1, 1, 1), slope=0.0):
        if isinstance(sc, (int, float)):
            sc = (sc, sc, sc)
        s.inst.setdefault(key, []).append((x, y, z, yaw) + tuple(sc) + (slope,) + tuple(c))

    def solid(s, c, e, yaw=0.0, soft=False):
        s.bx.append(tuple(c) + tuple(e) + (yaw,))
        if soft:
            s.soft.add(s.bx[-1])

    def pole(s, x, y, z, r, h):
        """撞得倒的杆子"""
        s.post.append((x, y, z, r, h))
        s.soft.add(s.post[-1])

    def piece(s, key, fam, at, yaw, fn):
        """fn 在原处画出一件东西；同一个 key 只画一次，搬到原点存着，别处放实例"""
        if key not in s.pieces:
            keep, s.s = s.s, type(s.s)()
            fn()
            cs, sn = math.cos(yaw), math.sin(yaw)
            R = np.array([[cs, 0, sn], [0, 1, 0], [-sn, 0, cs]])
            for b in s.s.b.values():
                b['p'] = [(np.asarray(p, float) - at) @ R.T for p in b['p']]
                b['n'] = [np.asarray(n, float) @ R.T for n in b['n']]
            s.pieces[key] = (fam, s.s)
            s.s = keep
        s.put(key, *at, -yaw, 1)

    def wallcol(s, a, b, y0, y1):
        if s.cuts:
            ca, ct, cs = s.cuts
            L_ = math.dist(a, b)
            d0 = (a[0] - ca[0]) * ct[0] + (a[1] - ca[1]) * ct[1]
            for u, v, p, q in cells(0, L_, y0, y1, [(q[0] - d0, q[1] - d0, q[2], q[3]) for q in cs]):
                A, B = [(a[0] + (b[0] - a[0]) * w / L_, a[1] + (b[1] - a[1]) * w / L_) for w in (u, v)]
                s._wall(A, B, p, q)
            return
        s._wall(a, b, y0, y1)

    def incut(s, c, y):
        """墙上这个位置是不是开了洞"""
        if not s.cuts:
            return False
        ca, ct, cs = s.cuts
        d = (c[0] - ca[0]) * ct[0] + (c[1] - ca[1]) * ct[1]
        return any(q[0] - .5 < d < q[1] + .5 and q[2] - .6 < y < q[3] + .1 for q in cs)

    def _wall(s, a, b, y0, y1):
        A, B, C, D = (a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0, b[1]), (a[0], y0, a[1])
        s.col.append(np.array([A, B, C, A, C, D], float))


def bays(L_, pat, m):
    """把开间模式铺满一面墙，返回 [(类型, 宽, 数量)]，两端留白 m"""
    W = L_ - 2 * m
    pw = sum(w for _, w in pat)
    if W < 1.6:
        return [(BLANK, L_, 1)]
    r = max(1, round(W / pw))
    k = W / (r * pw)
    if k < 0.7 or k > 1.45:
        big = [q for q in pat if q[0] != BLANK]
        if not big:
            return [(BLANK, L_, 1)]
        t, w = min(big, key=lambda q: abs(W / max(1, round(W / q[1])) - q[1]))
        n = max(1, round(W / w))
        seq = [(t, W / n)] * n
    else:
        seq = [(t, w * k) for _ in range(r) for t, w in pat]
    out = [(BLANK, m, 1)] if m > 0.01 else []
    for t, w in seq:
        if out and out[-1][0] == t and abs(out[-1][1] - w) < 1e-6 and t not in (BALC, BLANK):
            out[-1] = (t, w, out[-1][2] + 1)
        else:
            out.append((t, w, 1))
    if m > 0.01:
        out.append((BLANK, m, 1))
    return out


def simplify(p, tol=0.35):
    q = G.pc.CleanPolygon(G.up(p), tol * G.S)
    q = G.dn(q) if len(q) > 2 else p
    # 去掉近乎共线的点
    out = []
    n = len(q)
    for i in range(n):
        a, b, c = q[i - 1], q[i], q[(i + 1) % n]
        la, lb = math.dist(a, b), math.dist(b, c)
        if la > 1e-6 and lb > 1e-6 and abs(G._cr(a, b, c)) / (la * lb) < 0.03 and (b[0] - a[0]) * (c[0] - b[0]) + (b[1] - a[1]) * (c[1] - b[1]) > 0:
            continue
        out.append(b)
    return out if len(out) > 2 else q


def fq(o, a, b, y0, y1, t, bw, fh, seed, tint, layer, u0, v0, floors, n=None):
    """一片立面。a 到 b 从外面看由左向右。o.cuts 里的洞(门窗、架空层)自动避开"""
    L_ = math.dist(a, b)
    if o.cuts and L_ > .02:
        ca, ct, cs = o.cuts
        d0 = (a[0] - ca[0]) * ct[0] + (a[1] - ca[1]) * ct[1]
        if abs((a[0] - ca[0]) * ct[1] - (a[1] - ca[1]) * ct[0]) < .2 and abs((b[0] - a[0]) * ct[0] + (b[1] - a[1]) * ct[1]) > L_ * .98:
            op = [(q[0] - d0, q[1] - d0, q[2], q[3]) for q in cs if q[0] < d0 + L_ - .01 and q[1] > d0 + .01 and q[2] < y1 - .01 and q[3] > y0 + .01]
            if op:
                keep, o.cuts = o.cuts, None
                for u, v, p, q in cells(0, L_, y0, y1, op):
                    A, B_ = [(a[0] + (b[0] - a[0]) * w / L_, a[1] + (b[1] - a[1]) * w / L_) for w in (u, v)]
                    fq(o, A, B_, p, q, t, bw, fh, seed, tint, layer, u0 + u, v0, floors, n)
                o.cuts = keep
                return
    if n is None:
        n = ((a[1] - b[1]) / -L_, (b[0] - a[0]) / -L_)
        n = ((b[1] - a[1]) / L_, -(b[0] - a[0]) / L_)
        n = (-n[0], -n[1])
    P = [(a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0, b[1]), (a[0], y0, a[1])]
    UV = [(u0, y1 - v0), (u0 + L_, y1 - v0), (u0 + L_, y0 - v0), (u0, y0 - v0)]
    o.s.quad('facade', *P, uv=UV, n=(n[0], 0, n[1]), UV2=(layer, floors), C=tint, U0=(t, bw, fh, seed))


def roof(o, p, y, tint=None, layer=CONC):
    tint = tint or roofs.at(p, (0.62, 0.61, 0.58))
    v, t = G.triangulate(p)
    P = [(x, y, z) for x, z in v]
    o.s.add('facade', P, (0, 1, 0), [(x, z) for x, z in v], t, UV2=(layer, 0), C=tint, U0=(BLANK, 3, 3, 0.5))


def parapet(o, p, y, h, w=0.24, tint=(0.8, 0.8, 0.78), layer=CONC):
    """女儿墙内侧和压顶。外侧由立面自己画到顶"""
    q = G.grow([p], -w)
    if not q:
        return
    ring = G.sub([p], q)
    for ot, hs in G.tree(G.pc.CT_UNION, ring, []):
        v, t = G.triangulate(ot, hs)
        o.s.add('facade', [(x, y + h, z) for x, z in v], (0, 1, 0), v, t, UV2=(layer, 0), C=tint, U0=(BLANK, 3, 3, 0.5))
    for r in q:
        for a, b in zip(r, r[1:] + r[:1]):
            if math.dist(a, b) > 0.05:
                fq(o, a, b, y, y + h, BLANK, 3, 3, 0.5, tint, layer, 0, y, 0)


def facing(n, mid_, roads, D=34):
    """这面墙是否朝着某条外部道路，返回距离和路名"""
    best = None
    for k in roads:
        ln = L.ROADS[k]['line']
        d, lat, arc = G.project(ln, [mid_])
        if d[0] > D:
            continue
        (x, z), _ = G.at(ln, float(arc[0]))
        v = (x - mid_[0], z - mid_[1])
        l = max(math.hypot(*v), 1e-6)
        if (v[0] * n[0] + v[1] * n[1]) / l > 0.8 and (best is None or d[0] < best[0]):
            best = (float(d[0]), k)
    return best


SHOPKEY = [0]
# 店里的样子跟着招牌走：1 4 6 餐馆，2 理发，0 3 5 货架，7 数码柜台
FOOD, GOODS = (1, 4, 6), (0, 3, 5)
INSIDE = {**{'n%d' % i: FOOD for i in range(6)}, 'n6': GOODS, 'n7': GOODS, **{'s%d' % i: FOOD for i in (0, 1, 2, 3, 4, 5, 6, 7, 8, 26, 27, 28)}, 's12': (2,), 's14': (7,), 's15': (7,), 's16': (7,), 's13': (7,), 's18': (7,), 's22': (7,), 's23': (7,), 's25': (7,)}
import shops as SH
INSIDE.update(SH.INSIDE)
SHOPSEG = []            # 每段店面的两端和朝向，砌围墙时让开店门前


def shopfront(o, a, b, y, h, rng, bi, named):
    """一排底商：a→b 从外面看由左向右；y 地坪，h 层高"""
    Ln = math.dist(a, b)
    t = ((b[0] - a[0]) / Ln, (b[1] - a[1]) / Ln)
    n = (-t[1], t[0])
    n = (n[0], n[1])
    out = (t[1], -t[0])
    out = (-out[0], -out[1])
    yaw = math.atan2(out[0], out[1])
    k = max(1, round(Ln / 4.2))
    w = Ln / k
    P = lambda u, d: (a[0] + t[0] * u + out[0] * d, a[1] + t[1] * u + out[1] * d)
    sh = min(1.15, h * 0.28)
    gh = h - sh
    plan = SH.front(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), out, Ln, 7.0 if bi['st'] == 'gk' else 4.2)      # 有街景依据的照登记的排
    if plan:
        k = len(plan)
    i = 0
    while i < k:
        # 有的店占两间
        m = 1 if plan else 2 if i + 1 < k and rng.random() < 0.28 else 1
        u0, u1 = plan[i][:2] if plan else (i * w, (i + m) * w)
        ww = u1 - u0
        yg = o.g.y1(*P((u0 + u1) / 2, 0.6)) + L.KERB
        closed = rng.random() < (.04 if plan else .10)
        var = rng.randrange(8)
        if plan:
            key = plan[i][2]
        elif named:
            key = 'n%d' % (SHOPKEY[0] % 8)
        else:
            key = 's%d' % rng.randrange(32)
        SHOPKEY[0] += 1
        ins = INSIDE.get(key, GOODS)
        var = ins[var % len(ins)]
        A, B_ = P(u0 + 0.16, 0.02), P(u1 - 0.16, 0.02)
        q = [(A[0], y + gh, A[1]), (B_[0], y + gh, B_[1]), (B_[0], yg - 0.02, B_[1]), (A[0], yg - 0.02, A[1])]
        gw = ww - 0.32
        gg = y + gh - yg
        o.s.quad('shop', *q, uv=[(0, gg), (gw, gg), (gw, 0), (0, 0)], n=(out[0], 0, out[1]), U0=(8 if closed else var, gw, gg, rng.random()), C=(1, 1, 1))
        # 隔墙柱
        for u in ((u0, u1) if i + m >= k else (u0,)):
            c = P(u, 0.10)
            o.s.box('facade', (c[0], (yg + y + h) / 2 - 0.2, c[1]), (0.34, y + h - yg + 0.4, 0.26), -yaw, top=False, UV2=(PAINT, 0), C=(0.72, 0.71, 0.68), U0=(BLANK, 3, 3, rng.random()))
        # 招牌灯箱
        d = rng.choice((0.18, 0.28, 0.40))
        sy = y + gh + sh / 2
        c = P((u0 + u1) / 2, d / 2)
        o.s.box('flat', (c[0], sy, c[1]), (ww - 0.12, sh - 0.06, d), -yaw, bottom=True, C=(0.24, 0.24, 0.25, 0.7))
        c = P((u0 + u1) / 2, d + .012)
        from hero import sign
        sign(o, key, (c[0], sy, c[1]), out, sh - .10, ww - .2, fill=ww - .2)
        # 门口的东西
        r = rng.random()
        mu = lambda f, dd: P(u0 + ww * f, dd)
        if closed:
            pass
        elif r < 0.20:
            c = mu(0.5, 0.75)
            o.put('awning', c[0], y + gh - 0.05, c[1], yaw, (ww * 0.92, 1, 1), rng.choice(((0.62, 0.10, 0.08), (0.12, 0.26, 0.44), (0.70, 0.30, 0.08), (0.10, 0.34, 0.20))))
        if not closed:
            r = rng.random()
            c = mu(rng.uniform(0.15, 0.3), rng.uniform(0.9, 1.5))
            yy = o.g.y1(*c) + L.KERB
            if r < 0.16:
                o.put('aboard', c[0], yy, c[1], yaw + rng.uniform(-.5, .5), 1, rng.choice(((0.75, 0.16, 0.10), (0.9, 0.75, 0.2), (0.15, 0.35, 0.3))))
            elif r < 0.30:
                for z_ in range(rng.randrange(1, 4)):
                    o.put('crate', c[0], yy + z_ * 0.31, c[1], yaw + rng.uniform(-.1, .1), 1)
            elif r < 0.42:
                o.put('monobloc', c[0], yy, c[1], yaw + rng.uniform(-.6, .6), 1)
                c2 = mu(0.5, 1.4)
                o.put('monobloc', c2[0], o.g.y1(*c2) + L.KERB, c2[1], yaw + rng.uniform(-.8, .8), 1)
            elif r < 0.52:
                o.put('carton', c[0], yy, c[1], yaw + rng.uniform(-.4, .4), rng.uniform(.8, 1.2))
            elif r < 0.62:
                o.put('plantpot', c[0], yy, c[1], 0, rng.uniform(.8, 1.2))
        i += m


def building(o, b, road, others):
    if b.get('cust'):
        import builds
        import east_ext
        import mid_ext
        (builds.CUST.get(b['cust']) or east_ext.CUST.get(b['cust']) or mid_ext.CUST.get(b['cust']) or __import__('m19').CUST.get(b['cust']) or __import__('m19b').CUST.get(b['cust']) or __import__('west_ext').CUST[b['cust']])(o, b)
        return
    st = STYLE[b['st']]
    rng = random.Random(int(abs(b['p'][0][0] * 13 + b['p'][0][1] * 7)))
    p = b['p']
    cut = [G.pos(p)] if 'rot' in b else G.sub([G.pos(p)], G.grow(road, 1.5))   # 能进的楼轮廓不能被路削，不然门口多一堵看不见的墙
    if not cut:
        return
    p = simplify(max(cut, key=lambda q: abs(G.area(q))))
    p = G.pos(p)
    b['fp'] = p
    g = o.g
    top_only = b.get('top')
    edge = G.resample(p + p[:1], 2.0)
    ys = g.y(edge) + L.KERB
    y0 = float(np.percentile(ys, 60)) + (0.0 if b.get('shops') else 0.35) + b.get('y0up', 0)
    base = float(ys.min()) - 0.5
    if top_only:
        y0 = float(np.percentile(ys, 60)) + b['y']
        base = y0
    fh = b.get('fh', st['fh'])
    shops = b.get('shops', False)
    h1 = 4.4 if shops else b.get('h1', fh)
    if b['st'] in ('teach', 'ribbon', 'stone', 'glass', 'mall') and not top_only and 'h1' not in b:
        h1 = 4.4
    n = b['n']
    ytop = y0 + h1 + (n - 1) * fh
    par = st['par']
    b['y0'], b['ytop'] = y0, ytop + par
    layer = st['layer']
    tint = b['c']
    if b['st'] == 'old' and (sum(tint) > 2.35 or rng.random() < 0.3):
        layer = TILE
    if b['st'] == 'teach' and tint[0] > tint[2] * 1.4:
        layer, tint = BRICK, tuple(min(1.1, c / t) for c, t in zip(tint, (0.62, 0.46, 0.38)))
    if 'mat' in b:
        layer, tint = b['mat'], b['c']
    pub = ('HN', 'HS', 'FX', 'FN', 'JW', 'JE', 'CY', 'TH', 'TE', 'ZW', 'ZE')
    E = list(zip(p, p[1:] + p[:1]))
    tint_, tone = tint, b.get('tone')
    layer_, wallc = layer, b.get('wallc')
    # 沿外轮廓从外面看由左向右：正面积轮廓的行进方向正好相反
    for a, c in E:
        a, b_ = c, a
        Ln = math.dist(a, b_)
        if Ln < 0.05:
            continue
        t = ((b_[0] - a[0]) / Ln, (b_[1] - a[1]) / Ln)
        nn = (-t[1], t[0])
        m = ((a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2)
        o.cuts = None
        if tone:                                            # 同一栋楼几面墙颜色不同
            (rx, rz, rd), f_ = b['rot'], math.radians(b['rot'][2])
            tint = tone(rx + (m[0] - rx) * math.cos(f_) + (m[1] - rz) * math.sin(f_), rz - (m[0] - rx) * math.sin(f_) + (m[1] - rz) * math.cos(f_)) or tint_
        if wallc:                                           # 按朝向、位置给墙换颜色和材质（west_27.WALLC）
            import west_27
            tint, layer = west_27.WALLC[wallc](m, nn, Ln) or (tint_, layer_)
        if b.get('cut'):
            la, lt = a, t
            if 'rot' in b:                                  # 带角度的楼，洞按摆正以后的坐标登记
                (rx, rz, rd), f_ = b['rot'], math.radians(b['rot'][2])
                la = (rx + (a[0] - rx) * math.cos(f_) + (a[1] - rz) * math.sin(f_), rz - (a[0] - rx) * math.sin(f_) + (a[1] - rz) * math.cos(f_))
                lt = (t[0] * math.cos(f_) + t[1] * math.sin(f_), -t[0] * math.sin(f_) + t[1] * math.cos(f_))
            ln = (-lt[1], lt[0])
            sd = 's' if ln[1] > .95 else 'n' if ln[1] < -.95 else 'e' if ln[0] > .95 else 'w' if ln[0] < -.95 else ''
            cs = []
            for q in b['cut']:
                if q[0] == sd and abs(q[1] - (la[1] if sd in 'ns' else la[0])) < .3:
                    v = sorted((w - (la[0] if sd in 'ns' else la[1])) * (lt[0] if sd in 'ns' else lt[1]) for w in q[2:4])
                    cs.append((v[0], v[1], y0 + q[4], y0 + q[5]))
            if cs:
                o.cuts = (a, t, cs)
        o.wallcol(a, b_, base, ytop + par)
        if n >= 3 and Ln > 6:
            i = 0.4
            o.occ.append(((a[0] - nn[0] * i + t[0] * i, a[1] - nn[1] * i + t[1] * i), (b_[0] - nn[0] * i - t[0] * i, b_[1] - nn[1] * i - t[1] * i), base, ytop - 0.5))
        yaw = math.atan2(nn[0], nn[1])
        seed = rng.random()
        fc = facing(nn, m, pub, 42 if shops else 34) if Ln > 3.4 else None
        # 贴着别的楼的墙不开窗：看整段墙挡住了多少，不能只看中点（电三楼北面曾经整面没有窗）
        pr_ = [(a[0] + t[0] * Ln * (i_ + .5) / 7 + nn[0] * 1.6, a[1] + t[1] * Ln * (i_ + .5) / 7 + nn[1] * 1.6) for i_ in range(7)] if Ln > 9 else [(m[0] + nn[0] * 1.6, m[1] + nn[1] * 1.6)]
        hid = sum(any(G.inside([q], [v_])[0] for q in others if q is not b['p']) for v_ in pr_) > len(pr_) * .5
        # 勒脚
        if not top_only:
            fq(o, a, b_, base, y0, BLANK, 3, 3, seed, (0.62, 0.61, 0.59), GRANITE if b['st'] in ('stone', 'teach', 'ribbon', 'dorm') else CONC, 0, y0, 0, nn)
        op = [q for q in b.get('open_', [])]
        if hid and not b.get('nohid'):                       # nohid：前面只是矮裙楼，上面照样有窗
            fq(o, a, b_, y0, ytop + par, BLANK, 3, fh, seed, tint, layer, 0, y0, n, nn)
            continue
        if b.get('face'):                                   # 立面照实拍单独排（east_ext.py），门洞照样避开
            import east_ext
            import mid_ext
            import m19
            for i_, (u, u2, ty, w, tn, ly, *g1) in enumerate({**east_ext.FACE, **mid_ext.FACE, **m19.FACE, **__import__('west_28').FACE}[b['face']](b, east_ext.Ed(a, b_, t, nn, Ln))):
                A, B_ = [(a[0] + t[0] * q, a[1] + t[1] * q) for q in (u, u2)]
                g_ = [*g1, None, None, None]                 # 底层另给颜色、类型、贴图
                ty0 = ty if g_[1] is None else g_[1]
                fq(o, A, B_, y0, y0 + h1, ty0, w if g_[1] is None else (u2 - u) / max(1, round((u2 - u) / 3.7)), h1, seed + i_ * .1, g_[0] or tn, ly if g_[2] is None else g_[2], 0, y0, 1, nn)
                fq(o, A, B_, y0 + h1, ytop + par, ty, w, fh, seed + .3 + i_ * .1, tn, ly, 0, y0 + h1, n - 1, nn)
            continue
        shop = shops and fc is not None and Ln > 3.4
        # 底层
        yf = y0
        if shop:
            shopfront(o, a, b_, y0, h1, rng, b, b['name'] == '朝阳综合楼')
            SHOPSEG.append((a, b_, nn))
            yf = y0 + h1
        elif h1 != fh:
            pat = st['front']
            if b['st'] == 'mall':
                pat = [(RIBBON, 3.6)]
            seq = bays(Ln, pat, min(0.5, Ln * 0.1))
            u = 0.0
            for ty, w, k in seq:
                A = (a[0] + t[0] * u, a[1] + t[1] * u)
                u2 = u + w * k
                B_ = (a[0] + t[0] * u2, a[1] + t[1] * u2)
                fq(o, A, B_, y0, y0 + h1, ty if ty != PANEL else BLANK, w, h1, seed, tint, layer, 0, y0, 1, nn)
                u = u2
            yf = y0 + h1
        # 标准层
        nf = round((ytop - yf) / fh)
        side = 'end' if Ln < 15 and b['st'] in ('old', 'slab', 'tower', 'dorm', 'teach', 'link', 'low') else ('front' if nn[1] > 0.35 or b['st'] in ('mall', 'ribbon', 'stone', 'glass') or b['st'] == 'gk' and nn[0] < -.5 else 'back')
        pat = b.get('pat') or st[side]
        if b['st'] == 'dorm' and Ln > 15 and nn[1] < -0.35:
            pat = [(DORM, 3.5)] * 5 + [(STAIR, 3.2)]
        if b['st'] == 'dorm' and abs(nn[0]) > .9:
            pat = [(BLANK, 3.0)]
        mg = {'glass': 0.0, 'ribbon': 0.35, 'dorm': 0.7, 'tower': 0.5}.get(b['st'], 0.45)
        if Ln < 3:
            pat, mg = [(BLANK, 3.0)], 0.0
        seq = bays(Ln, pat, min(mg, Ln * 0.15))
        u = 0.0
        near = fc is not None or (abs(m[0]) < 300 and -215 < m[1] < 215) or (300 < m[0] < 1000 and -265 < m[1] < 730) or (-1230 < m[0] < -300 and -330 < m[1] < 560)
        for ty, w, k in seq:
            A = (a[0] + t[0] * u, a[1] + t[1] * u)
            u2 = u + w * k
            B_ = (a[0] + t[0] * u2, a[1] + t[1] * u2)
            if ty == BALC:
                bd = 1.25
                yb = yf + (fh if yf == y0 else 0)
                if yb > yf:
                    fq(o, A, B_, yf, yb, WIN, w, fh, seed, tint, layer, 0, yf, 1, nn)
                A1, B1 = (A[0] + t[0] * .15 + nn[0] * bd, A[1] + t[1] * .15 + nn[1] * bd), (B_[0] - t[0] * .15 + nn[0] * bd, B_[1] - t[1] * .15 + nn[1] * bd)
                A0, B0 = (A1[0] - nn[0] * bd, A1[1] - nn[1] * bd), (B1[0] - nn[0] * bd, B1[1] - nn[1] * bd)
                fl = round((ytop - yb) / fh)
                fq(o, A1, B1, yb, ytop, BALC, w - 0.3, fh, seed + u, tint, layer, 0, yb, fl, nn)
                fq(o, A0, A1, yb, ytop, BALS, bd, fh, seed + u, tint, layer, 0, yb, fl, (-t[0], -t[1]))
                fq(o, B1, B0, yb, ytop, BALS, bd, fh, seed + u + .3, tint, layer, 0, yb, fl, (t[0], t[1]))
                for yy, up_ in ((yb, False), (ytop, True)):
                    Q = [(A0[0], yy, A0[1]), (A1[0], yy, A1[1]), (B1[0], yy, B1[1]), (B0[0], yy, B0[1])]
                    if not up_:
                        Q = Q[::-1]
                    o.s.quad('facade', *Q, n=(0, 1 if up_ else -1, 0), UV2=(CONC, 0), C=(0.7, 0.69, 0.66), U0=(BLANK, 3, 3, .5))
                fq(o, A, B_, ytop, ytop + par, BLANK, w, fh, seed, tint, layer, 0, ytop, 0, nn)
            else:
                sd_ = seed + (u * .137 if ty != CURTAIN else 0)
                nb = min(b['base'][0], nf - 1) if b.get('base') else 0          # 下面几层换个颜色
                if nb:
                    fq(o, A, B_, yf, yf + nb * fh, ty, w, fh, sd_, b['base'][1], layer, 0, yf, nb, nn)
                fq(o, A, B_, yf + nb * fh, ytop + par, ty, w, fh, sd_ + nb * .31, tint, layer, 0, yf + nb * fh, nf - nb, nn)
            # 贴在墙上的细节
            if near and b['st'] in ('old', 'slab', 'tower', 'dorm', 'low', 'link', 'tile'):
                for j in range(k):
                    cu = u + w * (j + .5)
                    for f in range(min(nf, 9 if b['st'] == 'tower' else 99)):
                        yy = yf + f * fh
                        r = rng.random()
                        P = lambda du, d: (a[0] + t[0] * (cu + du) + nn[0] * d, a[1] + t[1] * (cu + du) + nn[1] * d)
                        if o.incut(P(0, 0), yy + .4):
                            continue
                        if ty in (WIN, SMALL) and b['st'] != 'dorm':
                            if r < (0.62 if ty == WIN else 0.2):
                                c = P(rng.choice((-1, 1)) * (w * .5 - 0.42), 0.0)
                                o.put('ac', c[0], yy + 0.30 + rng.random() * .1, c[1], yaw, 1, (rng.uniform(.82, 1),) * 3)
                            if b['st'] == 'old' and f < 5 and rng.random() < (0.55 if f < 2 else .32):
                                ww, hh = (1.9, 1.55) if ty == WIN else (1.05, 1.25)
                                c = P(0, 0)
                                o.put('cage', c[0], yy + (0.9 if ty == WIN else 1.2) - .06, c[1], yaw, (ww, hh, 1), rng.choice(((.62, .64, .66), (.5, .5, .5), (.42, .36, .32), (.75, .76, .78))))
                            elif rng.random() < .10 and ty == WIN:
                                c = P(0, 0)
                                o.put('rack', c[0], yy + .75, c[1], yaw, 1, rng.choice(((.75, .3, .3), (.35, .45, .7), (.9, .88, .8), (.3, .32, .36))))
                        elif ty == DORM and r < 0.9 and nn[1] < 0:      # 实拍南面没有空调外机
                            c = P(0, 0.02)
                            o.put('ac', c[0], yy + 0.10, c[1], yaw, 1, (rng.uniform(.88, 1),) * 3)
            u = u2
        if near and b['st'] in ('old', 'slab') and Ln > 14:
            # 雨水管、煤气管
            u = 0.25
            while u < Ln:
                c = (a[0] + t[0] * u + nn[0] * .07, a[1] + t[1] * u + nn[1] * .07)
                gas = side == 'back' and rng.random() < .5
                o.s.box('flat', (c[0], (y0 + ytop) / 2, c[1]), (.07 if gas else .11, ytop - y0, .09), -yaw, top=False, C=(.78, .62, .12, .6) if gas else (.80, .80, .78, .7))
                u += rng.uniform(9, 14)
        if near and side == 'back' and b['st'] in ('old', 'slab'):
            u = 0.0
            for ty, w, k in seq:
                if ty == STAIR:
                    c = (a[0] + t[0] * (u + w / 2), a[1] + t[1] * (u + w / 2))
                    yg = g.y1(c[0] + nn[0], c[1] + nn[1]) + L.KERB
                    o.put('unitdoor', c[0], yg, c[1], yaw, 1, rng.choice(((.24, .34, .30), (.35, .2, .16), (.3, .33, .38))))
                u += w * k
        # 檐口
        if b['st'] in ('dorm', 'link', 'teach'):
            c = (m[0] + nn[0] * .30, m[1] + nn[1] * .30)
            o.s.box('flat', (c[0], ytop + par - .25, c[1]), (Ln + 1.2, .5, .62), -yaw, bottom=True, C=(.30, .28, .27, .8) if b['st'] != 'teach' else (.66, .65, .62, .8))
        if b.get('canopy') and fc and Ln > 20:
            c = (m[0] + nn[0] * 2.4, m[1] + nn[1] * 2.4)
            o.s.box('glass', (c[0], y0 + 4.9, c[1]), (14, .08, 5), -yaw, bottom=True)
            for q in (-6, 0, 6):
                d = (c[0] + t[0] * q, c[1] + t[1] * q)
                o.s.box('flat', (d[0], y0 + 4.78, d[1]), (.14, .18, 5), -yaw, bottom=True, C=(.55, .56, .58, .4))
        # 楼名
        if b.get('sign') and (fc or b['st'] == 'teach') and Ln > 9 and not b.get('_sg'):
            best = max((math.dist(q, r) for q, r in E if (facing(((r[1] - q[1]) / math.dist(q, r), -(r[0] - q[0]) / math.dist(q, r)), ((q[0] + r[0]) / 2, (q[1] + r[1]) / 2), pub + ('KX', 'NG') + L.EAST) is not None)), default=0)
            if fc and Ln >= best - .1 or not best:
                b['_sg'] = True
                sh = 2.6 if n > 8 else 1.7
                o.signs.append(dict(k='b_' + b['sign'], c=(m[0] + nn[0] * .45, (ytop + par + sh * .62) if n > 8 or b['st'] == 'mall' else ytop - fh * .5 + par, m[1] + nn[1] * .45), n=nn, h=sh, max=Ln * .8, back=n > 8 or b['st'] == 'mall'))
        if b.get('no') and Ln > 20 and nn[1] > .5 or b.get('no') and Ln > 8 and abs(nn[0]) > .9:
            d = Ln * (.0 if Ln < 20 else .36)
            o.signs.append(dict(k='dorm' + b['no'], c=(m[0] + t[0] * d + nn[0] * .06, ytop - fh * .55, m[1] + t[1] * d + nn[1] * .06), n=nn, h=1.5, max=5))
    o.cuts = None
    # 屋顶
    red, rt = roofs.of(b)
    if b.get('hip') or red and b['st'] != 'villa':
        hip(o, p, ytop + par * .3)
    else:
        for p_ in G.sub([p], [G.pos(b['rcut'])]) if b.get('rcut') else [p]:      # rcut：中间高出来的一段自己有屋顶
            roof(o, p_, ytop, rt)
            parapet(o, p_, ytop, par, tint=tint if layer != BRICK else (.7, .69, .67), layer=layer if layer != BRICK else CONC)
        if not b.get('bare'):
            rooftop(o, b, p, ytop, rng)
        if b.get('pv'):
            panels(o, p, ytop, b['pv'])
    if b.get('ext'):
        import east_ext
        import mid_ext
        import family
        import m18
        import m19
        import m19b
        {**east_ext.EXT, **mid_ext.EXT, **m18.EXT, **m19.EXT, **m19b.EXT, **__import__('west_28').EXT, 'bay': family.x_bay, 'phy': family.x_phy, **SH.EXT}[b['ext']](o, b)
    if b.get('pod'):
        pf, _ = b['pod']
        q = G.grow([p], 5.0)
        q = G.sub(q, G.grow(road, 4.0) + [r for r in others if r is not b['p']])
        q = simplify(max(q, key=lambda r: abs(G.area(r))))
        b2 = dict(p=q, name=b['name'], n=pf, st='mall', c=(.70, .72, .74), src='add', id=0, shops=True)
        building(o, b2, road, [])
        b['fp'] = b2['fp']


def hip(o, p, y, c=(.95, .95, .95), step=.8, k=.6):
    """平改坡的红瓦屋顶，任意形状：轮廓一圈圈往里收，每圈抬高 step*k，拼起来就是四坡顶"""
    cur = G.grow([G.pos(p)], .55)
    out = cur[0]
    h = 0.0
    while cur:
        nxt = G.grow(cur, -step)
        seg = np.array([(*a, *b) for r in cur for a, b in zip(r, r[1:] + r[:1])], float)
        for ot, hs in G.tree(G.pc.CT_UNION, G.sub(cur, nxt) if nxt else cur, []):
            v, t = G.triangulate(ot, hs)
            v = np.array(v, float)
            d = seg[:, 2:] - seg[:, :2]
            u = np.clip(((v[:, None] - seg[None, :, :2]) * d).sum(2) / np.maximum((d * d).sum(1), 1e-9), 0, 1)
            w = v[:, None] - seg[None, :, :2] - u[..., None] * d
            on = np.hypot(w[..., 0], w[..., 1]).min(1) < .06                    # 在外圈上的点
            for q in np.asarray(t).reshape(-1, 3):
                P = [(v[i][0], y + h + (0 if on[i] or not nxt else step * k), v[i][1]) for i in q]
                n = np.cross(np.subtract(P[2], P[0]), np.subtract(P[1], P[0]))
                m = np.linalg.norm(n)
                if m < 1e-6:
                    continue
                n = n / m
                if n[1] < 0:
                    n, P = -n, [P[0], P[2], P[1]]
                g = math.hypot(n[0], n[2])
                f = (n[0] / g, n[2] / g) if g > .05 else (0, 1)                 # 往下坡的方向
                o.s.add('facade', P, tuple(n), [(-a[0] * f[1] + a[2] * f[0], (a[0] * f[0] + a[2] * f[1]) * 1.17) for a in P], [(0, 1, 2)], UV2=(RTILE, 0), C=c, U0=(ROOFT, 3, 3, .5))
        cur, h = nxt, h + step * k
    for a, b in zip(out, out[1:] + out[:1]):                                    # 檐板
        fq(o, tuple(b), tuple(a), y - .18, y, BLANK, 3, 3, .5, (.8, .8, .78), PAINT, 0, y, 0)
    roof(o, out, y - .01)


def panels(o, p, y, n):
    """屋顶成排的集热板：n 排，顺着楼长，朝南斜（2026-03-13 卫星图）"""
    q = [np.array(v) for v in G.pos(p)]
    a, b = max(zip(q, q[1:] + q[:1]), key=lambda s: np.linalg.norm(s[1] - s[0]))
    e = (b - a) / np.linalg.norm(b - a)
    e = e if e[0] > 0 else -e
    m = np.array([-e[1], e[0]])                                                 # 朝南
    c = np.mean(q, 0)
    u = [np.dot(v - c, e) for v in q]
    w = [np.dot(v - c, m) for v in q]
    N = (0, .94, .34)
    for i in range(n):
        s = min(w) + (max(w) - min(w)) * (i + .5) / n
        x = min(u) + 2.5
        while x < max(u) - 2.5:
            P = [c + e * (x + a_) + m * (s + d) for a_, d in ((-1.95, -.8), (1.95, -.8), (1.95, .8), (-1.95, .8))]
            if all(G.inside([p], [tuple(v)])[0] for v in P):
                h = (y + 1.55, y + 1.55, y + .95, y + .95)
                Q = [(v[0], z, v[1]) for v, z in zip(P, h)]
                o.s.quad('flat', *Q, n=N, C=(.13, .17, .23, .25))
                o.s.quad('flat', *Q[::-1], n=(0, -.94, -.34), C=(.5, .5, .5, .6))
            x += 4.1


def rooftop(o, b, p, y, rng):
    """屋顶上的楼梯间、水箱、太阳能热水器、冷却塔"""
    a = abs(G.area(p))
    if a < 120:
        return
    q = np.array(p)
    c = q.mean(0)
    i = max(range(len(p)), key=lambda k: math.dist(p[k], p[(k + 1) % len(p)]))
    e = np.array(p[(i + 1) % len(p)]) - np.array(p[i])
    ln = np.hypot(*e)
    e = e / ln
    m = np.array([-e[1], e[0]])
    mid_ = (np.array(p[i]) + np.array(p[(i + 1) % len(p)])) / 2
    dep = 0
    while dep < 60 and G.inside([p], [mid_ + m * (dep + 1)])[0]:
        dep += 1
    yaw = math.atan2(e[1], e[0])
    ctr = mid_ + m * dep / 2
    st = b['st']
    tint = b['c'] if st not in ('dorm', 'link') else (.72, .70, .66)

    def ok(P, r):
        return all(G.inside([p], [(P[0] + dx, P[1] + dz)])[0] for dx in (-r, r) for dz in (-r, r))
    k = max(1, int(ln / 26)) if st not in ('glass', 'stone') else 1
    for j in range(k):
        P = ctr + e * ((j + .5) / k - .5) * ln * .8
        if not ok(P, 2.4):
            continue
        big = st in ('glass', 'stone', 'tower')
        w, d, h = (min(ln * .5, 14), min(dep * .55, 9), 5.0) if big else (3.4, min(dep * .5, 5.0), 2.7)
        o.s.box('facade', (P[0], y + h / 2, P[1]), (w, h, d), yaw, UV2=(PAINT, 0), C=tint, U0=(BLANK, 3, 3, rng.random()))
        o.s.box('flat', (P[0], y + h + .08, P[1]), (w + .5, .16, d + .5), yaw, C=(.6, .59, .56, .9))
        if big:
            o.put('antenna', P[0], y + h, P[1], 0, rng.uniform(.8, 1.4))
        elif rng.random() < .7:
            o.put('tank', P[0], y + h + .16, P[1], -yaw, 1, rng.choice(((.75, .77, .80), (.30, .42, .62), (.8, .78, .7))))
    if st in ('old', 'slab', 'dorm'):
        # 成排太阳能热水器，朝南
        for j in range(int(ln / 2.6)):
            if rng.random() < .55:
                for s in (-.22, .24):
                    P = ctr + e * ((j + .5) / max(1, int(ln / 2.6)) - .5) * ln * .92 + m * dep * s
                    if ok(P, 1.2) and rng.random() < .7 and all(np.hypot(*(P - (ctr + e * ((q_ + .5) / k - .5) * ln * .8))) > 4.4 for q_ in range(k)):
                        o.put('solar', P[0], y, P[1], 0.0 + rng.uniform(-.06, .06), 1)
    elif st in ('ribbon', 'mall', 'teach', 'glass', 'stone'):
        for j in range(int(min(6, a / 260))):
            P = ctr + e * rng.uniform(-.42, .42) * ln + m * rng.uniform(-.32, .32) * dep
            if ok(P, 1.8):
                o.put('chiller', P[0], y, P[1], -yaw, rng.uniform(.8, 1.25), (rng.uniform(.75, .95),) * 3)


def all_buildings(o, road):
    o.signs = []
    fps = [b['p'] for b in L.BLD]
    for b in L.BLD:
        near = [b2['p'] for b2 in L.BLD if b2 is not b and not b2.get('top') and math.dist(np.mean(b2['p'], 0), np.mean(b['p'], 0)) < 90]
        building(o, b, road, [] if b.get('top') else near)
