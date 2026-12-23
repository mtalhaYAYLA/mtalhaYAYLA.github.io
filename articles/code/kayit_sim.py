"""Goruntu hattinda kare kaydi: geri cagrida yazmak, sinirsiz kuyruk, sinirli kuyruk. JPEG suresi olculur, kuyruk simule edilir."""
import numpy as np, cv2, json, time, os, tempfile
from collections import deque
rng = np.random.default_rng(20); out = {}; cv2.setNumThreads(1)
im = cv2.GaussianBlur(rng.integers(0, 255, (1080, 1920, 3), np.uint8), (0, 0), 3); im = np.clip((im.astype(np.float32)-127)*4+127, 0, 255).astype(np.uint8); d = tempfile.mkdtemp(); T = []; K = []
for i in range(300):
    t = time.perf_counter(); c = im.copy(); K.append((time.perf_counter()-t)*1e3); t = time.perf_counter(); cv2.imwrite(f'{d}/{i%20}.jpg', c, [cv2.IMWRITE_JPEG_QUALITY, 90]); T.append((time.perf_counter()-t)*1e3)
sz = os.path.getsize(d+'/1.jpg')/1e6; [os.remove(f'{d}/{f}') for f in os.listdir(d)]; os.rmdir(d); T = np.array(T); MB = im.nbytes/1e6
out['jpeg'] = {'ortanca': float(np.median(T)), 'p99': float(np.percentile(T, 99)), 'kopya': float(np.median(K)), 'ham_MB': MB, 'jpg_MB': sz}; print(out['jpeg'])
CAMS, FPS, SEC = 8, 30, 60; frame = 1e3/FPS
def stall(t): return 2000. if 12e3 <= t < 12e3+frame else 0.       # olayin ortasinda disk 2 saniye durur
def demand(k): return 8 if 10*FPS <= k < 15*FPS else (1 if k % FPS == 0 else 0)   # 5 saniyelik olay: her kamerada her kare
def inline():
    t = 0.; late = []; lost = 0
    for k in range(SEC*FPS):
        a = k*frame; t = max(t, a); w = sum(rng.choice(T) for _ in range(demand(k))); w += stall(a); t += w; late.append(t-a)
    return late
def queued(cap):
    q = deque(); free = 0.; peak = drop = saved = 0; age = []
    for k in range(SEC*FPS+1):
        a = k*frame; free = max(free, a+stall(a)) if stall(a) else free
        while q and free <= a: s = max(free, q[0]); age.append(s-q.popleft()); free = s+rng.choice(T); saved += 1
        for _ in range(demand(k)):
            if cap and len(q) >= cap: drop += 1
            else: q.append(a)
        peak = max(peak, len(q))
    return peak, drop, saved, max(age), len(q)
l = np.array(inline()); out['satirici'] = {'p50': float(np.median(l)), 'enCok_sn': float(l.max()/1e3), 'geciken_pay': float((l > frame).mean()), 'seri': [float(x) for x in l[::15]], 'toparlanma_sn': float(np.flatnonzero(l > frame)[-1]/FPS)}; print({k: v for k, v in out['satirici'].items() if k != 'seri'})
tot = sum(demand(k) for k in range(SEC*FPS+1)); out['istek'] = tot; out['kuyruk'] = []
for cap in (0, 200, 100, 50, 20): p, dr, s, ag, left = queued(cap); out['kuyruk'].append([cap, p, p*MB, dr, s, ag/1e3, left]); print('kapasite %d: en uzun kuyruk %d (%.0f MB) atilan %d kaydedilen %d en uzun bekleme %.1f sn kalan %d' % tuple(out['kuyruk'][-1]))
json.dump(out, open('kayit_sonuc.json', 'w'))
