"""Les habitants qu'Alexandre a choisis, allégés pour le jeu et rangés comme ../gens.py les attend.

python leger.py <dossier des modèles finis> <dossier de sortie> [modèles...]     (pip install meshoptimizer)

pnj_NN.py donne des modèles d'environ 45 000 triangles, faits pour être vus de tout près. Le jeu en
dessine GOAL : toutes les pièces perdent la même finesse, en millimètres, si bien que les étoffes
plates donnent beaucoup de triangles et que les visages, les mains et les perles gardent les leurs.
L'image ne change que sous les ourlets (relit). Ce qui est cousu (épaules, coudes, taille, genoux) ne bouge pas d'un cheveu.
Un membre gauche qui n'est que le reflet du droit n'est pas gardé : le jeu le retourne lui-même."""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import alleger as A  # noqa: E402
import meshoptimizer as mo  # noqa: E402

CHOSEN = ['01-pauvre-1', '01-pauvre-2', '01-pauvre-3', '02-musicien-1', '02-musicien-2', '02-musicien-3',
          '03-habitue-1', '03-habitue-2', '03-habitue-3', '04-fermier-1', '05-artisan-2', '05-artisan-3',
          '06-bourgeois-1', '06-bourgeois-2', '06-bourgeois-3', '07-colporteur-1', '07-colporteur-3',
          '08-marchand-1', '08-marchand-2', '08-marchand-3', '09-milicien-1', '09-milicien-2',
          '10-soldat-1', '10-soldat-3']
TURNED = {              # ce que le jeu tient dans un autre repère que la planche : pièce, son nom dans le jeu, son milieu, ce qui va vers -z, ce qui va vers +y
    '09-milicien-2': ('objet_g', 'ecu', (-0.054, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0)),   # bouclier : dehors, haut (combat_anim.gd, shield_transform)
    '10-soldat-1': ('objet_g', 'ecu', (0.100, 0.045, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, -1.0)),
    '10-soldat-3': ('objet', 'objet', (0.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),          # arbalète : dessus, crosse (combat_anim.gd, STANDING)
}
SPEARS = {              # une lance se tient près du talon, et sa pointe porte à 2 m (loot_view.gd) : de combien allonger la hampe, et du talon à la main (m)
    '09-milicien-1': (0.42, 0.73), '09-milicien-2': (0.50, 0.70),
}
BARE_SHAFT = (0.22, 0.90)               # derrière la main des planches : du bois nu, rien d'autre ne s'étire
GOAL = 28000            # triangles dessinés, les deux côtés du corps et ce que tiennent les mains compris
FINEST, COARSEST = 0.0001, 0.0060       # écarts entre lesquels chercher la finesse commune (m)
TURN, SLIDE = 0.0060, 0.60              # ce que vaut, en mètres, une normale changée de 1 et l'image décalée de 1
FINE = [                # endroits regardés de près, ou qui plient beaucoup : (pièce, bas et haut d'une boîte (m), part de l'écart permis)
    ('tete', ((-0.13, 1.545, -0.30), (0.13, 1.80, 0.06)), 0.45),
    ('poing', ((-9, -9, -9), (9, 9, 9)), 0.70),
    ('torse', ((-9, -9, -9), (9, 0.95, 9)), 0.40),      # les pans d'un manteau et leurs bordures, que les cuisses poussent
]
RIGID = ('tete', 'objet', 'objet_g')    # rien ne s'y découvre en bougeant : ce qui y est caché peut partir
SOFT_NECK = 1.53        # sauf sous cette hauteur, où le cou plie (soft_joints.gd, neck)
SEAM = 0.004            # deux bords plus proches que ça sont cousus (m)
SHOULDER, ELBOW, HIP, KNEE = (0.305, 1.375, 0.0), -0.265, (0.115, 0.82, 0.0), -0.41      # body_parts.gd
AT_REST = {             # où chaque pièce est posée quand le corps se tient droit
    'bras': SHOULDER, 'avant_bras': (SHOULDER[0], SHOULDER[1] + ELBOW, 0.0),
    'cuisse': HIP, 'tibia': (HIP[0], HIP[1] + KNEE, 0.0), 'pied': (HIP[0], HIP[1] + KNEE, 0.0),
    'torse': (0.0, 0.0, 0.0), 'bas': (0.0, 0.0, 0.0),
}
# Pièces gauches, dans l'ordre où l'on décide : (gauche, droite, celle dont elle est le bout). Un bout ne
# part pas seul : le jeu croirait à un membre sans main ou sans pied (body_parts.gd, ENDS).
LEFT = [('bras_g', 'bras_d', None), ('avant_bras_g', 'avant_bras_d', None), ('cuisse_g', 'cuisse_d', None),
        ('tibia_g', 'tibia_d', None), ('poing_g', 'poing', 'avant_bras_g'), ('pied_g', 'pied_d', 'tibia_g')]
SAME, SAME_SPOT, MOST_OTHER, CLOSE = 0.0006, 0.004, 0.01, 16      # reflet : écart (m), écart dans l'image, part de sommets autres, voisins essayés
THIGH = [(0.02, 0.078), (-0.10, 0.074), (-0.22, 0.066), (-0.34, 0.056), (-0.43, 0.050)]  # hauteur sous la hanche, rayon (m)
THIGH_SIDES, THIGH_RINGS = 12, 11
BOTTOM = 'fond_ombre'   # le fond sombre qui ferme une jupe en haut de sa doublure
LINING, LINING_FADE = 0.007, 0.03       # de combien écarter une doublure de son étoffe, et sur quelle distance depuis l'ourlet (m)
TRIMS, TRIM_LIFT, TRIM_FADE = ('_galon', '_ourlet'), 0.0040, (1.08, 0.98)     # bordures cousues sur une étoffe, de combien les écarter là où elle plie (m), et entre quelles hauteurs
HEM_LIGHT, HEM_REACH, HEM_NEAR = 1.60, (0.04, 0.28), 0.05     # clarté peinte sur l'envers à l'ourlet (part de celle de l'endroit : il ne voit jamais le soleil), d'où à où elle s'éteint en remontant, et bande où on la mesure (m)
SLIM, SLIM_LEAST, SLIM_PAST, SLIM_FADE = 0.078, 0.14, 0.03, 0.07        # rayon d'une cuisse sous une jupe ou une tunique, jusqu'où au moins sous la hanche, passé l'ourlet, et le fondu (m)


def times(name, pieces):
    """Combien de fois le jeu dessine cette pièce : un membre droit sans pendant sert aussi à gauche."""
    if name == 'poing':
        return 1 if 'poing_g' in pieces or 'avant_bras_g' in pieces else 2
    if name == 'pied_d':
        return 1 if 'pied_g' in pieces or 'tibia_g' in pieces else 2
    return 2 if name.endswith('_d') and name[:-1] + 'g' not in pieces else 1


def reflected(left, right):
    """Vrai si la pièce gauche est la droite vue dans un miroir : même forme, même place dans l'image."""
    a, b = (np.concatenate([s['at'] for s in q]) for q in (left, right))
    u, v = (np.concatenate([s['uv'] for s in q]) for q in (left, right))
    for p, q, o, w in ((a * (-1, 1, 1), b, u, v), (b * (-1, 1, 1), a, v, u)):
        far, near = cKDTree(q).query(p, k=CLOSE, distance_upper_bound=SAME)
        spot = np.full(far.shape, 9.0)
        found = np.isfinite(far)
        spot[found] = np.abs(w[near[found]] - np.repeat(o[:, None], CLOSE, 1)[found]).max(1)
        if (spot.min(1) > SAME_SPOT).mean() > MOST_OTHER:
            return False
    return True


def bare_thigh(pieces):
    """Une cuisse toute simple, pour qui n'en a pas : sa robe la cache, sauf s'il tombe. Couleur du haut du tibia."""
    top = max(pieces['tibia_d'], key=lambda s: s['at'][s['index'], 1].max())
    spot = top['uv'][np.argmax(top['at'][:, 1])]
    y, r = np.array(THIGH).T
    high = np.linspace(0, 1, THIGH_RINGS) * (len(y) - 1)
    y, r = np.interp(high, np.arange(len(y)), y), np.interp(high, np.arange(len(r)), r)
    turn = np.arange(THIGH_SIDES) / THIGH_SIDES * 2 * np.pi
    out = np.stack([np.sin(turn), np.zeros(THIGH_SIDES), -np.cos(turn)], 1)
    at = (out[None] * r[:, None, None] + np.stack([0 * y, y, 0 * y], 1)[:, None]).reshape(-1, 3)
    i, k = (g.ravel() for g in np.meshgrid(np.arange(THIGH_RINGS - 1), np.arange(THIGH_SIDES), indexing='ij'))
    a, b = i * THIGH_SIDES + k, i * THIGH_SIDES + (k + 1) % THIGH_SIDES
    tris = np.concatenate([np.stack([a, a + THIGH_SIDES, b], 1), np.stack([b, a + THIGH_SIDES, b + THIGH_SIDES], 1)])
    face = np.cross(at[tris[0, 1]] - at[tris[0, 0]], at[tris[0, 2]] - at[tris[0, 0]])
    if face @ np.tile(out, (THIGH_RINGS, 1))[tris[0, 0]] < 0:
        tris = tris[:, ::-1]
    return [dict(material=top['material'], at=at.astype(np.float32), normal=np.tile(out, (THIGH_RINGS, 1)).astype(np.float32),
                 uv=np.tile(spot, (len(at), 1)).astype(np.float32), index=tris.ravel().astype(np.uint32))]


def hem(cloth):
    """Hauteur jusqu'où une jupe couvre toujours les cuisses : devant ou derrière, la plus haute. Ce qui
    pend à la ceinture n'y change rien : on lit le bas du tissu tranche par tranche."""
    ends = []
    for way in (-1, 1):
        side = cloth[(cloth[:, 2] * way > 0.05) & (np.abs(cloth[:, 0]) < 0.18)]
        lane = np.floor(side[:, 0] / 0.03).astype(int)
        low = [side[lane == k, 1].min() for k in np.unique(lane)]
        ends.append(np.percentile(low, 70) if low else HIP[1])
    return max(ends)


def slimmed(pieces):
    """Les cuisses, plus minces là où une jupe les cache : en pleine course, elles n'en ressortent pas."""
    end = HIP[1] - hem(np.concatenate([s['at'] for s in pieces['bas']])) + SLIM_PAST
    end = min(max(end, SLIM_LEAST), -KNEE - SLIM_FADE)
    step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    for name in ('cuisse_d', 'cuisse_g'):
        if name not in pieces:
            continue
        at = np.concatenate([s['at'] for s in pieces[name]])
        widest = np.percentile(np.hypot(at[:, 0], at[:, 2])[(at[:, 1] < 0) & (at[:, 1] > -end)], 98)
        for s in pieces[name]:
            down = -s['at'][:, 1]
            k = step(0, SLIM_FADE, down) * (1 - step(end, end + SLIM_FADE, down))
            thin = (1 - max(1 - SLIM / widest, 0) * k).astype(np.float32)
            s['at'] = s['at'] * np.stack([thin, np.ones_like(thin), thin], 1)
    return pieces


def lined(pieces):
    """La doublure d'une jupe et le fond sombre qui la ferme, un peu plus loin de l'étoffe, sauf à l'ourlet : quand
    le tissu plie, leurs facettes ne tombent pas aux mêmes endroits, et ils ressortaient par petites fentes."""
    for s in pieces['bas']:
        at = s['at']
        if s['material'] == BOTTOM:
            way, away = at * (-1, 0, -1), 1.0
        elif s['material'].endswith('_envers') and 'tablier' not in s['material']:      # un tablier touche la robe
            spot = welded(at)
            tris = s['index'].reshape(-1, 3)
            low = at[s['index'], 1]
            edge = at[rim(at, tris) & (at[:, 1] < (low.min() + low.max()) / 2)]
            way = np.stack([np.bincount(spot, s['normal'][:, k]) for k in range(3)], 1)[spot]
            away = np.clip(cKDTree(edge).query(at)[0] / LINING_FADE, 0, 1)[:, None]
        else:
            continue
        s['at'] = (at + way / np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 0.001) * LINING * away).astype(np.float32)
    return pieces


def raised(pieces):
    """Les bordures cousues, un peu plus épaisses sous la taille et au creux des manches larges : quand l'étoffe plie,
    elle ne ressort pas au travers, et la doublure d'une manche ne mord pas sur sa bordure."""
    for name, surfaces in pieces.items():
        sleeve = name.startswith(('bras', 'avant_bras'))
        if not sleeve and name not in ('torse', 'bas'):
            continue
        for s in surfaces:
            if s['material'].endswith(TRIMS):
                at, spot = s['at'], welded(s['at'])
                way = np.stack([np.bincount(spot, s['normal'][:, k]) for k in range(3)], 1)[spot]
                way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 0.001)
                k = (way * at)[:, [0, 2]].sum(1) < 0 if sleeve else np.clip((at[:, 1] - TRIM_FADE[0]) / (TRIM_FADE[1] - TRIM_FADE[0]), 0, 1)
                s['at'] = (at + way * TRIM_LIFT * k[:, None]).astype(np.float32)
    return pieces


def relit(image, pieces):
    """L'image, où l'envers des jupes s'éclaire près de l'ourlet : toujours à l'ombre dans le jeu, il y paraissait
    noir ; dès qu'un genou soulève l'étoffe, le jour doit y entrer."""
    size = len(image)
    tint = lambda s, tris: np.median(image[tuple(np.clip((s['uv'][tris].mean(1)[:, k] % 1 * size).astype(int), 0, size - 1) for k in (1, 0))].mean(1))
    gain, seen = Image.new('F', (size, size)), Image.new('F', (size, size))
    paint, mark = ImageDraw.Draw(gain), ImageDraw.Draw(seen)
    faces = {s['material'] + '_envers': s for s in pieces['bas']}
    for s in pieces['bas']:
        if s['material'] not in faces:
            continue
        face, at, tris = faces[s['material']], s['at'], s['index'].reshape(-1, 3)
        low, outer = at[s['index'], 1], face['index'].reshape(-1, 3)
        edge = at[rim(at, tris) & (at[:, 1] < (low.min() + low.max()) / 2)]
        far, far_out = (cKDTree(edge).query(q)[0] for q in (at[tris].mean(1), face['at'][outer].mean(1)))
        most = max(HEM_LIGHT * tint(face, outer[far_out < HEM_NEAR]) / tint(s, tris[far < HEM_NEAR]), 1.0)
        t = np.clip((far - HEM_REACH[0]) / (HEM_REACH[1] - HEM_REACH[0]), 0, 1)
        for corners, k in zip(s['uv'][tris] % 1 * size, most + (1 - most) * t * t * (3 - 2 * t)):
            corners = [tuple(c) for c in corners]
            paint.polygon(corners, fill=float(k), outline=float(k), width=5)
            mark.polygon(corners, fill=1.0, outline=1.0, width=5)
    gain, seen = np.asarray(gain), np.asarray(seen)
    soft = gaussian_filter(gain, 6) / np.maximum(gaussian_filter(seen, 6), 1e-4)       # d'un triangle à l'autre, sans marche
    return np.where((seen > 0)[..., None], np.clip(image * soft[..., None], 0, 255), image).astype(np.uint8)


def turned(pieces, piece, name, middle, front, up):
    """Met ce que tient une main dans le repère du jeu (TURNED) : le milieu à l'origine, front vers -z, up vers +y."""
    middle, front, up = (np.array(q, np.float32) for q in (middle, front, up))
    turn = np.stack([np.cross(front, up), up, -front], 1)
    pieces[name] = [dict(s, at=(s['at'] - middle) @ turn, normal=s['normal'] @ turn) for s in pieces.pop(piece)]
    return pieces


def longer(pieces, extra, grip):
    """La lance à la taille de celles du jeu : la hampe nue s'étire, puis l'origine passe où la main la tient pour frapper."""
    spear = [dict(s, at=s['at'] + np.outer(np.interp(s['at'][:, 2], BARE_SHAFT, (0.0, extra)), (0.0, 0.0, 1.0)).astype(np.float32)) for s in pieces['objet']]
    butt = max(s['at'][:, 2].max() for s in spear)
    pieces['objet'] = [dict(s, at=s['at'] - np.array((0.0, 0.0, butt - grip), np.float32)) for s in spear]
    return pieces


def welded(at):
    """Numéro de l'endroit de chaque sommet : une couture de l'image n'ouvre pas la maille."""
    _, spot = np.unique(np.round(at * 1e5).astype(np.int64), axis=0, return_inverse=True)
    return spot.ravel()


def rim(at, tris):
    """Vrai pour les sommets d'un bord ouvert."""
    spot = welded(at)
    edges = np.sort(spot[tris][:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1)
    pairs, count = np.unique(edges, axis=0, return_counts=True)
    alone = np.zeros(spot.max() + 1, bool)
    alone[pairs[count == 1].ravel()] = True
    return alone[spot]


def sewn(pieces):
    """{pièce: sommets d'un bord qui touche celui d'une autre pièce, le corps droit}."""
    edges, spots = {}, []
    for name, (at, _, _, tris, _) in pieces.items():
        edges[name] = rim(at, tris)
        limb, side = (name[:-2], name[-1]) if name[-2:] in ('_d', '_g') else (name, '')
        if limb in AT_REST:
            put = at + np.array(AT_REST[limb], np.float32) * ((-1 if side == 'g' else 1), 1, 1)
            spots.append((name, put))
            if times(name, pieces) == 2:
                spots.append((name, put * (-1, 1, 1)))
    out = {name: np.zeros(len(e), bool) for name, e in edges.items()}
    for name, put in spots:
        others = [q[edges[n]] for n, q in spots if n != name]
        far, _ = cKDTree(np.concatenate(others)).query(put)
        out[name] |= edges[name] & (far < SEAM)
    for name in ('poing', 'poing_g'):       # le poignet, que la manche ou l'avant-bras continue
        if name in out:
            out[name] = edges[name]
    return out


def simpler(name, piece, lock, near):
    """Les triangles d'une pièce, simplifiés sans s'écarter de plus de near (m) de la forme."""
    at, normal, uv, tris, _ = piece
    extra = np.concatenate([normal, uv], 1).astype(np.float32)
    share = np.ones(len(tris))
    for where, (low, high), part in FINE:
        if name.startswith(where):
            share[((at[tris] >= low) & (at[tris] <= high)).all((1, 2))] = part
    spot = welded(at)
    parts = np.unique(share)
    users = np.zeros((spot.max() + 1, len(parts)), bool)
    for k, part in enumerate(parts):
        users[spot[tris[share == part]].ravel(), k] = True
    held = (lock | (users.sum(1) > 1)[spot]).astype(np.uint8)       # rien ne s'ouvre entre deux finesses
    out = []
    for part in parts:
        index = tris[share == part].ravel().astype(np.uint32)
        size = float(np.ptp(at[index], 0).max())            # l'outil ramène la pièce à 1 : les poids suivent
        weights = np.array([TURN / size] * 3 + [SLIDE / size] * 2, np.float32)
        to = np.zeros(len(index), np.uint32)
        n = mo.simplify_with_attributes(to, index, at, extra, weights, vertex_lock=held, target_index_count=3,
                                        target_error=near * part, options=mo.SIMPLIFY_SPARSE | mo.SIMPLIFY_ERROR_ABSOLUTE)
        out.append(to[:n])
    return np.concatenate(out).reshape(-1, 3)


def shown(surfaces, name):
    """La pièce sans les triangles qu'on ne voit d'aucun côté."""
    kept = A.seen(surfaces)
    if name != 'tete':
        return kept
    out = []
    for s in surfaces:                      # le cou plie : on le garde entier
        t = s['index'].reshape(-1, 3)
        same = [k['index'].reshape(-1, 3) for k in kept if k['material'] == s['material']]
        seen = {tuple(q) for k in same for q in k}
        mine = np.array([tuple(q) in seen for q in t]) | (s['at'][t][:, :, 1].min(1) < SOFT_NECK)
        if mine.any():
            out.append(dict(s, index=t[mine].ravel()))
    return out


def fitted(pieces, locks, goal):
    """Les triangles de ces pièces à la finesse commune qui en laisse goal ; leur nombre et l'écart permis (m) avec."""
    def attempt(near):
        out = {name: simpler(name, piece, locks[name], near) for name, piece in pieces.items()}
        return out, sum(len(t) * times(name, pieces) for name, t in out.items())
    low, high = FINEST, COARSEST
    for _ in range(9):
        near = (low * high) ** 0.5
        out, count = attempt(near)
        low, high = (near, high) if count > goal else (low, near)
    if count > goal:
        near = high
        out, count = attempt(near)
    return out, count, near


def parted(surfaces, piece, tris):
    """Ces triangles d'une pièce, rendus à ses surfaces."""
    at, normal, uv, _, owner = piece
    done = []
    for k, s in enumerate(surfaces):
        mine = tris[owner[tris[:, 0]] == k].ravel()
        if len(mine):
            used, index = np.unique(mine, return_inverse=True)
            done.append(dict(material=s['material'], at=at[used], normal=normal[used], uv=uv[used], index=index.astype(np.uint32)))
    return done


def lighten(source, goal=GOAL):
    """Les pièces d'un modèle fini ramenées à goal triangles dessinés ; rend aussi leur nombre et l'écart permis (m)."""
    surfaces = A.load(source)
    for left, right, whole in LEFT:
        if left in surfaces and right in surfaces and whole not in surfaces and reflected(surfaces[left], surfaces[right]):
            del surfaces[left]
    surfaces = raised(lined(slimmed({name: shown(s, name) if name in RIGID else s for name, s in surfaces.items()})))
    pieces = {name: A._all(s) for name, s in surfaces.items()}
    out, count, near = fitted(pieces, sewn(pieces), goal)
    done = {name: parted(surfaces[name], pieces[name], tris) for name, tris in out.items()}
    if 'cuisse_d' not in done:
        done['cuisse_d'] = bare_thigh(surfaces)
        count += 2 * A.triangles(done['cuisse_d'])
    return done, count, near


if __name__ == '__main__':
    source, dest, only = sys.argv[1], sys.argv[2], sys.argv[3:]
    os.makedirs(dest, exist_ok=True)
    for name in only or CHOSEN:
        path = os.path.join(source, name)
        pieces, count, near = lighten(path + '.glb')
        if name in TURNED:
            pieces = turned(pieces, *TURNED[name])
        if name in SPEARS:
            pieces = longer(pieces, *SPEARS[name])
        A.save(os.path.join(dest, name + '.glb'), pieces)
        with Image.open(path + '.png') as image:
            Image.fromarray(relit(np.asarray(image.convert('RGB')), pieces)).save(os.path.join(dest, name + '.png'))
        with open(path + '.json') as f:
            info = json.load(f)
        before, info['triangles'] = info['triangles'], int(count)
        with open(os.path.join(dest, name + '.json'), 'w') as f:
            json.dump(info, f, ensure_ascii=False, indent=1)
        print('%s : %d -> %d triangles, à %.2f mm près ; à gauche : %s' % (
            name, before, count, near * 1000, ' '.join(n for n, _, _ in LEFT if n in pieces) or 'rien'), flush=True)
