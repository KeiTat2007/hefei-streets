"""0.20.0 的实物：停车场里的车、绿顶车棚、家属区东门。依据见 fareast.py 开头"""
import math
import geo as G
import layout as L
import fareast as F
from build import GRANITE
from hero import wallk, booth, boom

K = L.KERB


def lots(o, st):
    rng = st.rng
    for (a, b), (c, d), hd, pr in F.CARS:
        n = max(1, int(math.dist((a, b), (c, d)) / 2.65))
        for i in range(n + 1):
            x, z = a + (c - a) * i / n, b + (d - b) * i / n
            if rng.random() < pr and not st.onroad([(x, z)])[0]:
                st.car(x, z, math.radians(hd) + (math.pi if rng.random() < .35 else 0), K)
        for i in range(n + 2):                                         # 白线
            f = (i - .5) / n
            x, z = a + (c - a) * f, b + (d - b) * f
            y = o.g.y1(x, z) + K + .012
            ax = (math.sin(math.radians(hd)), math.cos(math.radians(hd)))
            if st.onroad([(x, z)])[0]:
                continue
            Q = [(x + ax[0] * u * 2.3 + ax[1] * v * .05, z + ax[1] * u * 2.3 - ax[0] * v * .05) for u, v in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
            o.s.quad('flat', *[(u, o.g.y1(u, v) + K + .02, v) for u, v in Q], n=(0, 1, 0), C=(.84, .84, .82, .7))


def ports(o, st):
    GR, PO = (.24, .34, .17, .95), (.62, .64, .62, .5)
    for z in F.PORTS:
        y = max(o.g.y1(x, z) for x in (791.6, 803)) + K
        o.s.box('flat', (797.3, y + 2.62, z), (11.6, .10, 4.4), 0, bottom=True, C=PO)
        o.s.box('flat', (797.3, y + 2.76, z), (11.4, .18, 4.2), 0, C=GR)
        for x in (792.0, 797.3, 802.6):
            for s in (-1.9, 1.9):
                gy = o.g.y1(x, z + s)
                o.s.box('flat', (x, (gy + y + 2.6) / 2, z + s), (.10, y + 2.6 - gy, .10), 0, top=False, C=PO)
                o.post.append((x, gy + K, z + s, .07, 2.4))
        for x in (794.4, 800.2):
            if st.rng.random() < .8:
                st.car(x, z, math.pi / 2 * (1 if st.rng.random() < .7 else -1), K)


def shed(o):
    """理化大楼东边、花园西侧的长车棚（2026-03-13 卫星图：5 米宽、26 米长的浅色顶；柱子和高度是推断的）"""
    PO = (.60, .62, .63, .5)
    y = max(o.g.y1(647.7, z) for z in (633, 656.5)) + K
    o.s.box('flat', (647.7, y + 2.55, 644.9), (4.9, .10, 24.0), 0, bottom=True, C=(.80, .78, .68, .7))
    for i in range(9):
        z = 633.4 + i * 2.87
        gy = o.g.y1(649.8, z)
        o.s.box('flat', (649.8, (gy + y + 2.5) / 2, z), (.10, y + 2.5 - gy, .10), 0, top=False, C=PO)
        o.s.box('flat', (647.7, y + 2.44, z), (4.6, .12, .08), 0, bottom=True, C=PO)
        o.post.append((649.8, gy + K, z, .07, 2.4))


def shed2(o):
    """天使路西北小树林南边的长车棚（2026-03-13 卫星图：36 米长、5 米宽的白顶，斜着 1 度；柱子和高度是推断的）"""
    PO, z = (.60, .62, .63, .5), -181.0
    y = max(o.g.y1(x, z) for x in (651.5, 687)) + K
    o.s.box('flat', (669.3, y + 2.55, z), (36.0, .10, 5.2), 0, bottom=True, C=(.90, .90, .88, .7))
    for i in range(13):
        x = 651.8 + i * 2.92
        gy = o.g.y1(x, z - 2.2)
        o.s.box('flat', (x, (gy + y + 2.5) / 2, z - 2.2), (.10, y + 2.5 - gy, .10), 0, top=False, C=PO)
        o.s.box('flat', (x, y + 2.44, z), (.08, .12, 4.9), 0, bottom=True, C=PO)
        o.post.append((x, gy + K, z - 2.2, .07, 2.4))
    for i in range(44):
        if o.rng.random() < .7 if hasattr(o, 'rng') else i % 4:
            x = 653 + i * .76
            o.put('scooter', x, o.g.y1(x, z - .6) + K, z - .6, math.pi + (i * 37 % 11 - 5) * .02, 1.0, [(.85, .85, .87), (.20, .22, .25), (.62, .12, .12), (.20, .36, .55)][i * 7 % 4])


def gate(o):
    """东升路通宿松路的东门（位置：OpenStreetMap 标的“中科大东区东门”）。没有实拍，样子照北门简化，是推断的"""
    g = o.g
    x = 914.5
    for z in (144.4, 156.0):
        y = g.y1(x, z) + K
        o.s.box('facade', (x, y + 1.7, z), (1.2, 4.2, 1.2), 0, C=(.70, .69, .66), **wallk(GRANITE))
        o.s.box('flat', (x, y + 3.9, z), (1.6, .2, 1.6), 0, bottom=True, C=(.30, .30, .31, .5))
        o.solid((x, y + 1.9, z), (1.2, 4.2, 1.2))
    booth(o, (911.4, 157.6), math.pi / 2)
    boom(o, 911.8, 155.2, g.y1(911.8, 155.2) + K, math.pi / 2, 4.2)


def nets(st):
    for nm, p, gs in F.NETS:
        st.run('net', list(p) + [p[0]], 3.0, gs, skip=lambda m: nm[:3] == '田径场' and m[0] < 297 and 229 < m[1] < 367)      # 看台那一边由看台自己挡着


def build(o, st):
    lots(o, st)
    ports(o, st)
    shed(o)
    shed2(o)
    gate(o)
