"""西校区两座人像：钱学森像（也西湖北侧）、严济慈像（三教东南的严济慈广场）。

钱学森像尺寸照近代力学系网页（2010-06-24 发布）：人像 2.55 米，红砂岩背景高 3 米、长 6 米、厚 1.5 米，墙上刻着第二宇宙速度公式。
https://mech.ustc.edu.cn/2010/0701/c4596a40634/page.htm
严济慈像：青铜坐像，高 2.8 米（科大校园百科，搜索摘要）；0.26.0 照实拍全景重做，在 west_26.yanplaza。
人物网格由 tools/make_statue.gd 从 Rocketbox（MIT）摆姿势烤出来，只求端正，不求面貌相像；朝向是推断。"""
import math
from build import GRANITE
from hero import sign, wallk, K
from monument import fig, tube, BRONZE

QXS, YAN, BSZ = (-727, -108), (-757.2, 146), (-446.5, -37)


def qxs(o):
    import west_27                                                # 照学校实景地图机位 10 重做
    west_27.qxs(o, QXS)


def bsz(o, st):
    """贝时璋像：深色铜胸像，粗面灰花岗岩方柱，正面刻名字和生卒年，下面一道弧形浮雕；草坪上几排刷白树干的银杏、一条青石板小路。
    照片：生医部网页 2024-04-10 <https://biomed.ustc.edu.cn/2024/0410/c27361a637745/page.htm>、
    科大新闻网 2017-03-31 <http://news.ustc.edu.cn/info/1055/54945.htm>。朝西和准确位置按照片背景（西廊的浅色墙、玻璃门）推的"""
    x, z = BSZ
    y = o.g.y1(x, z) + K
    ST = dict(C=(.62, .61, .58), **wallk(GRANITE))
    o.s.box('facade', (x, y + .95, z), (.86, 2.1, .92), 0, **ST)
    o.s.box('facade', (x + .1, y + .8, z), (.86, 1.8, 1.12), 0, **ST)
    for i in range(7):                                               # 弧形浮雕
        a = -1.05 + i * .35
        o.s.box('facade', (x - .45, y + 1.05 + .28 * math.cos(a), z + .36 * math.sin(a)), (.07, .09, .17), 0, **ST)
    o.s.box('facade', (x - .45, y + .72, z), (.07, .95, .12), 0, **ST)
    o.solid((x + .05, y + 1.5, z), (1.0, 3.1, 1.1))
    sign(o, 'bsz_n', (x - .445, y + 1.72, z), (-1, 0), .17)
    sign(o, 'bsz_y', (x - .445, y + 1.56, z), (-1, 0), .075)
    k = 1.95
    fig(o, 'qian', (x, z), y + 2.0 - 1.27 * k, k, math.pi / 2, ymin=1.27)
    for i in range(15):                                              # 石板路：从像前往西北绕到路边
        t = i / 14
        q = (x - 1.6 - 8.0 * t, z + 3.4 - 9.5 * t ** 1.5)
        o.s.box('flat', (q[0], o.g.y1(*q) + K + .02, q[1]), (.42, .07, .95), .5 * t, C=(.36, .37, .38, .8))
    n = 0
    for dx, zs in ((3.2, (-8, -4.2, -1.4, 1.6, 4.6, 8)), (6.0, (-6.5, -2.8, 3.2, 6.6)), (-1.0, (-7.6, 7.4))):
        for dz in zs:
            q = (x + dx, z + dz)
            if not st.free(*q, 1.0, canopy=True):
                continue
            st.tree('ginkgo', *q, .78, False)
            st.take(*q, 1.6)
            h = o.g.y1(*q) + K
            tube(o, (q[0], h - .1, q[1]), (q[0], h + 1.05, q[1]), .19, .16, (.80, .80, .77, .9))
            n += 1
    print('      贝时璋像旁的银杏', n)


def build(o, st):
    qxs(o)
    bsz(o, st)
