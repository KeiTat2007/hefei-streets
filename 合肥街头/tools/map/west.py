"""0.23.0：把西校区的数据（west_net、west_bld、west_site）并进东校区那套路网表里，layout.py 一开头就调用。"""
import json
import os
import east_data as E
import west_net as N
import west_bld as WB
import west_site as WS

ITEMS = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/osm_west.json', encoding='utf8'))
# 路的样子。人行道、灯、行道树照 2026-03-13 卫星图和学校三维地图看的；没有近景照片，细节是推断
STY = {
    'wjw': dict(l=0, r=2.4, m='b', lamp='lampl', tr=('plane', 3.2, 8, 1.05)), 'wje': dict(l=2.4, r=0, m='b', lamp='lampl', tl=('plane', 3.2, 8, 1.05)),
    'wlx': dict(c='y', m='b', lamp='lampl', tl=('plane', 1.0, 8, 1.1), tr=('plane', 1.0, 8, 1.1)),
    'whd': dict(m='s', lamp='lampl'), 'whb': dict(l=0, r=1.9, m='s', lamp='lampl', tl=('camphor', 1.6, 8, .95)), 'whc': dict(l=0, r=1.9, m='s', lamp='lampl', tl=('camphor', 1.6, 8, .95)),
    'whn': dict(c='y', m='s', lamp='lampl', tl=('plane', 1.0, 9, .95), tr=('plane', 1.0, 9, .95)), 'whx': dict(c='y', m='s', lamp='lampl', tl=('camphor', 1.0, 8, .95), tr=('camphor', 1.0, 8, .95)),
    'wls': dict(m='b', lamp='lampl', tl=('camphor', 1.4, 9, .9), tr=('camphor', 1.4, 9, .9)), 'wyc': dict(l=0, r=1.7, m='s', lamp='lampl', tl=('meta', 2.2, 6.5, 1.0)),
    'wt1': dict(l=0, r=1.6, m='s', lamp='lampl', tl=('camphor', 1.6, 8, .95)), 'wt2': dict(l=0, r=1.2, m='s', lamp='lampl', tl=('camphor', 1.6, 7, 1.0), tr=('camphor', 1.8, 7, 1.0)),
}
YBOX = [('wjw', (-637, -240), 7), ('wje', (-616.8, -240), 7)]
CROSS = [('whx', (-870, -19)), ('wls', (-872, -22)), ('whn', (-740, 260)), ('whd', (-484, 224)), ('wlx', (-450, 33)), ('whd', (-465, 44)), ('whc', (-647, -128)), ('whb', (-608, -126.6)), ('whn', (-590, 260))]

for _k, (_n, _l, _w, _s, _t, _st) in N.ROADS.items():
    assert _k not in E.ROADS, '路名和东校区撞了：' + _k
    E.ROADS[_k] = dict(name=_n, line=[tuple(map(float, p)) for p in _l], w=_w, wl=_s, wr=_s, r=7, kind='cam', axis=_k, lanes=(), v=5.0, two=True)
    if _t:
        E.ROWS += [(_k, sd, .9 + _s, _st, _t, .95) for sd in (1, -1) if _k not in STY]
for _k, _q in STY.items():
    r = E.ROADS[_k]
    r['wl'], r['wr'] = _q.get('l', r['wl']), _q.get('r', r['wr'])
    r['gl'], r['gr'] = 0, 0
    E.ROWS += [(_k, sd, q[1] + (r['wr'] if sd > 0 else r['wl']) * (0 if q[1] > 1.5 else 0), q[2], q[0], q[3]) for sd, q in ((1, _q.get('tr')), (-1, _q.get('tl'))) if q]
E.STY.update(STY)
E.KEYS = tuple(E.KEYS) + N.KEYS
E.YBOX += YBOX
E.CROSS += CROSS
ROADNAMES = sorted({r[0] for r in N.ROADS.values()} - {'西校区'})
E.NAMES += [n for n in ROADNAMES + ['合作化南路', '太湖路', '西区图书馆', '西区学生食堂', '西区学生活动中心', '第三教学楼', '力学楼', '电学楼', '也西湖', '二里河', '西区田径场', '西区宿舍', '医学前沿科学中心', '科技实验楼', '生命科学学院', '同步辐射实验室', '先进光源预研楼',
                                    '西区北门', '西区东门', '西区南门', '学术交流空间', '研究生公寓'] if n not in E.NAMES]
R = WS.R
E.ZONES += [('西区图书馆', R(-610, -62, -495, 32)), ('西区学生食堂', R(-922, -222, -852, -132)), ('西区学生活动中心', R(-962, -106, -888, 42)), ('第三教学楼', R(-866, 34, -696, 148)), ('力学楼', R(-662, 64, -480, 182)), ('电学楼', R(-822, 158, -592, 228)), ('也西湖', WS.LAKE),
            ('二里河', WS.RIVER), ('西区田径场', R(-1088, -110, -980, 64)), ('西区宿舍', R(-830, -230, -732, -118)), ('西区宿舍', R(-548, 240, -404, 442)), ('研究生公寓', R(-448, 42, -378, 190)), ('医学前沿科学中心', R(-1090, -215, -934, -128)), ('科技实验楼', R(-506, -238, -352, -166)),
            ('生命科学学院', R(-442, -110, -332, 24)), ('同步辐射实验室', R(-1095, 270, -905, 440)), ('先进光源预研楼', R(-662, 392, -566, 432)), ('西区北门', R(-656, -256, -598, -206)), ('西区东门', R(-352, 20, -326, 48)), ('西区南门', R(-748, 436, -722, 456)), ('学术交流空间', R(-692, -20, -648, 24))]
E.FE.CARS += WS.CARS
E.FE.WOODS += WS.WOODS
_nets = E.FE.nets


def _all(osm, trk):
    import geo as G
    gr = lambda p, d=.7: G.grow([G.pos(p)], d)[0]
    return _nets(osm, trk) + [('西区田径场', gr(WS.TRACK_P, 1.4), [(-980, -60, 3.2), (-980, 36, 3.2), (-1030, 63.6, 3.2), (-1086, 40, 3.0), (-985, -92, 3.0)]),
                              ('西区篮球场（西）', gr(R(-1033, 91, -998, 120)), [(-997.4, 105, 2.4), (-1015, 90.4, 2.2)]), ('西区篮球场（南）', gr(R(-716, 343, -679, 374)), [(-716.6, 358, 2.4), (-697, 374.6, 2.2)])]


E.FE.nets = _all
