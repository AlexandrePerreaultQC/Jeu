"""Garde-robe de base : jambes, bras et mains habillés, réglés par quelques mots. Chaque
personnage part de là puis ajoute ses pièces à lui (armures, sangles, fourrures)."""
import math
import random

import numpy as np

import couture as J
import habits as H
import membres as C
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import teintes as E
import visage as V
from atelier import F, STEP
from poils import combed


def froisse(way, amp=0.006, freq=9.0, seed=1, stretch=0.18, extra=None):
    """Relief de tissu froissé : plis dans le sens way (vecteur ou fonction des points)."""
    def relief(p, n):
        d = way(p) if callable(way) else way
        h = amp * (H.plis(p, d, freq, stretch, seed) - 0.35) + 0.35 * amp * L.fbm(p, 26, 2, seed + 4)
        return h + (extra(p, n) if extra else 0)
    return relief


def manche(p, side='d', gros=1.0, femme=False, ampleur=0.010, amp=0.0065, mat='etoffe_manche', seed=1, tris=950, room=0.030, bras=None, couture=None):
    """Haut du bras en tissu : froncé à l'épaule, plis en travers au pli du coude, cousu au vêtement que
    haut_bas a laissé en attente (couture : réglages de couture.coudre, ou False). Rend le volume."""
    f = bras or C.bras(gros, femme, room=room)

    def relief(q, n):
        low = L.step(-0.17, -0.25, q[:, 1])
        fall = amp * (H.plis(q, np.array([0.35, -1.0, 0.25], F), 11, 0.20, seed) - 0.30)
        bend = amp * 1.25 * (H.plis(q, np.array([1.0, 0.10, 0.5], F), 17, 0.28, seed + 3) - 0.25)
        top = amp * 0.9 * (H.plis(q, np.array([q[:, 0] * 0 + 0.2, q[:, 1] * 0 - 1.0, q[:, 2] * 0], F).T, 22, 0.14, seed + 6) - 0.3) * L.step(-0.09, 0.02, q[:, 1])
        return fall * (1 - low) + bend * low + top
    _, out = H.couche(f, None, ampleur, 'x', 'x', 1, relief, mesh=False)
    fine = lambda q: np.where(q[:, 1] < -0.20, 0.7, 1.0)
    if p.corsage and side == 'd' and couture is not False:
        p.tout = J.coudre(p.corsage.volume, out, **(couture or {}))
        p.corsage(p.tout)
        J.manche(p, p.tout, 'manche_d', mat, tris, side, fine)
        return out
    p.put('bras_' + side, out.object('manche_' + side, mat, tris, fine))
    return out


def avant_manche(p, side='d', gros=1.0, femme=False, ampleur=0.008, amp=0.0055, mat='etoffe_manche', seed=5, tris=850, end=-0.190, room=0.028, bouffe=0.0, piece=True):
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


def main(p, side='d', gros=1.0, femme=False, gant=None, tris=1500, mat=None, room=0.0, coupe=None):
    """Poing nu ('chair_main') ou ganté ('cuir_gant'). coupe : doigts nus (mitaine), abscisse où
    le gant s'arrête. Rend (volume, repères)."""
    f, marks = C.poing(gros, femme, gant=0.0022 if gant else 0.0, room=room)
    if gant:
        for k in range(2):   # plis du gant au talon de la main
            f.stroke(f.line([(-0.066 - 0.011 * k, 0.045, -0.03), (-0.064 - 0.011 * k, 0.055, 0.0), (-0.067 - 0.011 * k, 0.045, 0.03)], 10), 0.0045, 0.0016, 0.0008, seed=k)
    name = mat or ('cuir_gant' if gant else 'main_nue')
    ob = f.object('poing_main_' + side, name, tris, lambda q: np.where(q[:, 0] > -0.03, 0.45, 1.0))
    p.put('poing_' + side, ob)
    p.put('avant_bras_' + side, C.poignet(gros, femme, 0.0022 if gant else 0.0).object('poing_poignet_' + side, name, 260))
    if not gant:
        bag = L.Kitbag()
        C.ongles(bag, 'ongle', marks, gros)
        p.bag('poing_' + side, bag, 70)
    return f, marks


def jambes(p, gros=1.0, pantalon='etoffe_braies', botte='cuir_botte', haut=-0.115, revers=0.028, ampleur=0.012, amp=0.008, seed=3, sangles=2, metal='metal_boucle',
           tris=(850, 800, 850), pied=None, side='d', bouffe=0.0, sangle='cuir_sangle', semelle='cuir_semelle'):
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


def haut_bas(p, field, name, mat, tris=(3600, 2200), cut=0.940, weight=None, mat_bas=None, bas=True, room=0.034, haut=True):
    """Découpe un vêtement du tronc en torse et bassin, qui se recouvrent sous la ceinture (à
    poser vers cut). Le bassin rentre un peu dessous. haut, bas : ce qu'on garde. Le haut attend les
    manches (manche les y coud) ; sans elles, il est maillé à la livraison."""
    lo, hi = [a[0] for a in field.ax], [a[-1] for a in field.ax]
    if haut:
        def corsage(tout=None):
            p.corsage = None
            if tout is not None:
                return J.buste(p, tout, name + '_haut', mat, tris[0], weight, cut - room)
            up = field.copy()
            up.shape(lambda X, Y, Z: F(cut - room) - Y, lo, hi, 0.003, 'keep')
            top = up.object(name + '_haut', mat, tris[0], weight)
            L.cull(top, lambda q: q[:, 1] < cut - room + 0.0015)
            p.poser('torse', top)
        corsage.volume = field
        p.fermer()               # un vêtement par-dessus un autre : celui de dessous est fini
        p.corsage = corsage
    if not bas:
        return None
    down = field.copy()
    down.push(lambda q, n: -0.0060 * L.step(cut - 0.040, cut - 0.012, q[:, 1]), (lo[0], cut - 0.06, lo[2]), (hi[0], cut + room + 0.02, hi[2]), 0.03)
    down.shape(lambda X, Y, Z: Y - F(cut + room), lo, hi, 0.003, 'keep')
    low = down.object(name + '_bas', mat_bas or mat, tris[1], weight)
    L.cull(low, lambda q: q[:, 1] > cut + room - 0.0015)
    p.put('bassin', low)
    return low


def ceinture(p, field, y=0.940, width=0.052, mat='cuir_ceinture', metal='metal_boucle', thick=0.008, piece='bassin', tilt=0.0, clous=0, boucle=(0.060, 0.058), a=0.0, lift=0.004, bag=None):
    """Ceinture fermée et sa boucle. Rend les repères de la sangle."""
    b = bag or L.Kitbag()
    info = K.strap(b, mat, field, K.ring(field, y, 44, tilt=tilt), width, thick, lift=lift, n=44, closed=True, smooth=4)
    if boucle:
        k = int(np.argmin(np.abs(np.arctan2(info[0][:, 0], -info[0][:, 2]) - a)))
        K.buckle(b, metal, info[0][k] + info[1][k] * 0.004, info[1][k], info[2][k], boucle[0], boucle[1], 0.0052)
    if clous:
        for at, n, t, s in K.along(info, clous):
            for v in (-1, 1):
                K.dome(b, metal, at + s * v * width * 0.32 + n * 0.0005, n, 0.0052, 0.6, 6, 1)
    if bag is None:
        p.bag(piece, b, 50)
    return info


def jupe(field, y0=0.930, y1=0.600, r0=(0.186, 0.142), r1=(0.250, 0.212), folds=11, amp=0.012, seed=1, slit=0.0, k=0.022, jag=0.0, zc=0.004, back=0.0):
    """Ajoute au volume une jupe évasée à plis (tunique, gambison, manteau). slit : ouverture du
    devant (demi-angle en bas) ; back : la même derrière."""
    rnd = np.random.default_rng(seed)
    ph = rnd.uniform(0, 6, 4)

    def solid(X, Y, Z):
        t = np.clip((y0 - Y) / (y0 - y1), 0, 1.15)
        rx, rz = r0[0] + (r1[0] - r0[0]) * t ** 0.85, r0[1] + (r1[1] - r0[1]) * t ** 0.85
        a = np.arctan2(X, -(Z - F(zc)))
        w = amp * t ** 0.8 * (np.sin(folds * a + ph[0] + 0.7 * np.sin(2 * a + ph[1])) + 0.40 * np.sin(folds * 2.2 * a + ph[2]))
        rad = np.sqrt((X / rx) ** 2 + ((Z - F(zc)) / rz) ** 2)
        d = (rad - 1) * np.minimum(rx, rz) - w
        d = np.maximum(d, F(y1) + jag * L.step(0.45, 0.85, rad) * np.sin(9 * a + ph[3]) * np.sin(17 * a) - Y)   # dents au bord seulement : près de l'axe, elles hérisseraient le dessous
        d = np.maximum(d, Y - F(y0))
        for on, side in ((slit, 1), (back, -1)):
            if on:
                gap = on * t * rad * rz - np.abs(X) - 0.004 * (1 - t)
                d = np.where(side * (Z - F(zc)) < 0, np.maximum(d, np.where(rad > 0.35, gap, -1)), d)
        return d.astype(F)
    field.shape(solid, [a[0] for a in field.ax], [a[-1] for a in field.ax], k)
    return field


def matelasse(quilt=0.040, high=0.0045, radius=0.19, center=(0.0, 0.0)):
    """Relief de gambison, aux mêmes coutures que la recette teintes.gambison."""
    def relief(p, n):
        a = np.arctan2(p[:, 0] - F(center[0]), -(p[:, 2] - F(center[1])))
        u = np.where(np.abs(n[:, 1]) > 0.72, p[:, 0], a * F(radius))
        g = np.abs(((u / quilt) % 1) - 0.5) * 2
        return high * (1 - g ** 2.4) - high * 0.55
    return relief


def peindre_tete(p, v, skin='claire', iris=(92, 116, 128), tired=0.35, **more):
    """Recettes de la tête : peau, yeux, cils ; finesse du visage."""
    p.paint(chair=V.chair(v, skin, **more), oeil=V.oeil(iris, tired=tired), cil=E.uni((34, 25, 21)), ongle=E.uni((158, 122, 102)))
    o, s = V.ORIGIN[1], v.t['echelle']

    def fine(q):
        y, f = (q[:, 1] - o) / s, -(q[:, 2] - V.ORIGIN[2]) / s
        face = (y < 0.075) & (y > -0.125) & (f > 0.0)
        return np.where(face, 2.3, 1.0)
    p.finesse('peau_tete', fine)
    p.finesse('tete_oeil', 2.6)
    p.finesse('poing_main', 1.7)
    p.shadows.update(chair=(0.78, 1.02, 1.08), main_nue=(0.80, 1.02, 1.06), oeil=(1, 1, 1))


COUCHE = ((1, 0, 0), (0, 0, 1), (0, -1, 0))   # les armes sont modelées debout (+y), puis couchées vers -z


def finir(p, arme=None, bouclier=None, tete=1.52):
    """Aperçu d'argile, ou peinture et rangement des fichiers corps, arme et bouclier."""
    import atelier
    from atelier import CLAY, DEST, DRAFT, ONLY, apercu, clay, say
    import os
    say('sculpture finie')
    if CLAY:
        p.fermer()
        apercu(p, os.path.join(DEST, 'argile.png'))
        apercu(p, os.path.join(DEST, 'argile_tete.png'), ((0.35, 0.08), (1.4, 0.05)), (0, tete, 0), 0.34, (560, 620))
        apercu(p, os.path.join(DEST, 'argile_epaule.png'), ((0.25, 0.10), (1.35, 0.15), (2.75, 0.15)), (0.24, 1.32, 0), 0.24, (560, 620))
        for a, name in ((arme, 'arme'), (bouclier, 'bouclier')):
            if a:
                clay(os.path.join(DEST, 'argile_%s.png' % name), [ob for obs in a.pieces.values() for ob in obs], ((0.0, 0.05), (1.2, 0.05)), (0, 0.45 if name == 'arme' else 0, 0), 0.72 if name == 'arme' else 0.5, (420, 700))
        return
    if not ONLY or 'corps' in ONLY:
        p.livrer()
    small = dict(size=1024, samples=8 if DRAFT else 20)
    if not ONLY or 'arme' in ONLY:
        if arme:
            arme.livrer(lay=COUCHE, **small)
        if bouclier:
            bouclier.livrer(**small)


def bourse(p, piece, at, normal, size=1.0, mat='cuir_bourse', seed=1, tris=360, tilt=0.0):
    """Bourse froncée posée contre un volume : at, point d'attache ; normal, vers l'extérieur."""
    n = L.unit(np.asarray(normal, float) * np.array([1, 0.2, 1]))
    ob = K.pouch('bourse_%d' % seed, mat, tris, seed)
    u = L.unit(np.array([0, 1.0, 0]) - n * n[1])
    x = np.cross(u, -n)
    M_ = np.stack([x, u, -n], 1)          # le devant de la bourse regarde vers -z
    if tilt:
        M_ = L.turn(0, 0, tilt).T @ M_ if False else M_ @ L.turn(0, 0, tilt)
    L.place(ob, np.asarray(at, float) + n * 0.030 * size, scale=size, matrix=M_)
    p.put(piece, ob)
    return ob


def ourlet_fourrure(bag, mat, points, out, long=0.045, gap=0.016, seed=1, lean=None, rows=2, wide=None):
    """Bord de fourrure : touffes serrées le long d'une ligne. out : direction par point (ou une)."""
    rnd = random.Random(seed)
    P = np.asarray(points, float)
    O = np.broadcast_to(np.asarray(out, float), P.shape)
    s = L.arc_length(P)
    n = max(int(s[-1] / gap), 3)
    for r in range(rows):
        for k in range(n):
            d = (k + 0.5 * r + rnd.uniform(-0.2, 0.2)) / n * s[-1]
            q = np.array([np.interp(d, s, P[:, i]) for i in range(3)])
            o = L.unit(np.array([np.interp(d, s, O[:, i]) for i in range(3)]))
            t = np.array([np.interp(min(d + 0.01, s[-1]), s, P[:, i]) - np.interp(max(d - 0.01, 0), s, P[:, i]) for i in range(3)])
            t = L.unit(t)
            w = L.unit(o + t * rnd.uniform(-0.45, 0.45) + (np.asarray(lean) if lean is not None else 0) + rnd.uniform(-0.1, 0.1))
            ln = long * rnd.uniform(0.75, 1.2) * (1 - 0.18 * r)
            up = L.unit(np.cross(t, w))
            pts = [q - w * 0.008, q + w * ln * 0.35 + up * 0.004, q + w * ln * 0.72 + up * 0.002 + np.array([0, -0.10, 0]) * ln, q + w * ln + np.array([0, -0.28, 0]) * ln]
            W_ = np.array([0.8, 1.0, 0.65, 0.05]) * (wide or gap * 1.5) / 2 * 1.6
            K.lame(bag, mat, np.array(pts), W_, np.repeat(up[None], 4, 0), 0.35, rnd, True)


def avant_bras_nu(p, side='d', gros=1.0, femme=False, tris=700, mat='main_nue', seed=3):
    """Avant-bras de peau, tendons légers au poignet."""
    f = C.avant_bras(gros, femme)
    f.push(lambda q, n: 0.0007 * L.fbm(q, 30, 3, seed))
    ob = f.object('avant_nu_' + side, mat, tris)
    p.put('avant_bras_' + side, ob)
    return f
