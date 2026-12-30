"""通用的楼内生成器：楼可以带角度。在摆正的局部坐标里排房间，最后整体转回去。

用法：Plan(楼名或编号, 中心, 角度) 之后 room/door/well/lift 登记，盖楼前 cuts() 在外墙上开洞，盖完 build(o) 砌里面。"""
import math
import random
import numpy as np
import geo as G
import layout as L
import build as B
import inner as I
from inner import *
from ground import Soup
from build import BLANK, TEACH, BRICK, GRANITE
from hero import sign, wallk
from rooms import item, skin, steps, rail, door as leaf, lift as liftdoor, STEEL

K = L.KERB
GREEN = (.05, .22, .17)


class _G:
    def __init__(s, g, w):
        s.g, s.w = g, w

    def y1(s, x, z):
        return s.g.y1(*s.w(x, z))


class Loc(B.Out):
    """摆正的局部坐标：先收在自己这里，merge 时转回世界坐标"""

    def __init__(s, o, cx, cz, deg):
        a = math.radians(deg)
        s.a, s.c, s.cs, s.sn, s.o = a, (cx, cz), math.cos(a), math.sin(a), o
        super().__init__(Soup(), _G(o.g, s.w))
        s.keep = len(L.KEEP2)

    def w(s, x, z):
        u, v = x - s.c[0], z - s.c[1]
        return s.c[0] + u * s.cs - v * s.sn, s.c[1] + u * s.sn + v * s.cs

    def merge(s):
        o = s.o
        M = np.array([[s.cs, 0, s.sn], [0, 1, 0], [-s.sn, 0, s.cs]])       # 行向量右乘
        C = np.array([s.c[0], 0, s.c[1]])
        for (mat, _, _), b in s.s.b.items():
            at = 0
            for i in range(len(b['p'])):
                n = len(b['p'][i])
                T = b['i'][i] - at
                at += n
                o.s.add(mat, (b['p'][i] - C) @ M + C, b['n'][i] @ M, b['uv'][i], T, UV2=b['uv2'][i], C=b['c'][i], U0=b['u0'][i])
        for k, v in s.inst.items():
            for q in v:
                x, z = s.w(q[0], q[2])
                o.inst.setdefault(k, []).append((x, q[1], z, q[3] - s.a) + tuple(q[4:]))
        for q in s.bx:
            x, z = s.w(q[0], q[2])
            o.bx.append((x, q[1], z) + tuple(q[3:6]) + (q[6] + s.a,))
        for c in s.col:
            o.col.append((np.asarray(c) - C) @ M + C)
        for q in s.post:
            x, z = s.w(q[0], q[2])
            o.post.append((x, q[1], z) + tuple(q[3:]))
        for q in s.lights:
            x, z = s.w(q[0], q[2])
            o.lights.append((x, q[1], z) + tuple(q[3:]))
        for q in s.spots:
            x, z = s.w(q[1], q[3])
            o.spots.append((q[0], round(x, 2), q[2], round(z, 2), round(q[4] - s.a, 3)))
        for l in s.lifts:
            x, z = s.w(l['x'], l['z'])
            st = []
            for q in l['s']:
                u, v = s.w(q[2], q[3])
                st.append([q[0], q[1], round(u, 2), round(v, 2), round(q[4] - s.a, 3)])
            o.lifts.append(dict(l, x=round(x, 2), z=round(z, 2), yaw=round(l['yaw'] - s.a, 3), s=st))
        for i in range(s.keep, len(L.KEEP2)):
            L.KEEP2[i] = [s.w(*q) for q in L.KEEP2[i]]


SD = {'n': ('x', 1), 's': ('x', 3), 'w': ('z', 0), 'e': ('z', 2)}         # 墙沿哪个轴，at 取矩形第几个数
IN = {'n': 1, 's': -1, 'w': 1, 'e': -1}
FLOOR = dict(hall=(TILE, (.78, .76, .72), .45), cls=(TILE, (.78, .77, .73), .35), smart=(CARPET, (.42, .46, .52), 0), read=(WOOD, (.66, .50, .34), .15), study=(TILE, (.80, .79, .75), .4),
             book=(WOOD, (.70, .55, .38), .15), canteen=(TILE, (.80, .76, .68), .5), star=(WOOD, (.72, .60, .45), .25), show=(TILE, (.34, .36, .40), .5), lobby=(STONE, (.82, .80, .76), .6))


class Plan:
    def __init__(s, key, cx, cz, deg, name=''):
        b = next(q for q in L.BLD if q['id'] == key or q['name'] == key)
        a = math.radians(deg)
        s.b, s.f, s.name = b, (cx, cz, deg), name or b['name']
        p = [((x - cx) * math.cos(a) + (z - cz) * math.sin(a) + cx, -(x - cx) * math.sin(a) + (z - cz) * math.cos(a) + cz) for x, z in G.pos(b['p'])]
        s.P = square(p)
        b['p'] = [(cx + (x - cx) * math.cos(a) - (z - cz) * math.sin(a), cz + (x - cx) * math.sin(a) + (z - cz) * math.cos(a)) for x, z in s.P]
        b['rot'] = s.f
        s.E = []
        for q, r in zip(s.P, s.P[1:] + s.P[:1]):
            hz, vt = abs(q[1] - r[1]) < .02, abs(q[0] - r[0]) < .02
            if hz == vt:
                continue
            m = ((q[0] + r[0]) / 2, (q[1] + r[1]) / 2)
            out = not G.inside([s.P], [(m[0], m[1] + .3) if hz else (m[0] + .3, m[1])])[0]
            sd = ('s' if out else 'n') if hz else ('e' if out else 'w')
            u = sorted((q[0], r[0]) if hz else (q[1], r[1]))
            s.E.append((sd, q[1] if hz else q[0], u[0], u[1]))
        s.rooms, s.doors, s.wells, s.lift, s.extra = [], [], [], None, []

    # ---- 登记 ----
    def yo(s, k):
        h1 = s.b.get('h1', 4.4)
        return 0 if k == 0 else h1 + (k - 1) * s.fhs()

    def fhs(s):
        return s.b.get('fh', B.STYLE[s.b['st']]['fh'])

    def fh(s, k):
        return s.b.get('h1', 4.4) if k == 0 else s.fhs()

    def room(s, ks, kind, x0, z0, x1, z1, **kw):
        kw.setdefault('board', getattr(kw.get('f'), 'board', ''))
        for k in ks if isinstance(ks, (tuple, list, range)) else (ks,):
            s.rooms.append(dict(k=k, kind=kind, r=(x0, z0, x1, z1), **kw))

    def door(s, ks, ax, at, u0, u1, st='wood', **kw):
        """st: open 整面打通 / gap 门洞 / wood 开着的木门 / glass 开着的玻璃门 / shut 关着的门 / ext 通室外的大门。side 是走廊那一侧(±1)"""
        for k in ks if isinstance(ks, (tuple, list, range)) else (ks,):
            s.doors.append(dict(k=k, ax=ax, at=at, u=(u0, u1), st=st, **kw))

    def shuts(s, ks, ax, at, u0, u1, side, step=8.5, key='r_lab', w=1.2):
        n = max(1, int((u1 - u0) / step))
        for i in range(n):
            c = u0 + (u1 - u0) * (i + .5) / n
            s.door(ks, ax, at, c - w / 2, c + w / 2, 'shut', side=side, key=key)

    def well(s, ks, x0, z0, x1, z1, sd, u0, u1):
        """双跑楼梯间，门在 sd 那一侧的 u0..u1"""
        s.wells.append((tuple(ks), (x0, z0, x1, z1), sd))
        ax, i = SD[sd]
        s.door(tuple(ks), ax, (x0, z0, x1, z1)[i], u0, u1, 'gap', h=2.4, side=-IN[sd], key='stair')

    def ext(s, sd, r):
        """房间这一面有哪几段是外墙"""
        ax, i = SD[sd]
        a, c = (r[0], r[2]) if ax == 'x' else (r[1], r[3])
        out = []
        for e in s.E:
            if e[0] == sd and abs(e[1] - r[i]) < .36:
                lo, hi = max(a, e[2]), min(c, e[3])
                if hi - lo > .8:
                    out.append((e[1], lo, hi))
        return out

    def cuts(s):
        c = s.b.setdefault('cut', [])
        for q in s.rooms:
            for sd in 'nswe':
                if sd in q.get('blind', ''):
                    continue
                for at, lo, hi in s.ext(sd, q['r']):
                    c.append((sd, at, lo, hi, s.yo(q['k']), s.yo(q['k']) + s.fh(q['k'])))

    # ---- 砌 ----
    def build(s, out):
        b = s.b
        o = s.o = Loc(out, *s.f)
        st = B.STYLE[b['st']]
        b['lay'], b['tin'], b['fty'] = st['layer'], b['c'], TEACH
        if b['st'] == 'teach' and b['c'][0] > b['c'][2] * 1.4:
            b['lay'], b['tin'] = BRICK, tuple(min(1.1, c / t) for c, t in zip(b['c'], (.62, .46, .38)))
        if 'mat' in b:
            b['lay'], b['tin'] = b['mat'], b['c']
        s.y0 = b['y0']
        walls = {}
        s.zone = []
        for i, q in enumerate(s.rooms):
            s.one(q, i, walls)
        for d in s.doors:
            s.dress(d)
        for (k, ax, at), iv in walls.items():
            s.wall(k, ax, at / 10, iv)
        for w in s.wells:
            s.stair(*w)
        if s.lift:
            x, z, sd, ks = s.lift
            liftdoor(o, x, z, sd, [(lab, s.y0 + s.yo(k) + .005) for k, lab in ks], s.name)
        for f in s.extra:
            f(s, o)
        L.INDOOR += [[o.w(x, z) for x, z in G.rect(*r)] for r in s.zone]
        o.merge()

    def H(s, k):
        return s.fh(k) - .55

    def ops(s, k, ax, at, y):
        return [(d['u'][0], d['u'][1], 0, s.H(k) if d['st'] == 'open' else d.get('h', 2.7 if d['st'] in ('ext', 'glass') else 2.15)) for d in s.doors
                if d['k'] == k and d['ax'] == ax and abs(d['at'] - at) < .36 and d['st'] != 'shut']

    def one(s, q, i, walls):
        o, b, k, kind = s.o, s.b, q['k'], q['kind']
        y, H, r = s.y0 + s.yo(k), s.H(k), list(q['r'])
        s.zone.append(tuple(r))
        op, wins = {}, []
        for sd in 'nswe':
            ax, j = SD[sd]
            at0 = r[j]
            a, c = (q['r'][0], q['r'][2]) if ax == 'x' else (q['r'][1], q['r'][3])
            D = [d for d in s.ops(k, ax, at0, y) if d[0] < c and d[1] > a]
            op[sd] = [(max(d[0], a), min(d[1], c), d[2], d[3]) for d in D]
            es = [] if sd in q.get('blind', '') else s.ext(sd, q['r'])
            for at, lo, hi in es:
                W = []
                if not q.get('nowin') and sd not in q.get('board', ''):
                    n = max(1, round((hi - lo) / q.get('bw', 3.6)))
                    w = (hi - lo) / n
                    mg = q.get('mg', .16)
                    sill, head = q.get('win', (.92, min(H - .3, 2.85)))
                    if hi - lo > 1.6:
                        W = [(lo + (t + mg) * w, lo + (t + 1 - mg) * w, y + sill, y + head) for t in range(n)]
                        if q.get('bays') and q['bays'](sd):                    # 这一面的窗逐个指定
                            W = [(u, v, y + a_, y + b_) for u, v, a_, b_ in q['bays'](sd) if u > lo and v < hi]
                        W = [v for v in W if not any(v[0] < d[1] + .35 and v[1] > d[0] - .35 for d in D)]
                dd = [(d[0], d[1], y, y + d[3]) for d in D if d[0] >= lo - .1 and d[1] <= hi + .1]
                skin(o, b, sd, at, lo, hi, y, y + s.fh(k), W + dd, bw=3.6, **({'tint': q['tint'](sd) if callable(q['tint']) else q['tint'], 'layer': q['layer']} if 'tint' in q else {}))
                for v in W:
                    I.window(o, sd, at, *v, pane=q.get('pane', .9), frame=q.get('frame', (.30, .31, .32)))
                    wins.append((sd, at, v))
                op[sd] += [(v[0], v[1], v[2] - y, v[3] - y) for v in W]
            if es:
                r[j] = es[0][0] + IN[sd] * .3
            u = a                                                            # 外墙段的碰撞由 skin 负责，这里只记剩下的内墙
            for _, lo, hi in sorted(es, key=lambda e: e[1]) + [(0, c, c)]:
                if lo - u > .05:
                    walls.setdefault((k, ax, round(at0 * 10)), []).append((u, lo))
                u = max(u, hi)
        fh, ch = q.get('fhole'), q.get('chole')                             # 楼板、吊顶上的洞：中庭
        for c in I.cells(q['r'][0], q['r'][2], q['r'][1], q['r'][3], [(fh[0], fh[2], fh[1], fh[3])] if fh else []):
            s.solidfloor((c[0], c[2], c[1], c[3]), y)
        fl = q.get('fl', FLOOR.get(kind, FLOOR['hall']))
        wl = q.get('wl', (PAINT, (.90, .89, .85)))
        R = I.room(o, *r, y, H, fl=fl, wl=wl, cl=q.get('cl', (PANEL, (.88, .88, .86))), op=op, dado=q.get('dado'), amb=q.get('amb', .24), warm=q.get('warm', False), lamps=[v for v in lamps(r, q.get('sp', 4.2)) if not (ch and ch[0] - .7 < v[0] < ch[2] + .7 and ch[1] - .3 < v[1] < ch[3] + .3)])
        for h, i_, f_ in ((fh, 0, lambda a, b_, c, d: R.floor(a, c, b_, d, y, fl[0], fl[1], fl[2] if len(fl) > 2 else 0, H)), (ch, 1, lambda a, b_, c, d: R.ceil(a, c, b_, d, y + H, *q.get('cl', (PANEL, (.88, .88, .86)))))):
            if h:
                R.F[i_] = None
                for c in I.cells(r[0], r[2], r[1], r[3], [(h[0], h[2], h[1], h[3])]):
                    f_(*c)
        R.F = [v for v in R.F if v]
        if ch:                                                              # 吊顶到上层楼面之间的侧帮
            for e, at, u0, u1 in (('s', ch[1], ch[0], ch[2]), ('n', ch[3], ch[0], ch[2]), ('e', ch[0], ch[1], ch[3]), ('w', ch[2], ch[1], ch[3])):
                R.face({'s': 'n', 'n': 's', 'e': 'w', 'w': 'e'}[e], at, u0, u1, y + H, y + s.fh(k) + .02, PAINT, (.93, .92, .90))
            for t in (.25, .5, .75):
                R.lamp(ch[0] + (ch[2] - ch[0]) * t, y + H + 1.0, (ch[1] + ch[3]) / 2, 16, DAY)
        if fh:
            for a in ((fh[0], fh[1], fh[2], fh[1]), (fh[0], fh[3], fh[2], fh[3]), (fh[0], fh[1], fh[0], fh[3]), (fh[2], fh[1], fh[2], fh[3])):
                rail(o, *a, y, 1.1, glass=True)
        for sd, at, v in wins:
            d = at + IN[sd] * .8
            u, h = (v[0] + v[1]) / 2, (v[2] + v[3]) / 2
            R.lamp(*((u, h, d) if sd in 'ns' else (d, h, u)), 5.0 if sd == 's' else 3.5, DAY)
        for sd in 'nswe':                                                   # 内墙面让出来的 30 厘米：门口补上地面、侧帮、顶
            ax, j = SD[sd]
            at0, at1 = q['r'][j], r[j]
            if abs(at0 - at1) < .1 or sd in q.get('blind', ''):
                continue
            ex = s.ext(sd, q['r'])
            for d in s.ops(k, ax, at0, y):
                if d[0] < min(q['r'][0:3:2] if ax == 'x' else q['r'][1:4:2]) - .1 or d[1] > max(q['r'][0:3:2] if ax == 'x' else q['r'][1:4:2]) + .1 or any(e[1] <= (d[0] + d[1]) / 2 <= e[2] for e in ex):
                    continue
                lo, hi = sorted((at0 - IN[sd] * .1, at1 + IN[sd] * .01))
                for u, v, y0, y1, t in ((d[0], d[1], y - .05, y + .012, fl), (d[0] - .05, d[0], y, y + d[3], wl), (d[1], d[1] + .05, y, y + d[3], wl), (d[0], d[1], y + d[3], y + d[3] + .05, wl)):
                    if ax == 'x':
                        R.box(u, y0, lo, v, y1, hi, t[0], t[1], bottom=True)
                    else:
                        R.box(lo, y0, u, hi, y1, v, t[0], t[1], bottom=True)
        q['in'] = r
        f = q.get('f')
        if f:
            f(s, o, R, r, y + .005, H, random.Random(i * 7 + k))
        R.flush()

    def near_door(s, x, z, r):
        """门口附近不摆东西"""
        for d in s.doors:
            if d['st'] != 'shut':
                m = (d['u'][0] + d['u'][1]) / 2
                if math.dist((x, z), (m, d['at']) if d['ax'] == 'x' else (d['at'], m)) < r:
                    return True
        return False

    def solidfloor(s, r, y):
        I.slab(s.o, r[0] - .1, r[1] - .1, r[2] + .1, r[3] + .1, y, .4)

    def wall(s, k, ax, at, iv):
        y, H = s.y0 + s.yo(k), s.H(k)
        iv = sorted(iv)
        m = [list(iv[0])]
        for a, c in iv[1:]:
            if a <= m[-1][1] + .05:
                m[-1][1] = max(m[-1][1], c)
            else:
                m.append([a, c])
        op = [(a, c, y + p, y + h) for a, c, p, h in s.ops(k, ax, at, y)]
        for a, c in m:
            for u, v, p, h in I.cells(a, c, y, y + H, op):
                s.o.solid(((u + v) / 2, (p + h) / 2, at) if ax == 'x' else (at, (p + h) / 2, (u + v) / 2), (v - u, h - p, .16) if ax == 'x' else (.16, h - p, v - u))

    def dress(s, d):
        o, y, st, ax, at = s.o, s.y0 + s.yo(d['k']), d['st'], d['ax'], d['at']
        a, c = d['u']
        sd = d.get('side', 1)
        if st == 'open':
            return
        if st == 'shut':
            leaf(o, ax, at + sd * .10, a, c, y, d.get('h', 2.15), col=d.get('col', (.46, .32, .20)))
            I.partition(o, ax, at + sd * .06, a, c, y, y + d.get('h', 2.15), [(a, c, y, y + d.get('h', 2.15))], th=.06, col=False)
        elif st in ('gap', 'wood', 'glass'):
            h = d.get('h', 2.7 if st == 'glass' else 2.15)
            I.partition(o, ax, at, a, c, y, y + h, [(a, c, y, y + h)], th=.17, frame=d.get('frame', (.45, .34, .24) if st != 'glass' else (.3, .31, .32)), col=False)
            if st == 'wood':
                if c - a > 1.5:
                    leaf(o, ax, at, a, a + (c - a) / 2, y, 2.1, shut=False, side=-sd)
                    leaf(o, ax, at, c - .06, c + (c - a) / 2, y, 2.1, shut=False, side=-sd)
                else:
                    leaf(o, ax, at, a, c, y, 2.1, shut=False, side=-sd)
            if st == 'glass':
                for u in (a, c - .06):
                    leaf(o, ax, at, u, u + (c - a) / 2, y, 2.4, shut=False, side=-sd, glass=True)
        elif st == 'ext':
            h = d.get('h', 2.7)
            es = 'ns' if ax == 'x' else 'we'
            es = es[0] if sd < 0 else es[1]                                 # side 指向室外
            if d.get('steps', True):
                steps(o, es, at, a - .6, c + .6, y)
            for u in (a + .05, c - .05):
                p = (u, y + 1.25, at - sd * .85) if ax == 'x' else (at - sd * .85, y + 1.25, u)
                o.s.box('glass', p, (.04, 2.4, 1.1) if ax == 'x' else (1.1, 2.4, .04), 0)
            if d.get('canopy', True):
                w = c - a + 2.4
                p = (at + sd * 1.3, y + h + .5)
                m = (a + c) / 2
                o.s.box('flat', (m, p[1], p[0]) if ax == 'x' else (p[0], p[1], m), (w, .22, 2.8) if ax == 'x' else (2.8, .22, w), 0, bottom=True, C=d.get('cc', (.72, .72, .70, .5)))
            m = (a + c) / 2
            o.lights.append((m, y + 2.9, at + sd * 1.5, 7, 1.0, 0) if ax == 'x' else (at + sd * 1.5, y + 2.9, m, 7, 1.0, 0))
        if d.get('key'):
            n = (0, sd) if ax == 'x' else (sd, 0)
            big = d.get('sh', .24)
            u = c + .55 if big < .4 else (a + c) / 2
            h = y + d.get('sy', 1.75 if big < .4 else d.get('h', 2.15) + big * .75)
            e = at + sd * d.get('off', .10)
            sign(o, d['key'], (u, h, e) if ax == 'x' else (e, h, u), n, big, d.get('max', .85 if big < .4 else 6))

    def stair(s, ks, r, sd):
        o = s.o
        r = list(r)
        for e in 'nswe':
            x = s.ext(e, r)
            if x:
                r[SD[e][1]] = x[0][0] + IN[e] * .3
        ax, j = SD[sd]
        run = 'z' if ax == 'x' else 'x'
        b0, b1 = (r[0], r[2]) if ax == 'x' else (r[1], r[3])
        D = (r[3] - r[1]) if ax == 'x' else (r[2] - r[0])
        A = lambda d: r[j] + IN[sd] * d
        q = lambda u0, d0, u1, d1: (min(u0, u1), min(A(d0), A(d1)), max(u0, u1), max(A(d0), A(d1))) if ax == 'x' else (min(A(d0), A(d1)), min(u0, u1), max(A(d0), A(d1)), max(u0, u1))
        m, L1, L2 = (b0 + b1) / 2, min(1.7, D * .24), D - min(1.6, D * .22)
        S = Room(o, .26)
        ys = [s.y0 + s.yo(k) for k in ks]
        top = ys[-1] + s.H(ks[-1])
        FLR = (STONE, (.74, .73, .70))
        S.floor(*q(b0, 0, b1, D), ys[0] + .01, *FLR)
        I.slab(o, *q(b0, 0, b1, D), ys[0], .4)
        s.zone.append(tuple(r))
        for ya, yb in zip(ys, ys[1:]):
            ym = (ya + yb) / 2
            I.stairs(S, run, A(L1), A(L2), b0 + .06, m - .1, ya, ym)
            I.stairs(S, run, A(L2), A(L1), m + .1, b1 - .06, ym, yb)
            S.floor(*q(b0, L2, b1, D), ym, *FLR)
            S.ceil(*q(b0, L2, b1, D), ym - .2, PAINT, (.84, .84, .82))
            I.slab(o, *q(b0, L2, b1, D), ym, .2)
            S.floor(*q(b0, 0, b1, L1), yb + .005, *FLR)
            S.ceil(*q(b0, 0, b1, L1), yb - .3, PAINT, (.84, .84, .82))
            I.slab(o, *q(b0, 0, b1, L1), yb, .3)
            a = q(m - .6, L1 * .5 - .15, m + .6, L1 * .5 + .15)
            S.strip((a[0] + a[2]) / 2, (a[1] + a[3]) / 2, yb - .3, a[2] - a[0], a[3] - a[1], 5, COOL)
            a = q(m - .6, L2 + .5, m + .6, L2 + .8)
            S.lamp((a[0] + a[2]) / 2, ym + 2.1, (a[1] + a[3]) / 2, 5, COOL)
        S.ceil(*r, top, PAINT, (.88, .88, .86))
        a = q(m - .6, D * .5 - .15, m + .6, D * .5 + .15)
        S.strip((a[0] + a[2]) / 2, (a[1] + a[3]) / 2, top, a[2] - a[0], a[3] - a[1], 9, COOL)
        e = q(b0, L1, m - .1, L1)
        rail(o, e[0], e[1], e[2], e[3], ys[-1])
        e = q(m + .1, L1, b1, L1)
        rail(o, e[0], e[1], e[2], e[3], ys[0])
        for e in 'nswe':
            ax2, i = SD[e]
            u0, u1 = (r[0], r[2]) if ax2 == 'x' else (r[1], r[3])
            op = [(a, c, y + p, y + h) for k, y in zip(ks, ys) for a, c, p, h in s.ops(k, ax2, r[i], y)] if e == sd else []
            at = r[i] + IN[e] * .04
            S.face(e, at, u0, u1, ys[0], top, PAINT, (.90, .89, .85), op)
            for a, c, p, h in I.cells(u0, u1, ys[0], top, op):
                o.solid(((a + c) / 2, (p + h) / 2, at) if ax2 == 'x' else (at, (p + h) / 2, (a + c) / 2), (c - a, h - p, .12) if ax2 == 'x' else (.12, h - p, c - a))
        S.flush()


def lamps(r, sp):
    nx, nz = max(1, round((r[2] - r[0]) / sp)), max(1, round((r[3] - r[1]) / sp))
    return [(r[0] + (r[2] - r[0]) * (a + .5) / nx, r[1] + (r[3] - r[1]) * (b + .5) / nz) for a in range(nx) for b in range(nz)]


def square(p):
    """接近横平竖直的边归整到同一条线上，斜边不动"""
    n = len(p)
    q = [list(v) for v in p]
    for ax in (0, 1):
        g = list(range(n))

        def find(i):
            while g[i] != i:
                i = g[i]
            return i
        for i in range(n):
            a, b = p[i], p[(i + 1) % n]
            if abs(a[ax] - b[ax]) < min(.75, .12 * abs(a[1 - ax] - b[1 - ax]) + .02):
                g[find(i)] = find((i + 1) % n)
        for r in {find(i) for i in range(n)}:
            m = [i for i in range(n) if find(i) == r]
            if len(m) > 1:
                v = round(sum(p[i][ax] for i in m) / len(m), 2)
                for i in m:
                    q[i][ax] = v
    return [tuple(v) for v in q]


# ---------- 陈设 ----------
def frame(r, wall):
    """以 wall 那面墙为起点：a 离墙多远，b 沿墙；返回 (点, 进深, 宽, 朝墙的朝向)"""
    x0, z0, x1, z1 = r
    if wall == 'w':
        return (lambda a, b: (x0 + a, z0 + b)), x1 - x0, z1 - z0, -math.pi / 2
    if wall == 'e':
        return (lambda a, b: (x1 - a, z0 + b)), x1 - x0, z1 - z0, math.pi / 2
    if wall == 'n':
        return (lambda a, b: (x0 + b, z0 + a)), z1 - z0, x1 - x0, math.pi
    return (lambda a, b: (x0 + b, z1 - a)), z1 - z0, x1 - x0, 0.0


def fbox(o, P, a, b, y, e, mat='flat', **k):
    """e=(沿墙宽, 高, 进深)"""
    x, z = P(a, b)
    q = P(a + 1, b)
    along_x = abs(q[0] - x) < .5
    o.s.box(mat, (x, y, z), e if along_x else (e[2], e[1], e[0]), 0, **k)


def blackboard(s, o, R, r, y, H, wall, W=None):
    P, A, Bw, yaw = frame(r, wall)
    n = {'w': (1, 0), 'e': (-1, 0), 'n': (0, 1), 's': (0, -1)}[wall]
    w = min(W or 7.2, Bw - 2.0)
    fbox(o, P, .11, Bw / 2, y + 1.68, (w, 1.25, .05), bottom=True, C=(.05, .16, .12, .6))
    fbox(o, P, .13, Bw / 2, y + 1.02, (w, .05, .10), C=(.7, .7, .7, .3))
    for t in (-.5, 0, .5):
        fbox(o, P, .12, Bw / 2 + t * w, y + 1.68, (.05, 1.32, .07), C=(.66, .67, .68, .3))
    x, z = P(.16, Bw / 2 + w * .27)
    sign(o, 'screen', (x, y + min(H - .75, 2.35), z), n, 1.2, 2.2, mat='signlit')
    fbox(o, P, 3.4, Bw / 2, y + H - .32, (.42, .16, .36), bottom=True, C=(.90, .90, .89, .4))         # 投影机
    fbox(o, P, 1.2, Bw / 2, y + .075, (min(w + 1.4, Bw - .3), .15, 2.0), C=(.44, .33, .24, .6))      # 讲台
    x, z = P(1.2, Bw / 2)
    e = (min(w + 1.4, Bw - .3), .15, 2.0)
    o.solid((x, y + .075, z), e if wall in 'ns' else (e[2], e[1], e[0]))


def classroom(wall='w', side=1.15, pitch=1.05, step=0.0):
    def f(s, o, R, r, y, H, rng):
        P, A, Bw, yaw = frame(r, wall)
        blackboard(s, o, R, r, y, H, wall)
        x, z = P(1.5, Bw * .24)
        item(o, 'lectern', x, y + .15, z, yaw + math.pi)
        n = int((A - 3.6 - 1.0) / pitch)
        b, col = side, []
        while Bw - side - b >= 1.3:
            g = 2 if Bw - side - b >= 2.64 else 1
            col.append((b, g))
            b += g * 1.32 + .95
        ex = (Bw - side * 2 - sum(g * 1.32 for _, g in col)) / max(1, len(col) - 1) if len(col) > 1 else 0
        b = side if len(col) > 1 else (Bw - col[0][1] * 1.32) / 2
        for _, g in col:
            for j in range(g):
                for i in range(n):
                    x, z = P(3.6 + i * pitch, b + (j + .5) * 1.32)
                    item(o, 'desk2', x, y, z, yaw, hard=False)
            x, z = P(3.6 + (n - 1) * pitch / 2, b + g * .66)
            e = (g * 1.32, .8, n * pitch)
            o.solid((x, y + .4, z), e if wall in 'ns' else (e[2], e[1], e[0]))
            b += g * 1.32 + ex
    f.board = wall
    return f


def smart(wall='n'):
    """智慧教室：拼组桌椅、86 寸屏、门口电子班牌（科大报 2020），摆法是近似"""
    def f(s, o, R, r, y, H, rng):
        P, A, Bw, yaw = frame(r, wall)
        n = {'w': (1, 0), 'e': (-1, 0), 'n': (0, 1), 's': (0, -1)}[wall]
        x, z = P(.16, Bw / 2)
        fbox(o, P, .12, Bw / 2, y + 1.65, (2.02, 1.18, .07), bottom=True, C=(.05, .05, .06, .3))
        sign(o, 'screen', (x + n[0] * .02, y + 1.65, z + n[1] * .02), n, 1.07, 1.9, mat='signlit')
        x, z = P(1.3, Bw * .2)
        item(o, 'lectern', x, y, z, yaw + math.pi)
        for i in range(max(1, int((A - 3.0) / 2.9))):
            for j in range(max(1, int((Bw - 1.0) / 3.1))):
                x, z = P(3.9 + i * 2.9, (j + .5) * Bw / max(1, int((Bw - 1.0) / 3.1)))
                item(o, 'wtable', x, y, z, yaw)
        for b in (.15, Bw - .15):
            fbox(o, P, A * .55, b, y + 1.6, (.05, 1.1, 1.9), C=(.94, .95, .95, .15))
    f.board = wall
    return f


def bench_hall(ax='x'):
    """走廊：指示灯、消火栓箱、宣传栏。避开门和窗"""
    def f(s, o, R, r, y, H, rng):
        a0, a1 = (r[0], r[2]) if ax == 'x' else (r[1], r[3])
        m = ((r[1] + r[3]) / 2) if ax == 'x' else ((r[0] + r[2]) / 2)
        for i in range(int((a1 - a0) / 18) + 1):
            u = a0 + 4 + i * 18
            if u < a1 - 2:
                o.s.box('glow_green', (u, y + H - .32, m) if ax == 'x' else (m, y + H - .32, u), (.05, .18, .5) if ax == 'x' else (.5, .18, .05), 0, bottom=True)
        k = next(k for k in range(40) if abs(s.y0 + s.yo(k) + .005 - y) < .1)
        for sg, at in ((1, r[1] if ax == 'x' else r[0]), (-1, r[3] if ax == 'x' else r[2])):
            busy = [d['u'] for d in s.doors if d['k'] == k and d['ax'] == ax and abs(d['at'] - at) < .5]
            busy = [(a - .2, c + 1.1) for a, c in busy] + ([(-1e9, 1e9)] if s.ext({('x', 1): 'n', ('x', -1): 's', ('z', 1): 'w', ('z', -1): 'e'}[(ax, sg)], r) and a1 - a0 < 40 else [])
            u, n = a0 + 1.6, 0
            while u < a1 - 1.6:
                w = (.7, 1.8, 1.2)[n % 3]
                if any(a < u + w / 2 and c > u - w / 2 for a, c in busy):
                    u += .5
                    continue
                bx = lambda h, e, d, C: o.s.box('flat', (u, y + h, at + sg * (.08 + d / 2)) if ax == 'x' else (at + sg * (.08 + d / 2), y + h, u), (e[0], e[1], d) if ax == 'x' else (d, e[1], e[0]), 0, bottom=True, C=C)
                if n % 3 == 0:
                    bx(1.0, (.7, .9), .14, (.70, .05, .04, .4))
                    bx(1.0, (.56, .70), .16, (.50, .16, .14, .2))
                else:
                    bx(1.65, (w, .95), .04, (.62, .63, .65, .3))
                    bx(1.65, (w - .1, .85), .05, ((.16, .34, .56), (.60, .24, .16), (.22, .44, .34), (.78, .72, .58))[(n + k) % 4] + (.7,))
                    bx(1.82, (w * .6, .07), .056, (.92, .92, .90, .7))
                    bx(1.55, (w * .7, .30), .056, (.86, .87, .88, .7))
                u += 5.2
                n += 1
    return f


def rows_books(wall='n', gap=2.3, tables=True):
    """书架一排排背靠背，靠窗留桌子"""
    def f(s, o, R, r, y, H, rng):
        P, A, Bw, yaw = frame(r, wall)
        a = 2.4
        far = A - (6.4 if tables else 1.6)
        while a < far:
            for t in range(int((Bw - 3.6) / 1.62)):
                b = 1.8 + (t + .5) * 1.62
                x, z = P(a, b)
                if abs(b - Bw / 2) < .9 or s.near_door(x, z, 3.5):
                    continue
                for d, yw in ((-.21, yaw), (.21, yaw + math.pi)):
                    x, z = P(a + d, b)
                    item(o, 'shelfb', x, y, z, yw)
            a += gap
        if tables:
            for i in range(2):
                for j in range(int((Bw - 1.6) / 3.1)):
                    x, z = P(A - 1.8 - i * 2.7, 1.9 + j * 3.1)
                    item(o, 'wtable', x, y, z, yaw)
    return f


def study(wall='n', dx=3.0, dz=2.6):
    def f(s, o, R, r, y, H, rng):
        P, A, Bw, yaw = frame(r, wall)
        ns, m = int((A - 1.8) / dz), int((Bw - 1.4) / dx)
        for i in range(ns):
            for j in range(m):
                if m > 5 and j == m // 2:
                    continue
                x, z = P(1.8 + (i + .5) * (A - 2.4) / ns, .7 + (j + .5) * (Bw - 1.4) / m)
                if s.near_door(x, z, 3.0):
                    continue
                item(o, 'wtable', x, y, z, yaw)
        for b in np.arange(1.2, Bw - 1.0, 3.4):
            x, z = P(A - .35, b)
            item(o, 'plantpot', x, y, z, 0, hard=False)
    return f


def stalls(o, R, x0, x1, zw, zf, y, H, names, col=(.30, .22, .18), key_h=.62):
    """一排窗口：zw 是背后的墙，zf 是柜台外沿"""
    d = 1 if zf > zw else -1                                                  # 顾客在哪边
    n = len(names)
    w = (x1 - x0) / n
    a, b = sorted((zf - d * .7, zf))
    R.box(x0, y, a, x1, y + 1.05, b, WTILE, (.84, .82, .76))
    o.s.box('flat', ((x0 + x1) / 2, y + 1.08, zf - d * .35), (x1 - x0, .05, .8), 0, C=(.72, .73, .74, .2))
    o.solid(((x0 + x1) / 2, y + 1.3, zf - d * .35), (x1 - x0, 2.6, .7))
    a, b = sorted((zf - d * .5, zf - d * .2))
    R.box(x0, y + 2.35, a, x1, y + H, b, PAINT, col, bottom=True)
    for i, k in enumerate(names):
        x = x0 + w * (i + .5)
        sign(o, k, (x, y + min(2.72, H - .32), zf - d * .17), (0, d), key_h, w * .8)
        o.s.box('glow_warm', (x, y + 2.32, zf - d * .35), (w * .8, .05, .14), 0, bottom=True)
        R.lamp(x, y + 2.1, zf + d * .5, 6, WARM)
        R.lamp(x, y + 2.6, zf - d * 1.8, 6, COOL)
        for j in range(max(2, int(w / 1.5))):
            u = x0 + w * i + (j + .5) * w / max(2, int(w / 1.5))
            o.s.box('flat', (u, y + 1.16, zf - d * .35), (1.0, .12, .46), 0, C=((.62, .22, .08, .7), (.30, .42, .12, .7), (.72, .52, .20, .7), (.56, .14, .10, .7))[(i + j) % 4])
        o.s.box('glass', (x, y + 1.5, zf - d * .02), (w * .94, .7, .02), 0)
        o.s.box('flat', (x0 + w * i + .06, y + 1.7, zf - d * .35), (.12, 1.3, .3), 0, C=(.42, .27, .20, .3))
        if abs(zf - zw) > 2.4:
            o.solid((x, y + .95, zw + d * .45), (w * .86, 1.9, .8))
            o.s.box('flat', (x, y + .95, zw + d * .45), (w * .86, 1.8 if i % 2 else 1.0, .8), 0, C=(.62, .63, .64, .2))


def tables(o, r, y, dx=2.9, dz=2.7, key='table', skip=(), c=(1, 1, 1), yaw=0):
    n = 0
    m, k = int((r[2] - r[0]) / dx), int((r[3] - r[1]) / dz)
    for i in range(m):
        for j in range(k):
            x, z = r[0] + (i + .5) * (r[2] - r[0]) / m, r[1] + (j + .5) * (r[3] - r[1]) / k
            if any(q[0] < x < q[2] and q[1] < z < q[3] for q in skip):
                continue
            item(o, key, x, y, z, yaw, c)
            n += 1
    return n


def columns(o, R, xs, zs, y, H, w=.6, kind=PAINT, col=(.88, .87, .84)):
    for x in xs:
        for z in zs:
            R.box(x - w / 2, y, z - w / 2, x + w / 2, y + H, z + w / 2, kind, col, top=False)
            o.solid((x, y + H / 2, z), (w, H, w))
