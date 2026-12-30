"""重新生成地图以后，楼的地面标高可能变了，测试里写死的高度跟着改。
做法：tools/tests/bases.json 记着“测试里的数字对应的是哪一版标高”，和现在 game/data/world.json 里的比，差多少就加多少。
用法：python -X utf8 tools/tests/refloor.py          加 --check 只看差多少，不改"""
import json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, R + '/tools/map')
import geo as G
import layout as L

GROUPS = ('B', 'G', 'P', 'R', 'AA', 'AC')         # 高度跟着楼走的几组。其余各组用的是石台、泳池、车库这些定死的标高
CP, BP = R + '/tools/tests/cases.json', R + '/tools/tests/bases.json'


def bases(p):
    return {'%s|%.2f|%.2f' % (b['n'], *b['c']): b['y'] for b in json.load(open(p, encoding='utf-8'))['logic']['bld']}


def main():
    new = bases(R + '/game/data/world.json')
    old = json.load(open(BP, encoding='utf-8'))
    import numpy as np
    B = []
    for b in L.BLD:
        p = G.pos(b['p'])
        c = np.mean(p, 0)
        f = lambda T: min(((abs(float(k.split('|')[1]) - c[0]) + abs(float(k.split('|')[2]) - c[1]), y) for k, y in T.items() if k.split('|')[0] == b['name']), default=(9, 0))
        u, v = f(new), f(old)
        if b['name'] and u[0] < 3 and v[0] < 3:              # 中心差一点没关系，轮廓收过边
            B.append((p, u[1] - v[1], b['name']))

    def delta(x, z):
        best = (12.0, 0.0, None)
        for p, d, n in B:
            e = 0.0 if G.inside([p], [(x, z)])[0] else float(G.seg_dist([p], np.array([(x, z)]))[0])
            if e < best[0]:
                best = (e, d, n)
        return best[1], best[2]

    c = json.load(open(CP, encoding='utf-8'))
    n = 0
    for g in GROUPS:
        for q in c[g]['roles'].values():
            at = None
            for i, s in enumerate(q['steps']):
                t = s
                m = re.match(r'tp=([-\d.]+),([-\d.]+)(?:,([-\d.]+))?$', s)
                if m:
                    at = float(m[1]), float(m[2])
                    if m[3] and delta(*at)[0]:
                        t = 'tp=%s,%s,%.2f' % (m[1], m[2], float(m[3]) + delta(*at)[0])
                elif s.startswith('go='):
                    at = tuple(float(v) for v in s[3:].split(',')[:2])
                elif at and 'global_position.y' in s and 'POOL_Y' not in s and 'marks.y' not in s:
                    m = re.search(r'Vector2\((-?[\d.]+),(-?[\d.]+)\)\)', s)
                    d, nm = delta(*((float(m[1]), float(m[2])) if m else at))

                    def sh(k):
                        op, v = k[2], float(k[3])
                        if op in '<>':
                            return k[0] if v <= -4 else '%s%s%.2f' % (k[1], op, v + d)       # -4 以下是地下车库，标高定死
                        v = (v if op == '-' else -v) + d
                        return '%s%s%.2f' % (k[1], '-' if v >= 0 else '+', abs(v))
                    if d:
                        t = re.sub(r'(global_position\.y)([-+<>])(-?\d[\d.]*)', sh, s)
                if t != s:
                    n += 1
                    print(g, q['name'], s[:70], '→', t[:70])
                    q['steps'][i] = t
    print('改了', n, '处')
    if '--check' not in sys.argv:
        json.dump(c, open(CP, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
        json.dump(new, open(BP, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0)


main()
