# -*- coding: utf-8 -*-
"""裙装人物：把被裙子盖住的腿往骨头收细，跑步时大腿就不会穿出裙摆。只能对 make_people.py 刚生成的 glb 跑一次。
用法: python -X utf8 tools/fix_skirts.py 原始目录"""
import json, os, struct, sys
import numpy as np
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "game", "assets", "people")
CT = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)
KEEP = {"Female_Adult_02": .50, "Business_Female_03": .40, "Chef_Female_01": .22}

for nm, k in KEEP.items():
    b = bytearray(open(os.path.join(sys.argv[1], nm + ".glb"), "rb").read())
    jl = struct.unpack("<I", b[12:16])[0]
    j = json.loads(bytes(b[20:20 + jl]))
    base = 28 + jl

    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        assert not v.get("byteStride")
        n = NC[a["type"]]
        return np.frombuffer(b, CT[a["componentType"]], n * a["count"], base + v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, n)
    sk = j["skins"][0]
    J = [j["nodes"][q]["name"] for q in sk["joints"]]
    ib = acc(sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
    pos = {n: np.linalg.inv(m)[:3, 3] for n, m in zip(J, ib)}
    p = next(m for m in j["meshes"] if m["name"] == "body")["primitives"][0]
    P = acc(p["attributes"]["POSITION"])
    Q = P.astype(float)
    T = Q[acc(p["indices"]).reshape(-1, 3)]
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    new = Q.copy()
    cov = np.zeros(len(Q))
    ax = np.zeros_like(Q)
    for i, v in enumerate(Q):
        if not .30 < v[1] < pos["L_Thigh"][1] - .06 or abs(v[0]) > .32:
            continue
        s = "L" if v[0] * pos["L_Thigh"][0] > 0 else "R"
        a, c, f = pos[s + "_Thigh"], pos[s + "_Calf"], pos[s + "_Foot"]
        u, w = (a, c) if v[1] > c[1] else (c, f)
        t = np.clip((u[1] - v[1]) / (u[1] - w[1]), 0, 1)
        o = u + (w - u) * t
        ax[i] = o
        d = v - o
        d[1] = 0
        r = np.linalg.norm(d)
        if r < 1e-4:
            cov[i] = 1
            continue
        hit = 0
        for dg in (-25, 0, 25):                      # 三个方向都有布挡着才算在裙子里
            q = np.radians(dg)
            D = np.array([d[0] * np.cos(q) - d[2] * np.sin(q), 0, d[0] * np.sin(q) + d[2] * np.cos(q)]) / r
            h = np.cross(D, e2)
            det = (e1 * h).sum(1)
            ok = np.abs(det) > 1e-12
            iv = np.where(ok, 1 / np.where(ok, det, 1), 0)
            S = v - T[:, 0]
            uu = (S * h).sum(1) * iv
            qq = np.cross(S, e1)
            vv = (qq * D).sum(1) * iv
            tt = (e2 * qq).sum(1) * iv
            hit += bool((ok & (uu >= 0) & (vv >= 0) & (uu + vv <= 1) & (tt > .004) & (tt < .35)).any())
        cov[i] = hit >= (2 if nm[0] == "C" else 3)
    # 裙摆口往上 6 厘米里逐渐收，接缝处的重合顶点一起动
    hem = Q[cov > 0][:, 1].min()
    key = {}
    for i, v in enumerate(Q):
        key.setdefault(tuple(v.round(4)), []).append(i)
    n = 0
    for ids in key.values():
        if cov[ids].min() <= 0:
            continue
        v = Q[ids[0]]
        o = ax[ids[0]]
        f = 1 - (1 - k) * np.clip((v[1] - hem) / .06, 0, 1)
        new[ids] = [o[0] + (v[0] - o[0]) * f, v[1], o[2] + (v[2] - o[2]) * f]
        n += len(ids)
    P.setflags(write=True) if not P.flags.writeable else None
    P[:] = new.astype(np.float32)
    open(os.path.join(OUT, nm + ".glb"), "wb").write(b)
    print(nm, "裙内顶点", n, "/", len(Q), "裙摆高", round(hem, 2))
