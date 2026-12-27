"""Garde-robe de base : jambes, bras et mains habillés, réglés par quelques mots. Chaque
personnage part de là puis ajoute ses pièces à lui (armures, sangles, fourrures)."""
import math

import numpy as np

import habits as H
import membres as C
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import teintes as E
from atelier import F, STEP
from poils import combed


def froisse(way, amp=0.006, freq=9.0, seed=1, stretch=0.18, extra=None):
    """Relief de tissu froissé : plis dans le sens way (vecteur ou fonction des points)."""
    def relief(p, n):
        d = way(p) if callable(way) else way
        h = amp * (H.plis(p, d, freq, stretch, seed) - 0.35) + 0.35 * amp * L.fbm(p, 26, 2, seed + 4)
        return h + (extra(p, n) if extra else 0)
    return relief


def manche(p, side='d', gros=1.0, femme=False, ampleur=0.010, amp=0.0065, mat='etoffe_manche', seed=1, tris=1150, room=0.030, bras=None):
    """Haut du bras en tissu : froncé à l'épaule, plis en travers au pli du coude. Rend le volume."""
    f = bras or C.bras(gros, femme, room=room)

    def relief(q, n):
        low = L.step(-0.17, -0.25, q[:, 1])
        fall = amp * (H.plis(q, np.array([0.35, -1.0, 0.25], F), 11, 0.20, seed) - 0.30)
        bend = amp * 1.25 * (H.plis(q, np.array([1.0, 0.10, 0.5], F), 17, 0.28, seed + 3) - 0.25)
        top = amp * 0.9 * (H.plis(q, np.array([q[:, 0] * 0 + 0.2, q[:, 1] * 0 - 1.0, q[:, 2] * 0], F).T, 22, 0.14, seed + 6) - 0.3) * L.step(-0.09, 0.02, q[:, 1])
        return fall * (1 - low) + bend * low + top
    _, out = H.couche(f, None, ampleur, 'x', 'x', 1, relief, mesh=False)
    ob = out.object('manche_' + side, mat, tris, lambda q: np.where(q[:, 1] < -0.20, 0.7, 1.0))
    p.put('bras_' + side, ob)
    return out


def avant_manche(p, side='d', gros=1.0, femme=False, ampleur=0.008, amp=0.0055, mat='etoffe_manche', seed=5, tris=1000, end=-0.190, room=0.028, bouffe=0.0, piece=True):
    """Avant-bras en tissu, resserré au poignet ; bouffe : ampleur au milieu."""
    f = C.avant_bras(gros, femme, room=room + bouffe)

    def relief(q, n):
        up = L.step(-0.06, 0.02, q[:, 1])
        bend = amp * 1.2 * (H.plis(q, np.array([1.0, 0.05, 0.4], F), 17, 0.28, seed) - 0.25)
        fall = amp * (H.plis(q, np.array([0.25, -1.0, 0.1], F), 14, 0.22, seed + 2) - 0.30)
        return bend * up + fall * (1 - up) + bouffe * np.exp(-(((q[:, 1] + 0.10) / 0.06) ** 2)) - 0.004 * L.step(end + 0.03, end, q[:, 1])
    _, out = H.couche(f, None, ampleur, 'x', 'x', 1, relief, mesh=False)
    if piece:
        cut = out.copy()
        cut.shape(lambda X, Y, Z: F(end) - Y, [a[0] for a in out.ax], [a[-1] for a in out.ax], 0.004, 'keep')
        ob = cut.object('avant_' + side, mat, tris)
        p.put('avant_bras_' + side, ob)
    return out


def main(p, side='d', gros=1.0, femme=False, gant=None, tris=1700, mat=None, room=0.0, coupe=None):
    """Poing nu ('chair_main') ou ganté ('cuir_gant'). coupe : doigts nus (mitaine), abscisse où
    le gant s'arrête. Rend (volume, repères)."""
    f, marks = C.poing(gros, femme, gant=0.0022 if gant else 0.0, room=room)
    if gant:
        for k in range(3):   # plis du gant au poignet et sur les doigts
            f.stroke(f.line([(-0.085 - 0.012 * k, 0.045, -0.03), (-0.083 - 0.012 * k, 0.055, 0.0), (-0.086 - 0.012 * k, 0.045, 0.03)], 10), 0.0045, 0.0016, 0.0008, seed=k)
    name = mat or ('cuir_gant' if gant else 'chair_main')
    ob = f.object('poing_main_' + side, name, tris, lambda q: np.where(q[:, 0] > -0.03, 0.45, 1.0))
    p.put('poing_' + side, ob)
    if not gant:
        bag = L.Kitbag()
        C.ongles(bag, 'ongle', marks, gros)
        p.bag('poing_' + side, bag, 70)
    return f, marks


def jambes(p, gros=1.0, pantalon='etoffe_braies', botte='cuir_botte', haut=-0.115, revers=0.028, ampleur=0.012, amp=0.008, seed=3, sangles=2, metal='metal_boucle',
           tris=(1050, 900, 950), pied=None, side='d', bouffe=0.0, sangle='cuir_sangle', semelle='cuir_semelle'):
    """Cuisse en tissu, botte (haut : hauteur du bord sous le genou, revers : largeur du revers)
    et pied chaussé. Rend les volumes (cuisse, tibia, pied)."""
    th = C.cuisse(gros, room=0.03)

    def soft(q, n):
        low = L.step(-0.30, -0.40, q[:, 1])
        fall = amp * (H.plis(q, np.array([0.12, -1.0, 0.30], F), 9, 0.20, seed) - 0.3)
        bend = amp * 1.1 * (H.plis(q, np.array([1.0, 0.1, 0.35], F), 15, 0.30, seed + 2) - 0.25)
        return fall * (1 - low) + bend * low + bouffe * np.exp(-(((q[:, 1] + 0.27) / 0.10) ** 2))
    _, thigh = H.couche(th, None, ampleur, 'x', 'x', 1, soft, mesh=False)
    ob = thigh.object('jambe_haut_' + side, pantalon, tris[0], lambda q: np.where(q[:, 1] < -0.33, 0.7, 1.0))
    p.put('cuisse_' + side, ob)
    ti = C.tibia(gros, room=0.03)

    def knee(q, n):
        return amp * (H.plis(q, np.array([1.0, 0.05, 0.4], F), 15, 0.30, seed + 4) - 0.25)
    _, trous = H.couche(ti, None, ampleur * 0.9, 'x', 'x', 1, knee, mesh=False)
    bag = L.Kitbag()
    if haut < 0.05:
        cloth = trous.copy()
        cloth.shape(lambda X, Y, Z: F(haut - 0.03) - Y, [a[0] for a in ti.ax], [a[-1] for a in ti.ax], 0.004, 'keep')
        p.put('tibia_' + side, cloth.object('jambe_bas_' + side, pantalon, 420))

    def shaft(q, n):
        ankle = L.step(-0.22, -0.31, q[:, 1])
        crease = 0.0055 * (H.plis(q, np.array([1.0, 0.0, 0.2], F), 20, 0.24, seed + 8) - 0.30) * ankle
        cuff = np.where((q[:, 1] > haut - revers) & (revers > 0), 0.007, 0.0)
        return crease + cuff + 0.0012 * L.fbm(q, 18, 3, seed + 9)
    boot, bf = H.couche(ti, lambda q: (haut - q[:, 1]) / 0.004, 0.012, 'botte_' + side, botte, tris[1], shaft)
    p.put('tibia_' + side, boot)
    for k in range(sangles):
        y = haut - revers - 0.045 - 0.070 * k
        info = K.strap(bag, sangle, bf, K.ring(bf, y, 22, (0, 0.01), tilt=0.006 * (-1) ** k), 0.020, 0.0050, lift=0.001, n=20, closed=True, smooth=2)
        q = bf.around(y, 0.95, (0, 0.01))
        n = L.unit(bf.normal(q, 0.02)[0].astype(float) * np.array([1, 0, 1]))
        K.buckle(bag, metal, q + n * 0.006, n, np.cross([0, 1, 0], n), 0.026, 0.030, 0.0028)
    p.bag('tibia_' + side, bag)
    ft = pied or C.pied()
    for k in range(3):   # plis du cou-de-pied
        z = -0.070 - 0.022 * k
        ft.stroke(ft.line([(-0.040, -0.365 - 0.006 * k, z + 0.008), (0.0, -0.330 - 0.012 * k, z), (0.040, -0.365 - 0.006 * k, z + 0.008)], 12), 0.0060, 0.0026, 0.0014, seed=k)
    ft.push(lambda q, n: 0.0010 * L.fbm(q, 22, 3, seed))
    ob = ft.object('pied_botte_' + side, botte, tris[2], lambda q: np.where(q[:, 1] < -0.385, 0.8, 1.0))
    p.put('pied_' + side, ob)
    return thigh, bf, ft


def cuir_botte(low=(44, 32, 25), high=(96, 70, 50), mud=(84, 68, 52), amount=0.8, sole=(30, 24, 20)):
    """Cuir de botte : crotté vers le bas, semelle sombre (repère du genou)."""
    def paint(t):
        c, h = M.leather(t, low, high, seed=4)
        n = L.pmap(lambda p: L.fbm(p, 14, 3, 6), t.P)
        w = L.step(-0.30, -0.40, t.P[:, 1] + 0.05 * n)
        c = L.mix(c, np.asarray(mud, F) * (0.85 + 0.4 * n)[:, None], w * amount * L.step(-0.25, 0.30, n + 0.35 * w))
        return L.mix(c, sole, L.step(-0.391, -0.396, t.P[:, 1]) * 0.85), h
    return paint
