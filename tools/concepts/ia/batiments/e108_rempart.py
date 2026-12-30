"""108. Les remparts d'une grande ville. Dehors est vers +z, comme dans le jeu (deck_plan.gd, home_mesh.gd, town_mesh.gd) :
- le mur : 4.5 m de haut, 1.6 d'épaisseur, galerie de 0.9 vers la ville, parapet de 0.9 (créneaux de 0.55 de plus), escalier de 6.4 m contre sa face intérieure ;
- la tour : 5.5 m de côté, galerie ouverte à 4.5, plateforme à 8.5, toit sur quatre poteaux (2.9 m) et flèche de 6 m ;
- la porte : passage de 8 m, piliers de 1.6 x 6.4 x 2.2, échauguettes (rayon 1.75, de 4.6 à 8.8, toit de 4.2), arche de 4.7 à 5.6, battants de 3.6 x 4.4 ouverts vers la ville.
Les trois morceaux sont des parties séparées (mur, tour, porte), posées côte à côte.
python e108_rempart.py <dossier> [choix] [brouillon]"""
import sys

from sacre import *  # noqa: F401,F403
from e90_puits import bordage_retourne
from e92_lanternes import brasero_1, brasero_2, brasero_3

Y, ZF, ZB, ZI = 4.5, 0.8, -0.8, -1.7                                                                               # le chemin de ronde ; faces dehors, dedans ; bord de la galerie
XG, ESP = 6.0, 8.0                                                                                                 # le milieu de la porte, son passage
XT, HT = -4.5, 2.75                                                                                                # la tour, son demi-côté
MURS = ((-16.0, XT - HT), (XT + HT, XG - ESP / 2 - 1.6), (XG + ESP / 2 + 1.6, 15.0))                                # les pans de mur entre eux


class Planche:
    """Où se dressent les morceaux, et leurs créneaux : ici ceux de la planche à choisir. remparts.py, pour le jeu, les pose à part et suit le plan du jeu."""
    murs, tour, porte, marches, jeu = MURS, XT, XG, -15.8, False

    courtines = ()
    seuil = 0.0                                                                                                    # de combien les battants descendent sous le sol, dans le jeu inégal
    avance = 0.20                                                                                                  # de combien le parapet de pierre s'avance au-dessus des mâchicoulis
    pas = staticmethod(lambda x0, x1: 1.5)                                                                         # d'un créneau au suivant

COTES = {False: (-1, 1), True: (-1,)}                                                                              # le jeu ne grave qu'un pilier et qu'un battant : il les pose des deux côtés


def au_sol(x0, z0, y):
    """Un dallage vu d'en haut, comme un mur couché : s vers +x, « y » vers -z, n vers le haut."""
    def at(s, q, n=0.0):
        s = np.asarray(s, float)
        q, n = np.broadcast_to(np.asarray(q, float), s.shape), np.broadcast_to(np.asarray(n, float), s.shape)
        return np.stack([x0 + s, y + n, z0 - q], -1)
    return at


def dallage(b, x0, x1, z0, z1, y, rng, mat, tint, pas=(0.62, 0.55)):
    """Des dalles de x0 à x1 et de z0 (devant) à z1 (derrière)."""
    nx, nz = max(1, int(round((x1 - x0) / pas[0]))), max(1, int(round((z0 - z1) / pas[1])))
    R, C = [], []
    for j in range(nz):
        cut = np.linspace(0, x1 - x0, nx + 1)
        cut[1:-1] += rng.uniform(-0.12, 0.12, nx - 1) * pas[0] + (0.25 * pas[0] if j % 2 else 0)
        for a, z in zip(cut[:-1], cut[1:]):
            R.append((a, z, j * (z0 - z1) / nz, (j + 1) * (z0 - z1) / nz))
            C.append(tints(rng, tint, 0.07, 0.01))
    return paves(b, au_sol(x0, z0, y), R, rng.uniform(0, 0.012, len(R)), 0.014, mat, np.array(C), rng, 0.012)


def escalier(b, x0, rng, mat, tint, marche=None, rampe=None):
    """L'escalier de pierre contre la face intérieure : 6.4 m de long, 1.5 de large, un palier de 1.6."""
    n, run, z0, z1 = 17, 6.4, ZI, ZI - 1.5
    marche = tint if marche is None else marche
    for i in range(n):
        x, y = x0 + run * i / n, Y * (i + 1) / n
        block(b, mat, (x + run / n / 2, y - 0.07, (z0 + z1) / 2), (run / n + 0.05, 0.14, 1.56), tints(rng, marche, 0.06), None, 0.018, 0.006, rng, 0.35)
    m = Mur((x0 + run + 1.6, 0, z1), (x0, 0, z1), Y - 0.1)
    haut = m.long
    R, C = [], []
    k = 13
    for j in range(k):
        lo, hi = j * Y / k, (j + 1) * Y / k
        fin = haut - run * hi / Y if hi < Y else 1.6
        cut = [0.0]
        while cut[-1] < fin - 0.35:
            cut.append(min(fin, cut[-1] + rng.uniform(0.45, 0.9)))
        for a, z in zip(cut[:-1], cut[1:]):
            R.append((a, z, lo, hi))
            C.append(tints(rng, tint, 0.08, 0.01))
    paves(b, m.at, R, rng.uniform(0.0, 0.03, len(R)), 0.016, mat, np.array(C), rng, 0.012)
    P = np.array([(0, 0.0), (haut, 0.0), (1.6, Y - 0.12), (0, Y - 0.12)])
    v = m.at(P[:, 0], P[:, 1], np.full(4, -0.012))
    b.add(mat, v, oriente(v, ((0, 1, 2), (0, 2, 3)), m.n), P / np.asarray(TILE[mat]), np.asarray(teinte(tint)) * 0.5, np.broadcast_to(m.n, v.shape))
    q = Mur((x0 + run + 1.6, 0, ZI), (x0 + run + 1.6, 0, z1), Y - 0.1)
    appareiller(b, q, 0, Y - 0.1, rng, Y / k, (0.4, 0.8), mat, tint, spread=0.08)
    dallage(b, x0 + run, x0 + run + 1.6, z0, z1, Y - 0.01, rng, mat, marche)
    if rampe:
        rampe(b, x0, run, z1)
    return b


def corbeaux(b, x0, x1, rng, mat, tint, pas=1.5):
    """Ce qui porte la galerie du côté de la ville, et la tranche de son plancher."""
    m = Mur((x1, 0, ZB), (x0, 0, ZB), Y)
    k = max(1, int(round(m.long / pas)))
    for i in range(k):
        console(b, m, m.long * (i + 0.5) / k, Y - 0.28, 0.84, 0.72, rng, tint, mat, 0.22)
    n = max(1, int(round((x1 - x0) / 1.2)))
    for i in range(n):
        a, z = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        block(b, mat, ((a + z) / 2, Y - 0.16, (ZB + ZI) / 2), (z - a - 0.008, 0.28, ZB - ZI + 0.04), tints(rng, tint, 0.06), None, 0.02, 0.004, rng, 0.25)
    return b


def montee(b, rng, tint, mat='chene', cx=XT):
    """L'escalier de bois de la tour, de la galerie à la plateforme : contre le bord de la ville."""
    x0, x1, z0, z1 = cx - 4.25, cx + 1.35, -1.45, -2.75
    n = 15
    for i in range(n):
        q = (i + 0.5) / n
        block(b, mat, (x0 + (x1 - x0) * q, Y + 4.0 * (i + 1) / n - 0.03, (z0 + z1) / 2), (0.40, 0.06, 1.24), tints(rng, tint, 0.08), None, 0.012, 0.004, rng, 0.3)
    for z in (z0 - 0.03, z1 + 0.03):
        poutre(b, mat, (x0 - 0.1, Y + 0.05, z), (x1 + 0.1, Y + 4.05, z), 0.10, 0.30, UP, tints(rng, tint, 0.05), 0.014, rng)
    for i in range(6):
        q = i / 5
        p = np.array((x0 + (x1 - x0) * q, Y + 4.0 * q, z1 + 0.05))
        poutre(b, mat, p, p + UP * 0.95, 0.08, 0.08, X, tints(rng, tint, 0.05), 0.010, rng)
    poutre(b, mat, (x0, Y + 0.95, z1 + 0.05), (x1, Y + 4.95, z1 + 0.05), 0.09, 0.08, UP, tint, 0.012, rng)
    block(b, mat, (cx + 2.05, Y + 3.92, (z0 + z1) / 2), (1.42, 0.14, 1.30), tints(rng, tint, 0.05), None, 0.012, 0.004, rng, 0.2)
    return b


def plancher(b, rng, tint, mat='chene', cx=XT):
    """Le plancher de la plateforme, sur ses poutres."""
    n = 22
    for i in range(n):
        x = cx - HT + 2 * HT * (i + 0.5) / n
        planche(b, mat, (x, 8.50, -1.45), (x, 8.50, HT), 2 * HT / n * 0.97, 0.06, UP, tints(rng, tint, 0.08), 0.006, rng)
    for z in (-1.35, 0.0, 1.4, 2.60):
        poutre(b, mat, (cx - HT, 8.28, z), (cx + HT, 8.28, z), 0.24, 0.28, UP, tints(rng, np.asarray(tint) * 0.9, 0.05), 0.02, rng, bouts=1)
    return b


def pieux(b, a, z, y, rng, tint, plein=0.9, merlon=0.55, pas=0.25, r=0.125, motif=3, creneau=0.0):
    """Une palissade de rondins pointus : trois hauts, trois bas, comme des créneaux ; ou un groupe de hauts (0.75 m) au milieu de chaque « creneau » (m)."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    L = np.linalg.norm(z - a)
    n = max(motif * 2, int(round(L / pas)))
    d = (z - a) / L
    o = unit(np.cross(d, UP))
    for i in range(n):
        q = a + d * L * (i + 0.5) / n
        haut = abs(L * (i + 0.5) / n % creneau - creneau / 2) < 0.375 if creneau else (i // motif) % 2 == 0
        h = plein + (merlon if haut else 0.0) + rng.uniform(-0.04, 0.04)
        rr = L / n * 0.52 * rng.uniform(0.92, 1.04)
        c = tints(rng, tint, 0.10, 0.012)
        tournage(b, 'chene', [(rr, -0.42), (rr * 0.98, h - 0.24), (rr * 0.72, h - 0.10), (0.012, h + 0.04)], q + UP * y, unit(UP + d * rng.uniform(-0.02, 0.02)), 9, np.stack([c * 0.8, c, c * 1.25, c * 1.4]), rng)
    for h in (0.30, 0.70):
        for sg in (-1, 1):
            poutre(b, 'chene', a + UP * (y + h) + o * sg * 0.15, z + UP * (y + h) + o * sg * 0.15, 0.13, 0.07, o * sg, tints(rng, np.asarray(tint) * 1.1, 0.05), 0.012, rng)
    return b


def merlons(b, x0, x1, y, rng, mat, tint, chaperon, plein=0.9, haut=0.55, large=0.75, pas=1.5, zf=0.80, epais=0.30, fente=True, rang=0.30):
    """Un parapet crénelé de pierre taillée, ses chaperons en bâtière."""
    L = x1 - x0
    n = max(1, int(round(L / pas)))
    p = L / n
    for m in (Mur((x0, y, zf), (x1, y, zf), plein), Mur((x1, y, zf - epais), (x0, y, zf - epais), plein)):
        appareiller(b, m, 0, plein, rng, rang, (0.45, 0.9), mat, tint, (0.0, 0.012), 0.014, 0.010, 0.07)
    for i in range(n):
        c = x0 + p * (i + 0.5)
        pile_(b, (c, zf - epais / 2), large, epais, y + plein, y + plein + haut, rng, mat, tint, rang, (0.3, 0.5))
        for sg in (-1, 1):                                                                                         # le chaperon à deux pentes
            q = np.array(((c - large / 2 - 0.05, y + plein + haut - 0.02, zf - epais / 2 + sg * (epais / 2 + 0.07)), (c + large / 2 + 0.05, y + plein + haut - 0.02, zf - epais / 2 + sg * (epais / 2 + 0.07)),
                          (c + large / 2 + 0.05, y + plein + haut + 0.20, zf - epais / 2), (c - large / 2 - 0.05, y + plein + haut + 0.20, zf - epais / 2)))
            cc = tints(rng, chaperon, 0.05)
            b.add(mat, q, oriente(q, ((0, 1, 2), (0, 2, 3)), np.array((0, 0.7, sg))), q[:, (0, 1)] / np.asarray(TILE[mat]) + rng.random(2), cc, np.broadcast_to(unit((0, 0.8, sg)), q.shape))
            e = q[:2] - UP * 0.07
            quad(b, mat, *((e[0], e[1], q[1], q[0]) if sg > 0 else (e[1], e[0], q[0], q[1])), cc * 0.85)
        for sg in (-1, 1):
            x = c + sg * (large / 2 + 0.05)
            t = np.array(((x, y + plein + haut - 0.09, zf + 0.07), (x, y + plein + haut - 0.09, zf - epais - 0.07), (x, y + plein + haut + 0.20, zf - epais / 2)))
            b.add(mat, t, oriente(t, ((0, 1, 2),), X * sg), t[:, (2, 1)], np.asarray(teinte(chaperon)) * 0.9, np.broadcast_to(X * sg, t.shape))
        if fente:
            for z in (zf + 0.013, zf - epais - 0.013):
                sg = 1 if z > zf else -1
                q = [(c - 0.035 * sg, y + 0.42, z), (c + 0.035 * sg, y + 0.42, z), (c + 0.035 * sg, y + plein + 0.30, z), (c - 0.035 * sg, y + plein + 0.30, z)]
                quad(b, 'lisse', *q, (0.05, 0.05, 0.06))
        x = c + p / 2
        if i < n - 1 or p - large > 0.2:
            block(b, mat, (min(x, x1 - (p - large) / 4) if i == n - 1 else x, y + plein + 0.03, zf - epais / 2), ((p - large) * (0.5 if i == n - 1 else 1.0) - 0.02, 0.09, epais + 0.12), tints(rng, chaperon, 0.05), None, 0.02, 0.004, rng, 0.2)
    block(b, mat, (x0 + (p - large) / 4, y + plein + 0.03, zf - epais / 2), ((p - large) / 2 - 0.02, 0.09, epais + 0.12), tints(rng, chaperon, 0.05), None, 0.02, 0.004, rng, 0.2)
    return b


def parapet_nu(b, x0, x1, y, rng, mat, tint, chaperon, plein=0.9, zf=0.80, epais=0.30, rang=0.30):
    """Un parapet sans créneaux, sous ses dalles."""
    for m in (Mur((x0, y, zf), (x1, y, zf), plein), Mur((x1, y, zf - epais), (x0, y, zf - epais), plein)):
        appareiller(b, m, 0, plein, rng, rang, (0.45, 0.9), mat, tint, (0.0, 0.012), 0.014, 0.010, 0.07)
    n = max(1, int(round((x1 - x0) / 0.8)))
    for i in range(n):
        block(b, mat, (x0 + (x1 - x0) * (i + 0.5) / n, y + plein + 0.03, zf - epais / 2), ((x1 - x0) / n - 0.01, 0.09, epais + 0.12), tints(rng, chaperon, 0.05), None, 0.02, 0.004, rng, 0.2)
    return b


def battants(b, plan, rng, faire):
    """Les deux battants, ouverts vers la ville, contre leurs piliers."""
    m = Mur((plan.porte - ESP / 2, 0, -1.10), (plan.porte + ESP / 2, 0, -1.10), 6.0)
    for sg in COTES[plan.jeu]:
        leaf = faire(rng)
        poser_vantail(b, m, 0.17 if sg < 0 else m.long - 0.17, 0.02 - plan.seuil, 0.0, leaf, -90, droite=sg > 0)
    return b


# --- 1. Le rempart des brumes -----------------------------------------------------------------------------------------------------

def brumes(e, plan=Planche):
    MURS, XT, XG = plan.murs, plan.tour, plan.porte
    b, tr, p, v, t, rng = e.partie('mur'), e.partie('tour'), e.partie('porte'), e.partie('vitres'), e.partie('toit'), e.rng
    arc, bat = (e.partie('arche'), e.partie('battant')) if plan.jeu else (p, p)
    PI, F, BU = np.array((0.70, 0.72, 0.78)), np.asarray(FUME) * 1.25, (0.34, 0.42, 0.54)
    cv = dict(mat='chene', tint=np.asarray(FUME) * (1.10, 1.14, 1.20), rang=0.24, large=0.17, epais=0.020, forme='pointu', mousse=0.20, spread=0.12)
    gros = lambda o, m, y0, y1, **k: moellons(o, m, y0, y1, rng, (0.66, 0.40), PI, profond=(0.03, 0.12), bevel=0.05, mousse=0.18, spread=0.13, joint=(0.36, 0.36, 0.38), **k)
    BL = [((0.40, 0.44, 0.52), (0.80, 0.82, 0.86)), ((0.24, 0.25, 0.28), (0.62, 0.64, 0.70)), ((0.46, 0.14, 0.13), (0.24, 0.25, 0.28))]

    # --- le mur : gros moellons lacés de poutres, palissade de pieux, boucliers
    for x0, x1 in MURS:
        m, d = Mur((x0, 0, ZF), (x1, 0, ZF), Y), Mur((x1, 0, ZB), (x0, 0, ZB), Y)
        gros(b, m, 0, 4.05)
        moellons(b, m.decale(0.16), 0, 0.72, rng, (0.84, 0.46), PI, profond=(0.04, 0.18), mousse=0.30)
        appareiller(b, d, 0, Y - 0.2, rng, 0.36, (0.5, 1.0), 'taille', PI * 0.88, (0.004, 0.03), 0.02, 0.012, 0.11, mousse=0.10)
        for y in (2.15, 4.02):
            poutre(b, 'chene', m.at(-0.02, y, 0.06), m.at(m.long + 0.02, y, 0.06), 0.26, 0.22, m.n, tints(rng, F, 0.05), 0.02, rng)
            k = max(1, int(round(m.long / 1.3)))
            for i in range(k):
                s = m.long * (i + 0.5) / k
                block(b, 'bout', m.at(s, y, 0.20), (0.20, 0.20, 0.14), F * 1.05, None, 0.02, 0.004, rng, 0.2)
        frise(b, 1, 'runes', m.at(0.1, 4.02, 0.172), m.at(m.long - 0.1, 4.02, 0.172), m.n, 0.18, GRAVE[1])
        pieux(b, (x0, 0, 0.66), (x1, 0, 0.66), Y, rng, F, creneau=plan.jeu and plan.pas(x0, x1))
        for x, sg in ((x0, -1), (x1, 1)) if plan.jeu else ():                                                      # les bouts, qui se voient aux portes
            gros(b, Mur((x, 0, ZF * sg), (x, 0, -ZF * sg), Y), 0, Y - 0.05)
        k = max(1, int(round((x1 - x0) / 1.5)))
        for i in range(k):
            c = x0 + (x1 - x0) * (i + 0.5) / k
            if (i + int(x0 > 0)) % 2 == 0 and x1 - x0 > 2.5:
                q = BL[(i // 2) % 3]
                bouclier_rond(b, (c, 4.98, 0.92), unit(Z + UP * 0.08), 0.42, rng, *q, quartiers=(4, 6, 8)[(i // 2) % 3], embleme=(1, ('corbeau', 'betes', 'serpent')[(i // 2) % 3], (0.90, 0.92, 0.96)) if i % 4 == 0 else None)
        dallage(b, x0, x1, 0.50, ZI, Y, rng, 'taille', PI * 0.92)
        corbeaux(b, x0, x1, rng, 'chene', F * 0.95)
    escalier(b, plan.marches, rng, 'taille', PI * 0.88, PI)

    # --- la tour : un pied de blocs, des mâts sculptés, un toit à deux étages
    base = Corps(2 * HT, 2 * HT, Y, 0.0, (XT, 0))
    for m in base.murs:
        gros(tr, m, 0, 4.0)
        moellons(tr, m.decale(0.18), 0, 0.85, rng, (0.90, 0.50), PI, profond=(0.04, 0.20), mousse=0.30)
        for y in (2.15, 4.10):
            poutre(tr, 'chene', m.at(-0.22, y, 0.08), m.at(m.long + 0.22, y, 0.08), 0.30, 0.28, m.n, tints(rng, F, 0.05), 0.02, rng, bouts=1)
        frise(tr, 1, 'tresse', m.at(0.1, 4.10, 0.222), m.at(m.long - 0.1, 4.10, 0.222), m.n, 0.22, GRAVE[1])
        poutre(tr, 'chene', m.at(-0.12, 4.38, 0.02), m.at(m.long + 0.12, 4.38, 0.02), 0.34, 0.20, UP, tints(rng, F, 0.05), 0.02, rng)
    m = base.avant
    signe(tr, 1, 'corbeau', m.at(HT, 3.10, 0.13), Z, 1.05, UP, (0.88, 0.91, 0.98))
    dallage(tr, XT - HT, XT + HT, HT, -HT, Y, rng, 'taille', PI * 0.92)
    for x in (-HT + 0.25, HT - 0.25):
        for z in (-1.20, HT - 0.25):
            tournage(tr, 'chene', [(0.30, 0.0), (0.31, 0.16), (0.24, 0.24), (0.22, 1.6), (0.26, 1.68), (0.26, 1.84), (0.22, 1.92), (0.21, 3.4), (0.28, 3.52), (0.30, 3.68)], (XT + x, Y, z), UP, 14, F * 1.05, rng)
            o = Bag()
            frise_ronde(o, 1, 'tresse', lambda q: 0.222, 0.70, 1.30, GRAVE[1], 22)
            frise_ronde(o, 1, 'spirales', lambda q: 0.218, 2.40, 3.00, GRAVE[1], 22)
            tr.merge(o, (XT + x, Y, z))
    poutre(tr, 'chene', (XT - HT + 0.3, Y + 0.88, HT - 0.2), (XT + HT - 0.3, Y + 0.88, HT - 0.2), 0.16, 0.14, UP, F, 0.015, rng)
    pieux(tr, (XT - HT + 0.5, 0, HT - 0.18), (XT + HT - 0.5, 0, HT - 0.18), Y, rng, F, 0.86, 0.0)
    plancher(tr, rng, F * 1.1, cx=XT)
    montee(tr, rng, F * 1.1, cx=XT)
    for a, z in (((-HT, HT - 0.14), (HT, HT - 0.14)), ((HT - 0.14, HT), (HT - 0.14, -HT)), ((HT, -HT + 0.14), (1.35, -HT + 0.14)), ((-HT + 0.14, -1.45), (-HT + 0.14, HT))):
        long, devant = abs(z[0] - a[0]) + abs(z[1] - a[1]), a[1] == z[1]
        pieux(tr, (XT + a[0], 0, a[1]), (XT + z[0], 0, z[1]), 8.5, rng, F, merlon=0.55 if devant or not plan.jeu else 0.0, creneau=plan.jeu and plan.pas(0, long))
    for i, x in enumerate((-1.75, 0.0, 1.75)):
        bouclier_rond(tr, (XT + x, 9.0, HT + 0.12), unit(Z + UP * 0.08), 0.44, rng, *BL[i], quartiers=(4, 6, 8)[i])
    for x in (-HT + 0.2, HT - 0.2):
        for z in (-HT + 0.2, HT - 0.2):
            tournage(tr, 'chene', [(0.17, 0.0), (0.18, 0.12), (0.14, 0.20), (0.13, 2.6), (0.18, 2.72), (0.20, 2.92)], (XT + x, 8.5, z), UP, 12, F * 1.05, rng)
            for sg, ax in ((-np.sign(x), X), (-np.sign(z), Z)):
                u = np.linspace(0, 1, 7)
                poutre(tr, 'chene', np.array((XT + x, 10.35, z)) + UP * (0.95 * u ** 0.8)[:, None] + ax * sg * (0.12 + 0.85 * u ** 1.6)[:, None], None, 0.12, 0.10, np.cross(ax, UP), F, 0.012, rng)
    for sg in (-1, 1):
        poutre(tr, 'chene', (XT - HT - 0.3, 11.40, sg * (HT - 0.2)), (XT + HT + 0.3, 11.40, sg * (HT - 0.2)), 0.26, 0.26, UP, F, 0.02, rng, bouts=1)
        poutre(tr, 'chene', (XT + sg * (HT - 0.2), 11.42, -HT - 0.3), (XT + sg * (HT - 0.2), 11.42, HT + 0.3), 0.26, 0.26, UP, F, 0.02, rng, bouts=1)
    jupe(t, (XT, 0), (HT + 0.85, HT + 0.85), 11.30, (1.55, 1.55), 13.55, rng, cv, ('chene', F, 0.06), ('chene', np.asarray(FUME)))
    for i in range(4):
        m = mur_vers((XT, 0), 90 * i, 1.45, 2.9, 0.9, base=13.2)
        Ch.boarding(t, m.at, m.n, lambda s: 0.85, m.long, (), 'chene', np.asarray(FUME) * 1.05, 0.22, 0.05, 0.008, rng, lambda s: 0.0, 0.0, False, spread=0.12)
    fleche(t, (XT, 0), 1.98, 13.95, 18.2, rng, 4, 0.0, (0.18, 0.44), 'chene', cv['tint'], 0.24, 0.17, 0.020, 'pointu', 0.16, 0.12, ('chene', F, 0.055), ('chene', np.asarray(FUME)), 1.40)
    for sx, sz in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        d = unit((sx, 0, sz))
        for q, y, k in ((HT + 0.80, 11.36, 1.05), (1.94, 13.98, 0.70)):
            sculpture(t, 'dragon', 'chene', np.array((XT, y, 0)) + d * q * math.sqrt(2), unit(d + UP * 0.36), UP, k, F * 1.05, 2200, sx * sz > 0)
    girouette(t, (XT, 18.1, 0), rng, 'corbeau', 1.7, 35, 1.0)
    b2 = Bag()
    brasero_1(b2, rng)
    tr.merge(b2, (XT + 0.4, 8.53, 0.7), scale=1.25)

    # --- la porte : deux piliers de blocs, deux guérites de bois, une poutre sculptée sous son petit toit
    for sg in COTES[plan.jeu]:
        cx = XG + sg * (ESP / 2 + 0.8)
        pil = Corps(1.6, 2.2, 4.7, 0.0, (cx, 0))
        for m in pil.murs:
            gros(p, m, 0, 4.7)
            moellons(p, m.decale(0.15), 0, 0.90, rng, (0.80, 0.50), PI, profond=(0.04, 0.16), mousse=0.30)
        gu = Corps(2.9, 2.9, 3.6, 0.0, (cx, 0), 4.85)
        for i, m in enumerate(gu.murs):
            m.percer(1.45 - 0.17, 1.45 + 0.17, 1.35, 2.55)
            Ch.boarding(p, m.at, m.n, lambda s: 3.6, m.long, m.trous, 'chene', np.asarray(FUME) * 1.08, 0.24, 0.05, 0.008, rng, lambda s: -0.12, 0.06, True, spread=0.13)
            quad(v, 'vitre', m.at(1.28, 1.35, -0.06), m.at(1.62, 1.35, -0.06), m.at(1.62, 2.55, -0.06), m.at(1.28, 2.55, -0.06), 0.72, ((0.3, 0.9), (0.7, 0.9), (0.7, 0.1), (0.3, 0.1)))
            plombs(v, m, 1.28, 1.62, 1.35, 2.55, -0.05, 0.12, large=0.016)
            embrasure(p, m, 1.28, 1.62, 1.35, 2.55, 0.07, 'chene', F * 0.7)
            for q in (0.0, m.long):
                tournage(p, 'chene', [(0.16, -0.22), (0.15, 0.0), (0.14, 3.65)], m.at(q, 0, 0.02), UP, 12, tints(rng, F, 0.05), rng)
            for y, k in ((0.10, 'tresse'), (3.42, 'spirales')):
                poutre(p, 'chene', m.at(-0.10, y, 0.08), m.at(m.long + 0.10, y, 0.08), 0.26, 0.16, m.n, tints(rng, F, 0.05), 0.02, rng)
                frise(p, 1, k, m.at(0.1, y, 0.162), m.at(m.long - 0.1, y, 0.162), m.n, 0.19, GRAVE[1])
        for x in (-0.95, -0.32, 0.32, 0.95):                                                                       # les poutres qui portent la guérite, et leurs jambettes
            poutre(p, 'chene', (cx + x, 4.72, -1.62), (cx + x, 4.72, 1.62), 0.20, 0.24, UP, tints(rng, F, 0.05), 0.02, rng, bouts=1)
        for sz in (-1, 1):
            for x in (-0.62, 0.62):
                u = np.linspace(0, 1, 7)
                poutre(p, 'chene', np.stack([np.full(7, cx + x), 3.75 + 0.85 * u ** 0.8, sz * (1.12 + 0.36 * u ** 1.7)], 1), None, 0.15, 0.13, X, F, 0.014, rng)
        fleche(t, (cx, 0), 2.05, 8.36, 13.2, rng, 4, 0.0, (0.18, 0.44), 'chene', cv['tint'], 0.24, 0.17, 0.020, 'pointu', 0.18, 0.12, ('chene', F, 0.055), ('chene', np.asarray(FUME)), 1.45)
        for sx, sz in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            d = unit((sx, 0, sz))
            sculpture(t, 'dragon', 'chene', np.array((cx, 8.42, 0)) + d * 2.0 * math.sqrt(2), unit(d + UP * 0.36), UP, 0.85, F * 1.05, 2200, sx * sz > 0)
        fan = Bag()
        fanion(fan, (0.03, 0.95, 0), X, 1.25, 0.62, 1, 'corbeau', rng, tint=BU, bord=(0.80, 0.84, 0.90))
        t.merge(fan, (cx, 13.05, 0), 12)
        tube(t, 'forge', [(cx, 12.9, 0), (cx, 14.35, 0)], (0.028, 0.012), 7, tint=FER)
        q = Mur((cx - 0.8, 0, 1.10), (cx + 0.8, 0, 1.10), 4.7)
        banniere(p, q, 0.8, 4.02, 0.98, 2.35, rng, 1, 'betes', BU, (0.95, 0.96, 1.0), (0.72, 0.76, 0.84), 'queue', 0.24, frise_=('runes', (0.86,)), pommes=('forge', FER_CLAIR))
        if not plan.jeu:                                                                                           # dans le jeu, rien au sol que la simulation ne connaisse
            o = Bag()
            brasero_1(o, rng)
            p.merge(o, (cx + sg * 1.35, 0.0, 2.2), scale=1.35)
    x0, x1 = XG - ESP / 2 - 0.2, XG + ESP / 2 + 0.2
    for y, h, d in ((4.98, 0.56, 0.62), (6.15, 0.40, 0.46)):
        poutre(arc, 'chene', (x0, y, 0), (x1, y, 0), d, h, UP, tints(rng, F * 1.05, 0.04), 0.04, rng)
    for sg in (-1, 1):
        frise(arc, 1, 'runes', np.array((XG - sg * (ESP / 2 - 0.1), 4.98, sg * 0.314)), np.array((XG + sg * (ESP / 2 - 0.1), 4.98, sg * 0.314)), Z * sg, 0.42, GRAVE[1])
        for i in range(8):
            a, z = x0 + 0.3 + i * 0.99, x0 + 0.3 + (i + 1) * 0.99
            poutre(arc, 'chene', ((a, 5.24, 0), (z, 5.98, 0))[0], ((a, 5.24, 0), (z, 5.98, 0))[1], 0.13, 0.13, Z, tints(rng, F, 0.06), 0.014, rng) if sg > 0 else poutre(arc, 'chene', (a, 5.98, 0), (z, 5.24, 0), 0.13, 0.13, Z, tints(rng, F, 0.06), 0.014, rng)
    pieux(arc, (x0 + 0.1, 0, 0), (x1 - 0.1, 0, 0), 6.55, rng, F, 0.50, 0.42, 0.27)
    o, _ = pignonnet(rng, 1.35, 0.62, 1.35, cv, ('chene', F), (1, 'tresse', GRAVE[1]), 'dragon', 1.0, 0.55, 0.28, ('chene', np.asarray(FUME) * 1.08), 0.62)
    arc.merge(o, (XG, 6.30, 0))
    bouclier_rond(arc, (XG, 6.10, 0.66), Z, 0.86, rng, (0.24, 0.32, 0.50), (0.30, 0.32, 0.36), quartiers=8, embleme=(1, 'corbeau', (0.92, 0.94, 0.98)))
    for x in (-2.6, 2.6):
        chaine(arc, (XG + x, 4.72, 0), (XG + x, 4.05, 0), 0.0, 0.08, 0.011)
        arc.merge(lanterne(1, 2.1, rng), (XG + x, 4.06, 0))
    for sg in (-1, 1):                                                                                             # les liens entre les piliers et la poutre
        u = np.linspace(0, 1, 9)
        poutre(arc, 'chene', np.stack([XG + sg * (ESP / 2 + 0.02 - 1.15 * u ** 1.7), 3.55 + 1.18 * u ** 0.75, 0 * u], 1), None, 0.30, 0.24, Z, F, 0.02, rng)
    battants(bat, plan, rng, lambda r: vantail(r, 3.6, 4.4 + plan.seuil, np.asarray(FUME) * 1.5, 'chene', 'planches', None, (FER_CLAIR, 'crosses'), 0.20))
    for x0, x1 in plan.courtines:                                                                                  # dans le jeu : ce qui joint la porte au rempart, par morceaux
        c = e.partie('courtine')
        for sg in (1, -1):
            m = Mur((-sg * (x1 - x0) / 2, 0, sg * ZF), (sg * (x1 - x0) / 2, 0, sg * ZF), Y)
            gros(c, m, 0, 4.05)
            moellons(c, m.decale(0.16), 0, 0.72, rng, (0.84, 0.46), PI, profond=(0.04, 0.18), mousse=0.30)
            for y in (2.15, 4.02):
                poutre(c, 'chene', m.at(-0.01, y, 0.06), m.at(m.long + 0.01, y, 0.06), 0.26, 0.22, m.n, tints(rng, F, 0.05), 0.02, rng)
                block(c, 'bout', m.at(m.long / 2, y, 0.20), (0.20, 0.20, 0.14), F * 1.05, None, 0.02, 0.004, rng, 0.2)
            frise(c, 1, 'runes', m.at(0.05, 4.02, 0.172), m.at(m.long - 0.05, 4.02, 0.172), m.n, 0.18, GRAVE[1])
            gros(c, Mur((sg * (x1 - x0) / 2, 0, sg * ZF), (sg * (x1 - x0) / 2, 0, -sg * ZF), Y), 0, Y - 0.05)
        dallage(c, -(x1 - x0) / 2, (x1 - x0) / 2, ZF, -ZF, Y, rng, 'taille', PI * 0.92)
        pieux(c, (-(x1 - x0) / 2, 0, 0.0), ((x1 - x0) / 2, 0, 0.0), Y, rng, F, 0.30, 0.30)


# --- 2. Les remparts du bourg ------------------------------------------------------------------------------------------------------
def bourg(e, plan=Planche):
    MURS, XT, XG = plan.murs, plan.tour, plan.porte
    b, tr, p, v, t, rng = e.partie('mur'), e.partie('tour'), e.partie('porte'), e.partie('vitres'), e.partie('toit'), e.rng
    arc, bat = (e.partie('arche'), e.partie('battant')) if plan.jeu else (p, p)
    PI, CL, BRUN = np.array((0.86, 0.82, 0.80)), np.array((0.95, 0.93, 0.92)), np.array((0.62, 0.42, 0.33))
    TU = dict(mat='tuile', tint=TERRE_CUITE, rang=0.25, large=0.20, epais=0.018, forme='ecaille', mousse=0.0, spread=0.12)
    pierre = lambda o, m, y0, y1, **k: appareiller(o, m, y0, y1, rng, 0.36, (0.5, 1.0), 'taille', PI, (0.004, 0.018), 0.015, 0.010, 0.07, **k)

    def machicoulis(o, m, y, sail=0.24):
        """Une rangée de petits arcs sur corbeaux, sous le parapet."""
        n = max(2, int(round(m.long / 0.62)))
        w = m.long / n
        modillons(o, m, y - 0.56, 0.34, sail, rng, w, 0.17, 'taille', CL, bord=0.0)
        for i in range(n):
            u = np.linspace(0, np.pi, 9)
            s = w * (i + 0.5) - np.cos(u) * (w / 2 - 0.06)
            poutre(o, 'taille', m.at(s, y - 0.22 + np.sin(u) * 0.17, np.full(9, sail - 0.06)), None, 0.10, 0.14, m.n, tints(rng, CL, 0.05), 0.012, rng)
        k = max(1, int(round(m.long / 0.9)))
        for i in range(k):
            a, z = m.long * i / k, m.long * (i + 1) / k
            block(o, 'taille', m.at((a + z) / 2, y + 0.02, sail / 2 - 0.10), np.abs(m.d) * (z - a - 0.008) + np.abs(m.n) * (sail + 0.24) + UP * 0.17, tints(rng, CL, 0.05), None, 0.02, 0.003, rng, 0.2)
        return o
    # --- le mur
    for x0, x1 in MURS:
        m, d = Mur((x0, 0, ZF), (x1, 0, ZF), Y), Mur((x1, 0, ZB), (x0, 0, ZB), Y)
        pierre(b, m, 0, Y)
        pierre(b, d, 0, Y - 0.2)
        appareiller(b, m.decale(0.16), 0, 0.95, rng, 0.47, (0.8, 1.4), 'taille', PI * 0.86, (0.0, 0.014), 0.03, mousse=0.15)
        moulure(b, m, 0.95, 0.16, 0.20, rng, 'larmier', tint=CL)
        machicoulis(b, m, Y - 0.08)
        merlons(b, x0, x1, Y, rng, 'taille', PI * 1.04, CL, zf=ZF + plan.avance, pas=plan.pas(x0, x1))
        for x, sg in ((x0, -1), (x1, 1)) if plan.jeu else ():                                                      # les bouts, qui se voient aux portes
            pierre(b, Mur((x, 0, ZF * sg), (x, 0, -ZF * sg), Y), 0, Y - 0.05)
            pierre(b, Mur((x, Y, ZF if sg > 0 else ZF - 0.3), (x, Y, ZF - 0.3 if sg > 0 else ZF), 0.9), 0, 0.9)
        dallage(b, x0, x1, 0.70, ZI, Y, rng, 'taille', PI * 0.92)
        corbeaux(b, x0, x1, rng, 'taille', CL * 0.95)
        if x1 - x0 > 5:
            for s in np.arange(2.1, m.long - 0.5, 3.4):
                contrefort(b, m, s, 0.70, [(0.0, 2.4, 0.30 if plan.jeu else 0.55), (2.4, 3.5, 0.16 if plan.jeu else 0.28)], rng, tint=PI, rang=0.36)
            for i, s in enumerate(np.arange(3.8, m.long - 0.5, 3.4)):
                ecu(b, m.at(s, 2.75, 0.10), Z, 0.80, 1.02, 2, ('tour', 'cles', 'soleil')[i % 3], ((0.60, 0.13, 0.115), (0.18, 0.28, 0.42))[i % 2], DORE)
    escalier(b, plan.marches, rng, 'taille', PI, CL * 0.96)

    # --- la tour
    base = Corps(2 * HT, 2 * HT, Y, 0.0, (XT, 0))
    for m in base.murs:
        pierre(tr, m, 0, Y)
        appareiller(tr, m.decale(0.18), 0, 0.95, rng, 0.47, (0.8, 1.4), 'taille', PI * 0.86, (0.0, 0.014), 0.03, mousse=0.15)
        moulure(tr, m, 0.95, 0.16, 0.22, rng, 'larmier', tint=CL)
        chaine_d_angle(tr, m.a, m.n, -m.d, 1.1, Y - 0.3, rng, 0.36, (0.40, 0.72), tint=CL, sors=0.05)
        moulure(tr, m, Y - 0.36, 0.34, 0.26, rng, 'corniche', tint=CL)
    m = base.avant
    banniere(tr, m, HT, 3.95, 1.25, 2.6, rng, 2, 'tour', np.asarray(GARANCE) * 1.15, DORE, DORE, 'queue', 0.30, frise_=('losanges', (0.85,)))
    for sg in (-1, 1):
        q = [m.at(HT + sg * 1.65 - 0.06, 2.0, 0.022), m.at(HT + sg * 1.65 + 0.06, 2.0, 0.022), m.at(HT + sg * 1.65 + 0.06, 3.2, 0.022), m.at(HT + sg * 1.65 - 0.06, 3.2, 0.022)]
        quad(tr, 'lisse', *q, (0.05, 0.05, 0.06))
        cadre_de_pierre(tr, m, HT + sg * 1.65, 2.0, 0.12, 1.2, rng, 0.14, 0.04, 'taille', CL, linteau=0.03, appui=0.03)
    dallage(tr, XT - HT, XT + HT, HT, -HT, Y, rng, 'taille', PI * 0.92)
    for x in (-HT + 0.25, HT - 0.25):
        for z in (-1.20, HT - 0.25):
            pile_(tr, (XT + x, z), 0.50, 0.50, Y, 7.62, rng, tint=PI * 1.04, rang=0.36)
            block(tr, 'taille', (XT + x, 7.72, z), (0.66, 0.20, 0.66), CL, None, 0.03, 0.004, rng, 0.2)
    for a, z in (((-HT + 0.5, HT - 0.02), (HT - 0.5, HT - 0.02)),):                                                 # l'arc de la galerie
        f = Mur((XT + a[0], 7.0, a[1]), (XT + z[0], 7.0, z[1]), 1.2)
        f.percer(0.0, f.long, 0.0, 0.78)
        appareiller(tr, f, 0, 1.2, rng, 0.40, (0.5, 0.9), 'taille', PI * 1.04)
        tympan(tr, f, 0.0, f.long, -0.62, arc_plein(f.long, 1.40, 0.62), 1.40, 'taille', PI, 0.0, rng, 16)
        voussoirs(tr, f, f.long / 2, -0.62, f.long - 0.02, 1.40, 0.62, 0.26, 0.05, rng, 'taille', CL, 15, cle=(0.98, 0.80, 0.42))
    balustrade(tr, [(XT - HT + 0.55, Y, HT - 0.18), (XT + HT - 0.55, Y, HT - 0.18)], 0.90, rng, 'taille', CL, 'balustre', 0.26, des=False)
    plancher(tr, rng, BRUN * 1.05, cx=XT)
    montee(tr, rng, BRUN * 1.05, cx=XT)
    hau = Corps(2 * HT, 2 * HT, 0.5, 0.0, (XT, 0), 8.05)
    for i, m in enumerate(hau.murs):
        s1 = m.long if i != 2 else 1.40
        for s in np.arange(0.3, s1, 0.62):
            modillons(tr, m, -0.36, 0.34, 0.24, rng, 1.0, 0.17, 'taille', CL, bord=0.0, s0=s - 0.001, s1=s + 0.001)
        moulure(tr, m, 0.0, 0.45, 0.26, rng, 'bandeau', tint=CL, s1=s1)
    for i, (x0, x1) in enumerate(((-HT - 0.2, HT + 0.2), (-HT - 0.2, HT + 0.2), (-HT - 0.2, -1.35), (-HT - 0.2, 1.45))):
        o = Bag()
        if not plan.jeu:
            merlons(o, x0, x1, 0, rng, 'taille', PI * 1.04, CL, zf=HT + 0.20, pas=1.55)
        elif i % 2:                                                                                                # la simulation n'y met qu'un muret
            parapet_nu(o, x0 + 0.2, x1 - (0.2 if x1 > HT else 0.0), 0, rng, 'taille', PI * 1.04, CL, zf=HT)
        else:
            merlons(o, x0 + 0.2, min(x1, HT), 0, rng, 'taille', PI * 1.04, CL, zf=HT, pas=plan.pas(x0 + 0.2, min(x1, HT)))
        tr.merge(o, (XT, 8.5, 0), 90 * i)
    for x in (-HT + 0.2, HT - 0.2):
        for z in (-HT + 0.2, HT - 0.2):
            poutre(tr, 'chene', (XT + x, 8.5, z), (XT + x, 11.35, z), 0.30, 0.30, Z, BRUN, 0.03, rng)
            for sg, ax in ((-np.sign(x), X), (-np.sign(z), Z)):
                u = np.linspace(0, 1, 7)
                poutre(tr, 'chene', np.array((XT + x, 10.30, z)) + UP * (0.95 * u ** 0.8)[:, None] + ax * sg * (0.14 + 0.85 * u ** 1.6)[:, None], None, 0.14, 0.12, np.cross(ax, UP), BRUN, 0.012, rng)
    for sg in (-1, 1):
        poutre(tr, 'chene', (XT - HT - 0.3, 11.40, sg * (HT - 0.2)), (XT + HT + 0.3, 11.40, sg * (HT - 0.2)), 0.28, 0.26, UP, BRUN, 0.02, rng, bouts=1)
        poutre(tr, 'chene', (XT + sg * (HT - 0.2), 11.42, -HT - 0.3), (XT + sg * (HT - 0.2), 11.42, HT + 0.3), 0.28, 0.26, UP, BRUN, 0.02, rng, bouts=1)
    fleche(t, (XT, 0), HT + 0.80, 11.36, 17.6, rng, 4, 0.0, (0.14, 0.30), 'tuile', TERRE_CUITE, 0.25, 0.20, 0.018, 'ecaille', arete=('laiton', VIEIL_OR, 0.040), dessous=('chene', BRUN), mur=HT - 0.3)
    for i in range(4):
        o, _ = pignonnet(rng, 0.50, 0.66, 1.4, {**TU, 'rang': 0.17, 'large': 0.14, 'epais': 0.014}, ('chene', BRUN), None, None, 0.4, 0.0, 0.10, ('chene', BRUN * 0.8), 0.7)
        t.merge(o, np.array((XT, 13.0, 0)) + turn(90 * i) @ np.array((0, 0, 1.95)), 90 * i)
    tournage(t, 'laiton', [(0.10, -0.40), (0.13, -0.05), (0.05, 0.02), (0.05, 0.25), (0.16, 0.34), (0.18, 0.45), (0.14, 0.56), (0.05, 0.62), (0.03, 0.85)], (XT, 17.55, 0), UP, 14, OR)
    girouette(t, (XT, 18.3, 0), rng, 'fanion', 1.5, 20, 0.9)
    o = Bag()
    brasero_2(o, rng)
    tr.merge(o, (XT + 0.4, 8.53, 0.7), scale=1.1)

    # --- la porte : une arche, un écu, deux échauguettes rondes, la herse relevée
    xl, xr = XG - ESP / 2, XG + ESP / 2
    for sg in COTES[plan.jeu]:
        cx = XG + sg * (ESP / 2 + 0.8)
        pil = Corps(1.6, 2.2, 6.4, 0.0, (cx, 0))
        for m in pil.murs:
            pierre(p, m, 0, 6.4)
            appareiller(p, m.decale(0.15), 0, 0.95, rng, 0.47, (0.8, 1.4), 'taille', PI * 0.86, (0.0, 0.014), 0.03, mousse=0.15)
            moulure(p, m, 0.95, 0.16, 0.19, rng, 'larmier', tint=CL)
            chaine_d_angle(p, m.a, m.n, -m.d, 1.1, 5.2, rng, 0.36, (0.36, 0.62), tint=CL, sors=0.045)
        culot(p, (cx, 0), 1.80, 3.75, 5.05, rng, 'taille', CL, 5, 1.02, 34)
        ech = MurRond((cx, 0), 1.75, 3.65, base=5.05)
        appareiller(p, ech, 0, 3.65, rng, 0.34, (0.42, 0.80), 'taille', PI * 1.03, (0.004, 0.016), 0.014, 0.010, 0.07)
        moulure(p, ech, 0.0, 0.20, 0.12, rng, 'tore', tint=CL, pas=0.7)
        moulure(p, ech, 3.32, 0.36, 0.26, rng, 'corniche', tint=CL, pas=0.7)
        modillons(p, ech, 3.02, 0.28, 0.22, rng, 0.55, 0.15, tint=CL)
        for a in (0, 90, 180, 270):
            pl = ech.plat(a + (0 if a % 180 else 0), 0.9, 0.0, 1.05)
            quad(v, 'vitre', pl.at(0.31, 0.0, 0.03), pl.at(0.59, 0.0, 0.03), pl.at(0.59, 1.15, 0.03), pl.at(0.31, 1.15, 0.03), 0.72, ((0.3, 0.9), (0.7, 0.9), (0.7, 0.1), (0.3, 0.1)))
            plombs(v, pl, 0.31, 0.59, 0.0, 1.15, 0.038, 0.11, large=0.015)
            cadre_de_pierre(p, pl, 0.45, 0.0, 0.28, 1.15, rng, 0.13, 0.07, 'taille', CL, linteau=0.05, appui=0.05)
        toit_rond(t, (cx, 0), [(2.18, 8.62), (1.95, 8.98), (1.10, 10.6), (0.42, 12.2), (0.02, 13.4)], rng, 'tuile', TERRE_CUITE, 0.24, 0.20, 0.018, forme='ecaille', mur=1.70, dessous=('chene', BRUN))
        epi(t, (cx, 13.25, 0), 1.25, rng, 'or', 1.05)
        fan = Bag()
        fanion(fan, (0.03, 0.85, 0), X, 1.15, 0.58, 2, 'tour', rng)
        t.merge(fan, (cx, 13.9, 0), 14)
        q = Mur((cx - 0.8, 0, 1.10), (cx + 0.8, 0, 1.10), 4.7)
        banniere(p, q, 0.8, 3.70, 0.90, 2.0, rng, 2, 'soleil', np.asarray(GARANCE) * 1.15, DORE, DORE, 'queue', 0.24, frise_=('losanges', (0.85,)))
        if not plan.jeu:                                                                                           # dans le jeu, rien au sol que la simulation ne connaisse
            o = Bag()
            brasero_2(o, rng)
            p.merge(o, (cx + sg * 1.35, 0.0, 2.2), scale=1.35)
    hf, fl = 5.75, 1.25
    for sg, z in ((1, 0.70), (-1, -0.70)):
        f = Mur((xl, 0, z), (xr, 0, z), 7.3) if sg > 0 else Mur((xr, 0, z), (xl, 0, z), 7.3)
        f.percer(0.0, ESP, 0.0, hf)
        pierre(arc, f, hf, 7.25)
        tympan(arc, f, 0.0, ESP, 0.0, arc_plein(ESP, hf, fl), hf, 'taille', PI, 0.0, rng, 24)
        k = 27
        A = np.linspace(-1, 1, k + 1)
        for i in range(k):
            tt = np.linspace(A[i], A[i + 1], 3)
            g = 1.35 if i == k // 2 else 1.0
            (xi, yi), (xe, ye) = trace_arc(ESP, hf, fl, tt), trace_arc(ESP, hf, fl, tt, 0.50 * g)
            poly = np.vstack([np.stack([ESP / 2 + xi, yi], 1), np.stack([ESP / 2 + xe, ye], 1)[::-1]])
            pave(arc, f.at, poly, 0.07 * g, 0.018, 'taille', tints(rng, (0.98, 0.80, 0.42) if g > 1 else (CL if i % 2 else PI * 0.94), 0.04), rng, 0.010, -0.05)
        moulure(arc, f, 6.95, 0.30, 0.22, rng, 'corniche', tint=CL)
    u = np.linspace(0, ESP, 33)
    g = arc_plein(ESP, hf, fl)
    G = np.stack([np.stack([xl + u, g(u), np.full(33, z)], 1) for z in (0.70, -0.70)], 1)                             # le dessous de l'arche
    grid(arc, 'taille', G, np.stack([np.repeat(u[:, None], 2, 1), np.broadcast_to((0, 1.4), (33, 2))], -1) / 0.9, np.broadcast_to(PI * 0.62, G.shape), np.broadcast_to(-UP, G.shape), False)
    grid(arc, 'taille', G, np.stack([np.repeat(u[:, None], 2, 1), np.broadcast_to((0, 1.4), (33, 2))], -1) / 0.9, np.broadcast_to(PI * 0.62, G.shape), np.broadcast_to(-UP, G.shape), True)
    for zf, sg in ((0.78, 1), (-0.48, -1)):
        merlons(arc, xl + 0.75, xr - 0.75, 7.22, rng, 'taille', PI * 1.04, CL, 0.55, 0.50, 0.70, 1.3, zf, 0.30)
    dallage(arc, xl, xr, 0.6, -0.6, 7.22, rng, 'taille', PI * 0.92)
    ecu(arc, (XG, 6.55, 0.90), Z, 1.55, 1.95, 2, 'tour', (0.60, 0.13, 0.115), DORE)
    for sg in (-1, 1):
        ecu(arc, (XG + sg * 1.75, 6.45, 0.82), Z, 0.95, 1.20, 2, 'soleil' if sg > 0 else 'cles', (0.18, 0.28, 0.42), DORE)
    for i in range(17):                                                                                            # la herse, dont on voit les pointes sous l'arche
        x = xl + 0.35 + i * (ESP - 0.7) / 16
        y0 = float(g(x - xl)) - 0.62
        poutre(arc, 'forge', (x, y0, -0.30), (x, y0 + 1.6, -0.30), 0.075, 0.075, Z, (0.42, 0.43, 0.46), 0.012)
        tournage(arc, 'forge', [(0.052, 0.0), (0.058, -0.05), (0.0, -0.24)][::-1], (x, y0, -0.30), UP, 4, (0.46, 0.47, 0.50), facettes=True)
    x = np.linspace(xl + 0.3, xr - 0.3, 17)
    for q in (0.22, 0.50):
        poutre(arc, 'forge', np.stack([x, g(x - xl) - 0.62 + q, np.full(17, -0.30)], 1), None, 0.075, 0.045, Z, (0.42, 0.43, 0.46), 0.010)
    for x in (-2.5, 2.5):
        y = float(g(ESP / 2 + x))
        chaine(arc, (XG + x, y - 0.02, 0.2), (XG + x, y - 0.75, 0.2), 0.0, 0.08, 0.011, 'laiton', OR)
        arc.merge(lanterne(2, 2.1, rng), (XG + x, y - 0.74, 0.2))
    battants(bat, plan, rng, lambda r: vantail(r, 3.6, 4.4 + plan.seuil, (0.72, 0.36, 0.28), 'chene', 'panneaux', None, (FER, 'crosses'), 0.20))
    for x0, x1 in plan.courtines:                                                                                  # dans le jeu : ce qui joint la porte au rempart, par morceaux
        c, long = e.partie('courtine'), x1 - x0
        for sg in (1, -1):
            m = Mur((-sg * long / 2, 0, sg * ZF), (sg * long / 2, 0, sg * ZF), Y)
            pierre(c, m, 0, Y)
            appareiller(c, m.decale(0.16), 0, 0.95, rng, 0.47, (0.8, 1.4), 'taille', PI * 0.86, (0.0, 0.014), 0.03, mousse=0.15)
            moulure(c, m, 0.95, 0.16, 0.20, rng, 'larmier', tint=CL)
            machicoulis(c, m, Y - 0.08)
            pierre(c, Mur((sg * long / 2, 0, sg * ZF), (sg * long / 2, 0, -sg * ZF), Y), 0, Y - 0.05)
        dallage(c, -long / 2, long / 2, ZF, -ZF, Y, rng, 'taille', PI * 0.92)
        merlons(c, -long / 2, long / 2, Y, rng, 'taille', PI * 1.04, CL, 0.12, 0.46, 0.62, long / 2, 0.25, 0.50, fente=False)


# --- 3. Le mur des vagues ------------------------------------------------------------------------------------------------------------

def vagues(e):
    b, tr, p, v, t, rng = e.partie('mur'), e.partie('tour'), e.partie('porte'), e.partie('vitres'), e.partie('toit'), e.rng
    BL, TQ, DE, GR = np.array((0.95, 0.95, 0.93)), np.array((0.54, 0.65, 0.67)), np.asarray(DERIVE), np.array((0.62, 0.68, 0.72))
    TU = np.array((0.50, 0.63, 0.65))

    def crete_de_vague(o, x0, x1, zf, y, plein=0.9, haut=0.55, pas=1.5, epais=0.30, chaperon=True):
        """Un parapet blanc dont les créneaux roulent comme des vagues : ils montent doucement et retombent d'un coup."""
        n = max(1, int(round((x1 - x0) / pas)))
        L = (x1 - x0) / n
        q = np.array((0.0, 0.06, 0.16, 0.28, 0.40, 0.50, 0.57, 0.62, 0.645, 0.64, 0.66, 0.70, 0.78, 0.88, 1.0))
        h = np.array((0.0, 0.02, 0.09, 0.25, 0.52, 0.78, 0.93, 1.0, 0.95, 0.62, 0.34, 0.16, 0.05, 0.01, 0.0))
        s = np.concatenate([[x0 + (i + k) * L for k in q[:-1]] for i in range(n)] + [[x1]])
        f = plein + haut * np.concatenate([h[:-1]] * n + [[0.0]])
        m = len(s)
        for z, sg in ((zf, 1), (zf - epais, -1)):
            P = np.stack([np.stack([s, np.full(m, y), np.full(m, z)], 1), np.stack([s, y + f * 0.6, np.full(m, z)], 1), np.stack([s, y + f, np.full(m, z)], 1)], 1)
            C = np.broadcast_to(BL, P.shape) * np.array((0.86, 1.0, 1.0))[None, :, None]
            grid(o, 'crepi', P, np.stack([P[..., 0], -P[..., 1]], -1) / np.asarray(TILE['crepi']), C, np.broadcast_to(Z * sg, P.shape), sg > 0)
        c = np.stack([s, y + f + 0.02, np.full(m, zf - epais / 2)], 1)
        poutre(o, 'taille', c, None, epais + 0.14, 0.11, UP, GR * 1.12, 0.03, rng)
        return o
    # --- le mur blanc, son pied de granit, une ceinture de bordage
    for x0, x1 in MURS:
        m, d = Mur((x0, 0, ZF), (x1, 0, ZF), Y), Mur((x1, 0, ZB), (x0, 0, ZB), Y)
        crepir(b, m, BL, 'crepi', 0.6, Y, rng, 0.03, 0.30, 0.25)
        moellons(b, d, 0, Y - 0.2, rng, (0.52, 0.32), BL, profond=(0.02, 0.06), chaux=0.88, joint=(0.92, 0.92, 0.90))
        moellons(b, m.decale(0.20), 0, 1.15, rng, (0.92, 0.56), GR, profond=(0.03, 0.18), bevel=0.06, mousse=0.40)
        for j, (y, ton) in enumerate(((2.95, TQ), (3.24, TQ), (3.53, BL * 0.96), (3.82, TQ), (4.11, TQ))):
            cut = np.arange(0, m.long + 0.01, 2.4) + (1.2 if j % 2 else 0.0)
            cut = np.unique(np.clip(np.concatenate([[0], cut, [m.long]]), 0, m.long))
            for a, z in zip(cut[:-1], cut[1:]):
                planche(b, 'bois', m.at(a + 0.005, y, 0.075 + 0.012 * (j % 2)), m.at(z - 0.005, y, 0.075 + 0.012 * (j % 2)), 0.31, 0.05, unit(Z - UP * 0.12), tints(rng, ton, 0.07), 0.008, rng)
        k = max(1, int(round(m.long / 2.9)))
        for i in range(k):                                                                                         # des côtes de baleine en contreforts
            c, u = m.long * (i + 0.5) / k, np.linspace(0, 1, 15)
            tube(b, 'os', m.at(np.full(15, c), 4.55 * u, 0.14 + 1.05 * np.cos(u * np.pi / 2) ** 1.25 + 0.10 * np.sin(np.pi * u)), np.interp(u, (0, 0.08, 0.4, 0.92, 1), (0.24, 0.17, 0.145, 0.115, 0.13)), 11, 0, 0.78, X, tints(rng, IVOIRE, 0.03), rng)
            ligature(b, m.at(c, 4.18, 0.27), UP, 0.155, 0.24, 0.018)
        for s in np.arange(0.16, m.long, 1.45):
            poutre(b, 'bois', m.at(s, 2.80, 0.12), m.at(s, 4.26, 0.12), 0.13, 0.07, m.n, tints(rng, DE, 0.05), 0.014, rng)
        poutre(b, 'bois', m.at(0, 4.36, 0.12), m.at(m.long, 4.36, 0.12), 0.30, 0.20, UP, DE, 0.03, rng)
        crete_de_vague(b, x0, x1, ZF + 0.02, Y)
        dallage(b, x0, x1, 0.50, ZI, Y, rng, 'taille', GR * 1.05)
        corbeaux(b, x0, x1, rng, 'bois', DE)
        if x1 - x0 > 5:
            for i, s in enumerate(m.long * (np.arange(1, 6) / 6.0)[::2] if m.long > 5 else ()):
                hublot_ = m.at(s, 2.05, 0.10)
                bouee(b, hublot_ + UP * 0.1, 0.16, 0.36, ((0.70, 0.22, 0.17), BL)) if i % 2 else b.merge(lanterne(3, 1.5, rng, i % 4 == 0), hublot_ + UP * 0.45)
                cord(b, [hublot_ + UP * (0.45 if i % 2 == 0 else 0.30), m.at(s, 2.9, 0.12)], 0.012, 5, 0.9)
    escalier(b, -15.8, rng, 'taille', GR, GR * 1.12)

    # --- la tour : un pied de phare, des côtes de baleine, un toit fait d'une barque retournée
    base = Corps(2 * HT, 2 * HT, Y, 0.0, (XT, 0))
    for m in base.murs:
        crepir(tr, m, BL, 'crepi', 0.5, Y, rng, 0.03, 0.30, 0.25)
        moellons(tr, m.decale(0.22), 0, 1.25, rng, (0.92, 0.56), GR, profond=(0.03, 0.18), bevel=0.06, mousse=0.40)
        chaine_d_angle(tr, m.a, m.n, -m.d, 1.2, Y - 0.3, rng, 0.36, (0.38, 0.70), 'taille', GR * 1.08, 0.06)
        crepir(tr, m, TQ, 'crepi', 2.35, 3.55, rng, 0.012, 0.34, 0.05, n=0.022)
        poutre(tr, 'taille', m.at(-0.16, Y - 0.16, 0.08), m.at(m.long + 0.16, Y - 0.16, 0.08), 0.42, 0.30, UP, GR * 1.12, 0.05, rng)
    m = base.avant
    signe(tr, 3, 'baleine', m.at(HT, 2.95, 0.05), Z, 1.15, UP, BL)
    dallage(tr, XT - HT, XT + HT, HT, -HT, Y, rng, 'taille', GR * 1.05)
    for x in (-HT + 0.25, HT - 0.25):
        for z in (-1.20, HT - 0.25):
            u = np.linspace(0, 1, 15)
            q = np.stack([XT + x + np.sign(x) * 0.16 * np.sin(np.pi * u), Y + 3.75 * u, z + (0.16 if z > 0 else -0.05) * np.sin(np.pi * u)], 1)
            tube(tr, 'os', q, np.interp(u, (0, 0.10, 0.5, 0.92, 1), (0.26, 0.20, 0.17, 0.19, 0.23)), 11, 0, 0.82, Z, tints(rng, IVOIRE, 0.03), rng)
            for y in (0.10, 0.92):
                ligature(tr, (XT + x + np.sign(x) * 0.16 * math.sin(math.pi * y), Y + 3.75 * y, z), UP, 0.205, 0.26, 0.020)
    for h in (0.45, 0.88):
        cord(tr, [(XT - HT + 0.35, Y + h, HT - 0.2), (XT, Y + h - 0.10, HT - 0.2), (XT + HT - 0.35, Y + h, HT - 0.2)], 0.030, 6, 0.95)
    plancher(tr, rng, DE, 'bois')
    montee(tr, rng, DE, 'bois')
    for i, (x0, x1) in enumerate(((-HT, HT), (-HT, HT), (-HT, -1.35), (-HT, 1.45))):
        o = Bag()
        crete_de_vague(o, x0, x1, HT + 0.02, 0.0, pas=1.38)
        for j, (y, ton) in enumerate(((-0.30, TQ), (-0.03, BL * 0.96), (0.24, TQ), (0.51, TQ))):
            planche(o, 'bois', (x0 - 0.06, y, HT + 0.06), (x1 + 0.06, y, HT + 0.06), 0.29, 0.05, unit(Z - UP * 0.12), tints(rng, ton, 0.07), 0.008, rng)
        tr.merge(o, (XT, 8.5, 0), 90 * i)
    for x in (-HT + 0.2, HT - 0.2):
        for z in (-HT + 0.2, HT - 0.2):
            u = np.linspace(0, 1, 11)
            q = np.stack([XT + x + np.sign(x) * 0.12 * np.sin(np.pi * u), 8.5 + 2.95 * u, np.full(11, z)], 1)
            tube(tr, 'os', q, np.interp(u, (0, 0.10, 0.5, 1), (0.19, 0.145, 0.125, 0.15)), 10, 0, 0.85, Z, tints(rng, IVOIRE, 0.03), rng)
    for sg in (-1, 1):
        poutre(tr, 'bois', (XT - HT - 0.3, 11.42, sg * (HT - 0.2)), (XT + HT + 0.3, 11.42, sg * (HT - 0.2)), 0.28, 0.24, UP, DE, 0.03, rng, bouts=1)
        poutre(tr, 'bois', (XT + sg * (HT - 0.2), 11.44, -HT - 0.3), (XT + sg * (HT - 0.2), 11.44, HT + 0.3), 0.28, 0.24, UP, DE, 0.03, rng, bouts=1)

    def coque(q, f):
        q, f = np.broadcast_arrays(np.asarray(q, float), np.asarray(f, float))
        x = (2 * q - 1) * 4.6
        lar = 3.35 * np.sin(np.clip(q, 0.0, 1) * np.pi) ** 0.55
        a = f * np.pi / 2
        c = np.abs(2 * q - 1)
        y0, y1 = 11.72 - 0.42 * c ** 2.2, 14.35 - 2.35 * c ** 5
        return np.stack([x, y0 + (y1 - y0) * np.sin(a) ** 0.82, lar * np.cos(a) ** 0.78], -1)
    n = 11
    o = Bag()
    bordage_retourne(o, coque, n, [BL * 0.96] + [TQ] * 3 + [BL * 0.92] + [np.array((0.48, 0.50, 0.52))] * (n - 5), rng)
    q = np.linspace(0, 1, 30)
    for sg in (-1, 1):
        poutre(o, 'bois', coque(q, np.zeros(30)) * (1, 1, sg), None, 0.17, 0.18, UP, DE * 0.95, 0.02, rng)
    poutre(o, 'chene', coque(q, np.ones(30)) + UP * 0.08, None, 0.20, 0.26, UP, VIEUX, 0.03, rng)
    for sg in (-1, 1):                                                                                             # l'étrave, qui retombe jusqu'au plat-bord
        w = np.array([(sg * 3.30, 14.12, 0), (sg * 4.15, 13.42, 0), (sg * 4.62, 12.40, 0), (sg * 4.72, 11.30, 0), (sg * 4.66, 10.95, 0)])
        poutre(o, 'chene', Ch.spline(w, 14), None, 0.26, 0.22, Z, VIEUX, 0.03, rng)
    t.merge(o, (XT, 0, 0))
    for x in (-1.6, 1.6):
        f = np.linspace(-1, 1, 25)
        q = (x + 4.6) / 9.2
        P = np.stack([coque(q, 1 - abs(k)) * (1, 1, np.sign(k) if k else 1) for k in f]) + np.stack([0 * f, 0.09 * (1 - np.abs(f)) + 0.04, np.sign(f) * 0.06], 1) + (XT, 0, 0)
        cord(t, P, 0.026, 6, 0.85)
    tube(t, 'bois', [(XT, 13.9, 0), (XT, 18.2, 0)], (0.10, 0.05), 9, tint=DE)
    t.merge(nef(rng, 1.5, ('laiton', [np.asarray(BRONZE)] * 5), ('laiton', np.asarray(BRONZE) * 1.05), ('laiton', BRONZE)), (XT, 18.1, 0), 20)
    for sg in (-1, 1):
        pavois(t, (XT, 17.9, 0), (XT + sg * 4.7, 12.2, 0), rng, 7, 0.30, 0.50)
    o = Bag()
    brasero_3(o, rng)
    tr.merge(o, (XT + 0.4, 8.53, 0.7), scale=1.0)

    # --- la porte : deux mâchoires de baleine, deux échauguettes à dôme, un pont de navire
    for sg in (-1, 1):
        cx = XG + sg * (ESP / 2 + 0.8)
        pil = Corps(1.6, 2.2, 5.2, 0.0, (cx, 0))
        for m in pil.murs:
            crepir(p, m, BL, 'crepi', 0.5, 5.2, rng, 0.02, 0.30, 0.25)
            moellons(p, m.decale(0.18), 0, 1.25, rng, (0.80, 0.50), GR, profond=(0.03, 0.16), bevel=0.06, mousse=0.40)
            chaine_d_angle(p, m.a, m.n, -m.d, 1.2, 4.0, rng, 0.36, (0.34, 0.60), 'taille', GR * 1.08, 0.05)
        culot(p, (cx, 0), 1.78, 3.75, 4.95, rng, 'taille', GR * 1.12, 4, 1.02, 34)
        ech = MurRond((cx, 0), 1.70, 3.75, base=4.95)
        for y0, y1, ton in ((0.0, 1.0, BL), (1.0, 2.35, TQ), (2.35, 3.75, BL)):
            crepir(p, ech, ton, 'crepi', y0, y1, rng, 0.012, 0.30, 0.05)
        for y in (1.0, 2.35):
            moulure(p, ech, y - 0.06, 0.12, 0.06, rng, 'tore', 'taille', GR * 1.12, pas=0.7)
        moulure(p, ech, 3.45, 0.32, 0.24, rng, 'corniche', 'taille', GR * 1.15, pas=0.7)
        for a in (0, 90, 180, 270):
            hublot(p, v, ech.plat(a, 1.2, 0.02, 1.68), 0.6, 0.0, 0.40, rng, ('laiton', BRONZE), 0.03, 3)
        toit_rond(t, (cx, 0), [(2.16, 8.66), (2.02, 9.05), (1.72, 9.95), (1.05, 10.85), (0.42, 11.45), (0.18, 12.2), (0.07, 13.1)], rng, 'tuile', TU, 0.20, 0.19, 0.016, forme='ecaille', mur=1.66, dessous=('bois', DE))
        boule(t, 'laiton', (cx, 13.18, 0), 0.15, BRONZE, 12, 7)
        girouette(t, (cx, 13.25, 0), rng, 'poisson', 1.35, 25, 0.85)
        for sz in (-1, 1):                                                                                         # les mâchoires : du sol à la clef, devant et derrière
            u = np.linspace(0, 1, 26)
            x = XG + sg * (ESP / 2 + 0.55) * np.cos(u * np.pi / 2) ** 0.62
            y = 0.0 + 8.9 * np.sin(u * np.pi / 2) ** 0.92
            P = np.stack([x, y, np.full(26, sz * (1.42 - 0.72 * 0))], 1)
            P[:, 2] = sz * (1.52 - 0.62 * u ** 1.5)
            tube(p, 'os', P, np.interp(u, (0, 0.08, 0.35, 0.9, 1), (0.42, 0.30, 0.26, 0.20, 0.17)), 13, 0, 0.72, Z, tints(rng, IVOIRE, 0.03), rng)
            for q in (0.10, 0.42):
                i = int(q * 25)
                ligature(p, P[i], unit(P[i + 1] - P[i - 1]), 0.30, 0.40, 0.026)
        o = Bag()
        brasero_3(o, rng)
        p.merge(o, (cx + sg * 1.35, 0.0, 2.3), scale=1.25)
    for sz in (-1, 1):
        ligature(p, (XG, 8.88, sz * 0.90), X, 0.22, 0.60, 0.028)
    poutre(p, 'os', (XG, 8.85, -0.95), (XG, 8.85, 0.95), 0.26, 0.24, UP, IVOIRE, 0.05, rng)
    # le pont : un pan de coque entre les piliers, bastingage de corde
    xl, xr = XG - ESP / 2 - 0.1, XG + ESP / 2 + 0.1
    u = np.linspace(0, 1, 21)
    x = xl + (xr - xl) * u
    fl = 0.55 * (1 - (2 * u - 1) ** 2)
    for sz in (-1, 1):
        for j, ton in enumerate((TQ * 0.9, TQ, BL * 0.95, TQ)):
            P = np.stack([x, 4.72 + 0.27 * j + fl, np.full(21, sz * (0.62 + 0.035 * j))], 1)
            poutre(p, 'bois', P, None, 0.055, 0.29, UP, tints(rng, ton, 0.05), 0.008, rng)
        poutre(p, 'bois', np.stack([x, 5.72 + fl, np.full(21, sz * 0.76)], 1), None, 0.20, 0.13, UP, DE, 0.02, rng)
        poutre(p, 'bois', np.stack([x, 4.56 + fl, np.full(21, sz * 0.60)], 1), None, 0.18, 0.18, UP, DE * 0.9, 0.02, rng)
        for i in range(2, 19, 2):
            tournage(p, 'bois', [(0.05, 0.0), (0.055, 0.06), (0.035, 0.12), (0.035, 0.62), (0.055, 0.70), (0.0, 0.78)], (x[i], 5.76 + fl[i], sz * 0.76), UP, 9, DE, rng)
        for h in (0.36, 0.66):
            cord(p, np.stack([x[2:19], 5.76 + fl[2:19] + h - 0.05 * np.abs(np.sin(np.arange(17) * np.pi / 2)), np.full(17, sz * 0.76)], 1), 0.020, 6, 0.95)
    for i in range(20):
        planche(p, 'bois', ((x[i] + x[i + 1]) / 2, 5.55 + (fl[i] + fl[i + 1]) / 2, -0.70), ((x[i] + x[i + 1]) / 2, 5.55 + (fl[i] + fl[i + 1]) / 2, 0.70), 0.39, 0.05, UP, tints(rng, DE, 0.08), 0.006, rng)
    silhouette(p, 'bois', 'baleine', (XG - 0.05, 6.35, 0.92), X, UP, 3.3, 0.16, BL * 0.95)
    boule(p, 'blanc', (XG + 1.22, 6.93, 1.01), 0.055, (0.10, 0.14, 0.16), 9, 5)
    for sg in (-1, 1):
        pavois(p, (XG, 8.7, 0.98), (XG + sg * 3.6, 6.9, 0.98), rng, 7, 0.35, 0.44)
    for q in (-2.5, 2.5):
        cord(p, [(XG + q, 4.85, 0), (XG + q, 4.25, 0)], 0.018, 5, 0.9)
        p.merge(lanterne(3, 2.4, rng), (XG + q, 4.30, 0))
    battants(p, Planche, rng, lambda r: vantail(r, 3.6, 4.4, (0.46, 0.60, 0.62), 'bois', 'planches', None, (FER, 'crosses'), 0.20))


CHOIX = {'numero': 108, 'element': "Rempart, tour et porte de ville", 'boite': (31.0, 20.0, 6.4), 'choix': {
    1: {'titre': "Le rempart des brumes", 'texte': "gros blocs lacés de poutres, pieux pointus, boucliers pendus, guérites aux dragons", 'fait': brumes},
    2: {'titre': "Les remparts du bourg", 'texte': "pierre claire, mâchicoulis et créneaux, arche à l'écu, herse relevée, toits rouges", 'fait': bourg},
    3: {'titre': "Le mur des vagues", 'texte': "créneaux en vagues, bordage de navire, mâchoires de baleine, barque retournée sur la tour", 'fait': vagues}}}


def rang(scene=2, **k):
    vue = {'scene': scene, 'lentille': 30, **k}
    gens = [['militia', XG - 6.6, 2.7, 10, 9, ''], ['merchant', XG + 0.9, 1.6, 200, 8, ''], ['soldier', XG + 4.7, 2.6, -12, 10, '']]
    betes = [['horse', XG - 1.0, 0.6, 172, 1]]
    vie = {'gens': gens, 'betes': betes}
    return [(860, [{**vue, 'look': [0.0, 9.0, 0.0], 'half': 10.7, 'cap': 16, 'plongee': 5, 'large': 1.66, **vie}, {**vue, 'look': [XG, 6.1, 0.6], 'half': 7.4, 'cap': 8, 'plongee': 1, 'large': 0.92, **vie}]),
            (720, [{**vue, 'look': [-6.3, 6.6, -1.2], 'half': 7.9, 'cap': -154, 'plongee': 14, 'large': 1.40}, {**vue, 'nuit': 1, 'look': [1.2, 7.2, 0.0], 'half': 8.4, 'cap': 24, 'plongee': 4, 'large': 1.70, **vie}]),
            (600, [{**vue, 'look': [XT, 11.0, 0.6], 'half': 4.1, 'cap': 26, 'plongee': 6, 'large': 1.10}, {**vue, 'look': [-11.4, 3.9, 0.8], 'half': 2.8, 'cap': 22, 'plongee': 8, 'large': 1.36}, {**vue, 'look': [XG - 4.0, 6.0, 0.6], 'half': 3.6, 'cap': 24, 'plongee': -4, 'large': 1.05}])]


VUES = {'groupe_haut': 520, 'jeu': {'decor': 'rempart', 'cap': 16, 'plongee': 6}, 'groupe': [('r0_0', 1.0)], 'rangs': rang()}
CHOIX['choix'][3]['vues'] = {'rangs': rang(3)}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
