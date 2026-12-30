"""把网格从 world.bin 里拆出来，按 96 米一块、按看得见的距离分四层，各自压缩，游戏里走近了才载入。

bake.py 最后会调用 split()；单独运行时直接处理现有的 game/data/world.*（省得为了改分层重新生成整张地图）。
"""
import json
import os
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# 层：base 一直都在；其余的载入距离在 game/src/world/chunks.gd
TIER = {'ground': 'base', 'facade': 'base', 'shade': 'base', 'pond': 'base', 'flat': 'mid', 'shop': 'mid', 'sign': 'mid', 'inner': 'in'}
KEYS = ('p', 'nr', 'i', 'col', 'uv', 'uv2', 'u0')


def split(idx, raw):
    """返回 (剩下的数据, mesh.bin 的内容)，idx 就地改好。网格必须是 raw 里最前面的一段"""
    ms = idx.pop('meshes')
    end = max(e[k][0] + e[k][1] for e in ms for k in KEYS if k in e)
    group = {}
    for e in ms:
        group.setdefault((TIER.get(e['m'], 'near'), *e['c']), []).append(e)
    out, recs = bytearray(), []
    for (t, cx, cz), es in sorted(group.items()):
        b, parts = bytearray(), []
        for e in es:
            q = dict(m=e['m'])
            for k in KEYS:
                if k in e:
                    o, n = e[k]
                    q[k] = [len(b), n]
                    b += raw[o:o + n]
            parts.append(q)
        z = zlib.compress(bytes(b), 7)
        recs.append(dict(t=t, c=[cx, cz], at=[len(out), len(z), len(b)], parts=parts))
        out += z
    idx['chunks'], idx['cut'] = recs, end
    return raw[end:], bytes(out)


def save(idx, raw, ext=''):
    rest, mesh = split(idx, raw)
    idx['raw'] = len(rest)
    open(ROOT + '/game/data/world.bin' + ext, 'wb').write(zlib.compress(rest, 7))
    open(ROOT + '/game/data/mesh.bin' + ext, 'wb').write(mesh)
    print('网格 %d 段 %.1f MB，其余 %.1f MB（解压后）' % (len(idx['chunks']), len(mesh) / 1e6, len(rest) / 1e6))


if __name__ == '__main__':
    p = ROOT + '/game/data/world.json'
    j = json.load(open(p, encoding='utf8'))
    if 'chunks' in j['idx']:
        sys.exit('已经拆过了')
    raw = zlib.decompress(open(ROOT + '/game/data/world.bin', 'rb').read())
    first = [v for k, v in j['idx'].items() if isinstance(v, list) and k != 'meshes' and v and isinstance(v[0], int)]
    end = max(e[k][0] + e[k][1] for e in j['idx']['meshes'] for k in KEYS if k in e)
    assert min(v[0] for v in first) >= end, '网格不在最前面'
    save(j['idx'], raw)
    json.dump(j, open(p, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
