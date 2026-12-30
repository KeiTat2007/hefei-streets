# -*- coding: utf-8 -*-
"""把 art_src 里的原始素材整理成游戏贴图，并生成全部自制贴图。
用法: python -X utf8 tools/make_assets.py [tex|signs|shops|leaves|char ...]  不带参数时全部重做。
音效在 tools/make_audio.py。"""
import io, os, sys, zipfile, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "art_src")
OUT = os.path.join(ROOT, "game", "assets")
REG = os.path.join(SRC, "font", "SourceHanSansCN-Regular.otf")
BOLD = os.path.join(SRC, "font", "SourceHanSansCN-Bold.otf")


def ensure(*p):
    d = os.path.join(OUT, *p)
    os.makedirs(d, exist_ok=True)
    return d


def font(size, bold=True):
    return ImageFont.truetype(BOLD if bold else REG, size)


def tile_noise(n, cells, rng, octaves=4):
    """可无缝平铺的分形噪声，范围 0..1"""
    out = np.zeros((n, n), np.float32)
    amp, total = 1.0, 0.0
    for _ in range(octaves):
        g = rng.random((cells, cells), dtype=np.float32)
        t = np.linspace(0, cells, n, endpoint=False)
        i = t.astype(int)
        f = t - i
        f = f * f * (3 - 2 * f)
        j = (i + 1) % cells
        a = g[np.ix_(i, i)] * (1 - f)[None, :] + g[np.ix_(i, j)] * f[None, :]
        b = g[np.ix_(j, i)] * (1 - f)[None, :] + g[np.ix_(j, j)] * f[None, :]
        out += amp * (a * (1 - f)[:, None] + b * f[:, None])
        total += amp
        amp *= 0.5
        cells *= 2
    return out / total


def normal_from_height(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    nz = np.ones_like(h)
    l = np.sqrt(dx * dx + dy * dy + 1)
    n = np.stack([-dx / l, dy / l, nz / l], -1)
    return Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8))


def tex():
    d = ensure("tex")
    # 名称: (来源, 边长, 去饱和, 亮度)
    plan = {
        "road": ("Asphalt012", 1024, 0.85, 1.12),
        "campus_road": ("Asphalt025C", 1024, 0.3, 1.5),
        "brick": ("Bricks059", 1024, 0.25, 0.85),
        "concrete": ("Concrete034", 1024, 0.0, 1.0),
        "grass": ("Grass004", 1024, 0.18, 0.82),
        "cobble": ("PavingStones070", 1024, 0.2, 0.9),
        "plaza": ("PavingStones128", 1024, 0.35, 1.0),
        "plaster": ("Plaster001", 1024, 0.0, 1.0),
    }
    for name, (src, size, desat, bright) in plan.items():
        z = zipfile.ZipFile(os.path.join(SRC, "materials", src, src + "_1K-JPG.zip"))
        get = lambda k: Image.open(io.BytesIO(z.read(f"{src}_1K-JPG_{k}.jpg")))
        c = np.asarray(get("Color").convert("RGB"), np.float32)
        g = c.mean(-1, keepdims=True)
        c = np.clip((c * (1 - desat) + g * desat) * bright, 0, 255).astype(np.uint8)
        Image.fromarray(c).resize((size, size), Image.LANCZOS).save(f"{d}/{name}_c.jpg", quality=90)
        get("NormalGL").convert("RGB").resize((size, size), Image.LANCZOS).save(f"{d}/{name}_n.jpg", quality=92)
        get("Roughness").convert("L").resize((512, 512), Image.LANCZOS).save(f"{d}/{name}_r.jpg", quality=88)

    # 人行道砖：自制，2 米见方，灰砖夹少量红砖
    rng = np.random.default_rng(7)
    n = 1024
    col = np.zeros((n, n, 3), np.float32)
    hgt = np.ones((n, n), np.float32)
    bw, bh = 128, 64
    for r in range(n // bh):
        off = (r % 2) * bw // 2
        for q in range(n // bw):
            base = np.array([146, 143, 137], np.float32) * (0.9 + 0.18 * rng.random())
            if rng.random() < 0.16:
                base = np.array([150, 104, 88], np.float32) * (0.88 + 0.2 * rng.random())
            xs = (np.arange(bw) + q * bw + off) % n
            ys = np.arange(bh) + r * bh
            col[np.ix_(ys, xs)] = base
            hgt[np.ix_(ys, xs)] = 0.9 + 0.1 * rng.random()
            for e in (0, 1, bw - 1):
                hgt[ys, xs[e]] = 0.35
                col[ys, xs[e]] *= 0.62
            for e in (0, 1, bh - 1):
                hgt[ys[e], xs] = 0.35
                col[ys[e], xs] *= 0.62
    nz = tile_noise(n, 8, rng, 6)
    col *= (0.8 + 0.4 * nz)[..., None]
    hgt = hgt + (nz - 0.5) * 0.12
    Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).save(f"{d}/sidewalk_c.jpg", quality=91)
    normal_from_height(hgt, 2.6).save(f"{d}/sidewalk_n.jpg", quality=92)

    # 大尺度污渍与色差，着色器里叠加，打散平铺感
    a = tile_noise(512, 4, rng, 6)
    b = tile_noise(512, 16, rng, 4)
    c = rng.random((512, 512), dtype=np.float32)
    m = np.stack([a, b, c], -1)
    m = (m - m.min((0, 1))) / (m.max((0, 1)) - m.min((0, 1)))
    Image.fromarray((m * 255).astype(np.uint8)).save(f"{d}/macro.png")


# ---------- 招牌 ----------
# 店名全部虚构；地名和路名是真实地名，用于辨认方位
SIGNS = [
    # (键, 文字, 底色, 字色, 小字)
    ("gym", "综合体育中心", None, (255, 244, 230), ""),
    ("canteen", "桃 李 苑", (120, 28, 22), (255, 226, 160), "学 生 餐 厅"),
    ("gate", "中国科学技术大学", None, (238, 206, 128), ""),
    ("gate_sub", "中 校 区 · 北 门", None, (238, 206, 128), ""),
    ("shop0", "庐州小馆", (150, 28, 24), (255, 232, 170), "土菜 · 小炒 · 外卖"),
    ("shop1", "街角便利", (18, 110, 74), (255, 255, 255), "24 小时营业"),
    ("shop2", "晚风奶茶", (240, 228, 206), (112, 62, 34), "现煮茶底"),
    ("shop3", "老唐牛肉汤", (188, 62, 20), (255, 246, 214), "淮南风味"),
    ("shop4", "一页书店", (34, 52, 72), (236, 224, 198), "新书 · 旧书 · 咖啡"),
    ("shop5", "顺心五金", (20, 64, 140), (255, 236, 70), "水电 · 锁具 · 灯泡"),
    ("shop6", "阿敏理发", (236, 236, 236), (190, 30, 50), "剪 · 烫 · 染"),
    ("shop7", "小南鲜果", (58, 128, 34), (255, 252, 210), "当季水果 · 果切"),
    ("shop8", "飞轮车行", (30, 30, 34), (255, 176, 20), "电动车 · 维修 · 充气"),
    ("shop9", "清和药房", (240, 248, 244), (10, 130, 80), "便民药店"),
    ("shop10", "逍遥烧烤", (44, 14, 12), (255, 120, 40), "夜宵 · 啤酒"),
    ("shop11", "时光数码", (12, 86, 170), (255, 255, 255), "维修 · 配件"),
    ("shop12", "稻香包子铺", (206, 150, 40), (92, 26, 10), "早点 · 豆浆"),
    ("shop13", "蓝格子洗衣", (120, 180, 214), (255, 255, 255), "干洗 · 水洗"),
    ("shop14", "三七文印", (246, 246, 240), (30, 60, 150), "打印 · 复印 · 装订"),
    ("shop15", "南门麻辣烫", (178, 20, 26), (255, 255, 255), "自选 · 称重"),
    ("road_hs", "黄山路", (16, 74, 158), (255, 255, 255), "HUANGSHAN Rd"),
    ("road_jz", "金寨路", (16, 74, 158), (255, 255, 255), "JINZHAI Rd"),
    ("road_fx", "肥西路", (16, 74, 158), (255, 255, 255), "FEIXI Rd"),
    ("road_cy", "槽郢路", (16, 74, 158), (255, 255, 255), "CAOYING Rd"),
    ("road_dx", "稻香支路", (16, 74, 158), (255, 255, 255), "DAOXIANG Lane"),
    ("dir_west", "← 潜山路  天鹅湖", (0, 104, 70), (255, 255, 255), "前方路段后续版本开放"),
    ("dir_north", "↑ 三孝口  四牌楼", (0, 104, 70), (255, 255, 255), "前方路段后续版本开放"),
    ("dir_close", "前方施工  请绕行", (222, 120, 10), (20, 20, 20), "后续版本开放"),
    ("bus", "科大北门", (20, 110, 170), (255, 255, 255), "公交站 · 后续版本开通"),
    ("meet", "集 合 点", (30, 92, 150), (255, 255, 255), "体育馆广场"),
    ("park", "P  校外停车带", (16, 74, 158), (255, 255, 255), "共享试驾车 · 免费取用"),
    ("speed", "校内限速 20", (240, 240, 236), (190, 20, 20), "礼让行人"),
    ("board_info", "越快越赚 接力加钱", (238, 234, 222), (44, 48, 52), "桃李苑取餐 · 校外五个收货点"),
    ("board", "饭点接力", (170, 40, 24), (255, 240, 200), "在这里接单送餐"),
    ("pickup", "取 餐 处", (170, 40, 24), (255, 240, 200), "凭单取餐"),
    ("menu1", "一号窗  家常快炒", (246, 238, 214), (150, 34, 20), "红烧肉 · 番茄炒蛋 · 时蔬"),
    ("menu2", "二号窗  面食", (246, 238, 214), (150, 34, 20), "牛肉面 · 馄饨 · 拌面"),
    ("menu3", "三号窗  夜餐", (246, 238, 214), (150, 34, 20), "砂锅 · 烤饼 · 绿豆汤"),
    ("dorm1", "1 号楼", (30, 66, 110), (255, 255, 255), "学生公寓"),
    ("dorm2", "2 号楼", (30, 66, 110), (255, 255, 255), "学生公寓"),
    ("dorm3", "3 号楼", (30, 66, 110), (255, 255, 255), "学生公寓"),
    ("dorm4", "4 号楼", (30, 66, 110), (255, 255, 255), "学生公寓"),
    ("dorm5", "5 号楼", (30, 66, 110), (255, 255, 255), "学生公寓"),
    ("dorm6", "6 号楼", (30, 66, 110), (255, 255, 255), "学生公寓"),
    ("gate_w", "中校区 西门", None, (238, 206, 128), ""),
    ("gate_e", "中校区 东门", None, (238, 206, 128), ""),
    ("plate0", "皖A·H0373", (24, 70, 190), (255, 255, 255), ""),
    ("plate1", "皖A·F2612", (24, 70, 190), (255, 255, 255), ""),
    ("plate2", "皖A·D8086", (20, 150, 100), (20, 20, 20), ""),
    ("plate3", "皖A·K5150", (24, 70, 190), (255, 255, 255), ""),
]


def leaves():
    """树叶簇、灌木和树皮"""
    d = ensure("tex")
    S = 1024
    rnd = random.Random(3)
    im = Image.new("RGBA", (S, S), (62, 84, 34, 0))
    for q in range(4):       # 2x2 四种叶簇
        ox, oy = (q % 2) * S // 2, (q // 2) * S // 2
        cell = Image.new("RGBA", (S // 2, S // 2), (62, 84, 34, 0))
        dr = ImageDraw.Draw(cell)
        R = S // 4
        for _ in range(9):
            a = rnd.random() * math.tau
            r = rnd.random() * R * 0.8
            dr.line((R, R, R + math.cos(a) * r, R + math.sin(a) * r), fill=(72, 58, 40, 255), width=4)
        N = 330
        for k in range(N):
            a = rnd.random() * math.tau
            r = (rnd.random() ** 0.6) * R * 0.86
            x, y = R + math.cos(a) * r, R + math.sin(a) * r
            l, w = rnd.uniform(17, 30), rnd.uniform(8, 14)
            t = rnd.random() * math.tau
            lit = 0.55 + 0.6 * k / N
            c = rnd.choice([(78, 104, 38), (96, 120, 44), (66, 92, 36), (112, 126, 48)])
            c = tuple(min(255, int(v * lit)) for v in c)
            pts = []
            for s in range(10):
                u = s / 10 * math.tau
                px, py = math.cos(u) * l, math.sin(u) * w * (1 - 0.35 * math.cos(u))
                pts.append((x + px * math.cos(t) - py * math.sin(t), y + px * math.sin(t) + py * math.cos(t)))
            dr.polygon(pts, fill=(*c, 255))
            dr.line((x - math.cos(t) * l, y - math.sin(t) * l, x + math.cos(t) * l, y + math.sin(t) * l), fill=tuple(int(v * 1.2) for v in c) + (255,), width=1)
        im.paste(cell, (ox, oy))
    im.save(f"{d}/leaves.png")
    rng = np.random.default_rng(5)
    a = tile_noise(512, 8, rng, 5)
    b = np.repeat(tile_noise(512, 32, rng, 3)[:, ::1], 1, 0)
    h = np.clip(a * 0.6 + b * 0.5, 0, 1)
    bark = np.stack([h * 120 + 48, h * 112 + 44, h * 92 + 36], -1)
    Image.fromarray(np.clip(bark, 0, 255).astype(np.uint8)).save(f"{d}/bark_c.jpg", quality=88)


def fonts():
    import shutil
    d = ensure("font")
    for n in ("SourceHanSansCN-Regular.otf", "SourceHanSansCN-Bold.otf", "LICENSE.txt"):
        shutil.copy2(os.path.join(SRC, "font", n), d)
    s = ensure("sky")
    shutil.copy2(os.path.join(SRC, "sky", "qwantani_late_afternoon_puresky_2k.hdr"), s)


if __name__ == "__main__":
    jobs = {"tex": tex, "leaves": leaves, "fonts": fonts}      # 招牌在 tools/map/signs.py，店铺内景在 tools/map/tex.py
    for k in sys.argv[1:] or jobs:
        jobs[k]()
        print("完成", k, flush=True)
