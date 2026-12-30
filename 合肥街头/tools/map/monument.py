"""郭沫若广场和东校区的雕像、石碑、小亭。

广场的铺装、水池、花坛、台阶照 2026-03-13 卫星图量，配色和细部照学校三维地图 map.ustc.edu.cn（2026-12-23 查看）；
雕像和石碑照中国青年网 2026-09-08 的五张近照（news.youth.cn/jsxw/202609/t20260908_16858289.htm），尺寸按照片比例估。
人物网格由 tools/make_statue.gd 从 Rocketbox（MIT）摆姿势烤出来，只求端正，不求面貌相像。照片只看不用。"""
import math
import os
import numpy as np
import geo as G
import layout as L
from build import GRANITE, CONC, METAL
from hero import sign, frustum, wallk, K
from east import seg, Fr

E = L.E
BRONZE = (.085, .088, .085, .38)
RED = (.24, .075, .06, .8)
HERE = os.path.dirname(os.path.abspath(__file__))


def fig(o, name, c, y, h, yaw, C=BRONZE, ymin=-9):
    """人像：c 平面位置，y 脚底高，h 放大倍数，yaw=0 面朝南，ymin 以下不画（胸像）"""
    d = np.load(f'{HERE}/statues/{name}.npz')
    p, n, t = d['p'].astype(float), d['n'].astype(float), d['i']
    t = t[(p[t][:, :, 1] > ymin).any(1)]
    use, inv = np.unique(t, return_inverse=True)
    p, n, t = p[use], n[use], inv.reshape(-1, 3)
    cs, sn = math.cos(yaw), math.sin(yaw)
    R = np.array([[cs, 0, sn], [0, 1, 0], [-sn, 0, cs]])
    P = (p * h) @ R + np.array([c[0], y, c[1]])
    o.s.add('flat', P, n @ R, (0, 0), t, C=C, at=(c[0], c[1]))


def tube(o, a, b, ra, rb, C, sq=1.0, m=10, mat='flat', **k):
    """两头圆的锥形段；sq 压扁竖向"""
    a, b = np.array(a, float), np.array(b, float)
    w = b - a
    d = max(np.linalg.norm(w), 1e-6)
    w = w / d
    u = np.cross(w, (0, 1, 0)) if abs(w[1]) < .95 else np.cross(w, (1, 0, 0))
    u = u / np.linalg.norm(u)
    v = np.cross(u, w)
    R = [(-math.cos(q) * ra, math.sin(q) * ra) for q in np.linspace(0, math.pi / 2, 4)] + [(d + math.sin(q) * rb, math.cos(q) * rb) for q in np.linspace(0, math.pi / 2, 4)]
    P, N = [], []
    for i, (s, r) in enumerate(R):
        dr = (s, r) if i < 4 else (s - d, r)
        for j in range(m):
            q = math.tau * j / m
            e = u * math.cos(q) + v * math.sin(q) * sq
            P.append(a + w * s + e * r)
            nn = w * dr[0] / (ra if i < 4 else rb) + e * dr[1] / (ra if i < 4 else rb)
            N.append(nn / max(np.linalg.norm(nn), 1e-6))
    T = []
    for i in range(len(R) - 1):
        for j in range(m):
            q = [i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j]
            for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                nn = np.cross(P[t[2]] - P[t[0]], P[t[1]] - P[t[0]])          # Godot 正面顺时针
                T.append(t if np.dot(nn, N[t[0]] + N[t[1]] + N[t[2]]) >= 0 else t[::-1])
    o.s.add(mat, np.array(P), np.array(N), np.array(P)[:, [0, 1]], T, C=C, at=(a[0], a[2]), **k)


def ball(o, c, r, C, m=20, mat='flat', **k):
    P, N, T = [], [], []
    h = m // 2
    for i in range(h + 1):
        for j in range(m + 1):
            a, b = math.pi * i / h, math.tau * j / m
            n = (math.sin(a) * math.cos(b), math.cos(a), math.sin(a) * math.sin(b))
            N.append(n)
            P.append([c[q] + n[q] * r for q in range(3)])
            if i < h and j < m:
                q = i * (m + 1) + j
                T += [(q, q + 1, q + m + 2), (q, q + m + 2, q + m + 1)]
    t = T[m * 4]
    if np.dot(np.cross(np.subtract(P[t[2]], P[t[0]]), np.subtract(P[t[1]], P[t[0]])), N[t[0]]) < 0:
        T = [t[::-1] for t in T]
    o.s.add(mat, P, N, [(p[0], p[1]) for p in P], T, C=C, at=(c[0], c[2]), **k)


def disc(o, c, r, y0, y1, n, C, a0=0.0, layer=GRANITE):
    """多边形台子"""
    q = [(c[0] + r * math.cos(a0 + math.tau * i / n), c[1] + r * math.sin(a0 + math.tau * i / n)) for i in range(n)]
    for i in range(n):
        a, b = q[i], q[(i + 1) % n]
        w = math.dist(a, b)
        nn = ((a[0] + b[0]) / 2 - c[0], 0, (a[1] + b[1]) / 2 - c[1])
        Q = [(b[0], y1, b[1]), (a[0], y1, a[1]), (a[0], y0, a[1]), (b[0], y0, b[1])]
        l = math.hypot(nn[0], nn[2])
        if np.dot(np.cross(np.subtract(Q[3], Q[0]), np.subtract(Q[1], Q[0])), nn) < 0:
            Q = [Q[1], Q[0], Q[3], Q[2]]
        o.s.quad('facade', *Q, uv=((0, y1 - y0), (w, y1 - y0), (w, 0), (0, 0)), n=(nn[0] / l, 0, nn[2] / l), C=C, **wallk(layer))
    v, t = G.triangulate(G.pos(q))
    o.s.add('facade', [(x, y1, z) for x, z in v], (0, 1, 0), v, t, C=C, at=c, **wallk(layer))
    return q


def bull(o, F, y, s, C):
    """弓背低头往前顶的小牛。F(前, 侧) 给平面坐标，s 放大"""
    P = lambda f, l, h: (*F(f * s, l * s), y + h * s)
    q = lambda f, l, h: (P(f, l, h)[0], P(f, l, h)[2], P(f, l, h)[1])
    T = lambda a, b, ra, rb, **k: tube(o, q(*a), q(*b), ra * s, rb * s, C, **k)
    T((-.72, 0, .72), (-.15, 0, .80), .36, .38)                       # 臀、腰
    T((-.15, 0, .80), (.42, 0, .82), .38, .42)                        # 肚子到胸
    T((.05, 0, 1.02), (.45, 0, 1.08), .26, .30)                       # 肩峰突起
    T((.50, 0, .86), (.95, .06, .70), .32, .22)                       # 脖子往下压
    T((.95, .06, .70), (1.26, .12, .46), .20, .12)                    # 头
    for g in (-1, 1):
        T((1.00, .06 + g * .15, .80), (1.10, .06 + g * .34, .92), .055, .045, m=7)      # 角
        T((1.10, .06 + g * .34, .92), (1.24, .06 + g * .34, 1.02), .045, .015, m=7)
        T((.92, .05 + g * .16, .80), (.86, .05 + g * .34, .76), .05, .03, m=6)          # 耳
    for g, f in ((-1, 1.18), (1, .86)):                               # 前腿一前一后蹬
        T((.42, g * .24, .62), ((.42 + f) / 2 + .06, g * .28, .36), .17, .11, m=8)
        T(((.42 + f) / 2 + .06, g * .28, .36), (f, g * .28, .07), .10, .08, m=8)
    for g, f in ((-1, -1.18), (1, -.92)):                             # 后腿往后蹬直
        T((-.70, g * .22, .62), (-.86, g * .26, .38), .22, .12, m=8)
        T((-.86, g * .26, .38), (f, g * .27, .07), .11, .08, m=8)
    T((-1.02, 0, .86), (-1.12, .10, 1.06), .05, .04, m=6)             # 尾巴卷起
    T((-1.12, .10, 1.06), (-.96, .16, 1.14), .04, .05, m=6)


def slab(o, c, w, h, d, yaw, C, y=None, lean=0.0):
    y = o.g.y1(*c) + K if y is None else y
    frustum(o, 'flat', c, yaw, (w, d + lean), (w, d), y - .2, y + h, C=C)
    o.solid((c[0], y + h / 2, c[1]), (w, h, d + lean), yaw)
    return y


def guo(o):
    x, z = E.GUO
    y0 = o.g.y1(x, z + 4) + K
    y = y0 + .75
    ST = dict(C=(.60, .58, .53), **wallk(GRANITE))                    # 灰石高台，正面五级台阶，两边斜花坛
    o.s.box('facade', (x, y - .6, z - .7), (11.6, 1.2, 6.4), 0, **ST)
    o.solid((x, y - .5, z - .7), (11.6, 1.0, 6.4))
    zf = z + 2.5
    for i in range(5):
        h = y - .15 * i
        o.s.box('facade', (x, h - .4, zf + .2 + i * .4), (4.6, .8, .42), 0, **ST)
    o.col.append(np.array([(x - 2.3, y, zf), (x + 2.3, y, zf), (x + 2.3, y0, zf + 2.1), (x - 2.3, y, zf), (x + 2.3, y0, zf + 2.1), (x - 2.3, y0, zf + 2.1)], float))
    for s in (-1, 1):                                                 # 花坛：红、黄一排排
        frustum(o, 'flat', (x + s * 4.05, zf + 1.0), 0, (3.5, 2.1), (3.5, .3), y0 - .1, y - .05, C=(.10, .075, .05, .95))
        o.solid((x + s * 4.05, y0 + .25, zf + 1.0), (3.5, .7, 2.0))
        for i in range(5):
            for j in range(8):
                col = (2.6, 1.9, .25) if j in (3, 4) else (2.4, .28, .22)
                o.put('bush', x + s * 4.05 - 1.5 + j * .43, y - .22 - i * .15, zf + .2 + i * .4, i * 1.3 + j, (.52, .42, .50), col)
    BK = dict(C=(.05, .053, .058, .22))
    o.s.box('flat', (x, y + .06, z), (1.9, .32, 1.7), 0, **BK)
    o.s.box('flat', (x, y + .72, z), (1.42, 1.10, 1.20), 0, **BK)
    o.s.box('flat', (x, y + 1.36, z), (1.10, .20, .95), 0, C=BRONZE)
    o.solid((x, y + 1.6, z), (1.6, 3.2, 1.4))
    sign(o, 'm_guo', (x, y + .86, z + .615), (0, 1), .30)
    fig(o, 'guo', (x, z), y + 1.44, 1.42, 0)


def qian(o):
    x, z = E.QIAN
    y = o.g.y1(x, z) + K
    RG = dict(C=(.26, .07, .06, .25))
    o.s.box('flat', (x, y, z), (1.35, .30, 1.35), 0, **RG)
    o.s.box('flat', (x, y + .78, z), (.86, 1.30, .86), 0, **RG)
    o.s.box('flat', (x, y + 1.54, z), (1.04, .24, 1.04), 0, **RG)
    o.solid((x, y + 1.2, z), (1.1, 2.6, 1.1))
    sign(o, 'm_qian', (x, y + 1.06, z + .435), (0, 1), .22)
    sign(o, 'm_qian2', (x, y + .82, z + .435), (0, 1), .10)
    top = y + 1.66
    disc(o, (x, z + .02), .42, top, top + .10, 9, BRONZE)              # 没修平的底
    fig(o, 'qian', (x, z - .06), top - 1.02 * 1.18, 1.18, 0, ymin=1.02)


def star(o):
    """“中国科大星”黑石板：左边轨道图，右边星图。正文太小，不抄"""
    F = AX
    c = F(24.7, 0)
    yaw = AXY
    y = slab(o, c, 2.9, 1.45, .28, yaw, (.028, .029, .032, .16), lean=.22)
    n = (F(1, 0)[0] - F(0, 0)[0], F(1, 0)[1] - F(0, 0)[1])
    P = lambda u, h: (c[0] + n[1] * u + n[0] * .27, y + h, c[1] - n[0] * u + n[1] * .27)
    sign(o, 'm_star', P(-.92, 1.24), n, .20)

    def ln(a, b, w, C):
        A, B = P(*a), P(*b)
        d = math.dist(A, B)
        m = [(A[q] + B[q]) / 2 for q in range(3)]
        dx, dh = b[0] - a[0], b[1] - a[1]
        t = (dh / d * w / 2, -dx / d * w / 2)
        q = [P(a[0] - t[0], a[1] - t[1]), P(b[0] - t[0], b[1] - t[1]), P(b[0] + t[0], b[1] + t[1]), P(a[0] + t[0], a[1] + t[1])]
        for Q in (q, q[::-1]):
            if np.dot(np.cross(np.subtract(Q[3], Q[0]), np.subtract(Q[1], Q[0])), (n[0], 0, n[1])) > 0:
                o.s.quad('flat', *Q, n=(n[0], 0, n[1]), C=C)
    GD = (.62, .47, .22, .5)
    for r in (.13, .22, .33, .58):
        for i in range(20):
            a, b = math.tau * i / 20, math.tau * (i + 1) / 20
            ln((-.70 + r * math.cos(a), .78 + r * .5 * math.sin(a)), (-.70 + r * math.cos(b), .78 + r * .5 * math.sin(b)), .012, GD)
    for i in range(5):
        ln((.22 + i * .26, .62), (.22 + i * .26, 1.24), .010, (.6, .6, .6, .5))
    for i in range(4):
        ln((.22, .62 + i * .207), (1.26, .62 + i * .207), .010, (.6, .6, .6, .5))
    ln((.26, 1.16), (1.2, .72), .012, (.55, .20, .16, .5))


def motto(o):
    """校风碑：深灰石板，两行竖字；背面是校歌，只写歌名"""
    c, yaw = E.MOTTO, math.radians(46)
    y = o.g.y1(*c) + K
    o.s.box('flat', (c[0], y + .02, c[1]), (5.9, .36, .85), yaw, C=(.24, .06, .05, .4))
    slab(o, c, 5.3, 2.45, .34, yaw, (.075, .082, .09, .5), y + .15)
    n = (-math.sin(yaw), math.cos(yaw))                              # 正面朝西南，对着广场（推断）
    t = (n[1], -n[0])
    P = lambda u, h, s=1: (c[0] + t[0] * u + n[0] * .185 * s, y + h, c[1] + t[1] * u + n[1] * .185 * s)
    sign(o, 'm_xf1', P(1.65, 1.44), n, 1.95)
    sign(o, 'm_xf2', P(.95, 1.44), n, 1.95)
    sign(o, 'm_xf3', P(.10, 1.05), n, .85)
    sign(o, 'm_ge', P(0, 1.9, -1), (-n[0], -n[1]), .36)


def niu(o):
    """孺子牛：多边形石台，台上一个大圆球，两头小牛弓背往前顶；台外一圈矮篱（绿篱在 green.py）"""
    c = E.NIU
    y = o.g.y1(*c) + K
    ST = (.52, .50, .47)
    disc(o, c, 3.05, y - .3, y + 1.05, 14, ST, .11)
    disc(o, c, 3.15, y + 1.05, y + 1.15, 14, ST, .11)
    for r, h in ((2.9, 1.3), (2.35, 1.3), (1.6, 1.3)):
        o.solid((c[0], y + h / 2 - .1, c[1]), (r * 2, h, math.sqrt(max(.1, 3.05 ** 2 - (r * .97) ** 2)) * 2), 0)
    disc(o, (c[0] - .25, c[1] - .1), 1.95, y + 1.15, y + 1.38, 12, ST, .2)
    disc(o, (c[0], c[1] - .35), 1.25, y + 1.38, y + 1.66, 12, ST)
    f = (c[0], c[1] + 2.98)
    o.s.box('facade', (f[0], y + .55, f[1] + .06), (2.3, .78, .30), 0, C=ST, **wallk(GRANITE))
    sign(o, 'm_niu', (f[0], y + .56, f[1] + .225), (0, 1), .50)
    CC = (.21, .20, .185, .9)
    ball(o, (c[0] + .1, y + 2.55, c[1] - .35), 1.0, (.27, .26, .24, .9))
    o.solid((c[0], y + 2.3, c[1] - .2), (3.2, 2.4, 2.4), 0)
    for (px, pz), a in (((c[0] - .55, c[1] + .95), 14), ((c[0] + 1.35, c[1] - .75), -14)):
        F = Fr(px, pz, a)
        bull(o, F, y + 1.30 if a > 0 else y + 1.15, .98, CC)


# 广场轴线：北端 z≈71，南端 z≈122，往东偏 3.6°
AX = Fr(545.55, 96.5, 86.4)                       # u 朝南，v 朝西
AXY = math.radians(-3.6)


def pool(o, u0, u1, w, water):
    F = AX
    ys = [o.g.y1(*F(u, v)) for u in (u0, u1) for v in (-w / 2, w / 2)]
    y = max(ys) + K
    lo = min(ys) + K - .2
    m, d = (u0 + u1) / 2, u1 - u0
    for (u, v), (e, f) in (((u0, 0), (w + .7, .36)), ((u1, 0), (w + .7, .36)), ((m, -w / 2), (.36, d)), ((m, w / 2), (.36, d))):
        c = F(u, v)
        o.s.box('facade', (c[0], (lo + y + .38) / 2, c[1]), (e, y + .38 - lo, f), AXY, C=(.42, .16, .12), **wallk(GRANITE))
        o.solid((c[0], y + .1, c[1]), (e, .6, f), AXY)
    if not water:
        return
    q = [F(u0, w / 2), F(u0, -w / 2), F(u1, -w / 2), F(u1, w / 2)]
    o.s.quad('water', *[(a, y + .26, b) for a, b in q], uv=q, n=(0, 1, 0))
    c = F(m, 0)
    o.solid((c[0], y + .05, c[1]), (w, .4, d), AXY)
    for i in range(5):                                               # 池中一排白石块
        c = F(-18.3, (i - 2) * .85)
        o.s.box('facade', (c[0], y + .24, c[1]), (.5, .42, .5), AXY, C=(.86, .86, .84), **wallk(GRANITE))


def fan(o):
    """南头的扇形台：深色石板，浅色放射线"""
    c = E.FAN
    g = o.g
    n = 10
    W = lambda a, r: (c[0] + r * math.cos(a), c[1] - r * math.sin(a))
    for i in range(n):
        for r0, r1 in ((1.2, 3.8), (3.8, 6.4)):
            a, b = math.pi * i / n, math.pi * (i + 1) / n
            q = [W(a, r1), W(b, r1), W(b, r0), W(a, r0)]
            P = [(x, g.y1(x, z) + K + .02, z) for x, z in q]
            if np.cross(np.subtract(P[3], P[0]), np.subtract(P[1], P[0]))[1] < 0:
                P = P[::-1]
            o.s.quad('flat', *P, n=(0, 1, 0), C=(.10, .105, .115, .5))
    LT = (.70, .68, .62, .8)
    for i in range(n + 1):
        a = math.pi * i / n
        seg(o, W(a, 1.2), W(a, 6.4), .16, LT, .035)
    for r in (1.2, 3.8, 6.4):
        for i in range(20):
            seg(o, W(math.pi * i / 20, r), W(math.pi * (i + 1) / 20, r), .16, LT, .04)


def lantern(o, x, z):
    y = o.g.y1(x, z) + K
    BL = (.03, .032, .035, .4)
    tube(o, (x, y - .1, z), (x, y + 2.7, z), .055, .045, BL, m=8)
    tube(o, (x, y + 2.75, z), (x, y + 3.25, z), .17, .17, (.95, .72, .30, .5), m=10)
    for h in (2.72, 3.30):
        o.s.box('flat', (x, y + h, z), (.38, .05, .38), .4, C=BL, bottom=True)
    o.post.append((x, y, z, .12, 3))


def square(o):
    for u in (-22, -10, 3, 15):
        for s in (-1, 1):
            lantern(o, *AX(u, s * 7.7))
    guo(o)
    qian(o)
    motto(o)
    star(o)
    niu(o)
    pool(o, *E.POOL1, True)
    pool(o, *E.POOL2, False)
    F = AX
    for v in (-7.1, -2.95, 2.95, 7.1):                               # 铺装上的深红分格
        seg(o, F(-25, v), F(26, v), .18, RED, .018)
    for i in range(18):
        u = -25 + i * 3
        for s in (-1, 1):
            seg(o, F(u, s * 2.95), F(u, s * 7.1), .18, RED, .018)
        if not (E.POOL1[0] - .5 < u < E.POOL1[1] + .5 or E.POOL2[0] - .5 < u < E.POOL2[1] + .5):
            seg(o, F(u, -2.95), F(u, 2.95), .18, RED, .018)
    fan(o)
    x, z = E.FAN                                                      # 三根旗杆
    y = o.g.y1(x, z + 1.1) + K
    o.s.box('facade', (x, y + .1, z + 1.1), (4.6, .7, 1.0), AXY, C=(.36, .09, .07), **wallk(GRANITE))
    o.solid((x, y + .2, z + 1.1), (4.6, .5, 1.0), AXY)
    for i, h in ((-1, 9.4), (0, 10.4), (1, 9.4)):
        tube(o, (x + i * 1.6, y + .3, z + 1.1), (x + i * 1.6, y + h, z + 1.1), .075, .045, (.78, .79, .80, .25), m=8, mat='flat')
        o.post.append((x + i * 1.6, y, z + 1.1, .1, 3))
    c = E.STAR                                                        # 八角花坛的石沿
    r = E.STAR_R
    q = [(c[0] + r * math.cos(math.pi / 8 + math.pi / 4 * i), c[1] + r * math.sin(math.pi / 8 + math.pi / 4 * i)) for i in range(8)]
    for a, b in zip(q, q[1:] + q[:1]):
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        yw = math.atan2(b[1] - a[1], b[0] - a[0])
        o.s.box('facade', (m[0], o.g.y1(*m) + K + .1, m[1]), (math.dist(a, b) + .2, .5, .3), yw, C=(.70, .68, .63), **wallk(GRANITE))
        o.solid((m[0], o.g.y1(*m) + K + .1, m[1]), (math.dist(a, b), .5, .3), yw)
    shell(o)
    from east import pavilion                                         # 石榴园六角亭、4 号楼西北小园的木亭：只有学校三维地图能看到，位置按它换算
    for c, r, n, col in (((636.6, 28.7), 2.3, 6, (.10, .10, .11)), (E.WOODP, 1.9, 4, (.34, .16, .08))):
        y = o.g.y1(*c) + K
        disc(o, c, r * 1.35, y - .3, y + .12, 12, (.62, .60, .56))
        o.solid((c[0], y, c[1]), (r * 2, .2, r * 2))
        pavilion(o, c, y + .12, r, n, (0, 5) if n == 6 else (1, 3), col)      # 六角亭的小路在西边，西面敞开


def shell(o):
    """西湖北岸的三瓣白顶小亭（卫星图 (485,-102) 有白色弧形边；样子照学校三维地图）"""
    c = E.SHELL
    y = o.g.y1(*c) + K
    WT = (.88, .88, .86)
    for i in range(3):
        a = math.tau * i / 3 + .5
        q = (c[0] + 1.9 * math.cos(a), c[1] + 1.9 * math.sin(a))
        disc(o, q, 2.1, y + 2.75, y + 3.0, 14, WT, layer=5)
        v = [(q[0] + 2.1 * math.cos(math.tau * j / 14), q[1] + 2.1 * math.sin(math.tau * j / 14)) for j in range(14)]
        vv, t = G.triangulate(G.pos(v))
        o.s.add('facade', [(x, y + 2.75, z) for x, z in vv], (0, -1, 0), vv, [w[::-1] for w in np.asarray(t).reshape(-1, 3).tolist()], C=WT, at=q, **wallk(5))
        o.s.box('facade', (q[0], y + 1.4, q[1]), (.30, 2.9, .30), a, C=WT, **wallk(5))
        o.post.append((q[0], y, q[1], .2, 3))
