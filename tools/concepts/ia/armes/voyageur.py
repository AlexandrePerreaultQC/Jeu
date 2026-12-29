"""Le personnage du joueur proposé (73 à 75) : ce que ses trois scripts partagent. Le jeu reteinte sa tunique, ses parements, sa peau et ses
cheveux (src/game/cosmetics.gd) : ces matières sont peintes grises dans l'image, et la fiche du modèle (.json, « zones ») dit laquelle
prend quelle couleur (numéros de body_paint.gdshaderinc). Une peau garde ses nuances : neutre() la peint d'abord en couleur, puis retire la
teinte de base."""
import os
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from forge import *  # noqa: F401,F403
import arsenal as W  # noqa: E402,F401
import chaussures as C  # noqa: E402,F401
import coiffes as Q  # noqa: E402,F401
import drapes as D  # noqa: E402,F401
import poils as H  # noqa: E402,F401
import visage as V  # noqa: E402,F401

TUNIQUE, GALON, ETOFFE, CHAPERON, PEAU, CHEVEUX = 1, 2, 3, 4, 5, 6
HALEE = (0.77, 0.56, 0.43)                                                 # cosmetics.gd, SKINS : la peau de base
AVEC = ('cheveux', 'barbe', 'capuchon', 'pelerine', 'sac')                 # pièces portées avec la tête ou le buste : elles se font de l'ombre
A_PART = {}                                                                # pièce -> (celle où elle a été bâtie, début du nom de ses mailles)
GRIS = 138                                                                 # le gris qui donne la teinte telle quelle (255 / 1,85)
POIL = ((52,) * 3, (108,) * 3, (160,) * 3)                                 # pied, milieu, pointe d'une mèche


def facteur(teinte):
    """Ce par quoi body.gdshader multiplie l'image d'une zone teintée."""
    t = np.asarray(teinte, F)
    luma = float(t @ np.array([0.30, 0.59, 0.11], F))
    return F(1.85) * (luma + (t - luma) * F(0.84))


def neutre(recette, teinte):
    k = facteur(teinte)

    def peint(t):
        c, h = recette(t)
        return np.minimum(c / k, 255), h
    return peint


def gris(v=GRIS):
    """Une étoffe teintée : gris clair ou foncé autour de la teinte."""
    return (v, v, v)


_tirer = B.P.finish


def _ensemble(pieces, path, recipes, swatches=None, *a, rest=None, **more):
    for piece, (source, nom) in A_PART.items():
        siens = [ob for ob in pieces.get(source, ()) if ob.name.startswith(nom)]
        pieces[source] = [ob for ob in pieces[source] if ob not in siens]
        pieces[piece] = siens
    rest = {**(rest or {}), **{n: (0, (0, 0, 0)) for n in AVEC if n in pieces}}
    return _tirer(pieces, path, recipes, swatches, *a, rest=rest, **more)


B.P.finish = _ensemble


def finir(h, out, titre, zones, tete=False, a_part=None, **more):
    """Peint et écrit le modèle, puis note ses zones teintées. tete : rien que la tête ; a_part : voir A_PART."""
    A_PART.clear()
    A_PART.update(a_part or {})
    if tete:
        h.wrists = lambda *a, **k: None
        h.pieces = {k: v for k, v in h.pieces.items() if k in ('tete', 'cheveux', 'barbe', 'meches')}
        h.pieces.update({k: [] for k in ('avant_bras_d',)})
    peau = {m: h.recipes[m] for m in h.recipes if m.startswith('derme')}
    h.recipes.update({m: neutre(r, HALEE) for m, r in peau.items()})
    counts = h.finish(out, titre, '', **more)
    card = json.load(open(out + '.json'))
    card['zones'] = {'derme': PEAU, 'poil_': CHEVEUX, 'meche_': CHEVEUX, **zones}
    json.dump(card, open(out + '.json', 'w'), ensure_ascii=False, indent=1)
    return counts
