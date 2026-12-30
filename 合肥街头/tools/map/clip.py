"""穿模检查：对着烘焙出来的几何逐类找互相穿插的东西。
烘焙时自动跑（bake.py 末尾），也能单独重跑最近一次的结果：python -X utf8 tools/map/clip.py
--check 用在回归里：任何一类超过 LIMIT 就返回 1。结果写到 reports/clip.json。"""
import json
import math
import os
import pickle
import sys
from collections import defaultdict
import numpy as np
from scipy.spatial import cKDTree

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TMP = os.path.join(ROOT, 'tools', 'map', 'clip_in.pkl')
OUT = os.path.join(ROOT, 'reports', 'clip.json')
# 允许的数量：都应该是 0；不是 0 的写明原因
LIMIT = {'楼压楼': 0, '楼压路': 0, '门墙架子压路': 0, '树干进墙': 0, '树冠进楼': 0, '树在路上': 0, '街具进墙': 0, '室内家具进墙': 0, '家具互相穿': 0, '街具互相穿': 0, '楼梯口被挡': 0, '车辆进墙': 0, '车辆互相穿': 0, '校园围墙缺口': 0, '竖面重叠闪烁': 0, '水平面重叠闪烁': 0, '看得见却没有碰撞的墙': 0}
# 物件的真实占地：宽(x) 高 深(z)，中心前移
DIM = {'bench': (1.6, .8, .5, 0), 'benchk': (1.6, .8, .5, 0), 'bin': (.6, 1.0, .4, 0), 'ubox1': (.9, 1.2, .5, 0), 'ubox2': (.9, 1.2, .5, 0), 'pbox': (.8, 1.2, .5, 0), 'scooter': (.5, 1.0, 1.5, 0), 'bike': (.4, 1.0, 1.5, 0), 'pcar0': (1.75, 1.4, 4.3, 0), 'pcar1': (1.75, 1.4, 4.3, 0), 'pcar2': (1.75, 1.4, 4.3, 0),
       'lampl': (.2, 3.2, .2, 0), 'lampg': (.2, 3.2, .2, 0), 'lampw': (.2, 5, .2, 0), 'ybar': (1.5, 1.0, .5, 0), 'lamp': (.24, 5, .24, 0), 'lampb': (.2, 3.5, .2, 0), 'epole': (.3, 7, .3, 0), 'bollard': (.16, .8, .16, 0), 'signp': (.12, 2.4, .12, 0), 'signr': (.12, 2.4, .12, 0), 'cone': (.35, .6, .35, 0), 'hoop': (.4, 2.5, .5, 0)}
INDOOR = ('bed', 'desk2', 'labbench', 'shelfb', 'locker', 'washer', 'vend', 'sofa', 'pingpong', 'tread', 'wrack', 'lectern', 'wtable', 'office', 'piano', 'easel', 'printer3d', 'xshelf', 'table', 'msofa', 'pouf', 'barstool', 'rtable', 'spin', 'rower')
CROWN = {'t_plane': 4.6, 't_camphor': 3.9, 't_osm': 1.55, 't_ginkgo': 2.5, 't_cherry': 2.9, 't_meta': 1.9, 't_cedar': 2.9, 't_palm': 1.5}


def fix(o, st, g, bld, road):
    """能自动修的先修掉：树干、车、摆件进了墙就拿掉（连碰撞一起），树冠伸进楼就缩小，重合的面往外挪 6 毫米"""
    K = 0
    for turn in range(5):
        R = audit(data(o, st, g, bld, road), True, geom=False)
        n = 0
        for nm in ('树干进墙', '树在路上', '街具进墙', '楼梯口被挡', '街具互相穿', '车辆进墙'):
            for q in R[nm]:
                k, x, z = (q[1], q[2], q[4]) if nm == '街具互相穿' else (q[0], q[1], q[3]) if nm == '车辆进墙' else (q[0], q[1], q[-1])
                if nm == '车辆进墙':
                    if k not in o.inst or -9 < q[2] < -1 and -100 < x < 120:           # 车库里的不自动拿：车位该重排，留给检查报出来
                        continue
                    print('      拿掉贴墙的车', q)
                L_ = o.inst[k]
                hit = [i for i, e in enumerate(L_) if abs(e[0] - x) < .06 and abs(e[2] - z) < .06]
                if not hit and nm == '街具互相穿':                         # 报的是前一件的位置
                    k, L_ = q[0], o.inst.get(q[0], [])
                    hit = [i for i, e in enumerate(L_) if abs(e[0] - x) < .06 and abs(e[2] - z) < .06]
                if not hit:
                    continue
                x, y, z = L_[hit[0]][:3]
                del L_[hit[0]]
                o.post[:] = [e for e in o.post if not (math.hypot(e[0] - x, e[2] - z) < .25 and abs(e[1] - y) < 2)]
                if k[:2] != 't_':                                   # 树没有盒子碰撞，别把旁边墙垛的删了
                  o.bx[:] = [e for e in o.bx if not (math.hypot(e[0] - x, e[2] - z) < .5 and abs(e[1] - y) < 2 and abs(max(e[3], e[5]) - max(DIM.get(k, (1, 1, 1))[:3:2])) < .5 and abs(min(e[3], e[5]) - min(DIM.get(k, (1, 1, 1))[:3:2])) < .5)]
                if k[:2] == 't_':
                    o.inst['pit'] = [e for e in o.inst['pit'] if math.hypot(e[0] - x, e[2] - z) > .4]
                    st.trees[:] = [e for e in st.trees if math.hypot(e[0] - x, e[1] - z) > .1]
                n += 1
        for k, x, z, r in R['树冠进楼']:
            for i, e in enumerate(o.inst[k]):
                if abs(e[0] - x) < .06 and abs(e[2] - z) < .06:
                    o.inst[k][i] = e[:4] + (e[4] * .82,) + tuple(e[5:])
                    n += 1
        K += n
        if not n:
            break
    m = 0
    for turn in range(6):
        Q = data(o, st, g, bld, road)['quads']
        ar = {}
        mv = set()
        for *_, i, j in coplanar(Q, None):
            si, sj = (np.linalg.norm(np.cross(Q[t][1][3] - Q[t][1][0], Q[t][1][1] - Q[t][1][0])) for t in (i, j))
            mv.add(i if si < sj else j)
        for t in mv:
            p = Q[t][1]
            nn = np.cross(p[3] - p[0], p[1] - p[0])
            p += (nn / np.linalg.norm(nn) * (.006 + .0011 * (t % 5))).astype(p.dtype)
        m += len(mv)
        if not mv:
            break
    print('      穿模自动修：摆件和树', K, '重合面', m)


def data(o, st, g, bld, road):
    q = []
    for (mat, _, _), b in o.s.b.items():
        if mat in ('ground', 'mark', 'wire', 'glass', 'shade', 'leaf'):
            continue
        for i, p in enumerate(b['p']):
            if len(p) == 4:
                c = b['c'][i][0]
                q.append((mat, p, tuple(np.round(c[:3], 2)) + tuple(np.round(np.asarray(b['uv2'][i][0]), 1)) + tuple(np.round(np.asarray(b['u0'][i][0])[:2], 1))))
    flat = [(m, p, i.reshape(-1, 3) - i.min()) for (m, _, _), b in o.s.b.items() if m in ('facade', 'flat', 'inner') for p, i in zip(b['p'], b['i']) if len(p) != 4 and np.ptp(p[:, 1]) < .01]
    return dict(inst=o.inst, soft=o.soft, ped=getattr(o, 'ped', []), bx=o.bx, col=[np.asarray(c, np.float32) for c in o.col], post=o.post, quads=q, flat=flat, bld=bld, road=road, trees=st.trees, slots=[(q[0], __import__('layout').GAR_Y, q[1], q[2]) for q in getattr(o, 'slots', ())], h=(g.x0, g.z0, g.h), close=list(getattr(__import__('layout'), 'CLOSE_OUT', ())))


def dump(*a):
    D = data(*a)
    pickle.dump(D, open(TMP, 'wb'))
    show(audit(D), 3)


class Ground:
    def __init__(s, x0, z0, h):
        s.x0, s.z0, s.h = x0, z0, h

    def __call__(s, x, z):
        x, z = np.asarray(x, float), np.asarray(z, float)
        i = np.clip((x - s.x0) / 4, 0, s.h.shape[1] - 1.001)
        j = np.clip((z - s.z0) / 4, 0, s.h.shape[0] - 1.001)
        a, b = i.astype(int), j.astype(int)
        u, v = i - a, j - b
        h = s.h
        return h[b, a] * (1 - u) * (1 - v) + h[b, a + 1] * u * (1 - v) + h[b + 1, a] * (1 - u) * v + h[b + 1, a + 1] * u * v


def rect(x, z, yaw, w, d):
    """yaw：物件的朝向（x 轴朝 (cos, -sin)）"""
    c, s = math.cos(yaw), math.sin(yaw)
    return np.array([(x + c * a * w / 2 + s * b * d / 2, z - s * a * w / 2 + c * b * d / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])


def seg_in(P, a, b):
    """线段 a-b 在凸四边形 P 里的那段长度"""
    t0, t1 = 0.0, 1.0
    d = b - a
    A = sum(P[i][0] * P[(i + 1) % 4][1] - P[(i + 1) % 4][0] * P[i][1] for i in range(4))
    for i in range(4):
        p, q = P[i], P[(i + 1) % 4]
        n = np.array([-(q[1] - p[1]), q[0] - p[0]]) * (1 if A > 0 else -1)
        e, f = n @ (a - p), n @ d
        if abs(f) < 1e-12:
            if e < 0:
                return 0.0
        elif f > 0:
            t0 = max(t0, -e / f)
        else:
            t1 = min(t1, -e / f)
    return max(0.0, t1 - t0) * float(np.hypot(*d))


def sat(P, Q):
    """两个凸四边形最浅的重叠深度，不重叠为 0"""
    m = 9.0
    for R in (P, Q):
        for i in range(4):
            e = R[(i + 1) % 4] - R[i]
            n = np.array([-e[1], e[0]]) / max(np.hypot(*e), 1e-9)
            a, b = P @ n, Q @ n
            m = min(m, min(a.max(), b.max()) - max(a.min(), b.min()))
            if m <= 0:
                return 0.0
    return float(m)


class Hash:
    def __init__(s, cell=6.0):
        s.c, s.d = cell, defaultdict(list)

    def add(s, x0, z0, x1, z1, v):
        for i in range(int(x0 // s.c), int(x1 // s.c) + 1):
            for j in range(int(z0 // s.c), int(z1 // s.c) + 1):
                s.d[(i, j)].append(v)

    def get(s, x0, z0, x1, z1):
        r = set()
        for i in range(int(x0 // s.c), int(x1 // s.c) + 1):
            for j in range(int(z0 // s.c), int(z1 // s.c) + 1):
                r.update(s.d.get((i, j), ()))
        return r


def coplanar(quads, seen):
    """同一平面、同一朝向、材质或颜色不同、又有重叠面积的四边形"""
    C = np.array([q[1] for q in quads], np.float64)
    n = np.cross(C[:, 3] - C[:, 0], C[:, 1] - C[:, 0])
    ln = np.linalg.norm(n, axis=1)
    ok = (ln > .02) & (C[:, :, 0].min(1) > -1186) & (C[:, :, 0].max(1) < 830) & (C[:, :, 2].min(1) > -334) & (C[:, :, 2].max(1) < 690)
    # 只管人看得见的高度：离地 30 米以内
    id_ = np.flatnonzero(ok)
    n = n[id_] / ln[id_, None]
    C = C[id_]
    d = (n * C.mean(1)).sum(1)
    grp = defaultdict(list)
    key = np.round(n * 200).astype(int)
    kd = np.floor(d / .006).astype(int)
    for i in range(len(id_)):
        for e in (0, 1):
            grp[(*key[i], kd[i] + e)].append(i)
    out, done = [], set()
    for g in grp.values():
        if len(g) < 2:
            continue
        N = n[g[0]]
        u = np.cross(N, (0, 1, 0)) if abs(N[1]) < .9 else np.array([1.0, 0, 0])
        u /= np.linalg.norm(u)
        v = np.cross(N, u)
        U, V = C[g] @ u, C[g] @ v
        a0, a1, b0, b1 = U.min(1), U.max(1), V.min(1), V.max(1)
        od = np.argsort(a0)
        act = []
        for k in od:
            act = [j for j in act if a1[j] > a0[k] + .03]
            for j in act:
                w, h = min(a1[j], a1[k]) - a0[k], min(b1[j], b1[k]) - max(b0[j], b0[k])
                if h <= .03 or w * h < .04 or abs(d[g[j]] - d[g[k]]) > .003:
                    continue
                x, y = sorted((g[j], g[k]))
                p, q = quads[id_[x]], quads[id_[y]]
                if (x, y) in done or (p[0] == q[0] and p[2] == q[2]):
                    continue
                # 斜放的四边形用包围盒会误报，量一下面积
                if any(ln[id_[t]] < .9 * (np.ptp(C[t] @ u) * np.ptp(C[t] @ v)) for t in (x, y)):
                    if sat(np.stack([C[x] @ u, C[x] @ v], 1), np.stack([C[y] @ u, C[y] @ v], 1)) < .03:
                        continue
                done.add((x, y))
                m = (C[x].mean(0) + C[y].mean(0)) / 2
                m = [(max(a0[j], a0[k]) + min(a1[j], a1[k])) / 2, (max(b0[j], b0[k]) + min(b1[j], b1[k])) / 2]
                pt = u * m[0] + v * m[1] + N * d[g[k]]
                out.append((abs(N[1]) > .9, pt, w * h, p[0], q[0], p[2][:3], q[2][:3], id_[x], id_[y]))
            act.append(k)
    return out


def audit(D, quiet=False, geom=True):
    import geo as G
    import layout as L
    g = Ground(*D['h'])
    R = {k: [] for k in LIMIT}
    r1 = lambda *a: tuple(round(float(x), 2) for x in a)
    B = [b for b in D['bld'] if b.get('fp') is not None]
    # ---- 楼和楼、楼和路 ----
    for i, a in enumerate(B):
        for b in B[i + 1:]:
            if math.dist(a['c'], b['c']) > 140 or a['y0'] > b['ytop'] - .5 or b['y0'] > a['ytop'] - .5:
                continue
            if a['name'] and b['name'] and (a['name'].startswith(b['name']) or b['name'].startswith(a['name'])):                # 裙楼上面的塔楼，本来就是一栋
                continue
            s = sum(abs(G.area(q)) for q in G.inter(G.grow([a['fp']], -.3), G.grow([b['fp']], -.3)))    # 0.6 米以内是接缝处故意咬合
            if s > .3:
                R['楼压楼'].append((a['name'], b['name'], round(s, 1), *r1(*G.inter([a['fp']], [b['fp']])[0][0])))
    road = [p for p in D['road']]
    for b in B:
        if b.get('top'):
            continue
        q = G.inter([b['fp']], road)
        s = sum(abs(G.area(p)) for p in q)
        if s > .5:
            R['楼压路'].append((b['name'], round(s, 1), *r1(*q[0][0])))
    # ---- 墙：竖直碰撞面、薄盒子 ----
    W, H = [], Hash()
    def wall(a, b, y0, y1):
        i = len(W)
        W.append((np.array(a, float), np.array(b, float), y0, y1))
        H.add(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]), i)
    for t in D['col']:
        if len(t) == 6 and abs(t[0, 0] - t[5, 0]) + abs(t[0, 2] - t[5, 2]) < 1e-3 and np.hypot(t[1, 0] - t[0, 0], t[1, 2] - t[0, 2]) > .05:
            wall(t[0, [0, 2]], t[1, [0, 2]], t[:, 1].min(), t[:, 1].max())
    for cx, cy, cz, ex, ey, ez, yaw in D['bx']:
        if min(ex, ez) <= .35 and max(ex, ez) > 1.0 and ey > 1.2 and max(ex, ez) < 200:
            c, s = math.cos(yaw), math.sin(yaw)
            u = (c * ex / 2, s * ex / 2) if ex > ez else (-s * ez / 2, c * ez / 2)
            wall((cx - u[0], cz - u[1]), (cx + u[0], cz + u[1]), cy - ey / 2, cy + ey / 2)
    fps = [b['fp'] for b in B] + [G.pos(h['p']) for h in L.HERO.values()]
    FM = G.Mask([p for p in fps])
    RM = G.Mask(road)

    def hits(P, y0, y1, tol=.06):
        Q = P.mean(0) + (P - P.mean(0)) * np.clip(1 - 2 * tol / np.maximum(np.ptp(P, 0).max(), .2), .2, 1)
        best = 0
        for i in H.get(*P.min(0), *P.max(0)):
            a, b, w0, w1 = W[i]
            if w1 < y0 + .08 or w0 > y1 - .08:
                continue
            best = max(best, seg_in(Q, a, b))
        return best
    CAR = (1.8, 1.45, 4.5)
    # ---- 门柱、墙、岗亭、架子、牌子压在车道上（KeiTat 2026-12-24 指出西门的墙和外卖架伸进了马路） ----
    # 不算：停着的车、贴着路中线的隔离栏、架空的、地图尽头的围挡；HDG 是活动中心前的广场（按路铺的石板），柱廊和石墩是真的；374,559 是环境楼门前的台阶；522.6,−177.5 是东校区北门门架内侧的柱子，本来就立在铺地上；一米以下的是门口台阶
    for cx, cy, cz, ex, ey, ez, yaw in D['bx']:
        y = float(g(cx, cz))
        if (round(ex, 1), round(ey, 1), round(ez, 1)) == (1.9, 1.3, .5) or max(ey, .1) < 1 and min(ex, ez) > 1 or ey < .4 or ey > 15 or cy - ey / 2 > y + 1.6 or cy + ey / 2 < y + .3 or max(ex, ez) > 40 or (abs(ex - CAR[0]) < .1 and abs(ez - CAR[2]) < .1) or min(ex, ez) < .25 and ey <= 1.41:
            continue
        if 655 < cx < 692 and 250 < cz < 312 or math.dist((cx, cz), (374, 559)) < 9 or math.dist((cx, cz), (522.6, -177.5)) < 1:
            continue
        c, s_ = math.cos(yaw), math.sin(yaw)
        u = np.linspace(-ex / 2 + .04, ex / 2 - .04, max(2, int(ex / .25) + 1))
        v = np.linspace(-ez / 2 + .04, ez / 2 - .04, max(2, int(ez / .25) + 1))
        P = np.array([(cx + c * a - s_ * b, cz + s_ * a + c * b) for a in u for b in v])
        r_ = float(RM(P).mean())
        if r_ > .3 and L.inplay(cx, cz):
            R['门墙架子压路'].append((round(ex, 1), round(ey, 1), round(ez, 1), *r1(cx, cz), round(r_, 2)))
    for q in D['post']:
        if RM([(q[0], q[2])])[0] and abs(q[1] - g(q[0], q[2])) < 1 and not (655 < q[0] < 692 and 250 < q[2] < 312):
            R['门墙架子压路'].append(('杆', *r1(q[0], q[2])))
    for q in D.get('ped', []):
        if RM([q])[0]:
            R['门墙架子压路'].append(('行人灯', *r1(*q)))
    # ---- 树 ----
    for k, v in D['inst'].items():
        if k not in CROWN:
            continue
        P = np.array([(q[0], q[2]) for q in v])
        on, inn = RM(P), FM(P)
        for q, r_, f in zip(v, on, inn):
            x, y, z, sc = q[0], q[1], q[2], q[4]
            if abs(y - g(x, z)) > 3:
                continue
            if r_ and abs(y - g(x, z) - .15) < .6 and not (k == 't_osm' and y > 100):
                if not any(math.dist((x, z), p) < 0 for p in ()):
                    R['树在路上'].append((k, *r1(x, z)))
            if hits(rect(x, z, 0, .4 * sc, .4 * sc), y + .3, y + 2.2) > 0 or f:
                R['树干进墙'].append((k, *r1(x, z)))
            else:
                rad = CROWN[k] * sc
                a = np.arange(16) * math.pi / 8
                in2 = FM(np.stack([x + np.cos(a) * rad * .72, z + np.sin(a) * rad * .72], 1))
                if in2.sum() >= 3:
                    R['树冠进楼'].append((k, *r1(x, z), round(rad, 1)))
    # ---- 摆件 ----
    sz = {}
    try:
        from rooms import SIZE
        sz = dict(SIZE)
    except Exception:
        pass
    boxes = {'街具': [], '室内': []}
    for k, v in D['inst'].items():
        ind = k in INDOOR
        if ind and k in sz:
            e = sz[k]
            e = (e[0] * .92, e[1], e[2] * .92)
        elif k in DIM:
            e = DIM[k][:3]
        else:
            continue
        for q in v:
            x, y, z, yaw = q[:4]
            s = q[4] if k != 'hedge' else 1
            P = rect(x, z, yaw, e[0] * s, e[2] * s)
            boxes['室内' if ind or (k == 'bench' and FM([(x, z)])[0]) else '街具'].append((k, P, y, y + e[1], x, z))
            if hits(P, y + .1, y + e[1]) > .12:
                R['室内家具进墙' if ind else '街具进墙'].append((k, *r1(x, y, z)))
    for nm, bs in boxes.items():
        hh = Hash(4.0)
        for i, b in enumerate(bs):
            for j in hh.get(*b[1].min(0), *b[1].max(0)):
                c = bs[j]
                if c[2] < b[3] - .1 and b[2] < c[3] - .1:
                    if {b[0], c[0]} <= {'bike', 'scooter'}:
                        dep = .30          # 自行车棚里车把挨着车把是正常的
                    else:
                        dep = .10
                    if sat(b[1], c[1]) > dep:
                        R['家具互相穿' if nm == '室内' else '街具互相穿'].append((b[0], c[0], *r1(b[4], b[2], b[5])))
            hh.add(*b[1].min(0), *b[1].max(0), i)
    # ---- 停着的车、玩家的车位：对所有实心块（柱子、电梯井、岗亭……）、墙和别的车 ----
    # 0.19.0 以前只拿薄墙去比，厚的方块（车库电梯井）漏了；空车位会刷出玩家的车，也一起查
    V = [(k, *q[:4]) for k, v in D['inst'].items() if k.startswith('pcar') for q in v] + [('车位', *q) for q in D.get('slots', ())]
    BX = Hash()
    for i, (cx, cy, cz, ex, ey, ez, yaw) in enumerate(D['bx']):
        if ey > .5 and max(ex, ez) < 60:
            r = math.hypot(ex, ez) / 2
            BX.add(cx - r, cz - r, cx + r, cz + r, i)
    PX = Hash()
    for i, q in enumerate(D['post']):
        PX.add(q[0] - q[3], q[2] - q[3], q[0] + q[3], q[2] + q[3], i)
    vh = Hash()
    for i, (k, x, y, z, yaw) in enumerate(V):
        P = rect(x, z, yaw, CAR[0], CAR[2])
        lo, hi = P.min(0), P.max(0)
        why = None
        if hits(P, y + .3, y + 1.3) > .12:
            why = '墙'
        for j in BX.get(*lo, *hi):
            cx, cy, cz, ex, ey, ez, yw = D['bx'][j]
            own = math.hypot(cx - x, cz - z) < .3 and abs(ex - CAR[0]) < .1 and abs(ez - CAR[2]) < .1
            if own or cy + ey / 2 < y + .35 or cy - ey / 2 > y + 1.3:
                continue
            if sat(P, rect(cx, cz, -yw, ex, ez)) > .06:
                why = '实心块 %.1f×%.1f' % (ex, ez)
        for j in PX.get(*lo, *hi):
            q = D['post'][j]
            if q[1] < y + 1.2 and q[1] + q[4] > y + .4 and sat(P, rect(q[0], q[2], 0, 1.6 * q[3], 1.6 * q[3])) > .05:
                why = '柱 %.2f' % q[3]
        if why:
            R['车辆进墙'].append((k, *r1(x, y, z), why))
        for j in vh.get(*lo, *hi):
            c = V[j]
            if abs(c[2] - y) < 1.4 and sat(P, rect(c[1], c[3], c[4], CAR[0], CAR[2])) > .06:
                R['车辆互相穿'].append((k, c[0], *r1(x, y, z)))
        vh.add(*lo, *hi, i)
    # ---- 楼梯口 ----
    furn = Hash(4.0)
    allb = boxes['室内'] + boxes['街具']
    for i, b in enumerate(allb):
        furn.add(*b[1].min(0), *b[1].max(0), i)
    for t in D['col']:
        if len(t) == 6 and np.ptp(t[:, 1]) > 1.0 and abs(t[0, 1] - t[1, 1]) + abs(t[0, 1] - t[2, 1]) > .8 and np.hypot(t[0, 0] - t[5, 0], t[0, 2] - t[5, 2]) > .3:
            n = np.cross(t[1] - t[0], t[2] - t[0])
            if abs(n[1]) < .3 * np.linalg.norm(n):
                continue
            q = np.unique(np.round(t, 2), axis=0)
            for yy, sg in ((q[:, 1].min(), -1), (q[:, 1].max(), 1)):
                e = q[abs(q[:, 1] - yy) < .06]
                if len(e) < 2:
                    continue
                a, b = e[0, [0, 2]], e[-1, [0, 2]]
                w = np.hypot(*(b - a))
                if w < .5 or w > 6:
                    continue
                m = (a + b) / 2
                o_ = m - q[:, [0, 2]].mean(0)
                o_ /= max(np.hypot(*o_), 1e-6)
                P = rect(*(m + o_ * .55), math.atan2(-(b - a)[1], (b - a)[0]), w * .7, .8)
                for i in furn.get(*P.min(0), *P.max(0)):
                    c = allb[i]
                    if c[2] < yy + 1.6 and c[3] > yy + .25 and sat(P, c[1]) > .1:
                        R['楼梯口被挡'].append((c[0], *r1(c[4], yy, c[5])))
    # ---- 重叠面 ----
    if not geom:
        return R
    for hz, pt, s, m0, m1, c0, c1, *_ in coplanar(D['quads'], g):
        R['水平面重叠闪烁' if hz else '竖面重叠闪烁'].append((m0, m1, round(float(s), 2), *r1(*pt), tuple(map(float, c0)), tuple(map(float, c1))))
    # ---- 有墙没碰撞 ----
    P_ = [(x, z) for x, y, z, r, h in D['post']]
    pt = [np.array(P_)]
    pr = [np.array([r for x, y, z, r, h in D['post']])]
    py = [np.array([(y - .3, y + h) for x, y, z, r, h in D['post']])]
    for a, b, y0, y1 in W:
        n = max(1, math.ceil(np.hypot(*(b - a)) / .3))
        pt.append(a + (b - a) * (np.arange(n + 1) / n)[:, None])
        pr.append(np.zeros(n + 1))
        py.append(np.tile((y0, y1), (n + 1, 1)))
    for cx, cy, cz, ex, ey, ez, yaw in D['bx']:
        if max(ex, ez) > 120:
            continue
        nx, nz = max(1, math.ceil(ex / .4)), max(1, math.ceil(ez / .4))
        U, V = np.meshgrid((np.arange(nx + 1) / nx - .5) * ex, (np.arange(nz + 1) / nz - .5) * ez)
        U, V = U.ravel(), V.ravel()
        c, s = math.cos(yaw), math.sin(yaw)
        pt.append(np.stack([cx + U * c - V * s, cz + U * s + V * c], 1))
        pr.append(np.zeros(len(U)))
        py.append(np.tile((cy - ey / 2, cy + ey / 2), (len(U), 1)))
    for t in D['col']:                                               # 台阶的斜面：斜面底下算挡住了
        if len(t) == 6 and .3 < np.ptp(t[:, 1]) < 8 and np.ptp(t[:, 0]) + np.ptp(t[:, 2]) < 40:
            U, V = np.meshgrid(np.linspace(0, 1, 16), np.linspace(0, 1, 16))
            q = t[0] * ((1 - U) * (1 - V))[..., None] + t[1] * (U * (1 - V))[..., None] + t[2] * (U * V)[..., None] + t[5] * ((1 - U) * V)[..., None]
            q = q.reshape(-1, 3)
            pt.append(q[:, [0, 2]])
            pr.append(np.zeros(len(q)))
            py.append(np.stack([q[:, 1] - 1.5, q[:, 1] + .9], 1))
    pt, pr, py = np.concatenate(pt), np.concatenate(pr), np.concatenate(py)
    kd = cKDTree(pt)
    cand = []
    for mat, p, _ in D['quads']:
        if mat not in ('facade', 'shop', 'inner', 'flat'):
            continue
        e = p[1] - p[0]
        w = math.hypot(e[0], e[2])
        if w < .7 or np.ptp(p[:, 1]) < 1.5 or abs(e[1]) > .05:
            continue
        m = p.mean(0)
        if not L.inplay(m[0], m[2], -1):
            continue
        y = float(g(m[0], m[2])) + .15
        if p[:, 1].min() > y + 1.0 or p[:, 1].max() < y + 1.3:
            continue
        cand.append((m[0], m[2], y + 1.1, mat))
    if cand:
        q = np.array([c[:2] for c in cand])
        for c, near in zip(cand, kd.query_ball_point(q, .75)):
            near = np.array(near, int)
            if not len(near) or not ((py[near, 0] < c[2]) & (py[near, 1] > c[2] - .3)).any():
                R['看得见却没有碰撞的墙'].append((c[3], *r1(c[0], c[1])))
    if not quiet:
        import walls
        R['校园围墙缺口'] = walls.gaps(D)
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        json.dump({k: dict(n=len(v), at=v[:400]) for k, v in R.items()}, open(OUT, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    return R


def show(R, n=8):
    for k, v in R.items():
        print('  %-14s %5d' % (k, len(v)), v[:n] if v else '')


if __name__ == '__main__':
    if '--check' in sys.argv:                 # 回归：读上次烘焙时查出来的数
        r = json.load(open(OUT, encoding='utf8'))
        bad = {k: r[k]['n'] for k in LIMIT if r[k]['n'] > LIMIT[k]}
        print('穿模检查', '通过' if not bad else '不通过 %s' % bad)
        sys.exit(1 if bad else 0)
    show(audit(pickle.load(open(TMP, 'rb'))))
