"""Kapi olayi durum makinesi: yanlis acilma/alarm orani. Teori + Monte Carlo. Yalnizca kapali kapi (gercek acilma yok)."""
import numpy as np, json
FPS, HOURS = 30, 200; N = FPS*3600*HOURS; rng = np.random.default_rng(42)
def runs(p, L):
    """Yanlis tespit serileri: ort. uzunluk L, kare basina oran p. L=1/(1-p) bagimsiz hatadir."""
    gap = L*(1-p)/p; n = int(N/(gap+L)*1.2)+100
    g = rng.geometric(1/gap, n); r = rng.geometric(1/L, n); s = np.cumsum(g+np.r_[0, r[:-1]]); k = s < N
    return s[k], r[k]
def openings(s, r, K, M):
    """K ardisik tespitte ac, M ardisik yoklukta kapat."""
    out = []; opened = False; last = -10**9
    for a, l in zip(s.tolist(), r.tolist()):
        if opened and a-last > M: opened = False
        if not opened and l >= K: opened = True; out.append(a+K-1)
        if opened: last = a+l-1
    return out
def alarms(t, win=30, cd=60, thr=2):
    q = []; last = -1e9; c = 0
    for f in t:
        x = f/FPS; q = [u for u in q if x-u <= win]+[x]
        if len(q) >= thr and x-last >= cd: c += 1; last = x
    return c
theory = lambda p, K: 3600*FPS*(1-p)*p**K/(1-p**K)
res = {}
for p in (.0001, .001, .01):
    for name, L in (('bagimsiz', 1/(1-p)), ('seri3', 3.), ('seri6', 6.)):
        s, r = runs(p, L); row = []
        for K in range(1, 16):
            o = openings(s, r, K, 15); row.append([K, len(o)/HOURS, alarms(o)/HOURS])
        res[f'{p}|{name}'] = row; print(p, name, 'oran=%.5f' % (r.sum()/N), [(k, round(a, 3), round(b, 3)) for k, a, b in row if k in (1, 2, 3, 5, 8, 10, 15)])
    print('  teori', [(K, float('%.3g' % theory(p, K))) for K in (1, 2, 3, 5)])
# acik kapida kacirilan tespit: M kare yoklukta yanlis kapanma/saat (seri hata)
kap = {}
for L in (1/(1-.05), 5.): 
    s, r = runs(.05, L); kap['%.2f' % L] = [[M, float((r >= M).sum()/HOURS)] for M in (1, 3, 5, 10, 15, 30, 45)]; print('kacirma %5, L', round(L, 2), kap['%.2f' % L])
json.dump(dict(acilma=res, kapanma=kap), open('kapi_sonuc.json', 'w'))
