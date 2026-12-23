"""Kutunun icindeki nesne ne renk? Uc hesap, bes baret, uc isik. Sentetik goruntu.
What colour is the object in the box? Three methods, five helmets, three lights. Synthetic images.   pip install numpy opencv-python"""
import cv2, json, numpy as np
R = np.random.default_rng(11); N = 400; S = 64
COL = {'red': (0, 200, 190), 'yellow': (28, 200, 210), 'green': (62, 170, 140), 'blue': (110, 190, 160), 'white': (0, 8, 225)}      # OpenCV HSV, ton 0-179
LIGHT = {'normal': (1, 1, 1), 'dim': (.45, .45, .45), 'warm': (.72, .92, 1.0)}                                                    # B, G, R carpani
yy, xx = np.mgrid[:S, :S]
def image(c, light, bg):
    h = COL[c]; q = np.empty((S, S, 3)); q[..., 0] = bg; q[..., 1] = 25; q[..., 2] = 110                      # zemin: soluk
    m = ((xx - 32) / 25) ** 2 + ((yy - 32) / 25) ** 2 < 1; q[m] = h
    q[..., 2] = q[..., 2] * (1 - .35 * (yy / S))                                                             # alta dogru golge
    b = cv2.cvtColor(q.round().astype(np.uint8), cv2.COLOR_HSV2BGR).astype(float) * LIGHT[light] + R.normal(0, 7, (S, S, 3))
    return np.clip(b, 0, 255).astype(np.uint8)
def name(h): return 'red' if h < 10 or h >= 165 else 'yellow' if h < 40 else 'green' if h < 85 else 'blue' if h < 130 else 'other'
def mean_box(q): h, s, v = q.reshape(-1, 3).astype(float).mean(0); return 'white' if s < 60 else name(h)                # butun kutu, duz ortalama
def centre(q): return q[S//4:3*S//4, S//4:3*S//4].reshape(-1, 3).astype(float)
def mean_mid(q): h, s, v = centre(q).mean(0); return 'white' if s < 60 else name(h)                                    # orta bolge, duz ortalama
def hist_mid(q):                                                                                                     # orta bolge, renkli piksellerin oyu
    p = centre(q); w = p[(p[:, 1] > 60) & (p[:, 2] > 40)]
    if len(w) < .5 * len(p): return 'white'
    v = [name(h) for h in w[:, 0]]; return max(set(v), key=v.count)
M = {'mean_box': mean_box, 'mean_mid': mean_mid, 'vote_mid': hist_mid}
if __name__ == '__main__':
    out = {}
    for l in LIGHT:
        for c in COL:
            q = [cv2.cvtColor(image(c, l, R.integers(0, 180)), cv2.COLOR_BGR2HSV) for _ in range(N)]
            for m, f in M.items(): out[f'{l}/{c}/{m}'] = 100 * float(np.mean([f(x) == c for x in q]))
        print(l); [print(f'  {c:7}', *(f'{m} %{out[f"{l}/{c}/{m}"]:5.1f}' for m in M)) for c in COL]
    for m in M: out['all/' + m] = float(np.mean([v for k, v in out.items() if k.endswith(m) and not k.startswith('all')])); print(m, round(out['all/' + m], 1))
    q = cv2.cvtColor(image('red', 'normal', 100), cv2.COLOR_BGR2HSV); h = centre(q)[:, 0]
    out['red_mean_h'] = float(h.mean()); out['red_near'] = [float((h < 10).mean() * 100), float((h >= 165).mean() * 100)]; print('kirmizi ton ortalamasi', out['red_mean_h'], out['red_near'])
    for n, bgr in dict(red=(0, 0, 255), yellow=(0, 255, 255), green=(0, 255, 0), blue=(255, 0, 0)).items(): print(n, cv2.cvtColor(np.uint8([[bgr]]), cv2.COLOR_BGR2HSV)[0, 0])
    json.dump(out, open('renk_sonuc.json', 'w'), indent=1)
