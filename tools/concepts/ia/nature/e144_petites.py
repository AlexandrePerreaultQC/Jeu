"""144. Les petites choses du sol une à une, tirées des planches 125.1 et 125.3 déjà choisies : chacune sa partie, le pied à l'origine,
moins de 25 cm de haut. src/view/ground_details.gd les sème autour du joueur, selon la table DETAILS de src/world/ground_style.gd.
python e144_petites.py <dossier> [choix] [brouillon]"""
import sys

from e125_herbes import *  # noqa: F401,F403
from e125_herbes import np, math  # noqa: F401


def semis(rng, n, r):
    """n places dans un rond de r mètres, bien réparties."""
    k = np.arange(n)
    a = k * 2.4 + rng.uniform(0, 6.28)
    d = r * np.sqrt((k + 0.25) / n)
    return np.stack([d * np.cos(a), 0 * a, d * np.sin(a)], 1)


def lande(e):
    rng = e.rng
    plantes(e.partie('bruyere'), rng, semis(rng, 4, 0.22), 1, (0.16, 0.24), (0.95, 0.92, 0.98), 2, 0.95)
    plantes(e.partie('fougerette'), rng, semis(rng, 2, 0.13), 0, (0.18, 0.25), (0.90, 0.95, 0.82), 3, 0.95)
    tufts(e.partie('touffe'), semis(rng, 5, 0.26), (0.12, 0.22), rng, tint=(0.80, 0.84, 0.72))
    cailloux(e.partie('ardoises'), rng, semis(rng, 4, 0.34), (0.04, 0.09), 'schiste', (0.86, 0.86, 0.88), 0.6, 1)
    cailloux(e.partie('ardoise'), rng, np.zeros((1, 3)), (0.13, 0.14), 'schiste', (0.86, 0.86, 0.88), 1.0)
    mousse_et_champignons(e.partie('champignons'), rng, (0, 0, 0))
    p = e.partie('pommes_de_pin')
    for q in semis(rng, 3, 0.30):
        cone(p, q + UP * 0.022, unit(rng.normal(size=3) * (1, 0.10, 1)), 0.12, (1.0, 0.92, 0.84), rng)


def dune(e):
    rng = e.rng
    plantes(e.partie('armerie'), rng, semis(rng, 3, 0.18), 7, (0.15, 0.24), (1.0, 1.0, 1.0), 2, 0.95)
    plantes(e.partie('oyat'), rng, semis(rng, 3, 0.20), 6, (0.16, 0.25), (0.95, 0.95, 0.9), 2, 0.75)
    cailloux(e.partie('galets'), rng, semis(rng, 5, 0.36), (0.03, 0.08), 'roc', (0.74, 0.72, 0.69), 0, 1)
    cailloux(e.partie('galet'), rng, np.zeros((1, 3)), (0.12, 0.13), 'roc', (0.74, 0.72, 0.69))
    p = e.partie('coquillages')
    for q in semis(rng, 3, 0.26):
        coquillage(p, rng, q)
    bigorneau(p, rng, np.array((0.05, 0, 0.04)), (5, 3))
    etoile(e.partie('etoile_de_mer'), (0, 0.010, 0), 0.085, 25, UP, (0.66, 0.50, 0.42))
    crabe(e.partie('crabe'), np.zeros(3), 0.115, 0, (0.58, 0.46, 0.42))
    bois_flotte(e.partie('bois_flotte'), rng, (-0.45, 0.035, 0.05), (0.43, 0.05, -0.08), 0.036)


CHOIX = {'numero': 144, 'element': "Les petites choses du sol, une à une", 'boite': (0.9, 0.25, 0.9), 'choix': {
    1: {'titre': 'La lande', 'texte': "bruyère, fougère, mousse et champignons, ardoises, pommes de pin", 'fait': lande},
    3: {'titre': 'La dune', 'texte': "armérie, oyat, galets, coquillages, étoile de mer, crabe, bois flotté", 'fait': dune}}}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
