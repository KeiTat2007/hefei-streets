"""东校区黄山路北门里草坪上的“科技未来”雕塑：60 周年校庆标志，淡蓝月牙弧托着镂空地球仪。
样子照 2021-07-20 的照片（http://www.ustcjz.cn/forum.php?mod=viewthread&tid=64766 ，真实较旧，只看不用），
位置照 2026-03-13 卫星图上停车场北边草坪里约 3 米宽的浅色小物；尺寸按照片比例估"""
import math
import numpy as np
from build import GRANITE
from hero import wallk, K

AT = (588.7, -260.4)
LAND = [(60, 30, 75, 180), (50, 40, 60, 140), (40, 45, 50, 130), (30, 50, 40, 120), (20, 72, 30, 118), (10, 75, 20, 108), (-20, 118, -14, 142), (-32, 116, -20, 152)]


def quads(o, Q, N, C):
    """一批两面都看得见的四边形"""
    P, M, T = [], [], []
    for q, n in zip(Q, N):
        for s in (1, -1):
            i = len(P)
            P += list(q)
            M += [np.asarray(n, float) * s] * 4
            nn = np.cross(np.subtract(q[2], q[0]), np.subtract(q[1], q[0]))
            f = np.dot(nn, n) * s >= 0
            T += [(i, i + 1, i + 2), (i, i + 2, i + 3)] if f else [(i, i + 2, i + 1), (i, i + 3, i + 2)]
    o.s.add('flat', np.array(P), np.array(M), np.array(P)[:, [0, 1]], T, C=C, at=AT)


def build(o):
    x, z = AT
    y = o.g.y1(x, z) + K
    o.s.box('facade', (x, y + .3, z), (3.5, .9, 1.5), 0, C=(.62, .60, .56), **wallk(GRANITE))
    o.solid((x, y + .3, z), (3.5, .9, 1.5))
    o.solid((x, y + 2.4, z), (2.6, 3.4, .9))
    y += .75
    # 地球仪：直径 2.7 米，地轴斜 23 度，正面朝南（停车场那边）
    c, r = np.array((x + .28, y + 2.25, z)), 1.35
    a = math.radians(23)

    def S(la, lo, q=r):
        la, lo = math.radians(la), math.radians(lo - 100)
        v = (math.cos(la) * math.sin(lo), math.sin(la), math.cos(la) * math.cos(lo))
        return c + q * np.array((v[0] * math.cos(a) + v[1] * math.sin(a), -v[0] * math.sin(a) + v[1] * math.cos(a), v[2]))
    Q, N = [], []

    def strip(f, n, w):
        for i in range(n):
            (p, d), (q, e) = f(i / n), f((i + 1) / n)
            for u, t in ((p, q),):
                Q.append([u - d * w, t - e * w, t + e * w, u + d * w])
                N.append(((u + t) / 2 - c) / r)
    for lo in range(0, 180, 20):
        def f(s, lo=lo):
            q = S(360 * s - 180, lo) if abs(360 * s - 180) <= 90 else S(math.copysign(180, 360 * s - 180) - (360 * s - 180), lo + 180)
            side = np.cross(S(0, lo + 90) - c, (0, 0, 0)) if False else (S(0, lo + 90) - c) / r
            return q, side
        strip(f, 20, .022)
    for la in (-60, -40, -20, 0, 20, 40, 60):
        ax = (S(90, 0) - c) / r

        def f(s, la=la):
            return S(la, 360 * s), ax * .9
        strip(f, 20, .022)
    quads(o, Q, N, (.74, .76, .78, .25))
    Q, N = [], []
    for la0, lo0, la1, lo1 in LAND:
        k = max(1, round((lo1 - lo0) / 22))
        for i in range(k):
            u, v = lo0 + (lo1 - lo0) * i / k, lo0 + (lo1 - lo0) * (i + 1) / k
            Q.append([S(la0, u, r + .02), S(la0, v, r + .02), S(la1, v, r + .02), S(la1, u, r + .02)])
            N.append((S((la0 + la1) / 2, (u + v) / 2) - c) / r)
    quads(o, Q, N, (.70, .73, .77, .2))
    # 月牙：底下宽，往左上收成一个尖，绕着球
    BL, n = (.42, .60, .76, .3), 18
    ring = []
    for i in range(n + 1):
        s = i / n
        t = math.radians(-62 - 184 * s)                             # 从右下绕过正下、左边到左上
        w = .10 + .62 * math.sin(math.pi * min(1, .28 + .72 * s)) ** 1.2 * (1 - .55 * s)
        d = .52 * (1 - .75 * s)
        e = np.array((math.cos(t), math.sin(t), 0))
        out = r + .10 + w * (1 + .1 * s) + (.40 * max(0, s - .8) / .2 if s > .8 else 0)
        inn = r + .06 + (.40 * max(0, s - .8) / .2 if s > .8 else 0)
        ring.append([c + e * inn + (0, 0, d / 2), c + e * out + (0, 0, d / 2), c + e * out - (0, 0, d / 2), c + e * inn - (0, 0, d / 2)])
    Q, N = [], []
    for A, B in zip(ring, ring[1:]):
        for j in range(4):
            q = [A[j], B[j], B[(j + 1) % 4], A[(j + 1) % 4]]
            m = np.mean(q, 0) - np.mean(A + B, 0)
            Q.append(q)
            N.append(m / max(np.linalg.norm(m), 1e-6))
    quads(o, Q, N, BL)
    o.s.box('flat', (x + .05, y + .25, z), (2.1, .75, .6), 0, C=BL)


def press(o):
    """中国科大出版社楼顶的红字（2020-09 照片，tid=62638）。哪一座楼是按照片先后推断的"""
    import layout as L
    from hero import sign
    b = min(L.BLD, key=lambda b: math.dist(np.mean(b['p'], 0), (118, 542)))
    q = np.array(b['p'], float)
    sign(o, 'press', (q[:, 0].max() - .3, b['ytop'] + 1.5, q[:, 1].mean()), (1, 0), 1.5, 11.5)
