# -*- coding: utf-8 -*-
"""由微软 Rocketbox(MIT) 写实人物生成游戏人物：
1. 解码网格，去掉用不到的表情骨头  2. 深色头发、衣服可换色的遮罩  3. 动作：Rocketbox 动捕 + Quaternius UAL 重定向
用法: python -X utf8 -I tools/make_people.py [mesh] [anim]
输出 game/assets/people/*.glb *.png，game/data/anims.bin/json（再由 tools/bake_anims.gd 存成动作库）"""
import json, math, os, struct, sys, zlib
import multiprocessing as mp
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rbox
from make_characters import G, qmul, qinv, rot, align
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "art_src", "characters", "rocketbox")
UAL = os.path.join(ROOT, "art_src", "animations", "ual", "AnimationLibrary_Godot_Standard.glb")
OUT = os.path.join(ROOT, "game", "assets", "people")
WORK = os.path.join(ROOT, "art_src", "work")

# 名字: (性别, 头发压深程度)
PEOPLE = {
    "Business_Female_03": ("f", .3), "Business_Female_04": ("f", .8), "Business_Male_02": ("m", 0), "Business_Male_06": ("m", .3), "Chef_Female_01": ("f", 0),
    "Construction_Male_02": ("m", 0), "Female_Adult_02": ("f", .8), "Female_Adult_03": ("f", 0), "Female_Adult_05": ("f", .6), "Female_Adult_08": ("f", .85),
    "Female_Adult_09": ("f", .9), "Female_Adult_12": ("f", .9), "Female_Adult_14": ("f", .95), "Male_Adult_01": ("m", .7), "Male_Adult_02": ("m", .6),
    "Male_Adult_03": ("m", 0), "Male_Adult_06": ("m", .85), "Male_Adult_07": ("m", .6), "Male_Adult_08": ("m", .9), "Male_Adult_09": ("m", 0),
    "Male_Adult_10": ("m", 0), "Male_Adult_13": ("m", .8), "Male_Adult_14": ("m", .8), "Male_Adult_20": ("m", .8),
    "Security_Male_01": ("m", .3), "Sports_Male_04": ("m", .8),
}
# 换成东亚面孔：同一套脸部拓扑，按比例混合三张东亚男脸或一张东亚女脸。值：(混合程度, {脸: 权重}, 肤色)
A9, A10, B2, F3 = "Male_Adult_09", "Male_Adult_10", "Business_Male_02", "Female_Adult_03"
LIGHT, MID, TAN = (222, 180, 150), (209, 164, 131), (192, 145, 112)
FACES = {
    "Male_Adult_01": (.92, {A9: .45, B2: .55}, LIGHT), "Male_Adult_02": (.88, {A10: .6, A9: .4}, MID), "Male_Adult_06": (.88, {B2: .7, A10: .3}, LIGHT), "Male_Adult_07": (.72, {A10: .5, B2: .5}, TAN),
    "Male_Adult_08": (.88, {B2: .45, A9: .2, A10: .35}, MID), "Male_Adult_13": (.82, {A9: .75, A10: .25}, MID), "Male_Adult_14": (.72, {B2: .5, A9: .5}, MID), "Male_Adult_20": (.9, {A10: .3, A9: .7}, LIGHT),
    "Business_Male_06": (.85, {A10: .75, B2: .25}, TAN), "Construction_Male_02": (.7, {A9: .5, A10: .5}, TAN), "Security_Male_01": (.7, {B2: .5, A10: .5}, TAN), "Male_Adult_03": (.68, {B2: .4, A9: .6}, MID),
    "Sports_Male_04": (.88, {B2: .35, A10: .65}, TAN), A9: (0, {}, MID), A10: (0, {}, MID), B2: (0, {}, LIGHT),
    "Female_Adult_02": (.75, {F3: 1}, LIGHT), "Female_Adult_05": (.8, {F3: 1}, LIGHT), "Female_Adult_08": (.7, {F3: 1}, MID), "Female_Adult_09": (.72, {F3: 1}, MID), "Female_Adult_12": (.65, {F3: 1}, LIGHT),
    "Female_Adult_14": (.8, {F3: 1}, LIGHT), "Business_Female_03": (.45, {F3: 1}, MID), "Business_Female_04": (.78, {F3: 1}, LIGHT), "Chef_Female_01": (0, {}, MID), F3: (0, {}, LIGHT),
}
WEST = ["Male_Adult_01", "Male_Adult_07", "Male_Adult_08", "Male_Adult_20"]
BANGS = {"Female_Adult_12", "Business_Female_03", F3, "Chef_Female_01"}
# 长袖：只有手和脖子可能露皮肤
LONG = {"Business_Female_03", "Business_Female_04", "Business_Male_02", "Business_Male_06", "Construction_Male_02", "Female_Adult_02", "Female_Adult_05", "Female_Adult_09", "Female_Adult_12",
        "Female_Adult_14", "Male_Adult_02", "Male_Adult_03", "Male_Adult_07", "Male_Adult_10", "Male_Adult_13", "Male_Adult_14", "Security_Male_01"}
THR = {"Business_Female_04": 30, "Sports_Male_04": 34, "Male_Adult_01": 40, "Female_Adult_05": 34, "Male_Adult_02": 30, "Female_Adult_12": 24}
EXPR = {"blink": ("EyeBlinkLeft", "EyeBlinkRight"), "smile": ("MouthSmileLeft", "MouthSmileRight"), "jaw": ("JawOpen",)}
FACE = {"MJaw", "LEye", "REye", "LEyeBlinkTop", "REyeBlinkTop", "LUpperlip", "RUpperlip", "LMouthCorner", "RMouthCorner"}
BODY = ["Pelvis", "Spine", "Spine1", "Spine2", "Neck", "Head"] + [f"{s} {b}" for s in "LR" for b in ("Thigh", "Calf", "Foot", "Toe0", "Clavicle", "UpperArm", "Forearm", "Hand")]
BODY += [f"{s} Finger{f}{k}" for s in "LR" for f in range(5) for k in ("", "1", "2")]
KEEP = BODY + sorted(FACE)
nn = lambda n: n.replace("Bip01 ", "").replace(" ", "_")


def mat(t, q):
    x, y, z, w = q
    m = np.eye(4)
    m[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    m[:3, 3] = t
    return m


def worlds(b):
    W = {}

    def go(i):
        if i not in W:
            n = b.nodes[i]
            assert np.allclose(n.get("scale", 1), 1, atol=1e-3) or "mesh" in n, n
            m = mat(n.get("translation", (0, 0, 0)), n.get("rotation", (0, 0, 0, 1)))
            W[i] = go(b.parent[i]) @ m if i in b.parent else m
        return W[i]
    for i in range(len(b.nodes)):
        go(i)
    return W


IMP = """[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://assets/people/%s"

[params]

compress/mode=2
compress/high_quality=false
compress/normal_map=%d
mipmaps/generate=true
detect_3d/compress_to=0
"""


# ---------- 写 glb ----------
class Glb:
    def __init__(s):
        s.b = bytearray()
        s.j = dict(asset={"version": "2.0", "generator": "hefei make_people"}, scene=0, scenes=[{"nodes": []}], nodes=[], meshes=[], accessors=[], bufferViews=[], skins=[], materials=[])

    def acc(s, a, typ, ct, target=None, mm=False):
        while len(s.b) % 4:
            s.b.append(0)
        v = dict(buffer=0, byteOffset=len(s.b), byteLength=a.nbytes)
        if target:
            v["target"] = target
        s.b += a.tobytes()
        s.j["bufferViews"].append(v)
        d = dict(bufferView=len(s.j["bufferViews"]) - 1, componentType=ct, count=len(a), type=typ)
        if mm:
            d["min"], d["max"] = a.min(0).tolist(), a.max(0).tolist()
        s.j["accessors"].append(d)
        return len(s.j["accessors"]) - 1

    def save(s, p):
        while len(s.b) % 4:
            s.b.append(0)
        s.j["buffers"] = [{"byteLength": len(s.b)}]
        j = json.dumps(s.j, separators=(",", ":")).encode()
        j += b" " * (-len(j) % 4)
        open(p, "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(s.b)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(s.b), b"BIN\0") + bytes(s.b))


# ---------- 颜色 ----------
def lab(a):
    a = a.astype(np.float32) / 255
    a = np.where(a > .04045, ((a + .055) / 1.055) ** 2.4, a / 12.92)
    x = a @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]], np.float32) / np.array([.9505, 1, 1.089], np.float32)
    f = np.where(x > .008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def blur(m, r):
    return np.asarray(Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255


def darken(rgb, m, k):
    """头发往黑褐色压"""
    l = rgb.mean(-1, keepdims=True)
    t = l * np.array([.52, .45, .42]) * (.62 if k > .5 else .8)
    return rgb * (1 - m[..., None] * k) + t * m[..., None] * k


_heads = {}


def head_of(name):
    """头部网格（静止姿势，米）和 1024 原色贴图"""
    npz = os.path.join(WORK, "head_" + name + ".npz")
    if name not in _heads and os.path.exists(npz):
        z = np.load(npz)
        _heads[name] = tuple(z[k] for k in ("p", "n", "u", "c", "m"))
    if name not in _heads:
        b = rbox.Box(os.path.join(SRC, "high", name + ".high.glb"))
        W = worlds(b)
        for n in b.nodes:
            if "mesh" not in n:
                continue
            sk = b.j["skins"][n["skin"]]
            ib = b.acc(sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
            M = np.array([W[j] @ ib[k] for k, j in enumerate(sk["joints"])])
            for q in b.j["meshes"][n["mesh"]]["primitives"]:
                mt = b.j["materials"][q["material"]]
                if "head" in mt["name"].lower():
                    at = q["attributes"]
                    P, N, J, w = [b.acc(at[k]).astype(float) for k in ("POSITION", "NORMAL", "JOINTS_0", "WEIGHTS_0")]
                    mm = (M[J.astype(int)] * (w / w.sum(1, keepdims=True))[..., None, None]).sum(1)
                    P = (mm @ np.column_stack([P, np.ones(len(P))])[..., None])[:, :3, 0]
                    N = (mm[:, :3, :3] @ N[..., None])[..., 0]
                    t = b.j["textures"][mt["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["extensions"]["EXT_texture_webp"]["source"]
                    nt = b.j["textures"][mt["normalTexture"]["index"]]["extensions"]["EXT_texture_webp"]["source"]
                    g = lambda i: np.asarray(b.image(i).convert("RGB").resize((1024, 1024), Image.LANCZOS), np.float32)
                    _heads[name] = (P, N / np.linalg.norm(N, axis=1, keepdims=True), b.acc(at["TEXCOORD_0"]).astype(float), g(t), g(nt))
        h = _heads[name]
        np.savez(npz, p=h[0], n=h[1], u=h[2], c=h[3], m=h[4])
    return _heads[name]


def cache(n):
    head_of(n)


def ell(u, v, a=1.0, b=1.45):
    """脸部遮罩：中间 1，往外渐变到 0"""
    d = np.hypot((u - .5) / .165, (v - .355) / np.where(v < .355, .125, .135))
    t = np.clip((b - d) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def field(U, X, P, V, vx):
    """按贴图坐标（加左右）插值顶点场"""
    from scipy.spatial import cKDTree
    d, i = cKDTree(np.column_stack([U, np.sign(X) * .02])).query(np.column_stack([V, np.sign(vx) * .02]), k=4)
    w = 1 / np.maximum(d, 1e-5) ** 2
    return (P[i] * (w / w.sum(1, keepdims=True))[..., None]).sum(1), d[:, 0]


def faceshift(name, P, N, U):
    """返回每个头部顶点的位移和新法线"""
    k, mix, _ = FACES[name]
    if not k:
        return np.zeros_like(P), N
    D, NN = np.zeros_like(P), np.zeros_like(N)
    face = ell(U[:, 0], U[:, 1])
    fv = face > .9
    eyeb = {sx: P[fv & (abs(abs(U[:, 0] - .5) - .066) < .03) & (abs(U[:, 1] - .284) < .02) & (np.sign(P[:, 0]) == sx)].mean(0) for sx in (-1, 1)}
    ur = np.hypot(U[:, 0] - .2637, U[:, 1] - .9326)
    isb = {sx: (ur < .1) & (np.linalg.norm(P - eyeb[sx], axis=1) < .035) for sx in (-1, 1)}
    mouth = (U[:, 1] > .8) & (U[:, 0] <= .165) & (np.linalg.norm(P - P[fv & (abs(U[:, 0] - .5) < .05) & (abs(U[:, 1] - .415) < .02)].mean(0), axis=1) < .06)
    eye = isb[-1] | isb[1] | mouth
    face[(U[:, 1] > .8) & (U[:, 0] < .4)] = 0
    face[eye] = 1
    for a, wt in mix.items():
        p, n, u, _, _ = head_of(a)
        q, d = field(u, p[:, 0], p, U, P[:, 0])
        qn, _ = field(u, p[:, 0], n, U, P[:, 0])
        D += wt * (q - P)
        NN += wt * qn
    if PEOPLE[name][0] == "f":
        # 女性只有一张东亚脸：再叠加一点“东亚男脸 − 西方男脸”的差别，各人叠加量不同
        r = np.random.default_rng(sum(map(ord, name)))
        p0, _, u0, _, _ = head_of(A9)
        lin = np.zeros_like(P)
        for a, sg in [(x, 1 / 3) for x in (A9, A10, B2)] + [(x, -1 / len(WEST)) for x in WEST]:
            p, _, u, _, _ = head_of(a)
            lin += sg * field(u, p[:, 0], p, U, P[:, 0])[0]
        D += lin * (1 - k) * 1.1 + lin * r.uniform(-.1, .35)
    # 眼球、口腔整体移动，不变形：眼球按球心对齐，口腔跟着嘴唇走
    def ball(p, u, sx):
        k_ = (np.hypot(u[:, 0] - .2637, u[:, 1] - .9326) < .055) & (np.linalg.norm(p - eyeb[sx], axis=1) < .05)
        return p[k_]
    for sx in (-1, 1):
        e = isb[sx]
        me = ball(P, U, sx)
        mid = (me.min(0) + me.max(0)) / 2
        D[e] = sum(wt * ((lambda q: (q.min(0) + q.max(0)) / 2)(ball(head_of(a)[0], head_of(a)[2], sx)) - mid) for a, wt in mix.items())
    lip = (abs(U[:, 0] - .5) < .07) & (abs(U[:, 1] - .415) < .03)
    D[mouth] = D[lip].mean(0)
    m = (face * k)[:, None]
    if PEOPLE[name][0] == "f":
        m = face[:, None] * np.where(k > 0, k, 0)
    n = N * (1 - m) + NN * m
    return D * m, n / np.linalg.norm(n, axis=1, keepdims=True)


def cheek(c):
    yy, xx = np.mgrid[0:1024, 0:1024] / 1024
    ck = (abs(yy - .40) < .03) & (abs(abs(xx - .5) - .08) < .02)
    return np.median(c[ck], 0)


def facetex(name, c, nrm):
    """脸部贴图混合；肤色先对齐再混"""
    k, mix, _ = FACES[name]
    if not k:
        return c, nrm
    yy, xx = np.mgrid[0:1024, 0:1024] / 1024
    M = ell(xx, yy, .95, 1.35)
    ref = cheek(c)

    def hair(n, x):
        """刘海：只在眼睛以上找"""
        l = x.mean(-1)
        lim = .272 if n in BANGS else .235
        side = abs(xx - .5) > (.108 if n == F3 else .135)
        return ndimage.binary_dilation((l < cheek(x).mean() * (.72 if n == F3 else .52)) & ((yy < lim) | side & ((yy < .36) | (n == F3))), iterations=12 if n == F3 else 5)
    bad = hair(name, c).astype(np.float32)
    A, An = np.zeros_like(c), np.zeros_like(c)
    for a, wt in mix.items():
        _, _, _, t, tn = head_of(a)
        t = unpurple(t)
        bad = np.maximum(bad, hair(a, t))
        A += wt * t * (ref / cheek(t))
        An += wt * tn
    m = (M * blur(1 - bad, 7) ** 2 * min(1, k + .05))[..., None]
    return c * (1 - m) + A * m, nrm * (1 - m) + An * m


def unpurple(c):
    """淡紫眼影改成淡棕"""
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    p = np.clip((b - g + 9) / 11, 0, 1) * np.clip((c.mean(-1) - 70) / 40, 0, 1)
    p = blur(p, 2)[..., None]
    t = c.mean(-1, keepdims=True) * np.array([1.25, .94, .80])
    return c * (1 - p) + t * p


def one(name):
    sex, hk = PEOPLE[name]
    b = rbox.Box(os.path.join(SRC, "high", name + ".high.glb"))
    W = worlds(b)
    names = [n["name"] for n in b.nodes]
    par = {i: b.parent.get(i) for i in range(len(names))}
    keep = [b.id["Bip01 " + k] for k in KEEP]
    new = {i: k for k, i in enumerate(keep)}

    def up(i):
        if names[i].endswith("Tongue"):
            i = b.id["Bip01 MJaw"]
        while i not in new:
            i = par[i]
            if i is None:
                return new[b.id["Bip01 Pelvis"]]
        return new[i]
    g = Glb()
    parts = {}
    expr = {}
    for n in b.nodes:
        if "mesh" not in n:
            continue
        sk = b.j["skins"][n["skin"]]
        ib = b.acc(sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
        M = np.array([W[j] @ ib[k] for k, j in enumerate(sk["joints"])])
        lut = np.array([up(j) for j in sk["joints"]])
        for q in b.j["meshes"][n["mesh"]]["primitives"]:
            at = q["attributes"]
            P, N, U = b.acc(at["POSITION"]).astype(float), b.acc(at["NORMAL"]).astype(float), b.acc(at["TEXCOORD_0"]).astype(np.float32)
            J, w = b.acc(at["JOINTS_0"]).astype(int), b.acc(at["WEIGHTS_0"]).astype(float)
            w /= w.sum(1, keepdims=True)
            mm = (M[J] * w[..., None, None]).sum(1)
            P = (mm @ np.column_stack([P, np.ones(len(P))])[..., None])[:, :3, 0]
            N = (mm[:, :3, :3] @ N[..., None])[..., 0]
            N /= np.linalg.norm(N, axis=1, keepdims=True)
            jj = lut[J]
            # 合并落到同一根骨头上的权重
            for a in range(1, 4):
                for c in range(a):
                    same = (jj[:, a] == jj[:, c]) & (w[:, a] > 0)
                    w[same, c] += w[same, a]
                    w[same, a] = 0
            jj = np.where(w > 0, jj, 0)
            mn = b.j["materials"][q["material"]]["name"].lower()
            k = "head" if "head" in mn else ("hair" if "opacity" in mn else "body")
            I = b.acc(q["indices"]).reshape(-1).astype(np.uint32)
            t = U[:, 1].copy()
            if k == "head":
                D0, N = faceshift(name, P, N, U)
                hp = P.copy()
                P = P + D0
                hd = D0 * (U[:, 1] < .8)[:, None]
                hp = np.where((U[:, 1] < .8)[:, None], hp, 9.0)
            elif k == "hair" and FACES[name][0]:
                # 睫毛、鬓发跟着最近的脸部顶点走
                from scipy.spatial import cKDTree
                d_, i_ = cKDTree(hp).query(P, k=5)
                g_ = np.clip(1.25 - d_[:, 0] / .02, 0, 1)[:, None]
                P = P + hd[i_].mean(1) * g_
            parts.setdefault(k, []).append((P, N, U, jj, w, I))
            tn = b.j["meshes"][n["mesh"]].get("extras", {}).get("targetNames", [])
            if k == "head" and tn:
                for e, ks in EXPR.items():
                    D = np.zeros_like(P)
                    for kk in ks:
                        for ti, t_ in enumerate(tn):
                            if t_.endswith(kk):
                                dv = b.acc(q["targets"][ti]["POSITION"]).astype(float)
                                D += (mm[:, :3, :3] @ dv[..., None])[..., 0]
                    expr[e] = fit(P, D, jj, w, W, keep, names)
            mt = b.j["materials"][q["material"]]
            tx = lambda r: b.j["textures"][r["index"]]["extensions"]["EXT_texture_webp"]["source"] if r else None
            pb = mt.get("pbrMetallicRoughness", {})
            parts.setdefault("tex_" + k, (tx(pb.get("baseColorTexture")), tx(mt.get("normalTexture")), tx(pb.get("metallicRoughnessTexture"))))
    # 骨架节点
    for i in keep:
        n = b.nodes[i]
        d = dict(name=nn(names[i]), translation=[float(v) for v in n.get("translation", (0, 0, 0))], rotation=[float(v) for v in n.get("rotation", (0, 0, 0, 1))])
        g.j["nodes"].append(d)
    for i in keep:
        p = par[i]
        T = np.linalg.inv(W[p]) if p is not None else np.eye(4)
        while p is not None and p not in new:
            p = par[p]
        if p is not None:
            g.j["nodes"][new[p]].setdefault("children", []).append(new[i])
        # 父骨头被删掉时，把中间的变换并进来
        L = np.linalg.inv(W[p] if p is not None else np.eye(4)) @ W[i]
        assert p is None or par[i] == p or True
        g.j["nodes"][new[i]]["matrix_"] = L
    for d in g.j["nodes"]:
        L = d.pop("matrix_")
        d["translation"] = L[:3, 3].tolist()
        d["rotation"] = m2q(L[:3, :3]).tolist()
    IB = np.array([np.linalg.inv(W[i]).T for i in keep], np.float32).reshape(-1, 16)
    g.j["skins"].append(dict(joints=list(range(len(keep))), inverseBindMatrices=g.acc(IB, "MAT4", 5126)))
    tris = 0
    top = len(g.j["nodes"])
    roots = [new[b.id["Bip01 Pelvis"]]]
    for k in ("body", "head", "hair"):
        if k not in parts:
            continue
        o = 0
        cat = [[] for _ in range(6)]
        for pt in parts[k]:
            for c, v in zip(cat, pt):
                c.append(v)
            cat[5][-1] = pt[5] + o
            o += len(pt[0])
        P, N, U, J, w, I = [np.concatenate(c) for c in cat]
        tris += len(I) // 3
        g.j["materials"].append(dict(name=k, doubleSided=k == "hair", normalTexture=None))
        g.j["materials"][-1].pop("normalTexture")
        at = dict(POSITION=g.acc(P.astype(np.float32), "VEC3", 5126, 34962, True), NORMAL=g.acc(N.astype(np.float32), "VEC3", 5126, 34962), TEXCOORD_0=g.acc(U.astype(np.float32), "VEC2", 5126, 34962),
                  JOINTS_0=g.acc(J.astype(np.uint8), "VEC4", 5121, 34962), WEIGHTS_0=g.acc((w / w.sum(1, keepdims=True)).astype(np.float32), "VEC4", 5126, 34962))
        g.j["meshes"].append(dict(name=k, primitives=[dict(attributes=at, indices=g.acc(I, "SCALAR", 5125, 34963), material=len(g.j["materials"]) - 1)]))
        g.j["nodes"].append(dict(name=k, mesh=len(g.j["meshes"]) - 1, skin=0))
        roots.append(len(g.j["nodes"]) - 1)
        parts["m_" + k] = (P, U, J, w, I)
    g.j["scenes"][0]["nodes"] = roots
    g.save(os.path.join(OUT, name + ".glb"))
    # ---------- 贴图 ----------
    f = lambda i, s, m="RGB": np.asarray(b.image(i).convert(m).resize((s, s), Image.LANCZOS), np.float32)
    def save(a, s):
        q = os.path.join(OUT, f"{name}_{s}.png")
        Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(q)
        if not os.path.exists(q + ".import"):
            open(q + ".import", "w", newline="\n").write(IMP % (f"{name}_{s}.png", 1 if s in ("bn", "hn") else 2))
    info = dict(sex=sex, tris=tris, hip=float(W[b.id["Bip01 Pelvis"]][1, 3]), h=float(max(parts["m_" + k][0][:, 1].max() for k in ("body", "head") if "m_" + k in parts)))
    S = 1024
    neckc = None
    if "tex_head" in parts:
        hi = parts["tex_head"]
        c, hnrm = facetex(name, unpurple(f(hi[0], S)), f(hi[1], S))
        r = f(hi[2], S)[..., 1] if hi[2] is not None else np.full((S, S), 140.)
        P, U, J, w, I = parts["m_head"]
        L_ = lab(c)
        # 脸颊当皮肤参照；头发 = 比皮肤暗很多，或在脸以外
        yy, xx = np.mgrid[0:S, 0:S] / S
        ck = (abs(yy - .40) < .03) & (abs(abs(xx - .5) - .08) < .02)
        ref = np.median(L_[ck], 0)
        dd = np.sqrt((((L_ - ref) * np.array([.9, 1.0, 1.0])) ** 2).sum(-1))
        dark = np.clip((ref[0] - L_[..., 0] - 12) / 14, 0, 1)
        face = np.clip(1.25 - np.hypot((xx - .5) / .17, (yy - .345) / .165), 0, 1) * 4
        neck = np.clip((yy - .425) * 16, 0, 1) * (yy < .82)
        h = np.maximum(dark, np.clip((dd - 20) / 12, 0, 1)) * (1 - np.clip(face, 0, 1))
        h *= 1 - neck * (1 - np.clip((ref[0] - L_[..., 0] - 34) / 8, 0, 1))
        # 右下角眼球、左下角口腔不动；其余下方小块是发髻
        eye = (yy > .80) & (xx < .37)
        h[eye] = 0
        h = blur(h, 1.5)
        c = darken(c, h, hk)
        s_ = (1 - h) * (~eye) * np.clip((np.hypot(L_[..., 1], L_[..., 2]) - 7) / 8, 0, 1)
        gk = np.array(FACES[name][2]) / cheek(c)
        info["cheek"] = cheek(c).round().tolist()
        c = c * (1 - s_[..., None]) + c * gk * s_[..., None]
        # 眼珠改成深棕
        rr = np.hypot(xx * S - 270, yy * S - 955)
        ir = np.clip((18.5 - rr) / 1.5, 0, 1)
        l = c.mean(-1)
        br = np.dstack([l * .62 + 8, l * .40 + 5, l * .27 + 4]) * np.clip(.35 + rr / 26, 0, 1)[..., None]
        c = c * (1 - ir[..., None]) + br * ir[..., None]
        brow = np.clip(face, 0, 1) * np.clip((ref[0] - L_[..., 0] - 14) / 14, 0, 1)
        c = darken(c, blur(brow, 1), hk * .6)
        nz = (yy > .52) & (yy < .60) & (abs(xx - .5) < .12) & (h < .05) & (c.mean(-1) > 90)
        neckc = np.median(c[nz], 0) if nz.sum() > 300 else None
        save(np.dstack([c, r]), "hc")
        save(np.asarray(Image.fromarray(np.clip(hnrm, 0, 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS)), "hn")
    bi = parts["tex_body"]
    c = f(bi[0], S)
    P, U, J, w, I = parts["m_body"]
    dom = J[np.arange(len(J)), w.argmax(1)]
    upper = {KEEP.index(k) for k in ("Spine", "Spine1", "Spine2", "Neck", "L Clavicle", "R Clavicle", "L UpperArm", "R UpperArm", "L Forearm", "R Forearm")}
    im = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(im)
    im2 = Image.new("L", (S, S), 0)
    d2 = ImageDraw.Draw(im2)
    for t in I.reshape(-1, 3):
        uv = [(float(U[v, 0] * S), float(U[v, 1] * S)) for v in t]
        (d if sum(int(dom[v]) in upper for v in t) >= 2 else d2).polygon(uv, fill=255)
    zone = np.asarray(im.filter(ImageFilter.MaxFilter(5)), np.float32) / 255
    zone2 = np.asarray(im2.filter(ImageFilter.MaxFilter(5)), np.float32) / 255
    L_ = lab(c)
    hue = np.degrees(np.arctan2(L_[..., 2], L_[..., 1]))
    chroma = np.hypot(L_[..., 1], L_[..., 2])
    skin = ((hue > 28) & (hue < 78) & (chroma > 15) & (chroma < 46) & (L_[..., 0] > 46)).astype(np.float32)
    # 皮肤还要靠位置确认：手、前臂、小腿、脖子
    bare = {KEEP.index(k) for k in KEEP if (name not in LONG or not any(z in k for z in ("arm", "Arm", "Spine", "Clav"))) and ( "Hand" in k or "Finger" in k or "Forearm" in k or "Calf" in k or "Foot" in k or "Neck" in k or "UpperArm" in k or "Spine2" in k or "Clavicle" in k or "Toe" in k)}
    im3 = Image.new("L", (S, S), 0)
    d3 = ImageDraw.Draw(im3)
    for t in I.reshape(-1, 3):
        if sum(int(dom[v]) in bare for v in t) >= 2:
            d3.polygon([(float(U[v, 0] * S), float(U[v, 1] * S)) for v in t], fill=255)
    skin *= np.asarray(im3.filter(ImageFilter.MaxFilter(5)), np.float32) / 255
    skin = np.clip(blur(skin, 2.5) * 2.2 - .6, 0, 1)
    # 上衣主色：上身区域里去掉皮肤后的中位色
    k = (zone > .5) & (skin < .1) & (c.sum(-1) > 12)
    med = np.median(L_[k], 0)
    dist = np.sqrt((((L_ - med) * np.array([.45, 1.3, 1.3])) ** 2).sum(-1))
    thr = THR.get(name, 16)
    m0 = (dist < thr) & (zone > .5) & (skin < .5)
    # 分界线按三角形切会有锯齿：沿着颜色相近的像素往外长一段，长到衣摆的真实边缘
    m = ndimage.binary_dilation(m0, iterations=70, mask=m0 | ((dist < min(thr, 13)) & (skin < .5) & (c.sum(-1) > 12)))
    m = ndimage.binary_closing(m, iterations=2).astype(np.float32) * (1 - skin)
    m = np.clip(blur(m, 1.6) * 1.8 - .4, 0, 1)
    k = m > .8
    mean = c[k].mean(0) if k.sum() > 2000 else np.array([128, 128, 128.])
    info["top"] = [round(float(v) / 255, 3) for v in mean]
    info["topfrac"] = round(float(k.sum() / max(1, (zone > .5).sum())), 2)
    sk_ = (skin > .9) & (c.mean(-1) > 90)
    if sk_.sum() > 500:
        im4 = Image.new("L", (S, S), 0)
        d4 = ImageDraw.Draw(im4)
        torso = {KEEP.index(k) for k in ("Spine2", "Neck", "Spine1", "L Clavicle", "R Clavicle", "Spine")}
        for t in I.reshape(-1, 3):
            if sum(int(dom[v]) in torso for v in t) >= 2:
                d4.polygon([(float(U[v, 0] * S), float(U[v, 1] * S)) for v in t], fill=255)
        tz = np.asarray(im4, np.float32) / 255
        hz = sk_ & (tz < .5)
        hand = np.median(c[hz if hz.sum() > 300 else sk_], 0)
        info["hand"] = hand.round().tolist()
        gain = np.ones((S, S, 1)) * (np.array(FACES[name][2]) * .965 / hand)
        cz = sk_ & (tz > .5)
        if cz.sum() > 300 and neckc is not None:
            t_ = blur(tz, 30)[..., None]
            gain = gain * (1 - t_) + (neckc / np.median(c[cz], 0)) * t_
        c = c * (1 - skin[..., None]) + c * gain * skin[..., None]
    a = np.where(skin > .5, 0, 70 + 185 * m)
    save(np.dstack([c, a]), "bc")
    save(f(bi[1], 512), "bn")
    if "tex_hair" in parts:
        a = f(parts["tex_hair"][0], 512, "RGBA")
        rgb = darken(a[..., :3], np.ones(a.shape[:2]), hk)
        # 透明处填上附近的颜色，缩小后边上不发白
        al = a[..., 3:] / 255
        w_ = np.dstack([blur(al[..., 0], 6)] * 3)
        fill = np.dstack([np.asarray(Image.fromarray(np.clip(rgb[..., q] * al[..., 0], 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6)), np.float32) for q in range(3)]) / np.maximum(w_, .02)
        rgb = rgb * al + np.clip(fill, 0, 255) * (1 - al)
        save(np.dstack([rgb, a[..., 3]]), "oc")
    info["expr"] = expr
    return name, info


def fit(P, D, jj, w, W, keep, names):
    """把表情变形近似成几根脸部骨头的刚体变换，返回 骨头名 -> 局部位移和四元数"""
    out = {}
    for fb in sorted(FACE):
        k = KEEP.index(fb)
        ww = (w * (jj == k)).sum(1)
        ok = ww > .35
        if ok.sum() < 4 or np.linalg.norm(D[ok], axis=1).max() < 5e-4:
            continue
        M = W[keep[k]]
        A, B, wt = P[ok] - M[:3, 3], P[ok] + D[ok] - M[:3, 3], ww[ok] ** 2
        # 带正则的配准：点太少时不要乱转
        ca, cb = (A * wt[:, None]).sum(0) / wt.sum(), (B * wt[:, None]).sum(0) / wt.sum()
        H = ((A - ca) * wt[:, None]).T @ (B - cb) + np.eye(3) * wt.sum() * 6e-6
        u, _, vt = np.linalg.svd(H)
        R = vt.T @ np.diag([1, 1, np.sign(np.linalg.det(vt.T @ u.T))]) @ u.T
        t = cb - R @ ca
        Rl = M[:3, :3].T @ R @ M[:3, :3]
        err = np.linalg.norm(A @ R.T + t - B, axis=1).mean()
        out[nn("Bip01 " + fb)] = [round(float(v), 5) for v in (*(M[:3, :3].T @ t), *m2q(Rl))] + [round(float(err * 1000), 2), round(float(np.linalg.norm(D[ok], axis=1).mean() * 1000), 2)]
    return out


def m2q(m):
    t = np.trace(m)
    if t > 0:
        s = math.sqrt(t + 1) * 2
        q = [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4]
    else:
        i = int(np.argmax(np.diag(m)))
        j, k = (i + 1) % 3, (i + 2) % 3
        s = math.sqrt(max(1e-12, 1 + m[i, i] - m[j, j] - m[k, k])) * 2
        q = [0, 0, 0, 0]
        q[i], q[j], q[k], q[3] = s / 4, (m[j, i] + m[i, j]) / s, (m[k, i] + m[i, k]) / s, (m[k, j] - m[j, k]) / s
    q = np.array(q)
    return q / np.linalg.norm(q)


if __name__ == "__main__":
    what = sys.argv[1:] or ["mesh", "anim"]
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(WORK, exist_ok=True)
    if "mesh" in what:
        only = [x for x in what if x in PEOPLE]
        with mp.Pool(6) as p:
            p.map(cache, [A9, A10, B2, F3] + WEST, 1)
            if only:
                p.map(one, only)
                sys.exit()
            r = dict(p.imap_unordered(one, PEOPLE, 1))
        json.dump({k: r[k] for k in PEOPLE}, open(os.path.join(ROOT, "game", "data", "people.json"), "w", encoding="utf8"), ensure_ascii=False, indent=0)
        for k in PEOPLE:
            print(k, r[k])
    if "anim" in what:
        import make_anims
        make_anims.main(what)
