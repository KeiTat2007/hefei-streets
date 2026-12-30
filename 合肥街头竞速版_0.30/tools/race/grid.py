# -*- coding: utf-8 -*-
"""把碰撞数据栅格化：哪些格子车开得过去。输出 _grid.npz（0.5 米一格）供选赛道用。"""
import json, os, numpy as np
from PIL import Image, ImageDraw
H = os.path.dirname(os.path.abspath(__file__))
T = os.path.dirname(H)
D = np.load(os.path.join(T, "_map.npz"))
from mapdata import DATA
J = json.load(open(os.path.join(DATA, "world.json"), encoding="utf8"))
L = J["logic"]
X0, Z0, W, HH = -1296, -432, 2304, 1304
K = 2                                             # 每米几格
h = D["h"]


def height(x, z):
    u = np.clip((np.asarray(x, float) - X0) / 4, 0, h.shape[1] - 1.001)
    v = np.clip((np.asarray(z, float) - Z0) / 4, 0, h.shape[0] - 1.001)
    i, j = u.astype(int), v.astype(int)
    u, v = u - i, v - j
    a, b, c, d = h[j, i], h[j, i + 1], h[j + 1, i + 1], h[j + 1, i]
    return np.where(u > v, a + u * (b - a) + v * (c - b), a + v * (d - a) + u * (c - d))


def solid(d, q):
    """填面，再把每条边实打实描一遍：竖着的薄墙从上往下看只是一条线，PIL 填这种多边形会断断续续"""
    q = [(float(x), float(y)) for x, y in q]
    d.polygon(q, fill=255, outline=255)
    for a, b in zip(q, q[1:] + q[:1]):
        n = int(max(abs(a[0] - b[0]), abs(a[1] - b[1])) * 2) + 1
        d.point([(int(a[0] + (b[0] - a[0]) * i / n), int(a[1] + (b[1] - a[1]) * i / n)) for i in range(n + 1)], fill=255)


SOFT = {"cone", "crate", "carton", "monobloc", "aboard", "ybar", "boom", "bollard", "plantpot"}      # 轻的、本来就要撞开的，不算障碍


def knocks():
    """撞得动但会把车顶停的物件：路中间的护栏、灯杆、红绿灯、长椅、停着的单车……（gd.sh test --racetest=knocks 写出来的）"""
    return [q for q in json.load(open(os.path.join(T, "_knock.json"), encoding="utf8")) if q[0] not in SOFT]


def build():
    im = Image.new("L", (W * K, HH * K), 0)
    d = ImageDraw.Draw(im)
    P = lambda x, z: ((x - X0) * K, (z - Z0) * K)
    B = D["boxes"]
    g = height(B[:, 0], B[:, 2])
    for (x, y, z, sx, sy, sz, a), gy in zip(B, g):
        if y + sy / 2 < gy + .28 or y - sy / 2 > gy + 1.5:
            continue
        c, s = np.cos(a), np.sin(a)
        q = [P(x + c * u * sx / 2 - s * v * sz / 2, z + s * u * sx / 2 + c * v * sz / 2) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        solid(d, q)
    B = D["posts"]
    g = height(B[:, 0], B[:, 2])
    for (x, y, z, r, hh), gy in zip(B, g):
        if y + hh < gy + .28 or y > gy + 1.5:
            continue
        a, b = P(x - r, z - r), P(x + r, z + r)
        d.ellipse([*a, *b], fill=255)
        d.point([(int(a[0]), int(a[1])), (int(b[0]), int(b[1]))], fill=255)          # 细树干不到一格，椭圆会一个点都画不出来
    T_ = D["wall"]
    g = height(T_[:, :, 0].mean(1), T_[:, :, 2].mean(1))
    for t, gy in zip(T_, g):
        if t[:, 1].max() < gy + .3 or t[:, 1].min() > gy + 1.5:
            continue
        solid(d, [P(p[0], p[2]) for p in t])
    for k, x, y, z, hx, hz, ax, az in knocks():
        gy = height(x, z)
        if abs(y - gy) > 1.5: continue
        solid(d, [P(x + ax * u * hx - az * v * hz, z + az * u * hx + ax * v * hz) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    # 可活动范围以外
    m = Image.new("L", im.size, 0)
    dm = ImageDraw.Draw(m)
    for x0, z0, x1, z1 in L["plays"]:      # 左上角、右下角
        dm.rectangle([*P(x0, z0), *P(x1, z1)], fill=255)
    a = np.asarray(im).copy()
    a[np.asarray(m) == 0] = 255
    return a > 0


if __name__ == "__main__":
    b = build()
    np.savez_compressed(os.path.join(T, "_grid.npz"), block=b)
    print(b.shape, b.mean())
    kinds = D["kinds"] & 15
    col = np.array([[60, 60, 60], [150, 150, 158], [205, 190, 165], [90, 125, 70], [170, 110, 80], [60, 50, 70]], np.uint8)[kinds]
    col = np.repeat(np.repeat(col, K, 0), K, 1)
    col[b] = [20, 20, 20]
    im = Image.fromarray(col)
    d = ImageDraw.Draw(im)
    from PIL import ImageFont
    f = ImageFont.truetype("msyh.ttc", 26)
    for x in range(-1250, 1008, 50):
        d.line([((x - X0) * K, 0), ((x - X0) * K, HH * K)], fill=(255, 255, 0) if x % 100 == 0 else (110, 110, 60), width=1)
        for z in (-420, 0, 400):
            d.text(((x - X0) * K + 3, (z - Z0) * K), str(x), fill=(255, 255, 0), font=f)
    for z in range(-400, 872, 50):
        d.line([(0, (z - Z0) * K), (W * K, (z - Z0) * K)], fill=(0, 255, 255) if z % 100 == 0 else (60, 110, 110), width=1)
        for x in (-1290, -800, -330, 0, 500, 900):
            d.text(((x - X0) * K + 3, (z - Z0) * K), str(z), fill=(0, 255, 255), font=f)
    N = D["names"]
    for i, n in enumerate(L["names"]):
        m = (N == i) & (kinds == 1)
        if m.sum() > 150:
            zz, xx = np.nonzero(m)
            k = np.argmin((zz - np.median(zz)) ** 2 + (xx - np.median(xx)) ** 2)
            d.text((xx[k] * K, zz[k] * K), n, fill=(255, 60, 60), font=f)
    im.save(os.path.join(T, "_routes.png"))
