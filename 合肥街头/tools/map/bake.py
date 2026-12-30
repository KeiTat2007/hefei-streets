"""把布局数据烘焙成游戏直接读取的网格、碰撞、实例表和小地图。
用法: python -X utf8 tools/map/bake.py
输出: game/data/world.bin  game/data/world.json  game/assets/tex/minimap.png  game/assets/tex/ao.png"""
import json
import math
import multiprocessing as mp
import os
import sys
import time
import zlib
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
import walk
import ckpt
import clip
import geo as G
import layout as L
import lanes
import ground as D
import build as B
import street as S
import hero as H
import under as U
import rooms as Q
import east as EA
import east_rooms as ER
import west_rooms as WR

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T0 = time.time()


def log(*a):
    print('%5.1f' % (time.time() - T0), *a, flush=True)


class Blob:
    def __init__(s):
        s.b = bytearray()

    def add(s, a, t='<f4'):
        a = np.ascontiguousarray(a, dtype=t)
        o = len(s.b)
        s.b += a.tobytes()
        return [o, a.nbytes]


NOUV = ('flat', 'wire', 'glass', 'glow_warm', 'glow_white', 'glow_green', 'glow_amber', 'shade')


def closes(st):
    """每条路出范围的地方都放水马和绕行牌：凡是空气墙，旁边都得有看得见的东西"""
    out = []
    L.CLOSE_OUT = []                                          # (路, 里程, 朝外是 +1 还是 -1)，反查虚拟墙时用
    for k, r in L.ROADS.items():
        ln = r['line']
        n = G.cum(ln)[-1]
        S_ = np.arange(0, n, 1.0)
        real = [bool(st.inplay(*G.at(ln, v)[0], m=0)) for v in S_]
        found = []
        for m in (-7, -4, -2, -1):                            # 短路或贴边的路放近一点；水马也不能压在别的路上
            ok = [bool(st.inplay(*G.at(ln, v)[0], m=m)) for v in S_]
            if k in ('thn', 'sss'):                                    # 路宽、又和边界斜交：两侧车道都还在范围里才算
                for s in (-1, 1):
                    e = G.shift(ln, s * (r['w'] / 2 - 1))
                    t = G.cum(e)[-1] / n
                    ok = [o_ and bool(st.inplay(*G.at(e, v * t)[0], m=m)) for o_, v in zip(ok, S_)]
            if not any(ok):
                continue
            f, hit = [], False
            for a in range(1, len(S_)):
                if ok[a] != ok[a - 1]:
                    rest = real[a:] if ok[a - 1] else real[:a]    # 往外走真的会出界才拦；只是贴着边走的不拦
                    if not all(rest):
                        v = float(S_[a - 1] if ok[a - 1] else S_[a])
                        c = G.at(ln, v)[0]
                        hit |= any(q != k and G.seg_dist_open(w['line'], c) < w['w'] / 2 + .8 for q, w in L.ROADS.items())
                        f.append((k, v, 1 if ok[a - 1] else -1))
            found = f or found
            if not hit:
                break
        out += [q[:2] for q in found]
        L.CLOSE_OUT += found
    return out


def ao_map(g, st, o):
    """地面能看到多少天空：楼、高架、树冠都算遮挡"""
    x0, z0, x1, z1 = L.FULL
    W, Hh = int(x1 - x0), int(z1 - z0)
    gy = np.kron(g.h[:-1, :-1], np.ones((4, 4)))[:Hh, :W]
    top = np.zeros((Hh, W), np.float32)

    def fill(p, h):
        im = Image.new('L', (W, Hh))
        ImageDraw.Draw(im).polygon([(x - x0, z - z0) for x, z in p], fill=1)
        m = np.asarray(im) > 0
        top[m] = np.maximum(top[m], h)
    for b in L.BLD:
        if 'fp' in b:
            fill(b['fp'], b['ytop'] - b['y0'])
    for k, h in (('canteen', 13), ('hall', 18), ('drum', 12), ('pool', 8)):
        fill(L.HERO[k]['p'], h)
    vis = np.zeros_like(top)
    ds = [1, 2, 3, 5, 7, 10, 14, 19, 26, 35, 48]
    N = 16
    for i in range(N):
        a = 2 * math.pi * i / N
        hz = np.zeros_like(top)
        for d in ds:
            dx, dz = int(round(math.cos(a) * d)), int(round(math.sin(a) * d))
            sh = np.roll(np.roll(top, -dz, 0), -dx, 1)
            hz = np.maximum(hz, sh / d)
        s = hz / np.sqrt(1 + hz * hz)
        vis += 1 - (.6 * s + .4 * s * s)
    vis /= N
    can = np.zeros_like(top)
    for x, z, r in st.trees:
        i, j = int(x - x0), int(z - z0)
        R = int(r) + 2
        if R < i < W - R and R < j < Hh - R:
            yy, xx = np.mgrid[-R:R + 1, -R:R + 1]
            k = np.clip(1 - np.hypot(xx, yy) / (r + 1), 0, 1) ** .6
            can[j - R:j + R + 1, i - R:i + R + 1] = np.maximum(can[j - R:j + R + 1, i - R:i + R + 1], k)
    vis *= 1 - .48 * can
    im = Image.new('L', (W, Hh))
    d = ImageDraw.Draw(im)
    for q in L.jdeck() + G.strip(L.ZAX, 27):
        d.polygon([(x - x0, z - z0) for x, z in q], fill=255)
    v = gaussian_filter(np.asarray(im).astype(float) / 255, 4)
    vis *= 1 - .58 * v
    im = Image.new('L', (W, Hh))
    ImageDraw.Draw(im).polygon([(x - x0, z - z0) for x, z in G.grow([G.pos(L.LC_OUT)], .5, 'round')[0]], fill=255)
    vis *= 1 - .7 * gaussian_filter(np.asarray(im).astype(float) / 255, 2)
    vis = np.where(top > 0, np.nan, vis)
    # 楼内部用周围的值填，免得墙根采样到黑边
    m = np.isnan(vis)
    a, w = np.where(m, 0, vis), (~m).astype(float)
    f = gaussian_filter(a, 3) / np.maximum(gaussian_filter(w, 3), 1e-4)
    vis = np.where(m, f, vis)
    vis = gaussian_filter(vis, .8)
    Image.fromarray((np.clip(vis, 0, 1) * 255).astype(np.uint8)).save(ROOT + '/game/assets/tex/ao.png')
    return float(vis.min()), float(vis.mean())


def group(inst):
    """实例按区块排成 MultiMesh 的缓冲：3×4 变换行优先，加颜色"""
    out = {}
    tri = {'pcar0', 'pcar1', 'pcar2'}
    for k, v in inst.items():
        a = np.array(v, np.float32)
        keys = [k]
        if k in ('t_plane', 't_camphor', 't_cherry'):
            keys = [k + '0', k + '1']
        elif k in ('t_osm', 't_ginkgo', 't_meta', 't_cedar'):
            keys = [k + '0']
        cell = 64.0 if k[:2] == 't_' or k in ('pit', 'solar', 'tank', 'chiller', 'lamp', 'lampb', 'lampl', 'lampg', 'lampw', 'epole', 'antenna', 'flag') or k in tri else 40.0
        var = (np.abs(a[:, 0] * 7.13 + a[:, 2] * 3.77).astype(int)) % len(keys)
        for q, kk in enumerate(keys):
            b = a[var == q]
            if not len(b):
                continue
            cx, cz = np.floor(b[:, 0] / cell).astype(int), np.floor(b[:, 2] / cell).astype(int)
            res = []
            for c in sorted(set(zip(cx.tolist(), cz.tolist()))):
                r = b[(cx == c[0]) & (cz == c[1])]
                m = r[:, :3].mean(0)
                n = len(r)
                x, y, z = (r[:, i] - m[i] for i in range(3))
                yaw, sx, sy, sz, sl = (r[:, i] for i in range(3, 8))
                cs, sn = np.cos(yaw), np.sin(yaw)
                O = np.zeros(n)
                yx, yz = (sl * sx, O) if k not in tri else (O, sl * sz)
                t = np.stack([cs * sx, O, sn * sz, x, yx, sy, yz, y, -sn * sx, O, cs * sz, z, r[:, 8], r[:, 9], r[:, 10], O + 1], 1)
                res.append((n, float(m[0]), float(m[1]), float(m[2]), t.astype(np.float32)))
            out[kk] = res
    return out


NAMES = ['中校区', '黄山路', '金寨路', '肥西路', '槽郢路', '科学大道', '北门路', '东环路', '西环路', '体育中心广场', '中区宿舍', '桃李苑', '百盛苑', '稻香村', '物资局宿舍', '立基大厦', '赛博数码广场', '西校区', '东校区', '徽商职业学院', '理化中心', '医学楼', '北门', '西门', '学习园地', '兴科大厦', '鸿基广场', '老吴修车行', '街区', '宿舍东路', '宿舍西路', '下穿通道', '地下车库'] + L.E.NAMES


def zones(surf):
    """每米一格：地名编号、地面种类(1 车道 2 硬地 3 草地 4 球场 5 室内)、是否校内"""
    x0, z0, x1, z1 = L.FULL
    W, Hh = int(x1 - x0), int(z1 - z0)
    T = lambda p: [(x - x0, z - z0) for x, z in p]
    nm = Image.new('L', (W, Hh), NAMES.index('街区'))
    d = ImageDraw.Draw(nm)
    lot = {'campus': '中校区', 'bsy': '百盛苑', 'dxc': '稻香村', 'wzj': '物资局宿舍', 'hs': '徽商职业学院', 'xq': '西校区', 'dq': '东校区', 'jsq': '家属区', 'zjgy': '东校区', 'lj': '立基大厦', 'sb': '赛博数码广场', 'xk': '兴科大厦', 'hjg': '鸿基广场'}
    for q in L.LOTS:
        d.polygon(T(q['p']), fill=NAMES.index(lot.get(q['k'], '街区')))
    for n, p in (('中区宿舍', G.rect(-107, -118, 137, 34)), ('理化中心', G.rect(-290, -30, -150, 32)), ('医学楼', G.rect(-165, -76, -98, -28)), ('桃李苑', G.rect(-262, 41, -170, 100)), ('体育中心广场', G.rect(-102, 44, 63, 186))):
        d.polygon(T(p), fill=NAMES.index(n))
    for k, n in (('RW', '西环路'), ('EL', '东环路'), ('NG', '北门路'), ('KX', '科学大道'), ('DS', '宿舍东路'), ('DW', '宿舍西路'), ('CY', '槽郢路'), ('FX', '肥西路'), ('FN', '肥西路'), ('JW', '金寨路'), ('JE', '金寨路'), ('HN', '黄山路'), ('HS', '黄山路')):
        r = L.ROADS[k]
        for q in G.strip(r['line'], r['w'] + 2 * max(r['wl'], r['wr'], 4)):
            d.polygon(T(q), fill=NAMES.index(n))
    for q in (L.JAX,):
        for p in G.strip(q, 26):
            d.polygon(T(p), fill=NAMES.index('金寨路'))
    for q in (L.ZAX,):
        for p in G.strip(q, 40):
            d.polygon(T(p), fill=NAMES.index('合作化南路'))
    for k in ('TH', 'TE'):
        for p in G.strip(L.ROADS[k]['line'], 30):
            d.polygon(T(p), fill=NAMES.index('太湖路'))
    for q in (L.HAX,):
        for p in G.strip(q, 14):
            d.polygon(T(p), fill=NAMES.index('黄山路'))
    for n, p in (('北门', G.rect(44, -262, 72, -238)), ('西门', G.rect(-316, 20, -284, 50)), ('学习园地', G.rect(222, 20, 290, 66)), ('下穿通道', L._pass_poly(0, L.PASS_A, L.PASS_HW)), ('下穿通道', L._pass_poly(L.PASS_B, L._pc[-1], L.PASS_HW)), ('老吴修车行', G.rect(168, 198, 188, 220))):
        d.polygon(T(p), fill=NAMES.index(n))
    for k in L.EAST[::-1]:                                              # 郭沫若路最后画，路口算它的
        r = L.ROADS[k]
        for q in G.strip(r['line'], r['w'] + 2 * r['wl'] + 1):
            d.polygon(T(q), fill=NAMES.index(r['name']))
    for n, p in L.E.ZONES + [('东区中门', G.rect(338, 94, 358, 122)), ('老北门', G.rect(514, -190, 544, -168)), ('东区北门', G.rect(624, -278, 648, -254))]:
        d.polygon(T(p), fill=NAMES.index(n))
    kind = Image.new('L', (W, Hh), 3)
    d = ImageDraw.Draw(kind)
    cls = dict(grass=3, median=3, road=1, croad=1, court_b=4, court_g=4, court_n=4, court_t=4, court_f=4)
    order = [s for s in surf if s[0] in ('grass',)] + [s for s in surf if s[0] not in ('grass', 'road', 'croad', 'median')][::-1] + [s for s in surf if s[0] in ('median',)] + [s for s in surf if s[0] in ('road', 'croad')]
    for name, ps, *_ in order:
        m = np.asarray(Image.fromarray(G.Mask(ps, 1.0).a))
        bx, bz = int(G.Mask.BOX[0] - x0), int(G.Mask.BOX[1] - z0)
        a = np.array(kind)
        src = m[-bz:-bz + Hh, -bx:-bx + W]
        a[:src.shape[0], :src.shape[1]][src > 0] = cls.get(name, 2)
        kind = Image.fromarray(a)
    d = ImageDraw.Draw(kind)                                          # 能进的楼
    for p in [G.rect(-24, 98, 54, 164), G.disc(*L.DRUM, 20, 40), G.rect(-12, 51, 59, 82)] + [G.rect(*b['dp']['r']) for b in L.BLD if 'dp' in b] + [G.rect(h['r'][0], h['r'][2], h['r'][1], h['r'][3]) for h in Q.HALLS] + L.INDOOR:
        d.polygon(T(p), fill=5)
    camp = Image.new('L', (W, Hh), 0)
    d = ImageDraw.Draw(camp)
    d.polygon(T(L.CAMPUS), fill=1)
    d.polygon(T(L.osm(262614785)), fill=1)
    d.polygon(T(L.WW.WS.CAMPUS), fill=1)
    c = np.array(camp)
    for k in ('FX', 'JW', 'HS', 'CY', 'TH', 'ZE'):
        r = L.ROADS[k]
        im = Image.new('L', (W, Hh), 0)
        for q in G.strip(r['line'], r['w'] + 6):
            ImageDraw.Draw(im).polygon(T(q), fill=1)
        c[np.asarray(im) > 0] = 0
    return np.array(nm).astype(np.uint8), (np.array(kind) + c * 16).astype(np.uint8)


def minimap(surf, st):
    x0, z0, x1, z1 = L.FULL
    s = 2.0
    im = Image.new('RGB', (int((x1 - x0) * s), int((z1 - z0) * s)), (34, 47, 44))
    d = ImageDraw.Draw(im)
    T = lambda p: [((x - x0) * s, (z - z0) * s) for x, z in p]
    C = dict(road=(86, 92, 100), croad=(74, 82, 90), median=(40, 62, 52), walk=(52, 58, 62), cwalk=(52, 60, 62), bwalk=(58, 58, 58), swalk=(60, 64, 64), plaza=(72, 74, 74), court_b=(40, 96, 108), court_g=(48, 88, 72), court_n=(58, 90, 58), court_t=(120, 62, 52), court_f=(44, 84, 56), path=(66, 72, 74), park=(60, 64, 68))
    for q in L.LOTS:
        d.polygon(T(q['p']), fill={'grass': (38, 58, 48)}.get(q['g'], (42, 48, 50)))
    for name in ('plaza', 'park', 'walk', 'cwalk', 'bwalk', 'swalk', 'path', 'court_b', 'court_g', 'court_n', 'court_t', 'court_f', 'road', 'croad'):
        for n, ps, *_ in surf:
            if n == name:
                for o, hs in G.tree(G.pc.CT_UNION, ps, []):
                    if n in ('road', 'croad', 'court_b', 'court_g', 'court_n', 'court_t', 'court_f', 'plaza', 'path', 'park'):
                        d.polygon(T(o), fill=C[n])
    for n, ps, *_ in surf:
        if n == 'median':
            for o, hs in G.tree(G.pc.CT_UNION, ps, []):
                d.polygon(T(o), fill=C[n])
    for b in L.BLD:
        if 'fp' in b and not b.get('top'):
            d.polygon(T(b['fp']), fill=(104, 108, 112) if b['st'] != 'dorm' else (128, 96, 84), outline=(28, 34, 36))
    for k, h in L.HERO.items():
        d.polygon(T(h['p']), fill=(190, 98, 66) if k in ('hall', 'canteen') else (120, 128, 132), outline=(28, 34, 36))
    for h in L.HOLES[:3]:
        d.polygon(T(h), fill=(58, 64, 72), outline=(150, 158, 168))
    for h in L.PONDS:
        d.polygon(T(h), fill=(44, 82, 104))
    d.line(T(L.PASS_Q), fill=(214, 178, 84), width=2)
    d.polygon(T(G.grow([G.pos(L.LC_OUT)], .2, 'round')[0]), fill=(190, 194, 196), outline=(28, 34, 36))
    for q in L.jdeck(-.5) + G.strip(L.ZAX, 27):
        d.line(T(q + q[:1]), fill=(150, 158, 168), width=2)
    im.save(ROOT + '/game/assets/tex/minimap.png')


LAY = ('manhole', 'litter', 'pit', 'bike', 'scooter')                # 贴着地面的，不算障碍


def on_road(st, o, g):
    """车道上不许有东西：路标、树、灯杆、箱子逐个对一遍。停着的车和路口护栏另算"""
    bad = {}
    lane = np.array([p for l in st.lanes for p in l['p']])
    for k, v in o.inst.items():
        if k in LAY or k.startswith('pcar'):
            continue
        P = [(q[0], q[2]) for q in v]
        for q, on in zip(v, st.onroad(P)):
            if on and abs(q[1] - g.y1(q[0], q[2])) < 1.0:
                bad.setdefault(k, []).append((round(q[0], 1), round(q[2], 1), round(float(np.hypot(*(lane - (q[0], q[2])).T).min()), 1)))
    pq = [(q[0], q[2]) for q in o.post if abs(q[1] - g.y1(q[0], q[2])) < 1.0]
    for p, on in zip(pq, st.onroad(pq)):
        if on:
            bad.setdefault('柱', []).append((round(p[0], 1), round(p[1], 1)))
    pb = [(q[0], q[2], q[3], q[5]) for q in o.bx if abs(q[1] - q[4] / 2 - g.y1(q[0], q[2])) < 1.2 and max(q[3], q[5]) < 12]
    for p, on in zip(pb, st.onroad([q[:2] for q in pb])):
        if on:
            bad.setdefault('盒', []).append(tuple(round(float(x), 1) for x in p))
    log('车道上的东西', sum(map(len, bad.values())))
    for k, v in bad.items():
        print('   ', k, len(v), v[:30])
    # 校内步行道正中
    pm = G.Mask([q for ln, w in L.PATHS for q in G.strip(ln, max(.6, w - 1.2))])
    for k, v in o.inst.items():
        if k.startswith('t_') or k in ('bin', 'bench', 'benchk', 'pbox', 'ubox1', 'ubox2'):
            w = [(round(q[0], 1), round(q[2], 1)) for q, on in zip(v, pm([(q[0], q[2]) for q in v])) if on]
            if w:
                print('    步行道中间', k, len(w), w[:20])


def main():
    inc = open(ROOT + '/game/shaders/world.gdshaderinc', encoding='utf8').read()      # 着色器里的地图范围对不上，阴影就全错位（0.10 到 0.24 就是这样）
    f = L.FULL
    assert 'const vec4 FULL = vec4(%.1f, %.1f, %.1f, %.1f);' % (f[0], f[1], f[2] - f[0], f[3] - f[1]) in inc, 'world.gdshaderinc 的 FULL 要和 layout.FULL 一致'
    # 分六大步，每步做完存一次盘（ckpt.py）；中断后再跑会从最后一步接着做
    ck = ckpt.Ckpt('--walk' not in sys.argv)
    step, got = ck.load()
    g, surf, info, soup, o, st, col, nn, kn = (got.get(k) for k in ('g', 'surf', 'info', 'soup', 'o', 'st', 'col', 'nn', 'kn'))
    del got
    if step < 1:
        g = D.Grid()
        surf, info = D.surfaces(g)
        log('地面分层')
        ck.save(1, g=g, surf=surf, info=info)
    if step < 2:
        soup = D.Soup()
        o = B.Out(soup, g)
        for b in L.BLD:
            if b.get('no'):
                Q.dorm_plan(b)
        Q.hall_plan()
        ER.plans()
        WR.plans()
        B.all_buildings(o, info['road'])
        for b in L.BLD:
            if b.get('no'):
                Q.dorm(o, b)
        Q.halls(o)
        ER.build(o)
        WR.build(o)
        log('室内')
        log('建筑')
        ck.save(2, g=g, surf=surf, info=info, soup=soup, o=o)
    if step < 3:
        st = S.Street(o, info)
        st.build()
        o.off = st.offroad
        log('街道')
        ck.save(3, g=g, surf=surf, info=info, soup=soup, o=o, st=st)
    if step < 4:
        H.viaduct(o, info)
        H.jramp(o)
        H.viaduct(o, info, L.ZAX, 'medZ', 13.5)
        H.brt(o, info)
        H.gates(o)
        H.courts(o)
        U.passage(o)
        U.garage(o).flush()
        import lcenter
        lcenter.center(o)
        U.tower(o)
        H.arena(o)
        H.drum(o)
        H.pool(o)
        H.plaza(o)
        H.podium(o)
        H.dorm_roofs(o)
        import mid_ext
        mid_ext.yard(o)
        mid_ext.plaza(o)
        H.canteen(o)
        Q.canteen2(o)
        Q.arena_in(o)
        Q.drum_in(o)
        Q.pool_in(o)
        EA.build(o, st)
        import m20
        m20.build(o, st)
        import west_ext
        west_ext.build(o, st)
        L.CLOSE = closes(st)
        H.misc(o, st)
        H.signs(o)
        log('地标')
        ck.save(4, g=g, surf=surf, info=info, soup=soup, o=o, st=st)
    if '--walk' in sys.argv:
        log('分区', st.graph())
        import pickle
        pickle.dump(dict(post=o.post, bx=o.bx, col=[np.asarray(c) for c in o.col], nodes=st.nodes, edges=st.edges), open(sys.argv[-1], 'wb'))
        walk.fix(st, o, g, log)
        return
    if step < 5:
        col = []
        with mp.Pool(6) as pool:
            D.mesh(g, surf, info, soup, col, pool)
            log('地面网格')
            D.marks(g, st.marks, soup, pool)
        log('标线')
        ck.save(5, g=g, surf=surf, info=info, soup=soup, o=o, st=st, col=col)
    if step < 6:
        nn, kn = zones(surf)
        log('分区', st.graph(), st.loops()[0])
        walk.fix(st, o, g, log)
        on_road(st, o, g)
        q_ = [dict(name=b['name'], fp=b.get('fp'), y0=b.get('y0', 0), ytop=b.get('ytop', 0), top=b.get('top'), c=tuple(np.mean(b['p'], 0))) for b in L.BLD]
        clip.fix(o, st, g, q_, info['road'])
        for c, pp in zip(st.cross, st.pedpoles()):               # 行人灯：杆和灯箱是一件，车撞得倒；灯面由游戏按信号点亮
            d = np.subtract(c['b'], c['a'])
            for p_, s_ in zip(pp, (1, -1)):
                if p_ and c['j'] >= 0:
                    o.put('pedsig', p_[0], g.y1(*p_) + L.KERB, p_[1], math.atan2(d[0] * s_, d[1] * s_), 1)
        clip.dump(o, st, g, q_, info['road'])
        log('穿模检查')
        ck.save(6, g=g, surf=surf, info=info, soup=soup, o=o, st=st, col=col, nn=nn, kn=kn)
    minimap(surf, st)
    log('小地图', 'AO', ao_map(g, st, o))

    sits = []
    SIT = dict(msofa=[(0, .08)], barstool=[(0, 0)], pouf=[(0, 0)], rtable=[(-.62, 0), (.62, 0)], bench=[(-.35, .02), (.35, .02)], benchk=[(-.35, .02), (.35, .02)], sofa=[(-.42, .05), (.42, .05)], wtable=[(-.52, .74), (.52, .74), (-.52, -.74), (.52, -.74)], desk2=[(-.3, .24), (.3, .24)], office=[(-.05, .38)], monobloc=[(0, 0)])
    for k, ps in SIT.items():
        for q in o.inst.get(k, []):
            x_, y_, z_, yw = q[:4]
            for u, d in ps:
                b_ = 1 if d >= 0 else -1
                sits.append([k, round(x_ + math.cos(yw) * u + math.sin(yw) * d, 2), round(y_, 2), round(z_ - math.sin(yw) * u + math.cos(yw) * d, 2), round(yw + (0 if k in ('wtable', 'desk2', 'office') else math.pi) + (math.pi if d < 0 and k == 'wtable' else 0), 2)])
    for q in sits:                                                    # 圆桌两边的椅子朝着桌子
        if q[0] == 'rtable':
            c_ = min(o.inst['rtable'], key=lambda e: math.hypot(e[0] - q[1], e[2] - q[3]))
            q[4] = round(math.atan2(-(c_[0] - q[1]), -(c_[2] - q[3])), 2)
    for q in o.inst.get('bed', []):
        sits.append(['bed', round(q[0], 2), round(q[1], 2), round(q[2], 2), round(q[3], 2)])
    for q in o.inst.get('tread', []):
        sits.append(['tread', round(q[0], 2), round(q[1], 2), round(q[2], 2), round(q[3], 2)])
    log('能坐能躺', len(sits))
    bl = Blob()
    idx = dict(meshes=[], inst={})
    nv = nt = 0
    stat = {}
    for (mat, cx, cz), b in sorted(soup.b.items()):
        P, N = np.concatenate(b['p']), np.concatenate(b['n'])
        I = np.concatenate(b['i'])
        e = dict(m=mat, c=[cx, cz], n=len(P), p=bl.add(P), nr=bl.add(N), i=bl.add(I, '<i4'), col=bl.add(np.concatenate(b['c'])))
        if mat not in NOUV:
            e['uv'] = bl.add(np.concatenate(b['uv']))
        if mat in ('ground', 'facade', 'inner'):
            e['uv2'] = bl.add(np.concatenate(b['uv2']))
        if mat in ('ground', 'facade', 'shop', 'inner'):
            e['u0'] = bl.add(np.concatenate(b['u0']))
        idx['meshes'].append(e)
        nv += len(P)
        nt += len(I) // 3
        q = stat.setdefault(mat, [0, 0])
        q[0] += 1
        q[1] += len(I) // 3
    from scipy.spatial import cKDTree
    brk, near = {}, cKDTree(np.array(o.brk or [(1e9, 1e9)]))
    idx['brk'] = brk
    for k, v in group(o.inst).items():
        idx['inst'][k] = [[n, x, y, z] + bl.add(b) for n, x, y, z, b in v]
        if k[:2] == 't_' and o.brk:
            hit = [(np.asarray(b, np.float32).reshape(-1, 16), x, z) for n, x, y, z, b in v]
            brk.setdefault(k, []).extend(np.nonzero(near.query(np.stack([a[:, 3] + x, a[:, 11] + z], 1))[0] < .02)[0].tolist() for a, x, z in hit)
    gc = np.concatenate([c.reshape(-1, 3) for c in col])
    wc = np.concatenate([c.reshape(-1, 3) for c in o.col])
    idx['ground_col'] = bl.add(gc)
    idx['wall_col'] = bl.add(wc)
    # 四周的空气墙
    o.bx += L.air_walls()
    hard = [q for q in o.bx if q not in o.soft]
    idx['boxes'] = bl.add(np.array(hard, np.float32)) + [len(hard)]
    hard = [q for q in o.post if q not in o.soft]
    idx['posts'] = bl.add(np.array(hard, np.float32)) + [len(hard)]
    log('撞得动、压得过的', len(o.soft), '单件', {k: v[0] for k, v in o.pieces.items()})
    idx['pieces'] = {}
    for key, (fam, sp) in o.pieces.items():
        parts = {}
        for (mat, _, _), b in sp.b.items():
            q = parts.setdefault(mat, dict(p=[], n=[], uv=[], c=[], i=[], k=0))
            q['i'].append(np.concatenate(b['i']) + q['k'])
            q['k'] += b['cnt']
            for a in ('p', 'n', 'uv', 'c'):
                q[a] += b[a]
        idx['pieces'][key] = dict(fam=fam, parts=[dict(m=m, p=bl.add(np.concatenate(q['p'])), nr=bl.add(np.concatenate(q['n'])), uv=bl.add(np.concatenate(q['uv'])), col=bl.add(np.concatenate(q['c'])), i=bl.add(np.concatenate(q['i']), '<i4')) for m, q in parts.items()])
    occ = np.array([[p0[0], y1, p0[1], p1[0], y1, p1[1], p1[0], y0, p1[1], p0[0], y0, p0[1]] for p0, p1, y0, y1 in o.occ], np.float32)
    idx['occ'] = bl.add(occ) + [len(occ)]
    idx['h'] = bl.add(g.h)
    idx['names'] = bl.add(nn, 'u1')
    idx['kinds'] = bl.add(kn, 'u1')
    idx['grid'] = dict(x0=g.x0, z0=g.z0, nx=g.nx, nz=g.nz, cell=L.CELL, w=int(nn.shape[1]), h=int(nn.shape[0]))
    os.makedirs(ROOT + '/game/data', exist_ok=True)
    raw = bytes(bl.b)
    import chunks
    chunks.save(idx, raw, '.tmp')
    r2 = lambda v: [round(float(q), 2) for q in v]
    y = lambda p: round(g.y1(p[0], p[1]) + L.KERB, 2)
    logic = dict(
        version='m250-1', kerb=L.KERB, play=L.PLAY, plays=L.PLAYS, full=L.FULL, names=NAMES,
        signals=[dict(p=r2(q['p']), y=round(q['y'], 2), n=r2(q['n']), f=r2(q['f']), arm=round(q['arm'], 2), j=q['j'], ph=q['ph']) for q in st.sig],
        junc=[dict(c=r2(j['c']), n=j['n']) for j in L.JUNC],
        nodes=[r2(q) for q in st.nodes], edges=[list(map(int, e)) for e in st.edges],
        lanes=[dict(p=[r2(q) for q in l['p']], stop=[list(map(int, q)) for q in l['stop']], v=l.get('v', []), cam=l.get('cam', 0)) for l in st.lanes],
        ride=[dict(p=[r2(q) for q in l['p']], stop=[list(map(int, q)) for q in l['stop']]) for l in st.ride],
        far=lanes.far(), viad=[r2(q) for q in o.viad], lights=[r2(q) for q in o.lights], canteen=o.L_canteen, seats=[r2(q) for q in o.seats], bus=[r2(q) for q in o.bus], gatebar=o.gatebar, under=o.under, lifts=o.lifts, spots=o.spots, sits=sits, slots=o.slots,
        poi={k: ([r2(q) + [y(q)] for q in v] if isinstance(v, list) else r2(v) + [y(v)]) for k, v in L.POI.items()},
        cross=[dict(a=r2(c['a']), b=r2(c['b']), j=c['j'], ph=c['ph'], p=[r2(q) if q else [] for q in pp]) for c, pp in zip(st.cross, st.pedpoles())],
        bld=[dict(n=b['name'], c=r2(np.mean(b['fp'], 0)), y=round(b['y0'], 2), t=round(b['ytop'], 2)) for b in L.BLD if 'fp' in b and b['name']])
    with open(ROOT + '/game/data/world.json.tmp', 'w', encoding='utf8') as f:
        json.dump(dict(idx=idx, logic=logic), f, ensure_ascii=False, separators=(',', ':'))
    for f in ('world.bin', 'mesh.bin', 'world.json'):                # 三个文件都写全了才一起换上
        os.replace(ROOT + '/game/data/' + f + '.tmp', ROOT + '/game/data/' + f)
    log('写出', '%d 顶点 %d 三角形' % (nv, nt), '原始 %.1f MB 压缩 %.1f MB' % (len(raw) / 1e6, os.path.getsize(ROOT + '/game/data/mesh.bin') / 1e6), '碰撞 地面 %d 墙 %d 盒 %d 柱 %d' % (len(gc) // 3, len(wc) // 3, len(o.bx), len(o.post)))
    print(stat)
    print({k: len(v) for k, v in o.inst.items()})
    ck.done()

if __name__ == '__main__':
    main()
