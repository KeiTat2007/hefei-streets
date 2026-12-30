"""把地面高程往西补到合作化南路以西（0.23.0）。

中校区、东校区那边 0.22.0 已经定好，原样保留；X −480 到 −400 之间慢慢过渡。
西边只用 Copernicus GLO-30（2011–2015）：楼、树上的点看轻，用 120 米一个控制点的平滑曲面拟合。
"""
import json
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates

H = os.path.dirname(os.path.abspath(__file__)) + '/'
P = H + 'dem_ground.json'
KEEP, ALL = -480.0, -400.0              # 过渡带
X0, Z0, X1, Z1 = -1330.0, -520.0, -300.0, 930.0


def main():
    old = json.load(open(P, encoding='utf8'))
    if old['x0'] < -1000:
        old = json.load(open(H + 'dem_ground_022.json', encoding='utf8'))      # 重算时从 0.22.0 的那份开始
    else:
        json.dump(old, open(H + 'dem_ground_022.json', 'w', encoding='utf8'), ensure_ascii=False)
    oh = np.array(old['h']).reshape(old['nz'], old['nx'])
    import west_data as W
    r = 4.0
    im = Image.new('F', (int((X1 - X0) / r), int((Z1 - Z0) / r)))
    d = ImageDraw.Draw(im)
    pg = lambda p: [((a - X0) / r, (b - Z0) / r) for a, b in p]
    for e in json.load(open(H + 'osm_west.json', encoding='utf8')):
        if 'building' in e['t'] and len(e['g']) > 2:
            d.polygon(pg(e['g']), fill=20.0)
    for grp in (W.MED, W.TECH, W.LIFE):
        for _, p, n in grp:
            d.polygon(pg(W.lean(p, n)), fill=min(25.0, n * 3.3))
    B = gaussian_filter(np.asarray(im), 14 / r)
    v = Image.new('F', im.size)
    ImageDraw.Draw(v).line(pg([(-1146, -520), (-1136, -240), (-1116, 480), (-1100, 930)]), fill=1.0, width=9)      # 合作化南路高架
    V = gaussian_filter(np.asarray(v), 14 / r)
    at = lambda a, x, z: map_coordinates(a, [(z - Z0) / r - .5, (x - X0) / r - .5], order=1, mode='nearest')
    c = np.load(H + 'dem_cop.npz')
    i, j = (c['x'] > X0) & (c['x'] < X1), (c['z'] > Z0) & (c['z'] < Z1)
    zz, xx = np.meshgrid(c['z'][j], c['x'][i], indexing='ij')
    h = c['h'][np.ix_(j, i)].astype(float).ravel()
    x, z = xx.ravel(), zz.ravel()
    # 东边接头处加上 0.22.0 的地面当约束
    ox, oz = np.meshgrid(np.arange(-470, -300, 30.), np.arange(Z0, Z1, 30.))
    ox, oz = ox.ravel(), oz.ravel()
    of = lambda a, b: map_coordinates(oh, [(b - old['z0']) / old['step'], (a - old['x0']) / old['step']], order=1, mode='nearest')
    bx, vx = at(B, x, z), at(V, x, z)
    w0 = np.where(vx > .08, .02, np.where(bx < 1.5, 1.0, .18 * np.exp(-bx / 7)))
    X, Z = np.r_[x, ox], np.r_[z, oz]
    Hh = np.r_[h - .12 * bx, of(ox, oz)]
    w0 = np.r_[w0, np.full(len(ox), 1.5)]
    kx, kz = np.arange(X0 - 120, X1 + 241, 120.), np.arange(Z0 - 120, Z1 + 241, 120.)

    def b3(t):
        t = np.abs(t)
        return np.where(t < 1, 2 / 3 - t * t + t ** 3 / 2, np.where(t < 2, (2 - t) ** 3 / 6, 0))

    def basis(a, b):
        p, q = b3((a[:, None] - kx) / 120.), b3((b[:, None] - kz) / 120.)
        return (q[:, :, None] * p[:, None, :]).reshape(len(a), -1)
    A = basis(X, Z)
    I = np.arange(len(kz) * len(kx)).reshape(len(kz), len(kx))
    R = []
    for a, b, e in ((I[:-2], I[1:-1], I[2:]), (I[:, :-2], I[:, 1:-1], I[:, 2:])):
        m = np.zeros((a.size, I.size))
        q = np.arange(a.size)
        m[q, a.ravel()], m[q, b.ravel()], m[q, e.ravel()] = .5, -1, .5
        R.append(m)
    R = np.vstack(R)

    def solve(mask):
        rw = np.ones(len(X))
        for _ in range(12):
            M = A * (w0 * rw * mask)[:, None]
            s = np.linalg.solve(M.T @ M + R.T @ R + np.eye(A.shape[1]) * 1e-6, M.T @ (Hh * w0 * rw * mask))
            e = Hh - A @ s
            rw = np.sqrt(np.where(e > 0, .45, 1.) / np.maximum(1, abs(e) / 1.2))
        return s, e
    s, e = solve(np.ones(len(X)))
    fold = np.random.default_rng(1).integers(0, 4, len(X))
    out = []
    for k in range(4):
        _, ek = solve(fold != k)
        out += list(abs(ek[(fold == k) & (w0 > .9) & (np.arange(len(X)) < len(x))]))
    print('空旷点', int((w0[:len(x)] > .9).sum()), '没参加拟合的点误差 中位 %.1f 米，90%% %.1f 米' % (np.median(out), np.percentile(out, 90)))
    st = old['step']
    n = int(np.ceil((old['x0'] + 1300) / st))
    gx = old['x0'] + st * np.arange(-n, old['nx'])
    gz = old['z0'] + st * np.arange(old['nz'])
    zz, xx = np.meshgrid(gz, gx, indexing='ij')
    new = (basis(xx.ravel(), zz.ravel()) @ s).reshape(xx.shape)
    t = np.clip((xx - KEEP) / (ALL - KEEP), 0, 1)
    t = t * t * (3 - 2 * t)
    pad = np.concatenate([np.repeat(oh[:, :1], n, 1), oh], 1)
    g = np.where(t >= 1, pad, new * (1 - t) + pad * t)
    q = np.hypot(*np.gradient(g, st))
    print('西边高程 %.1f–%.1f 米，坡度 中位 %.1f%% 最大 %.1f%%' % (g[:, :n].min(), g[:, :n].max(), 100 * np.median(q[:, :n]), 100 * q[:, :n].max()))
    print('每 120 米取一个：\n', g[::4, :n + 4:4].round(0).astype(int))
    note = old['note'] + '；X −400 以西是 tools/map/dem_west.py 只用 Copernicus 拟合的'
    json.dump(dict(note=note, x0=float(gx[0]), z0=old['z0'], step=st, nx=len(gx), nz=old['nz'], h=[round(float(a), 2) for a in g.ravel()]), open(P, 'w', encoding='utf8'), ensure_ascii=False)


if __name__ == '__main__':
    main()
