"""Kamera kalibrasyonu: RMS ile gercek dogruluk ayni sey mi? Sentetik satranc tahtasi, OpenCV calibrateCamera."""
import numpy as np, cv2, json
from multiprocessing import Pool
W, H = 1920, 1080; K = np.array([[1500., 0, 975], [0, 1500, 530], [0, 0, 1]]); DIST = np.array([-.22, .09, .0005, -.0004, 0]); C, R_, S = 9, 6, 30.
obj = np.zeros((C*R_, 3), np.float32); obj[:, :2] = np.mgrid[0:C, 0:R_].T.reshape(-1, 2)*S; mid = obj.mean(0)
def view(rng, tilt, spread, noise, z=(450, 900)):
    for _ in range(500):
        ax = rng.uniform(0, 2*np.pi); a = np.radians(rng.uniform(.6*tilt, tilt)) if tilt else np.radians(rng.normal(0, .5)); r = np.array([np.cos(ax), np.sin(ax), 0])*a; Z = rng.uniform(*z)
        c = np.array([rng.uniform(-1, 1)*spread*W/2*Z/1500, rng.uniform(-1, 1)*spread*H/2*Z/1500, Z]); R = cv2.Rodrigues(r)[0]; t = c-R@mid
        p = cv2.projectPoints(obj, r, t, K, DIST)[0].reshape(-1, 2)
        if (p > 5).all() and (p[:, 0] < W-5).all() and (p[:, 1] < H-5).all(): return (p+rng.normal(0, noise, p.shape)).astype(np.float32)
    return None
def held(rng, Kc, Dc):
    """gorulmemis duzlemde 200 mm uzunluk hatasi: kalibre kamera ile isin-duzlem kesisimi (duzlem pozu bilinen)"""
    e = []
    for _ in range(60):
        Z = rng.uniform(500, 900); a = np.radians(rng.uniform(20, 40)); ax = rng.uniform(0, 2*np.pi); R = cv2.Rodrigues(np.array([np.cos(ax), np.sin(ax), 0])*a)[0]
        cc = np.array([rng.uniform(-.55, .55)*W/2*Z/1500, rng.uniform(-.5, .5)*H/2*Z/1500, Z]); th = rng.uniform(0, np.pi); P = np.array([[-100*np.cos(th), -100*np.sin(th), 0], [100*np.cos(th), 100*np.sin(th), 0]])@R.T+cc
        p = cv2.projectPoints(P, np.zeros(3), np.zeros(3), K, DIST)[0]; u = cv2.undistortPoints(p, Kc, Dc).reshape(-1, 2); d = np.c_[u, np.ones(2)]; n = R[:, 2]; X = d*((n@cc)/(d@n))[:, None]; e.append(np.linalg.norm(X[0]-X[1])-200)
    return float(np.sqrt(np.mean(np.square(e))))
def run(a):
    name, tilt, spread, n, noise, seed = a; guess = name.startswith('tahmin'); K0 = np.array([[1400., 0, W/2], [0, 1400, H/2], [0, 0, 1]]) if guess else None; rng = np.random.default_rng(seed); im = [v for v in (view(rng, tilt, spread, noise) for _ in range(n)) if v is not None]
    rms, k, d, _, _, si, _, _ = cv2.calibrateCameraExtended([obj]*len(im), im, (W, H), K0, None, flags=cv2.CALIB_USE_INTRINSIC_GUESS if guess else 0); g = np.random.default_rng(9)
    return name, rms, k[0, 0]-1500, k[0, 2]-975, float(si[0, 0]), held(g, k, d)
if __name__ == '__main__':
    cv2.setNumThreads(1); J = []
    sets = [('duz', 0, .9, 15), ('az_egik', 10, .9, 15), ('egik_orta', 40, .15, 15), ('iyi', 40, .9, 15)]
    for n, t, s, k in sets: J += [(n, t, s, k, .2, i) for i in range(60)]
    for k in (4, 6, 10, 20, 40): J += [(f'n{k}', 40, .9, k, .2, 1000+i) for i in range(60)]
    for t in (2, 5, 15, 20, 30): J += [(f't{t}', t, .9, 15, .2, 2000+i) for i in range(60)]
    for n, t in (('tahmin0', 0), ('tahmin10', 10)): J += [(n, t, .9, 15, .2, i) for i in range(60)]  # odak uzakligi icin kaba baslangic: 1400
    with Pool(8) as p: res = p.map(run, J, 4)
    out = {}
    for n in dict.fromkeys(r[0] for r in res):
        q = np.array([r[1:] for r in res if r[0] == n]); out[n] = dict(rms=float(np.median(q[:, 0])), f=float(np.sqrt(np.mean(q[:, 1]**2))), fmed=float(np.median(abs(q[:, 1]))), cx=float(np.median(abs(q[:, 2]))), std=float(np.median(q[:, 3])), mm=float(np.median(q[:, 4])), rmsmax=float(q[:, 0].max()), sapan=int((abs(q[:, 1]) > 300).sum())); print(n, {k: round(v, 3) for k, v in out[n].items()})
    # duzlem ustunde yukseklik: h mm kalinlik, Z mm mesafe -> oransal hata h/(Z-h)
    json.dump(out, open('kalib_sonuc.json', 'w'))
