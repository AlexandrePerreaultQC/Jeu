"""Couronnes de fer du seigneur (13.1) : un cercle forgé et des pointes dressées, sans aucune pierre.

    poser(bag, visage, 'lames')      # 'lames', 'eclats' ou 'soleil'
    p.paint(**matieres())

Une couronne est une entrée de COURONNES : son cercle, puis ses pointes (angle depuis le front,
hauteur, largeur, écart vers le dehors, penché de côté)."""
import math
import random

import numpy as np

import opus_atours as K
import opus_lib as L
import teintes as E

F = np.float32
CERCLE = {'y': 1.700, 'z': 0.012, 'rx': 0.1070, 'rz': 0.1275}      # le tour de tête, à hauteur du front

COURONNES = {
    # Lames droites, hautes et basses tour à tour ; celle du front traverse le cercle et descend entre les sourcils.
    'lames': {
        'bas': -0.028, 'haut': 0.014, 'pointe': (0.038, 0.24), 'tempes': (0.0, 0.16, 1.32), 'epais': 0.0085, 'relief': 0.0050,
        'pointes': [(0.0, 0.272, 0.058, 0.10, 0.0)] + [(s * a, h, w, o, s * p) for s in (1, -1) for a, h, w, o, p in (
            (0.42, 0.150, 0.042, 0.12, 0.02), (0.82, 0.226, 0.052, 0.15, 0.03), (1.24, 0.126, 0.042, 0.17, 0.02), (1.66, 0.190, 0.050, 0.19, 0.0),
            (2.09, 0.104, 0.040, 0.18, -0.02), (2.52, 0.150, 0.046, 0.18, -0.02))] + [(math.pi, 0.110, 0.044, 0.16, 0.0)],
        'retour': 0.10, 'crans': 0.0, 'vrille': 0.0, 'braise': False, 'rivets': 0.0050,
    },
    # Éclats arrachés à la fournaise : rien n'est pareil des deux côtés, le métal rougeoie encore entre les racines.
    'eclats': {
        'bas': -0.026, 'haut': 0.006, 'pointe': (0.026, 0.34), 'tempes': (0.026, 0.24, 1.22), 'epais': 0.0095, 'relief': 0.0050,
        'pointes': [
            (0.06, 0.232, 0.050, 0.06, -0.10), (0.36, 0.300, 0.054, 0.10, 0.10), (0.66, 0.150, 0.040, 0.24, 0.02), (0.96, 0.214, 0.046, 0.16, 0.16), (1.30, 0.120, 0.040, 0.36, -0.06),
            (1.62, 0.176, 0.044, 0.26, 0.10), (1.98, 0.104, 0.038, 0.34, -0.04), (2.34, 0.150, 0.042, 0.26, 0.10), (2.72, 0.098, 0.036, 0.30, 0.0), (3.08, 0.132, 0.042, 0.24, 0.12),
            (-0.26, 0.136, 0.042, 0.16, 0.04), (-0.56, 0.196, 0.048, 0.12, -0.18), (-0.88, 0.112, 0.040, 0.30, 0.06), (-1.20, 0.238, 0.050, 0.18, -0.12), (-1.56, 0.126, 0.040, 0.36, -0.02),
            (-1.90, 0.164, 0.044, 0.24, -0.14), (-2.26, 0.094, 0.036, 0.34, 0.04), (-2.62, 0.142, 0.042, 0.26, -0.08)],
        'retour': 0.22, 'crans': 0.50, 'vrille': 0.7, 'tordu': 0.050, 'braise': False,
    },
    # Éventail de fer : les pointes s'ouvrent en éventail autour du front ; deux joues de fer gardent les tempes.
    'soleil': {
        'bas': -0.026, 'haut': 0.022, 'pointe': (0.030, 0.26), 'tempes': (0.096, 0.30, 1.14), 'epais': 0.0085, 'relief': 0.0050,
        'pointes': [(0.0, 0.286, 0.040, 0.06, 0.0)] + [(s * a, h, w, o, s * p) for s in (1, -1) for a, h, w, o, p in (
            (0.27, 0.200, 0.030, 0.06, 0.09), (0.53, 0.256, 0.037, 0.08, 0.17), (0.80, 0.172, 0.030, 0.12, 0.22), (1.07, 0.222, 0.036, 0.20, 0.22), (1.36, 0.138, 0.030, 0.30, 0.16),
            (1.66, 0.172, 0.034, 0.36, 0.06), (2.00, 0.086, 0.030, 0.30, 0.0), (2.34, 0.104, 0.032, 0.26, -0.03), (2.70, 0.070, 0.028, 0.22, 0.0))] + [(math.pi, 0.092, 0.032, 0.20, 0.0)],
        'retour': 0.0, 'crans': 0.0, 'vrille': 0.0, 'braise': False,
    },
}


def _tour(a, k=1.0, y=0.0):
    return np.array([CERCLE['rx'] * k * math.sin(a), CERCLE['y'] + y, CERCLE['z'] - CERCLE['rz'] * k * math.cos(a)])


def _dehors(a):
    return L.unit(np.array([math.sin(a) / CERCLE['rx'], 0, -math.cos(a) / CERCLE['rz']]))


def pointe(bag, mat, pied, sens, dehors, haut, large, retour=0.0, crans=0.0, vrille=0.0, tordu=0.0, rangs=8, graine=1):
    """Lame de fer à quatre pans, l'arête tournée vers le dehors, évasée à la racine pour se fondre
    dans ses voisines. retour : elle se redresse vers le dedans ; crans : brèches dans les tranchants ;
    tordu : coude de travers, à mi-hauteur."""
    rnd = random.Random(graine)
    body = lambda q: large / 2 * ((1 - q) ** 0.78 * (1 + 0.95 * max(0.0, 1 - q / 0.085) ** 2 + 0.16 * max(0.0, 1 - q / 0.20))) + 0.0007
    rows = [(q, body(q), body(q)) for q in [0.0, 0.028, 0.065, 0.12] + [0.12 + 0.88 * k / rangs for k in range(1, rangs + 1)]]
    if crans:
        out = []
        for k, (q, g, d) in enumerate(rows):
            wob = [1 + 0.11 * rnd.uniform(-1, 1) * (0.1 < q < 0.95) for _ in range(2)]
            out.append((q, g * wob[0], d * wob[1]))
            if 0.10 < q < 0.80 and rnd.random() < crans:      # une brèche : un seul tranchant rentre d'un coup, en biais
                left, q2 = rnd.random() < 0.5, q + 0.45 * 0.88 / rangs
                a, deep = body(q2), 0.60 + 0.14 * rnd.random()
                out.append((q2, a * (1.10 if left else 1.0), a * (1.0 if left else 1.10)))
                out.append((q2 + 0.016, body(q2) * (deep if left else 1.0), body(q2) * (1.0 if left else deep)))
        rows = out
    sens, dehors = L.unit(np.asarray(sens, float)), np.asarray(dehors, float)
    P, G = [], []
    kink = tordu * rnd.uniform(0.6, 1.0) * rnd.choice((-1, 1))
    for q, g, d in rows:
        s = L.unit(np.cross(sens, dehors))
        n = L.unit(np.cross(s, sens))
        c = np.asarray(pied, float) + sens * haut * q - dehors * retour * haut * q * q + s * kink * haut * math.sin(min(q * 1.25, 1.0) * math.pi)
        b = vrille * q
        s, n = s * math.cos(b) + n * math.sin(b), n * math.cos(b) - s * math.sin(b)
        e = 0.42 * body(q) * (1 - 0.35 * max(0.0, 1 - q / 0.085)) + 0.0010 * (1 - q)
        cup = dehors / (2 * 0.112)               # la lame épouse le tour de tête au lieu de dépasser
        P.append([c - s * g - cup * g * g, c + n * e, c + s * d - cup * d * d, c - n * e])
        G.append([1.0, 0.0, 1.0, 0.0])
    P = np.array(P)
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 1], axis=0), axis=1))])
    bag.grid(mat, P, S, np.array([0, 0.25, 0.5, 0.75, 1.0]) * large * 2.2, closed=True, caps=True, grads=np.array(G).ravel())


def cercle(bag, mat, spec, visage, n=64):
    """Le cercle : une arête forgée au milieu ; il descend en pointe entre les sourcils et le long
    des tempes, plaqué sur le visage. Rend les hauteurs de son bord du bas, une par angle."""
    A = np.arange(n) / n * math.tau
    turn = (A + math.pi) % math.tau - math.pi
    deep, wide = spec['pointe']
    fall, narrow, at = spec['tempes']
    low = spec['bas'] - deep * np.clip(1 - np.abs(turn) / wide, 0, 1) ** 0.85 - fall * np.clip(1 - np.abs(np.abs(turn) - at) / narrow, 0, 1) ** 0.80
    e, r = spec['epais'], spec['relief']

    def place(k, y, out):
        """Un point du cercle : le tour de tête, puis la peau du visage sous le bord."""
        q, w = _tour(A[k], 1.0, y), _dehors(A[k])
        under = float(np.clip((spec['bas'] - y) / 0.022, 0, 1))
        if under > 0:
            way = q - (0, q[1], CERCLE['z'])
            skin = visage.f.around(q[1], math.atan2(way[0], -way[2]), (0.0, CERCLE['z']))
            if skin is not None:
                q = q * (1 - under) + (skin + w * (0.0050 if abs(turn[k]) < 0.6 else 0.0085)) * under
        return q + w * out
    rows, grads = [], []
    for part, out, g in ((1.0, -e, 1.0), (1.0, 0.0, 1.0), (0.86, 0.0, 0.40), (0.60, r, 0.95), (0.34, 0.0, 0.40), (0.14, 0.0, 0.40), (0.0, 0.0, 1.0), (0.0, -e, 1.0)):
        rows.append([place(k, low[k] + (spec['haut'] - low[k]) * part, out) for k in range(n)])
        grads.append([g] * n)
    rows = np.array(rows)
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(rows, axis=0), axis=2).mean(1))])
    bag.grid(mat, rows, S, np.linspace(0, 0.75, n + 1), closed=True, grads=np.array(grads).ravel())
    return A, low, place


def poser(bag, visage, quelle='lames', mat='metal_couronne'):
    spec = COURONNES[quelle]
    cercle(bag, mat, spec, visage)
    for k, (a, high, wide, out, lean) in enumerate(spec['pointes']):
        w = _dehors(a)
        side = np.cross((0, 1.0, 0), w)          # vers les angles croissants
        side = side if side @ (_tour(a + 0.1) - _tour(a)) > 0 else -side
        way = L.unit(np.array([0, 1.0, 0]) + w * out + side * lean)
        foot = _tour(a, 1.0, -0.004) + w * 0.0010
        pointe(bag, mat, foot, way, w, high + 0.004, wide, spec['retour'], spec['crans'], spec['vrille'] * (1 if a > 0 else -1), spec.get('tordu', 0.0), graine=k + 3)
        if spec.get('rivets'):
            K.dome(bag, mat, _tour(a, 1.0, -0.013) + w * spec['relief'] * 0.4, w, spec['rivets'] * (0.75 + wide * 6), 0.62, 7, 2)
    if spec['braise']:                           # le fer encore rouge, au fond, entre les racines
        A = np.arange(40) / 40 * math.tau
        rows = np.array([[_tour(a, 0.962, y + 0.010 * math.sin(5 * a) + 0.006 * math.sin(11 * a + 1)) for a in A] for y in (0.044, 0.000)])
        bag.grid('lueur_couronne', rows, np.array([0, 0.044]), np.linspace(0, 0.75, 41), closed=True)


def fer(t, dark=(12, 12, 15), light=(88, 87, 95), worn=(150, 149, 158), seed=8):
    """Fer noir martelé : facettes du marteau, arêtes usées claires, un peu de rouille aux racines."""
    c, h = E.acier(t, dark, light, rust=0.05, seed=seed, polish=0.95, soot=0.30, dents=0.9, rim=False)
    d1, d2, _ = L.pmap(lambda p: L.cells(p * np.array([1, 0.62, 1], F), 62, seed), t.P)
    facet = np.clip((d2 - d1) * 1.6, 0, 1)
    c = c * (0.80 + 0.32 * facet)[:, None]
    n = L.pmap(lambda p: L.gnoise(p * 90, seed + 3), t.P)
    x = np.clip(t.G, 0, 1)
    edge = L.step(0.80, 0.985, x + 0.06 * n)
    c = L.mix(c, worn, edge * 0.62)
    c = L.mix(c, np.asarray(worn, F) * 0.62, L.step(0.10, 0.0, x) * 0.45)
    return c, h + 0.0005 * facet


def matieres():
    return {'metal_couronne': fer, 'lueur_couronne': lambda t: E.fournaise(t, 3, size=16)}
