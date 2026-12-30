"""室内和地下空间：房间、隔墙、门洞、台阶。灯光在烘焙时算进顶点，游戏里不加实时灯。"""
import math
import numpy as np

# 表面种类，和 inner.gdshader 一致
PAINT, TILE, EPOXY, PANEL, WOOD, PVC, SLAT, ASPH, WTILE, CONC, CARPET, COURT, WATER, STONE, METAL = range(15)
WARM, COOL, DAY = (1.0, .90, .74), (.92, .97, 1.0), (1.0, .96, .88)


class Room:
    """一组互相照得到的面。lights: (x, y, z, 强度, 颜色)"""

    def __init__(s, o, amb=.16, mat='inner'):
        s.o, s.amb, s.mat = o, amb, mat
        s.L, s.F = [], []

    def lamp(s, x, y, z, i=6.0, c=COOL):
        s.L.append((x, y, z, i) + tuple(c))

    def quad(s, P, n, kind, col, uv=None, gloss=.0, h=3.0, step=2.0, glow=0.0):
        """P 四个角，绕一圈即可；n 朝向"""
        P = np.array(P, float)
        n = np.array(n, float)
        if np.dot(np.cross(P[3] - P[0], P[1] - P[0]), n) < 0:
            P = P[[0, 3, 2, 1]]
            uv = [uv[i] for i in (0, 3, 2, 1)] if uv else None
        if uv is None:
            a = np.abs(n)
            if a[1] > .7:
                uv = P[:, [0, 2]]
            elif a[0] > a[2]:
                uv = P[:, [2, 1]]
            else:
                uv = P[:, [0, 1]]
        uv = np.array(uv, float)
        nu = max(1, int(math.ceil(np.linalg.norm(P[1] - P[0]) / step)))
        nv = max(1, int(math.ceil(np.linalg.norm(P[3] - P[0]) / step)))
        u, v = np.meshgrid(np.arange(nu + 1) / nu, np.arange(nv + 1) / nv)
        w = np.stack([(1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v], -1).reshape(-1, 4)
        I = np.arange((nu + 1) * (nv + 1)).reshape(nv + 1, nu + 1)
        a, b, c, d = I[:-1, :-1].ravel(), I[:-1, 1:].ravel(), I[1:, 1:].ravel(), I[1:, :-1].ravel()
        T = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
        s.F.append((w @ P, n / np.linalg.norm(n), w @ uv, T, kind, h, tuple(col), gloss, glow))

    def flush(s):
        L = np.array(s.L, float).reshape(-1, 7)
        for P, n, uv, T, kind, h, col, gloss, glow in s.F:
            E = np.full((len(P), 3), s.amb)
            if len(L):
                d = L[None, :, :3] - (P + n * .05)[:, None]
                r2 = (d ** 2).sum(-1)
                r = np.sqrt(r2)
                c = np.clip((d @ n) / np.maximum(r, 1e-3), 0, 1) * .85 + .15
                E = E + ((L[None, :, 3] * c / (r2 + 1.2))[..., None] * L[None, :, 4:]).sum(1) * .32
            E = E / (1 + E * .35) + glow
            s.o.s.add(s.mat, P, n, uv, T, UV2=(kind, h), C=col, U0=np.concatenate([E, np.full((len(P), 1), gloss)], 1))
        s.F = []

    # ---- 常用形体，轴对齐 ----
    def floor(s, x0, z0, x1, z1, y, kind=TILE, col=(.8, .78, .74), gloss=.5, h=3.0):
        s.quad([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], (0, 1, 0), kind, col, gloss=gloss, h=h)

    def ceil(s, x0, z0, x1, z1, y, kind=PANEL, col=(.86, .86, .84)):
        s.quad([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], (0, -1, 0), kind, col)

    def face(s, side, at, u0, u1, y0, y1, kind, col, op=(), gloss=0.0, glow=0.0):
        """side: 墙在房间的哪一边。op 为洞 (u0,u1,y0,y1)（绝对高度）"""
        n = {'n': (0, 0, 1), 's': (0, 0, -1), 'w': (1, 0, 0), 'e': (-1, 0, 0)}[side]
        for a, b, c, d in cells(u0, u1, y0, y1, op):
            Q = [(a, d), (b, d), (b, c), (a, c)]
            P = [(u, y, at) if side in 'ns' else (at, y, u) for u, y in Q]
            s.quad(P, n, kind, col, uv=Q, gloss=gloss, glow=glow)

    def box(s, x0, y0, z0, x1, y1, z1, kind=PAINT, col=(.85, .85, .83), top=True, bottom=False, gloss=0.0, solid=False, glow=0.0):
        for sd, at, a, b in (('s', z0, x0, x1), ('n', z1, x0, x1), ('e', x0, z0, z1), ('w', x1, z0, z1)):
            s.face(sd, at, a, b, y0, y1, kind, col, gloss=gloss, glow=glow)
        for f, y, n in ((top, y1, 1), (bottom, y0, -1)):
            if f:
                s.quad([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], (0, n, 0), kind, col, gloss=gloss, glow=glow)
        if solid:
            s.o.solid(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0))

    def strip(s, x, z, y, lx, lz, i=5.0, c=COOL):
        """吸顶灯盘，灯强按面积"""
        s.o.s.box('glow_white' if c != WARM else 'glow_warm', (x, y - .03, z), (lx, .05, lz), 0, bottom=True, top=False)
        s.lamp(x, y - .25, z, i, c)


def cells(u0, u1, y0, y1, op):
    """矩形挖洞后剩下的小矩形"""
    op = [(max(a, u0), min(b, u1), max(c, y0), min(d, y1)) for a, b, c, d in op]
    op = [q for q in op if q[1] - q[0] > .01 and q[3] - q[2] > .01]
    U = sorted({u0, u1} | {v for q in op for v in q[:2]})
    for a, b in zip(U, U[1:]):
        if b - a < .005:
            continue
        m = (a + b) / 2
        y = y0
        for c, d in sorted((q[2], q[3]) for q in op if q[0] < m < q[1]):
            if c - y > .01:
                yield a, b, y, c
            y = max(y, d)
        if y1 - y > .01:
            yield a, b, y, y1


def partition(o, ax, at, u0, u1, y0, y1, op=(), th=.16, frame=(.42, .30, .20), col=True):
    """隔墙的碰撞和门窗套。ax='x' 墙沿 x 走、位于 z=at；'z' 反之"""
    def bx(a, b, c, d, w):
        q = ((a + b) / 2, (c + d) / 2, at) if ax == 'x' else (at, (c + d) / 2, (a + b) / 2)
        e = (b - a, d - c, w) if ax == 'x' else (w, d - c, b - a)
        return q, e
    if col:
        for a, b, c, d in cells(u0, u1, y0, y1, op):
            o.solid(*bx(a, b, c, d, th))
    for a, b, c, d in op:
        for q in ((a - .02, a + .05, c, d), (b - .05, b + .02, c, d), (a, b, d - .05, d + .02)) + (((a, b, c - .02, c + .03),) if c > y0 + .2 else ()):
            p, e = bx(*q, th + .08)
            o.s.box('flat', p, e, 0, bottom=True, C=tuple(frame) + (.5,))


def room(o, x0, z0, x1, z1, y, h, fl=(TILE, (.80, .78, .74), .5), wl=(PAINT, (.88, .87, .84)), cl=(PANEL, (.86, .86, .84)), op=None, dado=None, amb=.16, lamps=None, warm=False, mat='inner', skirt=True):
    """一间四方屋子，内表面缩进 0.08。op: {'n': [(u0,u1,y0,y1)]}，高度相对地面"""
    R = Room(o, amb, mat)
    i = .08
    op = {k: [(a, b, y + c, y + d) for a, b, c, d in v] for k, v in (op or {}).items()}
    R.floor(x0, z0, x1, z1, y, fl[0], fl[1], fl[2] if len(fl) > 2 else 0, h)
    R.ceil(x0, z0, x1, z1, y + h, *cl)
    for sd, at, a, b in (('n', z0 + i, x0, x1), ('s', z1 - i, x0, x1), ('w', x0 + i, z0, z1), ('e', x1 - i, z0, z1)):
        q = op.get(sd, [])
        if dado:
            R.face(sd, at, a, b, y, y + dado[2], dado[0], dado[1], q, gloss=.3)
            R.face(sd, at, a, b, y + dado[2], y + h, wl[0], wl[1], q)
        else:
            R.face(sd, at, a, b, y, y + h, wl[0], wl[1], q)
        if skirt:
            for c0, c1, *_ in cells(a, b, y, y + .1, q):
                m, l = (c0 + c1) / 2, c1 - c0
                at2 = at + (.012 if sd in 'nw' else -.012)
                o.s.box('flat', (m, y + .05, at2) if sd in 'ns' else (at2, y + .05, m), (l, .10, .02) if sd in 'ns' else (.02, .10, l), 0, C=(.22, .20, .19, .5))
    c = WARM if warm else COOL
    if lamps is None:
        nx, nz = max(1, round((x1 - x0) / 3.4)), max(1, round((z1 - z0) / 3.4))
        lamps = [(x0 + (x1 - x0) * (a + .5) / nx, z0 + (z1 - z0) * (b + .5) / nz) for a in range(nx) for b in range(nz)]
    for x, z in lamps:
        R.strip(x, z, y + h, 1.2, .3, 5.5, c)
    return R


def slab(o, x0, z0, x1, z1, y, th=.3):
    """楼板碰撞，顶面在 y"""
    o.solid(((x0 + x1) / 2, y - th / 2, (z0 + z1) / 2), (x1 - x0, th, z1 - z0))


def stairs(R, ax, a0, a1, b0, b1, y0, y1, col=(.72, .71, .68), kind=STONE, rail=True):
    """直跑楼梯：沿 ax 从 a0(低) 到 a1(高)，另一方向占 b0..b1"""
    o = R.o
    n = max(2, round(abs(y1 - y0) / .16))
    P = lambda a, y, b: (a, y, b) if ax == 'x' else (b, y, a)
    sg = 1 if a1 > a0 else -1
    N = (-sg, 0, 0) if ax == 'x' else (0, 0, -sg)
    S = (0, 0, 1) if ax == 'x' else (1, 0, 0)
    for i in range(n):
        u0, u1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        h0, h1 = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
        R.quad([P(u0, h1, b0), P(u1, h1, b0), P(u1, h1, b1), P(u0, h1, b1)], (0, 1, 0), kind, col, step=3)
        R.quad([P(u0, h0, b0), P(u0, h1, b0), P(u0, h1, b1), P(u0, h0, b1)], N, kind, tuple(v * .85 for v in col), step=3)
        for b, k in ((b0, -1), (b1, 1)):
            R.quad([P(u0, h1, b), P(u1, h1, b), P(u1, h1 - .42, b), P(u0, h1 - .42, b)], tuple(v * k for v in S), PAINT, (.84, .84, .82), step=3)
    q = np.array([P(a0, y0 - .3, b0), P(a1, y1 - .3, b0), P(a1, y1 - .3, b1), P(a0, y0 - .3, b1)], float)
    R.quad(q, tuple(np.array([0, -1.0, 0]) - np.array(N) * -.3), PAINT, (.8, .8, .78), step=3)
    e = .16 * sg          # 碰撞斜面，前后各放出一点
    A = [P(a0 - e, y0 - .01, b0), P(a1, y1, b0), P(a1, y1, b1), P(a0 - e, y0 - .01, b1)]
    o.col.append(np.array([A[0], A[1], A[2], A[0], A[2], A[3]], float))
    if rail:
        for b in (b0 + .04, b1 - .04):
            m = max(2, int(abs(a1 - a0) / .9))
            for i in range(m + 1):
                f = i / m
                p = P(a0 + (a1 - a0) * f, y0 + (y1 - y0) * f + .5, b)
                o.s.box('flat', p, (.035, 1.0, .035), 0, C=(.72, .73, .75, .25))
            p, r = np.array(P(a0, y0 + 1.0, b)), np.array(P(a1, y1 + 1.0, b))
            w = np.array(S, float) * .03
            o.s.quad('flat', *orient([p - w, r - w, r + w, p + w], (0, 1, 0)), n=(0, 1, 0), C=(.70, .71, .73, .25))
            for k in (-1, 1):
                d = np.array([0, .05, 0])
                o.s.quad('flat', *orient([p + w * k, r + w * k, r + w * k - d, p + w * k - d], np.array(S) * k), C=(.66, .67, .69, .25))
            t = .05
            G = [np.array(P(a0, y0, b)), np.array(P(a1, y1, b)), np.array(P(a1, y1 + 1.05, b)), np.array(P(a0, y0 + 1.05, b))]
            o.col.append(np.array([G[0], G[1], G[2], G[0], G[2], G[3]], float))


def orient(P, n):
    P = [np.asarray(p, float) for p in P]
    if np.dot(np.cross(P[3] - P[0], P[1] - P[0]), n) < 0:
        P = [P[0], P[3], P[2], P[1]]
    return [tuple(p) for p in P]


def window(o, side, at, u0, u1, y0, y1, th=.24, pane=.9, frame=(.30, .31, .32), glass=True, transom=.7, col=True):
    """真窗：窗框、玻璃、挡人的薄碰撞。side 是窗外朝向 n/s/e/w，at 为外墙面"""
    s = {'n': 1, 's': -1, 'w': 1, 'e': -1}[side]
    c = at + s * th * .5
    ns = side in 'ns'
    B = lambda u, y, d, eu, ey, ed, m='flat', **k: o.s.box(m, (u, y, c + d) if ns else (c + d, y, u), (eu, ey, ed) if ns else (ed, ey, eu), 0, **k)
    C = tuple(frame) + (.45,)
    m, w, h = (u0 + u1) / 2, u1 - u0, y1 - y0
    k = max(1, round(w / pane))
    for i in range(k + 1):
        B(u0 + w * i / k, (y0 + y1) / 2, 0, .06, h, .08, C=C)
    for y in (y0 + .03, y1 - .03) + ((y0 + h * transom,) if transom else ()):
        B(m, y, 0, w, .06, .08, bottom=True, C=C)
    if glass:
        B(m, (y0 + y1) / 2, 0, w, h, .02, 'glass', top=False)
    if col:
        o.solid((m, (y0 + y1) / 2, c) if ns else (c, (y0 + y1) / 2, m), (w, h, .1) if ns else (.1, h, w))
