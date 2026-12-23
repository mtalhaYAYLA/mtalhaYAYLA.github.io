"""PTZ taramasi: 0/360 gecisi, adim plani ve kapsama. Kamera gerekmez."""
import numpy as np, json
# 1) min/max sinirlari: butun tam sayi (start, end) ciftleri
a, b = np.meshgrid(np.arange(360), np.arange(360)); m = a != b; want = (b-a) % 360; got = np.abs(b-a)
print('min/max yanlis yay orani %.3f' % (want[m] != got[m]).mean(), 'ornek 338->49 istenen', (49-338) % 360, 'min/max', 338-49)
wrong = want != got; print('yanlis durumda taranan/istenen ortanca %.2f' % np.median(got[wrong & m]/want[wrong & m]))
# 2) parcali liste ile moduler liste
def seg(s, e, st): return np.arange(s, e+1, st) if s < e else np.r_[np.arange(s, 360, st), np.arange(0, e+1, st)]
def mod(s, e, st):
    span = (e-s) % 360; k = int(np.ceil(span/st)); return (s+np.linspace(0, span, k+1)) % 360
st = 10; miss = []; gaps = []
for s in range(0, 360, 1):
    for e in range(0, 360, 7):
        if s == e: continue
        p = seg(s, e, st); miss.append((e-p[-1]) % 360); d = np.diff(p) % 360
        if len(d): gaps.append(d.min())
print('parcali: bitise kalan aci maks', max(miss), 'ort %.2f' % np.mean(miss), 'esit olmayan adim orani %.2f' % np.mean(np.array(gaps) < st))
print('338->49 parcali', seg(338, 49, 10).tolist(), 'moduler', np.round(mod(338, 49, 10), 1).tolist())
# 3) tur suresi ve egime gore adim. Gorus alani 24x18 derece, %15 bindirme
HF, VF, OV, T = 24., 18., .15, 9.0
def plan(tilts, cos): 
    r = []
    for t in tilts:
        low = max(0, abs(t)-VF/2); s = HF*(1-OV)/(np.cos(np.radians(low)) if cos else 1); k = int(np.ceil(180/s)); r += [(x, t) for x in np.linspace(0, 180, k+1)]
    return r
def covered(pts):
    P, E = np.meshgrid(np.arange(0, 180.1, .5), np.arange(5, 75.1, .5)); d = np.stack([np.cos(np.radians(E))*np.sin(np.radians(P)), np.cos(np.radians(E))*np.cos(np.radians(P)), np.sin(np.radians(E))], -1); c = np.zeros(P.shape, bool)
    for p, t in pts:
        p, t = np.radians([p, t]); f = np.array([np.cos(t)*np.sin(p), np.cos(t)*np.cos(p), np.sin(t)]); r = np.array([np.cos(p), -np.sin(p), 0]); u = np.cross(r, f)
        z = d@f; c |= (z > 0) & (abs(d@r) <= z*np.tan(np.radians(HF/2))) & (abs(d@u) <= z*np.tan(np.radians(VF/2)))
    w = np.cos(np.radians(E)); return float((c*w).sum()/w.sum())
naive = [(x, t) for t in np.arange(5, 76, 10) for x in np.arange(0, 181, 10)]; tl = np.linspace(5, 75, int(np.ceil(70/(VF*(1-OV))))+1)
out = {}
for n, p in (('10x10', naive), ('fov', plan(tl, 0)), ('cos', plan(tl, 1))): out[n] = dict(nokta=len(p), dakika=len(p)*T/60, kapsama=covered(p)); print(n, out[n])
out['tilt'] = [dict(t=float(t), sabit=len([1 for q in plan([t], 0)]), cos=len(plan([t], 1))) for t in tl]; print(out['tilt'])
json.dump(out, open('ptz_sonuc.json', 'w'))
