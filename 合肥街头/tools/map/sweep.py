"""虚拟墙检查：在每一条能开车的路面上，用车身大小的盒子去碰全部碰撞体，
把挡住车的地方找出来，再看那里有没有看得见的东西。
烘焙后单独跑：python -X utf8 tools/map/sweep.py   （--check：有看不见的墙就返回 1）"""
import json
import math
import os
import pickle
import sys
from collections import defaultdict
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clip
import geo as G
import layout as L

NAME = {}
STEP, R = .75, .95                     # 采样间距；车的半宽
LO, HI = .40, 1.55                     # 离地多高算车身
OUT = os.path.join(clip.ROOT, 'reports', 'sweep.json')


def tri_hits(P, T, lo, hi, r):
    """每个采样点 P(x,z) 的圆柱 (r, lo..hi) 碰不碰得到竖向三角形 T(n,3,3)：按切片后线段到点的距离算"""
    hit = np.full(len(P), -1)
    cell = 4.0
    B = defaultdict(list)
    for i, (x, z) in enumerate(P):
        B[int(x // cell), int(z // cell)].append(i)
    nn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    ll = np.linalg.norm(nn, axis=1)
    tl, th = T.min(1), T.max(1)
    keep = (ll > 1e-9) & (np.abs(nn[:, 1]) <= .7 * ll) & (th[:, 1] > lo.min()) & (tl[:, 1] < hi.max())      # 平的是地面、楼板
    # 附近一个采样点都没有的面先筛掉，省时间
    o = P.min(0) - 2
    occ = np.zeros(tuple(np.ceil(P.max(0) + 2 - o).astype(int) + 1), np.int32)
    np.add.at(occ, tuple((P - o).astype(int).T), 1)
    sa = np.pad(occ.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    f = lambda v, ax, up: np.clip(np.floor(v - o[ax]).astype(int) + up, 0, sa.shape[ax] - 1)
    a0, a1, b0, b1 = f(tl[:, 0] - r, 0, 0), f(th[:, 0] + r, 0, 1), f(tl[:, 2] - r, 1, 0), f(th[:, 2] + r, 1, 1)
    keep &= sa[a1, b1] - sa[a0, b1] - sa[a1, b0] + sa[a0, b0] > 0
    print('  竖面', int(keep.sum()), '/', len(T), flush=True)
    for t in np.where(keep)[0]:
        tr, a, b = T[t], tl[t], th[t]
        y0, y1 = a[1], b[1]
        ids = [i for u in range(int((a[0] - r) // cell), int((b[0] + r) // cell) + 1) for v in range(int((a[2] - r) // cell), int((b[2] + r) // cell) + 1) for i in B.get((u, v), ())]
        if not ids:
            continue
        ids = np.array(ids)
        ids = ids[(lo[ids] < y1) & (hi[ids] > y0) & (hit[ids] < 0)]
        if not len(ids):
            continue
        # 车身中段高度的切线
        for f in (.15, .5, .85):
            h = lo[ids] * (1 - f) + hi[ids] * f
            seg = np.full((len(ids), 2, 2), np.nan)
            k = np.zeros(len(ids), int)
            for p, q in ((tr[0], tr[1]), (tr[1], tr[2]), (tr[2], tr[0])):
                if abs(q[1] - p[1]) < 1e-6:
                    continue
                s = (h - p[1]) / (q[1] - p[1])
                ok = (s >= 0) & (s <= 1) & (k < 2)
                w = np.stack([p[0] + (q[0] - p[0]) * s, p[2] + (q[2] - p[2]) * s], 1)
                seg[np.where(ok)[0], k[ok]] = w[ok]
                k[ok] += 1
            ok = k == 2
            if not ok.any():
                continue
            A, Bq, C = seg[ok, 0], seg[ok, 1], P[ids[ok]]
            d = Bq - A
            u = np.clip(((C - A) * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0, 1)
            near = np.linalg.norm(C - A - d * u[:, None], axis=1) < r
            hit[ids[ok][near]] = t
    return hit


def boxes_hit(P, bx, lo, hi, r):
    hit = np.full(len(P), -1)
    tree = cKDTree(P)
    for i, b in enumerate(bx):
        c, e, yw = b[:3], b[3:6], b[6]
        m = np.array(tree.query_ball_point((c[0], c[2]), math.hypot(e[0], e[2]) / 2 + r), int)
        m = np.sort(m[(lo[m] < c[1] + e[1] / 2) & (hi[m] > c[1] - e[1] / 2)])
        if not len(m):
            continue
        q = P[m] - (c[0], c[2])
        cs, sn = math.cos(yw), math.sin(yw)
        u, v = q[:, 0] * cs + q[:, 1] * sn, -q[:, 0] * sn + q[:, 1] * cs
        d = np.hypot(np.maximum(np.abs(u) - e[0] / 2, 0), np.maximum(np.abs(v) - e[2] / 2, 0))
        hit[m[d < r]] = i
    return hit


def air():
    """bake.py 里四周的空气墙"""
    return [tuple(q) for q in L.air_walls()]


def run():
    D = pickle.load(open(clip.TMP, 'rb'))
    g = clip.Ground(*D['h'])
    pts, tag = [], []
    gy = type('g', (), dict(y1=staticmethod(lambda x, z: float(g(x, z)))))
    rx = (L.GAR_RAMP[0] + L.GAR_RAMP[1]) / 2
    prof = {'PASS': (G.cum(L.PASS_Q), L.pass_prof(gy)), 'RAMP': (np.array(L.RAMP_Z) - L.GAR_RAMP[2], L.ramp_y(gy))}      # 有自己路面高度的两条
    NAME.update({'PASS': ('下穿通道', 8.6), 'RAMP': ('车库坡道', L.GAR_RAMP[1] - L.GAR_RAMP[0]), **{k: (v['name'], v['w']) for k, v in L.ROADS.items()}})
    lines = [('PASS', L.PASS_Q, 8.6), ('RAMP', [(rx, L.GAR_RAMP[2]), (rx, L.GAR_RAMP[3])], 6.8)] + [(k, v['line'], v['w']) for k, v in L.ROADS.items()]
    seen = set()
    for k, ln, w in lines:
        q, c = np.array(ln, float), G.cum(ln)
        N = max(1, int((w - 2 * R - .3) / 2 / STEP))
        ss = np.arange(0, c[-1], STEP)
        i = np.clip(np.searchsorted(c, ss, side='right') - 1, 0, len(q) - 2)
        t = (q[i + 1] - q[i]) / np.maximum(c[i + 1] - c[i], 1e-9)[:, None]
        m = q[i] + t * (ss - c[i])[:, None]
        for j in range(-N, N + 1):
            A = m + np.stack([-t[:, 1], t[:, 0]], 1) * j * STEP
            ok = np.zeros(len(A), bool)
            for a, b, c_, d in L.PLAYS:
                ok |= (A[:, 0] > a - 1) & (A[:, 0] < c_ + 1) & (A[:, 1] > b - 1) & (A[:, 1] < d + 1)
            for ck, cv, way in D['close']:                          # 水马外面那一截开不到，到下一处水马为止
                if ck == k:
                    nx = [v * way for q_, v, w_ in D['close'] if q_ == k and w_ == -way and v * way > cv * way]
                    ok &= ~((ss * way > cv * way + .8) & (ss * way < (min(nx) if nx else np.inf)))
            if k not in prof:
                ok &= ~G.inside(L.HOLES[:3], A)
            for u in np.where(ok)[0]:
                h = (round(A[u, 0] / .5), round(A[u, 1] / .5)) + ((k,) if k in prof else ())
                if h not in seen:
                    seen.add(h)
                    pts.append(tuple(A[u]))
                    tag.append((k, float(ss[u]), j * STEP))
    rd = {}
    for (a, t) in zip(pts, tag):                                    # 给游戏里的检查用：每条路开得到的那几段
        rd.setdefault(t[0], set()).add(round(t[1], 2))
    P = np.array(pts)
    y = g(P[:, 0], P[:, 1])
    # 下穿通道和车库坡道：用它们自己的路面高度
    for i, t in enumerate(tag):
        if t[0] in prof:
            y[i] = np.interp(t[1], *prof[t[0]])
    lo, hi = y + LO, y + HI
    soft = D.get('soft', ())                                  # 树篱、路灯、护栏：车能压过去或撞倒，不算挡路
    bx = [q for q in D['bx'] if q not in soft] + air()
    post = [(a, b + h / 2, c, 2 * r, h, 2 * r, 0) for a, b, c, r, h in D['post'] if (a, b, c, r, h) not in soft]
    hb, hp = boxes_hit(P, bx, lo, hi, R), boxes_hit(P, post, lo, hi, R)
    T = np.concatenate([c.reshape(-1, 3, 3) for c in D['col']])
    ht = tri_hits(P, T, lo, hi, R)
    # 看得见的面
    V = np.concatenate([q[1].reshape(-1, 4, 3) for q in D['quads']])
    c0, c1 = V.min(1), V.max(1)
    q = c1[:, 1] - c0[:, 1] > .25
    c0, c1 = c0[q], c1[q]
    q = np.lexsort((c0[:, 0], c1[:, 0] - c0[:, 0] > 6))                   # 窄的在前、按 x 排好，查的时候只看附近一条
    c0, c1 = c0[q], c1[q]
    nb = int((c1[:, 0] - c0[:, 0] <= 6).sum())
    inst = np.array([(e[0], e[1], e[2]) for k, v in D['inst'].items() for e in v if k not in ('grass', 'litter')])
    irad = np.array([3.6 if k.startswith('pcar') or k == 'hoop' else 2.6 for k, v in D['inst'].items() for e in v if k not in ('grass', 'litter')])
    tb = np.array([(q[0], q[2]) for q in D['post'] if q[4] < 1.2 and q[3] > .2]).reshape(-1, 2)            # 石墩一类又矮又粗的，面拆得碎，单独认
    res = []
    for i in np.where((hb >= 0) | (hp >= 0) | (ht >= 0))[0]:
        x, z = P[i]
        r = R + .35
        see = False
        for u, v in ((np.searchsorted(c0[:nb, 0], x - r - 6), np.searchsorted(c0[:nb, 0], x + r)), (nb, len(c0))):
            a, b = c0[u:v], c1[u:v]
            see = see or bool(((a[:, 0] < x + r) & (b[:, 0] > x - r) & (a[:, 2] < z + r) & (b[:, 2] > z - r) & (b[:, 1] > lo[i]) & (a[:, 1] < hi[i])).any())
        see = see or bool((np.hypot(inst[:, 0] - x, inst[:, 2] - z) < irad).any()) or bool(((np.abs(tb - (x, z)) < R + .6).all(1)).any())
        kind = '空气墙' if hb[i] >= len(bx) - len(air()) else '盒' if hb[i] >= 0 else '柱' if hp[i] >= 0 else '墙面'
        what = [round(float(v), 1) for v in (bx[hb[i]] if hb[i] >= 0 else post[hp[i]] if hp[i] >= 0 else np.concatenate([T[ht[i]].min(0), T[ht[i]].max(0)]))]
        res.append(dict(road=tag[i][0], name=NAME[tag[i][0]][0], s=round(tag[i][1], 1), off=tag[i][2], x=round(float(x), 1), z=round(float(z), 1), kind=kind, what=what, see=see))
    # 聚成一处一处
    print('  碰到的点', len(res), flush=True)
    XZ = np.array([(q['x'], q['z']) for q in res]).reshape(-1, 2)
    out, used = [], set()
    for i, a in enumerate(res):
        if i in used:
            continue
        grp, st = [], [i]
        used.add(i)
        while st:
            k = st.pop()
            grp.append(res[k])
            for m_ in np.flatnonzero((np.abs(XZ - XZ[k]) < 2.2).all(1)).tolist():
                b = res[m_]
                if m_ not in used and b['see'] == a['see'] and abs(b['x'] - res[k]['x']) < 2.2 and abs(b['z'] - res[k]['z']) < 2.2:
                    used.add(m_)
                    st.append(m_)
        o = [q['off'] for q in grp]
        w = NAME[grp[0]['road']][1]
        out.append(dict(see=a['see'], road=a['road'], name=a['name'], x=round(float(np.mean([q['x'] for q in grp])), 1), z=round(float(np.mean([q['z'] for q in grp])), 1), n=len(grp), full=max(o) - min(o) >= w - 2 * R - 2.2, kinds=sorted({q['kind'] for q in grp}), what=grp[0]['what']))
    out.sort(key=lambda q: (q['see'], not q['full'], -q['n']))
    js = []
    for k, ln, w in lines:
        if k not in rd:
            continue
        ss, c = sorted(rd[k]), G.cum(ln)
        cut = [0] + [i for i in range(1, len(ss)) if ss[i] - ss[i - 1] > 1.6] + [len(ss)]
        for a, b in zip(cut, cut[1:]):
            sp = np.arange(ss[a], ss[b - 1] + .01, 1.0)
            q = [G.at(ln, float(v))[0] for v in sp]
            if len(q) > 6:
                yy = [float(np.interp(v, *prof[k])) if k in prof else float(g(np.array([p[0]]), np.array([p[1]]))[0]) for v, p in zip(sp, q)]
                js.append(dict(k=k, name=NAME[k][0], w=w, p=[[round(float(p[0]), 2), round(h, 2), round(float(p[1]), 2)] for p, h in zip(q, yy)]))
    stop = [[q['x'], q['z'], q['road'], q['kinds'][0]] for q in out if q['see'] and (q['full'] or q['road'] == 'hjy')]      # 环境楼院子尽头是上楼的台阶
    stop += [[-627, -130.5, 'wjbed', '花坛'], [-627, -123.5, 'wjbed', '花坛']]      # 寰宇北路口中间的圆花坛，看得见，从两边绕
    if '--check' not in sys.argv:                                   # 核对时只读，游戏里的测试可能正在用这个文件
        json.dump(dict(roads=js, stop=stop, ponds=[[[round(float(a), 1), round(float(b), 1)] for a, b in G.grow([G.pos(p)], .6)[0]] for p in L.PONDS]), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tests', 'roads.json'), 'w', encoding='utf8'), ensure_ascii=False)
    json.dump(out, open(OUT, 'w', encoding='utf8'), ensure_ascii=False, indent=0)
    return out, len(P)


if __name__ == '__main__':
    out, n = run()
    bad = [q for q in out if not q['see']]
    print('路面采样 %d 点　挡车的地方 %d 处　其中看不见的 %d 处　整条路堵死的 %d 处' % (n, len(out), len(bad), sum(q['full'] for q in out)))
    for q in out:
        print('  ', '看不见' if not q['see'] else '看得见', '堵死' if q['full'] else '占边', q['road'], q['name'], (q['x'], q['z']), q['n'], ''.join(q['kinds']), q['what'])
    # 游戏里手写的边界要和地图的一致，否则走到新开放的地方会被送回去（0.17.0 出过一次）
    import re
    gd = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../game/src/world/map_data.gd'), encoding='utf8').read()
    r = [tuple(map(float, q)) for q in re.findall(r'Rect2\((-?[\d.]+), (-?[\d.]+), (-?[\d.]+), (-?[\d.]+)\)', re.search(r'const PLAYS[^\n]*', gd)[0])]
    if [(x, z, x + w, z + h) for x, z, w, h in r] != [tuple(q) for q in L.PLAYS]:
        print('游戏里的边界和地图不一致', r, L.PLAYS)
        bad.append(None)
    if '--check' in sys.argv:
        sys.exit(1 if bad else 0)
