"""Poz noktalarindan hiz: piksel hizi, govde boyuna bolunmus hiz, titresim tabani ve kare hizi."""
import numpy as np, json
rng = np.random.default_rng(4); F, HC, FPS = 1100., 3.0, 30; out = {}
# el hizi v (m/s), govde 0.5 m; uzaklik d. Goruntude: px = F*L/d
D = [3, 5, 8, 12, 16]; T = .5; sig = 3.0
def series(v, d, fps, n=4000, k=1, sig=sig, rho=0.):
    st = v/fps*k*F/d; e = rng.normal(0, sig, (n, 2, 2)); torso = F*T/d+rng.normal(0, sig*np.sqrt(2), n); dx = np.hypot(st+e[:, 0, 0]-e[:, 1, 0], e[:, 0, 1]-e[:, 1, 1]); return dx, dx/torso*T*fps/k
out['uzaklik'] = [(d, 1.0/FPS*F/d, float(series(1., d, FPS)[0].mean()), float(np.median(series(1., d, FPS)[1])), float(np.median(series(0., d, FPS)[1]))) for d in D]
for r in out['uzaklik']: print('d %d m: gercek px/kare %.2f olculen px/kare %.2f normalize hiz %.2f duran kisi gorunen hiz %.2f m/s' % r)
# taban: duran nokta icin E|d| = sig*sqrt(pi) px; pencere k ile 1/k azalir
out['pencere'] = [[d, k, float(sig*np.sqrt(np.pi)*d/F*FPS/k), float(series(0., d, FPS, 20000, k)[1].mean()), float(series(1., d, FPS, 20000, k)[1].mean())] for d in (5, 12) for k in (1, 3, 5, 10, 15)]
for r in out['pencere']: print('d %d k %d teori taban %.3f sim %.3f 1 m/s icin %.3f' % tuple(r))
# siniflandirma: esik 5 m'de ogrenildi, baska uzakliklarda dene. yavas 0.3, hizli 1.5 m/s, pencere 5
def feats(d, k, fps=FPS, n=6000):
    v = np.r_[np.abs(rng.normal(.3, .12, n)), np.abs(rng.normal(1.5, .35, n))]; st = v*k/fps*F/d; e = rng.normal(0, sig, (2*n, 4)); dx = np.hypot(st+e[:, 0]-e[:, 1], e[:, 2]-e[:, 3]); to = F*T/d+rng.normal(0, sig*1.414, 2*n); y = np.r_[np.zeros(n), np.ones(n)]; return dx, dx/to, dx/to*fps/k, y
def best(x, y): t = np.quantile(x, np.linspace(.01, .99, 199)); return t[np.argmax([((x > a) == y).mean() for a in t])]
k = 5; tr = feats(5, k); th = [best(tr[i], tr[3]) for i in range(3)]; out['transfer'] = []
for d in D: f = feats(d, k); out['transfer'].append([d]+[float(((f[i] > th[i]) == f[3]).mean()) for i in range(2)]); print('esik 5 m, test %d m: piksel %.3f normalize %.3f' % tuple(out['transfer'][-1]))
out['fps'] = []
for fps in (30, 25, 15, 10): f = feats(5, k, fps); out['fps'].append([fps]+[float(((f[i] > th[i]) == f[3]).mean()) for i in (0, 1, 2)]); print('fps %d piksel %.3f normalize %.3f normalize+zaman %.3f' % tuple(out['fps'][-1]))
json.dump(out, open('poz_sonuc.json', 'w'))
