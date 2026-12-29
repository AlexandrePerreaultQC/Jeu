"""Le joueur du jeu (jeu_joueur.py), ses armures et ses bottes (e67 à e72) : chaque pièce allégée et nommée pour graver.gd.

  python integrer_joueur.py <dossier des lots> <dossier des armures> <dossier de sortie> [modèle…]
  godot --headless --path . -s tools/blender/graver.gd -- --depuis=<dossier de sortie> --seulement=<modèles>

Un modèle = une image et ses pièces (MODELES) ; chaque pièce s'appelle <modèle>_<ce qu'elle est>, et le milieu de son nom dit à
soft_joints.gd comment elle plie : « tete » reste posée au buste par le bas, « torse » suit les bras, « bas » pend avec la jupe."""
import json
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates, maximum_filter
from scipy.spatial import cKDTree

sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), d) for d in ('', 'habitants')]
import alleger as A  # noqa: E402
import leger as L  # noqa: E402

FAMILLES = {1: 'brumes', 2: 'bourgs', 3: 'greves'}
SEXES = 'hf'
RENOMMER = {'poing_d': 'poing', 'bas': 'bassin', 'ailes': 'ailes_bras'}                 # les pièces de l'habit
STYLES = ('courts', 'longs', 'queue', 'tresses', 'crete', 'tresses_f')
BARBES = ('courte', 'pleine', 'longue', 'moustache')
# Triangles laissés, les deux côtés du corps comptés.
HABIT, VISAGE, ARMURES, BOTTES = 16000, 3400, {1: 8500, 2: 10500, 3: 13500}, 5200
CHEVEUX, BARBE, MECHES, ENCRE = 3400, 1500, 700, 500
CAPUCHON, PELERINE, SAC = 3000, 2600, 3000
COTE = 1024                                 # côté de l'image recopiée ; graver.gd la réduit encore
ARMURE = {'67-1': 'armure_1', '68-2': 'armure_2', '69-2': 'armure_3'}                   # le choix d'Alexandre (29 déc. 2026)
CHAUSSE = {'70-1': 'bottes_1', '71-1': 'bottes_2', '72-3': 'bottes_3'}
PIECES = {'torse': 'torse', 'taille': 'bas', 'casque': 'tete', 'epaule': 'epaule', 'canon': 'canon', 'cuisse': 'tassette',
          'jambiere': 'jambiere', 'botte': 'tige', 'pied': 'pied'}
PAIRES = ('epaule', 'canon', 'cuisse', 'jambiere', 'botte', 'pied')
# Sous un casque, il ne reste des cheveux que ce qui pend plus bas que ça (m), écarté de la plus épaisse des armures.
PEND, JEU, TRANCHE, DOUX = 1.625, 0.012, 0.012, 2.0
PENDENT = ('tresses', 'tresses_f')          # le reste se range dessous
MIETTES = 60                                # moins de triangles que ça ne pend pas : on ne le garde pas
# Sous un capuchon, une barbe a une forme à elle (« _cap ») : là où il couvre, elle lui laisse un peu de jeu, sans rentrer dans la peau ; devant
# l'ouverture elle reprend vite son volume (EVASE) ; ce qu'il cache tout à fait (CACHE au-delà de son bord) n'est pas dessiné. Là où il serre
# trop, lui s'écarte, d'ECART au plus. En mètres.
AXE, AISANCE, ECART, EPAIS_MIN, EVASE, CACHE = 0.01, 0.003, 0.012, 0.003, 1.7, math.radians(16)
SOUS_CAPUCHON = ('courte', 'pleine', 'longue')          # la moustache ne va pas jusqu'à son bord
# Allégée, une étoffe ressortait par pointes au travers de ses bordures (galons) : là où elles la couvrent, elle s'enfonce jusqu'à JEU_GALON
# dessous. Un galon caché aux DESSOUS par l'étoffe n'en dépasse plus en pointes. En mètres.
ETOFFES, COUVERT, JEU_GALON, PERCE, ENFONCE, ESSAIS, PASSES, DESSOUS = ('_tunique', '_chaperon'), 0.016, 0.0015, 0.007, 0.012, 5, 12, 0.45
# Le bord d'un membre continue sous le suivant : au genou et au coude, d'un cheveu, sinon le jour passe par la couture ; au bas des chausses,
# d'assez pour que la cheville plie. (pièce, hauteur du bord ; longueur, de combien il se resserre ; en mètres)
LEVRES = {'cuisse_d': (-0.41, 0.006, 0.0015), 'bras_d': (-0.265, 0.006, 0.0015)}
CHAUSSES = {2: ('laine_chausse', 0.045, 0.010)}
# Un brassard de cuir fait tout le tour du bras : la manche s'arrête SOUS_CUIR en dedans de ses bords, plus serrée que lui de DANS (m). Sans
# quoi une manche bouffante le perce au dos.
BRASSARD, SOUS_CUIR, DANS = 'cuir_brassard', 0.004, 0.0015
GORGE, RENTRE = ((-0.03, 1.50, -0.12), (0.03, 1.545, -0.05)), 0.0015       # là où ses deux bords se rejoignent, son galon rentre sous l'étoffe
MENTON, COL = 1.56, math.radians(42)        # plus bas que ça, le bord du capuchon se referme : la barbe sort entre ces deux angles


def ajuste(surfaces, goal, nom='', vus=True):
    """Une pièce seule, ramenée à goal triangles ; vus : sans ce qu'on n'en voit d'aucun côté."""
    if vus:
        surfaces = L.shown(surfaces, nom)
    piece = {nom: A._all(surfaces)}
    if len(piece[nom][3]) <= goal:
        return L.parted(surfaces, piece[nom], piece[nom][3])
    out, _, _ = L.fitted(piece, {nom: np.zeros(len(piece[nom][0]), bool)}, goal)
    return L.parted(surfaces, piece[nom], out[nom])


def rendre(out, modele, pieces, source, fiche, image=None):
    """Écrit le modèle : ses pièces, son image et sa fiche (plis et zones teintées)."""
    A.save(os.path.join(out, modele + '.glb'), {'%s_%s' % (modele, nom): s for nom, s in pieces.items()})
    if image is None:
        image = np.asarray(Image.open(source + '.png').convert('RGB'))
    picture = Image.fromarray(image)
    side = min(COTE, picture.width)
    picture.resize((side, side), Image.LANCZOS).save(os.path.join(out, modele + '.png'))
    json.dump(fiche, open(os.path.join(out, modele + '.json'), 'w'), ensure_ascii=False)
    print('%-18s %6d triangles : %s' % (modele, sum(A.triangles(s) for s in pieces.values()),
                                        ' '.join('%s %d' % (n, A.triangles(s)) for n, s in pieces.items())), flush=True)


def fiche(source, *cles):
    card = json.load(open(source + '.json')) if os.path.exists(source + '.json') else {}
    return {k: card[k] for k in ('zones', *cles) if k in card}


def points(surfaces):
    return np.concatenate([s['at'] for s in surfaces])


# --- Habits, visages, capuchons ----------------------------------------------------------------

COINS = np.array([(1, 0, 0), (0, 1, 0), (0, 0, 1), (.5, .5, 0), (0, .5, .5), (.5, 0, .5), (1 / 3, 1 / 3, 1 / 3)])      # où l'on essaie un triangle


def couvert(surface, dessus, loin=COUVERT):
    """Pour chaque triangle, quelle part en est couverte par ces surfaces ; et quels sommets."""
    from mathutils import Vector
    if not dessus:
        return np.zeros(len(surface['index']) // 3), np.zeros(len(surface['at']), bool)
    tree, t = rayons(dessus), surface['index'].reshape(-1, 3)
    spots = np.einsum('kc,tcx->tkx', COINS, surface['at'][t].astype(float))
    ways = np.einsum('kc,tcx->tkx', COINS, surface['normal'][t].astype(float))
    ways /= np.maximum(np.linalg.norm(ways, axis=2, keepdims=True), 1e-9)
    hit = np.array([[tree.ray_cast(Vector(p + w * 2e-4), Vector(w), loin)[0] is not None for p, w in zip(ps, ws)] for ps, ws in zip(spots, ways)])
    corners = np.zeros(len(surface['at']), bool)
    corners[t[hit[:, :3]]] = True
    return hit.mean(1), corners


def garder(surface, tris):
    """La surface réduite à ces triangles, ou rien."""
    if not len(tris):
        return []
    used, index = np.unique(tris.ravel(), return_inverse=True)
    return [dict(surface, at=surface['at'][used], normal=surface['normal'][used], uv=surface['uv'][used], index=index.astype(np.uint32))]


def etoffe(s):
    return s['material'].split('_', 1)[-1].startswith(tuple(m[1:] for m in ETOFFES)) and not s['material'].endswith('_envers')


def enfoncer(surfaces):
    """L'étoffe, rentrée sous ses galons partout où elle en ressort (JEU_GALON)."""
    from mathutils import Vector
    galons, tissus = [s for s in surfaces if '_galon' in s['material']], [s for s in surfaces if etoffe(s)]
    if not galons or not tissus:
        return surfaces
    at, normal, _, tris, _ = A._all(tissus)
    at, spot = at.astype(float), L.welded(at)
    n = spot.max() + 1
    way = np.stack([np.bincount(spot, normal[:, k], n) for k in range(3)], 1)
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)
    place = np.stack([np.bincount(spot, at[:, k], n) for k in range(3)], 1) / np.bincount(spot, minlength=n)[:, None]
    dessus = rayons(galons)
    libre = np.array([dessus.ray_cast(Vector(p - w * 0.004), Vector(w), COUVERT + 0.004)[0] is None for p, w in zip(place, way)])
    g_at, g_normal, _, g_tris, _ = A._all(galons)
    grid = np.array([(i, j, ESSAIS - i - j) for i in range(ESSAIS + 1) for j in range(ESSAIS + 1 - i)]) / ESSAIS * 0.96 + 0.0133
    spots = np.einsum('kc,tcx->tkx', grid, g_at[g_tris].astype(float)).reshape(-1, 3)
    ways = np.einsum('kc,tcx->tkx', grid, g_normal[g_tris].astype(float)).reshape(-1, 3)
    ways /= np.maximum(np.linalg.norm(ways, axis=1, keepdims=True), 1e-9)
    flat = spots * (1, 0, 1)
    dehors = (ways * flat).sum(1) > 0.35 * np.linalg.norm(flat, axis=1)     # un galon fait le tour de l'ourlet : son dedans ne compte pas
    spots, ways, corners = spots[dehors], ways[dehors], spot[tris]
    gone = np.zeros(n)
    for passe in range(PASSES):
        tree, need = _BVH(place, corners), np.zeros(n)
        for p, w in zip(spots, ways):
            hit, face, k, far = tree.ray_cast(Vector(p - w * JEU_GALON), Vector(w), JEU_GALON + PERCE)        # plus loin, c'est un autre pli
            if hit is None or face.dot(Vector(w)) < 0.2:
                continue
            mine = corners[k][~libre[corners[k]]]
            need[mine] = np.maximum(need[mine], far + 0.0003)
        need = np.minimum(need, ENFONCE - gone)
        if need.max() < 1e-4:
            break
        gone += need
        place -= way * need[:, None]
    start, out, moved = 0, [], (at - way[spot] * gone[spot][:, None]).astype(np.float32)
    for s in tissus:
        s = dict(s, at=moved[start:start + len(s['at'])])
        start += len(s['at'])
        out.append(s)
    done = iter(out)
    return [next(done) if etoffe(s) else s for s in surfaces]


def coupe(s, y, cote):
    """La surface coupée net à cette hauteur ; cote : 1, on garde le dessus ; -1, le dessous."""
    keys, tris = ('at', 'normal', 'uv'), s['index'].reshape(-1, 3)
    data, far, plus, out, bord = {k: list(s[k].astype(float)) for k in keys}, (s['at'][:, 1].astype(float) - y) * cote, {}, [], set()
    for t in tris:
        poly = []
        for a, b in zip(t, np.roll(t, -1)):
            if far[a] >= 0:
                poly.append(int(a))
            if (far[a] >= 0) != (far[b] >= 0):
                q = (min(a, b), max(a, b))
                if q not in plus:
                    k = far[q[0]] / (far[q[0]] - far[q[1]])
                    plus[q] = len(data['at'])
                    bord.add(plus[q])
                    for n in keys:
                        data[n].append(data[n][q[0]] * (1 - k) + data[n][q[1]] * k)
                poly.append(plus[q])
        out += [(poly[0], poly[i], poly[i + 1]) for i in range(1, len(poly) - 1)]
    if not out:
        return []
    used, index = np.unique(np.array(out).ravel(), return_inverse=True)
    cut = np.isin(used, list(bord))
    return [dict(s, index=index.astype(np.uint32), **{n: np.array(data[n])[used].astype(np.float32) for n in keys}), cut]


def sous_le_cuir(surfaces):
    """La manche, retirée de sous son brassard."""
    from mathutils import Vector
    cuir = [s for s in surfaces if s['material'] == BRASSARD]
    if not cuir:
        return surfaces
    at, tree, out = points(cuir), rayons(cuir), []
    low, high, (x, z) = at[:, 1].min() + SOUS_CUIR, at[:, 1].max() - SOUS_CUIR, at[:, [0, 2]].mean(0)
    for s in surfaces:
        if not etoffe(s):
            out.append(s)
            continue
        for y, cote in ((high, 1), (low, -1)):
            piece = coupe(s, y, cote)
            if not piece:
                continue
            piece, cut = piece
            for i in np.flatnonzero(cut):
                way = piece['at'][i] - (x, y, z)
                r = np.linalg.norm(way)
                hit, _, _, far = tree.ray_cast(Vector((x, y, z)), Vector(way / r), 0.2)
                if hit is not None and r > far - DANS:
                    piece['at'][i] = np.array((x, y, z)) + way * (far - DANS) / r
            out.append(piece)
    return out


def _BVH(at, tris):
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromPolygons(at.tolist(), tris.tolist(), all_triangles=True)


def ebarber(surfaces):
    """Les galons sans ce que l'étoffe allégée en cache presque tout."""
    tissus, out = [s for s in surfaces if etoffe(s)], []
    for s in surfaces:
        if '_galon' not in s['material'] or not tissus:
            out.append(s)
            continue
        out += garder(s, s['index'].reshape(-1, 3)[couvert(s, tissus)[0] < DESSOUS])
    return out


def sous_la_gorge(surfaces):
    """Le galon d'un capuchon, remonté dans l'étoffe là où il la traverse sous le menton (GORGE)."""
    from mathutils import Vector
    tree, (low, high), out = rayons([s for s in surfaces if etoffe(s)]), GORGE, []
    for s in surfaces:
        if '_galon' in s['material']:
            at = s['at'].astype(float)
            for i in np.flatnonzero(((at > low) & (at < high)).all(1)):
                hit, face, _, far = tree.ray_cast(Vector(at[i]), Vector((0, 1, 0)), 0.012)
                if hit is not None and face.y < 0:                      # l'étoffe est au-dessus et regarde vers le bas : il en dépasse
                    at[i, 1] += far + RENTRE
            s = dict(s, at=at.astype(np.float32))
        out.append(s)
    return out


def levre(surfaces, long, serre, bas=None, mat='', marge=0.012):
    """Continue vers le bas, de long (m), le bord ouvert d'un membre, resserré d'autant : bas, à cette hauteur ; mat, celui de cette matière."""
    out = []
    for s in surfaces:
        out.append(s)
        if not s['material'].startswith(mat):
            continue
        at, t = s['at'].astype(float), s['index'].reshape(-1, 3)
        spot = L.welded(s['at'])
        edges = t[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
        pairs, count = np.unique(np.sort(spot[edges], axis=1), axis=0, return_counts=True)
        alone = {tuple(q) for q in pairs[count == 1]}
        low = bas if bas is not None else at[t.ravel(), 1].min()
        rim = np.array([e for e in edges if tuple(sorted(spot[e])) in alone and np.abs(at[e, 1] - low).max() < marge], int).reshape(-1, 2)
        if not len(rim):
            continue
        used, index = np.unique(rim.ravel(), return_inverse=True)
        n, r = len(used), np.linalg.norm(at[used][:, [0, 2]], axis=1)
        down = at[used] * np.stack([1 - serre / r, 0 * r + 1, 1 - serre / r], 1) - (0, long, 0)
        a, b = index.reshape(-1, 2).T
        tris = np.concatenate([np.stack([b, a, a + n], 1), np.stack([b, a + n, b + n], 1)])
        out.append(dict(s, at=np.concatenate([at[used], down]).astype(np.float32), normal=np.tile(s['normal'][used], (2, 1)),
                        uv=np.tile(s['uv'][used], (2, 1)), index=tris.ravel().astype(np.uint32)))
    return out


def habit(lots, _, out, modele, k, s):
    import bpy  # noqa: F401  (mathutils en vient)
    source = os.path.join(lots, 'corps_%d%s' % (k, s))
    pieces, _, _ = L.lighten(source + '.glb', HABIT)
    pieces = {n: enfoncer(sous_le_cuir(q)) for n, q in pieces.items()}
    for nom, (bas, long, serre) in LEVRES.items():
        pieces[nom] = levre(pieces[nom], long, serre, bas)
    if k in CHAUSSES:
        mat, long, serre = CHAUSSES[k]
        pieces['tibia_d'] = levre(pieces['tibia_d'], long, serre, mat=mat)
    image = L.relit(np.asarray(Image.open(source + '.png').convert('RGB')), pieces)
    rendre(out, modele, {RENOMMER.get(n, n): q for n, q in pieces.items()}, source, fiche(source, 'aisselle', 'dos'), image)


def visage(lots, _, out, modele, k, s):
    source = os.path.join(lots, 'visage_%d%s' % (k, s))
    rendre(out, modele, {'tete': ajuste(A.load(source + '.glb')['tete'], VISAGE, 'tete')}, source, fiche(source))


TOURS, RANGS = np.radians(np.arange(-180, 180, 4.0)), np.arange(1.42, 1.74, 0.008)      # directions autour de la tête, hauteurs


def autour(at):
    """Où est un point autour de la tête : sa place dans TOURS et RANGS, et sa distance à l'axe."""
    a = np.arctan2(at[:, 0], at[:, 2] - AXE)
    return np.array([(a - TOURS[0]) / (TOURS[1] - TOURS[0]), (at[:, 1] - RANGS[0]) / (RANGS[1] - RANGS[0])]), np.hypot(at[:, 0], at[:, 2] - AXE)


def tour(surfaces, dedans=True, loin=0.3):
    """La première surface vue de l'axe dans chaque direction (dedans), ou la dernière ; nan : rien."""
    from mathutils import Vector
    tree, out = surfaces if hasattr(surfaces, 'ray_cast') else rayons(surfaces), np.full((len(TOURS), len(RANGS)), np.nan)
    for i, a in enumerate(TOURS):
        way = np.array([np.sin(a), 0, np.cos(a)])
        for j, y in enumerate(RANGS):
            o = np.array([0, y, AXE])
            hit, _, _, far = tree.ray_cast(Vector(o if dedans else o + way * loin), Vector(way if dedans else -way), loin)
            if hit is not None:
                out[i, j] = far if dedans else loin - far
    return out


def lu(grille, place):
    return map_coordinates(grille, place, order=1, mode='grid-wrap')


def place_des_joues(lots):
    """Jusqu'où une barbe peut aller, dans chaque direction, pour tenir sous les trois capuchons ; et l'angle, à chaque hauteur, d'où ils la cachent tous."""
    murs = np.stack([tour(A.load(os.path.join(lots, 'coiffe_%d.glb' % k))['capuchon']) for k in FAMILLES])
    mur = np.nanmin(np.where(np.isfinite(murs), murs, 9.0), axis=0)
    devant = np.abs(np.angle(np.exp(1j * (TOURS - math.pi))))                                  # le visage regarde vers -z
    out, cache = np.zeros_like(mur), np.full(len(RANGS), 9.0)
    for j, y in enumerate(RANGS):
        if np.isfinite(murs[:, :, j]).any(1).all():
            cache[j] = max(devant[np.isfinite(m)].min() for m in murs[:, :, j]) + CACHE
        bord = devant[mur[:, j] < 1].min() if (mur[:, j] < 1).any() else math.pi
        if y < MENTON:
            bord, cache[j] = max(bord, COL), max(cache[j], COL + CACHE)
        for cote in (1, -1):
            mine = np.sign(np.angle(np.exp(1j * (TOURS - math.pi))) + 1e-9) == cote
            dessous = mine & (devant >= bord) & (mur[:, j] < 1)
            au_bord = mur[dessous, j][np.argmin(devant[dessous])] if dessous.any() else 9.0
            out[mine, j] = np.where(devant[mine] >= bord, mur[mine, j], au_bord + (bord - devant[mine]) * au_bord * EVASE)
    out = np.minimum(out, 0.4)
    return -maximum_filter(-out, 3, mode=('wrap', 'nearest')) - AISANCE, cache


def serrer(surfaces, joues, visage_, femme=None):
    """Une barbe ramenée sous le capuchon là où il la couvre, sans ce qu'il cache. femme : l'échelle de sa tête."""
    joues, cache = joues
    size, middle, shift = femme or (np.ones(3), np.zeros(3), np.zeros(3))
    peau_ = tour([s for s in visage_ if s['material'].startswith('derme')], dedans=False)
    peau_ = np.where(np.isfinite(peau_), peau_, 0.0)
    out = []
    for s in surfaces:
        at = s['at'].astype(float)
        libre = (at - middle - shift) / size + middle
        place, r = autour(libre)
        nue, r_ = autour(at)
        goal = np.minimum(r, lu(joues, place))
        goal = np.where(libre[:, 1] > RANGS[0], goal, r) / np.maximum(r, 1e-6)
        plus = np.maximum(goal, np.minimum(1.0, (lu(peau_, nue) + EPAIS_MIN) / np.maximum(r_, 1e-6)))
        axe = np.array([0, 0, AXE])
        flat = (at - axe) * [1, 0, 1] * plus[:, None]
        devant = np.abs(np.arctan2(libre[:, 0], -(libre[:, 2] - AXE)))
        vu = (devant < np.interp(libre[:, 1], RANGS, cache)) & (libre[:, 1] > RANGS[0]) | (libre[:, 1] <= RANGS[0])
        t = s['index'].reshape(-1, 3)
        t = t[vu[t].any(1)]
        if len(t):
            used, index = np.unique(t.ravel(), return_inverse=True)
            out.append(dict(s, at=(flat + axe + at * [0, 1, 0]).astype(np.float32)[used], normal=s['normal'][used], uv=s['uv'][used], index=index.astype(np.uint32)))
    return out


def degager(surfaces, out, k):
    """Écarte les joues du capuchon là où une barbe déjà serrée le touche encore, sans pli : le même pas pour sa doublure et son dehors."""
    from jeu_joueur import FEMME
    size, middle, shift = (np.array(q) for q in FEMME[k])
    loin = np.zeros((len(TOURS), len(RANGS)))
    for famille in FAMILLES.values():
        path = os.path.join(out, 'poils_%s.glb' % famille)
        if not os.path.exists(path):
            sys.exit('%s manque : faire les poils avant les coiffes' % path)
        for nom, s in A.load(path).items():
            if nom.endswith('_cap'):
                if nom.endswith('_f_cap'):
                    s = [dict(q, at=((q['at'] - middle - shift) / size + middle).astype(np.float32)) for q in s]
                loin = np.fmax(loin, tour(s, dedans=False))
    mur = tour(surfaces)
    push = np.where(np.isfinite(mur) & (loin > mur - AISANCE) & (loin < mur + ECART), loin + AISANCE - mur, 0.0)
    print('  joues du capuchon : écartées de %.0f mm au plus' % (push.max() * 1000), flush=True)
    wide = maximum_filter(push, 3, mode=('wrap', 'nearest'))
    push = gaussian_filter(wide, 1.2, mode=('wrap', 'nearest')) * np.clip((RANGS - 1.47) / 0.05, 0, 1)
    done = []
    for s in surfaces:
        at = s['at'].astype(float)
        place, _ = autour(at)
        k = lu(push, place) * ((at[:, 1] > RANGS[0]) & (at[:, 1] < RANGS[-1]))
        a = np.arctan2(at[:, 0], at[:, 2] - AXE)
        done.append(dict(s, at=(at + np.stack([np.sin(a), 0 * a, np.cos(a)], 1) * k[:, None]).astype(np.float32)))
    return done


def coiffe(lots, _, out, modele, k):
    import bpy  # noqa: F401  (mathutils en vient)
    source = os.path.join(lots, 'coiffe_%d' % k)
    p = A.load(source + '.glb')
    rendre(out, modele, {'tete_capuchon': sous_la_gorge(ebarber(degager(ajuste(p['capuchon'], CAPUCHON), out, k))), 'torse_pelerine': enfoncer(ajuste(p['pelerine'], PELERINE)),
                         'sac': ajuste(p['sac'], SAC)}, source, fiche(source, 'dos', 'sac', 'bord'))


def pelerine(lots, _, out, modele, k):
    import bpy  # noqa: F401  (mathutils en vient)
    source = os.path.join(lots, 'pelerine_%d' % k)
    rendre(out, modele, {'torse': enfoncer(ajuste(A.load(source + '.glb')['pelerine'], PELERINE))}, source, fiche(source, 'dos'))


# --- Cheveux et barbes ---------------------------------------------------------------------------

def rayons(surfaces):
    from mathutils.bvhtree import BVHTree
    at, _, _, tris, _ = A._all(surfaces)
    return BVHTree.FromPolygons(at.tolist(), tris.tolist(), all_triangles=True)


class Peau:
    """La peau d'une tête nue, vue de son milieu : à quelle distance elle est dans chaque direction."""

    def __init__(self, surfaces, milieu=(0.0, 1.66, 0.0)):
        import bpy  # noqa: F401
        self.tree, self.milieu = rayons([s for s in surfaces if s['material'].startswith('derme')]), np.array(milieu)

    def rayon(self, way):
        from mathutils import Vector
        q = self.milieu + way * 0.5
        hit, _, _, _ = self.tree.ray_cast(Vector(q), Vector(-way), 0.49)
        return np.nan if hit is None else float(np.linalg.norm(np.array(hit) - self.milieu))


def sur_une_femme(surfaces, homme, femme):
    """Une barbe taillée sur un visage d'homme, posée sur celui d'une femme : chaque point garde sa distance à la peau."""
    out = []
    for s in surfaces:
        spots, place = np.unique(np.round(s['at'] * 1e4).astype(int), axis=0, return_inverse=True)
        off = spots / 1e4 - homme.milieu
        r = np.linalg.norm(off, axis=1)
        way = off / r[:, None]
        gap = np.array([femme.rayon(w) - homme.rayon(w) for w in way])
        known = np.isfinite(gap) & (np.abs(gap) < 0.03)
        tree = cKDTree(way[known])                                              # lissé : ni le nez ni les lèvres ne font de marche
        far, near = tree.query(way, k=min(60, known.sum()))
        w = np.exp(-(far / 0.12) ** 2)
        gap = (gap[known][near] * w).sum(1) / w.sum(1)
        out.append(dict(s, at=(homme.milieu + way * (r + gap)[:, None])[place.ravel()].astype(np.float32)))
    return out


class Plates:
    """Le devant et le dos du plus épais des trois plastrons : jusqu'où aller pour passer par-dessus."""

    def __init__(self, armures):
        self.trees = [rayons(A.load(os.path.join(armures, n.split('-')[0], n + '.glb'))['torse']) for n in ARMURE]

    def dehors(self, x, y, way):
        from mathutils import Vector
        best = 0.0
        for tree in self.trees:
            for dx in (-0.02, 0.0, 0.02):
                hit, _, _, _ = tree.ray_cast(Vector((x + dx, y, 0.6 * way)), Vector((0, 0, -way)), 0.6)
                if hit is not None:
                    best = max(best, hit[2] * way)
        return best


def pend(surfaces, plates):
    """Ce qui pend encore d'une coiffure sous un casque, par-dessus l'armure."""
    out = []
    for s in surfaces:
        t = s['index'].reshape(-1, 3)
        t = t[(s['at'][t][:, :, 1] < PEND).all(1)]
        if len(t):
            used, index = np.unique(t.ravel(), return_inverse=True)
            out.append(dict(s, at=s['at'][used].copy(), normal=s['normal'][used], uv=s['uv'][used], index=index.astype(np.uint32)))
    if not out:
        return None
    at = points(out)
    move = np.zeros(len(at))
    for way in (-1.0, 1.0):                                                      # devant, puis derrière
        for x0, x1 in ((-1, -0.03), (-0.03, 0.03), (0.03, 1)):                       # chaque natte à part
            mine = (at[:, 2] * way > 0.0) & (at[:, 0] > x0) & (at[:, 0] <= x1)
            if mine.sum() < 3:
                continue
            rows = np.arange(at[mine, 1].min() - TRANCHE, PEND + TRANCHE, TRANCHE)
            push = np.zeros(len(rows))
            for i, y in enumerate(rows):
                q = at[mine & (np.abs(at[:, 1] - y) < TRANCHE)]
                if len(q) and y < 1.56:
                    push[i] = max(plates.dehors(float(q[:, 0].mean()), float(y), way) + JEU - float((q[:, 2] * way).min()), 0.0)
            push = gaussian_filter1d(np.maximum.reduce([np.roll(push, j) for j in (-1, 0, 1)]), DOUX, mode='nearest')
            move[mine] = np.interp(at[mine, 1], rows, push) * way
    start = 0
    for s in out:
        s['at'][:, 2] += move[start:start + len(s['at'])]
        start += len(s['at'])
    return out


def poils(lots, armures, out, modele, k):
    import bpy  # noqa: F401  (mathutils en vient)
    source = os.path.join(lots, 'poils_%d' % k)
    p, plates, pieces = A.load(source + '.glb'), Plates(armures), {}
    for nom in STYLES:
        if nom in p:
            pieces['tete_' + nom] = ajuste(p[nom], CHEVEUX, vus=False)
            if nom in PENDENT:
                bout = pend(pieces['tete_' + nom], plates)
                if bout is not None and A.triangles(bout) > MIETTES:
                    pieces['tete_%s_pend' % nom] = bout
    from jeu_joueur import FEMME
    nus = [A.load(os.path.join(lots, 'visage_%d%s.glb' % (k, s)))['tete'] for s in SEXES]
    peaux, joues, femme = [Peau(q) for q in nus], place_des_joues(lots), tuple(np.array(q) for q in FEMME[k])
    for nom in BARBES:
        barbe = ajuste(p[nom], BARBE, vus=False)
        pieces['tete_barbe_' + nom] = barbe
        pieces['tete_barbe_%s_f' % nom] = sur_une_femme(barbe, *peaux)
        if nom in SOUS_CAPUCHON:
            pieces['tete_barbe_%s_cap' % nom] = serrer(barbe, joues, nus[0])
            pieces['tete_barbe_%s_f_cap' % nom] = serrer(pieces['tete_barbe_%s_f' % nom], joues, nus[1], femme)
    for s in SEXES:
        pieces['tete_meches_' + s] = ajuste(p['meches_' + s], MECHES, vus=False)
    if 'tatouage' in p:
        pieces['tete_tatouage'] = ajuste(p['tatouage'], ENCRE, vus=False)
    rendre(out, modele, pieces, source, fiche(source))


# --- Armures et bottes -----------------------------------------------------------------------------

def equipement(_, armures, out, modele, nom, goal):
    source = os.path.join(armures, nom.split('-')[0], nom)
    p = {n: L.shown(q, '') for n, q in A.load(source + '.glb').items() if n in PIECES}
    whole = {n: A._all(q) for n, q in p.items()}
    double = {n + ('_d' if n in PAIRES else ''): q for n, q in whole.items()}               # « _d » : le jeu la dessine deux fois
    tris, _, _ = L.fitted(double, {n: np.zeros(len(q[0]), bool) for n, q in double.items()}, goal)
    rendre(out, modele, {PIECES[n]: L.parted(p[n], whole[n], tris[n + ('_d' if n in PAIRES else '')]) for n in p}, source, fiche(source))


MODELES = {'poils_' + famille: (poils, k_) for k_, famille in FAMILLES.items()}          # d'abord : les capuchons font place aux barbes
for k_, famille in FAMILLES.items():
    for s_ in SEXES:
        MODELES['habit_%s_%s' % (famille, s_)] = (habit, k_, s_)
        MODELES['visage_%s_%s' % (famille, s_)] = (visage, k_, s_)
    MODELES['coiffe_' + famille] = (coiffe, k_)
    MODELES['pelerine_' + famille] = (pelerine, k_)
for nom_, modele_ in ARMURE.items():
    MODELES[modele_] = (equipement, nom_, ARMURES[int(modele_[-1])])
for nom_, modele_ in CHAUSSE.items():
    MODELES[modele_] = (equipement, nom_, BOTTES)

if __name__ == '__main__':
    lots_, armures_, out_ = sys.argv[1:4]
    os.makedirs(out_, exist_ok=True)
    for modele_ in sys.argv[4:] or MODELES:
        faire, *quoi = MODELES[modele_]
        faire(lots_, armures_, out_, modele_, *quoi)
