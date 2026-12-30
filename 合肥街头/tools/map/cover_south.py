"""0.30.0：把槽郢路到太湖路之间那片小区的树冠补进 cover.npz（走不到，只从马路上看得见）。别处不动。
用法：python cover_south.py <放拼图的文件夹>"""
import sys
import numpy as np
from PIL import Image
import cover_make as M
OX, OZ = -130, 280                          # south.png 左上角
x0, z0, x1, z1 = -125, 300, 205, 640        # 只补这一块

a = np.asarray(Image.open(sys.argv[1] + '/south.png').convert('RGB').reduce(2), float) / 1.6
c = M.classify(a)[::2, ::2][z0 - OZ:z1 - OZ, x0 - OX:x1 - OX]
sh = M.shadow()[z0 - M.Z0:z1 - M.Z0, x0 - M.X0:x1 - M.X0]
c = np.where((c == 2) & sh, 0, c)
d = np.load('cover.npz')
out, o = d['c'].copy(), d['o']
d.close()
assert tuple(o) == (M.X0, M.Z0)
out[z0 - M.Z0:z1 - M.Z0, x0 - M.X0:x1 - M.X0] = c
np.savez_compressed('cover.npz', c=out, o=o)
print('树冠 %.2f 公顷' % ((c == 2).sum() / 1e4))
