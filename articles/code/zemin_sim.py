"""Ayak noktasindaki piksel hatasinin zemindeki karsiligi ve kameralar arasi esleme esigi."""
import numpy as np, json
rng = np.random.default_rng(7); H, W, HT = 4.0, 1280, 960; F = W/2/np.tan(np.radians(40)); PITCH = np.arctan(H/10)  # eksen 10 m'de zemine deger
R = np.array([[1, 0, 0], [0, -np.sin(PITCH), -np.cos(PITCH)], [0, np.cos(PITCH), -np.sin(PITCH)]])  # dunya(x sag,y ileri,z yukari)->kamera
def proj(P): c = (P-np.array([0, 0, H]))@R.T; return np.c_[F*c[:, 0]/c[:, 2]+W/2, F*c[:, 1]/c[:, 2]+HT/2]
def ground(uv):
    d = np.c_[(uv[:, 0]-W/2)/F, (uv[:, 1]-HT/2)/F, np.ones(len(uv))]@R; t = np.where(d[:, 2] < -1e-6, -H/np.minimum(d[:, 2], -1e-6), np.nan); return d[:, :2]*t[:, None]
def sample(d, s, n=100000, bias=0, x=0.): 
    uv = proj(np.array([[x, d, 0.]]))+rng.normal(0, s, (n, 2)); uv[:, 1] -= bias; return ground(uv)
def rob(e): return 1.4826*np.nanmedian(abs(e-np.nanmedian(e)))
def theo(d, s):
    a = np.arctan(H/d)-PITCH; return (H*H+d*d)/H*np.cos(a)**2*s/F
out = dict(F=F, err=[], bias=[], match=[])
print('odak %.0f px, egim %.1f derece' % (F, np.degrees(PITCH)))
for d in (4, 6, 8, 10, 12, 15, 20, 25, 30):
    e = sample(d, 5); v = (d, theo(d, 5), rob(e[:, 1]), rob(e[:, 0])); out['err'].append(v); print('d=%d derinlik teori %.3f sim %.3f yanal %.3f' % v)
for d in (6, 10, 15, 20):
    b = [float(np.nanmedian(sample(d, .01, 2000, bias=k)[:, 1])-d) for k in (10, 20, 40)]; out['bias'].append((d, *b)); print('ayak kapali d', d, np.round(b, 2))
# Karsilikli iki kamera, aralari 30 m. Ayni kisi / 1 m yandaki kisi
def cov(d): e = sample(d, 5, 20000); e = e[np.isfinite(e).all(1)]; return np.diag([rob(e[:, 0])**2, rob(e[:, 1])**2])
for d in (15, 20, 24):
    A = sample(d, 5); mk = lambda dx, dy: (lambda q: np.c_[-q[:, 0]+0, 30-q[:, 1]])(sample(30-d-dy, 5, x=-dx))
    S = np.linalg.inv(cov(d)+cov(30-d)); row = dict(d=d, sabit=[], mah=None)
    same = A-mk(0, 0); near = A-mk(1.0, 0); neary = A-mk(0, 1.0)
    for T in (.25, .5, .75, 1, 1.35, 1.5, 2): row['sabit'].append((T, *[float(np.nanmean(np.hypot(*q.T) < T)) for q in (same, near, neary)]))
    row['mah'] = [float(np.nanmean(np.einsum('ij,jk,ik->i', q, S, q) < 5.991)) for q in (same, near, neary)]
    out['match'].append(row); print(d, [tuple(round(z, 3) for z in r) for r in row['sabit']], 'mahalanobis %95', np.round(row['mah'], 3))
json.dump(out, open('zemin_sonuc.json', 'w'))
