"""Egitim/test sizintisi. (1) gercek video karelerinde dHash, (2) sentetik zaman serisinde siniflandirma."""
import numpy as np, json, glob, sys
from PIL import Image
from sklearn.neighbors import KNeighborsClassifier
from sklearn.ensemble import RandomForestClassifier
rng = np.random.default_rng(3); out = {}
fs = sorted(glob.glob(sys.argv[1]+'/*.jpg')); H = []
for f in fs: a = np.asarray(Image.open(f).convert('L').resize((9, 8), Image.LANCZOS)).astype(int); H.append((a[:, 1:] > a[:, :-1]).ravel())
H = np.array(H); n = len(H); D = (H[:, None] != H[None]).sum(2); print('kare', n)
out['uzaklik'] = [(k, float(np.median(np.diagonal(D, k))), float((np.diagonal(D, k) <= 5).mean())) for k in (1, 5, 15, 30, 60, 150, 300, 600)]; print('kare farki, ortanca hamming, <=5 orani', out['uzaklik'])
def rate(val, tr): return float((D[np.ix_(val, tr)].min(1) <= 5).mean())
r = []
for step in (1, 5, 15, 30):
    idx = np.arange(0, n, step); q = []
    for _ in range(20): p = rng.permutation(idx); c = len(p)//5; q.append(rate(p[:c], p[c:]))
    c = int(len(idx)*.8); r.append((step, float(np.mean(q)), rate(idx[c:], idx[:c]))); print('ornekleme', step, 'rastgele %.3f zaman blogu %.3f' % r[-1][1:])
out['kopya'] = r
# (2) her kisi: kendine ozgu gorunum + sinif isareti + zamanla iliskili gurultu
def data(P, rng, dim=51, T=60, sig=.8, who=1.2, rho=.95):
    mu = CM*sig; X = []; y = []; g = []
    for p in range(P):
        for c in range(3):
            b = rng.normal(0, who, dim); e = rng.normal(0, 1, dim)
            for t in range(T): e = rho*e+np.sqrt(1-rho**2)*rng.normal(0, 1, dim); X.append(mu[c]+b+e*.6); y.append(c); g.append(p)
    return np.array(X), np.array(y), np.array(g)
grp = np.arange(n)
def find(i):
    while grp[i] != i: grp[i] = grp[grp[i]]; i = grp[i]
    return i
for i, j in zip(*np.nonzero(np.triu(D <= 5, 1))): grp[find(j)] = find(i)
_, sz = np.unique([find(i) for i in range(n)], return_counts=True); out['grup'] = [len(sz), int(sz.max())]; print('dHash grubu', len(sz), 'en buyuk', sz.max())
out['tarama'] = []
for who in (0, .3, .6, .9, 1.2):
    q = []
    for rep in range(5):
        R = np.random.default_rng(100+rep); CM = R.normal(0, .35, (3, 51)); X, y, g = data(20, R, who=who); Xn, yn, _ = data(40, R, who=who); mk = lambda: RandomForestClassifier(80, n_jobs=8, random_state=0)
        i = R.permutation(len(X)); c = len(i)//5; a = mk().fit(X[i[c:]], y[i[c:]]).score(X[i[:c]], y[i[:c]]); v = np.isin(g, R.permutation(20)[:4]); m = mk().fit(X[~v], y[~v]); q.append((a, m.score(X[v], y[v]), m.score(Xn, yn)))
    q = np.array(q).mean(0).tolist(); out['tarama'].append((who, *q)); print('kisi etkisi', who, 'rastgele/kisi bazli/yeni', np.round(q, 3))
json.dump(out, open('sizinti_sonuc.json', 'w'))
