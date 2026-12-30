"""把步行网和实物对一遍：绕开灯杆、树、花坛、停着的车；绕不开的断开。"""
import heapq, math
from collections import Counter
import numpy as np
from scipy.spatial import cKDTree
import geo as G

BODY = .46          # 人的半径加一点余量
STEP = .25


def obstacles(o, g):
    P, R = [], []
    for x, y, z, r, h in o.post:
        P.append((x, z)); R.append(r)
    for cx, cy, cz, ex, ey, ez, yaw in o.bx:
        y = g.y1(cx, cz) + .15
        if cy - ey / 2 > y + 1.7 or cy + ey / 2 < y + .28 or max(ex, ez) > 300:
            continue
        nx, nz = max(1, math.ceil(ex / .3)), max(1, math.ceil(ez / .3))
        u = (np.arange(nx + 1) / nx - .5) * ex
        w = (np.arange(nz + 1) / nz - .5) * ez
        U, W = np.meshgrid(u, w)
        U, W = U.ravel(), W.ravel()
        k = (np.abs(np.abs(U) - ex / 2) < 1e-6) | (np.abs(np.abs(W) - ez / 2) < 1e-6) if min(ex, ez) > 1 else np.ones(len(U), bool)
        c, s = math.cos(yaw), math.sin(yaw)
        q = np.stack([cx + U[k] * c - W[k] * s, cz + U[k] * s + W[k] * c], 1)
        P += q.tolist(); R += [.02] * len(q)
    for t in o.col:
        t = np.asarray(t)
        if len(t) == 6 and abs(t[0, 0] - t[5, 0]) + abs(t[0, 2] - t[5, 2]) < 1e-6:
            a, b = t[0, [0, 2]], t[1, [0, 2]]
            y = g.y1(*((a + b) / 2)) + .15
            if t[:, 1].min() > y + 1.7 or t[:, 1].max() < y + .28:
                continue
            n = max(1, math.ceil(np.hypot(*(b - a)) / .3))
            q = a + (b - a) * (np.arange(n + 1) / n)[:, None]
            P += q.tolist(); R += [.02] * len(q)
        elif len(t) in (3, 6):                                   # 楼梯、坡道这类斜面：高出地面到人身高之间的部分也过不去
            for a, b, c in ((t[:3], t[3:]) if len(t) == 6 else (t,)):
                n = max(1, math.ceil(max(np.linalg.norm(b - a), np.linalg.norm(c - a)) / .4))
                if n > 60:
                    continue
                for i in range(n + 1):
                    for j in range(n + 1 - i):
                        q = a + (b - a) * i / n + (c - a) * j / n
                        h = q[1] - g.y1(q[0], q[2]) - .15
                        if .28 < h < 1.8:
                            P.append((q[0], q[2])); R.append(.02)
    return np.array(P), np.array(R)


class Free:
    def __init__(s, P, R):
        big = R > .12
        s.t = [(cKDTree(P[k]), R[k]) for k in (big, ~big) if k.any()]

    def __call__(s, q):
        """离最近实物表面多远，最多看 2 米"""
        q = np.atleast_2d(np.asarray(q, float))
        d = np.full(len(q), 2.0)
        for t, r in s.t:
            dd, ii = t.query(q, k=min(4, len(r)), distance_upper_bound=2.6)
            ok = ii < len(r)
            v = np.where(ok, dd - r[np.where(ok, ii, 0)], 9)
            d = np.minimum(d, v.min(1))
        return d


def line(a, b, h=.3):
    n = max(1, math.ceil(math.dist(a, b) / h))
    t = np.arange(n + 1)[:, None] / n
    return np.asarray(a) + (np.asarray(b) - np.asarray(a)) * t


def fix(st, o, g, log):
    free = Free(*obstacles(o, g))
    from street import noplaza
    road = G.Mask(noplaza(G.grow(st.info['road'], -.15)) + G.grow(st.info['hole'], .8))
    N = [tuple(p) for p in st.nodes]
    E = list(st.edges)
    cross = [e for e in E if e[2] != -1]
    # 1 节点挪到最近的空处
    ring = np.array([(r * math.cos(a), r * math.sin(a)) for r in np.arange(0, 2.6, .2) for a in np.arange(0, 2 * math.pi, math.pi / 10)])
    bad = 0
    for i, p in enumerate(N):
        if free(p)[0] >= BODY + .1:
            continue
        q = np.asarray(p) + ring
        k = np.flatnonzero((free(q) >= BODY + .15) & ~road(q))
        if len(k):
            N[i] = tuple(q[k[0]])
        else:
            bad += 1
    # 2 斑马线整条左右挪
    out = []
    for i, j, t in cross:
        a, b = np.array(N[i]), np.array(N[j])
        u = (b - a) / np.hypot(*(b - a))
        w = np.array([-u[1], u[0]])
        ok = None
        for s in (0, .4, -.4, .8, -.8, 1.2, -1.2, 1.6, -1.6, 2.0, -2.0):
            if free(line(a + w * s, b + w * s)).min() >= BODY:
                ok = s
                break
        if ok is None:
            q = line(a, b)
            k = int(np.argmin(free(q)))
            c = q[k]
            near = [('柱', round(x, 1), round(z, 1), round(r, 2)) for x, y, z, r, h in o.post if math.hypot(x - c[0], z - c[1]) < r + .6]
            near += [('盒', round(v[0], 1), round(v[2], 1), round(v[3], 1), round(v[4], 1), round(v[5], 1)) for v in o.bx if math.hypot(v[0] - c[0], v[2] - c[1]) < max(v[3], v[5]) / 2 + .6 and max(v[3], v[5]) < 60]
            log('斑马线走不通', a.round(1), b.round(1), '卡在', c.round(1), near[:4])
            continue
        N[i], N[j] = tuple(a + w * ok), tuple(b + w * ok)
        out.append((i, j, t))
    # 安全岛：同一路口同一相位、首尾相接的两段斑马线连起来
    isl = []
    for m, (i, j, t) in enumerate(out):
        for i2, j2, t2 in out[m + 1:]:
            if t2 != t or t < 0:
                continue
            for p in (i, j):
                for q in (i2, j2):
                    if p != q and math.dist(N[p], N[q]) < 9:
                        u = np.array(N[j if p == i else i]) - np.array(N[p])
                        v = np.array(N[q]) - np.array(N[p])
                        if (u @ v) < -.7 * np.hypot(*u) * np.hypot(*v) and free(line(N[p], N[q])).min() >= BODY - .1:
                            isl.append((p, q, t))
    out += isl
    log('安全岛', len(isl))
    # 3 普通路段绕行
    n_ok = n_det = n_cut = 0
    cut = []
    base = len(N)
    for i, j, t in [e for e in E if e[2] == -1]:
        a, b = N[i], N[j]
        L = line(a, b)
        if free(L).min() >= BODY and not road(L).any():
            out.append((i, j, -1)); n_ok += 1
            continue
        pts = detour(a, b, free, road)
        if pts is None:
            n_cut += 1
            cut.append((i, j))
            continue
        n_det += 1
        prev = i
        for p in pts[1:-1]:
            N.append(tuple(p))
            out.append((prev, len(N) - 1, -1))
            prev = len(N) - 1
        out.append((prev, j, -1))
    # 4 搭桥：各块之间就近相连。可以横穿校内小路和门口车道，不横穿四条主路
    bridge(N, out, free, road, log)
    # 5 最大连通块
    par = list(range(len(N)))

    def f(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    for a, b, _ in out:
        par[f(a)] = f(b)
    root = Counter(f(a) for a, _, _ in out).most_common(1)[0][0]
    for r, n in Counter(f(a) for a, _, _ in out).most_common(8)[1:]:
        q = np.array([N[i] for i in range(len(N)) if f(i) == r])
        if len(q) > 6:
            log('  丢掉一块', len(q), '个点', q.min(0).round(), q.max(0).round())
    for i, j in cut:
        if f(i) != f(j):
            L = line(N[i], N[j])
            d = free(L)
            log('  断口', np.round(N[i], 1), np.round(N[j], 1), '卡在', L[int(np.argmin(d))].round(1), round(float(d.min()), 2), '占路' if road(L).any() else '')
    keep = [i for i in range(len(N)) if f(i) == root]
    if len(keep) < .85 * len(N):                                 # 0.18.0 出过一次：一道围挡占了人行道，东校区整块断开
        raise SystemExit('行人路网断成两大块，只剩 %d/%d 个点，看上面“丢掉一块”和“断口”' % (len(keep), len(N)))
    mp = {a: k for k, a in enumerate(keep)}
    st.nodes = [N[i] for i in keep]
    ed = {}
    for a, b, t in out:
        if a in mp and b in mp and a != b:
            ed[(min(mp[a], mp[b]), max(mp[a], mp[b]))] = t
    # 每段还能左右偏多少，供行人错开
    st.edges = []
    for (a, b), t in sorted(ed.items()):
        w = float(np.clip(free(line(st.nodes[a], st.nodes[b])).min() - .36, 0, .5))
        st.edges.append((a, b, t, int(w * 100)))
    log('步行网', '节点 %d→%d 直通 %d 绕行 %d 断开 %d 挪不开的点 %d 斑马线 %d/%d' % (base, len(keep), n_ok, n_det, n_cut, bad, len([1 for e in st.edges if e[2] != -1]), len(cross)))


def bridge(N, out, free, road, log):
    import layout as L
    C, W = [], []
    for k in ('HN', 'HS', 'FX', 'JW', 'JE', 'CY'):
        q = G.resample(L.ROADS[k]['line'], 1.0)
        C += q; W += [L.ROADS[k]['w'] / 2 - .5] * len(q)
    tree, W = cKDTree(np.array(C)), np.array(W)

    def big(q):
        d, i = tree.query(q)
        return (d < W[i]).any()
    par = list(range(len(N)))

    def f(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    for a, b, _ in out:
        par[f(a)] = f(b)
    size = Counter(f(i) for i in range(len(N)))
    A = np.array(N)
    pairs = sorted((math.dist(N[i], N[j]), i, j) for i, j in cKDTree(A).query_pairs(26.0) if f(i) != f(j) and size[f(i)] > 1 and size[f(j)] > 1)
    made = []
    for limit in (1, 2):                    # 第二轮再给每两块多搭一座，路线不至于绕远
        for d, i, j in pairs:
            a, b = f(i), f(j)
            if limit == 1 and a == b:
                continue
            if limit == 2:
                if d > 14 or any(math.dist(N[i], N[p]) < 40 for p, _ in made) or (i, j) in made:
                    continue
            q = line(N[i], N[j])
            if big(q):
                continue
            if road(q).any():
                if free(q).min() < BODY:
                    continue
                out.append((i, j, -2))
            else:
                if free(q).min() >= BODY:
                    out.append((i, j, -1))
                else:
                    p = detour(N[i], N[j], free, road, 7.0)
                    if p is None or any(big(line(u, v)) for u, v in zip(p, p[1:])):
                        continue
                    prev = i
                    for v in p[1:-1]:
                        N.append(tuple(v)); par.append(len(N) - 1)
                        out.append((prev, len(N) - 1, -1))
                        par[f(prev)] = f(len(N) - 1)
                        prev = len(N) - 1
                    out.append((prev, j, -1))
            par[f(i)] = f(j)
            made.append((i, j))
    log('搭桥', len(made), [(tuple(np.round(N[i]).astype(int).tolist()), tuple(np.round(N[j]).astype(int).tolist())) for i, j in made][:60])


def detour(a, b, free, road, m=4.0):
    a, b = np.asarray(a, float), np.asarray(b, float)
    lo = np.minimum(a, b) - m
    hi = np.maximum(a, b) + m
    nx, nz = np.ceil((hi - lo) / STEP).astype(int) + 1
    X, Z = np.meshgrid(lo[0] + np.arange(nx) * STEP, lo[1] + np.arange(nz) * STEP)
    q = np.stack([X.ravel(), Z.ravel()], 1)
    d = free(q)
    ok = ((d >= BODY + .04) & ~road(q)).reshape(nz, nx)
    c = (1 + 1.2 * np.clip(.9 - d, 0, 1)).reshape(nz, nx)
    s = tuple(np.round((a - lo) / STEP).astype(int)[::-1])
    e = tuple(np.round((b - lo) / STEP).astype(int)[::-1])
    for k in (s, e):
        ok[max(0, k[0] - 1):k[0] + 2, max(0, k[1] - 1):k[1] + 2] |= d.reshape(nz, nx)[max(0, k[0] - 1):k[0] + 2, max(0, k[1] - 1):k[1] + 2] > .3
    D = {s: 0.0}
    F = {}
    H = [(0.0, s)]
    lim = np.hypot(*(b - a)) / STEP * 1.9 + 14
    while H:
        v, k = heapq.heappop(H)
        if k == e:
            break
        if v > D[k] or v > lim:
            continue
        for dz, dx, w in ((0, 1, 1), (0, -1, 1), (1, 0, 1), (-1, 0, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)):
            n = (k[0] + dz, k[1] + dx)
            if 0 <= n[0] < nz and 0 <= n[1] < nx and ok[n]:
                nv = v + w * c[n]
                if nv < D.get(n, 1e9):
                    D[n] = nv
                    F[n] = k
                    heapq.heappush(H, (nv, n))
    if e not in F:
        return None
    path = [e]
    while path[-1] != s:
        path.append(F[path[-1]])
    p = [a] + [lo + np.array((k[1], k[0])) * STEP for k in path[::-1][1:-1]] + [b]
    # 拉直
    out, i = [p[0]], 0
    while i < len(p) - 1:
        j = len(p) - 1
        while j > i + 1 and (free(line(p[i], p[j], .2)).min() < BODY or road(line(p[i], p[j])).any()):
            j -= 1
        out.append(p[j])
        i = j
    return out
