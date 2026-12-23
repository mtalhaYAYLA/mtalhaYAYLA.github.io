"""Fotograf ne zaman cekilsin? Dort kural, ayni bir saat. / When to take a photo? Four rules, the same hour.
Senaryo: 30 kare/s, tek kamera. 20 ziyaret (8-60 s) + 60 sahte tespit (1-3 kare). Yalnizca standart kitaplik."""
import json, random
FPS, T = 30, 3600
def world(seed):
    r = random.Random(seed); ev = []; t = 20.0
    for i in range(20): d = r.uniform(8, 60); ev.append((t, t + d, i, True)); t += d + r.uniform(60, 120)
    for i in range(60): s = r.uniform(0, T - 1); ev.append((s, s + r.randint(1, 3) / FPS, 100 + i, False))
    return ev
class Every:                                   # her tespitte
    def __init__(s): s.cache = {}
    def hit(s, t, k): return True
class Interval(Every):                         # kamerada N saniyede bir
    def __init__(s, n=5): s.last = -1e9; s.n = n; s.cache = {}
    def hit(s, t, k):
        if t - s.last < s.n: return False
        s.last = t; return True
class CountNaive(Every):                       # 10 saniyede 3 kez, her karede sayar, sayinca sifirlar
    def hit(s, t, k):
        c = [x for x in s.cache.get(k, []) if t - x <= 10] + [t]; s.cache[k] = [] if len(c) >= 3 else c; return len(c) >= 3
class CountSpaced(Every):                      # ornekler 1 s arayla, nesne basina bir foto, eski nesne silinir
    def hit(s, t, k):
        for q in [q for q, v in s.cache.items() if t - v['seen'] > 30]: del s.cache[q]
        v = s.cache.setdefault(k, dict(n=0, last=-1e9, done=False, seen=t)); v['seen'] = t
        if t - v['last'] >= 1: v['n'] += 1; v['last'] = t
        if v['n'] < 3 or v['done']: return False
        v['done'] = True; return True
RULES = {'every': Every, 'interval': Interval, 'count_naive': CountNaive, 'count_spaced': CountSpaced}
def run(cls, ev):
    r = cls(); shots = []; F = []
    for a, b, k, ok in ev: F += [(f / FPS, k, ok, a) for f in range(int(a * FPS), int(b * FPS) + 1)]
    for t, k, ok, a in sorted(F):
        if r.hit(t, k): shots.append((t, k, ok, t - a))
    seen = {}
    for t, k, ok, d in shots:
        if ok: seen.setdefault(k, d)
    return dict(photos=len(shots), fake=sum(not s[2] for s in shots), visits=len(seen), first=sum(seen.values()) / max(1, len(seen)), left=len(r.cache))
if __name__ == '__main__':
    out = {}
    for n, c in RULES.items():
        q = [run(c, world(s)) for s in range(20)]; out[n] = {k: sum(x[k] for x in q) / len(q) for k in q[0]}; print(n, {k: round(v, 2) for k, v in out[n].items()})
    json.dump(out, open('foto_kural_sonuc.json', 'w'), indent=1)
