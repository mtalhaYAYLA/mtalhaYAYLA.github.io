"""Kapi acik mi? Sabit noktada renk farki ile karar: uc yontem, dort durum.
Door open or closed? Colour difference at fixed points: three methods, four cases.
Sentetik goruntu, gercek kamera degil / synthetic images, not a real camera.   pip install numpy opencv-python"""
import cv2, numpy as np
R = np.random.default_rng(7)
N, CAL, TH = 1000, 30, 30.0                       # kare sayisi, kalibrasyon karesi, esik

def patch(hsv, light=1.0, noise=6.0):             # 7x7 alan: duz renk + sensor gurultusu
    bgr = cv2.cvtColor(np.uint8([[hsv]]), cv2.COLOR_HSV2BGR)[0, 0].astype(float)
    return np.clip(bgr * light + R.normal(0, noise, (7, 7, 3)), 0, 255).astype(np.uint8)

def mean_naive(p):                                # once HSV'ye cevir, sonra ortala
    return cv2.cvtColor(p, cv2.COLOR_BGR2HSV).reshape(-1, 3).mean(0)
def mean_bgr(p):                                  # once ortala, sonra HSV'ye cevir
    return cv2.cvtColor(np.uint8([[p.reshape(-1, 3).mean(0).round()]]), cv2.COLOR_BGR2HSV)[0, 0].astype(float)

def dh(a, b): d = abs(a - b); return min(d, 180 - d)
def plain(c, r): return (2 * dh(c[0], r[0]) + abs(c[1] - r[1]) + abs(c[2] - r[2])) / 4
def gated(c, r):                                  # renksiz yuzeyde tonun sozu gecmez
    w = min(1.0, min(c[1], r[1]) / 60)
    return (2 * w * dh(c[0], r[0]) + abs(c[1] - r[1]) + abs(c[2] - r[2])) / 4

METHODS = {'A ton x2, HSV ort.': (mean_naive, plain), 'B once BGR ort.': (mean_bgr, plain), 'C B + doygunluk': (mean_bgr, gated)}
CASES = {'kahverengi kapi, gri duvar': ((12, 150, 130), (100, 8, 170)), 'kirmizi kapi, gri duvar': ((0, 170, 150), (100, 8, 170)),
         'gri kapi, koyu bosluk': ((100, 6, 170), (110, 20, 40)), 'gri kapi, acik gri duvar': ((100, 6, 120), (100, 6, 200))}
if __name__ == '__main__':
    for case, (door, wall) in CASES.items():
        for name, (mean, score) in METHODS.items():
            ref = np.mean([mean(patch(door)) for _ in range(CAL)], 0)
            shut = np.array([score(mean(patch(door)), ref) for _ in range(N)])
            dark = np.array([score(mean(patch(door, .6)), ref) for _ in range(N)])
            opened = np.array([score(mean(patch(wall)), ref) for _ in range(N)])
            print(f'{case:26} {name:20} kapaliyken yanlis acik %{100*(shut>TH).mean():5.1f} | isik %60 iken %{100*(dark>TH).mean():5.1f} | acigi yakalama %{100*(opened>TH).mean():5.1f} | puan {shut.mean():5.1f} / {opened.mean():5.1f}')
