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
from scipy.spatial import cKDTree

import anatomie as A
import chaussures as C
import coutures as Co
import etoffe as E
import forme
import maille
import matieres as Mt
import opus_anatomie as OA
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import opus_peinture as T
import peinture as P
import poils as H
import visage as V

_carve = L.Field.object


def _carved(self, *args, **more):
    """Toute sculpture passe par la réparation des éclats (maille.flatten)."""
    ob = _carve(self, *args, **more)
    maille.flatten(ob, self)
    return ob


L.Field.object = _carved

F = np.float32
NAPE = (0.080, 0.030)  # un cou trop large pour l'encolure s'affine entre ces deux hauteurs au-dessus d'elle (m)
NAPE_SOFT = 0.004  # douceur du passage (m)
EL, KN, AN = -0.265, -0.41, -0.335
ON_ANKLE = (np.array([0.001, KN + AN, 0.012]), 0.996, 0.85)   # où se ferme le bout d'un bas (etoffe.object, bottom)

# Pose au repos du jeu (body_motion.gd, HAND et IDLE) ; mains, coudes, pieds : [gauche, droite].
REST = {
    'mains': [[-0.375, 0.885, -0.07], [0.375, 0.885, -0.07]],
    'coudes': [[-0.45, -0.25, 1.0], [0.45, -0.25, 1.0]],
    'pieds': [[-0.145, 0, -0.05], [0.150, 0, 0.07]],
    'pointes': [[0, 0.14, 0], [0, -0.28, 0]],
    'arme': [0, 0.12, -0.99],
}
OVER_SHOULDER = 1.36                      # un vêtement dont le haut dépasse cette hauteur passe sur les épaules (m)


def ellipse(y, rx, rz, n=40, cx=0.0, cz=0.0):
    a = np.arange(n) / n * math.tau
    return np.stack([cx + rx * np.sin(a), np.full(n, y), cz - rz * np.cos(a)], 1)


def grip(hand, pole, roll=0.0, side=1):
    """Pose naturelle du poing droit : direction du pouce quand la main prolonge l'avant-bras. hand,
    pole : main et coude de la pose ; roll (degrés) : 0 paume en bas, 90 pouce en haut, 180 paume en
    haut. Évite les poignets cassés."""
    s = np.array([side * A.SHOULDER[0], A.SHOULDER[1], 0.0])
    p = np.asarray(hand, float)
    u, far = L.unit(p - s), min(np.linalg.norm(p - s), 0.52)
    q = np.asarray(pole, float)
    q = L.unit(q - u * (q @ u))
    elbow = (s + p) / 2 + q * math.sqrt(max(0.266 ** 2 - (far / 2) ** 2, 0.0))
    f = L.unit(p - elbow)
    flat = L.unit(np.cross([0, 1.0, 0], f)) * side
    up = np.cross(f, flat) * side
    r = math.radians(roll)
    return [round(float(v), 4) for v in flat * math.cos(r) + up * math.sin(r) * (1 if up[1] >= 0 else -1)]


def cut(field, center, r, side, slack=0.0, slim=0.0):
    """Coupe un membre à une articulation : side 1 garde ce qui est sous l'articulation, -1 ce qui est au-dessus ; le bout est
    une boule de rayon r autour de l'os, pour plier sans trou. slim : le membre nu s'affine jusqu'à la
    boule (pente), pour qu'aucune arête ne dépasse une fois plié."""
    f = field.copy()
    c = np.asarray(center, F)
    if slim:
        cone = lambda X, Y, Z: (np.hypot(X - c[0], Z - c[2]) - F(r + 0.0006) - F(slim) * np.maximum(np.abs(Y - c[1]) - F(0.003), 0)) * F(0.95)
        f.shape(cone, [a[0] for a in f.ax], [a[-1] for a in f.ax], 0.009, 'keep')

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
        self.recipes, self.swatches, self.shadows, self.lift = {}, {}, {}, {}
        self.marks = {}                       # repères des mains bâties (anatomie.hand), par nom
        self.clothes = []                        # noms des vêtements posés, que les ceintures serrent
        self.dense = {}                       # finesse par matière (1 : la moyenne)
        self.table = A.torso_table(self.b)
        self.pose = json.loads(json.dumps(REST))
        self.face = dict(face or {})
        self.head = V.Head(self.face, step=0.0015 * self.step, chest=A.torso_table({**self.b, 'cap': 0.0, 'shoulders': 0.0, 'deltoid': 0.0}), **{'scale': 1.12 if self.b['sex'] == 'f' else 1.17, 'eye_y': 1.668, **(head or {})})
        self.absent = set()                   # pièces qui n'existent pas (« pied_g » : jambe de bois)
        self.hems = []                        # hauteurs de leurs ourlets
        self.short = None                                          # où s'arrête une manche courte (repère de l'épaule)
        self.seams = []                                            # manches cousues : (emmanchure, nom de l'objet)
        self.worn = []                        # étoffes portées, de dessous en dessus
        self.draped = []                      # nappes posées sur les épaules (drapes.sheet) : (étoffe, vêtements dessous)
        self.sleeves = set()                  # noms des objets de manche déjà en place
        self.t0 = time.time()

    # --- mannequin

    def body(self, **more):
        """Volume du corps, pour y poser vêtements et accessoires."""
        return A.torso(self.b, **more)

    def collider(self, stride=0.0, leg=(0.100, 0.094, 0.084), reach=0.80, extra=(), tris=5200, step=0.0065):
        """Mannequin des simulations. stride : angle (degrés) balayé par les jambes, en avant et en
        arrière : la jupe tombe autour de toute la foulée, et la marche ne la traverse pas ;
        leg : grosseur des jambes habillées, de la hanche au bas ; reach : longueur balayée (m)."""
        low = 0.82 - reach - 0.02 if stride else 0.30
        f = A.torso(self.b, step, legs=not stride, low=low)
        if stride:
            k = np.asarray(leg, float) * self.b['limb']
            for side in (-1, 1):
                for a in np.linspace(-1, 1, 5):
                    t = math.radians(stride * a)
                    x = side * (0.112 + 0.020 * min(reach / 0.4, 1))
                    f.path([(side * 0.108, 0.80, 0.0), (x, 0.82 - reach * math.cos(t), -reach * math.sin(t))], k, 0.012, 10)
        for shape_ in extra:
            shape_(f)
        return E.collider(f, tris)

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

    def visage(self, tris=5600, hide=None, low=1.385, wide=0.094, eyes=None, look=(0.0, -0.02), **skin):
        """La tête nue, son cou et le haut de la gorge, puis les yeux. hide(points) : parties
        couvertes, à retirer ; low, wide : où s'arrête la gorge, sous l'encolure."""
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
            w = np.where(front & (np.hypot(np.abs(x) - e['ex'], y * 1.3) < 21), 0.16, w)
            edge, fold = rim(v)
            return np.where(edge, 0.02, np.where(fold, 0.06, w))           # le bord des paupières, presque intact

        def rim(v):
            near, crease = np.zeros(len(v), bool), np.zeros(len(v), bool)
            for s, (o, r) in zip((1, -1), h.eyes):
                x, y, _ = h.local(v)
                e = h.eye_shape
                u, w = (s * x - e['ex']) / e['a'], y - (s * x - e['ex']) * e['slant']
                up = e['hu'] * (1 - np.abs(np.clip(u, -1, 1)) ** 2.3)
                low = -e['hl'] * (1 - np.abs(np.clip(u, -1, 1)) ** 2.1)
                edge = np.minimum(np.abs(w - up), np.abs(w - low))
                d = np.linalg.norm(v - o, axis=1) - r
                front = (np.abs(u) < 1.12) & (v[:, 2] < o[2])
                near |= front & (edge < 2.6) & (d > -0.0005) & (d < 0.0050)
                crease |= front & (w - up > 0) & (w - up < 9.0) & (d > -0.0005) & (d < 0.0130)
            return near, crease
        broad = type(f).normal

        def normal(P, e=0.006):
            '''Près des yeux, la paupière est mince : on y lit le sens du volume de tout près.'''
            P = np.asarray(P, F).reshape(-1, 3)
            n = broad(f, P, e)
            for o, r in h.eyes:
                near = np.abs(np.linalg.norm(P - o, axis=1) - r) < 0.0042
                if near.any() and e > 0.0016:
                    n[near] = broad(f, P[near], 0.0016)
            return n
        f.normal = normal
        ob = f.object('visage', 'derme_visage', int(tris * (0.7 if self.draft else 1)) + 800, weight, 0.004)
        if hide is not None:
            L.cull(ob, lambda v: np.asarray(hide(v), bool))
        maille.clip(ob, lambda v: np.minimum(v[:, 1] - low, np.maximum(wide - np.hypot(v[:, 0], v[:, 2] - 0.012), v[:, 1] - 1.49)))      # net : on le voit au fond d'un col lâche
        bag = L.Kitbag()
        for k, (o, r) in enumerate(h.eyes):
            # le regard : un peu vers l'avant, les deux yeux ensemble
            g = np.array([look[0], look[1], -1.0])
            OA.eyeball(bag, 'oeil', o, h.hd.R @ g, r, 8, 18)
        if h.mouth[2] > 2:                                                 # il rit : les dents du haut
            mw, my, g, sm = h.mouth
            x = np.linspace(-0.74, 0.74, 9)
            arc = lambda y, back: [h.at(u * mw, y + 6.0 * sm * u * u, 89.5 - back - 15 * u * u) for u in x]
            dents = L.Kitbag()
            dents.grid('ivoire_dents', np.array([arc(my + 6.0, 0.0), arc(my + 2.6, -2.0), arc(my - 0.46 * g - 1.2, -1.6)]), np.array([0.0, 4.0, 9.0]), x * mw)
            self.add('tete', dents, 'dents', 70, fix=False)
        self.pieces['tete'] += [ob] + bag.objects('yeux', 70)
        self.recipes['ivoire_dents'] = teeth
        self.dense['ivoire_dents'] = 1.6
        self.shadows['ivoire_dents'] = (0.22, 0.27, 0.30)                  # au fond de la bouche, elles restent claires
        age = h.face['age']
        self.recipes['derme_visage'] = lambda t: Mt.face(t, h, self.tone, self.seed, **skin)
        self.recipes['oeil'] = Mt.eye(**(eyes or {}))
        self.dense.update({'derme_visage': 1.0, 'oeil': 3.2})
        self.lift['derme_visage'] = lambda p: 0.60 * L.step(1.520, 1.470, p[:, 1])      # le bas du cou sort du col quand la tête tourne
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
            self.marks[name] = marks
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

    def finger_ring(self, finger='annulaire', left=False, metal='metal_bague', stone=None, wide=0.0024, big=1.0):
        """Bague à un doigt de la main droite (ou gauche) ; stone : matière de la pierre."""
        marks = self.marks.get('gauche' if left else 'droite') or self.marks['droite']
        c, way, r, up = (np.array(v, float) for v in marks['phalanges'][finger])
        side = np.cross(way, up)
        bag = L.Kitbag()
        if left:
            c, way, up, side = (v * np.array([-1.0, 1, 1]) for v in (c, way, up, side))
        K.closed_tube(bag, metal, [c + (up * math.cos(a) + side * math.sin(a)) * (r + 0.0008) for a in np.linspace(0, math.tau, 12, endpoint=False)], wide, 5, tuple(way))
        if stone:
            K.dome(bag, metal, c + up * (r + 0.0012), up, 0.0052 * big, 0.5, 8, 2)
            K.dome(bag, stone, c + up * (r + 0.0022 * big), up, 0.0040 * big, 0.95, 7, 2)
        self.add('poing_g' if left else 'poing', bag, 'bague_' + finger, 60)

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
        opts = {'red': 0.35, **{k: v for k, v in self.skin.items() if k != 'red'}, **more}
        self.recipes[name] = lambda t: Mt.skin(t, self.tone, seed=self.seed + 5, **opts)

    def wrists(self, top=-0.375, tris=220, low=None):
        """Le bout nu de l'avant-bras, dans la manche : le poignet continue la main, quel que soit son angle. low : jusqu'où il descend
        (repère de l'épaule) ; sans elle, il va jusque dans la paume."""
        ob = A.arm(self.b, 0.0030 * self.step).object('poignet_nu', 'derme_bras', tris * 3)
        maille.clip(ob, lambda v: top - v[:, 1])
        if low is not None:
            maille.clip(ob, lambda v: v[:, 1] - low)
        ob = P.shift([ob], (0, -EL, 0))[0]
        self.pieces['avant_bras_d'].append(ob)
        if 'avant_bras_g' in self.pieces:
            self.pieces['avant_bras_g'] += P.mirror([ob])
        self._limb_skin('derme_bras', veins=0.35 * self.b['muscle'])
        self.dense['derme_bras'] = 0.5

    def forearms(self, tris=700, stain=None, hairy=0.0, upper=False):
        """Avant-bras nus (manches retroussées) ; upper : le bras nu aussi, à partir de cette hauteur
        (repère de l'épaule), d'une seule peau qui plie au coude."""
        whole = A.arm(self.b, 0.0026 * self.step).object('bras_nu', 'derme_bras', tris * 2)
        if upper:
            maille.clip(whole, lambda v: upper - v[:, 1])
            if self.short is not None:                             # sous une manche courte, le bras s'affine : il n'en ressort pas à l'aisselle
                v = L.points(whole).astype(float)
                bins = np.round(v[:, 1] / 0.01).astype(int)
                mid = {b: v[np.abs(v[:, 1] - b * 0.01) < 0.012].mean(0) for b in np.unique(bins)}
                k = 0.55 * L.step(self.short + 0.012, self.short + 0.055, v[:, 1])
                c = np.array([mid[b] for b in bins])
                v[:, [0, 2]] += ((c - v) * k[:, None])[:, [0, 2]]
                L.set_points(whole, v.astype(F))
            whole, low = Co.split(whole, EL, ('bras_nu', 'avant_bras_nu'))
            self.pieces['bras_d'].append(whole)
        else:
            low = whole
            low.name = low.data.name = 'avant_bras_nu'
            L.FIELDS[low.name] = L.FIELDS['bras_nu']
            maille.clip(low, lambda v: EL - 0.015 - v[:, 1])
        self.pieces['avant_bras_d'] += P.shift([low], (0, -EL, 0))
        self._limb_skin('derme_bras', hairy=hairy, veins=0.35 * self.b['muscle'])
        if stain is not None:
            base = self.recipes['derme_bras']
            self.recipes['derme_bras'] = lambda t: stain(t, *base(t))
        self.dense['derme_bras'] = 1.1

    def legs(self, thigh=False, feet=True, tris=(700, 800, 900), dirt=0.6, **skin):
        """Jambes nues : tibia, pied, et cuisse si thigh. feet='sabot' : seulement ce que montre un
        sabot, la cheville et le talon ; la jambe finit dedans, pour que rien ne s'ouvre quand le pied plie."""
        clog = feet == 'sabot'
        bone = 0.033 * self.b['limb'] * (0.95 if self.b['sex'] == 'f' else 1.0)          # la cheville (anatomie.leg)
        ankle, end = ((0, KN + AN, 0.016), bone * 0.9) if clog else ((0, KN + AN, 0.0), 0.036)
        f = A.leg(self.b, 0.0030 * self.step, foot_=False)
        r = 0.050 * self.b['limb']
        if thigh:
            self.pieces['cuisse_d'].append(cut(f, (0, KN, 0), r, -1).object('cuisse_nue', 'derme_jambe', tris[0]))
        shin = cut(cut(f, (0, KN, 0), r, 1), ankle, end, -1, 0.004)
        self.pieces['tibia_d'] += P.shift([shin.object('tibia_nu', 'derme_jambe', tris[1])], (0, -KN, 0))
        self._limb_skin('derme_jambe', dirt=dirt * 0.5, **skin)
        if clog:
            C.foot_sock(self, 'derme_jambe', bone + 0.0025, tris=tris[2], z=0.016)
        elif feet:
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

    # --- poils

    def hair(self, name, support, locks, colors, tris=1200, piece='tete', skin=None, rows=6, wide=1.15, keep=None, grey=None, res=2.2, smooth=False, **tile):
        """Une chevelure ou une barbe : support (poils.under) et ses mèches guides. colors : (pied,
        milieu, pointe) ; skin : volume de la peau, pour retirer ce qui est dessous ; smooth :
        cheveux tirés, les mèches sont seulement peintes."""
        root, mid, tip = colors
        base, lock = 'poil_' + name, 'meche_' + name
        skin = skin or self.head.field
        locks.above(skin)
        if tris:
            ob = H.exposed(support, 'dessous_' + name, base, int(tris * (0.75 if self.draft else 1)), lambda v: (skin.value(v) < -0.0010) | (np.asarray(keep(v), bool) if keep is not None else False))
            if not smooth:                              # la masse se tient en retrait : ce sont les mèches qu'on voit
                v = L.points(ob).astype(float)
                v -= support.normal(v, 0.006) * np.clip(skin.value(v) * 0.4, 0, 0.0026)[:, None]
                L.set_points(ob, v.astype(F))
            self.pieces[piece].append(ob)
            if smooth:
                self.recipes[base] = lambda t: locks.paint(t, np.asarray(root) * 0.95, mid, tip, grey=grey, seed=self.seed, fine=0.45, contrast=1.5, shine=0.22, dark=0.35)
            else:
                self.recipes[base] = lambda t: locks.paint(t, np.asarray(root) * 0.85, np.asarray(mid) * 0.88, np.asarray(mid), grey=grey, seed=self.seed)
            self.dense.setdefault(base, 2.0 if smooth else 1.0)
        if len(locks) and not smooth:
            self.pieces[piece].append(locks.ribbons('meches_' + name, lock, rows, wide, seed=self.seed))
            if lock not in self.swatches:
                self.swatches[lock] = H.lock_swatch(root, mid, tip, self.seed, res=res, grey=grey, **tile)
        return locks

    # --- vêtements

    def sleeve(self, cloth, mat, tris=(900, 700), name='manche', cuff=0.016, cuff_mat=None, inside=0.035, head_rows=0, lined=0.0):
        """Range une manche cousue (arm_cloth) sur bras et avant-bras. head_rows : premier rang gardé ;
        passé le coude, il ne reste que la manchette. lined : hauteur doublée d'une manche large, dont on voit le dedans (m)."""
        n = len(cloth.P)
        worn = {piece: list(self.pieces[piece]) for piece in ('bras_d', 'avant_bras_d')}
        long_ = cloth.axis[-1][1] < EL - 0.03
        if not long_:
            self.short = float(cloth.axis[-1][1])
        above = cloth.axis[head_rows][1] > EL + 0.03
        seam = cKDTree(cloth.seam)

        def fine(v):                                               # mailles plus serrées à la couture et au pli du coude
            w = 1 - 0.55 * np.exp(-((v[:, 1] - EL) / 0.045) ** 2) if long_ else np.ones(len(v))
            return np.where(seam.query(v)[0] < 0.012, 0.25, w)
        low = []
        if above:
            obs = cloth.object(name + '_haut', mat, tris[0] + (tris[1] if long_ else 0), rows=(head_rows, n - 1), weight=fine)
            if head_rows == 0 and cloth.hole.cloths:
                Co.join(obs[0], cloth)
                self.seams.append((cloth.hole, name + '_haut'))
            if long_:                                              # d'un seul tenant, puis coupée au coude
                top, end = Co.split(obs[0], EL, (name + '_haut', name + '_bas'))
                obs, low = [top], [end]
                if lined:
                    low.append(E._lining(end, mat + '_envers', 0.005, cloth))
            self.pieces['bras_d'] += obs
        elif long_:
            low = cloth.object(name + '_bas', mat, tris[1], rows=(head_rows, n - 1), back=0.003 if lined else 0.0, lining=mat + '_envers' if lined else None)
        if lined and low:
            self.inside(mat)
            end = float(cloth.P[-1, :, 1].mean()) + lined
            maille.clip(low[1], lambda v: end - v[:, 1])
            low += cloth.plug(name + '_fond', mat + '_envers', drop=-0.012, row=cloth.row(min(EL, end) - 0.024), off=0.0, below=True)      # on ne voit pas au travers du coude
        if cuff:
            band = cloth.hem(name + '_poignet', cuff_mat or mat, 'low', cuff, inside)
            maille.hemmed(low if long_ else obs, band)
            if long_:
                low += band
                if not lined:                                      # ni au travers de la manche, au-delà de l'ourlet
                    self.inside(mat)
                    low += cloth.plug(name + '_fond', mat + '_envers', drop=-0.010, row=cloth.row(cloth.axis[-1][1] + inside - 0.005), off=0.002, below=True)
            else:
                self.pieces['bras_d'] += band
        if low:
            self.pieces['avant_bras_d'] += P.shift(low, (0, -EL, 0))
        self._under_sleeve(cloth, worn)
        return cloth

    def _under_sleeve(self, cloth, worn, gap=0.0025, far=0.030):
        """Les manches mises avant celle-ci (worn : pièce -> objets) rentrent dessous."""
        P_, N_ = cloth.P.reshape(-1, 3), cloth.N.reshape(-1, 3)
        down = {'bras_d': 0.0, 'avant_bras_d': EL}
        inner = lambda ob: ob.name.endswith('_envers') or '_fond' in ob.name
        over = []
        for piece, y in down.items():
            for ob in self.pieces[piece]:
                if ob not in worn[piece] and not inner(ob):
                    v, t = maille.triangles(ob)
                    over.append((v + [0, y, 0], t))
        for piece, y in down.items():
            for ob in worn[piece]:
                if ob.name.split('.')[0] not in self.sleeves or inner(ob):
                    continue
                v = L.points(ob).astype(float) + [0, y, 0]
                d, i = cloth.tree.query(v, workers=4)
                s = ((v - P_[i]) * N_[i]).sum(1)
                hit = (d < far) & (s > -gap)
                v[hit] -= N_[i[hit]] * (s[hit] + gap)[:, None]
                L.set_points(ob, v.astype(F))
                maille.settle(ob, over, 0.0015, 0.020)
                L.set_points(ob, (L.points(ob) - np.array([0, y, 0], F)).astype(F))
        for piece in down:
            self.sleeves |= {ob.name.split('.')[0] for ob in self.pieces[piece] if ob not in worn[piece]}

    def trousers(self, cloth, mat, tris=(700, 800), name='braie', cuff=0.014, cuff_mat=None, ankle=False):
        """Range une jambe de pantalon simulée (repère de la hanche) sur cuisse et tibia. ankle : des
        chausses, dont le bout se ferme sur la cheville (voir foot)."""
        fine = lambda v: 1 - 0.55 * np.exp(-((v[:, 1] - KN) / 0.050) ** 2)      # le pli du genou
        whole = cloth.object(name + '_haut', mat, sum(tris), weight=fine, bottom=ON_ANKLE if ankle else None)[0]
        top, end = Co.split(whole, KN, (name + '_haut', name + '_bas'))
        self.pieces['cuisse_d'].append(top)
        low = [end]
        if cuff:
            low += maille.hemmed(low, cloth.hem(name + '_revers', cuff_mat or mat, 'low', cuff, 0.03))
        self.pieces['tibia_d'] += P.shift(low, (0, -KN, 0))
        if ankle:
            self.foot(cloth, mat)

    def stockings(self, cloth, mat, tris=700, top=-0.445, name='chausses', ankle=False):
        """Bas : la partie d'une jambe d'étoffe sous le genou (top, repère de la hanche). ankle : le
        bout se ferme sur la cheville (voir foot)."""
        obs = cloth.object(name, mat, tris, rows=(cloth.row(top), len(cloth.P) - 1), bottom=ON_ANKLE if ankle else None)
        self.pieces['tibia_d'] += P.shift(obs, (0, -KN, 0))
        return cloth

    def hose(self, color, dark=None, shoe=0.10, tris=300, mat='laine_bas', seed=1, top=-0.418, slim=1.0):
        """Bas de laine sous une longue jupe ou un pantalon court, du genou (top) jusque dans la
        chaussure (shoe : sa hauteur) : à chaque pas on découvre une jambe, pas un vide. slim : plus
        serré, pour ne pas ressortir d'un pantalon."""
        low = shoe < 0.13                                          # un soulier : le bas continue jusque sous le pied
        r = (0.084, 0.078, 0.066 * slim, 0.061 * slim, 0.043 if low else 0.050)
        c = self.leg_cloth(r, 'laine', to=-0.742 if low else max(KN - 0.412 + shoe - 0.030, -0.735), ease=0.03, stretch=1.04, seed=seed)
        self.stockings(c, mat, tris, top=top, ankle=low)
        if low:
            self.foot(c, mat, instep=shoe < 0.07)
        self.recipes[mat] = lambda t: Mt.cloth(t, color, dark or tuple(0.78 * k for k in color), 'serge', 0.0024, wear=0.2, seed=seed + 70)
        self.dense.setdefault(mat, 0.6)

    def foot(self, cloth, mat, tris=200, instep=False):
        """Le pied d'un bas ou d'une chausse (cloth), dans sa chaussure : la cheville plie sans trou.
        instep : le cou-de-pied aussi, que découvre un sabot ou une babouche."""
        r = float(np.linalg.norm((cloth.P[-1] - cloth.P[-1].mean(0)) * [1, 0, 1], axis=1).mean())
        C.foot_sock(self, mat, r, tris=tris, instep=instep)

    def turnover(self, cloth, mat, y, tall=0.040, out=0.0065, name='revers', piece='tibia_d', shift=-KN, step=2, up=0.006):
        """Bord rabattu d'un bas ou d'une chaussette, à la hauteur y de l'étoffe : une bande épaisse
        qui en épouse le tour et cache la jonction."""
        r0, r1 = cloth.row(y + up), cloth.row(y - tall)
        A_, B_ = cloth.P[r0][::step], cloth.P[r1][::step]
        c0, c1 = A_.mean(0), B_.mean(0)
        o0, o1 = L.unit((A_ - c0) * [1, 0, 1]), L.unit((B_ - c1) * [1, 0, 1])
        rows = [A_ - o0 * 0.004 - [0, 0.006, 0], A_ + o0 * out * 0.35 + [0, 0.0015, 0], A_ * 0.86 + B_ * 0.14 + o0 * out * 1.05, A_ * 0.45 + B_ * 0.55 + o1 * out * 1.12, B_ * 0.94 + A_ * 0.06 + o1 * out, B_ + o1 * out * 0.45 - [0, 0.0015, 0], B_ - o1 * 0.003 + [0, 0.004, 0]]
        G = np.array(rows)
        S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1))])
        V = np.append(np.append(cloth.V, cloth.wide)[:-1][::step], cloth.wide)
        bag = L.Kitbag()
        bag.grid(mat, G, S, V, closed=True)
        for ob in bag.objects(name, 60):
            self.pieces[piece] += P.shift([ob], (0, shift, 0))
        return bag

    def outline(self, env, ys=None, low=0.42):
        """Contour (hauteurs, angles, rayons) de ce qui est porté, pour tailler ce qui va par-dessus."""
        ys = np.arange(low, 1.545, 0.012) if ys is None else ys
        ang = np.linspace(0, math.pi, 65)
        rr = np.arange(0.48, 0.03, -0.006)
        tab = np.zeros((len(ys), len(ang)))
        for side in (-1, 1):
            q = np.stack([np.stack([np.broadcast_to(side * np.sin(ang)[None, :, None] * rr, (len(ys), len(ang), len(rr))),
                                    np.broadcast_to(ys[:, None, None], (len(ys), len(ang), len(rr))),
                                    np.broadcast_to(-np.cos(ang)[None, :, None] * rr, (len(ys), len(ang), len(rr)))], -1)])[0]
            inside_box = np.ones(q.shape[:3], bool)
            for k in range(3):
                inside_box &= (q[..., k] > env.ax[k][0]) & (q[..., k] < env.ax[k][-1])
            v = np.where(inside_box, env.value(q.reshape(-1, 3)).reshape(q.shape[:3]), 1.0)
            hit = (v < 0).argmax(2)
            found = (v < 0).any(2)
            tab = np.maximum(tab, np.where(found, rr[hit], 0.045))
        k = np.ones(5) / 5
        for j in range(len(ang)):
            tab[:, j] = np.convolve(np.pad(tab[:, j], 2, 'edge'), k, 'valid')
        return ys, ang, tab

    def wear(self, top, hem, belt=(0.955, 0.020), over=None, flare=0.12, stride=20.0, m=124, step=0.0095, frames=40, lift=0.008, extra=(), arms=True, beyond=0.03, **more):
        """Simule un vêtement autour du buste. over : volume déjà porté (envelope), par-dessus lequel
        il va ; flare : ampleur gagnée de la taille à l'ourlet (m), ou une fonction de la hauteur ;
        arms : il a des emmanchures (non pour une cape, une jupe) ; beyond : ce que les jambes du
        mannequin dépassent sous l'ourlet : trop courtes, une robe longue se retrousse sous leur bout."""
        arms = (self.seam_x(), A.deltoid(self.b)[0][1]) if arms else None
        y0 = belt[0] if belt else 1.05
        if not callable(flare):
            wide = flare
            flare = lambda y: wide * np.clip((y0 - y) / max(y0 - hem, 0.05), 0, 1)
        deep = max(0.82 - hem + beyond, 0.30)
        col = self.collider(stride=stride if hem < 0.74 else 0.0, reach=deep)
        table = self.table
        if over is not None:
            table = self.outline(over)
            extra = [*self.worn, *extra]
        cloth = E.torso_garment(table, col, top, hem, belt, m=m, lift=lift, flare=flare, step=step, frames=frames, extra=extra, arms=arms, **more)
        self.worn.append(cloth)
        return cloth

    def seam_x(self):
        """Où se coud une manche : juste avant le moignon de l'épaule."""
        c, r = A.deltoid(self.b)
        return float(c[0] - 0.42 * r[0])

    def sew(self, cloth, x=None):
        """Trace les emmanchures d'un vêtement (x : leur distance au milieu du corps) et fait passer son
        étoffe par la couture, une fois pour toutes ; arm_cloth y coud les manches."""
        if not hasattr(cloth, 'sewn'):
            cloth.hole = Co.armhole(cloth, x or self.seam_x())
            cloth.even_flanks(cloth.hole)
            cloth.sewn = Co.conform(cloth, cloth.hole)
        self.sewn = cloth.sewn
        return cloth.sewn

    def cut_armholes(self, obs, hole, depth=0.0, sewn=True):
        """Retire de ces objets le bout des épaules, passé la couture (depth). sewn : l'étoffe plonge
        d'abord sous la manche ; sinon son bord se voit et rentre à angle droit. L'envers s'arrête avant."""
        if sewn:
            hole.cloths += obs
        for ob in obs:
            inner = ob.name.endswith('_envers')
            past = Co.PLONGE[0] if sewn and not inner else 0.0
            maille.clip(ob, lambda v: hole.kept(v, depth + past - 0.008 * inner))
            if past:
                Co.sunk(ob, hole, depth)
            if not inner:
                Co.turned_in(ob, hole, depth + past)

    def armholes(self, cloth, name, inside=0.012):
        """Les emmanchures d'un vêtement sans manches (ses objets du buste dont le nom commence par name),
        un peu en dedans de la couture. Rend les deux contours (points, axe), à border d'un cordon ou de
        laine."""
        if not hasattr(cloth, 'hole'):
            hole = cloth.hole = Co.armhole(cloth, self.seam_x() - inside)
            self.cut_armholes([ob for ob in self.pieces['torse'] if ob.name.startswith(name)], hole, sewn=False)
        return [(cloth.hole.ring * s, cloth.hole.a * s) for s in (np.array([1.0, 1, 1]), np.array([-1.0, 1, 1]))]

    def garment(self, cloth, mat, tris=(2600, 2600), waist=0.945, name='tunique', hem=0.016, collar=0.012, hem_mat=None, collar_mat=None, inside=0.05, plug=True, lined=True, show=None, deep=1.415, holes=True):
        """Range une tunique sur buste et bassin, de part et d'autre de la taille (waist : la hauteur de
        la ceinture, qui cache la coupe), avec son col et son ourlet. lined : la jupe a un envers, on ne voit pas au travers quand il marche. show :
        vêtement de dessous, dont on ne garde que le col, jusqu'à la hauteur deep, et la jupe sous
        cette hauteur (0 : le col). holes : emmanchures, où arm_cloth coud les manches (un nombre : leur
        distance au milieu du corps ; faux : ni emmanchure ni manche). plug : un fond ferme l'encolure,
        couleur de peau dans l'ombre ; un nombre : sa profondeur, plus grande sous un col ouvert où la
        gorge descend loin."""
        fine, sink = None, 0.045 if plug is True else plug
        if holes and cloth.P[0, :, 1].max() > OVER_SHOULDER:
            cloth = self.sew(cloth, None if holes is True else holes)
            hole = cloth.hole
            if show is None:                  # ce qui est porté dessous s'arrête avant la couture
                self.cut_armholes([ob for ob in self.pieces['torse'] if ob.name.startswith(tuple(self.clothes) or '?')], hole, -0.012, sewn=False)
            fine = lambda v: np.where(hole.near(v) < 0.016, 0.10, np.where(hole.near(v) < 0.030, 0.4, 1.0))
        w = cloth.row(waist)
        n = len(cloth.P)
        self.clothes.append(name)
        low = float(cloth.P[-1, :, 1].mean())
        deep_lining = 0.055 if any(y < low + 0.03 for y in self.hems) else 0.24      # une autre jupe dépasse dessous : on ne voit que le bas de l'envers
        self.hems.append(low)
        self.recipes['fond_ombre'] = lambda t: (np.tile(np.array([74, 60, 52], F), (len(t), 1)), np.zeros(len(t), F))
        self.recipes['derme_fond'] = lambda t: (np.tile(np.asarray(Mt.TONES[self.tone][0], F) * F(0.62), (len(t), 1)), np.zeros(len(t), F))
        self.dense.update({'fond_ombre': 0.2, 'derme_fond': 0.3})
        if show is not None:                  # vêtement de dessous : seulement son col, et sa jupe sous show
            if show:
                self.skirt(cloth, name, mat, tris[1], (cloth.row(show), n - 1), lined, deep_lining)
                self.pieces['bas'] += maille.hemmed(self.made(cloth, 'bas'), cloth.hem(name + '_ourlet', hem_mat or mat, 'low', hem, inside), self.linings(cloth, 'bas')) if hem else []
            if collar:
                high = cloth.object(name + '_haut', mat, tris[0] or 420, rows=(0, cloth.row(deep)))
                self.pieces['torse'] += high + maille.hemmed(high, cloth.hem(name + '_col', collar_mat or mat, 'high', collar, 0.030))
                if plug:
                    self.pieces['torse'] += cloth.plug(name + '_fond', 'derme_fond', sink)
            return
        up = 'torse' if w > 1 else 'bas'
        down = 'bas' if w < n - 2 else 'torse'
        if w <= 1 or w >= n - 2:
            self.pieces[up] += cloth.object(name, mat, sum(tris) if w <= 1 else tris[0], weight=fine)
        else:
            self.pieces['torse'] += cloth.object(name + '_buste', mat, tris[0], rows=(0, w + 2), weight=fine)
            self.skirt(cloth, name, mat, tris[1], (w - 2, n - 1), lined, deep_lining)
        if fine is not None:
            self.cut_armholes([ob for ob in self.pieces[up] if ob.name.startswith(name) and not ob.name.endswith('_jupe')], hole)
        if collar:
            self.pieces[up] += maille.hemmed(self.made(cloth, up), cloth.hem(name + '_col', collar_mat or mat, 'high', collar, 0.030))
        if plug:
            self.pieces[up] += cloth.plug(name + '_fond', 'derme_fond', sink)
        if hem:
            self.pieces[down] += maille.hemmed(self.made(cloth, down), cloth.hem(name + '_ourlet', hem_mat or mat, 'low', hem, inside), self.linings(cloth, down))

    def skirt(self, cloth, name, mat, tris, rows, lined=True, deep=0.24):
        """La jupe d'un vêtement. Son envers ne monte que de deep au-dessus de l'ourlet : plus haut,
        un fond sombre arrête le regard, ou la jupe de dessous."""
        obs = cloth.object(name + '_jupe', mat, tris, rows=rows, back=0.003 if lined else 0.0, lining=mat + '_envers')
        self.pieces['bas'] += obs
        if not lined:
            return
        self.inside(mat)
        y = float(cloth.P[-1, :, 1].mean()) + deep
        if cloth.closed and deep < 0.10:
            maille.clip(obs[1], lambda v: y - v[:, 1])
        elif cloth.closed and cloth.P[rows[0], :, 1].mean() > y + 0.08:
            maille.clip(obs[1], lambda v: y - v[:, 1])
            self.pieces['bas'] += cloth.plug(name + '_ombre', 'fond_ombre', -0.02, row=cloth.row(y - 0.012), step=4, off=0.0034, below=True)

    def tuck(self, cloth, over=0.004, inside=0.036, piece='tete', name='visage', keep=None):
        """Coupe la gorge là où l'étoffe la couvre : juste sous l'encolure (over) quand elle passe
        dehors, plus bas (inside), sous le fond sombre, dans un col lâche. piece, name : coupe de la
        même façon un vêtement porté dessous, qui rentre alors sous l'étoffe tout autour de l'encolure ;
        keep(points) > 0 : ce qui reste quand même (ses épaules, vues par les emmanchures)."""
        rim = cloth.P[0]
        c = np.array([rim[:, 0].mean(), rim[:, 2].mean()])
        turn = lambda p: np.arctan2(p[:, 0] - c[0], c[1] - p[:, 2])
        a = turn(rim)
        k = np.argsort(a)
        ry, rr = rim[k, 1], np.hypot(rim[k, 0] - c[0], rim[k, 2] - c[1])
        apart = np.abs((a[k][:, None] - a[k] + math.pi) % math.tau - math.pi)
        foot = np.where(apart < 0.25, ry, np.inf).min(1)                       # le fond d'une encolure en pointe se voit aussi de biais

        def seen(v):
            b = turn(v)
            y, r, low = (np.interp(b, a[k], q, period=math.tau) for q in (ry, rr, foot))
            deep = L.step(r - 0.002, r - 0.014, np.hypot(v[:, 0] - c[0], v[:, 2] - c[1]))
            up = v[:, 1] - (y - over) * (1 - deep) - (low - inside) * deep
            return up if keep is None else np.maximum(up, keep(v))
        for ob in self.pieces[piece]:
            if ob.name.startswith(name):
                if piece == 'tete':                                # un cou plus large que l'encolure y entre, au lieu de passer par-dessus
                    v = L.points(ob).astype(float)
                    b = turn(v)
                    y, r = np.interp(b, a[k], ry, period=math.tau), np.interp(b, a[k], rr, period=math.tau)
                    far = np.hypot(v[:, 0] - c[0], v[:, 2] - c[1])
                    up = v[:, 1] - y
                    d = far - (r - 0.0045 + 0.05 * np.maximum(up, 0))                 # ce qui dépasse de l'encolure prolongée vers le haut
                    push = np.clip(np.where(d > NAPE_SOFT, d, np.maximum(d + NAPE_SOFT, 0) ** 2 / (4 * NAPE_SOFT)), 0, 0.014)
                    push *= L.step(*NAPE, up) * L.step(-0.060, -0.040, up)
                    was = v.copy()
                    v[:, [0, 2]] -= (v[:, [0, 2]] - c) * (push / np.maximum(far, 1e-6))[:, None]
                    L.set_points(ob, v.astype(F))
                    maille.follow(ob, was)
                maille.clip(ob, seen)
        above = lambda v: v[:, 1] - np.interp(turn(v), a[k], ry, period=math.tau)
        self.beneath(cloth, piece, name, keep=above if keep is None else lambda v: np.maximum(above(v), keep(v)), cover='torse')

    def beneath(self, cloth, piece, name, gap=0.0025, far=0.035, keep=None, cover=None):
        """Ce qui est porté dessous (objets de cette pièce dont le nom commence par name) rentre sous
        l'étoffe au lieu d'en ressortir. keep(points) > 0 : laissé tel quel. cover : la pièce où
        l'étoffe est rangée, si ce n'est pas la même."""
        P_, N_ = cloth.P.reshape(-1, 3), cloth.N.reshape(-1, 3)
        its, over = self.made(cloth, piece), self.outside(cloth, cover or piece)
        for ob in self.pieces[piece]:
            if ob.name.startswith(name) and ob not in its:
                v = L.points(ob).astype(float)
                d, i = cloth.tree.query(v, workers=4)
                s = ((v - P_[i]) * N_[i]).sum(1)
                hit = (d < far) & (s > -gap)
                if keep is not None:
                    hit &= ~(keep(v) > 0)
                v[hit] -= N_[i[hit]] * (s[hit] + gap)[:, None]
                L.set_points(ob, v.astype(F))
                maille.settle(ob, over, min(gap, 0.0015), keep=keep)

    def rest_on(self, name, cloths, height=0.060, gap=0.0035, piece='tete'):
        """Le bas d'une capuche (objets de cette pièce dont le nom commence par name) se couche sur les
        étoffes qu'il recouvre, au lieu de finir en tube raide : de plus en plus près d'elles sur ses
        derniers height mètres, jusqu'à gap au bord."""
        P_, N_ = (np.concatenate([getattr(c, k).reshape(-1, 3) for c in cloths]) for k in 'PN')
        tree = cKDTree(P_)
        its = [ob for ob in self.pieces[piece] if ob.name.startswith(name)]
        for ob in its:
            v = L.points(ob).astype(float)
            low = v[:, 1].min()
            near = L.step(low + height, low, v[:, 1])                       # 1 au bord, 0 en haut
            _, i = tree.query(v, workers=4)
            s = ((v - P_[i]) * N_[i]).sum(1)
            was = v.copy()
            v -= N_[i] * (np.maximum(s - gap, 0) * near)[:, None]
            L.set_points(ob, v.astype(F))
            maille.follow(ob, was)
        for c in cloths:
            for ob in self.made(c, 'torse'):
                maille.settle(ob, its, 0.0015)

    def covered(self, cloth, gap=0.003, far=0.045, piece='torse'):
        """Le haut des manches s'aplatit sous une étoffe posée sur les épaules : cape, collet, châle.
        Chaque bras passe sous sa moitié à elle. Près de la couture, il s'enfonce exactement comme le
        vêtement (beneath) : elle ne s'ouvre pas."""
        flip = np.array([-1.0, 1, 1])
        P_, N_ = cloth.P.reshape(-1, 3), cloth.N.reshape(-1, 3)
        for arm, side in (('bras_d', 1.0), ('bras_g', -1.0)):
            for ob in self.pieces.get(arm, ()):
                twin = flip if ob.get('miroir') else np.ones(3)       # une copie se lit à droite, où elle est à l'endroit
                shoulder = A.SHOULDER * [side * twin[0], 1, 1]
                over = [(v * twin, t if twin[0] > 0 else t[:, ::-1]) for v, t in self.outside(cloth, piece)]
                v = L.points(ob).astype(float) * twin + shoulder
                d, i = cloth.tree.query(v * twin, workers=4)
                normal = N_[i] * twin
                off = v - P_[i] * twin
                up = (off * normal).sum(1)
                past = np.linalg.norm(off - up[:, None] * normal, axis=1)
                sewn = min((q.near(v * [side * twin[0], 1, 1]) for q, _ in self.seams), key=np.min, default=np.full(len(v), 1.0))
                loose = L.step(0.010, 0.032, past) * L.step(0.008, 0.035, sewn)        # passé le bord, elle retrouve son ampleur
                hit = (d < far) & (up > -gap)
                v[hit] -= normal[hit] * ((up[hit] + gap) * (1 - loose[hit]))[:, None]
                L.set_points(ob, v.astype(F))
                maille.settle(ob, over, 0.0015, 0.020)
                L.set_points(ob, ((L.points(ob) - shoulder) * twin).astype(F))

    def made(self, cloth, piece):
        """Les mailles déjà tirées d'une étoffe dans cette pièce, sans leur envers."""
        same = (cloth, getattr(cloth, 'sewn', cloth))
        of = lambda ob: (lambda f: getattr(f, 'whole', f))(L.FIELDS.get(ob.name))
        return [ob for ob in self.pieces[piece] if any(of(ob) is c for c in same) and not ob.name.endswith('_envers')]

    def linings(self, cloth, piece):
        """L'envers de ces mailles."""
        same = (cloth, getattr(cloth, 'sewn', cloth))
        return [ob for ob in self.pieces[piece] if ob.name.endswith('_envers') and any(getattr(L.FIELDS.get(ob.name), 'cloth', None) is c for c in same)]

    def outside(self, cloth, piece):
        """Le dehors de ces mailles (sommets, triangles) : ni le dedans des ourlets, ni leur tranche."""
        N_ = cloth.N.reshape(-1, 3)
        out = []
        for v, t in map(maille.triangles, self.made(cloth, piece)):
            if len(t):
                _, i = cloth.tree.query(v[t].mean(1), workers=4)
                way = L.unit(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]) + 1e-15)
                out.append((v, t[(way * N_[i]).sum(1) > 0.35]))
        return out

    def inside(self, mat, dark=0.62, dense=0.22):
        """L'envers d'une étoffe : la même, plus sombre et moins fine."""
        self.recipes[mat + '_envers'] = lambda t: (self.recipes[mat](t)[0] * F(dark), np.zeros(len(t), F))
        self.dense[mat + '_envers'] = dense

    def arm_cloth(self, radii=(0.072, 0.066, 0.060, 0.056, 0.036), fabric='laine', to=-0.462, ease=0.14, stretch=1.14, slide=0.7, seed=1, extra=(), on=None, **more):
        """Simule une manche sur le bras nu, cousue à un vêtement de buste (on ; sinon le dernier posé
        avec garment, ou le dernier porté) ; radii : du haut du bras au bas (to, repère de l'épaule)."""
        k = self.b['limb']
        hole = (on or getattr(self, 'sewn', None) or self.sew(self.worn[-1])).hole
        self.armpit = hole.pit
        return Co.sleeve(hole, self.b, [r * k for r in radii], to, ease, stretch, fabric, slide=slide, seed=seed, extra=(E.collider(A.arm(self.b, 0.004, 0.84), 2600), *extra), **more)

    def leg_cloth(self, radii=(0.092, 0.088, 0.080, 0.072, 0.064), fabric='laine', to=-0.70, ease=0.14, stretch=1.14, slide=0.7, seed=1, extra=(), m=56, **more):
        """Simule une jambe de pantalon ; radii : de la hanche au bas (to, repère de la hanche)."""
        pts = L.spline([(0, 0.015, 0.0), (0.003, -0.20, 0.0), (0, KN, 0.0), (0, -0.60, 0.010), (0, -0.76, 0.012)], 80)
        pts = pts[pts[:, 1] >= to - 1e-6]
        k = self.b['limb']
        return E.limb_garment(pts[np.linspace(0, len(pts) - 1, 14).astype(int)], [r * k for r in radii], E.collider(A.leg(self.b, 0.005, foot_=False), 2600), m=m, ease=ease, stretch=stretch, fabric=fabric, slide=slide, seed=seed, extra=extra, **more)

    def to_left(self, *names):
        """Passe des pièces modelées à droite (« tibia_d ») sur le côté gauche, pour de bon."""
        for name in names:
            obs = self.pieces.pop(name)
            for ob in obs:
                v = L.points(ob).copy()
                v[:, 0] *= -1
                L.set_points(ob, v)
                if 'wn' in ob.data.attributes:
                    n = np.empty(len(ob.data.loops) * 3, F)
                    ob.data.attributes['wn'].data.foreach_get('vector', n)
                    n = n.reshape(-1, 3)
                    n[:, 0] *= -1
                    ob.data.attributes['wn'].data.foreach_set('vector', n.ravel())
                ob.data.flip_normals()
                if L.FIELDS.get(ob.name) is not None:
                    L.FIELDS[ob.name] = Flipped(L.FIELDS[ob.name])
                    R, at, k = L.PLACES.get(ob.name, (np.eye(3), np.zeros(3), 1.0))
                    L.PLACES[ob.name] = (R, np.asarray(at, float) * np.array([-1, 1, 1]), k)
            self.pieces[name[:-2] + '_g'] = obs
            self.pieces[name] = []

    # --- accessoires

    def rope_belt(self, env, y, r=0.0055, mat='corde', turns=2, knot=0.0, ends=(0.20, 0.16), piece='torse', tilt=0.0, seed=1, frayed_=True, press=True):
        """Ceinture de corde : tours superposés, nœud et bouts qui pendent ; elle serre l'étoffe (press)."""
        bag = L.Kitbag()
        for k in range(turns):
            line = K.smooth_line(K.ring(env, y + (k - (turns - 1) / 2) * r * 1.9, 44, tilt=tilt, sway=lambda a: 0.003 * math.sin(3 * a + k * 2 + seed)), 3, True)
            n = L.unit((line - line.mean(0)) * np.array([1, 0, 1]))
            K.closed_tube(bag, mat, line + n * r * 0.75, r, 6, n, ref=K.CORD)
        a = knot
        p = env.around(y - tilt * math.cos(a), a)
        out = np.array([math.sin(a), 0, -math.cos(a)])
        side = np.array([math.cos(a), 0, math.sin(a)])
        c = p + out * r * 2.0
        K.rope(bag, mat, [c - side * 0.016 + [0, 0.008, 0], c + out * r * 1.4 + [0, 0.004, 0], c + side * 0.012 - [0, 0.008, 0], c + out * r * 0.8 - [0, 0.012, 0], c - side * 0.010 + [0, 0.002, 0]], r, 14, 6)
        for k, ln in enumerate(ends):
            s = 1 if k % 2 else -1
            q = [c - [0, 0.006, 0]]
            for f in (0.3, 0.65, 1.0):
                b = env.around(p[1] - ln * f, a + s * (0.05 + 0.05 * f))
                q.append((b if b is not None else c) + out * (r * 1.3 + 0.004 * f))
            K.rope(bag, mat, q, [r, r, r, r * 0.95], 12, 6)
            if frayed_:
                e, way = q[-1], L.unit(q[-1] - q[-2])
                rnd = np.random.default_rng(seed + k)
                for j in range(5):
                    w = way + rnd.normal(0, 0.28, 3)
                    K.rope(bag, mat, [e - way * 0.004, e + w * 0.010, e + w * 0.024 - [0, 0.006, 0]], [r * 0.5, r * 0.35, r * 0.15], 4, 3)
        if press and self.clothes:
            q = np.asarray(K.ring(env, y, 44, tilt=tilt))
            self.press((q, 0 * q), y, turns * r * 1.9, tilt=tilt)
        self.pieces[piece] += bag.objects('ceinture_corde_%d' % int(y * 1000), 60)
        if mat not in self.swatches and mat not in self.recipes:
            self.cord_swatch(mat)
        return c

    def pouch(self, env, y, angle, mat='cuir_bourse', tris=400, seed=3, scale=0.9, piece='bas', drop=0.045, out=0.030, name='bourse', build=None):
        """Bourse froncée pendue à la ceinture (y), à cet angle du corps (0 : devant, + : à droite).
        build(nom, matière, triangles) : une autre forme, modelée face à -z."""
        ob = build(name, mat, tris) if build else K.pouch(name, mat, tris, seed)
        d = np.array([math.sin(angle), 0, -math.cos(angle)])
        L.place(ob, env.around(y, angle) + d * out - [0, drop, 0], scale=scale, matrix=L.aim(d))
        self.pieces[piece].append(ob)
        return ob

    def cord_swatch(self, mat='corde', low=(84, 66, 42), high=(170, 144, 100), res=1.4, seed=3):
        self.swatches[mat] = T.Swatch(lambda t: M.cord(t, low, high, K.CORD, seed=seed), 0.1634, math.tau * K.CORD, res, wrap=True, lie='across')

    def press(self, info, y, width, slope=0.14, reach=0.034, sway=None, tilt=0.0):
        """L'étoffe déjà posée passe sous la ceinture : aucun pli ne la traverse."""
        Q_ = info[0] - info[1] * 0.0
        a0 = np.arctan2(Q_[:, 0], -Q_[:, 2])
        k = np.argsort(a0)
        r0 = np.hypot(Q_[:, 0], Q_[:, 2])[k]
        for piece in ('torse', 'bas'):
            for ob in self.pieces[piece]:
                if not ob.name.startswith(tuple(self.clothes)):
                    continue
                v = L.points(ob).astype(float)
                a, r = np.arctan2(v[:, 0], -v[:, 2]), np.hypot(v[:, 0], v[:, 2])
                yb = y - tilt * np.cos(a) + (np.array([sway(t) for t in a]) if sway else 0.0)
                over = np.abs(v[:, 1] - yb) - width / 2 - 0.002
                deep = 0.0062 if piece == 'torse' else 0.0140                # le bassin tourne sous la ceinture sans la traverser
                most = np.interp(a, a0[k], r0, period=math.tau) - deep + (slope if piece == 'torse' else 0.30) * np.maximum(over, 0)
                hit = (over < reach) & (r > most) & (r > 0.02)
                if hit.any():
                    v[hit, 0] *= (most / np.maximum(r, 1e-6))[hit]
                    v[hit, 2] *= (most / np.maximum(r, 1e-6))[hit]
                    L.set_points(ob, v.astype(F))

    def belt(self, env, y, width, mat='cuir_ceinture', piece='torse', thick=0.0055, tilt=0.0, buckle=None, n=52, lift=0.002, sway=None, press=True):
        """Ceinture qui serre ce qui est porté. Rend les repères de opus_atours.strap."""
        bag = L.Kitbag()
        line = K.smooth_line(K.ring(env, y, 40, tilt=tilt, sway=sway), 4, True)
        info = K.strap(bag, mat, env, line, width, thick, lift, n, closed=True, smooth=6)
        if press and self.clothes:
            self.press(info, y, width, tilt=tilt, sway=sway)
        self.pieces[piece] += bag.objects('ceinture_%s_%d' % (mat, int(y * 1000)), 50)
        if buckle:
            bag = L.Kitbag()
            i = int(np.argmin(info[0][:, 2] + np.abs(info[0][:, 0] - buckle.get('x', 0.0)) * 2))
            K.buckle(bag, buckle['mat'], info[0][i] + info[1][i] * 0.002, info[1][i], info[2][i], width * 1.15, width * 1.30, buckle.get('r', 0.0032))
            self.pieces[piece] += bag.objects('boucle_%d' % int(y * 1000), 50)
        return info

    def add(self, piece, bag, name, angle=50, fix=True, sheets=()):
        """Ajoute un sac de pièces paramétrées (opus_lib.Kitbag). fix : cherche le dehors de chaque
        pièce ; non pour une nappe ouverte, déjà dans le bon sens. sheets : les matières qui sont des
        nappes ouvertes, quand le reste du sac ne l'est pas."""
        parts, obs = bag.parts, []
        for loose in (False, True):
            some = L.Kitbag()
            some.parts = {m: v for m, v in parts.items() if (m in sheets) == loose}
            obs += some.objects(name, angle, fix and not loose)
        bag.parts = {}
        self.pieces.setdefault(piece, []).extend(obs)
        return obs

    # --- fin

    def finish(self, out, titre, texte, tete=(0.0, 1.655, -0.02), rayon=0.205, tour=0.0, size=None, **more):
        if self.draped and 'bras_g' not in self.pieces and 'bras_g' not in self.absent:
            self.pieces['bras_g'] = P.mirror(self.pieces['bras_d'])
        for cloth, names in self.draped:       # rien de ce qu'elles couvrent n'en ressort
            for name in names:
                self.beneath(cloth, 'torse', name, 0.003, 0.045)
            if not hasattr(cloth, 'hole'):
                self.covered(cloth)
        if not any(ob.name.startswith('avant_bras_nu') for ob in self.pieces['avant_bras_d']):
            self.wrists()
        pieces = {k: v for k, v in self.pieces.items() if v}
        for name in ('bras', 'avant_bras', 'cuisse', 'tibia', 'pied'):
            if name + '_d' in pieces and name + '_g' not in pieces and name + '_g' not in self.absent:
                pieces[name + '_g'] = P.mirror(pieces[name + '_d'])
        if 'poing' in pieces and 'poing_g' not in pieces:
            pieces['poing_g'] = P.mirror(pieces['poing'])
        s, hip = A.SHOULDER, A.HIP
        rest = {'torse': (0, (0, 0, 0)), 'tete': (0, (0, 0, 0)), 'bas': (0, (0, 0, 0))}
        for side, sx in (('d', 1), ('g', -1)):
            g = 1 if sx > 0 else 2
            rest['bras_' + side] = (g, (sx * s[0], s[1], 0))
            rest['avant_bras_' + side] = (g + 2, (0, 1, 0))
            rest['poing' if sx > 0 else 'poing_g'] = (g + 4, (0, 1, 0))
            rest['cuisse_' + side] = (0, (sx * hip[0], hip[1], 0))
            rest['tibia_' + side] = (7, (sx * hip[0], hip[1] + KN, 0))
            rest['pied_' + side] = (7, (sx * hip[0], hip[1] + KN, 0))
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
        seams = [(hole, [ob.name for ob in hole.cloths if not ob.name.endswith('_envers')], {name: s for name in {n for q, n in self.seams if q is hole} for piece, s in (('bras_d', 1), ('bras_g', -1)) if name in {ob.name for ob in self.pieces.get(piece, ())}})
                 for hole in {id(q): q for q, _ in self.seams}.values() if hole.line]
        counts = P.finish(pieces, out, self.recipes, self.swatches, tones=lambda *k: Co.one_tone(seams, *k), size=size, samples=8 if self.draft else 20, density=density, regions=regions, shadows=self.shadows, lift=self.lift, rest=rest, quick=self.draft, **more)
        info = {'nom': self.nom, 'titre': titre, 'texte': texte, 'pose': self.pose, 'tete': list(tete), 'rayon': rayon, 'tour': tour, 'aisselle': [round(float(v), 4) for v in self.armpit[:2]] if hasattr(self, 'armpit') else None, 'triangles': int(sum(counts.values()))}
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


def teeth(t):
    """Dents du haut : V en travers (mm), S vers le bas (mm)."""
    w = 6.4
    k = np.floor(t.V / w)
    x = np.abs((t.V / w) % 1 - 0.5) * 2
    c = np.tile(np.array((198, 180, 146), F), (len(t), 1)) * (0.95 + 0.06 * np.sin(k * 2.7 + 1))[:, None]
    c = L.mix(c, (92, 56, 44), L.step(0.84, 1.0, x + 0.10 * L.step(6, 9, t.S)) * 0.8)
    return L.mix(c, (150, 78, 66), L.step(3.2, 1.5, t.S - 1.6 * x * x)), np.zeros(len(t), F)


def _flip(t):
    """Les mêmes points de texture, vus dans le miroir."""
    m = np.array([-1, 1, 1], F)
    other = T.Texels(**t.__dict__)
    other.P, other.N, other.F = t.P * m, t.N * m, t.F * m
    return other


def main(numero, nom, choix):
    """Lance un choix : pnj_NN.py <choix> [sortie] [brouillon]. choix : {1: fonction(brouillon, sortie)}."""
    args = [a for a in sys.argv[1:] if a != 'brouillon']
    k = int(args[0])
    out = args[1] if len(args) > 1 else '/tmp/hab/out/%02d-%s-%d' % (numero, nom, k)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    choix[k]('brouillon' in sys.argv, out)
