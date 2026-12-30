# -*- coding: utf-8 -*-
"""读 Rocketbox 的 glb：自己解 EXT_meshopt_compression 和量化，贴图用 PIL 解 webp。"""
import io, json, struct
import numpy as np
from PIL import Image

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def _bytes_group(d, p, n):
    """一列 n 个字节（16 的倍数），返回差分和新位置"""
    out = np.empty(n, np.uint8)
    hdr = d[p:p + (n // 16 + 3) // 4]
    p += (n // 16 + 3) // 4
    for g in range(n // 16):
        b = (hdr[g >> 2] >> ((g & 3) * 2)) & 3
        o = g * 16
        if b == 0:
            out[o:o + 16] = 0
        elif b == 3:
            out[o:o + 16] = np.frombuffer(d, np.uint8, 16, p)
            p += 16
        else:
            w = 2 if b == 1 else 4
            k = 4 if b == 1 else 8
            raw = d[p:p + k]
            p += k
            e = (1 << w) - 1
            i = o
            for c in raw:
                for sh in range(8 - w, -1, -w):
                    v = (c >> sh) & e
                    if v == e:
                        v = d[p]
                        p += 1
                    out[i] = v
                    i += 1
    return out, p


def dec_vertex(d, count, stride):
    assert d[0] == 0xA0, hex(d[0])
    last = np.frombuffer(d[-stride:], np.uint8).copy()
    out = np.empty((count, stride), np.uint8)
    bs = min((8192 // stride) & ~15, 256)
    p, o = 1, 0
    while o < count:
        n = min(bs, count - o)
        m = (n + 15) & ~15
        for k in range(stride):
            v, p = _bytes_group(d, p, m)
            v = v[:n]
            z = np.where(v & 1, ~(v >> 1), v >> 1).astype(np.uint8)
            c = (np.cumsum(z, dtype=np.uint32) + last[k]).astype(np.uint8)
            out[o:o + n, k] = c
            last[k] = c[-1]
        o += n
    return out.tobytes()


def dec_index(d, count, size):
    assert d[0] & 0xF0 == 0xE0, hex(d[0])
    ver = d[0] & 15
    fe_max = 13 if ver >= 1 else 15
    ef = [(-1, -1)] * 16
    vf = [-1] * 16
    eo = vo = 0
    nxt = last = 0
    c = 1
    p = 1 + count // 3
    aux = d[len(d) - 16:]
    out = np.empty(count, np.int64)

    def vb():
        nonlocal p
        r = s = 0
        while True:
            b = d[p]
            p += 1
            r |= (b & 127) << s
            s += 7
            if b < 128:
                return r

    def di():
        nonlocal last
        v = vb()
        last = (last + ((v >> 1) ^ -(v & 1))) & 0xFFFFFFFF
        return last

    def pe(a, b):
        nonlocal eo
        ef[eo] = (a, b)
        eo = (eo + 1) & 15

    def pv(a, on=True):
        nonlocal vo
        if on:
            vf[vo] = a
            vo = (vo + 1) & 15
    for i in range(0, count, 3):
        t = d[c]
        c += 1
        if t < 0xF0:
            a, b = ef[(eo - 1 - (t >> 4)) & 15]
            f = t & 15
            if f < fe_max:
                if f == 0:
                    x = nxt
                    nxt += 1
                else:
                    x = vf[(vo - 1 - f) & 15]
                pv(x, f == 0)
            else:
                if f == 15:
                    x = di()
                else:
                    last = (last + (f - (f ^ 3))) & 0xFFFFFFFF
                    x = last
                pv(x)
            pe(x, b)
            pe(a, x)
        else:
            if t < 0xFE:
                q = aux[t & 15]
                fb, fc = q >> 4, q & 15
                a = nxt
                nxt += 1
                if fb == 0:
                    b = nxt
                    nxt += 1
                else:
                    b = vf[(vo - fb) & 15]
                if fc == 0:
                    x = nxt
                    nxt += 1
                else:
                    x = vf[(vo - fc) & 15]
                pv(a)
                pv(b, fb == 0)
                pv(x, fc == 0)
            else:
                q = d[p]
                p += 1
                fa = 0 if t == 0xFE else 15
                fb, fc = q >> 4, q & 15
                if q == 0:
                    nxt = 0
                if fa == 0:
                    a = nxt
                    nxt += 1
                else:
                    a = 0
                if fb == 0:
                    b = nxt
                    nxt += 1
                else:
                    b = vf[(vo - fb) & 15]
                if fc == 0:
                    x = nxt
                    nxt += 1
                else:
                    x = vf[(vo - fc) & 15]
                if fa == 15:
                    a = di()
                if fb == 15:
                    b = di()
                if fc == 15:
                    x = di()
                pv(a)
                pv(b, fb == 0 or fb == 15)
                pv(x, fc == 0 or fc == 15)
            pe(b, a)
            pe(x, b)
            pe(a, x)
        out[i:i + 3] = a, b, x
    return out.astype(np.uint16 if size == 2 else np.uint32).tobytes()


def flt(b, kind, count, stride):
    if kind == "EXPONENTIAL":
        v = np.frombuffer(b, np.int32)
        e, m = v >> 24, (v << 8) >> 8
        return np.ldexp(m.astype(np.float32), e).astype(np.float32).tobytes()
    if kind == "QUATERNION":
        v = np.frombuffer(b, np.int16).reshape(-1, 4).astype(np.int32)
        s = (v[:, 3] | 3).astype(np.float64)
        xyz = v[:, :3] / s[:, None] * (1 / np.sqrt(2))
        w = np.sqrt(np.maximum(0, 1 - (xyz ** 2).sum(1)))
        q = np.round(np.column_stack([xyz, w]) * 32767).astype(np.int16)
        qc = v[:, 3] & 3
        out = np.empty_like(q)
        r = np.arange(len(q))
        for k in range(4):
            out[r, (qc + 1 + k) & 3] = q[:, k]
        return out.tobytes()
    if kind == "OCTAHEDRAL":
        t = np.int8 if stride == 4 else np.int16
        v = np.frombuffer(b, t).reshape(-1, 4).astype(np.float64)
        o = v[:, 2]
        x, y = v[:, 0] / o, v[:, 1] / o
        z = 1 - abs(x) - abs(y)
        k = np.maximum(-z, 0)
        x -= np.where(x >= 0, k, -k)
        y -= np.where(y >= 0, k, -k)
        n = np.column_stack([x, y, z])
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        m = np.iinfo(t).max
        return np.column_stack([np.round(n * m), v[:, 3]]).astype(t).tobytes()
    return b


class Box:
    def __init__(s, path):
        d = open(path, "rb").read()
        n = struct.unpack("<I", d[12:16])[0]
        s.j = json.loads(d[20:20 + n])
        s.bin = d[28 + n:]
        s.nodes = s.j["nodes"]
        s.parent = {c: i for i, x in enumerate(s.nodes) for c in x.get("children", [])}
        s.id = {x.get("name"): i for i, x in enumerate(s.nodes)}
        s._v = {}

    def view(s, i):
        if i not in s._v:
            v = s.j["bufferViews"][i]
            c = v.get("extensions", {}).get("EXT_meshopt_compression")
            if not c:
                o = v.get("byteOffset", 0)
                s._v[i] = s.bin[o:o + v["byteLength"]]
            else:
                o = c.get("byteOffset", 0)
                r = s.bin[o:o + c["byteLength"]]
                if c["mode"] == "ATTRIBUTES":
                    b = dec_vertex(r, c["count"], c["byteStride"])
                elif c["mode"] == "TRIANGLES":
                    b = dec_index(r, c["count"], c["byteStride"])
                else:
                    raise ValueError(c["mode"])
                s._v[i] = flt(b, c.get("filter", "NONE"), c["count"], c["byteStride"])
        return s._v[i]

    def acc(s, i):
        a = s.j["accessors"][i]
        v = s.j["bufferViews"][a["bufferView"]]
        t, c = CT[a["componentType"]], NC[a["type"]]
        sz = np.dtype(t).itemsize * c
        st = v.get("extensions", {}).get("EXT_meshopt_compression", {}).get("byteStride") if a["type"] != "SCALAR" else None
        st = v.get("byteStride", st or sz)
        b = s.view(a["bufferView"])
        o = a.get("byteOffset", 0)
        if st == sz:
            r = np.frombuffer(b, t, a["count"] * c, o).reshape(-1, c)
        else:
            q = np.frombuffer(b, np.uint8)
            k = o + np.arange(a["count"])[:, None] * st + np.arange(sz)[None]
            r = np.frombuffer(q[k].tobytes(), t).reshape(-1, c)
        if a.get("normalized"):
            r = np.maximum(r.astype(np.float32) / np.iinfo(t).max, -1)
        return r

    def image(s, i):
        return Image.open(io.BytesIO(s.view(s.j["images"][i]["bufferView"])))

    def tex(s, name):
        for i, m in enumerate(s.j["images"]):
            if m["name"].endswith(name):
                return s.image(i)
