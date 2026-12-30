# -*- coding: utf-8 -*-
"""动作库：Rocketbox 动捕（男女各一套）+ Quaternius UAL 重定向，写成两个只有骨架和动作的 glb。"""
import os
import numpy as np
import rbox
from make_characters import G, qmul, qinv, rot, align
import make_people as mpz

RB = {"idle_breathe": "Idle", "idle": "Idle2", "idle_look_around": "Look", "yawn": "Yawn", "walk": "Walk", "stroll": "Stroll", "turn_left_90": "TurnL", "turn_right_90": "TurnR",
      "sit_chair_idle": "Sit", "sit_table_idle": "SitTable", "talk": "Talk", "listen": "Listen", "wave": "Wave", "phone_talk": "PhoneTalk", "phone_text": "PhoneText", "drink": "Drink",
      "knock_door": "Knock", "work_table": "Work"}
UA = {"Jog_Fwd_Loop": "Jog", "Sprint_Loop": "Sprint", "Crouch_Idle_Loop": "Crouch_Idle", "Crouch_Fwd_Loop": "Crouch", "Jump_Start": "Jump_Start", "Jump_Loop": "Jump", "Jump_Land": "Jump_Land",
      "Driving_Loop": "Driving", "Dance_Loop": "Dance", "Roll": "Roll", "Hit_Chest": "Hit_Chest", "PickUp_Table": "PickUp", "Interact": "Interact", "Fixing_Kneeling": "Fixing",
      "Punch_Cross": "Punch", "Punch_Jab": "Jab", "Death01": "Fall", "Hit_Head": "Hit_Head", "Push_Loop": "Push", "Swim_Fwd_Loop": "Swim", "Swim_Idle_Loop": "Swim_Idle"}
MAP = {"Pelvis": "DEF-hips", "Spine": "DEF-spine.001", "Spine1": "DEF-spine.002", "Spine2": "DEF-spine.003", "Neck": "DEF-neck", "Head": "DEF-head"}
for S in "LR":
    MAP.update({f"{S} Clavicle": f"DEF-shoulder.{S}", f"{S} UpperArm": f"DEF-upper_arm.{S}", f"{S} Forearm": f"DEF-forearm.{S}", f"{S} Hand": f"DEF-hand.{S}",
                f"{S} Thigh": f"DEF-thigh.{S}", f"{S} Calf": f"DEF-shin.{S}", f"{S} Foot": f"DEF-foot.{S}", f"{S} Toe0": f"DEF-toe.{S}"})
    for f, g in enumerate(("thumb", "f_index", "f_middle", "f_ring", "f_pinky")):
        for k in range(3):
            MAP[f"{S} Finger{f}{k or ''}"] = f"DEF-{g}.0{k + 1}.{S}"
NEXT = {}
for S in "LR":
    NEXT.update({f"{S} Clavicle": f"{S} UpperArm", f"{S} UpperArm": f"{S} Forearm", f"{S} Forearm": f"{S} Hand", f"{S} Hand": f"{S} Finger2", f"{S} Thigh": f"{S} Calf", f"{S} Calf": f"{S} Foot"})
    for f in range(5):
        NEXT.update({f"{S} Finger{f}": f"{S} Finger{f}1", f"{S} Finger{f}1": f"{S} Finger{f}2"})


def cont(q):
    q = q / np.linalg.norm(q, axis=-1, keepdims=True)
    s = np.sign((q[1:] * q[:-1]).sum(-1))
    s[s == 0] = 1
    q[1:] *= np.cumprod(s)[:, None]
    return q


def lerpq(a, b, f):
    b = np.where((a * b).sum(-1, keepdims=True) < 0, -b, b)
    q = a * (1 - f) + b * f
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


def resample(t, v, tt, quat):
    if len(t) == 1:
        return np.repeat(v, len(tt), 0).astype(float)
    k = np.clip(np.searchsorted(t, tt, "right") - 1, 0, len(t) - 2)
    f = ((tt - t[k]) / np.maximum(1e-9, t[k + 1] - t[k]))[:, None].clip(0, 1)
    return lerpq(v[k].astype(float), v[k + 1].astype(float), f) if quat else v[k] * (1 - f) + v[k + 1] * f


def rocket(path, body):
    b = rbox.Box(path)
    out = {}
    for a in b.j["animations"]:
        if a["name"] not in RB:
            continue
        ch = {}
        T = 0
        for c in a["channels"]:
            s = a["samplers"][c["sampler"]]
            n = b.nodes[c["target"]["node"]]["name"].replace("Bip01 ", "")
            if n in body:
                t = b.acc(s["input"])[:, 0].astype(float)
                ch[(n, c["target"]["path"][0])] = (t, b.acc(s["output"]))
                T = max(T, t[-1])
        fps = 30 if T < 6 else 15
        tt = np.linspace(0, T, max(2, int(round(T * fps)) + 1))
        tr = {}
        for n in body:
            r = b.nodes[b.id["Bip01 " + n]].get("rotation", (0, 0, 0, 1))
            tr[n] = cont(resample(*ch[(n, "r")], tt, True)) if (n, "r") in ch else np.repeat(np.array([r], float), len(tt), 0)
        pos = resample(*ch[("Pelvis", "t")], tt, False)
        nm = RB[a["name"]]
        if nm in ("Walk", "Stroll"):
            d = pos[-1] - pos[0]
            print(nm, "步幅", d.round(3), "速度", round(float(np.linalg.norm(d) / T), 3))
            pos = pos - np.outer(tt / T, d)
        out[nm] = (tt, tr, pos)
    return out


def target(name):
    b = rbox.Box(os.path.join(mpz.SRC, "high", name + ".high.glb"))
    W = mpz.worlds(b)
    R = {n: (W[b.id["Bip01 " + n]][:3, 3], mpz.m2q(W[b.id["Bip01 " + n]][:3, :3])) for n in mpz.KEEP}
    par = {}
    for n in mpz.KEEP:
        i = b.parent.get(b.id["Bip01 " + n])
        while i is not None and b.nodes[i]["name"].replace("Bip01 ", "") not in R:
            i = b.parent.get(i)
        par[n] = b.nodes[i]["name"].replace("Bip01 ", "") if i is not None else None
    return b, R, par


def retarget(src, R, par):
    rs = src.rest()
    fix = {}
    order = [n for n in mpz.BODY]
    for n in order:
        fix[n] = np.array([0, 0, 0, 1.0])
        c = NEXT.get(n)
        if c:
            fix[n] = align(R[c][0] - R[n][0], rs[src.id[MAP[c]]][0] - rs[src.id[MAP[n]]][0])
        elif "Finger" in n:
            fix[n] = fix[par[n]]
    ratio = R["Pelvis"][0][1] / rs[src.id["DEF-hips"]][0][1]
    out = {}
    for an in src.j["animations"]:
        if an["name"] not in UA:
            continue
        ch = {}
        T = 0
        for c in an["channels"]:
            sm = an["samplers"][c["sampler"]]
            t = src.acc(sm["input"])[:, 0].astype(float)
            v = src.acc(sm["output"]).astype(float)
            if sm.get("interpolation") == "CUBICSPLINE":
                v = v.reshape(len(t), 3, -1)[:, 1]
            ch[(c["target"]["node"], c["target"]["path"])] = (t, v)
            T = max(T, t[-1])
        tt = np.linspace(0, T, max(2, int(round(T * 30)) + 1))
        gs = {}

        def glob(i):
            if i not in gs:
                lt, lq = src.local(i)
                k = (i, "translation")
                lt = resample(*ch[k], tt, False) if k in ch else np.repeat(lt[None], len(tt), 0)
                k = (i, "rotation")
                lq = resample(*ch[k], tt, True) if k in ch else np.repeat(lq[None], len(tt), 0)
                if i in src.parent:
                    pt, pq = glob(src.parent[i])
                    lt, lq = pt + rot(pq, lt), qmul(pq, lq)
                gs[i] = (lt, lq)
            return gs[i]
        gd, tr = {}, {}
        for n in order:
            si = src.id[MAP[n]]
            gq = qmul(qmul(glob(si)[1], qinv(rs[si][1])), np.repeat(qmul(fix[n], R[n][1])[None], len(tt), 0))
            gd[n] = gq
            tr[n] = cont(qmul(qinv(gd[par[n]]), gq) if par[n] else gq.copy())
        si = src.id["DEF-hips"]
        pos = (glob(si)[0] - rs[si][0]) * ratio + R["Pelvis"][0]
        out[UA[an["name"]]] = (tt, tr, pos)
    return out


UPPER = [n for n in mpz.BODY if any(k in n for k in ("Clavicle", "Arm", "arm", "Hand", "Finger"))]


def loop_blend(tt, q, m, quat=True):
    """截出来的一段首尾对不上：最后 m 帧渐变回开头"""
    q = q.copy()
    f = (np.clip((np.arange(len(q)) - (len(q) - 1 - m)) / m, 0, 1)[:, None])
    f = f * f * (3 - 2 * f)
    return cont(lerpq(q, np.repeat(q[:1], len(q), 0), f)) if quat else q * (1 - f) + q[:1] * f


# 走路上身放开：各骨头的摆动放大几倍（KeiTat 2026-12-23：走路和跑步姿势有点拘束）
# 大腿挂在 Spine 上，Spine 不动；头保持原来的朝向，不跟着肩晃
LOOSE = {"Spine1": 1.7, "Spine2": 1.7, "Clavicle": 1.6, "UpperArm": 1.34, "Forearm": 1.5, "Hand": 1.25}


def loose(clip):
    """只放大上身绕各自中间姿势的摆动，腿和骨盆不动，脚不打滑"""
    tt, tr, pos = clip
    o = dict(tr)
    for n, q in tr.items():
        k = LOOSE.get(n.split()[-1])
        if k is None:
            continue
        m = q[:-1] * np.sign((q[:-1] * q[:1]).sum(-1))[:, None]
        m = m.mean(0)
        m /= np.linalg.norm(m)
        d = qmul(qinv(m)[None], q)
        d *= np.where(d[:, 3:] < 0, -1, 1)
        ang = 2 * np.arccos(np.clip(d[:, 3], -1, 1))
        ax = d[:, :3] / np.maximum(1e-9, np.linalg.norm(d[:, :3], axis=1))[:, None]
        o[n] = cont(qmul(m[None], np.column_stack([ax * np.sin(ang * k / 2)[:, None], np.cos(ang * k / 2)])))
    ch = ("Pelvis", "Spine", "Spine1", "Spine2", "Neck")
    a = b = np.array([[0, 0, 0, 1.0]] * len(tt))
    for n in ch:
        a, b = qmul(a, tr[n]), qmul(b, o[n])
    o["Head"] = cont(qmul(qinv(b), qmul(a, tr["Head"])))
    return tt, o, pos


def tuck(clip, R, par):
    """走路时前臂往外撇超过一点就收回来：手前后摆，不横着甩"""
    tt, tr, pos = clip
    g = {}
    for n in mpz.BODY:
        g[n] = qmul(g[par[n]], tr[n]) if par[n] else tr[n]
    o = dict(tr)
    for S, sx in (("L", 1.0), ("R", -1.0)):
        a, h = f"{S} Forearm", f"{S} Hand"
        loc = rot(qinv(R[a][1]), R[h][0] - R[a][0])
        loc = loc / np.linalg.norm(loc)
        q = []
        for i in range(len(tt)):
            d = rot(g[a][i], loc)
            s = sx * d[0]
            if s <= .08:
                q.append(tr[a][i])
                continue
            e = np.array([sx * (.08 + .25 * (s - .08)), d[1], d[2]])
            e /= np.linalg.norm(e)
            c = np.cross(d, e)
            w = np.append(c, 1 + d @ e)
            q.append(qmul(qinv(g[par[a]][i]), qmul(w / np.linalg.norm(w), g[a][i])))
        o[a] = cont(np.array(q))
    return tt, o, pos


def compose(clips):
    """边走边看手机、边走边打电话；大步走；坐着看手机"""
    def amp(c, k, legs=1.0):
        tt, tr, pos = clips[c]
        o = {}
        for n, q in tr.items():
            if n in ("Pelvis",) or "Finger" in n:
                o[n] = q
                continue
            m = q[:-1] * np.sign((q[:-1] * q[:1]).sum(-1))[:, None]
            m = m.mean(0)
            m /= np.linalg.norm(m)
            d = qmul(qinv(m)[None], q)
            d *= np.where(d[:, 3:] < 0, -1, 1)
            ang = 2 * np.arccos(np.clip(d[:, 3], -1, 1))
            ax = d[:, :3] / np.maximum(1e-9, np.linalg.norm(d[:, :3], axis=1))[:, None]
            a = ang * k / 2
            o[n] = cont(qmul(m[None], np.column_stack([ax * np.sin(a)[:, None], np.cos(a)])))
        p = pos.copy()
        p[:, 1] = pos[:, 1].mean() - .006 + (pos[:, 1] - pos[:, 1].mean()) * k
        return tt, o, p
    clips["Stride"] = amp("Walk", 1.17)
    for nm, up, t0 in (("WalkPhone", "PhoneText", 6.0), ("WalkCall", "PhoneTalk", 5.0)):
        wt, wr, wp = clips["Walk"]
        T = wt[-1]
        n = 9
        tt = np.linspace(0, T * n, int(T * n * 20) + 1)
        ph = np.mod(tt, T)
        ph[-1] = T
        tr = {b: cont(resample(wt, q, ph, True)) for b, q in wr.items()}
        ut, ur, _ = clips[up]
        for b in UPPER + ["Neck", "Head"]:
            q = loop_blend(tt, cont(resample(ut, ur[b], tt + t0, True)), 16)
            if b in ("Neck", "Head"):
                q = cont(lerpq(tr[b], q, np.full((len(q), 1), .85)))
            elif "UpperArm" in b:
                # 走路的摆动留一点，手臂不死板
                m = wr[b].mean(0)
                m /= np.linalg.norm(m)
                q = cont(qmul(q, lerpq(np.array([[0, 0, 0, 1.0]] * len(q)), qmul(qinv(m)[None], tr[b]), np.full((len(q), 1), .14))))
            tr[b] = q
        clips[nm] = (tt, tr, resample(wt, wp, ph, False))
    # 坐着看手机：下半身坐姿 + 上半身看手机
    st, sr, sp = clips["Sit"]
    tt = np.linspace(0, 20, 301)
    tr = {b: loop_blend(tt, cont(resample(st, q, tt, True)), 15) for b, q in sr.items()}
    for b in UPPER + ["Neck", "Head"]:
        tr[b] = loop_blend(tt, cont(resample(clips["PhoneText"][0], clips["PhoneText"][1][b], tt + 6, True)), 15)
    clips["SitPhone"] = (tt, tr, loop_blend(tt, resample(st, sp, tt, False), 15, False))
    for a, bb in (("SitTalk", "Talk"),):
        t2 = np.linspace(0, 24, 361)
        tr = {b: loop_blend(t2, cont(resample(st, q, t2, True)), 15) for b, q in sr.items()}
        for b in UPPER + ["Neck", "Head"]:
            tr[b] = loop_blend(t2, cont(resample(clips[bb][0], clips[bb][1][b], t2 + 3, True)), 15)
        clips[a] = (t2, tr, loop_blend(t2, resample(st, sp, t2, False), 15, False))
    for n in ("Walk", "Stride", "Stroll"):
        clips[n] = loose(clips[n])


def ride(clips, R, par):
    """骑电动车：坐姿取自开车，双手用两段反向动力学放到车把上"""
    tt, tr, pos = clips["Driving"]
    q = {n: v[0].copy() for n, v in tr.items()}
    lt = {n: (rot(qinv(R[par[n]][1]), R[n][0] - R[par[n]][0]) if par[n] else R[n][0]) for n in q}

    def fk():
        g = {}
        for n in mpz.BODY:
            if par[n]:
                pt, pq = g[par[n]]
                g[n] = (pt + rot(pq, lt[n]), qmul(pq, q[n]))
            else:
                g[n] = (pos[0].copy(), q[n].copy())
        return g

    def turn(n, d):
        """在世界坐标里再转 d"""
        g = fk()
        q[n] = qmul(qinv(g[par[n]][1]), qmul(d, g[n][1]))

    def ax(v, deg):
        a = np.radians(deg) / 2
        return np.append(np.asarray(v, float) * np.sin(a), np.cos(a))
    turn("Spine", ax((1, 0, 0), 5))
    turn("Spine2", ax((1, 0, 0), 5))
    turn("Head", ax((1, 0, 0), -6))
    for S, sx in (("L", 1), ("R", -1)):
        U, A, H = f"{S} UpperArm", f"{S} Forearm", f"{S} Hand"
        T = np.array([sx * .290, .752, .185])                # 手腕目标：车把握套后上方
        for _ in range(2):
            g = fk()
            s, e, h = g[U][0], g[A][0], g[H][0]
            a, b_ = np.linalg.norm(e - s), np.linalg.norm(h - e)
            d = T - s
            L = min(np.linalg.norm(d), (a + b_) * .985)
            u = d / np.linalg.norm(d)
            pole = np.array([sx * .75, -1.0, -.25])
            pole -= u * (pole @ u)
            pole /= np.linalg.norm(pole)
            c = (a * a + L * L - b_ * b_) / (2 * a * L)
            el = s + u * a * c + pole * a * np.sqrt(max(0, 1 - c * c))
            turn(U, align(e - s, el - s))
            g = fk()
            turn(A, align(g[H][0] - g[A][0], s + u * L - g[A][0]))
        # 手掌朝下，四指朝前
        g = fk()
        f = g[f"{S} Finger2"][0] - g[H][0]
        turn(H, align(f, np.array([sx * -.10, -.28, 1.0])))
        g = fk()
        side = g[f"{S} Finger1"][0] - g[f"{S} Finger4"][0]    # 食指到小指：应该朝内
        fw = g[f"{S} Finger2"][0] - g[H][0]
        fw /= np.linalg.norm(fw)
        w = np.array([-sx, 0, 0.0])
        side -= fw * (side @ fw); w -= fw * (w @ fw)
        turn(H, align(side, w))
    g = fk()
    print("  骑车 手腕", [np.round(g[f"{S} Hand"][0], 3).tolist() for S in "LR"], "髋", np.round(pos[0], 3))
    t2 = np.linspace(0, 3.2, 17)
    out = {n: np.repeat(v[None], len(t2), 0) for n, v in q.items()}
    k = np.sin(t2 / 3.2 * 2 * np.pi)
    for n, amp in (("Spine1", .8), ("Neck", -1.4)):
        d = np.stack([ax((0, 0, 1), amp * v) for v in k])
        out[n] = cont(qmul(out[n], d))
    clips["Ride"] = (t2, {n: cont(v) for n, v in out.items()}, np.repeat(pos[:1], len(t2), 0))


def cycle(clips, R, par):
    """骑自行车：坐在车座上，手扶车把，脚跟着踏板转。位置都是车的坐标（车头朝 +Z）"""
    def ax(v, deg):
        a = np.radians(deg) / 2
        return np.append(np.asarray(v, float) * np.sin(a), np.cos(a))
    lt = {n: (rot(qinv(R[par[n]][1]), R[n][0] - R[par[n]][0]) if par[n] else R[n][0]) for n in mpz.BODY}
    N = 16
    tt = np.linspace(0, 1.0, N + 1)
    q = {n: v[0].copy() for n, v in clips["Idle"][1].items()}
    hip = np.array([0, 1.02, -.24])
    out = {n: [] for n in mpz.BODY}

    def fk():
        g = {}
        for n in mpz.BODY:
            if par[n]:
                pt, pq = g[par[n]]
                g[n] = (pt + rot(pq, lt[n]), qmul(pq, q[n]))
            else:
                g[n] = (hip.copy(), q[n].copy())
        return g

    def turn(n, d):
        g = fk()
        q[n] = qmul(qinv(g[par[n]][1]), qmul(d, g[n][1])) if par[n] else qmul(d, g[n][1])

    def reach(U, A, H, T, pole):
        for _ in range(2):
            g = fk()
            s0, e, h = g[U][0], g[A][0], g[H][0]
            a, b_ = np.linalg.norm(e - s0), np.linalg.norm(h - e)
            d = T - s0
            L = min(np.linalg.norm(d), (a + b_) * .99)
            u = d / np.linalg.norm(d)
            po = np.array(pole, float)
            po -= u * (po @ u)
            po /= np.linalg.norm(po)
            c = np.clip((a * a + L * L - b_ * b_) / (2 * a * L), -1, 1)
            turn(U, align(e - s0, u * a * c + po * a * np.sqrt(1 - c * c)))
            g = fk()
            turn(A, align(g[H][0] - g[A][0], s0 + u * L - g[A][0]))
    turn("Pelvis", ax((1, 0, 0), 9))
    turn("Spine", ax((1, 0, 0), 6))
    turn("Spine2", ax((1, 0, 0), 5))
    turn("Head", ax((1, 0, 0), -16))
    for S, sx in (("L", 1), ("R", -1)):
        H = f"{S} Hand"
        reach(f"{S} UpperArm", f"{S} Forearm", H, np.array([sx * .25, 1.09, .215]), (sx * .7, -1.0, -.2))
        g = fk()
        turn(H, align(g[f"{S} Finger2"][0] - g[H][0], np.array([sx * .05, -.30, 1.0])))
        g = fk()
        side = g[f"{S} Finger1"][0] - g[f"{S} Finger4"][0]
        fw = g[f"{S} Finger2"][0] - g[H][0]
        fw /= np.linalg.norm(fw)
        w = np.array([-sx, 0, 0.0])
        side -= fw * (side @ fw); w -= fw * (w @ fw)
        turn(H, align(side, w))
    err = 0
    for i in range(N + 1):
        for S, sx, ph in (("L", 1, 0.0), ("R", -1, np.pi)):
            a = 2 * np.pi * tt[i] + ph                       # 从最高点起，往前往下踩
            ped = np.array([sx * .115, .36 + .165 * np.cos(a), -.05 + .165 * np.sin(a)])
            T = ped + np.array([0, .105, -.115])
            reach(f"{S} Thigh", f"{S} Calf", f"{S} Foot", T, (sx * .10, .2, 1.0))
            g = fk()
            err = max(err, np.linalg.norm(g[f"{S} Foot"][0] - T))
            tip = 6 + 12 * np.sin(a)                         # 踩下去时脚尖略朝下
            q[f"{S} Foot"] = qmul(qinv(g[f"{S} Calf"][1]), qmul(ax((1, 0, 0), tip), R[f"{S} Foot"][1]))
        for n in mpz.BODY:
            out[n].append(q[n].copy())
    tr = {n: np.array(v) for n, v in out.items()}
    for n in tr:
        tr[n][-1] = tr[n][0]
        tr[n] = cont(tr[n])
    clips["Cycle"] = (tt, tr, np.repeat(hip[None], N + 1, 0))
    print("   骑车踩踏 脚的最大误差 %.3f 米" % err)


def frame(al, th):
    """两个方向定一个朝向：al 沿骨头，th 大拇指一侧"""
    al = al / np.linalg.norm(al)
    th = th - al * (th @ al)
    th = th / np.linalg.norm(th)
    return np.column_stack([al, th, np.cross(al, th)])


# 肩前后摆的中点和幅度（度，负是往后），肘弯：中点和幅度，手肘外张，前臂往里收，躯干扭转
# 2026-12-23 放开：摆幅、扭转都加大，肩膀跟着前后送；手还是在身体两侧前后走，不横着甩
ARMS = {"Jog": (-13, 46, 82, 17, 15, 15, 15), "Sprint": (-10, 62, 88, 20, 13, 12, 18)}


def upper(nm, tr, phi, lean, R, par, ax):
    """跑步的上身。原动捕片段的手在两端停住再一下甩过去，手肘外张，肩左右扭三十度而髋不动，
    和重做过的腿对不上。这里按步态重做：手臂从肩前后摆，和对侧腿同步，手肘保持弯着，手不越过身体中线"""
    mid, amp, el, ela, out, inn, tw = ARMS[nm]
    if SEX == "f":                                                 # 女生摆幅略小、肘弯得多一点、胯转得多一点
        amp, el, out, tw = amp * .90, el + 7, out - 2, tw * 1.08
    rest = {n: R[n][1] for n in mpz.BODY}
    fing = {n: tr[n][0].copy() for n in tr if "Finger" in n}
    for i, p in enumerate(phi):
        c = np.cos(2 * np.pi * (p - .95))                          # 左脚最靠前时为 1：左臂在后，右臂在前
        g = {"Pelvis": qmul(ax((0, 1, 0), -tw * .45 * c), rest["Pelvis"])}
        # 骨盆跟着迈腿的一侧转，胸口反着转，头朝正前方
        for n, k, yaw in (("Spine", .5, -.1), ("Spine1", .8, .4), ("Spine2", 1.0, 1.0), ("Neck", .7, .45), ("Head", .15, 0.0)):
            g[n] = qmul(ax((0, 1, 0), tw * yaw * c), qmul(ax((1, 0, 0), (lean[i] if np.ndim(lean) else lean) * k), rest[n]))
        sway = np.sin(2 * np.pi * (p - .95 - .06))                  # 重心压在支撑腿上：胸口往那边让一点
        for n, k in (("Spine1", .5), ("Spine2", 1.0), ("Neck", .5)):
            g[n] = qmul(ax((0, 0, 1), -2.6 * sway * k), g[n])
        chest = qmul(g["Spine2"], qinv(rest["Spine2"]))
        for S, sx, w in (("L", 1.0, -c), ("R", -1.0, c)):
            th = np.radians(mid + amp * w)
            be = np.radians(el + ela * w)
            ou, rr = np.radians(out - 2 * w), np.radians(inn + 8 * w)      # 摆到前面时手往里收一点
            u = np.array([sx * np.sin(ou), -np.cos(th) * np.cos(ou), np.sin(th) * np.cos(ou)])
            q0 = np.array([0, np.sin(th), np.cos(th)]) * np.cos(rr) + np.array([-sx, 0, 0]) * np.sin(rr)
            q0 -= u * (q0 @ u)
            q0 /= np.linalg.norm(q0)
            fo = u * np.cos(be) + q0 * np.sin(be)
            tf = q0 * np.cos(be) - u * np.sin(be)
            g[f"{S} Clavicle"] = qmul(chest, qmul(ax((0, 0, 1), sx * 3 * abs(w)), qmul(ax((0, 1, 0), -sx * 9 * w), rest[f"{S} Clavicle"])))
            for n, nx, al, tb in ((f"{S} UpperArm", f"{S} Forearm", u, q0), (f"{S} Forearm", f"{S} Hand", fo, tf), (f"{S} Hand", f"{S} Finger2", fo - tf * .08, tf + fo * .08)):
                M = frame(al, tb) @ frame(R[nx][0] - R[n][0], np.array([0, 0, 1.0])).T
                g[n] = qmul(chest, qmul(mpz.m2q(M), rest[n]))
        for n in mpz.BODY:
            if n in g:
                tr[n][i] = qmul(qinv(g[par[n]]), g[n]) if par[n] else g[n]
            elif n in fing:
                tr[n][i] = fing[n]


def run(clips, R, par):
    """慢跑和快跑：腿按步速重做（着地时前脚掌和地面同速，不打滑），上身见 upper()。
    T 一个整步态周期，v 米每秒，d 着地占比，f 着地点在髋前多远，up 摆腿抬脚高度，lean 上身前倾"""
    from scipy.interpolate import CubicSpline
    def ax(v, deg):
        a = np.radians(deg) / 2
        return np.append(np.asarray(v, float) * np.sin(a), np.cos(a))
    lt = {n: (rot(qinv(R[par[n]][1]), R[n][0] - R[par[n]][0]) if par[n] else R[n][0]) for n in mpz.BODY}
    raw = {k: clips[k] for k in ("Jog", "Sprint")}
    for nm, src, ph0, T, v, d, f, up, drop, bob, lean in (("Jog", "Jog", .07, .76, 3.71, .35, .33, .30, .045, .036, 5), ("Sprint", "Sprint", .15, .66, 6.50, .255, .36, .46, .060, .042, 8),
                                                              ("JogLand", "Jog", .07, .76, 3.71, .35, .33, .30, .045, .036, 5), ("SprintLand", "Sprint", .15, .66, 6.50, .255, .36, .46, .060, .042, 8)):
        land = nm.endswith("Land")                                   # 助跑跳落地：接着跑，头一步往下沉、上身前压，一圈里缓过来
        st, sr, _ = raw[src]
        N = 32
        tt = np.linspace(0, T, N + 1)
        phi = tt / T
        srcT = np.mod(phi + ph0, 1) * st[-1]
        tr = {n: cont(resample(st, q, srcT, True)) for n, q in sr.items()}
        dip = np.exp(-((phi - .13) / .12) ** 2) * land
        upper(nm.replace("Land", ""), tr, phi, lean + 14 * dip, R, par, ax)                         # 大腿挂在脊柱下，先定上身再解腿
        hip = R["Pelvis"][0]
        pos = np.repeat(hip[None], N + 1, 0).astype(float)
        pos[:, 1] = hip[1] - drop - bob * np.cos(4 * np.pi * (phi - d / 2)) - .115 * dip
        back = v * T * d - f
        Ts = T * (1 - d)
        k = np.array([0, .22, .50, .78, 1]) * Ts
        Z = CubicSpline(k, [-back, -back * 1.02, -.06, f * 1.12, f], bc_type=((1, -v), (1, -v)))
        Y = CubicSpline(k, [0, up * .86, up, up * .42, 0], bc_type=((1, .9), (1, -.55)))
        A = CubicSpline(k, [52, 88, 58, 4, -9], bc_type=((1, 420), (1, 0)))
        for i in range(N + 1):
            for S, off in (("L", 0.0), ("R", .5)):
                p = (phi[i] + off) % 1.0
                if p < d:
                    u = p / d
                    z, y = f - v * T * p, 0.0
                    a = np.interp(u, [0, .18, .52, .8, 1], [-9, 0, 2, 26, 52])
                else:
                    s = (p - d) * T
                    z, y, a = float(Z(s)), max(0.0, float(Y(s))), float(A(s))
                F, C, H, B = f"{S} Foot", f"{S} Calf", f"{S} Thigh", f"{S} Toe0"
                g = {}
                for n in mpz.BODY:
                    if par[n]:
                        pt, pq = g[par[n]]
                        g[n] = (pt + rot(pq, lt[n]), qmul(pq, tr[n][i]))
                    else:
                        g[n] = (pos[i].copy(), tr[n][i].copy())
                ball = R[B][0]
                turnq = ax((1, 0, 0), a)
                tx = ball[0] * (.62 if nm[0] == "S" else .74)                      # 跑起来两脚落点靠近中线
                heel = min(0.0, -a) / 9 * .0 + (.012 if a < 0 else 0)
                tgt = np.array([tx, ball[1] + y + heel, z + hip[2]]) + rot(turnq, R[F][0] - ball)
                h, kn, an = R[H][0], R[C][0], R[F][0]
                l1, l2 = np.linalg.norm(kn - h), np.linalg.norm(an - kn)
                h = g[H][0]
                dv = tgt - h
                L = min(np.linalg.norm(dv), (l1 + l2) * .995)
                e = dv / np.linalg.norm(dv)
                pole = np.array([.06 * (1 if S == "L" else -1), .15, 1.0])
                pole -= e * (pole @ e)
                pole /= np.linalg.norm(pole)
                c = np.clip((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L), -1, 1)
                knee = h + e * l1 * c + pole * l1 * np.sqrt(1 - c * c)
                foot = h + e * L
                # 静止姿态整体转到目标方向，膝盖朝向也对上
                def aim(n, child, a0, b0):
                    q = qmul(align(R[child][0] - R[n][0], b0 - a0), R[n][1])
                    side = rot(qmul(q, qinv(R[n][1])), np.array([1.0, 0, 0]))
                    w = b0 - a0
                    w = w / np.linalg.norm(w)
                    want = np.cross(np.array([0, 1.0, 0]), pole)
                    want = np.cross(pole, w) if abs(pole @ w) < .999 else want
                    want = want if want[0] > 0 else -want
                    side = side - w * (side @ w)
                    want = want - w * (want @ w)
                    return qmul(align(side, want), q)
                qt = aim(H, C, h, knee)
                qc = aim(C, F, knee, foot)
                qf = qmul(turnq, R[F][1])
                toe = qmul(ax((1, 0, 0), -min(a, 38) * .9), qf) if p < d and a > 0 else qf       # 蹬地时脚趾贴地
                toe = qmul(qmul(ax((1, 0, 0), -(min(a, 38) * .9 if p < d and a > 0 else 0)), qmul(turnq, np.array([0, 0, 0, 1.0]))), R[B][1])
                tr[H][i] = qmul(qinv(g[par[H]][1]), qt)
                tr[C][i] = qmul(qinv(qt), qc)
                tr[F][i] = qmul(qinv(qc), qf)
                tr[B][i] = qmul(qinv(qf), toe)
        for n in tr:
            if not land:
                tr[n][-1] = tr[n][0]
            tr[n] = cont(tr[n])
        if not land:
            pos[-1] = pos[0]
        clips[nm] = (tt, tr, pos)
        print("  ", nm, "着地 %.2f~%.2f 米，步长 %.2f，每秒 %.2f 步" % (f, -back, v * T / 2, 2 / T))


# 关键姿势。每行：时刻，髋(高,前)，前倾，扭转，头俯，左脚(高,前,脚尖下压)，右脚，左臂(前摆,肘弯,外张)，右臂
KEYS = {
    # 原地跳：0~1 是腾空的进度（起跳到落地），起头那一下是蹬地前的下蹲
    "JumpStand": [(0, -.27, -.09, 30, 0, -14, (0, 0, 0), (0, 0, 0), (-52, 22, 12), (-52, 22, 12)),
                  (.13, .035, .02, 4, 0, -12, (-.02, -.06, 48), (-.02, -.08, 50), (82, 52, 14), (78, 56, 14)),
                  (.38, .01, 0, 6, 3, -4, (.17, -.16, 40), (.23, -.10, 32), (94, 70, 26), (86, 74, 28)),
                  (.68, 0, -.01, 9, 2, 8, (.12, .02, 22), (.15, .05, 18), (62, 54, 38), (56, 58, 40)),
                  (1, -.03, -.04, 14, 0, 12, (.02, .07, 10), (.03, .09, 9), (34, 40, 34), (30, 42, 35))],
    # 原地落地：前脚掌先着地，屈膝缓冲，再站直
    "LandStand": [(0, -.03, -.04, 14, 0, 12, (0, .05, 6), (0, .06, 5), (34, 40, 34), (30, 42, 35)),
                  (.11, -.24, -.10, 33, 0, -8, (0, .03, 0), (0, .04, 0), (4, 42, 26), (0, 45, 28)),
                  (.26, -.13, -.05, 18, 0, -4, (0, .02, 0), (0, .02, 0), (-14, 26, 16), (-12, 28, 17)),
                  (.46, 0, 0, 1, 0, 0, (0, 0, 0), (0, 0, 0), (0, 14, 9), (0, 14, 9))],
    # 助跑跳：右脚蹬，左膝提，空中拉开，左脚落地
    "JumpRun": [(0, -.09, .02, 9, -14, 0, (.26, .16, 14), (.0, -.42, 50), (-46, 74, 14), (52, 88, 14)),
                (.18, .02, .03, 6, -17, 0, (.44, .33, 8), (.10, -.58, 74), (-58, 58, 18), (74, 80, 16)),
                (.48, .02, .02, 8, -12, 2, (.37, .46, 4), (.34, -.52, 86), (-44, 48, 30), (66, 62, 26)),
                (.78, 0, 0, 11, -4, 5, (.15, .42, -4), (.44, -.32, 82), (-20, 52, 32), (34, 60, 30)),
                (1, -.02, -.01, 9, 4, 4, (.02, .32, -9), (.38, -.10, 66), (20, 70, 20), (-26, 74, 20))],
    # 坐在地上揉小腿：伸着左腿，右腿曲着，两手扶着
    "SitHurt": [(0, -.79, 0, 26, 6, 22, (.07, .72, -52), (.0, .36, 6), (50, 42, 6), (34, 38, 8)),
                (1.0, -.79, 0, 32, 9, 26, (.07, .72, -52), (.0, .36, 6), (57, 34, 4), (40, 32, 6)),
                (2.1, -.79, 0, 22, -4, -6, (.07, .72, -48), (.0, .35, 6), (45, 46, 8), (28, 42, 10)),
                (3.4, -.79, 0, 26, 6, 22, (.07, .72, -52), (.0, .36, 6), (50, 42, 6), (34, 38, 8))],
    # 往旁边跳开：一步横跨，手抬起来
    "Hop": [(0, -.10, 0, 14, 0, 0, (0, .0, 0), (0, .0, 10), (10, 40, 16), (10, 40, 16)),
            (.14, .02, 0, 4, 16, -4, (.20, .10, 20), (.05, -.16, 46), (58, 78, 44), (50, 84, 46)),
            (.34, -.05, 0, 9, 10, 0, (.10, .20, 6), (.22, -.14, 40), (52, 82, 46), (46, 86, 44)),
            (.50, -.17, -.04, 22, 2, 0, (0, .16, 0), (0, -.10, 8), (18, 58, 34), (16, 60, 34)),
            (.80, 0, 0, 2, 0, 0, (0, .03, 0), (0, -.02, 0), (4, 22, 11), (4, 22, 11))],
    # 被带了一下：踉跄几步，单脚跳，扶着腿站住
    "Stagger": [(0, -.04, 0, 6, 0, 0, (0, .05, 0), (0, -.05, 6), (6, 24, 12), (6, 24, 12)),
                (.18, -.10, .05, 30, 24, -10, (.0, -.10, 30), (.22, .30, 10), (62, 40, 48), (-34, 46, 44)),
                (.42, -.13, .03, 34, -14, -14, (.20, .28, 6), (0, -.14, 34), (22, 52, 52), (66, 36, 40)),
                (.70, -.16, 0, 30, 10, -8, (0, .10, 0), (.16, .08, 24), (48, 38, 30), (30, 48, 34)),
                (1.05, -.15, -.04, 40, 6, 10, (0, .06, 0), (.0, -.10, 14), (58, 12, 2), (18, 34, 14)),
                (1.9, -.13, -.04, 36, 4, 8, (0, .06, 0), (.0, -.10, 14), (54, 14, 2), (14, 30, 12)),
                (2.4, 0, 0, 3, 0, 0, (0, .02, 0), (0, -.03, 0), (2, 16, 9), (2, 16, 9))],
    # 蹲下来扶人：一膝着地，两手伸向前
    "Help": [(0, -.47, .02, 26, 0, 16, (0, .26, 0), (.02, -.36, 62), (52, 30, 4), (56, 34, 6)),
             (.9, -.47, .03, 31, 5, 20, (0, .26, 0), (.02, -.36, 62), (60, 22, 2), (50, 40, 8)),
             (2.0, -.46, .02, 24, -5, 8, (0, .26, 0), (.02, -.36, 62), (46, 38, 6), (62, 26, 4)),
             (3.0, -.47, .02, 26, 0, 16, (0, .26, 0), (.02, -.36, 62), (52, 30, 4), (56, 34, 6))],
    # 指着车数落
    "Scold": [(0, 0, 0, 4, -4, 0, (0, .04, 0), (0, -.06, 0), (8, 70, 22), (74, 18, 4)),
              (.35, -.01, .02, 11, -10, 4, (0, .04, 0), (0, -.06, 0), (10, 78, 24), (86, 8, 2)),
              (.65, 0, .01, 5, -5, 0, (0, .04, 0), (0, -.06, 0), (8, 72, 22), (66, 34, 6)),
              (1.0, -.01, .02, 12, -11, 5, (0, .04, 0), (0, -.06, 0), (12, 78, 24), (88, 6, 2)),
              (1.6, 0, 0, 3, 8, -4, (0, .04, 0), (0, -.06, 0), (42, 72, 36), (44, 70, 38)),
              (2.2, 0, 0, 5, 5, 2, (0, .04, 0), (0, -.06, 0), (34, 64, 42), (36, 62, 44)),
              (2.8, 0, 0, 4, -4, 0, (0, .04, 0), (0, -.06, 0), (8, 70, 22), (74, 18, 4))],
    # 举着手机拍
    "Photo": [(0, 0, 0, 3, 0, 4, (0, .03, 0), (0, -.05, 0), (58, 74, 0), (60, 74, 0)),
              (2.0, 0, 0, 5, 3, 5, (0, .03, 0), (0, -.05, 0), (61, 70, 0), (63, 70, 0)),
              (4.0, 0, 0, 3, 0, 4, (0, .03, 0), (0, -.05, 0), (58, 74, 0), (60, 74, 0))],
}
LOOPED = ("SitHurt", "Help", "Scold", "Photo")


def keyed(clips, R, par):
    """按关键姿势做的动作：两腿用反向动力学落到给定位置，手臂从肩前后摆，中间用样条过渡"""
    from scipy.interpolate import PchipInterpolator, CubicSpline
    def ax(v, deg):
        a = np.radians(deg) / 2
        return np.append(np.asarray(v, float) * np.sin(a), np.cos(a))
    lt = {n: (rot(qinv(R[par[n]][1]), R[n][0] - R[par[n]][0]) if par[n] else R[n][0]) for n in mpz.BODY}
    rest = {n: R[n][1] for n in mpz.BODY}
    fing = {n: q[0].copy() for n, q in clips["Idle2"][1].items() if "Finger" in n}
    for nm, ks in KEYS.items():
        T = np.array([k[0] for k in ks], float)
        V = np.array([np.hstack([np.atleast_1d(np.asarray(v, float)) for v in k[1:]]) for k in ks])
        f = CubicSpline(T, V, bc_type="periodic") if nm in LOOPED else PchipInterpolator(T, V)
        N = max(12, int(round(T[-1] * 30)))
        tt = np.linspace(0, T[-1], N + 1)
        tr = {n: np.zeros((N + 1, 4)) for n in mpz.BODY}
        pos = np.zeros((N + 1, 3))
        for i, t in enumerate(tt):
            v = f(t)
            hy, hz, lean, tw, head = v[:5]
            foot = {"L": v[5:8], "R": v[8:11]}
            arm = {"L": v[11:14], "R": v[14:17]}
            pos[i] = R["Pelvis"][0] + (0, hy, hz)
            low = np.clip((-hy - .5) / .25, 0, 1)                     # 坐到地上时骨盆往后倒
            g = {"Pelvis": qmul(ax((0, 1, 0), -tw * .3), qmul(ax((1, 0, 0), lean * .25 - 30 * low), rest["Pelvis"]))}
            for n, k, y in (("Spine", .4, 0), ("Spine1", .7, .5), ("Spine2", 1.0, 1.0), ("Neck", .8, .6)):
                g[n] = qmul(ax((0, 1, 0), tw * y), qmul(ax((1, 0, 0), lean * k - 14 * low * (1 - k)), rest[n]))
            g["Head"] = qmul(ax((0, 1, 0), tw * .1), qmul(ax((1, 0, 0), lean * .2 + head), rest["Head"]))
            chest = qmul(g["Spine2"], qinv(rest["Spine2"]))
            for S, sx in (("L", 1.0), ("R", -1.0)):
                th, be, ou = np.radians(arm[S])
                rr = np.radians(14)
                u = np.array([sx * np.sin(ou), -np.cos(th) * np.cos(ou), np.sin(th) * np.cos(ou)])
                q0 = np.array([0, np.sin(th), np.cos(th)]) * np.cos(rr) + np.array([-sx, 0, 0]) * np.sin(rr)
                q0 -= u * (q0 @ u)
                q0 /= np.linalg.norm(q0)
                fo, tf = u * np.cos(be) + q0 * np.sin(be), q0 * np.cos(be) - u * np.sin(be)
                up = np.degrees(th)
                g[f"{S} Clavicle"] = qmul(chest, qmul(ax((0, 0, 1), sx * np.clip(up - 60, 0, 60) * .28), qmul(ax((0, 1, 0), -sx * np.clip(up, -50, 60) * .13), rest[f"{S} Clavicle"])))
                for n, nx, al, tb in ((f"{S} UpperArm", f"{S} Forearm", u, q0), (f"{S} Forearm", f"{S} Hand", fo, tf), (f"{S} Hand", f"{S} Finger2", fo - tf * .08, tf + fo * .08)):
                    M = frame(al, tb) @ frame(R[nx][0] - R[n][0], np.array([0, 0, 1.0])).T
                    g[n] = qmul(chest, qmul(mpz.m2q(M), rest[n]))
            sp = pos[i] + rot(g["Pelvis"], lt["Spine"])
            for S in "LR":
                F, C, H, B = f"{S} Foot", f"{S} Calf", f"{S} Thigh", f"{S} Toe0"
                y, z, a = foot[S]
                ball = R[B][0]
                turnq = ax((1, 0, 0), a)
                tgt = np.array([ball[0], ball[1] + y, ball[2] + z]) + rot(turnq, R[F][0] - ball)
                h = sp + rot(g["Spine"], lt[H])
                l1, l2 = np.linalg.norm(R[C][0] - R[H][0]), np.linalg.norm(R[F][0] - R[C][0])
                dv = tgt - h
                L = min(np.linalg.norm(dv), (l1 + l2) * .997)
                e = dv / np.linalg.norm(dv)
                pole = np.array([.10 * (1 if S == "L" else -1), .45 if low > .5 else .15, 1.0 if low < .5 else .35])
                pole -= e * (pole @ e)
                pole /= np.linalg.norm(pole)
                c = np.clip((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L), -1, 1)
                knee = h + e * l1 * c + pole * l1 * np.sqrt(1 - c * c)
                an = h + e * L
                X = np.cross(np.array([0, 1.0, 0]), pole) if abs(pole[1]) < .9 else np.array([1.0, 0, 0])
                X = np.array([1.0, 0, 0]) + .25 * X
                for n, ch, d in ((H, C, knee - h), (C, F, an - knee)):
                    q = qmul(align(R[ch][0] - R[n][0], d), rest[n])
                    w = d / np.linalg.norm(d)
                    side = rot(qmul(q, qinv(rest[n])), np.array([1.0, 0, 0]))
                    side, want = side - w * (side @ w), X - w * (X @ w)
                    g[n] = qmul(align(side, want), q)
                g[F] = qmul(turnq, rest[F])
                g[B] = qmul(turnq, rest[B])
            for n in mpz.BODY:
                tr[n][i] = fing[n] if n in fing else (qmul(qinv(g[par[n]]), g[n]) if par[n] else g[n])
        clips[nm] = (tt, {n: cont(q) for n, q in tr.items()}, pos)


def write(path, b, R, par, clips):
    g = mpz.Glb()
    ks = mpz.KEEP
    for n in ks:
        L = np.linalg.inv(mpz.mat(*R[par[n]]) if par[n] else np.eye(4)) @ mpz.mat(*R[n])
        g.j["nodes"].append(dict(name=mpz.nn("Bip01 " + n), translation=L[:3, 3].tolist(), rotation=mpz.m2q(L[:3, :3]).tolist()))
    for n in ks:
        if par[n]:
            g.j["nodes"][ks.index(par[n])].setdefault("children", []).append(ks.index(n))
    IB = np.array([np.linalg.inv(mpz.mat(*R[n])).T for n in ks], np.float32).reshape(-1, 16)
    g.j["skins"].append(dict(joints=list(range(len(ks))), inverseBindMatrices=g.acc(IB, "MAT4", 5126)))
    P = np.array([[0, .9, 0], [.01, .9, 0], [0, .91, 0]], np.float32)
    at = dict(POSITION=g.acc(P, "VEC3", 5126, 34962, True), NORMAL=g.acc(np.array([[0, 0, 1]] * 3, np.float32), "VEC3", 5126, 34962), JOINTS_0=g.acc(np.zeros((3, 4), np.uint8), "VEC4", 5121, 34962),
              WEIGHTS_0=g.acc(np.array([[1, 0, 0, 0]] * 3, np.float32), "VEC4", 5126, 34962))
    g.j["materials"].append(dict(name="x"))
    g.j["meshes"].append(dict(name="dummy", primitives=[dict(attributes=at, indices=g.acc(np.arange(3, dtype=np.uint32), "SCALAR", 5125, 34963), material=0)]))
    g.j["nodes"].append(dict(name="dummy", mesh=0, skin=0))
    g.j["scenes"][0]["nodes"] = [ks.index("Pelvis"), len(ks)]
    g.j["animations"] = []
    keys = 0
    for nm, (tt, tr, pos) in clips.items():
        a = dict(name=nm, channels=[], samplers=[])
        full = g.acc(tt.astype(np.float32)[:, None], "SCALAR", 5126, None, True)

        def add(node, path_, v, typ, tol):
            nonlocal keys
            k = reduce(tt, v, tol, path_ == "rotation")
            keys += len(k)
            ti = full if len(k) == len(tt) else g.acc(tt[k].astype(np.float32)[:, None], "SCALAR", 5126, None, True)
            a["samplers"].append(dict(input=ti, output=g.acc(v[k].astype(np.float32), typ, 5126), interpolation="LINEAR"))
            a["channels"].append(dict(sampler=len(a["samplers"]) - 1, target=dict(node=node, path=path_)))
        for n, q in tr.items():
            add(ks.index(n), "rotation", q, "VEC4", .9 if "Finger" in n else (.25 if any(z in n for z in ("Thigh", "Calf", "Foot", "Pelvis", "Spine")) else .4))
        add(ks.index("Pelvis"), "translation", pos, "VEC3", .0012)
        g.j["animations"].append(a)
    g.save(path)
    print(os.path.basename(path), len(clips), "段", keys, "关键帧", os.path.getsize(path) // 1024, "KB")


def reduce(t, v, tol, quat):
    """抽掉能用线性插值还原的关键帧（tol：度或米）"""
    n = len(t)
    if n <= 2:
        return np.arange(n)
    keep = [0]
    lo = 0
    lim = np.cos(np.radians(tol) / 2)
    while lo < n - 1:
        hi = lo + 1
        step = 1
        best = hi
        while hi < n:
            f = ((t[lo:hi + 1] - t[lo]) / (t[hi] - t[lo]))[:, None]
            if quat:
                q = lerpq(np.repeat(v[lo:lo + 1], len(f), 0), np.repeat(v[hi:hi + 1], len(f), 0), f)
                ok = abs((q * v[lo:hi + 1]).sum(-1)).min() >= lim
            else:
                ok = abs(v[lo] * (1 - f) + v[hi] * f - v[lo:hi + 1]).max() <= tol
            if not ok:
                break
            best = hi
            hi += 1
            if hi - lo > 40:
                break
        keep.append(best)
        lo = best
    return np.array(keep)


SEX = "m"


def job(a):
    global SEX
    sx, who = a
    SEX = sx
    b, R, par = target(who)
    clips = rocket(os.path.join(mpz.SRC, "animations", f"rocketbox-anims-{'male' if sx == 'm' else 'female'}.glb"), mpz.BODY)
    clips.update(retarget(G(mpz.UAL), R, par))
    compose(clips)
    for n in ("Walk", "Stride", "Stroll"):
        clips[n] = tuck(clips[n], R, par)
    run(clips, R, par)
    ride(clips, R, par)
    cycle(clips, R, par)
    keyed(clips, R, par)
    write(os.path.join(mpz.OUT, f"anim_{sx}.glb"), b, R, par, clips)


def main(what=()):
    import multiprocessing as mp
    with mp.Pool(2) as p:
        p.map(job, [("m", "Male_Adult_09"), ("f", "Female_Adult_03")])
