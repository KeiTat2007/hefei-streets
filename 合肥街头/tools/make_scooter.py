# -*- coding: utf-8 -*-
"""自制电动车：沿车身中线放样。车头朝 +Z，配色号写在 UV2.x（见 scooter.gdshader 的调色板），0 号是车漆。
用法: python -X utf8 tools/make_scooter.py   输出 game/assets/cars/scooter.glb（near / mid / far / box / tail）"""
import math, os
import numpy as np
from scipy.interpolate import PchipInterpolator as PC
from make_people import Glb
from make_cars import Mesh, rbx, grid, normals, OUT

PAINT, BLACK, RUB, SEAT, ALU, CHR, LENS, RED, AMB, MIR, GREY, DASH, PLATE = range(13)


class M(Mesh):
    def put(s, P, F, N, p):
        k = len(s.V)
        s.add(P, F, N, rm=((p + .5) / 16, 0))


def sweep(m, st, n, k, p, e=2.5):
    """st=[(y,z,半宽,半厚)]，沿 YZ 平面里的曲线放样"""
    st = np.array(st, float)
    c = np.r_[0, np.cumsum(np.hypot(*np.diff(st[:, :2], axis=0).T))]
    t = np.linspace(0, c[-1], k)
    v = np.stack([PC(c, st[:, i])(t) for i in range(4)], 1)
    # 两头收圆
    ends = np.array([.0, .55, .85])
    hs = (v[0, 3] * .5, v[-1, 3] * .5)
    d0 = np.array([PC(c, st[:, i]).derivative()(np.array([0, c[-1]])) for i in (0, 1)]).T
    rows = [(*(v[0, :2] - d0[0] * hs[0] * (1 - f)), v[0, 2] * math.sqrt(1 - (1 - f) ** 2), v[0, 3] * math.sqrt(1 - (1 - f) ** 2)) for f in ends] + [tuple(r) for r in v] + \
           [(*(v[-1, :2] + d0[1] * hs[1] * (1 - f)), v[-1, 2] * math.sqrt(1 - (1 - f) ** 2), v[-1, 3] * math.sqrt(1 - (1 - f) ** 2)) for f in ends[::-1]]
    v = np.array(rows)
    T = np.gradient(v[:, :2], axis=0)
    T /= np.maximum(1e-9, np.hypot(*T.T))[:, None]
    a = 2 * np.pi * np.arange(n + 1) / n
    cx, cy = np.sign(np.cos(a)) * abs(np.cos(a)) ** (2 / e), np.sign(np.sin(a)) * abs(np.sin(a)) ** (2 / e)
    P = np.stack([v[:, 2:3] * cx, v[:, 0:1] - T[:, 1:2] * -1 * v[:, 3:4] * cy * 1.0, v[:, 1:2] - T[:, 0:1] * v[:, 3:4] * cy], -1).reshape(-1, 3)
    F = grid(len(v), n + 1)
    ar = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1)
    F = F[ar > 1e-10]
    N = normals(P, F)
    C = np.repeat(np.c_[np.zeros(len(v)), v[:, :2]], n + 1, 0)
    if ((P - C) * N).sum() < 0:
        F, N = F[:, ::-1], -N
    m.put(P, F, N, p)


def tube(m, pts, r, n, p):
    pts = np.array(pts, float)
    T = np.gradient(pts, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    a = 2 * np.pi * np.arange(n + 1) / n
    P, N = [], []
    for c, t in zip(pts, T):
        x = np.cross(t, (0, 0, 1) if abs(t[2]) < .9 else (1, 0, 0))
        x /= np.linalg.norm(x)
        y = np.cross(t, x)
        q = np.cos(a)[:, None] * x + np.sin(a)[:, None] * y
        P.append(c + q * r)
        N.append(q)
    P, N = np.concatenate(P), np.concatenate(N)
    F = grid(len(pts), n + 1)
    m.put(P, F, N, p)
    for i, s in ((0, -1), (len(pts) - 1, 1)):
        Q = np.vstack([pts[i:i + 1], P[i * (n + 1):(i + 1) * (n + 1)]])
        m.put(Q, [(0, j + 1, j + 2) for j in range(n)], np.repeat([T[i] * s], len(Q), 0), p)


def ring(m, prof, z, y, n, p):
    """绕车轴的旋转面 prof=[(x,r)]，自动朝外"""
    prof = np.array(prof, float)
    a = np.linspace(0, 2 * np.pi, n + 1)
    P = np.stack([np.repeat(prof[:, :1], n + 1, 1), prof[:, 1:] * np.cos(a), prof[:, 1:] * np.sin(a)], -1).reshape(-1, 3)
    F = grid(len(prof), n + 1)
    N = normals(P, F)
    if p == RUB:                                    # 轮胎：背向胎芯为外
        core = np.stack([P[:, 0] * 0, *(P[:, 1:] / np.linalg.norm(P[:, 1:], axis=1, keepdims=True) * (.225 - .05)).T], 1)
        N = N * np.sign(((P - core) * N).sum(1).sum() or 1)
    m.put(P + (0, y, z), F, N, p)


def box(m, c, s, r, p, q=1, R=None):
    P, F, N = rbx(c, s, r, q, R)
    m.put(P, F, N, p)


def rx(d):
    c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def wheel(m, z, q, motor):
    r, n = .225, (28, 14, 8)[2 - q]
    b = .046
    k = (8, 4, 3)[2 - q]
    A = np.linspace(-.62 * np.pi, .62 * np.pi, k)
    ring(m, [(b * math.sin(t), r - .05 + .05 * math.cos(t)) for t in A][::-1], z, r, n, RUB)
    ri = r - .05 + .05 * math.cos(.62 * np.pi)
    if q < 2:
        for s in (-1, 1):
            ring(m, [(s * .03, ri + .002), (s * .028, ri * .62)][::s], z, r, n, ALU if q == 0 else BLACK)
            ring(m, [(s * .031, ri * .62), (s * .036, .0)][::s], z, r, n, GREY if motor else ALU)
        return
    for s in (-1, 1):
        ring(m, [(s * .044, ri + .004), (s * .036, ri - .012), (s * .012, ri - .016)][::s], z, r, n, ALU)
        if motor:
            ring(m, [(s * .040, .118), (s * .050, .110), (s * .056, .05), (s * .062, .03), (s * .062, 0)][::s], z, r, n, GREY)
        else:
            ring(m, [(s * .036, .05), (s * .040, .042), (s * .040, 0)][::s], z, r, 12, ALU)
    ring(m, [(.040, .118), (-.040, .118)] if motor else [(.036, .05), (-.036, .05)], z, r, n, GREY if motor else ALU)
    r0 = .112 if motor else .045
    for i in range(6 if motor else 5):
        t = 2 * math.pi * i / (6 if motor else 5)
        c = (r0 + ri - .008) / 2
        R = np.array([[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]])
        P, F, N = rbx((0, 0, 0), (.034, ri - .008 - r0 + .02, .030), .008, 1, R)
        m.put(P + np.array([0, math.cos(t) * c + r, math.sin(t) * c + z]), F, N, ALU)
    if not motor and q == 2:
        ring(m, [(-.052, .095), (-.055, .095), (-.055, .055)][::-1], z, r, 24, CHR)
        box(m, (-.055, r + .075, z - .05), (.03, .05, .05), .01, RED)


def scooter(q):
    m = M()
    n, k = ((24, 15), (10, 6), (6, 4))[2 - q]
    sweep(m, [(.49, -.05, .115, .20), (.52, -.17, .152, .215), (.555, -.34, .165, .19), (.595, -.55, .152, .145), (.645, -.76, .115, .095), (.68, -.93, .06, .045)], n, k, PAINT)
    sweep(m, [(.735, -.03, .10, .035), (.755, -.15, .132, .055), (.765, -.32, .150, .058), (.782, -.47, .148, .060), (.812, -.58, .142, .060), (.818, -.76, .122, .050), (.81, -.88, .085, .032)], n, k, SEAT, 2.8)
    box(m, (0, .272, .15), (.30, .075, .56), .03, BLACK, 2 if q == 2 else 1)
    sweep(m, [(.25, .37, .14, .05), (.36, .465, .172, .055), (.50, .505, .192, .060), (.66, .485, .186, .060), (.80, .445, .150, .056), (.92, .405, .105, .052), (1.0, .375, .078, .050)], n, k, PAINT)
    a = np.radians(np.linspace(38, 158, 7))
    sweep(m, [(.225 + .268 * math.sin(t), .68 + .268 * math.cos(t), .066 * (1 - .25 * (i in (0, 6))), .013) for i, t in enumerate(a)], max(8, n // 2), max(5, k // 2 + 2), PAINT)
    sweep(m, [(1.0, .22, .075, .042), (1.012, .30, .125, .066), (1.012, .40, .136, .078), (.998, .48, .105, .062), (.985, .52, .06, .036)], n, max(5, k // 2), PAINT)
    wheel(m, .68, q, False)
    wheel(m, -.60, q, True)
    box(m, (0, .985, .507), (.150, .070, .045), .02, LENS, 1)
    box(m, (0, .69, -.955), (.17, .045, .035), .012, RED)
    box(m, (0, .50, -.955), (.20, .13, .006), .003, PLATE, 1, rx(-14))
    tn = (10, 6, 4)[2 - q]
    for s in (-1, 1):
        tube(m, [(s * .078, .225, .68), (s * .066, .60, .52)], .019, tn, ALU)
        tube(m, [(s * .02, 1.035, .24), (s * .23, 1.040, .235)], .014, tn, ALU)
        tube(m, [(s * .22, 1.040, .235), (s * .355, 1.036, .222)], .020, tn, RUB)
        if q == 0:
            continue
        tube(m, [(s * .17, 1.045, .25), (s * .225, 1.13, .25), (s * .262, 1.205, .242)][::1 if q == 2 else 2], .006, 5 if q == 2 else 3, BLACK)
        box(m, (s * .285, 1.240, .235), (.135, .088, .030), .015, BLACK, 2 if q == 2 else 1)
        if q == 1:
            continue
        box(m, (s * .285, 1.240, .2185), (.116, .070, .006), .003, MIR)
        box(m, (s * .150, .925, .425), (.055, .032, .05), .012, AMB)
        box(m, (s * .115, .655, -.915), (.05, .03, .045), .012, AMB)
        tube(m, [(s * .100, .27, -.60), (s * .112, .57, -.52)], .013, tn, CHR)
        tube(m, [(s * .103, .34, -.581), (s * .110, .52, -.533)], .024, tn, BLACK)
        box(m, (s * .083, .245, -.40), (.03, .05, .46), .012, BLACK)
        tube(m, [(s * .205, 1.036, .262), (s * .28, 1.032, .283), (s * .345, 1.028, .280)], .006, 5, ALU)
        tube(m, [(s * .085, .80, -.80), (s * .095, .842, -.90), (s * .085, .842, -1.06)], .010, 6, ALU)
    if q:
        tube(m, [(-.085, .842, -1.06), (.085, .842, -1.06)], .010, 6, ALU)
        box(m, (0, 1.075, .315), (.15, .022, .095), .008, BLACK, 1, rx(24))
        box(m, (0, .985, .497), (.19, .095, .04), .02, BLACK)
    if q == 2:
        sweep(m, [(.28, .335, .125, .03), (.40, .418, .155, .03), (.52, .452, .172, .03), (.66, .432, .166, .03), (.80, .395, .132, .03), (.92, .36, .09, .03)], n, max(6, k // 2), GREY)
        box(m, (0, .655, .375), (.21, .13, .07), .02, BLACK)
        box(m, (0, 1.083, .311), (.115, .014, .066), .004, DASH, 1, rx(24))
        box(m, (0, .742, .520), (.016, .17, .02), .006, LENS, 1, rx(13))
        box(m, (0, .56, -.93), (.10, .12, .03), .01, BLACK, 1, rx(-14))
        for i in range(5):
            box(m, (0, .312, -.03 + i * .085), (.22, .008, .035), .003, RUB)
        tube(m, [(-.08, .26, .02), (-.17, .015, -.05)], .010, 6, ALU)
        tube(m, [(0, .30, .54), (0, .20, .50)], .02, 6, BLACK)
    return m


def tail():
    m = M()
    box(m, (0, .975, -.93), (.36, .25, .33), .05, BLACK, 2)
    box(m, (0, 1.045, -.93), (.372, .016, .342), .006, GREY)
    box(m, (0, .985, -1.098), (.10, .03, .01), .004, RED)
    return m


def courier():
    m = M()
    box(m, (0, 1.075, -.97), (.45, .44, .46), .018, PAINT)
    box(m, (0, 1.285, -.97), (.462, .045, .472), .015, BLACK)
    for y in (.92,):
        box(m, (0, y, -.97), (.455, .030, .466), .004, PLATE)
    return m


if __name__ == "__main__":
    g = Glb()
    for nm, m in (("near", scooter(2)), ("mid", scooter(1)), ("far", scooter(0)), ("tail", tail()), ("box", courier())):
        P, N, U, C, V, F = m.cat()
        g.j["materials"].append(dict(name=nm))
        at = dict(POSITION=g.acc(P.astype(np.float32), "VEC3", 5126, 34962, True), NORMAL=g.acc(N.astype(np.float32), "VEC3", 5126, 34962), TEXCOORD_0=g.acc(U.astype(np.float32), "VEC2", 5126, 34962), TEXCOORD_1=g.acc(V.astype(np.float32), "VEC2", 5126, 34962))
        g.j["meshes"].append(dict(name=nm, primitives=[dict(attributes=at, indices=g.acc(F.astype(np.uint32).reshape(-1), "SCALAR", 5125, 34963), material=len(g.j["materials"]) - 1)]))
        g.j["nodes"].append(dict(name=nm, mesh=len(g.j["meshes"]) - 1))
        print(nm, len(F))
    g.j["scenes"][0]["nodes"] = list(range(len(g.j["nodes"])))
    g.save(os.path.join(OUT, "scooter.glb"))
