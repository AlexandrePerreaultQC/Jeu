"""142. Le tonneau et la caisse tout seuls, tirés des planches 83 et 84 déjà choisies : ceux des maisons, des camps et de
l'épave (home_catalog.gd, « barrel » et « crate »). Tonneau de 0,7 x 0,9 x 0,7 m, caisse de 0,9 x 0,8 x 0,9 m, chacun sa partie.
python e142_seuls.py <dossier> [choix] [brouillon]"""
import sys

from e83_tonneaux import *  # noqa: F401,F403
from e84_caisses import ferrures, poignee_de_corde

H, R_ = 0.90, 0.315


def brumes(e):
    rng = e.rng
    o = e.partie('tonneau')
    t = tonneau(R_, H, 18, 'chene', FUME, 'fer', rng)
    tour = lambda y: float(galbe(y / H, R_)) + 0.001
    frise_ronde(t, 1, 'tresse', tour, H * 0.5 - 0.062, H * 0.5 + 0.062, GRAVE[1])
    for s in (-1, 1):
        poignee(t, (s * (tour(H * 0.90) - 0.004), H * 0.905, 0), (s, 0, 0), 0.036)
    o.merge(t, (0, 0, 0), yaw=12)
    o = e.partie('caisse')
    t = caisse(0.88, 0.76, 0.88, rng, 'chene', FUME, 5, 0.003, bois_use=0.6)
    ferrures(t, 0.88, 0.76, 0.88, (-0.27, 0.27))
    for s in (-1, 1):
        poignee_de_corde(t, (s * 0.448, 0.56, 0), (s, 0, 0))
        frise(t, 1, 'runes', (-s * 0.245, 0.46, s * 0.4405), (s * 0.245, 0.46, s * 0.4405), (0, 0, s), 0.098, GRAVE[1], retrait=0.004)
    signe(t, 1, 'corbeau', (0, 0.215, 0.4425), Z, 0.22, tint=ARGENT)
    o.merge(t)
    e.salir(0.18, 0.35)


def guilde(e):
    rng = e.rng
    o = e.partie('tonneau')
    t = tonneau(R_, H, 18, 'chene', MIEL, 'laiton', rng)
    signe_rond(t, 2, 'balance', R_, H * 0.5, 0.24, 0, (0.44, 0.09, 0.07))
    signe_rond(t, 2, 'balance', R_, H * 0.5, 0.24, 180, (0.44, 0.09, 0.07))
    o.merge(t, (0, 0, 0), yaw=8)
    o = e.partie('caisse')
    t = caisse(0.88, 0.76, 0.88, rng, 'chene', MIEL, 5, 0.002, ferrure=('laiton', OR))
    for s in (1, -1):
        q = [(s * x, y, s * 0.4415) for x, y in ((-0.265, 0.16), (0.265, 0.16), (0.265, 0.62), (-0.265, 0.62))]
        quad(t, 'chene', *q, (0.74, 0.19, 0.175))
        quad_cadre(t, 'laiton', [p + np.array((0, 0, s * 0.001)) for p in np.asarray(q)], X * s, 0.018, 0.008, OR)
        signe(t, 2, 'tour', (0, 0.39, s * 0.4425), (0, 0, s), 0.36)
        poignee(t, (s * 0.442, 0.56, 0), (s, 0, 0), 0.050, 'laiton', OR)
    o.merge(t)
    e.salir(0.16, 0.28)


def mer(e):
    rng = e.rng
    o = e.partie('tonneau')
    t = tonneau(R_, H, 18, 'bois', DERIVE, 'corde', rng)
    signe_rond(t, 3, 'baleine', R_, H * 0.5, 0.26, 0, (0.20, 0.34, 0.42))
    signe_rond(t, 3, 'baleine', R_, H * 0.5, 0.26, 180, (0.20, 0.34, 0.42))
    coquille(t, (0.10, H + 0.012, 0.06), (0.1, 1, 0.1), 0.075)
    etoile(t, (-0.09, H + 0.006, -0.05), 0.075, 20)
    o.merge(t, (0, 0, 0), yaw=-10)
    o = e.partie('caisse')
    t = caisse(0.88, 0.76, 0.88, rng, 'bois', DERIVE, 5, 0.006, bois_use=0.6)
    signe(t, 3, 'ancre', (0, 0.40, 0.4455), Z, 0.34, tint=(0.20, 0.34, 0.42))
    for s in (-1, 1):
        poignee_de_corde(t, (s * 0.448, 0.56, 0), (s, 0, 0))
    tour = np.linspace(0, 2 * np.pi, 5) + np.pi / 4
    for y in (0.10, 0.66):
        c = np.stack([np.sign(np.sin(tour)) * 0.452, np.full(5, y), np.sign(np.cos(tour)) * 0.452], 1)
        cord(t, c, 0.0115, 6, 0.95)
    o.merge(t)
    e.salir(0.18, 0.30, (0.66, 0.60, 0.52))


CHOIX = {'numero': 142, 'element': 'Le tonneau et la caisse', 'boite': (0.9, 0.9, 0.9), 'choix': {
    1: {'titre': 'Chêne et runes', 'texte': "le fût du brasseur et la caisse du forgeron", 'fait': brumes},
    2: {'titre': 'Miel et laiton', 'texte': "la futaille du receveur et la caisse de la guilde", 'fait': guilde},
    3: {'titre': 'Bois de mer', 'texte': "la tonne du saloir et la caisse à l'ancre", 'fait': mer}}}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
