"""Rumus numerik copula untuk latihan. Baca penjelasannya di bagian G notebook.

Bukan pengganti pemeriksaan kesesuaian model pada data penelitian.
CDF dan densitas diperiksa dengan batas Frechet dan turunan numerik.
"""
import numpy as np
from scipy.stats import norm
from scipy.integrate import quad
from scipy.optimize import minimize


def log_densitas(nama, parameter, d, h):
    """Log c(d,h). Masukan harus berada di dalam (0,1)."""
    u, v = np.asarray(d, float), np.asarray(h, float)
    if np.any((u <= 0) | (u >= 1) | (v <= 0) | (v >= 1)):
        raise ValueError("Argumen copula harus di dalam (0,1), bukan 0 atau 1.")
    a = float(parameter)
    if nama == "Independensi":
        return np.zeros_like(u)
    if nama == "Gaussian":
        z, w = norm.ppf(u), norm.ppf(v)
        return -.5*np.log1p(-a*a) - (a*a*(z*z+w*w)-2*a*z*w)/(2*(1-a*a))
    if nama == "Clayton":
        s = np.exp(-a*np.log(u)) + np.expm1(-a*np.log(v))
        return np.log1p(a)-(a+1)*(np.log(u)+np.log(v))-(2+1/a)*np.log(s)
    if nama == "Frank":
        e = np.expm1(-a)
        q = e + np.expm1(-a*u)*np.expm1(-a*v)
        return np.log(abs(a))+np.log(abs(e))-a*(u+v)-2*np.log(abs(q))
    if nama == "Gumbel":
        x, y = -np.log(u), -np.log(v)
        s = x**a + y**a
        return (-s**(1/a)+(a-1)*(np.log(x)+np.log(y))-np.log(u)-np.log(v)
                +(2/a-2)*np.log(s)+np.log1p((a-1)*s**(-1/a)))
    raise ValueError(f"Keluarga tidak dikenal: {nama}")


def cdf_copula(nama, parameter, d, h):
    """CDF bivariat; Gaussian dihitung lewat integral normal kondisional."""
    u, v = np.broadcast_arrays(np.asarray(d,float), np.asarray(h,float))
    if np.any((u <= 0) | (u >= 1) | (v <= 0) | (v >= 1)):
        raise ValueError("CDF latihan menerima argumen interior (0,1).")
    a = float(parameter)
    if nama == "Independensi":
        return u*v
    if nama == "Clayton":
        return (u**(-a)+np.expm1(-a*np.log(v)))**(-1/a)
    if nama == "Frank":
        return -np.log1p(np.expm1(-a*u)*np.expm1(-a*v)/np.expm1(-a))/a
    if nama == "Gumbel":
        return np.exp(-((-np.log(u))**a+(-np.log(v))**a)**(1/a))
    if nama == "Gaussian":
        z, w = norm.ppf(u), norm.ppf(v)
        # Integrasi deterministik: tidak membutuhkan simulasi Monte Carlo.
        hasil = [quad(lambda x: norm.pdf(x)*norm.cdf((zz-a*x)/np.sqrt(1-a*a)),
                      -np.inf, xx, epsabs=1e-9)[0] for xx, zz in zip(z.ravel(), w.ravel())]
        return np.asarray(hasil).reshape(u.shape)
    raise ValueError(f"Keluarga tidak dikenal: {nama}")


def fit_kandidat(d, h):
    """MPL dengan beberapa titik awal; Frank dicoba pada kedua tanda."""
    pengaturan = [
        ("Gaussian",(-.95,.95),[-.5,0,.5]),
        ("Frank",(-20,-.001),[-10,-2]),
        ("Frank",(.001,20),[2,10]),
        ("Clayton",(.001,20),[.5,2,8]),
        ("Gumbel",(1,20),[1.1,2,8]),
    ]
    hasil = [{"keluarga":"Independensi","parameter":0.,"k":0,"loglik":0.,
              "pseudo_aic":0.,"konvergen":True,"dekat_batas":False}]
    for nama, batas, awal_list in pengaturan:
        def objektif(theta):
            with np.errstate(over="ignore",divide="ignore",invalid="ignore"):
                nilai = log_densitas(nama,theta[0],d,h)
            return -float(nilai.sum()) if np.isfinite(nilai).all() else 1e100
        solusi = [minimize(objektif,[awal],bounds=[batas],method="L-BFGS-B") for awal in awal_list]
        sah = [s for s in solusi if s.success and np.isfinite(s.fun) and s.fun < 1e90]
        if not sah:
            hasil.append({"keluarga":nama,"parameter":None,"k":1,"loglik":None,
                          "pseudo_aic":None,"konvergen":False,"dekat_batas":None})
            continue
        best = min(sah,key=lambda s:s.fun)
        a = float(best.x[0])
        hasil.append({"keluarga":nama,"parameter":a,"k":1,"loglik":-float(best.fun),
                      "pseudo_aic":2+2*float(best.fun),"konvergen":True,
                      "dekat_batas":bool(min(abs(a-batas[0]),abs(a-batas[1]))<.002)})
    # Gabungkan dua pencarian Frank; pilihan didasarkan hanya pada data train.
    tersedia = [r for r in hasil if r["konvergen"]]
    best = min(tersedia,key=lambda r:r["pseudo_aic"])
    return best, hasil
