"""Kenar yeri: Canny pikseli, gradyan parabolu, dogru uydurma ve cornerSubPix'in duz kenardaki davranisi."""
import numpy as np, cv2, json
rng = np.random.default_rng(19); n, SS = 200, 16; out = {}
def strip(x0, w, ang, noise, sig=1.0):
    """koyu zeminde acik serit; sol kenar x0 (satir ortasinda), genislik w; alan ornekleme"""
    t = np.tan(ang); u = (np.arange(n*SS)+.5)/SS-.5; rows = np.arange(n)
    f = lambda e: np.clip((u[None]-e[:, None])*SS+.5, 0, 1)
    hi = f(x0+t*(rows-n/2))-f(x0+w/np.cos(ang)+t*(rows-n/2)); im = hi.reshape(n, n, SS).mean(2).astype(np.float32)
    return np.clip(cv2.GaussianBlur(40+160*im, (0, 0), sig)+rng.normal(0, noise, (n, n)), 0, 255).astype(np.uint8)
def rowedge(g, lo, hi, sub):
    k = lo+np.argmax(g[:, lo:hi], 1); r = np.arange(len(g)); a, b, c = g[r, k-1], g[r, k], g[r, k+1]; d = a-2*b+c
    return k+(np.where(np.abs(d) > 1e-6, .5*(a-c)/np.where(np.abs(d) > 1e-6, d, 1), 0) if sub else 0)
def line(x):
    y = np.arange(len(x))-n/2; m = np.ones(len(x), bool)
    for _ in range(3): p = np.polyfit(y[m], x[m], 1); e = np.abs(x-np.polyval(p, y)); m = e < 3*max(np.median(e), .02)
    return p
out['tablo'] = []
for noise in (1, 4, 10):
    E = {k: [] for k in ('canny', 'canny+dogru', 'parabol', 'parabol+dogru')}
    for _ in range(120):
        x0, w, a = rng.uniform(50, 60), rng.uniform(70, 80), rng.uniform(-.03, .03); im = strip(x0, w, a, noise); sm = cv2.GaussianBlur(im, (0, 0), 1.0); g = cv2.Sobel(sm, cv2.CV_32F, 1, 0, ksize=3); c = cv2.Canny(sm, 40, 100); mid = 95
        L, R = g, -g; r = np.arange(30, n-30)
        cl = np.array([np.flatnonzero(c[i, 30:mid])[0]+30 if c[i, 30:mid].any() else np.nan for i in range(n)]); cr = np.array([np.flatnonzero(c[i, mid:180])[-1]+mid if c[i, mid:180].any() else np.nan for i in range(n)]); ok = ~np.isnan(cl+cr); cl, cr = np.where(ok, cl, np.nanmedian(cl)), np.where(ok, cr, np.nanmedian(cr))
        pl, pr = rowedge(L, 30, mid, 1), rowedge(R, mid, 180, 1); k = np.cos(a)
        E['canny'] += list(((cr-cl)*k-w)[r][::20]); E['parabol'] += list(((pr-pl)*k-w)[r][::20])
        for nm, (l, q) in {'canny+dogru': (cl, cr), 'parabol+dogru': (pl, pr)}.items(): A, B = line(l), line(q); E[nm].append((B[1]-A[1])*np.cos(np.arctan((A[0]+B[0])/2))-w)
    for k, v in E.items(): v = np.array(v); out['tablo'].append([noise, k, float(v.mean()), float(v.std()), float(np.sqrt((v**2).mean())), float(np.percentile(np.abs(v), 95))]); print('gurultu %d %-14s yanlilik %+.3f std %.3f rms %.3f p95 %.3f px' % tuple(out['tablo'][-1]))
# cornerSubPix duz kenarda: baslangic noktasi kenar boyunca kayar mi
al, ac, co = [], [], []
for _ in range(120):
    a = rng.uniform(-.03, .03); x0 = rng.uniform(50, 60); im = strip(x0, 75, a, 4); y = np.arange(40, 160, 10); x = x0+np.tan(a)*(y-n/2); p0 = np.stack([np.round(x), y], 1).astype(np.float32)
    p = cv2.cornerSubPix(im, p0.reshape(-1, 1, 2).copy(), (5, 5), (-1, -1), (3, 40, .001))[:, 0]; al += list(p[:, 1]-y); ac += list((p[:, 0]-(x0+np.tan(a)*(p[:, 1]-n/2)))*np.cos(a))
out['cornerSubPix'] = {'boyunca_std': float(np.std(al)), 'boyunca_p95': float(np.percentile(np.abs(al), 95)), 'dik_rms': float(np.sqrt(np.mean(np.square(ac)))), 'dik_yanlilik': float(np.mean(ac))}; print(out['cornerSubPix'])
json.dump(out, open('altpiksel_sonuc.json', 'w'))
