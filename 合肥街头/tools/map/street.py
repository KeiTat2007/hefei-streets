"""街道：路口、信号灯、标线、围栏、树、路灯、停放的车、行人路网、车流环线。"""
import math
import random
import numpy as np
from scipy.spatial import cKDTree
import geo as G
import layout as L
from build import BLANK, PLASTER, CONC, PAINT, TILE, BRICK, GRANITE, SHOPSEG

R = L.ROADS
COAX = {'NH': 'NG', 'HN': 'H', 'HS': 'H', 'JW': 'J', 'JE': 'J', 'FX': 'F', 'FN': 'F', 'TH': 'T', 'TE': 'T', 'ZW': 'Z', 'ZE': 'Z'}
WHITE = (0.82, 0.82, 0.80)
YEL = (0.86, 0.62, 0.12)
K = L.KERB


def yaw_of(n):
    return math.atan2(n[0], n[1])


WALKABLE = ('hdg', 'wjp', 'DS', 'DW')               # 石板广场虽然按路铺，行人照样走


def noplaza(polys):
    return G.sub(polys, [G.pos(q) for k in WALKABLE for q in G.strip(R[k]['line'], R[k]['w'] - .4)])


class Street:
    def __init__(s, o, info):
        s.o, s.g, s.info = o, o.g, info
        s.rng = random.Random(20261222)
        s.marks = []
        s.pans = []        # (样式, 端点, 端点)，查围墙有没有断
        s.pan = []         # 已经立好的围栏，各段中点
        s.cross = []       # 斑马线 dict(a,b,j,ph)
        s.sig = []
        s.stops = {}       # (路, 方向) -> [(里程, 路口, 相位)]
        s.keep = []        # 不许摆东西的区域
        s.trees = []
        s.ints = {}

    # ---------- 路口 ----------
    def junctions(s):
        st = s.info['strips']
        for k, r in R.items():
            ln = r['line']
            tot = G.cum(ln)[-1]
            S = np.arange(0, tot + .01, .5)
            q = np.array([G.at(ln, v)[0] for v in S])
            iv = []
            for k2 in R:
                if k2 == k or COAX.get(k, k) == COAX.get(k2, k2):
                    continue
                if k in ('E2', 'E3') and k2[0] == 'E':
                    continue
                m = G.inside(st[k2], q)
                i = 0
                while i < len(m):
                    if m[i]:
                        j = i
                        while j + 1 < len(m) and m[j + 1]:
                            j += 1
                        c = q[(i + j) // 2]
                        jn = min(range(len(L.JUNC)), key=lambda a: math.dist(L.JUNC[a]['c'], c))
                        if math.dist(L.JUNC[jn]['c'], c) > 48 or k2 in ('LH', 'WZ'):
                            jn = -1
                        iv.append([S[i], S[j], jn, k2])
                        i = j + 1
                    else:
                        i += 1
            if k in ('HN', 'HS'):
                _, _, a = G.project(ln, [(57, -285)])
                iv.append([float(a[0]) - 4.5, float(a[0]) + 4.5, 1, 'NG'])
            iv.sort()
            out = []
            for a in iv:
                if out and (a[0] - out[-1][1] < 12 or (a[2] >= 0 and a[2] == out[-1][2])):
                    out[-1][1] = max(out[-1][1], a[1])
                    out[-1][2] = max(out[-1][2], a[2])
                else:
                    out.append(a[:3])
            s.ints[k] = out

    def phase(s, k, j):
        n = L.JUNC[j]['k']
        main = {'hf': ('HN', 'HS'), 'hn': ('HN', 'HS'), 'hj': ('HN', 'HS'), 'fc': ('FX', 'FN'), 'jk': ('JW', 'JE'), 'jc': ('JW', 'JE'), 'wn': ('HN', 'HS'), 'zh': ('ZW', 'ZE'), 'zt': ('ZW', 'ZE'), 'ft': ('FX', 'FN')}[n]
        return 0 if k in main else 1

    # ---------- 标线 ----------
    def band(s, k, s0, s1, off, w, col=WHITE, wear=.75, dash=None):
        """沿路的线。dash=(实, 空)"""
        ln = R[k]['line']
        if s1 - s0 < .3:
            return
        if dash:
            v = s0 + dash[1] / 2
            while v < s1:
                e = min(v + dash[0], s1)
                if e - v > .4:
                    s._strip(ln, v, e, off, w, col, wear)
                v += sum(dash)
        else:
            s._strip(ln, s0, s1, off, w, col, wear)

    def _strip(s, ln, a, b, off, w, col, wear):
        n = max(1, int(math.ceil((b - a) / 5)))
        P = []
        for i in range(n + 1):
            (x, z), (tx, tz) = G.at(ln, a + (b - a) * i / n)
            P.append((x - tz * off, z + tx * off, tx, tz))
        for (x0, z0, tx, tz), (x1, z1, ux, uz) in zip(P, P[1:]):
            h = w / 2
            s.marks.append(([(x0 + tz * h, z0 - tx * h), (x1 + uz * h, z1 - ux * h), (x1 - uz * h, z1 + ux * h), (x0 - tz * h, z0 + tx * h)], col, wear))

    def arc(s, k, p):
        return float(G.project(R[k]['line'], np.array([p], float))[2][0])

    def line2(s, a, b, w, col, wear):
        d = math.dist(a, b)
        n = max(1, math.ceil(d / 5))
        h = ((b[1] - a[1]) / d * w / 2, -(b[0] - a[0]) / d * w / 2)
        for i in range(n):
            p, q = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in (i / n, (i + 1) / n)]
            s.marks.append(([(p[0] + h[0], p[1] + h[1]), (q[0] + h[0], q[1] + h[1]), (q[0] - h[0], q[1] - h[1]), (p[0] - h[0], p[1] - h[1])], col, wear))

    def local(s, k, v, lat, d=1):
        """路上某点的局部坐标系：u 沿行驶方向，w 向右"""
        (x, z), (tx, tz) = G.at(R[k]['line'], v)
        c = (x - tz * lat, z + tx * lat)
        t = (tx * d, tz * d)
        return lambda u, w: (c[0] + t[0] * u - t[1] * w, c[1] + t[1] * u + t[0] * w)

    def arrow(s, f, kind):
        def poly(p):
            s.marks.append(([f(u, w) for u, w in p], WHITE, .7))
        if 's' in kind:
            poly([(-3, -.075), (.6, -.075), (.6, .075), (-3, .075)])
            poly([(.6, -.32), (2.2, 0), (.6, .32)])
        for ch, sg in (('l', -1), ('r', 1)):
            if ch in kind:
                b = -1.2 if 's' in kind else 0.2
                if 's' not in kind:
                    poly([(-3, -.075), (b, -.075), (b, .075), (-3, .075)])
                poly([(b - .3, 0), (b + .55, sg * .62), (b + .43, sg * .74), (b - .45, sg * .10)])
                poly([(b + .1, sg * 1.15), (b + 1.05, sg * 1.02), (b + .02, sg * .36)])

    def mark_roads(s):
        for k, r in R.items():
            if k == 'NH':                                          # 中线由北门路画
                continue
            w = r['w']
            tot = G.cum(r['line'])[-1]
            iv = s.ints[k]
            # 可以画线的区间
            seg = []
            c = 0.0
            for a, b, j in iv:
                gap = 9.4 if j >= 0 else 1.5
                if k in ('KX', 'NG', 'EL', 'RW', 'DS', 'DW', 'GR') or k[0] == 'E' or k in L.EAST:
                    gap = 1.0
                seg.append((c, a - gap, None if c == 0 else 1, j))
                c = b + gap
            seg.append((c, tot, 1, -1))
            for a, b, _, j in seg:
                if b - a < 2 or k in L.E.PLAIN or k[0] == 'v' and k in L.EAST and r['w'] < 5:          # 樱花大道是步行的石板路，没有标线
                    continue
                if k in ('HN', 'HS', 'JW', 'JE'):
                    solid = 34 if j >= 0 else 0
                    for off in (-3.4, 0, 3.4) if k[0] == 'H' else (-3.2, 0, 3.2):
                        s.band(k, a, b - solid, off, .15, dash=(4, 6))
                        if solid:
                            s.band(k, max(a, b - solid), b, off, .15)
                    s.band(k, a, b, w / 2 - .40, .15)
                    s.band(k, a, b, -w / 2 + .40, .15, YEL, .7)
                    if solid and b - a > 40:
                        kinds = ('l', 's', 's', 'sr')
                        for off, q in zip(r['lanes'], kinds):
                            for d in (9, 24):
                                s.arrow(s.local(k, b - d, off), q)
                elif k in ('ZW', 'ZE'):                                      # 合作化南路地面：单向三车道
                    for off in (-1.7, 1.7):
                        s.band(k, a, b, off, .15, dash=(4, 6))
                    for sd in (1, -1):
                        s.band(k, a, b, sd * (w / 2 - .4), .15, YEL if sd < 0 else WHITE)
                    if j >= 0 and b - a > 40:
                        for off, q in zip(r['lanes'], ('l', 's', 'sr')):
                            s.arrow(s.local(k, b - 10, off), q)
                elif k in ('TH', 'TE'):                                      # 太湖路西段：双黄线，两边各两条车道，路边画停车位（2026-03-13 卫星图）
                    for off in (-.16, .16):
                        s.band(k, a, b, off, .13, YEL, .75)
                    for off in (-3.5, 3.5):
                        s.band(k, a, b, off, .14, dash=(4, 6))
                    for off in (-7.6, 7.6):
                        s.band(k, a, b, off, .14)
                elif k == 'FX':
                    for off in (-3.05, 3.05):
                        s.band(k, a, b, off, .15, dash=(4, 6))
                    for off in (-6.3, 6.3):
                        s.band(k, a, b, off, .15)
                    if j >= 0:
                        for off, q in ((1.5, 'l'), (4.6, 'sr')):
                            s.arrow(s.local(k, b - 9, off), q)
                    if a > 1 or k == 'FX' and a < 20:
                        for off, q in ((-1.5, 'l'), (-4.6, 'sr')):
                            s.arrow(s.local(k, a + 9, off, -1), q)
                elif k == 'CY':
                    s.band(k, a, b, -.95, .13, YEL, .6, dash=(3, 3))
                    s.band(k, a, b, -4.35, .12, wear=.5)
                    # 路边停车位
                    v = a + 6
                    while v < b - 6:
                        s.band(k, v, v + 5.6, 2.42, .10, wear=.55)
                        s._strip(r['line'], v, v + .1, 3.45, 2.1, WHITE, .55)
                        v += 5.6
                elif k == 'KX':
                    s.band(k, a, b, 0, .12, YEL, .6, dash=(2.5, 3))
                elif k in ('NG', 'EL', 'RW', 'DS', 'DW'):
                    s.band(k, a, b, 0, .12, YEL, .6, dash=(2.5, 3))
                elif k in L.EAST and L.E.STY.get(k, {}).get('c') == 'y':
                    s.band(k, a, b, 0, .13, YEL, .6, dash=(2.2, 3.4))
                elif k in ('thn', 'sss', 'thw'):                                    # 太湖路、宿松路：双向六车道，中间双黄线（2026-03-13 卫星图）
                    for off in (-6.4, -3.3, 3.3, 6.4) if k == 'thw' else (-7.0, -3.6, 3.6, 7.0):
                        s.band(k, a, b, off, .14, dash=(4, 6))
                    for off in (-.16, .16) if k != 'thn' else ():
                        s.band(k, a, b, off, .13, YEL, .75)
                    for sd in (1, -1):
                        s.band(k, a, b, sd * (w / 2 - .4), .14)
                if L.E.STY.get(k, {}).get('e') or k in ('KX', 'EL', 'NG'):
                    for sd in (1, -1):
                        s.band(k, a + 3, b - 3, sd * (w / 2 - .28), .13, WHITE, .5)
            # 斑马线、停止线
            for a, b, j in iv:
                if j < 0:
                    continue
                n = L.JUNC[j]['k']
                two = r.get('two', False)
                ph = s.phase(k, j)
                for e, d in ((a, 1), (b, -1)):
                    v = e - d * 5.2
                    if v < 3 or v > tot - 3 or k in ('KX', 'E2', 'E3', 'NG') and not (k == 'NG' and d == -1):
                        continue
                    if k == 'NG':
                        v = e - d * 3.4
                    s.zebra(k, v, w, j, 1 - ph if n != 'x' else 1)
                    if two or d == 1:
                        off, ww = (0, w) if not two else ((w / 4 * d + .1 * d), w / 2 - .4)
                        s._strip(r['line'], min(v - d * 3.4, v - d * 3.0), max(v - d * 3.4, v - d * 3.0), off, ww - .5, WHITE, .8)
                        s.stops.setdefault((k, d), []).append((float(v - d * 4.2), j, ph))
                        s.signal(k, v, d, j, ph)
        for k, c, h in L.E.YBOX:                                                # 门口的黄网格
            v, w = s.arc(k, c), R[k]['w'] / 2 - .35
            f = s.local(k, v, 0)
            for a, b in [((-h, -w), (h, -w)), ((-h, w), (h, w)), ((-h, -w), (-h, w)), ((h, -w), (h, w))] + [q for i in range(int(2 * h // (2 * w))) for u in [-h + i * 2 * w + (2 * h - int(2 * h // (2 * w)) * 2 * w) / 2] for q in (((u, -w), (u + 2 * w, w)), ((u, w), (u + 2 * w, -w)))]:
                s.line2(f(*a), f(*b), .13, YEL, .65)
        for k, sd, a, b, _ in L.E.PBAY:                                         # 顺着路缘的停车位
            v, e = sorted((s.arc(k, a), s.arc(k, b)))
            w = R[k]['w'] / 2
            while v + 5.6 <= e:
                f = s.local(k, v, 0)
                s.line2(f(0, sd * (w - .1)), f(0, sd * (w - 2.2)), .10, WHITE, .6)
                s.line2(f(0, sd * (w - 2.2)), f(5.6, sd * (w - 2.2)), .10, WHITE, .6)
                v += 5.6
        # 校内几处斑马线，不设灯
        for k, v in s.campus_cross():
            s.zebra(k, v, R[k]['w'], -1, 3)

    def campus_cross(s):
        out = []
        for k, p in (*L.E.CROSS, ('KX', (-42.5, 40)), ('KX', (45, 41)), ('KX', (-228, 37)), ('KX', (133, 41)), ('NG', (-12, -85)), ('NG', (54, -104)), ('EL', (135.7, -83)), ('RW', (-110, 60)), ('RW', (69.6, 88)), ('CY', (72, 212)), ('CY', (-150, 189))):
            _, _, a = G.project(R[k]['line'], [p])
            out.append((k, float(a[0])))
        return out

    def zebra(s, k, v, w, j, ph):
        f = s.local(k, v, 0)
        n = int(w / .9)
        for i in range(n):
            c = (i - (n - 1) / 2) * .9
            s.marks.append(([f(-2, c - .22), f(2, c - .22), f(2, c + .22), f(-2, c + .22)], WHITE, .7))
        h = w / 2 + 1.6
        s.cross.append(dict(a=f(0, -h), b=f(0, h), j=j, ph=ph, k=k))
        s.keep.append([f(-3.4, -h - 3), f(3.4, -h - 3), f(3.4, h + 3), f(-3.4, h + 3)])

    def signal(s, k, v, d, j, ph):
        """信号灯立在停止线右侧，横臂伸到车道上方"""
        r = R[k]
        # 灯放在路口对面更好认；这里放在停止线前方、斑马线另一侧
        f = s.local(k, v + d * 2.9, 0, d)
        w = r['w'] / 2 + .9
        p = s.offroad(f(0, w))
        q = f(0, 0)
        w = math.dist(p, q)
        n = ((q[0] - p[0]) / w, (q[1] - p[1]) / w)      # 横臂方向
        back = f(-1, w)
        face = (back[0] - p[0], back[1] - p[1])           # 灯面朝来车
        arm = r['w'] * (.62 if not r.get('two') else .40)
        s.sig.append(dict(p=p, y=s.g.y1(*p) + K, n=n, f=face, arm=arm, j=j, ph=ph))
        s.o.post.append((p[0], s.g.y1(*p), p[1], .14, 6))
        s.keep.append(G.disc(p[0], p[1], 1.6, 8))

    def pedpoles(s):
        """行人灯的杆：斑马线两头往旁边 2.5 米。落在车道上的挪到最近的路边，三米内没有路边的（两段斑马线中间）就不立"""
        out = []
        for c in s.cross:
            a, b = c['a'], c['b']
            n = math.dist(a, b)
            d = ((b[0] - a[0]) / n, (b[1] - a[1]) / n)
            q = []
            for e, (u, v) in ((a, d), (b, (-d[0], -d[1]))):
                p = (e[0] - v * 2.5, e[1] + u * 2.5)
                p2 = s.offroad(p)
                q.append(p2 if math.dist(p, p2) < 3.0 else None)
            out.append(q)
        s.o.ped = [p for c, q in zip(s.cross, out) if c['j'] >= 0 for p in q if p]
        return out

    def offroad(s, p, m=.6):
        """杆子不许立在车道上：落在路面里就挪到最近的路边"""
        if not hasattr(s, '_off'):
            s._off = G.Mask(G.grow(s.info['road'], m))
        if not s._off([p])[0]:
            return p
        for i in range(1, 60):
            for a in range(24):
                q = (p[0] + math.cos(a * math.pi / 12) * i * .3, p[1] + math.sin(a * math.pi / 12) * i * .3)
                if not s._off([q])[0]:
                    return q
        return p

    # ---------- 沿线布置 ----------
    def ready(s):
        inf = s.info
        foot = [b['fp'] for b in L.BLD if 'fp' in b] + [G.pos(h['p']) for h in L.HERO.values()]
        paths = [q for ln, w in L.PATHS for q in G.strip(ln, w + .6)]
        gates = [G.disc(x, z, r + 1.5, 16) for q in L.LOTS for x, z, r in q['gates'] if r > 0]
        s.block = G.Mask(G.grow(foot, 1.3) + paths + gates + [G.pos(q) for q in s.keep + L.KEEP + L.KEEP2])
        s.road_near = G.Mask(G.grow(inf['road'] + inf['hole'], .5))
        s.onroad = G.Mask(inf['road'])
        s.inkeep = G.Mask([G.pos(q) for q in s.keep])
        s.canopy = G.Mask(G.grow(foot, 2.6))
        s.used = {}
        s.decks = None

    def free(s, x, z, r, canopy=False):
        P = [(x, z)]
        if s.block(P)[0] or s.road_near(P)[0]:
            return False
        if canopy and s.canopy(P)[0]:
            return False
        for i in range(int((x - 5) // 8), int((x + 5) // 8) + 1):
            for j in range(int((z - 5) // 8), int((z + 5) // 8) + 1):
                for a, b, q in s.used.get((i, j), ()):
                    if (a - x) ** 2 + (b - z) ** 2 < (r + q) ** 2:
                        return False
        return True

    def near(s, p):
        """附近占了位置的东西"""
        i, j = int(p[0] // 8), int(p[1] // 8)
        return [q for a in (-1, 0, 1) for b in (-1, 0, 1) for q in s.used.get((i + a, j + b), ())]

    def take(s, x, z, r):
        s.used.setdefault((int(x // 8), int(z // 8)), []).append((x, z, r))

    def tree(s, kind, x, z, sc=1.0, pit=True):
        if s.decks is None:                                                      # 高架桥面底下不种树，树冠会从桥面穿出来
            s.decks = G.Mask(G.strip(L.ZAX, 30) + L.jdeck(.4))
        if s.decks([(x, z)])[0]:
            return
        o, rng = s.o, s.rng
        y = s.g.y1(x, z) + K
        mag = kind == 'mag'                                                      # 广玉兰：叶子深、厚，借香樟的树形
        if mag:
            kind, sc = 'camphor', sc * .92
        c = {'palm': (1.0, 1.0, 1.0), 'plane': (1.0, .98, .82), 'camphor': (.92, 1.0, .86), 'osm': (.84, .95, .80), 'ginkgo': (1.0, 1.02, .72), 'cherry': (1.12, 1.0, 1.04), 'meta': (1.0, 1.0, .9), 'cedar': (.95, 1.0, 1.0)}[kind]
        if mag:
            c = (.86, .84, .60)
        v = rng.uniform(.86, 1.12)
        hy = sc * rng.uniform(.92, 1.12)
        o.put('t_' + kind, x, y, z, rng.uniform(0, 6.28), (sc * rng.uniform(.92, 1.06), hy, sc * rng.uniform(.92, 1.06)), tuple(q * v for q in c))
        s.trees.append((x, z, {'plane': 4.6, 'camphor': 3.9, 'osm': 1.6, 'ginkgo': 2.8, 'cherry': 2.9, 'meta': 2.0, 'cedar': 3.0, 'palm': 1.5}[kind] * sc))
        o.post.append((x, y - .3, z, .20 * sc if kind != 'osm' else .14, 2.6))
        # 撞得断的：桂花这种矮的丛生小树，和还没长大的银杏、香樟、樱花。游戏里不放固定碰撞，交给 knock.gd
        if hy < {'osm': 9, 'ginkgo': .88, 'camphor': .76, 'cherry': .9, 'meta': .78}.get(kind, 0):
            o.brk.append((x, z))
            o.soft.add(o.post[-1])
        if pit:
            o.put('pit', x, y + .012, z, 0, 1)

    def along(s, k, lat, step, s0=0, s1=None):
        ln = R[k]['line']
        s1 = G.cum(ln)[-1] if s1 is None else s1
        v = s0 + step / 2
        while v < s1:
            f = s.local(k, v, lat)
            x, z = f(0, 0)
            _, (tx, tz) = G.at(ln, v)
            yield v, x, z, (tx, tz)
            v += step

    def inplay(s, x, z, m=0):
        return bool(L.inplay(x, z, m))

    def plant(s):
        o, g, rng = s.o, s.g, s.rng
        import west_26
        for q in west_26.ENTR:                                                   # 楼门口、门前的路上不种树
            s.take(*q)
        # 路灯先占位
        for k, step in (('HN', 32), ('HS', 32), ('FX', 30), ('JW', 32), ('JE', 32), ('ZW', 32), ('ZE', 32), ('TH', 30), ('TE', 30)):
            w = R[k]['w'] / 2
            sides = (1, -1) if k in ('FX', 'TH', 'TE') else (1,)
            for sd in sides:
                for v, x, z, t in s.along(k, sd * (w + .75), step):
                    if s.inplay(x, z, 60) and s.free(x, z, .6):
                        o.put('lamp', x, g.y1(x, z) + K, z, yaw_of((t[1] * sd, -t[0] * sd)), 1)
                        o.pole(x, g.y1(x, z), z, .12, 6)
                        s.take(x, z, .8)
                        if k in ('HN', 'HS'):
                            o.put('flag', x, g.y1(x, z) + K + 3.9, z, yaw_of((t[1] * sd, -t[0] * sd)), 1)
        for k, step in (('CY', 27), ('KX', 24), ('NG', 24), ('NH', 24), ('EL', 26), ('RW', 26), ('DS', 22), ('DW', 22), *((k_, 27) for k_ in L.EAST)):
            w = R[k]['w'] / 2
            sd = 1
            for v, x, z, t in s.along(k, w + .7, step):
                sd = -sd
                x, z = s.local(k, v, sd * (w + .7))(0, 0)
                if s.free(x, z, .5):
                    key = 'lampw' if k in ('RW', 'KX', 'EL', 'NG', 'NH') else 'lampb' if k in ('DS', 'DW') else 'lamp' if k == 'CY' else L.E.STY.get(k, {}).get('lamp', 'lampl')
                    o.put(key, x, g.y1(x, z) + K, z, yaw_of((t[1] * sd, -t[0] * sd)), .82 if key == 'lamp' else 1)
                    o.pole(x, g.y1(x, z), z, .10, 5)
                    s.take(x, z, .7)
        # 行道树
        rows = [('ZW', 1, 1.5, 7.5, 'camphor', 1.0), ('ZE', 1, 1.5, 7.5, 'plane', 1.0), ('TH', 1, 1.4, 7.5, 'camphor', .95), ('TH', -1, 1.4, 7.5, 'camphor', .95), ('TE', 1, 1.4, 7.5, 'plane', .95), ('TE', -1, 1.4, 7.5, 'plane', .95),
                ('HN', 1, 1.5, 7.5, 'plane', 1.05), ('HS', 1, 1.5, 7.5, 'plane', 1.05), ('FX', 1, 1.4, 6.8, 'plane', 1.1), ('FX', -1, 1.4, 7.5, 'plane', 1.0),
                ('JW', 1, 1.4, 8, 'camphor', 1.0), ('JE', 1, 1.4, 8, 'camphor', 1.0), ('CY', 1, 1.0, 7.0, 'camphor', .92), ('CY', -1, 1.0, 7.6, 'camphor', .95),
                ('NG', 1, 2.7, 8, 'plane', .95), ('NG', -1, 2.7, 8, 'plane', .95), ('KX', -1, 3.1, 6, 'ginkgo', .8), ('KX', 1, 3.1, 6.5, 'ginkgo', .78),
                ('DS', 1, 1.3, 7.5, 'camphor', .8), ('DS', -1, 1.3, 7.5, 'camphor', .8), ('DW', -1, 1.3, 8.5, 'ginkgo', .9), ('EL', 1, 2.5, 7, 'ginkgo', .8), ('EL', -1, 2.5, 7, 'osm', .95), ('RW', 1, 2.5, 8.5, 'camphor', .85), ('RW', -1, 2.5, 9, 'camphor', .9), ('FN', 1, 1.4, 8, 'plane', 1), ('FN', -1, 1.4, 8, 'plane', 1)]
        for k, sd, off, step, kind, sc in rows + L.E.ROWS:
            w = R[k]['w'] / 2
            for v, x, z, t in s.along(k, sd * (w + off), step):
                if not s.inplay(x, z, 70):
                    continue
                if k == 'KX' and -50 < x < -14 and z > 40:
                    continue
                if s.free(x, z, .9, canopy=True) and rng.random() < .95:
                    s.tree(kind, x, z, sc * rng.uniform(.88, 1.08))
                    s.take(x, z, 1.4)
        # 分隔带：灌木、小树
        medin = G.Mask(G.grow(s.info['medH'], -1.2))
        for v in np.arange(6, G.cum(L.HAX)[-1], 5.5):
            (x, z), t = G.at(L.HAX, v)
            if medin([(x, z)])[0] and s.inplay(x, z, 90):
                s.tree('osm' if rng.random() < .55 else 'camphor', x, z, rng.uniform(.8, 1.0) if rng.random() < .5 else .9, False)
        # 单独安排的绿化
        import green
        green.build(s)
        # 草地上散种
        lawn = [(q, n) for q, n in ((q, q['k']) for q in L.LOTS) if q['g'] == 'grass']
        for q, n in lawn:
            P = G.pos(q['p'])
            xs, zs = [a[0] for a in P], [a[1] for a in P]
            dens = {'campus': 58, 'xq': 46, 'hs': 90, 'dq': 62, 'jsq': 75}.get(n, 70)
            for _ in range(int(abs(G.area(P)) / dens)):
                x, z = rng.uniform(min(xs), max(xs)), rng.uniform(min(zs), max(zs))
                if not s.inplay(x, z, 60) or not G.inside([P], [(x, z)])[0]:
                    continue
                if s.pads([(x, z)])[0] or green.lawn([(x, z)])[0] or green.cover.open_(x, z):
                    continue
                kind = rng.choices(('camphor', 'plane', 'ginkgo', 'osm'), (.42, .22, .12, .24) if n != 'xq' else (.4, .55, .03, .02))[0]
                rr = {'osm': 1.4, 'ginkgo': 2.4}.get(kind, 2.8)
                if s.free(x, z, rr, canopy=True):
                    s.tree(kind, x, z, rng.uniform(.75, 1.05), False)
                    s.take(x, z, rr)
                    if n in ('campus', 'dq', 'jsq') and rng.random() < .7:
                        green.under(s, x, z, rng.randrange(1, 4))
        # 小区里的树
        for q in L.LOTS:
            if q['g'] != 'yard':
                continue
            P = G.pos(q['p'])
            xs, zs = [a[0] for a in P], [a[1] for a in P]
            for _ in range(int(abs(G.area(P)) / {'ld': 70, 'jyt': 75, 'bsy': 85, 'nh': 80}.get(q['k'], 115))):
                x, z = rng.uniform(min(xs), max(xs)), rng.uniform(min(zs), max(zs))
                if G.inside([P], [(x, z)])[0] and s.inplay(x, z, 40) and s.free(x, z, 2.2, canopy=True):
                    s.tree(rng.choice(('camphor', 'osm', 'camphor')), x, z, rng.uniform(.7, .95))
                    s.take(x, z, 2.4)

    # ---------- 围栏 ----------
    def panel(s, kind, a, b, col=True, force=False, cross=True):
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if kind != 'blue' and not force and s.wlt.query(m)[0] < math.dist(a, b) / 2 + .9:
            for p, q in s.wl:
                if abs(p[0] - m[0]) + abs(p[1] - m[1]) > 24:
                    continue
                u, v = (q[0] - p[0], q[1] - p[1]), (b[0] - a[0], b[1] - a[1])
                den = u[0] * v[1] - u[1] * v[0]
                if abs(den) < .5 * math.hypot(*u) * math.hypot(*v):
                    continue
                w = (a[0] - p[0], a[1] - p[1])
                t1 = (w[0] * v[1] - w[1] * v[0]) / den
                t2 = (w[0] * u[1] - w[1] * u[0]) / den
                if -.12 < t1 < 1.12 and -.3 < t2 < 1.3:
                    return
        # 斑马线两头不能有围栏
        for c in s.cross if cross else ():
            dx, dz = c['b'][0] - c['a'][0], c['b'][1] - c['a'][1]
            L_ = math.hypot(dx, dz)
            u = ((m[0] - c['a'][0]) * dx + (m[1] - c['a'][1]) * dz) / L_
            v = abs((m[0] - c['a'][0]) * dz - (m[1] - c['a'][1]) * dx) / L_
            if -4 < u < L_ + 4 and v < math.dist(a, b) / 2 + 1.5:
                return
        o, g = s.o, s.g
        d = math.dist(a, b)
        ya, yb = g.y1(*a) + K, g.y1(*b) + K
        yaw = math.atan2(-(b[1] - a[1]), b[0] - a[0])
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        y = (ya + yb) / 2
        if kind == 'wall':
            y0 = min(ya, yb)
            y1 = max(ya, yb) + 2.3
            o.s.box('facade', (m[0], (y0 + y1) / 2 - .3, m[1]), (d + .02, y1 - y0 + .6, .24), -yaw, UV2=(PLASTER, 0), C=(.84, .79, .68), U0=(BLANK, 3, 3, .3))
            o.s.box('flat', (m[0], y1 + .05, m[1]), (d + .06, .14, .36), -yaw, C=(.58, .56, .53, .9))
            h = y1 - y0
        elif kind in ('stone', 'brick'):
            # 太湖路：毛面黄砂石矮墙加黑铁栏（街景 2022-09-20）；肥西路：砖矮墙、白方柱、黑铁栏（街景 2022-09-21）
            y0, y1 = min(ya, yb), max(ya, yb) + (1.15 if kind == 'stone' else .75)
            lay, col_ = (GRANITE, (.72, .58, .42)) if kind == 'stone' else (BRICK, (.55, .27, .20))
            o.s.box('facade', (m[0], (y0 + y1) / 2 - .3, m[1]), (d + .02, y1 - y0 + .6, .36), -yaw, UV2=(lay, 0), C=col_, U0=(BLANK, 3, 3, .3))
            o.s.box('flat', (m[0], y1 + .04, m[1]), (d + .04, .10, .44), -yaw, C=(.50, .44, .36, .9) if kind == 'stone' else (.62, .61, .58, .8))
            o.put('iron', m[0], y1 + .05, m[1], yaw, (d, .68, 1))
            if kind == 'brick':
                o.s.box('flat', (a[0], y0 + 1.15, a[1]), (.42, 2.6, .42), -yaw, C=(.72, .72, .70, .7))
            h = y1 - y0 + 1.4
        else:
            o.put(kind, m[0], y, m[1], yaw, (d, 1, 1), slope=(yb - ya) / max(d, .01))
            h = {'iron': 2.0, 'ironcy': 2.0, 'rail': 1.1, 'net': 4.0, 'hedge': 1.0, 'blue': 1.0}.get(kind, 1.1)
        s.pan.append(m)
        s.pans.append((kind, a, b))
        if col and s.inplay(m[0], m[1], 12):
            o.solid((m[0], y + h / 2 - .2, m[1]), (d, h + .4, .22 if kind != 'hedge' else .8), -yaw, soft=kind in ('hedge', 'blue'))

    def run(s, kind, line, step, gates=(), col=True, skip=None):
        q = G.resample(line, step) if len(line) > 1 else []
        for a, b in zip(q, q[1:]):
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            if any(math.dist(m, (x, z)) < r for x, z, r in gates):
                continue
            if skip and skip(m):
                continue
            if not s.inplay(m[0], m[1], 40):
                continue
            s.panel(kind, a, b, col)

    def style(s, k, m):
        """校园外围每一段墙什么样，照街景"""
        x, z = m
        if k == 'dq':
            return 'stone' if z > 560 else 'iron'                  # 太湖路一线 2022-09-20；黄山路一线 2022-09-26
        if k == 'xq':
            return 'iron'                                      # 西校区没找到围墙近照，照另外两个校区沿街的铁栏，推断
        if x < -200 and 34 < z < 135:
            return 'brick'
        if z > 180:
            return 'ironcy'
        return 'iron' if z < -200 and x > 40 else 'wall'            # 和单位院子相邻的是实墙

    def close_ring(s, foot):
        """校园外围要闭合：沿真实边界走一圈，没有墙、没有楼、也不是校门和路的地方补上；
        再沿能走到的范围边上走一圈，凡是空气墙旁边都立一道看得见的铁栏"""
        roads = G.Mask(G.grow([G.pos(q) for r in R.values() for q in G.strip(r['line'], r['w'])], .5) + G.grow(s.info['hole'], .5))
        gat = [q for l in L.LOTS for q in l['gates']]
        s.gaps = []

        def go(k, ring, step, pick, near):
            old = np.array(s.pan) if s.pan else np.zeros((1, 2)) + 1e9
            q = G.resample(ring + ring[:1], step)
            for a, b in zip(q, q[1:]):
                m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                if math.dist(a, b) < .5 or not s.inplay(*m, 1.5 if k == 'edge' else 25):
                    continue
                if ((old - m) ** 2).sum(1).min() < near ** 2 or foot([a, m, b]).any() or roads([a, m, b]).any() or any(math.dist(m, g[:2]) < g[2] for g in gat):
                    continue
                if k != 'edge' and any(-2 < ((m[0] - a_[0]) * (b_[0] - a_[0]) + (m[1] - a_[1]) * (b_[1] - a_[1])) / math.dist(a_, b_) < math.dist(a_, b_) + 2
                                       and -2 < (m[0] - a_[0]) * n_[0] + (m[1] - a_[1]) * n_[1] < 26 for a_, b_, n_ in SHOPSEG):
                    continue
                n = len(s.pan)
                s.panel(pick(m), a, b)
                if len(s.pan) > n:
                    s.gaps.append((k, round(m[0], 1), round(m[1], 1)))

        fpm = G.Mask(G.grow([b['fp'] for b in L.BLD if 'fp' in b] + [G.pos(h['p']) for h in L.HERO.values()], .15))

        def seal(k, ring):
            """上面按 3 米一段立墙，楼角、门卫房、两道错开的墙之间会剩窄缝。这里半米一格再走一遍：
            旁边 4.5 米内有墙、脚下是楼、是门、是路的都算封住，剩下的补上，两头接到最近的墙"""
            q = [tuple(v) for v in G.resample(ring + ring[:1], .5)][:-1]
            seg = np.array([(*a, *b) for kd, a, b in s.pans if kd not in ('blue', 'hedge', 'net', 'rail')], float).reshape(-1, 4)
            P = np.array(q)
            ab = seg[:, 2:] - seg[:, :2]
            L2 = np.maximum((ab ** 2).sum(1), 1e-9)
            near = np.zeros((len(P), 2))
            dist = np.zeros(len(P))
            for i, p in enumerate(P):
                t = np.clip(((p - seg[:, :2]) * ab).sum(1) / L2, 0, 1)
                c = seg[:, :2] + ab * t[:, None]
                d = np.hypot(*(c - p).T)
                j = int(d.argmin())
                near[i], dist[i] = c[j], d[j]
            tn = np.roll(P, -1, 0) - np.roll(P, 1, 0)
            tn /= np.maximum(np.hypot(*tn.T), 1e-6)[:, None]
            along = np.abs(((near - P) * tn).sum(1))
            ok = ((dist < 4.5) & (along < .45)) | fpm(P) | roads(P)
            for i, p in enumerate(P):
                ok[i] |= not s.inplay(*p, 1.5) or any(math.dist(p, g_[:2]) < g_[2] for g_ in gat)
                ok[i] |= any(-2 < ((p[0] - a_[0]) * (b_[0] - a_[0]) + (p[1] - a_[1]) * (b_[1] - a_[1])) / math.dist(a_, b_) < math.dist(a_, b_) + 2
                             and -2 < (p[0] - a_[0]) * n_[0] + (p[1] - a_[1]) * n_[1] < 26 for a_, b_, n_ in SHOPSEG)
            if ok.all():
                return
            n = len(P)
            st = int(np.flatnonzero(ok)[0]) if ok.any() else 0
            i = 0
            while i < n:
                if ok[(st + i) % n]:
                    i += 1
                    continue
                j = i
                while j < n and not ok[(st + j) % n]:
                    j += 1
                idx = [(st + v) % n for v in range(i - 1, j + 1)]
                ln = [q[v] for v in idx]
                for end, v in ((0, idx[0]), (-1, idx[-1])):              # 两头接到旁边那道错开的墙上
                    if .25 < dist[v] < 4.5:
                        ln = [tuple(near[v])] + ln if end == 0 else ln + [tuple(near[v])]
                for a, b in zip(G.resample(ln, 2.5), G.resample(ln, 2.5)[1:]):
                    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                    if math.dist(a, b) > .15 and not roads([a, m, b]).any():
                        s.panel(s.style(k, m), tuple(a), tuple(b), force=True)
                        s.gaps.append((k + '细缝', round(m[0], 1), round(m[1], 1)))
                i = j
        pubr = [q for k, r in R.items() if r['kind'] == 'pub' or k in ('thn', 'sss') for q in G.strip(r['line'], r['w'] + 2 * max(r['wl'], r['wr']) + .6)]
        for k, p in (('campus', L.CAMPUS), ('dq', L.osm(262614785)), ('xq', L.WW.WS.CAMPUS)):
            for ring in [q for q in G.grow(G.sub([G.pos(p)], G.union([G.pos(q) for q in pubr] + s.info['walkpub'])), -.5) if G.area(q) > 400]:      # OSM 的地块边常画在路中线上，先让出公共道路
                go(k, ring, 3.0, lambda m, k=k: s.style(k, m), 4.0)
                seal(k, ring)
        for ring in G.grow(G.union([G.rect(*q) for q in L.PLAYS]), -.9):
            go('edge', ring, 3.0, lambda m: 'iron', 2.4)
        print('围墙补齐', {k: sum(q[0] == k for q in s.gaps) for k in ('campus', 'dq', 'edge', 'campus细缝', 'dq细缝')}, flush=True)

    def fences(s):
        o = s.o
        wp = G.grow(G.union(s.info['walkpub'] + s.info['road']), .35)
        foot = G.Mask(G.grow([b['fp'] for b in L.BLD if 'fp' in b] + [G.pos(h['p']) for h in L.HERO.values()], .4))
        allg = [q for l in L.LOTS for q in l['gates']]
        croad = G.Mask(G.grow([q for k in ('KX', 'NG', 'WZ', 'E2') for q in s.info['strips'][k]] + s.info['hole'], 1.2))
        wpin = G.Mask(G.grow(wp, 1.0))
        inner_ = G.Mask(G.grow([G.pos(L.CAMPUS)], -13))          # 校园里面的路边不立围栏
        inner_w = G.Mask(G.grow([G.pos(L.WW.WS.CAMPUS)], -5))
        inner_e = G.Mask(G.grow([G.pos(L.osm(262614785))], -5))    # 东校区只有外围有围栏
        done = []
        for l in L.LOTS:
            if not l['f'] or l['k'] == 'xq':                      # 西校区外围由 close_ring 沿校界立
                continue
            P = G.sub([G.pos(l['p'])], wp)
            for p in P:
                if G.area(p) < 200:
                    continue
                n = len(p)
                for i in range(n):
                    a, b = p[i], p[(i + 1) % n]
                    if math.dist(a, b) < .4:
                        continue

                    def skip(m):
                        if foot([m])[0] or croad([m])[0] or (l['k'] == 'campus' and inner_([m])[0]) or (l['k'] == 'dq' and inner_e([m])[0]) or (l['k'] == 'xq' and inner_w([m])[0]):
                            return True
                        if l['k'] == 'campus' and m[1] > 183 and -125 < m[0] < 9 and m[1] < 187.8 + (m[0] + 113.1) * .0769:
                            return True                  # 槽郢路只有沿街一道围栏，里面那道是地块缝里多出来的
                        # 店面正前方不砌墙
                        for a_, b_, n_ in SHOPSEG:
                            dx, dz = m[0] - a_[0], m[1] - a_[1]
                            ln = math.dist(a_, b_)
                            u = (dx * (b_[0] - a_[0]) + dz * (b_[1] - a_[1])) / ln
                            if -2.0 < u < ln + 2.0 and -.5 < dx * n_[0] + dz * n_[1] < 26:
                                return True
                        # 相邻地块共用一道墙
                        return any((m[0] - x) ** 2 + (m[1] - z) ** 2 < 2.2 for x, z in done)
                    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                    pubside = wpin([m])[0]
                    kind = 'iron' if pubside and l['f'] == 'iron' else 'wall'
                    if l['k'] in ('xq', 'dq') and not pubside:
                        continue
                    st = 3.0 if kind == 'iron' else 4.0
                    q = G.resample([a, b], st)
                    ky = kind == 'iron' and l['k'] == 'campus' and 185 < m[1] and -125 < m[0] < 76
                    s.run('ironcy' if ky else s.style(l['k'], m) if kind == 'iron' and l['k'] in ('campus', 'dq') else kind, [a, b], st, allg, skip=skip)
                    if len(q) > 1:
                        s._d = [((c[0] + d[0]) / 2, (c[1] + d[1]) / 2) for c, d in zip(q, q[1:])]
                        done += s._d if kind == 'wall' else []
        s.close_ring(foot)
        # 肥西路中间护栏、黄山路分隔带护栏
        tot = G.cum(R['FX']['line'])[-1]
        c = 0
        for a, b, j in s.ints['FX'] + [[tot, tot, -1]]:
            e = a - (10 if j >= 0 else 0)
            if e - c > 6:
                ln = [G.at(R['FX']['line'], v)[0] for v in np.arange(c, e, 3.0)]
                s.run('blue', ln, 3.0, skip=lambda m_: math.dist(m_, (-351.8, 132.3)) < 15)      # 绕行牌前面留口子，车在这里掉头
            c = b + 10
        for m in s.info['medJ'] + s.info['medZ']:
            q = G.grow([m], -.5)
            for p in q:
                s.run('blue', p + p[:1], 3.0, skip=lambda m_: s.g.y1(*m_) > 90)
        # 槽郢路东半段：以前只有西半段砌了墙，从体育馆南口到东头是空的（KeiTat 2026-12-24 指出）
        e = [q for q in G.shift(R['CY']['line'], -(R['CY']['w'] / 2 + R['CY']['wl'] + .3)) if 6 < q[0] < 76]
        s.run('ironcy', e, 4.0, allg)
        # walls.py 查出来的几处两三米的缺口：错开的两道墙、楼角和墙之间，逐处接上
        for k, a, b in (('campus', (-117.4, 59.1), (-113.0, 61.9)), ('campus', (70.8, 204.2), (75.3, 203.4)), ('dq', (213.0, 652.2), (216.4, 652.4)), ('dq', (206.4, 594.2), (208.8, 595.4)), ('dq', (588.6, 698.2), (591.4, 698.8)),
                        ('dq', (901.2, -270.4), (901.3, -267.0)), ('dq', (413.9, -43.0), (413.1, -39.6)), ('dq', (918.7, 284.0), (918.7, 287.2)), ('dq', (901.7, 334.2), (902.2, 337.2)), ('campus', (247.3, 55.3), (249.4, 56.9)),
                        ('dq', (898.8, 300.6), (901.2, 301.6)), ('dq', (899.3, -259.8), (901.4, -259.6)), ('dq', (503.6, -192.7), (502.6, -190.5)), ('dq', (350.1, 63.2), (350.9, 60.9)), ('dq', (815.6, 460.8), (817.7, 462.2))):
            s.panel(s.style(k, a), a, b, force=True, cross=False)
        import m20
        m20.nets(s)
        # 球场围网
        for p, gs in ((G.rect(-99.4, 46.6, -50.6, 74.4), [(-50.6, 60, 2.2)]), (G.rect(-99.4, 75.6, -62.1, 101.4), [(-62.1, 90, 2)])):
            s.run('net', p + p[:1], 3.0, gs)

    # ---------- 停着的车和小物件 ----------
    def site(s):
        """拆平后盖着绿网的工地：蓝白围挡、网下的土堆、板房。只看得见外面，不能进"""
        o, g, rng = s.o, s.g, s.rng
        for q in L.SITES:
            s.site1(*q)

    def site1(s, poly, cols, huts):
        o, g, rng = s.o, s.g, s.rng
        P = G.pos(poly)
        x0, x1 = min(q[0] for q in P), max(q[0] for q in P)
        z0, z1 = min(q[1] for q in P), max(q[1] for q in P)
        sm = min(1.0, min(x1 - x0, z1 - z0) / 50)                     # 小块地的土堆也小
        heaps = [(rng.uniform(x0 + 12 * sm, x1 - 12 * sm), rng.uniform(z0 + 12 * sm, z1 - 12 * sm), rng.uniform(5, 9), rng.uniform(1.0, 2.6) * sm * sm) for _ in range(9 if sm == 1 else 4)]
        Y = lambda x, z: g.y1(x, z) + K + .05 + sum(h * max(0.0, 1 - math.hypot(x - a, z - b) / r) ** 1.4 for a, b, r, h in heaps) + .06 * math.sin(x * 1.7) * math.sin(z * 1.3)
        d = 2.0
        for i in range(int((x1 - x0) / d)):
            for j in range(int((z1 - z0) / d)):
                a, b = x0 + i * d, z0 + j * d
                if not G.inside([P], [(a + d / 2, b + d / 2)])[0]:
                    continue
                Q = [(a, Y(a, b), b), (a + d, Y(a + d, b), b), (a + d, Y(a + d, b + d), b + d), (a, Y(a, b + d), b + d)]
                e1, e2 = np.subtract(Q[2], Q[0]), np.subtract(Q[1], Q[3])
                n = np.cross(e1, e2)
                n = n / np.linalg.norm(n) * (1 if n[1] > 0 else -1)
                u = (1.5 + math.sin(a * .11 + b * .05 + math.sin(b * .4) * .5) + .5 * math.sin(b * .17 - a * .07)) / 3 * (len(cols) - 1) + rng.uniform(-.25, .25)      # 网和露土成片相间，交界处渐变
                u = min(max(u, 0), len(cols) - 1)
                k = min(int(u), max(len(cols) - 2, 0))
                c = [p + (q - p) * (u - k) for p, q in zip(cols[k], cols[min(k + 1, len(cols) - 1)])]
                f = .97 + .06 * rng.random() - .10 * (j % 3 == 0)
                o.s.quad('flat', *Q, n=tuple(n), C=(c[0] * f, c[1] * f, c[2] * f, .95))
        for (ax, az), (bx, bz) in zip(P, P[1:] + P[:1]):
            Ln = math.dist((ax, az), (bx, bz))
            m = int(round(Ln / 3.0))
            t = ((bx - ax) / Ln, (bz - az) / Ln)
            for i in range(m):
                u = (i + .5) * Ln / m
                x, z = ax + t[0] * u, az + t[1] * u
                y = g.y1(x, z) + K
                yw = -math.atan2(t[1], t[0])
                o.s.box('flat', (x, y + 1.2, z), (Ln / m - .06, 2.3, .05), -yw, C=(.16, .36, .62, .45) if i % 4 else (.84, .85, .86, .45))
                o.s.box('flat', (x, y + .15, z), (Ln / m, .34, .16), -yw, C=(.62, .61, .58, .9))
            y = min(g.y1(ax, az), g.y1(bx, bz))
            o._wall((ax, az), (bx, bz), y - .3, y + 5.0)
        for i in range(3 if huts else 0):
            x, z = x1 - 6 - i * 6.2, z1 - 5
            y = g.y1(x, z) + K
            for f_ in range(2):
                o.solid((x, y + 1.4 + f_ * 2.8, z), (6.0, 2.7, 3.0))
                o.s.box('flat', (x, y + 1.4 + f_ * 2.8, z), (6.0, 2.7, 3.0), 0, C=(.86, .87, .88, .5))
                o.s.box('flat', (x, y + .12 + f_ * 2.8, z), (6.06, .24, 3.06), 0, C=(.12, .30, .58, .5))
                for s_ in (-1.5, 1.5):
                    o.s.box('flat', (x + s_, y + 1.6 + f_ * 2.8, z + 1.51), (1.1, .9, .04), 0, C=(.12, .16, .20, .1))
            o.s.box('flat', (x, y + 5.75, z), (6.4, .16, 3.5), 0, bottom=True, C=(.14, .34, .62, .5))
        s.take((x0 + x1) / 2, (z0 + z1) / 2, min(x1 - x0, z1 - z0) * .4)

    def clutter(s):
        o, g, rng = s.o, s.g, s.rng
        cars = [(.86, .86, .85), (.08, .08, .09), (.45, .46, .48), (.75, .76, .78), (.40, .06, .06), (.10, .16, .30), (.30, .24, .18), (.86, .86, .85), (.05, .06, .07)]

        rd = G.Mask(G.grow([q for r in R.values() if min(p[0] for p in r['line']) < -330 for q in G.strip(r['line'], r['w'])], .2))

        sw = G.Mask(G.strip(R['sss']['line'], R['sss']['w'] + 2 * 4.3))

        def car(x, z, yaw, dy=0.0):
            y = g.y1(x, z) + dy
            f = (math.sin(yaw), math.cos(yaw))
            if abs(f[1]) < .5 and sw([(x, z)])[0]:                        # 宿松路（南北向）人行道上不许横着停车；随机数照样用掉，别处不变
                rng.randrange(3), rng.choice(cars)
                return
            if x < -330 and rd([(x + f[0] * a + f[1] * b, z + f[1] * a - f[0] * b) for a in (-2.25, 0, 2.25) for b in (-.9, .9)]).any():
                return                                                    # 西校区停车场中间有路穿过：车身压着车道的不停
            sl = g.y1(x + f[0] * 1.3, z + f[1] * 1.3) - g.y1(x - f[0] * 1.3, z - f[1] * 1.3)
            o.put('pcar%d' % rng.randrange(3), x, y, z, yaw, 1, rng.choice(cars), slope=sl / 2.6)
            o.solid((x, y + .75, z), (1.8, 1.4, 4.5), -yaw)
            s.take(x, z, 2.3)
        s.car = car
        for q, w in getattr(s, 'lotcars', ()):
            car(*q, w, K)
        # 槽郢路路边车位
        iv = s.ints['CY']
        tot = G.cum(R['CY']['line'])[-1]
        v = 12.0
        gates = [q for l in L.LOTS for q in l['gates']]
        while v < tot - 14:
            f = s.local('CY', v, 3.5)
            x, z = f(0, 0)
            bad = any(a - 8 < v < b + 8 for a, b, j in iv) or any(math.dist((x, z), q[:2]) < q[2] + 5 for q in gates) or s.inkeep([(x, z)])[0]
            if not bad and rng.random() < .62:
                _, t = G.at(R['CY']['line'], v)
                car(x, z, math.atan2(-t[0], -t[1]))
            v += 5.6
        # 立基停车场
        for r_ in range(3):
            for i in range(11):
                a = math.radians(5)
                x, z = 168 + i * 2.75 * math.cos(a) + r_ * -.6, 140 + r_ * 11 + i * 2.75 * math.sin(a)
                if rng.random() < .7 and s.free(x, z, 1.2):
                    car(x, z, a * -1 + (math.pi if rng.random() < .3 else 0), K)
        # 临街空地上的车
        rows = [('HS', 10.6 + 2.5, 1), ('HN', 11.0 + 2.6, 1)]
        for k, lat, sd in rows:
            w = R[k]['w'] / 2
            for v, x, z, t in s.along(k, w + lat, 2.7):
                if rng.random() < .38 and s.inplay(x, z, 20) and s.fore((x, z)) and s.free(x, z, 1.0) and s.free(x - t[1] * 2.2, z + t[0] * 2.2, .5):
                    car(x, z, math.atan2(-t[1], t[0]) + (math.pi if rng.random() < .3 else 0), K)
        # 小区里
        for q in L.LOTS:
            if q['g'] != 'yard':
                continue
            P = G.pos(q['p'])
            xs, zs = [a[0] for a in P], [a[1] for a in P]
            for _ in range(int(abs(G.area(P)) / 330)):
                x, z = rng.uniform(min(xs), max(xs)), rng.uniform(min(zs), max(zs))
                if G.inside([P], [(x, z)])[0] and s.inplay(x, z, 10) and s.free(x, z, 2.6):
                    car(x, z, rng.choice((0, math.pi / 2)) + rng.uniform(-.05, .05), K)
        # 电动车：人行道外侧和店门口成排停
        sc = [(.85, .72, .10), (.10, .50, .52), (.86, .86, .84), (.12, .12, .13), (.62, .10, .10), (.20, .32, .55), (.80, .55, .60)]
        for k, lat, step, pr in (('HS', 6.2, 14, .62), ('HN', 6.6, 16, .55), ('FX', 4.6, 12, .5), ('CY', 2.3, 15, .38), ('JW', 4.9, 18, .4), ('JE', 4.9, 22, .3), ('FX', -4.2, 17, .3)):
            w = R[k]['w'] / 2
            for v, x, z, t in s.along(k, math.copysign(w + abs(lat), lat), step):
                if rng.random() > pr or not s.inplay(x, z, 10):
                    continue
                if s.wlt.query((x, z))[0] < 1.7:
                    continue          # 别把人行道堵死
                n = rng.randrange(4, 11)
                bike = rng.random() < .28
                col = rng.choice(((.10, .45, .75), (.90, .75, .08), (.10, .60, .55)))
                for i in range(n):
                    u = (i - n / 2) * (.62 if bike else .72)
                    p = (x + t[0] * u, z + t[1] * u)
                    if s.free(p[0], p[1], .22) and s.free(p[0] - t[1] * .6, p[1] + t[0] * .6, .05):
                        yaw = yaw_of((t[1], -t[0])) + rng.uniform(-.13, .13)
                        o.put('bike' if bike else 'scooter', p[0], g.y1(*p) + K, p[1], yaw, 1, col if bike else rng.choice(sc))
                s.take(x, z, n * .3)
        # 校内自行车棚
        for x, z, n, yaw in ((-14, 13.5, 14, 0), (20, 13.5, 16, 0), (82, 17.5, 14, 0), (108, 17.5, 14, 0), (-90, 17.5, 12, 0), (-62, 17.5, 12, 0), (100, -86, 10, 0), (90, -48.5, 14, math.pi), (-2, -48.6, 12, math.pi), (-22, 83, 12, 1.57), (108, 55, 10, math.pi)):
            for i in range(n):
                u = (i - n / 2) * .62
                p = (x + math.cos(yaw) * u, z - math.sin(yaw) * u)
                if rng.random() < .85 and not s.road_near([p])[0]:
                    e = rng.random() < .5
                    o.put('scooter' if e else 'bike', p[0], g.y1(*p) + K, p[1], yaw + rng.uniform(-.12, .12), 1, rng.choice(sc) if e else rng.choice(((.1, .45, .75), (.2, .2, .22), (.5, .1, .1), (.9, .75, .1))))
            s.take(x, z, n * .3)
        for k, sd, a, b, pr in L.E.PBAY:                                        # 路缘停车
            v, e = sorted((s.arc(k, a), s.arc(k, b)))
            w = R[k]['w'] / 2
            while v + 5.6 <= e:
                x, z = s.local(k, v + 2.8, sd * (w - 1.15))(0, 0)
                _, t = G.at(R[k]['line'], v + 2.8)
                if rng.random() < pr and not s.inkeep([(x, z)])[0] and all(math.dist((x, z), q[:2]) > q[2] + 5 for q in gates):
                    car(x, z, math.atan2(t[0], t[1]) + (math.pi if sd < 0 else 0))
                v += 5.6
        for k, sd, a, b, lat, pr in L.E.BIKES:                                  # 路边成排的车
            v, e = sorted((s.arc(k, a), s.arc(k, b)))
            w = R[k]['w'] / 2
            while v < e:
                x, z = s.local(k, v, sd * (w + lat))(0, 0)
                _, t = G.at(R[k]['line'], v)
                if rng.random() < pr and s.inplay(x, z, 4) and not s.inkeep([(x, z)])[0] and (s.onroad([(x, z)])[0] if lat < 0 else s.free(x, z, .3)):
                    u = rng.random() < .45
                    o.put('scooter' if u else 'bike', x, g.y1(x, z) + (.012 if lat < 0 else K), z, yaw_of((t[1] * sd, -t[0] * sd)) + rng.uniform(-.1, .1) + (.35 if lat < 0 else 0), 1, rng.choice(sc) if u else rng.choice(((.10, .45, .75), (.90, .75, .08), (.90, .75, .08), (.10, .60, .55))))
                v += .68
        for k, sd, c, lat in L.E.YBAR:                                          # “车辆请勿停放此处”
            v = s.arc(k, c)
            x, z = s.local(k, v, sd * (R[k]['w'] / 2 + lat))(0, 0)
            _, t = G.at(R[k]['line'], v)
            if s.free(x, z, .7):
                o.put('ybar', x, g.y1(x, z) + K, z, yaw_of((t[1] * sd, -t[0] * sd)) + rng.uniform(-.08, .08), 1)
                s.take(x, z, .9)
        # 垃圾桶、配电箱、长椅、井盖、落叶
        for k, sd in (('HN', 1), ('HS', 1), ('FX', 1), ('FX', -1), ('JW', 1), ('JE', 1), ('ZW', 1), ('ZE', 1), ('TH', 1), ('TH', -1), ('CY', -1), ('KX', 1), ('NG', 1), ('EL', -1), ('RW', -1), ('DS', 1), ('DW', 1), *((k_, 1) for k_ in L.EAST)):
            w = R[k]['w'] / 2
            wk = R[k]['wr' if sd > 0 else 'wl']
            for v, x, z, t in s.along(k, sd * (w + (1.0 if wk > 2.5 or wk <= 0 else .42) + R[k].get('gl' if sd < 0 else 'gr', 0)), 46, rng.uniform(0, 20)):      # 窄人行道上靠路缘放，不挡在正中间
                if s.inplay(x, z, 10) and s.free(x, z, .5):
                    o.put('bin', x, g.y1(x, z) + K, z, yaw_of((t[1] * sd, -t[0] * sd)), 1)
                    s.take(x, z, .6)
            for v, x, z, t in s.along(k, sd * (w + 1.2), 88, rng.uniform(10, 60)):
                if s.inplay(x, z, 10) and s.free(x, z, .8) and k not in ('NG', 'EL', 'DS', 'DW') + L.EAST and s.wlt.query((x, z))[0] > 1.1:
                    key = rng.choice(('ubox1', 'ubox2', 'pbox'))
                    o.put(key, x, g.y1(x, z) + K, z, yaw_of((t[1] * sd, -t[0] * sd)) + math.pi, 1)
                    o.solid((x, g.y1(x, z) + .6, z), (1.0, 1.3, .6), math.atan2(t[1], t[0]))
                    s.take(x, z, 1)
            for v, x, z, t in s.along(k, sd * rng.uniform(1, w - 1.5), 37, rng.uniform(0, 30)):
                if s.inplay(x, z):
                    o.put('manhole', x, g.y1(x, z) + .012, z, rng.uniform(0, 6), 1)
        # 能撞倒的小杆子：斑马线口的隔离桩、人行道上的标志杆、工地边的锥桶
        for q in s.cross:
            a, b = np.array(q['a']), np.array(q['b'])
            d = (b - a) / math.dist(a, b)
            for e, dd in ((a, d), (b, -d)):
                for u in (-3.0, -1.7, 1.7, 3.0):
                    p = e + dd * 1.12 + np.array([-dd[1], dd[0]]) * u
                    if s.inplay(*p, 4) and not s.onroad([p])[0] and all(math.dist(p, (t_[0], t_[1])) > .7 for t_ in s.trees):
                        o.put('bollard', p[0], g.y1(*p) + K, p[1], 0, 1)
                        s.take(p[0], p[1], .3)
        for k in ('HN', 'HS', 'FX', 'JW', 'JE', 'ZW', 'ZE', 'TH', 'CY', 'KX', 'NG', 'EL', 'RW', 'DS', 'DW'):
            w = R[k]['w'] / 2
            for sd in (1, -1):
                for v, x, z, t in s.along(k, sd * (w + .85), 58, rng.uniform(0, 40)):
                    if s.inplay(x, z, 4) and s.free(x, z, .5):
                        o.put(rng.choice(('signp', 'signr', 'signp')), x, g.y1(x, z) + K, z, yaw_of((-t[0] * sd, -t[1] * sd)), 1)
                        s.take(x, z, .5)
        a, b, c, d = L.SITE
        for i in range(24):
            for x, z in ((a - 1.6, b + 1 + i * 2.9), (a + 1 + i * 2.9, d + 1.6)):
                if z < d + 2 and x < c and s.free(x, z, .4):
                    o.put('cone', x, g.y1(x, z) + K, z, 0, 1)
                    s.take(x, z, .3)
        for x, z, yw in ((-46, 50, 1.57), (-46, 56, 1.57), (-46, 68, 1.57), (-20.5, 55, -1.57), (-20.5, 66, -1.57), (-34, 100, 0), (-30, 170, 0), (56, 110, -1.57), (56, 140, -1.57), (-26.5, -20, 1.57), (-26.5, -5, 1.57), (46, -20, -1.57), (46, 5, -1.57), (63, -60, 1.57), (63, -40, 1.57), (258, 26, 0), (246, 36, 1.57), (276, 60, 3.14)):
            if s.free(x, z, .4):
                o.put('benchk', x, g.y1(x, z) + K, z, yw, 1)
                o.solid((x, g.y1(x, z) + .4, z), (1.6, .8, .5), -yw, soft=True)
                s.take(x, z, .9)
        for x, z, r_ in s.trees:
            if r_ > 2 and rng.random() < .75:
                for _ in range(rng.randrange(1, 4)):
                    a, d = rng.uniform(0, 6.28), rng.uniform(.4, r_)
                    p = (x + math.cos(a) * d, z + math.sin(a) * d)
                    on = s.onroad([p])[0]
                    o.put('litter', p[0], g.y1(*p) + (.016 if on else K + .016), p[1], a, rng.uniform(1.0, 2.2))

    def fore(s, p):
        return s._fore([p])[0]

    # ---------- 行人路网 ----------
    def walklines(s):
        lines = []
        for k, r in R.items():
            if k in ('LH', 'WZ', 'GR', 'E2', 'E3', 'FN', 'NH'):
                continue
            for sd, wk in ((-1, r['wl']), (1, r['wr'])):
                if wk <= 0:
                    continue
                off = sd * (r['w'] / 2 + r.get('gl' if sd < 0 else 'gr', 0) + (wk * .62 if wk > 4 else wk * .55))
                lines.append([(x, z) for _, x, z, _ in s.along(k, off, 9.0)])
        for ln, w in L.PATHS:
            lines.append(G.resample(ln, 8.0))
        for k in WALKABLE:                                            # 步行广场：分左右两股
            for u in (-.24, .24):
                lines.append(G.resample(G.shift(R[k]['line'], R[k]['w'] * u), 7.0))
        lines += [G.resample(q, 9) for q in ([(-33, 45), (-33, 88), (-34, 102)], [(-34, 102), (-28, 135), (-32, 172)], [(-34, 102), (-104, 103)], [(-32, 172), (60, 172)], [(-34, 95), (62, 95)], [(-225, 42), (-225, 50)], [(-238.2, 40), (-238.2, 57)], [(-219.4, 40), (-219.4, 57), (-219.6, 60.6)], [(-219.4, 60.6), (-222.5, 67.8), (-227.6, 72.6)], [(-238.2, 57), (-238.2, 60.6), (-229, 60.6), (-219.4, 60.6)])]
        return lines

    def graph(s):
        """人行道两侧布点；路口用斑马线相连。边: (i, j, 类型) 类型 -1 普通 / >=0 路口*2+相位 / -2 无灯过街"""
        N, E = [], []

        box = {}

        def node(p):
            cx, cz = int(p[0] // 2.6), int(p[1] // 2.6)
            near = [i for a in (-1, 0, 1) for b in (-1, 0, 1) for i in box.get((cx + a, cz + b), ()) if math.dist(p, N[i]) < 2.6]
            if near:
                return min(near)
            N.append((float(p[0]), float(p[1])))
            box.setdefault((cx, cz), []).append(len(N) - 1)
            return len(N) - 1
        solid = G.grow([b['fp'] for b in L.BLD if 'fp' in b] + [G.pos(L.HERO[k]['p']) for k in ('hall', 'drum', 'pool')], .3)      # 食堂能走进去
        solid = G.Mask(solid)
        road = G.Mask(noplaza(G.grow(s.info['road'], -.4)) + G.grow(s.info['hole'], .8))

        def clear(a, b, rd=True):
            n = max(2, int(math.dist(a, b) / .8))
            q = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
            return not solid(q).any() and not (rd and road(q).any())
        ends = []
        for c in s.cross:
            i, j = node(c['a']), node(c['b'])
            E.append((i, j, c['j'] * 2 + c['ph'] if c['j'] >= 0 else -2))
            ends += [i, j]
        lines = s.walklines()
        for ln in lines:
            prev = None
            for p in ln:
                if not s.inplay(*p, m=-6) or solid([p])[0] or road([p])[0]:
                    prev = None
                    continue
                i = node(p)
                if prev is not None and prev != i and clear(N[prev], N[i]):
                    E.append((prev, i, -1))
                prev = i
        # 就近补连
        A = np.array(N)
        have = {(min(a, b), max(a, b)) for a, b, _ in E}
        for i in range(len(N)):
            d = np.hypot(*(A - A[i]).T)
            for j in np.argsort(d)[1:9]:
                j = int(j)
                e = (min(i, j), max(i, j))
                if d[j] < (15 if i in ends or j in ends else 7.5) and e not in have and clear(N[i], N[j]):
                    E.append((i, j, -1))
                    have.add(e)
        # 不连通的几块交给 walk.fix 搭桥
        s.nodes = N
        s.edges = sorted({(min(a, b), max(a, b), t) for a, b, t in E if a != b})
        return len(N), len(s.edges)

    # ---------- 车流 ----------
    def loops(s):
        def lane(k, d, off):
            q = G.shift(R[k]['line'], off)
            return q if d > 0 else q[::-1]

        def meet(a, b):
            """两条车道线最近的交会处"""
            A, B = np.array(G.resample(a, .5)), np.array(G.resample(b, .5))
            from scipy.spatial import cKDTree
            d, j = cKDTree(B).query(A)
            i = int(np.argmin(d + np.arange(len(A)) * 0))
            return i, int(j[i]), A, B
        defs = [
            [('HS', 1, 5.1), ('JW', 1, 4.8), ('CY', -1, -2.6), ('FX', -1, -4.6)],
            [('HS', 1, 1.7), ('JW', 1, 1.6), ('CY', -1, -2.6), ('FX', -1, -1.5)],
            [('HN', 1, -1.7), ('FX', 1, 1.5), ('CY', 1, 0.7), ('E3', 1, 0.7), ('JE', 1, -1.6)],
            [('HN', 1, 1.7), ('FX', 1, 4.6), ('CY', 1, 0.7), ('E3', 1, 0.7), ('JE', 1, 1.6)],
        ]
        s.lanes = []
        for df in defs:
            n = len(df)
            ln = [lane(*q) for q in df]
            cut_ = []
            for i in range(n):
                cut_.append(meet(ln[i], ln[(i + 1) % n]))
            pts, meta = [], []
            for i in range(n):
                ip, jp, A, B = cut_[i]
                _, jprev, _, _ = cut_[i - 1]
                r_in = 6 if 'E3' in (df[i][0], df[i - 1][0]) else 13
                r_out = 6 if 'E3' in (df[i][0], df[(i + 1) % n][0]) else 13
                a, b = jprev + int(r_in / .5), ip - int(r_out / .5)
                seg = A[a:b:6]
                base = len(pts)
                pts += [tuple(q) for q in seg]
                # 停止线
                k, d, off = df[i]
                for v, j, ph in s.stops.get((k, d), []):
                    (x, z), t = G.at(R[k]['line'], v)
                    q = (x - t[1] * off, z + t[0] * off)
                    dd = np.hypot(*(seg - np.array(q)).T)
                    m = int(np.argmin(dd))
                    if dd[m] < 5:
                        meta.append((base + m, j, ph))
                # 弯道
                nB = B[min(jp + int((6 if 'E3' in (df[i][0], df[(i + 1) % n][0]) else 13) / .5), len(B) - 1)]
                p0, p1, p2 = A[b], (A[ip] + B[jp]) / 2, nB
                m = max(4, int((math.dist(p0, p1) + math.dist(p1, p2)) / 3))
                for q in range(1, m):
                    f = q / m
                    pts.append(tuple((1 - f) ** 2 * p0 + 2 * f * (1 - f) * p1 + f * f * p2))
            s.lanes.append(dict(p=[(round(float(a), 2), round(float(b), 2)) for a, b in pts], stop=meta))
        # 骑车的人：贴着最外侧车道的路缘走
        from scipy.ndimage import gaussian_filter1d, minimum_filter1d
        road = G.Mask(s.info['road'])
        s.ride = []
        for k in (0, 3):
            p = np.array(s.lanes[k]['p'])
            t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
            t /= np.hypot(*t.T)[:, None]
            r = np.stack([-t[:, 1], t[:, 0]], 1)
            e = np.full(len(p), 7.0)
            for d in np.arange(0, 7, .1)[::-1]:
                e[~road(p + r * d)] = d
            e = gaussian_filter1d(minimum_filter1d(np.minimum(e, 5.8), 9, mode='wrap'), 4, mode='wrap') - .5
            q = p + r * np.maximum(e, 1.5)[:, None]
            q = gaussian_filter1d(q, 1.2, axis=0, mode='wrap')
            s.ride.append(dict(p=[(round(float(a), 2), round(float(b), 2)) for a, b in q], stop=s.lanes[k]['stop']))
        import lanes
        s.lanes += lanes.extra(s.stops)
        return [round(G.cum(l['p'] + l['p'][:1])[-1]) for l in s.lanes], [l['stop'] for l in s.lanes]

    def build(s):
        s.junctions()
        s.mark_roads()
        s.ready()
        s._fore = G.Mask([G.pos(q['p']) for q in L.LOTS if q['g'] in ('fore', 'park')])
        s.pads = G.Mask(G.grow([G.pos(p) for m_, p, _ in L.PADS if m_ != 'grass'], 1.0))
        s.wl = [(a, b) for ln in s.walklines() for a, b in zip(ln, ln[1:]) if math.dist(a, b) < 14]
        P = [(a[0] + (b[0] - a[0]) * i / 20, a[1] + (b[1] - a[1]) * i / 20) for a, b in s.wl for i in range(21)]
        s.wlt = cKDTree(np.array(P))
        s.plant()
        s.fences()
        s.site()
        s.clutter()
