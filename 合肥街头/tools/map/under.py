"""地下：中校区—东校区下穿通道、学生公寓地下车库；通道旁的老水塔。"""
import math
import random
import numpy as np
import geo as G
import layout as L
from build import fq, BLANK, CURTAIN, PLASTER, GRANITE, CONC as B_CONC, PAINT as B_PAINT
from inner import *
import inner as I
import relief
from hero import sign, frustum, boom, booth, wallk

K = L.KERB
STEEL = (.72, .73, .75, .25)
SLAB, SKIRT, BLACK = (.80, .75, .69), (.42, .47, .53), (.055, .052, .055)      # 米灰花岗石、灰蓝踢脚、黑石条
YEL, BLK = (.90, .62, .05), (.055, .055, .06)


def strip3(o, mat, A, B, up, **k):
    """两条三维折线之间的带子，朝 up 一侧可见"""
    for i in range(len(A) - 1):
        P = I.orient([A[i], A[i + 1], B[i + 1], B[i]], up if not callable(up) else up(i))
        l = math.dist(A[i], A[i + 1])
        o.s.quad(mat, *P, **k)


def tri2(o, P):
    a, b, c, d = P
    o.col.append(np.array([a, b, c, a, c, d], float))


# ---------- 下穿通道 ----------
def passage(o):
    g = o.g
    q = L.PASS_Q                       # [(x, z)] 每 3 米一点
    ys, cum = L.pass_prof(g), G.cum(q)
    N = G.normals(q)[1]
    a0, a1 = L.PASS_A, L.PASS_B        # 有顶的一段，里程
    n = len(q)
    P = lambda i, lat, y: (q[i][0] + N[i][0] * lat, y, q[i][1] + N[i][1] * lat)
    HW, CW, WK = L.PASS_HW, 4.3, .16
    cov = [a0 - 1e-6 <= cum[i] and cum[i + 1] <= a1 + 1e-6 for i in range(n - 1)]
    T = Room(o, .20)
    for i in range(n):
        if a0 - 1 <= cum[i] <= a1 + 1 and i % 2 == 0:
            for lat in (-5.0, 5.0):
                x, _, z = P(i, lat, 0)
                T.lamp(x, ys[i] + 4.3, z, 7.5, (.93, .97, 1.0))
    for v, d in ((a0, -1), (a1, 1)):
        i = int(np.argmin(np.abs(cum - v)))
        x, _, z = P(max(0, min(n - 1, i + d)), 0, 0)
        T.lamp(x, ys[i] + 3.0, z, 34, DAY)
    H = L.PASS_H
    for i in range(n - 1):
        j = i + 1
        y0, y1 = ys[i], ys[j]
        t = np.array([q[j][0] - q[i][0], 0, q[j][1] - q[i][1]])
        t /= np.linalg.norm(t)
        s0, s1 = cum[i], cum[j]
        m = [np.array([N[i][0], 0, N[i][1]]) * k for k in (1, -1)]
        road = [P(i, -CW, y0), P(j, -CW, y1), P(j, CW, y1), P(i, CW, y0)]
        tri2(o, road)
        if cov[i]:
            T.quad(road, (0, 1, 0), ASPH, (.17, .175, .18), uv=[(-CW, s0), (-CW, s1), (CW, s1), (CW, s0)])
        else:
            o.s.quad('ground', *I.orient(road, (0, 1, 0)), uv=[(p[0], p[2]) for p in I.orient(road, (0, 1, 0))], n=(0, 1, 0), UV2=(1.0, s0), U0=(1, CW, 0, 0))
        # 中间一条黄实线带道钉，两边白线
        for lat, w, c in ((0, .15, (.80, .58, .10)), (-CW + .56, .10, (.80, .80, .78)), (CW - .56, .10, (.80, .80, .78))):
            Q = [P(i, lat - w / 2, y0 + .012), P(j, lat - w / 2, y1 + .012), P(j, lat + w / 2, y1 + .012), P(i, lat + w / 2, y0 + .012)]
            if cov[i]:
                T.quad(Q, (0, 1, 0), PAINT, c)
            else:
                o.s.quad('mark', *I.orient(Q, (0, 1, 0)), n=(0, 1, 0), C=c + (.8,))
        o.s.box('flat', (q[i][0], y0 + .02, q[i][1]), (.12, .03, .12), math.atan2(t[2], t[0]), C=(.78, .79, .80, .3))
        at = lambda f, lat, dy: tuple(a * (1 - f) + b * f for a, b in zip(P(i, lat, y0 + dy), P(j, lat, y1 + dy)))
        for k, mm in ((1, m[0]), (-1, m[1])):
            inn = tuple(-mm)
            # 路缘黄黑相间，缘边一条排水篦子，人行台浅灰石板
            Q = [P(i, k * CW, y0 + WK), P(j, k * CW, y1 + WK), P(j, k * CW, y1), P(i, k * CW, y0)]
            W = [P(i, k * CW, y0 + WK), P(j, k * CW, y1 + WK), P(j, k * HW, y1 + WK), P(i, k * HW, y0 + WK)]
            tri2(o, W)
            sl = [P(i, k * CW, y0 + WK), P(j, k * CW, y1 + WK), P(j, k * (CW - .34), y1 - .004), P(i, k * (CW - .34), y0 - .004)]
            tri2(o, sl)

            def lay(R, nn, c, gr=.6):
                if cov[i]:
                    T.quad(R, nn, PAINT, c)
                else:
                    o.s.quad('flat', *I.orient(R, nn), n=nn, C=tuple(c) + (gr,))
            for f in range(6):
                a, b, c = f / 6, (f + 1) / 6, (YEL, BLK)[(i * 6 + f) // 2 % 2]
                lay([at(a, k * CW, WK), at(b, k * CW, WK), at(b, k * CW, 0), at(a, k * CW, 0)], inn, c)
                lay([at(a, k * CW, WK + .006), at(b, k * CW, WK + .006), at(b, k * (CW + .13), WK + .006), at(a, k * (CW + .13), WK + .006)], (0, 1, 0), c)
            lay([at(0, k * (CW - .05), .010), at(1, k * (CW - .05), .010), at(1, k * (CW - .43), .010), at(0, k * (CW - .43), .010)], (0, 1, 0), (.035, .036, .04))
            for f in range(8):
                a, b = (f + .30) / 8, (f + .62) / 8
                lay([at(a, k * (CW - .08), .018), at(b, k * (CW - .08), .018), at(b, k * (CW - .40), .018), at(a, k * (CW - .40), .018)], (0, 1, 0), (.17, .175, .18))
            if cov[i]:
                T.quad(W, (0, 1, 0), TILE, (.60, .59, .57), gloss=.10, h=H)
            else:
                o.s.quad('ground', *I.orient(W, (0, 1, 0)), uv=[(p[0], p[2]) for p in I.orient(W, (0, 1, 0))], n=(0, 1, 0), U0=(4, 0, 0, 0))
            # 侧墙
            if cov[i]:
                h0, h1 = y0 + H, y1 + H
                ch = .45
                lo = [P(i, k * (HW - .02), y0 + WK), P(j, k * (HW - .02), y1 + WK), P(j, k * (HW - .02), y1 + WK + .38), P(i, k * (HW - .02), y0 + WK + .38)]
                T.quad(lo, inn, STONE, SKIRT, uv=[(s0, 0), (s1, 0), (s1, .4), (s0, .4)], gloss=.1)
                up = [P(i, k * HW, y0 + WK + .36), P(j, k * HW, y1 + WK + .36), P(j, k * HW, h1 - ch), P(i, k * HW, h0 - ch)]
                e = 1.62                                                          # 石板约 1.0×0.5
                T.quad(up, inn, WTILE, SLAB, uv=[(s0 / e, 0), (s1 / e, 0), (s1 / e, (H - ch) / e), (s0 / e, (H - ch) / e)], gloss=.2)
                T.quad([P(i, k * HW, h0 - ch), P(j, k * HW, h1 - ch), P(j, k * (HW - ch), h1), P(i, k * (HW - ch), h0)], tuple(np.array(inn) - (0, 1, 0)), I.CONC, (.66, .67, .69))
                tri2(o, [P(i, k * HW, h0), P(j, k * HW, h1), P(j, k * HW, y1 - .5), P(i, k * HW, y0 - .5)])
            elif (q[i][0] + q[j][0]) / 2 < 461.6:             # 东端接上郭沫若路，路口处不砌墙
                e0, e1 = max(g.y1(*P(i, k * HW, 0)[::2]) + K, y0 + WK), max(g.y1(*P(j, k * HW, 0)[::2]) + K, y1 + WK)
                r = .32                                   # 石材压顶，上面是铁栏杆
                a, b = (P(i, k * HW, 0), P(j, k * HW, 0))
                Q = [P(i, k * HW, e0 + r), P(j, k * HW, e1 + r), P(j, k * HW, y1), P(i, k * HW, y0)]
                Qo = I.orient(Q, inn)
                uv = [(s0 if abs(p[0] - Q[0][0]) + abs(p[2] - Q[0][2]) < 1e-6 or abs(p[0] - Q[3][0]) + abs(p[2] - Q[3][2]) < 1e-6 else s1, p[1] + 12) for p in Qo]         # 石板缝全程水平，不跟着坡错开
                o.s.quad('facade', *Qo, uv=uv, n=inn, UV2=(GRANITE, 0), C=(.86, .79, .71), U0=(BLANK, 3, 3, .5))
                tri2(o, [P(i, k * HW, e0 + r + .5), P(j, k * HW, e1 + r + .5), P(j, k * HW, y1 - .3), P(i, k * HW, y0 - .3)])
                Q = [P(i, k * (HW + .3), e0 + r), P(j, k * (HW + .3), e1 + r), P(j, k * (HW + .3), e1 - .4), P(i, k * (HW + .3), e0 - .4)]
                o.s.quad('facade', *I.orient(Q, tuple(mm)), uv=((s0, 2), (s1, 2), (s1, .6), (s0, .6)), n=tuple(mm), UV2=(GRANITE, 0), C=(.80, .78, .73), U0=(BLANK, 3, 3, .5))
                Q = [P(i, k * (HW - .06), e0 + r), P(j, k * (HW - .06), e1 + r), P(j, k * (HW + .36), e1 + r), P(i, k * (HW + .36), e0 + r)]
                o.s.quad('flat', *I.orient(Q, (0, 1, 0)), n=(0, 1, 0), C=(.80, .79, .75, .7))
                Q = [P(i, k * (HW - .06), e0 + r), P(j, k * (HW - .06), e1 + r), P(j, k * (HW - .06), e1 + r - .14), P(i, k * (HW - .06), e0 + r - .14)]
                o.s.quad('flat', *I.orient(Q, inn), n=inn, C=(.74, .73, .69, .7))
                o.s.quad('flat', *I.orient([P(i, k * (HW - .02), y0 + WK), P(j, k * (HW - .02), y1 + WK), P(j, k * (HW - .02), y1 + WK + .38), P(i, k * (HW - .02), y0 + WK + .38)], inn), n=inn, C=SKIRT + (.5,))
                rail = (.13, .14, .15, .5)
                yw = math.atan2(t[2], t[0])
                top = lambda f, dy: tuple(a * (1 - f) + b * f for a, b in zip(P(i, k * (HW + .15), e0 + r + dy), P(j, k * (HW + .15), e1 + r + dy)))
                L_ = s1 - s0
                for dy in (.10, .80):
                    for f in (.25, .75):
                        c = top(f, dy)
                        o.s.box('flat', c, (L_ / 2 + .03, .045, .045), yw, C=rail)
                for f in range(16):
                    c = top((f + .5) / 16, .45)
                    o.s.box('flat', c, (.018, .76, .018), yw, top=False, C=rail)
        if cov[i]:
            ce = [P(i, -(HW - .45), y0 + H), P(j, -(HW - .45), y1 + H), P(j, HW - .45, y1 + H), P(i, HW - .45, y0 + H)]
            T.quad(ce, (0, -1, 0), I.CONC, (.70, .71, .73))
            tri2(o, [P(i, -HW, y0 + H), P(j, -HW, y1 + H), P(j, HW, y1 + H), P(i, HW, y0 + H)])
            sh = [P(i, -HW - 1, y0 + H + .5), P(j, -HW - 1, y1 + H + .5), P(j, HW + 1, y1 + H + .5), P(i, HW + 1, y0 + H + .5)]
            o.s.quad('shade', *I.orient(sh, (0, 1, 0)), n=(0, 1, 0))
            for k in (-1, 1):          # 顶上两条连续灯带
                L0, L1 = P(i, k * 5.2, y0 + H - .05), P(j, k * 5.2, y1 + H - .05)
                yaw = math.atan2(t[2], t[0])
                o.s.box('glow_white', ((L0[0] + L1[0]) / 2, (L0[1] + L1[1]) / 2, (L0[2] + L1[2]) / 2), (math.dist(L0, L1) + .03, .07, .22), yaw, bottom=True, top=False)
    # ---- 侧墙：浮雕、黑石条、灯箱，一组 14.4 米 ----
    def pt(k, s, y, d):
        """k 哪侧墙，里程 s，离路面 y，离墙 d → 坐标、朝路法线"""
        (x, z), t = G.at(q, s)
        nx, nz = -t[1] * k, t[0] * k
        return (x + nx * (HW - d), float(np.interp(s, cum, ys)) + y, z + nz * (HW - d)), (-nx, -nz), t

    def plate(k, sa, sb, ya, yb, d, kind, col, gloss=.0, uvk=1.0):
        m = max(1, int(math.ceil((sb - sa) / 1.5)))
        for i in range(m):
            u, v = sa + (sb - sa) * i / m, sa + (sb - sa) * (i + 1) / m
            (A, n, _), (B, _, _), (C, _, _), (D, _, _) = pt(k, u, ya, d), pt(k, v, ya, d), pt(k, v, yb, d), pt(k, u, yb, d)
            T.quad([A, B, C, D], (n[0], 0, n[1]), kind, col, uv=[(u * uvk, ya * uvk), (v * uvk, ya * uvk), (v * uvk, yb * uvk), (u * uvk, yb * uvk)], gloss=gloss)

    def carve(art, k, s0, y0, d0, emit, level=None, lo=.5, hi=.62):
        """把浮雕贴到墙上：看墙的人右手边是 u 的方向"""
        for Pt, n, Tr, tone in relief.mesh(art):
            V = []
            for u, v, d in Pt:
                p_ = pt(k, s0 + art.w - u if k > 0 else s0 + u, y0 + v, d0 + d)[0]
                V.append(p_ if level is None else (p_[0], level + y0 + v, p_[2]))      # level：整幅放平，不跟着坡斜
            # 洞里的光是预先算好的，很平；按斜边朝向自己加明暗，图案才看得出来
            tone = tone * (lo + hi * max(0, n[0] * -.36 + n[1] * .78 + n[2] * .51))
            _, nn, t = pt(k, s0 + (art.w - Pt[0][0] if k > 0 else Pt[0][0]), 0, 0)
            r_ = (-t[0], -t[1]) if k > 0 else t                         # 墙面上“向右”
            N3 = np.array((r_[0] * n[0] + nn[0] * n[2], n[1], r_[1] * n[0] + nn[1] * n[2]))
            V = np.array(V, float)
            Tr = np.array(Tr, int).reshape(-1, 3)
            if len(Tr) and np.dot(np.cross(V[Tr[0][2]] - V[Tr[0][0]], V[Tr[0][1]] - V[Tr[0][0]]), N3) < 0:
                Tr = Tr[:, [0, 2, 1]]
            emit(V, N3 / np.linalg.norm(N3), Tr, tone)

    def stone(V, n, Tr, tone):
        T.F.append((V, n, V[:, [0, 1]], Tr, PAINT, H, tuple(v * tone for v in (.76, .84, .82)), .0, 0.0))

    def copper(V, n, Tr, tone):
        o.s.add('flat', V, n, (0, 0), Tr, C=tuple(v * tone for v in (.66, .42, .13)) + (.38,))
    pitch = 14.45
    cnt = int((a1 - a0 - 3) / pitch)
    off = (a1 - a0 - cnt * pitch) / 2
    k_ = 0
    for g_ in range(cnt):
        for k in (1, -1):
            s0 = a0 + off + g_ * pitch
            plate(k, s0 + .4, s0 + 9.5, 1.18, 2.98, .05, PAINT, (.16, .20, .21))              # 深色细框
            plate(k, s0 + .45, s0 + 9.45, 1.23, 2.93, .085, PAINT, (.36, .43, .425), .05)     # 青灰石底
            carve(relief.panel(k_ % 6), k, s0 + .45, 1.23, .085, stone)
            for u in (10.0, 12.95):                                                           # 黑石条
                plate(k, s0 + u, s0 + u + 1.0, WK + .36, H - .47, .035, WTILE, BLACK, .3, 1 / 1.62)
            c, n, t = pt(k, s0 + 11.98, 2.05, .07)                                            # 灯箱
            yw = math.atan2(t[1], t[0])
            o.s.box('flat', (c[0] - n[0] * .03, c[1], c[2] - n[1] * .03), (1.72, 1.42, .12), yw, C=(.62, .63, .65, .3))
            sign(o, 'mural%d' % (k_ % 4), (c[0] + n[0] * .06, c[1], c[2] + n[1] * .06), n, 1.30, 1.62, mat='signlit')
            c, n, t = pt(k, s0 + 9.72, 2.75, .02)
            o.s.box('glow_green', c, (.34, .15, .05), yw, top=False)
            k_ += 1
    # 东口外墙的铜浮雕：左墙（南）大旗，右墙（北）曲谱
    for art, k in ((relief.flag()[0], 1), (relief.song()[0], -1)):
        s0 = a1 + 1.6
        base = float(np.interp(s0 + art.w / 2, cum, ys))
        carve(art, k, s0, .62, .02, copper, base, .74, .5)
    T.flush()
    # 两个洞口：银灰铝板框、黑底红字电子屏
    for v, d, key in ((a0, 1, 'led_e'), (a1, -1, 'led_w')):
        i = int(np.argmin(np.abs(cum - v)))
        t = np.array(G.at(q, float(cum[i]))[1])
        nn = (-t[0] * d, -t[1] * d)              # 朝洞外
        e = (-N[i][1], N[i][0]); e = e if e[0] * nn[0] + e[1] * nn[1] > 0 else (-e[0], -e[1])
        nn = e                                   # 和门脸平行，牌子才不会斜插进墙里
        yaw = math.atan2(N[i][1], N[i][0])
        top = max(g.y1(*P(i, w, 0)[::2]) for w in (-HW, 0, HW)) + K + 1.1
        lo = ys[i] + H
        c = (q[i][0] + nn[0] * .3, q[i][1] + nn[1] * .3)
        o.s.box('flat', (c[0], (top + lo) / 2 - .05, c[1]), (2 * HW + .5, top - lo + .1, .9), yaw, bottom=True, C=(.70, .725, .75, .32))
        o.s.box('flat', (c[0], top + .05, c[1]), (2 * HW + .6, .10, 1.0), yaw, C=(.60, .62, .64, .4))
        o.solid((c[0], (top + lo) / 2 + .3, c[1]), (2 * HW + .5, top - lo + .6, .9), yaw)
        ux, uz = math.cos(yaw), math.sin(yaw)
        hh = min(1.35, top - lo - .55)
        ww = 2 * HW - 2.6
        F = lambda u, y, dd: (c[0] + ux * u + nn[0] * dd, y, c[1] + uz * u + nn[1] * dd)
        ym = (top + lo) / 2 - .02
        for u in (-HW + .55, HW - .55):                                  # 铝板分缝
            o.s.box('flat', F(u - math.copysign(.55, u), ym, .455), (.03, top - lo, .02), yaw, C=(.36, .38, .40, .5))
        o.s.box('flat', F(0, ym, .47), (ww + .24, hh + .24, .06), yaw, bottom=True, C=(.58, .60, .62, .3))
        o.s.box('flat', F(0, ym, .50), (ww, hh, .05), yaw, bottom=True, C=(.02, .02, .025, .25))
        sign(o, key, F(0, ym, .54), nn, hh * .94, ww - .2, mat='signlit')
        n_ = int(2 * HW / .19)                                            # 门脸顶上的铁栏杆
        for u in range(n_ + 1):
            o.s.box('flat', F(-HW + u * .19, top + .50, 0), (.018, .80, .018), yaw, top=False, C=(.13, .14, .15, .5))
        for dy in (.16, .90):
            o.s.box('flat', F(0, top + dy, 0), (2 * HW, .045, .045), yaw, C=(.13, .14, .15, .5))
    o.under.append(dict(k='pass', a=round(a0, 1), b=round(a1, 1), hw=HW, h=H, line=[[round(p[0], 2), round(p[1], 2), round(float(v), 2)] for p, v in zip(q, ys)]))


# ---------- 地下车库 ----------
def garage(o):
    g = o.g
    x0, z0, x1, z1 = L.GAR
    y, H = L.GAR_Y, L.GAR_H
    rx0, rx1, rz0, rz1 = L.GAR_RAMP
    top = lambda z: float(np.interp(z, L.RAMP_Z, L.ramp_y(g)))
    rng = random.Random(7)
    R = Room(o, .15)
    XS = [x0 + 1.9 + 8.1 * i for i in range(int((x1 - x0 - 3) / 8.1) + 1)]
    ZS = [z0 + 5.4 + 8.1 * i for i in range(int((z1 - z0 - 6) / 8.1) + 1)]
    R.floor(x0, z0, x1, z1, y, EPOXY, (.22, .38, .33), .55, H)
    R.ceil(x0, z0, x1, z1, y + H, CONC, (.80, .80, .78))
    I.slab(o, x0, z0, x1, z1, y)
    o.solid(((x0 + x1) / 2, y + H + .15, (z0 + z1) / 2), (x1 - x0, .3, z1 - z0))
    o.s.quad('shade', (x0 - 1, y + H + .4, z0 - 1), (x1 + 1, y + H + .4, z0 - 1), (x1 + 1, y + H + .4, z1 + 1), (x0 - 1, y + H + .4, z1 + 1), n=(0, 1, 0))
    mouth = [(rx0, rx1, y, y + H)]
    for sd, at, a, b in (('n', z0, x0, x1), ('s', z1, x0, x1), ('w', x0, z0, z1), ('e', x1, z0, z1)):
        op = mouth if sd == 'n' else []
        R.face(sd, at, a, b, y, y + 1.1, PAINT, (.90, .90, .88), op)
        R.face(sd, at, a, b, y + 1.1, y + 1.3, PAINT, (.86, .62, .10), op)
        R.face(sd, at, a, b, y + 1.3, y + H, PAINT, (.88, .88, .86), op)
        for c0, c1, c2, c3 in I.cells(a, b, y - .3, y + H, op):
            o.wallcol((c0, at), (c1, at), c2, c3) if sd in 'ns' else o.wallcol((at, c0), (at, c1), c2, c3)
    # 坡道口朝库内一侧以外的洞壁由坡道自己画
    lanes = []
    for i, x in enumerate(XS):
        for j, z in enumerate(ZS):
            if rx0 - .6 < x < rx1 + .6 and z < z0 + 7:
                continue
            w = .62
            R.box(x - w / 2, y, z - w / 2, x + w / 2, y + 1.2, z + w / 2, PAINT, (.86, .64, .10) if (i + j) % 2 else (.88, .88, .86), top=False)
            R.box(x - w / 2, y + 1.2, z - w / 2, x + w / 2, y + H - .4, z + w / 2, PAINT, (.90, .90, .88), top=False)
            o.s.box('flat', (x, y + .08, z), (w + .03, .16, w + .03), 0, C=(.05, .05, .05, .6))
            o.solid((x, y + H / 2, z), (w, H, w))
            for sg in (-1, 1):
                sign(o, 'gz%s' % 'ABCDEF'[min(5, i // 2)], (x, y + 1.95, z + sg * (w / 2 + .012)), (0, sg), .5)
    for z in ZS:
        R.box(x0, y + H - .42, z - .2, x1, y + H, z + .2, CONC, (.78, .78, .76), top=False, bottom=True)
    for x in XS[::2]:
        for k in range(len(ZS)):
            zz = (ZS[k] + (ZS[k + 1] if k + 1 < len(ZS) else z1)) / 2
            R.strip(x + 4.0, zz, y + H - .30, .12, 1.4, 11, COOL)
    for z in (ZS[0] - 3, ZS[2] + 1.2, ZS[-2] + 1.0):
        for d, r, c in ((0, .10, (.60, .06, .05, .5)), (.35, .13, (.62, .64, .66, .3)), (-.45, .22, (.66, .68, .70, .35))):
            o.s.box('flat', ((x0 + x1) / 2, y + H - .62, z + d), (x1 - x0, r * 1.6, r * 1.6), 0, bottom=True, C=c)
    # 车位：每跨三个，中间留车道
    M = lambda a, b, c, d, col=(.85, .85, .83): R.quad([(a, y + .012, b), (c, y + .012, b), (c, y + .012, d), (a, y + .012, d)], (0, 1, 0), PAINT, col, step=9)
    o.slots = []
    rows = [(z0 + .4, 1), (ZS[2] - .1, -1), (ZS[2] + .1, 1), (ZS[4] + 5.6, -1) if len(ZS) > 5 else None, (z1 - .4, -1)]
    cols = [(.86, .86, .85), (.08, .08, .09), (.45, .46, .48), (.75, .76, .78), (.40, .06, .06), (.10, .16, .30), (.30, .24, .18), (.05, .06, .07), (.55, .62, .60)]
    for r in rows:
        if not r:
            continue
        zz, d = r
        for i in range(len(XS) - 1):
            for k in range(3):
                cx = XS[i] + .45 + (k + .5) * 2.4
                a, b = sorted((zz, zz + d * 5.2))
                if rx0 - 3 < cx < rx1 + 3 and b < z0 + 9 or any(abs(cx - lx) < 3.6 and min(b, max(lz + 2.1, lz + kk * 4.2)) > max(a, min(lz - 2.1, lz + kk * 4.2)) for lx, lz, kk in L.LIFT_B1):
                    continue
                M(cx - 1.24, a, cx - 1.14, b)
                M(cx + 1.14, a, cx + 1.24, b)
                M(cx - 1.2, zz + (0 if d > 0 else -.1), cx + 1.2, zz + (.1 if d > 0 else 0))
                for s_ in (-.55, .55):
                    o.s.box('flat', (cx + s_, y + .06, zz + d * .55), (.5, .11, .14), 0, C=(.75, .60, .05, .7))
                yaw = 0.0 if d < 0 else math.pi
                if rng.random() < .62 and len(o.slots) > 2 or len(o.slots) > 9 and rng.random() < .5:
                    o.put('pcar%d' % rng.randrange(3), cx, y, (a + b) / 2, yaw, 1, rng.choice(cols))
                    o.solid((cx, y + .75, (a + b) / 2), (1.8, 1.4, 4.5))
                else:
                    o.slots.append((round(cx, 2), round((a + b) / 2, 2), round(yaw, 3)))
    for z in ((ZS[1] + ZS[0]) / 2 + 1.5, (ZS[3] + ZS[4]) / 2):
        for x in np.arange(x0 + 8, x1 - 6, 16):
            for a, b, c, d in ((x - 1.6, z - .08, x + .6, z + .08),):
                M(a, b, c, d)
            R.quad([(x + .6, y + .012, z - .4), (x + 1.7, y + .012, z), (x + 1.7, y + .012, z), (x + .6, y + .012, z + .4)], (0, 1, 0), PAINT, (.85, .85, .83), step=9)
    for x, z, key, n in ((x0 + .03, (z0 + z1) / 2, 'p_out', (1, 0)), (x1 - .03, z0 + 20, 'p_out', (-1, 0)), (x1 - .03, z1 - 14, 'p_lift', (-1, 0))):
        sign(o, key, (x, y + 2.4, z), n, .7)
    # 坡道
    L.LAMPS = []
    zs = L.RAMP_Z
    yr = L.ramp_y(g)
    ST = Room(o, .18)
    for z in np.arange(L.RAMP_COV, rz1, 4.0):
        ST.lamp((rx0 + rx1) / 2, top(z) + 2.8, z, 6.5)
    ST.lamp((rx0 + rx1) / 2, top(L.RAMP_COV) + 2.2, L.RAMP_COV - 1, 22, DAY)
    for i in range(len(zs) - 1):
        za, zb, ya, yb = zs[i], zs[i + 1], yr[i], yr[i + 1]
        Q = [(rx0, ya, za), (rx1, ya, za), (rx1, yb, zb), (rx0, yb, zb)]
        tri2(o, Q)
        cv = za >= L.RAMP_COV - 1e-6
        n = (0, 1, -(yb - ya) / (zb - za))
        n = (0, 1.0, .12)
        c = (.34, .15, .12)
        if cv:
            ST.quad(Q, (0, 1, 0), CONC, (.46, .24, .20))
        else:
            o.s.quad('ground', *I.orient(Q, (0, 1, 0)), uv=[(p[0], p[2]) for p in I.orient(Q, (0, 1, 0))], n=(0, 1, 0), C=(1.5, .62, .52), U0=(1, 0, 0, 0))
        for k in range(int(round((zb - za) / 1.0))):       # 防滑条
            zz = za + (k + .5) * (zb - za) / max(1, round((zb - za) / 1.0))
            yy = ya + (yb - ya) * (zz - za) / (zb - za)
            o.s.box('flat', ((rx0 + rx1) / 2, yy + .006, zz), (rx1 - rx0 - .8, .012, .1), 0, C=(.62, .52, .10, .8))
        for x, nn in ((rx0, (1, 0, 0)), (rx1, (-1, 0, 0))):
            if cv:
                tp0, tp1 = min(ya + 3.0, 99), min(yb + 3.0, 99)
                W = [(x, tp0, za), (x, tp1, zb), (x, yb, zb), (x, ya, za)]
                ST.quad(W, nn, PAINT, (.88, .88, .86))
                ST.quad([(x + nn[0] * .02, ya + 1.1, za), (x + nn[0] * .02, yb + 1.1, zb), (x + nn[0] * .02, yb + .9, zb), (x + nn[0] * .02, ya + .9, za)], nn, PAINT, (.86, .62, .10))
            else:
                e = max(g.y1(x, za), g.y1(x, zb)) + K + .9
                W = [(x, e, za), (x, e, zb), (x, yb, zb), (x, ya, za)]
                o.s.quad('facade', *I.orient(W, nn), uv=[(p[2], p[1] - yb + 1) for p in I.orient(W, nn)], n=nn, UV2=(B_CONC, 0), C=(.84, .84, .82), U0=(BLANK, 3, 3, .5))
                w2 = [(x - nn[0] * .22, e, za), (x - nn[0] * .22, e, zb), (x - nn[0] * .22, e - 1.4, zb), (x - nn[0] * .22, e - 1.4, za)]
                o.s.quad('facade', *I.orient(w2, (-nn[0], 0, 0)), uv=((0, 2), (3, 2), (3, .6), (0, .6)), n=(-nn[0], 0, 0), UV2=(B_PAINT, 0), C=(.84, .84, .82), U0=(BLANK, 3, 3, .5))
                o.s.box('flat', (x - nn[0] * .11, e + .04, (za + zb) / 2), (.36, .08, zb - za), 0, C=(.86, .72, .10, .6))
            hc = 3.0 if cv else 6                              # 有顶的一段只挡到洞顶：再高就戳出地面，成了北门路上的虚拟墙
            tri2(o, [(x, ya + hc, za), (x, yb + hc, zb), (x, yb - .5, zb), (x, ya - .5, za)])
        if cv:
            ST.quad([(rx0, ya + 3.0, za), (rx1, ya + 3.0, za), (rx1, yb + 3.0, zb), (rx0, yb + 3.0, zb)], (0, -1, 0), CONC, (.8, .8, .78))
            o.s.quad('shade', *I.orient([(rx0 - .6, ya + 3.3, za), (rx1 + .6, ya + 3.3, za), (rx1 + .6, yb + 3.3, zb), (rx0 - .6, yb + 3.3, zb)], (0, 1, 0)), n=(0, 1, 0))
            o.s.box('glow_white', ((rx0 + rx1) / 2, (ya + yb) / 2 + 2.95, (za + zb) / 2), (1.3, .05, .16), 0, bottom=True, top=False)
    ST.flush()
    # 洞口横梁、限高、条纹雨棚
    yc = top(L.RAMP_COV)
    e = g.y1((rx0 + rx1) / 2, L.RAMP_COV) + K
    m = (rx0 + rx1) / 2
    if e + .9 > yc + 3.0:
        o.s.box('facade', (m, (e + .9 + yc + 3.0) / 2, L.RAMP_COV), (rx1 - rx0 + .5, e + .9 - yc - 3.0, .4), 0, bottom=True, C=(.84, .84, .82), **wallk(B_CONC))
        o.solid((m, (e + 1.4 + yc + 3.0) / 2, L.RAMP_COV), (rx1 - rx0 + .5, e + 1.4 - yc - 3.0, .4))
    yt = g.y1(m, rz0) + K
    for i in range(11):
        z = rz0 + 1.0 + (L.RAMP_COV - rz0 - .5) * i / 10
        for x in (rx0 - .3, rx1 + .3):
            o.s.box('flat', (x, yt + 1.75, z), (.14, 3.6, .14), 0, C=(.82, .83, .84, .4))
        o.s.box('flat', (m, yt + 3.6, z), (rx1 - rx0 + 1.4, .18, .12), 0, bottom=True, C=(.82, .83, .84, .4))
    k = 26
    for i in range(k):
        z = rz0 + .4 + (L.RAMP_COV - rz0 + .4) * (i + .5) / k
        o.s.box('glass' if i % 2 else 'flat', (m, yt + 3.74, z), (rx1 - rx0 + 1.8, .05, (L.RAMP_COV - rz0 + .4) / k), 0, bottom=True, **({} if i % 2 else dict(C=(.80, .82, .84, .5))))
    o.s.box('flat', (m, yt + 3.3, rz0 + .9), (rx1 - rx0 + 1.0, .62, .14), 0, bottom=True, C=(.08, .22, .50, .5))
    sign(o, 'p_in', (m, yt + 3.3, rz0 + .82), (0, -1), .56, 6.6)
    o.s.box('flat', (m, yt + 2.75, rz0 + .7), (rx1 - rx0, .16, .10), 0, bottom=True, C=(.80, .62, .05, .6))
    booth(o, (rx1 + 2.3, rz0 + 2.0), 0, 2.0, 1.8)
    boom(o, rx1 + .7, rz0 + .2, yt, math.pi, 3.4)
    o.under.append(dict(k='ramp', x0=rx0, x1=rx1, z=[round(float(v), 2) for v in zs], y=[round(float(v), 2) for v in yr], cov=L.RAMP_COV))
    o.under.append(dict(k='room', r=[x0, z0, x1, z1], y=y, h=H))
    return R


def tower(o):
    """老水塔：混凝土细筒身，顶上扁平的伞形水箱，一圈栏杆"""
    x, z = L.TOWER
    y = o.g.y1(x, z) + K
    prof = [(1.75, -.5), (1.6, 3), (1.45, 17.2), (1.9, 18.0), (6.3, 21.2), (6.6, 21.9), (6.4, 22.4), (3.0, 23.0), (2.9, 23.5), (.3, 23.9)]      # 细筒身、扁平的伞形水箱：学校街景全景 2021-05
    n = 28
    for (r0, h0), (r1, h1) in zip(prof, prof[1:]):
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            p = lambda t, r, h: (x + math.cos(t) * r, y + h, z + math.sin(t) * r)
            m = (a + b) / 2
            dr, dh = r1 - r0, h1 - h0
            nn = (math.cos(m) * dh, -dr, math.sin(m) * dh)
            l = math.sqrt(sum(v * v for v in nn))
            nn = tuple(v / l for v in nn)
            Q = I.orient([p(a, r1, h1), p(b, r1, h1), p(b, r0, h0), p(a, r0, h0)], nn)
            o.s.quad('facade', *Q, uv=[(i * r1 * .22 + (0 if abs(q[0] - p(a, 1, 0)[0]) < 9 else 0), q[1] - y + 1.6) for q in Q], n=nn, UV2=(B_CONC, 0), C=(.80, .77, .70), U0=(BLANK, 3, 3, .5))
    o.post.append((x, y - .5, z, 1.8, 18))
    for i in range(26):
        a = math.tau * i / 26
        c = (x + 6.2 * math.cos(a + .12), z + 6.2 * math.sin(a + .12))
        o.s.box('flat', (c[0], y + 23.4, c[1]), (.05, .05, 1.55), -a - .12, C=(.30, .32, .34, .5))
        o.s.box('flat', (c[0], y + 22.9, c[1]), (.05, 1.0, .05), 0, C=(.30, .32, .34, .5))
    for i in range(32):
        o.s.box('flat', (x + 1.72, y + 1.2 + i * .5, z), (.05, .04, .5), 0, C=(.42, .30, .22, .7))
