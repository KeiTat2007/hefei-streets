# -*- coding: utf-8 -*-
"""赛道生成：按路标点在实测栅格上找路，量宽度和坡度，算走线，写 game/data/tracks.json 和预览图。
用法：python -X utf8 route.py [赛道 …]"""
import json, os, sys, numpy as np, scipy.ndimage as nd, scipy.sparse as sp
import scipy.sparse.csgraph as csgraph
from scipy.sparse.linalg import spsolve
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from grid import X0, Z0, K, T, height, W as GW, HH as GH
from grid2 import pass_y, PASS
from tracks import TRACKS
G = np.load(os.path.join(T, "_grid2.npz")); C = np.load(os.path.join(T, "_clear.npz"))
CL = {"g": C["c"], "u": C["cu"]}; KD = {"g": G["kg"], "u": G["ku"]}
STEP = 3.0
ED = {q: nd.distance_transform_edt(KD[q] == 1) / K for q in "gu"}      # 离车行道边多远
SCOUT = "--scout" in sys.argv


def at(a, x, z):
    return a[np.clip(((np.asarray(z) - Z0) * K).astype(int), 0, a.shape[0] - 1), np.clip(((np.asarray(x) - X0) * K).astype(int), 0, a.shape[1] - 1)]


def find(a, b, lay, main=True, avoid=None, half=1.2):
    """两点之间找一条车开得过的路，1 米一格"""
    m = 60
    x0, x1 = int(min(a[0], b[0]) - m), int(max(a[0], b[0]) + m); z0, z1 = int(min(a[1], b[1]) - m), int(max(a[1], b[1]) + m)
    x0, z0 = max(x0, X0 + 1), max(z0, Z0 + 1); x1, z1 = min(x1, X0 + GW - 2), min(z1, Z0 + GH - 2)
    xs = np.arange(x0, x1) + .5; zs = np.arange(z0, z1) + .5
    XX, ZZ = np.meshgrid(xs, zs)
    c = at(CL[lay], XX, ZZ); k = at(KD[lay], XX, ZZ)
    w = np.array([9, 1, 5, 9, 9, 9.])[k] if main else np.array([9, 1, 1.05, 1.6, 1.1, 4])[k]
    cost = w * (1 + 5 * np.exp(-(c - half) / 1.1))
    if main: cost = cost * (1 + 3 * np.exp(-at(ED[lay], XX, ZZ) / 1.3))        # 正路：离路缘远一点，不贴着街角切
    cost[c < half] = np.inf
    if avoid is not None: cost = cost * avoid(XX, ZZ)
    H_, W_ = cost.shape
    ok = np.isfinite(cost); fc = np.where(ok, cost, 0)
    def snap(q):                                     # 路标点落在障碍上就挪到最近的空地
        if ok[q]: return q
        zz, xx = np.nonzero(ok); i = np.argmin((zz - q[0]) ** 2 + (xx - q[1]) ** 2); return (zz[i], xx[i])
    s, g = snap((int(a[1] - z0), int(a[0] - x0))), snap((int(b[1] - z0), int(b[0] - x0)))
    ids = np.arange(H_ * W_).reshape(H_, W_); E = []
    def cut(m, dz, dx):                              # 起点格、终点格的切片
        f = lambda n, d: (slice(max(0, -d), n - max(0, d)), slice(max(0, d), n - max(0, -d)))
        (z_a, z_b), (x_a, x_b) = f(H_, dz), f(W_, dx); return m[z_a, x_a], m[z_b, x_b]
    for dz, dx in ((0, 1), (1, 0), (1, 1), (1, -1), (1, 2), (2, 1), (1, -2), (2, -1)):
        l = np.hypot(dz, dx); ia, ib = cut(ids, dz, dx); oa, ob = cut(ok, dz, dx); ca, cb = cut(fc, dz, dx)
        good = oa & ob; e = (ca + cb) / 2 * l
        E.append((ia[good], ib[good], e[good]))
    r_, c_, v_ = (np.concatenate(q) for q in zip(*E))
    M = sp.csr_matrix((v_, (r_, c_)), shape=(H_ * W_, H_ * W_))
    dist, prev = csgraph.dijkstra(M, directed=False, indices=ids[s], return_predecessors=True)
    if not np.isfinite(dist[ids[g]]): raise SystemExit(f"不通：{a} → {b} 层 {lay}")
    out = [ids[g]]
    while out[-1] != ids[s]: out.append(prev[out[-1]])
    q = np.array(out[::-1]); return np.c_[q % W_ + x0 + .5, q // W_ + z0 + .5].astype(float), dist[ids[g]]


def resample(p, step, closed):
    if closed: p = np.vstack([p, p[:1]])
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    keep = np.r_[True, np.diff(d) > 1e-6]; p, d = p[keep], d[keep]
    n = max(4, int(round(d[-1] / step)))
    s = np.linspace(0, d[-1], n + 1)
    q = np.c_[np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])]
    return q[:-1] if closed else q


def smooth(p, sig, closed):
    return nd.gaussian_filter1d(p, sig, axis=0, mode="wrap" if closed else "nearest")


def normals(p, closed):
    t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    if not closed: t[0] = p[1] - p[0]; t[-1] = p[-1] - p[-2]
    t /= np.maximum(np.hypot(*t.T), 1e-9)[:, None]
    return t, np.c_[-t[:, 1], t[:, 0]]                # 前进方向，右手边（x 右 z 下时，(-tz, tx) 指向右）


def widths(p, n, lay, kinds, cap, need):
    """沿法线往两边量：到不允许的地面或离障碍不足 need 为止"""
    o = np.arange(0, cap + .01, .25); out = []
    for sg in (-1, 1):
        r = np.full(len(p), float(cap))
        for l in ("g", "u"):
            m = lay == l
            if not m.any(): continue
            x = p[m, 0][:, None] + sg * n[m, 0][:, None] * o; z = p[m, 1][:, None] + sg * n[m, 1][:, None] * o
            bad = (at(CL[l], x, z) < need) | ~np.isin(at(KD[l], x, z), kinds)
            bad[:, 0] = False
            r[m] = np.where(bad.any(1), o[np.argmax(bad, 1)], cap)
        out.append(r)
    return out                                        # 左、右


def boxqp(A, b, lo, hi):
    """有上下限的最小二乘：投影牛顿法，系数矩阵是带状的，解得很快"""
    H = (A.T @ A + 1e-9 * sp.identity(A.shape[1])).tocsc(); g = A.T @ b
    x = np.clip(np.zeros(len(lo)), lo, hi); f = lambda x: .5 * x @ (H @ x) - g @ x
    for it in range(60):
        r = H @ x - g
        act = ((x <= lo + 1e-9) & (r > 0)) | ((x >= hi - 1e-9) & (r < 0)); fr = np.nonzero(~act)[0]
        if not len(fr) or np.abs(r[fr]).max() < 1e-7: break
        d = np.zeros(len(x)); d[fr] = -np.atleast_1d(spsolve(H[fr][:, fr], r[fr]))
        t, f0 = 1.0, f(x)
        while t > 1e-4:
            y = np.clip(x + t * d, lo, hi)
            if f(y) < f0 - 1e-10: break
            t *= .5
        else: break
        x = y
    return x


def raceline(p, lay, closed, kinds, cap):
    """在路面走廊里把弯拉直：最小化曲率变化，外加一点点长度"""
    for it in range(3):
        t, n = normals(p, closed)
        L, R = widths(p, n, lay, kinds, cap, 2.1)
        L = np.maximum(0, L - 1.2); R = np.maximum(0, R - 1.2)           # 路缘里再留半个车身多一点
        f = lambda w: nd.minimum_filter1d(w, 3, mode="wrap" if closed else "nearest")
        L, R = f(L), f(R)
        N = len(p); I = np.arange(N)
        def mat(ro, co, v): return sp.csr_matrix((v, (ro, co)), shape=(ro.max() + 1, N))
        idx = I if closed else I[1:-1]; r = np.arange(len(idx))
        a, b, c = (idx - 1) % N, idx, (idx + 1) % N
        A = []; B = []
        for k in (0, 1):
            A.append(sp.csr_matrix((np.r_[n[a, k], -2 * n[b, k], n[c, k]], (np.r_[r, r, r], np.r_[a, b, c])), shape=(len(idx), N)))
            B.append(-(p[a, k] - 2 * p[b, k] + p[c, k]))
            e = I if closed else I[:-1]; q = (e + 1) % N; g = .035
            A.append(g * sp.csr_matrix((np.r_[-n[e, k], n[q, k]], (np.r_[np.arange(len(e)), np.arange(len(e))], np.r_[e, q])), shape=(len(e), N)))
            B.append(-g * (p[q, k] - p[e, k]))
        x = boxqp(sp.vstack(A).tocsr(), np.concatenate(B), -L - 1e-3, R + 1e-3)
        p = p + n * x[:, None]
        lay_p = p.copy()
        q = resample(p, STEP, closed)
        lay = lay[np.argmin(((q[:, None, :] - lay_p[None, :, :]) ** 2).sum(-1), 1)] if len(q) * len(lay_p) < 3e7 else lay
        p = smooth(q, .8, closed) if it < 2 else q
    def cl(q): return np.where(lay == "u", at(CL["u"], q[:, 0], q[:, 1]), at(CL["g"], q[:, 0], q[:, 1]))
    off = np.zeros(len(p)); _, n = normals(p, closed); mode = "wrap" if closed else "nearest"
    for it in range(60):                              # 最后把离障碍不到 2 米的地方顺着法线推开
        q = p + n * off[:, None]; c = cl(q); bad = c < 2.0
        if not bad.any(): break
        g = cl(q + n * .6) - cl(q - n * .6)
        off = off + nd.gaussian_filter1d(np.where(bad, np.sign(g) * .25, 0), 1.2, mode=mode)
    p = p + n * nd.gaussian_filter1d(off, .8, mode=mode)[:, None]
    return p, lay


def curv(p, closed):
    a, b, c = np.roll(p, 2, 0), p, np.roll(p, -2, 0)
    if not closed: a[:2] = p[0]; c[-2:] = p[-1]
    u, v = b - a, c - b
    ang = np.arctan2(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0], (u * v).sum(1))
    k = ang / np.maximum(.5 * (np.hypot(*u.T) + np.hypot(*v.T)), 1e-6)
    if not closed: k[:2] = 0; k[-2:] = 0
    return k                                           # 正 = 右转


def ideal(p, closed, amax=12.5, acc=lambda v: min(9.5, 255 / max(v, 1)) - .0011 * v * v, brk=12.0, vmax=63.0, v0=0.0, laps=1):
    """理想用时，只作参考和雷达"""
    k = np.abs(nd.uniform_filter1d(curv(p, closed), 3, mode="wrap" if closed else "nearest"))
    v = np.minimum(vmax, np.sqrt(amax / np.maximum(k, 1e-5))); N = len(p)
    d = np.hypot(*(np.roll(p, -1, 0) - p).T)
    for rep in range(2 if closed else 1):
        for i in range(N - 1, -1, -1):
            j = (i + 1) % N
            if j or closed: v[i] = min(v[i], np.sqrt(v[j] ** 2 + 2 * brk * d[i]))
    if not closed: v[0] = max(v0, 1)
    for rep in range(2 if closed else 1):
        for i in range(N):
            j = (i + 1) % N
            if j or closed: v[j] = min(v[j], np.sqrt(v[i] ** 2 + 2 * max(.3, acc(v[i])) * d[i]))
    m = N if closed else N - 1
    tt = sum(2 * d[i] / (v[i] + v[(i + 1) % N]) for i in range(m))
    return v, tt


def yof(p, lay):
    y = height(p[:, 0], p[:, 1]); u = pass_y(p[:, 0], p[:, 1])
    return np.where((lay == "u") & ~np.isnan(u), u, y)


def trace(way, closed, main=True):
    pts = []; lays = []
    W = way + ([way[0]] if closed else [])
    lay = "g"
    for a, b in zip(W[:-1], W[1:]):
        lay = b[2] if len(b) > 2 and b is not way[0] else ("g" if len(b) <= 2 else b[2])
        q, _ = find(a, b, lay, main)
        q = q[:-1]; pts.append(q); lays += [lay] * len(q)
    if not closed: pts.append(np.array([[W[-1][0], W[-1][1]]], float)); lays.append(lay)
    p = np.vstack(pts); lays = np.array(lays)
    s = smooth(p, 3.0, closed); q = resample(s, STEP, closed)
    l2 = lays[np.argmin(((q[:, None, :] - s[None, ::1, :]) ** 2).sum(-1), 1)]
    return smooth(q, .7, closed), l2


TG = None; NG = None


def placename(p):
    global NG
    from places import names, W as LG
    if NG is None: NG = names()
    return LG["names"][NG[0][int(p[1] - NG[3]), int(p[0] - NG[2])]]


def build(key, t):
    closed = t["closed"]
    p, lay = trace(t["way"], closed)
    line, ll = raceline(p, lay, closed, t.get("kinds", [1]), t.get("cap", 9))
    for x, z, dx, dz, sg in t.get("nudge", ()):       # 手工往外推一点：弯心正好有棵树时，自动推不开
        w = np.exp(-((line[:, 0] - x) ** 2 + (line[:, 1] - z) ** 2) / (2 * sg * sg)); line = line + w[:, None] * np.array([dx, dz])
    # 起点转到第一个下标：闭合赛道的 0 号点就是起终线
    if closed:
        i = np.argmin(((line - np.array(t["start"])) ** 2).sum(1)); line = np.roll(line, -i, 0); ll = np.roll(ll, -i)
    y = yof(line, ll); tt, n = normals(line, closed)
    wl, wr = widths(line, n, ll, t.get("kinds", [1]), 12, .9)
    fl, fr = (nd.minimum_filter1d(w, 3, mode="wrap" if closed else "nearest") for w in widths(line, n, ll, [1, 2, 3, 4], 14, 1.1))      # 前后各一点也算上，不漏掉两点之间的杆子
    seg = np.hypot(*(np.roll(line, -1, 0) - line).T); L = seg.sum() if closed else seg[:-1].sum()
    v, it = ideal(line, closed)
    s = np.r_[0, np.cumsum(seg)][:len(line)]
    dy = np.gradient(nd.uniform_filter1d(y, 3, mode="wrap" if closed else "nearest")) / STEP
    k = curv(line, closed); tight = 1 / max(1e-6, np.abs(k).max())
    cps = []
    D2 = np.array([((line - np.array(c[:2], float)) ** 2).sum(1) for c in t["cps"]]); best = D2[0].copy(); bk = []
    for r in D2[1:]:
        m = np.minimum.accumulate(best); am = np.maximum.accumulate(np.where(best <= m, np.arange(len(m)), 0))
        bk.append(np.r_[0, am[:-1]]); best = r + np.r_[np.inf, m[:-1]]
    pick = [int(np.argmin(best))]
    for a in bk[::-1]: pick.append(int(a[pick[-1]]))
    pick = pick[::-1]
    for c, i in zip(t["cps"], pick):
        q = np.array(c[:2], float)
        far = np.hypot(*(line[i] - q))
        if far > 12: print("   ！检查点离走线", round(far, 1), c)
        a, b = widths(line[i:i + 1], n[i:i + 1], ll[i:i + 1], [1, 2, 3, 4], c[2] if len(c) > 2 else 12, .5)
        cps.append({"i": i, "s": round(float(s[i]), 1), "l": round(float(a[0]), 2), "r": round(float(b[0]), 2), "n": c[3] if len(c) > 3 else ""})
    order = [c["i"] for c in cps]
    if order != sorted(order): print("   ！检查点顺序不对", order)
    print(f"{key} {t['name']}  长 {L:.0f} 米  点 {len(line)}  理想 {it:.1f} 秒/圈  最小弯半径 {tight:.0f}  路面宽 中位 {np.median(wl + wr):.1f} 最窄 {np.min(wl + wr):.1f}  坡 最大 {np.abs(dy).max() * 100:.1f}%  高差 {y.min():.1f}…{y.max():.1f}  最快 {v.max() * 3.6:.0f}")
    cl = np.where(ll == "u", at(CL["u"], line[:, 0], line[:, 1]), at(CL["g"], line[:, 0], line[:, 1])); bad = np.nonzero(cl < 1.8)[0]
    print(f"    走线离障碍最近 {cl.min():.1f} 米；整个路面（含人行道草地）最窄 {np.min(fl + fr) + 2.2:.1f} 米", "不到 1.8 米的点 " + str([(int(line[i, 0]), int(line[i, 1]), round(float(cl[i]), 1)) for i in bad[:12]]) if len(bad) else "")
    bad = np.nonzero(wl + wr < 4)[0]
    if len(bad): print("   ！路面窄于 4 米的点", [(int(line[i, 0]), int(line[i, 1]), round(float(wl[i] + wr[i]), 1)) for i in bad[:14]], len(bad))
    bad = np.nonzero(np.abs(dy) > .1)[0]
    if len(bad): print("   ！坡度大于 10%", [(int(line[i, 0]), int(line[i, 1]), ll[i], round(float(y[i]), 1)) for i in bad[:14]], len(bad))
    print("    检查点", [(c["s"], round(c["l"] + c["r"], 1)) for c in cps])
    rec0 = {"p": np.c_[line, y].tolist(), "cps": cps, "closed": closed, "u": [int(x == "u") for x in ll]}
    alts = []; cand = scout(rec0, v, t.get("more", ())) if t.get("alts") or SCOUT else []
    for j, f in enumerate(cand if SCOUT else []):
        m = f["q"][len(f["q"]) // 2]
        print(f"    候选{j} 估 {f['ta'] - f['tm']:+.1f} 秒（{f['ta']:.1f} / 正路 {f['tm']:.1f}）  {f['la']:.0f} / {f['lm']:.0f} 米  离障碍最近 {f['w']:.1f}  草地 {f['grass'] * 100:.0f}%  层 {f['lay']}  中点 {m.round().astype(int).tolist()}")
    ALL = "--all" in sys.argv                         # 把候选全写进去，拿去实开，再挑
    if ALL: t = dict(t, alts=[dict(name=f"候选{j}", near=tuple(f["q"][len(f["q"]) // 2]), lv=9) for j, f in enumerate(cand)])
    for a in t.get("alts", []):
        if a.get("way"): f = byhand(line, closed, a["way"], v); a = dict(a, near=a["way"][1])
        else: f = min(cand, key=lambda f: ((f["q"] - np.array(a["near"], float)) ** 2).sum(1).min())
        far = np.sqrt(((f["q"] - np.array(a["near"], float)) ** 2).sum(1).min())
        if far > 15: print("   ！没找到近路", a["name"], round(float(far)))
        i0, i1, q, al = refine(line, closed, f)
        aa, bb = widths(q, normals(q, False)[1], al, [1, 2, 3, 4], 6, .95)
        print(f"    别的走法 {a['name']}：{f['la']:.0f} 米，正路 {f['lm']:.0f} 米，估 {f['ta'] - f['tm']:+.1f} 秒；最窄处两边共 {np.min(aa + bb) + 1.9:.1f} 米；离障碍最近 {np.min(np.where(al == 'u', at(CL['u'], q[:, 0], q[:, 1]), at(CL['g'], q[:, 0], q[:, 1]))):.1f}；草地 {f['grass'] * 100:.0f}%；中点 {q[len(q) // 2].round().astype(int).tolist()} 地名 {placename(q[len(q) // 2])}")
        alts.append({"name": a["name"], "i0": int(i0) % len(line), "i1": int(i1) % len(line), "lv": a.get("lv", 9), "dt": round(float(f["ta"] - f["tm"]), 1), "hw": round(float(f["w"]), 2), "p": np.c_[q, yof(q, al)].round(2).tolist(), "w": np.c_[aa, bb, aa, bb].round(2).tolist(), "k": np.round(curv(q, False), 5).tolist()})
    from places import targets, check
    global TG
    if TG is None: TG = targets()
    via = [n for _, n in check(line, TG) if n != "下穿通道" or (ll == "u").any()]
    print(f"    经过 {len(via)}/{len(TG)} 个地点：" + "、".join(via))
    rec = {"id": key, "name": t["name"], "desc": t["desc"], "closed": closed, "laps": t["laps"], "stars": t["stars"], "len": round(float(L), 1), "ideal": round(float(it), 1),
           "p": np.c_[line, y].round(2).tolist(), "w": np.c_[wl, wr, fl, fr].round(2).tolist(), "k": np.round(k, 5).tolist(), "u": [int(x == "u") for x in ll], "cps": cps, "alts": alts, "side": t.get("side", 0), "via": via, "grp": t["grp"], "start": 0 if closed else 12}
    return rec, v


def refine(line, closed, f):
    """近路也拉直：前后各接一段正路一起算，再从真正分开的地方截断，这样进出口是顺着拐的"""
    N = len(line); e = 14; j0, j1 = f["i0"], f["i1"]
    pre = [line[(j0 - o) % N] for o in range(e, 0, -1) if closed or j0 - o >= 0]; post = [line[(j1 + o) % N] for o in range(1, e + 1) if closed or j1 + o < N]
    g = f["q"]; c = resample(smooth(np.vstack([np.reshape(pre, (-1, 2)), g, np.reshape(post, (-1, 2))]), 1.0, False), STEP, False); lay = np.array([f["lay"]] * len(c))
    kinds = [1, 2] if (surf(g, f["lay"]) == 3).mean() < .12 else [1, 2, 3]
    try: c, lay = raceline(c, lay, False, kinds, 5)
    except Exception as x: print("   ！近路没拉直", x)
    from scipy.spatial import cKDTree
    d, j = cKDTree(line).query(c); off = np.nonzero(d > 2.5)[0]
    if not len(off): return j0, j1, c, lay
    a = off[0]; b = off[-1]
    while a > 0 and d[a] > .9: a -= 1
    while b < len(c) - 1 and d[b] > .9: b += 1
    a = max(0, a - 1); b = min(len(c) - 1, b + 1)
    return int(j[a]), int(j[b]), c[a:b + 1], np.array([f["lay"]] * (b + 1 - a))


def surf(p, lay):
    return at(KD["g"], p[:, 0], p[:, 1]) if lay != "u" else np.ones(len(p), int)


def ptime(p, lay, v0, v1):
    """一段开口路线的估计用时：草地上抓地和极速都低"""
    k = np.abs(nd.uniform_filter1d(curv(p, False), 3)); g = surf(p, lay) == 3
    v = np.minimum(np.where(g, 26, 60), np.sqrt(np.where(g, 7.0, 12.5) / np.maximum(k, 1e-5))); d = np.hypot(*np.diff(p, axis=0).T)
    v[0] = min(v[0], v0); v[-1] = min(v[-1], v1)
    for i in range(len(p) - 2, -1, -1): v[i] = min(v[i], np.sqrt(v[i + 1] ** 2 + 2 * 11 * d[i]))
    for i in range(len(d)): v[i + 1] = min(v[i + 1], np.sqrt(v[i] ** 2 + 2 * max(.3, min(9, 250 / max(v[i], 1)) - (3 if g[i] else 0)) * d[i]))
    return (2 * d / (v[1:] + v[:-1])).sum()


def byhand(line, closed, way, v):
    """手工指定路过哪几点的走法：头尾两点落在正路上"""
    N = len(line); j0, j1 = (int(np.argmin(((line - np.array(q, float)) ** 2).sum(1))) for q in (way[0], way[-1]))
    if j1 < j0: j1 += N
    ext = np.vstack([line, line]); vv = np.r_[v, v]; W = [tuple(ext[j0])] + [tuple(q) for q in way[1:-1]] + [tuple(ext[j1])]
    q = np.vstack([find(a, b, "g", False, None, .8)[0][:-1] for a, b in zip(W[:-1], W[1:])] + [ext[j1:j1 + 1]])
    r = smooth(resample(smooth(q, 2.0, False), 2.0, False), 1.2, False); dm = np.hypot(*np.diff(ext[j0:j1 + 1], axis=0).T)
    return dict(ta=ptime(r, "g", vv[j0], vv[j1]), tm=(2 * dm / (vv[j0:j1] + vv[j0 + 1:j1 + 1])).sum(), la=np.hypot(*np.diff(r, axis=0).T).sum(), lm=dm.sum(), i0=j0 % N, i1=j1 % N, q=r, lay="g", w=float(at(CL["g"], r[3:-3, 0], r[3:-3, 1]).min()), grass=float((surf(r, "g") == 3).mean()), half=.8)


def scout(rec, v, more=()):
    """在相邻检查点之间找离开正路的走法，按估计用时比较"""
    line = np.array(rec["p"])[:, :2]; N = len(line); closed = rec["closed"]
    ii = [c["i"] for c in rec["cps"]]; seg = list(zip(ii[:-1], ii[1:])) + ([(ii[-1], ii[0] + N), ] if closed else [(0, ii[0])])
    ext = np.vstack([line, line]) if closed else line; vv = np.r_[v, v] if closed else v; uu = rec["u"] * 2
    found = []
    from scipy.spatial import cKDTree
    for a, b in seg:
        main = ext[a:b + 1]; tree = cKDTree(main)
        for half in (1.25, .8):
            for pen, rad in ((1.6, 9), (3.0, 12), (6.0, 14)) + tuple(more):
                for lay in ("g", "u") if any(uu[a:b + 1]) else ("g",):
                    def av(X, Z):
                        d = tree.query(np.c_[X.ravel(), Z.ravel()])[0].reshape(X.shape)
                        return 1 + (pen - 1) * (d < rad)
                    try: q, _ = find(ext[a], ext[b], lay, False, av, half)
                    except SystemExit: continue
                    q = smooth(resample(smooth(q, 2.0, False), 2.0, False), 1.0, False)
                    d, j = tree.query(q); off = d > 7
                    lab, n = nd.label(off)
                    for m in range(1, n + 1):
                        w = np.nonzero(lab == m)[0]
                        if len(w) < 12: continue
                        i0, i1 = max(0, w[0] - 6), min(len(q) - 1, w[-1] + 6)
                        j0, j1 = a + j[i0], a + j[i1]
                        if j1 - j0 < 8: continue
                        r = np.vstack([ext[j0:j0 + 1], q[i0:i1 + 1], ext[j1:j1 + 1]]); r = smooth(resample(r, 2.0, False), 1.2, False)
                        turn = lambda a, b: abs((np.arctan2(*b[::-1]) - np.arctan2(*a[::-1]) + np.pi) % (2 * np.pi) - np.pi)
                        g = min(4, len(r) - 2)          # 岔口要掉头的不算近路
                        if turn(ext[j0 + 1] - ext[max(0, j0 - 1)], r[g] - r[0]) > 2.0 or turn(r[-1] - r[-1 - g], ext[min(len(ext) - 1, j1 + 1)] - ext[j1 - 1]) > 2.0: continue
                        ta = ptime(r, lay, vv[j0], vv[j1]); dm = np.hypot(*np.diff(ext[j0:j1 + 1], axis=0).T); tm = (2 * dm / (vv[j0:j1] + vv[j0 + 1:j1 + 1])).sum()
                        la = np.hypot(*np.diff(r, axis=0).T).sum(); wmin = at(CL[lay], r[3:-3, 0], r[3:-3, 1]).min()
                        found.append(dict(ta=ta, tm=tm, la=la, lm=dm.sum(), i0=int(j0 % N), i1=int(j1 % N), q=r, lay=lay, w=float(wmin), grass=float((surf(r, lay) == 3).mean()), half=half))
    found.sort(key=lambda f: f["ta"] - f["tm"]); keep = []
    for f in found:
        t2 = cKDTree(f["q"])
        if any((cKDTree(g["q"]).query(f["q"])[0] < 9).mean() > .7 or (t2.query(g["q"])[0] < 9).mean() > .7 for g in keep): continue
        if f["ta"] / f["tm"] < 1.7: keep.append(f)
    return keep[:9]


def draw(key, t, rec, v):
    from PIL import Image, ImageDraw, ImageFont
    pal = np.array([[60, 60, 60], [150, 150, 158], [205, 190, 165], [90, 125, 70], [170, 110, 80], [60, 50, 70]], np.uint8)
    img = pal[KD["u"]]; img[CL["u"] <= 0] = 0
    p = np.array(rec["p"]); x0, x1, z0, z1 = p[:, 0].min() - 40, p[:, 0].max() + 40, p[:, 1].min() - 40, p[:, 1].max() + 40
    S = min(4, 1700 / max(x1 - x0, z1 - z0)); f = ImageFont.truetype("msyh.ttc", 20)
    im = Image.fromarray(img[max(0, int((z0 - Z0) * K)):int((z1 - Z0) * K), max(0, int((x0 - X0) * K)):int((x1 - X0) * K)]); x0, z0 = max(x0, X0), max(z0, Z0)
    im = im.resize((int(im.width / K * S), int(im.height / K * S)), 0 if S > 2 else 3); d = ImageDraw.Draw(im)
    P = lambda q: ((q[0] - x0) * S, (q[1] - z0) * S)
    for a in rec["alts"]: d.line([P(q) for q in a["p"]], fill=(255, 0, 255), width=3); d.text(P(a["p"][len(a["p"]) // 2]), a["name"], fill=(255, 0, 255), font=f)
    n = len(p)
    for i in range(n if rec["closed"] else n - 1):
        c = min(1, v[i] / 60); d.line([P(p[i]), P(p[(i + 1) % n])], fill=(int(255 * (1 - c)), int(255 * c), 40), width=5)
    _, nn = normals(p[:, :2], rec["closed"])
    for j, c in enumerate(rec["cps"]):
        i = c["i"]; a = p[i, :2] - nn[i] * c["l"]; b = p[i, :2] + nn[i] * c["r"]
        d.line([P(a), P(b)], fill=(0, 220, 255), width=5); d.text(P(b), str(j + 1), fill=(0, 220, 255), font=f)
    for q in t["way"]: d.ellipse([P(q)[0] - 3, P(q)[1] - 3, P(q)[0] + 3, P(q)[1] + 3], fill=(255, 255, 255))
    a, b = P(p[0]), P(p[6]); d.line([a, b], fill=(255, 255, 255), width=9)
    im.save(os.path.join(T, f"_t_{key}.png"))



def work(key):
    import io, contextlib
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        rec, v = build(key, TRACKS[key])
        draw(key, TRACKS[key], rec, v)
    return rec, b.getvalue().rstrip()


if __name__ == "__main__":
    out = os.path.join(T, "tracks.json")
    keys = [k for k in sys.argv[1:] if k[0] != "-"]
    if "--merge" in sys.argv:                         # 只把各条已经算好的 _part_*.json 合起来
        import time
        from places import P
        rs = [json.load(open(os.path.join(T, f"_part_{k}.json"), encoding="utf8")) for k in TRACKS]
        json.dump(rs, open(out, "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":")); print("写好", out, os.path.getsize(out) // 1024, "KB")
        al = [(a, q[0]) for a, v in P.items() for q in v]; n = len(al); A = set().union(*(r["via"] for r in rs)); w = {q[0] for q in P["西校区"]}
        for r in rs: print(f"  {r['grp']:5s} {r['name']}  {r['len']:.0f} 米 ×{r['laps']}  别的走法 {len(r['alts'])}  经过 {len(r['via'])}/{n}，西校区 {len(w & set(r['via']))}/{len(w)}  最大坡 {np.abs(np.gradient(nd.uniform_filter1d(np.array(r['p'])[:, 2], 3, mode='wrap' if r['closed'] else 'nearest')) / STEP).max() * 100:.0f}%")
        print(f"全部赛道合起来 {len(A)}/{n}（{len(A) / n * 100:.0f}%）；西校区 {len(A & w)}/{len(w)}；没经过：" + "、".join(f"{a}·{q}" for a, q in al if q not in A)); sys.exit()
    if len(keys) != 1:                                # 几条赛道一起算，各开一个进程
        import subprocess
        ps = [(k, subprocess.Popen([sys.executable, "-X", "utf8", __file__, k] + sys.argv[1:][len(keys):] + ["--part"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)) for k in keys or TRACKS]
        for k, q in ps: print(q.communicate()[0].decode("utf8").rstrip(), flush=True)
        if SCOUT: sys.exit()
        rs = [json.load(open(os.path.join(T, f"_part_{k}.json"), encoding="utf8")) for k in TRACKS]
        json.dump(rs, open(out, "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
        print("写好", out, os.path.getsize(out) // 1024, "KB"); A = set(); from places import P
        n = sum(len(v) for v in P.values()); long = set()
        for r in rs:
            A |= set(r["via"]); long |= set(r["via"]) if r["len"] > 3500 else set(); print(f"  {r['name']}：{r['len']:.0f} 米，经过 {len(r['via'])}/{n} 个主要地点（{len(r['via']) / n * 100:.0f}%）")
        print(f"长线合起来 {len(long)}/{n}（{len(long) / n * 100:.0f}%）；所有赛道 {len(A)}/{n}（{len(A) / n * 100:.0f}%）；没经过：" + "、".join(f"{a}·{q[0]}" for a, v in P.items() for q in v if q[0] not in A))
    else:
        rec, log = work(keys[0]); print(log)
        json.dump(rec, open(os.path.join(T, f"_part_{keys[0]}.json"), "w", encoding="utf8"), ensure_ascii=False)
