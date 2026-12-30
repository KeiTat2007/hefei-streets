# -*- coding: utf-8 -*-
"""合成全部音效，不使用任何外部录音。用法: python -X utf8 tools/make_audio.py"""
import os, wave
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "game", "assets", "audio")
SR = 32000
rng = np.random.default_rng(42)


def save(name, x, peak=0.85):
    x = np.asarray(x, np.float64)
    x = x / (np.abs(x).max() + 1e-9) * peak
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def t(sec):
    return np.arange(int(SR * sec)) / SR


def band(n, lo, hi, loop=True):
    """频域滤波的噪声；整段本身就是周期的，可以无缝循环"""
    f = np.fft.rfftfreq(n, 1 / SR)
    s = np.exp(1j * rng.random(len(f)) * 2 * np.pi)
    g = 1 / (1 + (lo / np.maximum(f, 1)) ** 6) / (1 + (f / hi) ** 6)
    return np.fft.irfft(s * g, n) * np.sqrt(n)


def env(n, a, d):
    x = np.arange(n) / SR
    return np.minimum(1, x / max(a, 1e-4)) * np.exp(-np.maximum(0, x - a) / d)


def main():
    os.makedirs(OUT, exist_ok=True)
    # 发动机：循环内整数个周期
    n = SR * 2
    x = t(2)
    base = 40
    s = np.zeros(n)
    for k, a in enumerate([1, .8, .55, .62, .3, .34, .2, .16, .1, .08, .06, .05], 1):
        s += a * np.sin(2 * np.pi * base * k * x + rng.random() * 6.28)
    s *= 1 + 0.16 * np.sin(2 * np.pi * 20 * x) + 0.08 * np.sin(2 * np.pi * 10 * x)
    s = np.tanh(s * 0.7) + band(n, 120, 900) * 0.10
    save("engine", s, 0.7)
    save("tire_roll", band(SR * 3, 90, 700) * (1 + 0.15 * np.sin(2 * np.pi * x[:1] )), 0.5)
    # 轮胎打滑
    n = int(SR * 1.5)
    x = t(1.5)
    w = band(n, 2, 14)
    w /= np.abs(w).max()
    sq = sum(a * np.sin(2 * np.pi * f * x + 5 * w) for f, a in ((820, 1), (1240, .6), (1660, .35)))
    save("skid", sq * (0.7 + 0.3 * w) + band(n, 500, 3500) * 0.8, 0.6)
    # 喇叭
    n = int(SR * 1.0)
    x = t(1.0)
    h = sum(np.sign(np.sin(2 * np.pi * f * x)) * 0.5 + np.sin(2 * np.pi * f * 2 * x) * .4 for f in (420, 525))
    h = np.convolve(h, np.ones(6) / 6, "same")
    save("horn", h, 0.6)
    # 车门
    x = t(0.4)
    n = len(x)
    save("door", band(n, 60, 380) * env(n, .003, .05) + np.sin(2 * np.pi * 78 * x) * env(n, .002, .06) * 1.6 + band(n, 1500, 5000) * env(n, .001, .012) * .6)
    # 撞击
    x = t(0.9)
    n = len(x)
    c = band(n, 40, 500) * env(n, .001, .10) * 1.4 + band(n, 1200, 7000) * env(n, .002, .09) * .6
    for f in (310, 547, 893, 1420):
        c += np.sin(2 * np.pi * f * x) * env(n, .001, .16) * .16
    save("crash", c, 0.9)
    x = t(0.35)
    n = len(x)
    save("bump", band(n, 40, 260) * env(n, .001, .05) + np.sin(2 * np.pi * 62 * x) * env(n, .001, .07))
    # 脚步：一次落脚分两下，脚跟先到（低而闷），前掌跟上（轻而沙），各种地面只是两下的配比和余韵不同
    #        脚跟低频  前掌带宽        前掌量 衰减  间隔   余韵(频率,量,时长)   峰值
    STEP = dict(hard=(95, 700, 4200, .85, .018, .050, (0, 0, 0), .42), brick=(110, 600, 3600, .78, .016, .048, (420, .05, .02), .40), tile=(130, 900, 5200, .80, .013, .042, (780, .10, .030), .40),
                rubber=(80, 250, 1500, .62, .022, .046, (0, 0, 0), .34), wood=(92, 300, 2400, .60, .016, .044, (185, .34, .050), .44), grass=(65, 1500, 6500, .60, .034, .055, (0, 0, 0), .32), water=(70, 350, 2600, .9, .070, .060, (0, 0, 0), .40))
    for k, (f0, lo, hi, g, dc, gap, (fr, gr, dr), pk) in STEP.items():
        for i in range(4):
            r = rng.uniform(.93, 1.07)
            n = int(SR * (.24 if k != "water" else .42))
            q = np.arange(n) / SR
            nz = lambda a, b, at, dec, ri=.002: np.where(q >= at, band(n, a, b) * np.minimum(1, np.maximum(0, q - at) / ri) * np.exp(-np.maximum(0, q - at) / dec), 0)
            unit = lambda y: y / (np.abs(y).max() + 1e-9)
            y = unit(np.sin(2 * np.pi * f0 * r * q * (1 - .8 * q)) * np.exp(-q / .020) * np.minimum(1, q / .0015)) * (.42 if k not in ("grass", "water") else .30)
            y = y + unit(nz(140, 650 * r, 0, .013)) * .50 + unit(nz(lo * r, hi * r, gap * r, dc)) * g + unit(nz(lo, hi, 0, dc * .5)) * g * .55
            if fr:
                y = y + np.sin(2 * np.pi * fr * r * q) * np.exp(-q / dr) * gr
            if k == "grass":                                       # 草叶：很多细碎的小擦响
                y = y + unit(band(n, 2200, 8000) * np.clip(band(n, 30, 160), 0, None)) * np.exp(-((q - .05) / .045) ** 2) * .35
            if k == "water":
                for _ in range(5):                                 # 水泡
                    a0, f1 = rng.uniform(.03, .24), rng.uniform(420, 1100)
                    u = np.maximum(0, q - a0)
                    y = y + np.where(q >= a0, np.sin(2 * np.pi * (f1 * u + f1 * 3 * u * u)) * np.exp(-u / .022), 0) * .22
            save(f"step_{k}{i}", y * np.minimum(1, (q[-1] - q) / .02), pk)
    # 篮球、贩卖机、洗衣机、电梯、拆包裹、室内底噪
    q = t(.35)
    n = len(q)
    save("bounce", np.sin(2 * np.pi * (105 - 60 * q) * q) * env(n, .001, .045) * 1.2 + np.sin(2 * np.pi * 212 * q) * env(n, .001, .03) * .4 + band(n, 300, 2400) * env(n, .001, .008) * .35, .6)
    save("net", band(n, 1800, 7000) * np.exp(-((q - .07) / .045) ** 2), .32)
    save("rim", sum(np.sin(2 * np.pi * f * q) * env(n, .001, d) * a for f, a, d in ((310, .6, .10), (742, .5, .08), (1180, .3, .05))) + band(n, 200, 1500) * env(n, .001, .012) * .4, .5)
    q = t(1.0)
    n = len(q)
    thud = lambda at, f, d: np.where(q >= at, np.sin(2 * np.pi * f * (q - at)) * np.exp(-np.maximum(0, q - at) / d), 0)
    save("vend", thud(.05, 900, .01) * .3 + thud(.42, 130, .05) + thud(.50, 210, .04) * .7 + thud(.62, 160, .05) * .5 + band(n, 60, 300) * .06, .6)
    save("lift", sum(np.where(q >= a, np.sin(2 * np.pi * f * (q - a)) * np.exp(-np.maximum(0, q - a) / .22), 0) for a, f in ((0, 784), (.18, 622))), .35)
    save("parcel", band(n, 1500, 7500) * np.clip(np.sin(2 * np.pi * 7 * q) + .3, 0, 1) * np.exp(-((q - .35) / .28) ** 2) + thud(.75, 140, .04) * .5, .4)
    q = t(3.0)
    n = len(q)
    save("washer", (band(n, 80, 700) * (.6 + .4 * np.sin(2 * np.pi * 1.0 * q)) + np.sin(2 * np.pi * 50 * q) * .25) * np.minimum(1, np.minimum(q / .4, (3 - q) / .6)), .4)
    n = SR * 6
    q = np.arange(n) / SR
    save("amb_room", band(n, 60, 380) + np.sin(2 * np.pi * 100 * q) * .10 + band(n, 1500, 5000) * .05, .30)
    # 界面和任务提示
    def notes(seq, dur, dec):
        n = int(SR * (dur * len(seq) + dec * 4))
        y = np.zeros(n)
        for i, f in enumerate(seq):
            a = int(i * dur * SR)
            q = np.arange(n - a) / SR
            y[a:] += (np.sin(2 * np.pi * f * q) + .35 * np.sin(4 * np.pi * f * q) + .12 * np.sin(6 * np.pi * f * q)) * np.minimum(1, q / .004) * np.exp(-q / dec)
        return y
    save("ui_click", notes([880], .02, .02), 0.3)
    save("ui_ok", notes([660, 990], .07, .09), 0.4)
    save("ui_no", notes([330, 247], .09, .08), 0.4)
    save("pickup", notes([523, 784, 1047], .06, .11), 0.45)
    save("reward", notes([523, 659, 784, 1047, 1319], .085, .22), 0.5)
    save("chat", notes([1175, 1568], .05, .06), 0.3)
    # 环境声：远处车流、傍晚虫鸣、食堂人声
    n = SR * 8
    x = np.arange(n) / SR
    slow = band(n, .05, .5)
    slow /= np.abs(slow).max()
    save("amb_city", band(n, 40, 420) * (1 + .5 * slow) + band(n, 400, 1800) * .12, 0.5)
    b = np.zeros(n)
    for f, r, ph in ((4100, 11, 0), (4650, 14, 1.3), (3700, 9, 2.1)):
        gate = np.clip(np.sin(2 * np.pi * r * x + ph), 0, 1) ** 3
        slow2 = np.clip(np.sin(2 * np.pi * x / 8 * (2 if f > 4000 else 1) + ph) + .4, 0, 1)
        b += np.sin(2 * np.pi * f * x) * gate * slow2
    save("amb_insects", b, 0.22)
    v = np.zeros(n)
    for k in range(26):
        f0 = rng.uniform(105, 235)
        f0 = round(f0 * 8) / 8
        syl = band(n, 1.5, 5)
        syl = np.clip(syl / np.abs(syl).max(), 0, 1) ** 1.4
        q = sum(np.sin(2 * np.pi * f0 * h * x + rng.random() * 6) * np.exp(-((f0 * h - rng.choice([500, 700, 1100])) / 420) ** 2) for h in range(1, 12))
        v += q * syl
    save("amb_canteen", v + band(n, 200, 1600) * .15, 0.4)
    # 车载电台：自制的一小段循环，四和弦加鼓点
    bpm = 96
    beat = 60 / bpm
    bars = 8
    n = int(SR * beat * 4 * bars)
    m = np.zeros(n + SR)
    def add(at, y, g):
        a = int(at * SR)
        e = min(len(m), a + len(y))
        m[a:e] += y[:e - a] * g
    def tone(f, d, dec, bright=.3):
        q = t(d)
        return (np.sin(2 * np.pi * f * q) + bright * np.sin(4 * np.pi * f * q) + bright * .4 * np.sin(6 * np.pi * f * q)) * np.minimum(1, q / .006) * np.exp(-q / dec) * np.clip((d - q) / .03, 0, 1)
    A = 220.0
    st = lambda k: A * 2 ** (k / 12)
    chords = [[0, 3, 7, 10], [-4, 0, 3, 7], [3, 7, 10, 14], [-2, 2, 5, 9]] * 2
    scale = [0, 3, 5, 7, 10, 12, 15]
    mr = np.random.default_rng(9)
    for i, c in enumerate(chords):
        b0 = i * 4 * beat
        for k in c:
            add(b0, tone(st(k), beat * 3.9, 1.6, .22), .16)
        for j, k in enumerate((0, 0, 7, 0, 12, 0, 7, 0)):
            add(b0 + j * beat / 2, tone(st(c[0] + k - 24), beat * .48, .3, .5), .34)
        for j in range(8):
            if mr.random() < .62:
                add(b0 + j * beat / 2, tone(st(scale[mr.integers(0, 7)] + 12), beat * .8, .28, .15), .17)
        for j in range(4):
            q = t(.22)
            if j % 2 == 0:
                add(b0 + j * beat, np.sin(2 * np.pi * (48 * q + 14 * (1 - np.exp(-q * 30)) / 3)) * np.exp(-q / .08), .8)
            else:
                add(b0 + j * beat, band(len(q), 700, 6000) * np.exp(-q / .06), .16)
            for u in (0, .5):
                q2 = t(.05)
                add(b0 + (j + u) * beat, band(len(q2), 6000, 13000) * np.exp(-q2 / .014), .06)
    m[:SR] += m[n:n + SR]
    save("radio", np.tanh(m[:n] * 1.1), 0.6)
    # 撞倒东西、拳脚、车铃、电动车
    hum = lambda q, L: sum(np.sin(2 * np.pi * f * q) * np.exp(-q / d) * a for f, a, d in L)
    for i, k in enumerate((1.0, 1.13, .88)):
        n = int(SR * .9)
        q = np.arange(n) / SR
        two = lambda at, g: np.where(q >= at, band(n, 300, 4200) * np.exp(-np.maximum(0, q - at) / .012), 0) * g
        save(f"knock_metal{i}", hum(q, ((410 * k, .7, .16), (986 * k, .6, .20), (1730 * k, .4, .13), (2890 * k, .22, .08))) * np.minimum(1, q / .001) + two(0, 1.1) + two(.21 + i * .05, .5) + two(.42 + i * .03, .22), .7)
        n = int(SR * .45)
        q = np.arange(n) / SR
        save(f"knock_plastic{i}", band(n, 180, 1500) * env(n, .001, .035) + hum(q, ((165 * k, 1.0, .05), (330 * k, .4, .03))) + np.where(q > .17, band(n, 250, 1900) * np.exp(-np.maximum(0, q - .17) / .02), 0) * .35, .6)
        n = int(SR * .28)
        q = np.arange(n) / SR
        save(f"punch{i}", band(n, 90, 900) * env(n, .002, .028) * 1.2 + np.sin(2 * np.pi * (92 * k - 90 * q) * q) * env(n, .001, .05) + band(n, 1500, 5000) * env(n, .001, .006) * .3, .6)
    n = int(SR * .26)
    q = np.arange(n) / SR
    save("whoosh", band(n, 500, 3200) * np.exp(-((q - .10) / .045) ** 2), .35)
    n = int(SR * .5)
    q = np.arange(n) / SR
    save("body_fall", band(n, 60, 500) * env(n, .003, .06) + np.where(q > .14, band(n, 120, 900) * np.exp(-np.maximum(0, q - .14) / .05), 0) * .6, .6)
    n = int(SR * 1.0)
    q = np.arange(n) / SR
    save("bell", sum(np.where(q >= at, np.sin(2 * np.pi * f * (q - at)) * np.exp(-np.maximum(0, q - at) / d) * a, 0) for at in (0, .16) for f, a, d in ((2210, .7, .18), (3540, .4, .10), (5230, .2, .05))), .4)
    n = SR * 1
    q = np.arange(n) / SR
    save("ebike", sum(np.sin(2 * np.pi * f * q) * a for f, a in ((180, .5), (360, .35), (720, .25), (1080, .12))) + band(n, 400, 2500) * .25, .35)
    print("完成", len(os.listdir(OUT)), "个文件")


if __name__ == "__main__":
    main()
