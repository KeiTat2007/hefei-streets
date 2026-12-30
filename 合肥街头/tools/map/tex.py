"""场景贴图：地面数组、墙面数组、窗内景、店内景、树叶、道具贴图。
用法: python -X utf8 tools/map/tex.py [ground wall window shop leaf props]"""
import io
import json
import math
import os
import random
import sys
import zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT + '/tools')
from make_assets import tile_noise, normal_from_height
OUT = ROOT + '/game/assets/tex/'
MAT = ROOT + '/art_src/materials/'

IMP = '''[remap]

importer="2d_array_texture"
type="CompressedTexture2DArray"

[deps]

source_file="res://assets/tex/%s"

[params]

compress/mode=2
compress/high_quality=%s
compress/lossy_quality=0.8
compress/uastc_level=0
compress/rdo_quality_loss=0.0
compress/hdr_compression=1
compress/channel_pack=0
mipmaps/generate=true
mipmaps/limit=-1
slices/horizontal=%d
slices/vertical=%d
'''


def arr(name, cells, cols, rows, hq=False):
    w, h = cells[0].size
    im = Image.new(cells[0].mode, (w * cols, h * rows))
    for i, c in enumerate(cells):
        im.paste(c, ((i % cols) * w, (i // cols) * h))
    im.save(OUT + name, compress_level=6)
    p = OUT + name + '.import'
    if not os.path.exists(p):
        open(p, 'w', newline='\n').write(IMP % (name, 'true' if hq else 'false', cols, rows))
    print(name, im.size)


def src(n, k, size=1024):
    z = zipfile.ZipFile(MAT + n + '/' + n + '_1K-JPG.zip')
    f = [x for x in z.namelist() if x.endswith('_' + k + '.jpg')]
    if not f:
        return None
    return Image.open(io.BytesIO(z.read(f[0]))).convert('RGB' if k in ('Color', 'NormalGL') else 'L').resize((size, size), Image.LANCZOS)


def rgba(c, r):
    c = np.asarray(c, np.float32)
    r = np.asarray(r, np.float32)
    return Image.fromarray(np.clip(np.dstack([c, r]), 0, 255).astype(np.uint8), 'RGBA')


def tone(im, desat=0.0, gain=1.0, mean=None, contrast=1.0, flat=0.0):
    a = np.asarray(im, np.float32)
    g = a.mean(-1, keepdims=True)
    a = a * (1 - desat) + g * desat
    if flat:
        # 去掉大尺度明暗，减少重复感
        b = np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(90)), np.float32)
        a = a - (b - b.mean((0, 1))) * flat
    m = a.mean((0, 1))
    a = (a - m) * contrast + m
    if mean is not None:
        a *= mean / a.mean()
    return np.clip(a * gain, 0, 255)


def ground():
    N = 1024
    rng = np.random.default_rng(5)
    C, NM = [], []

    def add(n, desat=0, mean=None, contrast=1.0, flat=.7, rough=None, rk=1.0):
        c = tone(src(n, 'Color'), desat, 1, mean, contrast, flat)
        r = src(n, 'Roughness')
        r = np.asarray(r, np.float32) * rk if rough is None else np.full((N, N), rough, np.float32)
        C.append(rgba(c, r))
        NM.append(src(n, 'NormalGL'))
    add('Asphalt012', .8, 74, 1.05)
    add('Asphalt025C', .4, 92, 1.0)
    add('PavingStones092', .12, 122, 1.0, .5)
    old = Image.open(OUT + 'sidewalk_c.jpg').convert('RGB').resize((N, N))
    C.append(rgba(tone(old, .05, 1, 124), np.full((N, N), 214.)))
    NM.append(Image.open(OUT + 'sidewalk_n.jpg').convert('RGB').resize((N, N)))
    add('PavingStones128', .42, 150, .85)
    add('PavingStones070', .45, 128, .9)
    add('Concrete034', .3, 146, 1.0, .5)
    add('Grass004', .10, 82, 1.05, .6)
    # 细麻面石材：路缘石、塑胶场地共用
    s = rng.random((N, N)).astype(np.float32)
    s = np.asarray(Image.fromarray((s * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.8)), np.float32)
    f = 196 + (s - s.mean()) * .75 + (tile_noise(N, 6, rng, 5) - .5) * 34
    C.append(rgba(np.dstack([f, f, f * .985]), np.full((N, N), 208.)))
    NM.append(normal_from_height((s - s.mean()) / 255, 1.2))
    arr('gnd_c.png', C, 3, 3)
    arr('gnd_n.png', NM, 3, 3)


def wall():
    N = 1024
    rng = np.random.default_rng(7)
    rnd = random.Random(4)
    C, NM = [], []

    def add(n, desat, mean, contrast=1.0, flat=.4, rk=1.0):
        C.append(rgba(tone(src(n, 'Color'), desat, 1, mean, contrast, flat), np.asarray(src(n, 'Roughness'), np.float32) * rk))
        NM.append(src(n, 'NormalGL'))
    add('Plaster007', .25, 206, 1.15, .3)
    # 条形面砖，3 米一张：60×240 毫米
    h = np.ones((N, N), np.float32)
    c = np.zeros((N, N), np.float32)
    rows = 48
    cols = 12
    for j in range(rows):
        y0, y1 = j * N // rows, (j + 1) * N // rows
        for i in range(-1, cols + 1):
            o = (j % 2) * .5
            x0, x1 = int((i + o) * N / cols), int((i + 1 + o) * N / cols)
            v = 226 + rnd.gauss(0, 7)
            a, b = max(0, x0), min(N, x1)
            if b > a:
                c[y0:y1, a:b] = v
                h[y0:y0 + 3, a:b] = 0
                h[y0:y1, a:min(a + 2, b)] = 0
    c = np.where(h < .5, 168, c)
    n_ = tile_noise(N, 5, rng, 6)
    c = c * (.93 + .14 * n_)
    C.append(rgba(np.dstack([c, c, c]), np.where(h < .5, 225, 120) + (n_ - .5) * 40))
    NM.append(normal_from_height(np.asarray(Image.fromarray((h * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.7)), np.float32) / 255, 1.3))
    add('Bricks059', .12, 118, 1.0, .5)
    # 干挂花岗岩，3.6 米一张：1.2×0.6 米一块
    s = rng.random((N, N)).astype(np.float32) * 255
    s1 = np.asarray(Image.fromarray(s.astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0)), np.float32)
    g = 208 + (s1 - s1.mean()) * .9 + (tile_noise(N, 8, rng, 4) - .5) * 16
    hh = np.ones((N, N), np.float32)
    for j in range(6):
        y0, y1 = j * N // 6, (j + 1) * N // 6
        for i in range(3):
            x0, x1 = i * N // 3, (i + 1) * N // 3
            g[y0:y1, x0:x1] += rnd.gauss(0, 5)
            hh[y0:y0 + 4, x0:x1] = 0
            hh[y0:y1, x0:x0 + 4] = 0
    g = np.where(hh < .5, 92, g)
    C.append(rgba(np.dstack([g, g, g]), np.where(hh < .5, 230, 118.) + (s1 - s1.mean()) * .3))
    NM.append(normal_from_height(np.asarray(Image.fromarray((hh * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1)), np.float32) / 255, 1.6))
    add('Concrete034', .5, 190, .9, .4)
    add('Plaster001', .5, 222, .7, .6)
    # 机制瓦，3 米一张
    xx, yy = np.meshgrid(np.arange(N) / N, np.arange(N) / N)
    u, v = xx * 12, yy * 9
    p = np.abs(np.sin(u * math.pi)) ** .8
    q = v % 1
    ht = p * .6 + q * .5
    base = np.array([150, 74, 56], np.float32)
    k = (.62 + .38 * p) * (.72 + .30 * q)
    rv = np.array([[rnd.gauss(1, .07) for _ in range(12)] for _ in range(9)])
    k = k * rv[np.minimum(v.astype(int), 8), np.minimum(u.astype(int), 11)] * (.86 + .28 * tile_noise(N, 6, rng, 6))
    C.append(rgba(k[..., None] * base, np.full((N, N), 200.)))
    NM.append(normal_from_height(ht, 9))
    # 金属板：竖向咬合缝
    rib = np.clip(1 - np.abs((xx * 6 % 1) - .5) * 26, 0, 1)
    m = 206 + rib * 26 - np.roll(rib, 9, 1) * 60 + (tile_noise(N, 7, rng, 6) - .5) * 26
    C.append(rgba(np.dstack([m, m, m]), 96 + (tile_noise(N, 9, rng, 5) - .5) * 60))
    NM.append(normal_from_height(rib, 5))
    arr('wall_c.png', C, 4, 2)
    arr('wall_n.png', [q.resize((512, 512), Image.LANCZOS) for q in NM], 4, 2)


def window():
    """窗里的样子：窗帘、杂物、灯光。透明度存发光强度"""
    N = 512
    rnd = random.Random(11)
    rng = np.random.default_rng(11)
    out = []
    yy, xx = np.mgrid[0:N, 0:N] / N

    def room(dark, warm=(1, .97, .9)):
        """往里看的房间：天花板略亮、两侧墙暗"""
        v = dark * (1.15 - .5 * yy) * (.7 + .6 * np.exp(-((xx - .5) / .38) ** 2))
        return np.dstack([v * w for w in warm])

    def curtain(a, x0, x1, col, y1=1.0, folds=16, ph=0.0):
        m = (xx >= x0) & (xx < x1) & (yy < y1)
        f = .74 + .26 * np.sin((xx - x0) * folds * 2 * math.pi + ph + np.sin(yy * 3 + ph) * .7)
        f = f * (.94 - .18 * yy)
        for k in range(3):
            a[..., k] = np.where(m, col[k] * f, a[..., k])

    def things(a, n, base):
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        x = rnd.randint(4, 60)
        for _ in range(n):
            w, h = rnd.randint(24, 70), rnd.randint(28, 130)
            c = rnd.choice(((120, 60, 40), (60, 80, 110), (150, 140, 120), (50, 90, 60), (170, 160, 60), (90, 90, 92)))
            d.rounded_rectangle((x, N - h, x + w, N + 5), 6, fill=tuple(int(v * base) for v in c))
            x += w + rnd.randint(4, 90)
            if x > N - 30:
                break
        return np.asarray(im.filter(ImageFilter.GaussianBlur(2)), np.float32)
    cols = [(196, 186, 166), (150, 164, 182), (188, 150, 132), (164, 176, 150), (206, 200, 190), (140, 120, 110), (180, 96, 86), (120, 140, 170)]
    for i in range(16):
        e = np.zeros((N, N), np.float32)
        if i < 9:                 # 住宅
            a = room(rnd.uniform(26, 58))
            a = things(a, rnd.randrange(1, 5), .55)
            c = cols[i % 8]
            c = tuple(v * .62 for v in c)
            k = i % 5
            if k == 0:
                curtain(a, 0, 1, c, 1, 13, i)
            elif k == 1:
                curtain(a, 0, .30, c, 1, 15, i)
                curtain(a, .72, 1, c, 1, 15, i)
            elif k == 2:
                curtain(a, 0, .56, c, 1, 14, i)
            elif k == 3:
                curtain(a, .16, 1, c, .55, 12, i)
            if i in (7, 8):       # 开着灯
                L_ = np.exp(-((xx - .5) ** 2 + (yy - .06) ** 2) / .28)
                w = (255, 206, 140) if i == 7 else (236, 240, 250)
                g = .30 + .75 * L_
                a = a * .9 + np.dstack([g * v * .55 for v in w])
                e = (.35 + .65 * L_) * 255
        elif i < 13:              # 办公
            a = room(rnd.uniform(30, 52), (.95, 1, 1.02))
            if i in (10, 12):     # 百叶
                h = (.45, .8)[i == 12]
                b = 150 * (.72 + .28 * np.sin(yy * 60 * math.pi))
                a = np.where((yy < h)[..., None], np.dstack([b, b, b * .97]) * .7, a)
            im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
            d = ImageDraw.Draw(im)
            for r in range(3):
                y = 40 + r * 34
                d.rectangle((90 + r * 34, y, N - 90 - r * 34, y + 8), fill=(200, 208, 214) if i == 11 else (70, 74, 78))
            d.rectangle((0, N - 90, N, N), fill=(58, 56, 54))
            for _ in range(3):
                x = rnd.randint(10, N - 90)
                d.rectangle((x, N - 140, x + 74, N - 88), fill=(30, 32, 36))
            a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.6)), np.float32)
            if i == 11:
                e = np.clip(1.1 - yy, .2, 1) * 210
                a = a * 1.5 + 34
        else:                     # 宿舍：晾着衣服、床架
            a = room(rnd.uniform(34, 56))
            im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
            d = ImageDraw.Draw(im)
            d.line((0, 74, N, 74), fill=(150, 150, 150), width=4)
            x = 20
            while x < N - 60:
                w, h = rnd.randint(44, 86), rnd.randint(110, 210)
                c = rnd.choice(((170, 170, 168), (70, 84, 120), (140, 50, 46), (52, 54, 58), (150, 130, 90), (90, 120, 110)))
                d.polygon(((x, 84), (x + w, 84), (x + w - 5, 84 + h), (x + 5, 84 + h)), fill=c)
                x += w + rnd.randint(3, 60)
            d.rectangle((0, N - 130, N, N - 118), fill=(110, 112, 116))
            a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.8)), np.float32) * .85
            if i == 14:
                e = np.clip(1 - yy * .7, 0, 1) * 220
                a = a * 1.4 + np.array([60, 58, 50])
        a = a + rng.normal(0, 1.5, (N, N, 1))
        out.append(rgba(a, e))
    arr('win.png', out, 4, 4)


def shop():
    """店里的后墙：货架、菜单、镜子、挂衣，第 9 格是卷帘门。透明度存发光强度"""
    N = 512
    rnd = random.Random(31)
    out = []
    pal = [(196, 40, 34), (230, 180, 40), (40, 110, 180), (240, 236, 226), (50, 140, 80), (226, 110, 30), (120, 60, 130), (30, 34, 40), (220, 150, 160)]
    for i in range(9):
        im = Image.new('RGB', (N, N), (206, 198, 184))
        d = ImageDraw.Draw(im)
        if i == 8:
            for y in range(0, N, 14):
                v = 150 + (y // 14 % 2) * 10
                d.rectangle((0, y, N, y + 11), fill=(v, v + 3, v + 6))
                d.rectangle((0, y + 11, N, y + 14), fill=(92, 95, 98))
            for _ in range(5):
                x, y = rnd.randint(10, N - 60), rnd.randint(210, N - 60)
                d.rectangle((x, y, x + rnd.randint(18, 40), y + rnd.randint(10, 24)), fill=rnd.choice(((214, 60, 50), (228, 222, 204), (70, 100, 170), (240, 210, 70))))
            a = np.asarray(im.filter(ImageFilter.GaussianBlur(.8)), np.float32)
            a *= (.82 + .3 * tile_noise(N, 5, np.random.default_rng(2), 5))[..., None]
            out.append(rgba(a, np.zeros((N, N))))
            continue
        if i in (0, 3, 5):          # 货架
            for r in range(6):
                y = 50 + r * 76
                d.rectangle((10, y, N - 10, y + 70), fill=(110, 100, 90))
                x = 14
                while x < N - 20:
                    w, h = rnd.randint(10, 26), rnd.randint(30, 60)
                    c = rnd.choice(pal)
                    for _ in range(rnd.randint(1, 4)):
                        if x + w > N - 14:
                            break
                        d.rectangle((x, y + 66 - h, x + w - 2, y + 66), fill=c)
                        d.rectangle((x + 2, y + 66 - h * .6, x + w - 4, y + 66 - h * .35), fill=(240, 236, 226))
                        x += w
                    x += rnd.randint(0, 5)
                d.rectangle((8, y + 66, N - 8, y + 72), fill=(228, 226, 220))
        elif i in (1, 4, 6):        # 小吃店：菜单灯箱、出餐口、桌椅
            d.rectangle((0, 0, N, N), fill=((226, 204, 170), (214, 190, 170), (228, 222, 208))[(1, 4, 6).index(i)])
            for k in range(4):
                x = 16 + k * 122
                d.rectangle((x, 40, x + 112, 170), fill=rnd.choice(((176, 26, 20), (240, 232, 210), (30, 30, 34))))
                for r in range(6):
                    d.rectangle((x + 8, 54 + r * 18, x + rnd.randint(50, 80), 62 + r * 18), fill=(246, 220, 150))
                    d.rectangle((x + 88, 54 + r * 18, x + 104, 62 + r * 18), fill=(246, 150, 80))
            d.rectangle((40, 200, N - 40, 330), fill=(96, 92, 88))
            d.rectangle((40, 326, N - 40, 344), fill=(200, 200, 200))
            for k in range(3):
                x = 60 + k * 150
                d.rectangle((x, 400, x + 110, 412), fill=(140, 84, 46))
                d.rectangle((x + 8, 412, x + 16, N), fill=(70, 70, 72))
                d.rectangle((x + 94, 412, x + 102, N), fill=(70, 70, 72))
                for s in (-18, 118):
                    d.rounded_rectangle((x + s, 430, x + s + 14, 500), 4, fill=rnd.choice(((190, 40, 30), (40, 90, 150))))
        elif i == 2:                # 理发店
            d.rectangle((0, 0, N, N), fill=(226, 226, 228))
            for k in range(3):
                x = 26 + k * 164
                d.rectangle((x, 90, x + 130, 320), fill=(150, 168, 180), outline=(30, 30, 30), width=5)
                d.rectangle((x - 6, 330, x + 136, 350), fill=(60, 60, 64))
                d.rounded_rectangle((x + 30, 380, x + 100, 470), 12, fill=(26, 26, 28))
        else:                       # 数码、手机
            d.rectangle((0, 0, N, N), fill=(222, 230, 238))
            for k in range(5):
                x = 12 + k * 100
                d.rectangle((x, 60, x + 90, 240), fill=rnd.choice(((20, 60, 130), (240, 240, 240), (230, 120, 20), (24, 24, 28))))
                d.rectangle((x + 14, 90, x + 76, 170), fill=(120, 170, 220))
            d.rectangle((0, 330, N, 420), fill=(206, 216, 226))
            d.rectangle((0, 326, N, 334), fill=(250, 250, 250))
            for k in range(14):
                d.rectangle((10 + k * 36, 300, 30 + k * 36, 326), fill=(30, 32, 36))
        a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)), np.float32)
        yy, xx = np.mgrid[0:N, 0:N] / N
        L_ = .62 + .5 * np.exp(-((yy - .12) / .4) ** 2)
        w = ((255, 232, 200), (255, 218, 170), (244, 248, 255), (250, 246, 236), (255, 214, 160), (248, 248, 240), (255, 236, 206), (236, 246, 255))[i]
        a = a * L_[..., None] * np.array(w) / 255
        out.append(rgba(a, L_ * 170))
    arr('shopin.png', out, 3, 3)


JOBS = dict(ground=ground, wall=wall, window=window, shop=shop)
if __name__ == '__main__':
    for k in (sys.argv[1:] or JOBS):
        JOBS[k]()
