"""校内支路：从 OpenStreetMap 里挑出游戏里还没有的车行支路，避开楼，接到主路上，写成 svc.json。
只在路网改动时手动跑一次：python tools/map/svc.py"""
import json
import math
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
# OSM 编号: 宽。和卫星图（2026-03-13）对过：位置偏得厉害的几条不用，改在 east_data 里手画
WAYS = {265033437: 5, 265033440: 5, 265575538: 4, 1135310346: 4.5, 265575541: 4.5, 265575550: 4, 270537515: 6, 270829481: 4.5, 286026284: 5, 286026285: 4.5,
        290099136: 6, 290099137: 4, 290099139: 4, 290099140: 4.5, 265033443: 5.5, 298742075: 4, 302181056: 5, 1135310345: 5, 306372988: 4, 306372990: 4, 306372992: 5,
        306496881: 4, 308701261: 5, 265032064: 5, 265032065: 4.5, 265032066: 5, 265384837: 5, 285860081: 4, 285860082: 4, 285860084: 4.5, 298766172: 4.5, 298766877: 4.5,
        1135360052: 4.5, 265033444: 6, 298737709: 5, 298737708: 5, 365948005: 4, 365948006: 4.5, 416443778: 5, 416443779: 4.5, 416443780: 4.5}


def main():
    os.environ['SVC_SKIP'] = '1'
    import layout as L
    import geo as G
    foot = [G.pos(b['p']) for b in L.BLD] + [G.pos(h['p']) for h in L.HERO.values()]
    court = [G.pos(p) for m, p, _ in L.PADS if m.startswith('court') or m == 'park']
    rd = [(np.array(G.resample(r['line'], 1.0)), r['w']) for r in L.ROADS.values()]
    out, done = {}, []
    for e in L._ITEMS:
        i = e['id']
        if i not in WAYS or i in done:
            continue
        done.append(i)
        w = WAYS[i]
        q = [tuple(p) for p in G.resample([tuple(p) for p in e['g']], 1.0)]
        P = np.array(q)
        d = G.seg_dist(foot, P)
        ins = np.array(G.inside(foot, P))
        c = np.where(ins, -1, d)
        ok = (c > w / 2 + .5) & ~np.array(G.inside(court, P)) & (G.seg_dist(court, P) > w / 2 + .3)
        # 离已有路面的距离：钻进别的路里最多留一点，好接上
        near = np.array([min(np.hypot(*(R - p).T).min() - W / 2 for R, W in rd) for p in P])
        runs, cur = [], []
        for j in range(len(q)):
            if ok[j] and near[j] > -1.2:
                cur.append(j)
            else:
                runs.append(cur)
                cur = []
        runs.append(cur)
        k = 0
        for r in runs:
            free = [j for j in r if near[j] > .6]
            if len(free) < 9:
                continue
            a, b = max(r[0], free[0] - 3), min(r[-1], free[-1] + 3)
            ln = q[a:b + 1]
            # 断头离主路不远就接过去
            for end in (0, -1):
                p = np.array(ln[end])
                best = min(((np.hypot(*(R - p).T).min(), n) for n, (R, W) in enumerate(rd)))
                if best[0] < rd[best[1]][1] / 2 + 9 and best[0] > 1.5:
                    R = rd[best[1]][0]
                    t = tuple(R[np.hypot(*(R - p).T).argmin()])
                    s = np.array(G.resample([tuple(p), t], .5))
                    if G.seg_dist(foot, s).min() > w / 2 and not np.array(G.inside(foot, s)).any():
                        ln = [t] + ln if end == 0 else ln + [t]
            line = [ln[0]] + ln[4:-4:5] + [ln[-1]]
            out[f'v{i}{"abc"[k]}'] = dict(w=w, line=[(round(float(x), 2), round(float(z), 2)) for x, z in line])
            k += 1
        print(i, '长', len(q), '留', sum(len(r) for r in runs), '段', k, '被楼挡', int((~ok).sum()))
    json.dump(out, open(HERE + '/svc.json', 'w', encoding='utf8'), ensure_ascii=False)
    print(len(out), '条')


if __name__ == '__main__':
    main()
