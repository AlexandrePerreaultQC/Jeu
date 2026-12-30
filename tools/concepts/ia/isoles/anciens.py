"""L'arène des anciens (132.1) : des pierres noires dressées en cercle, leurs visages aux yeux allumés, et la dalle fendue où veille le sorcier.
Chaque morceau se dessine seul, de face vers +z, le pied à y = 0 ; le cercle les reprend. La pierre et ses signes sont ceux de la 128.1."""
from chasse import *  # noqa: F401,F403
from chasse import Ch  # noqa: F401
from arbres import autour, plantes, poser_rocher, rocher, tapisser
from batir import pave
from camp import os_long, pendeloque
from colosses import OEIL_ANCIEN
from e104_taverne import os_courbe
from e127_grands_arbres import mort_1
from e128_pierres_levees import Face, bande_de_runes, graver, grille, rune_1
from e92_lanternes import braises, feu
from e99_camp import terre_battue
from epave import bouclier
from grottes import surface
from pierres import ribbon, spiral
from ruine import Ruine, lambeau

NOIRE = np.array((0.50, 0.53, 0.60))                                                         # la pierre, ses gravures, leur lueur (celles de la 128.1)
GRAVEE, LUEUR, OMBRE = (0.66, 0.74, 0.82), (0.44, 0.72, 0.96), (0.05, 0.08, 0.12)
MOUSSE = (0.70, 0.75, 0.62)
TISSU = (0.34, 0.45, 0.56)
OS_ = np.array((0.88, 0.87, 0.82))
RAYON = 13.0                                                                                 # du milieu de la dalle aux grandes pierres


def dresser(b, rng, large, haut, epais, graine, penche=0.0, plans=16, mousse=0.045, plate=False):
    """Une pierre dressée ; plate : son sommet est taillé à plat, pour porter un linteau. Rend sa face, pour y graver."""
    lit = unit(np.array((0.96, 0.10, 0.26)))
    p, f = rocher(np.random.default_rng(graine), (large * 1.12, haut * 1.10, epais * 1.05), plans, 4, 0.022, (lit, 7, 0.022), ((0.8, 0.020), (0.22, 0.007)), 0.35, 0.62)
    p[:, 1] *= haut * (1.22 if plate else 1.0) / p[:, 1].max()
    k = np.interp(p[:, 1], (0, haut * 0.3, haut * 0.75, haut), (1.10, 1.06, 1.0, 1.0) if plate else (1.10, 1.06, 0.98, 0.90))
    p[:, 0] = p[:, 0] * k + penche * p[:, 1]
    p[:, 2] *= k
    if plate:
        p[:, 1] = np.minimum(p[:, 1], haut + 0.03 * np.sin(p[:, 0] * 5 + graine) + 0.02 * np.sin(p[:, 2] * 8))
    pierre = poser_rocher(b, rng, p, f, (0, 0, 0), 'roc', NOIRE, 0.18, 0, 0.07, (0.66, 0.66, 0.58), lit)
    if mousse:
        tapisser(b, pierre, rng, tint=MOUSSE, seuil=0.68, epais=mousse, tache=0.9, force=0.36, vers_=(0.25, 1.0, -0.35), graine=graine)
    return Face(pierre)


def bloc_couche(b, rng, taille, at, graine, lits=5, cap=0.0, mousse=0.045, plans=15):
    """Une pierre brute couchée : un linteau, un moellon de géant ; rend sa face."""
    p, f = rocher(np.random.default_rng(graine), np.asarray(taille, float) * (1.08, 1.12, 1.08), plans, 3 if max(taille) < 1.4 else 4, 0.022, (UP, lits, 0.022), ((0.8, 0.02), (0.22, 0.007)), 0.75, 1.0)
    p[:, 1] -= p[:, 1].min()
    p[:, 1] *= taille[1] / p[:, 1].max()
    pierre = poser_rocher(b, rng, p, f, at, 'roc', tints(rng, NOIRE, 0.05, 0.006), 0.18, cap, 0.07, None, UP)
    if mousse:
        tapisser(b, pierre, rng, tint=MOUSSE, seuil=0.66, epais=mousse, tache=0.7, force=0.36, graine=graine)
    return Face(pierre) if pierre[1][:, 2].max() > 0.3 else None


def au_pied(b, rng, rx, rz, n=9, case=1, haut=(0.30, 0.52), tint=(0.95, 0.92, 0.92), galets=5):
    """Bruyère, fougères et pierres au pied d'une grande pierre."""
    plantes(b, rng, autour(rng, n, 1.02, 1.35) * (rx, 1, rz), case, haut, tint)
    for q in autour(rng, galets, 1.0, 1.45) * (rx, 1, rz):
        k = rng.uniform(0.16, 0.34)
        p, f = rocher(rng, (k * 1.3, k * 0.8, k), 9, 2, 0.04, None, ((0.8, 0.04),), 0.8, 0.40)
        poser_rocher(b, rng, p, f, q, 'roc', NOIRE * rng.uniform(1.0, 1.25), 0.35, rng.uniform(0, 360), 0.05)


# --- Les grandes pierres ------------------------------------------------------------------------------------------------------------

def visage(b, F, qui, c, y, taille):
    """Le visage d'un ancien qui sort de la pierre ; y : la pointe de sa barbe. Les yeux de l'un luisent, l'autre pleure de la lumière."""
    x, h = np.meshgrid(np.linspace(-0.024, 0.024, 7), np.linspace(0.03, 0.115, 7))
    z = float(np.percentile(F.z(c + x.ravel() * taille, y + h.ravel() * taille), 75))
    at = np.array((c, y, z + 0.006 * taille))
    sculpture(b, qui, 'roc', at, Z, UP, 1.0, NOIRE * 1.05, 9000, taille=taille, creux=0.40, grain=1.0)
    for w in (-1, 1):
        if qui == 'ancien':
            boule(b, 'cristal', at + taille * (np.array((w * OEIL_ANCIEN[2], OEIL_ANCIEN[1] - 0.0001, 0.0030))), 0.0082 * taille, (0.52, 0.86, 1.0), 11, 7, 0.50)
        else:
            for k in range(3):
                q = 0.0095 + 0.0042 * k
                P = at + taille * np.array([(w * q, 0.0868, 0.0116), (w * (q + 0.0008), 0.0760, 0.0132), (w * (q + 0.0022), 0.0620 + 0.003 * k, 0.0100)])
                tube(b, 'cristal', spline(P, 12), np.linspace(0.0011, 0.0004, 12) * taille, 5, tint=LUEUR, caps=False)
    return at


def pierre_au_visage(rng, qui='ancien', haut=6.3, large=2.30, epais=1.45, graine=21, case=1, penche=0.0, plate=False):
    """Une pierre dressée ; un ancien la garde, et des lettres descendent de sa barbe."""
    b = Bag()
    F = dresser(b, rng, large, haut, epais, graine, penche, plate=plate)
    T, y = haut * 0.505 / 0.14, haut * 0.375
    c = sum(F.demi(haut * 0.62)) / 2
    visage(b, F, qui, c, y, T)
    m = sum(F.demi(haut * 0.22)) / 2
    for k, x in enumerate((-0.50, 0.0, 0.50)):
        h = np.linspace(y - (0.10 if k == 1 else -0.10), 0.62 + 0.14 * (k != 1), 12)
        graver(b, F, bande_de_runes(rng, np.stack([m + (x * large / 2.3) + 0 * h, h], 1), 0.33, 1.0), 0.030, LUEUR, 'cristal', OMBRE)
    au_pied(b, rng, large * 0.56, epais * 0.62, 10, case, (0.42, 0.75) if case == 0 else (0.32, 0.55), (0.88, 0.96, 0.84) if case == 0 else (0.95, 0.92, 0.92))
    return b


def pierre_au_serpent(rng, k=1.62, grande=True):
    """La pierre 128.1, en plus haut : le serpent qui en fait le tour, ses lettres, le corbeau et le nœud."""
    o = Bag()
    rune_1(o, rng, grande)
    return Bag().merge(o, scale=k)


def pierre_brisee(rng, haut=2.9, large=1.9, epais=1.25, graine=77):
    """Le bas d'une pierre cassée net, et sa tête tombée devant, face au ciel."""
    b = Bag()
    p, f = rocher(np.random.default_rng(graine), (large * 1.12, haut * 1.9, epais * 1.05), 15, 4, 0.022, (unit(np.array((0.96, 0.10, 0.26))), 7, 0.022), ((0.8, 0.02), (0.22, 0.007)), 0.35, 0.62)
    p[:, 1] *= haut * 1.6 / p[:, 1].max()
    coupe = haut + 0.34 * p[:, 0] + 0.10 * np.sin(p[:, 0] * 9) + 0.08 * np.sin(p[:, 2] * 11 + 1)
    p[:, 1] = np.minimum(p[:, 1], coupe)
    pierre = poser_rocher(b, rng, p, f, (0, 0, 0), 'roc', NOIRE, 0.18, 0, 0.07, (0.66, 0.66, 0.58), unit(np.array((0.96, 0.10, 0.26))))
    F = Face(pierre)
    graver(b, F, [spiral(1.9, 60, 0.08) * 0.46 + (0.0, 1.55)], 0.034, GRAVEE)
    h = np.linspace(0.95, 0.35, 8)
    graver(b, F, bande_de_runes(rng, np.stack([-0.35 + 0.9 * np.linspace(0, 1, 8), 0.62 + 0 * h], 1), 0.30, 1.0), 0.028, LUEUR, 'cristal', OMBRE)
    au_pied(b, rng, large * 0.56, epais * 0.62, 9, 0, (0.42, 0.75), (0.88, 0.96, 0.84))
    return b


def linteau(b, rng, long, y, graine=5, haut=1.00, prof=1.45):
    """La pierre couchée qui en relie deux, une course de spirales sur sa face."""
    F = bloc_couche(b, rng, (long, haut, prof), (0, y, 0), graine, 4)
    n = int(long / 0.86)
    X_ = (np.arange(n) - (n - 1) / 2) * long * 0.86 / n
    r = 0.29 * haut
    for i, x in enumerate(X_):
        s = spiral(1.75, 46, 0.10) * r * (1 if i % 2 else -1)
        graver(b, F, [s + (x, y + haut * 0.52)], 0.032, LUEUR if i % 3 == 1 else GRAVEE, 'cristal' if i % 3 == 1 else 'lisse', OMBRE)
    for w in (-1, 1):
        q = np.linspace(-0.44, 0.44, 24) * long * 0.94
        graver(b, F, [np.stack([q, y + haut * (0.52 + w * 0.40) + 0 * q], 1)], 0.022, GRAVEE)
    return F


def corbeau_perche(b, at, cap, k=5.2, rng=None):
    d = turn(cap)
    sculpture(b, 'corbeau', 'ardoise', at, d @ X, UP, 1.0, (0.42, 0.43, 0.48), 1500, taille=k, creux=0.45)


def porte_des_anciens(rng, ecart=4.3, haut=6.1):
    """Deux pierres à visage sous leur linteau, un corbeau dessus."""
    b = Bag()
    b.merge(pierre_au_visage(rng, 'ancien', haut, 2.30, 1.45, 21, 1, plate=True), (-ecart / 2, 0, 0), 5)
    b.merge(pierre_au_visage(rng, 'ancienne', haut, 2.30, 1.45, 34, 0, plate=True), (ecart / 2, 0, 0), -5)
    linteau(b, rng, ecart + 2.7, haut - 0.16, 5)
    corbeau_perche(b, (-0.9, haut + 0.80, 0.25), 200)
    return b


def porte_rompue(rng, ecart=4.0, haut=5.7):
    """Un linteau qui a glissé : un bout sur sa pierre, l'autre au sol."""
    b = Bag()
    b.merge(pierre_au_visage(rng, 'ancien', haut, 2.15, 1.35, 52, 0, plate=True), (-ecart / 2, 0, 0), 6)
    b.merge(pierre_brisee(rng, 2.7, 1.9, 1.25, 77), (ecart / 2, 0, 0), -8)
    o = Bag()
    linteau(o, rng, 5.6, 0, 9, 0.92, 1.3)
    b.merge(o, (ecart / 2 + 0.25, 1.36, 1.05), 0, 0, -30)
    return b


def porte_aux_serpents(rng, ecart=4.1, haut=5.75):
    b = Bag()
    b.merge(pierre_au_serpent(rng, (haut + 0.28) / 3.66), (-ecart / 2, 0, 0), 4)
    b.merge(pierre_au_visage(rng, 'ancienne', haut, 2.20, 1.40, 63, 1, plate=True), (ecart / 2, 0, 0), -6)
    linteau(b, rng, ecart + 2.5, haut - 0.18, 14, 0.95)
    return b


# --- La dalle ------------------------------------------------------------------------------------------------------------------------

class Plan:
    """Un sol plat, à graver comme la face d'une pierre : (u, v) y est (x, -z)."""

    def __init__(self, y):
        self.y = y

    def pose(self, uv, sur=0.0):
        u, v = np.asarray(uv, float).T
        return np.stack([u, 0 * u + self.y + sur, -v], 1), np.broadcast_to(UP, (len(u), 3))


def dalle_fendue(rng, R=4.7):
    """Quatre rangs de pierres autour d'une spirale, une lettre sur chacune ; la lumière monte par les joints et par la fêlure. Rien ne dépasse 12 cm."""
    b = Bag()
    at = lambda s, q, k: np.stack([np.asarray(s, float), np.broadcast_to(np.asarray(k, float), np.shape(s)), -np.asarray(q, float)], -1)
    pt = lambda r, a: np.stack([np.sin(a) * r, np.cos(a) * r], -1)
    a = np.linspace(0, 2 * np.pi, 73)
    P = np.stack([np.stack([np.sin(a) * r, 0 * a + 0.034, np.cos(a) * r], 1) for r in (0.0, R * 0.5, R * 0.985)], 1)
    fond = np.stack([np.broadcast_to(np.array(c), (73, 3)) for c in ((0.42, 0.80, 1.0), (0.34, 0.68, 0.92), (0.10, 0.22, 0.36))], 1)
    surface(b, 'verre', P, P[..., [0, 2]] / 0.9, fond, UP)
    sol = Plan(0.108)
    felure = lambda x: 0.30 * np.sin(x * 1.3 + 0.6) + 0.16 * np.sin(x * 3.1) + 0.22 * x                # la fêlure traverse tout, de gauche à droite

    def pierre_(poly, c, h):
        if np.sum(poly[:, 0] * np.roll(poly[:, 1], -1) - poly[:, 1] * np.roll(poly[:, 0], -1)) < 0:
            poly = poly[::-1]
        pave(b, at, poly, h, 0.030, 'roc', c, rng, 0.050, 0.0)

    for r0, r1, n, t in ((0.0, 0.16, 1, 0.0), (0.18, 0.42, 7, 0.2), (0.44, 0.70, 11, 0.1), (0.72, 1.0, 16, 0.0)):
        for i in range(n):
            a0, a1 = 2 * np.pi * (i + t) / n, 2 * np.pi * (i + 1 + t) / n
            k = 26 if n == 1 else 6
            arc_ = np.linspace(a0, a1, k)
            poly = pt(r1 * R, arc_)[:-1] if n == 1 else np.vstack([pt(r0 * R, arc_), pt(r1 * R, arc_)[::-1]])
            c = tints(rng, NOIRE * 1.14, 0.09, 0.008)
            h = 0.100 + rng.uniform(-0.014, 0.010)
            dessus = poly[:, 1] - felure(poly[:, 0])
            if n > 1 and dessus.min() < -0.08 and dessus.max() > 0.08:                               # la pierre est fendue en deux morceaux
                q = np.concatenate([np.stack([np.linspace(u[0], w[0], 7)[:-1], np.linspace(u[1], w[1], 7)[:-1]], 1) for u, w in zip(poly, np.roll(poly, -1, 0))])
                g = q[:, 1] - felure(q[:, 0])
                for s in (-1, 1):
                    m = q[g * s > 0.075]
                    if len(m) > 3:
                        m = m[np.argsort(np.arctan2(*(m - m.mean(0)).T[::-1]))]
                        pierre_(m, c * rng.uniform(0.94, 1.05), h + s * 0.008)
                continue
            pierre_(poly, c, h)
            if n == 16 or n == 7:
                am, rm = (a0 + a1) / 2, (r0 + r1) / 2 * R
                q = pt(rm, am)
                haut = 0.62 if n == 16 else 0.50
                t_ = np.array((np.cos(am), -np.sin(am)))
                axe = np.stack([q - t_ * haut * 0.75, q + t_ * haut * 0.75])
                graver(b, sol, bande_de_runes(rng, spline(np.vstack([axe[0], q, axe[1]]), 8), haut, 9.0), 0.040, LUEUR, 'cristal', OMBRE)
    graver(b, sol, [spiral(2.3, 90, 0.06) * 0.135 * R], 0.045, LUEUR, 'cristal', OMBRE)
    x = np.linspace(-0.985, 0.985, 60) * R                                                              # ce qui brûle au fond de la fêlure et des joints ronds
    x = x[np.hypot(x, felure(x)) < 0.97 * R]
    ribbon(b, 'cristal', np.stack([x, 0 * x + 0.050, -felure(x)], 1), UP, 0.085, (0.50, 0.82, 1.0))
    for r in (0.17, 0.43, 0.71):
        ribbon(b, 'cristal', np.stack([np.sin(a) * r * R, 0 * a + 0.048, np.cos(a) * r * R], 1), UP, 0.05, (0.40, 0.72, 0.98))
    for w in np.linspace(0, 2 * np.pi, 11, endpoint=False):                                             # une course de petites spirales sur le troisième rang
        graver(b, sol, [spiral(1.5, 30, 0.12) * 0.24 + pt(0.57 * R, w + 0.32)], 0.030, GRAVEE, 'lisse', OMBRE)
    for w in np.linspace(0, 2 * np.pi, 34, endpoint=False):                                             # le bord : des pierres plates, à demi mangées par l'herbe
        k = rng.uniform(0.30, 0.52)
        p, f = rocher(rng, (k * 1.5, 0.26, k), 9, 2, 0.04, None, ((0.8, 0.03),), 0.8, 0.40)
        r = R + 0.20 + rng.uniform(-0.05, 0.16)
        poser_rocher(b, rng, p, f, (math.sin(w) * r, -0.05, math.cos(w) * r), 'roc', NOIRE * rng.uniform(0.95, 1.2), 0.3, math.degrees(w) + rng.uniform(-14, 14), 0.05)
    plantes(b, rng, [pt(R + rng.uniform(0.25, 0.7), w)[[0, 0, 1]] * (1, 0, 1) for w in rng.uniform(0, 6.28, 26)], 6, (0.16, 0.30), (0.86, 0.95, 0.80))
    b.lights.append([0, 1.2, 0, '6ab8ff', 9.5, 1.9, 0.0])
    b.pools.append([0, 0.115, 0, '5aa8ff', 5.2, 0.24])
    return b


# --- Ce qu'on trouve autour ------------------------------------------------------------------------------------------------------------

def vasque(rng, haut=1.15, allumee=True):
    """Un feu dans une vasque creusée à même un gros galet, sur un pied de pierre brute."""
    b = Bag()
    bloc_couche(b, rng, (0.80, 0.40, 0.74), (0, -0.06, 0), 41, 3, 0, 0.02)
    bloc_couche(b, rng, (0.54, 0.46, 0.50), (0.01, 0.30, 0), 42, 3, 40, 0.0)
    prof = [(0.20, 0.0), (0.40, 0.08), (0.54, 0.22), (0.60, 0.38), (0.57, 0.44), (0.47, 0.43), (0.40, 0.30), (0.0, 0.24)]
    tournage(b, 'roc', prof, (0, haut - 0.46, 0), UP, 22, NOIRE * 1.12, rng)
    for i in range(9):
        w = 2 * np.pi * i / 9
        c = np.array((math.sin(w), 0, math.cos(w)))
        s = spiral(1.5, 26, 0.12) * 0.085
        t = np.cross(UP, c)
        P = c * 0.585 + UP * (haut - 0.46 + 0.29) + t * s[:, :1] + UP * s[:, 1:] * 0.9 - c * (0.055 * (-s[:, 1:] + 0.06) / 0.14)
        ribbon(b, 'lisse', P + c * 0.012, unit(c + UP * -0.35), 0.017, GRAVEE)
    braises(b, (0, haut - 0.17, 0), 0.40, rng, 26, 0.08)
    if allumee:
        feu(b, (0, haut - 0.10, 0), 0.62, 8.5, 2.3)
    else:
        b.flames.append([0, haut - 0.10, 0, 0.62])
    au_pied(b, rng, 0.45, 0.42, 5, 1, (0.20, 0.34), galets=3)
    return b


def tombe(rng, graine=58):
    """La tombe d'un ancien : une dalle debout, un serpent gravé, un petit bouclier et une lampe."""
    b = Bag()
    F = dresser(b, rng, 1.02, 2.0, 0.36, graine, 0.05, 13, 0.025)
    c = sum(F.demi(1.2)) / 2
    t = np.linspace(np.pi * 1.18, -np.pi * 0.18, 40)
    arc_ = np.stack([c + 0.33 * np.cos(t), 1.36 + 0.36 * np.sin(t)], 1)
    graver(b, F, bande_de_runes(rng, arc_, 0.15, 1.0), 0.015, LUEUR, 'cristal', OMBRE)
    signe_sur(b, 1, 'corbeau', grille(F, (c, 1.33), 0.42), (0.74, 0.82, 0.90))
    graver(b, F, [spiral(1.8, 50, 0.08) * 0.17 + (c, 0.72)], 0.018, GRAVEE)
    bouclier(b, (0.40, 0.26, 0.36), (0.20, 0.42, 1.0), 0.27, rng, 'rayons', (TISSU, (0.86, 0.84, 0.78)), 20)
    tournage(b, 'roc', [(0.10, 0.0), (0.13, 0.05), (0.115, 0.085), (0.07, 0.06), (0.0, 0.055)], (-0.34, 0.0, 0.34), UP, 11, NOIRE * 1.3)
    b.flames.append([-0.34, 0.075, 0.34, 0.16])
    au_pied(b, rng, 0.55, 0.30, 6, 1, (0.20, 0.36), galets=4)
    return b


def tertre(rng):
    """Une barque de pierres : un tertre bas, bordé de petites pierres plus hautes à la proue et à la poupe (1.8 x 0.35 x 2.8 m)."""
    b = Bag()
    a, q = np.linspace(0, 2 * np.pi, 41), np.linspace(0, 1, 7)
    A, Q = np.meshgrid(a, q, indexing='ij')
    larg = lambda w: 0.80 * np.sign(np.sin(w)) * np.abs(np.sin(w)) ** 1.25
    P = np.stack([larg(A) * Q, 0.20 * (1 - Q ** 2.2) + 0.012 * np.sin(A * 5 + Q * 7), 1.30 * np.cos(A) * Q], -1)
    surface(b, 'gazon', P, P[..., [0, 2]] / 1.2, (0.80, 0.86, 0.66), UP)
    for w in np.linspace(0, 2 * np.pi, 22, endpoint=False) + 0.0:
        bout = abs(math.cos(w)) ** 3
        h = 0.20 + 0.22 * bout + rng.uniform(-0.02, 0.03)
        p, f = rocher(rng, (0.27, h * 1.7, 0.20), 10, 2, 0.03, None, ((0.8, 0.03),), 0.6, 0.6)
        p[:, 1] *= h / p[:, 1].max()
        d = unit(np.array((math.sin(w) * 1.6, 0, math.cos(w))))
        poser_rocher(b, rng, p, f, (float(larg(w)) * 1.03, 0, 1.34 * math.cos(w)), 'roc', NOIRE * rng.uniform(1.0, 1.25), 0.3, math.degrees(math.atan2(d[0], d[2])), 0.05)
    p, f = rocher(rng, (0.24, 0.40, 0.20), 10, 2, 0.03, None, ((0.8, 0.03),), 0.6, 0.6)                          # le mât
    poser_rocher(b, rng, p, f, (0, 0.13, 0), 'roc', NOIRE * 1.15, 0.3, 20, 0.05)
    plantes(b, rng, [(rng.uniform(-0.45, 0.45), 0.13, rng.uniform(-0.85, 0.85)) for _ in range(9)], 1, (0.16, 0.26), (0.98, 0.94, 0.95))
    return b


def mur_cyclopeen(rng, L=6.4, E=1.15):
    """Un mur de blocs de géant, sans mortier, qui descend en escalier ; une dalle à spirales y est adossée. Plein d'un bout à l'autre."""
    b = Bag()
    r = Ruine(L, E, [(x0, -E / 2, x1, E / 2, 0, h) for x0, x1, h in ((-3.2, -1.75, 3.0), (-1.75, 0.35, 2.4), (0.35, 1.85, 1.75), (1.85, 3.2, 1.05))], E / 2, 0.60, rng, 0.24)
    pierre = lambda s, y, g: ('roc', tints(g, NOIRE * 1.04, 0.11, 0.008), g.uniform(0.0, 0.07))
    for i, m in enumerate(r.dehors):
        r.parer(b, m, pierre, (0.70, 1.40), (0.36, 0.52), 0.075, 0.030, 0.050, (0.0, 0.05), 0.30, (i % 2, 1 - i % 2), 0.46, (0.13, 0.14, 0.17), 3.0)
    r.blocage(b, NOIRE * 0.95, (0.14, 0.15, 0.18), pas=0.50, large=0.50)
    r.mousse(b, 0.75, (0.66, 0.74, 0.48), (0.22, 0.42))
    r.pierres_perdues(b, pierre, 0.35, (0.24, 0.42))
    o = Bag()
    F = dresser(o, rng, 1.10, 1.95, 0.40, 88, 0.0, 12, 0.02)
    for (x, h), k in (((-0.12, 1.32), 0.30), ((0.20, 0.78), 0.22), ((-0.24, 0.62), 0.14)):
        graver(o, F, [spiral(2.0, 60, 0.07) * k + (x, h)], 0.024, GRAVEE)
    b.merge(o, (-0.45, 0, E / 2 + 0.17), 0, -6)
    for x in (-2.7, -1.6, 0.9, 2.5):
        plantes(b, rng, [(x + rng.normal(0, 0.2), 0, E / 2 + rng.uniform(0.10, 0.3)) for _ in range(3)], 0 if x < 0 else 1, (0.34, 0.62), (0.88, 0.96, 0.86))
    for x in (-3.0, 0.5, 1.9, 3.3):
        k = rng.uniform(0.34, 0.60)
        p, f = rocher(rng, (k * 1.3, k * 0.8, k), 10, 2, 0.03, None, ((0.8, 0.04),), 0.8, 0.40)
        poser_rocher(b, rng, p, f, (x, 0, E / 2 + rng.uniform(0.15, 0.45)), 'roc', NOIRE * 1.12, 0.3, rng.uniform(0, 360), 0.05)
    return b


def pennon(b, bas, haut, long, large, rng, champ=TISSU, vent=X):
    """Une étoffe déchirée au haut d'une hampe, couchée par le vent."""
    bas, haut, w = np.asarray(bas, float), np.asarray(haut, float), unit(vent)
    d = unit(haut - bas)
    cote = unit(np.cross(d, w))
    S = lambda u, v: haut - d * ((1 - u) * large)[..., None] + w * (v * long)[..., None] + cote * (0.10 * long * np.sin(v * 5.2 + u * 1.4) * v)[..., None] - UP * (0.26 * long * v ** 2)[..., None]
    lambeau(b, S, rng, large, long, champ, 'laine', 0.55, (0.0, 0.05, 0.10), ((0.45, 0.42, 0.045),), (15, 33), None, 0.05, 0.006, lambda u, v: 0.95 - 0.25 * v)


def relique(rng):
    """Les armes d'un vaincu : une lance penchée et son pennon déchiré, le bouclier, une hache dans le billot (0.6 x 1.5 x 0.6 m)."""
    b = Bag()
    bas, haut = np.array((-0.10, 0.0, -0.06)), np.array((-0.02, 1.36, -0.14))
    lance(b, bas, haut, rng, 0.30, 0.066, Z, (0.60, 0.56, 0.54))
    pennon(b, bas, haut - (0, 0.10, 0), 0.62, 0.26, rng)
    bouclier(b, (0.03, 0.27, 0.13), (0.10, 0.36, 1.0), 0.29, rng, 'rayons', (TISSU, (0.86, 0.84, 0.78)), 34)
    for x, z, k in ((-0.22, 0.02, 0.17), (0.16, -0.18, 0.14), (0.27, 0.02, 0.12), (-0.16, -0.22, 0.13)):
        p, f = rocher(rng, (k * 1.4, k, k * 1.1), 9, 2, 0.04, None, ((0.8, 0.04),), 0.8, 0.40)
        poser_rocher(b, rng, p, f, (x, 0, z), 'roc', NOIRE * rng.uniform(1.05, 1.25), 0.3, rng.uniform(0, 360), 0.05)
    plantes(b, rng, [(0.24, 0, 0.20), (-0.25, 0, 0.18)], 6, (0.16, 0.28), (0.86, 0.95, 0.80))
    return b


def cage_d_os(b, rng, a, z, n=8, haut=0.34, ouvre=0.24, tint=OS_, r=0.016, tombe=()):
    """Une épine et ses côtes, posées au sol : a, z : les deux bouts de l'épine."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    d = unit((z - a) * (1, 0, 1))
    s = np.cross(UP, d)
    ligne = spline(np.array([a, (a + z) / 2 + UP * 0.06, z]), 40)
    for i in range(0, 40, 2):
        boule(b, 'os', ligne[i], r * 1.7, tints(rng, tint, 0.05), 7, 4, 0.9)
        prisme(b, 'os', np.array([ligne[i], ligne[i] + UP * r * 3.8 - d * r * 0.8]), np.array([(-1, 0), (0, 1), (1, 0), (0, -1)]) * r * 0.5, d, tint, scale=np.array([1.0, 0.5]))
    for k in range(n):
        q = ligne[int(4 + 30 * k / max(n - 1, 1))]
        l = math.sin(math.pi * (0.22 + 0.62 * k / max(n - 1, 1)))
        for w in (-1, 1):
            if (k, w) in tombe:
                continue
            P = np.array([q, q + s * w * ouvre * 0.62 * l + UP * haut * 0.10, q + s * w * ouvre * l - UP * haut * 0.35 * l, q + s * w * ouvre * 0.72 * l - UP * (q[1] - 0.015)])
            os_courbe(b, P, (r * 0.95, r * 0.9, r * 0.75, r * 0.35), rng, 0.6, 6, 12, d, tints(rng, tint, 0.05))


def ossements(rng):
    """Un grand cerf tombé là : ses bois, son échine, ses côtes (1.6 x 0.5 x 1.6 m)."""
    b = Bag()
    cage_d_os(b, rng, (-0.42, 0.30, -0.30), (0.42, 0.24, 0.16), 8, 0.34, 0.26, OS_, 0.018, ((2, 1), (6, -1)))
    bois_de_cerf(b, (0.62, 0.20, 0.36), 0.50, 62, True, (0.80, 0.74, 0.66), (0.98, 0.96, 0.90))
    for a, z in (((-0.62, 0.025, 0.10), (-0.20, 0.03, 0.38)), ((-0.72, 0.025, -0.16), (-0.66, 0.03, 0.34)), ((0.10, 0.025, 0.52), (0.40, 0.03, 0.70)), ((0.20, 0.025, -0.42), (0.62, 0.03, -0.30)), ((-0.30, 0.03, 0.60), (0.02, 0.03, 0.50))):
        os_long(b, a, z, 0.024, tints(rng, OS_, 0.05))
    plantes(b, rng, autour(rng, 7, 0.55, 0.85), 6, (0.14, 0.30), (0.86, 0.95, 0.80))
    return b


def arbre_aux_os(rng, k=0.90):
    """L'arbre mort 127.1, des os et des plumes pendus à ses griffes, un corbeau en haut."""
    o, b = Bag(), Bag()
    mort_1(o, rng)
    b.merge(o, scale=k)
    for at, long in (((-1.30, 2.95, 0.55), 0.62), ((-0.80, 2.62, 0.34), 0.46), ((1.20, 3.35, 0.20), 0.70), ((1.72, 3.62, 0.24), 0.50), ((0.62, 3.05, 0.10), 0.52)):
        pendeloque(b, at, long, rng, OS_)
    corbeau_perche(b, (0.08, 4.72, 0.05), 150, 3.8)
    return b


def rocher_aux_spirales(rng):
    """Le gros bloc où l'on s'abrite : une grande spirale sur chaque face, des cupules pleines d'eau (2.6 x 3 x 2.6 m)."""
    b = Bag()
    lit = unit(np.array((0.42, 0.88, 0.16)))
    p, f = rocher(np.random.default_rng(19), (2.75, 3.5, 2.6), 14, 4, 0.020, (lit, 9, 0.045), ((1.0, 0.025), (0.28, 0.008)), 0.60, 0.50)
    p[:, 1] *= 2.95 / p[:, 1].max()
    pierre = poser_rocher(b, rng, p, f, (0, 0, 0), 'roc', NOIRE * 1.04, 0.18, 0, 0.08, (0.66, 0.66, 0.58), lit)
    tapisser(b, pierre, rng, tint=MOUSSE, seuil=0.58, epais=0.060, tache=1.0, force=0.36, graine=4)
    F = Face(pierre)
    for (x, y), r, tour in (((-0.30, 1.52), 0.50, 2.7), ((0.52, 1.02), 0.34, 2.1), ((0.32, 1.96), 0.24, 1.8), ((-0.72, 0.72), 0.22, 1.7)):
        graver(b, F, [spiral(tour, 90, 0.06) * r + (x, y)], 0.036, GRAVEE)
    q = np.linspace(0, 1, 20)
    graver(b, F, bande_de_runes(rng, np.stack([-0.62 + 1.3 * q, 0.42 + 0.10 * np.sin(3 * q)], 1), 0.24, 1.0), 0.022, LUEUR, 'cristal', OMBRE)
    au_pied(b, rng, 1.30, 1.25, 12, 0, (0.42, 0.78), (0.88, 0.96, 0.84), 7)
    return b


# --- L'arène ---------------------------------------------------------------------------------------------------------------------------

def arene(e):
    """Tout le cercle : le milieu à l'origine, l'entrée vers +z."""
    rng = e.rng
    rond = lambda a, r: (math.sin(math.radians(a)) * r, 0.0, math.cos(math.radians(a)) * r)
    e.partie('dalle').merge(dalle_fendue(rng))
    sol = e.partie('sol')
    terre_battue(sol, 0, 0, 7.4, 7.2, rng, (0.66, 0.72, 0.74), 0.030)
    fond, cote = e.partie('pierres_du_fond'), e.partie('pierres_des_cotes')
    poser = lambda b, m, a, r=RAYON, k=1.0, t=0.0, p=0.0, l=0.0: b.merge(m, rond(a, r), a + 180 + t, p, l, scale=k)
    poser(fond, porte_des_anciens(rng), 180, RAYON + 0.4)
    poser(cote, porte_rompue(rng), 122)
    poser(cote, porte_aux_serpents(rng), 240)
    serpent, petite, visage_, brisee = pierre_au_serpent(rng, 1.50), pierre_au_serpent(rng, 1.45, False), pierre_au_visage(rng, 'ancien', 5.2, 2.0, 1.3, 91, 0), pierre_brisee(rng, 2.6, 1.8, 1.2, 101)
    poser(fond, serpent, 151, RAYON, 1.0, -4, -3, 4)
    poser(fond, petite, 209, RAYON - 0.2, 1.0, 5, -2, -6)
    poser(cote, visage_, 272, RAYON, 1.0, 6, 3, 5)
    poser(cote, petite, 88, RAYON, 1.05, -6, -4, 7)
    poser(cote, brisee, 64, RAYON, 1.0, 4)
    poser(cote, serpent, 298, RAYON, 0.86, 0, 2, -7)
    poser(cote, brisee, 36, RAYON + 0.4, 0.72, 30)
    poser(cote, brisee, 325, RAYON + 0.3, 0.80, -20)
    for a, r, k in ((166, 10.6, 0.52), (195, 10.9, 0.46), (222, 10.4, 0.50), (137, 10.5, 0.44), (105, 10.2, 0.50), (257, 10.4, 0.48), (285, 10.8, 0.42), (76, 10.6, 0.46)):       # la petite ronde
        poser(fond if 130 < a < 230 else cote, petite if int(a) % 2 else brisee, a, r, k, rng.uniform(-20, 20), rng.uniform(-4, 4), rng.uniform(-6, 6))
    feux = e.partie('feux')
    v = vasque(rng)
    for a in (42, 138, 222, 318):
        feux.merge(v, rond(a, 6.6), a)
    autour_ = e.partie('autour')
    t, r, o, m = tombe(rng), relique(rng), ossements(rng), tertre(rng)
    autour_.merge(m, rond(292, 8.6), 100)
    for a, d, c in ((248, 8.4, 60), (263, 9.4, 78), (112, 9.0, -70)):
        autour_.merge(t, rond(a, d), c)
    for a, d, c in ((232, 7.6, 40), (128, 7.9, -30), (98, 7.4, -80), (306, 7.2, 90), (152, 8.4, 10)):
        autour_.merge(r, rond(a, d), c)
    for a, d, c in ((206, 7.4, 20), (88, 8.8, 120), (312, 9.6, 200)):
        autour_.merge(o, rond(a, d), c)
    arbres = e.partie('arbres')
    a_ = arbre_aux_os(rng)
    arbres.merge(a_, rond(97, 16.0), 200, scale=1.15)
    arbres.merge(a_, rond(255, 16.6), 30, scale=1.25)
    arbres.merge(a_, rond(196, 17.2), 100, scale=1.05)
    arbres.merge(rocher_aux_spirales(rng), rond(62, 11.2), -110)
    for a in range(0, 360, 9):
        d = RAYON + rng.uniform(-1.6, 1.8)
        x, _, z = rond(a + rng.uniform(-3, 3), d)
        plantes(sol, rng, [(x + rng.normal(0, 0.45), 0, z + rng.normal(0, 0.45)) for _ in range(5)], (1, 1, 0, 6)[int(rng.integers(4))], (0.26, 0.52), (0.92, 0.94, 0.88))
    e.arret['foyer'] = [0, 0]


PIECES = {'menhir': (lambda rng: pierre_au_visage(rng, 'ancien', 6.3, 2.30, 1.45, 21, 1), 2.6), 'mur': (mur_cyclopeen, 6.6), 'tombe': (tombe, 1.7), 'tertre': (tertre, 2.0), 'relique': (relique, 1.3), 'os': (ossements, 1.9),
          'vasque': (lambda rng: vasque(rng, allumee=False), 1.5), 'arbre': (arbre_aux_os, 4.2), 'rocher': (rocher_aux_spirales, 3.0)}
