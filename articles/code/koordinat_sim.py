"""Kaynak -> akis -> model girdisi -> geri donus. Sik yapilan hatalarin kaynak pikseldeki buyuklugu."""
import numpy as np, cv2, json
rng = np.random.default_rng(16); SRC, MUX, NET = (2560, 1440), (1920, 1080), 640; out = {}
g = min(NET/MUX[0], NET/MUX[1]); pad = ((NET-MUX[0]*g)/2, (NET-MUX[1]*g)/2); s = SRC[0]/MUX[0]
# 1) gercek yeniden boyutlandirma: nokta ciz, kucult, agirlik merkezini olc
err = {'yarim piksel yok': [], 'yarim piksel var': []}
for _ in range(300):
    c = rng.uniform((60, 60), (SRC[0]-60, SRC[1]-60)); x0, y0 = (c-40).astype(int); yy, xx = np.mgrid[y0:y0+81, x0:x0+81]
    im = np.zeros((SRC[1], SRC[0]), np.float32); im[y0:y0+81, x0:x0+81] = np.exp(-((xx-c[0])**2+(yy-c[1])**2)/200)
    a = cv2.resize(im, MUX, interpolation=cv2.INTER_AREA); a = cv2.resize(a, (NET, int(round(MUX[1]*g))), interpolation=cv2.INTER_AREA); a = cv2.copyMakeBorder(a, int(pad[1]), int(pad[1]), 0, 0, cv2.BORDER_CONSTANT)
    m = cv2.moments(a); p = np.array([m['m10'], m['m01']])/m['m00']; q = p-pad
    err['yarim piksel yok'].append(q/g*s-c); err['yarim piksel var'].append((q+.5)/g*s-.5-c)
out['yarim'] = {k: [float(np.mean(v)), float(np.linalg.norm(v, axis=1).mean())] for k, v in err.items()}; print(out['yarim'])
# 2) yanlis varsayimlar
P = rng.uniform((0, 0), SRC, (20000, 2)); N = P/s*g+pad; r = {}
good = lambda n: (n-pad)/g*s
r['dogru'] = good(N)
r['dolgu unutuldu'] = N/g*s
r['kareye gerildi sanildi'] = N/NET*SRC
i = np.floor((np.floor(N)-pad)/g); r['her adimda int()'] = np.floor(i*s)
r['yalnizca sonda yuvarlama'] = np.round(good(N))
r['akis boyutunda birakildi'] = (N-pad)/g
out['hata'] = {k: [float(np.abs(v-P)[:, 0].mean()), float(np.abs(v-P)[:, 1].mean()), float(np.linalg.norm(v-P, axis=1).max()), float((v-P).mean())] for k, v in r.items()}
for k, v in out['hata'].items(): print('%-28s ort |x| %.1f ort |y| %.1f en cok %.1f yanlilik %.2f' % (k, *v))
# 3) buyutme: model pikselinde 1 px hata kaynakta kac px
out['buyutme'] = {n: SRC[0]/n for n in (640, 960, 1280)}; print(out['buyutme'])
# 4) bir ROI karari ne kadar degisir: 600x500 bolge, yanlis donusumle
R = lambda v: (v[:, 0] > 900) & (v[:, 0] < 1500) & (v[:, 1] > 300) & (v[:, 1] < 800); t = R(P)
out['roi'] = {k: [float((R(v) & t).sum()/t.sum()), float((R(v) & ~t).sum()/max(R(v).sum(), 1))] for k, v in r.items()}; print(out['roi'])
json.dump(out, open('koordinat_sonuc.json', 'w'))
