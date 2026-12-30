"""Ce que partagent les monstres des grottes (PNJ 32 à 34) : leurs os, lus dans cave_beast_view.gd, et
la sortie en pièces articulées. Repère : mètres avant l'échelle « size » du jeu, -z devant."""
import os
import re
import time

import numpy as np

import atelier as At
from atelier import F, L

ALIAS = {'tete': 'corps'}                                       # la tête fait partie du corps


def mesures(name):
    """Constante WING ou SPIDER de cave_beast_view.gd : la seule source des articulations."""
    source = open(os.path.join(At.GAME, 'src/view/cave_beast_view.gd'), encoding='utf-8').read()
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
        self.size, self.deep = float(s['size']), .36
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
        self.start = time.time()

    def bone(self, piece):
        return super().bone(ALIAS.get(piece, piece))

    def stance(self):
        """À la taille du jeu. L'araignée, sur ses huit pattes, pliées comme _step et _bend de cave_beast_view.gd."""
        size = np.diag([self.size, self.size, self.size, 1.0])
        out = [(piece, name, size @ at) for piece, name, at in super().stance() if not piece.startswith('patte')]
        if 'patte' not in self.bones:
            return out
        w, up = self.sizes, np.array([0, 1.0, 0])
        for row, (hip, yaw, reach, long) in enumerate(zip(w['hips'], w['yaw'], w['reach'], w['size'])):
            for end, side in (('d', 1.0), ('g', -1.0)):
                a, c, foot = (v * long for v in w['bones'])
                hip_, way = hip * [side, 1, 1], np.array([np.cos(yaw) * side, 0, -np.sin(yaw)])
                tip = hip_ * [1, 0, 1] + way * reach
                ankle = tip + L.unit(up * np.sqrt(max(foot ** 2 - w['lean'] ** 2, .0001)) - way * w['lean']) * foot
                far = np.clip(np.linalg.norm(ankle - hip_), abs(a - c) + .01, a + c - .004)
                to = L.unit(ankle - hip_)
                pole = L.unit(up - to * (to @ up))
                open_ = np.arccos(np.clip((a * a + far * far - c * c) / (2 * a * far), -1, 1))
                thigh, z = to * np.cos(open_) + pole * np.sin(open_), np.cross(to, pole)
                knee = hip_ + thigh * a
                for piece, at, along in (('patte', hip_, thigh), ('patte_bas', knee, L.unit(ankle - knee)), ('patte_pied', ankle, L.unit(tip - ankle))):
                    M = np.eye(4)
                    M[:3, :3], M[:3, 3] = np.stack([along, np.cross(z, along), z], 1) * long, at
                    out.append((piece, '%s_%s%d' % (piece, end, row + 1), size @ M))
        return out

    def put(self, piece, ob, recipe=None, weight=None):
        return super().put(ALIAS.get(piece, piece), ob, recipe, weight)

    def lamp(self, piece, at, color, energy=1.0, reach=2.0):
        super().lamp(ALIAS.get(piece, piece), at, color, energy, reach)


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
