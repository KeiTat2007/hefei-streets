"""树冠和空草坪的分类：从卫星图（Esri，2026-03-13 拍）算出 1 米一格的两类范围，存成 cover.npz。
只存分类结果，不存图片。0 说不准，1 空地（草坪、路、水），2 树冠。楼的影子按楼高算出来扣掉，不当树冠。
用法：python cover_make.py <放拼图的文件夹> [预览图]"""
import math, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
import geo as G
import layout as L
X0, Z0, X1, Z1 = -1300, -480, 900, 760


def classify(a):
    r, g, b, l = a[..., 0], a[..., 1], a[..., 2], a.mean(2)
    f = nd.gaussian_filter
    R, Q, B, M = f(r, 3), f(g, 3), f(b, 3), f(l, 3)
    sd = np.sqrt(np.maximum(f(l * l, 4) - f(l, 4) ** 2, 0))
    o = ((M > 78) & (R - B > 14) & (sd < 16)) | ((Q - R > 6) & (M > 72) & (sd < 9) & (Q - B > 8))
    o = nd.binary_opening(o, iterations=4)
    c = (M < 82) & (Q >= R - 2) & (sd > 5) & ~o
    return np.where(o, 1, np.where(c, 2, 0)).astype('uint8')


def shadow():
    im = Image.new('L', (X1 - X0, Z1 - Z0))
    d = ImageDraw.Draw(im)
    for b in L.BLD:
        p = G.pos(b['p'])
        h = b.get('n', 3) * 3.8 + 1
        for k in range(int(h * .84 / 2) + 1):                    # 太阳约高 50 度、方位东南：影子朝西北
            s = k * 2
            d.polygon([(x - .57 * s - X0, z - .82 * s - Z0) for x, z in p], fill=1)
        d.polygon([(x + .8 * b.get('n', 3) - X0, z + .95 * b.get('n', 3) - Z0) for x, z in p], fill=1)
    return nd.binary_dilation(np.asarray(im) > 0, iterations=1)


def main(src, pre=None):
    out = np.zeros((Z1 - Z0, X1 - X0), 'uint8')
    pic = np.zeros((Z1 - Z0, X1 - X0, 3), 'uint8')
    for n, ox, oz, br in (('west_all', -1300, -480, 1.0), ('mid', -380, -340, 1.6), ('east', 240, -320, 1.6)):
        a = np.asarray(Image.open('%s/%s.png' % (src, n)).convert('RGB').reduce(2), float) / br
        c = classify(a)[::2, ::2]
        j, i = oz - Z0, ox - X0
        w = min(c.shape[1], out.shape[1] - i)
        t = out[j:j + c.shape[0], i:i + w]
        t[:] = c[:t.shape[0], :w]
        pic[j:j + t.shape[0], i:i + w] = a[::2, ::2][:t.shape[0], :w]
    sh = shadow()
    out[(out == 2) & sh] = 0
    np.savez_compressed('cover.npz', c=out, o=(X0, Z0))
    print('空地 %.1f 公顷　树冠 %.1f 公顷' % ((out == 1).sum() / 1e4, (out == 2).sum() / 1e4))
    if pre:
        q = pic.astype(float)
        q[out == 1] = q[out == 1] * .5 + np.array([255, 40, 40]) * .5
        q[out == 2] = q[out == 2] * .5 + np.array([0, 160, 255]) * .5
        Image.fromarray(q.astype('uint8')).save(pre, quality=85)


if __name__ == '__main__':
    main(*sys.argv[1:])
