# -*- coding: utf-8 -*-
"""两层可行驶栅格：地面层 + 下穿通道层。结果缓存到 _grid2.npz"""
import os, sys, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from grid import D, L, X0, Z0, W, HH, K, T, height, solid

PASS = np.array([u for u in L["under"] if u["k"] == "pass"][0]["line"])


def pass_y(x, z):
    """通道里的路面高度；不在通道里为 nan"""
    x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float))
    best = np.full(x.shape, 1e9); y = np.full(x.shape, np.nan)
    for a, b in zip(PASS[:-1], PASS[1:]):
        d = b[:2] - a[:2]
        t = np.clip(((x - a[0]) * d[0] + (z - a[1]) * d[1]) / (d @ d), 0, 1)
        r = np.hypot(x - a[0] - t * d[0], z - a[1] - t * d[1])
        m = r < best
        best = np.where(m, r, best); y = np.where(m, a[2] + t * (b[2] - a[2]), y)
    return np.where(best < 7.5, y, np.nan)


def under():
    """通道层：带子里按通道地面判断，其余同地面层"""
    im = Image.new("L", (W * K, HH * K), 0); d = ImageDraw.Draw(im)
    P = lambda x, z: ((x - X0) * K, (z - Z0) * K)
    n = 0
    B = D["boxes"]; fy = pass_y(B[:, 0], B[:, 2])
    # 盒子可能中心在带子外、边伸进来，用最近高度
    for (x, y, z, sx, sy, sz, a), gy in zip(B, fy):
        if np.isnan(gy):
            near = PASS[np.argmin(np.hypot(PASS[:, 0] - x, PASS[:, 1] - z))]
            if np.hypot(near[0] - x, near[1] - z) > 14 + max(sx, sz) / 2: continue
            gy = near[2]
        if y + sy / 2 < gy + .28 or y - sy / 2 > gy + 1.5: continue
        c, s = np.cos(a), np.sin(a)
        solid(d, [P(x + c * u * sx / 2 - s * v * sz / 2, z + s * u * sx / 2 + c * v * sz / 2) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); n += 1
    B = D["posts"]; fy = pass_y(B[:, 0], B[:, 2])
    for (x, y, z, r, hh), gy in zip(B, fy):
        if np.isnan(gy) or y + hh < gy + .28 or y > gy + 1.5: continue
        d.ellipse([*P(x - r, z - r), *P(x + r, z + r)], fill=255); n += 1
        d.point([tuple(int(q) for q in P(x - r, z - r)), tuple(int(q) for q in P(x + r, z + r))], fill=255)
    from grid import knocks
    for k, x, y, z, hx, hz, ax, az in knocks():
        gy = pass_y(x, z)[0]
        if np.isnan(gy) or abs(y - gy) > 1.5: continue
        solid(d, [P(x + ax * u * hx - az * v * hz, z + az * u * hx + ax * v * hz) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); n += 1
    T_ = D["wall"]; c = T_.mean(1); fy = pass_y(c[:, 0], c[:, 2])
    for t, gy in zip(T_, fy):
        if np.isnan(gy):
            k = np.argmin(np.hypot(PASS[:, 0] - t[:, 0].mean(), PASS[:, 1] - t[:, 2].mean()))
            if np.hypot(PASS[k, 0] - t[:, 0].mean(), PASS[k, 1] - t[:, 2].mean()) > 14: continue
            gy = PASS[k, 2]
        if t[:, 1].max() < gy + .3 or t[:, 1].min() > gy + 1.5: continue
        solid(d, [P(p[0], p[2]) for p in t]); n += 1
    band = Image.new("L", im.size, 0); bd = ImageDraw.Draw(band)
    for a, b in zip(PASS[:-1], PASS[1:]):
        dd = (b[:2] - a[:2]) / np.hypot(*(b[:2] - a[:2])); nn = np.array([-dd[1], dd[0]]) * 7.5
        bd.polygon([P(*(a[:2] - nn)), P(*(a[:2] + nn)), P(*(b[:2] + nn)), P(*(b[:2] - nn))], fill=255, outline=255)
    print("通道层障碍", n)
    return np.asarray(im) > 0, np.asarray(band) > 0


if __name__ == "__main__":
    g = np.load(os.path.join(T, "_grid.npz"))["block"]
    b, band = under()
    u = np.where(band, b, g)
    # 带子边缘：通道比地面低 0.4 米以上的地方两侧是墙，封住
    zz, xx = np.nonzero(band)
    kinds = np.repeat(np.repeat(D["kinds"] & 15, K, 0), K, 1).astype(np.uint8)
    ku = kinds.copy(); ku[band] = 1
    import scipy.ndimage as nd
    edge = nd.binary_dilation(band, iterations=2) & ~band
    ez, ex = np.nonzero(edge)
    X, Z = ex / K + X0, ez / K + Z0
    k = np.array([np.argmin((PASS[:, 0] - x) ** 2 + (PASS[:, 1] - z) ** 2) for x, z in zip(X, Z)])
    deep = height(X, Z) - PASS[k, 2] > .4
    u[ez[deep], ex[deep]] = True
    np.savez_compressed(os.path.join(T, "_grid2.npz"), g=g, u=u, kg=kinds, ku=ku, band=band)
    print(g.shape, u.mean(), band.sum() / 4, "平方米")
    x0, z0, x1, z1 = 100, -20, 520, 130
    im = np.zeros((*u.shape, 3), np.uint8); im[...] = [70, 90, 70]; im[ku == 1] = [150, 150, 158]; im[ku == 2] = [205, 190, 165]; im[u] = [20, 20, 20]
    Image.fromarray(im[(z0 - Z0) * K:(z1 - Z0) * K, (x0 - X0) * K:(x1 - X0) * K]).resize((1680, 600), 0).save(os.path.join(T, "_u.png"))
