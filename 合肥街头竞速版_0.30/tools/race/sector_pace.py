"""Regenerate main-line pace zones and their notes from the track survey."""
import csv
import json
import re
from collections import Counter
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "game/data"
REPORT = ROOT / "reports/车手r8"

# Solo speed, four-car speed, prohibit initiating passes.
# The beginning of each sector is inclusive. The next landmark ends it.
PROFILES = {
    "高速": (1.075, 1.08, 0),
    "直路": (1.055, 1.062, 0),
    "缓弧": (1.044, 1.04, 0),
    "出弯": (1.032, 1.026, 0),
    "收线": (1.016, 1.01, 0),
    "急弯": (1, 1, 0),
    "窄口": (1, 0.978, 1),
    "汇流": (1, 0.962, 1),
    "回正": (1, 1, 1),
    "稳弯": (1, 0.945, 1),
    "减速": (0.988, 0.936, 1),
}

# Each entry marks a change of driving conditions on the measured main line.
# Keep the same policy across the timing line for loops.
PLANS = {
    "landmark": (
        0.52, 0.96, 0.93, "下穿入口先收线，出口到 136 放开。中门两段近路共用的并线区和 1120 急右弯留出回正空间。",
        "0窄口 39直路 90汇流 115缓弧 175急弯 204出弯 259窄口 288直路 335缓弧 371急弯 397出弯 "
        "438收线 472直路 530稳弯 568窄口 593急弯 653缓弧 681急弯 763直路 783急弯 826出弯 850稳弯 "
        "888缓弧 914收线 941直路 1102窄口 1137直路 1223收线 1256缓弧 1287急弯 1333窄口",
    ),
    "outer": (
        0.81, 1.15, 0.8, "宿松路、太湖路提前加速。690 附近收线进校，789 到 827 的连续变向保持队列，金寨路人行道出口提前并线。",
        "0高速 244缓弧 279高速 587缓弧 627高速 667汇流 705直路 737急弯 775窄口 842出弯 "
        "936急弯 968出弯 979回正 1031直路 1048回正 1094直路 1159汇流 1198缓弧 1272直路 "
        "1318收线 1345急弯 1377高速",
    ),
    "ring": (
        0.44, 0.91, 1.12, "99 左接 116 右，提前退出并排。本科生院草地两处出口接近，266 和 325 内侧窄，直路提速放在前半圈。",
        "0窄口 29缓弧 85急弯 129缓弧 177收线 201急弯 235出弯 250窄口 282直路 308窄口",
    ),
    "lakes": (
        0.59, 1.02, 0.91, "起点两次反向弯先排队，老北门草地出口接 118 弯。利用两湖之间的长缓弧，235 前提早收线。",
        "0急弯 46缓弧 97窄口 135直路 171收线 194缓弧 217窄口 249出弯 270急弯 298直路 319急弯",
    ),
    "north": (
        0.48, 0.93, 1.09, "前段宽路提速，家属区支路出口接 103、120 反向弯。196 的窄弯与石榴园绕行入口分开处理。",
        "0窄口 13直路 42缓弧 87急弯 135收线 165窄口 208急弯 232出弯 247缓弧 273收线 299稳弯 334出弯 363窄口",
    ),
    "jinzhai": (
        0.86, 1.2, 0.76, "黄山路辅路跨起点，119 后继续加速到首个制动区。立基大厦广场出口先排队，最后两道缓弯逐渐放开。",
        "0高速 103收线 130高速 183急弯 219高速 362收线 384急弯 422直路 478收线 497汇流 524缓弧 611直路 670急弯 707高速",
    ),
    "alley": (
        0.36, 0.86, 1.24, "楼后小路和家属区小路夹着 97、134、152 三个急弯，整段保持队列，过 235 后再借起点直路加速。",
        "0直路 40急弯 68出弯 81汇流 163收线 179出弯 196窄口 228急弯 248直路",
    ),
    "wring": (
        0.55, 1.01, 0.92, "湖边两个左弯轻提速，励学路切角与图书馆前广场出口收线，利用中段长直路，三教连续弯等到 367 后回正。",
        "0缓弧 72收线 99直路 127急弯 156出弯 177收线 211急弯 224回正 270直路 294收线 305窄口 350急弯 379缓弧",
    ),
    "wsouth": (
        0.51, 0.97, 0.88, "环南路广场入口处连续反向，91 的内缘很窄。林间近路出口接长弧，292 出弯后在同三路提速。",
        "0直路 18急弯 58出弯 74窄口 110急弯 138缓弧 178窄口 208收线 219汇流 243收线 267缓弧 306直路",
    ),
    "wtour": (
        0.45, 0.89, 1.15, "科技实验楼前的反向弯禁止并排，济慈路宽弧留出加速段。田径场附近 527 到 536 急变向，直到 691 都以跟车为主。",
        "0收线 23急弯 42汇流 71缓弧 117急弯 146出弯 185缓弧 238收线 259回正 298窄口 "
        "330回正 388窄口 425出弯 447收线 504窄口 552缓弧 577急弯 616出弯 624窄口 701缓弧 "
        "743急弯 768出弯 779窄口 834直路 857收线 884直路 904急弯 949直路 981急弯 1022出弯",
    ),
    "cross": (
        0.72, 1.09, 0.84, "西门过街后稳住车列。315 到 356 多次反向，黄山路分流前收线，过北半边近路出口后再提速。",
        "0直路 19收线 94直路 119急弯 149缓弧 229直路 292收线 321窄口 370出弯 393汇流 425直路 "
        "450急弯 493缓弧 539汇流 581高速 610收线 638缓弧 678高速 770收线 813急弯 866出弯 895缓弧 930直路",
    ),
    "grand": (
        0.47, 0.94, 0.98, "东区 566 至 594 及 653 至 664 两组急弯提前排队。下穿中段放开，西区 1925 反向弯沿用田径场窄口策略。",
        "0高速 62急弯 114直路 157缓弧 190窄口 221直路 258收线 298直路 361窄口 394收线 418急弯 "
        "445出弯 476急弯 538汇流 607出弯 633减速 681收线 718急弯 821稳弯 861直路 888急弯 916出弯 "
        "953窄口 1064直路 1190窄口 1227缓弧 1279急弯 1325缓弧 1359收线 1401直路 1484窄口 "
        "1519缓弧 1578汇流 1615缓弧 1634收线 1658回正 1694减速 1730出弯 1752稳弯 1787窄口 1822出弯 1846收线 "
        "1902窄口 1951收线 1972减速 2015出弯 2023窄口 2100缓弧 2141急弯 2166出弯 2177窄口 "
        "2232直路 2255收线 2282直路 2302急弯 2347直路 2379急弯 2420出弯",
    ),
    "sprint": (
        0.62, 1.06, 0.85, "西区 211 左弯前先收线，研究生公寓后路出口后利用下穿直道，石榴园前连续左右弯停止抢位，957 之后冲线。",
        "0直路 65急弯 94直路 180汇流 225直路 245急弯 279出弯 312收线 375缓弧 402急弯 436收线 "
        "458直路 591缓弧 617高速 705缓弧 752急弯 814收线 875急弯 914直路 943缓弧 970高速",
    ),
    "wouter": (
        0.83, 1.18, 0.78, "144 急右弯位于辅路分岔范围内，单独保留原弯速。其余三角按弯心宽度给油，太湖路慢车道并回主路前收线。",
        "0高速 119收线 131窄口 160直路 187收线 216汇流 250直路 367缓弧 409高速 439收线 468高速 "
        "590缓弧 630高速 824缓弧 863高速",
    ),
    "dash": (
        0.9, 1.22, 0.7, "全线曲率近零，按车道宽度和汇流点划段。西段靠左侧空位，两个并回主路的出口暂停抢位，最后一个检查点后直冲。",
        "0直路 83收线 117高速 244直路 281高速 397收线 431高速 555直路 604高速",
    ),
}

# Short, blind corners are safer with an earlier merge. Wide routes use a later merge.
EARLY = {"cross", "sprint", "alley"}
EARLY_GAINS = {"高速": 1.055, "直路": 1.04, "缓弧": 1.028, "出弯": 1.018,
               "收线": 1.0, "急弯": 0.99, "窄口": 0.978, "汇流": 0.962}
# On these routes only protect the measured blind entries. Leave the rest of the passing lane open.
LOCAL = {"wring": [(305, 349, 0.995)], "north": [(299, 333, 0.915)],
         "wouter": [(216, 249, 0.98), (824, 862, 1.015)],
         "landmark": [(850, 887, 0.987)], "ring": [(282, 307, 1.02)]}

def generate(track):
    tow, passing, nos, note, plan = PLANS[track["id"]]
    count = len(track["p"])
    starts = [(int(token[:-2]), token[-2:]) for token in plan.split()]
    assert starts[0][0] == 0
    zones = []
    for (start, kind), (stop, _) in zip(starts, starts[1:] + [(count, "")]):
        assert 0 <= start < stop <= count
        solo, traffic, block = PROFILES[kind]
        # Bias toward the side with more driving room on open sectors.
        widths = track["w"][start:stop]
        skew = median(right - left for _, _, left, right in widths)
        offset = 0 if block or kind in ('急弯', '收线') else round(max(-0.25, min(0.25, skew * 0.045)), 2)
        key = track["id"]
        if key in EARLY:
            traffic = EARLY_GAINS[kind]
            block = int(kind in {"窄口", "急弯", "汇流", "收线"})
            offset = 0 if block else round(max(-0.42, min(0.42, skew * 0.09)), 2)
        if key in LOCAL:
            traffic, offset, block = 1.0, 0.0, 0
            tow, passing, nos = 0.58, 1.0, 1.0
            for a, b, v in LOCAL[key]:
                if a <= start <= b:
                    traffic = v
                    block = int(v < 0.97)
            if key == "wring" and start < 294:
                solo = 1.0
        zones.append([start, stop - 1, solo, traffic, offset, block])
    return {"local": track["id"] in LOCAL, "zones": zones, "tow": tow, "pass": passing, "nos": nos}


def main():
    tracks = json.loads((DATA / "tracks.json").read_text(encoding="utf8"))
    tracks = [track for track in tracks if track["id"] != "tour"]
    assert {track["id"] for track in tracks} == set(PLANS)
    config = {track["id"]: generate(track) for track in tracks}
    (DATA / "sector_pace.json").write_text(json.dumps(config, separators=(",", ":")) + "\n", encoding="utf8")
    baseline_file = REPORT / '基线/汇总.csv'
    solo_file = ROOT / 'reports/车手r6/逐车成绩.csv'
    if not (baseline_file.exists() and solo_file.exists()):
        return
    with baseline_file.open(encoding="utf-8-sig") as stream:
        baseline = {row["赛道"]: row for row in csv.DictReader(stream)}
    with solo_file.open(encoding="utf-8-sig") as stream:
        solo = {row["赛道"]: row["用时（秒）"] for row in csv.DictReader(stream)
                if row["车辆数"] == "1" and row["难度"] == "Ultra" and row["车型"] == "轻锋"}
    lines = [
        "# 15 条主线的分段调校", "",
        "运行 `python tools/race/sector_pace.py` 重新生成。下标从零起，间隔约 3 米，首尾都计入。闭环跨起点拆段。"
        "偏移单位为米，正向靠右。通常取区间左右可行驶宽度差中位数的 4.5%，上限 0.25 米。中西两校区往返、西头到东头和家属区穿巷用 9%，上限 0.42 米。禁止主动抢位时取消偏移建议，给避让保留空间。",
        "",
        "r6 为轻锋 Ultra 单车秒数，四车基线为 r6 四车混跑平均秒数。两列均为调校前实测，各自用于同条件复测。"
        "碰撞次数按基线日志计数，同一处可重复记录。", "",
        "|赛道|r6 单车|旧版四车|碰撞|尾流|超车距离|氮气空间|分段依据|",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for track in tracks:
        key, name = track["id"], track["name"]
        tow, passing, nos, note, _ = PLANS[key]
        tow, passing, nos = (config[key][k] for k in ("tow","pass","nos"))
        row = baseline[key]
        lines.append(f"|{name}|{solo[name]}|{row['平均秒']}|{row['撞']}|{tow}|{passing}|{nos}|{note}|")
    lines.extend(["", "## 第一轮复测后的修正", "",
                  "净空 A 中西校区地标巡游在 306、378 附近碰撞，西校区内环在 254 附近碰撞。恢复这两处直路的原始目标速度。"
                  "三校区全景在 665、1699 和 2001 一带反复碰撞，收紧三段入口。", "",
                  "车阵 A 的校内外大环线在 1066 至 1072 有四车同时碰撞，金寨路近路前后恢复原速度和推荐线。"
                  "校园地标巡游在 553 和 882 附近、东区北片在 320 附近提前减速。宽路提高车阵目标速度，收线和普通急弯允许择机超车。"])
    lines.extend(["", "## 调校区间及基础系数", "", "每个下标标记该段起点，持续到下一段之前。部分路段根据试跑结果单独调整，下方逐段表列出实际值。", ""])
    for kind, (solo_speed, traffic, block) in PROFILES.items():
        policy = "禁止抢位" if block else "允许抢位"
        lines.append(f"- {kind}　单车 ×{solo_speed}，四车 ×{traffic}，{policy}")
    for track in tracks:
        key = track["id"]
        cps = "、".join(str(c["i"]) for c in track["cps"])
        alts = "、".join(f"{a['name']} {a['i0']}→{a['i1']}" for a in track["alts"])
        hits = Counter()
        for log in (REPORT / "基线").glob(f"*_{key}_*.log"):
            hits.update(map(int, re.findall(r"\[ai\] HIT \d+ (\d+)", log.read_text(encoding="utf8"))))
        points = "、".join(f"{i}×{hits[i]}" for i in sorted(hits)) or "无"
        lines.extend(["", f"### {track['name']}（{key}）", "", PLANS[key][-1], "",
                      f"检查点 {cps}。近路 {alts}。", "", f"基线碰撞点及次数 {points}。"])
        lines.extend(["", "|采样点范围|单车倍率|车阵倍率|偏移（米）|允许发起超车|", "|---|---:|---:|---:|---|"])
        for a, b, solo_v, traffic_v, offset, block in config[key]["zones"]:
            lines.append(f"|{a}–{b}|{solo_v}|{traffic_v}|{offset}|{'否' if block else '是'}|")
    (REPORT / "分段说明.md").write_text("\n".join(lines) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
