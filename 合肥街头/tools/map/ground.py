"""地面：分层多边形 -> 贴着坡地的三角网、路缘石、标线、碰撞面。"""
import math
import numpy as np
import geo as G
import layout as L

CELL = L.CELL
TILE = 8            # 一块 8 格 = 32 米
CHUNK = 96.0
KERB = L.KERB


class Grid:
    def __init__(s):
        s.gx, s.gz, s.h = L.heights()
        s.x0, s.z0 = float(s.gx[0]), float(s.gz[0])
        s.nx, s.nz = len(s.gx), len(s.gz)
        gz, gx = np.gradient(s.h, CELL)
        n = np.stack([-gx, np.ones_like(gx), -gz], -1)
        s.n = n / np.linalg.norm(n, axis=-1, keepdims=True)

    def y(s, P):
        """和游戏里同一套三角插值"""
        P = np.atleast_2d(np.array(P, float))
        fx = np.clip((P[:, 0] - s.x0) / CELL, 0, s.nx - 1.0001)
        fz = np.clip((P[:, 1] - s.z0) / CELL, 0, s.nz - 1.0001)
        i, j = fx.astype(int), fz.astype(int)
        u, v = fx - i, fz - j
        h = s.h
        a, b, c, d = h[j, i], h[j, i + 1], h[j + 1, i + 1], h[j + 1, i]
        return np.where(u > v, a + u * (b - a) + v * (c - b), a + v * (d - a) + u * (c - d))

    def y1(s, x, z):
        """单个点。和 y() 一样的算法，不走 numpy，快很多"""
        H = s.__dict__.get('_hl')
        if H is None:
            H = s._hl = s.h.tolist()
        fx = min(max((float(x) - s.x0) / CELL, 0), s.nx - 1.0001)
        fz = min(max((float(z) - s.z0) / CELL, 0), s.nz - 1.0001)
        i, j = int(fx), int(fz)
        u, v = fx - i, fz - j
        a, b, c, d = H[j][i], H[j][i + 1], H[j + 1][i + 1], H[j + 1][i]
        return a + u * (b - a) + v * (c - b) if u > v else a + v * (d - a) + u * (c - d)

    def nrm(s, P):
        P = np.atleast_2d(np.array(P, float))
        fx = np.clip((P[:, 0] - s.x0) / CELL, 0, s.nx - 1.0001)
        fz = np.clip((P[:, 1] - s.z0) / CELL, 0, s.nz - 1.0001)
        i, j = fx.astype(int), fz.astype(int)
        u, v = (fx - i)[:, None], (fz - j)[:, None]
        n = s.n[j, i] * (1 - u) * (1 - v) + s.n[j, i + 1] * u * (1 - v) + s.n[j + 1, i] * (1 - u) * v + s.n[j + 1, i + 1] * u * v
        return n / np.linalg.norm(n, axis=1, keepdims=True)


def _cells(polys, g):
    """逐个三角格裁切，产出 (点表, 三角形)"""
    if not polys:
        return
    xs = [p[0] for q in polys for p in q]
    zs = [p[1] for q in polys for p in q]
    i0 = max(0, int((min(xs) - g.x0) // CELL))
    i1 = min(g.nx - 2, int((max(xs) - g.x0) // CELL))
    j0 = max(0, int((min(zs) - g.z0) // CELL))
    j1 = min(g.nz - 2, int((max(zs) - g.z0) // CELL))

    def full(i, j, n):
        for b in range(j, j + n):
            for a in range(i, i + n):
                x, z = g.x0 + a * CELL, g.z0 + b * CELL
                yield [(x, z), (x + CELL, z), (x + CELL, z + CELL), (x, z + CELL)], [(0, 1, 2), (0, 2, 3)]

    def leaf(ps, i, j):
        x, z = g.x0 + i * CELL, g.z0 + j * CELL
        for tri in ([(x, z), (x + CELL, z), (x + CELL, z + CELL)], [(x, z), (x + CELL, z + CELL), (x, z + CELL)]):
            for o, hs in G.tree(G.pc.CT_INTERSECTION, ps, [tri]):
                if abs(G.area(o)) - sum(abs(G.area(h)) for h in hs) < 2e-4:
                    continue
                yield G.triangulate(o, hs)

    def rec(ps, i, j, n):
        if i > i1 or j > j1 or i + n <= i0 or j + n <= j0:
            return
        x, z = g.x0 + i * CELL, g.z0 + j * CELL
        w = n * CELL
        c = G.inter(ps, [G.rect(x, z, x + w, z + w)])
        if not c:
            return
        a = sum(G.area(p) for p in c)
        if a > w * w - 1e-3 and i + n <= g.nx - 1 and j + n <= g.nz - 1:
            yield from full(i, j, n)
            return
        if n == 1:
            yield from leaf(c, i, j)
            return
        h = n // 2
        for b in (0, h):
            for d in (0, h):
                yield from rec(c, i + d, j + b, h)

    step = 1
    span = max(i1 - i0, j1 - j0) + 1
    while step < span and step < 64:
        step *= 2
    for j in range((j0 // step) * step, j1 + 1, step):
        for i in range((i0 // step) * step, i1 + 1, step):
            yield from rec(polys, i, j, step)


class Soup:
    """按 区块|材质 收集三角形"""

    def __init__(s):
        s.b = {}

    def bin(s, mat, x, z):
        k = (mat, int(math.floor(x / CHUNK)), int(math.floor(z / CHUNK)))
        if k not in s.b:
            s.b[k] = dict(p=[], n=[], uv=[], uv2=[], c=[], u0=[], i=[], m={}, cnt=0)
        return s.b[k]

    def add(s, mat, P, N, UV, T, UV2=None, C=None, U0=None, at=None):
        """P(n,3) N(n,3) UV(n,2) T 三角形；整片放进 at 所在的区块"""
        P = np.asarray(P, np.float32).reshape(-1, 3)
        n = len(P)
        m = P.mean(0) if at is None else at
        b = s.bin(mat, m[0], m[2] if len(m) > 2 else m[1])
        b['p'].append(P)
        b['n'].append(np.broadcast_to(np.asarray(N, np.float32), (n, 3)))
        b['uv'].append(np.broadcast_to(np.asarray(UV, np.float32), (n, 2)))
        b['uv2'].append(np.broadcast_to(np.asarray(UV2 if UV2 is not None else (0, 0), np.float32), (n, 2)))
        c = np.asarray(C if C is not None else (1, 1, 1, 1), np.float32)
        if c.shape[-1] == 3:
            c = np.concatenate([c, np.ones(c.shape[:-1] + (1,), np.float32)], -1)
        b['c'].append(np.broadcast_to(c, (n, 4)))
        b['u0'].append(np.broadcast_to(np.asarray(U0 if U0 is not None else (0, 0, 0, 0), np.float32), (n, 4)))
        b['i'].append(np.asarray(T, np.int32).reshape(-1) + b['cnt'])
        b['cnt'] += n

    def quad(s, mat, a, b, c, d, uv=((0, 0), (1, 0), (1, 1), (0, 1)), n=None, **k):
        """a b c d 从外面看顺时针（Godot 正面）"""
        P = np.array([a, b, c, d], float)
        if n is None:
            n = np.cross(P[3] - P[0], P[1] - P[0])
            n = n / max(np.linalg.norm(n), 1e-9)
        s.add(mat, P, n, uv, [(0, 1, 2), (0, 2, 3)], **k)

    def box(s, mat, c, e, yaw=0.0, uvs=1.0, top=True, bottom=False, sides=True, **k):
        """中心 c、尺寸 e、绕 y 转 yaw（弧度，从 +x 朝 +z）"""
        cs, sn = math.cos(yaw), math.sin(yaw)
        X, Y, Z = np.array([cs, 0, sn]), np.array([0, 1.0, 0]), np.array([-sn, 0, cs])
        c = np.array(c, float)
        x, y, z = X * e[0] / 2, Y * e[1] / 2, Z * e[2] / 2
        f = []
        if sides:
            f += [(z, x, y, e[0], e[1]), (-z, -x, y, e[0], e[1]), (x, -z, y, e[2], e[1]), (-x, z, y, e[2], e[1])]
        if top:
            f.append((y, x, -z, e[0], e[2]))
        if bottom:
            f.append((-y, x, z, e[0], e[2]))
        for n, r, u, w, h in f:
            a, b, d, g_ = c + n - r + u, c + n + r + u, c + n + r - u, c + n - r - u
            s.quad(mat, a, b, d, g_, ((0, h * uvs), (w * uvs, h * uvs), (w * uvs, 0), (0, 0)), n / max(np.linalg.norm(n), 1e-9), **k)


def surfaces(g):
    """算出互不重叠的各层地面。返回 [(层名, 路径, 贴图角度, 抬高, 附加)]，以及路面等中间结果"""
    R = L.ROADS
    st = {k: G.strip(r['line'], r['w']) for k, r in R.items()}
    pub = G.union([p for k in st if R[k]['kind'] == 'pub' for p in st[k]])
    allr = G.union([p for k in st for p in st[k]])
    pubc = G.grow(G.grow(pub, 7, 'round'), -7, 'round')
    allc = G.grow(G.grow(allr, 2.6, 'round'), -2.6, 'round')
    # 中央分隔带
    full = G.rect(*L.FULL)
    hz = [(p[0], p[1]) for p in R['HN']['line']] + [(p[0], p[1]) for p in R['HS']['line']]
    jz = R['JW']['line'] + R['jzw']['line'] + R['jze']['line'][::-1] + R['JE']['line']
    medH = G.sub([hz if G.area(hz) > 0 else hz[::-1]], st['HN'] + st['HS'])
    medJ = G.sub([jz if G.area(jz) > 0 else jz[::-1]], st['JW'] + st['JE'] + st['jzw'] + st['jze'] + G.grow(st['thn'], 2.0))
    cut = [G.disc(L.JUNC[0]['c'][0] + 2, -274, 22), G.rect(44, -300, 70, -266), G.rect(L.JUNC[0]['c'][0] - 20, -300, -300, -255),
           G.rect(892, -334, 937, -275)]                                 # 宿松路口：2026-03-13 卫星图上是整个铺通的
    cross = G.grow(st['HN'] + st['HS'], 9, 'round')
    crossj = G.grow(st['JW'] + st['JE'], 9, 'round')
    openE = G.grow(st['E2'] + st['E3'], 0.6, 'round')
    medH = G.sub(G.sub(medH, cut), crossj)
    medJ = G.sub(G.sub(medJ, cross), openE)
    # 0.23.0：济慈路口、北侧大学门口、合作化南路口的开口；合作化南路高架底下的分隔带
    medH = G.sub(medH, [G.rect(-646, -300, -607, -240), G.rect(-882, -300, -852, -235), G.rect(-1182, -300, -1108, -225)])
    zz = R['ZW']['line'] + R['ZE']['line']
    medZ = G.sub([G.pos(zz)], st['ZW'] + st['ZE'] + [G.rect(-1200, -288, -1090, -232), G.rect(-1200, 462, -1090, 494), G.rect(-1200, 222, -1090, 236)])
    medZ = G.grow(G.grow(medZ, -3, 'round'), 3, 'round')
    # 分隔带端头倒圆
    medH = G.grow(G.grow(medH, -2.6, 'round'), 2.6, 'round')
    medJ = G.grow(G.grow(medJ, -4, 'round'), 4, 'round')
    med = G.union(medH + medJ + medZ)
    road = G.sub(G.union(pubc + allc), med)
    hole = G.union([G.pos(h) for h in L.HOLES])
    road = G.sub(G.inter(road, [full]), hole)
    kerb = G.sub(G.grow(road, 0.28, 'round'), road)
    out = []
    taken = list(road)
    for k in ('HN', 'HS', 'JW', 'JE', 'ZW', 'ZE', 'FX', 'FN', 'TH', 'TE', 'CY', 'E2', 'E3', 'KX', 'NG', 'NH', 'EL', 'RW', 'DS', 'DW', 'GR', 'LH', 'WZ', *L.EAST):
        # 每条路一层，先到先得；路口归先画的
        r = R[k]
        a = G.inter(G.grow(st[k], 0.05), road)
        if out:
            a = G.sub(a, [p for o in out for p in o[1]])
        out.append(('plaza' if k in L.E.SLAB else 'road' if r['kind'] == 'pub' else 'croad', a, 0, 0.0, k))
    rest = G.sub(road, [p for o in out for p in o[1]])
    out.append(('road', rest, 0, 0.0, None))
    out.append(('kerb', kerb, 0, KERB, None))
    taken = G.union(road + kerb + hole)
    out[-1] = ('kerb', G.sub(kerb, hole), 0, KERB, None)

    def put(name, ps, ang, extra=None):
        nonlocal taken
        ps = G.inter(G.sub(G.union(ps), taken), [full])
        if ps:
            out.append((name, ps, ang, KERB, extra))
            taken = G.union(taken + ps)
        return ps
    put('median', med, 0)
    # 人行道
    walkpub = []
    for k, r in R.items():
        n = len(r['line'])
        for side, wk in ((-1, r['wl']), (1, r['wr'])):
            if wk <= 0:
                continue
            o = r['w'] / 2 + r.get('gl' if side < 0 else 'gr', 0) + wk / 2
            nm = 'walk' if r['kind'] == 'pub' else 'plaza' if k == 'yqb' else L.WALKMAT.get(k, 'cwalk')
            if k == 'CY':
                # 斜的一段和东西向的一段砖缝方向不同
                i = max(range(n), key=lambda j: -abs(r['line'][j][0] + 150))
                parts = [(r['line'][:i + 1], 41), (r['line'][i:], 5)]
            elif k in ('JW', 'JE'):
                i = min(range(n), key=lambda j: abs(r['line'][j][1] - 90))
                parts = [(r['line'][:i + 1], -58), (r['line'][i:], -68)] if k == 'JW' else [(r['line'][:i + 1], -68), (r['line'][i:], -58)]
            else:
                parts = [(r['line'], 0)]
            for ln, ang in parts:
                q = G.strip(G.shift(ln, side * o), wk + 0.1, 'square')
                if r['kind'] == 'pub':
                    walkpub += q
                    put(nm, q, ang)
                else:
                    r.setdefault('_w', []).append((nm, q, ang))
    corner = G.grow(pubc, 3.2, 'round')
    corner = G.inter(corner, [q for j in L.JUNC for q in [G.disc(j['c'][0], j['c'][1], 62)]])
    walkpub += corner
    put('walk', corner, 0)
    pads = []
    for m, p, ang in L.PADS:
        if m.startswith('court'):
            pads += put(m, [G.pos(p)], ang)
    for ln, w in L.PATHS:
        put('path', G.strip(G.resample(ln, 4), w), 0)
    for r in R.values():
        for nm, q, ang in r.get('_w', []):
            put(nm, q, ang)
    for m, p, ang in L.PADS:
        if not m.startswith('court'):
            put(m, [G.pos(p)], ang)
    # 屋檐下和墙根一圈水泥散水
    foot = [G.pos(b['p']) for b in L.BLD] + [G.pos(h['p']) for h in L.HERO.values()]
    apron = G.grow(foot, 0.9, 'miter')
    grassy = [G.pos(q['p']) for q in L.LOTS if q['g'] == 'grass']
    put('apron', G.inter(G.union(apron), G.union(grassy)), 0)
    for q in L.LOTS:
        ang = {'lj': 8, 'hjg': 8, 'cy': 5}.get(q['k'], 0)
        put(q['g'], [G.pos(q['p'])], ang, q['k'])
    put('grass', [full], 0)
    return out, dict(hole=hole, road=road, pub=pub, med=med, medH=medH, medJ=medJ, medZ=medZ, strips=st, walkpub=G.sub(G.union(walkpub), road), foot=foot, kerb=kerb)


LAYER = dict(road=0, croad=1, walk=2, cwalk=3, bwalk=3, swalk=4, plaza=4, fore=5, yard=6, grass=7, kerb=8, court_b=9, court_g=9, court_n=9, court_t=9, court_d=6, court_f=7, path=3, park=1, median=7, apron=6)
TINT = dict(bwalk=(1.0, .74, .64), swalk=(1.02, .98, .90), kerb=(0.86, 0.86, 0.84), court_b=(0.34, 0.80, 0.76), court_g=(0.34, 0.80, 0.76), court_n=(0.46, 0.80, 0.42), court_t=(1.0, 0.36, 0.27), court_d=(0.78, 0.52, 0.34), court_f=(0.62, 1.0, 0.55), path=(1.06, 0.80, 0.72), fore=(0.92, 0.88, 0.86), park=(1.05, 1.05, 1.05), median=(0.86, 0.95, 0.80), yard=(0.90, 0.89, 0.86), apron=(0.84, 0.84, 0.82))


def split(a, b, g):
    """边在网格线、对角线处断开"""
    ts = {0.0, 1.0}
    ax, az, bx, bz = (a[0] - g.x0) / CELL, (a[1] - g.z0) / CELL, (b[0] - g.x0) / CELL, (b[1] - g.z0) / CELL
    for p, q in ((ax, bx), (az, bz), (ax - az, bx - bz)):
        if abs(q - p) > 1e-9:
            for k in range(math.ceil(min(p, q)), math.floor(max(p, q)) + 1):
                ts.add(min(max((k - p) / (q - p), 0), 1))
    ts = sorted(ts)
    ts = [t for i, t in enumerate(ts) if i == 0 or t - ts[i - 1] > 1e-5]
    return [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in ts]


def _job(a):
    polys, i, x0, z0, nx, nz = a
    class Q: pass
    g = Q()
    g.x0, g.z0, g.nx, g.nz = x0, z0, nx, nz
    return i, [(v, t) for v, t in _cells(polys, g) if t]


def cells(jobs, g, pool):
    """多进程裁切。jobs [(路径表)]，返回同序的 [(点表, 三角形)] 列表"""
    B = 64.0
    task = []
    for i, ps in enumerate(jobs):
        if not ps:
            continue
        xs = [p[0] for q in ps for p in q]
        zs = [p[1] for q in ps for p in q]
        for a in range(int((min(xs) - g.x0) // B), int((max(xs) - g.x0) // B) + 1):
            for b in range(int((min(zs) - g.z0) // B), int((max(zs) - g.z0) // B) + 1):
                c = G.inter(ps, [G.rect(g.x0 + a * B, g.z0 + b * B, g.x0 + a * B + B, g.z0 + b * B + B)])
                if c:
                    task.append((c, i, g.x0, g.z0, g.nx, g.nz))
    res = [[] for _ in jobs]
    for i, r in pool.imap(_job, task, chunksize=6):
        res[i] += r
    return res


def pack(pieces):
    """合并成一张表：点、三角形、每个三角形所在区块；同区块内共用顶点"""
    n = np.array([len(v) for v, _ in pieces])
    V = np.array([p for v, _ in pieces for p in v], float)
    off = np.r_[0, np.cumsum(n)[:-1]]
    T = np.concatenate([np.array(t, int) + o for (_, t), o in zip(pieces, off)])
    m = np.array([np.mean(v, 0) for v, _ in pieces])
    ck = np.floor(m / CHUNK).astype(int)
    tk = np.repeat(ck, [len(t) for _, t in pieces], 0)
    vk = np.repeat(ck, n, 0)
    key = np.concatenate([vk, np.round(V * 1000).astype(int)], 1)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return V[first], vk[first], inv.reshape(-1)[T], tk


def emit(soup, mat, ck, tk, T, P, N, UV, **k):
    for c in np.unique(tk, axis=0):
        t = T[(tk == c).all(1)]
        u, inv = np.unique(t, return_inverse=True)
        kk = {a: (b[u] if isinstance(b, np.ndarray) and len(b) == len(P) else b) for a, b in k.items()}
        soup.add(mat, P[u], N[u], UV[u], inv.reshape(-1, 3), at=((c[0] + 0.5) * CHUNK, (c[1] + 0.5) * CHUNK), **kk)


def mesh(g, surf, info, soup, col, pool):
    R = L.ROADS
    res = cells([s[1] for s in surf], g, pool)
    for (name, ps, ang, up, extra), pieces in zip(surf, res):
        if not pieces:
            continue
        ly = LAYER[name]
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        V, vk, T, tk = pack(pieces)
        P = np.stack([V[:, 0], g.y(V) + up, V[:, 1]], 1)
        UV = np.stack([V[:, 0] * ca + V[:, 1] * sa, -V[:, 0] * sa + V[:, 1] * ca], 1)
        U2 = np.zeros((len(V), 2))
        fl = 0.0
        if name in ('road', 'croad') and extra:
            _, lat, arc = G.project(R[extra]['line'], V)
            U2 = np.stack([lat, arc], 1)
            fl = 1.0
        emit(soup, 'ground', vk, tk, T, P, g.nrm(V), UV, UV2=U2, C=TINT.get(name, (1, 1, 1)), U0=(ly, fl * R[extra]["w"] / 2 if fl else 0, up, math.radians(ang)))
        c = V[T].mean(1)
        ok = L.inplay(c[:, 0], c[:, 1], 14)
        col.append(P[T[ok]].reshape(-1, 3))
    # 路缘石立面和碰撞斜坡。路面外圈是正面积，外侧在行进方向的左边
    for p in info['road']:
        for a, b in zip(p, p[1:] + p[:1]):
            L_ = math.hypot(b[0] - a[0], b[1] - a[1])
            if L_ < 0.02 or G.seg_dist(info['hole'], np.array([((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)]))[0] < .03:      # 路直接下到坑道里，不砌路缘石
                continue
            nx, nz = -(b[1] - a[1]) / L_, (b[0] - a[0]) / L_      # 指向路面
            q = split(a, b, g)
            y = g.y(q)
            s = 0.0
            for i in range(len(q) - 1):
                l = math.hypot(q[i + 1][0] - q[i][0], q[i + 1][1] - q[i][1])
                A0, A1 = (q[i][0], y[i], q[i][1]), (q[i + 1][0], y[i + 1], q[i + 1][1])
                T0, T1 = (A0[0], A0[1] + KERB, A0[2]), (A1[0], A1[1] + KERB, A1[2])
                soup.quad('ground', T0, T1, (A1[0], A1[1] - 0.05, A1[2]), (A0[0], A0[1] - 0.05, A0[2]),
                          ((s, 0), (s + l, 0), (s + l, 0.2), (s, 0.2)), (nx, 0, nz), C=(0.80, 0.80, 0.78), U0=(8, 0, KERB, 0))
                if L.inplay(q[i][0], q[i][1], 10):
                    o0 = (A0[0] + nx * 0.34, g.y1(A0[0] + nx * 0.34, A0[2] + nz * 0.34) - 0.004, A0[2] + nz * 0.34)
                    o1 = (A1[0] + nx * 0.34, g.y1(A1[0] + nx * 0.34, A1[2] + nz * 0.34) - 0.004, A1[2] + nz * 0.34)
                    col.append(np.array([T0, T1, o1, T0, o1, o0], float))
                s += l


def marks(g, items, soup, pool):
    """标线：[(多边形, 颜色, 磨损)]，同色同磨损的一起裁"""
    grp = {}
    for p, c, w in items:
        grp.setdefault((tuple(c), w), []).append(p if G.area(p) > 0 else p[::-1])
    ks = list(grp)
    res = cells([G.union(grp[k]) for k in ks], g, pool)
    for k, pieces in zip(ks, res):
        if pieces:
            V, vk, T, tk = pack(pieces)
            P = np.stack([V[:, 0], g.y(V) + 0.012, V[:, 1]], 1)
            emit(soup, 'mark', vk, tk, T, P, g.nrm(V), V, C=k[0] + (k[1],))
