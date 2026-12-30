# -*- coding: utf-8 -*-
"""联机测试：本机开几份无窗口的游戏，中间隔一个会延迟、抖动、丢包的 UDP 转发，核对各端的成绩。只用 127.0.0.1。
net_test.py [用例…]   不写就全跑。"""
import heapq, json, os, random, re, select, socket, subprocess, sys, threading, time
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); G = os.path.join(R, os.environ.get("GAME", "game"))


class Relay(threading.Thread):
    """客户端连 port，转给 to；每个方向延迟 ms±jit，丢 loss"""
    def __init__(s, port, to, ms, jit, loss):
        super().__init__(daemon=True); s.a = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.a.bind(("127.0.0.1", port)); s.to = ("127.0.0.1", to); s.ms, s.jit, s.loss = ms, jit, loss
        s.up = {}; s.q = []; s.n = 0; s.drop = 0; s.off = False

    def put(s, sock, data, dst):
        s.n += 1
        if random.random() < s.loss: s.drop += 1; return
        heapq.heappush(s.q, (time.perf_counter() + max(0, random.gauss(s.ms, s.jit)) / 1000, s.n, sock, data, dst))

    def run(s):
        while not s.off:
            now = time.perf_counter()
            while s.q and s.q[0][0] <= now:
                _, _, k, d, to = heapq.heappop(s.q)
                try: k.sendto(d, to)
                except OSError: pass
            r, _, _ = select.select([s.a] + [u for u in s.up.values()], [], [], .001 if s.q else .01)
            for k in r:
                try: d, src = k.recvfrom(65536)
                except OSError: continue
                if k is s.a:
                    if src not in s.up: u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.bind(("127.0.0.1", 0)); s.up[src] = u
                    s.put(s.up[src], d, s.to)
                else:
                    s.put(s.a, d, next(c for c, u in s.up.items() if u is k))


# 用例：人数、电脑、网络（单程毫秒、抖动、丢包）、额外参数
CASES = {
    "2p_lan":   dict(n=2, ai=2, net=(1, 0, 0), track="ring", rounds=2),
    "2p_bad":   dict(n=2, ai=2, net=(50, 8, .03), track="alley", rounds=1),
    "4p_lan":   dict(n=4, ai=0, net=(2, 1, 0), track="lakes", rounds=1),
    "4p_bad":   dict(n=4, ai=0, net=(40, 6, .02), track="north", rounds=2),
    "3p_ai":    dict(n=3, ai=1, net=(30, 5, .01), track="ring", rounds=1, args={1: ["--reset=12"], 2: ["--early"]}),
    "leave":    dict(n=3, ai=1, net=(20, 3, .01), track="ring", rounds=1, args={2: ["--leave=15"]}),
    "hostquit": dict(n=3, ai=1, net=(20, 3, .01), track="ring", rounds=1, args={0: ["--leave=15"], 1: ["--hostleaves"], 2: ["--hostleaves"]}),
    "after":    dict(n=3, ai=1, net=(20, 4, .01), track="ring", rounds=1, args={0: ["--near=150", "--after=25"], 1: ["--after=25"], 2: ["--after=25"]}),
    "after2":   dict(n=2, ai=2, net=(45, 8, .03), track="lakes", rounds=2, args={0: ["--near=150", "--after=20"], 1: ["--after=20"]}),
    "late":     dict(n=2, ai=2, net=(10, 2, 0), track="ring", rounds=2, extra=1),
}
for _k, _c in dict(same2=dict(n=2, ai=2, net=(1, 0, 0)), same4=dict(n=4, ai=0, net=(40, 6, .02)), same3=dict(n=3, ai=1, net=(75, 12, .04))).items():
    CASES[_k] = dict(_c, track="grand", rounds=1, args={i: ["--smash"] for i in range(4)})      # 断树、撞开的车、撞倒的杆子各端对账


def same(logs):
    """各端同一时刻不在原位的东西：编号和状态要一样，停稳了的位置也要一样"""
    t = [{int(m[1]): json.loads(m[2]) for m in re.finditer(r"SAME (\d+) (\{.*\})", x)} for x in logs]; bad = []; k1 = max(t[0], default=-1); late = 0; far = 0.0; ang = 0.0; cnt = 0; w = []; soft = []
    if not any(t[0].values()):
        return ["房主没有可核对的碰撞快照"]
    if set(t[0]) != set(range(k1 + 1)) or any(set(q) - set(t[0]) for q in t[1:]):
        bad.append("房主的碰撞快照不完整")
    for k in sorted(t[0]):
        for i, q in enumerate(t[1:], 1):
            if k not in q: bad.append(f"第{i}端没有第{k}次"); continue
            a, b = t[0][k], q[k]
            for z in set(a) ^ set(b):
                late += 1; w.append(f"第{k}次 {(a.get(z) or b.get(z))[0]}#{z} 只有{'房主' if z in a else '第%d端' % i}有")
                if k == k1: bad.append("最后一次 " + w[-1])
            for z in set(a) & set(b):
                if a[z][1] != b[z][1]: bad.append(f"第{k}次 {a[z][0]}#{z} 状态不同 {a[z]} {b[z]}")
                if a[z][5] and b[z][5]:
                    cnt += 1; d = ((a[z][2] - b[z][2]) ** 2 + (a[z][3] - b[z][3]) ** 2) ** .5; far = max(far, d) if a[z][0] in ("sapling", "treelet", "parked") else far; e = abs((a[z][4] - b[z][4] + 180) % 360 - 180) if a[z][0] == "parked" else 0; ang = max(ang, e)
                    if (d > .15 or e > 3) and a[z][0] not in ("sapling", "treelet", "parked"): soft.append(f"第{k}次 {a[z][0]}#{z} 差 {d:.2f} 米")
                    elif d > .15 or e > 3: bad.append(f"第{k}次 {a[z][0]}#{z} 停的位置差 {d:.2f} 米 {e:.0f} 度")
    n = {}
    for k in t[0]:
        for z, v in t[0][k].items(): n[z] = v[0]
    from collections import Counter
    print(f"    对账 {len(t[0])} 次，动过的东西 {dict(Counter(n.values()))}，停稳后比了 {cnt} 件次，树和车位置最多差 {far:.2f} 米、{ang:.1f} 度；当时一端先一端后 {late} 件次"); [print("      ", x) for x in w[:8]]; print(f"    小物件停的位置差 15 厘米以上 {len(soft)} 件次", soft[:6])
    return bad


KINDS = ["swift", "hawk", "gale", "hare"]


def run(name, c, port):
    relay = Relay(port + 100, port, *c["net"]); relay.start(); ps = []; d = os.path.join(R, "reports", "net"); os.makedirs(d, exist_ok=True)
    total = c["n"] + c.get("extra", 0)
    for i in range(total):
        late = i >= c["n"]
        a = [os.path.join(G, os.environ.get("EXE", "_dev_run.exe")), "--headless", "--audio-driver", "Dummy", "--", f"--profile=t_net{port}_{i}", "--local", "--racetest=net", f"--role={'host' if i == 0 else 'join'}", f"--port={port if i == 0 else port + 100}", f"--name={'房主甲乙丙丁'[0:2] if i == 0 else '客' + str(i)}", f"--kind={KINDS[i % 4]}", f"--color={i}", f"--seed={7 + i}", f"--want={c['n']}", f"--n={c['ai']}", f"--track={c['track']}", f"--rounds={c['rounds']}", "--laps=1"]
        a += [f"--find={port + 200}"]  # 并行用例各自占用独立的房间发现端口
        if late: a += ["--late=45"]
        a += c.get("args", {}).get(i, [])
        f = open(os.path.join(d, f"{name}_{i}.log"), "wb"); ps.append((subprocess.Popen(a, stdout=f, stderr=subprocess.STDOUT, cwd=G, creationflags=0x08000000), f)); time.sleep(.3 if i else 1.0)
    end = time.time() + 480
    while any(p.poll() is None for p, _ in ps) and time.time() < end: time.sleep(.3)
    hang = [i for i, (p, _) in enumerate(ps) if p.poll() is None]
    for p, f in ps:
        if p.poll() is None:
            p.kill()
            p.wait()
        f.close()
    relay.off = True
    logs = [open(os.path.join(d, f"{name}_{i}.log"), encoding="utf8", errors="replace").read() for i in range(total)]
    bad = [f"第{i}端没退出" for i in hang]
    for i, x in enumerate(logs):
        code = ps[i][0].returncode
        if code != 0 and i not in hang:
            bad.append(f"第{i}端异常退出，退出码 {code}")
        if not re.search(r"^\[net\] DONE 通过 [1-9]\d* 失败 0\s*$", x, re.M):
            bad.append(f"第{i}端缺少成功结束标记")
        for y in x.splitlines():
            if "FAIL" in y or "SCRIPT ERROR" in y or (y.startswith("ERROR:") and "resources still in use at exit" not in y):
                bad.append(f"第{i}端 {y.strip()[:150]}")
    res = [dict((int(m[1]), m[2]) for m in re.finditer(r"RESULT (\d+) (.*)", x)) for x in logs]
    for r in range(c["rounds"]):
        have = [(i, q[r]) for i, q in enumerate(res) if q.get(r, "").startswith("[")]
        # 主动离场、等房主解散和碰撞对账不会产生正常完赛成绩。
        for i, q in enumerate(res):
            args = c.get("args", {}).get(i, [])
            if "--smash" in args or any(a.startswith("--leave=") for a in args):
                continue
            if "--hostleaves" in args:
                if not q.get(r, "").startswith("房间没了"):
                    bad.append(f"第{i}端没有收到房间关闭通知")
            elif not q.get(r, "").startswith("[") or q[r] == "[]":
                bad.append(f"第{i}端缺少第{r + 1}局成绩")
        if have and len({q for _, q in have}) > 1: bad.append(f"第{r + 1}局各端成绩不一致 " + " / ".join(f"{i}:{q}" for i, q in have))
        if have: print(f"    第{r + 1}局 {len(have)} 端一致" if len({q for _, q in have}) == 1 else "    不一致", have[0][1][:420])
    if name.startswith("same"): bad += same(logs); [print("    ", m) for m in re.findall(r"SMASH .*", logs[0])]
    for i, x in enumerate(logs):
        for m in re.finditer(r"STAT (\d+) (.*)", x): print(f"    第{i}端 第{int(m[1]) + 1}局 {m[2]}")
    for i, q in enumerate(res):
        for r, t in q.items():
            if not t.startswith("["): print(f"    第{i}端 第{r + 1}局 {t}")
    print(("通过 " if not bad else "没过 ") + name, "包", relay.n, "丢", relay.drop, *bad, sep="\n      " if bad else " ", flush=True); return not bad


if __name__ == "__main__":
    ks = sys.argv[1:] or list(CASES); okn = 0
    for j, k in enumerate(ks): print("==", k, CASES[k], flush=True); okn += run(k, CASES[k], int(os.environ.get("PORT", "29400")) + j * 2)
    print(f"联机 {okn}/{len(ks)} 通过")
    sys.exit(0 if okn == len(ks) else 1)
