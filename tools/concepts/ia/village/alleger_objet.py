"""Prépare les objets choisis (charrettes, tonneaux, étals, foin…) pour le jeu : leurs faces cachées ôtées, leurs formes
lointaines et leurs matières rangées en couches, avec les outils des villages côtiers (../lieux/alleger_lieu.py).

  python alleger_objet.py <dossier des modèles> <dossier des images> <sortie> [nom nom …]      (sans nom : tous ceux d'OBJETS)

<dossier des modèles> contient NN/NN-k.glb ou NNp/NN-k.glb (atelier.py) ; les images sont celles de matieres_village.py. Écrit <sortie>/<nom>.json et .bin, que
tools/blender/graver_lieu.gd --objets=<sortie> range dans assets/decor/objets. Pour ajouter un objet au jeu : une ligne
dans OBJETS ici, une dans src/view/prop_looks.gd ; une matière nouvelle s'ajoute À LA FIN de FAMILLE, les objets déjà
gravés gardent leurs numéros de couche. Outils : pip install meshoptimizer embreex.
"""
import json
import multiprocessing
import os
import sys
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '../lieux'), os.path.join(HERE, '../nature')]

import numpy as np                                                     # noqa: E402
from PIL import Image                                                  # noqa: E402

import alleger_lieu as L                                               # noqa: E402
import meshoptimizer as mo                                             # noqa: E402
import matieres_village                                                # noqa: E402,F401 (ajoute ses matières à celles des lieux)
import matieres_nature                                                 # noqa: E402,F401 (feuilles et lierres)
from matieres import PAINTS, TILE                                      # noqa: E402

# Nom dans le jeu -> (modèle choisi, partie du modèle ou None, sa place dans le modèle). Le chiffre final dit la famille :
# 1 fer des brumes, 2 guilde des hauts bourgs, 3 os, corne et mer (src/world/island_styles.gd dit laquelle va où).
SCIERIE = {'rondins': (-1.90, 0, -0.75), 'planches': (1.05, 0, -0.95), 'chevalet': (0.95, 0, 1.75)}       # e89_scierie.py : PLACES
CLOTURES = {'travee': (-2.5, 0, -0.9), 'poteau': (-2.5, 0, -0.9), 'portillon': (-0.02, 0, -0.9), 'auge': (-1.45, 0, 0.55), 'attache': (2.72, 0, 0.35)}      # e91 : PLACES
FEUX = {'reverbere': (-1.62, 0, 0), 'brasero': (-0.52, 0, 0.16), 'torche': (0.62, 1.42, -0.34), 'lanterne': (1.36, 1.98, -0.34)}                          # e92 : PLACES
MEUBLES = {'lit': (93, 'lit', (0, 0, 0)), 'table': (94, 'table', (0, 0, 0)), 'banc': (94, 'banc_1', (0, 0, -0.775)), 'etagere': (95, 'etagere', (0, 0, 0)), 'atre': (96, 'atre', (0, 0, 0)),
           'tonneau': (142, 'tonneau', (0, 0, 0)), 'caisse': (142, 'caisse', (0, 0, 0))}
OBJETS = {**{'%s_%d' % (nom, k): ('%d-%d' % (n, k), None, (0, 0, 0)) for n, nom in ((82, 'charrette'), (83, 'tonneaux'), (84, 'caisses'), (85, 'etal')) for k in (1, 2, 3)},
          **{'%s_%d' % (nom, k): ('%d-%d' % (n, k), None, (0, 0, 0)) for n, nom in ((86, 'foin'), (87, 'bois'), (88, 'ratelier')) for k in (1, 3)},
          'ratelier_2': ('88-2', None, (0, 0, 0)),
          **{'%s_%d' % (nom, k): ('89-%d' % k, nom, SCIERIE[nom]) for nom in SCIERIE for k in (1, 3)},
          # Le puits et sa cloche (axe en 0), les clôtures (la travée va de x = 0 à 2,4), les feux : e90, e91, e92.
          **{'%s_%d' % (nom, k): ('90-%d' % k, nom, (0, y, 0)) for nom, y in (('puits', 0), ('cloche', 3.90)) for k in (1, 2, 3)},
          **{'%s_%d' % (nom, k): ('91-%d' % k, nom, at) for nom, at in CLOTURES.items() for k in (1, 2, 3)},
          **{'%s_%d' % (nom, k): ('92-%d' % k, nom, at) for nom, at in FEUX.items() for k in (1, 2, 3)},
          # Les meubles, adossés en z = 0, la pièce devant (+z) : e93 à e96, et e142.
          **{'%s_%d' % (nom, k): ('%d-%d' % (n, k), partie, at) for nom, (n, partie, at) in MEUBLES.items() for k in (1, 2, 3)}}
# Les maisons entières, dehors et dedans (../batiments/maisons.py) : forme de home_catalog.gd -> ses styles.
MAISONS = {**{f: (1, 3) for f in ('hut', 'hut_long', 'hut_ell')}, **{f: (1, 2, 3) for f in ('house', 'house_long', 'house_ell', 'house_two', 'house_ell_two', 'manor', 'manor_ell', 'estate', 'stable', 'cabin', 'sawmill')},
           'farm_house': (2, 3), 'farm_barn': (2, 3), 'tavern': (1, 2, 3)}
OBJETS.update({'maison_%s_%d' % (forme, k): ('maisons-%s_%d' % (forme, k), None, (0, 0, 0)) for forme in MAISONS for k in MAISONS[forme]})
# Les ouvrages des villes (../batiments/ouvrages.py) : villes moyennes 1, hautes villes 2.
OUVRAGES = ('eglise', 'beffroi', 'rempart', 'rempart_tour', 'escalier', 'tour', 'pilier', 'arche', 'battant', 'courtine')
OBJETS.update({'%s_%d' % (nom, k): ('maisons-%s_%d' % (nom, k), None, (0, 0, 0)) for nom in OUVRAGES for k in (1, 2)})
# Le château et son trône (../batiments/forteresse.py).
CHATEAU = ('chateau_mur', 'chateau_tour', 'chateau_porte', 'chateau_battant_g', 'chateau_battant_d', 'salle_mur', 'salle_porte', 'salle_tour', 'salle_sol',
           'salle_battant_g', 'salle_battant_d', 'donjon', 'corbeau_1', 'trone')
OBJETS.update({nom: ('maisons-' + nom, None, (0, 0, 0)) for nom in CHATEAU})
# Les lieux à ciel ouvert (../isoles/lieux.py) : sorte de home_catalog.gd.
LIEUX = ('ruin_tower', 'ruin_chapel', 'wreck', 'outpost', 'bandit_camp', 'hunter_camp')
OBJETS.update({'maison_%s_%d' % (nom, k): ('lieux-%s_%d' % (nom, k), None, (0, 0, 0)) for nom in LIEUX for k in (1, 2, 3)})
OBJETS.update({'%s_%d' % (nom, k): ('lieux-%s_%d' % (nom, k), None, (0, 0, 0)) for nom in ('gravats', 'mat') for k in (1, 2, 3)})
# Les ponts (../isoles/ponts_du_jeu.py) : longueur, famille ; src/world/bridge_catalog.gd dit laquelle va où.
OBJETS.update({'pont%d_%d' % q: ('ponts-pont%d_%d' % q, None, (0, 0, 0)) for q in ((18, 1), (13, 2), (18, 2), (24, 2), (18, 3))})
# Les repaires des boss et les grottes (../isoles/repaires_du_jeu.py) ; src/world/lair_themes.gd dit où.
REPAIRES = ('menhir_1', 'menhir_serpent_1', 'menhir_rompu_1', 'arbre_mort_1', 'dalle_1', 'vasque_1', 'porte_anciens_1', 'porte_serpents_1',
            'mur_rompu_2', 'stele_2', 'stele_haute_2', 'gisant_2', 'relique_2', 'os_2', 'arbre_mort_2', 'parvis_2', 'vasque_2', 'gardien_2', 'rotonde_2',
            'os_3', 'arbre_mort_3', 'poing_3', 'roche_3', 'vasque_3', 'crane_3', 'cage_3',
            'tremie_1', 'fourneau_1', 'cadre_1', 'portail_1', 'sphere_2', 'souche_2', 'doubleau_2', 'facade_2', 'cristal_3', 'cotes_3', 'gueule_3')
OBJETS.update({nom: ('repaires-' + nom, None, (0, 0, 0)) for nom in REPAIRES})
# Le comptoir, l'estrade, l'écurie et la meule des champs (../meubles/pieces.py).
PIECES = ('comptoir', 'estrade', 'cloison', 'litiere', 'bottes', 'tas_de_foin', 'meule')
DEDANS = (*MEUBLES, *PIECES[:-1])
OBJETS.update({'%s_%d' % (nom, k): ('pieces-%s_%d' % (nom, k), None, (0, 0, 0)) for nom in PIECES for k in (1, 2, 3)})
# Les meubles ne se voient que de près, à travers une porte ou une fenêtre : leurs formes lointaines viennent plus tôt et pèsent bien moins.
FAR_DEDANS = ((9.0, 0.014), (17.0, 0.040), (26.0, 0.110))
FAR_MAISONS = ((12.0, 0.020),)
A_PART = ((26.0, '_moyen', 0.030), (75.0, '_loin', 0.090))             # puis ses formes dessinées à part (../batiments/de_loin.py) : d'où, le modèle, l'écart permis
NEAR_MAISONS = 0.006
# Jusqu'où descend ce qu'on voit de chaque sorte de modèle (ailleurs, le sol) : les fondations, car le terrain penche ; les piles, dans l'eau.
SOLS = {'maisons': -0.50, 'ponts': -2.30}
# Les matières, dans l'ordre des couches de l'image (64 au plus, site_common.gdshaderinc).
FAMILLE = ('acier', 'basane', 'bois', 'bout', 'brocart', 'chaume', 'chene', 'corde', 'croute', 'ecorce', 'fer', 'fetus', 'filet', 'forge', 'fourrure',
           'frise1', 'frise2', 'frise3', 'glacis', 'grains', 'herbe', 'laine', 'laiton', 'lisse', 'lueur', 'os', 'osier', 'paille', 'poils', 'poisson',
           'roc', 'signe1', 'signe2', 'signe3', 'toile', 'verre',
           'crepi', 'taille', 'tuile', 'terre', 'dorure', 'blanc', 'goudron', 'ardoise', 'fleurs', 'vitre', 'lierre', 'feuillu', 'ocre', 'rouge', 'cuir', 'vitrail', 'gazon',
           'moellon', 'appareil', 'bardage', 'ardoises', 'tuiles', 'signe4')
THIN = ('toile', 'laine', 'brocart', 'basane', 'poisson', 'herbe', 'fetus', 'poils', 'cuir', 'fleurs', 'lierre', 'feuillu')      # vues des deux côtés, ou découpées
NET = ('filet', 'signe1', 'signe2', 'signe3', 'signe4')                          # et à travers : filets, emblèmes peints
AIRY = NET + ('herbe', 'fetus', 'poils', 'fleurs', 'lierre', 'feuillu')                               # n'arrêtent pas le regard : le foin sous son filet, la planche sous son emblème se voient
# Jamais simplifiés ni fondus : la part gardée à chaque forme lointaine. Une touffe et un emblème s'effacent de loin.
KEPT = {**{m: (1.0, 0.7, 0.4, 0.2) for m in ('fleurs', 'lierre', 'feuillu')},
        'herbe': (1.0, 0.5, 0.0, 0.0), 'fetus': (1.0, 0.5, 0.0, 0.0), 'poils': (1.0, 0.4, 0.0, 0.0), 'signe1': (1.0, 0.0, 0.0, 0.0), 'signe2': (1.0, 0.0, 0.0, 0.0), 'signe3': (1.0, 0.0, 0.0, 0.0), 'signe4': (1.0, 0.0, 0.0, 0.0)}
KEPT_MAISONS = {'corde': (1.0,), **{m: (0.8,) for m in ('fleurs', 'lierre', 'feuillu')}, **{m: (0.6,) for m in ('herbe', 'fetus', 'poils')}, **{m: (1.0,) for m in ('signe1', 'signe2', 'signe3', 'signe4')}}
LOOSE = ('corde', 'filet', 'poisson', 'fer', 'verre', 'acier', 'lueur', 'forge', 'laiton', 'grains', 'croute')     # minces de partout : de loin, ils peuvent s'effacer
NEAR = 0.0045                                                          # écart permis de tout près (m)
# La lumière du jeu est plus dure et plus froide que celle des planches : un chêne noirci y devient un trou noir. Ce qui
# renvoie moins de LIFT[famille][1] de la lumière est relevé, jusqu'à 1 + LIFT[famille][0] fois pour le plus sombre, d'une
# clarté un peu chaude (WARM) ; le reste garde sa couleur, et la terre battue aussi. La première famille, la plus noire, l'est davantage.
LIFT = {1: (2.6, 0.08), 2: (0.9, 0.08), 3: (1.2, 0.08)}
WARM = (1.10, 1.0, 0.88)
# Dans une maison, l'ombre du jeu est bleue : l'ardoise bleutée de ces familles y virerait au bleu vif. La part du bleu
# de leurs meubles qui s'en va.
SANS_BLEU = {1: 0.75}
L.THIN, L.NET = THIN, NET
L.CORES = 1                                                            # un objet par cœur
FAR = L.SITES['cote'].far
MUR_DU_DEDANS = 0.05                                                   # dans une pièce, une face d'au moins tant de m² se voit d'aussi loin que la maison : sans elle, on verrait au travers


class Plat:
    """Le sol d'un objet : plat, à cette hauteur (0, ou plus bas pour ce qui s'accroche)."""

    def __init__(self, y=0.0):
        self.y = y

    def __call__(self, x, z):
        return np.full(np.shape(x), self.y)

    def mesh(self):
        y = self.y - 0.3
        return np.array([[[-60, y, -60], [-60, y, 60], [60, y, -60]], [[60, y, -60], [-60, y, 60], [60, y, 60]]], np.float32)


def feux(path, at, place):
    """Les feux du modèle qui sont à cette partie (dans sa boîte, à une main près), vus de son origine : flammes, halos, lueurs au sol."""
    plan, low, high = json.load(open(path[:-4] + '.json')), at.min(0) - 0.12, at.max(0) + 0.12
    out = {}
    for sorte in ('flames', 'halos', 'pools'):
        out[sorte] = [[round(float(q - p), 4) for q, p in zip(f[:3], place)] + f[3:] for f in plan.get(sorte, []) if (low <= f[:3]).all() and (f[:3] <= high).all()]
    return {k: v for k, v in out.items() if v}


def reglages(formes, pres, kept=KEPT):
    """Ce que les outils des lieux lisent dans leur famille en cours (SITES de alleger_lieu.py)."""
    return SimpleNamespace(**{**vars(L.SITES['cote']), 'paints': FAMILLE, 'cell': np.inf, 'near': ((np.inf, pres),), 'far': formes, 'kept': kept, 'loose': LOOSE, 'lowest': -np.inf, 'core': None})


def grandes(v):
    """Les faces d'au moins MUR_DU_DEDANS m² : un pan de mur presque caché par ses poutres se voit encore entre elles."""
    return np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1) / 2 > MUR_DU_DEDANS


def dedans(path, v):
    """Les faces du dedans d'une maison (« salles » de son .json : [x0, z0, x1, z1] et le haut) assez grandes pour boucher la vue."""
    mid, out = v.mean(1), np.zeros(len(v), bool)
    for x0, z0, x1, z1 in json.load(open(path[:-4] + '.json')).get('salles', []):
        out |= (mid[:, 0] > x0 - 0.03) & (mid[:, 0] < x1 + 0.03) & (mid[:, 2] > z0 - 0.03) & (mid[:, 2] < z1 + 0.03)
    return out & grandes(v)


def recentre(uv, layer, patch):
    """Le point d'image de chaque plaque, ramené près de zéro de tuiles entières : il s'arrondit mieux."""
    corner = np.full((patch.max() + 1, 2), 1e9, np.float64)
    np.minimum.at(corner, patch, uv.astype(np.float64))
    tile = np.array([TILE[m] for m in FAMILLE])[layer]
    return (uv - np.floor(corner[patch] / tile) * tile).astype(np.float32)


def sorte_de(layer):
    """Sous quel matériau du jeu une couche se dessine : 0 plein, 1 mince, 2 filet (alleger_lieu.SORTS)."""
    return np.array([2 if m in NET else 1 if m in THIN else 0 for m in FAMILLE])[layer]


def a_part(path, ecart, d_ou, sol):
    """Une forme lointaine dessinée à part : ses sommets, et ses faces qu'on voit d'où elle sert, simplifiées."""
    L.S = reglages(((d_ou, ecart),), ecart)
    at, normal, uv, tint, layer, tris = L.read_glb(path, FAMILLE)
    tint = np.maximum(tint, 0.012)
    tris = L.righted(at, normal, tris)
    deux, plein = np.isin(layer, [FAMILLE.index(m) for m in THIN + NET]), ~np.isin(layer, [FAMILLE.index(m) for m in AIRY])
    L._share(at, tris, deux[tris[:, 0]], sol.mesh(), plein[tris[:, 0]])
    tris = tris[(L._visible_from(np.arange(len(tris))) >= L.FROM * d_ou * 0.999) | grandes(at[tris]) | (layer[tris[:, 0]] == FAMILLE.index('chaume'))]     # le chaume passe sous son faîtage
    uv, sorte, out = recentre(uv, layer, L.groups(len(at), tris)), sorte_de(layer), []
    for s in np.unique(sorte[tris[:, 0]]):
        used, local = np.unique(tris[sorte[tris[:, 0]] == s].ravel(), return_inverse=True)
        out.append(used[L.near(np.ascontiguousarray(at[used]), normal[used], tint[used], local.ravel(), ecart)].reshape(-1, 3))
    return at, normal, uv, layer, tint, np.clip(tint, 0, 1).mean(1), np.concatenate(out)


def lire(path, partie):
    """Le modèle entier, ou l'une de ses parties."""
    if partie is None:
        return L.read_glb(path, FAMILLE)
    data = open(path, 'rb').read()
    length = int.from_bytes(data[12:16], 'little')
    doc = json.loads(data[20:20 + length])
    doc['nodes'] = [n for n in doc['nodes'] if n.get('name') == partie]
    text = json.dumps(doc).encode()
    text += b' ' * (-len(text) % 4)
    body = data[20 + length:]
    tmp = '%s.%d.tmp' % (path, os.getpid())
    with open(tmp, 'wb') as f:
        f.write(data[:12] + len(text).to_bytes(4, 'little') + data[16:20] + text + body)
    out = L.read_glb(tmp, FAMILLE)
    os.remove(tmp)
    return out


def clartes(images):
    """Ce que chaque matière renvoie de lumière, en moyenne."""
    def une(nom):
        a = np.asarray(Image.open('%s/%s_a.png' % (images, nom)).convert('RGB').resize((64, 64)), np.float32) / 255
        return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).mean()
    return np.array([une(m) for m in FAMILLE])


def sans_bleu(tint, part):
    """Les teintes plus bleues que rouges, ramenées vers leur gris."""
    froid = part * (tint[:, 2:] > tint[:, :1])
    return tint + (tint.mean(1, keepdims=True) - tint) * froid


def relever(tint, clarte, famille, couche):
    """Les teintes, les plus sombres relevées : clarte est celle de la matière sous chaque sommet."""
    most, dark = LIFT[famille]
    part = most * np.exp(-(tint.mean(1) * clarte / dark) ** 1.5) * (couche != FAMILLE.index('terre'))
    return tint * (1 + part[:, None] * np.array(WARM, np.float32))


def alleger(nom, modeles, images, sortie):
    numero, partie, place = OBJETS[nom]
    n = numero.split('-')[0]
    maison = n == 'maisons'
    formes, pres, gardes = (FAR_MAISONS, NEAR_MAISONS, KEPT_MAISONS) if maison else (FAR_DEDANS if nom[:-2] in DEDANS else FAR, NEAR, KEPT)
    L.S = reglages(formes, pres, gardes)
    path = next(p for p in ('%s/%sp/%s.glb' % (modeles, n, numero), '%s/%s/%s.glb' % (modeles, n, numero)) if os.path.exists(p))
    at, normal, uv, tint, layer, tris = lire(path, partie)
    flammes = feux(path, at, place)
    if nom[:-2] in DEDANS:
        tint = sans_bleu(tint, SANS_BLEU.get(int(nom[-1]), 0.0))
    if not maison:                                                      # les maisons le sont déjà (de_loin.eclaircir)
        tint = relever(tint, clartes(images)[layer], int(nom[-1]), layer)
    at, tint = at - np.array(place, np.float32), np.maximum(tint, 0.012)                        # un creux presque noir : L.dyed ne le garde que gris
    sol, tout = Plat(SOLS.get(n, -place[1])), len(tris)
    tris = L.righted(at, normal, tris)
    deux, plein = np.isin(layer, [FAMILLE.index(m) for m in THIN + NET]), ~np.isin(layer, [FAMILLE.index(m) for m in AIRY])
    L._share(at, tris, deux[tris[:, 0]] | (np.linalg.norm(np.cross(at[tris[:, 1]] - at[tris[:, 0]], at[tris[:, 2]] - at[tris[:, 0]]), axis=1) / 2 > L.WIDE),
             L.Space(at, tris[plein[tris[:, 0]]], sol), plein[tris[:, 0]])
    tris = tris[L._seen(np.arange(len(tris)))]
    vues = len(tris)
    spot = L.spots(at)
    tris = L.soften(at, normal, layer, spot, tris, np.zeros(len(FAMILLE), bool))
    sorte = sorte_de(layer)
    keys = np.unique(spot.astype(np.int64) * 4 + sorte, return_inverse=True)[1].ravel()
    piece = L.groups(keys.max() + 1, keys[tris])[keys]
    patch = L.groups(len(at), tris)
    uv = recentre(uv, layer, patch)
    sortes = np.unique(sorte[tris[:, 0]])
    close = []
    for s in sortes:
        used, local = np.unique(tris[sorte[tris[:, 0]] == s].ravel(), return_inverse=True)
        close.append(used[L.near(np.ascontiguousarray(at[used]), normal[used], tint[used], local.ravel(), pres)].reshape(-1, 3))
    whole = np.concatenate(close)
    owner = np.repeat(np.arange(len(sortes)), [len(c) for c in close])
    tone, kept = np.clip(tint, 0, 1).mean(1), np.isin(FAMILLE, list(gardes))
    L._share(at, whole, deux[whole[:, 0]], sol.mesh(), plein[whole[:, 0]])
    far_off = L._visible_from(np.arange(len(whole)))
    if maison:
        far_off[dedans(path, at[whole])] = A_PART[0][0]
        v = at[whole]                                                   # le mortier : une fente suffit pour le voir, et sans lui on voit le ciel entre les pierres
        far_off[(layer[whole[:, 0]] == FAMILLE.index('crepi')) & (np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1) / 2 > L.WIDE)] = A_PART[0][0]
    if numero.startswith('lieux-'):                                     # une ruine, une coque : de loin, on ne doit pas voir entre ses pierres ou ses planches
        far_off[grandes(at[whole])] = formes[-1][0]
    after = tone.copy()
    used, far_tone = L.away(at, layer, tone, whole[~kept[layer[whole[:, 0]]]], piece)
    after[used] = far_tone
    dye = np.clip(tint, 0, 1) * (after / np.maximum(tone, 1e-6))[:, None]
    loose = np.isin(FAMILLE, LOOSE)
    lot = patch[whole[:, 0]] % 10 / 10                                 # une touffe part ou reste entière
    wanted, shapes, more = [], [], []
    for step, (start, most) in enumerate(formes):
        part = np.full(len(whole), -1.0)
        for m in gardes:
            part[layer[whole[:, 0]] == FAMILLE.index(m)] = gardes[m][step]
        plain = (part < 0) & (far_off >= L.FROM * start * 0.999)
        faces = whole[plain]
        fondu = formes is FAR_DEDANS and step == len(formes) - 1        # derrière une fenêtre, de loin : une silhouette suffit
        room = np.where(fondu | loose[layer[faces[:, 0]]], most, np.minimum(L.slack(at, faces, piece), most))
        grade = np.clip(np.ceil(np.log2(most / np.maximum(room, 1e-6)) - 1e-6), 0, 5).astype(int)
        made = [[whole[(owner == k) & (lot < part)]] for k in range(len(sortes))]
        where = owner[plain] * 8 + grade
        order = np.argsort(where, kind='stable')
        for group in np.split(order, np.flatnonzero(np.diff(where[order])) + 1):
            if len(group):
                used, local = np.unique(faces[group].ravel(), return_inverse=True)
                here = np.ascontiguousarray(at[used])
                shape, new = L.distant(here, normal[used], uv[used], layer[used], dye[used], L.spots(here), local.ravel(), most / 2 ** grade[group[0]])
                made[where[group[0]] // 8].append(np.where(shape < len(used), used[np.minimum(shape, len(used) - 1)], shape - len(used) + len(at) + len(more)))
                more += [(used[v], used[like], *q) for v, like, *q in new]
        shapes.append([np.concatenate(m) for m in made])
        wanted.append(np.concatenate([faces, whole[lot < part]]))
    at, normal, uv, layer, tint, after = L.grown(more, at, normal, uv, layer, tint, after)
    for start, suffixe, ecart in A_PART if maison else ():
        *neuf, faces = a_part(path[:-4] + suffixe + '.glb', ecart, start, sol)
        faces, qui = faces + len(at), sorte_de(neuf[3])[faces[:, 0]]
        assert np.isin(qui, sortes).all()
        shapes.append([faces[qui == s] for s in sortes])
        formes += ((start, ecart),)
        at, normal, uv, layer, tint, after = (np.concatenate(q) for q in zip((at, normal, uv, layer, tint, after), neuf))
    sizes = np.cumsum([len(p) for parts in shapes for p in parts])[:-1]
    v, way, fixed = L.turned(at, normal, np.concatenate([p for parts in shapes for p in parts]))
    fixed = np.split(fixed, sizes)
    shapes = [fixed[k * len(sortes):(k + 1) * len(sortes)] for k in range(len(formes))]
    normal = np.concatenate([normal, way])
    at, uv, layer, tint, after = (np.concatenate([a, a[v]]) for a in (at, uv, layer, tint, after))
    blob, pieces, tally = bytearray(), [], np.zeros(1 + len(formes), int)

    def store(array):
        blob.extend(array.tobytes())
        return [len(blob) - array.nbytes, array.nbytes]
    for k, s in enumerate(sortes):
        index, steps = close[k].ravel(), []
        for (start, _), parts in zip(formes, shapes):                     # une forme trop peu gagnée attend la suivante
            if 0 < parts[k].size <= L.GAIN * (steps[-1][1] if steps else index).size:
                steps.append((start, parts[k].ravel()))
        used = np.unique(np.concatenate([index] + [shape for _, shape in steps]))                    # deux sommets que le fichier du jeu écrirait pareils n'en font qu'un
        twin = used[L.alike(at[used], normal[used], uv[used], np.column_stack([L.dyed(np.clip(tint[used], 0, 1), layer[used]), L.rounded(after[used])]))]
        index, *rest = (L.slim(twin[np.searchsorted(used, t)]) for t in [index] + [shape for _, shape in steps])
        steps = [(start, shape) for (start, _), shape in zip(steps, rest)]
        tally += [len(index) // 3] + [parts[k].size // 3 for parts in shapes]
        used, local = np.unique(np.concatenate([index] + [shape for _, shape in steps]), return_inverse=True)
        local = np.split(local.ravel(), np.cumsum([len(index)] + [len(shape) for _, shape in steps])[:-1])
        ordered = np.zeros(len(index), np.uint32)
        mo.optimize_vertex_cache(ordered, local[0].astype(np.uint32), vertex_count=len(used))
        first, spot_ = np.unique(ordered, return_index=True)
        order = np.r_[first[np.argsort(spot_)], np.setdiff1d(np.arange(len(used)), first)]
        turn = np.zeros(len(used), np.int32)
        turn[order] = np.arange(len(order))
        order = used[order]
        gone = [start for (start, _), parts in zip(formes, shapes) if parts[k].size == 0][:1]
        pieces.append(dict(
            name='%s_%s' % (nom, L.SORTS[s]), sort=L.SORTS[s], count=len(order), at=store(at[order].astype(np.float32)), normal=store(normal[order].astype(np.float32)),
            uv=store(uv[order].astype(np.float32)), color=store(L.dyed(np.clip(tint[order], 0, 1), layer[order])),
            away=store(np.stack([L.rounded(after[order]), 0 * after[order]], 1).astype(np.float32)), index=store(L.faced(turn[ordered])),
            far=[[start, *store(L.lined(L.faced(turn[shape])))] for (start, _), shape in zip(steps, local[1:])], gone=gone))
    json.dump(dict(family='village', pieces=pieces, paints=paints(), fires=flammes), open('%s/%s.json' % (sortie, nom), 'w'))
    open('%s/%s.bin' % (sortie, nom), 'wb').write(blob)
    return '%-14s %s : triangles %d, visibles %d, de près %d, puis %s ; %d sommets ; %s' % (
        nom, numero, tout, vues, tally[0], ' '.join(map(str, tally[1:])), sum(p['count'] for p in pieces),
        ', '.join('%s %d%s' % (p['sort'], p['index'][1] // 12, ' (fin %d m)' % p['gone'][0] if p['gone'] else '') for p in pieces))


def paints():
    out = []
    for m in FAMILLE:
        p = PAINTS[m]
        out.append(dict(name=m, tile=list(TILE[m]), rough=p.get('rough', 0.9), metal=p.get('metal', 0.0), spec=p.get('spec', 0.35), bump=p.get('bump', 0.0),
                        glow=p.get('glow', [0.0, 0.0]), cold=p.get('cold', 0.0), rim=p.get('rim', 0.0), through=p.get('through', 0.0), cut=p.get('cut', 0.0)))
    return out


if __name__ == '__main__':
    modeles, images, sortie = map(os.path.abspath, sys.argv[1:4])
    os.makedirs(sortie, exist_ok=True)
    noms = sys.argv[4:] or list(OBJETS)
    with multiprocessing.get_context('fork').Pool(min(4, len(noms))) as pool:
        for ligne in pool.starmap(alleger, [(nom, modeles, images, sortie) for nom in noms], 1):
            print(ligne, flush=True)
