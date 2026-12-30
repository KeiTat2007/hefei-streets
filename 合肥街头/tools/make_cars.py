# -*- coding: utf-8 -*-
"""自制车辆：截面放样出连续车身，门缝、车灯、格栅、窗框画在展开贴图上，玻璃和轮拱按贴图裁开。
用法: python -X utf8 tools/make_cars.py   输出 game/assets/cars/"""
import json, math, os, sys
import multiprocessing as mp
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
from scipy.interpolate import PchipInterpolator as PC

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_people import Glb
OUT = os.path.join(os.path.dirname(HERE), "game", "assets", "cars")
SS = 2                                       # 画图超采样
PM, PF = 350, 460                            # 侧面/顶面、前后脸 每米像素

# 车头朝 -Z。yc 中线高度，bt 肩线高度，wd 半宽比例；ws/hd 风挡下沿和上沿，rg 后窗上沿和下沿
CARS = {
    "sedan": dict(len=4.62, w=1.82, base=2.70, r=.33, low=.185, tan=.52,
        yc=[(-2.31, .775), (-2.27, .815), (-2.1, .855), (-1.7, .905), (-1.3, .945), (-1.0, .985), (-.62, 1.185), (-.28, 1.345), (.05, 1.425), (.42, 1.45), (.85, 1.428), (1.2, 1.35), (1.55, 1.19), (1.80, 1.088), (1.95, 1.072), (2.2, 1.06), (2.28, 1.045), (2.31, 1.0)],
        bt=[(-2.31, .745), (-2.2, .785), (-1.9, .825), (-1.4, .872), (-.9, .905), (0, .93), (1, .965), (1.7, .985), (2.15, .985), (2.31, .955)],
        wd=[(-2.31, .80), (-2.2, .865), (-1.9, .945), (-1.4, .985), (-.6, 1), (.8, 1), (1.5, .985), (1.95, .935), (2.2, .875), (2.31, .82)],
        ws=(-1.0, -.24), rg=(1.16, 1.74), glass=(-.80, 1.42), pillars=[(.13, .09)], quarter=1.05, doors=(-1.02, .13, 1.14), trunk=1.80, split=None, clad=False),
    "hatch": dict(len=4.12, w=1.78, base=2.58, r=.32, low=.19, tan=.48,
        yc=[(-2.06, .845), (-2.02, .885), (-1.85, .925), (-1.5, .965), (-1.05, 1.02), (-.68, 1.225), (-.36, 1.385), (0, 1.485), (.4, 1.52), (1.0, 1.50), (1.45, 1.44), (1.66, 1.36), (1.86, 1.12), (1.97, 1.04), (2.03, 1.0), (2.06, .95)],
        bt=[(-2.06, .815), (-1.95, .85), (-1.6, .885), (-1.1, .92), (-.3, .945), (.8, .985), (1.5, 1.02), (1.9, 1.0), (2.06, .92)],
        wd=[(-2.06, .80), (-1.95, .87), (-1.65, .95), (-1.2, .99), (-.5, 1), (.9, 1), (1.4, .985), (1.8, .94), (1.98, .89), (2.06, .84)],
        ws=(-1.02, -.30), rg=(1.50, 1.90), glass=(-.84, 1.56), pillars=[(.12, .09)], quarter=1.12, doors=(-.98, .12, 1.08), trunk=None, split=1.42, clad=False),
    "suv": dict(len=4.66, w=1.90, base=2.74, r=.37, low=.235, tan=.42,
        yc=[(-2.33, .945), (-2.29, .985), (-2.1, 1.035), (-1.6, 1.085), (-1.12, 1.135), (-.76, 1.36), (-.44, 1.55), (-.1, 1.665), (.35, 1.715), (1.0, 1.70), (1.55, 1.655), (1.86, 1.58), (2.06, 1.28), (2.18, 1.15), (2.28, 1.10), (2.33, 1.04)],
        bt=[(-2.33, .91), (-2.2, .94), (-1.8, .985), (-1.2, 1.025), (-.3, 1.05), (.8, 1.09), (1.6, 1.125), (2.1, 1.11), (2.33, 1.01)],
        wd=[(-2.33, .83), (-2.2, .885), (-1.9, .955), (-1.4, .99), (-.6, 1), (1.0, 1), (1.6, .985), (2.0, .95), (2.2, .905), (2.33, .86)],
        ws=(-1.08, -.38), rg=(1.68, 2.10), glass=(-.88, 1.78), pillars=[(.14, .10), (1.12, .09)], quarter=1.12, doors=(-1.02, .14, 1.10), trunk=None, split=1.60, clad=True),
    "van": dict(len=4.40, w=1.68, base=2.70, r=.30, low=.21, tan=.20,
        yc=[(-2.20, .935), (-2.16, .985), (-2.02, 1.03), (-1.78, 1.075), (-1.42, 1.40), (-1.10, 1.665), (-.86, 1.80), (-.4, 1.875), (.4, 1.90), (1.5, 1.88), (1.95, 1.83), (2.05, 1.70), (2.12, 1.40), (2.16, 1.20), (2.20, 1.06)],
        bt=[(-2.20, .895), (-2.1, .935), (-1.8, .985), (-1.2, 1.03), (0, 1.05), (1.4, 1.06), (2.0, 1.05), (2.12, 1.04), (2.20, 1.0)],
        wd=[(-2.20, .84), (-2.1, .90), (-1.9, .955), (-1.5, .985), (-1.0, 1), (1.4, 1), (1.9, .985), (2.1, .955), (2.20, .92)],
        ws=(-1.74, -1.02), rg=(1.99, 2.14), glass=(-1.50, 1.90), pillars=[(-.42, .10), (.72, .09)], quarter=None, doors=(-1.52, -.42, .72), trunk=None, split=1.90, clad=False),
}
SEATS = [(-.37, -.12), (.37, -.12), (-.37, .78), (.37, .78)]
sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))


def srgb(*c):
    c = np.array(c, float)
    return np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)


# ---------- 展开贴图 ----------
class Canvas:
    """一块平面：横轴 u∈[u0,u1]，纵轴 v∈[v0,v1]（米），v 向上"""

    def __init__(s, u0, u1, v0, v1, pm):
        s.u0, s.v1, s.pm = u0, v1, pm
        s.W, s.H = int(math.ceil((u1 - u0) * pm / 4)) * 4, int(math.ceil((v1 - v0) * pm / 4)) * 4
        s.k = pm * SS
        n = (s.H * SS, s.W * SS)
        s.U = u0 + (np.arange(n[1]) + .5)[None] / s.k * np.ones((n[0], 1))
        s.V = v1 - (np.arange(n[0]) + .5)[:, None] / s.k * np.ones((1, n[1]))
        s.col = np.ones(n + (3,), np.float32) * .018
        s.cov, s.glass, s.gloss, s.emi, s.h = [np.zeros(n, np.float32) for _ in range(5)]
        s.keep = np.ones(n, np.float32)

    def _img(s):
        im = Image.new("L", (s.U.shape[1], s.U.shape[0]), 0)
        return im, ImageDraw.Draw(im)

    def xy(s, p):
        return [((u - s.u0) * s.k, (s.v1 - v) * s.k) for u, v in p]

    def poly(s, p, r=0.0):
        im, d = s._img()
        d.polygon(s.xy(p), fill=255)
        return s.round(np.asarray(im, np.float32) / 255, r)

    def round(s, m, r):
        if r <= 0:
            return m
        b = np.asarray(Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r * s.k)), np.float32) / 255
        return np.clip((b - .5) * (r * s.k) * 1.6 + .5, 0, 1)

    def line(s, p, w):
        im, d = s._img()
        q = s.xy(p)
        d.line(q, fill=255, width=max(1, int(round(w * s.k))), joint="curve")
        return np.asarray(im, np.float32) / 255

    def disc(s, u, v, r, e=1.0):
        d = np.hypot(s.U - u, (s.V - v) / e)
        return np.clip((r - d) * s.k + .5, 0, 1).astype(np.float32)

    def fill(s, m, c, gloss=.35, emi=0.0, cov=1.0):
        m = m * cov
        s.col = s.col * (1 - m[..., None]) + np.array(c, np.float32) * m[..., None]
        s.cov = np.maximum(s.cov * (1 - m), 0) + m
        s.gloss = s.gloss * (1 - m) + gloss * m
        s.emi = s.emi * (1 - m) + emi * m

    def groove(s, m, d=1.0):
        s.h -= m * d

    def gap(s, p, w=.0085):
        m = s.line(p, w)
        s.fill(m, (.012, .012, .014), .1)
        s.groove(s.blur(s.line(p, w * 1.7), .003), .55)

    def blur(s, m, r):
        return np.asarray(Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(.5, r * s.k))), np.float32) / 255

    def out(s):
        dn = lambda a: a.reshape(s.H, SS, s.W, SS, -1).mean((1, 3))
        h = np.asarray(ndimage.gaussian_filter(s.h, 1.6))
        gy, gx = [np.clip(v * 2.6, -1.1, 1.1) for v in np.gradient(h)]
        n = np.dstack([-gx, gy, np.ones_like(gx)])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        n = dn(n)
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        # 覆盖色在边缘处要延伸，免得缩小后混进灰色
        A = np.dstack([dn(s.col), dn(s.cov)])
        M = np.dstack([dn(s.glass), dn(s.gloss), dn(s.emi), dn(s.keep)])
        return A, n * .5 + .5, M


class Shape:
    def __init__(s, name):
        d = CARS[name]
        s.d, s.name = d, name
        s.L, s.W = d["len"] / 2, d["w"] / 2
        f = lambda k: PC(*zip(*d[k]))
        s.yc, s.bt, s.wd = f("yc"), f("bt"), f("wd")
        s.wz = d["base"] / 2
        s.ra = d["r"] + (.062 if not d["clad"] else .07)

    def H(s, z):
        return np.maximum(s.yc(z) - s.bt(z), .012)

    def cab(s, z):
        return sm(s.H(z), .10, .30)

    def ye(s, z):                             # 车顶边梁高度
        return s.bt(z) + s.H(z) - .075

    def xe(s, z):
        return .93 * s.wd(z) * s.W - .018 - np.maximum(s.H(z) - .075, 0) * s.d["tan"]

    def low(s, z):
        d = s.d
        return d["low"] + .10 * sm(-z, s.L - .42, s.L) + .13 * sm(z, s.L - .55, s.L)

    def section(s, z):
        w, b, H, g, lo, yc = [float(v) for v in (s.wd(z) * s.W, s.bt(z), s.H(z), s.cab(z), s.low(z), s.yc(z))]
        xe, He = float(s.xe(z)), max(H - .075, .01)
        mid = min(.64 + (.10 if s.d["clad"] else 0), b - .16)
        side = [(.80 * w, lo - .01), (.925 * w, lo), (.958 * w, lo + .055), (.978 * w, lerp(lo, mid, .55)), (w, mid), (.990 * w, lerp(mid, b, .55)), (.968 * w, b - .030), (.93 * w, b)]
        cab = [((.93 * w + xe) / 2 + .010, b + He * .5), (xe, b + He), (xe - .085, b + H - .020), (xe * .52, yc - .004), (0, yc)]
        hood = [(.865 * w, b + .36 * H), (.77 * w, b + .62 * H), (.63 * w, b + .80 * H), (.33 * w, b + .955 * H), (0, yc)]
        top = [(lerp(h[0], c[0], g), lerp(h[1], c[1], g)) for h, c in zip(hood, cab)]
        P = np.array(side + top)
        t = np.arange(len(P), dtype=float)
        tt = np.concatenate([np.linspace(i, i + 1, n, endpoint=False) for i, n in enumerate(SEG)] + [[len(P) - 1.0]])
        q = np.column_stack([PC(t, P[:, 0])(tt), PC(t, P[:, 1])(tt)])
        # 轮眉微微鼓出
        for c in (-s.wz, s.wz):
            dd = np.hypot(z - c, q[:, 1] - s.d["r"])
            q[:, 0] += .016 * np.exp(-((dd - s.ra - .03) / .055) ** 2) * (q[:, 1] < b - .05)
        return q


lerp = lambda a, b, t: a + (b - a) * t
SEG = [1, 1, 2, 3, 3, 2, 2, 3, 4, 2, 3, 3]
J6, J8 = sum(SEG[:7]), sum(SEG[:9])          # 肩线、车顶边梁所在的列


def art(sh):
    """画四块展开图"""
    d, L, W, wz, R = sh.d, sh.L, sh.W, sh.wz, sh.d["r"]
    clad = d["clad"]
    BLACK, PLA, CHR = (.012, .012, .014), (.030, .031, .033), (.62, .63, .65)
    # ---- 侧面 ----
    S = Canvas(-L, L, .12, max(1.60, sh.yc(.4) + .02), PM)
    z, y = S.U, S.V
    zz = z[0]
    bt, ye = sh.bt(zz)[None], sh.ye(zz)[None]
    g0, g1 = d["glass"]
    gl = ((y > bt + .028) & (y < ye - .030) & (z > g0) & (z < g1)).astype(np.float32)
    # 前后角要跟着风挡和尾窗的斜度收
    gl = S.round(gl, .018)
    trim = S.round(((y > bt + .012) & (y < ye - .014) & (z > g0 - .05) & (z < g1 + .05)).astype(np.float32), .02)
    S.fill(trim, BLACK, .75)
    S.glass = gl.copy()
    for c, w_ in d["pillars"]:
        S.glass *= 1 - np.clip((w_ / 2 - abs(z - c - (y - bt) * .06)) * S.k + .5, 0, 1)
    if d["quarter"] and not clad:
        S.glass *= 1 - np.clip((.022 - abs(z - d["quarter"] - (y - bt) * .10)) * S.k + .5, 0, 1)
    # 窗下亮条
    st = ((y > bt + .006) & (y < bt + .020) & (z > g0 - .02) & (z < g1 + .02)).astype(np.float32)
    S.fill(st, CHR, 1.0)
    S.h += S.blur(S.glass, .004) * -1.2
    # 车门缝
    f0, f1, f2 = d["doors"]
    lo = d["low"] + (.13 if not clad else .17)
    T = lambda v: float(sh.bt(v)) + .012
    S.gap([(f0 + .05, T(f0)), (f0 + .012, .80), (f0 - .01, .62), (f0 + .03, .42), (f0 + .10, lo + .02), (f0 + .16, lo)] + [(f1 - .06, lo), (f1 - .012, lo + .03), (f1 + .004, .60), (f1 + .012, T(f1))])
    if sh.name == "van":
        S.gap([(f1 + .012, T(f1)), (f1 + .004, lo + .03), (f1 + .05, lo), (f2 - .05, lo), (f2, lo + .04), (f2 + .01, T(f2))])
        m = S.line([(f2 + .02, .93), (L - .22, .95)], .022)
        S.fill(m, BLACK, .1)
        S.groove(S.blur(m, .003), 1.0)
    else:
        arc = [(wz + math.cos(a) * (sh.ra + .055), R + math.sin(a) * (sh.ra + .055)) for a in np.radians(np.linspace(176, 118, 9))]
        S.gap([(f1 + .03, lo), (arc[0][0] - .02, lo)] + [q for q in arc if q[1] > lo] + [(f2 + .07, T(f2) - .06), (f2 + .075, T(f2))])
    # 肩线和下侧的折痕（只改法线）
    ch = sh.bt(zz)[None] - (.105 if not clad else .13) + .012 * zz[None]
    e = sm(z, -L + .35, -L + .9) * (1 - sm(z, L - .8, L - .3))
    S.h += (1 / (1 + np.exp(-(y - ch) / .0045)) - .5) * 9.0 * e * np.exp(-np.maximum(y - ch, 0) / .05) * np.exp(-np.maximum(ch - y, 0) / .05)
    cl = lo + .085 + .10 * (zz[None] - f0) / (f2 - f0)
    e = sm(z, f0, f0 + .4) * (1 - sm(z, f2 - .3, f2 + .1))
    S.h += (1 / (1 + np.exp(-(cl - y) / .005)) - .5) * 7.0 * e * np.exp(-abs(y - cl) / .045)
    # 黑色下包围
    if clad:
        m = (y < lo - .012).astype(np.float32)
        for c in (-wz, wz):
            m = np.maximum(m, (np.hypot(z - c, y - R) < sh.ra + .062).astype(np.float32) * (y < R + .55))
        S.fill(S.round(m, .006), PLA, .15)
        S.groove(S.line([(f0 + .1, lo - .012), (f2 - .1, lo - .012)], .006), .8)
    else:
        S.fill((y < d["low"] + .035).astype(np.float32), PLA, .15)
    # 把手凹槽、油箱盖
    for hz in (f1 - .20, (f2 if sh.name != "van" else f1 + .30) - .16 + (.12 if sh.name != "van" else 0)):
        hy = float(sh.bt(hz)) - .075
        m = S.round(S.poly([(hz - .10, hy - .022), (hz + .09, hy - .022), (hz + .09, hy + .024), (hz - .10, hy + .024)]), .012)
        S.groove(S.blur(m, .006), 2.2)
        S.fill(m, (.02, .02, .022), .3, cov=.35)
    fx, fy = wz + .20 if sh.name != "van" else 1.05, float(sh.bt(wz)) - .16
    q = [(fx - .07, fy - .07), (fx + .07, fy - .07), (fx + .07, fy + .07), (fx - .07, fy + .07), (fx - .07, fy - .07)]
    S.gap(q, .004)
    # 轮拱挖空
    for c in (-wz, wz):
        dd = np.hypot(z - c, y - R)
        S.keep *= np.clip((dd - sh.ra) * S.k + .5, 0, 1)
        S.h += S.blur(np.clip((.028 - abs(dd - sh.ra - .014)) * S.k, 0, 1), .004) * 1.6 * (y > d["low"])
    # ---- 顶面：横轴 z，纵轴 x ----
    X = Canvas(-L, L, 0, W + .02, PM)
    z, x = X.U, X.V
    zz = z[0]
    xe = sh.xe(zz)[None]
    w0, w1 = d["ws"]
    bow = lambda k: k * (1 - (x / W) ** 2)
    ws = X.round(((z > w0 + .035 + .10 * (x / W) ** 2 - .05) & (z < w1 - .02 + .07 * (x / W) ** 2 - .03) & (x < xe - .050)).astype(np.float32), .02)
    b = X.round(((z > w0 - .01 + .10 * (x / W) ** 2 - .05) & (z < w1 + .035 + .07 * (x / W) ** 2 - .03) & (x < xe - .018)).astype(np.float32), .02)
    X.fill(b, BLACK, .6)
    X.glass = ws.copy()
    # 引擎盖缝、通风格栅、雨刮
    hx = .775 * W
    X.gap([(w0 - .055, 0), (w0 - .035, .5 * W), (w0 + .0, hx - .03), (w0 - .05, hx), (-L + .55, hx - .02), (-L + .20, hx - .10), (-L + .085, hx * .62), (-L + .07, 0)])
    X.fill(((z > w0 - .045 + .10 * (x / W) ** 2 - .05) & (z < w0 + .015 + .10 * (x / W) ** 2 - .05) & (x < .78 * W)).astype(np.float32), PLA, .1)
    for hx_ in (.40, .60):
        c = hx_ * W
        e = sm(z, -L + .1, -L + .5) * (1 - sm(z, w0 - .35, w0 - .08))
        X.h += np.exp(-((x - c - (z + L) * .02) / .040) ** 2) * 3.2 * e * (1 if hx_ < .5 else .5)
    # 车顶压条
    for s_ in (.0,):
        m = X.line([(w1 + .06, .66 * float(sh.xe(.4))), ((d["split"] or d["rg"][0]) - .05, .66 * float(sh.xe(.4)))], .012)
        X.fill(m, BLACK, .1)
        X.groove(X.blur(m, .003), 1.0)
    if d["split"] is None:
        r0, r1 = d["rg"]
        rg = X.round(((z > r0 + .035 - .05 * (x / W) ** 2) & (z < r1 - .02 - .10 * (x / W) ** 2) & (x < xe - .055)).astype(np.float32), .025)
        b = X.round(((z > r0 - .015 - .05 * (x / W) ** 2) & (z < r1 + .02 - .10 * (x / W) ** 2) & (x < xe - .022)).astype(np.float32), .02)
        X.fill(b, BLACK, .6)
        X.glass = np.maximum(X.glass, rg)
        X.gap([(d["trunk"], 0), (d["trunk"] - .015, .60 * W), (d["trunk"] + .03, .70 * W), (L - .02, .70 * W)])
    X.h += X.blur(X.glass, .004) * -1.2
    # ---- 前脸：横轴 a 为从中线沿车身外皮的距离 ----
    wf = float(sh.wd(-L)) * W
    top = float(sh.yc(-L)) + .06
    F = Canvas(0, wf + .42, .12, top + .16, PF)
    face(F, sh, wf, BLACK, PLA, CHR)
    # ---- 车尾 ----
    wr = float(sh.wd(L)) * W
    B = Canvas(0, wr + .42, .12, (float(sh.yc(d["split"])) if d["split"] else float(sh.yc(L)) + .1) + .08, PF)
    tail(B, sh, wr, BLACK, PLA, CHR)
    return S, X, F, B


def lamp(C, m, s=1.0):
    """灯腔：黑底、透明罩的亮边"""
    C.fill(m, (.02, .021, .024), .95)
    C.h += C.blur(m, .004) * 1.6
    e = np.clip(m - C.round(np.clip(C.blur(m, .006) * 2 - 1.05, 0, 1), 0), 0, 1)
    C.fill(e, (.10, .10, .11), .9, cov=.7)


def face(C, sh, wf, BLACK, PLA, CHR):
    n = sh.name
    a, y = C.U, C.V
    P = C.poly
    R = C.round
    mesh = ((np.abs(np.mod(a / .026 + y / .017, 1) - .5) < .33) & (np.abs(np.mod(a / .026 - y / .017, 1) - .5) < .33)).astype(np.float32)
    bars = (np.abs(np.mod(y / .030, 1) - .5) < .30).astype(np.float32)

    def grille(p, r, pat, frame=CHR, fw=.012):
        o = R(P(p), r)
        C.fill(o, frame, 1.0 if frame is CHR else .3)
        i = np.clip(C.blur(o, .003) * 2 - 1, 0, 1)
        i = R(np.clip((C.blur(o, fw) - .72) * 9, 0, 1), 0)
        C.fill(i, (.045, .046, .05), .3)
        C.fill(i * pat, (.004, .004, .005), .05)
        C.h += C.blur(o, .004) * 1.5 - C.blur(i, .004) * 3.0 - i * pat * .8

    def proj(u, v, r):
        C.fill(C.disc(u, v, r), (.30, .31, .33), 1.0)
        C.fill(C.disc(u, v, r * .80), (.05, .05, .06), .9)
        C.fill(C.disc(u, v, r * .62), (.75, .78, .82), .9, .55)
        C.fill(C.disc(u - r * .2, v + r * .2, r * .2), (1, 1, 1), .9, .8)
        C.h += C.blur(C.disc(u, v, r), .003) * 1.5

    if n == "sedan":
        grille([(0, .705), (.30, .700), (.345, .672), (.27, .520), (0, .505)], .018, bars)
        l = R(P([(.385, .672), (.46, .722), (.72, .762), (1.0, .795), (1.03, .772), (.95, .715), (.74, .672), (.46, .640)]), .010)
        lamp(C, l)
        proj(.60, .690, .030), proj(.71, .708, .030)
        C.fill(C.line([(.42, .668), (.47, .655), (.74, .686), (.955, .728)], .012) * l, (.95, .97, 1.0), .9, 1.0)
        grille([(0, .385), (.47, .385), (.50, .345), (.40, .250), (0, .245)], .015, mesh, PLA)
        v = R(P([(.60, .47), (.73, .52), (.80, .50), (.74, .36), (.62, .33)]), .012)
        C.fill(v, PLA, .2)
        C.groove(C.blur(v, .008), 3)
        C.fill(C.line([(.605, .345), (.755, .375)], .010), CHR, 1)
        C.gap([(wf + .20, .70), (wf + .19, .50), (wf + .24, .42)], .005)
    elif n == "hatch":
        grille([(0, .735), (.40, .728), (.38, .690), (0, .690)], .010, bars, PLA)
        C.fill(C.line([(0, .712), (.41, .712)], .012), CHR, 1)
        l = R(P([(.42, .748), (.60, .800), (.86, .845), (1.02, .855), (.98, .77), (.80, .700), (.50, .680)]), .016)
        lamp(C, l)
        proj(.62, .738, .036), proj(.77, .765, .036)
        C.fill(C.line([(.46, .700), (.52, .692), (.80, .714), (.955, .772)], .012) * l, (.95, .97, 1.0), .9, 1.0)
        grille([(0, .505), (.44, .50), (.54, .42), (.46, .27), (0, .265)], .025, mesh, PLA)
        v = C.disc(.70, .42, .060)
        C.fill(v, PLA, .2)
        C.groove(C.blur(v, .008), 2)
        proj(.70, .42, .036)
        C.gap([(wf + .19, .76), (wf + .18, .55), (wf + .23, .44)], .005)
    elif n == "suv":
        grille([(0, .885), (.36, .878), (.40, .84), (.30, .590), (0, .575)], .022, mesh)
        l = R(P([(.42, .858), (.60, .895), (.86, .925), (1.02, .935), (1.0, .885), (.82, .845), (.47, .815)]), .010)
        lamp(C, l)
        proj(.62, .862, .026), proj(.72, .872, .026)
        C.fill(C.line([(.44, .828), (.48, .826), (.82, .855), (.985, .892)], .011) * l, (.95, .97, 1.0), .9, 1.0)
        C.fill((y < .50 - .05 * sm(a, .3, .6) + .0 * a).astype(np.float32), PLA, .15)
        C.groove(C.line([(0, .50), (.3, .50), (.6, .45), (1.3, .45)], .008), 1)
        v = R(P([(.58, .70), (.76, .74), (.80, .60), (.74, .50), (.60, .52)]), .015)
        C.fill(v, BLACK, .3)
        C.groove(C.blur(v, .008), 2)
        proj(.68, .62, .040)
        C.fill(R(P([(0, .33), (.50, .33), (.44, .27), (0, .27)]), .01), (.42, .43, .45), .7)
        C.gap([(wf + .20, .84), (wf + .19, .60), (wf + .24, .48)], .005)
    else:
        grille([(0, .80), (.34, .795), (.33, .745), (0, .745)], .010, bars, PLA)
        l = R(P([(.40, .830), (.52, .865), (.78, .905), (.96, .935), (.99, .87), (.88, .77), (.70, .725), (.44, .730)]), .025)
        lamp(C, l)
        C.fill(np.clip(C.blur(l, .02) * 2.4 - 1.5, 0, 1), (.42, .43, .45), 1.0)
        proj(.585, .795, .046), proj(.735, .815, .040)
        C.fill(C.disc(.87, .845, .030), (.85, .38, .05), .9)
        C.fill((y < .30).astype(np.float32), PLA, .15)
        grille([(0, .50), (.42, .495), (.46, .43), (.40, .355), (0, .35)], .018, bars, PLA)
        v = C.disc(.62, .43, .048)
        C.fill(v, PLA, .2)
        proj(.62, .43, .030)
        C.groove(C.line([(0, .585), (1.3, .60)], .006), 1)
        C.gap([(wf + .17, .84), (wf + .16, .62), (wf + .20, .50)], .005)
    # 厂标：自拟的圆形图案，不用真实商标
    ly = {"sedan": .608, "hatch": .800, "suv": .735, "van": .865}[n]
    C.fill(C.disc(0, ly, .046, .82), CHR, 1.0)
    C.fill(C.disc(0, ly, .037, .80), (.05, .05, .055), .8)
    C.fill(C.disc(0, ly, .037, .80) * (np.abs(a - .018 - (ly - y) * .25) < .006), CHR, 1.0)
    C.fill(C.disc(0, ly, .037, .80) * (np.abs(y - ly) < .006), CHR, 1.0)
    C.h += C.blur(C.disc(0, ly, .046, .82), .003) * 2
    # 牌照底座
    py = PLATE[n][0]
    C.fill(R(P([(0, py + .078), (.245, py + .078), (.245, py - .078), (0, py - .078)]), .008), PLA, .2)


PLATE = {"sedan": (.44, .70), "hatch": (.40, .62), "suv": (.47, .78), "van": (.42, .66)}      # 前后牌照高度


def tail(C, sh, wr, BLACK, PLA, CHR):
    n = sh.name
    a, y = C.U, C.V
    P, R = C.poly, C.round
    RED = (.42, .008, .010)

    def red(m, bars=True):
        lamp(C, m)
        i = np.clip(C.blur(m, .010) * 2.6 - 1.45, 0, 1)
        C.fill(i, RED, .95, .35)
        if bars:
            k = i * (np.abs(np.mod((y * 1.0 + a * .12) / .034, 1) - .5) < .16)
            C.fill(k, (.80, .03, .03), .95, 1.0)

    d = sh.d
    if n == "sedan":
        m = R(P([(.0, .872), (.42, .876), (.50, .915), (.80, .945), (1.04, .955), (1.02, .885), (.80, .815), (.50, .800), (.42, .845), (0, .845)]), .010)
        red(m)
        C.fill(C.disc(.60, .838, .020, .8), (.75, .76, .78), .9)
        C.gap([(.62, 1.02), (.625, .80), (.59, .62), (.50, .555), (0, .55)])
        C.fill((y < .355).astype(np.float32) * (a < .80), PLA, .15)
        for u in (.50,):
            m = R(P([(u - .075, .325), (u + .075, .330), (u + .06, .275), (u - .06, .275)]), .012)
            C.fill(m, CHR, 1)
            C.fill(np.clip(C.blur(m, .008) * 3 - 2, 0, 1), (.005, .005, .005), .1)
        C.gap([(wr + .22, .80), (wr + .20, .56), (wr + .26, .44)], .005)
    else:
        sp, rg = d["split"], d["rg"]
        yt = float(sh.yc(sp))
        xt = float(sh.xe(sp + .1))
        g0, g1 = float(sh.yc(rg[0])) - .035, float(sh.yc(rg[1])) + .03
        e = 0 if n != "van" else .0
        xa, xb = float(sh.xe(rg[0])) - .06, float(sh.xe(rg[1])) - .075 + (.02 if n != "van" else .02)
        gl = R(P([(0, g0), (xa, g0 - .02), (xb, g1 + .03), (0, g1)]), .025)
        bz = R(P([(0, g0 + .035), (xa + .028, g0 + .012), (xb + .030, g1 - .005), (0, g1 - .035)]), .025)
        C.fill(bz, BLACK, .7)
        C.glass = gl
        C.groove(C.blur(gl, .004), 1.2)
        # 雨刮
        C.fill(C.line([(0, g1 + .02), (.34, g1 + .055)], .013), (.01, .01, .01), .1)
        if n == "hatch":
            red(R(P([(.50, .955), (.66, 1.0), (.96, 1.04), (1.02, 1.03), (1.0, .90), (.82, .80), (.58, .80)]), .020))
            C.gap([(xb + .06, g1 + .02), (.62, .90), (.60, .66), (.50, .56), (0, .555)])
            C.fill(C.line([(0, .80), (.30, .80)], .020), CHR, 1)
        elif n == "suv":
            red(R(P([(0, 1.005), (.44, 1.008), (.60, 1.045), (.96, 1.085), (1.03, 1.08), (1.0, .985), (.80, .945), (.44, .965), (0, .975)]), .012))
            C.gap([(xb + .07, g1 + .02), (.70, .93), (.69, .72), (.60, .62), (0, .615)])
            C.fill((y < .52).astype(np.float32), PLA, .15)
            C.fill(R(P([(0, .38), (.48, .38), (.42, .30), (0, .30)]), .01), (.42, .43, .45), .7)
        else:
            m = R(P([(.66, 1.02), (.80, 1.02), (.86, .98), (.86, .62), (.80, .60), (.68, .62)]), .020)
            red(m)
            C.fill(m * (abs(y - .86) < .055), (.62, .25, .03), .95, .1)
            C.fill(m * (abs(y - .70) < .035), (.62, .63, .65), .95)
            C.gap([(.64, g0 + .05), (.635, .58), (.60, .53), (0, .525)])
            C.fill(R(P([(0, .84), (.27, .84), (.27, .80), (0, .80)]), .008), CHR, 1)
        # 后唇反光片
        C.fill(R(P([(.52, .47), (.70, .475), (.70, .445), (.52, .44)]), .004), RED, .9, .15)
        C.gap([(wr + .20, .80), (wr + .18, .56), (wr + .24, .46)], .005)
    py = PLATE[n][1]
    m = R(P([(0, py + .095), (.275, py + .095), (.255, py - .085), (0, py - .085)]), .012)
    C.groove(C.blur(m, .008), 2.5)
    C.fill(m, (.02, .02, .022), .4, cov=.55)
    ly = {"sedan": .955, "hatch": .885, "suv": .90, "van": .92}[n]
    C.fill(C.disc(0, ly, .040, .82), CHR, 1.0)
    C.fill(C.disc(0, ly, .031, .80) * (1 - (np.abs(y - ly) < .006)) * (1 - (np.abs(a - .016 - (ly - y) * .25) < .005)), (.05, .05, .055), .8)


# ---------- 网格 ----------
class Mesh:
    def __init__(s):
        s.P, s.N, s.U, s.C, s.V, s.F, s.n = [], [], [], [], [], [], 0

    def add(s, P, F, N=None, U=None, C=(1, 1, 1), rm=(.5, 0)):
        P = np.asarray(P, float)
        F = np.asarray(F, np.int64)
        if N is not None:
            # 三角形朝向跟法线对齐
            N = np.asarray(N, float)
            fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
            bad = (fn * N[F].sum(1)).sum(1) < 0
            F = np.where(bad[:, None], F[:, ::-1], F)
        s.P.append(P)
        s.N.append(np.asarray(N, float) if N is not None else normals(P, F))
        s.U.append(np.asarray(U, float) if U is not None else np.zeros((len(P), 2)))
        s.C.append(np.repeat(np.array([[*C, 1.0]]), len(P), 0))
        s.V.append(np.repeat(np.array([rm], float), len(P), 0))
        s.F.append(F + s.n)
        s.n += len(P)

    def cat(s):
        return [np.concatenate(x) for x in (s.P, s.N, s.U, s.C, s.V, s.F)]


def normals(P, F, weld=True):
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    if weld:
        _, inv = np.unique(np.round(P * 5e3).astype(np.int64), axis=0, return_inverse=True)
        inv = inv.reshape(-1)
    else:
        inv = np.arange(len(P))
    N = np.zeros((inv.max() + 1, 3))
    for k in range(3):
        np.add.at(N, inv[F[:, k]], fn)
    N = N[inv]
    return N / np.maximum(1e-12, np.linalg.norm(N, axis=1, keepdims=True))


def grid(n, m, flip=False):
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")
    a = (i * m + j).ravel()
    q = np.stack([a, a + 1, a + m, a + 1, a + m + 1, a + m], 1).reshape(-1, 3)
    return q[:, ::-1] if flip else q


def rbx(c, s, r, n=3, R=None, taper=(1, 1)):
    """圆角盒：超椭球式的光滑块，做座椅、后视镜、把手"""
    k = 2 * n + 2
    th = np.concatenate([np.linspace(-1, -1 + 1e-6, 1), np.linspace(-1, 1, 2 * n), [1]])
    P, F = [], []
    s = np.asarray(s, float) / 2
    r = min(r, *s)
    u = np.concatenate([[-1.0], -1 + np.linspace(0, 1, n + 1)[1:] * 0, []])
    m = n + 1
    ang = np.linspace(0, np.pi / 2, m)
    # 单位球面立方体映射
    t = np.linspace(-1, 1, 2 * m)
    out, tri, o = [], [], 0
    for ax in range(3):
        for sg in (-1, 1):
            a, b = np.meshgrid(t, t, indexing="ij")
            q = np.zeros((a.size, 3))
            q[:, ax] = sg
            q[:, (ax + 1) % 3], q[:, (ax + 2) % 3] = np.tan(a.ravel() * np.pi / 4), np.tan(b.ravel() * np.pi / 4)
            nn = q / np.linalg.norm(q, axis=1, keepdims=True)
            core = np.sign(np.round(np.stack([q[:, 0], q[:, 1], q[:, 2]], 1), 9)) * (s - r)
            out.append((core + nn * r, nn))
            tri.append(grid(2 * m, 2 * m, sg < 0) + o)
            o += a.size
    P = np.concatenate([x for x, _ in out])
    N = np.concatenate([x for _, x in out])
    f = (P[:, 1] / s[1] + 1) / 2
    P[:, 0] *= lerp(1, taper[0], f)
    P[:, 2] *= lerp(1, taper[1], f)
    if R is not None:
        P, N = P @ R.T, N @ R.T
    return P + np.asarray(c), np.concatenate(tri), N


def rx(a):
    return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


def lathe(prof, n, C, rm, m, x0=1.0):
    """绕 X 轴旋转：prof=[(x,r)]"""
    a = np.linspace(0, 2 * np.pi, n + 1)
    p = np.array(prof, float)
    P = np.stack([np.repeat(p[:, 0:1], n + 1, 1), p[:, 1:2] * np.cos(a)[None], p[:, 1:2] * np.sin(a)[None]], -1).reshape(-1, 3)
    # 轮廓从内侧画到外侧时面朝外；轮辋内筒方向相反
    F = grid(len(p), n + 1)
    m.add(P, F, normals(P, F), C=C, rm=rm)


def build(name):
    sh = Shape(name)
    d, L, W = sh.d, sh.L, sh.W
    S, X, F, B = art(sh)
    # 拼图集
    aw = S.W
    rows = [(S, 0, 0), (X, 0, S.H), (F, 0, S.H + X.H), (B, F.W, S.H + X.H)]
    ah = S.H + X.H + max(F.H, B.H)
    aw = max(aw, F.W + B.W)
    aw, ah = -(-aw // 4) * 4, -(-ah // 4) * 4
    A, Nn, M = np.zeros((ah, aw, 4)), np.zeros((ah, aw, 3)) + [.5, .5, 1], np.zeros((ah, aw, 4)) + [0, 0, 0, 1]
    A[..., :3] = .018
    for c, x, y in rows:
        a, n, m = c.out()
        A[y:y + c.H, x:x + c.W], Nn[y:y + c.H, x:x + c.W], M[y:y + c.H, x:x + c.W] = a, n, m
    enc = np.where(A[..., :3] > .0031308, 1.055 * np.maximum(A[..., :3], 1e-6) ** (1 / 2.4) - .055, A[..., :3] * 12.92)
    A[..., :3] = enc
    for a, s in ((A, "a"), (Nn, "n"), (M, "m")):
        q = os.path.join(OUT, f"{name}_{s}.png")
        Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(q)
        if not os.path.exists(q + ".import"):
            open(q + ".import", "w", newline="\n").write(IMP % (f"{name}_{s}.png", 1 if s == "n" else 2))

    def uv(c, ox, oy, u, v):
        return np.column_stack([(ox + (u - c.u0) * c.pm) / aw, (oy + (c.v1 - v) * c.pm) / ah])
    # 车身网格
    zs = np.unique(np.round(np.concatenate([np.linspace(-L, L, 62), -L + np.array([.02, .05, .09, .14]), L - np.array([.02, .05, .09, .14])]), 4))
    sec = np.array([sh.section(z) for z in zs])           # n, m, 2
    m_ = sec.shape[1]
    wf, wr = float(sh.wd(-L)) * W, float(sh.wd(L)) * W
    fb, rb = .22 if name != "van" else .16, .17 if name != "van" else .09

    def warp(P):
        z, x, y = P[:, 2].copy(), abs(P[:, 0]), P[:, 1]
        kf, kr = sm(-z, L - .75, L), sm(z, L - .75, L)
        P[:, 2] = z + kf * (fb * (x / W) ** 2.3 - .035 * np.exp(-((y - .46) / .16) ** 2)) - kr * (rb * (x / W) ** 2.3 - .035 * np.exp(-((y - .50) / .16) ** 2))
        return P
    shell, glass = Mesh(), Mesh()
    parts = []
    for sx in (-1.0, 1.0):
        P = np.stack([sec[..., 0] * sx, sec[..., 1], np.repeat(zs[:, None], m_, 1)], -1)
        Z, Y, Xa = P[..., 2], P[..., 1], sec[..., 0]
        # 分区域铺
        zi = np.arange(len(zs))
        ff, rr = -L + .30, L - .30
        cut_f, cut_r = int(np.searchsorted(zs, ff)), int(np.searchsorted(zs, rr))
        reg = [(cut_f, cut_r, 0, J6, "S"), (0, cut_f, 0, J6, "F"), (cut_r, len(zs) - 1, 0, J6, "B"), (0, len(zs) - 1, J6, J8, "S")]
        sp = int(np.searchsorted(zs, d["split"])) if d["split"] else len(zs) - 1
        reg.append((0, sp, J8, m_ - 1, "T"))
        if d["split"]:
            reg.append((sp, len(zs) - 1, J8, m_ - 1, "R"))
        for a, b, c, e, r in reg:
            q = P[a:b + 1, c:e + 1].reshape(-1, 3)
            z, y, x = q[:, 2], q[:, 1], abs(q[:, 0])
            if r == "S":
                t = uv(S, 0, 0, z, y)
            elif r == "T":
                t = uv(X, 0, S.H, z, x)
            elif r == "F":
                t = uv(F, 0, S.H + X.H, wf + (z + L), y)
            elif r == "B":
                t = uv(B, F.W, S.H + X.H, wr + (L - z), y)
            else:
                t = uv(B, F.W, S.H + X.H, x, y)
            parts.append((q.copy(), grid(b - a + 1, e - c + 1, sx > 0), t))
        # 前后端面
        for end, C, ox, w_ in ((0, F, 0, wf), (-1, B, F.W, wr)):
            o = sec[end]
            col = o[J6:, 0] / o[J6, 0]
            ty = o[J6:, 1]
            y0 = o[0, 1]
            yy = (o[:J6 + 1, 1] - y0) / (o[J6, 1] - y0)
            q = np.array([[sx * o[j, 0] * c, y0 + (ty[i] - y0) * yy[j], zs[end]] for j in range(J6 + 1) for i, c in enumerate(col)])
            # 两端截面收进来一点，边角才圆
            parts.append((q, grid(J6 + 1, len(col), (sx > 0) == (end == 0)), uv(C, ox, S.H + X.H, abs(q[:, 0]), q[:, 1])))
    allP = np.concatenate([p for p, _, _ in parts])
    off = np.cumsum([0] + [len(p) for p, _, _ in parts])
    allF = np.concatenate([f + o for (_, f, _), o in zip(parts, off)])
    allU = np.concatenate([u for _, _, u in parts])
    allP = warp(allP)
    allN = normals(allP, allF)
    # 朝向统一：外法线应当背离车中心
    cen = np.array([0, .6, 0])
    if ((allP - cen) * allN).sum(1).mean() < 0:
        allF, allN = allF[:, ::-1], -allN
    # 玻璃：三角形里有玻璃的
    gm = M[..., 0]
    ks = []
    for w0 in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (.33, .33, .34), (.5, .5, 0), (0, .5, .5), (.5, 0, .5), (.6, .2, .2), (.2, .6, .2), (.2, .2, .6)):
        t = sum(allU[allF[:, k]] * w0[k] for k in range(3))
        ks.append(gm[np.clip((t[:, 1] * ah).astype(int), 0, ah - 1), np.clip((t[:, 0] * aw).astype(int), 0, aw - 1)])
    ks = np.array(ks)
    has, full = ks.max(0) > .3, ks.min(0) > .7
    for me, k in ((shell, ~full), (glass, has)):
        f = allF[k]
        u_, inv = np.unique(f, return_inverse=True)
        me.add(allP[u_], inv.reshape(-1, 3), allN[u_], allU[u_])
    trim = Mesh()
    PAINT.clear()
    details(trim, sh, warp)
    # 后视镜、把手这些同车身色的小件并进车身，贴图坐标指到车门中部的纯漆面
    fu = uv(S, 0, 0, np.array([(d["doors"][0] + d["doors"][1]) / 2]), np.array([.66 + (.12 if d["clad"] else 0)]))
    for _, P, F_, N in PAINT:
        shell.add(P, F_, N, np.repeat(fu, len(P), 0))
    g = Glb()
    # car：开的车（轮子单独转）；parked：停着的车，轮子并进来
    tri = {"car": put(g, "car", [("shell", shell), ("trim", trim), ("glass", glass)])}
    st, r = WHEELS[name]
    w = wheel_mesh(r, st)
    P, N, U, C, V, F = w.cat()
    for sx in (-1, 1):
        for z in (-d["base"] / 2, d["base"] / 2):
            k = np.array([sx, 1, 1.0])
            trim.P.append(P * k + [sx * (W - .135), r, z])
            trim.N.append(N * k)
            trim.U.append(U), trim.C.append(C), trim.V.append(V)
            trim.F.append((F if sx > 0 else F[:, ::-1]) + trim.n)
            trim.n += len(P)
    tri["parked"] = put(g, "parked", [("shell", shell), ("trim", trim), ("glass", glass)])
    g.j["scenes"][0]["nodes"] = list(range(len(g.j["nodes"])))
    g.j.pop("skins")
    g.save(os.path.join(OUT, name + ".glb"))
    return name, (aw, ah), tri


WHEELS = {"sedan": ("y", .33), "hatch": ("five", .32), "suv": ("y", .37), "van": ("steel", .30)}


def put(g, name, surfs):
    ps = [prim(g, nm, me) for nm, me in surfs]
    g.j["meshes"].append(dict(name=name, primitives=ps))
    g.j["nodes"].append(dict(name=name, mesh=len(g.j["meshes"]) - 1))
    return sum(len(x) for _, me in surfs for x in me.F)


def prim(g, nm, me):
    P, N, U, C, V, F = me.cat()
    g.j["materials"].append(dict(name=nm))
    at = dict(POSITION=g.acc(P.astype(np.float32), "VEC3", 5126, 34962, True), NORMAL=g.acc(N.astype(np.float32), "VEC3", 5126, 34962), TEXCOORD_0=g.acc(U.astype(np.float32), "VEC2", 5126, 34962))
    if nm in ("trim", "wheel"):
        at["TEXCOORD_1"] = g.acc(V.astype(np.float32), "VEC2", 5126, 34962)
        at["COLOR_0"] = g.acc(C.astype(np.float32), "VEC4", 5126, 34962)
    return dict(attributes=at, indices=g.acc(F.astype(np.uint32).reshape(-1), "SCALAR", 5125, 34963), material=len(g.j["materials"]) - 1)


def details(m, sh, warp):
    d, L, W, wz, R = sh.d, sh.L, sh.W, sh.wz, sh.d["r"]
    blk, dark = srgb(.10, .10, .105), srgb(.05, .05, .05)
    seat, seat2 = srgb(.27, .26, .26), srgb(.20, .20, .205)
    belt = {"sedan": .93, "hatch": .95, "suv": 1.08, "van": 1.06}[sh.name]
    sy = belt - .93
    for sx in (-1, 1):
        # 轮拱内衬
        for c in (-wz, wz):
            a = np.radians(np.linspace(-14, 194, 19))
            r = sh.ra + .004
            zz, yy = c - np.cos(a) * r, R + np.sin(a) * r
            xo = np.array([side_x(sh, z, y) for z, y in zip(zz, yy)]) - .004
            P = np.stack([np.stack([sx * xo, yy, zz], 1), np.stack([sx * np.full(19, W - .36), yy, zz], 1)], 1).reshape(-1, 3)
            m.add(P, grid(19, 2, sx < 0), C=srgb(.035, .035, .037), rm=(.95, 0))
            q = np.array([[sx * (W - .36), R + math.sin(t) * r * k, c - math.cos(t) * r * k] for k in (0, 1) for t in np.linspace(-.3, np.pi + .3, 13)])
            m.add(q, grid(2, 13, sx > 0), C=srgb(.03, .03, .03), rm=(.95, 0))
        # 后视镜：壳体、镜面、支臂
        z0 = d["glass"][0] + (.10 if sh.name != "van" else .12)
        yb = float(sh.bt(z0)) + .085
        x0 = side_x(sh, z0, float(sh.bt(z0)))
        P, F, N = rbx((sx * (x0 + .135), yb + .02, z0), (.215, .135, .10), .045, 3, taper=(1.0, .9))
        P[:, 2] += (abs(P[:, 0]) - x0) * .22
        PAINT.append((sh.name, P, F, N))
        m.add(*rbx((sx * (x0 + .135), yb + .018, z0 + .058 + .03), (.185, .110, .006), .003, 1), C=srgb(.55, .60, .66), rm=(.03, 1))
        m.add(*rbx((sx * (x0 + .015), yb - .055, z0 - .005), (.12, .045, .05), .018, 2), C=srgb(.06, .06, .06), rm=(.5, 0))
        # 门把手
        f0, f1, f2 = d["doors"]
        for hz in (f1 - .20, (f2 - .04 if sh.name != "van" else f1 + .14)):
            hy = float(sh.bt(hz)) - .070
            P, F, N = rbx((sx * (side_x(sh, hz, hy) + .016), hy, hz), (.022, .026, .175), .011, 2)
            (PAINT.append((sh.name, P, F, N)) if sh.name in ("sedan", "hatch") else m.add(P, F, N, C=srgb(.62, .63, .65) if sh.name == "suv" else blk, rm=(.25, 1) if sh.name == "suv" else (.6, 0)))
        if d["clad"]:
            # 行李架
            z = np.linspace(-.05, 1.45, 12)
            yy = sh.yc(z) + .012 + .03 * np.minimum(1, np.minimum(z + .05, 1.45 - z) / .12)
            xx = sh.xe(z) - .055
            t = np.linspace(0, 2 * np.pi, 9)
            P = np.array([[sx * xx[i] + .015 * math.cos(v), yy[i] + .013 * math.sin(v), z[i]] for i in range(12) for v in t])
            N = np.array([[math.cos(v), math.sin(v), 0] for i in range(12) for v in t])
            m.add(P, grid(12, 9), N, C=srgb(.55, .56, .58), rm=(.35, 1))
    # 雨刮
    w0 = d["ws"][0]
    for x0, x1 in ((.10, .62), (-.62, -.04)):
        n = 7
        xs = np.linspace(x0, x1, n) * W
        zz = w0 + .02 + .075 * np.linspace(1, 0, n) + .10 * (xs / W) ** 2 - .05
        yy = sh.yc(zz) - (xs / W) ** 2 * .05 + .014
        for i in range(n - 1):
            c = np.array([(xs[i] + xs[i + 1]) / 2, (yy[i] + yy[i + 1]) / 2, (zz[i] + zz[i + 1]) / 2])
            P, F, N = rbx(c, (abs(xs[1] - xs[0]) + .01, .014, .014), .005, 1)
            m.add(P, F, N, C=srgb(.03, .03, .03), rm=(.6, 0))
    # 鲨鱼鳍天线
    if sh.name != "van":
        z = (d["split"] or d["rg"][0]) - .14
        P, F, N = rbx((0, float(sh.yc(z)) + .025, z), (.045, .062, .15), .020, 2, taper=(.35, .45))
        PAINT.append((sh.name, P, F, N))
    # 底盘
    P, F, N = rbx((0, d["low"] + .05, 0), (W * 1.62, .10, 2 * L - .5), .04, 1)
    m.add(P, F, N, C=dark, rm=(.95, 0))
    for sx in (-1, 1):
        P, F, N = rbx((sx * (W - .22), d["low"] + .06, 0), (.30, .14, 2 * wz - 2 * R - .16), .04, 1)
        m.add(P, F, N, C=dark, rm=(.95, 0))
    # 内饰：座椅、仪表台、中控、方向盘、门内板
    for i, (x, z) in enumerate(SEATS):
        w = .50 if i < 2 else .56
        P, F, N = rbx((x, .40 + sy, z - .06), (w, .17, .52), .07, 3)
        m.add(P, F, N, C=seat, rm=(.85, 0))
        P, F, N = rbx((x, .77 + sy, z + .275), (w - .02, .66, .15), .065, 3, rx(.24), (.86, .8))
        m.add(P, F, N, C=seat, rm=(.85, 0))
        P, F, N = rbx((x, 1.165 + sy, z + .375), (.25, .16, .095), .04, 3, rx(.14))
        m.add(P, F, N, C=seat2, rm=(.85, 0))
        for k in (-.05, .05):
            P, F, N = rbx((x + k, 1.07 + sy, z + .365), (.012, .12, .012), .005, 1)
            m.add(P, F, N, C=srgb(.5, .5, .5), rm=(.3, 1))
    dz = -.12 - .88 + (0 if sh.name != "van" else -.05)
    P, F, N = rbx((0, belt - .115, dz + .02), (W * 1.74, .22, .40), .08, 3, rx(-.10))
    m.add(P, F, N, C=blk, rm=(.75, 0))
    P, F, N = rbx((0, belt - .36, dz + .05), (W * 1.70, .34, .30), .05, 2)
    m.add(P, F, N, C=dark, rm=(.85, 0))
    P, F, N = rbx((-.37, belt - .005, dz + .10), (.34, .09, .16), .035, 2)
    m.add(P, F, N, C=dark, rm=(.7, 0))
    P, F, N = rbx((0, belt + .015, dz + .17), (.26, .16, .022), .009, 1, rx(-.12))
    m.add(P, F, N, C=srgb(.10, .16, .22), rm=(.12, 0))
    P, F, N = rbx((0, .42 + sy, -.02), (.19, .26, .95), .04, 2)
    m.add(P, F, N, C=blk, rm=(.75, 0))
    P, F, N = rbx((0, .60 + sy, -.24), (.035, .14, .035), .015, 1)
    m.add(P, F, N, C=dark, rm=(.4, 0))
    # 方向盘
    Rw = rx(-.42)
    o = np.array([-.37, belt - .01, -.66])
    a, b = np.linspace(0, 2 * np.pi, 25), np.linspace(0, 2 * np.pi, 9)
    P = np.array([[math.cos(u) * (.178 + .015 * math.cos(v)), math.sin(u) * (.178 + .015 * math.cos(v)), .015 * math.sin(v)] for u in a for v in b]) @ Rw.T + o
    m.add(P, grid(25, 9, True), C=dark, rm=(.55, 0))
    P, F, N = rbx((0, 0, -.012), (.13, .10, .045), .02, 2)
    m.add(P @ Rw.T + o, F, N @ Rw.T, C=blk, rm=(.6, 0))
    for t in (0, math.pi, -math.pi / 2):
        P, F, N = rbx((math.cos(t) * .11, math.sin(t) * .11, -.004), (.14 if t != -math.pi / 2 else .03, .028 if t != -math.pi / 2 else .14, .016), .007, 1)
        m.add(P @ Rw.T + o, F, N @ Rw.T, C=srgb(.35, .35, .36), rm=(.4, .6))
    # 车内后视镜
    z = d["ws"][1] + .06
    P, F, N = rbx((0, float(sh.yc(z)) - .11, z), (.21, .055, .022), .01, 1)
    m.add(P, F, N, C=dark, rm=(.4, 0))


PAINT = []


def side_x(sh, z, y):
    q = sh.section(z)
    k = int(np.argmin(abs(q[:J8 + 1, 1] - y)))
    j = np.searchsorted(q[1:J8 + 1, 1], y) + 1
    j = min(max(j, 1), J8)
    t = np.clip((y - q[j - 1, 1]) / max(1e-6, q[j, 1] - q[j - 1, 1]), 0, 1)
    return float(lerp(q[j - 1, 0], q[j, 0], t))


def wheel_mesh(r, style):
    m = Mesh()
    rub, dk = srgb(.105, .105, .11), srgb(.05, .05, .052)
    al = srgb(.70, .71, .73) if style != "steel" else srgb(.50, .51, .52)
    w = .105
    rr = r * .685
    lathe([(-w * .9, rr), (-w, r * .80), (-w * .98, r * .93), (-w * .82, r * .985), (-w * .5, r), (w * .5, r), (w * .82, r * .985), (w * .98, r * .93), (w, r * .80), (w * .93, rr + .004), (w * .80, rr - .004)], 30, rub, (.92, 0), m)
    # 胎纹沟
    for x in (-.035, 0, .035):
        lathe([(x - .005, r + .0015), (x + .005, r + .0015)], 30, srgb(.03, .03, .03), (1, 0), m)
    # 轮辋外圈和内筒
    lathe([(w * .82, rr), (w * .86, rr - .006), (w * .82, rr - .020), (w * .62, rr - .026)], 30, al, (.28, .9), m)
    lathe([(w * .62, rr - .026), (-w * .7, rr - .034)], 24, dk, (.6, .3), m)
    lathe([(-w * .1, rr - .03), (-w * .1, .02)], 18, srgb(.03, .03, .03), (.9, 0), m)
    lathe([(w * .02, r * .47), (w * .12, r * .46), (w * .12, .05)], 22, srgb(.45, .45, .46), (.35, .8), m)      # 刹车盘
    if style == "steel":
        lathe([(w * .60, rr - .026), (w * .42, rr * .78), (w * .50, rr * .55), (w * .72, rr * .34), (w * .70, .0)], 26, al, (.5, .5), m)
        for k in range(8):
            t = 2 * math.pi * k / 8
            P, F, N = rbx((w * .43, math.cos(t) * rr * .76, math.sin(t) * rr * .76), (.012, .040, .040), .006, 1)
            m.add(P, F, N, C=srgb(.02, .02, .02), rm=(.9, 0))
    else:
        n = 5
        for k in range(n):
            for o in ((-.17, .17) if style == "y" else (0,)):
                t0, t1 = 2 * math.pi * k / n, 2 * math.pi * k / n + o * 1.9
                wd0, wd1 = (.030, .026) if style == "y" else (.050, .078)
                pts = []
                for f in np.linspace(0, 1, 5):
                    rad = lerp(.045, rr - .012, f)
                    t = lerp(t0, t1, f ** .8)
                    x = w * (.70 - .30 * math.sin(f * math.pi * .62) + .14 * f)
                    h = lerp(wd0, wd1, f) / 2
                    c, s = math.cos(t), math.sin(t)
                    for dx, dh in ((-.028, -1), (-.006, -1), (0, -.7), (0, .7), (-.006, 1), (-.028, 1)):
                        pts.append((x + dx, c * rad - s * h * dh, s * rad + c * h * dh))
                m.add(pts, grid(5, 6, True), C=al, rm=(.26, .9))
        lathe([(w * .66, .062), (w * .74, .052), (w * .76, .03), (w * .76, .0)], 14, al, (.3, .9), m)
        lathe([(w * .765, .026), (w * .775, .024), (w * .775, 0)], 12, dk, (.35, 0), m)
        for k in range(5):
            t = 2 * math.pi * (k + .5) / 5
            P, F, N = rbx((w * .68, math.cos(t) * .043, math.sin(t) * .043), (.012, .012, .012), .004, 1)
            m.add(P, F, N, C=srgb(.3, .3, .31), rm=(.4, .8))
    return m


def wheel(r, style):
    m = wheel_mesh(r, style)
    g = Glb()
    n = put(g, "wheel", [("wheel", m)])
    g.j["scenes"][0]["nodes"] = [0]
    g.j.pop("skins")
    g.save(os.path.join(OUT, f"wheel_{style}_{int(r * 100)}.glb"))
    return n


IMP = """[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://assets/cars/%s"

[params]

compress/mode=2
compress/high_quality=false
compress/normal_map=%d
mipmaps/generate=true
detect_3d/compress_to=0
"""


def job(n):
    if n in CARS:
        return build(n)
    s, r = n.split(":")
    return n, wheel(float(r), s)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with mp.Pool(5) as p:
        for r in p.imap_unordered(job, list(CARS) + ["y:.33", "five:.32", "y:.37", "steel:.30"]):
            print(r)
