# -*- coding: utf-8 -*-
"""自制城市公交：圆角截面放样，车窗、车门、线路牌、灯画在贴图上。线路和标语是虚构的。车头朝 -Z，车门在 +X。
用法: python -X utf8 tools/make_bus.py   输出 game/assets/cars/bus.glb 和 bus_{a,n,m}.png、wheel_steel_48.glb"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
import make_cars as MC
from make_cars import Mesh, rbx, grid, normals, srgb, put, wheel, OUT, IMP
from make_people import Glb
from make_assets import BOLD
from make_scooter import tube as _tube

L, W, H, LOW, R, BASE = 5.25, 1.25, 3.05, .30, .48, 5.6
PX, SS = 150, 2
AW, AH = 2048, 1024
SIDE = {1: (4, 4), -1: (4, 512)}               # 左上角像素
ENDS = {-1: (1610, 4), 1: (1610, 512)}
SW = (1610, 990)                               # 纯漆面取样处


def font(px):
    return ImageFont.truetype(BOLD, int(px))


class Art:
    def __init__(s):
        k = SS
        s.col = Image.new("RGBA", (AW * k, AH * k), (128, 128, 128, 0))
        s.g = Image.new("L", (AW * k, AH * k), 0)              # 光亮
        s.e = Image.new("L", (AW * k, AH * k), 0)              # 发光
        s.cut = Image.new("L", (AW * k, AH * k), 255)
        s.h = Image.new("L", (AW * k, AH * k), 160)            # 高度
        s.d = [ImageDraw.Draw(i) for i in (s.col, s.g, s.e, s.cut, s.h)]

    def at(s, o, u, y):
        return (o[0] + u * PX) * SS, (o[1] + (H + .02 - y) * PX) * SS

    def rect(s, o, u0, y0, u1, y1, c, g=.5, r=0.0, e=0, h=None, w=None):
        a, b = s.at(o, u0, y1), s.at(o, u1, y0)
        bx = [min(a[0], b[0]), a[1], max(a[0], b[0]), b[1]]
        rr = r * PX * SS
        s.d[0].rounded_rectangle(bx, rr, fill=tuple(int(v) for v in c) + (255,))
        s.d[1].rounded_rectangle(bx, rr, fill=int(g * 255))
        s.d[2].rounded_rectangle(bx, rr, fill=int(e * 255))
        if h is not None:
            s.d[4].rounded_rectangle(bx, rr, fill=h)

    def line(s, o, pts, w=.012, c=(10, 10, 11), h=60):
        p = [s.at(o, *q) for q in pts]
        s.d[0].line(p, fill=c + (255,), width=max(1, int(w * PX * SS)))
        s.d[4].line(p, fill=h, width=max(1, int(w * PX * SS)))

    def text(s, o, u, y, t, size, c, e=0, mirror=False, anchor="mm"):
        f = font(size * PX * SS)
        p = s.at(o, u, y)
        s.d[0].text(p, t, font=f, fill=c + (255,), anchor=anchor)
        s.d[1].text(p, t, font=f, fill=140, anchor=anchor)
        if e:
            s.d[2].text(p, t, font=f, fill=int(e * 255), anchor=anchor)


def pane(a, o, u0, u1, y0, y1, rs, seats=True):
    """一块车窗：深色玻璃，能隐约看到座椅、扶手和人"""
    a.rect(o, u0, y0, u1, y1, (14, 17, 19), .90, .06, h=110)
    a.rect(o, u0 + .03, y0 + .03, u1 - .03, y1 - .03, (24, 31, 35), .95, .045)
    n = 48
    for i in range(n):
        f = i / (n - 1)
        ya, yb = y1 - .04 - (y1 - y0 - .08) * i / n, y1 - .04 - (y1 - y0 - .08) * (i + 1) / n
        c = np.array((74, 90, 102)) * (1 - f) ** 1.6 + np.array((22, 28, 31)) * (1 - (1 - f) ** 1.6)
        a.rect(o, u0 + .04, yb, u1 - .04, ya, c, .95)
    lo, hi = min(u0, u1), max(u0, u1)
    if seats:
        u = lo + .22
        while u < hi - .2:
            a.rect(o, u - .16, y0 + .03, u + .16, y0 + .42, (28, 52, 74), .6, .06)
            if rs.random() < .5:
                sk = (46, 38, 34)
                a.rect(o, u - .15, y0 + .22, u + .15, y0 + .52, [(52, 40, 44), (38, 48, 62), (60, 58, 52), (34, 34, 38)][rs.integers(4)], .6, .10)
                p = a.at(o, u, y0 + .62)
                q = .095 * PX * SS
                a.d[0].ellipse([p[0] - q * .85, p[1] - q * 1.15, p[0] + q * .85, p[1] + q * 1.15], fill=sk + (255,))
                a.d[0].pieslice([p[0] - q * .95, p[1] - q * 1.3, p[0] + q * .95, p[1] + q * .7], 180, 360, fill=(16, 14, 14, 255))
            u += .74
    for u in np.arange(lo + .5, hi, 1.1):
        a.rect(o, u - .013, y0 + .03, u + .013, y1 - .03, (150, 118, 26), .7)


def side(a, sx):
    o = SIDE[sx]
    rs = np.random.default_rng(5 + sx)
    U = (lambda z: L - z) if sx > 0 else (lambda z: L + z)        # 从外面看：右侧车头在右，左侧车头在左
    # 腰线以下的色带
    a.rect(o, U(-L), .30, U(L), .50, (38, 40, 43), .35)
    for i in range(60):
        f = i / 59
        z = -L + .6 + f * (2 * L - .6)
        y = .62 + .52 * f ** 2.2
        a.rect(o, U(z), y, U(z + .19), y + .10 + .20 * f, (226, 228, 226), .8)
    a.rect(o, U(-L), 2.60, U(L), 2.66, (226, 228, 226), .8)
    # 窗带
    a.rect(o, U(-L + .02), 1.20, U(L - .25), 2.60, (12, 13, 14), .86, .08, h=140)
    doors = [(-4.62, -3.46), (-.35, 1.0)] if sx > 0 else []
    z = -4.62 if sx > 0 else -5.05
    first = True
    while z < L - .5:
        d = next((q for q in doors if q[0] - .12 < z < q[1] + .1), None)
        if d:
            z = d[1] + .10
            continue
        nx = min([q[0] - .10 for q in doors if q[0] > z] + [L - .36])
        n = max(1, round((nx - z) / 1.42))
        w = (nx - z) / n
        for i in range(n):
            pane(a, o, U(z + w * i + .035), U(z + w * (i + 1) - .035), 1.27 if not (first and sx < 0 and i == 0) else 1.05, 2.53, rs, not (first and sx < 0 and i == 0))
        first = False
        z = nx + .05
    for d0, d1 in doors:
        a.rect(o, U(d0 - .05), .36, U(d1 + .05), 2.60, (14, 14, 15), .7, .04, h=70)
        m = (d0 + d1) / 2
        for q0, q1 in ((d0, m - .012), (m + .012, d1)):
            a.rect(o, U(q0), .40, U(q1), 2.52, (28, 29, 31), .6, .03, h=120)
            pane(a, o, U(q0 + .07), U(q1 - .07), .62, 2.44, rs, False)
            a.rect(o, U((q0 + q1) / 2 - .012), 1.0, U((q0 + q1) / 2 + .012), 1.7, (196, 150, 20), .8)
    # 分缝、检修门、轮眉
    for q in (-2.0, .0, 1.5, 4.05) if sx < 0 else (-3.2, 1.25, 1.6, 4.05):
        a.line(o, [(U(q), .36), (U(q), 1.18)])
    a.line(o, [(U(-L), .52), (U(L), .52)], .010)
    a.rect(o, U(4.25), .62, U(4.95), 1.05, (30, 32, 34), .3, .02, h=80)
    for i in range(7):
        a.line(o, [(U(4.28), .67 + i * .055), (U(4.92), .67 + i * .055)], .02, (12, 12, 13))
    for q in (-3.9, -1.4, 1.3, 3.8):
        a.rect(o, U(q - .06), .545, U(q + .06), .585, (214, 110, 10), .9, .01)
    a.text(o, U(-1.6 if sx < 0 else -1.2), 2.80, "城市公交", .20, (236, 238, 236))
    a.text(o, U(2.2), 2.80, "8 路　校园环线", .18, (236, 238, 236))
    if sx > 0:
        a.rect(o, U(-3.38), 2.30, U(-2.25), 2.50, (6, 6, 6), .9, .02)
        a.text(o, U(-2.815), 2.40, "8 校园环线", .15, (255, 150, 20), 1)
    for zc in (-BASE / 2, BASE / 2):
        c = a.at(o, U(zc), R)
        for r, f, dr in ((.625, 22, 0), (.565, 0, 3)):
            q = r * PX * SS
            bx = [c[0] - q, c[1] - q, c[0] + q, c[1] + q]
            if dr == 0:
                a.d[0].ellipse(bx, fill=(f, f, f, 255))
                a.d[1].ellipse(bx, fill=80)
            else:
                a.d[3].ellipse(bx, fill=0)


def ends(a):
    rs = np.random.default_rng(3)
    # 车头
    o = ENDS[-1]
    U = lambda x: W + x * -1                                   # 从前面看，车的右侧(+X)在左
    a.rect(o, U(-W), .30, U(W), .52, (38, 40, 43), .35)
    a.rect(o, U(-1.17), .98, U(1.17), 2.90, (10, 11, 12), .90, .14, h=130)
    for i in range(68):
        f = i / 67
        a.rect(o, U(-1.09), 2.44 - 1.36 * (i + 1) / 68, U(1.09), 2.44 - 1.36 * i / 68, np.array((92, 108, 120)) * (1 - f) ** 1.5 + np.array((22, 27, 30)) * (1 - (1 - f) ** 1.5), .96)
    a.rect(o, U(-.92), 1.08, U(-.30), 1.52, (18, 19, 20), .6, .08)                  # 仪表台
    a.rect(o, U(-.86), 1.42, U(-.40), 1.86, (58, 78, 104), .6, .12)                 # 司机
    p = a.at(o, U(-.63), 1.98)
    q = .10 * PX * SS
    a.d[0].ellipse([p[0] - q * .85, p[1] - q * 1.15, p[0] + q * .85, p[1] + q * 1.15], fill=(96, 74, 62, 255))
    a.d[0].pieslice([p[0] - q * .95, p[1] - q * 1.3, p[0] + q * .95, p[1] + q * .7], 180, 360, fill=(16, 14, 14, 255))
    a.rect(o, U(-1.0), 2.52, U(1.0), 2.82, (5, 5, 5), .9, .03)
    a.text(o, U(.70), 2.67, "8", .27, (255, 150, 20), 1)
    a.text(o, U(-.18), 2.67, "校园环线", .22, (255, 150, 20), 1)
    for s in (-1, 1):
        a.line(o, [(U(s * .12), 1.05), (U(s * .85), 1.30)], .022, (8, 8, 8), 220)
        a.rect(o, U(s * 1.16), .66, U(s * .66), .90, (16, 17, 18), .92, .07, h=110)
        for x, r in ((.80, .080), (1.0, .080)):
            c = a.at(o, U(s * x), .78)
            for rr, cc, e in ((r, (150, 156, 162), 0), (r * .72, (236, 242, 250), 1)):
                k = rr * PX * SS
                a.d[0].ellipse([c[0] - k, c[1] - k, c[0] + k, c[1] + k], fill=cc + (255,))
                a.d[2].ellipse([c[0] - k, c[1] - k, c[0] + k, c[1] + k], fill=int(255 * e))
                a.d[1].ellipse([c[0] - k, c[1] - k, c[0] + k, c[1] + k], fill=245)
        a.rect(o, U(s * 1.14), .60, U(s * .70), .635, (232, 130, 14), .9, .01)
    a.rect(o, U(-.52), .60, U(.52), .92, (20, 21, 22), .4, .04, h=100)
    for i in range(5):
        a.rect(o, U(-.48), .64 + i * .055, U(.48), .66 + i * .055, (120, 124, 128), .98)
    # 车尾
    o = ENDS[1]
    U = lambda x: W + x
    a.rect(o, U(-W), .30, U(W), .52, (38, 40, 43), .35)
    a.rect(o, U(-1.02), 1.62, U(1.02), 2.62, (12, 13, 14), .88, .10, h=120)
    pane(a, o, U(-.95), U(.95), 1.68, 2.44, rs, False)
    a.rect(o, U(-.34), 2.46, U(.34), 2.80, (5, 5, 5), .9, .03)
    a.text(o, U(0), 2.63, "8", .28, (255, 150, 20), 1)
    a.rect(o, U(-.86), .98, U(.86), 1.50, (30, 32, 34), .3, .03, h=90)
    for i in range(8):
        a.line(o, [(U(-.82), 1.03 + i * .06), (U(.82), 1.03 + i * .06)], .024, (12, 12, 13))
    for s in (-1, 1):
        a.rect(o, U(s * 1.18), .78, U(s * .98), 1.62, (22, 10, 10), .9, .05, h=110)
        a.rect(o, U(s * 1.16), 1.30, U(s * 1.0), 1.58, (200, 14, 10), .94, .04, e=.9)
        a.rect(o, U(s * 1.16), 1.08, U(s * 1.0), 1.27, (226, 120, 12), .94, .04)
        a.rect(o, U(s * 1.16), .82, U(s * 1.0), 1.05, (200, 14, 10), .94, .04, e=.9)
    a.text(o, U(0), .82, "车辆转弯　注意避让", .10, (236, 238, 236))


def section(n=6):
    """右半边开始绕一圈的圆角矩形 (x,y)"""
    P = []
    for cx, cy, r, a0 in ((W, LOW, .05, -90), (W, H, .22, 0), (-W, H, .22, 90), (-W, LOW, .05, 180)):
        for t in np.linspace(0, 90, n):
            a = math.radians(a0 + t)
            P.append((cx - math.copysign(r, cx) + r * math.cos(a), (cy + r if cy == LOW else cy - r) + r * math.sin(a)))
        if a0 == -90:
            P += [(W, y) for y in np.linspace(LOW + .3, H - .5, 5)]
        if a0 == 90:
            P += [(-W, y) for y in np.linspace(H - .5, LOW + .3, 5)]
    return np.array(P + P[:1])


def body():
    S = section()
    c = np.array([0, (H + LOW) / 2])
    st = [(.0, .0, 0), (.0, .45, 0), (.012, .78, 0), (.04, .90, 0), (.09, .945, 0), (.17, .975, 0), (.30, .994, 0), (.48, 1, 0)]
    rows = []
    for sg in (-1, 1):
        q = [((S - c) * k + c, sg * (L - d)) for d, k, _ in st]
        rows += q if sg < 0 else q[::-1]
        if sg < 0:
            rows += [(S, z) for z in np.linspace(-L + 1.2, L - 1.2, 8)]
    P = np.array([[(x, y, z) for x, y in s] for s, z in rows])
    y = P[..., 1]
    P[..., 2] += np.where(P[..., 2] < -L + .6, np.clip(y - 1.05, 0, None) * .11, 0)
    P[..., 2] -= np.where(P[..., 2] > L - .6, np.clip(y - 1.55, 0, None) * .06, 0)
    m = len(S)
    P = P.reshape(-1, 3)
    F = grid(len(rows), m)
    ar = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1)
    F = F[ar > 1e-9]
    N = normals(P, F)
    if ((P - (0, 1.6, 0)) * N).sum() < 0:
        F, N = F[:, ::-1], -N
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    fn /= np.linalg.norm(fn, axis=1, keepdims=True)
    k = np.where(abs(fn[:, 0]) > .62, np.where(fn[:, 0] > 0, 0, 1), np.where(abs(fn[:, 2]) > .55, np.where(fn[:, 2] < 0, 2, 3), 4))
    me = Mesh()
    for c_ in range(5):
        f = F[k == c_]
        u, inv = np.unique(f, return_inverse=True)
        p = P[u]
        v = H + .02 - p[:, 1]
        if c_ < 2:
            o = SIDE[1 if c_ == 0 else -1]
            uv = np.stack([o[0] + (L - p[:, 2] if c_ == 0 else L + p[:, 2]) * PX, o[1] + v * PX], 1)
        elif c_ < 4:
            o = ENDS[-1 if c_ == 2 else 1]
            uv = np.stack([o[0] + (W - p[:, 0] if c_ == 2 else W + p[:, 0]) * PX, o[1] + v * PX], 1)
        else:
            uv = np.repeat([[SW[0] + 8, SW[1] + 8]], len(p), 0)
        me.add(p, inv.reshape(-1, 3), N[u], uv / (AW, AH))
    return me


def trim():
    m = Mesh()
    blk, dk = srgb(.05, .05, .052), srgb(.10, .10, .105)

    def b(c, s, r, C, rm, q=1):
        P, F, N = rbx(c, s, r, q)
        m.add(P, F, N, C=C, rm=rm)
    b((0, .72, 0), (1.90, .76, 2 * L - .5), .03, blk, (.95, 0))
    b((0, .30, 0), (2.30, .06, 2 * L - .3), .02, blk, (.95, 0))
    b((0, H + .07, -.6), (1.75, .26, 2.9), .08, srgb(.80, .81, .81), (.45, 0), 2)
    for i in range(6):
        b((0, H + .205, -1.7 + i * .42), (1.3, .012, .10), .004, dk, (.7, .3))
    b((0, H + .02, 3.1), (1.2, .12, .9), .05, srgb(.80, .81, .81), (.45, 0))
    for s in (-1, 1):
        for q in ([(s * 1.02, 2.62, -L + .20), (s * 1.24, 2.66, -L - .16), (s * 1.34, 2.52, -L - .24)],):
            t = _T()
            _tube(t, q, .022, 6, 0)
            m.add(t.P[0], t.F[0], t.N[0], C=blk, rm=(.5, 0))
        b((s * 1.34, 2.26, -L - .24), (.20, .46, .12), .045, blk, (.45, 0), 2)
        b((s * 1.34, 2.26, -L - .176), (.165, .42, .008), .003, srgb(.62, .66, .70), (.05, 1))
    return m


class _T(Mesh):
    def put(s, P, F, N, p):
        s.add(P, F, N)


def main():
    a = Art()
    side(a, 1), side(a, -1), ends(a)
    col = np.asarray(a.col.resize((AW, AH), Image.LANCZOS)).astype(np.uint8)
    g, e, cut = [np.asarray(i.resize((AW, AH), Image.LANCZOS)) for i in (a.g, a.e, a.cut)]
    h = ndimage.gaussian_filter(np.asarray(a.h.resize((AW, AH), Image.LANCZOS)).astype(float) / 255, 1.0)
    gy, gx = np.gradient(h)
    k = 3.2
    n = np.stack([-gx * k, gy * k, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    Image.fromarray(col, "RGBA").save(os.path.join(OUT, "bus_a.png"))
    Image.fromarray(((n * .5 + .5) * 255).round().astype(np.uint8)).save(os.path.join(OUT, "bus_n.png"))
    Image.fromarray(np.stack([np.zeros_like(g), np.maximum(g, 0), e, cut], -1), "RGBA").save(os.path.join(OUT, "bus_m.png"))
    for s in "anm":
        q = os.path.join(OUT, f"bus_{s}.png")
        if not os.path.exists(q + ".import"):
            open(q + ".import", "w", newline="\n").write(IMP % (f"bus_{s}.png", 1 if s == "n" else 2))
    G = Glb()
    print(put(G, "car", [("shell", body()), ("trim", trim())]))
    G.j["scenes"][0]["nodes"] = [0]
    G.j.pop("skins", None)
    G.save(os.path.join(OUT, "bus.glb"))
    print(wheel(R, "steel"))


if __name__ == "__main__":
    main()
