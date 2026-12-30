"""Le convoi (133.1 à 133.3), la météorite (137.1), la couronne (138.2) et le rituel (139.1) dans le jeu : allégés avec l'outil des lieux
(../lieux/alleger_lieu.py), comme la barque (../bateaux/barque_du_jeu.py).

  python divers_du_jeu.py <dossier des modèles> <dossier des images> <sortie> [nom nom …]      (sans nom : tous ceux de MODELES)

<dossier des modèles> contient NNN-k.glb et .json (essai.sh), à plat ou dans NNN/. Écrit <sortie>/<famille>/<nom>.json et .bin, que
tools/blender/graver_lieu.gd --objets=<sortie>/<famille> range dans assets/decor/objets et que src/view/prop_model.gd pose. Les chariots prennent les
matières du décor de village ; le reste a les siennes, la famille « divers » : ses images se gravent avec --images=<dossier des images>.
Ses images de lumière vont dans
<sortie>/decor, gravées avec --decor=<sortie>/decor. Une matière nouvelle s'ajoute À LA FIN de DIVERS. Outils : pip install meshoptimizer embreex."""
import json
import os
import sys
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '../village'), os.path.join(HERE, '../lieux'), os.path.join(HERE, '../nature')]

import numpy as np                                                     # noqa: E402
from PIL import Image                                                  # noqa: E402

import alleger_lieu as L                                               # noqa: E402
L.FAR = getattr(L, 'FAR', L.S.far)                                     # alleger_objet.py l'attend encore d'alleger_lieu.py
import alleger_objet as A                                              # noqa: E402
import matieres_divers                                                 # noqa: E402,F401 (ajoute ses matières)
from matieres import PAINTS, TILE                                      # noqa: E402

LIRE = L.read_glb
DIVERS = ('or_royal', 'orfevre2', 'velours', 'rubis', 'nacre', 'fer_nuit', 'orfevre1', 'argent_vieux', 'saphir', 'feu1', 'lave', 'obsidienne', 'terre_cuite_ciel', 'joint1')
FAMILLES = {'village': A.FAMILLE, 'divers': DIVERS}
# Une matière que sa famille n'a pas -> celle qui la remplace, et ce qui multiplie sa teinte. « uni » : un seul point de l'image, là où elle est claire.
REMPLACE = {
    'village': {'or_royal': ('dorure', (0.92, 0.80, 0.62)), 'orfevre2': ('frise2', (1.0, 0.70, 0.28)), 'rubis': ('lueur', (0.60, 0.015, 0.02)), 'braise': ('lueur', (0.85, 0.13, 0.02)),
                'ivoire': ('os', (1.0, 0.92, 0.78)), 'nacre': ('glacis', (0.95, 0.90, 0.86))},
    'divers': {'forge': ('fer_nuit', (1.0, 1.0, 1.0)), 'plume': ('argent_vieux', (0.42, 0.42, 0.50)), 'vif1': ('feu1', (1.0, 1.0, 1.0))}}
UNI = {'vif1': (0.5, 0.80)}
# La lumière du jeu est plus dure et plus froide que celle des planches. Famille de teintes -> ce qui multiplie une matière, puis de combien et sous quelle
# clarté les teintes sombres sont relevées (LIFT d'alleger_objet.py).
LUMIERE = {
    'ferre': ({'chene': (1.15, 1.0, 0.85), 'basane': (1.15, 1.0, 0.86)}, (2.2, 0.08)),
    'tresor': ({'chene': (1.10, 1.0, 0.86), 'brocart': (1.25, 0.95, 0.90), 'laiton': (1.05, 0.94, 0.80)}, (0.9, 0.08)),
    'mer': ({'bois': (1.12, 1.02, 0.88), 'os': (1.06, 1.0, 0.90)}, (1.0, 0.08)),
    'ciel': ({}, (0.5, 0.03)), 'couronne': ({}, (0.0, 1.0)), 'veilleurs': ({'fer_nuit': (1.0, 1.0, 1.0)}, (1.3, 0.05))}
# Matière de la famille « divers » -> (éclat de jour, éclat de nuit) dans le jeu, à la place de ceux des planches : un métal ou une pierre noire n'y a rien
# à refléter, la couronne doit se lire de loin à toute heure.
ECLAT = {'or_royal': (0.80, 0.72), 'orfevre2': (0.70, 0.62), 'nacre': (0.45, 0.56), 'velours': (0.45, 0.30), 'rubis': (0.85, 1.25), 'fer_nuit': (0.42, 0.34), 'argent_vieux': (0.45, 0.55),
         'orfevre1': (0.45, 0.48), 'obsidienne': (0.62, 0.34), 'terre_cuite_ciel': (0.80, 0.40)}
COMMUN = dict(cell=np.inf, kept=A.KEPT, loose=A.LOOSE, voxel=0.10, grain=0.08, lowest=-np.inf, core=None, top=0, loss=((0.0, 0.5),), firm={}, split=np.inf, small=0, rock=(), loose_rock=1)
CHARIOT = dict(near=0.007, far=((13.0, 0.014), (28.0, 0.040), (65.0, 0.11)))
CERCLES = dict(near=0.005, far=((11.0, 0.012), (26.0, 0.035), (70.0, 0.10)))
# Nom dans le jeu -> le modèle, ses parties, sa famille de matières et sa lumière ; near : l'écart permis de tout près (m) ; far : les formes lointaines,
# (à partir de, écart permis) ; grand : allégé tant de fois plus grand, pour ce qui est plus petit qu'une main ; brut : gardé tel quel ; feux : les lumières
# du plan qui l'accompagnent.
MODELES = {
    **{'convoi_%d_%s' % (k, nom): dict(glb='133-%d' % k, parties=parties, famille='village', lumiere=('ferre', 'tresor', 'mer')[k - 1], feux=feux, **CHARIOT)
       for k in (1, 2, 3) for nom, parties, feux in (('caisse', ('caisse', 'coffre', 'bache', 'charge'), True), ('roue', ('roue_d',), False), ('attelage', ('attelage',), False))},
    'couronne': dict(glb='138-2', parties=('couronne',), famille='divers', lumiere='couronne', near=0.0011, far=((3.5, 0.0030), (8.0, 0.0075), (20.0, 0.020)), grand=8.0),
    'meteorite': dict(glb='137-1', parties=('rocher',), famille='divers', lumiere='ciel', near=0.07, far=((60.0, 0.20), (150.0, 0.50), (400.0, 1.20))),
    'meteorite_feu': dict(glb='137-1', parties=('manteau',), famille='divers', brut=True),
    'cratere': dict(glb='137-1', parties=('cratere', 'eclat'), famille='divers', lumiere='ciel', near=0.012, far=()),
    'rituel_cercle': dict(glb='139-1', parties=('cercle', 'socle', 'dessin'), famille='divers', lumiere='veilleurs', **CERCLES),
    **{'rituel_anneau_%d' % k: dict(glb='139-1', parties=('anneau_%d' % k,), famille='divers', lumiere='veilleurs', **CERCLES) for k in (1, 2, 3)},
    'rituel_flamme': dict(glb='139-1', parties=('flamme',), famille='divers', lumiere='couronne', near=0.002, far=((9.0, 0.008), (22.0, 0.025))),
    'rituel_ame': dict(glb='139-1', parties=('ame',), famille='divers', lumiere='veilleurs', near=0.0015, far=((7.0, 0.006), (18.0, 0.018)))}
# Parties déplacées dans le jeu : nom dans le jeu -> partie -> décalage (m). La bâche du 133.2 couvrait l'avant, où s'assoit le conducteur.
GLISSE = {'convoi_2_caisse': {'bache': (0.0, 0.0, 0.95)}}
# Les images que des shaders du jeu posent eux-mêmes (assets/decor/images, graver_lieu.gd --decor) : nom dans le jeu -> matière.
IMAGES = {'meteorite_manteau': 'manteau1', 'meteorite_brulure': 'brulure1'}
COTE = 512
SANS_FOND = matieres_divers.SANS_OMBRE                                 # des images de lumière : le jeu les fait lui-même (sauf ce que REMPLACE garde)
FOND_DE_LAVE = 0.25                                                    # m² : les grandes faces de lave du cratère, que meteor_view.gd pose à même le terrain


def chemin(modeles, nom, suite):
    return next(p for p in ('%s/%s%s' % (modeles, nom, suite), '%s/%s/%s%s' % (modeles, nom.split('-')[0], nom, suite)) if os.path.exists(p))


def noeuds(path):
    data = open(path, 'rb').read()
    return json.loads(data[20:20 + int.from_bytes(data[12:16], 'little')])


def tourne(q, v):
    """v tourné par un quaternion glTF (x, y, z, w)."""
    u, w = np.array(q[:3]), q[3]
    return v + 2 * np.cross(u, np.cross(u, v) + w * v)


def lire(path, one, glisse=None):
    """Les parties d'un modèle à la suite, dans les matières de sa famille ; une partie semée, à toutes ses places."""
    doc, names = noeuds(path), FAMILLES[one['famille']]
    own = [m['name'] for m in doc['materials']]
    out, base, vues = [], 0, set()
    for node in doc['nodes']:
        nom = node['name'].split('__')[0]
        seme = nom.startswith('eclat_')
        if not (nom in one['parties'] or (seme and 'eclat' in one['parties'])):
            continue
        if not seme and nom in vues:
            continue                                                   # une flamme, une âme : le jeu les répète
        vues.add(nom)
        maille = next(n['name'] for n in doc['nodes'] if n.get('mesh') == node['mesh'])
        at, normal, uv, tint, layer, tris = (np.array(a) for a in LIRE(path, own, maille))
        if nom in (glisse or {}):
            at = at + np.array(glisse[nom])
        if seme:
            q = node.get('rotation', (0, 0, 0, 1))
            at = tourne(q, at.astype(float)) * node.get('scale', (1,))[0] + np.array(node.get('translation', (0, 0, 0)))
            normal = tourne(q, normal.astype(float))
        face = np.array([own[k] in REMPLACE[one['famille']] or own[k] in names for k in range(len(own))])[layer[tris[:, 0]]]
        if 'cratere' in one['parties']:
            v = at[tris]
            aire = np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1) / 2
            face &= ~((layer[tris[:, 0]] == own.index('lave')) & (aire > FOND_DE_LAVE))
        assert face.all() or nom == 'cratere' or {own[k] for k in np.unique(layer[tris[~face, 0]])} <= set(SANS_FOND), nom
        tris = tris[face]
        used, tris = np.unique(tris, return_inverse=True)
        at, normal, uv, tint, layer = (a[used] for a in (at, normal, uv, tint, layer))
        new = np.zeros(len(layer), np.int32)
        for k, name in enumerate(own):
            mine = layer == k
            to, by = REMPLACE[one['famille']].get(name, (name, (1.0, 1.0, 1.0)))
            if mine.any():
                new[mine], tint[mine] = names.index(to), tint[mine] * np.array(by, np.float32)
                if name in UNI:
                    uv[mine] = np.array(UNI[name]) * TILE[to]
        out.append((at.astype(np.float32), normal.astype(np.float32), uv, tint, new, tris.reshape(-1, 3) + base))
        base += len(at)
    return tuple(np.concatenate(a) for a in zip(*out))


def clartes(images, names):
    def une(path):
        a = np.asarray(Image.open(path).convert('RGB').resize((64, 64)), np.float32) / 255
        return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).mean()
    return np.array([une('%s/%s_a.png' % (images, m)) if os.path.exists('%s/%s_a.png' % (images, m)) else 1.0 for m in names])


def eclairees(tint, layer, names, clarte, lumiere):
    chaud, (most, dark) = LUMIERE[lumiere]
    tint = np.clip(tint * np.array([chaud.get(m, (1.0, 1.0, 1.0)) for m in names], np.float32)[layer], 0, 1)
    lit = np.array(['glow' in PAINTS[m] and m not in ('fer_nuit', 'argent_vieux', 'orfevre1') for m in names])[layer]      # ce qui luit garde sa couleur
    part = np.where(lit, 0, most * np.exp(-(tint.mean(1) * clarte[layer] / dark) ** 1.5))
    return np.clip(np.maximum(tint * (1 + part[:, None] * np.array(A.WARM, np.float32)), 0.012), 0, 1).astype(np.float32)


def paints(names):
    own = {m: {**PAINTS[m], **({'glow': list(ECLAT[m])} if names is DIVERS and m in ECLAT else {})} for m in names}
    return [dict(name=m, tile=list(TILE[m]), **{k: own[m].get(k, d) for k, d in dict(rough=0.9, metal=0.0, spec=0.35, bump=0.0, glow=[0.0, 0.0], cold=0.0, rim=0.0, through=0.0, cut=0.0).items()}) for m in names]


def brute(nom, path, partie):
    """Une pièce telle quelle, d'une seule forme, dont le jeu fait la matière."""
    doc = noeuds(path)
    names = [m['name'] for m in doc['materials']]
    at, normal, uv, tint, layer, tris = LIRE(path, names, partie)
    blob = bytearray()

    def store(a):
        blob.extend(np.ascontiguousarray(a).tobytes())
        return [len(blob) - a.nbytes, a.nbytes]
    color = np.column_stack([np.clip(tint, 0, 1), np.ones(len(at))]).astype(np.float32)
    piece = dict(name=nom, sort='mince', count=len(at), at=store(at), normal=store(normal), uv=store(uv), color=store(color), away=store(np.zeros((len(at), 2), np.float32)),
                 index=store(L.faced(L.righted(at, normal, tris))), far=[], gone=[])
    return [piece], blob, '%d triangles' % len(tris)


def allege(nom, path, one, images):
    names, big = FAMILLES[one['famille']], one.get('grand', 1.0)
    village = one['famille'] == 'village'
    L.THIN, L.NET, L.CORES = (A.THIN, A.NET, 2) if village else ((), (), 2)
    L.S = SimpleNamespace(**{**COMMUN, 'kept': A.KEPT if village else {}}, paints=names, near=((np.inf, one['near'] * big),), far=tuple((d * big, e * big) for d, e in one['far']) or ((1e4, 1e-4),))
    at, normal, uv, tint, layer, tris = lire(path, one, GLISSE.get(nom))
    tint = eclairees(tint, layer, names, clartes(images, names), one['lumiere'])
    L.read_glb = lambda *what: (at * np.float32(big), normal, uv, tint, layer, tris)
    blob = bytearray()
    pieces, _, dit = L.lighten(names, path, dict(homes=[]), L.Nowhere(), 0.0, blob, nom)
    for piece in pieces:
        if not one['far']:
            piece.update(far=[], gone=[])
        piece.update(far=[[f[0] / big, *f[1:]] for f in piece['far']], gone=[g / big for g in piece['gone']])
        start, size = piece['at']
        blob[start:start + size] = (np.frombuffer(bytes(blob[start:start + size]), np.float32) / np.float32(big)).tobytes()
    return pieces, blob, dit


def feux(plan):
    """Les lanternes du plan : une vraie lumière et un halo chacune (cart_view.gd)."""
    return {k: plan[k] for k in ('lights', 'halos') if plan.get(k)}


if __name__ == '__main__':
    modeles, images, sortie = map(os.path.abspath, sys.argv[1:4])
    os.makedirs(sortie + '/decor', exist_ok=True)
    for nom, matiere in IMAGES.items():
        Image.open('%s/%s_a.png' % (images, matiere)).convert('RGBa').resize((COTE, COTE), Image.LANCZOS).convert('RGBA').save('%s/decor/%s.png' % (sortie, nom))
    for nom in sys.argv[4:] or MODELES:
        one = MODELES[nom]
        path = chemin(modeles, one['glb'], '.glb')
        pieces, blob, dit = brute(nom, path, one['parties'][0]) if one.get('brut') else allege(nom, path, one, images)
        dossier = os.path.join(sortie, one['famille'])
        os.makedirs(dossier, exist_ok=True)
        lights = feux(json.load(open(chemin(modeles, one['glb'], '.json')))) if one.get('feux') else {}
        json.dump(dict(family=one['famille'], pieces=pieces, paints=paints(FAMILLES[one['famille']]), fires=lights), open('%s/%s.json' % (dossier, nom), 'w'))
        open('%s/%s.bin' % (dossier, nom), 'wb').write(blob)
        print('%-18s %s' % (nom, dit), flush=True)
