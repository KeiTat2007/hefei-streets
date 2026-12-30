"""绿化：湖边、院子、路边的树丛、灌木、绿篱、花坛、长椅和灯。
疏密照 2026-03-13 卫星图和 2025 年学习园地实拍（路旁是连成片的树，不是空草坪）；具体哪棵树在哪、什么树种是近似。"""
import math
import random
import numpy as np
import cover
import geo as G
import layout as L

K = L.KERB
MIX = {'wood': (('camphor', 5), ('plane', 3), ('osm', 3), ('ginkgo', 1)), 'lake': (('camphor', 4), ('osm', 4), ('plane', 2), ('ginkgo', 1)), 'plane': (('plane', 1),), 'cherry': (('cherry', 1),), 'meta': (('meta', 1),), 'cedar': (('cedar', 3), ('meta', 2)), 'deep': (('camphor', 6), ('plane', 2), ('osm', 2), ('cedar', 1)), 'low': (('osm', 1),), 'camphor': (('camphor', 4), ('osm', 1))}
RAD = {'osm': 1.5, 'ginkgo': 2.3, 'camphor': 2.6, 'plane': 2.9, 'cherry': 2.5, 'meta': 1.7, 'cedar': 2.4}
BUSH = [(.80, 1.0, .72), (1.0, 1.05, .70), (.70, .95, .75), (1.15, .80, .55), (.90, 1.0, .60)]
FLOWER = [(1.9, .75, .95), (1.9, 1.35, .45), (1.7, .55, .50), (1.6, 1.5, 1.5)]


def bush(st, x, z, w=1.2, h=.8, col=None, yaw=None):
    rng = st.rng
    col = col or rng.choice(BUSH)
    v = rng.uniform(.85, 1.12)
    st.o.put('bush', x, st.g.y1(x, z) + K - .06, z, rng.uniform(0, 3.1) if yaw is None else yaw, (w, h, w * rng.uniform(.9, 1.2)), tuple(c * v for c in col))


def okb(st, x, z, r=.5):
    """灌木能不能放：不在路、步道、楼、场地上"""
    P = [(x, z), (x + r, z), (x - r, z), (x, z + r), (x, z - r)]
    return not (st.block(P).any() or st.road_near(P).any() or st.pads(P).any())


def under(st, x, z, n, r0=.9, r1=2.6):
    """树脚下的灌木"""
    for _ in range(n):
        a, d = st.rng.uniform(0, 6.28), st.rng.uniform(r0, r1)
        q = (x + math.cos(a) * d, z + math.sin(a) * d)
        if st.inplay(*q, 30) and okb(st, *q):
            bush(st, *q, st.rng.uniform(.8, 1.7), st.rng.uniform(.45, 1.0))


def wood(st, poly, step=5.0, mix='wood', sc=(.8, 1.1), shrub=1.2, p=.92, m=60):
    """一片树林：打散的网格"""
    rng = st.rng
    poly = G.pos(poly)
    xs, zs = [q[0] for q in poly], [q[1] for q in poly]
    ks, ws = zip(*MIX[mix])
    n = 0
    z, r = min(zs), 0
    while z < max(zs):
        x = min(xs) + (step / 2 if r % 2 else 0)
        while x < max(xs):
            q = (x + rng.uniform(-.3, .3) * step, z + rng.uniform(-.3, .3) * step)
            x += step
            if rng.random() > p or not G.inside([poly], [q])[0] or not st.inplay(*q, m) or st.pads([q])[0] or (q[0] < -330 and cover.open_(*q)):
                continue
            k = rng.choices(ks, ws)[0]
            rr = min(RAD[k], step * .42)
            if st.free(*q, rr, canopy=True):
                st.tree(k, *q, rng.uniform(*sc), False)
                st.take(*q, rr)
                n += 1
                under(st, *q, int(shrub) + (rng.random() < shrub % 1))
        z += step * .87
        r += 1
    return n


def row(st, line, mix, step, sc=(.85, 1.1), shrub=0):
    """一行树"""
    ks, ws = zip(*MIX[mix])
    n = 0
    for q in G.resample(line, step)[1:]:
        k = st.rng.choices(ks, ws)[0]
        q = (q[0] + st.rng.uniform(-.4, .4), q[1] + st.rng.uniform(-.4, .4))
        if st.inplay(*q, 60) and not st.pads([q])[0] and st.free(*q, min(RAD[k], step * .42), canopy=True):
            st.tree(k, *q, st.rng.uniform(*sc), False)
            st.take(*q, min(RAD[k], step * .42))
            under(st, *q, shrub)
            n += 1
    return n


# 真是草坪的地方：不许随机散树（2026-03-13 卫星图）
LAWN = [G.rect(-714, -194, -648, -142), [(-586, 200), (-470, 200), (-470, 250), (-586, 250)], [(-456, 170), (-415, 168), (-410, 235), (-456, 240)], [(511, 276), (535, 272), (541, 300), (536, 336), (541, 362), (540, 398), (520, 399), (504, 372), (509, 330)], G.rect(531, 527, 563, 565), G.rect(520, 94.5, 536, 126), G.rect(555, 93, 575, 125), [(603, 534), (612, 545), (624, 551), (624, 566), (614, 552), (603, 552)],
        [(636, 533), (668, 532), (670, 546), (650, 546), (634, 540)], G.rect(500, 13, 582, 40)]
lawn = G.Mask([G.pos(p) for p in LAWN])


def zone(st, items):
    n = 0
    for mix, step, sc, shrub, poly in items:
        n += wood(st, poly, step, mix, sc, shrub)
    return n


def mid(st):
    """中校区和西边：卫星图里连成片的林子、宿舍楼前的花坛"""
    n = zone(st, [
        ('deep', 5.2, (.85, 1.15), 1.0, [(-328, 58), (-308, 57), (-264, 97), (-224, 132), (-246, 146), (-300, 138), (-330, 124), (-334, 90)]),
        ('deep', 5.2, (.85, 1.15), .8, [(-262, 92), (-240, 98), (-205, 103), (-196, 96), (-180, 96), (-215, 128)]),
        ('deep', 5.2, (.85, 1.15), .8, [(-215, 124), (-190, 98), (-187, 113), (-168, 113), (-168, 129), (-200, 129), (-200, 138)]),
        ('deep', 5.0, (.85, 1.15), .8, [(-147, 57), (-128, 58), (-112.5, 64), (-113.5, 94.5), (-153, 94.5), (-166, 80)]),
        ('deep', 5.0, (.8, 1.1), 1.0, [(-163, -97), (-105, -97), (-105, -84), (-101, -77), (-101, -72), (-163, -72)]),
        ('wood', 5.4, (.75, 1.0), 1.3, [(-74, -78), (-50, -94), (-22, -92), (-46, -60), (-66, -62)]),
        ('wood', 5.4, (.75, 1.0), 1.2, [(-20, -112), (40, -112), (36, -90), (-10, -92)]),
        ('wood', 6.0, (.8, 1.05), .8, [(-160, -170), (-128, -172), (-128, -156), (-160, -156)]),
        ('camphor', 5.0, (.65, .85), 1.0, G.rect(-190, 13, -140, 27)),
        ('deep', 5.4, (.8, 1.1), .8, G.rect(145, -108, 214, -84))])
    # 花坛：修剪成片的灌木、几棵小树，外圈矮篱
    for x0, z0, x1, z1 in L.FRONT_BED[:-1]:
        for x in np.arange(x0 + 3, x1 - 2, 6.5):
            q = (float(x), (z0 + z1) / 2 + st.rng.uniform(-1.5, 1.5))
            if st.free(*q, 1.6, canopy=True):
                st.tree(st.rng.choice(('osm', 'camphor', 'osm')), *q, st.rng.uniform(.7, .85), False)
                st.take(*q, 1.4)
                n += 1
        for x in np.arange(x0 + 1.3, x1 - .8, 1.45):
            for z in np.arange(z0 + 1.3, z1 - .8, 1.45):
                q = (float(x) + st.rng.uniform(-.2, .2), float(z) + st.rng.uniform(-.2, .2))
                if okb(st, *q, .45):
                    bush(st, *q, 1.6, st.rng.uniform(.5, .7), BUSH[int(x0) % 5])
        hedge(st, [(x0 + .5, z0 + .5), (x1 - .5, z0 + .5), (x1 - .5, z1 - .5), (x0 + .5, z1 - .5), (x0 + .5, z0 + .5)], .5, .6)
    for x, z, w in ((-58, 16.4, 0), (-17, 16.4, 0), (40, 16.4, 0), (72, 16.4, 0), (122, 16.4, 0)):
        bench(st, x, z, w)
    # 3 号楼和 2 号楼之间的一列小树池
    for z in range(-52, 8, 8):
        for x in (-24.5, -42.8):
            if st.free(x, z, 1.4, canopy=True):
                st.tree('osm', x, z, .85, True)
                st.take(x, z, 1.4)
                n += 1
    return n


def east(st):
    """东校区：卫星图里成片的樟树林、水杉排、理化楼前的园子"""
    rng = st.rng
    n = zone(st, [
        ('deep', 5.2, (.85, 1.15), 1.2, [(478, 88), (517, 88), (517, 128), (538, 132), (538, 150), (480, 152)]),
        ('deep', 5.2, (.85, 1.15), 1.2, [(581, 62), (612, 60), (618, 146), (566, 148), (566, 134), (581, 128)]),
        ('deep', 5.2, (.85, 1.1), 1.0, [(482, 164), (540, 160), (540, 178), (500, 180), (483, 182)]), ('deep', 5.2, (.85, 1.1), 1.0, G.rect(556, 160, 620, 175)),
        ('deep', 5.4, (.85, 1.15), 1.0, [(392, 66), (440, 62), (462, 74), (462, 100), (392, 100)]),
        ('deep', 5.0, (.9, 1.2), .8, [(549, 268), (560, 268), (573, 410), (556, 410), (551, 340)]), ('deep', 5.0, (.9, 1.2), .8, [(572, 266), (580, 266), (590, 414), (581, 414)]),
        ('wood', 5.4, (.8, 1.1), 1.0, [(490, 270), (548, 266), (548, 274), (508, 276), (508, 300), (500, 330), (502, 372), (518, 400), (548, 400), (548, 409), (496, 410)]),
        ('deep', 5.2, (.85, 1.1), 1.0, [(588, 362), (664, 358), (666, 396), (640, 400), (592, 402)]),
        ('wood', 5.2, (.8, 1.1), 1.4, [(626, -30), (712, -34), (714, 32), (628, 38)]),
        ('wood', 5.4, (.75, 1.0), .8, G.rect(498, 0, 582, 12)), ('wood', 5.4, (.85, 1.1), .6, [(128, 540), (140, 540), (134, 575), (128, 596)]),
        # 专家公寓北边和两栋楼中间、北门停车场外圈、校车队两边（2026-03-13 卫星图）
        ('deep', 5.2, (.85, 1.1), 1.0, [(640, -174), (701, -176), (704, -137), (640, -134)]), ('wood', 4.8, (.75, 1.0), 1.2, G.rect(650, -109, 686, -94)),
        ('wood', 5.2, (.8, 1.1), 1.0, [(524, -200), (524, -216), (538, -243), (575, -264), (622, -268), (623, -224), (618, -224), (617, -254), (606, -256), (538, -240.5), (538, -200)]),
        ('deep', 5.2, (.85, 1.1), 1.0, [(447, -28), (459, -26), (463, 50), (447, 52)]), ('wood', 5.2, (.8, 1.05), 1.0, [(398, -2), (407, -14), (407, 15), (396, 15), (390, 20), (388, 14)]),
        ('deep', 5.2, (.8, 1.05), 1.0, [(505, 528), (528, 528), (524, 545), (512, 550), (520, 566), (505, 566)]),
        ('deep', 5.2, (.85, 1.1), .8, [(470, 628), (492, 628), (492, 668), (530, 664), (540, 690), (470, 680)]),
        # 同步辐射楼一带和天使路南段
        ('deep', 5.2, (.85, 1.1), .8, [(308, 592), (342, 592), (345, 655), (320, 655)]), ('deep', 5.2, (.8, 1.1), .8, [(380, 590), (396, 590), (402, 655), (350, 660), (352, 650), (388, 645)]),
        ('deep', 5.2, (.85, 1.1), .8, [(452, 622), (490, 626), (490, 672), (450, 668)]), ('deep', 5.2, (.85, 1.1), .8, [(312, 508), (400, 503), (400, 522), (314, 528)]), ('wood', 5.4, (.8, 1.1), .8, [(410, 508), (488, 503), (488, 514), (410, 518)]),
        ('deep', 5.2, (.85, 1.15), .8, [(714, -40), (726, -40), (730, 30), (752, 60), (750, 150), (740, 150), (732, 60)]), ('deep', 5.4, (.85, 1.1), .6, [(795, 520), (803, 520), (803, 600), (793, 600)]),
        # 园子里的树丛
        ('wood', 4.6, (.75, 1.0), 1.4, [(632, 552), (647, 551), (647, 580), (638, 580), (631, 570)]), ('wood', 5.0, (.7, .95), 1.2, [(645, 536), (662, 548), (650, 550), (643, 542)]),
        ('low', 3.6, (.9, 1.2), 1.4, [(662, 594), (678, 594), (678, 604), (661, 604)]), ('wood', 4.8, (.75, 1.0), 1.4, [(659, 614), (679, 611), (680, 634), (671, 638), (661, 630)]), ('low', 3.8, (.9, 1.25), 1.6, [(640, 588), (650, 588), (654, 598), (653, 606), (642, 607), (637, 596)]),
        ('wood', 5.0, (.75, 1.0), 1.2, [(645, 625), (663, 641), (663, 656), (648, 656)]), ('wood', 5.0, (.75, 1.0), 1.2, [(671, 640), (682, 636), (683, 656), (672, 656)]), ('wood', 5.2, (.8, 1.05), 1.0, [(652, 668), (684, 666), (686, 690), (652, 694)])])
    # 冬春落叶的水杉排：宿舍之间、二教北边、家属区旁边
    for ln, st_ in (([(398, 305), (478, 299)], 4.2), ([(400, 309.5), (478, 303.5)], 4.2), ([(404, 372.5), (482, 367)], 4.2), ([(640, 104.5), (706, 100)], 4.0), ([(643, 109), (700, 105)], 4.0), ([(683, 358), (744, 354)], 4.2), ([(684, 362), (744, 358)], 4.2),
                    ([(668, 441), (734, 436.5)], 4.2), ([(403, 590), (411, 655)], 4.2), ([(399, 592), (406, 655)], 4.2)):
        n += row(st, ln, 'meta', st_, (.8, 1.05))
    # 园子：弧形绿篱、圆广场边的座椅和灯
    hedge(st, [(661.5, 592), (662, 583), (664.5, 576), (669, 571), (675, 570)], .9, 1.0)
    hedge(st, [(643, 606), (649, 606), (653, 602), (654.5, 597)], .8, .9)
    hedge(st, [(652, 618), (654, 614.5), (660, 611.5)], .8, .9)
    for q in ([(664, 580), (668, 574), (676, 573), (677, 590), (666, 590)],):
        bed(st, q, [(.95, 1.05, .70)])
    for x, z, yw in ((651, 553.5, .4), (666, 560.5, 2.2), (651.5, 577, 1.3), (632, 556, -1.5), (660, 598, 1.6), (657, 628, -2.4)):
        bench(st, x, z, yw)
    for x, z in ((612, 538), (625.5, 556), (633, 582.5), (660, 594), (650, 616), (664, 644), (657, 552), (652, 580)):
        lamp(st, x, z)
    # 草坪的边：矮篱和零星灌木，不留一刀切的边
    for q in LAWN[2:4]:
        hedge(st, q + q[:1], .5, .6)
    for q in LAWN[:2] + LAWN[6:]:                                  # 一丛一丛的，大小、间隔都不等
        for a in G.resample(q + q[:1], 7.5):
            if rng.random() < .55:
                a = (a[0] + rng.uniform(-3, 2), a[1] + rng.uniform(-3, 3))
                for _ in range(rng.randrange(3, 9)):
                    c = (a[0] + rng.gauss(0, 1.3), a[1] + rng.gauss(0, 1.3))
                    if okb(st, *c, .5):
                        bush(st, *c, rng.uniform(.9, 2.1), rng.uniform(.4, 1.0))
    for x, z, k in ((536, 283, 'camphor'), (531.5, 296, 'osm'), (526, 306, 'osm'), (528, 310, 'osm'), (521, 371, 'osm'), (530, 341, 'camphor'), (534, 366, 'plane'), (513, 288, 'camphor')):
        if st.free(x, z, 2, canopy=True):                          # 草坪里零星几棵
            st.tree(k, x, z, rng.uniform(.8, 1.1), False)
            st.take(x, z, 2.2)
            under(st, x, z, 4)
    # 行政楼和校史馆之间的方园：四块草坪绿篱镶边，中间一丛树
    for q in (G.rect(592, 290, 612, 306), G.rect(626, 288, 646, 304), G.rect(594, 314, 614, 332), G.rect(628, 312, 648, 330)):
        hedge(st, q + q[:1], .6, .8)
    # 郭沫若广场两侧的球形灌木
    for x, z in ((534.0, 81), (533.5, 88), (533.5, 94.5), (534, 99), (553.5, 78.5), (556, 82), (556.5, 87), (557, 93.5), (557, 98.5), (523, 90.3), (523, 95)):       # 位置照卫星图
        if okb(st, x, z, .6):
            bush(st, x, z, 3.3, 2.5, (.7, .95, .68))
    for x in (537.5, 540, 542.5, 545, 547.5):                                       # 郭沫若像背后一排常绿灌木
        for z in (56.6, 55.2):
            bush(st, x + (z - 55.2) * .8, z, 3.2, 2.9 if z < 57 else 2.4, (.62, .82, .62))
    for i in range(9):                                                              # 理化中心前面一片树（2026-03-13 卫星图）
        for z in (15.6, 20.4, 25.4):
            x = -187 + i * 5.6 + (z == 20.4) * 2.6
            if st.free(x, z, 1.8, canopy=True):
                st.tree(('camphor', 'osm', 'ginkgo', 'camphor')[(i + int(z)) % 4], x, z, rng.uniform(.75, 1.0), False)
                st.take(x, z, 1.8)
                bush(st, x + 1.6, z + .9, 1.6, .9)
    F = __import__('monument').AX                                                   # 花坛：绿底，中间红花拐成 S 形
    for i in range(22):
        for j in range(6):
            u, v = 4.2 + i * .85, -2.1 + j * .84
            r = abs(v - 1.5 * math.cos((u - 3.6) / 19 * math.pi)) < .95
            bush(st, *F(u, v), .98, .40 if r else .24, (1.8, .42, .34) if r else (.8, 1.05, .6))
    c, r = L.E.STAR, L.E.STAR_R                                                     # 八角花坛：矮灌木围着一棵小树
    for i in range(40):
        a, d = rng.uniform(0, 6.28), rng.uniform(.6, r - 1.3)
        bush(st, c[0] + d * math.cos(a), c[1] + d * math.sin(a), rng.uniform(1.0, 1.9), rng.uniform(.4, .9), (1.6, .5, .45) if i % 7 == 0 else None)
    st.tree('osm', *c, .8, False)
    c = L.E.NIU                                                                     # 孺子牛外面一圈绿篱
    for i in range(18):
        a = math.tau * i / 18
        x, z = c[0] + 4.3 * math.cos(a), c[1] + 4.3 * math.sin(a)
        st.o.put('hedge', x, st.g.y1(x, z) + K - .05, z, -(a + math.pi / 2), (1.56, .62, 1.0), (.85, 1.0, .72))
        st.o.solid((x, st.g.y1(x, z) + K + .2, z), (1.5, .6, .7), a + math.pi / 2, soft=True)
    return n


def hedge(st, line, h=.7, w=.8, col=(.85, 1.0, .72), gap=None, seg=1.5, solid=True):
    """一道修剪过的绿篱，遇到路口、步道、门口自动断开"""
    q = G.resample(line, seg)
    n = 0
    for a, b in zip(q, q[1:]):
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        d = math.dist(a, b)
        if d < .3 or not st.inplay(*m, 25) or not okb(st, *m, .35) or not okb(st, *a, .2) or not okb(st, *b, .2):
            continue
        if any(abs(t[0] - m[0]) < 1.2 and abs(t[1] - m[1]) < 1.2 for t in st.near(m)):
            continue
        v = st.rng.uniform(.93, 1.06)
        ya, yb = st.g.y1(*a), st.g.y1(*b)
        st.o.put('hedge', m[0], (ya + yb) / 2 + K - .05, m[1], math.atan2(-(b[1] - a[1]), b[0] - a[0]), (d * 1.06, h, w), tuple(c * v for c in col), slope=(yb - ya) / d)
        if solid:
            st.o.solid((m[0], (ya + yb) / 2 + K + h / 2 - .1, m[1]), (d, h, w * .7), math.atan2(b[1] - a[1], b[0] - a[0]), soft=True)
        n += 1
    return n


def bed(st, poly, cols=FLOWER):
    """花坛：成片低矮的花，外圈一道矮绿篱"""
    rng = st.rng
    poly = G.pos(poly)
    xs, zs = [q[0] for q in poly], [q[1] for q in poly]
    c = rng.choice(cols)
    for x in np.arange(min(xs) + .5, max(xs), .95):
        for z in np.arange(min(zs) + .5, max(zs), .95):
            q = (x + rng.uniform(-.15, .15), z + rng.uniform(-.15, .15))
            if G.inside([poly], [q])[0] and okb(st, *q, .3):
                bush(st, *q, 1.05, rng.uniform(.34, .46), c)
    hedge(st, poly + poly[:1], .42, .5, (.7, .95, .62), seg=1.2)


def bench(st, x, z, yaw):
    if not st.road_near([(x, z)])[0]:
        y = st.g.y1(x, z) + K
        st.o.put('benchk', x, y, z, yaw, 1)
        st.o.solid((x, y + .4, z), (1.6, .8, .5), -yaw, soft=True)
        st.take(x, z, .9)


def lamp(st, x, z, yaw=0.0):
    if st.road_near([(x, z)])[0]:
        return
    st.o.put('lampl' if x > 300 else 'lampb', x, st.g.y1(x, z) + K, z, yaw, 1)
    st.o.pole(x, st.g.y1(x, z), z, .10, 5)
    st.take(x, z, .7)


def rocks(st, x, z, r, n, h=1.0):
    """假山石堆"""
    import hero as H
    rng = st.rng
    for i in range(n):
        a, d = rng.uniform(0, 6.28), r * math.sqrt(rng.random())
        s = rng.uniform(.6, 1.5)
        q = (x + math.cos(a) * d, z + math.sin(a) * d)
        hh = h * s * (1.2 - d / r * .7)
        H.rock(st.o, q[0], st.g.y1(*q) + K - .2, q[1], s * .85, hh + .2, rng)
    st.o.solid((x, st.g.y1(x, z) + K + h * .5, z), (r * 1.5, h * 1.2, r * 1.5))
    st.take(x, z, r + .5)


def ringzone(p, a, b):
    """湖岸外 a 到 b 米的一圈"""
    return G.sub(G.grow([G.pos(p)], b, 'round'), G.grow([G.pos(p)], a, 'round'))


def lakes(st):
    """眼镜湖：两个湖四周都是密树，西湖北岸有假山"""
    rng = st.rng
    w, e = L.PONDS[0], L.PONDS[1]
    rocks(st, 479, -100.5, 4.0, 26, 1.7)
    # 临水的灌木和水边石旁的草丛，留几处看水的口子
    for p, views in ((w, ((495, -43), (523, -76), (470, -70))), (e, ((556, -114), (555, -62), (602, -100), (603, -78)))):
        q = G.resample(G.grow([G.pos(p)], 1.5, 'round')[0], 1.6)
        for c in q:
            if any(math.dist(c, v) < 5 for v in views) or rng.random() < .30:
                continue
            if okb(st, *c, .4):
                bush(st, *c, rng.uniform(1.0, 1.9), rng.uniform(.5, 1.05))
    for x, z, yw in ((507, -38.6, 0), (489, -42.0, 0), (525.5, -80, 1.57), (466.4, -62, -1.57), (464.8, -82, -1.57), (556.6, -56.8, 0), (608.9, -94, 1.57), (608.9, -76, 1.57), (555, -117.5, 2.4), (560.5, -126, 2.6)):
        bench(st, x, z, yw + math.pi)
    for x, z in ((501, -40.5), (482, -40), (467, -73), (470, -97), (500, -110), (526, -88), (549, -112), (559.5, -56), (606, -86), (606, -106), (575, -53)):
        lamp(st, x, z)
    n = 0
    for p, out in ((w, 13), (e, 11)):
        for q in ringzone(p, 2.6, out):
            if G.area(q) > 0:
                n += wood(st, q, 4.7, 'lake', (.72, 1.12), 1.6)
    # 樱花后面一排高的水杉和雪松（2025-03-30 新华社照片）
    for ln in ([(551.8, -50), (547.8, -84), (541.8, -156)], [(528.0, -50), (525.4, -84), (519.0, -156)]):
        n += row(st, ln, 'cedar', 6.2, (.85, 1.1))
    # 两湖之间和四周的林子（到瀚海路、高科技广场、专家楼为止）
    for q in (G.rect(455, -64, 530, -33), [(462, -100), (531, -100), (533, -165), (497, -150)], G.rect(541, -170, 562, -36), G.rect(556, -56, 618, -41), G.rect(600, -128, 622, -44), [(446, -66), (470, -100), (476, -60), (470, -36), (452, -36)]):
        n += wood(st, q, 5.4, 'wood', (.8, 1.15), 1.3)
    hedge(st, [(550.2, -45), (546.2, -84), (540.0, -158)], .8, .9)
    hedge(st, [(529.6, -45), (527.0, -84), (520.6, -158)], .8, .9)
    return n


def court24(st):
    """2、4 号楼和两条连廊围出来的院子"""
    o, g, rng = st.o, st.g, st.rng
    for x0, z0, x1, z1 in L.C24:
        for a, b in (((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x1, z1), (x0, z1)), ((x0, z1), (x0, z0))):
            n = max(1, round(math.dist(a, b) / 1.5))
            for i in range(n):
                f = (i + .5) / n
                m = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
                d = math.dist(a, b) / n
                y = g.y1(*m) + K
                yaw = math.atan2(-(b[1] - a[1]), b[0] - a[0])
                o.put('hedge', m[0], y - .05, m[1], yaw, (d * 1.05, .5, .55), (.75, .98, .66))
                o.solid((m[0], y + .2, m[1]), (d, .5, .4), -yaw, soft=True)
        m = ((x0 + x1) / 2, (z0 + z1) / 2)
        st.tree(rng.choice(('ginkgo', 'camphor')), *m, .85, False)
        st.take(*m, 2)
        for _ in range(7):
            q = (rng.uniform(x0 + .9, x1 - .9), rng.uniform(z0 + .9, z1 - .9))
            if math.dist(q, m) > 1:
                bush(st, *q, rng.uniform(.7, 1.3), rng.uniform(.4, .8), rng.choice(BUSH + FLOWER[:2]))


def jsq(st):
    """五教南面：平房之间成排的大树，西边一块空地，南边是林子"""
    n = wood(st, G.rect(762, -160, 815, -124), 6.0, 'plane', (.95, 1.2), .8)
    n += wood(st, G.rect(712, -186, 818, -179), 6, 'camphor', (.7, .9), 1)
    n += wood(st, G.rect(711, -162, 756, -144), 5.6, 'wood', (.8, 1.05), 1.2)
    n += wood(st, G.rect(712, -97, 755, -62), 5.6, 'wood', (.8, 1.1), 1.4)
    n += wood(st, G.rect(761, -106, 820, -55), 5.6, 'wood', (.8, 1.15), 1.4)
    n += wood(st, G.rect(824, -165, 850, -60), 6.5, 'wood', (.8, 1.1), .6)
    for q in G.resample([(713, -131.5), (754, -131.5)], 2.2) + G.resample([(712, -101), (754, -101)], 2.2):
        if okb(st, *q, .4):
            bush(st, *q, 1.6, .8)
    return n


def edges(st):
    """校内车行道人行道外侧的绿篱"""
    n = 0
    for k in L.EAST:
        r = L.ROADS[k]
        if k in ('thn', 'sss', 'yqb', 'hzl') or max(r['wl'], r['wr']) <= 0 and k != 'fcl':
            continue
        for sd, w, gp in ((1, r['wr'], r.get('gr', 0)), (-1, r['wl'], r.get('gl', 0))):
            if k == 'fcl':                                                       # 芳草路没有人行道，两边是密实的灌木（east_0064）
                n += hedge(st, G.shift(r['line'], sd * (r['w'] / 2 + .95)), .75, 1.1, (.80, 1.0, .66))
                continue
            if gp:                                                               # 路缘和人行道中间一条麦冬
                n += hedge(st, G.shift(r['line'], sd * (r['w'] / 2 + gp / 2)), .26, gp - .4, (.62, .86, .50), solid=False)
            if w > 0:
                n += hedge(st, G.shift(r['line'], sd * (r['w'] / 2 + gp + w + 1.9)), .62, .7, (.80, 1.0, .70))
    for k in ('KX', 'NG', 'EL', 'RW'):
        r = L.ROADS[k]
        for sd, w in ((-1, r['wl']), (1, r['wr'])):
            if w > 0:
                n += hedge(st, G.shift(r['line'], sd * (r['w'] / 2 + w + 1.0)), .62, .7, (.80, 1.0, .70))
    return n


GARDEN = [(416, 221), (862, 269), (897, 327), (394, 119), (469, 132), (530, 115), (612, 66), (711, 50), (897, 79), (951, 103), (1066, 128), (1133, 92), (1240, 114), (1225, 235), (1249, 345), (1171, 448),
          (1188, 504), (1140, 531), (1041, 654), (1103, 642), (1062, 723), (83, 677), (437, 758), (521, 795), (323, 748), (222, 748), (122, 748), (41, 109), (121, 98), (203, 108), (217, 163), (80, 158), (12, 408),
          (482, 12), (320, 20), (241, 8), (867, 28), (979, 36), (1099, 39), (1165, 44)]


def garden(st):
    """学习园地四周的树：位置照 2025 年公开的平面图，品种近似；北边和水塔之间是一片密林（同一组航拍）"""
    rng, n = st.rng, 0
    for i, q in enumerate(GARDEN):
        x, z = L.lc_xy(*q)
        k = ('camphor', 'osm', 'ginkgo', 'camphor')[i % 4]
        if st.free(x, z, 1.3):
            st.tree(k, x, z, rng.uniform(.85, 1.1), False)
            st.take(x, z, 1.6)
            under(st, x, z, 2)
            n += 1
    for q in ([(188, 20.5), (246, 13.5), (296, 19), (286, 27), (262, 21.5), (246, 21.5), (233, 23), (222, 31), (196, 32)], [(145, 45.5), (222, 45.5), (240, 53), (256, 60), (252, 62), (224, 50.5), (145, 50.5)],
              [(142, 12), (184, 12), (184, 22), (178, 31), (144, 31)]):
        n += wood(st, q, 4.6, 'wood', (.8, 1.1), 1.4)
    return n


def canopy(st):
    """卫星图上树冠连成片的地方补密（cover.npz）：西校区，和中校区西北的家属区。楼影已经扣掉"""
    rng, n, step = st.rng, 0, 5.2
    ks, ws = zip(*MIX['wood'])
    for x0, z0, x1, z1, sc in ((-1100, -245, -345, 452, (.82, 1.12)), (-352, -240, -60, -10, (.8, 1.05)), (732, -195, 897, 445, (.78, 1.05)), (-240, 200, 200, 300, (.75, 1.0)), (-122, 302, 200, 636, (.7, .95))):           # 0.25.0 加上东校区家属区
        far = z0 == 302                                           # 走不到的那一片种稀一点
        step = 8.4 if far else 5.2
        if far:
            import random
            rng = random.Random(30)                               # 自己一套随机数，别处的树不跟着变
        r, z = 0, z0
        while z < z1:
            x = x0 + (step / 2 if r % 2 else 0)
            while x < x1:
                q = (x + rng.uniform(-.28, .28) * step, z + rng.uniform(-.28, .28) * step)
                x += step
                if not cover.canopy(*q) or not st.inplay(*q, 400 if far else 20) or (not far and st.pads([q])[0]):
                    continue
                k = rng.choices(ks, ws)[0]
                rr = min(RAD[k], 2.1)
                if st.free(*q, rr, canopy=True):
                    st.tree(k, *q, rng.uniform(*sc), False)
                    st.take(*q, rr)
                    n += 1
            z += step * .87
            r += 1
    return n


def baisheng(st):
    """百盛苑楼间：大树成片，路边停几辆车。树的范围照 2026-03-13 卫星图，单棵位置和车是排的"""
    rng, n = st.rng, 0
    for q in ((-300, -141, -243, -129), (-300, -153, -243, -150), (-233, -112.5, -168, -102.5), (-233, -81, -168, -74.5), (-222, -44, -168, -37), (-279, -72, -243, -58.5), (-279, -105, -243, -92.5),
              (-233, -138, -192, -129.5), (-233, -205, -170, -203), (-252, -195, -216, -172), (-229, -174, -215, -150)):
        n += wood(st, G.rect(*q), 5.0, 'wood', (.85, 1.12), 1.4, .9) or 0
    for x0, z0, x1, z1, *_ in ((-300, -126, -243, 0), (-279, -90.2, -243, 0), (-277, -56.2, -243, 0), (-232, -100.2, -170, 0), (-220, -72.2, -170, 0), (-250, -200.6, -135, 0)):
        x = x0 + 3.0
        while x < x1 - 3:
            if rng.random() < .34 and st.free(x, z0 + .4, 1.0):
                st.lotcars.append(((x, z0 + .4), math.pi / 2 + (math.pi if rng.random() < .4 else 0)))
            x += 6.0
    return n


def jyt(st):
    """合作化路东边的院子：苗圃里一行行小树，中间一条十字小路；三栋红顶楼四周是大树（2026-03-13 卫星图；单棵位置是排的）"""
    rng, n = st.rng, 0
    P = [G.pos(L.JYT_GARDEN)]
    a, c = (-331.5, 164), (-338.5, 228)
    z = 164.0
    while z < 230:
        x = -360.0
        while x < -308:
            q = (x + rng.uniform(-.7, .7), z + rng.uniform(-.7, .7))
            u = (z - a[1]) / (c[1] - a[1])
            if abs(q[0] - a[0] - (c[0] - a[0]) * u) > 2.0 and not (abs(z - 196) < 2 and q[0] > -335) and G.inside(P, [q])[0] and rng.random() < .8 and st.free(*q, .9, canopy=True):
                st.tree(rng.choices(*zip(*MIX['wood']))[0], *q, rng.uniform(.42, .6), False)
                st.take(*q, .9)
                n += 1
            x += 4.6
        z += 4.4
    for i in range(24):                                          # 苗圃东边一溜垂直停车位
        z = 173 + i * 2.75
        x = -304.6 - max(0, z - 169) * .295
        if z < 236 and rng.random() < .6 and st.free(x, z, 1.1):
            st.lotcars.append(((x, z), math.pi / 2 + .25))
    n += wood(st, L.JYT_WOOD, 5.0, 'wood', (.85, 1.12), 1.0, .92) or 0
    n += wood(st, G.rect(11, 234, 48, 262), 5.0, 'wood', (.7, 1.0), .8, .8) or 0
    n += wood(st, [(63, 270), (127, 281), (125, 290), (62, 280)], 4.6, 'wood', (.6, .9), .8, .9) or 0
    return n


def saibo(st):
    """赛博数码广场南边的停车场、斜街两边停的车、楼间的树（2026-03-13 卫星图；哪一格有车是排的）"""
    rng, n = st.rng, 0
    for (q, _), rows in zip(L.NW_PARK, ((-190, -184, -174, -168), (-88, -75))):
        x0, x1 = min(p[0] for p in q) + 2, max(p[0] for p in q) - 1.5
        for z in rows:
            x = x0
            while x < x1:
                if rng.random() < .78 and st.free(x, z, 1.1):
                    st.lotcars.append(((x, z), 0.0 if rng.random() < .6 else math.pi))
                x += 2.65
    a, c = (338, -178), (386, -140)
    d = math.dist(a, c)
    t = ((c[0] - a[0]) / d, (c[1] - a[1]) / d)
    for lat in (-3.2, 4.4):
        u = 3.0
        while u < d - 3:
            p = (a[0] + t[0] * u - t[1] * lat, a[1] + t[1] * u + t[0] * lat)
            if rng.random() < .7 and st.free(*p, 1.2):
                st.lotcars.append((p, math.atan2(t[0], t[1])))
            u += 5.8
    for q in ((262, -198, 274, -180), (246, -124, 338, -112), (232, -92, 257, -60), (283, -90, 296, -77), (352, -202, 368, -186)):
        n += wood(st, G.rect(*q), 5.0, 'wood', (.8, 1.1), .8, .85) or 0
    return n


def yards(st):
    """校外住宅楼前后：南边绿化带里一排小树、灌木和外沿的矮绿篱，北边停车"""
    rng, nt, nc = st.rng, 0, 0
    for y in L.YARDS:
        f = lambda u, v: (y['a'][0] + y['t'][0] * u + y['n'][0] * v, y['a'][1] + y['t'][1] * u + y['n'][1] * v)
        yaw = math.atan2(-y['t'][1], y['t'][0])
        if y['k'] == 's':
            u = rng.uniform(3, 5)
            while u < y['d'] - 2.5:
                q = f(u, 3.5)
                k = rng.choices(('osm', 'camphor', 'cherry'), (.62, .28, .10))[0]
                if st.inplay(*q, 260) and st.free(*q, 1.2, canopy=True):
                    st.tree(k, *q, rng.uniform(.68, .92), False)
                    st.take(*q, 1.4)
                    nt += 1
                u += rng.uniform(5.5, 8.5)
            u = 1.4
            while u < y['d'] - 1.4:
                for v, pr, w, h in ((1.9, .34, 1.2, .8), (4.45, .72, 1.25, .6)):
                    q = f(u, v)
                    if rng.random() < pr and st.inplay(*q, 60) and okb(st, *q, .3):
                        bush(st, *q, w * rng.uniform(.85, 1.2), h * rng.uniform(.85, 1.2), None, yaw)
                u += 1.35
        elif rng.random() < .85:                                         # 顺着楼停一排，单元门口空着
            u = 4.0
            while u < y['d'] - 4:
                q = f(u, 3.4)
                if rng.random() < .42 and st.inplay(*q, 90) and all(st.free(*f(u + e, 3.4), 1.3) for e in (-1.6, 0, 1.6)) and G.seg_dist_open(L.ROADS['thn']['line'], q) > 17:
                    st.lotcars.append((q, math.atan2(y['t'][0], y['t'][1]) + (math.pi if rng.random() < .4 else 0)))
                    st.take(*q, 2.4)
                    nc += 1
                u += 6.2
    print('      校外住宅楼前后：小树', nt, '停车', nc)


def build(st):
    st.lotcars = []
    for x in (-2, 2, 6):                                         # 小操场上不种树、不停车
        for z in range(235, 266, 4):
            st.take(x, z, 2.6)
    yards(st)
    print('      学习园地四周', garden(st))
    court24(st)
    a = lakes(st)
    b = jsq(st)
    import west_ext
    print('      西区水边', west_ext.shore(st))
    for q, d, mx, pr in L.E.FE.WOODS:                                        # 家属区楼间、停车场边、宿松路东的公园（2026-03-13 卫星图）
        b += wood(st, q, d, mx, (.75, 1.1), .6, pr)
    print('      百盛苑楼间', baisheng(st), '赛博南边', saibo(st), '合作化路院子', jyt(st))
    print('      照树冠补密', canopy(st))
    print('      中校区片林', mid(st), '东校区片林', east(st))
    print('      绿化：湖边树', a, '家属区一带', b, '绿篱', edges(st), '灌木绿篱合计', len(st.o.inst.get('hedge', [])))
