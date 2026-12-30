class_name RaceCars
## 竞速版的赛车和摩托车：外形尺寸、性能、说明。名字都是编的，和真实车企无关。
## 单位：米、秒、公斤。top 是平路极速，a0 起步加速度，pw 功率质量比（瓦/公斤），lat 抓地上限（米/秒²）。
## 漂移：dgrip 甩起来后侧向力是抓地的几倍，spin 拉手刹时车头每秒多转多少弧度，keep 松开手刹踩油门还能横多大角度，scrub 横着走的阻力。

const ORDER := ["swift", "gale", "cloud", "lynx", "hawk", "hare"]
const LIST := {
	"swift": {"name": "轻锋", "type": "均衡轿跑", "desc": "四样都不突出，也没有短处。第一次玩选它。", "bike": false,
		"w": 1.86, "len": 4.46, "base": 2.62, "r": 0.335, "belt": 0.86, "roof": 1.27, "wheel": "sport_34", "plate": [0.36, 0.62], "seat": [-0.36, -0.13, 0.10],
		"mass": 1300.0, "top": 60.0, "a0": 8.8, "pw": 255.0, "lat": 12.6, "down": 0.16, "brake": 12.6, "resp": 8.5, "grass": 0.62, "gdrag": 1.0,
		"dgrip": 2.10, "spin": 1.30, "keep": 0.00, "scrub": 3.4, "nosg": 1.0, "nos": 5.2, "tough": 99.0},
	"gale": {"name": "长风", "type": "高速超跑", "desc": "直道最快，起步和弯里吃亏。适合金寨路和宿松路。", "bike": false,
		"w": 1.96, "len": 4.58, "base": 2.70, "r": 0.345, "belt": 0.80, "roof": 1.16, "wheel": "sport_35", "plate": [0.34, 0.60], "seat": [-0.38, -0.20, 0.05],
		"mass": 1380.0, "top": 66.5, "a0": 8.1, "pw": 292.0, "lat": 12.0, "down": 0.24, "brake": 12.2, "resp": 7.0, "grass": 0.52, "gdrag": 1.3,
		"dgrip": 1.95, "spin": 1.15, "keep": 0.00, "scrub": 4.2, "nosg": 0.85, "nos": 5.4, "tough": 99.0},
	"cloud": {"name": "飘云", "type": "漂移跑车", "desc": "拉手刹能长时间横着走，氮气攒得最快。直道一般。", "bike": false,
		"w": 1.84, "len": 4.40, "base": 2.56, "r": 0.330, "belt": 0.88, "roof": 1.30, "wheel": "sport_34", "plate": [0.36, 0.64], "seat": [-0.36, -0.12, 0.08],
		"mass": 1240.0, "top": 57.5, "a0": 9.1, "pw": 250.0, "lat": 12.1, "down": 0.10, "brake": 12.0, "resp": 10.0, "grass": 0.60, "gdrag": 1.0,
		"dgrip": 2.20, "spin": 1.70, "keep": 0.42, "scrub": 1.9, "nosg": 1.7, "nos": 5.2, "tough": 99.0},
	"lynx": {"name": "山猫", "type": "拉力小钢炮", "desc": "草地、路缘都敢走，适合抄近路。极速最低。", "bike": false,
		"w": 1.80, "len": 4.08, "base": 2.54, "r": 0.335, "belt": 0.96, "roof": 1.46, "wheel": "sport_34", "plate": [0.42, 0.70], "seat": [-0.36, -0.02, 0.05],
		"mass": 1210.0, "top": 54.0, "a0": 9.6, "pw": 246.0, "lat": 12.4, "down": 0.10, "brake": 12.4, "resp": 9.5, "grass": 0.86, "gdrag": 0.35,
		"dgrip": 2.15, "spin": 1.45, "keep": 0.12, "scrub": 2.8, "nosg": 1.15, "nos": 5.0, "tough": 99.0},
	"hawk": {"name": "夜隼", "type": "街道摩托", "desc": "起步和极速都最快，能钻窄路。刹车距离长，撞重了会摔。", "bike": true,
		"w": 0.74, "len": 2.06, "base": 1.42, "r": 0.315, "belt": 0.82, "roof": 1.48, "wheel": "", "plate": [0.6, 0.6], "seat": [0.0, 0.0, 0.0],
		"mass": 265.0, "top": 68.0, "a0": 10.6, "pw": 335.0, "lat": 11.1, "down": 0.0, "brake": 10.6, "resp": 5.4, "grass": 0.48, "gdrag": 1.2,
		"dgrip": 1.85, "spin": 0.95, "keep": 0.00, "scrub": 3.6, "nosg": 0.9, "nos": 5.0, "tough": 8.5},
	"hare": {"name": "野兔", "type": "越野摩托", "desc": "草地和路缘几乎不减速，不容易摔。极速低一些。", "bike": true,
		"w": 0.78, "len": 2.12, "base": 1.46, "r": 0.335, "belt": 0.92, "roof": 1.62, "wheel": "", "plate": [0.7, 0.7], "seat": [0.0, 0.0, 0.0],
		"mass": 235.0, "top": 54.5, "a0": 10.2, "pw": 270.0, "lat": 11.3, "down": 0.0, "brake": 10.8, "resp": 6.6, "grass": 0.90, "gdrag": 0.25,
		"dgrip": 1.95, "spin": 1.10, "keep": 0.00, "scrub": 2.4, "nosg": 1.2, "nos": 4.8, "tough": 11.5},
}
## 车漆。最后两个留给看不清的时候区分电脑
const PAINTS := [Color(0.62, 0.05, 0.04), Color(0.82, 0.83, 0.84), Color(0.04, 0.19, 0.48), Color(0.90, 0.52, 0.04), Color(0.05, 0.055, 0.065), Color(0.05, 0.34, 0.24), Color(0.36, 0.10, 0.44), Color(0.10, 0.46, 0.58)]
const PAINT_NAMES := ["赤红", "银白", "深蓝", "橙黄", "墨黑", "松绿", "紫", "湖蓝"]
const GEARS := [0.0, 0.20, 0.34, 0.49, 0.65, 0.82, 9.0]        ## 升档点，占极速的比例

static var _cd := {}

## 空气阻力系数：由功率和极速反推，保证平路正好跑到 top
static func cd(k: String) -> float:
	if not _cd.has(k):
		var q: Dictionary = LIST[k]
		_cd[k] = (float(q.pw) / float(q.top) - 0.25) / pow(float(q.top), 2)
	return _cd[k]

## 给选车页用的四项评分，0..1
static func rating(k: String) -> Array:
	var q: Dictionary = LIST[k]
	return [remap(float(q.top), 50.0, 69.0, 0.35, 1.0), remap(minf(float(q.a0), 10.6) + float(q.pw) * 0.006, 9.6, 12.7, 0.40, 1.0), remap(float(q.resp) + (float(q.dgrip) - 0.90) * 2.9, 7.6, 14.0, 0.40, 1.0), remap(float(q.lat) * (0.75 + 0.25 * float(q.grass)), 9.6, 12.3, 0.45, 1.0)]
