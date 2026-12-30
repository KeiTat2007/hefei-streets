# -*- coding: utf-8 -*-
"""从 0.30 的 world.json / world.bin 里取出碰撞、地形、地名，写 _map.npz；撞得动的物件写 _knock.json。
只读地图数据，不开游戏。物件的半尺寸从 knock.gd 的 KIN 表里读。"""
import json, os, re, sys, zlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); T = os.path.dirname(H)
DATA = os.environ.get("HF_DATA") or next(p for p in (os.path.join(T, "..", "game", "data"), os.path.join(T, "..", "..", "合肥街头", "game", "data")) if os.path.exists(os.path.join(p, "world.json")))
KN = os.environ.get("HF_KNOCK", os.path.join(T, "..", "..", "合肥街头", "game", "src", "world", "knock.gd"))


def load():
    j = json.load(open(os.path.join(DATA, "world.json"), encoding="utf8"))
    b = open(os.path.join(DATA, "world.bin"), "rb").read()
    for wb in (15, -15, 31):
        try: raw = zlib.decompress(b, wb); break
        except zlib.error: raw = b
    cut = int(j["idx"].get("cut", 0))
    return j, lambda r: raw[int(r[0]) - cut:int(r[0]) - cut + int(r[1])]


if __name__ == "__main__":
    j, part = load(); I = j["idx"]; g = I["grid"]; w, h = int(g["w"]), int(g["h"])
    f32 = lambda r: np.frombuffer(part(r), np.float32); u8 = lambda r: np.frombuffer(part(r), np.uint8).reshape(h, w)
    np.savez_compressed(os.path.join(T, "_map.npz"), h=f32(I["h"]).reshape(int(g["nz"]), int(g["nx"])), names=u8(I["names"]), kinds=u8(I["kinds"]),
        ground=f32(I["ground_col"]).reshape(-1, 3, 3), wall=f32(I["wall_col"]).reshape(-1, 3, 3), boxes=f32(I["boxes"]).reshape(-1, 7), posts=f32(I["posts"]).reshape(-1, 5))
    kin = {m[0]: [float(v) for v in m[1:5]] for m in re.findall(r'"(\w+)": \[Vector3\(([\d.]+), ([\d.]+), ([\d.]+)\), ([\d.]+)', open(KN, encoding="utf8").read())}
    fam = {k: k for k in kin}; fam.update({k: v["fam"] for k, v in I["pieces"].items()})
    brk = I.get("brk", {}); fam.update({k: "treelet" if k == "t_osm0" else "sapling" for k in brk})
    out = []; miss = set()
    for k, gs in I["inst"].items():
        if k not in fam: continue
        if fam[k] not in kin: miss.add(k); continue
        hx, _, hz, _ = kin[fam[k]]
        for gi, q in enumerate(gs):
            b = f32([q[4], q[5]]).reshape(-1, 16); ids = brk[k][gi] if k in brk else range(int(q[0]))
            for n in ids:
                m = b[n]; ax = np.array([m[0], m[4], m[8]]); az = np.array([m[2], m[6], m[10]]); sx, sz = np.linalg.norm(ax), np.linalg.norm(az)
                sc = fam[k] in ("blue", "lamp"); ax = ax / sx
                out.append([fam[k], round(float(m[3] + q[1]), 2), round(float(m[7] + q[2]), 2), round(float(m[11] + q[3]), 2), round(hx * (float(sx) if sc else 1), 2), round(hz * (float(sz) if sc else 1), 2), round(float(ax[0]), 3), round(float(ax[2]), 3)])
    json.dump(out, open(os.path.join(T, "_knock.json"), "w"), separators=(",", ":"))
    from collections import Counter
    print("物件", len(out), Counter(q[0] for q in out).most_common(), "表里没有的", miss)
    d = np.load(os.path.join(T, "_map.npz")); print({k: d[k].shape for k in d.files}); print("地面种类", np.bincount((d["kinds"] & 15).ravel()), "高度", d["h"].min(), d["h"].max())
