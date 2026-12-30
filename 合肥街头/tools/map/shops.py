"""校外沿街店面：每一段墙上有哪些店、招牌什么颜色；金寨路东侧商铺的外形；黄山路北侧的学院大门、围墙和过街天桥。
行业、颜色、先后次序照百度地图全景（多数 2022-09，少数 2020-06、2022-03，逐段记在 docs/places.md），楼的位置照 2026-03-13 卫星图。
店名是自己起的，不照抄真实店名和标志；每家的确切宽度量不出来，是近似。"""
import math
import numpy as np

RED, WINE, BROWN, DARK, NAVY, BLUE, SKY, GREEN, TEAL, ORANGE, YEL, CREAM, WHITE, GREY = (
    (196, 28, 24), (128, 22, 30), (92, 56, 36), (34, 32, 32), (28, 40, 92), (22, 84, 170), (70, 150, 205), (22, 112, 62), (16, 134, 134), (226, 96, 28), (246, 196, 40), (240, 226, 196), (248, 247, 242), (96, 102, 110))
GOLD = (236, 196, 110)
F, S_, H_, C_ = 'food', 'goods', 'hair', 'desk'
# 键: 店名, 小字, 底色, 字色, 店里的样子
SIGNS = dict(
    # 肥西路东侧
    f1=('小圆快餐', '', RED, WHITE, F), f2=('半汤小馆', '一碗热汤', CREAM, WINE, F), f3=('老灶地锅鸡', '', DARK, WHITE, F), f4=('翠叶汤包', '', GREEN, WHITE, F), f5=('明目眼镜', '', BLUE, WHITE, C_),
    f6=('雪顶奶茶', '', RED, WHITE, F), f7=('鲜果园', '', (20, 74, 52), WHITE, S_), f8=('小锅米线', '', DARK, ORANGE, F), f9=('砂锅小灶', '', RED, YEL, F), f10=('大碗冒菜', '', YEL, DARK, F),
    f11=('街舞教室', '', WINE, WHITE, C_), f12=('山城小面', '', (206, 30, 60), WHITE, F), f13=('口腔门诊部', '', GREEN, WHITE, C_), f14=('日日超市', '', RED, WHITE, S_), f15=('一杯清茶', '', (120, 196, 196), WHITE, F),
    f16=('喷香烤饼', '', WHITE, RED, F), f17=('手工豆花', '', GREY, WHITE, F), f18=('蜀香人家', '', WINE, WHITE, F), f19=('老街川菜馆', '', DARK, WHITE, F), f20=('炭火烧烤', '过桥米线', DARK, WHITE, F),
    f21=('锅贴烧麦', '', CREAM, DARK, F), f22=('麻辣烫', '', ORANGE, WHITE, F), f23=('宾馆', '', WINE, GOLD, C_), f24=('清真牛肉面', '', TEAL, WHITE, F), f25=('现烤面包', '', WHITE, GREY, F), f26=('夜市烧烤', '', NAVY, WHITE, F),
    f27=('水果杂货', '', RED, YEL, S_), f28=('生活超市', '', NAVY, WHITE, S_),
    # 黄山路北侧，褐色统一招牌
    h1=('造型理发', '', BROWN, CREAM, H_), h2=('考研书店', '', BROWN, CREAM, S_), h3=('光明眼镜', '', BROWN, CREAM, C_), h4=('四季服装', '', BROWN, CREAM, S_), h5=('视力配镜', '', BROWN, CREAM, C_), h6=('美发沙龙', '', BROWN, CREAM, H_),
    h7=('街角杂货', '', BROWN, CREAM, S_), h8=('家常小炒', '', RED, WHITE, F), h9=('排骨米饭', '', RED, YEL, F), h10=('平价药房', '', GREEN, WHITE, S_), h11=('百汇超市', '', BLUE, WHITE, S_), h12=('湘味快餐', '', RED, WHITE, F),
    # 金寨路西侧
    j1=('奶油小方', '', YEL, BROWN, F), j2=('炸鸡汉堡', '', RED, WHITE, F), j3=('牛肉粉面', '', BROWN, WHITE, F), j4=('韩式烤肉', '', (110, 78, 60), WHITE, F), j5=('鸡公煲', '', RED, WHITE, F), j6=('蒸包铺', '', ORANGE, WHITE, F),
    j7=('日式拉面', '', DARK, WHITE, F), j8=('潮流服饰', '', CREAM, DARK, S_), j9=('火锅鸡煲', '', RED, WHITE, F), j10=('铜锅涮肉', '', WINE, GOLD, F), j11=('复印图文', '', WHITE, BLUE, C_), j12=('商业银行', '', BLUE, WHITE, C_),
    j13=('重庆老火锅', '', RED, WHITE, F), j14=('江淮饭店', '', RED, YEL, F),
    # 金寨路东侧，东校区沿街
    g1=('手机专营', '', WHITE, ORANGE, C_), g2=('数码快修', '', WHITE, (190, 40, 50), C_), g3=('智能安防', '', YEL, DARK, C_), g4=('办公设备', '', GREEN, WHITE, C_), g5=('打印机耗材', '', WHITE, BLUE, C_),
    g6=('山地车行', '', BLUE, WHITE, S_), g7=('折叠自行车', '', BLUE, WHITE, S_), g8=('知新书屋', '', (226, 228, 230), DARK, S_), g9=('一心图文', '打字 复印 装订', WHITE, RED, C_), g10=('养发馆', '', GREEN, WHITE, H_),
    g11=('仪器耗材', '', BLUE, WHITE, S_), g12=('航空售票', '', NAVY, WHITE, C_), g13=('电子元件', '', WHITE, NAVY, C_), g14=('彩印中心', '', BLUE, WHITE, C_), g15=('化学试剂', '', SKY, WHITE, S_), g16=('通讯营业厅', '', TEAL, WHITE, C_))
BIG = {'w_hotel': ('宾馆住宿', (24, 52, 140), WHITE), 'w_dq': ('安徽电气工程职业技术学院', None, (226, 178, 74))}
KIND = {F: (1, 4, 6), S_: (0, 3, 5), H_: (2,), C_: (7,)}
INSIDE = {'q_' + k: KIND[v[4]] for k, v in SIGNS.items()}


def add_signs(add):
    for k, (t, sub, bg, fg, _) in SIGNS.items():
        add('q_' + k, t, bg, fg, w=360, h=80, sub=sub)
    t, bg, fg = BIG['w_hotel']
    add('w_hotel', t, bg, fg, w=92, h=320, vert=True)
    t, bg, fg = BIG['w_dq']
    add('w_dq', t, bg, fg, w=1010, h=92, fit=.96, ol=(90, 60, 20))


# 每段：范围 x0,z0,x1,z1；朝向；从外面看由左到右的店和相对宽度。范围按墙的中点判断
Q = lambda s: [((k.split('*')[0]), float(k.split('*')[1]) if '*' in k else 1.0) for k in s.split()]
FRONTS = [
    ((-312, -228, -300, -170), (-1, 0), Q('f1*1.2 f2 f3*1.6 f1 f4 f5 f3 s11')),                                          # 兴科大厦西面
    ((-310, -130, -304, -36), (-1, 0), Q('f6 f7 f17 f25 f8 f9 f10*1.3 f11 f12*1.2 f26 f16 f13*1.4 f14*1.3 f15 f9 f17 f22 s25 s10')),   # 百盛苑底商
    ((-314, -26, -300, -9), (-1, 0), Q('f18*1.4 f19*1.6 f20')),
    ((-314, -9, -302, 9), (-1, 0), Q('f21 f22*1.2 f23*1.2 f24 f25')),
    ((-314, 9, -302, 32), (-1, 0), Q('f26*1.4 f27*1.6 f16 f28*1.3 f7')),                                    # 朝阳综合楼
    ((-140, -330, -70, -308), (0, 1), Q('h1 h2*1.2 h3 h4 s23 h5 h4 h3 f1*1.3 h6 h2')),                                  # 黄山路北侧住宅底商
    ((-74, -330, -16, -308), (0, 1), Q('h5 h6 s17 s10 h4 h1 h3 h7*1.4 h7')),
    ((0, -320, 64, -308), (0, 1), Q('h8*1.6 h12 h9*1.3 s8 h10*1.4 h11*2 s16 h8')),
    ((410, -260, 475, -170), (1, 0), Q('j8 j2*1.2 j11 j8 j3*1.2 s13 j1 j6 j3*1.3 j5*1.2 j4 j7*1.3 j1 j6 s9 j2 s8 j9')),      # 金寨路口商场
    ((385, -158, 410, -140), (1, 0), Q('j9*1.6 j10 j9')),
    ((296, -24, 320, 2), (1, 0), Q('j12*4 s24')),
    ((110, 375, 145, 432), (1, 0), Q('j14*1.5 j13*2 f14 j6 j5 j14 s11 j13')),
    ((455, -195, 505, -90), (-1, 0), Q('g2 g1 g16 g3 g1 g13 g5 g4 g2 g11')),                                             # 东校区沿街：由北往南
    ((425, -112, 462, -60), (-1, 0), Q('g5 g1 g4 g13')),
    ((345, -42, 415, 64), (-1, 0), Q('g14 g9 g15 g11 g6 g7 g8 g5 g16 g9')),
    ((240, 155, 300, 305), (-1, 0), Q('g11 g13 g5 g15 g14 g9 g10 g11 g8 g16 g4 g9')),
    ((200, 298, 243, 447), (-1, 0), Q('g9 g14 g8 g5 g13 g12 g14 g11 g10 g16 g15 g4 g9')),
]


def front(m, n, Ln, wide=4.2):
    """这段墙的店：[(起点, 终点, 招牌)]，没登记的返回 None"""
    for (x0, z0, x1, z1), d, ls in FRONTS:
        if x0 <= m[0] <= x1 and z0 <= m[1] <= z1 and n[0] * d[0] + n[1] * d[1] > .5:
            k = max(1, round(Ln / wide))                                  # 长墙从头接着排，短墙只取前几家
            at = 0
            if d[0]:                                                       # 南北向的长排被分成几段时，按位置接着排，别每段都从第一家开始
                f = (m[1] - z0) / (z1 - z0)
                at = int((f if d[0] < 0 else 1 - f) * len(ls)) - k // 2
            pick = [ls[(max(0, at) + i) % len(ls)] for i in range(k)]
            tot = sum(w for _, w in pick)
            u, out = 0.0, []
            for key, w in pick:
                w = w / tot * Ln
                out.append((u, u + w, key if key in ('s8', 's9', 's10', 's11', 's13', 's16', 's17', 's23', 's24', 's25') else 'q_' + key))
                u += w
            return out
    return None


# ---------- 金寨路东侧的两层商铺 ----------
def gk(o, b):
    """铁灰色立柱十米一间，白檐口，屋顶一排白色钢架（全景 2022-03-24）"""
    p, y0, yt = b['p'], b['y0'], b['ytop']
    for a, c in zip(p, p[1:] + p[:1]):
        a, c = c, a
        L_ = math.dist(a, c)
        t = ((c[0] - a[0]) / L_, (c[1] - a[1]) / L_) if L_ else (1, 0)
        n = (-t[1], t[0])
        if L_ < 6 or n[0] > -.5:
            continue
        yaw = math.atan2(t[1], t[0])
        P = lambda u, d: (a[0] + t[0] * u + n[0] * d, a[1] + t[1] * u + n[1] * d)
        k = max(1, round(L_ / 10))
        for i in range(k + 1):
            u = min(max(L_ * i / k, .2), L_ - .2)
            q = P(u, .22)
            o.s.box('flat', (q[0], (y0 + yt) / 2 - .3, q[1]), (.36, yt - y0 + .6, .40), yaw, C=(.20, .23, .27, .5))
            o.solid((q[0], (y0 + yt) / 2 - .3, q[1]), (.36, yt - y0 + .6, .40), yaw)
        q = P(L_ / 2, .30)
        o.s.box('flat', (q[0], yt + .05, q[1]), (L_ + .3, .42, .70), yaw, bottom=True, C=(.86, .87, .88, .5))
        o.s.box('flat', (q[0], y0 + 4.46, q[1]), (L_, .16, .56), yaw, bottom=True, C=(.80, .82, .84, .5))
        m = max(2, round(L_ / 5))
        for i in range(m + 1):
            q = P(min(max(L_ * i / m, .2), L_ - .2), -.3)
            o.s.box('flat', (q[0], yt + .75, q[1]), (.09, 1.5, .09), yaw, C=(.88, .89, .90, .4))
        for h in (.75, 1.45):
            q = P(L_ / 2, -.3)
            o.s.box('flat', (q[0], yt + h, q[1]), (L_, .08, .08), yaw, C=(.88, .89, .90, .4))


def hotel(o):
    """朝阳综合楼宾馆的两层高蓝色竖招牌"""
    from hero import sign
    a, c = (-306, -10), (-311, 11)
    L_ = math.dist(a, c)
    t = ((c[0] - a[0]) / L_, (c[1] - a[1]) / L_)
    n = (-t[1], t[0])
    x, z = a[0] + t[0] * 8 + n[0] * .2, a[1] + t[1] * 8 + n[1] * .2
    y = o.g.y1(x + n[0], z + n[1]) + 4.6
    yaw = math.atan2(t[1], t[0])
    o.s.box('flat', (x, y + 3.0, z), (2.3, 5.9, .36), yaw, bottom=True, C=(.08, .16, .46, .5))
    sign(o, 'w_hotel', (x + n[0] * .2, y + 3.0, z + n[1] * .2), n, 5.4)


# ---------- 黄山路北侧 ----------
GATE = (-217.0, -199.0)
BRIDGE = 143.0
# 金寨路东侧商铺门前停车的铺装带（实景是地砖和停车位，不是草地）
APRON = [[(494, -196), (503, -191), (431, -72), (422, -77)], [(405, -44), (413, -39), (352, 61), (344, 57)], [(290, 156), (299, 159), (279, 202), (261, 248), (244, 297), (235, 294), (252, 245), (270, 199)],
         [(234, 297), (242, 300), (231, 336), (225, 359), (206, 444), (197, 442), (216, 357), (222, 333)]]
KEEP = [(-219, -301, -193, -294), (-228, -314, -184, -300), (126, -313.5, 160, -304.5), (126, -269, 160, -260), (141, -304, 145, -266)]


def edge(x, off=0.0):
    """黄山路北侧人行道外沿"""
    return -293.2 - x * .025 - 7.3 - 7.5 - off


def gate(o):
    """一道浅灰长横梁，偏右一座毛石高塔，左右各一段红石墙和传达室（全景 2022-09-26）"""
    from build import GRANITE, CONC
    from hero import wallk, sign, K
    x0, x1 = GATE
    z = edge(-208, .9)
    y = min(o.g.y1(x, z) for x in (x0, -208, x1)) + K
    xa, xb = x0 - 7.5, x1 + 13.0                                      # 横梁两头
    o.s.box('facade', ((xa + xb) / 2, y + 6.0, z - .6), (xb - xa, 2.3, 3.0), 0, bottom=True, C=(.80, .80, .78), **wallk(CONC))
    sign(o, 'w_dq', ((x0 + x1) / 2 - .6, y + 6.0, z + .92), (0, 1), 1.35)
    o.s.box('facade', (x1 + 2.4, y + 5.3, z), (4.8, 11.0, 3.4), 0, C=(.50, .51, .52), **wallk(GRANITE))      # 毛石塔
    o.solid((x1 + 2.4, y + 5.3, z), (4.8, 11.0, 3.4), 0)
    rng = np.random.default_rng(3)
    v = y - .1
    while v < y + 10.4:                                               # 毛石：高低、宽窄、深浅都不齐
        h_ = float(rng.uniform(.42, .72))
        u = x1 + .06
        while u < x1 + 4.5:
            w_ = min(float(rng.uniform(.55, 1.25)), x1 + 4.76 - u)
            c_ = float(rng.uniform(.17, .25))
            o.s.box('flat', (u + w_ / 2, v + h_ / 2, z + 1.70 + float(rng.uniform(.01, .05))), (w_ - .035, h_ - .035, .10), 0, bottom=True, C=(c_, c_ * 1.01, c_ * 1.03, .95))
            u += w_
        v += h_
    o.s.box('facade', (x0 - 4.0, y + 1.5, z), (7.0, 3.2, 1.4), 0, C=(.42, .16, .13), **wallk(GRANITE))        # 红石墙
    o.solid((x0 - 4.0, y + 1.5, z), (7.0, 3.2, 1.4), 0)
    o.s.box('facade', (xa + .5, y + 2.4, z - .6), (1.0, 5.0, 2.6), 0, C=(.80, .80, .78), **wallk(CONC))
    o.s.box('facade', (x1 + 8.9, y + 2.4, z - .8), (8.2, 5.0, 2.6), 0, C=(.72, .72, .71), **wallk(CONC))      # 传达室
    o.solid((x1 + 8.9, y + 2.4, z - .8), (8.2, 5.0, 2.6), 0)
    o.solid((xa + .5, y + 2.4, z - .6), (1.0, 5.0, 2.6), 0)
    for u in (-1.8, 1.4):
        o.s.box('flat', (x1 + 8.9 + u, y + 1.9, z + .52), (2.2, 1.5, .06), 0, C=(.12, .16, .20, .1))
    for x in (x0 + 5.8, x0 + 11.6):                                   # 门岗和道闸
        o.s.box('flat', (x, y + 1.2, z - .5), (1.3, 2.5, 1.5), 0, C=(.15, .17, .19, .3))
        o.solid((x, y + 1.2, z - .5), (1.3, 2.5, 1.5), 0)
        o.s.box('flat', (x - 2.9, y + 1.05, z + .4), (4.2, .10, .06), 0, C=(.86, .20, .14, .5))
    o.solid((x0 + 5.6, y + .8, z + .4), (11.2, 1.6, .2), 0)


def slab(o, P, n, C):
    from inner import orient
    o.s.quad('flat', *orient(P, n), n=n, C=C)


def bridge(o, st):
    """过街天桥：蓝灰色钢箱梁、圆柱墩、灰栏杆（全景 2022-09-26），两头各有东西两跑梯道，能走上去"""
    import numpy as np
    from hero import K
    x = BRIDGE
    zn, zs = edge(x, -2.2), -276.0 + 7.3 + 5.0
    g0 = [o.g.y1(x, z) for z in (zn, zs, (zn + zs) / 2)]
    top = max(g0) + 5.75
    W_, WH = 3.4, (.29, .36, .41, .45)
    zc, L_ = (zn + zs) / 2, zs - zn
    o.s.box('flat', (x, top - .20, zc), (W_, .40, L_ + W_), 0, bottom=True, C=WH)
    o.s.box('flat', (x, top - .58, zc), (W_ * .72, .40, L_ + 1.2), 0, bottom=True, C=WH)
    o.s.box('flat', (x, top + .012, zc), (W_ - .2, .02, L_ + W_ - .2), 0, C=(.42, .44, .45, .9))
    o.solid((x, top - .30, zc), (W_, .60, L_ + W_), 0)
    RAIL = (.33, .36, .38, .35)

    def rail(p, q, y0, y1):
        d = math.dist(p, q)
        n = max(1, round(d / 1.5))
        yw = math.atan2(q[1] - p[1], q[0] - p[0])
        for i in range(n + 1):
            f = i / n
            o.s.box('flat', (p[0] + (q[0] - p[0]) * f, y0 + (y1 - y0) * f + .55, p[1] + (q[1] - p[1]) * f), (.06, 1.1, .06), yw, C=RAIL)
        for i in range(n):
            f = (i + .5) / n
            for h in (.35, .70, 1.08):
                o.s.box('flat', (p[0] + (q[0] - p[0]) * f, y0 + (y1 - y0) * f + h, p[1] + (q[1] - p[1]) * f), (d / n + .02, .05, .05), yw, C=RAIL)
        A, B = (p[0], y0 - .1, p[1]), (q[0], y1 - .1, q[1])
        T = [(A[0], A[1] + 1.25, A[2]), (B[0], B[1] + 1.25, B[2])]
        o.col.append(np.array([A, B, T[1]], float))
        o.col.append(np.array([A, T[1], T[0]], float))
        o.col.append(np.array([A, T[1], B], float))
        o.col.append(np.array([A, T[0], T[1]], float))
    h = W_ / 2 - .06
    for s in (-1, 1):
        rail((x + s * h, zn + W_ / 2), (x + s * h, zs - W_ / 2), top, top)
    for z, s in ((zn, -1), (zs, 1)):
        rail((x - h, z + s * (W_ / 2 - .06)), (x + h, z + s * (W_ / 2 - .06)), top, top)
    for z in (zn, zs):                                                # 桥墩
        y = o.g.y1(x, z)
        for q in range(4):
            o.s.box('flat', (x, (y + top - .7) / 2, z), (1.15, top - .7 - y + .3, .477), q * math.pi / 4, C=(.34, .41, .46, .7))
        o.solid((x, (y + top - .6) / 2, z), (.9, top - .6 - y + .4, .9), 0)
        for sx in (-1, 1):                                            # 梯道
            w, z0, z1 = 2.3, z - 1.15, z + 1.15
            xa = x + sx * W_ / 2
            yg = o.g.y1(xa + sx * 12.6, z) + K
            n = round((top - yg) / .155)
            run = n * .33
            P = lambda i: xa + sx * run * i / n
            for i in range(n):
                yy = top - (top - yg) * (i + 1) / n
                o.s.box('flat', ((P(i) + P(i + 1)) / 2, yy - .10, z), (run / n + .01, .20, w), 0, bottom=True, C=(.60, .61, .61, .9) if i % 2 else (.64, .65, .65, .9))
            for u in (z0 - .05, z1 + .05):                            # 梯梁
                e = xa + sx * run
                for v, nz in ((u - .05, -1), (u + .05, 1)):
                    slab(o, [(xa, top + .10, v), (e, yg + .16, v), (e, yg - .02, v), (xa, top - .62, v)], (0, 0, nz), WH)
                slab(o, [(xa, top + .10, u - .05), (e, yg + .16, u - .05), (e, yg + .16, u + .05), (xa, top + .10, u + .05)], (0, 1, 0), WH)
                rail((xa, u), (xa + sx * run, u), top, yg)
            slab(o, [(xa, top - .60, z0), (xa + sx * run, yg, z0), (xa + sx * run, yg, z1), (xa, top - .60, z1)], (0, -1, 0), WH)
            V = [(xa, top, z0), (xa, top, z1), (xa + sx * run, yg - .02, z1), (xa + sx * run, yg - .02, z0)]
            for i, j, k in ((0, 1, 2), (0, 2, 3), (0, 2, 1), (0, 3, 2)):
                o.col.append(np.array([V[i], V[j], V[k]], float))
            m = xa + sx * run * .55
            ym = o.g.y1(m, z)
            hh = top - (top - yg) * .55 - .5
            for q in range(4):
                o.s.box('flat', (m, (ym + hh) / 2, z), (.62, hh - ym + .3, .257), q * math.pi / 4, C=(.34, .41, .46, .7))
            o.post.append((m, ym, z, .31, hh - ym))


def fence(o, st):
    for a, b in ((-297, GATE[0] - 7.6), (-185.6, -137)):
        st.run('iron', [(a, edge(a, .9)), (b, edge(b, .9))], 3.0)
    rng = st.rng
    for a, b in ((-296, -221), (-184, -139)):                          # 围墙里面一排绿篱和树
        x = a
        while x < b:
            z = edge(x, 3.0)
            o.put('bush', x, o.g.y1(x, z), z, rng.uniform(0, 6), (1.5, .9, 1.2), (.9, 1.0, .8))
            x += 1.7
        for x in range(int(a) + 4, int(b), 9):
            z = edge(x, 4.6)
            if st.free(x, z, 1.0):
                st.tree('camphor', x, z, rng.uniform(.75, .95), False)
                st.take(x, z, 2.5)


def woods(o, st):
    """黄山路北侧东段：住宅前的林带、高楼前的树池"""
    rng = st.rng
    for x0, x1, rows, step in ((117, 176, (3.2, 8.5, 14), 6.5), (200, 250, (4, 11), 8), (302, 372, (3.2, 9, 15), 6.5)):
        for r in rows:
            x = x0 + rng.uniform(0, 3)
            while x < x1:
                z = edge(x, r + rng.uniform(-.8, .8))
                if st.free(x, z, 1.0):
                    st.tree('camphor' if rng.random() < .8 else 'meta', x, z, rng.uniform(.8, 1.1), False)
                    st.take(x, z, 2.4)
                x += step * rng.uniform(.85, 1.15)
        for i in range(int((x1 - x0) / 1.8)):
            x = x0 + i * 1.8
            o.put('bush', x, o.g.y1(x, edge(x, 1.4)), edge(x, 1.4), rng.uniform(0, 6), (1.4, .8, 1.1), (.9, 1.0, .8))


def build(o, st):
    woods(o, st)
    hotel(o)
    gate(o)
    fence(o, st)
    bridge(o, st)


EXT = {'gk': gk}
