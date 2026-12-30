"""人行道检查：沿每条路两侧的人行道，用一个人大小的圆柱去碰全部碰撞体，整条宽度都走不过去的地方就是挡死了。
烘焙后单独跑：python -X utf8 tools/map/footway.py   （--check：有挡死的就返回 1）"""
import json
import math
import os
import pickle
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clip
import geo as G
import layout as L
import sweep

R, LO, HI = .28, .45, 1.65             # 人的半宽；离地多高算身子（路缘、台阶不算）
DS, DO = .4, .2                        # 沿路、横向采样间距
OK = {                                 # 看过、确实该挡的：(路, x, z) -> 理由
    ('wt2', -888.4, 374.4): '同二路 1.2 米宽人行道上的一棵行道树，外侧是草地，绕得过去（AG 组南门那条路线走过）',
    ('wlx', -346.1, 36.6): '西区东门的车道岛，人从南边的人行闸机走',
    ('RW', -114.1, 146.6): '校园西围墙贴着路，墙里这一侧没有人行道，走路走东侧', ('RW', -114.1, 61.4): '同上，围墙拐角',
    ('RW', -114.1, 52.2): '同上，墙边一棵树', ('RW', -114.1, 123.4): '同上，墙边一棵树（0.25.0）',
    ('RW', -114.1, 98.2): '同上，树在围墙里侧，墙外就是路缘（0.30.0 看过画面）',
    ('wls', -906.2, -60.9): '理实路 1.5 米宽人行道上的一个树池，后面是草地，绕得过去（AG 组南门那条路线走过）',
    ('CY', -244.8, 95.5): '档案馆楼角离路缘半米，长 0.4 米', ('CY', -193.8, 141.2): '街角楼离路缘半米，长 0.4 米',
}


def bands():
    for k, v in L.ROADS.items():
        for sd, w, g in ((1, v.get('wr', 0), v.get('gr', 0)), (-1, v.get('wl', 0), v.get('gl', 0))):
            if w >= .8:
                yield k, v, sd, v['w'] / 2, w + g          # 绿化带也能走，从路缘算到人行道外沿


def run():
    D = pickle.load(open(clip.TMP, 'rb'))
    g = clip.Ground(*D['h'])
    roads = [(np.array(G.resample(v['line'], 1.0)), v['w'] / 2, k) for k, v in L.ROADS.items()]
    from scipy.spatial import cKDTree
    A_ = np.concatenate([q for q, _, _ in roads])
    W_ = np.concatenate([np.full(len(q), w) for q, w, _ in roads])
    K_ = np.concatenate([np.full(len(q), i) for i, (q, _, _) in enumerate(roads)])
    tr = cKDTree(A_)
    pts, tag = [], []
    names = list(L.ROADS)
    for k, v, sd, off, w in bands():
        ln = v['line']
        q, c = np.array(ln, float), G.cum(ln)
        ss = np.arange(1.0, c[-1] - 1.0, DS)
        i = np.clip(np.searchsorted(c, ss, side='right') - 1, 0, len(q) - 2)
        t = (q[i + 1] - q[i]) / np.maximum(c[i + 1] - c[i], 1e-9)[:, None]
        m = q[i] + t * (ss - c[i])[:, None]
        nrm = np.stack([-t[:, 1], t[:, 0]], 1) * sd
        mid = m + nrm * (off + w / 2)
        ok = np.zeros(len(mid), bool)
        for a, b, c_, d in L.PLAYS:
            ok |= (mid[:, 0] > a + 1) & (mid[:, 0] < c_ - 1) & (mid[:, 1] > b + 1) & (mid[:, 1] < d - 1)
        for ck, cv, way in D['close']:
            if ck == k:
                ok &= ~(ss * way > cv * way - 3)
        me = names.index(k)
        for u, h in enumerate(tr.query_ball_point(mid, 14)):         # 路口里、压在别的路上的不算人行道
            h = [j for j in h if K_[j] != me]
            if h and (np.hypot(*(A_[h] - mid[u]).T) < W_[h] + .6).any():
                ok[u] = False
        for u in np.where(ok)[0]:
            for o in np.arange(off + R, off + w - R + .01, DO):
                pts.append(tuple(m[u] + nrm[u] * o))
                tag.append((k, sd, float(ss[u])))
    P = np.array(pts)
    y = g(P[:, 0], P[:, 1])
    lo, hi = y + LO, y + HI
    hedge = {q for q in D.get('soft', ()) if len(q) == 7 and q[4] < 1.3 and max(q[3], q[5]) > .5}      # 绿篱踩得过去
    bx = [q for q in D['bx'] if q not in hedge] + sweep.air()
    post = [(a, b + h / 2, c, 2 * r, h, 2 * r, 0) for a, b, c, r, h in D['post']]
    T = np.concatenate([c.reshape(-1, 3, 3) for c in D['col']])
    hb, hp, ht = sweep.boxes_hit(P, bx, lo, hi, R), sweep.boxes_hit(P, post, lo, hi, R), sweep.tri_hits(P, T, lo, hi, R)
    st = {}
    for i, q in enumerate(tag):
        e = st.setdefault(q, [0, 0, None, None])
        e[0] += 1
        if hb[i] >= 0 or hp[i] >= 0 or ht[i] >= 0:
            e[1] += 1
            e[2] = ('空气墙' if hb[i] >= len(bx) - len(sweep.air()) else '盒', [round(float(v), 1) for v in bx[hb[i]]]) if hb[i] >= 0 else ('柱', [round(float(v), 1) for v in post[hp[i]]]) if hp[i] >= 0 else ('墙面', [round(float(v), 1) for v in np.concatenate([T[ht[i]].min(0), T[ht[i]].max(0)])])
        e[3] = P[i]
    out = []
    for (k, sd, s), (n, b, what, p) in st.items():
        if b < n:
            continue
        if out and out[-1]['road'] == k and out[-1]['side'] == sd and s - out[-1]['s1'] < 2.5:
            out[-1]['s1'] = s
            continue
        out.append(dict(road=k, name=L.ROADS[k]['name'], side=sd, s=round(s, 1), s1=s, x=round(float(p[0]), 1), z=round(float(p[1]), 1), what=what))
    return out, len(st)


if __name__ == '__main__':
    out, n = run()
    bad = [q for q in out if not any(q['road'] == k and math.hypot(q['x'] - x, q['z'] - z) < 4 for k, x, z in OK)]
    print('人行道查了 %d 处断面　整条宽度走不过去的 %d 处' % (n, len(bad)))
    for q in sorted(out, key=lambda q: q['s'] - q['s1']):
        print('  ', q['road'], q['name'], '右' if q['side'] > 0 else '左', (q['x'], q['z']), '长 %.1f' % (q['s1'] - q['s'] + DS), *q['what'])
    if '--check' in sys.argv:
        sys.exit(1 if bad else 0)
