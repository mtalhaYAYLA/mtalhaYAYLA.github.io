"""Uzun kosu: bir bellek sizintisini gormek icin ne kadar beklemek gerekir? Sentetik bellek kaydi, uc karar kurali."""
import numpy as np, json
rng = np.random.default_rng(21); DT = 5.; N = 400; LIM = 10.; out = {}
def trace(hours, leak, n):
    """MB: isinma (tau 10 dk, 300 MB) + ayirici gurultusu (AR1, tau 5 dk, 15 MB) + sizinti (MB/saat)"""
    m = int(hours*3600/DT); t = np.arange(m)*DT/3600; a = np.exp(-DT/300); e = rng.normal(0, 15*np.sqrt(1-a*a), (n, m)); x = np.empty((n, m)); x[:, 0] = rng.normal(0, 15, n)
    for i in range(1, m): x[:, i] = a*x[:, i-1]+e[:, i]
    return t, 4000+300*(1-np.exp(-t*6))+leak*t+x+rng.normal(0, 3, (n, m))
def slope(t, x): tc = t-t.mean(); b = (x-x.mean(1, keepdims=True))@tc/(tc@tc); r = x-x.mean(1, keepdims=True)-b[:, None]*tc; return b, np.sqrt((r**2).sum(1)/(len(t)-2)/(tc@tc))
def decide(t, x):
    b, s = slope(t, x); r = {'uc': x[:, -1]-x[:, 0] > 50, 'ols': b/s > 1.645}
    k = t >= min(1., t[-1]/2); tt, xx = t[k], x[:, k]; nb = min(12, max(4, int((tt[-1]-tt[0])/.25))); c = np.array_split(np.arange(len(tt)), nb); T = np.array([tt[i].mean() for i in c]); X = np.stack([xx[:, i].mean(1) for i in c], 1)
    b2, s2 = slope(T, X); q = {2: 2.92, 3: 2.353, 4: 2.132, 5: 2.015, 6: 1.943, 7: 1.895, 8: 1.86, 9: 1.833, 10: 1.812}[nb-2]; r['blok'] = b2/s2 > q; b3, s3 = slope(tt, xx); r['ols2'] = b3/s3 > 1.645; r['uc2'] = xx[:, -1]-xx[:, 0] > 50
    lo, hi = b2-q*s2, b2+q*s2; r['gecti'] = hi < LIM; r['kaldi'] = lo > LIM; return r, b2
out['guc'] = []
for h in (.25, 1, 2, 4, 8, 12):
    for L in (0, 5, 20, 100):
        t, x = trace(h, L, N); r, b = decide(t, x); out['guc'].append([h, L]+[float(r[k].mean()) for k in ('uc', 'ols', 'uc2', 'ols2', 'blok', 'gecti', 'kaldi')]+[float(np.percentile(b, 5)), float(np.percentile(b, 95))]); print('%.2f saat, sizinti %d MB/saat: son-ilk %.2f ols %.2f | isinmasiz: son-ilk %.2f ols %.2f blok %.2f | sinir 10: GECTI %.2f KALDI %.2f (egim %%5-%%95: %.0f..%.0f)' % tuple(out['guc'][-1]))
t, x = trace(4, 20, 1); out['ornek'] = [[float(a), float(b)] for a, b in zip(t[::24], x[0, ::24])]
json.dump(out, open('dayaniklilik_sonuc.json', 'w'))
