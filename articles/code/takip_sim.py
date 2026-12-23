"""Optik akisla kutu tasima: ileri-geri guveni kutunun nesnede oldugunu soyler mi? Gercek karelerin ustunde konumu bilinen bir nesne.
Kullanim: takip_sim.py <960x540 kare klasoru>"""
import numpy as np, cv2, json, glob, sys
from multiprocessing import Pool
FS = sorted(glob.glob(sys.argv[1]+'/*.jpg')); LK = dict(winSize=(21, 21), maxLevel=3, criteria=(3, 30, .01)); N = 60
def iou(a, b): x = max(0, min(a[2], b[2])-max(a[0], b[0])); y = max(0, min(a[3], b[3])-max(a[1], b[1])); i = x*y; return i/((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-i)
def step(g0, g1, box):
    x0, y0, x1, y1 = [int(round(v)) for v in box]; H, W = g0.shape; m = np.zeros_like(g0); m[max(0, y0):y1, max(0, x0):x1] = 255
    p = cv2.goodFeaturesToTrack(g0, 80, .01, 4, mask=m)
    if p is None or len(p) < 6: return None
    q, s, _ = cv2.calcOpticalFlowPyrLK(g0, g1, p, None, **LK); r, s2, _ = cv2.calcOpticalFlowPyrLK(g1, g0, q, None, **LK); fb = np.linalg.norm((p-r).reshape(-1, 2), axis=1); ok = (s.ravel() == 1) & (s2.ravel() == 1) & (fb < 1)
    if ok.sum() < 6: return None
    P, Q = p.reshape(-1, 2)[ok], q.reshape(-1, 2)[ok]; d = np.median(Q-P, 0); i, j = np.triu_indices(len(P), 1); a = np.linalg.norm(P[i]-P[j], axis=1); k = a > 5; sc = np.median(np.linalg.norm(Q[i]-Q[j], axis=1)[k]/a[k]) if k.any() else 1
    c = np.array([(box[0]+box[2])/2, (box[1]+box[3])/2])+d; w, h = (box[2]-box[0])/2*sc, (box[3]-box[1])/2*sc; return [c[0]-w, c[1]-h, c[0]+w, c[1]+h], float(ok.mean())
def patch(g, b): 
    x0, y0, x1, y1 = [int(round(v)) for v in b]; c = g[max(0, y0):y1, max(0, x0):x1]; return cv2.resize(c, (48, 48), interpolation=cv2.INTER_AREA).astype(float) if c.size and min(c.shape) > 3 else np.zeros((48, 48))
def ncc(a, b): a, b = a-a.mean(), b-b.mean(); return float((a*b).sum()/(np.sqrt((a*a).sum()*(b*b).sum())+1e-9))
def run(seed):
    rng = np.random.default_rng(seed); s0 = int(rng.integers(0, len(FS)-N-1)); src = cv2.imread(FS[int(rng.integers(len(FS)))], 0); w, h = int(rng.integers(60, 130)), int(rng.integers(60, 130)); x, y = int(rng.integers(0, 960-w)), int(rng.integers(150, 540-h)); obj = src[y:y+h, x:x+w]
    c = np.array([rng.uniform(250, 710), rng.uniform(200, 380)]); v = rng.normal(0, 2.5, 2); z = rng.uniform(-.008, .008); rot = rng.uniform(-1.2, 1.2); gain = rng.uniform(-.004, .004); yy, xx = np.mgrid[-1:1:h*1j, -1:1:w*1j]; al = ((xx**2+yy**2) < 1).astype(np.float32); out = []; G = None
    for t in range(N):
        bg = cv2.imread(FS[s0+t], 0).astype(np.float32); s = np.exp(z*t); cc = c+v*t; M = cv2.getRotationMatrix2D((w/2, h/2), rot*t, s); M[:, 2] += cc-[w/2, h/2]; o = cv2.warpAffine(obj.astype(np.float32)*(1+gain*t), M, (960, 540)); a = cv2.warpAffine(al, M, (960, 540)); g = np.clip(bg*(1-a)+o*a, 0, 255).astype(np.uint8); ys, xs = np.nonzero(a > .5)
        if len(xs) < 400 or xs.min() < 3 or ys.min() < 3 or xs.max() > 956 or ys.max() > 536: break
        gt = [xs.min(), ys.min(), xs.max()+1, ys.max()+1]
        if t == 0: box = [float(q) for q in gt]; ref = patch(g, box); conf = 1.
        else:
            r = step(G, g, box)
            if r is None: break
            box, conf = r
        out.append((t, iou(box, gt), conf, ncc(patch(g, box), ref), ncc(patch(g, gt), ref))); G = g
    return out
if __name__ == '__main__':
    cv2.setNumThreads(1)
    with Pool(12) as p: R = [r for r in p.map(run, range(300), 5) if len(r) > 20]
    A = np.array([(i, *x) for i, r in enumerate(R) for x in r if x[0] > 0]); I, F, C = A[:, 2], A[:, 3], A[:, 4]; bad = I < .5; out = dict(dizi=len(R), kare=len(A), kotu=float(bad.mean())); print(out)
    out['zaman'] = [[t]+[float(np.median(A[A[:, 1] == t, k])) for k in (2, 3, 4)]+[float(np.percentile(A[A[:, 1] == t, 2], 10)), float((A[A[:, 1] == t, 2] < .5).mean())] for t in (1, 5, 10, 20, 30, 40, 50, 59)]
    for r in out['zaman']: print('kare %d IoU %.2f ileri-geri %.2f NCC %.2f IoU p10 %.2f kotu oran %.2f' % tuple(r))
    def auc(s): o = np.argsort(np.argsort(s)); n1 = (~bad).sum(); return float((o[~bad].sum()-n1*(n1-1)/2)/(n1*bad.sum()))
    out['auc'] = dict(fb=auc(F), ncc=auc(C), ort=auc(F*np.clip(C, 0, 1))); print('AUC', out['auc'], 'kotu karelerde ileri-geri ortanca', float(np.median(F[bad]))); out['fb_kotu'] = float(np.median(F[bad]))
    # kontrol: dizi ilerledikce hem hata artar hem NCC duser. Yalnizca kare sirasina bakmak ne kadar iyi? Ayni sirada olcu ayirt ediyor mu?
    T = A[:, 1]; out['auc']['sira'] = auc(-T+1e-6*np.random.default_rng(0).random(len(T)))
    def within(s):
        v, w = [], []
        for u in range(1, N):
            m = T == u; b = bad[m]
            if 10 < b.sum() < m.sum()-10: o = np.argsort(np.argsort(s[m])); n1 = (~b).sum(); v.append((o[~b].sum()-n1*(n1-1)/2)/(n1*b.sum())); w.append(m.sum())
        return float(np.average(v, weights=w))
    out['auc_ayni_sira'] = dict(fb=within(F+1e-9*np.random.default_rng(1).random(len(F))), ncc=within(C)); print('ayni kare sirasinda AUC', out['auc_ayni_sira'], 'yalniz sira', out['auc']['sira'])
    out['ilkN'] = [[n, int((T <= n).sum()), float(bad[T <= n].mean()), float((~bad[T <= n]).sum()/(~bad).sum())] for n in (8, 15, 18, 20)]; print('ilk N kare', out['ilkN'])
    out['kural'] = []
    for name, f in (('yok', lambda r: True), ('fb80', lambda r: r[2] > .8), ('ncc50', lambda r: r[3] > .5), ('ncc60', lambda r: r[3] > .6), ('ncc70', lambda r: r[3] > .7), ('ncc80', lambda r: r[3] > .8)):
        k = []; good = 0
        for r in R:
            for x in r[1:]:
                if not f(x): break
                k.append(x[1])
        good = sum(x[1] >= .5 for r in R for x in r[1:]); k = np.array(k); out['kural'].append([name, len(k), float((k < .5).mean()), float((k >= .5).sum()/good), len(k)/len(R)]); print('%s kare %d kotu etiket %.3f korunan iyi %.3f zincir %.1f' % tuple(out['kural'][-1]))
    ex = max(R, key=lambda r: (np.mean([x[2] for x in r[-10:]]) if r[-1][1] < .2 and len(r) == N else 0)); out['ornek'] = ex; print([(x[0], round(x[1], 2), round(x[2], 2), round(x[3], 2)) for x in ex[::8]]); json.dump(out, open('takip_sonuc.json', 'w'))
