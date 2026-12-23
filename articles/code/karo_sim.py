"""Buyuk goruntuyu parcalara bolmek: ortusme, maliyet, yinelenen kutular ve kucultmenin ince cizige etkisi."""
import numpy as np, cv2, json, math
rng = np.random.default_rng(15); W, H, T = 5472, 3648, 640; out = {}
def starts(size, tile, stride): return sorted({min(i*stride, size-tile) for i in range(math.ceil((size-tile)/stride)+1)})
def tiles(s): return np.array([(x, y, x+T, y+T) for y in starts(H, T, s) for x in starts(W, T, s)], float)
def inter(b, t): return np.stack([np.maximum(b[0], t[:, 0]), np.maximum(b[1], t[:, 1]), np.minimum(b[2], t[:, 2]), np.minimum(b[3], t[:, 3])], 1)
def area(b): return np.clip(b[..., 2]-b[..., 0], 0, None)*np.clip(b[..., 3]-b[..., 1], 0, None)
def merge(b, how, th=.5):
    """buyukten kucuge; ortusme esigi asan kutuyu at"""
    b = b[np.argsort(-area(b))]; keep = []
    for x in b:
        if all(area(inter(x, k[None]))[0]/((area(x)+area(k)-area(inter(x, k[None]))[0]) if how == 'iou' else min(area(x), area(k))) < th for k in keep): keep.append(x)
    return keep
out['karo'] = []
for s in (640, 480, 320):
    t = tiles(s)
    for L in (50, 100, 160, 320, 480):
        full = vis = 0; ni = ns = 0; N = 1500
        for _ in range(N):
            x, y = rng.uniform(0, W-L), rng.uniform(0, H-L); b = np.array([x, y, x+L, y+L]); c = inter(b, t); f = area(c)/L**2; full += f.max() > .9999; vis += f.max()
            d = c[f >= .25]; ni += len(merge(d, 'iou')); ns += len(merge(d, 'ios'))
        out['karo'].append([s, len(t), L, full/N, vis/N, ni/N, ns/N]); print('adim %d (%d parca) nesne %d: tam goren %.3f en iyi gorunen pay %.3f kutu/nesne IoU %.2f IoS %.2f' % tuple(out['karo'][-1]))
# ince cizik: 5472 genislikten farkli boylara kucult, kontrasti ve gurultuye oranini olc
out['kucult'] = []
for w in (1, 2, 4, 8):
    base = np.full((1368, 1368), 100, np.float32); yy, xx = np.mgrid[:1368, :1368]; d = np.abs((xx-684)*math.cos(.3)+(yy-684)*math.sin(.3)); base += 60*np.clip(w/2+.5-d, 0, min(1, w))
    base += rng.normal(0, 6, base.shape).astype(np.float32); row = [w]
    for target in (5472, 2560, 1280, 640):
        k = target/W; im = base if k == 1 else cv2.resize(base, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); yy2, xx2 = np.mgrid[:im.shape[0], :im.shape[1]]; q = 684*k; dd = np.abs((xx2-q)*math.cos(.3)+(yy2-q)*math.sin(.3))
        row.append(float(im[dd < .5].mean()-im[dd > 12*k+2].mean()))
    out['kucult'].append(row); print('cizik %d px: kontrast 5472/2560/1280/640 = %.1f %.1f %.1f %.1f' % tuple(row))
json.dump(out, open('karo_sonuc.json', 'w'))
