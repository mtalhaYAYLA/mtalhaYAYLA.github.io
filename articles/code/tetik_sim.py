"""Hareketli hat: pozlama suresinin karekod okumaya, yoklama gecikmesinin konuma etkisi."""
import numpy as np, cv2, json, time, threading, multiprocessing as mp
rng = np.random.default_rng(18); out = {}
def code(mod, blur, noise=5):
    """modul basina mod piksel; yatay harekette blur modul kadar iz. SS=8 ile alan ornekleme"""
    q = cv2.QRCodeEncoder_create().encode('LOT-%06d' % rng.integers(1e6)); q = q if q.ndim == 2 else q[..., 0]; SS = 8; q = np.pad(q, 4, constant_values=255)
    b = np.kron(q, np.ones((mod*SS, mod*SS), np.uint8)).astype(np.float32); b = np.roll(b, rng.integers(0, SS, 2), (0, 1)); k = max(1, int(round(blur*mod*SS)))
    b = cv2.blur(b, (k, 1)); im = cv2.resize(b, None, fx=1/SS, fy=1/SS, interpolation=cv2.INTER_AREA); im = cv2.GaussianBlur(im*.75+25, (0, 0), .7); return np.clip(im+rng.normal(0, noise, im.shape), 0, 255).astype(np.uint8)
def blur_test():
    d = cv2.QRCodeDetector(); out['kod'] = []
    for mod in (4, 6):
        for b in (0, .25, .5, .75, 1, 1.25, 1.5, 2):
            ok = sum(bool(d.detectAndDecode(code(mod, b))[0]) for _ in range(60)); out['kod'].append([mod, b, ok/60]); print('modul %d px, iz %.2f modul: okunan %.2f' % tuple(out['kod'][-1]))
def source(v, stop):
    """ayri surec: rastgele anlarda "sensor" zaman damgasini yazar"""
    r = np.random.default_rng(1)
    while not stop.value: time.sleep(r.uniform(.02, .05)); v.value = time.perf_counter()
def poll(period, busy, n=250):
    v, stop = mp.Value('d', 0.), mp.Value('b', 0); p = mp.Process(target=source, args=(v, stop)); p.start(); run = [1]
    def work():
        while run[0]: sum(i*i for i in range(20000))
    th = [threading.Thread(target=work) for _ in range(busy)]; [t.start() for t in th]; last, D = v.value, []
    while len(D) < n:
        x = v.value
        if x != last: D.append((time.perf_counter()-x)*1e3); last = x
        time.sleep(period)
    run[0] = 0; stop.value = 1; [t.join() for t in th]; p.join(); return D
if __name__ == '__main__':
    blur_test(); out['yoklama'] = []
    for per, busy in ((.001, 0), (.01, 0), (.01, 1), (.01, 3)):
        D = np.array(poll(per, busy)); out['yoklama'].append([per*1e3, busy]+[float(f) for f in (np.median(D), np.percentile(D, 99), D.max(), np.percentile(D, 99)-np.percentile(D, 1))]); print('yoklama %.0f ms, mesgul is parcacigi %d: ortanca %.2f p99 %.2f en cok %.2f yayilim %.2f ms' % tuple(out['yoklama'][-1]))
    json.dump(out, open('tetik_sonuc.json', 'w'))
