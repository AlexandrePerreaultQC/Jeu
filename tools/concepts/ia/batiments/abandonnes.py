"""Le chalet abandonné et la scierie du jeu (planches 111 et 112), d'après leur plan : le dehors des planches, le dedans des autres maisons.
La neige, les vitres et ce qui encombrait la cour restent aux planches : au jeu, on tire par les fenêtres, et rien de haut ne se dresse
là où les règles laissent passer. Leurs cheminées, le porche, l'étrave et le moulin ont leur boîte dans src/world/home_families.gd (PARTS)."""
import inspect
import os
import sys

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../isoles'))

import e111_chalet                                                     # noqa: E402
import e112_scierie                                                    # noqa: E402
from lieux import accorder                                             # noqa: E402
from plan_de_maison import *                                           # noqa: E402,F401,F403

SANS = ('neige', 'vitres')
LOIN, CONTRE, BAS, TETE = 1.15, 0.36, 0.20, 2.0                        # au-delà de LOIN des murs, rien ; à portée de corps (de BAS à TETE), rien qui dépasse CONTRE
# Ce qu'on ôte encore : (x0, z0, x1, z1), le milieu de la pièce dedans.
ZONES = {('cabin', 3): ((0.6, -5.0, 3.8, -3.0),)}
# Au-dessus de cette hauteur, rien : l'arbrisseau du toit d'herbe. Et la part de ses touffes qui reste : au jeu, on marche dessus.
PLAFONDS = {('cabin', 1): 5.35}
TOUFFES = {('cabin', 1): 0.5}
# Pas de planches clouées aux fenêtres, ni de dedans d'illustration, ni d'outils debout dans la cour.
MUETTES = ('planches_clouees', 'dedans', 'planches_appuyees', 'souche_et_haches', 'billot', 'hache')


def _ecarts(v, mai):
    """De combien chaque sommet sort des murs."""
    return np.maximum(np.abs(v[:, 0]) - mai.W / 2, np.abs(v[:, 2]) - mai.D / 2)


def _garde(v, mai, zones, boites):
    c = (v.min(0) + v.max(0)) / 2
    if any(x0 < c[0] < x1 and z0 < c[2] < z1 for x0, z0, x1, z1 in zones):
        return False
    if any((c > q[:3]).all() and (c < q[3:]).all() for q in boites):
        return True
    d = _ecarts(v, mai)
    if _ecarts(c[None], mai)[0] > LOIN:
        return False
    corps = (v[:, 1] > BAS) & (v[:, 1] < TETE)
    return not (corps.any() and d[corps].max() > CONTRE and _ecarts(c[None], mai)[0] > 0.12)


def _degage(v, mai):
    """Les ouvertures sont libres : ce qui y entre (un appui, une fleur, un volet) est repoussé sur leur bord."""
    p = mai.p
    trous = [(q['side'], q['line'], q['at'], q['w'], q['lo'], q['hi']) for f in p['faces'] for q in f['windows']]
    trous.append((0, p['door_z'], p['door_x'], p['door_w'], mai.sol, p['door_h']))
    for side, line, at, w, lo, hi in trous:
        a, n = (0, 2) if side < 2 else (2, 0)
        # Une pièce entière qui mord un peu sur un bord, sans sommet dedans : un montant, un appui, une enseigne.
        b0, b1 = v.min(0), v.max(0)
        if abs((b0[n] + b1[n]) / 2 - line) < 0.75:
            for axe, d0, d1 in ((a, at - w / 2 + 0.09, at + w / 2 - 0.09), (1, lo + 0.09, hi - 0.09)):
                autre = (1, lo, hi) if axe == a else (a, at - w / 2, at + w / 2)
                if b1[autre[0]] <= autre[1] or b0[autre[0]] >= autre[2]:
                    break
                if b0[axe] < d0 < b1[axe] < d0 + 0.35:
                    v[:, axe] = np.minimum(v[:, axe], d0)
                elif b1[axe] > d1 - 0.10 and d1 > b0[axe] > d1 - 0.35:
                    v[:, axe] += d1 - b0[axe] if axe == 1 else np.maximum(d1 - v[:, axe], 0)
        r = [v[:, a] - (at - w / 2 + 0.09), at + w / 2 - 0.09 - v[:, a], v[:, 1] - (lo + 0.09), hi - 0.09 - v[:, 1]]
        dedans = (np.abs(v[:, n] - line) < 0.75) & (np.min(r, 0) > 0)
        if not dedans.any():
            continue
        bord = np.argmin(r, 0)
        for k, (axe, sens) in enumerate(((a, -1), (a, 1), (1, -1), (1, 1))):
            m = dedans & (bord == k)
            v[m, axe] += sens * r[k][m]


def _rives(b, mai, rng):
    """Une barque retournée s'affine : deux planches à chaque bout ferment le toit où l'on marche."""
    for q in mai.p['roof']:
        c = np.array(q['corners'], float)                              # faîte, faîte, égout, égout
        for x in (c[:, 0].min() + 0.26, c[:, 0].max() - 0.26):
            haut, bas = np.array((x, c[0, 1] - 0.05, c[0, 2])), np.array((x, c[2, 1] - 0.05, c[2, 2]))
            for d in (-0.13, 0.13):
                poutre(b, 'bois', haut + (d, 0, 0), bas + (d, 0, 0), 0.26, 0.06, tint=tints(rng, np.array((0.62, 0.60, 0.58)), 0.06), rng=rng)


def d_apres(planche, sorte, k, minces=()):
    """Le dessin de la planche, posé sur le plan. minces : zones de poteaux minces, qui restent et n'arrêtent rien."""
    def fait(e, mai):
        porte_ = mai.gonds(next(m for m in mai.murs if m.porte is not None), sorte == 'sawmill')
        avant = {}

        def change(nom, neuf):
            if hasattr(planche, nom):
                avant[nom] = getattr(planche, nom)
                setattr(planche, nom, neuf(avant[nom]))

        def ouvre(f):
            def g(*a, **kw):
                q = inspect.signature(f).bind(*a, **kw)
                q.arguments['ouverte'] = porte_[1]
                if not q.arguments.get('deux'):
                    q.arguments['droite'] = porte_[0]
                return f(*q.args, **q.kwargs)
            return g

        def perce(f):
            def g(*a, **kw):
                q = inspect.signature(f).bind(*a, **kw)
                for nom in ('plomb', 'meneaux', 'verre', 'plomb_pas'):
                    q.arguments.pop(nom, None)
                q.arguments['vb'] = Bag()
                return f(*q.args, **q.kwargs)
            return g
        for nom in MUETTES:
            change(nom, lambda f: lambda b, *a, **kw: b)
        for nom in ('porte_de_guingois', 'porte'):
            change(nom, ouvre)
        change('fenetre', perce)
        change('PORTE', lambda _: mai.p['door_x'])
        change('FENETRE', lambda _: next(q['at'] for f in mai.p['faces'] if f['side'] == 0 for q in f['windows']))
        change('baies', lambda _: lambda c: [((c.avant, c.arriere, c.droite, c.gauche)[f['side']], (c.avant, c.arriere, c.droite, c.gauche)[f['side']].s(*((q['at'], 0) if f['side'] < 2 else (0, q['at']))))
                                             for f in mai.p['faces'] for q in f['windows']])
        brut = Objet(e.name, 10 * planche.CHOIX['numero'] + k)
        try:
            planche.CHOIX['choix'][k]['fait'](brut)
        finally:
            for nom, f in avant.items():
                setattr(planche, nom, f)
        boites = [np.array(q[1]) + (-0.25, -0.1, -0.25, 0.25, 0.5, 0.25) for q in mai.p['parts']] + [np.array((x0, -1, z0, x1, 9, z1)) for x0, z0, x1, z1 in minces]
        b, ote, tri = e.partie('maison'), 0, np.random.default_rng(k)
        for nom, sac in brut.objects.items():
            if nom in SANS:
                continue
            for mat, parts in sac.mats.items():
                n = len(parts)
                parts[:] = [q for q in parts if _garde(q[0], mai, ZONES.get((sorte, k), ()), boites) and q[0][:, 1].mean() < PLAFONDS.get((sorte, k), 99.0)
                            and (mat not in ('herbe', 'fleurs', 'feuillu') or q[0][:, 1].min() < mai.H or tri.random() < TOUFFES.get((sorte, k), 1.0))]
                for q in parts:
                    _degage(q[0], mai)
                ote += n - len(parts)
            accorder(sac)
            b.merge(sac)
        if (sorte, k) == ('cabin', 3):
            _rives(b, mai, tri)
        print('   %s : %d pièces ôtées' % (e.name, ote))
        dedans_de_maison(b, mai, k, e.rng)
    return fait


CHALET = {1: d_apres(e111_chalet, 'cabin', 1), 2: d_apres(e111_chalet, 'cabin', 2, ((-0.8, 3.3, 1.9, 4.0),)), 3: d_apres(e111_chalet, 'cabin', 3)}
SCIERIE = {1: d_apres(e112_scierie, 'sawmill', 1), 2: d_apres(e112_scierie, 'sawmill', 2), 3: d_apres(e112_scierie, 'sawmill', 3, ((-2.1, 4.3, 2.1, 5.0),))}
