"""Termal kamera (8-14 um) emisivite yanlis girilince ne okur? Planck, bant integrali."""
import json, numpy as np
from scipy.optimize import brentq
L = np.linspace(8e-6, 14e-6, 601); h, c, k = 6.62607015e-34, 2.99792458e8, 1.380649e-23
def band(tc):
    y = 2*h*c*c/L**5/np.expm1(h*c/(L*k*(tc+273.15))); return float(((y[1:]+y[:-1])/2).sum()*(L[1]-L[0]))
def reading(true, eps, eps_set, refl=20., refl_set=None):
    s = eps*band(true) + (1-eps)*band(refl)
    b = (s - (1-eps_set)*band(refl if refl_set is None else refl_set))/eps_set
    return brentq(lambda t: band(t)-b, -80, 600)
if __name__ == '__main__':
    R = {'eps': [[e, round(reading(80, e, .95), 1)] for e in (.95, .9, .8, .6, .3, .1)],
         'grafik': [[round(float(e), 2), round(reading(80, e, .95), 2)] for e in np.arange(.05, 1.0, .05)],
         'sicaklik': [[t, round(reading(t, .8, .95), 1)] for t in (30, 60, 80, 120, 200)],
         'yansima': [[e, round(reading(20, e, e, refl=300, refl_set=20), 1)] for e in (.95, .8, .3)],
         'gokyuzu': [[e, round(reading(20, e, e, refl=-40, refl_set=20), 1)] for e in (.95, .8)]}
    open('emisivite_sonuc.json', 'w').write(json.dumps(R)); print(R)
