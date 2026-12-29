"""126. Les cultures : blé, seigle, orge, chanvre ; des touffes de 1.5 m de côté, assez hautes et serrées pour cacher un homme debout.
python e126_cultures.py <dossier> [choix] [brouillon]"""
import sys

from arbres import *  # noqa: F401,F403
from arbres import np, math  # noqa: F401

Ch.SOFT.update(moisson=0.72, fleurs=0.6, herbe=0.4)
Ch.SPARSE.update(moisson=0.20)
PAS, ECART = 1.5, 6.4                                                                                        # côté d'une touffe ; entre deux champs du modèle
SORTES = ('ble', 'seigle', 'orge', 'chanvre')


def touffe(rng, case, haut, tint, rangs=(5, 5), penche=0.05, vent=None, spread=0.09, en_plus=()):
    """Une touffe du jeu. en_plus : (image, case, combien, hauteurs, teinte) : ce qui pousse au milieu de la culture."""
    b = Bag()
    m, n = rangs
    P = np.array([((i + 0.5) / m - 0.5, 0, (j + 0.5) / n - 0.5) for i in range(m) for j in range(n)]) * PAS
    P = P + rng.uniform(-0.09, 0.09, P.shape) * (1, 0, 1)
    plantes(b, rng, P, case, haut, tint, 1, 0.5, spread, penche, vent, mat='moisson', sombre=(0.62, 1.04))
    Q = P[rng.permutation(len(P))[:len(P) // 2]] + rng.uniform(-0.12, 0.12, (len(P) // 2, 3)) * (1, 0, 1)
    plantes(b, rng, Q, case, (haut[0] * 0.90, haut[1] * 0.97), np.asarray(tint, float) * 0.97, 1, 0.5, spread, 0.20, vent, mat='moisson', sombre=(0.62, 1.04))         # des tiges versées : vu de haut, le champ reste plein d'épis
    for mat, k, combien, h, t in en_plus:
        R = rng.uniform(-0.5, 0.5, (combien, 3)) * (PAS, 0, PAS)
        plantes(b, rng, R, k, h, t, 2, 0.5 if mat == 'moisson' else 0.75, 0.10, 0.10, vent, mat=mat)
    return b


def champ(e, nom, k, sol, faire, bord=()):
    """Trois touffes sur trois, tournées par quarts de tour comme dans le jeu, sur leur terre."""
    b, rng = e.partie(nom), e.rng
    x0 = (k - 1.5) * ECART
    t = faire()
    for i in range(3):
        for j in range(3):
            b.merge(t, (x0 + (i - 1) * PAS + rng.uniform(-0.12, 0.12), 0, (j - 1) * PAS), 90 * int(rng.integers(4)), scale=rng.uniform(0.95, 1.06))
    a = np.linspace(0, 2 * np.pi, 41)
    q = np.stack([np.cos(a), np.sin(a)], 1)
    R = 2.42 / np.maximum(np.abs(q).max(1), 1e-6)
    R = np.minimum(R, 3.0) * (1 + 0.05 * wave(np.stack([q[:, 0] * 3, q[:, 1] * 3, 0 * a], 1), 1.6, k))
    P = np.stack([np.stack([x0 + q[:, 0] * R * s, 0 * a + y, q[:, 1] * R * s], 1) for s, y in ((1.0, -0.02), (0.90, 0.035), (0.5, 0.045), (0.0, 0.045))])
    grid(b, 'terre', P, P[..., (0, 2)] / TILE['terre'][0], np.broadcast_to(sol, P.shape), np.broadcast_to(UP, P.shape), True)
    for mat, c, n, h, tint in bord:                                                                                 # au bord : ce que la faux a laissé
        s = np.sort(rng.uniform(-2.2, 2.2, n))
        Q = np.stack([x0 + s, 0 * s, 2.28 + rng.uniform(-0.08, 0.16, n)], 1)
        plantes(b, rng, Q, c, h, tint, 2, 0.5 if mat == 'moisson' else 0.75, 0.10, 0.12, mat=mat)
    return b


def des_brumes(e):
    """De vieux grains sombres, hauts et mal alignés, mêlés de chardons et de bleuets."""
    rng, sol = e.rng, (0.55, 0.52, 0.50)
    herbes_ = (('moisson', 7, 2, (0.9, 1.3), (0.95, 0.95, 1.0)), ('fleurs', 3, 1, (0.9, 1.2), (0.95, 1.0, 0.95)))
    bord = (('fleurs', 3, 5, (0.6, 0.95), (0.95, 1.0, 0.95)), ('moisson', 7, 6, (0.7, 1.0), (1.0, 1.0, 1.0)), ('moisson', 5, 5, (0.8, 1.1), (0.85, 0.88, 0.86)))
    champ(e, 'ble', 0, sol, lambda: touffe(rng, 0, (1.95, 2.20), (0.72, 0.66, 0.68), penche=0.09, en_plus=herbes_), bord)
    champ(e, 'seigle', 1, sol, lambda: touffe(rng, 1, (2.05, 2.35), (0.72, 0.78, 0.92), penche=0.10, en_plus=herbes_), bord)
    champ(e, 'orge', 2, sol, lambda: touffe(rng, 2, (1.95, 2.20), (0.62, 0.55, 0.62), penche=0.10, en_plus=herbes_), bord)
    champ(e, 'chanvre', 3, sol, lambda: touffe(rng, 3, (2.15, 2.50), (0.80, 0.78, 0.84), penche=0.05, en_plus=herbes_[:1]), bord)


def des_bourgs(e):
    """Des champs bien tenus : épis lourds et dorés, serrés, coquelicots et marguerites."""
    rng, sol = e.rng, (0.80, 0.70, 0.58)
    rouges = (('fleurs', 5, 2, (0.9, 1.15), (1.0, 1.0, 1.0)),)
    bord = (('fleurs', 5, 9, (0.55, 0.85), (1.0, 1.0, 1.0)), ('fleurs', 4, 8, (0.45, 0.70), (1.0, 1.0, 1.0)))
    champ(e, 'ble', 0, sol, lambda: touffe(rng, 0, (1.88, 2.02), (0.90, 0.83, 0.78), (6, 5), 0.03, spread=0.06, en_plus=rouges), bord)
    champ(e, 'seigle', 1, sol, lambda: touffe(rng, 1, (2.05, 2.20), (0.90, 0.84, 0.80), (6, 5), 0.03, spread=0.06), bord)
    champ(e, 'orge', 2, sol, lambda: touffe(rng, 2, (1.88, 2.02), (0.80, 0.84, 0.72), (6, 5), 0.03, spread=0.06, en_plus=rouges), bord)
    champ(e, 'chanvre', 3, sol, lambda: touffe(rng, 3, (2.15, 2.35), (0.92, 0.90, 0.84), (5, 5), 0.02, spread=0.06), bord)


def du_rivage(e):
    """Des champs de bord de mer : paille pâle, tout couché par le vent du large, lin bleu et oyats au bord."""
    rng, sol, vent = e.rng, (1.0, 0.96, 0.88), (0.24, 0, 0.05)
    lin = (('moisson', 7, 3, (0.9, 1.25), (1.0, 1.05, 1.05)),)
    bord = (('fleurs', 6, 8, (0.55, 0.90), (1.0, 1.0, 1.0)), ('fleurs', 7, 6, (0.30, 0.45), (1.0, 1.0, 1.0)))
    champ(e, 'ble', 0, sol, lambda: touffe(rng, 0, (1.98, 2.18), (0.88, 0.88, 0.98), vent=vent, spread=0.07, en_plus=lin), bord)
    champ(e, 'seigle', 1, sol, lambda: touffe(rng, 1, (2.12, 2.32), (0.84, 0.86, 0.98), vent=vent, spread=0.07), bord)
    champ(e, 'orge', 2, sol, lambda: touffe(rng, 2, (1.98, 2.18), (0.82, 0.88, 0.92), vent=vent, spread=0.07, en_plus=lin), bord)
    champ(e, 'chanvre', 3, sol, lambda: touffe(rng, 3, (2.20, 2.45), (0.98, 0.92, 0.98), vent=vent, spread=0.07), bord)


CHOIX = {'numero': 126, 'element': "Les cultures : blé, seigle, orge, chanvre", 'boite': (24.0, 2.5, 5.0), 'choix': {
    1: {'titre': 'Les vieux grains', 'texte': "blé roux, seigle gris, orge noire ; chardons et bleuets s'y mêlent", 'fait': des_brumes},
    2: {'titre': 'Les champs du bourg', 'texte': "épis dorés, serrés et droits ; coquelicots et marguerites au bord", 'fait': des_bourgs},
    3: {'titre': 'Les champs du rivage', 'texte': "paille pâle couchée par le vent du large ; lin bleu et oyats", 'fait': du_rivage}}}


def vue(nom, gens, **k):
    x = (SORTES.index(nom) - 1.5) * ECART
    return {'scene': 2, 'cap': 20, 'plongee': 9, 'look': [0.0, 1.16, 1.9], 'half': 1.66, 'lentille': 28, 'sans': [q for q in SORTES if q != nom], 'ouvre': {nom: [-x, 0, 0, 0, 0, 0]}, 'gens': gens, 'large': 1.0, **k}


VUES = {'groupe_haut': 420, 'jeu': {'decor': 'cultures', 'cap': 20, 'plongee': 9}, 'groupe': [('r0_0', 0.5), ('r0_3', 0.5)], 'rangs': [
    (640, [vue('ble', [['farmer', 1.15, 2.75, 14, 2, '']]), vue('seigle', [['bandit', 0.35, 1.55, 14, 5, '']]), vue('orge', []), vue('chanvre', [])])]}
CHOIX['choix'][3]['vues'] = {'rangs': [(h, [{**p, 'scene': 2} for p in r]) for h, r in VUES['rangs']]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
