"""ArUco: pozlama, isaret boyu ve sahnedeki isik farki. Sentetik goruntu, gercek OpenCV algilayicisi."""
import numpy as np, cv2, json
rng = np.random.default_rng(14); D = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
det = cv2.aruco.ArucoDetector(D, cv2.aruco.DetectorParameters()); SS = 8; WHITE, BLACK, FULL, READ = .90, .04, 10000., 12.
def scene(px, ident):
    """isaret kenari px piksel; 8 kat orneklenmis, dondurulmus. dogrusal yansitma ve gercek koseler"""
    n = int(px*2.4); m = cv2.aruco.generateImageMarker(D, ident, 6*SS*4).astype(np.float32)/255; k = m.shape[0]
    a = rng.uniform(-20, 20)*np.pi/180; s = px*SS/k; c = n*SS/2+rng.uniform(-SS, SS, 2); R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])*s
    M = np.c_[R, c-R@[k/2, k/2]]; big = cv2.warpAffine(m, M, (n*SS, n*SS), flags=cv2.INTER_LINEAR, borderValue=1)
    im = cv2.resize(big, (n, n), interpolation=cv2.INTER_AREA); q = ((np.array([[0, 0], [k, 0], [k, k], [0, k]])-.5)@R.T+M[:, 2]+.5)/SS-.5
    return BLACK+(WHITE-BLACK)*im, q
def expose(r, e):
    """mercek bulanikligi + %4 yayilan isik, foton ve okuma gurultusu, doyma, 8 bit"""
    b = .96*cv2.GaussianBlur(r, (0, 0), .8)+.04*cv2.GaussianBlur(r, (0, 0), 12); el = rng.poisson(np.clip(b*e*FULL, 0, 1e7))+rng.normal(0, READ, r.shape)
    return np.clip(np.clip(el, 0, FULL)/FULL*255, 0, 255).round().astype(np.uint8)
def find(im, ident, q):
    c, ids, _ = det.detectMarkers(im)
    if ids is None or ident not in ids.ravel(): return None
    p = c[list(ids.ravel()).index(ident)].reshape(-1, 1, 2).astype(np.float32); w = max(2, int(im.shape[0]/2.4/6*.7))
    p = cv2.cornerSubPix(im, p, (w, w), (-1, -1), (3, 50, .001)); return float(np.linalg.norm(p[:, 0]-q, axis=1).mean())
if __name__ == '__main__':
    out = {'poz': []}; E = [.003, .01, .03, .1, .3, 1, 2, 4, 8, 12, 16, 20, 24]
    for px in (18, 30, 60):
        for e in E:
            r = []
            for _ in range(80): i = int(rng.integers(50)); s, q = scene(px, i); r.append(find(expose(s, e), i, q))
            ok = [x for x in r if x is not None]; out['poz'].append([px, e, len(ok)/80, float(np.median(ok)) if len(ok) > 7 else None]); print('kenar %d px, poz %g: bulunan %.2f kose hatasi %s' % tuple(out['poz'][-1]))
    # sahnenin bir ucu digerinden 200 kat aydinlik; tek poz mu, uc poz birlesimi mi
    L = np.geomspace(.1, 20, 400); P = {}; T = [(L[k], *scene(30, k % 50), k % 50) for k in range(400)]
    for e in np.geomspace(.01, 10, 13): P[round(float(e), 4)] = np.array([find(expose(s, l*e), i, q) is not None for l, s, q, i in T])
    k = list(P); one = max(k, key=lambda a: P[a].mean()); two = max(((a, b) for a in k for b in k if a < b), key=lambda t: (P[t[0]] | P[t[1]]).mean())
    out['sahne'] = {'pozlar': [[a, float(P[a].mean())] for a in k], 'tek': [one, float(P[one].mean())], 'iki': [list(two), float((P[two[0]] | P[two[1]]).mean())]}; print(out['sahne'])
    json.dump(out, open('aruco_sonuc.json', 'w'))
