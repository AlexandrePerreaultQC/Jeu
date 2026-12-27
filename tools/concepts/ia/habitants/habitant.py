"""Atelier d'un habitant : monte tête, mains, vêtements et accessoires sur les os du jeu, peint le
tout dans une seule image et écrit la pose des photos.

Une pièce du jeu = une liste d'objets dans self.pieces, dans le repère de son os :
torse, bas, tete (repère du modèle) ; bras_d, avant_bras_d (épaule, coude) ; poing, poing_g
(poignée) ; cuisse_d (hanche), tibia_d et pied_d (genou) ; objet, objet_g (ce qu'il tient).
Les pièces de gauche sont les miroirs de celles de droite, sauf si on les donne à part."""
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, '../../../..'))
sys.path[:0] = [os.path.join(GAME, 'tools/blender'), os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), 'troll'), HERE]
import bpy  # noqa: F401  (avant tout le reste : bmesh en dépend)
import numpy as np

import anatomie as A
import etoffe as E
import forme
import matieres as Mt
import opus_anatomie as OA
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import opus_peinture as T
import peinture as P
import poils as H
import visage as V

F = np.float32
EL, KN, AN = -0.265, -0.41, -0.335

# Pose au repos du jeu (body_motion.gd, HAND et IDLE) ; mains, coudes, pieds : [gauche, droite].
REST = {
    'mains': [[-0.375, 0.885, -0.07], [0.375, 0.885, -0.07]],
    'coudes': [[-0.45, -0.25, 1.0], [0.45, -0.25, 1.0]],
    'pieds': [[-0.145, 0, -0.05], [0.150, 0, 0.07]],
    'pointes': [[0, 0.14, 0], [0, -0.28, 0]],
    'arme': [0, 0.12, -0.99],
}
WEIGHTS = {'visage': 1.0}


def ellipse(y, rx, rz, n=40, cx=0.0, cz=0.0):
    a = np.arange(n) / n * math.tau
    return np.stack([cx + rx * np.sin(a), np.full(n, y), cz - rz * np.cos(a)], 1)


def cut(field, center, r, side, slack=0.0):
    """Coupe un membre à une articulation : side 1 garde ce qui est sous l'articulation, -1 ce qui est au-dessus ; le bout est
    une boule de rayon r autour de l'os, pour plier sans trou."""
    f = field.copy()
    c = np.asarray(center, F)

    def d(X, Y, Z):
        plane = (Y - c[1]) * F(side) - F(slack)
        ball = np.sqrt((X - c[0]) ** 2 + (Y - c[1]) ** 2 + (Z - c[2]) ** 2) - F(r)
        return np.minimum(plane, ball)
    lo, hi = [a[0] for a in f.ax], [a[-1] for a in f.ax]
    f.shape(d, lo, hi, 0.004, 'keep')
    return f


class Habitant:
    def __init__(self, nom, build=None, face=None, tone='clair', seed=1, draft=False, head=None):
        forme.clear()
        L.FIELDS.clear()
        L.PLACES.clear()
        self.nom, self.tone, self.seed, self.draft = nom, tone, seed, draft
        self.b = A.shape(build)
        self.step = 1.5 if draft else 1.0
        self.pieces = {k: [] for k in ('torse', 'tete', 'bas', 'bras_d', 'avant_bras_d', 'poing', 'cuisse_d', 'tibia_d', 'pied_d')}
        self.recipes, self.swatches, self.shadows = {}, {}, {}
        self.dense = {}                       # finesse par matière (1 : la moyenne)
        self.table = A.torso_table(self.b)
        self.pose = json.loads(json.dumps(REST))
        self.face = dict(face or {})
        self.head = V.Head(self.face, step=0.0014 * self.step, **(head or {}))
        self._body = None
        self.t0 = time.time()

    # --- mannequin

    def body(self, **more):
        """Volume du corps, pour y poser vêtements et accessoires."""
        return A.torso(self.b, **more)

    def collider(self, thigh=0.0, **more):
        """Mannequin des simulations ; thigh : cuisses épaissies (m) par ce qu'elles portent."""
        b = dict(self.b)
        if thigh:
            b['limb'] = b['limb'] * (1 + thigh / 0.085)
        return E.collider(A.torso(b, **more), 5200)

    def envelope(self, cloths=(), fields=(), lo=(-0.40, 0.42, -0.36), hi=(0.40, 1.56, 0.34), step=0.0055):
        """Volume de tout ce qui est déjà porté : les accessoires s'y appuient."""
        f = L.Field(L.ticks(lo[0], hi[0], step), L.ticks(lo[1], hi[1], step), L.ticks(lo[2], hi[2], step))
        A.loft(f, self.table)
        for other in fields:
            g = np.meshgrid(*f.ax, indexing='ij')
            f.d = np.minimum(f.d, other.value(np.stack([a.ravel() for a in g], 1)).reshape(f.d.shape))
        for c in cloths:
            p = c.P.reshape(-1, 3)
            w = f.window(p.min(0) - 0.05, p.max(0) + 0.05)
            if w is None:
                continue
            sl = w[0]
            X, Y, Z = np.meshgrid(f.ax[0][sl[0]], f.ax[1][sl[1]], f.ax[2][sl[2]], indexing='ij')
            q = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).astype(np.float64)
            d, i = c.tree.query(q, distance_upper_bound=0.05, workers=4)
            ok = np.isfinite(d)
            s = np.full(len(q), 0.05, F)
            v = ((q[ok] - p[i[ok]]) * c.N.reshape(-1, 3)[i[ok]]).sum(1)
            s[ok] = np.where(v >= 0, d[ok], -np.minimum(d[ok], 0.03))
            f.d[sl] = np.minimum(f.d[sl], s.reshape(X.shape))
        return f

    # --- peau

    def visage(self, tris=5600, hide=None, neck=1.400, eyes=None, look=(0.0, -0.02), **skin):
        """La tête nue et les yeux. hide(points) : parties couvertes, à retirer."""
        h = self.head
        f = h.field

        def weight(v):
            x, y, z = h.local(v)
            e = h.eye_shape
            w = np.full(len(v), 1.0)
            front = z > 30
            w = np.where(front, 0.62, w)
            w = np.where(np.hypot(np.abs(x) - 71, y + 6) < 40, np.where(np.abs(x) > 60, 0.45, w), w)
            w = np.where(front & (np.hypot(x, (y + 40) * 1.0) < 24), 0.34, w)
            w = np.where(front & (np.hypot(x * 0.8, y - h.mouth[1]) < 25), 0.32, w)
            return np.where(front & (np.hypot(np.abs(x) - e['ex'], y * 1.3) < 21), 0.16, w)
        ob = f.object('visage', 'derme_visage', int(tris * (0.7 if self.draft else 1)), weight, 0.004)
        L.cull(ob, lambda v: (v[:, 1] < neck) | (np.asarray(hide(v), bool) if hide is not None else False))
        bag = L.Kitbag()
        for k, (o, r) in enumerate(h.eyes):
            # le regard : un peu vers l'avant, les deux yeux ensemble
            g = np.array([look[0], look[1], -1.0])
            OA.eyeball(bag, 'oeil', o, h.hd.R @ g, r, 8, 18)
        self.pieces['tete'] += [ob] + bag.objects('yeux', 70)
        age = h.face['age']
        self.recipes['derme_visage'] = lambda t: Mt.face(t, h, self.tone, self.seed, **skin)
        self.recipes['oeil'] = Mt.eye(**(eyes or {}))
        self.dense.update({'derme_visage': 1.0, 'oeil': 3.2})
        self.skin = {k: skin[k] for k in ('red', 'dirt', 'freckles', 'spots', 'base') if k in skin}
        self.skin['age'] = age
        return ob

    def hands(self, right='poing', left=None, bar=0.0165, bar_left=0.0165, size=1.0, bulk=1.0, tris=1500, stain=None, **skin):
        """Mains. right, left : gestes de anatomie.GESTURES. stain(t, c, h) : taches de métier."""
        age = self.head.face['age']
        size = size * (0.90 if self.b['sex'] == 'f' else 1.0) * self.b['hand']
        bulk = bulk * (0.90 if self.b['sex'] == 'f' else 1.0)
        opts = {**self.skin, 'veins': max(age - 0.4, 0) * 0.9, **skin}

        def build(gesture, name, r):
            f, marks = A.hand(gesture, r, size, bulk, age, 0.00115 * self.step)
            ob = f.object('main_' + name, 'derme_main_' + name, tris)
            base = opts.get('base') or Mt.TONES[self.tone]
            self.recipes['derme_main_' + name] = lambda t: self._hand(t, marks, opts, base, stain)
            self.dense['derme_main_' + name] = 1.55
            return ob
        self.pieces['poing'].append(build(right, 'droite', bar))
        if left is not None and (left != right or bar_left != bar):
            ob = build(left, 'gauche', bar_left)
            v = L.points(ob).copy()
            v[:, 0] *= -1
            L.set_points(ob, v)
            ob.data.flip_normals()
            n = np.empty(len(ob.data.loops) * 3, F)
            ob.data.attributes['wn'].data.foreach_get('vector', n)
            n = n.reshape(-1, 3)
            n[:, 0] *= -1
            ob.data.attributes['wn'].data.foreach_set('vector', n.ravel())
            L.FIELDS[ob.name] = Flipped(L.FIELDS[ob.name])
            rec = self.recipes['derme_main_gauche']
            self.recipes['derme_main_gauche'] = lambda t: rec(_flip(t))
            self.pieces['poing_g'] = [ob]

    def _hand(self, t, marks, opts, base, stain):
        c, h = Mt.skin(t, self.tone, seed=self.seed + 3, **opts)
        blush, deep = np.asarray(base[2], F), np.asarray(base[3], F)
        for q, out, r in marks['knuckles']:
            d = np.linalg.norm(t.P - np.asarray(q, F), axis=1)
            c = L.mix(c, blush, L.step(r * 1.7, r * 0.2, d) * 0.34)
        for q, way, up, r in marks['nails']:
            d = t.P - np.asarray(q, F)
            side = np.cross(way, up).astype(F)
            a, b = (d @ np.asarray(way, F)) / r, (d @ side) / (r * 0.74)
            e = np.maximum(np.abs(b), np.abs((a - 0.25) / 0.86)) * 0.55 + np.hypot(b, (a - 0.25) / 0.86) * 0.45
            top = (t.N @ np.asarray(up, F)) > 0.10
            on = L.step(0.98, 0.84, e) * top * (np.abs(d @ np.asarray(up, F)) < r * 0.8)
            dirt = opts.get('dirt', 0.0)
            nail = L.mix(np.minimum(np.asarray(base[0], F) * 1.04 + 6, 255), blush, 0.30)
            c = L.mix(c, nail, on * 0.85)
            c = L.mix(c, np.minimum(nail * 1.12 + 10, 255), on * L.step(0.72, 0.95, a) * 0.7)
            rim = np.exp(-(((e - 0.95) / 0.10) ** 2)) * top * (np.abs(d @ np.asarray(up, F)) < r * 0.8)
            c = L.mix(c, L.mix(deep, (44, 34, 28), dirt), rim * (0.45 + 0.45 * dirt))
            h = h + 0.0002 * on
        if stain is not None:
            c, h = stain(t, c, h)
        return c, h

    def _limb_skin(self, name, **more):
        opts = {**self.skin, 'red': 0.35, **more}
        self.recipes[name] = lambda t: Mt.skin(t, self.tone, seed=self.seed + 5, **opts)

    def forearms(self, tris=700, stain=None, hairy=0.0, upper=False):
        """Avant-bras nus (manches retroussées) ; upper : bras nus aussi."""
        f = A.arm(self.b, 0.0026 * self.step)
        low = cut(f, (0, EL, 0.004), 0.040 * self.b['limb'], 1, 0.0)
        ob = low.object('avant_bras_nu', 'derme_bras', tris)
        self.pieces['avant_bras_d'] += P.shift([ob], (0, -EL, 0))
        if upper:
            top = cut(f, (0, EL, 0.004), 0.040 * self.b['limb'], -1, 0.0)
            self.pieces['bras_d'].append(top.object('bras_nu', 'derme_bras', tris))
        self._limb_skin('derme_bras', hairy=hairy, veins=0.35 * self.b['muscle'])
        if stain is not None:
            base = self.recipes['derme_bras']
            self.recipes['derme_bras'] = lambda t: stain(t, *base(t))
        self.dense['derme_bras'] = 1.1

    def legs(self, thigh=False, feet=True, tris=(700, 800, 900), dirt=0.6, **skin):
        """Jambes nues : tibia, pied, et cuisse si thigh."""
        f = A.leg(self.b, 0.0030 * self.step, foot_=False)
        r = 0.050 * self.b['limb']
        if thigh:
            self.pieces['cuisse_d'].append(cut(f, (0, KN, 0), r, -1).object('cuisse_nue', 'derme_jambe', tris[0]))
        shin = cut(cut(f, (0, KN, 0), r, 1), (0, KN + AN, 0.0), 0.036, -1, 0.004)
        self.pieces['tibia_d'] += P.shift([shin.object('tibia_nu', 'derme_jambe', tris[1])], (0, -KN, 0))
        self._limb_skin('derme_jambe', dirt=dirt * 0.5, **skin)
        if feet:
            s = 0.0021 * self.step
            g = L.Field(L.ticks(-0.075, 0.075, s), L.ticks(AN - 0.085, AN + 0.055, s), L.ticks(-0.215, 0.075, s))
            g.ell((0, AN, 0.012), (0.034, 0.045, 0.036), 0.01)
            marks = A.bare_foot(g, (0, AN, 0), self.b['limb'] * (0.93 if self.b['sex'] == 'f' else 1.0))
            ob = g.object('pied_nu', 'derme_pied', tris[2])
            self.pieces['pied_d'].append(ob)
            base = Mt.TONES[self.tone]

            def paint(t):
                c, h = Mt.skin(t, self.tone, self.skin['age'], self.seed + 6, red=0.5, dirt=dirt, veins=0.5)
                for q, r_ in marks:
                    d = np.linalg.norm((t.P - np.asarray(q, F)) / np.array([0.72, 1.0, 0.95], F), axis=1)
                    on = L.step(r_ * 0.86, r_ * 0.66, d) * (t.N[:, 1] > 0.2)
                    c = L.mix(c, np.asarray(base[0], F) * 1.02, on * 0.7)
                    c = L.mix(c, (60, 44, 36), np.exp(-(((d - r_ * 0.84) / (r_ * 0.14)) ** 2)) * (t.N[:, 1] > 0.1) * 0.6)
                w = L.step(0.045, 0.0, t.P[:, 1] - (AN - A.SOLE) + 0.02 * Mt.noise(t, 30, 3, 5))
                return L.mix(c, (96, 80, 62), w * dirt * 0.8), h
            self.recipes['derme_pied'] = paint
            self.dense['derme_pied'] = 1.2

    # --- vêtements

    def sleeves(self, cloth, mat, tris=(850, 900), to_wrist=True, name='manche', cap=0.70, lift=0.0026):
        """Range une manche simulée (repère de l'épaule) sur bras et avant-bras."""
        e = cloth.row(EL)
        dx = self.b['inset']
        top = ((-dx, 0.0, 0.0), cap) if cap else None
        swell = np.zeros(len(cloth.P))
        self.pieces['bras_d'] += cloth.object(name + '_haut', mat, tris[0], rows=(0, e + 1), top=top, bottom=((0, EL, 0.004), 0.8))
        if to_wrist:
            self.pieces['avant_bras_d'] += P.shift(cloth.object(name + '_bas', mat, tris[1], rows=(e, 9999), top=((0, EL, 0.004), 0.8), hem=0.018), (0, -EL, 0))
        return swell

    def trousers(self, cloth, mat, tris=(800, 800), name='braie', cap=0.5):
        """Range une jambe de pantalon simulée (repère de la hanche) sur cuisse et tibia."""
        k = cloth.row(KN)
        self.pieces['cuisse_d'] += cloth.object(name + '_haut', mat, tris[0], rows=(0, k + 1), top=((0, 0, 0), cap) if cap else None, bottom=((0, KN, 0), 0.8))
        self.pieces['tibia_d'] += P.shift(cloth.object(name + '_bas', mat, tris[1], rows=(k, 9999), top=((0, KN, 0), 0.8), hem=0.014), (0, -KN, 0))

    def garment(self, cloth, mat, tris=(2600, 2600), waist=0.945, name='tunique', hem=0.03, back=0.0, lining=None, neck=0.012):
        """Range une tunique sur buste et bassin, de part et d'autre de la taille."""
        w = cloth.row(waist)
        n = len(cloth.P)
        if w <= 1:
            self.pieces['bas'] += cloth.object(name + '_jupe', mat, tris[1], hem=hem)
        elif w >= n - 2:
            self.pieces['torse'] += cloth.object(name + '_buste', mat, tris[0], hem=hem)
        else:
            self.pieces['torse'] += cloth.object(name + '_buste', mat, tris[0], rows=(0, w + 2))
            self.pieces['bas'] += cloth.object(name + '_jupe', mat, tris[1], rows=(w - 2, n - 1), hem=hem)

    def limb_cloth(self, kind, radii, fabric='laine', to=None, ease=0.14, stretch=1.16, slide=0.7, seed=1, extra=(), m=52, points=None, body=True, **more):
        """Manche ('bras') ou jambe ('jambe') de tissu simulée ; radii : du haut vers le bas ;
        to : hauteur du bas, dans le repère de l'os (m)."""
        dx = self.b['inset']
        if kind == 'bras':
            to = to if to is not None else -0.462
            pts = [(-dx * 1.45, 0.045, 0.0), (-dx, -0.005, 0.0), (-dx * 0.55, -0.13, 0.003), (0, EL, 0.004), (0, -0.36, -0.008), (0, -0.462, -0.023)]
            full = A.arm(self.b, 0.004)
        else:
            to = to if to is not None else -0.70
            pts = [(0, 0.015, 0.0), (0.003, -0.20, 0.0), (0, KN, 0.0), (0, -0.60, 0.010), (0, -0.76, 0.012)]
            full = A.leg(self.b, 0.005, foot_=False)
        axis = L.spline(points or pts, 80)
        axis = axis[axis[:, 1] >= to - 1e-6]
        return E.limb_garment(axis[np.linspace(0, len(axis) - 1, 14).astype(int)], radii, E.collider(full, 2600), m=m, ease=ease, stretch=stretch, slide=slide, fabric=fabric, seed=seed, extra=extra, **more)

    # --- accessoires

    def belt(self, env, y, width, mat='cuir_ceinture', piece='torse', thick=0.0055, tilt=0.0, buckle=None, n=52, lift=0.002, sway=None):
        """Ceinture qui serre ce qui est porté. Rend les repères de opus_atours.strap."""
        bag = L.Kitbag()
        line = K.smooth_line(K.ring(env, y, 40, tilt=tilt, sway=sway), 4, True)
        info = K.strap(bag, mat, env, line, width, thick, lift, n, closed=True, smooth=6)
        self.pieces[piece] += bag.objects('ceinture_%s_%d' % (mat, int(y * 1000)), 50)
        if buckle:
            bag = L.Kitbag()
            i = int(np.argmin(info[0][:, 2] + np.abs(info[0][:, 0] - buckle.get('x', 0.0)) * 2))
            K.buckle(bag, buckle['mat'], info[0][i] + info[1][i] * 0.002, info[1][i], info[2][i], width * 1.15, width * 1.30, buckle.get('r', 0.0032))
            self.pieces[piece] += bag.objects('boucle_%d' % int(y * 1000), 50)
        return info

    def add(self, piece, bag, name, angle=50):
        """Ajoute un sac de pièces paramétrées (opus_lib.Kitbag)."""
        obs = bag.objects(name, angle)
        self.pieces.setdefault(piece, []).extend(obs)
        return obs

    # --- fin

    def finish(self, out, titre, texte, tete=(0.0, 1.655, -0.02), rayon=0.205, tour=0.0, size=None, **more):
        pieces = {k: v for k, v in self.pieces.items() if v}
        for name in ('bras', 'avant_bras', 'cuisse', 'tibia', 'pied'):
            if name + '_d' in pieces and name + '_g' not in pieces:
                pieces[name + '_g'] = P.mirror(pieces[name + '_d'])
        if 'poing' in pieces and 'poing_g' not in pieces:
            pieces['poing_g'] = P.mirror(pieces['poing'])
        s, hip = A.SHOULDER, A.HIP
        rest = {'torse': (0, (0, 0, 0)), 'tete': (0, (0, 0, 0)), 'bas': (0, (0, 0, 0))}
        for side, sx in (('d', 1), ('g', -1)):
            rest['bras_' + side] = (1 if sx > 0 else 2, (sx * s[0], s[1], 0))
            rest['avant_bras_' + side] = (1 if sx > 0 else 2, (sx * s[0], s[1] + EL, 0))
            rest['cuisse_' + side] = (0, (sx * hip[0], hip[1], 0))
            rest['tibia_' + side] = (0, (sx * hip[0], hip[1] + KN, 0))
            rest['pied_' + side] = (0, (sx * hip[0], hip[1] + KN, 0))
        dense = self.dense

        def density(ob, p):
            mat = ob.material_slots[0].material.name
            k = float(dense.get(mat, 1.0))
            w = np.full(len(p), k, F)
            if ob.name.startswith('visage'):
                x, y, z = self.head.local(p)
                on = L.step(18, 52, z) * L.step(-128, -112, y) * L.step(82, 60, y)
                ear = L.step(44, 30, np.hypot(y + 6, z + 14)) * (np.abs(x) > 58)
                w = k * (0.85 + 1.75 * on + 0.75 * ear * (1 - on)).astype(F)
            return w

        def regions(ob, c):
            if ob.name.startswith('visage'):
                x, y, z = self.head.local(c)
                return np.where((z > 34) & (y > -124) & (y < 78), 1, np.where((np.abs(x) > 63) & (np.hypot(y + 6, z + 14) < 42), 2, 0))
            return np.zeros(len(c), int)
        size = size or (1024 if self.draft else 2048)
        counts = P.finish(pieces, out, self.recipes, self.swatches, size=size, samples=8 if self.draft else 20, density=density, regions=regions, shadows=self.shadows, rest=rest, **more)
        info = {'nom': self.nom, 'titre': titre, 'texte': texte, 'pose': self.pose, 'tete': list(tete), 'rayon': rayon, 'tour': tour, 'triangles': int(sum(counts.values()))}
        with open(out + '.json', 'w') as f:
            json.dump(info, f, ensure_ascii=False, indent=1)
        print('FINI %s en %.0f s' % (out, time.time() - self.t0), flush=True)
        return counts


class Flipped:
    """Un volume lu en miroir (main gauche)."""

    def __init__(self, field):
        self.field, self.ax = field, field.ax

    def _q(self, Q):
        return np.asarray(Q, F) * np.array([-1, 1, 1], F)

    def value(self, Q):
        return self.field.value(self._q(Q))

    def normal(self, Q, e=0.005):
        return self.field.normal(self._q(Q), e) * np.array([-1, 1, 1], F)

    def curvature(self, Q, e=0.005):
        return self.field.curvature(self._q(Q), e)


def _flip(t):
    """Les mêmes points de texture, vus dans le miroir."""
    m = np.array([-1, 1, 1], F)
    other = T.Texels(**t.__dict__)
    other.P, other.N, other.F = t.P * m, t.N * m, t.F * m
    return other
