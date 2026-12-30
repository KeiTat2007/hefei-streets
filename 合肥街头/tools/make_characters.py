# -*- coding: utf-8 -*-
"""由 Quaternius 的 CC0 基础人物和动画生成游戏人物。
1. 收窄英雄体型  2. 从身体网格长出上衣/长裤/鞋  3. 去掉被衣服盖住的身体  4. 动作重定向  5. 写成 glb
用法: python -X utf8 tools/make_characters.py"""
import json, os, struct, sys
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "art_src", "characters", "ubc")
ANIM = os.path.join(ROOT, "art_src", "animations", "ual", "AnimationLibrary_Godot_Standard.glb")
OUT = os.path.join(ROOT, "game", "assets", "chars")
os.makedirs(OUT, exist_ok=True)

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
CLIPS = ["Idle_Loop", "Walk_Loop", "Walk_Formal_Loop", "Jog_Fwd_Loop", "Sprint_Loop", "Crouch_Idle_Loop", "Crouch_Fwd_Loop",
         "Jump_Start", "Jump_Loop", "Jump_Land", "Driving_Loop", "Sitting_Idle_Loop", "Sitting_Talking_Loop", "Idle_Talking_Loop",
         "Interact", "PickUp_Table", "Dance_Loop", "Roll", "Hit_Chest", "Fixing_Kneeling"]


class G:
    def __init__(s, p):
        d = open(p, "rb").read()
        if d[:4] == b"glTF":
            n = struct.unpack("<I", d[12:16])[0]
            s.j = json.loads(d[20:20 + n])
            s.bufs = [d[28 + n:]]
        else:
            s.j = json.loads(d.decode("utf8"))
            s.bufs = [open(os.path.join(os.path.dirname(p), b["uri"]), "rb").read() for b in s.j["buffers"]]
        s.nodes = s.j["nodes"]
        s.parent = {c: i for i, n in enumerate(s.nodes) for c in n.get("children", [])}
        s.id = {n.get("name"): i for i, n in enumerate(s.nodes)}

    def acc(s, i):
        a = s.j["accessors"][i]
        v = s.j["bufferViews"][a["bufferView"]]
        t, c = CT[a["componentType"]], NC[a["type"]]
        o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        sz = np.dtype(t).itemsize * c
        st = v.get("byteStride", sz)
        b = s.bufs[v["buffer"]]
        if st == sz:
            r = np.frombuffer(b, t, a["count"] * c, o).reshape(-1, c)
        else:
            r = np.stack([np.frombuffer(b, t, c, o + k * st) for k in range(a["count"])])
        if a.get("normalized"):
            r = r.astype(np.float32) / np.iinfo(t).max
        return r

    def local(s, i):
        n = s.nodes[i]
        return np.array(n.get("translation", [0, 0, 0]), float), np.array(n.get("rotation", [0, 0, 0, 1]), float)

    def rest(s):
        out = {}
        def go(i):
            if i in out:
                return out[i]
            t, q = s.local(i)
            if i in s.parent:
                pt, pq = go(s.parent[i])
                t, q = pt + rot(pq, t), qmul(pq, q)
            out[i] = (t, q / np.linalg.norm(q))
            return out[i]
        for i in range(len(s.nodes)):
            go(i)
        return out


def qmul(a, b):
    ax, ay, az, aw = np.moveaxis(np.asarray(a), -1, 0)
    bx, by, bz, bw = np.moveaxis(np.asarray(b), -1, 0)
    return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], -1)


def qinv(q):
    return np.asarray(q) * np.array([-1, -1, -1, 1.0])


def rot(q, v):
    q, v = np.asarray(q), np.asarray(v)
    u, w = q[..., :3], q[..., 3:]
    t = 2 * np.cross(u, v)
    return v + w * t + np.cross(u, t)


def align(a, b):
    """把方向 a 转到 b 的最短旋转"""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    q = np.append(np.cross(a, b), 1 + a @ b)
    return q / np.linalg.norm(q)


# ---------- 骨骼对应 ----------
MAP = {"pelvis": "DEF-hips", "spine_01": "DEF-spine.001", "spine_02": "DEF-spine.002", "spine_03": "DEF-spine.003", "neck_01": "DEF-neck", "Head": "DEF-head", "root": "root"}
for s, S in (("l", "L"), ("r", "R")):
    MAP.update({f"clavicle_{s}": f"DEF-shoulder.{S}", f"upperarm_{s}": f"DEF-upper_arm.{S}", f"lowerarm_{s}": f"DEF-forearm.{S}", f"hand_{s}": f"DEF-hand.{S}",
                f"thigh_{s}": f"DEF-thigh.{S}", f"calf_{s}": f"DEF-shin.{S}", f"foot_{s}": f"DEF-foot.{S}", f"ball_{s}": f"DEF-toe.{S}"})
    for f, g in (("index", "f_index"), ("middle", "f_middle"), ("ring", "f_ring"), ("pinky", "f_pinky"), ("thumb", "thumb")):
        for k in "123":
            MAP[f"{f}_0{k}_{s}"] = f"DEF-{g}.0{k}.{S}"


def src_rest_local(g, i):
    return g.local(i)[1]


def retarget(src, dst, clips):
    """两套骨架的静止姿势都是 T 姿势；先对齐每根骨头的世界方向，再搬运相对静止姿势的转动"""
    rs, rd = src.rest(), dst.rest()
    kids = lambda g, i: [c for c in g.nodes[i].get("children", [])]
    fix = {}
    for d, s in MAP.items():
        di, si = dst.id[d], src.id[s]
        y = np.array([0, 1.0, 0])
        if d.startswith(("upperarm", "lowerarm", "thigh", "calf", "hand", "clavicle")):
            fix[d] = align(rot(rd[di][1], y), rot(rs[si][1], y))
        else:
            fix[d] = np.array([0, 0, 0, 1.0])
    order = []
    def walk(i):
        if dst.nodes[i].get("name") in MAP:
            order.append(i)
        for c in kids(dst, i):
            walk(c)
    walk(dst.id["root"])
    leg = lambda g, r, a, b: np.linalg.norm(r[g.id[a]][0] - r[g.id[b]][0])
    ratio = rd[dst.id["pelvis"]][0][1] / rs[src.id["DEF-hips"]][0][1]
    out = {}
    for an in src.j["animations"]:
        if an["name"] not in clips:
            continue
        ch = {}
        T = 0
        for c in an["channels"]:
            sm = an["samplers"][c["sampler"]]
            tt = src.acc(sm["input"])[:, 0].astype(float)
            ch[(c["target"]["node"], c["target"]["path"])] = (tt, src.acc(sm["output"]).astype(float), sm.get("interpolation"))
            T = max(T, tt[-1])
        n = max(2, int(round(T * 30)) + 1)
        t = np.linspace(0, T, n)
        def samp(node, path, default):
            if (node, path) not in ch:
                return np.repeat(np.asarray(default, float)[None], n, 0)
            tt, v, ip = ch[(node, path)]
            if ip == "CUBICSPLINE":
                v = v.reshape(len(tt), 3, -1)[:, 1]
            if len(tt) == 1:
                return np.repeat(v, n, 0)
            k = np.clip(np.searchsorted(tt, t, "right") - 1, 0, len(tt) - 2)
            f = ((t - tt[k]) / np.maximum(1e-9, tt[k + 1] - tt[k]))[:, None].clip(0, 1)
            a, b = v[k], v[k + 1]
            if path == "rotation":
                b = np.where((a * b).sum(-1, keepdims=True) < 0, -b, b)
                r = a * (1 - f) + b * f
                return r / np.linalg.norm(r, axis=-1, keepdims=True)
            return a * (1 - f) + b * f
        gs = {}
        def glob(i):
            if i in gs:
                return gs[i]
            lt, lq = src.local(i)
            lt, lq = samp(i, "translation", lt), samp(i, "rotation", lq)
            if i in src.parent:
                pt, pq = glob(src.parent[i])
                lt, lq = pt + rot(pq, lt), qmul(pq, lq)
            gs[i] = (lt, lq)
            return gs[i]
        tracks = {}
        gd = {}
        for i in order:
            nm = dst.nodes[i]["name"]
            si = src.id[MAP[nm]]
            delta = qmul(glob(si)[1], qinv(rs[si][1]))
            gq = qmul(delta, np.repeat(qmul(fix[nm], rd[i][1])[None], n, 0))
            gd[i] = gq
            p = dst.parent[i]
            pq = gd.get(p, np.repeat(rd[p][1][None], n, 0))
            # 原动作的站姿像拳手：两腿两臂收拢一点，手指放松
            deg = {"Idle_Loop": 7.0, "Idle_Talking_Loop": 6.0, "Walk_Loop": 2.0}.get(an["name"], 0.0)
            if deg and nm[-1] in "lr":
                h_ = np.radians(deg * (-0.5 if nm.endswith("_l") else 0.5))
                adj = np.repeat(np.array([[0, 0, np.sin(h_), np.cos(h_)]]), n, 0)
                if nm.startswith(("thigh", "upperarm")):
                    gq = qmul(adj, gq)
                elif nm.startswith("foot"):
                    pq = qmul(adj, pq)
            lq = qmul(qinv(pq), gq)
            if nm.startswith(("index", "middle", "ring", "pinky")) and an["name"] in ("Idle_Loop", "Idle_Talking_Loop", "Walk_Loop", "Walk_Formal_Loop", "Jog_Fwd_Loop"):
                rq = np.repeat(src_rest_local(dst, i)[None], n, 0)
                lq = np.where((lq * rq).sum(-1, keepdims=True) < 0, -lq, lq) * 0.45 + rq * 0.55
            lq /= np.linalg.norm(lq, axis=-1, keepdims=True)
            for k in range(1, n):
                if lq[k] @ lq[k - 1] < 0:
                    lq[k] = -lq[k]
            tracks[(i, "rotation")] = lq
            if nm == "pelvis":
                w = (glob(si)[0] - rs[si][0]) * ratio + rd[i][0]
                pr = rd[p]
                tracks[(i, "translation")] = rot(np.repeat(qinv(pr[1])[None], n, 0), w - pr[0])
        out[an["name"].replace("_Loop", "").replace("_Fwd", "")] = (t, tracks)
    return out


# ---------- 网格工具 ----------
def weld(p):
    k = np.round(p * 1e5).astype(np.int64)
    _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
    return first, inv.reshape(-1)


def vnorm(P, F):
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    N = np.zeros_like(P)
    for k in range(3):
        np.add.at(N, F[:, k], fn)
    return N / np.maximum(1e-12, np.linalg.norm(N, axis=1, keepdims=True))


def edges(F):
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    u, c = np.unique(e, axis=0, return_counts=True)
    return u, c


def smooth(X, E, n, lam=0.5, fixed=None):
    for _ in range(n):
        S = np.zeros_like(X)
        C = np.zeros((len(X), 1))
        np.add.at(S, E[:, 0], X[E[:, 1]])
        np.add.at(S, E[:, 1], X[E[:, 0]])
        np.add.at(C, E[:, 0], 1)
        np.add.at(C, E[:, 1], 1)
        d = np.where(C > 0, S / np.maximum(C, 1) - X, 0)
        if fixed is not None:
            d[fixed] = 0
        X = X + lam * d
    return X


def split(P, WD, A, F, val, mask):
    """沿 val=0 的面切开跨越的三角形；只处理三个顶点都满足 mask 的面。A 是要跟着插值的属性"""
    P, WD, A, val, mask = list(P), list(WD), list(A), list(val), list(mask)
    cache, out = {}, []
    def mid(a, b):
        k = (min(a, b), max(a, b))
        if k not in cache:
            t = val[a] / (val[a] - val[b])
            cache[k] = len(P)
            for L in (P, WD, A):
                L.append(L[a] * (1 - t) + L[b] * t)
            val.append(0.0)
            mask.append(True)
        return cache[k]
    for f in F.tolist():
        v = [val[i] for i in f]
        if not all(mask[i] for i in f) or min(v) >= -1e-5 or max(v) <= 1e-5:
            out.append(f)
            continue
        poly = {True: [], False: []}
        for i in range(3):
            a, b = f[i], f[(i + 1) % 3]
            for s_ in (True, False):
                if (val[a] >= -1e-5) if s_ else (val[a] <= 1e-5):
                    poly[s_].append(a)
            if (val[a] > 1e-5 and val[b] < -1e-5) or (val[a] < -1e-5 and val[b] > 1e-5):
                m = mid(a, b)
                poly[True].append(m)
                poly[False].append(m)
        for q in poly.values():
            for i in range(1, len(q) - 1):
                out.append([q[0], q[i], q[i + 1]])
    return np.array(P), np.array(WD), np.array(A), np.array(out)


def shell(P, N, F, region, off, iters, snap=None, minoff=0.004, post=3, floor=None):
    """在 region 覆盖的身体表面外长一层布料。返回 顶点号, 位置, 面, 边界边"""
    f = F[region[F].all(1)]
    # 只留最大的连通块，去掉零碎三角形
    used = np.unique(f)
    re = -np.ones(len(P), int)
    re[used] = np.arange(len(used))
    f = re[f]
    e, c = edges(f)
    lab = np.arange(len(used))
    while True:
        m = np.minimum(lab[e[:, 0]], lab[e[:, 1]])
        l2 = lab.copy()
        np.minimum.at(l2, e[:, 0], m)
        np.minimum.at(l2, e[:, 1], m)
        if (l2 == lab).all():
            break
        lab = l2
    big = [k for k in np.unique(lab) if (lab == k).sum() > 60]
    ok = np.isin(lab, big)
    f = f[ok[f].all(1)]
    e, c = edges(f)
    be = e[c == 1]
    bnd = np.unique(be)
    p0 = P[used]
    n0 = smooth(N[used], e, 6)
    n0 /= np.maximum(1e-9, np.linalg.norm(n0, axis=1, keepdims=True))
    inner = e[~(np.isin(e[:, 0], bnd) | np.isin(e[:, 1], bnd))]
    o = off(p0)[:, None]
    X = p0.copy()
    for it in range(iters):
        Y = smooth(X, e, 1)
        Z = smooth(X, be, 1)
        X = Y
        X[bnd] = Z[bnd]
    X = X + n0 * o
    for it in range(post):
        d = ((X - p0) * n0).sum(1, keepdims=True)
        X = X + n0 * np.maximum(0, np.minimum(o, minoff + o * 0.35 if floor is None else floor(p0)[:, None]) - d)
        Y = smooth(X, e, 1)
        Z = smooth(X, be, 2)
        Y[bnd] = Z[bnd]
        X = Y
    d = ((X - p0) * n0).sum(1, keepdims=True)
    X = X + n0 * np.maximum(0, (minoff if floor is None else floor(p0)[:, None]) - d)
    if snap is not None:
        X[bnd] = snap(X[bnd])
    return used, X, f, be


def build(body):
    male = body == "male"
    g = G(os.path.join(SRC, f"Superhero_{'Male' if male else 'Female'}_FullBody.gltf"))
    skin = g.j["skins"][0]
    joints = skin["joints"]
    names = [g.nodes[i]["name"] for i in joints]
    J = {n: k for k, n in enumerate(names)}
    rest = g.rest()
    jp = {n: rest[g.id[n]][0] for n in names}
    ibm = g.acc(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
    err = max(np.abs(ibm[k][:3, 3] + rot(qinv(rest[joints[k]][1]), rest[joints[k]][0])).max() for k in range(len(joints)))
    print(body, "绑定姿势与静止姿势最大偏差", round(float(err), 5))

    parts = {}
    for m in g.j["meshes"]:
        pr = m["primitives"][0]
        a = pr["attributes"]
        mat = g.j["materials"][pr["material"]]["name"]
        key = "brow" if "Hair" in mat else ("eye" if "Eye" in mat else "body")
        parts[key] = dict(P=g.acc(a["POSITION"]).astype(float), N=g.acc(a["NORMAL"]).astype(float), UV=g.acc(a["TEXCOORD_0"]).astype(float),
                          Jn=g.acc(a["JOINTS_0"]).astype(int), W=g.acc(a["WEIGHTS_0"]).astype(float), F=g.acc(pr["indices"]).astype(int).reshape(-1, 3))
    b = parts["body"]
    P, W, Jn, F = b["P"].copy(), b["W"] / b["W"].sum(1, keepdims=True), b["Jn"], b["F"]
    def group(*keys):
        ids = [J[n] for n in names if n.startswith(keys)]
        return (W * np.isin(Jn, ids)).sum(1)

    # 收窄：四肢绕骨轴缩小，躯干左右和前后略收
    limb = {"upperarm": 0.80, "lowerarm": 0.86, "thigh": 0.90, "calf": 0.90} if male else {"upperarm": 0.90, "lowerarm": 0.94, "thigh": 0.94, "calf": 0.95}
    nxt = {"upperarm": "lowerarm", "lowerarm": "hand", "thigh": "calf", "calf": "foot"}
    D = np.zeros_like(P)
    for l, s in limb.items():
        for sd in "lr":
            a, z = jp[f"{l}_{sd}"], jp[f"{nxt[l]}_{sd}"]
            ax = (z - a) / np.linalg.norm(z - a)
            r = P - a
            radial = r - (r @ ax)[:, None] * ax
            D += radial * (s - 1) * group(f"{l}_{sd}")[:, None]
    tw = group("spine", "clavicle", "pelvis")[:, None]
    c = np.array([0, 0, jp["spine_02"][2]])
    r = P - c
    D += tw * np.stack([r[:, 0] * (-0.09 if male else -0.02), 0 * r[:, 0], r[:, 2] * (-0.06 if male else 0.0)], 1)
    P = P + D

    first, inv = weld(b["P"])
    nj = len(names)
    WD = np.zeros((len(P), nj))
    np.add.at(WD, (np.repeat(np.arange(len(P)), 4), Jn.reshape(-1)), W.reshape(-1))
    elbow, wrist = abs(jp["lowerarm_l"][0]), abs(jp["hand_l"][0])
    hip = jp["pelvis"][1]
    ankle = jp["foot_l"][1]
    chest = jp["spine_03"][1]
    crotch = hip - 0.10
    grp = lambda wd, *k: wd[:, [J[n] for n in names if n.startswith(k)]].sum(1)
    ARM = ("upperarm", "lowerarm", "hand", "index", "middle", "ring", "pinky", "thumb")
    SLEEVE = {"tee": elbow - 0.035, "jacket": wrist - 0.012}
    HEM = {"tee": hip - 0.045, "jacket": hip - 0.075}
    PHI, PLO = hip + 0.03, ankle - 0.02

    # 身体（带接缝的原网格）保持不动；衣服用焊接后的网格，先沿袖口、下摆、裤腰、裤脚切开
    wF = inv[F]
    wF = wF[(wF[:, 0] != wF[:, 1]) & (wF[:, 1] != wF[:, 2]) & (wF[:, 0] != wF[:, 2])]
    n_body = len(first)
    wP, wWD = P[first], WD[first]
    dummy = np.zeros((n_body, 1))
    for h in sorted([*HEM.values(), PHI, PLO]):
        wP, wWD, dummy, wF = split(wP, wWD, dummy, wF, wP[:, 1] - h, grp(wWD, *ARM) < 0.3)
    for sl in SLEEVE.values():
        wP, wWD, dummy, wF = split(wP, wWD, dummy, wF, np.abs(wP[:, 0]) - sl, grp(wWD, *ARM) > 0.3)
    wJ = np.argsort(-wWD, 1)[:, :4]
    wW = np.take_along_axis(wWD, wJ, 1)
    wW /= wW.sum(1, keepdims=True)
    wN = vnorm(wP, wF)
    if (wN[:n_body] * b["N"][first]).sum() < 0:
        wN = -wN
    gw = lambda *k: grp(wWD, *k)
    neck, head = gw("neck_01"), gw("Head")
    arm = gw(*ARM)
    foot = gw("foot", "ball")
    ax = np.abs(wP[:, 0])
    y = wP[:, 1]

    def make_top(kind, o_body, o_sleeve, it):
        sleeve, hem = SLEEVE[kind], HEM[kind]
        reg = (neck + head < 0.50) & (foot < .1) & np.where(arm > 0.3, ax < sleeve + 1e-4, y > hem - 1e-4)
        def off(p):
            a = np.abs(p[:, 0])
            k = np.clip((a - 0.17) / 0.1, 0, 1) * (p[:, 1] > chest)
            o = o_body * (1 - k) + o_sleeve * k
            low = np.clip((hem + 0.22 - p[:, 1]) / 0.22, 0, 1) * (1 - k)
            cuff = np.clip((a - sleeve + 0.12) / 0.12, 0, 1) * k
            return o + low * 0.016 + cuff * 0.006
        def floor(p):
            return np.where((p[:, 1] < PHI + 0.05) & (np.abs(p[:, 0]) < 0.3), 0.020, 0.006)
        def snap(q):
            q = q.copy()
            low = q[:, 1] < hem + 0.05
            q[low, 1] = hem
            sl = np.abs(q[:, 0]) > sleeve - 0.05
            q[sl, 0] = np.sign(q[sl, 0]) * sleeve
            return q
        used, X, f, be = shell(wP, wN, wF, reg, off, it, snap, floor=floor)
        return reg, (used, drape(used, X, hem, kind), f, be)

    def drape(used, X, hem, kind):
        """衣服从胸背处自然垂下：每一层取平滑外轮廓，越往下不再收腰，也不贴着臀腿走"""
        t = (arm[used] < 0.35)
        q = X[t]
        zc = np.median(q[:, 2])
        T, H = 40, 26
        ys = np.linspace(chest + 0.02, hem, H)
        th = np.arctan2(X[:, 0], X[:, 2] - zc) % (2 * np.pi)
        r = np.hypot(X[:, 0], X[:, 2] - zc)
        R = np.zeros((H, T))
        for a, yy in enumerate(ys):
            m = t & (np.abs(X[:, 1] - yy) < 0.045)
            for b_ in range(T):
                c_ = 2 * np.pi * b_ / T
                d = np.abs((th[m] - c_ + np.pi) % (2 * np.pi) - np.pi)
                R[a, b_] = r[m][np.argsort(d)[:5]].max()
            # 取凸轮廓，抹平臀缝和腹沟
            pt = np.stack([np.sin(2 * np.pi * np.arange(T) / T), np.cos(2 * np.pi * np.arange(T) / T)], 1)
            P2 = pt * R[a][:, None]
            for b_ in range(T):
                R[a, b_] = max(R[a, b_], (P2 @ pt[b_]).max() * 0.965)
        for a in range(1, H):
            R[a] = np.maximum(R[a], R[a - 1] * (0.988 if male else 0.976))
        for _ in range(3):
            R = (np.roll(R, 1, 1) + R * 2 + np.roll(R, -1, 1)) / 4
            R[1:-1] = (R[:-2] + R[1:-1] * 2 + R[2:]) / 4
        fy = np.clip((chest + 0.02 - X[:, 1]) / (chest + 0.02 - hem), 0, 1) * (H - 1)
        i0 = np.minimum(fy.astype(int), H - 2)
        fa = th / (2 * np.pi) * T
        j0 = fa.astype(int) % T
        u, v = fy - i0, fa - np.floor(fa)
        G_ = (R[i0, j0] * (1 - v) + R[i0, (j0 + 1) % T] * v) * (1 - u) + (R[i0 + 1, j0] * (1 - v) + R[i0 + 1, (j0 + 1) % T] * v) * u
        k = np.clip((chest + 0.02 - X[:, 1]) / 0.12, 0, 1) * t
        k = k * k * (3 - 2 * k)
        # 细微的竖向褶皱，免得像个筒
        fold = 0.004 * np.sin(th * 9 + X[:, 1] * 11) * np.clip((chest - X[:, 1]) / 0.3, 0, 1)
        nr = r + (np.maximum(r, G_ + fold) - r) * k
        Y = X.copy()
        Y[:, 0] = np.sin(th) * nr
        Y[:, 2] = zc + np.cos(th) * nr
        return Y

    def make_pants():
        reg = (y < PHI + 1e-4) & (y > PLO - 1e-4) & (arm < 0.1)
        off = lambda p: 0.007 + 0.012 * np.clip((crotch - p[:, 1]) / 0.5, 0, 1) + 0.010 * np.clip((ankle + 0.25 - p[:, 1]) / 0.25, 0, 1)
        def snap(q):
            q = q.copy()
            q[q[:, 1] > PHI - 0.05, 1] = PHI
            q[q[:, 1] < PLO + 0.05, 1] = PLO
            return q
        return reg, shell(wP, wN, wF, reg, off, 8, snap)

    def make_shoes():
        """沿脚长方向放样，得到平底、圆头的运动鞋"""
        V, FF, WW = [], [], []
        hi = ankle + 0.03
        for sd in (1, -1):
            m = (wP[:, 0] * sd > 0) & (y < hi) & (foot > 0.3)
            q = wP[m]
            wq = wWD[m]
            z0, z1 = q[:, 2].min() - 0.012, q[:, 2].max() + 0.014
            K, R = 14, 16
            u = np.linspace(0, 1, K)
            u = u * u * (3 - 2 * u) * 0.5 + u * 0.5
            zs = z0 + (z1 - z0) * u
            cen, wid, top = [], [], []
            for z in zs:
                n = np.abs(q[:, 2] - np.clip(z, z0 + 0.02, z1 - 0.025)) < 0.022
                n &= q[:, 1] < 0.075
                x0, x1 = q[n, 0].min(), q[n, 0].max()
                n2 = np.abs(q[:, 2] - np.clip(z, z0 + 0.02, z1 - 0.025)) < 0.022
                cen.append((x0 + x1) / 2)
                wid.append((x1 - x0) / 2 + 0.010)
                top.append(q[n2, 1].max() + 0.012)
            cen, wid, top = [np.convolve(np.pad(np.array(v), 1, "edge"), [.25, .5, .25], "valid") for v in (cen, wid, top)]
            endr = np.minimum(1, np.minimum(u / 0.10, (1 - u) / 0.16))
            endr = np.sqrt(np.clip(1 - (1 - endr) ** 2, 0.05, 1))
            base = len(V)
            for k in range(K):
                h = max(0.035, top[k]) * (0.45 + 0.55 * endr[k])
                for r in range(R):
                    a = 2 * np.pi * r / R
                    cx, sy = np.sign(np.cos(a)) * abs(np.cos(a)) ** 0.62, np.sin(a)
                    yy = -0.012 if sy < -0.3 else (h * max(0.0, sy) ** 0.85 if sy > 0.05 else 0.016)
                    ww = wid[k] * endr[k] * (0.96 if sy < -0.3 else 1.0) * (1 - 0.18 * max(0, sy))
                    V.append([cen[k] + cx * ww, yy, zs[k]])
                    d = ((q - np.array([V[-1][0], min(yy, 0.08), zs[k]])) ** 2).sum(1)
                    WW.append(wq[np.argsort(d)[:6]].mean(0))
            for k in range(K - 1):
                for r in range(R):
                    a, b_, c_, d_ = base + k * R + r, base + k * R + (r + 1) % R, base + (k + 1) * R + r, base + (k + 1) * R + (r + 1) % R
                    FF += [[a, c_, b_], [b_, c_, d_]]
            for k, flip in ((0, False), (K - 1, True)):
                for r in range(1, R - 1):
                    t = [base + k * R, base + k * R + r, base + k * R + r + 1]
                    FF.append(t[::-1] if flip else t)
        return np.array(V), np.array(FF), np.array(WW)

    def pack(items):
        """拼成一个衣物网格；顶点色 R 标区域：0 上衣 .25 裤 .5 鞋；G 边缘内侧变暗"""
        V, Nn, C, U0, U1, JJ, WW, FF = [], [], [], [], [], [], [], []
        base = 0
        for rid, it in items:
            if len(it) == 3:
                X, f, wd = it
                a_, b_, c_ = X[f[:, 0]], X[f[:, 1]], X[f[:, 2]]
                if (np.cross(b_ - a_, c_ - a_) * (a_ - X.mean(0) * np.array([0, 1, 1]) - np.stack([np.sign(a_[:, 0]) * np.abs(X[:, 0]).mean(), 0 * a_[:, 0], 0 * a_[:, 0]], 1))).sum() < 0:
                    f = f[:, ::-1]                      # 面朝外
                n = vnorm(X, f)
                jj = np.argsort(-wd, 1)[:, :4]
                ww = np.take_along_axis(wd, jj, 1)
                Xa, Na, faces, ao = X, n, f, np.ones(len(X))
                ar = np.zeros(len(X))
            else:
                used, X, f, be = it
                n = vnorm(X, f)
                if (n * wN[used]).sum() < 0:
                    n = -n
                bi = np.unique(be)
                re = -np.ones(len(X), int)
                re[bi] = np.arange(len(bi)) + len(X)
                fe = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
                key = {tuple(sorted(q)) for q in be.tolist()}
                fe = np.array([q for q in fe.tolist() if tuple(sorted(q)) in key])
                inn = X[bi] - n[bi] * 0.016
                rim = np.concatenate([np.stack([fe[:, 1], fe[:, 0], re[fe[:, 0]]], 1), np.stack([fe[:, 1], re[fe[:, 0]], re[fe[:, 1]]], 1)])
                Xa = np.concatenate([X, inn])
                Na = np.concatenate([n, n[bi]])
                src = np.concatenate([used, used[bi]])
                faces, ao = np.concatenate([f, rim]), np.concatenate([np.ones(len(X)), np.full(len(bi), 0.35)])
                jj, ww, ar = wJ[src], wW[src].copy(), arm[src]
                if rid == 0.0:
                    wd = wWD[src].copy()
                    for sd in "lr":
                        g_ = wd[:, J[f"thigh_{sd}"]] * 0.55
                        wd[:, J[f"thigh_{sd}"]] -= g_
                        wd[:, J["pelvis"]] += g_
                    jj = np.argsort(-wd, 1)[:, :4]
                    ww = np.take_along_axis(wd, jj, 1)
                    ww /= ww.sum(1, keepdims=True)
            V.append(Xa)
            Nn.append(Na)
            C.append(np.stack([np.full(len(Xa), rid), ao, np.zeros(len(Xa)), np.ones(len(Xa))], 1))
            U0.append(Xa[:, :2])
            U1.append(np.stack([Xa[:, 2], ar], 1))
            JJ.append(jj)
            WW.append(ww)
            FF.append(faces + base)
            base += len(Xa)
        return dict(P=np.concatenate(V), N=np.concatenate(Nn), C=np.concatenate(C), UV=np.concatenate(U0), UV2=np.concatenate(U1), Jn=np.concatenate(JJ), W=np.concatenate(WW), F=np.concatenate(FF))

    pants, shoes = make_pants(), make_shoes()
    meshes = {}
    vN = b["N"]
    oy, oa, oax = P[:, 1], grp(WD, *ARM), np.abs(P[:, 0])
    onh = grp(WD, "neck_01", "Head")
    for nm, sh in (("tee", make_top("tee", 0.012, 0.013, 12)), ("jacket", make_top("jacket", 0.022, 0.014, 16))):
        # 衣服完全盖住的身体去掉；袖口、领口留出余量
        hide = np.where(oa > 0.3, oax < SLEEVE[nm] - 0.05, oy < chest + 0.10) & (onh < 0.02)
        ff = F[~hide[F].all(1)]
        used = np.unique(ff)
        re = -np.ones(len(P), int)
        re[used] = np.arange(len(used))
        PP = P.copy()
        ins = np.where(oa > 0.3, oax < SLEEVE[nm] + 0.004, True) & (onh < 0.5)
        PP[ins] -= vN[ins] * 0.007
        meshes["skin_" + nm] = dict(P=PP[used], N=vN[used], UV=b["UV"][used], Jn=Jn[used], W=W[used], F=re[ff], mat="skin")
        w = pack([(0.0, sh[1]), (0.25, pants[1]), (0.5, shoes)])
        w["mat"] = "wear"
        meshes["wear_" + nm] = w
    for k in ("eye", "brow"):
        q = parts[k]
        meshes[k] = dict(P=q["P"], N=q["N"], UV=q["UV"], Jn=q["Jn"], W=q["W"], F=q["F"], mat=k)
    hairs = ["Hair_SimpleParted", "Hair_Buzzed"] if male else ["Hair_Long", "Hair_Buns", "Hair_BuzzedFemale"]
    for h in hairs:
        hg = G(os.path.join(SRC, h + ".gltf"))
        hs = [hg.nodes[i]["name"] for i in hg.j["skins"][0]["joints"]]
        pr = hg.j["meshes"][0]["primitives"][0]
        a = pr["attributes"]
        hp = hg.acc(a["POSITION"]).astype(float)
        # 发型是按常规头位做的，挪到当前身体的头骨上
        d = jp["Head"] - hg.rest()[hg.id["Head"]][0]
        remap = np.array([J.get(n, J["Head"]) for n in hs])
        meshes[h] = dict(P=hp + d, N=hg.acc(a["NORMAL"]).astype(float), UV=hg.acc(a["TEXCOORD_0"]).astype(float), Jn=remap[hg.acc(a["JOINTS_0"]).astype(int)],
                         W=hg.acc(a["WEIGHTS_0"]).astype(float), F=hg.acc(pr["indices"]).astype(int).reshape(-1, 3), mat="hair")
        print("  发型", h, "头骨偏移", np.round(d, 3))
    write(body, g, joints, names, meshes, retarget(G(ANIM), g, CLIPS))


def write(body, g, joints, names, meshes, anims):
    buf = bytearray()
    j = dict(asset=dict(version="2.0", generator="HeFei make_characters"), scene=0, scenes=[dict(nodes=[0])], nodes=[], meshes=[], skins=[], materials=[], accessors=[], bufferViews=[], animations=[])
    def put(arr, typ, target=None, mm=False):
        while len(buf) % 4:
            buf.append(0)
        v = dict(buffer=0, byteOffset=len(buf), byteLength=arr.nbytes)
        if target:
            v["target"] = target
        buf.extend(arr.tobytes())
        j["bufferViews"].append(v)
        a = dict(bufferView=len(j["bufferViews"]) - 1, componentType={np.dtype(np.float32): 5126, np.dtype(np.uint16): 5123, np.dtype(np.uint32): 5125}[arr.dtype], count=len(arr), type=typ)
        if mm:
            a["min"] = np.atleast_1d(arr.min(0)).tolist()
            a["max"] = np.atleast_1d(arr.max(0)).tolist()
        j["accessors"].append(a)
        return len(j["accessors"]) - 1
    # 骨架
    j["nodes"].append(dict(name="Rig", children=[]))
    idx = {}
    def add(i):
        n = g.nodes[i]
        k = len(j["nodes"])
        idx[i] = k
        q = dict(name=n["name"])
        for a in ("translation", "rotation"):
            if a in n:
                q[a] = n[a]
        j["nodes"].append(q)
        ch = [add(c) for c in n.get("children", []) if "mesh" not in g.nodes[c]]
        if ch:
            q["children"] = ch
        return k
    j["nodes"][0]["children"].append(add(g.id["root"]))
    js = [i for i in joints]
    rest = g.rest()
    ib = []
    for i in js:
        t, q = rest[i]
        m = np.eye(4)
        for c in range(3):
            m[:3, c] = rot(qinv(q), np.eye(3)[c])
        m[:3, 3] = rot(qinv(q), -t)
        ib.append(m.T.reshape(-1))
    j["skins"].append(dict(joints=[idx[i] for i in js], inverseBindMatrices=put(np.array(ib, np.float32), "MAT4")))
    mats = {}
    tris = {}
    for nm, m in meshes.items():
        if m["mat"] not in mats:
            mats[m["mat"]] = len(j["materials"])
            j["materials"].append(dict(name=m["mat"], pbrMetallicRoughness=dict(metallicFactor=0.0, roughnessFactor=0.8)))
        n = m["N"] / np.maximum(1e-9, np.linalg.norm(m["N"], axis=1, keepdims=True))
        w = m["W"] / np.maximum(1e-9, m["W"].sum(1, keepdims=True))
        at = dict(POSITION=put(m["P"].astype(np.float32), "VEC3", 34962, True), NORMAL=put(n.astype(np.float32), "VEC3", 34962), TEXCOORD_0=put(m["UV"].astype(np.float32), "VEC2", 34962),
                  JOINTS_0=put(m["Jn"].astype(np.uint16), "VEC4", 34962), WEIGHTS_0=put(w.astype(np.float32), "VEC4", 34962))
        if "UV2" in m:
            at["TEXCOORD_1"] = put(m["UV2"].astype(np.float32), "VEC2", 34962)
        if "C" in m:
            at["COLOR_0"] = put(m["C"].astype(np.float32), "VEC4", 34962)
        j["meshes"].append(dict(name=nm, primitives=[dict(attributes=at, indices=put(m["F"].reshape(-1).astype(np.uint32), "SCALAR", 34963), material=mats[m["mat"]])]))
        j["nodes"].append(dict(name=nm, mesh=len(j["meshes"]) - 1, skin=0))
        j["nodes"][0]["children"].append(len(j["nodes"]) - 1)
        tris[nm] = len(m["F"])
    for nm, (t, tr) in anims.items():
        a = dict(name=nm, channels=[], samplers=[])
        ti = put(t.astype(np.float32), "SCALAR", None, True)
        for (i, path), v in tr.items():
            a["samplers"].append(dict(input=ti, output=put(v.astype(np.float32), "VEC4" if path == "rotation" else "VEC3"), interpolation="LINEAR"))
            a["channels"].append(dict(sampler=len(a["samplers"]) - 1, target=dict(node=idx[i], path=path)))
        j["animations"].append(a)
    while len(buf) % 4:
        buf.append(0)
    j["buffers"] = [dict(byteLength=len(buf))]
    s = json.dumps(j, separators=(",", ":")).encode()
    s += b" " * (-len(s) % 4)
    with open(os.path.join(OUT, body + ".glb"), "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(s) + len(buf)) + struct.pack("<I4s", len(s), b"JSON") + s + struct.pack("<I4s", len(buf), b"BIN\0") + buf)
    print(body, "三角形", tris, "动作", len(anims), "文件", (28 + len(s) + len(buf)) // 1024, "KB")


def textures():
    def cp(a, b, size, mode="RGB", **k):
        Image.open(os.path.join(SRC, a)).convert(mode).resize((size, size), Image.LANCZOS).save(os.path.join(OUT, b), **k)
    for s, t in (("Male", "male"), ("Female", "female")):
        lig = "T_Superhero_Male_Ligh.png" if s == "Male" else "T_Superhero_Female_Light_BaseColor.png"
        im = np.asarray(Image.open(os.path.join(SRC, lig)).convert("RGB").resize((1024, 1024), Image.LANCZOS)).astype(float) / 255
        g_ = im.mean(-1, keepdims=True)
        im = (im * 0.80 + g_ * 0.20) ** 0.72 * np.array([1.06, 1.0, 0.95])
        Image.fromarray((im.clip(0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, f"{t}_skin.jpg"), quality=92)
        cp(f"T_Superhero_{s}_Normal.png", f"{t}_n.jpg", 1024, quality=92)
        cp(f"T_Superhero_{s}_Roughness.png", f"{t}_r.jpg", 512, "L", quality=90)
    for k in "12":
        im = Image.open(os.path.join(SRC, f"T_Hair_{k}_BaseColor.png"))
        print("发色贴图", k, im.mode, im.size)
        im.convert("RGBA").resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, f"hair{k}.png"))
    cp("T_Eye_Brown.png", "eye.png", 256)


if __name__ == "__main__":
    textures()
    for b in ("male", "female"):
        build(b)
