"""照卫星图分出来的树冠和空草坪（cover.npz，由 cover_make.py 生成）"""
import os
import numpy as np
with np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cover.npz')) as _d:      # 读完就关，不然存断点时会带上打开的文件
    C, (X0, Z0) = _d['c'], _d['o']
del _d


def at(x, z):
    i, j = int(x - X0), int(z - Z0)
    return C[j, i] if 0 <= j < C.shape[0] and 0 <= i < C.shape[1] else 0


def open_(x, z):
    return at(x, z) == 1


def canopy(x, z):
    return at(x, z) == 2
