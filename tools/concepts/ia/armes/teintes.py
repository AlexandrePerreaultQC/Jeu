"""Les matières des trois familles, prêtes à l'emploi : chaque fonction rend une recette (t -> couleur, relief).
.1 « Fer des brumes », .2 « Guilde des hauts bourgs », .3 « Os, corne et mer ». Les couleurs sont réglées pour le moteur du
jeu, qui les éclaircit et les bleuit : elles paraissent sombres et chaudes ici."""
from forge import *  # noqa: F401,F403

CUIRS = {                                                                  # sombre, clair
    'noir': ((26, 23, 21), (66, 57, 50)), 'brun': ((44, 35, 28), (98, 78, 60)), 'gris': ((44, 40, 37), (92, 84, 76)), 'tan': ((60, 40, 26), (124, 86, 56)),
    'marron': ((42, 25, 18), (98, 60, 40)), 'rouge': ((52, 18, 16), (112, 42, 34)), 'basane': ((92, 68, 44), (150, 116, 78)), 'creme': ((112, 98, 76), (178, 160, 128))}
METAUX = {
    'acier': ((44, 42, 40), (150, 145, 136)), 'noirci': ((42, 40, 39), (70, 68, 64)), 'fer': ((48, 46, 44), (118, 114, 108)), 'argent': ((58, 55, 51), (120, 115, 106)),
    'laiton': ((92, 65, 32), (186, 147, 84)), 'or': ((96, 62, 24), (200, 152, 76)), 'bronze': ((62, 46, 29), (140, 106, 64)), 'cuivre': ((72, 40, 26), (150, 92, 60))}
VERTS = ((40, 56, 50), (84, 104, 92))                                      # le vert-de-gris
MOUSSE = ((38, 54, 48), (92, 112, 98), 0.80)
VIEIL_OS = ((112, 98, 76), (200, 184, 152))
FIL = ((60, 58, 55), (132, 127, 119))                                      # le tranchant de l'acier corroyé


def cuir_gras(teinte, seed=0, plis=0.6, usure=0.5, sens=(12, 58, 12)):
    """Cuir pleine fleur graissé : grain serré, nuances larges, rides en travers, saillies lustrées. teinte : un nom de CUIRS, ou deux couleurs."""
    low, high = CUIRS[teinte] if isinstance(teinte, str) else teinte

    def peint_(t):
        a, m = bruit(t, 8, 4, seed + 1), bruit(t, 40, 3, seed + 2)
        c = L.mix(low, high, np.clip(0.42 + 0.36 * a + 0.15 * m, 0, 1))
        d1, d2, k = L.pmap(lambda p: L.cells(p, 430, seed + 4), t.P)
        pore = L.step(0.24, 0.0, d2 - d1) * t.fine(0.0013)
        q = t.P * np.asarray(sens, F) + 0.55 * bruit(t, 14, 2, seed + 5)[:, None]
        ride = L.step(0.82, 0.99, L.pmap(lambda p: L.ridges(p, 1.0, 2, seed + 6), q)) * L.step(-0.15, 0.35, bruit(t, 9, 2, seed + 7)) * plis
        c = c * (1 - 0.15 * pore - 0.34 * ride + 0.05 * (k - 0.5) * t.fine(0.0013))[:, None]
        us = np.clip(t.E * 0.65 + usure * 0.30 * L.step(0.10, 0.55, bruit(t, 22, 3, seed + 9)) + np.clip(t.C1, 0, 200) * 0.0009 * usure, 0, 0.9)
        c = L.mix(c, np.minimum(np.asarray(high, F) * 1.32 + 6, 255), us)
        c = c * (1 - 0.34 * t.D - 0.30 * L.step(0.95, 0.60, t.O))[:, None]
        return c, -0.00010 * pore - 0.0006 * ride + 0.0003 * m
    return peint_


def noirci(seed=0, half=0.030, dessin=None, bord_=None):
    """L'acier corroyé du « Fer des brumes », noirci. dessin(t) : un motif d'argent incrusté (0 à 1)."""
    def peint_(t):
        c, h = corroye(t, ((t.V / (2 * half)) % 1 - 0.5) * 2 * half, t.S, half, 0.97, 2, 0.040, *METAUX['noirci'], seed, FIL, 3.0)
        c = c * (0.80 + 0.45 * L.step(-0.10, 0.70, t.N[:, 1] + 0.1 * bruit(t, 8, 2, seed + 5)))[:, None]
        if dessin is not None:
            c, h = incruster(t, c, h, dessin(t), ((104, 100, 93), (184, 178, 165)), seed, worn=0.12)
        return L.mix(c, np.minimum(np.asarray(FIL[1], F) * 1.1, 255), np.clip(t.E * 0.5, 0, 1)), h
    return peint_


def metal(teinte, seed=0, ternis=0.4):
    """Un métal poli, sombre au creux : laiton, or, argent, cuivre."""
    return lambda t: poli(t, *METAUX[teinte], seed, (22, 21, 22) if teinte == 'argent' else (58, 42, 26), 0.60 if teinte == 'argent' else ternis)


def dorure(t, teinte='or', seed=0):
    """Une feuille de métal posée en dessin : la couleur seule, sans l'ombre ni la patine de la pièce."""
    low, high = METAUX[teinte]
    return L.mix(low, high, np.clip(0.58 + 0.32 * bruit(t, 26, 3, seed + 1) + 0.12 * bruit(t, 90, 2, seed + 2), 0.15, 1))


def fer_noir(seed=0, rust=0.10, hammer=0.7, k=1.0):
    return lambda t: fer(t, tuple(k * x for x in METAUX['fer'][0]), tuple(k * x for x in METAUX['fer'][1]), seed, rust, hammer)


def bronze(seed=0, amount=0.14, creux=0.0):
    """Le bronze de la mer ; creux : la mousse verte au fond des creux."""
    def peint_(t):
        c, h = vert(t, *METAUX['bronze'], seed=seed, amount=amount, green=VERTS)
        if creux:
            c = L.mix(c, L.mix(MOUSSE[0], MOUSSE[1], np.clip(0.5 + 0.6 * bruit(t, 60, 2, seed + 61), 0, 1)), np.clip(t.D * 0.9 + L.step(0.92, 0.55, t.O) * 0.75, 0, 0.85) * creux)
        return c, h
    return peint_


def os_vieux(seed=0, axis=1, fissure=0.3, k=1.0):
    """Le vieil os de baleine : fissures brunes, creux sombres."""
    def peint_(t):
        c, h = os_(t, tuple(k * x for x in VIEIL_OS[0]), tuple(k * x for x in VIEIL_OS[1]), seed, axis=axis)
        if fissure:
            c = L.mix(c, (58, 46, 34), L.step(0.030, 0.008, np.abs(bruit(t, 26, 3, seed + 7))) * L.step(0.0, 0.5, bruit(t, 9, 2, seed + 8)) * fissure)
        return c * (1 - 0.35 * t.D)[:, None], h
    return peint_


def verre_mer(at, normal, r, seed=0):
    """Une bille de verre marin, avec son reflet."""
    n = L.unit(np.asarray(normal, float))
    u = L.unit(np.cross((0, 1, 0), n) + 1e-6)
    v = np.cross(n, u)

    def peint_(t):
        p = (t.P - np.asarray(at, F)) / r
        x, y = p @ u.astype(F), p @ v.astype(F)
        d = np.hypot(x, y)
        c = L.mix((10, 34, 36), (70, 134, 128), np.clip(0.55 + 0.5 * bruit(t, 90, 2, seed) - 0.45 * d + 0.35 * y, 0, 1))
        return L.mix(c, (226, 246, 240), L.step(0.20, 0.10, np.hypot(x + 0.32, y - 0.36))), 0 * d
    return peint_


def plumage(seed=0, low=(15, 15, 18), high=(48, 51, 58), lustre=(58, 74, 92)):
    """Des plumes noires : barbes obliques, tuyau clair, un lustre bleu. S suit la plume, V en fait le tour."""
    def peint_(t):
        barbe = 0.5 + 0.5 * np.sin((t.S + np.abs(((t.V / 0.010) % 1) - 0.5) * 0.010) * 2600)
        a = bruit(t, 26, 3, seed + 1)
        c = L.mix(low, high, np.clip(0.36 + 0.30 * a + 0.26 * barbe, 0, 1))
        return L.mix(c, lustre, L.step(0.15, 0.75, a + 0.35 * t.N[:, 1]) * 0.42), 0.0001 * barbe
    return peint_
