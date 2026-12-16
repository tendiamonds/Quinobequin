"""How alike two blaze colors look (Jason, 2026-12-16): CIEDE2000, for normal vision and for
protan, deutan and tritan color blindness (Machado, Oliveira and Fernandes 2009, severity 1).
alike(a, b): 0 where the two are told apart easily (every difference 30 or more), up to 3.3
where they can't be"""
import math
from functools import lru_cache
import numpy as np

M = {"protan": [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
     "deutan": [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
     "tritan": [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]]}
WEIGHT = {"normal": 1, "protan": 1, "deutan": 1, "tritan": 0.3}    # tritan is rare
CLEAR = 30                                                         # a difference that reads at a glance


def _lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _lab(h, kind):
    rgb = np.array([_lin(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5)])
    if kind != "normal":
        rgb = np.clip(np.array(M[kind]) @ rgb, 0, 1)
    X, Y, Z = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]) @ rgb
    f = lambda t: t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116
    fx, fy, fz = f(X / 0.95047), f(Y), f(Z / 1.08883)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def de2000(p, q):
    L1, a1, b1 = p
    L2, a2, b2 = q
    Cb = (math.hypot(a1, b1) + math.hypot(a2, b2)) / 2
    G = 0.5 * (1 - math.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h1p, h2p = math.degrees(math.atan2(b1, a1p)) % 360, math.degrees(math.atan2(b2, a2p)) % 360
    dh = 0 if C1p * C2p == 0 else (h2p - h1p + 180) % 360 - 180
    dHp = 2 * math.sqrt(C1p * C2p) * math.sin(math.radians(dh / 2))
    Lbp, Cbp = (L1 + L2) / 2, (C1p + C2p) / 2
    if C1p * C2p == 0:
        hbp = h1p + h2p
    elif abs(h1p - h2p) <= 180:
        hbp = (h1p + h2p) / 2
    else:
        hbp = (h1p + h2p + 360) / 2 if h1p + h2p < 360 else (h1p + h2p - 360) / 2
    T = (1 - 0.17 * math.cos(math.radians(hbp - 30)) + 0.24 * math.cos(math.radians(2 * hbp))
         + 0.32 * math.cos(math.radians(3 * hbp + 6)) - 0.20 * math.cos(math.radians(4 * hbp - 63)))
    Rc = 2 * math.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7))
    Sl = 1 + 0.015 * (Lbp - 50) ** 2 / math.sqrt(20 + (Lbp - 50) ** 2)
    Sc, Sh = 1 + 0.045 * Cbp, 1 + 0.015 * Cbp * T
    Rt = -math.sin(math.radians(60 * math.exp(-((hbp - 275) / 25) ** 2))) * Rc
    dL, dC = (L2 - L1) / Sl, (C2p - C1p) / Sc
    return math.sqrt(dL ** 2 + dC ** 2 + (dHp / Sh) ** 2 + Rt * dC * dHp / Sh)


@lru_cache(None)
def alike(a, b):
    a, b = a.lower(), b.lower()
    return sum(w * max(0, CLEAR - de2000(_lab(a, k), _lab(b, k))) / CLEAR for k, w in WEIGHT.items())
