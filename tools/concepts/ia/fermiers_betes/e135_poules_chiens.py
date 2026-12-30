"""135, les poules et les chiens des cours : trois propositions de chaque, pour remplacer les boîtes de village_life.gd.
135.1 le mâtin de garde et la poule des cendres, 135.2 le chien du bourg et la poule dentelée d'or,
135.3 le chien des pêcheurs et la poule des grèves. Chiens : huit pièces d'animal_view.gd ; poules : corps, tête, ailes, pattes.

python e135_poules_chiens.py <dossier> [1-chien|1-poule|2-chien|…|3-poule] [brouillon]
"""
import math
import random

import numpy as np

import commun as C
from commun import At, F, K, L, M, R, T, band, near, pelage, wander
import chien as D
import opus_anatomie as A

TITLES = {1: 'Les gardiens de la cour noire', 2: 'Les bêtes du bourg', 3: 'Les compagnons du port'}


# --- Robes des chiens -------------------------------------------------------------------------------------------------------

def robe(hd, p):
    """Robe d'un chien, zone par zone ; motif : fn(c, q, P, H, head) pour les rayures ou les grandes taches."""
    k = p['colors']

    def coat(q):
        P = wander(q.P, 16, .015, 3)
        H = hd.inv(P)
        y, z, x, ax = P[:, 1], P[:, 2], np.abs(P[:, 0]), np.abs(H[:, 0])
        head = L.step(-.070, -.030, H[:, 2]) * L.step(-.20, -.14, H[:, 1])
        c = np.full((len(P), 3), k['flank'], F)
        c = L.mix(c, k['saddle'], L.step(.500, .580, y + .05 * L.fbm(P, 9, 2, 8)) * L.step(-.44, -.36, z) * (1 - head))
        c = L.mix(c, k['belly'], L.step(.445, .375, y) * L.step(-.36, -.28, z) * (1 - head))
        c = L.mix(c, k['chest'], L.step(-.10, -.70, q.N[:, 2]) * L.step(-.24, -.32, z) * L.step(.090, .045, x) * (1 - head) * k.get('bib', .9))
        c = L.mix(c, k['leg'], L.step(.40, .30, y) * L.step(.03, .06, x))
        c = L.mix(c, k['paw'], L.step(k.get('sock', .10), k.get('sock', .10) - .06, y + .02 * L.fbm(P, 20, 2, 5)) * L.step(.03, .06, x))
        c = L.mix(c, k['tail'], L.step(.38, .46, z) * .8)
        c = L.mix(c, k['tail_tip'], L.step(.545, .585, z + .10 * (y - .60)) * L.step(.62, .70, y))
        c = L.mix(c, k['skull'], head)
        c = L.mix(c, k['cheek'], L.step(-.004, -.034, H[:, 1] + .10 * (ax - .05)) * L.step(-.06, -.03, H[:, 2]) * head)
        c = L.mix(c, k['muzzle'], L.step(.088, .122, H[:, 2]) * head)
        c = L.mix(c, k['chin'], L.step(-.046, -.062, H[:, 1]) * L.step(.02, .06, H[:, 2]) * head)
        c = L.mix(c, k['brow'], near(H, (.032, .040, .066), (.016, .010, .020), .6, True) * .9)
        c = L.mix(c, k['ear'], np.maximum(L.step(.060, .076, ax), L.step(.060, .076, H[:, 1]) * L.step(.028, .040, ax)) * L.step(.045, .025, H[:, 2]) * L.step(-.13, -.10, H[:, 1]))
        if 'motif' in p:
            c = p['motif'](c, q, P, H, head)
        tips = L.step(.45, 1.0, q.s1) * L.step(.30, .60, q.r1)
        c = L.mix(c, k['tips'], tips * k.get('tipped', .3))
        return c * (1 + .13 * (q.q - .5))[:, None]
    return coat


def tour_de_cou(b, fields, hd, p, y=.632, z=-.402, lift=.008, n=48, tilt=(0, .62, -.78)):
    P, out = R.tour([fields['tete']], (0, y, z), tilt, (0, -.78, -.62), n, p.get('collar', lift), reach=.30, smooth=6)
    p['_collar'] = (P, out, L.unit(np.asarray(tilt, float)))
    from scipy.spatial import cKDTree
    tree, wide = cKDTree(P), p.get('clear', .022)
    p['mask'] = lambda q: L.step(wide * .5, wide, tree.query(q)[0]).astype(F)


# --- 135.1 : le mâtin de garde -------------------------------------------------------------------------------------------------

CENDRE = dict(flank=(74, 67, 60), saddle=(54, 49, 46), belly=(92, 83, 72), chest=(116, 107, 94), leg=(70, 60, 51), paw=(60, 51, 44), tail=(56, 51, 47), tail_tip=(36, 33, 32), skull=(62, 56, 52),
              cheek=(84, 77, 69), muzzle=(52, 46, 43), chin=(112, 104, 92), brow=(104, 97, 86), ear=(27, 24, 24), tips=(124, 115, 101), tipped=.35)
CENDRES = At.Palette.of((34, 31, 30), (52, 47, 44), (70, 63, 57), (90, 82, 73), (114, 105, 93), (138, 129, 114), root=.62)


def rayures(c, q, P, H, head):
    """Bringé : des rayures noires, brisées, qui suivent les côtes."""
    u = P[:, 2] * 1.0 + .45 * (P[:, 1] - .5) + .050 * L.fbm(P, 9, 2, 21)
    w = L.step(-.05, .75, np.sin(u * 104 + 3.0 * L.fbm(P, 8, 2, 5)) + 1.1 * L.fbm(P, 22, 2, 9))
    return c * (1 - .50 * w * (.45 + .55 * L.step(-.2, .3, L.fbm(P, 6, 2, 14))) * (1 - .75 * head) * L.step(.08, .20, P[:, 1]))[:, None]


def poil_dur(b, cut, hd, p, dressed):
    """Poil de fer : court, raide, en épis ; barbe et sourcils."""
    f_ = lambda q: hd.inv(q)
    both = At.reunir(dressed['tete'][0], dressed['corps'][0], .020)
    how = dict(wide=.19, lift=.20, segs=2, thick=.40, spread=.34, jitter=.26)
    cut('corps', .021, lambda q, n: L.step(-.35, 0, n[:, 1]), long=1.10, **how)
    cut('corps', .021, lambda q, n: L.step(-.3, -.6, n[:, 1]) * band(q[:, 2], -.34, .26), long=1.15, sag=.35, **how)
    cut('corps', .0185, lambda q, n: L.step(-.2, -.6, n[:, 2]) * L.step(-.24, -.30, q[:, 2]), long=1.20, sag=.25, **how)
    cut('corps', .0135, lambda q, n: L.step(.37, .42, q[:, 2]), long=.95, **how)
    cut('tete', .0175, lambda q, n: L.step(-.045, -.070, f_(q)[:, 2]), long=1.15, field=both, **how)
    cut('tete', .0115, lambda q, n: L.step(-.09, -.07, f_(q)[:, 2]) * L.step(.035, .005, f_(q)[:, 2]) * L.step(-.02, .02, f_(q)[:, 1]), long=1.1, wide=.24, lift=.26, segs=2)
    cut('tete', .0080, lambda q, n: near(f_(q), (.036, .046, .066), (.020, .012, .022), .4, True), long=1.40, wide=.20, lift=.34, segs=3, sag=.30, closed=True)          # sourcils
    cut('tete', .0078, lambda q, n: L.step(-.040, -.054, f_(q)[:, 1]) * L.step(.045, .075, f_(q)[:, 2]) * L.step(.02, -.3, n[:, 1]), long=1.35, wide=.17, lift=.20, segs=3, sag=.75, closed=True)   # barbe
    cut('tete', .0082, lambda q, n: near(f_(q), (.036, -.030, .125), (.016, .016, .040), .5, True), long=1.05, wide=.20, lift=.20, segs=3, sag=.6, closed=True)          # moustaches
    for n in ('avant', 'arriere'):
        cut(n, .0165, lambda q, m: L.step(.24, .28, q[:, 1]), long=1.05, **how)
        cut(n + '_bas', .013, lambda q, m: L.step(.02, .3, m[:, 2]) * band(q[:, 1], .06, .20, .02), long=1.5, wide=.20, lift=.22, segs=2, sag=.3)


def garde(b, dressed, hd, p, cut):
    """Collier de cuir ferré à pointes, bout de chaîne cassée."""
    P, out, ax = p['_collar']
    b.swatches['cuir'] = T.Swatch(C.bande(lambda t: M.leather(t, (32, 25, 21), (70, 54, 42), .046, .012, (96, 80, 58), 3, edge=(78, 60, 44)), .057), .62, .057, 1.3, wrap=True, lie='across')
    b.swatches['metal_fer'] = T.Swatch(C.metal(*C.FER, 4), .20, .12, 1.2, wrap=True, lie='across')
    bag = L.Kitbag()
    R.cercle(bag, 'cuir', P, out, ax, .046, .0065, .30)
    n = len(P)
    for k in range(2, n, 4):                                                                   # pointes et clous, en quinconce
        q, o = P[k] + out[k] * .0062, out[k]
        if n * .35 < k < n * .65:
            K.dome(bag, 'metal_fer', q, o, .0085, .6, 7)
        else:
            K.spike(bag, 'metal_fer', q, o, .0088, .030, 6)
        j = (k + 2) % n
        for e in (-.0135, .0135):
            K.dome(bag, 'metal_fer', P[j] + out[j] * .0062 + ax * e, out[j], .0044, .55, 6)
    low, o = P[0] + out[0] * .008, out[0]
    K.link(bag, 'metal_fer', low + o * .010, ax, [1, 0, 0], .036, .032, .0046, 6, 12)
    line = [low + o * .020, low + np.array([.004, -.045, -.008]), low + np.array([.012, -.088, .004]), low + np.array([.012, -.128, .014])]
    chest = dressed['corps'][0]
    line = [line[0]] + [q + chest.normal(q[None], .02)[0] * max(.012 - float(chest.value(q[None])[0]), 0) for q in np.array(line[1:])]
    R.chaine(bag, 'metal_fer', line, .032, .0044, [np.array([0, .1, -1.0])] * 4, seg=9)
    b.bag('tete', bag, angle=40)


def balafre(line, color=(118, 88, 78)):
    """Une vieille balafre sur la face (points dans le repère de la tête)."""
    def more(t, c, h, H):
        return A.scar(t, c, h, p_line[0], .0052, color)
    p_line = [None]

    def set_(f, hd):
        p_line[0] = f.line(hd.pts(line), 18)
    more.set = set_
    return more


# --- 135.2 : le chien du bourg ----------------------------------------------------------------------------------------------------

CUIVRE = dict(flank=(128, 74, 38), saddle=(104, 56, 29), belly=(172, 156, 130), chest=(178, 164, 140), leg=(166, 146, 118), paw=(176, 162, 138), tail=(118, 66, 35), tail_tip=(180, 166, 142), skull=(116, 64, 33),
              cheek=(140, 86, 48), muzzle=(172, 156, 132), chin=(178, 164, 142), brow=(152, 98, 56), ear=(92, 48, 26), tips=(170, 112, 62), tipped=.22, sock=.24, bib=1.0)
CUIVRES = At.Palette.of((78, 40, 23), (102, 56, 29), (126, 74, 38), (150, 96, 54), (148, 128, 100), (172, 154, 126), (188, 174, 150), root=.70)


def panache(c, q, P, H, head):
    """Grandes taches cuivre sur blanc : liste au front, collerette blanche, quelques mouchetures."""
    white = np.array((180, 166, 144), F)
    ax = np.abs(H[:, 0])
    blaze = L.step(.017, .008, ax - .010 * L.step(.06, .13, H[:, 2]) - .004 * L.fbm(P, 30, 2, 3)) * head * L.step(-.05, -.01, H[:, 2] + H[:, 1] * .5)
    ring = L.step(.055, .030, np.abs(P[:, 2] + .335 - .25 * (P[:, 1] - .55)) + .020 * L.fbm(P, 12, 2, 6)) * (1 - head)
    c = L.mix(c, white, np.maximum(blaze, ring * .95))
    e1, _, _ = L.cells(P, 62, 9)
    dots = L.step(.26, .16, e1) * np.maximum(L.step(.10, .13, H[:, 2]) * head, L.step(.30, .22, P[:, 1]) * .8)
    return L.mix(c, np.array((112, 66, 40), F), dots * .55)


def soie(b, cut, hd, p, dressed):
    """Poil long et souple : poitrail, culottes, franges des oreilles et des pattes, panache."""
    f_ = lambda q: hd.inv(q)
    both = At.reunir(dressed['tete'][0], dressed['corps'][0], .020)
    how = dict(wide=.20, segs=4, wave=.16, turns=.9, thick=.36, blunt=.14, spread=.26, jitter=.13)
    lock = lambda *a, **k: C.onduler(cut, *a, **{**how, **k})
    lock('corps', .026, lambda q, n: L.step(.1, .5, n[:, 1]) * L.step(.37, .33, q[:, 2]), long=1.15, lift=.06, segs=3)
    lock('corps', .024, lambda q, n: L.step(.25, .55, np.abs(n[:, 0])) * band(q[:, 1], .38, .58) * band(q[:, 2], -.34, .34), long=1.25, lift=.06, sag=.3, segs=3)
    lock('corps', .020, lambda q, n: L.step(-.45, -.75, n[:, 1]) * band(q[:, 2], -.32, .24), long=1.35, lift=.12, sag=.7, closed=True)
    lock('corps', .0175, lambda q, n: L.step(-.2, -.6, n[:, 2]) * L.step(-.24, -.30, q[:, 2]), long=1.35, lift=.10, sag=.6, segs=5, closed=True)
    lock('corps', .0120, lambda q, n: L.step(.365, .40, q[:, 2]) * L.step(.35, -.2, n[:, 1] - .6 * n[:, 2]), long=1.35, lift=.22, sag=.70, wide=.17, segs=5, follow=.25, closed=True)    # panache
    lock('corps', .0125, lambda q, n: L.step(.38, .42, q[:, 2]), long=1.25, lift=.08, segs=4)
    lock('tete', .0185, lambda q, n: L.step(-.050, -.075, f_(q)[:, 2]), long=1.25, lift=.08, sag=.3, field=both)
    lock('tete', .0150, lambda q, n: near(f_(q), (.070, -.060, -.030), (.040, .060, .050), .5, True), long=1.2, lift=.12, sag=.5, field=both)
    lock('tete', .0092, lambda q, n: L.step(.066, .078, np.abs(f_(q)[:, 0])) * L.step(-.012, -.045, f_(q)[:, 1]) * L.step(-.05, -.02, f_(q)[:, 2]), long=1.15, wide=.18, lift=.06, sag=.7, closed=True)      # oreilles
    for n in ('avant', 'arriere'):
        lock(n, .0170, lambda q, m: L.step(.25, .29, q[:, 1]) * L.step(.55, .1, m[:, 2]), long=1.15, lift=.07, sag=.3, segs=3)
        lock(n, .0110, lambda q, m: L.step(.25, .6, m[:, 2]), long=1.35, lift=.18, sag=.8, follow=.3, closed=True)
        lock(n + '_bas', .0100, lambda q, m: L.step(.25, .6, m[:, 2]) * band(q[:, 1], .05, .22, .02), long=1.20, lift=.18, sag=.8, follow=.3, closed=True, segs=3)


def bourg(b, dressed, hd, p, cut):
    """Collier de cuir rouge clouté de laiton, boucle, plaque gravée et grelot."""
    P, out, ax = p['_collar']
    b.swatches['cuir'] = T.Swatch(C.bande(lambda t: M.leather(t, (72, 18, 15), (126, 36, 27), .028, .009, (172, 140, 88), 3, edge=(140, 62, 42)), .036), .62, .036, 1.7, wrap=True, lie='across')
    b.swatches['metal_laiton'] = T.Swatch(C.metal(*C.LAITON), .16, .12, 1.4, wrap=True, lie='across')

    def plate(u, v):                                                                           # plaque ronde : une tour et trois étoiles en creux
        a = u * math.tau
        x, y = v * np.sin(a), v * np.cos(a)
        g = L.fbm(np.stack([x * 5, y * 5, x * 0], 1).astype(F), 1.3, 3, 4)
        c = L.mix((108, 74, 30), (190, 144, 70), np.clip(.55 + .5 * g, 0, 1))
        tower = L.step(.25, .20, np.abs(x)) * band(y, -.55, .12, .02) + L.step(.33, .28, np.abs(x)) * band(y, .12, .34, .02) * L.step(-.2, .2, np.sin(x * 26 + 1.6))
        door = L.step(.10, .06, np.hypot(x, np.maximum(y + .42, 0)))
        c = c * (1 - .55 * np.clip(tower - door, 0, 1))[:, None]
        ring = np.exp(-((v - .86) / .035) ** 2)
        return c * (1 - .5 * ring)[:, None]
    b.swatches['metal_plaque'] = T.Swatch(plate, .04, .04, 2.2, unit=True)
    bag = L.Kitbag()
    R.cercle(bag, 'cuir', P, out, ax, .028, .0050, .35)
    n = len(P)
    for k in range(3, n - 2, 3):
        K.dome(bag, 'metal_laiton', P[k] + out[k] * .0048, out[k], .0048, .55, 7)
    k = n - 7                                                                                  # boucle, de côté
    K.buckle(bag, 'metal_laiton', P[k] + out[k] * .0052, out[k], P[(k + 1) % n] - P[k - 1], .026, .036, .0030)
    low = P[0] + out[0] * .006
    K.closed_tube(bag, 'metal_laiton', [low + np.array([0, -.010 + math.cos(a) * .0095, math.sin(a) * .0095]) for a in np.arange(12) / 12 * math.tau], .0020, 5, [1, 0, 0])
    c = low + np.array([0, -.038, -.004])
    N = L.unit(out[0] * .75 + np.array([0, .15, -.6]))
    up = L.unit(np.array([0, 1.0, 0]) - N * N[1])
    s = np.cross(up, N)
    a = np.arange(20) / 20 * math.tau
    ring = lambda r, h: c + N * h + r * (np.cos(a)[:, None] * up + np.sin(a)[:, None] * s)
    bag.grid('metal_plaque', np.array([ring(.0002, .0016), ring(.0165, .0014), ring(.0185, .0026), ring(.0205, .0016), ring(.0205, -.0016), ring(.0002, -.0018)]), np.array([0, .78, .87, .97, 1.0, 1.0]), np.linspace(0, 1, 21), closed=True)
    b.bag('tete', bag, angle=45)


# --- 135.3 : le chien des pêcheurs -----------------------------------------------------------------------------------------------------

EMBRUN = dict(flank=(40, 34, 33), saddle=(32, 28, 29), belly=(46, 38, 35), chest=(168, 158, 138), leg=(38, 33, 32), paw=(164, 153, 133), tail=(34, 30, 30), tail_tip=(160, 149, 129), skull=(36, 31, 31),
              cheek=(44, 37, 35), muzzle=(150, 138, 118), chin=(166, 154, 134), brow=(56, 46, 40), ear=(30, 26, 27), tips=(96, 70, 48), tipped=.42, sock=.12, bib=1.0)
EMBRUNS = At.Palette.of((27, 24, 25), (38, 33, 32), (52, 43, 39), (74, 58, 47), (100, 76, 55), (146, 134, 114), (172, 160, 140), root=.62)


def bouclettes(b, cut, hd, p, dressed):
    """De petites mèches en crochet par-dessus les boucles ; moustache et barbe qui frisent."""
    f_ = lambda q: hd.inv(q)
    both = At.reunir(dressed['tete'][0], dressed['corps'][0], .020)
    wool = lambda q: L.step(.017, .028, cut.guide(q)[1])
    how = dict(wide=.30, lift=.30, segs=3, thick=.44, spread=.35, jitter=1.2, closed=True)
    for bow in (1.7, -1.7):
        cut('corps', .034, lambda q, n: wool(q), long=.62, bow=bow, **how)
        cut('tete', .030, lambda q, n: wool(q) * L.step(-.03, -.06, f_(q)[:, 2]), long=.60, bow=bow, field=both, **how)
        cut('tete', .0165, lambda q, n: wool(q) * L.step(-.05, -.02, f_(q)[:, 2]) * L.step(-.10, -.07, f_(q)[:, 1]), long=.60, bow=bow, **how)
        for n in ('avant', 'arriere'):
            cut(n, .026, lambda q, m: wool(q), long=.70, bow=bow, **how)
            cut(n + '_bas', .020, lambda q, m: wool(q), long=.70, bow=bow, **how)
    C.onduler(cut, 'tete', .0085, lambda q, n: L.step(-.038, -.052, f_(q)[:, 1]) * L.step(.045, .075, f_(q)[:, 2]) * L.step(.1, -.3, n[:, 1]), long=1.15, wide=.22, lift=.16, sag=.7, wave=.35, turns=1.3, hook=.8, closed=True, segs=4)
    C.onduler(cut, 'tete', .0085, lambda q, n: near(f_(q), (.036, -.026, .122), (.016, .018, .042), .5, True), long=1.0, wide=.24, lift=.18, sag=.6, wave=.35, turns=1.3, hook=.8, closed=True, segs=4)


def port(b, dressed, hd, p, cut):
    """Collier de cordage, flotteurs de liège, os gravé d'un poisson, moule et coquille."""
    import e134_mouton as S
    P, out, ax = p['_collar']
    b.swatches['corde'] = R.corde((74, 64, 46), (156, 140, 106), 5)
    b.swatches['liege'] = T.Swatch(M.cork_tile((112, 76, 46), (172, 126, 80), 3), .05, .06, 1.4, unit=True)
    b.swatches['coquille'] = T.Swatch(S.coquille((176, 158, 130), (118, 74, 54)), .05, .05, 1.8, unit=True)
    b.swatches['moule'] = T.Swatch(M.leaf_tile((26, 30, 44), (70, 80, 104), (120, 124, 134), 3), .04, .02, 1.6, unit=True)

    def bone(t):                                                                               # plaque d'os, un poisson gravé
        _, h = M.ivory(t, (150, 134, 104), (194, 182, 154), 4)
        c = L.mix((142, 128, 100), (176, 164, 136), np.clip(.5 + .6 * L.fbm(t.P, 90, 3, 4), 0, 1))
        s, v = t.S / .056 - .5, t.V / .030
        spindle = .27 * np.sqrt(np.clip(1 - ((s + .06) / .30) ** 2, 0, 1)) * (1 - .35 * L.step(-.1, .24, s))     # silhouette pleine, écailles en réserve
        body = L.step(.02, -.02, np.abs(v) - spindle) * (np.abs(s + .06) < .30)
        scales = L.step(.30, .10, np.abs(np.hypot(np.mod(s * 16, 1) - .9, np.mod(v * 7 + .5 * np.floor(s * 16), 1) - .5) - .55)) * L.step(-.16, -.12, s) * L.step(.20, .16, s)
        tail = L.step(.03, .0, np.abs(v) - (s - .18) * 1.5) * L.step(.0, .02, np.abs(v) - (s - .30) * 1.4) * band(s, .20, .42, .01)
        fin = L.step(.02, -.01, np.abs(s - .02) - (.40 - np.abs(v)) * .8) * band(v, .20, .38, .02)
        eye = L.step(.045, .025, np.hypot(s + .25, (v - .05) * .55))
        line = np.clip(np.maximum.reduce([body * (1 - .75 * scales), tail, fin]) - eye, 0, 1)
        return L.mix(c, (54, 38, 26), line * .85), h - .0004 * line
    b.swatches['os'] = T.Swatch(bone, .056, .036, 2.4, lie='across', v0=-.018)
    bag = L.Kitbag()
    n = len(P)
    for turn in (0, 1):
        w = np.arange(n) / n * math.tau * 6 + turn * math.pi
        K.closed_tube(bag, 'corde', P + out * (.0060 + .0028 * np.cos(w))[:, None] + ax * (.0048 * np.sin(w))[:, None], .0056, 6, ax, ref=K.CORD)
    for i in (5, 9, 13, -5, -9, -13):
        q, o = P[i] + out[i] * .0120, out[i]
        t = L.unit(P[(i + 1) % n] - P[i - 1])
        L.tube(bag, 'liege', [q - t * .0125, q - t * .0110, q, q + t * .0110, q + t * .0125], [.0050, .0105, .0120, .0105, .0050], 10, up=o, unit=True)
    drop, o = np.array([0, -1.0, 0]), out[0]
    for i, size, kind in ((0, .040, 'os'), (-4, .027, 'coquille'), (4, .027, 'coquille')):
        q = P[i] + out[i] * .010
        e = q + drop * .015 + out[i] * .006
        K.rope(bag, 'corde', [q, e], .0021, sides=4)
        if kind == 'os':
            N = L.unit(out[i] * .8 + np.array([0, .1, -.6]))
            v = L.unit(np.cross([0, 1.0, 0], N))                                               # la plaque pend en long, de travers
            w = np.cross(N, v)
            g = []
            for s_, h in ((-.5, .55), (-.46, .85), (-.3, 1.0), (.3, 1.0), (.46, .85), (.5, .55)):
                m = e + drop * .014 + v * s_ * .056
                g.append([m - w * h * .015, m - w * h * .015 + N * .0035, m + w * h * .015 + N * .0035, m + w * h * .015])
            bag.grid('os', np.array(g), np.array([.0, .0025, .011, .045, .0535, .056]), np.array([-.0165, -.015, .015, .0165, .017]), closed=True, caps=True)
        else:
            S.petoncle(bag, 'coquille', e, L.unit(drop + out[i] * .25), out[i], size, ribs=7)
    b.bag('tete', bag, angle=50)


BLESSURE = balafre([(-.012, .050, .064), (-.026, .030, .084), (-.034, .004, .104), (-.036, -.018, .124)])

DOGS = {
    1: dict(titre='Le mâtin de garde', texte='Fer des brumes : grand chien bringé au poil de fer, barbe et sourcils gris, oreille déchirée, collier à pointes et chaîne cassée', colors=CENDRE, palette=CENDRES, coat=robe, motif=rayures,
            ears=('pend', 'rat'), ear=.98, ear_wide=.98, ear_out=.001, long=1.06, muzzle=1.14, flews=1.18, bulk=1.02, depth=1.10, ribs=.8, neck=1.06, hair=.032, ruff=.044, face=.010, crown=.017, beard=.034, brow=.022, fringe=.010, feather=.024, plume=.034, sock=.014,
            tail=[(0, .545, .335), (0, .555, .440), (0, .600, .540), (0, .680, .615)], strands=6, messy=.30, lock=.20, puff=.10, bone=1.30, paw=1.14, open=.66, slant=.20, eye=((168, 112, 40), (92, 54, 20)), nose=(34, 31, 32),
            ear_in=(74, 58, 52), ear_hair=(88, 78, 68), collar=.007, clear=.030, before=lambda b, f, hd, p: (tour_de_cou(b, f, hd, p), BLESSURE.set(f['tete'], hd)), skin=BLESSURE, mane=poil_dur, after=garde),
    2: dict(titre='Le chien du bourg', texte="Guilde des hauts bourgs : chien de berger cuivre et crème au long poil soyeux, collier rouge clouté, plaque de laiton gravée d'une tour", colors=CUIVRE, palette=CUIVRES, coat=robe, motif=panache,
            ears=('pend', 'pend'), ear=1.05, long=1.0, muzzle=.96, flews=.95, jaw=.24, hair=.040, ruff=.066, face=.0080, crown=.014, beard=.012, brow=.010, fringe=.046, feather=.052, plume=.100, sock=.013, belly=.052,
            tail=[(0, .545, .335), (0, .575, .440), (0, .655, .530), (0, .765, .575)], strands=11, puff=.11, fine=.55, open=.95, slant=.04, eye=((122, 74, 34), (62, 34, 16)), nose=(38, 32, 32), rim=(34, 24, 20), ear_in=(140, 96, 78),
            claw=(120, 104, 86), collar=.007, clear=.020, before=lambda b, f, hd, p: tour_de_cou(b, f, hd, p), mane=soie, after=bourg),
    3: dict(titre='Le chien des pêcheurs', texte="Os, corne et mer : chien d'eau noir et blanc à la toison bouclée, collier de cordage, flotteurs de liège et os gravé", colors=EMBRUN, palette=EMBRUNS, coat=robe,
            ears=('pend', 'pend'), ear=1.30, ear_wide=1.16, ear_out=.010, long=.90, muzzle=1.10, flews=1.0, neck=1.04, bulk=1.03, hair=.042, ruff=.046, face=.0085, crown=.036, beard=.028, brow=.015, fringe=.036, feather=.036, plume=.046, sock=.030, toe=.012, belly=.040,
            curls=.33, dome=.55, tail=[(0, .545, .335), (0, .590, .425), (0, .680, .490), (0, .785, .495)], tail_r=[.032, .028, .028, .024], open=.92, slant=.02, eye=((128, 80, 36), (64, 38, 18)), nose=(32, 29, 31), collar=.011, clear=.020,
            before=lambda b, f, hd, p: tour_de_cou(b, f, hd, p), mane=bouclettes, after=port),
}

CHOIX = {'numero': 135, 'element': 'Les poules et les chiens', 'choix': {k: {'titre': t, 'texte': ''} for k, t in TITLES.items()}}


def build(folder, key):
    k, kind = key.split('-')
    name = '135-%s-%s' % (k, kind)
    if kind == 'chien':
        return D.chien(folder, name, dict(DOGS[int(k)]), CHOIX['element'])
    import poules
    return poules.poule(folder, name, int(k), CHOIX['element'])


if __name__ == '__main__':
    C.commande(build, ['%d-%s' % (k, kind) for k in (1, 2, 3) for kind in ('chien', 'poule')])
