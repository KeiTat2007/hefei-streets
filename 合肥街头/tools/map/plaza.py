"""活动中心前广场的石墩、台阶、花池、车棚，和材料楼前的校友石碑。
照学校三维地图的实拍全景 east_0065（2021-09-30）、dxq_048（2020-12-19）做，照片只看不用；尺寸按照片比例估。"""
import math
import geo as G
import layout as L
from build import GRANITE, CONC
from hero import sign, wallk, K
from east import seg
from monument import ball, disc, frustum

E = L.E


def steps(o, st):
    a, b, c, d = E.TERR                                               # 东边 b→c 是台阶
    n = 4
    for i in range(n):
        f = i * .36
        t = ((c[0] - b[0]) / math.dist(b, c), (c[1] - b[1]) / math.dist(b, c))
        m = (-t[1], t[0]) if (-t[1]) < 0 else (t[1], -t[0])            # 往西退
        q = G.pos([a, (b[0] + m[0] * f, b[1] + m[1] * f), (c[0] + m[0] * f, c[1] + m[1] * f), d])
        y = max(o.g.y1(*p) for p in (a, b, c, d)) + (i + 1) * .15
        lo = min(o.g.y1(*p) for p in (a, b, c, d)) - .2
        for p, r in zip(q, q[1:] + q[:1]):
            o._wall(p, r, lo, y)
            w = math.dist(p, r)
            nn = ((r[1] - p[1]) / w, -(r[0] - p[0]) / w)
            g = sum(v[0] for v in q) / 4, sum(v[1] for v in q) / 4
            if (p[0] - g[0]) * nn[0] + (p[1] - g[1]) * nn[1] < 0:
                nn = (-nn[0], -nn[1])
            Q = [(r[0], y, r[1]), (p[0], y, p[1]), (p[0], lo, p[1]), (r[0], lo, r[1])]
            v1, v2 = [Q[3][k] - Q[0][k] for k in range(3)], [Q[1][k] - Q[0][k] for k in range(3)]
            cr = (v1[1] * v2[2] - v1[2] * v2[1], 0, v1[0] * v2[1] - v1[1] * v2[0])
            if cr[0] * nn[0] + cr[2] * nn[1] < 0:
                Q = [Q[1], Q[0], Q[3], Q[2]]
            o.s.quad('facade', *Q, uv=((0, y - lo), (w, y - lo), (w, 0), (0, 0)), n=(nn[0], 0, nn[1]), C=(.66, .62, .56), **wallk(GRANITE))
        v, tr = G.triangulate(q)
        o.s.add('facade', [(x, y, z) for x, z in v], (0, 1, 0), v, tr, C=(.72, .68, .62) if i < n - 1 else (.66, .63, .58), at=q[0], **wallk(GRANITE))
        m0 = [(p[0], p[1]) for p in q]
        L_ = math.dist(q[0], q[1])
        cx, cz = sum(p[0] for p in m0) / 4, sum(p[1] for p in m0) / 4
        o.solid((cx, (lo + y) / 2, cz), (math.dist(b, c), y - lo, math.dist((a[0], a[1]), (b[0] + m[0] * f, b[1] + m[1] * f))), math.atan2(t[1], t[0]))
    yy = y
    for i in range(3):                                                # 台上的长花池，里面种树
        f = (i + .5) / 3
        x, z = a[0] + (d[0] - a[0]) * f + 2.6, a[1] + (d[1] - a[1]) * f
        yw = math.atan2(c[1] - b[1], c[0] - b[0])
        o.s.box('facade', (x, yy + .22, z), (8.4, .44, 2.0), yw, C=(.60, .56, .50), **wallk(GRANITE))
        o.s.box('flat', (x, yy + .45, z), (8.0, .06, 1.6), yw, C=(.13, .10, .06))
        o.solid((x, yy + .22, z), (8.4, .44, 2.0), yw)
        for u in (-2.6, 2.6):
            px, pz = x + math.cos(yw) * u, z + math.sin(yw) * u
            st.tree('camphor', px, pz, .95, False)
            st.take(px, pz, 2)
        for u in (-3.4, -1.2, 0, 1.2, 3.4):
            o.put('bush', x + math.cos(yw) * u, yy + .4, z + math.sin(yw) * u, u, (1.2, .6, 1.1), (.9, 1.05, .8))


def plaza(o, st):
    g = o.g
    for x, z in E.BALLS:                                              # 一排矮圆石墩：人和自行车能过，汽车过不去
        y = g.y1(x, z)
        disc(o, (x, z), .27, y - .1, y + .10, 10, (.62, .60, .56))
        ball(o, (x, y + .36, z), .30, (.70, .68, .63), m=14)
        o.post.append((x, y, z, .30, .7))
    for i in range(-3, 22):                                           # 花岗石大板的斜向深色分格
        a, b = (659.5, 262 + i * 5.0), (684.5, 262 + i * 5.0 + 17)
        z0, z1 = 259.5, 327.0
        if b[1] < z0 or a[1] > z1:
            continue
        t0, t1 = max(0, (z0 - a[1]) / 17), min(1, (z1 - a[1]) / 17)
        P = lambda t: (a[0] + 25 * t, a[1] + 17 * t)
        q = G.resample([P(t0), P(t1)], 1.5)
        for p, r in zip(q, q[1:]):
            m = ((p[0] + r[0]) / 2, (p[1] + r[1]) / 2)
            if G.inside(PLZ, [m])[0]:
                seg(o, p, r, .34, (.42, .41, .40, .7), .02 - K)
    steps(o, st)
    # 南头自行车棚、宣传栏
    x, z, w = 686.4, 324.6, 8.0
    y = g.y1(x, z) + K
    o.s.box('flat', (x, y + 2.45, z), (w, .10, 2.6), .04, C=(.30, .46, .62, .4), bottom=True)
    for u in (-3.7, 0, 3.7):
        o.s.box('flat', (x + u, y + 1.2, z + 1.0), (.10, 2.5, .10), .04, C=(.72, .73, .74, .4))
        o.post.append((x + u, y, z + 1.0, .1, 2.4))
    for u in (0, 2.6, 5.2):
        cx, cz = 659.5 + u * .9, 336.0
        cy = g.y1(cx, cz) + K
        o.s.box('flat', (cx, cy + 1.45, cz), (2.0, 1.3, .12), -.05, C=(.30, .33, .36, .4), bottom=True)
        o.s.box('flat', (cx, cy + 1.45, cz - .07), (1.8, 1.1, .02), -.05, C=(.86, .88, .90, .5))
        for s in (-.9, .9):
            o.s.box('flat', (cx + s, cy + .45, cz), (.08, .95, .08), -.05, C=(.30, .33, .36, .4))
        o.solid((cx, cy + 1.0, cz), (2.0, 2.0, .15), -.05)


def ledge(o):
    """石碑后面靠楼的石板平台：八级台阶、铁栏杆（全景 dxq_048）"""
    x0, z0, x1, z1 = 359.2, 556.6, 367.4, 565.6
    g = min(o.g.y1(x, z) for x in (x0, x1) for z in (z0, z1)) + K
    y = g + 1.2
    o.s.box('facade', ((x0 + x1) / 2, (y + g) / 2 - .2, (z0 + z1) / 2), (x1 - x0, y - g + .4, z1 - z0), 0, C=(.56, .53, .50), **wallk(GRANITE))
    o.solid(((x0 + x1) / 2, (y + g) / 2 - .2, (z0 + z1) / 2), (x1 - x0, y - g + .4, z1 - z0), 0)
    for i in range(7):                                                # 台阶朝东下到院子
        t = y - 1.2 * (i + 1) / 8
        o.s.box('facade', (x1 + .16 + i * .32, (t + g) / 2 - .2, 560.0), (.32, t - g + .4, 3.6), 0, C=(.58, .44, .38), **wallk(GRANITE))
        o.solid((x1 + .16 + i * .32, (t + g) / 2 - .2, 560.0), (.32, t - g + .4, 3.6), 0)
    n = 6
    for i in range(n + 1):
        x = x0 + .1 + (x1 - x0 - .2) * i / n
        o.s.box('flat', (x, y + .5, z1 - .1), (.05, 1.0, .05), 0, C=(.45, .47, .48, .4))
    for h in (.35, .65, 1.0):
        o.s.box('flat', ((x0 + x1) / 2, y + h, z1 - .1), (x1 - x0, .04, .04), 0, C=(.45, .47, .48, .4))
    o.solid(((x0 + x1) / 2, y + .5, z1 - .1), (x1 - x0, 1.0, .08), 0)


def stone(o):
    """校友石碑：圆顶天然石，红字，灰石座，正面朝路（南）"""
    ledge(o)
    x, z = E.STONE
    y = o.g.y1(x, z) + K
    o.s.box('facade', (x, y + .14, z), (3.3, .42, 1.15), 0, C=(.52, .52, .52), **wallk(GRANITE))
    S = (.66, .62, .55)
    H = [(2.7, .62, 0), (2.8, .66, .7), (2.62, .60, 1.25), (2.1, .50, 1.62), (1.3, .36, 1.82)]
    for (w0, d0, h0), (w1, d1, h1) in zip(H, H[1:]):
        frustum(o, 'flat', (x, z), 0, (w0, d0), (w1, d1), y + .33 + h0, y + .33 + h1, C=(*S, .95))
    o.solid((x, y + 1.0, z), (3.0, 2.2, .8), 0)
    sign(o, 'm_ghsh', (x, y + 1.36, z + .345), (0, 1), .46)
    sign(o, 'm_yppf', (x, y + .84, z + .345), (0, 1), .46)


PLZ = [G.pos(q) for q in G.strip(E.ROADS['hdg']['line'], E.ROADS['hdg']['w'] - .3)]


def build(o, st):
    plaza(o, st)
    stone(o)
