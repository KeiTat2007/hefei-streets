"""补的车流路线（0.21.0）：校外原来没车的路，和校内偶尔过的车。全是首尾相接的圈，车不会凭空出现或消失：
地图尽头有水马和绕行牌，车在牌子前掉头。
路线项：(路, 方向, 偏移) 或 (路, 方向, 偏移, 掉头点)：开到掉头点附近转到下一项（通常是同一条路的对向）。偏移向右为正。"""
import math
import numpy as np
from scipy.spatial import cKDTree
import geo as G
import layout as L

R = L.ROADS
PUBLIC = {'HN', 'HS', 'FX', 'FN', 'JW', 'JE', 'CY', 'E2', 'E3', 'thn', 'thw', 'sss', 'jzw', 'jze', 'TH', 'TE', 'ZW', 'ZE'}
VC = 5.2                       # 校内限速，米/秒（约 19 公里/小时）

# 黄山路东段、宿松路、太湖路：一大圈，两条车道
BIG = lambda n, u, t, h: [('HS', 1, u), ('sss', 1, t), ('thn', -1, h, (226, 668)), ('thn', 1, h), ('sss', -1, t), ('HN', 1, n, (531, -295))]
# 肥西路南段：槽郢路口左转往南，绕行牌前掉头，再往北回黄山路
SOUTH = [('HS', 1, 5.1), ('JW', 1, 4.8), ('CY', -1, 2.6), ('FX', 1, 4.6, (-349, 137)), ('FX', -1, 4.6)]
# 校内：北门进、西门出；东区北门进、东门出。只走主路，不进步行街、小路、广场
CAMPUS = [
    [('HS', 1, 5.1), ('NG', 1, 1.6), ('KX', -1, 2.3), ('FX', -1, 4.6)],
    [('HS', 1, 5.1), ('NG', 1, 1.6), ('EL', 1, 1.6), ('KX', -1, 2.3), ('FX', -1, 4.6)],
    [('HS', 1, 1.7), ('bml', -1, 1.8), ('tsl', 1, 1.6), ('hzl', -1, 1.5), ('gmr', 1, 1.5), ('rzn', 1, 1.6), ('zxl', -1, 1.6), ('dsl', 1, 1.6), ('sss', 1, 5.4), ('thn', -1, 7.4, (226, 668)), ('thn', 1, 7.4), ('sss', -1, 5.4), ('HN', 1, -1.7, (531, -295))],
    [('HS', 1, 1.7), ('bml', -1, 1.8), ('tsl', 1, 1.6), ('rzn', -1, 1.6), ('yqn', 1, 1.8), ('spl', 1, 1.9), ('zxl', -1, 1.6), ('dsl', 1, 1.6), ('sss', 1, 5.4), ('thn', -1, 7.4, (226, 668)), ('thn', 1, 7.4), ('sss', -1, 5.4), ('HN', 1, -1.7, (531, -295))],
]

# 0.23.0 西校区四周：黄山路西段、合作化南路、太湖路、肥西路，里外各一圈
WEST = [[('HN', 1, 1.7), ('ZW', 1, 0.0), ('TH', 1, 5.0), ('FX', -1, 4.6)], [('HS', 1, 5.1), ('FX', 1, 4.6), ('TH', -1, 5.0), ('ZE', 1, 0.0)]]
# 西校区里面：北门进，东门或南门出（西边只有关着的后勤门）
CAMPUS += [
    [('HS', 1, 5.1), ('wjw', 1, 0.0), ('wjs', 1, 1.7), ('wlx', 1, 1.7), ('FX', 1, 4.6), ('TH', -1, 5.0), ('ZE', 1, 3.4)],
    [('HS', 1, 5.1), ('wjw', 1, 0.0), ('wjs', 1, 1.7), ('wlx', 1, 1.7), ('whd', 1, 1.5), ('whn', 1, 1.5), ('wt1', 1, 1.7), ('TH', -1, 5.0), ('ZE', 1, 3.4)],
    [('HS', 1, 5.1), ('wjw', 1, 0.0), ('whc', -1, 1.3), ('whx', 1, 1.5), ('whn', -1, 1.5), ('wt1', 1, 1.7), ('TH', -1, 5.0), ('ZE', 1, 3.4)],
]


def line(k, d, off):
    q = G.shift(R[k]['line'], off * d)
    return np.array(G.resample(q if d > 0 else q[::-1], .5))


def build(route, stops):
    n = len(route)
    A = [line(*q[:3]) for q in route]
    cut = []
    for i in range(n):
        B = A[(i + 1) % n]
        if len(route[i]) > 3:                                  # 掉头
            u = np.array(route[i][3], float)
            cut.append((int(np.argmin(np.hypot(*(A[i] - u).T))), int(np.argmin(np.hypot(*(B - u).T))), 0, 0))
            continue
        d, j = cKDTree(B).query(A[i])
        a = int(np.argmin(d))
        w, w2 = sorted((R[route[i][0]]['w'], R[route[(i + 1) % n][0]]['w']))
        r = 13 if w > 9.5 else 9 if w2 > 12 else 7.5
        cut.append((a, int(j[a]), r, r))
    pts, meta, cap = [], [], []
    for i in range(n):
        k, d, off = route[i][:3]
        a, b = cut[i - 1][1] + int(cut[i - 1][3] / .5), cut[i][0] - int(cut[i][2] / .5)
        assert b > a, ('路线走不通', route[i], a, b, [q[0] for q in route])
        seg = A[i][a:b:4]
        base = len(pts)
        pts += [tuple(q) for q in seg]
        vc = 0 if k in PUBLIC else VC
        cap += [vc] * len(seg)
        for v, j, ph in stops.get((k, d), []):
            (x, z), t = G.at(R[k]['line'], v)
            q = (x - t[1] * off * d, z + t[0] * off * d)
            dd = np.hypot(*(seg - np.array(q)).T)
            m = int(np.argmin(dd))
            if dd[m] < 5:
                meta.append((base + m, j, ph))
        B = A[(i + 1) % n]
        p0, p2 = A[i][b], B[min(cut[i][1] + int(cut[i][3] / .5), len(B) - 1)]
        if len(route[i]) > 3:                                  # 半圆
            c, t = (p0 + p2) / 2, A[i][b] - A[i][b - 4]
            t = t / np.hypot(*t)
            h = (p2 - p0) / 2
            m = max(6, int(np.hypot(*h) * math.pi / 1.6))
            for q in range(1, m):
                f = math.pi * q / m
                pts.append(tuple(c - h * math.cos(f) + t * np.hypot(*h) * math.sin(f)))
                cap.append(4.0)
            continue
        p1 = (A[i][cut[i][0]] + B[cut[i][1]]) / 2
        m = max(4, int((math.dist(p0, p1) + math.dist(p1, p2)) / 2))
        for q in range(1, m):
            f = q / m
            pts.append(tuple((1 - f) ** 2 * p0 + 2 * f * (1 - f) * p1 + f * f * p2))
            cap.append(vc and VC)
    return dict(p=[(round(float(a), 2), round(float(b), 2)) for a, b in pts], stop=meta, v=cap)


def extra(stops):
    """校外的在前，校内的在后（cam=1）"""
    out = [dict(build(q, stops), cam=0) for q in (BIG(-5.1, -5.1, 2.2, 4.3), BIG(-1.7, -1.7, 5.4, 7.4), SOUTH, *WEST)]
    return out + [dict(build(q, stops), cam=1) for q in CAMPUS]


def far():
    """水马外面看得见、走不到的那一截：几辆只有样子的车来回开（far_cars.gd）。只做中间没有隔离带的路，
    黄山路、金寨路外段中间有护栏或桥墩，车没有地方掉头，不做。每个点 (x, z, 限速)"""
    out = []
    for k, v, d in L.CLOSE_OUT:
        ln = R[k]['line']
        n = G.cum(ln)[-1]
        a, b = (v + 16, n - 8) if d > 0 else (v - 16, 8)
        if k not in ('FX', 'FN', 'sss') or abs(b - a) < 60 or (b - a) * d < 0:
            continue
        w = R[k]['w'] / 4
        go = [(G.at(ln, u), d) for u in np.arange(a, b, 2.0 * d)]
        P = [(q[0] - t[1] * w * d, q[1] + t[0] * w * d, 9.0) for (q, t), _ in go]                      # 靠右往外开
        Q = [(q[0] + t[1] * w * d, q[1] - t[0] * w * d, 9.0) for (q, t), _ in go][::-1]                # 对向开回来

        def turn(p, q, s):
            p, q = np.array(p[:2]), np.array(q[:2])
            c, h = (p + q) / 2, (q - p) / 2
            t = np.array((-h[1], h[0])) / np.hypot(*h)
            t = t if t @ s > 0 else -t
            return [(*(c - h * math.cos(f) + t * np.hypot(*h) * math.sin(f)), 4.0) for f in np.linspace(0, math.pi, 12)[1:-1]]
        e, s = np.array(P[-1][:2]) - np.array(P[-3][:2]), np.array(Q[-1][:2]) - np.array(Q[-3][:2])
        out.append([[round(float(x), 2) for x in q] for q in P + turn(P[-1], Q[0], e) + Q + turn(Q[-1], P[0], s)])
    return out


if __name__ == '__main__':                                     # 拿上次生成的地图核对：车身会不会蹭到固定的东西
    import pickle
    import clip as C
    D = pickle.load(open(C.TMP, 'rb'))
    g = C.Ground(*D['h'])
    soft = D.get('soft', ())
    ob = []
    for b in D['bx']:
        if b in soft:
            continue
        y = float(g(b[0], b[2]))
        if b[1] - b[4] / 2 < y + 1.6 and b[1] + b[4] / 2 > y + .35:
            cs, sn = math.cos(b[6]), math.sin(b[6])
            for u in np.linspace(-.5, .5, max(2, int(b[3] / .5))):
                for v in np.linspace(-.5, .5, max(2, int(b[5] / .5))):
                    ob.append((b[0] + cs * u * b[3] - sn * v * b[5], b[2] + sn * u * b[3] + cs * v * b[5]))
    ob += [(q[0], q[2]) for q in D['post'] if q not in soft]
    for c in D['col']:
        T = np.asarray(c).reshape(-1, 3, 3)
        lo, hi = T[:, :, 1].min(1), T[:, :, 1].max(1)
        m = T.mean(1)
        y = g(m[:, 0], m[:, 2])
        for t in T[(hi - lo > .5) & (lo < y + 1.6) & (hi > y + .35)]:
            a = t[0][[0, 2]]
            e = max((t[1][[0, 2]], t[2][[0, 2]]), key=lambda q: math.dist(a, q))
            ob += [tuple(a + (e - a) * f) for f in np.linspace(0, 1, max(2, int(math.dist(a, e) / .5)))]
    T = cKDTree(np.array(ob))
    for l in extra({}):
        p = np.array(l['p'])
        d = np.roll(p, -1, 0) - np.roll(p, 1, 0)
        d /= np.hypot(*d.T)[:, None]
        hit = []
        for q, t in zip(p, d):
            for o in T.query_ball_point(q, 3.2):
                r = T.data[o] - q
                if abs(r @ t) < 2.4 and abs(r[0] * t[1] - r[1] * t[0]) < 1.15:
                    hit.append((round(q[0]), round(q[1])))
                    break
        k = np.abs(np.diff(np.unwrap(np.arctan2(d[:, 1], d[:, 0])))) / np.maximum(.3, np.hypot(*np.diff(p, axis=0).T))
        w = [(round(p[i][0]), round(p[i][1]), round(1 / k[i], 1)) for i in np.where(k > 1 / 5.0)[0]]
        print('校内' if l['cam'] else '校外', '长', round(G.cum([tuple(q) for q in p])[-1]), '蹭到', len(hit), sorted(set(hit))[:14], '急弯', w[:8])
