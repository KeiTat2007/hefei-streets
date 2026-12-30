"""校园边界围墙连不连续：把烘焙出来的围墙、楼、墙体画到半米一格的图上，从校园里往外“灌水”，
漏到外面马路上就是有缺口。正式的门用门的半径先堵上，所以剩下的每一处都是真缺口。
bake 末尾由 clip.py 调用；单独重跑：python -X utf8 tools/map/walls.py"""
import math
import pickle
import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import breadth_first_order
from PIL import Image, ImageDraw

C = .5
JUMP = 1.25                      # 比这矮的翻得过去，不算墙


FAT = (6.0, 4.0, 3.0, 2.0, 1.5, 1.0, .56)                              # 人的半径 0.3 米，加半格


def leak(free, core, pub, W, H):
    """从校园里走到马路上的一条路；走不出去返回 None"""
    idx = np.full(free.shape, -1, np.int32)
    n = int(free.sum())
    idx[free] = np.arange(n)
    I, J = [], []
    for dz, dx in ((0, 1), (1, 0)):
        p, q = idx[:H - dz, :W - dx], idx[dz:, dx:]
        k = (p >= 0) & (q >= 0)
        I.append(p[k])
        J.append(q[k])
    s = idx[core & free]
    I.append(np.full(len(s), n))
    J.append(s)
    I, J = np.concatenate(I), np.concatenate(J)
    o, pre = breadth_first_order(coo_matrix((np.ones(len(I), np.int8), (I, J)), (n + 1, n + 1)).tocsr(), n, directed=False)
    hit = np.zeros(n + 1, bool)
    hit[idx[pub & free & ~core]] = True
    k = np.flatnonzero(hit[o])
    if not len(k):
        return None
    zs, xs = np.nonzero(free)
    v, path = o[k[0]], []
    while v != n:
        path.append((zs[v], xs[v]))
        v = pre[v]
    return path


def gaps(D):
    import geo as G
    import layout as L
    import clip
    g = clip.Ground(*D['h'])
    x0, z0, x1, z1 = L.FULL
    W, H = int((x1 - x0) / C), int((z1 - z0) / C)
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    T = lambda P: [((x - x0) / C, (z - z0) / C) for x, z in P]
    for cx, cy, cz, ex, ey, ez, yaw in D['bx']:
        if max(ex, ez) > 400 or ey > 70:                                # 空气墙不算围墙
            continue
        y = float(g(cx, cz)) + .15
        if cy + ey / 2 < y + JUMP or cy - ey / 2 > y + 1.3:
            continue
        c, s = math.cos(yaw), math.sin(yaw)
        a, b = max(ex, .3) / 2, max(ez, .3) / 2
        P = [(cx + c * u * a - s * v * b, cz + s * u * a + c * v * b) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        d.polygon(T(P), fill=255, outline=255)
    for t in D['col']:
        for q in np.asarray(t).reshape(-1, 3, 3):
            if np.ptp(q[:, 1]) < 1.2:
                continue
            m = q.mean(0)
            y = float(g(m[0], m[2])) + .15
            if q[:, 1].max() < y + JUMP or q[:, 1].min() > y + 1.3:
                continue
            u = q[:, [0, 2]]
            i, j = max(((0, 1), (1, 2), (0, 2)), key=lambda e: np.hypot(*(u[e[0]] - u[e[1]])))
            d.line(T([u[i], u[j]]), fill=255, width=1)
    for b in D['bld']:
        if b.get('fp') is not None and not b.get('top'):
            d.polygon(T(b['fp']), fill=255, outline=255)
    for h in L.HERO.values():
        d.polygon(T(h['p']), fill=255)
    wall = np.asarray(im) > 0
    solid = wall.copy()
    zz, xx = np.mgrid[0:H, 0:W]
    T0 = T
    disc = lambda x, z, r: (xx - (x - x0) / C) ** 2 + (zz - (z - z0) / C) ** 2 < (r / C) ** 2
    for l in L.LOTS:
        if l['k'] in ('campus', 'dq', 'xq'):
            for x, z, r in l['gates']:
                solid |= disc(x, z, max(r, 1) + 1.5)
    for x, z, r in L.WALL_OK:
        solid |= disc(x, z, r)
    out = np.zeros_like(solid)
    pub = Image.new('L', (W, H), 0)
    dp = ImageDraw.Draw(pub)
    for k in ('HS', 'CY', 'FX', 'JW', 'JE', 'thn', 'sss', 'TH', 'ZE'):
        dp.line(T(L.ROADS[k]['line']), fill=1, width=4)
    pub = np.asarray(pub) > 0
    inp = np.zeros_like(solid)
    for a, b, c, e in L.PLAYS:
        inp[int((b - z0) / C):int((e - z0) / C), int((a - x0) / C):int((c - x0) / C)] = True
    solid |= ~inp
    res = []
    FX0, FZ0, SOL, PUB = x0, z0, solid, pub
    for nm, ps in (('中校区', L.CAMPUS), ('东校区', L.osm(262614785)), ('西校区', L.WW.WS.CAMPUS)):
        i0, i1 = [int(np.clip((v - FX0) / C, 0, SOL.shape[1])) for v in (min(q[0] for q in ps) - 45, max(q[0] for q in ps) + 45)]      # 只看校区附近
        j0, j1 = [int(np.clip((v - FZ0) / C, 0, SOL.shape[0])) for v in (min(q[1] for q in ps) - 45, max(q[1] for q in ps) + 45)]
        solid, pub, x0, z0, W, H = SOL[j0:j1, i0:i1], PUB[j0:j1, i0:i1], FX0 + i0 * C, FZ0 + j0 * C, i1 - i0, j1 - j0
        zz, xx = np.mgrid[0:H, 0:W]
        im = Image.new('L', (W, H), 0)
        ImageDraw.Draw(im).polygon(T(ps), fill=1)
        camp = np.asarray(im) > 0
        core = distance_transform_edt(camp) * C > 16                    # 离边界 16 米以里的算校内
        edge = np.where(camp, distance_transform_edt(camp), distance_transform_edt(~camp)) * C
        band = (edge < 45) & (~core | (edge < 17.5))
        solid = solid.copy()
        lo = 0                                                          # 先用胖的人试，漏得过去的最胖那档走出来的路，最窄的地方就是缺口
        for turn in range(30):
            dist = distance_transform_edt(~solid) * C
            path = None
            while lo < len(FAT):
                path = leak(band & (dist >= FAT[lo]), core, pub, W, H)
                if path is not None:
                    break
                lo += 1
            if path is None:
                break
            p = np.array(path)
            r = dist[p[:, 0], p[:, 1]]
            r9 = np.where(edge[p[:, 0], p[:, 1]] < 7, r, 1e9)
            i = int(np.flatnonzero(r9 <= r9.min() + .05)[-1])            # 一样窄的取靠里的一个：靠外的多半是人行道上的树和灯杆之间
            x, z, w = x0 + p[i][1] * C, z0 + p[i][0] * C, float(r[i]) * 2 - .5
            res.append((nm, round(float(x), 1), round(float(z), 1), round(w, 1)))
            solid |= disc(x, z, w / 2 + .9)
    return res


if __name__ == '__main__':
    import clip
    R = gaps(pickle.load(open(clip.TMP, 'rb')))
    print('围墙缺口', len(R))
    for q in R:
        print('  ', *q)
