"""La même maison vue de loin, tirée du modèle complet : les ouvrages faits de mille pièces (moellons, planches, ardoises) y deviennent
une surface qui porte leur image, de la même couleur moyenne ; les poutres, des boîtes ; le menu détail s'en va.

Un ouvrage détaillé range ses pièces sous « matière|pres|numéro » et ce qui le remplace sous « matière|loin|numéro » (a_plat) ; ce qui
bouche la vue partout, sous « matière|tout » ; tout le reste sert aux deux, trié à sa taille. reduire() en tire une forme lointaine,
accorder() lui rend la clarté de l'ouvrage, ombres comprises, et alleger_objet.py l'ajoute au modèle du jeu. Sans ACTIF (les planches à
choisir), rien ne change."""
import itertools
import os

import meshoptimizer as mo
import numpy as np
from PIL import Image

from atelier import IMAGES
from chantier import Bag, unit
from matieres import TILE

PRES, LOIN, TOUT = '|pres', '|loin', '|tout'
_numero = itertools.count()
ACTIF = False                                                                                                      # maisons.py l'allume
CARTES = ('fetus', 'poils', 'herbe', 'fleurs', 'lierre', 'feuillu')                                                # des touffes découpées : deux triangles chacune
GRAVURES = ('frise1', 'frise2', 'frise3', 'signe1', 'signe2', 'signe3')
UNE_BOITE = 260                                                                                                    # une poutre a moins de faces que cela ; une nappe de chaume, bien plus
NAPPES = ('chaume', 'paille')                                                                                      # alleger_objet.py les simplifie avec leurs taches de couleur
# Une forme lointaine : le plus long côté et le deuxième (m) d'une pièce qu'on y garde, la part des touffes, ce qui n'y est plus,
# et l'écart (m) permis aux pièces rondes ou sculptées.
MOYEN = dict(long=0.45, large=0.075, touffes=0.25, sans=(), ecart=0.025)
LOINTAIN = dict(long=1.10, large=0.135, touffes=0.0, sans=GRAVURES, ecart=0.07)

_GAMMA = 2.2                                                                                                       # d'une teinte des sacs à celle du modèle (chantier.save_glb)
_moyennes = {}


def clarte(mat):
    """La couleur moyenne d'une matière. Le rendu du jeu multiplie l'image, telle quelle, par la teinte : aucune conversion."""
    if mat not in _moyennes:
        _moyennes[mat] = np.asarray(Image.open(os.path.join(IMAGES, mat + '_a.png')).convert('RGB'), float).mean((0, 1)) / 255
    return _moyennes[mat]


def eclaircir(bag, fort, sombre, chaud, sauf=()):
    """Pour la lumière du jeu, plus dure que celle des planches : ce qui est plus sombre que « sombre » est relevé, jusqu'à 1 + fort fois
    pour le plus noir, d'une clarté un peu chaude. sauf : les matières qui gardent leur teinte."""
    for mat, parts in bag.mats.items():
        nom = mat.split('|')[0]
        if nom in sauf:
            continue
        for v, f, uv, c, n in parts:
            t = np.clip(c, 0, 1) ** _GAMMA
            k = fort * np.exp(-(t.mean(1) * clarte(nom).mean() / sombre) ** 1.5)
            c[:] = np.clip(t * (1 + k[:, None] * np.asarray(chaud)), 0, 1) ** (1 / _GAMMA)


def marque(bag, suffixe):
    mats = {}
    for mat, parts in bag.mats.items():
        mats.setdefault(mat if '|' in mat else mat + suffixe, []).extend(parts)
    bag.mats = mats
    return bag


def ajoute(b, bag, suffixe):
    """Verse un sac dans b, sous ce suffixe."""
    return b.merge(marque(bag, suffixe) if ACTIF else bag)


def de_pres(bag):
    """Le modèle complet, sans ce qui ne sert que de loin."""
    out = Bag()
    out.mats = {mat: list(parts) for mat, parts in bag.mats.items() if LOIN not in mat}
    for name in ('lights', 'halos', 'pools', 'flames', 'smokes'):
        setattr(out, name, list(getattr(bag, name)))
    return out


def nu(bag):
    """Le même sac, ses matières sans leurs suffixes."""
    mats = {}
    for mat, parts in bag.mats.items():
        mats.setdefault(mat.split('|')[0], []).extend(parts)
    bag.mats = mats
    return bag


def accorder(loin, pres):
    """Rend à chaque surface de loin, une fois ombrée, la couleur moyenne de l'ouvrage qu'elle remplace, ombré lui aussi."""
    for mat, parts in loin.mats.items():
        if LOIN not in mat or mat.count('|') < 2:
            continue
        fin, flat, vrai = mat.split('|')[2], Bag(), Bag()
        flat.mats = {mat: parts}
        vrai.mats = {m: q for m, q in pres.mats.items() if m.endswith(PRES + '|' + fin)}
        v, f, *_ = parts[0]
        plat = len(parts) == 1 and len(np.unique(np.round(parts[0][4], 2), axis=0)) == 1
        vers = parts[0][4][0] if plat else None
        k = couleur(vrai, vers).sum() / max(couleur(flat).sum(), 1e-9)
        for part in parts:
            part[3][:] = np.clip(part[3] * k ** (1 / _GAMMA), 0, 1)


def couleur(bag, vers=None):
    """La couleur moyenne de ce sac (de ses faces tournées vers « vers », s'il est donné)."""
    total, poids = np.zeros(3), 1e-9
    for mat, parts in bag.mats.items():
        for v, f, uv, c, n in parts:
            g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
            a = np.linalg.norm(g, axis=1) / 2 if vers is None else np.maximum(g @ np.asarray(vers, float), 0) / 2
            total += (a[:, None] * (np.clip(c[f], 0, 1) ** _GAMMA).mean(1)).sum(0) * clarte(mat.split('|')[0])
            poids += a.sum()
    return total / poids


def a_plat(b, plein, mat, dessine, vers=None):
    """Range dans b un ouvrage détaillé (plein) et sa surface de loin : dessine(sac, teinte), de cette matière."""
    if not ACTIF:
        return b.merge(plein)
    loin = Bag()
    dessine(loin, np.clip(couleur(plein, vers) / clarte(mat), 0, 1) ** (1 / _GAMMA))
    numero = '|%d' % next(_numero)
    b.merge(marque(plein, PRES + numero))
    return b.merge(marque(loin, LOIN + numero))


# --- La forme lointaine -------------------------------------------------------------------------------------------------

_COTES = [(k, s) for k in range(3) for s in (1, -1)]


def _boite(v, f, uv, c, n, mat):
    """Cette pièce est-elle une boîte aux arêtes rabattues ? Ses côtés (repère, demi-tailles, milieu, faces montrées, teinte de chacune), ou None."""
    p = v[f]
    g = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    a = np.linalg.norm(g, axis=1) / 2
    d = g / np.maximum(2 * a, 1e-12)[:, None]
    x = d[a.argmax()]
    for _ in range(3):                                                                                             # la direction de son plus grand côté
        w = a * (np.abs(d @ x) > 0.9)
        x = unit((w[:, None] * d * np.sign(d @ x)[:, None]).sum(0))
    w = a * (np.abs(d @ x) < 0.3)
    if w.max() < 1e-6:
        return None
    y = d[w.argmax()]
    y = unit(y - x * (y @ x))
    M = np.stack([x, y, np.cross(x, y)])
    q = v @ M.T
    lo, hi = q.min(0), q.max(0)
    size = hi - lo
    if size.min() < 0.008:                                                                                         # une feuille : la simplifier suffit
        return None
    mid, aire, cote, teinte = d @ M.T, 2 * (size[0] * size[1] + size[1] * size[2] + size[2] * size[0]), {}, {}
    centre = q[f].mean(1)
    for k, s in _COTES:
        bord = (mid[:, k] * s > 0.85) & (np.abs(centre[:, k] - (hi if s > 0 else lo)[k]) < 0.22 * max(size[k], 0.05) + 0.01)
        i, j = (k + 1) % 3, (k + 2) % 3
        cote[k, s] = a[bord].sum() / max(size[i] * size[j], 1e-9)
        if a[bord].sum() > 0:
            teinte[k, s] = (a[bord, None] * c[f[bord]].mean(1)).sum(0) / a[bord].sum()
    plein = sum(cote[k, s] * size[(k + 1) % 3] * size[(k + 2) % 3] for k, s in _COTES)
    if plein < 0.42 * aire * min(1.0, sum(t > 0.3 for t in cote.values()) / 5):
        return None
    return M, lo, hi, [ks for ks in _COTES if cote[ks] > 0.3], teinte


def _dessiner(out, mat, boite):
    M, lo, hi, faces, teinte = boite
    size = hi - lo
    fil = int(size.argmax())
    for k, s in faces:
        i, j = [q for q in range(3) if q != k]
        if i != fil and j == fil:
            i, j = j, i                                                                                            # l'image court dans le fil de la pièce
        P = []
        for u, w in ((lo[i], lo[j]), (hi[i], lo[j]), (hi[i], hi[j]), (lo[i], hi[j])):
            q = np.zeros(3)
            q[i], q[j], q[k] = u, w, (hi if s > 0 else lo)[k]
            P.append((q @ M, (u / TILE[mat][0], w / TILE[mat][1])))
        v = np.array([q[0] for q in P])
        normal = M[k] * s
        f = ((0, 1, 2), (0, 2, 3)) if np.dot(np.cross(v[1] - v[0], v[2] - v[0]), normal) > 0 else ((0, 2, 1), (0, 3, 2))
        out.add(mat, v, f, np.array([q[1] for q in P]), teinte[k, s], np.broadcast_to(normal, (4, 3)))


def _fondre(v, f, uv, c, n, ecart):
    """Une pièce ronde ou sculptée, à cet écart près ; ses faces gardent la normale de leurs coins quand elle leur va."""
    _, premier, rang = np.unique(np.round(v, 4), axis=0, return_index=True, return_inverse=True)
    t = premier[rang.ravel()[f]]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])].astype(np.uint32)
    if len(t) < 13:
        return v, f, uv, c, n
    out = np.zeros(t.size, np.uint32)
    k = mo.simplify(out, np.ascontiguousarray(t.ravel()), v.astype(np.float32).copy(), target_index_count=3, target_error=ecart, options=mo.SIMPLIFY_SPARSE | mo.SIMPLIFY_ERROR_ABSOLUTE | mo.SIMPLIFY_PRUNE)
    t = out[:k].astype(int).reshape(-1, 3)
    if len(t) == 0:
        return None
    p = v[t]
    face = np.repeat(unit(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])), 3, 0)
    t = t.ravel()
    va = (n[t] * face).sum(1, keepdims=True) > 0.35
    return v[t], np.arange(len(t)).reshape(-1, 3), uv[t], c[t], np.where(va, n[t], face)


def reduire(bag, long, large, touffes, sans, ecart):
    """Une forme lointaine de ce sac : les pièces menues ôtées, les poutres en boîtes ; touffes : la part gardée."""
    out, rng = Bag(), np.random.default_rng(11)
    for cle, parts in bag.mats.items():
        mat, _, sorte = cle.partition('|')
        if sorte.startswith(PRES[1:]) or mat in sans:
            continue
        if sorte:
            out.mats[cle] = list(parts)
            continue
        for v, f, uv, c, n in parts:
            if mat in CARTES:
                m = len(f) // 2
                pris = np.repeat(rng.random(m) < touffes, 2)
                if pris.any():
                    out.mats.setdefault(mat, []).append((v, f[:2 * m][pris], uv, c, n))
                continue
            q = v[np.unique(f)]
            e = np.sort(np.sqrt(np.maximum(np.linalg.eigvalsh(np.cov((q - q.mean(0)).T)), 0)))[::-1] if len(q) > 3 else np.zeros(3)
            boite = _boite(v, f, uv, c, n, mat) if len(f) < UNE_BOITE else None
            size = np.sort(boite[2] - boite[1])[::-1] if boite else e * 3.4                                        # 3,4 écarts types : à peu près d'un bord à l'autre
            if size[0] < long or size[1] < large:
                continue
            if boite:
                _dessiner(out, mat, boite)
            else:
                rond = (v, f, uv, c, n) if mat in NAPPES else _fondre(v, f, uv, c, n, ecart)
                if rond:
                    out.mats.setdefault(mat, []).append(rond)
    return out
