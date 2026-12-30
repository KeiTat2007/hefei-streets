"""地下通道的浮雕。题材照实景（学校三维地图全景 2021），画面全部自己画，不临摹原作。
每个形体是一块抬高的面加一圈斜边，坐标 (u 向右, v 向上)，单位米。"""
import math
import random
import geo as G


def ell(u, v, a, b=None, n=14, t=0.0):
    b = b or a
    c, s = math.cos(t), math.sin(t)
    return [(u + a * math.cos(k * 2 * math.pi / n) * c - b * math.sin(k * 2 * math.pi / n) * s, v + a * math.cos(k * 2 * math.pi / n) * s + b * math.sin(k * 2 * math.pi / n) * c) for k in range(n)]


def rect(u0, v0, u1, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def limb(a, b, r0, r1):
    d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1e-6
    n = (-(b[1] - a[1]) / d, (b[0] - a[0]) / d)
    t = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    return [(a[0] - n[0] * r0, a[1] - n[1] * r0), (b[0] - n[0] * r1, b[1] - n[1] * r1), (b[0] + t[0] * r1, b[1] + t[1] * r1), (b[0] + n[0] * r1, b[1] + n[1] * r1), (a[0] + n[0] * r0, a[1] + n[1] * r0), (a[0] - t[0] * r0, a[1] - t[1] * r0)]


class Art:
    def __init__(s, w, h):
        s.w, s.h, s.S = w, h, []

    def put(s, poly, d, z=0.0, tone=1.0):
        """d 抬高，z 底面高度"""
        if G.area(poly) < 0:
            poly = poly[::-1]
        if d < 0:                                      # 窗、黑板这类凹进去的，画成贴在面上的一块深色
            z, d = z + .004, 0
        s.S.append((poly, z, z + d, tone))

    # ---- 云纹、山、树、鸟 ----
    def cloud(s, u, v, l, d=.018, tone=1.0):
        t = .035
        s.put(rect(u, v, u + l, v + t), d, 0, tone)
        s.put(rect(u + l * .18, v + .085, u + l * .80, v + .085 + t), d, 0, tone)
        s.put(rect(u + l * .42, v - .085, u + l * 1.15, v - .085 + t), d, 0, tone)
        for x, y in ((u + l, v + .0425 + t / 2), (u + l * .18, v + .0425 + t / 2), (u + l * .42, v - .0425 + t / 2)):
            s.put(ell(x, y, .060, n=10), d, 0, tone)

    def hills(s, u0, u1, v, h, seed, d=.012):
        r = random.Random(seed)
        n = max(4, int((u1 - u0) / .35))
        top = [(u0 + (u1 - u0) * i / n, v + h * (.35 + .65 * r.random()) * math.sin(math.pi * min(1, .12 + i / n * .88)) + .02) for i in range(n + 1)]
        s.put([(u1, v), *top[::-1], (u0, v)], d)

    def tree(s, u, v, h, d=.02):
        s.put(limb((u, v), (u, v + h * .5), .025, .018), d)
        for a, b, r in ((0, .72, .24), (-.16, .56, .17), (.17, .58, .18)):
            s.put(ell(u + a * h, v + b * h, r * h, r * h * .86, 9), d + .006)

    def bird(s, u, v, l, d=.03):
        s.put([(u - l * .5, v + l * .24), (u - l * .12, v + l * .02), (u, v - l * .10), (u + l * .26, v - l * .02), (u + l * .10, v + l * .06), (u + l * .34, v + l * .42), (u - l * .02, v + l * .13)], d)

    # ---- 人 ----
    def man(s, u, v, H, side=1, la=(-1.2, -1.35), ra=(-1.9, -1.8), walk=.06, coat=.40, d=.034, z=0.0):
        """站着的人。la/ra：两臂的上臂、前臂角度（弧度，0 朝右，-pi/2 垂下）"""
        hip, sh = v + H * .47, v + H * .81
        for k in (-1, 1):
            f = (u + k * H * walk, v + H * .02)
            s.put(limb((u + k * H * .035, hip), f, H * .050, H * .032), d * .7, z)
            s.put(ell(f[0] + side * H * .025, v + H * .018, H * .05, H * .018, 8), d * .8, z)
        s.put([(u - H * .085, v + H * (.47 - (coat - .40))), (u + H * .085, v + H * (.47 - (coat - .40))), (u + H * .082, hip + H * .14), (u + H * .118, sh - H * .02), (u + H * .07, sh + H * .02), (u - H * .07, sh + H * .02), (u - H * .118, sh - H * .02), (u - H * .082, hip + H * .14)], d, z)
        for k, (a, b) in ((1, la), (-1, ra)):
            p = (u + k * H * .100, sh - H * .025)
            q = (p[0] + math.cos(a) * H * .165, p[1] + math.sin(a) * H * .165)
            w = (q[0] + math.cos(b) * H * .155, q[1] + math.sin(b) * H * .155)
            s.put(limb(p, q, H * .036, H * .029), d * 1.18, z)
            s.put(limb(q, w, H * .029, H * .021), d * 1.22, z)
            s.put(ell(*w, H * .024, n=8), d * 1.3, z)
        s.put(limb((u, sh), (u, sh + H * .06), H * .030, H * .028), d * .9, z)
        s.head(u + side * H * .008, sh + H * .115, H * .066, side, d * 1.25, z)

    def head(s, u, v, r, side, d, z=0.0, hair=True):
        """脸不刻五官，只有头形、头发和面部的一层起伏"""
        s.put(ell(u, v, r * .84, r * 1.08, 14), d, z)
        if hair:
            s.put([(u - r * .90, v + r * .10), (u - r * .66, v + r * .34), (u - r * .1 * side, v + r * .56), (u + r * .66, v + r * .34), (u + r * .90, v + r * .10), (u + r * .86, v + r * .80), (u + r * .40, v + r * 1.18), (u - r * .40, v + r * 1.18), (u - r * .86, v + r * .80)], d * .22, z + d)

    def bust(s, u, v, H, side=1, arm=None, d=.045, z=0.0):
        """半身像，H 为从下沿到头顶"""
        r = H * .165
        sh = v + H * .56
        s.put([(u - H * .34, v), (u + H * .34, v), (u + H * .36, sh - H * .10), (u + H * .22, sh), (u + H * .08, sh + H * .05), (u - H * .08, sh + H * .05), (u - H * .22, sh), (u - H * .36, sh - H * .10)], d, z)
        s.put([(u - H * .075, sh + H * .045), (u, sh - H * .18), (u + H * .075, sh + H * .045)], d * .18, z + d)
        s.put(limb((u, sh), (u, sh + H * .12), H * .075, H * .07), d * .9, z)
        s.head(u, v + H * .80, r, side, d * 1.25, z)
        if arm:
            p, q = (u + side * H * .29, sh - H * .10), (u + side * H * .40, v + H * .16)
            s.put(limb(p, q, H * .080, H * .062), d * 1.3, z)
            s.put(limb(q, arm, H * .062, H * .044), d * 1.4, z)
            s.put(ell(*arm, H * .052, H * .042, 9), d * 1.5, z)

    def crowd(s, u0, u1, v, H, rows, seed, d=.03):
        r = random.Random(seed)
        for k in range(rows)[::-1]:
            n = int((u1 - u0) / (H * .27))
            for i in range(n):
                u = u0 + (u1 - u0) * (i + .5 + (.5 if k % 2 else 0) * .8) / n
                h = H * r.uniform(.95, 1.04)
                y = v + k * H * .16
                e = d * (1 - k * .22)
                if k == 0:
                    s.man(u, y, h, r.choice((-1, 1)), (-1.35, -1.75), (-1.80, -1.40), .035, d=e)
                else:
                    s.put([(u - h * .11, y + h * .5), (u + h * .11, y + h * .5), (u + h * .11, y + h * .79), (u + h * .05, y + h * .84), (u - h * .05, y + h * .84), (u - h * .11, y + h * .79)], e)
                    s.head(u, y + h * .925, h * .066, r.choice((-1, 1)), e * 1.2)

    # ---- 物件 ----
    def ring(s, u, v, r, w, d=.02, n=26, t=0.0, b=None):
        b = b or r
        A, B = ell(u, v, r, b, n, t), ell(u, v, r - w, b - w, n, t)
        for i in range(n):
            j = (i + 1) % n
            s.put([A[i], A[j], B[j], B[i]], d)

    def atom(s, u, v, r):
        for k in range(3):
            s.ring(u, v, r, .022, .016, 24, k * math.pi / 3, r * .36)
        s.put(ell(u, v, r * .13, n=10), .035)

    def house(s, u, v, w, h, nx, ny, d=.028, roof=True):
        s.put(rect(u, v, u + w, v + h), d)
        if roof:
            s.put([(u - .04, v + h), (u + w + .04, v + h), (u + w * .94, v + h + h * .16), (u + w * .06, v + h + h * .16)], d + .010)
        a, b = w / nx, h / ny
        for i in range(nx):
            for j in range(ny):
                s.put(rect(u + a * (i + .25), v + b * (j + .28), u + a * (i + .75), v + b * (j + .80)), .008, d, .78)

    def gatehouse(s, u, v, w, h):
        """校门：两根方柱一道横梁"""
        for x in (u, u + w * .30, u + w * .62, u + w * .92):
            s.put(rect(x, v, x + w * .08, v + h * .80), .040)
            s.put(rect(x - w * .012, v + h * .80, x + w * .092, v + h * .86), .048)
        s.put(rect(u + w * .28, v + h * .86, u + w * .72, v + h), .044)
        for i in range(9):
            s.put(rect(u + w * (.105 + i * .021), v, u + w * (.112 + i * .021), v + h * .46), .016)
            s.put(rect(u + w * (.725 + i * .021), v, u + w * (.732 + i * .021), v + h * .46), .016)

    def table(s, u0, u1, v, h, d=.05):
        s.put(rect(u0, v + h - .05, u1, v + h), d + .02)
        for x in (u0 + .06, u1 - .11):
            s.put(rect(x, v, x + .05, v + h - .05), d)


def panel(k, w=9.0, h=1.7):
    """六个题材"""
    a = Art(w, h)
    if k == 0:                                            # 建校：校门和师生
        a.hills(.2, 3.4, .35, .35, 3)
        a.gatehouse(.45, .22, 2.6, 1.05)
        a.ring(1.75, .85, .78, .03, .014, 30)
        a.crowd(3.3, 7.1, .16, .92, 3, 5)
        a.house(7.35, .22, 1.35, .72, 6, 3)
        a.tree(7.2, .2, .62), a.tree(8.72, .2, .55)
        a.cloud(3.6, 1.45, 1.2), a.cloud(6.4, 1.36, .9)
    elif k == 1:                                          # 握手和座谈
        a.bust(1.55, .10, 1.42, 1, (2.18, .52), .050)
        a.bust(2.90, .10, 1.42, -1, (2.24, .52), .050, .004)
        for i in range(5):
            a.bust(4.55 + i * .78, .44, .82 - (i % 2) * .04, (-1, 1)[i % 2], None, .034)
        a.table(4.15, 8.2, .14, .44)
        for i in range(4):
            a.put(rect(4.6 + i * .9, .58, 4.86 + i * .9, .60), .02, .05)
        a.cloud(3.7, 1.42, .9), a.cloud(7.3, 1.44, .9)
    elif k == 2:                                          # 讲课
        a.put(rect(.4, .55, 2.9, 1.45), .022)
        a.put(rect(.46, .61, 2.84, 1.39), -.010, .022, .74)
        for i in range(4):
            a.put(rect(.62, 1.22 - i * .16, .62 + (1.3, 1.7, .9, 1.45)[i], 1.235 - i * .16), .006, .013, 1.25)
        a.man(3.25, .14, 1.30, -1, (-1.2, -1.0), (2.75, 2.30), .05, .46, .042)
        for r in range(3):
            for i in range(6 - r % 2):
                a.bust(4.55 + i * .72 + (r % 2) * .36, .62 - r * .24, .60, -1, None, .020 + r * .012, r * .010)
        a.atom(8.45, 1.18, .36)
    elif k == 3:                                          # 南迁：火车、行李、山
        a.hills(.1, 8.9, .42, .72, 11)
        a.put(rect(.2, .30, 8.8, .33), .02), a.put(rect(.2, .22, 8.8, .24), .02)
        a.put([(.5, .40), (2.2, .40), (2.2, .98), (1.75, .98), (1.75, .78), (.62, .78), (.5, .66)], .040)
        a.put(rect(.78, .78, .92, .98), .040), a.put(ell(1.2, .78, .10, .08, 10), .044)
        for x in (.75, 1.15, 1.55, 1.98):
            a.ring(x, .40, .13, .035, .05, 14)
        for c in range(2):
            u = 2.35 + c * 1.55
            a.put(rect(u, .42, u + 1.42, .96), .036)
            for i in range(5):
                a.put(rect(u + .10 + i * .26, .64, u + .28 + i * .26, .84), .008, .036, .78)
            for x in (u + .28, u + 1.14):
                a.ring(x, .40, .11, .03, .046, 12)
        for i in range(6):
            a.man(5.75 + i * .50, .10, .98 - (i % 3) * .03, 1, (-1.0, -.6), (-2.2, -1.7), .10, .42, .036, .004)
            if i % 2:
                a.put(rect(5.86 + i * .50, .22, 6.06 + i * .50, .40), .05)
        a.cloud(1.0, 1.28, 1.3), a.cloud(6.4, 1.42, 1.2)
    elif k == 4:                                          # 做实验
        a.table(.4, 4.3, .14, .60)
        for u, n in ((.75, 0), (1.45, 1), (3.55, 2)):
            a.put([(u, .74), (u + .22, .74), (u + .14, .92), (u + .14, 1.02), (u + .08, 1.02), (u + .08, .92)] if n != 1 else rect(u, .74, u + .42, 1.02), .040)
        a.put(limb((2.3, .80), (2.72, 1.14), .05, .04), .046), a.put(rect(2.2, .74, 2.6, .79), .05)
        a.bust(1.15, .56, .98, 1, (1.62, .90), .032)
        a.bust(3.05, .56, .98, -1, (2.62, 1.0), .032)
        a.man(4.85, .14, 1.28, -1, (-1.3, -1.8), (-2.3, 2.9), .05, .62, .040)
        a.man(5.55, .14, 1.24, -1, (-1.2, -1.5), (-2.0, -2.6), .05, .62, .040)
        a.ring(7.35, .80, .62, .06, .030, 34), a.ring(7.35, .80, .44, .03, .018, 30)
        for i in range(8):
            t = i * math.pi / 4
            a.put(limb((7.35 + .62 * math.cos(t), .80 + .62 * math.sin(t)), (7.35 + .62 * math.cos(t) - .34 * math.sin(t), .80 + .62 * math.sin(t) + .34 * math.cos(t)), .022, .016), .024)
        a.cloud(5.2, 1.46, .9)
    else:                                                 # 飞天：火箭、卫星、光路
        a.hills(.1, 3.2, .14, .40, 23)
        a.put([(1.45, .30), (1.75, .30), (1.75, 1.18), (1.60, 1.48), (1.45, 1.18)], .044)
        a.put([(1.28, .26), (1.45, .34), (1.45, .62)], .036), a.put([(1.75, .34), (1.92, .26), (1.75, .62)], .036)
        for i in range(5):
            a.put(ell(1.2 + i * .2, .22 - (i % 2) * .03, .15, .10, 9), .030)
        a.put(rect(4.30, .86, 4.72, 1.20), .044)
        for k2 in (-1, 1):
            for i in range(3):
                x = 4.51 + k2 * (.42 + i * .27)
                a.put(rect(x - .12, .88, x + .12, 1.18), .026)
        a.put(limb((4.51, 1.20), (4.51, 1.42), .012, .010), .03)
        for x in (3.3, 5.75):
            a.put(limb((4.51, .84), (x, .20), .013, .010), .016)
        for x in (3.15, 5.6):
            a.put([(x - .16, .14), (x + .42, .14), (x + .30, .30), (x - .04, .30)], .036)
            a.put(ell(x + .13, .32, .16, .13, 12), .040)
        a.atom(6.65, 1.10, .42)
        for i in range(4):
            a.man(7.25 + i * .42, .14, 1.06 - i % 2 * .05, -1, (-1.3, -1.6), ((2.4, 2.2) if i % 2 else (-1.9, -1.7)), .05, .44, .036)
        a.cloud(2.4, 1.40, 1.0), a.cloud(7.5, 1.46, .9), a.cloud(5.6, .62, .7)
    return a


def engrave(a, text, at, d, z, tone, px=30):
    """刻字：把字形切成一行行小长条。at(s, t)：s 沿字行 0..1，t 从下到上 0..1 → (u, v)"""
    from PIL import Image, ImageDraw
    import signs
    f = signs.fnt(px)
    x0, y0, x1, y1 = f.getbbox(text)
    im = Image.new('L', (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(im).text((-x0, -y0), text, font=f, fill=255)
    W, H = im.size
    p = im.load()
    for y in range(H):
        x = 0
        while x < W:
            if p[x, y] > 110:
                b = x
                while x < W and p[x, y] > 110:
                    x += 1
                a.put([at(b / W, 1 - (y + 1) / H), at(x / W, 1 - (y + 1) / H), at(x / W, 1 - y / H), at(b / W, 1 - y / H)], d, z, tone)
            else:
                x += 1


def scaled(a, k):
    a.w, a.h = a.w * k, a.h * k
    a.S = [([(u * k, v * k) for u, v in P], z0, z1, t) for P, z0, z1, t in a.S]
    return a


def flag(w=10.5, h=4.2):
    """东口左墙：一群人托着大旗，卫星、云纹、飞鸟、高楼、树"""
    a = Art(w, h)
    F = [(2.6, 1.95), (6.9, 1.35), (8.35, 2.85), (5.0, 3.95)]
    a.put(F, .09, .06)
    fl = lambda s, t: tuple((F[0][i] * (1 - s) + F[1][i] * s) * (1 - t) + (F[3][i] * (1 - s) + F[2][i] * s) * t for i in (0, 1))
    engrave(a, '中国科学技术大学', lambda s, t: fl(.14 + .72 * s, .10 + .20 * t), .010, .15, .45)
    for r0, r1 in ((.215, .20), (.15, .14)):                       # 圆徽只做两圈和一颗原子，不刻真校徽
        for i in range(28):
            p, q_ = i * math.pi / 14, (i + 1) * math.pi / 14
            a.put([fl(.5 + r_ * .72 * math.cos(v), .66 + r_ * 1.15 * math.sin(v)) for r_, v in ((r0, p), (r0, q_), (r1, q_), (r1, p))], .012, .15, .5)
    for tt in (0, math.pi / 3, 2 * math.pi / 3):
        for i in range(16):
            e_ = lambda v, r_: fl(.5 + .72 * r_ * (.125 * math.cos(v) * math.cos(tt) - .045 * math.sin(v) * math.sin(tt)), .66 + 1.15 * r_ * (.125 * math.cos(v) * math.sin(tt) + .045 * math.sin(v) * math.cos(tt)))
            p, q_ = i * math.pi / 8, (i + 1) * math.pi / 8
            a.put([e_(p, 1.05), e_(q_, 1.05), e_(q_, .92), e_(p, .92)], .010, .15, .5)
    e = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    n = 11
    for i in range(n):
        p = e(F[0], F[1], (i + .3) / n)
        a.man(p[0], p[1] - 1.17, 1.02, 1, (1.15, 1.45), (2.0, 1.7), .07, .40, .07)
    for i in range(5):
        p = e(F[1], F[2], (i + .5) / 5)
        a.man(p[0] + .10, p[1] - 1.10, .92 - i * .05, 1, (1.2, 1.5), (2.0, 1.7), .06, .40, .06)
    a.cloud(.5, 2.35, 1.7, .05), a.cloud(1.0, 1.45, 1.5, .05), a.cloud(7.9, 1.3, 1.5, .05), a.cloud(6.6, 3.75, 1.6, .05)
    a.put([(1.45, 3.05), (1.85, 3.25), (1.72, 3.52), (1.32, 3.32)], .08)
    for q in ([(.72, 2.72), (1.36, 3.06), (1.26, 3.24), (.62, 2.90)], [(1.92, 3.34), (2.52, 3.64), (2.42, 3.82), (1.80, 3.54)]):
        a.put(q, .05)
    a.house(9.15, 1.75, .62, 1.65, 4, 11, .07, False)
    a.put(rect(9.30, 3.40, 9.62, 3.62), .06), a.put(rect(8.85, 1.55, 10.1, 1.75), .07)
    for u, v, l in ((3.1, 3.7, .34), (3.7, 4.0, .28), (8.8, 3.6, .30), (2.2, 2.6, .26)):
        a.bird(u, v, l, .05)
    for u in (1.7, 2.05, 9.95, 10.2):
        a.tree(u, 1.5 if u > 5 else 1.62, .62, .05)
    return scaled(a, 1.2), F


def song(w=10.5, h=4.0):
    """东口右墙：曲谱板（五线和音符是装饰图案，不是真谱，也不刻歌词）、亭子山石、招手的人、树林"""
    a = Art(w, h)
    B = (3.35, .98, 8.45, 3.80)
    a.put(rect(*B), .09)
    r = random.Random(58)
    engrave(a, '永恒的东风', lambda s, t: (5.35 + 1.1 * s, 3.46 + .20 * t), .010, .09, .45)
    for s in range(5):
        y = 3.18 - s * .42
        for i in range(5):
            a.put(rect(3.85, y - i * .055, 8.05, y - i * .055 + .010), .010, .09, .62)
        for i in range(30):
            u = 4.05 + i * .132
            if r.random() < .82:
                v = y - r.randrange(9) * .0275
                a.put(ell(u, v, .034, .025, 7, .3), .018, .09, .55)
                a.put(rect(u + .024, v, u + .036, v + .15), .014, .09, .55)
        for i in range(6):
            a.put(rect(3.85 + i * .84, y - .22, 3.862 + i * .84, y + .01), .012, .09, .6)
    a.hills(.3, 3.1, .85, .55, 41, .05)
    a.put([(.75, 1.75), (2.15, 1.75), (1.95, 1.90), (1.62, 2.02), (1.45, 2.22), (1.28, 2.02), (.95, 1.90)], .08)
    for u in (.95, 1.27, 1.60, 1.92):
        a.put(rect(u, 1.20, u + .055, 1.75), .06)
    a.put(rect(.82, 1.12, 2.08, 1.20), .07)
    a.man(3.15, .80, 1.45, 1, (.95, 1.25), (-1.9, -1.6), .06, .40, .08)
    for i in range(7):
        a.tree(8.55 + i * .26, 1.05 + (i % 2) * .05, .85 - abs(i - 3) * .07, .05 + (i % 2) * .01)
    a.cloud(.6, .62, 2.6, .05), a.cloud(4.2, .72, 2.4, .05), a.cloud(7.6, .70, 1.6, .05), a.cloud(2.0, 2.55, 1.1, .05)
    for u, v, l in ((2.7, 3.30, .42), (3.4, 3.62, .50), (8.7, 3.05, .34), (9.1, 2.72, .28), (9.6, 2.9, .26)):
        a.bird(u, v, l, .05)
    return scaled(a, 1.2), B


def mesh(a, e=.35):
    """→ [(点 (u,v,d), 法线, 三角形, 明暗)]。斜边的底比顶宽 e×高"""
    out = []
    for P, z0, z1, tone in a.S:
        v, T = G.triangulate(P)
        n = len(P)
        top = [(p[0], p[1], z1) for p in P]
        out.append(([(p[0], p[1], z1) for p in v], (0, 0, 1) if z1 >= z0 or True else 0, T, tone))
        w = abs(z1 - z0) * e
        low = []
        for i in range(n):
            A, B, C = P[i - 1], P[i], P[(i + 1) % n]
            n1, n2 = _n(A, B), _n(B, C)
            m = (n1[0] + n2[0], n1[1] + n2[1])
            l = math.hypot(*m) or 1
            low.append((B[0] + m[0] / l * w, B[1] + m[1] / l * w, z0))
        for i in range(n):
            j = (i + 1) % n
            nn = _n(P[i], P[j])
            out.append(([low[i], low[j], top[j], top[i]], (nn[0] * .92, nn[1] * .92, .38), [(0, 1, 2), (0, 2, 3)], tone))
    return out


def _n(a, b):
    d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1e-9
    return ((b[1] - a[1]) / d, -(b[0] - a[0]) / d)


if __name__ == '__main__':                                # 预览
    import sys
    from PIL import Image, ImageDraw
    K = 150
    A = [panel(k) for k in range(6)] + [flag()[0], song()[0]]
    im = Image.new('RGB', (2 * int(12.8 * K), int((3 * 1.85 + 5.4) * K)), (60, 60, 60))
    d = ImageDraw.Draw(im)
    L = (-.35, .75, .56)
    tot = 0
    for i, a in enumerate(A):
        x0 = (i % 2) * int(12.8 * K) + 10
        y0 = int((i // 2 * 1.85 + a.h + .05) * K)
        c = (150, 165, 164) if i < 6 else (190, 176, 158)
        f = (158, 174, 172) if i < 6 else (196, 150, 66)
        d.rectangle((x0, y0 - a.h * K, x0 + a.w * K, y0), fill=c)
        M = mesh(a)
        tot += sum(len(m[0]) for m in M)
        for P, n, T, t in M:
            s = (.42 + .75 * max(0, sum(p * q for p, q in zip(n, L)))) * t
            for tr in T:
                d.polygon([(x0 + P[q][0] * K, y0 - P[q][1] * K) for q in tr], fill=tuple(min(255, int(v * s)) for v in f))
    im.resize((im.width // 2, im.height // 2), Image.LANCZOS).save(sys.argv[1], quality=88)
    print('顶点', tot)
