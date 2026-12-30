"""查“看着是实的，车和人却能穿过去”的东西：固定画在地图里、离地 0.2–1.3 米有竖面，旁边却没有固定碰撞。
撞得倒的小件（路灯、垃圾桶、树篱）是另外的实例，不在这里面。用法：python through.py [--check]"""
import os
import pickle
import sys
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'map'))
import clip

D = pickle.load(open(clip.TMP, 'rb'))
g = clip.Ground(*D['h'])
P = np.array([p for m, p, _ in D['quads']], float)
ex = np.ptp(P, axis=1)
c = P.mean(1)
gy = g(c[:, 0], c[:, 2])
lo, hi = P[:, :, 1].min(1) - gy, P[:, :, 1].max(1) - gy
vert = (ex[:, 1] > .10) & (lo < .7) & (hi > .36) & (lo > -1.5) & (ex[:, 1] * np.hypot(ex[:, 0], ex[:, 2]) > .012)
idx = np.flatnonzero(vert)
# 每个竖面取几个点，高度取 0.2–1.3 米那一段
S = np.linspace(.1, .9, 5)
a, b = P[idx][:, 0], P[idx][:, 2]
Q = np.concatenate([a + (b - a) * t for t in S])
own = np.tile(idx, len(S))
soft = D.get('soft', ())
hard = np.zeros(len(Q), bool)
T = cKDTree(Q[:, [0, 2]])
for q in list(D['bx']) + [(x, y + h / 2, z, 2 * r, h, 2 * r, 0) for x, y, z, r, h in D['post'] if (x, y, z, r, h) not in soft]:
    if len(q) == 7 and q in soft:
        continue
    x, y, z, w, h, d, yaw = q
    k = np.array(T.query_ball_point((x, z), np.hypot(w, d) / 2 + .4), int)
    if len(k):
        cs, sn = np.cos(yaw), np.sin(yaw)
        dx, dz = Q[k, 0] - x, Q[k, 2] - z
        u, v = dx * cs + dz * sn, -dx * sn + dz * cs
        hard[k[(abs(u) < w / 2 + .35) & (abs(v) < d / 2 + .35) & (y + h / 2 > g(x, z) + .3)]] = True
tri = np.concatenate([np.asarray(t).reshape(-1, 3, 3) for t in D['col'] if len(t)])
n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
tri = tri[np.abs(n[:, 1]) < .995 * np.linalg.norm(n, axis=1)]          # 竖墙和台阶上的斜坡都算
L = np.linalg.norm(np.ptp(tri[:, :, [0, 2]], axis=1), axis=1)
for s0 in range(0, len(tri), 200000):                         # 竖着的碰撞面：沿边每 0.4 米取点
    t, l = tri[s0:s0 + 200000], L[s0:s0 + 200000]
    pts = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        k = np.maximum(1, np.ceil(l / .4)).astype(int)
        r = np.repeat(np.arange(len(t)), k + 1)
        f = np.concatenate([np.linspace(0, 1, q + 1) for q in k]) if len(k) else np.zeros(0)
        pts.append((t[r, i] + (t[r, j] - t[r, i]) * f[:, None])[:, [0, 2]])
    nn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    t = t[np.abs(nn[:, 1]) > .5 * np.linalg.norm(nn, axis=1)]      # 斜坡：面里头也取点
    for u in np.linspace(0, 1, 13):
        for v in np.linspace(0, 1 - u, max(1, int(13 * (1 - u)))):
            pts.append((t[:, 0] * (1 - u - v) + t[:, 1] * u + t[:, 2] * v)[:, [0, 2]])
    d, _ = cKDTree(np.concatenate(pts)).query(Q[:, [0, 2]], distance_upper_bound=.45)
    hard |= np.isfinite(d)
okq = np.zeros(len(P), bool)
np.logical_or.at(okq, own, hard)
bad = idx[~okq[idx]]
if len(bad):
    K = cKDTree(c[bad][:, [0, 2]])
    from scipy.sparse.csgraph import connected_components
    lab = connected_components(K.sparse_distance_matrix(K, .8).tocsr(), False)[1]
    out = []
    for i in range(lab.max() + 1):
        q = bad[lab == i]
        w = np.ptp(P[q].reshape(-1, 3), axis=0)
        if len(q) >= 3 and max(w[0], w[2]) > .3:
            out.append((len(q), *np.round(P[q].reshape(-1, 3).mean(0), 1), *np.round(w, 1), D['quads'][q[0]][0]))
    out.sort(key=lambda q: -max(q[4], q[6]))
    print('能穿过去的实物', len(out))
    for q in out[:int(os.environ.get('N', 60))]:
        print('  面%d  在 (%.1f, %.1f, %.1f)  大小 %.1f×%.1f×%.1f  %s' % q)
else:
    print('能穿过去的实物 0')
# 记成“撞得倒”的杆子和小件，旁边必须真有一件能撞倒的实例；没有就是画死在地图里又没碰撞
inst = np.array([(q[1], q[3]) for q in D['inst']], float) if not isinstance(D['inst'], dict) else np.array([(q[0], q[2]) for v in D['inst'].values() for q in v], float)
ps = [q for q in soft if len(q) == 5]
if ps:
    d, _ = cKDTree(inst).query([(q[0], q[2]) for q in ps])
    no = [q for q, r in zip(ps, d) if r > 1.2 and not (abs(q[3] - .14) < .02 and abs(q[4] - 2.6) < .01)]      # .14 × 2.6 是移走了的小树留下的记号，游戏里不放东西
    print('撞得倒的杆子', len(ps), '没有实物可撞的', len(no))
    for q in no[:80]:
        print('  (%.1f, %.1f, %.1f) 半径 %.2f 高 %.1f' % q)
if '--check' in sys.argv:
    sys.exit(1 if len(bad) and out or ps and no else 0)
