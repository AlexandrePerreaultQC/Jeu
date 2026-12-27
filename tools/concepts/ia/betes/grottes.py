"""Ce que partagent les monstres des grottes (PNJ 32 à 34) : leurs os, lus dans vue_grottes.gd, et
la sortie en pièces articulées. Repère : mètres avant l'échelle « size » du jeu, -z devant."""
import json
import os
import re
import time

import numpy as np

import atelier as At
from atelier import F, L

ALIAS = {'tete': 'corps'}                                       # la tête fait partie du corps


def mesures(name):
    """Constante WING ou SPIDER de vue_grottes.gd : la seule source des articulations."""
    source = open(os.path.join(At.HERE, 'vue_grottes.gd'), encoding='utf-8').read()
    start = source.index('const %s := {' % name) + len('const %s := ' % name)
    block = re.sub(r'#.*', '', source[start:source.index('\n}', start) + 2])
    return eval(block, {'Vector3': lambda *c: np.array(c, float)})


MIRROR = np.array([-1.0, 1.0, 1.0])


class Grotte(At.Bete):
    """Un monstre des grottes. Au repos, tous les angles sont nuls : ailes à plat, pattes tendues
    vers la droite."""

    def __init__(self, kind, folder):
        At.forme.clear()
        L.FIELDS.clear()
        L.PLACES.clear()
        s = At.shapes()[kind]
        self.kind, self.folder, self.family, self.s = kind, folder, 'monstres', s
        self.model, self.size, self.deep = s['model'], float(s['size']), .36
        eye = np.eye(3)
        self.bones = {'corps': (eye, np.zeros(3))}
        if s['form'] == 'bat':
            w = mesures('WING')
            for end, m in (('d', np.ones(3)), ('g', MIRROR)):
                self.bones['aile_' + end] = (eye, w['shoulder'] * m)
                self.bones['main_' + end] = (eye, (w['shoulder'] + w['wrist']) * m)
        else:
            w = mesures('SPIDER')
            a, c, _ = w['bones']
            self.bones.update(ventre=(eye, w['belly']), patte=(eye, np.zeros(3)), patte_bas=(eye, np.array([a, 0, 0])), patte_pied=(eye, np.array([a + c, 0, 0])))
        self.sizes = w
        self.pieces, self.recipes, self.swatches, self.shadows, self.lamps, self.weights = {}, {}, {}, {}, [], {}
        self.view = None
        self.start = time.time()

    def bone(self, piece):
        return super().bone(ALIAS.get(piece, piece))

    def put(self, piece, ob, recipe=None, weight=None):
        return super().put(ALIAS.get(piece, piece), ob, recipe, weight)

    def lamp(self, piece, at, color, energy=1.0, reach=2.0):
        super().lamp(ALIAS.get(piece, piece), at, color, energy, reach)

    def frame(self, at, radius):
        """Cadrage du gros plan : centre (repère de la bête) et rayon."""
        self.view = [round(float(v), 3) for v in at] + [radius]

    def finish(self, **more):
        self.pieces = {'%s_%s' % (self.model, p): obs for p, obs in self.pieces.items() if obs}
        out = super().finish(**more)
        if self.view:
            json.dump(self.view, open(os.path.join(self.folder, 'cadre.json'), 'w'))
        return out


def deux_faces(bag, mat, P, S, V, thick=.003):
    """Membrane mince vue des deux côtés : P (n, m, 3), S (n, m), V (m,). À ranger avec fix=False.
    Les deux faces se rejoignent sur les bords."""
    P = np.asarray(P, float)
    a, c = (np.minimum(np.arange(k), np.arange(k)[::-1]) for k in P.shape[:2])
    thick = thick * np.minimum(np.minimum(a[:, None], c[None]), 1)[..., None]
    n = L.unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)) + 1e-9)
    up = n if n[..., 1].mean() > 0 else -n
    side = np.cross(P[1] - P[0], np.gradient(P[0], axis=0))
    way = 1 if (side * up[0]).sum() > 0 else -1
    for face in (1, -1):
        Q = P + up * thick * .5 * face
        if face * way > 0:
            bag.nappe(mat, Q, S, V)
        else:
            bag.nappe(mat, Q[:, ::-1], S[:, ::-1], np.asarray(V)[::-1])
