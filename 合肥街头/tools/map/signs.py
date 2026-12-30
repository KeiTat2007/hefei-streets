"""招牌图集：店招、楼名、路名牌、校名、菜单、车牌。输出 signs.png、signs.json、sign_atlas.gd。"""
import json
import os
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BOLD = ROOT + '/art_src/font/SourceHanSansCN-Bold.otf'
REG = ROOT + '/art_src/font/SourceHanSansCN-Regular.otf'
W, H = 4096, 7552
RED, BLUE, GREEN, WHITE, GOLD, YEL, BLACK = (188, 24, 20), (16, 66, 140), (18, 112, 62), (250, 248, 242), (226, 178, 74), (250, 206, 40), (26, 26, 28)
S = []


def add(key, text, bg, fg, w=440, h=98, sub='', side='', edge=None, vert=False, fit=.86, ol=None):
    S.append(dict(key=key, text=text, bg=bg, fg=fg, w=w, h=h, sub=sub, side=side, edge=edge, vert=vert, fit=fit, ol=ol))


# 店名都是虚构或通称，只有楼名、路名、站名用真实地名
# 朝阳综合楼一排吃的，品类和真实街面一致
for i, (t, s, bg, fg) in enumerate((('小马烧烤', '牛羊肉串 · 夜宵', RED, YEL), ('沙县小吃', '拌面 · 蒸饺 · 炖罐', (206, 40, 26), WHITE), ('重庆火锅鱼', '酸菜鱼 · 水煮鱼', (120, 16, 14), GOLD), ('巷口川菜馆', '家常小炒', RED, WHITE),
                                    ('云南过桥米线', '砂锅 · 米线', (232, 180, 40), (120, 20, 10)), ('牛肉拉面', '清真 · 盖浇饭', GREEN, WHITE), ('烟酒超市', '冷饮 · 充值', BLUE, WHITE), ('文具打印', '复印 · 装订 · 证件照', WHITE, RED))):
    add('n%d' % i, t, bg, fg, sub=s)
shops = [('二嫂水饺', '手工现包', RED, WHITE), ('淮南牛肉汤', '烧饼 · 豆饼', (150, 26, 20), YEL), ('老北京炸酱面', '', (90, 26, 18), GOLD), ('土菜馆', '合肥本地菜', (70, 38, 20), GOLD), ('黄焖鸡米饭', '', (226, 150, 30), BLACK),
         ('麻辣烫', '自选称重', RED, YEL), ('鸡蛋灌饼', '现做现卖', YEL, RED), ('包子铺', '豆浆 · 油条', WHITE, RED), ('奶茶店', 'MILK TEA', (240, 210, 196), (90, 44, 30)), ('水果店', '新鲜直达', GREEN, YEL),
         ('便利店', '24 小时', (20, 120, 90), WHITE), ('大药房', '医保定点', (14, 124, 80), WHITE), ('理发店', '剪 · 烫 · 染', BLACK, WHITE), ('眼镜店', '验光配镜', (30, 60, 130), WHITE), ('手机维修', '贴膜 · 换屏', (240, 120, 20), WHITE),
         ('电脑组装', '显卡 · 装机', BLUE, YEL), ('数码广场', '笔记本 · 相机', (20, 90, 170), WHITE), ('打印复印', '论文 · 图文', WHITE, BLUE), ('旅馆', '住宿 · 钟点房', (96, 30, 90), WHITE), ('五金日杂', '水电维修', (60, 70, 84), YEL),
         ('电动车行', '维修 · 换电池', (20, 100, 60), YEL), ('干洗店', '', (90, 150, 200), WHITE), ('房产中介', '租房 · 二手房', (24, 130, 70), WHITE), ('驾校报名', '', (200, 60, 30), WHITE), ('书店', '教材 · 考研', (110, 60, 30), WHITE),
         ('网吧', '高配 · 宵夜', (30, 20, 60), (120, 230, 255)), ('咖啡', 'COFFEE', (44, 36, 32), WHITE), ('烤鸭店', '挂炉现烤', (150, 20, 16), GOLD), ('小龙虾', '夜宵大排档', RED, WHITE), ('修锁配钥匙', '', YEL, BLACK), ('快递代收', '寄件取件', (40, 44, 52), YEL), ('文化用品', '', (180, 30, 40), WHITE)]
for i, (t, s, bg, fg) in enumerate(shops):
    add('s%d' % i, t, bg, fg, sub=s)
import shops as SH_
SH_.add_signs(add)
# 楼名：透明底立体字
for k, t, c in (('xingke', '兴科大厦', (196, 26, 20)), ('jinmeng', '金梦大厦', (200, 40, 30)), ('waiyun', '外运大厦', (240, 240, 240)), ('huangjin', '黄金广场', (232, 176, 50)), ('saibo', '赛博数码广场', (240, 240, 240)), ('xingya', '兴亚电脑城', (200, 34, 28)),
                ('ruiqi', '新瑞祺大厦', (240, 240, 240)), ('eye', '眼科医院', (30, 110, 180)), ('swx', '食为先大酒店', (232, 176, 50)), ('dianli', '安徽电力', (30, 120, 90)), ('hfxy', '合肥学院', (196, 26, 20)), ('hongji', '鸿基广场', (226, 170, 60)), ('gyzq', '国元证券', (236, 240, 244)), ('liji', '立基大厦', (240, 240, 240)),
                ('aoyuan', '奥园城央壹品', (226, 180, 80)), ('med', '医学楼', (190, 150, 70)), ('lab', '理化科学实验中心', (190, 150, 70)), ('chem', '应用化学楼', (190, 150, 70)), ('art', '艺术教学中心', (190, 150, 70)), ('bsy', '本科生院', (190, 150, 70))):
    add('b_' + k, t, None, c, w=116 * len(t), h=124, fit=.96, ol=(60, 40, 30))
import east_data as E_
for k, t in E_.SIGNS:
    add('b_' + k, t, None, {'e_snb': (190, 30, 26), 'e_ss': (96, 96, 98)}.get(k, (196, 150, 60) if k[1] == '_' or len(k) == 2 else (240, 236, 226)), w=96 * len(t), h=104, fit=.96, ol=(60, 40, 30))
for k, t in (('w_st', '学生食堂'), ('w_3j', '第三教学楼'), ('w_hd', '学生活动中心'), ('w_yx', '医学前沿科学中心'), ('w_kj', '科技实验楼'), ('w_sm', '生命科学学院'), ('w_tb', '国家同步辐射实验室'), ('w_xf', '合肥先进光源'), ('w_tsg', '图书馆')):
    add('b_' + k, t, None, (196, 150, 60), w=96 * len(t), h=104, fit=.96, ol=(60, 40, 30))
add('e_lib', '图书馆', None, (196, 150, 60), w=330, h=104, fit=.96, ol=(60, 40, 30))
add('snb', '少年班', None, (196, 30, 26), w=330, h=104, fit=.96, ol=(90, 20, 16))
add('snb_en', 'School of the Gifted Young', None, (70, 92, 120), w=900, h=96, fit=.96)
add('pulou', '璞楼', None, (206, 164, 84), w=230, h=110, fit=.96, ol=(90, 60, 20))
add('m_ghsh', '感怀思惠', None, (176, 28, 22), w=420, h=110, fit=.96)
add('m_yppf', '勇攀高峰', None, (176, 28, 22), w=420, h=110, fit=.96)
add('press', '中国科大出版社', None, (196, 30, 24), w=690, h=100)
for k_, t_ in (('w_zd', '猪肚鸡'), ('w_hb', '汉堡 炸鸡'), ('w_bf', '拌饭 肉煲'), ('w_tb', '铁板面'), ('w_hm', '黄焖鸡 排骨'), ('w_gj', '盖浇饭'), ('w_mm', '砂锅焖面'), ('w_cz', '称重菜'), ('w_kb', '烤包 烧饼'),
               ('w_mg', '冒菜 火锅'), ('w_zc', '炸串 小炒'), ('w_db', '蛋包饭'), ('w_hs', '红薯粥 包子'), ('w_pp', '泡泡拌饭')):
    add(k_, t_, RED, WHITE, w=80 + 52 * len(t_), h=80)
for k_, t_ in (('w_xy', '西苑餐厅'), ('w_fh', '芳华餐厅'), ('w_jj', '金桔园餐厅 清真'), ('w_xt', '西区学生食堂'), ('w_xs', '西三餐厅'), ('w_zy', '正阳楼餐厅')):
    add(k_, t_, (40, 58, 74), WHITE, w=90 + 60 * len(t_), h=96)
for k_, t_, w_, v_ in (('w26_cs', '信息科学技术学院  计算机科学与技术学院', 1700, 0), ('w26_wa', '网络空间安全学院', 120, 1), ('w26_js', '计算机实验教学中心', 120, 1), ('w26_l1', '工程科学学院  力学一楼', 1000, 0), ('w26_l2', '工程科学学院  力学二楼', 1000, 0), ('w26_l4', '力学四楼', 420, 0), ('w26_xz', '信息与智能学部', 700, 0), ('w26_hy', '核科学技术学院', 720, 0), ('w26_nsrl', '国家同步辐射实验室', 900, 0), ('w26_v', '国家同步辐射实验室', 120, 1), ('w26_qm', '西区气膜馆', 520, 0)):
    add(k_, t_, None, (214, 164, 70) if k_ != 'w26_qm' else (40, 70, 120), w=w_, h=108 if not v_ else 108 * len(t_), vert=bool(v_), fit=.96)
add('w27_gc', '工程科学学院', None, (214, 164, 70), w=520, h=104, fit=.96)                       # 院名石、商业楼门头（学校实景地图 2021-10-13）
add('ahu', '安徽大学', None, (214, 170, 84), w=520, h=140, fit=.96)                             # 安大龙河校区南门校名碑
add('w27_yd', '眼镜店  水果店  复印打印', (170, 30, 26), WHITE, w=760, h=84)
add('fanghua', '芳华餐厅', None, (236, 236, 232), vert=True, w=130, h=520)
add('num_e', '中国科学技术大学', (92, 92, 94), (226, 178, 74), w=560, h=104)
for k, t, bg, fg, w, h in [('r' + n, n, (244, 244, 240), (18, 60, 128), 150, 64) for n in ('1101 1201 1301 1102 1202 1302 1109 1115 2102 2103 2104 2121 2105 2106 2201 2202 2203 2204 2205 2206 2207 2208 2209 2210 2211 '
                                                                                         '5101 5102 5103 5104 5105 5106 5107 ' + ' '.join('3A%d%02d' % (f, r) for f in (1, 2, 3) for r in (2, 3, 4, 9, 10)) + ' 3C101 ' + ' '.join('3C%d%02d' % (f, r) for f in (1, 2, 3) for r in (2, 3, 4))).split()] + [
        ('r_rest', '教师休息室', (244, 244, 240), (18, 60, 128), 260, 72), ('r_wc', '卫生间', (244, 244, 240), (18, 60, 128), 180, 72), ('e1_hall', '物理实验教学中心', (120, 30, 26), (240, 220, 170), 560, 80),
        ('wl_led', '欢迎来到西区图书馆', None, (236, 242, 252), 620, 100), ('mfang', '门卫室', (30, 74, 130), WHITE, 240, 72),
        ('fire', '火灾科学国家重点实验室', None, (150, 116, 60), 1100, 120), ('ktx', '反磁场箍缩磁约束聚变实验装置', None, (150, 112, 50), 1500, 120), ('ktx_e', 'Keda Torus eXperiment', None, (150, 112, 50), 1000, 90),
        ('gate_g', '中国科学技术大学', None, (214, 164, 70), 900, 130), ('gate_t', '国家同步辐射实验室', None, (58, 58, 60), 1000, 130),
        ('bio_bg', '一楼报告厅', (244, 244, 240), (18, 60, 128), 260, 72), ('bsz_n', '贝时璋', None, (40, 40, 40), 260, 100), ('bsz_y', '1903--2009', None, (40, 40, 40), 300, 70),
        ('qx_f', 'v = √(2GM/R) = 11.2 km/s', None, (232, 236, 230), 760, 110), ('qx_n', '钱学森', None, (230, 200, 130), 260, 100), ('qx_b', '任何科学上的伟大创造，都是平凡的大量积累的结果。', None, (230, 200, 130), 1300, 80), ('yan_n', '严济慈', None, (206, 164, 84), 260, 100),
        ('r_wk', '本版未开放', (244, 244, 240), (18, 60, 128), 260, 72), ('r_off', '宿舍', (244, 244, 240), (18, 60, 128), 150, 64), ('dorm_desk', '值班室', (30, 74, 66), WHITE, 260, 80), ('wl_zx', '自习室', (30, 74, 66), WHITE, 240, 72),
        ('wl_yt', '研讨室', (30, 74, 66), WHITE, 240, 72), ('wl_xx', '红专并进 理实交融', None, (214, 176, 96), 760, 110), ('wl_wl', '未来学习中心', None, (214, 176, 96), 600, 110), ('lib_yc', '英才书苑', (96, 62, 36), (250, 240, 220), 320, 80), ('lib_sk', '社科借阅室（东）', (30, 74, 66), WHITE, 460, 72), ('lib_skw', '社科借阅室（西） 本版未开放', (30, 74, 66), WHITE, 620, 72), ('lib_kj', '科技借阅室 本版未开放', (30, 74, 66), WHITE, 520, 72),
        ('lib_wai', '外文借阅室 本版未开放', (30, 74, 66), WHITE, 520, 72), ('lib_zxe', '东自习室', (30, 74, 66), WHITE, 280, 72), ('lib_zxw', '西自习室', (30, 74, 66), WHITE, 280, 72), ('lib_desk', '服务台', (30, 74, 66), WHITE, 260, 80),
        ('lib_self', '自助借还', (30, 74, 66), WHITE, 260, 64), ('lib_1f', '一层 采编 机房  非开放区域', (60, 62, 64), WHITE, 560, 64),
        ('yc_book', '教材展示', (96, 62, 36), (250, 240, 220), 240, 64), ('yc_press', '出版社专区', (96, 62, 36), (250, 240, 220), 280, 64), ('yc_paper', '报刊阅览', (96, 62, 36), (250, 240, 220), 240, 64), ('yc_talk', '教学研讨', (96, 62, 36), (250, 240, 220), 240, 64),
        ('st_nr', '牛肉汤', RED, WHITE, 240, 80), ('st_mx', '烫面 米线 粉丝', RED, WHITE, 400, 80), ('st_ts', '特色饭', RED, WHITE, 240, 80), ('st_sj', '水饺', RED, WHITE, 180, 80), ('canteen_in', '内区就餐 →', (30, 110, 70), WHITE, 320, 80),
        ('st_kc', '快餐一', RED, WHITE, 240, 80), ('st_dl', '荤菜', RED, WHITE, 180, 80), ('st_sc', '素菜', RED, WHITE, 180, 80), ('st_zs', '米饭 花卷 馒头', RED, WHITE, 400, 80), ('st_zc', '稀饭 汤圆', RED, WHITE, 300, 80),
        ('dy_main', '东苑餐厅 本版未开放', (120, 60, 24), WHITE, 480, 72), ('dy_fw', '东苑风味餐厅', (120, 60, 24), WHITE, 380, 72), ('qyc', '沁园春 本版未开放', (120, 60, 24), WHITE, 440, 72), ('dy_shut', '东苑风味餐厅 暂停营业', (250, 248, 242), RED, 560, 110),
        ('xsg', '校史馆', (40, 30, 26), (214, 176, 96), 300, 84), ('wk', '蜗壳时光 茶餐厅', (244, 246, 240), (20, 120, 62), 560, 120), ('wk_1', '套餐', (244, 246, 240), (20, 120, 62), 180, 80), ('wk_2', '炒饭 炒面', (244, 246, 240), (20, 120, 62), 300, 80), ('wk_3', '小炒', (244, 246, 240), (20, 120, 62), 180, 80), ('wk_4', '饮料 果汁', (244, 246, 240), (20, 120, 62), 300, 80), ('wk_hs', '餐具回收处', (244, 246, 240), (20, 120, 62), 320, 80), ('wk_led', '一粥一饭当思来之不易', (24, 6, 6), (255, 60, 36), 760, 72), ('st_plate', '东区学生餐厅', (22, 34, 92), (226, 196, 120), 460, 96), ('dy_gold', '东苑餐厅', None, (150, 104, 36), 420, 120),
        ('kdgd', '科大糕点', (8, 8, 10), (250, 170, 190), 400, 92), ('kdms', '科大美食广场', None, (196, 40, 34), 560, 100),
        ('hd_shop', '商店 本版未开放', (30, 90, 150), WHITE, 400, 72), ('ms_up', '美食广场 二楼 ↑', RED, WHITE, 420, 80), ('ms', '美食广场', RED, YEL, 360, 100),
        ('ms_ky', '北京烤鸭', (250, 244, 232), (150, 30, 20), 300, 80), ('ms_yf', '无骨鱼饭', (250, 244, 232), (150, 30, 20), 300, 80), ('ms_tb', '铁板饭', (250, 244, 232), (150, 30, 20), 240, 80), ('ms_xg', '麻辣香锅', (250, 244, 232), (150, 30, 20), 300, 80),
        ('ms_xm', '来碗小面', (250, 244, 232), (150, 30, 20), 300, 80), ('ms_bm', '拌面拌粉', (250, 244, 232), (150, 30, 20), 300, 80), ('ms_tc', '套餐', (250, 244, 232), (150, 30, 20), 180, 80), ('ms_gz', '鲜榨果汁', (250, 244, 232), (150, 30, 20), 300, 80),
        ('xz', '星座餐厅', None, (24, 120, 74), 420, 124), ('xz_in', '星座餐厅', (96, 52, 32), (246, 236, 214), 320, 80), ('xz_mian', '牛肉面', (110, 34, 28), WHITE, 240, 80), ('xz_pan', '炒面 汤面', (110, 34, 28), WHITE, 300, 80),
        ('xz_chao', '炒饭', (110, 34, 28), WHITE, 180, 80), ('xz_cai', '打菜窗口', (110, 34, 28), WHITE, 300, 80), ('lh_wall', '理化大楼', None, (120, 84, 40), 420, 110), ('dx_t', '地学展厅', None, (230, 214, 180), 420, 110)]:
    add(k, t, bg, fg, w=w, h=h, fit=.96 if bg is None else .86)
GILT = (206, 164, 84)
for k, t, c, w, h in (('m_guo', '郭沫若像', GILT, 420, 110), ('m_qian', '钱临照', GILT, 330, 110), ('m_qian2', '1906—1999', GILT, 420, 72), ('m_niu', '孺子牛', (150, 24, 18), 360, 120), ('m_star', '中国科大星', (236, 236, 236), 500, 100), ('m_ge', '永恒的东风', GILT, 520, 110)):
    add(k, t, None, c, w=w, h=h, fit=.96)
add('m_med', '科大医学楼', None, (226, 228, 230), w=560, h=110, fit=.96)
add('h2o_off', '对外联络与基金事务处｜校友会｜教育基金会', None, (150, 104, 40), w=900, h=90, fit=.96)
add('m_med_en', 'Medical Science Building', None, (226, 228, 230), w=820, h=96, fit=.96)
add('zcjy', '忠诚党的教育事业', None, (120, 112, 100), w=92, h=560, vert=True, fit=.96)
add('nic1', '中国科学技术大学 网络信息中心', None, (206, 160, 76), w=1100, h=104, fit=.96)
add('nic2', '国家高性能计算中心（合肥）', None, (206, 160, 76), w=1000, h=104, fit=.96)
add('ess1', '地球和空间科学学院', None, (240, 240, 238), w=820, h=110, fit=.96)
add('ess2', 'SCHOOL OF EARTH AND SPACE SCIENCES', None, (240, 240, 238), w=1100, h=84, fit=.96)
add('h_v', '中国科学技术大学医院', None, (205, 30, 26), w=100, h=1000, vert=True, fit=.96)
add('hgate', '中国科学技术大学', (238, 238, 234), (24, 24, 26), w=120, h=660, vert=True, fit=.9)
add('hbooth', '治安岗亭  POLICE', None, (30, 60, 170), w=560, h=90, fit=.96)
add('h_gh', '挂号  收费', (20, 106, 100), WHITE, w=420, h=90, fit=.8)
add('h_yf', '药 房', (20, 106, 100), WHITE, w=300, h=90, fit=.7)
add('h_mz', '门诊诊室', (244, 244, 240), (18, 60, 128), w=260, h=72)
add('h_yk', '眼科门诊', (244, 244, 240), (18, 60, 128), w=260, h=72)
add('h_red', '科大医院', None, (225, 24, 20), w=620, h=160, fit=.96)
add('h_eye', '科大眼科', None, (20, 150, 110), w=420, h=104, fit=.96)
add('h_er', '急诊', None, (225, 24, 20), w=240, h=110, fit=.96)
add('env_n', '化学实验教学中心', None, (226, 226, 226), w=640, h=84, fit=.96)
add('badm', '羽毛球馆', (24, 60, 140), WHITE, w=300, h=100)
add('ustc_g', '中国科学技术大学', None, (206, 164, 84), w=760, h=110, fit=.96)
add('zy_h', '仲英书院', None, (168, 26, 20), w=420, h=110, fit=.96)
add('zy_v', '仲英书院', None, (226, 176, 70), w=92, h=440, vert=True, fit=.96)
for k, t, w, h in (('m_xf1', '勤奋学习', 112, 440), ('m_xf2', '红专并进！', 100, 470), ('m_xf3', '郭沫若', 80, 240)):
    add(k, t, None, GILT, w=w, h=h, vert=True, fit=.96)
add('to_mid', '下穿通道 去往中校区', (18, 60, 128), (250, 248, 242), w=560, h=104)
add('gym', '综合体育中心', None, (244, 240, 232), w=900, h=160, fit=.96, ol=(90, 40, 28))
add('drum', '训练馆', None, (236, 236, 236), w=450, h=150, fit=.96, ol=(40, 40, 40))
add('pool', '游泳馆', None, (40, 90, 150), w=450, h=150, fit=.96)
add('canteen', '桃李苑餐厅', None, (200, 30, 22), w=750, h=150, fit=.96, ol=(255, 240, 220))
add('tly', '桃李苑', None, (255, 150, 40), w=380, h=150, fit=.96, ol=(120, 40, 10))
add('b_art', '艺术教学中心', None, (96, 100, 106), w=560, h=104, fit=.96)
add('activity', '中区学生活动中心', None, (190, 150, 70), w=960, h=124, fit=.96, ol=(50, 40, 30))
add('nq_v', '中国科学技术大学', None, (24, 26, 32), w=92, h=480, vert=True, fit=.96)
add('nq_s', '（北校区）', None, (24, 26, 32), w=300, h=84, fit=.96)
add('zy_j', '创寰宇学府　育天下英才', None, (104, 58, 18), w=1000, h=120, fit=.96)
add('lc', 'USTC', None, (176, 180, 184), w=420, h=130, fit=.96)
NAVY, SKY = (18, 60, 128), (226, 236, 244)
for k, t, bg, fg, w, h, sub in (
        ('led_e', '欢迎来到中国科学技术大学东校区', (8, 6, 7), (255, 44, 34), 1000, 100, ''), ('led_w', '前方通往中校区　慢行　礼让行人', (8, 6, 7), (255, 44, 34), 1000, 100, ''),
        ('h2o', '水上报告厅', None, (26, 28, 34), 560, 200, 'H2O Auditorium'), ('kin', '中科大幼儿园', None, (24, 32, 92), 620, 170, 'USTC KINDERGARTEN'), ('east_shut', '东校区 暂未开放', (236, 150, 20), BLACK, 620, 130, '这一版先到这里'),
        ('p_in', 'P 学生公寓地下停车库  限高 2.4m', NAVY, WHITE, 1024, 90, ''), ('p_out', '← 出口 EXIT', (20, 120, 70), WHITE, 420, 90, ''), ('p_lift', '电梯 · 楼梯 →', NAVY, WHITE, 420, 90, ''),
        ('lift', '电梯', (70, 74, 80), WHITE, 150, 80, ''), ('stair', '安全出口', (14, 140, 80), WHITE, 260, 90, ''), ('hall_up', '乘电梯 1F ⇄ 2F ⇄ 天台', (244, 244, 240), NAVY, 560, 80, ''),
        ('express', '快递服务中心', (240, 120, 20), WHITE, 620, 110, '寄件 · 取件'), ('laundry', '自助洗衣房', (30, 120, 170), WHITE, 480, 100, ''), ('fitness', '学生健身房', (30, 34, 40), YEL, 480, 100, ''), ('lounge', '学习交流区', (60, 96, 80), WHITE, 480, 100, ''),
        ('gate_a1', 'A1 看台', (8, 62, 150), WHITE, 300, 90, ''), ('gate_g1', 'G1 看台', (8, 62, 150), WHITE, 300, 90, ''), ('youth', '青年之家', None, (246, 244, 238), 460, 130, ''), ('yuedong', '悦动空间', None, (246, 244, 238), 460, 130, ''),
        ('pp', '乒乓球活动区', (150, 40, 30), WHITE, 520, 100, ''), ('warden', '值班室', (244, 244, 240), NAVY, 260, 90, ''), ('motto2', '创寰宇学府 育天下英才', None, (92, 70, 50), 900, 100, ''),
        ('canteen2', '桃李苑 二楼餐厅 ↑', RED, WHITE, 620, 100, ''), ('yecan', '夜餐部', RED, WHITE, 300, 100, ''), ('m2a', '风味小炒', (250, 244, 232), (150, 30, 20), 360, 100, ''), ('m2b', '麻辣香锅', (250, 244, 232), (150, 30, 20), 360, 100, ''), ('m2c', '清真窗口', (18, 112, 62), WHITE, 360, 100, ''), ('m2d', '粉面档', (250, 244, 232), (150, 30, 20), 360, 100, ''), ('m2e', '水果饮品', (250, 210, 90), (110, 50, 10), 360, 100, ''),
        ('r_class', '教室', (244, 244, 240), NAVY, 200, 80, ''), ('r_lab', '实验室', (244, 244, 240), NAVY, 220, 80, ''), ('r_office', '办公室', (244, 244, 240), NAVY, 220, 80, ''), ('r_study', '自习室', (244, 244, 240), NAVY, 220, 80, ''), ('r_music', '琴房', (244, 244, 240), NAVY, 200, 80, ''), ('r_art', '画室', (244, 244, 240), NAVY, 200, 80, ''), ('r_make', '创客空间', (244, 244, 240), NAVY, 260, 80, ''), ('r_meet', '研讨室', (244, 244, 240), NAVY, 220, 80, ''), ('r_serv', '学生事务大厅', (244, 244, 240), NAVY, 360, 80, ''),
        ('lab_rule', '进入实验室请穿实验服 戴护目镜', (250, 206, 40), BLACK, 760, 90, ''), ('swim', '浅水区 1.2m · 请勿跳水', NAVY, WHITE, 560, 90, ''), ('gymhall', '更高 更快 更强 更团结', (188, 24, 20), YEL, 900, 100, '')):
    add(k, t, bg, fg, w=w, h=h, sub=sub)
for i in range(6):
    add('gz' + 'ABCDEF'[i], 'ABCDEF'[i], ((20, 90, 170), (20, 130, 80), (200, 120, 20), (150, 40, 40), (90, 60, 140), (40, 120, 130))[i], WHITE, w=100, h=100)
for i, t in enumerate(('红专并进 理实交融', '1958 北京 · 1970 合肥', '勤奋学习 红专并进', '科教报国 追求卓越')):
    add('mural%d' % i, t, NAVY, WHITE, w=420, h=336)
add('screen', '', (14, 40, 70), WHITE, w=480, h=270)
add('ustc_v', '中国科学技术大学', (244, 243, 238), (178, 128, 34), w=112, h=826, vert=True, fit=.94)
add('zxq_v', '中校区', None, (240, 240, 236), w=112, h=330, vert=True, fit=.98)
add('gate', '中国科学技术大学', None, (150, 32, 34), w=900, h=126, fit=.96, ol=(96, 20, 22))
add('gate_w', '中国科学技术大学中区', (146, 100, 62), (36, 24, 16), w=108, h=800, vert=True, fit=.94)
add('gate_e', '中国科学技术大学 东校区', (92, 92, 94), GOLD, w=1024, h=120)
for k, t, s in (('hs', '黄山路', 'HUANGSHAN LU'), ('jz', '金寨路', 'JINZHAI LU'), ('fx', '肥西路', 'FEIXI LU'), ('cy', '槽郢路', 'CAOYING LU'), ('dx', '科学大道', 'KEXUE DADAO')):
    add('road_' + k, t, (18, 78, 150), WHITE, w=400, h=130, sub=s, edge=WHITE)
add('num373', '黄山路373', (74, 34, 40), WHITE, w=360, h=110)
add('dir_close', '前方施工 请绕行', (236, 150, 20), BLACK, w=640, h=130, edge=BLACK)
add('gant1', '黄山路 ↑   合肥西站 ↖', (18, 78, 150), WHITE, w=760, h=150, edge=WHITE)
add('gant2', '金寨路 ↑   市中心 ↗', (18, 78, 150), WHITE, w=760, h=150, edge=WHITE)
add('gant3', '← 左转   ↑ 直行   ↑ 直行   → 右转', (18, 78, 150), WHITE, w=1024, h=120, edge=WHITE)
add('bus1', '稻香村', (20, 100, 70), WHITE, w=420, h=120, sub='公交站')
add('bus2', '合肥学院', (20, 100, 70), WHITE, w=420, h=120, sub='公交站')
add('bus3', '中国科学技术大学西', (20, 100, 70), WHITE, w=520, h=120, sub='公交站')
add('bus4', '中国科学技术大学', (20, 100, 70), WHITE, w=520, h=120, sub='公交站')
add('brt', '中国科学技术大学站', (30, 60, 130), WHITE, w=620, h=120, sub='BRT 快速公交')
add('meet', '集合点', (24, 104, 120), WHITE, w=420, h=130, sub='人到齐再出发')
add('park', '停车场', (18, 78, 150), WHITE, w=420, h=130, sub='P')
add('board', '校园公告栏', (196, 60, 24), WHITE, w=760, h=140)
add('board_info', '中校区随便逛：食堂两层、宿舍、车库、下穿通道都能进', WHITE, (60, 50, 46), w=1100, h=120)
add('pickup', '取餐口', RED, WHITE, w=420, h=120)
add('menu1', '一号窗 家常快炒', (246, 240, 228), RED, w=560, h=120)
add('menu2', '二号窗 面食', (246, 240, 228), RED, w=560, h=120)
add('menu3', '三号窗 夜餐', (246, 240, 228), RED, w=560, h=120)
add('banner1', '光盘行动 从我做起', RED, YEL, w=1024, h=110)
add('banner2', '欢迎新同学', RED, YEL, w=900, h=110)
add('garage', '老吴修车行', (30, 60, 120), YEL, w=640, h=130, sub='补胎 · 喷漆 · 保养')
add('kiosk', '报刊 冷饮 香烟', (180, 24, 20), WHITE, w=560, h=100)
for i in range(1, 7):
    add('dorm%d' % i, '%d 号楼' % i, None, (240, 236, 226), w=420, h=140, fit=.96, ol=(60, 30, 24))
for i, t in enumerate(('皖A·F2612', '皖A·K8806', '皖A·H3917', '皖A·M5520')):
    add('plate%d' % i, t, (20, 70, 180), WHITE, w=440, h=140, edge=WHITE)


def fnt(sz, b=True):
    return ImageFont.truetype(BOLD if b else REG, sz)


def poster(q):
    """站台灯箱广告，画面和文案都是自编的"""
    w, h, k = q['w'], q['h'], 2
    i = int(q['key'][2:])
    W2, H2 = w * k, h * k
    yy, xx = np.mgrid[0:H2, 0:W2]
    f, g = yy / H2, xx / W2
    top, bot = (((24, 34, 74), (232, 120, 84)), ((236, 244, 240), (150, 206, 176)), ((250, 214, 120), (236, 120, 50)))[i]
    a = np.array(top) * (1 - f[..., None]) + np.array(bot) * f[..., None]
    c = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')
    d = ImageDraw.Draw(c)
    r = random.Random(40 + i)
    T = lambda x, y, t, sz, col, b=True, an='lm': d.text((x * W2, y * H2), t, font=fnt(int(sz * H2), b), fill=(*col, 255), anchor=an)
    if i == 0:                      # 夜跑：落日、天际线、跑道
        d.ellipse((W2 * .60, H2 * .30, W2 * .60 + H2 * .42, H2 * .72), fill=(255, 206, 120, 255))
        x = 0
        while x < W2:
            b = r.randint(26, 80)
            y = H2 * r.uniform(.44, .66)
            d.rectangle((x, y, x + b, H2 * .80), fill=(30, 30, 56, 255))
            for wy in range(int(y) + 10, int(H2 * .78), 16):
                for wx in range(x + 8, x + b - 8, 14):
                    if r.random() < .4:
                        d.rectangle((wx, wy, wx + 5, wy + 7), fill=(250, 210, 130, 255))
            x += b + r.randint(0, 6)
        d.polygon([(0, H2), (W2, H2), (W2, H2 * .78), (0, H2 * .78)], fill=(150, 46, 40, 255))
        for n in range(5):
            d.line([(W2 * (.5 + (n - 2) * .5), H2), (W2 * (.5 + (n - 2) * .16), H2 * .78)], fill=(240, 226, 214, 255), width=5)
        T(.05, .15, '城市夜跑季', .15, WHITE)
        T(.05, .29, '每周五晚七点　环校园五公里', .062, (250, 226, 200), False)
    elif i == 1:                    # 绿色出行：公交和树
        for n in range(6):
            x = W2 * (.05 + n * .19)
            s = r.uniform(.16, .24) * H2
            d.rectangle((x - 5, H2 * .62, x + 5, H2 * .80), fill=(96, 74, 50, 255))
            for m in range(7):
                q1, q2 = x + r.uniform(-.5, .5) * s, H2 * .54 + r.uniform(-.5, .5) * s
                d.ellipse((q1 - s * .4, q2 - s * .4, q1 + s * .4, q2 + s * .4), fill=(r.randint(40, 80), r.randint(130, 160), r.randint(70, 96), 255))
        d.rectangle((0, H2 * .80, W2, H2), fill=(78, 86, 92, 255))
        d.rectangle((0, H2 * .89, W2, H2 * .90), fill=(240, 240, 236, 255))
        d.rounded_rectangle((W2 * .40, H2 * .52, W2 * .90, H2 * .84), 22, fill=(196, 34, 28, 255))
        for n in range(5):
            d.rounded_rectangle((W2 * (.425 + n * .092), H2 * .57, W2 * (.505 + n * .092), H2 * .69), 8, fill=(48, 66, 80, 255))
        d.rectangle((W2 * .40, H2 * .74, W2 * .90, H2 * .765), fill=(246, 246, 240, 255))
        for n in (.50, .80):
            d.ellipse((W2 * n - 30, H2 * .84 - 30, W2 * n + 30, H2 * .84 + 30), fill=(26, 26, 28, 255))
            d.ellipse((W2 * n - 14, H2 * .84 - 14, W2 * n + 14, H2 * .84 + 14), fill=(190, 194, 198, 255))
        T(.05, .14, '少开一天车', .145, (16, 92, 60))
        T(.05, .29, '多看一路树　城市公交', .070, (30, 110, 76), False)
    else:                           # 冰红茶
        for n in range(40):
            x, y, s = r.uniform(0, W2), r.uniform(0, H2), r.uniform(6, 26)
            d.ellipse((x - s, y - s, x + s, y + s), fill=(255, 226, 150, 255))
        x, y = W2 * .76, H2 * .12
        d.rounded_rectangle((x - 34, y - 26, x + 34, y + 20), 8, fill=(180, 30, 24, 255))
        d.polygon([(x - 30, y + 20), (x + 30, y + 20), (x + 82, y + 130), (x + 82, H2 * .92), (x - 82, H2 * .92), (x - 82, y + 130)], fill=(150, 62, 20, 255))
        d.rectangle((x - 82, H2 * .46, x + 82, H2 * .76), fill=(250, 240, 214, 255))
        d.text((x, H2 * .61), '冰茶', font=fnt(int(H2 * .078)), fill=(180, 30, 24, 255), anchor='mm')
        d.rectangle((x - 66, y + 140, x - 52, H2 * .90), fill=(226, 150, 90, 255))
        T(.05, .26, '热？', .24, (150, 26, 20))
        T(.05, .50, '来一口冰的', .13, (150, 26, 20))
        T(.05, .66, '学校门口就有卖', .070, (110, 40, 20), False)
    d.rectangle((0, 0, W2 - 1, H2 - 1), outline=(70, 74, 80, 255), width=10)
    return c.resize((w, h), Image.LANCZOS)


for i in range(3):
    add('ad%d' % i, '', WHITE, BLACK, w=560, h=438)


def mural(q):
    """通道墙上的宣传画：蓝底、原子轨道、光路、校园剪影"""
    import math
    w, h = q['w'], q['h']
    k = int(q['key'][5:])
    r = random.Random(k)
    a = np.zeros((h, w, 4), np.uint8)
    c0, c1 = np.array(((10, 44, 96), (16, 84, 120), (70, 24, 40), (20, 70, 84))[k]), np.array(((44, 130, 190), (90, 170, 170), (190, 90, 60), (110, 170, 120))[k])
    t = np.linspace(0, 1, w)[None, :, None] * .7 + np.linspace(0, 1, h)[:, None, None] * .3
    a[..., :3] = c0 + (c1 - c0) * t
    a[..., 3] = 255
    im = Image.fromarray(a, 'RGBA')
    d = ImageDraw.Draw(im)
    for i in range(5):
        x, y, s = r.uniform(.55, .95) * w, r.uniform(.1, .8) * h, r.uniform(30, 90)
        for g in range(3):
            pts = [(x + s * math.cos(v / 20 * math.pi) * math.cos(g * 1.05) - s * .35 * math.sin(v / 20 * math.pi) * math.sin(g * 1.05), y + s * math.cos(v / 20 * math.pi) * math.sin(g * 1.05) + s * .35 * math.sin(v / 20 * math.pi) * math.cos(g * 1.05)) for v in range(41)]
            d.line(pts, fill=(255, 255, 255, 255) if i == 0 else tuple(int(v) for v in c0 * .4 + c1 * .6) + (255,), width=2)
        d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(250, 210, 90, 255))
    d.rectangle((0, 0, w, h * .16), fill=(250, 250, 250, 255))
    d.text((w * .05, h * .08), '中国科学技术大学', font=fnt(26), fill=tuple(int(v) for v in c0) + (255,), anchor='lm')
    q_ = q['text'].split(' ')
    for i, t_ in enumerate(q_):
        d.text((w * .07, h * (.40 + i * .22)), t_, font=fnt(46 if len(t_) < 8 else 34), fill=(255, 255, 255, 255), anchor='lm')
    x = 0
    while x < w:
        b, g = r.randrange(14, 40), r.randrange(10, 40)
        d.rectangle((x, h - g, x + b, h), fill=tuple(int(v * .7) for v in c0) + (255,))
        x += b + r.randrange(2, 8)
    return im


def screen(q):
    im = Image.new('RGBA', (q['w'], q['h']), (12, 36, 62, 255))
    d = ImageDraw.Draw(im)
    d.text((30, 24), '第 7 讲  波的干涉', font=fnt(34), fill=(240, 240, 240, 255))
    for k in range(3):
        d.line([(30 + x, 150 + k * 34 + 16 * np.sin(x * .05 + k * 1.3)) for x in range(0, 420, 4)], fill=((120, 200, 250, 255), (250, 200, 90, 255), (150, 240, 160, 255))[k], width=3)
    d.text((30, 80), 'I = I1 + I2 + 2 (I1 I2)^0.5 cos φ', font=fnt(20, False), fill=(200, 214, 226, 255))
    return im


def draw(q):
    if q['key'][:5] == 'mural':
        return mural(q)
    if q['key'] == 'screen':
        return screen(q)
    if q['key'][:2] == 'ad' and q['key'][2:].isdigit():
        return poster(q)
    w, h = q['w'], q['h']
    c = Image.new('RGBA', (w, h), (*(q['bg'] or q['ol'] or q['fg']), 255 if q['bg'] else 0))
    if q['bg']:
        g = np.asarray(c).astype(np.float32).copy()
        g[..., :3] *= np.linspace(1.07, .88, h)[:, None, None]
        g[..., :3] += np.random.default_rng(len(q['text'])).normal(0, 2.5, (h, w, 1))
        c = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8), 'RGBA')
    d = ImageDraw.Draw(c)
    if q['edge']:
        d.rounded_rectangle((5, 5, w - 6, h - 6), 10, outline=(*q['edge'], 255), width=5)
    if q['vert']:
        n = len(q['text'])
        sz = int(min(w * .92, h / n * .94))
        for i, ch in enumerate(q['text']):
            y = h * (i + .5) / n
            if q['ol']:
                d.text((w / 2 + 3, y + 3), ch, font=fnt(sz), fill=(*q['ol'], 255), anchor='mm')
            d.text((w / 2, y), ch, font=fnt(sz), fill=(*q['fg'], 255), anchor='mm')
        return c
    sz = int(h * (.66 if q['sub'] else (.80 if q['bg'] else .95)))
    while d.textbbox((0, 0), q['text'], font=fnt(sz))[2] > w * q['fit'] - (0 if q['bg'] is None else 16):
        sz -= 2
    y = h * (.40 if q['sub'] else .48)
    if q['ol']:
        for k in (2, 4):
            d.text((w / 2 + k, y + k), q['text'], font=fnt(sz), fill=(*q['ol'], 255), anchor='mm')
    d.text((w / 2, y), q['text'], font=fnt(sz), fill=(*q['fg'], 255), anchor='mm')
    if q['sub']:
        d.text((w / 2, h * .84), q['sub'], font=fnt(int(h * .20), False), fill=(*q['fg'], 240), anchor='mm')
    return c


# 现状写的是什么还没核实的字：只留一排看不清的旧字迹，等有近期照片再补（0.19.0）
BLURRY = ('zy_j',)


def main():
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    x = y = rowh = 0
    uv = {}
    PAD = 6
    vx, vs = W, []                              # 竖招牌排在右边；它们底下的空地横招牌接着用
    lim = lambda y: min([W] + [v[0] for v in vs if v[1] > y])
    for q in sorted(S, key=lambda q: (not q['vert'], -q['h'])):
        w, h = q['w'], q['h']
        if q['vert']:
            vx -= w + PAD
            sx, sy, x, y = x, y, vx, 0
            vs.append((vx, h + PAD))
        elif x + w + PAD > lim(y):
            x, y, rowh = 0, y + rowh + PAD, 0
            assert w + PAD <= lim(y), q['key']
        assert y + h <= H, q['key']
        c = draw(q)
        if q['key'] in BLURRY:
            c = c.convert('RGBa').resize((w // 13, h // 11), Image.BOX).resize((w, h), Image.BICUBIC).convert('RGBA')
        # 边缘外扩两像素，防止缩小时串色
        im.paste(c.resize((w + 4, h + 4)), (x, y))
        im.paste(c, (x + 2, y + 2))
        uv[q['key']] = [(x + 2.5) / W, (y + 2.5) / H, (x + 1.5 + w) / W, (y + 1.5 + h) / H, w / h, 1 if q['bg'] else 0]
        if q['vert']:
            x, y = sx, sy
            continue
        x += w + PAD
        rowh = max(rowh, h)
    a = np.asarray(im).copy()
    # 透明处填上邻近颜色，免得边缘发黑
    m = a[..., 3] == 0
    bl = np.asarray(Image.fromarray(a).convert('RGBa').filter(ImageFilter.GaussianBlur(6)).convert('RGBA'))
    a[m, :3] = bl[m, :3]
    Image.fromarray(a).save(ROOT + '/game/assets/tex/signs.png')
    json.dump(uv, open(HERE + '/signs.json', 'w', encoding='utf8'))
    with open(ROOT + '/game/src/world/sign_atlas.gd', 'w', encoding='utf8', newline='\n') as f:
        f.write('class_name SignAtlas\n## 由 tools/map/signs.py 生成，不要手改\n\nconst UV := {\n')
        for k, v in uv.items():
            f.write('\t"%s": Rect2(%.6f, %.6f, %.6f, %.6f),\n' % (k, v[0], v[1], v[2] - v[0], v[3] - v[1]))
        f.write('}\n')
    print(len(uv), '块招牌，用到高度', y + rowh)


if __name__ == '__main__':
    main()
