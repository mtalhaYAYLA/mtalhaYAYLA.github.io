"""Olculen batch sureleriyle (g_*.csv) canli kamera kuyrugu. Sure, olculen ortalamalarin arasi dogrusal doldurularak bulunur. Kullanim: kuyruk_sim.py <csv klasoru>"""
import numpy as np, json, sys
from multiprocessing import Pool
B = (1, 2, 4, 8, 16, 32); DIR = sys.argv[1]; M = {}
for b in B: d = np.loadtxt(f'{DIR}/g_{b}.csv', delimiter=','); M[b] = d[d[:, 2] == b][:, :2]
mean = np.array([M[b][:, 1].mean() for b in B]); A = np.c_[np.ones(6), B]; c = np.linalg.lstsq(A/mean[:, None], np.ones(6), rcond=None)[0]
resid = np.concatenate([M[b][:, 1]/M[b][:, 1].mean() for b in B[:5]])
def sim(a):
    N, bmax, T, seed = a; rng = np.random.default_rng(seed); dur = 20.; per = 1/30; ph = rng.uniform(0, per, N)
    t = (np.arange(int(dur*30))[:, None]*per+ph+rng.normal(0, .002, (int(dur*30), N))).ravel(); t.sort(); n = len(t); i = 0; free = 0.; L = np.empty(n); bs = []
    r = rng.choice(resid, n)
    while i < n:
        full = t[i+bmax-1] if i+bmax <= n else np.inf; go = max(free, min(full, t[i]+T)); j = min(np.searchsorted(t, go, 'right'), i+bmax); j = max(j, i+1)
        free = go+np.interp(j-i, B, mean)*r[i]/1e3; L[i:j] = free-t[i:j]; bs.append(j-i); i = j
        if free-t[min(i, n-1)] > 5: return N, bmax, T, None, None, float(np.mean(bs))
    L = L[n//5:]*1e3; return N, bmax, T, float(np.median(L)), float(np.percentile(L, 99)), float(np.mean(bs))
if __name__ == '__main__':
    out = dict(sabit=c.tolist(), batch=[[b, len(M[b]), float(M[b][:, 1].mean())]+[float(v) for v in np.percentile(M[b][:, 1], [50, 95, 99])] for b in B]); print('S(b)=%.3f+%.4f b ms' % tuple(c), 'sinir', 1000/c[1], 'hata %', np.round((A@c/mean-1)*100, 1))
    J = [(N, b, T, 1) for b, T in ((1, 0), (32, 0), (32, .005), (32, .04)) for N in (10, 30, 60, 75, 80, 90, 120, 160, 200, 220, 230, 240, 245)]
    with Pool(8) as p: R = p.map(sim, J, 1)
    for r in R: print('N %d bmax %d T %.3f p50 %s p99 %s ortalama batch %.1f' % (*r[:3], r[3] and round(r[3], 2), r[4] and round(r[4], 2), r[5]))
    out['kuyruk'] = R; json.dump(out, open('kuyruk_sonuc.json', 'w'))
