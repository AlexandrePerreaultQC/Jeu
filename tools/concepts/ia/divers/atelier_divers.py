"""Atelier du convoi, de la météorite, de la couronne et du rituel : celui du village (../village/atelier.py, objets.py), avec en plus

- des pièces qui bougent : chacune se construit à sa place, puis s'écrit autour de son pivot (Mobile.pivot) ;
- des pièces semées : une seule maille, posée plusieurs fois (Mobile.semer), en nœuds « nom__07 » du .glb ;
- des pièces de lumière (Mobile.legere) : des images qui s'ajoutent au fond, sans ombre ni recoin ;
- un ombrage pièce par pièce (Mobile.groupes), pour ce qui n'est à côté que dans le fichier ;
- de quoi sertir une pierre, dresser une flamme, tracer un anneau de lumière, fendre une sphère en plaques.

Mètres, y en haut. python eNNN_nom.py <dossier> [choix] [brouillon] écrit NNN-k.glb et NNN-k.json."""
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '../village'), os.path.join(HERE, '..')]

import numpy as np  # noqa: E402

import matieres_divers as D  # noqa: E402
import atelier as At  # noqa: E402
from atelier import *  # noqa: E402,F401,F403
from objets import *  # noqa: E402,F401,F403
import garder  # noqa: E402
import objets as Ob  # noqa: E402

Ch = At.Ch
Ch.AIRY |= set(D.SANS_OMBRE)
Ch.SOFT.update({m: 0.0 for m in D.SANS_OMBRE})
Ch.SOFT.update({'joint%d' % k: 0.25 for k in (1, 2, 3)})
Ch.SOFT.update(velours=0.50, or_royal=0.75, plume=0.8, rubis=0.35, braise=0.25, saphir=0.35, eau_marine=0.35, nacre=0.6, lave=0.35, ambre=0.45, verre_mer=0.45)
TAU = 2 * math.pi


def tourne(yaw=0.0, pitch=0.0, roll=0.0):
    return turn(yaw, pitch, roll)


def quaternion(m):
    """D'une rotation à un quaternion glTF (x, y, z, w)."""
    m = np.asarray(m, float)
    t = np.trace(m)
    if t > 0:
        s = math.sqrt(t + 1) * 2
        q = ((m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4)
    else:
        i = int(np.argmax(np.diag(m)))
        j, k = (i + 1) % 3, (i + 2) % 3
        s = math.sqrt(max(1 + m[i, i] - m[j, j] - m[k, k], 1e-12)) * 2
        q = [0.0] * 4
        q[i], q[j], q[k], q[3] = s / 4, (m[j, i] + m[i, j]) / s, (m[k, i] + m[i, k]) / s, (m[k, j] - m[j, k]) / s
    q = np.asarray(q, float)
    return [float(x) for x in q / np.linalg.norm(q)]


class Mobile(Objet):
    """Un objet dont des pièces bougent, se répètent ou ne sont que lumière."""

    def __init__(self, nom, graine=1):
        super().__init__(nom, graine)
        self.pivots, self.semis, self.legeres, self.groupes = {}, {}, set(), None
        self.sans_ombre = set()                                                         # pièces qui ne se posent pas au sol (une roche en plein ciel)
        self.pas_d_ombre = 0.02                                                              # finesse de l'ombre au sol (m)
        self.force, self.moins = 0.80, 0.22                                                   # l'ombre des recoins : sa force, la clarté qui reste au fond
        self.cube = 0.045                                                                    # le plus petit cube de l'ombrage (m)

    def legere(self, nom):
        self.legeres.add(nom)
        return self.partie(nom)

    def pivot(self, nom, at):
        self.pivots[nom] = np.asarray(at, float)
        return self

    def semer(self, nom, places):
        """places : [(où, (cap, tangage, roulis), taille), …] ; la maille de « nom » est faite autour de l'origine."""
        self.semis[nom] = [(np.asarray(p, float), tuple(a), float(k)) for p, a, k in places]
        return self

    def boite(self):
        v = [p[0] for nom, bag in self.objects.items() if nom not in self.legeres and nom not in self.semis for parts in bag.mats.values() for p in parts]
        for nom, places in self.semis.items():
            if nom in self.legeres:
                continue
            q = np.concatenate([p[0] for parts in self.objects[nom].mats.values() for p in parts])
            v += [q @ (turn(*a) * k).T + at for at, a, k in places]
        v = np.concatenate(v)
        return v.min(0), v.max(0)

    def _semees(self):
        """Les pièces semées, chacune à toutes ses places."""
        out = {}
        for nom, places in self.semis.items():
            b = Bag()
            for at, a, k in places:
                b.merge(self.objects[nom], at, *a, k)
            out[nom] = b
        return out

    def ombre(self, path, marge=0.8, pas=None):
        tout = self.objects
        self.objects = {k: v for k, v in {**tout, **self._semees()}.items() if k not in self.legeres and k not in self.sans_ombre}
        semis, self.semis = self.semis, {}
        try:
            return super().ombre(path, marge, pas or self.pas_d_ombre)
        finally:
            self.objects, self.semis = tout, semis

    def ombrer(self, brouillon=False):
        """groupes : [([noms], hauteur dont on les lève : 0, posés au sol), …] ; sinon toutes les pièces ensemble, les semées à part."""
        tout = self.objects
        seules = [([n], float(q[0][0][1]) / q[0][2]) for n, q in self.semis.items() if n not in self.legeres]     # à la hauteur où elles se posent
        groupes = self.groupes or [([n for n in tout if n not in self.semis and n not in self.legeres], 0.0)]
        for noms, leve in groupes + [g for g in seules if not any(g[0][0] in q[0] for q in (self.groupes or []))]:
            here = {n: tout[n] for n in noms if n in tout and n not in self.legeres}
            v = np.concatenate([p[0] for bag in here.values() for parts in bag.mats.values() for p in parts])
            for p in (q for bag in here.values() for parts in bag.mats.values() for q in parts):
                p[0][:, 1] += leve
            self.objects = here
            self.shade(cell=max(self.cube, float(np.ptp(v, axis=0).max()) / self.finesse) * (1.8 if brouillon else 1.0), strength=self.force, least=self.moins)
            for p in (q for bag in here.values() for parts in bag.mats.values() for q in parts):
                p[0][:, 1] -= leve
        self.objects = tout

    def finir(self, dossier, brouillon=False):
        for bag in self.objects.values():                                                     # des tableaux à soi : l'ombrage et le pivot les déplacent
            for mat, parts in bag.mats.items():
                bag.mats[mat] = [(np.array(v, float), f, uv, c, n) for v, f, uv, c, n in parts]
        lo, hi = self.boite()
        self.ombrer(brouillon)
        os.makedirs(dossier, exist_ok=True)
        lu = lambda bags: sum(b.triangles() for b in bags)
        plus = dict(boite=[[round(float(x), 3) for x in lo], [round(float(x), 3) for x in hi]], triangles=lu(self.objects.values()),
                    triangles_poses=lu({**self.objects, **self._semees()}.values()),
                    pivots={n: [round(float(x), 4) for x in p] for n, p in self.pivots.items()}, semis={n: len(p) for n, p in self.semis.items()}, legeres=sorted(self.legeres))
        if self.pose:
            plus['ombre'] = self.ombre(os.path.join(dossier, self.name + '_ombre.png'))
        for nom, at in self.pivots.items():
            for p in (q for parts in self.objects[nom].mats.values() for q in parts):
                p[0][:] -= at
        path = self.write(dossier, At.IMAGES, {}, {**plus, **self.arret})
        glb = os.path.join(dossier, self.name + '.glb')
        about, data = garder.read(glb)
        for node in list(about['nodes']):
            nom = node['name']
            if nom in self.pivots:
                node['translation'] = [float(x) for x in self.pivots[nom]]
            for k, (at, a, size) in enumerate(self.semis.get(nom, [])):
                one = node if k == 0 else {'name': '%s__%02d' % (nom, k), 'mesh': node['mesh']}
                one.update(translation=[float(x) for x in at], rotation=quaternion(turn(*a)), scale=[size] * 3)
                if k:
                    about['nodes'].append(one)
                    about['scenes'][0]['nodes'].append(len(about['nodes']) - 1)
        garder.write(glb, about, data)
        return path


def sortir(CHOIX, argv):
    """python eNNN_nom.py <dossier> [choix,…] [brouillon]"""
    dossier = os.path.abspath(argv[1])
    voulus = [int(k) for k in argv[2].split(',')] if len(argv) > 2 and argv[2][0].isdigit() else sorted(CHOIX['choix'])
    os.makedirs(dossier, exist_ok=True)
    for k in voulus:
        t0 = time.time()
        e = Mobile('%s-%d' % (CHOIX['numero'], k), CHOIX['numero'] * 10 + k)
        CHOIX['choix'][k]['fait'](e)
        lo, hi = e.boite()
        manque = [m for b in e.objects.values() for m in b.mats if not os.path.exists(os.path.join(At.IMAGES, m + '_a.png'))]
        if manque:
            At.V.make(At.IMAGES, sorted(set(manque)))
        e.finir(dossier, 'brouillon' in argv)
        poses = sum(b.triangles() for n, b in {**e.objects, **e._semees()}.items())
        print('=== %s-%d %.1f s | x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f | %d triangles posés%s' % (CHOIX['numero'], k, time.time() - t0, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], poses,
                                                                                                    ' | boîte %s' % (CHOIX['boite'],) if 'boite' in CHOIX else ''))


# --- Lumière --------------------------------------------------------------------------------------------------

def carte(bag, mat, at, haut, large, cap=0.0, case=0, cases=4, tint=1.0, penche=0.0):
    """Une carte debout (flamme), son pied en « at » ; case : laquelle des images côte à côte."""
    s = np.array((math.cos(math.radians(cap)), 0.0, -math.sin(math.radians(cap))))
    n = np.cross(s, Y)
    up = unit(Y + n * penche)
    at = np.asarray(at, float)
    q = [at - s * large / 2, at + s * large / 2, at + s * large / 2 + up * haut, at - s * large / 2 + up * haut]
    u0, u1 = (case + 0.01) / cases, (case + 0.99) / cases
    return bag.add(mat, q, ((0, 1, 2), (0, 2, 3)), ((u0, 0.995), (u1, 0.995), (u1, 0.005), (u0, 0.005)), tint, np.repeat(n[None], 4, 0))


def flamme(bag, fam, at, haut, large=None, cap=0.0, case=0, tint=1.0, plans=2):
    """Une flamme d'âme : deux ou trois cartes croisées, chacune avec son image."""
    for k in range(plans):
        carte(bag, 'flamme%d' % fam, at, haut, large or haut * 0.44, cap + 180.0 * k / plans, (case + k) % 4, 4, tint)
    return bag


def disque(bag, mat, r, y=0.0, n=40, centre=(0, 0), tint=1.0, rangs=(0.0, 1.0)):
    """Un disque à plat, son image vue de dessus (nord en haut)."""
    a = np.linspace(0, TAU, n + 1)
    q = np.asarray(rangs, float)
    P = np.stack([centre[0] + np.sin(a)[:, None] * q * r, np.full((n + 1, len(q)), float(y)), centre[1] + np.cos(a)[:, None] * q * r], -1)
    uv = np.stack([0.5 + 0.5 * np.sin(a)[:, None] * q, 0.5 + 0.5 * np.cos(a)[:, None] * q], -1)
    return grid(bag, mat, P, uv, np.broadcast_to(teinte(tint), P.shape), np.broadcast_to(Y, P.shape))


def couronne_plate(bag, mat, r0, r1, y=0.0, n=64, tint=1.0, tours=1.0, u0=0.0, centre=(0, 0), rangs=2, haut=None, tuile=False):
    """Un anneau à plat, vu de dessus : x de l'image autour (tours fois), y du dehors (r1, en haut de l'image) vers le dedans (r0).
    haut(angle, part) : sa hauteur ; tuile : l'image se répète selon sa taille au lieu de couvrir l'anneau."""
    a = np.linspace(0, TAU, n + 1)
    t = np.linspace(0, 1, rangs)
    r = r1 + (r0 - r1) * t
    P = np.stack([centre[0] + np.sin(a)[:, None] * r, np.full((n + 1, rangs), float(y)), centre[1] + np.cos(a)[:, None] * r], -1)
    if haut is not None:
        P[..., 1] += haut(a[:, None], t[None])
    if tuile:
        uv = P[..., (0, 2)] / np.asarray(TILE[mat])
    else:
        uv = np.stack([np.repeat((u0 + a / TAU * tours)[:, None], rangs, 1), np.repeat((0.004 + 0.992 * t)[None], n + 1, 0)], -1)
    N_ = np.broadcast_to(Y, P.shape)
    return grid(bag, mat, P, uv, np.broadcast_to(teinte(tint), P.shape), N_, True)


def trait_rond(bag, fam, nom, r, large, y=0.0, n=72, tint=1.0, u0=0.0, mat=None, dehors=True):
    """Une frise à plat autour d'un cercle ; dehors : son haut vers le dehors. Elle se referme : un nombre entier de motifs."""
    motif = {'tresse': 0.24, 'anneaux': 0.12, 'spirales': 0.16, 'torsade': 0.16, 'entailles': 0.06, 'corbeaux': 0.16, 'cable': 0.04, 'quatrefeuilles': 0.096, 'losanges': 0.08, 'pampre': 0.24, 'arcs': 0.056 * 0.96 / 0.952,
             'tours': 0.096, 'rosettes': 0.096, 'perles': 0.06, 'vagues': 0.096, 'ecailles': 0.04, 'cordage': 0.10, 'baleines': 0.32, 'coquilles': 0.08, 'mailles': 0.064, 'ronds': 0.08, 'poissons': 0.24}[nom]
    row = At.V.FRISES[fam].index(nom)
    taille = large / 0.12
    fois = max(1, round(TAU * r / (motif * taille)))
    a = np.linspace(0, TAU, n + 1)
    edge = np.array((r + large / 2, r - large / 2)) if dehors else np.array((r - large / 2, r + large / 2))
    P = np.stack([np.sin(a)[:, None] * edge, np.full((n + 1, 2), float(y)), np.cos(a)[:, None] * edge], -1)
    v = (row + np.array((0.012, 0.988))) / 8
    sens = 1.0 if dehors else -1.0
    uv = np.stack([np.repeat((u0 + sens * a / TAU * fois * motif / 0.96)[:, None], 2, 1), np.repeat(v[None], n + 1, 0)], -1)
    return grid(bag, mat or 'trait%d' % fam, P, uv, np.broadcast_to(teinte(tint), P.shape), np.broadcast_to(Y, P.shape), dehors)


def tuyau(bag, mat, r, y0, y1, n=28, tint=1.0, tours=1.0, rangs=2, evase=1.0, dedans=False):
    """Un cylindre de lumière debout : x de l'image autour, y du haut (en haut de l'image) vers le bas."""
    a = np.linspace(0, TAU, n + 1)
    t = np.linspace(0, 1, rangs)
    q = r * (evase + (1 - evase) * t)
    P = np.stack([np.sin(a)[:, None] * q, np.repeat((y1 + (y0 - y1) * t)[None], n + 1, 0), np.cos(a)[:, None] * q], -1)
    uv = np.stack([np.repeat((a / TAU * tours)[:, None], rangs, 1), np.repeat((0.002 + 0.996 * t)[None], n + 1, 0)], -1)
    N_ = np.broadcast_to(np.stack([np.sin(a), 0 * a, np.cos(a)], 1)[:, None], P.shape)
    return grid(bag, mat, P, uv, np.broadcast_to(teinte(tint), P.shape), N_)


# --- Pierres, sertis, sphères ---------------------------------------------------------------------------------------

def cabochon(bag, mat, at, normale, r, haut=0.55, ovale=1.0, tint=1.0, cotes=12, rangs=4, haut_=Y, serti=None, griffes=0, facettes=False):
    """Une pierre bombée posée sur une face ; ovale : sa hauteur pour une largeur de 1 ; serti : (matière, teinte, largeur) du bord qui la tient."""
    m = face(normale, haut_)
    q = np.linspace(0, np.pi / 2, rangs + 1)
    a = np.linspace(0, TAU, cotes + 1)
    ring = lambda k: (np.cos(q[k]), np.sin(q[k]) ** 0.9)
    v, uv, n = [], [], []
    for k in range(rangs + 1):
        c, s = ring(k)
        p = np.stack([np.cos(a) * r * c, np.sin(a) * r * c * ovale, np.full(cotes + 1, r * haut * s)], 1)
        v.append(p)
        uv.append(p[:, :2] / np.asarray(TILE[mat]) + 0.37 + 0.31 * r)
        n.append(unit(np.stack([np.cos(a) * c, np.sin(a) * c / ovale, np.full(cotes + 1, s + 0.12)], 1)))
    P = np.stack(v, 1)
    b = Bag()
    grid(b, mat, P, np.stack(uv, 1), np.broadcast_to(teinte(tint), P.shape), np.stack(n, 1), True)
    if facettes:
        parts = b.mats[mat]
        for i, (vv, f, u, c, nn) in enumerate(parts):
            g = f.ravel()
            fn = unit(np.cross(vv[f[:, 1]] - vv[f[:, 0]], vv[f[:, 2]] - vv[f[:, 0]]))
            parts[i] = (vv[g], np.arange(len(g)).reshape(-1, 3), u[g], c[g], np.repeat(fn, 3, 0))
    if serti is not None:
        sm, st, large = serti
        prof = ((1.00, 0.00), (1.00 + large * 0.9, 0.10), (1.00 + large, 0.24), (1.00 + large * 0.45, 0.42), (0.97, 0.40))
        P = np.stack([np.stack([np.cos(a) * r * k, np.sin(a) * r * k * (ovale + (k - 1) * (1 - ovale) if k > 1 else ovale), np.full(cotes + 1, r * haut * h * 1.4)], 1) for k, h in prof], 1)
        sheet_ronde(b, sm, P, st)
        for k in range(griffes):
            w = TAU * (k + 0.5) / griffes
            p = np.array((np.cos(w), np.sin(w) * ovale, 0)) * r
            boule(b, sm, p * 1.02 + (0, 0, r * haut * 0.55), r * 0.17, np.clip(teinte(st) * 1.1, 0, 1), 6, 4)
    return bag.merge(b, at, matrix=m)


def sheet_ronde(bag, mat, P, tint=1.0, couture=True):
    """Une nappe (nu, nv, 3) refermée sur elle-même en u : normales lissées à la couture, tournées vers le dehors (u x v)."""
    P = np.asarray(P, float)
    e1 = np.empty_like(P)
    e1[1:-1] = P[2:] - P[:-2]
    e1[0] = e1[-1] = P[1] - P[-2]
    e2 = np.gradient(P, axis=1)
    N_ = unit(np.cross(e1, e2))
    su = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).max(1))]) / TILE[mat][0]
    sv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0))]) / TILE[mat][1]
    if couture:
        su = su / su[-1] * max(1, round(su[-1])) if su[-1] > 0.6 else su
    uv = np.stack(np.meshgrid(su, sv, indexing='ij'), -1)
    c = np.asarray(tint, float)
    c = np.broadcast_to(c[..., None] if c.ndim == 2 else c, P.shape)
    return grid(bag, mat, P, uv, c, N_, True)


def ruban_rond(bag, mat, profil, n=48, tint=1.0, tour=(0, 360), ondule=None, tuile=None, facteur=1.0):
    """Une forme ronde autour de y : profil [(rayon, hauteur)] parcouru le dehors à droite (de bas en haut pour une face vue du dehors) ;
    ondule(angle, rayon, hauteur) -> (rayon, hauteur)."""
    a = np.radians(np.linspace(*tour, n + 1))
    prof = np.asarray(profil, float)
    R, H = np.broadcast_to(prof[:, 0], (n + 1, len(prof))), np.broadcast_to(prof[:, 1], (n + 1, len(prof)))
    if ondule is not None:
        R, H = ondule(a[:, None], R, H)
    P = np.stack([np.sin(a)[:, None] * R, H, np.cos(a)[:, None] * R], -1)
    e1, e2 = np.gradient(P, axis=0), np.gradient(P, axis=1)
    if abs(tour[1] - tour[0] - 360) < 1e-6:
        e1[0] = e1[-1] = (P[1] - P[-2]) / 2
    N_ = unit(np.cross(e1, e2))
    big = float(prof[:, 0].max()) * facteur
    tu, tv = tuile or TILE[mat]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
    around = (a - a[0]) * big / tu
    if abs(tour[1] - tour[0] - 360) < 1e-6:
        around = around / around[-1] * max(1, round(around[-1]))
    uv = np.stack([np.repeat(around[:, None], len(prof), 1), np.repeat((-s / tv)[None], n + 1, 0)], -1)
    c = np.asarray(tint, float)
    c = np.broadcast_to(c[None] if c.ndim == 2 and len(c) == len(prof) else c, P.shape)
    return grid(bag, mat, P, uv, c, N_, True)


def ico(sub):
    """Une boule de triangles égaux, plus fine que celles de chantier.py."""
    if sub in Ch._ICO:
        return Ch._ICO[sub]
    Ch._ICO[sub] = Ch._ico(sub)
    return Ch._ICO[sub]


def bruit3(p, seed, scale=1.0, octaves=4, gain=0.5):
    """Un bruit lisse en volume (des ondes qui se croisent en tous sens) : -1 à 1 environ."""
    rng = np.random.default_rng(seed)
    p = np.asarray(p, float)
    out, amp, total = np.zeros(len(p)), 1.0, 0.0
    for o in range(octaves):
        k = scale * 2.0 ** o
        q = np.zeros(len(p))
        for _ in range(7):
            d = unit(rng.normal(size=3))
            w = rng.uniform(0.7, 1.3) * k
            q += np.sin(p @ d * w + rng.uniform(0, TAU) + 1.3 * np.sin(p @ unit(rng.normal(size=3)) * w * 0.7 + rng.uniform(0, TAU)))
        out += amp * q / 7 * 1.9
        total += amp
        amp *= gain
    return out / total


def fibonacci(n):
    """n points bien répartis sur une boule."""
    i = np.arange(n) + 0.5
    y = 1 - 2 * i / n
    a = math.pi * (1 + 5 ** 0.5) * i
    r = np.sqrt(1 - y * y)
    return np.stack([np.cos(a) * r, y, np.sin(a) * r], 1)


def boite_uv(v, n, mat, k=1.0):
    """Coordonnées d'image selon la face la plus proche (une par sommet)."""
    big = np.abs(n)
    ax = big.argmax(1)
    uv = np.where((ax == 0)[:, None], v[:, (2, 1)], np.where((ax == 1)[:, None], v[:, (0, 2)], v[:, (0, 1)]))
    return uv / np.asarray(TILE[mat]) * k


def lisses(v, f):
    """Normales douces d'une maille."""
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    n = np.zeros_like(v)
    for k in range(3):
        np.add.at(n, f[:, k], fn)
    return unit(n)


def maille(bag, mat, v, f, tint=1.0, doux=0.0, tuile=1.0):
    """Une maille quelconque : l'image plaquée face par face ; doux : 0, facettes ; 1, toute lisse."""
    v, f = np.asarray(v, float), np.asarray(f, int)
    c = np.asarray(tint, float)
    c = np.broadcast_to(c[:, None] if c.ndim == 1 and len(c) == len(v) and len(c) != 3 else c, v.shape)
    g = f.ravel()
    fn = unit(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]))
    n = np.repeat(fn, 3, 0)
    if doux > 0:
        n = unit(n * (1 - doux) + lisses(v, f)[g] * doux)
    p = v[g]
    return bag.add(mat, p, np.arange(len(g)).reshape(-1, 3), boite_uv(p, np.repeat(fn, 3, 0), mat, 1 / tuile), c[g], n)


def alleger(v, f, triangles, couleurs=None):
    """La même forme avec moins de triangles (pyfqmr) ; couleurs : relues au sommet d'origine le plus proche."""
    import pyfqmr
    s = pyfqmr.Simplify()
    s.setMesh(np.asarray(v, float), np.asarray(f, np.int32))
    s.simplify_mesh(target_count=int(triangles), aggressiveness=5, preserve_border=True, verbose=0)
    v2, f2, _ = s.getMesh()
    v2, f2 = np.asarray(v2, float), np.asarray(f2, int)
    if couleurs is None:
        return v2, f2
    from scipy.spatial import cKDTree
    return v2, f2, np.asarray(couleurs, float)[cKDTree(v).query(v2)[1]]


def cristal(bag, mat, pied, sens, long, r, rng, tint=1.0, cotes=6, pointe=0.30, ronge=0.10):
    """Un cristal : un prisme à pans inégaux, sa pointe taillée de biais."""
    pied, d = np.asarray(pied, float), unit(sens)
    u = unit(np.cross(d, rng.normal(size=3)))
    w = np.cross(d, u)
    a = np.sort((np.arange(cotes) + rng.uniform(-0.22, 0.22, cotes)) / cotes) * TAU
    q = rng.uniform(1 - ronge * 1.6, 1.0 + ronge, cotes)
    ring = lambda k, h: pied + d * (h * long)[:, None] + (np.cos(a) * q * r * k)[:, None] * u + (np.sin(a) * q * r * k)[:, None] * w
    low = ring(0.90, np.zeros(cotes))
    high = ring(1.0, 1 - pointe + rng.uniform(-0.09, 0.07, cotes))
    tip = pied + d * long + (u * rng.uniform(-0.25, 0.25) + w * rng.uniform(-0.25, 0.25)) * r
    v = np.vstack([low, high, [tip]])
    i = np.arange(cotes)
    j = (i + 1) % cotes
    f = np.concatenate([np.stack([i, j, cotes + j], 1), np.stack([i, cotes + j, cotes + i], 1), np.stack([cotes + i, cotes + j, np.full(cotes, 2 * cotes)], 1)])
    t = teinte(tint)
    c = np.vstack([np.tile(t * 0.62, (cotes, 1)), np.tile(t * 0.95, (cotes, 1)), [np.clip(t * 1.2, 0, 1)]])
    return maille(bag, mat, v, f, np.clip(c, 0, 1))


# --- Orfèvrerie, forge ------------------------------------------------------------------------------------------------

MOTIFS = {'tresse': 0.24, 'runes': 0.96, 'anneaux': 0.12, 'spirales': 0.16, 'torsade': 0.16, 'entailles': 0.06, 'corbeaux': 0.16, 'cable': 0.04, 'merlons': 0.06, 'quatrefeuilles': 0.096, 'losanges': 0.08, 'pampre': 0.24,
          'arcs': 0.056 * 0.96 / 0.952, 'tours': 0.096, 'rosettes': 0.096, 'perles': 0.06, 'vagues': 0.096, 'ecailles': 0.04, 'cordage': 0.10, 'baleines': 0.32, 'coquilles': 0.08, 'mailles': 0.064, 'ronds': 0.08, 'poissons': 0.24}


def frise_autour(bag, fam, nom, rayon, y0, y1, tint=1.0, n=40, retrait=0.0008, mat=None, dedans=False, part=(0.0, 1.0), u0=0.0):
    """Une frise tout autour d'une forme ronde (rayon(y)), refermée sur un nombre entier de motifs ; dedans : sur la face du dedans."""
    a = np.linspace(0, TAU, n + 1)
    s = -1.0 if dedans else 1.0
    ys = (y1, y0)
    r = [rayon(y) + s * retrait for y in ys]
    P = np.stack([np.stack([np.sin(s * a) * q, np.full(n + 1, y), np.cos(s * a) * q], 1) for q, y in zip(r, ys)], 1)
    N_ = np.stack([np.sin(s * a), 0 * a, np.cos(s * a)], 1) * s
    haut = math.hypot(r[0] - r[1], y1 - y0) / (part[1] - part[0])
    fois = max(1, round(TAU * sum(r) / 2 / (MOTIFS[nom] * haut / 0.12)))
    v = (At.V.FRISES[fam].index(nom) + 0.012 + 0.976 * np.asarray(part, float)) / 8
    uv = np.stack([np.repeat((u0 + a / TAU * fois * MOTIFS[nom] / 0.96)[:, None], 2, 1), np.repeat(v[None], n + 1, 0)], -1)
    return grid(bag, mat or 'orfevre%d' % fam, P, uv, np.broadcast_to(teinte(tint), P.shape), np.broadcast_to(N_[:, None], P.shape))


def barre_torse(bag, mat, r, y, gros, tours, tint=1.0, n=0, cotes=4, plat=1.0, doux=False):
    """Un cercle de barre carrée, tordue à chaud : tours, le nombre de torsions sur un tour."""
    n = n or tours * 8
    a = np.linspace(0, TAU, n + 1)
    out = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
    q = -(np.arange(cotes) + 0.5) / cotes * TAU
    sect = np.stack([np.cos(q), np.sin(q) * plat], 1) * gros
    return sweep(bag, mat, out * r + Y * y, sect, out, tint, flat=not doux, twist=a * tours, caps=False)


def torse(bag, mat, points, rayons, tours, lobes=3, creux=0.24, tint=1.0, n=24, cotes=0, plat=1.0):
    """Une tige à lobes tordue sur elle-même (corne de narval, câble de fer) le long d'une courbe."""
    p = spline(points, n)
    k = cotes or lobes * 3
    q = -np.arange(k) / k * TAU
    f = 1 - creux * (0.5 - 0.5 * np.cos(lobes * q))
    r = along(rayons, n)
    big = max(r.max(), 1e-6)
    sect = np.stack([np.cos(q) * f, np.sin(q) * f * plat], 1) * big
    t = np.asarray(tint, float)
    if t.ndim == 2:
        t = np.stack([along(t[:, i], n) for i in range(3)], 1)
    return sweep(bag, mat, p, sect, None, t, scale=np.stack([r, r], 1) / big, twist=np.linspace(0, tours * TAU, n))


def plume_d_acier(bag, pied, monte, dehors, long, large, rng, evase=0.30, retour=0.10, cote=1, entailles=2, tint=1.0, hampe_=0.0032, n=11, sabre=0.10):
    """Une plume forgée : sa tige nue au pied, deux demi-lames de barbes gravées, l'une plus large (cote : laquelle), fendues par endroits. evase : de combien
    elle s'ouvre vers « dehors » (part de sa longueur), retour : sa pointe revient ; sabre : elle se courbe de côté."""
    pied, d0 = np.asarray(pied, float), unit(monte)
    o = unit(np.asarray(dehors, float) - d0 * np.dot(dehors, d0))
    s_ = np.cross(d0, o)
    fentes = np.sort(rng.uniform(0.40, 0.82, entailles))
    t = np.unique(np.concatenate([np.linspace(0, 0.86, n), (0.91, 0.95, 0.98, 1.0), *[(f - 0.050, f, f + 0.012) for f in fentes]]).clip(0, 1))
    axe = pied + d0 * (t * long * (1 - 0.06 * t ** 2))[:, None] + o * (long * (evase * t ** 1.6 - retour * t ** 4))[:, None] + s_ * (cote * sabre * long * t ** 2)[:, None]
    dd = unit(np.gradient(axe, axis=0))
    nn = unit(np.cross(s_, dd)) * (1 if np.dot(np.cross(s_, dd[0]), o) > 0 else -1)
    side = unit(np.cross(nn, dd))
    side = side * np.sign(side @ s_)[:, None]
    bout = np.sqrt(np.clip(1 - (np.clip(t - 0.62, 0, 1) / 0.385) ** 2, 0, 1))
    corps = step(0.12, 0.30, t) ** 0.7 * (0.80 + 0.20 * step(0.2, 0.6, t)) * bout
    for sg in (-1, 1):
        w = large / 2 * corps * (1.12 if sg == cote else 0.62)
        cut = np.ones(len(t))
        for i, f in enumerate(fentes):
            if (i % 2 == 0) == (sg == cote):
                cut = np.where(np.abs(t - f) < 1e-9, 0.46, np.where(np.abs(t - f + 0.050) < 1e-9, 0.94, cut))
        w = np.maximum(w * cut, large * 0.010)
        u = np.array((0.0, 0.5, 1.0))
        back = 0.16 * large * u[None] ** 1.5 * step(0.1, 0.4, t)[:, None]                         # les barbes filent vers la pointe : le bord est en avance sur la tige
        P = axe[:, None] + side[:, None] * (sg * w[:, None] * u[None])[..., None] - nn[:, None] * (0.36 * w[:, None] * u[None] ** 1.6)[..., None] + dd[:, None] * (back * (t < 0.93)[:, None])[..., None]
        N_ = unit(np.repeat(nn[:, None], 3, 1) + side[:, None] * (sg * 0.62 * u)[None, :, None])
        uv = np.stack([np.repeat((t * long / 0.052)[:, None], 3, 1), np.repeat((0.03 + 0.95 * u)[None], len(t), 0)], -1)
        c = np.broadcast_to(teinte(tint) * (0.84 + 0.18 * t)[:, None, None], P.shape)
        flip = np.dot(np.cross(P[4, 1] - P[4, 0], P[5, 0] - P[4, 0]), nn[4]) < 0
        grid(bag, 'plume', P, uv, np.clip(c, 0, 1), N_, flip)
    k = np.linspace(0, 0.97, 6)
    q = np.stack([np.interp(k, t, axe[:, i]) for i in range(3)], 1)
    tube(bag, 'argent_vieux', q, (hampe_ * 1.30, hampe_, hampe_ * 0.72, hampe_ * 0.25), 5, up=o, tint=np.clip(teinte(tint), 0, 1), caps=False)
    return bag


def branche_de_corail(bag, pied, sens, long, r, rng, etage=0, tint=(1.0, 1.0, 1.0), dehors=None, fourches=3):
    """Une branche de corail qui se divise ; ses bouts ronds et pâles."""
    pied, d = np.asarray(pied, float), unit(sens)
    s = unit(np.cross(d, rng.normal(size=3)))
    p = [pied, pied + d * long * 0.5 + s * long * rng.uniform(-0.10, 0.10), pied + d * long + s * long * rng.uniform(-0.14, 0.14)]
    p = spline(p, 4)
    pale = np.clip(teinte(tint) * 1.0 + np.array((0.0, 0.30, 0.26)), 0, 1)
    c = np.stack([teinte(tint) * (0.70 if etage == 0 else 0.92), teinte(tint), teinte(tint), pale if etage >= 2 or fourches == 0 else teinte(tint)])
    fin = 0.62 if etage < 2 and fourches else 0.55
    tube(bag, 'corail', p, (r * (1.30 if etage == 0 else 1.0), r * 0.92, r * fin), 6, tint=np.clip(c, 0, 1), rng=rng, caps=False, bump=0.12, seed=int(rng.integers(999)))
    if etage >= 2 or fourches == 0:
        boule(bag, 'corail', p[-1], r * fin * 1.12, pale, 5, 3, 1.0, unit(p[-1] - p[-2]))
        return bag
    for k in range(fourches):
        a = TAU * (k + rng.uniform(-0.15, 0.15)) / max(fourches, 1) + rng.uniform(0, 1)
        w = unit(np.cos(a) * s + np.sin(a) * np.cross(d, s))
        way = unit(d + w * rng.uniform(0.55, 0.85) + (np.asarray(dehors, float) * 0.20 if dehors is not None else 0) + Y * 0.25)
        t = 1.0 if k == 0 else rng.uniform(0.45, 0.85)
        i = t * 3
        o = p[int(min(i, 2))] + (p[int(min(i, 2)) + 1] - p[int(min(i, 2))]) * (i - int(min(i, 2)))
        branche_de_corail(bag, o, way, long * rng.uniform(0.50, 0.68), r * fin * 0.96, rng, etage + 1, tint, dehors, fourches if etage == 0 else max(2, fourches - 1) if rng.random() < 0.6 else 0)
    return bag


def orienter(e, cap):
    """Tourne tout l'objet autour de la verticale, pivots et pièces semées compris (cap 90 : ce qui regardait +x regarde -z)."""
    m = np.round(turn(cap), 12) if cap % 90 == 0 else turn(cap)
    for nom in list(e.objects):
        if nom not in e.semis:
            e.objects[nom] = Bag().merge(e.objects[nom], matrix=m)
    e.pivots = {n: m @ p for n, p in e.pivots.items()}
    e.semis = {n: [(m @ p, (a[0] + cap, *a[1:]), k) for p, a, k in places] for n, places in e.semis.items()}
    return e


def retourner(e):
    """L'objet fait avec son devant vers +z regarde maintenant vers -z, l'avant du jeu."""
    return orienter(e, 180)


# --- Charronnage, ferrures -------------------------------------------------------------------------------------------

def ligature(bag, at, axe, r, large=0.06, corde=0.010, tint=1.0, carre=None, cotes=11):
    """Les tours de corde de l'atelier du village, en un seul manchon annelé : trois fois moins de triangles, le même dessin."""
    tours = max(2, int(large / (corde * 1.9)))
    a = np.linspace(0, TAU, (cotes if carre is None else 12) + 1)
    s, c = np.sin(a), np.cos(a)
    j = np.arange(2 * tours + 1)
    haut = np.where(j % 2 == 0, 0.25, 1.5) * corde
    y = (j / 2 / tours - 0.5) * large
    if carre is None:
        q = r + haut[None] * np.ones((len(a), 1))
    else:
        hx, hz = carre[0] + haut[None], carre[1] + haut[None]
        q = np.minimum(1 / np.maximum(np.abs(s)[:, None] / hx, np.abs(c)[:, None] / hz), np.hypot(hx, hz) * 0.94)
    P = np.stack([s[:, None] * q, np.broadcast_to(y + 0.12 * corde * np.sin(a[:, None] + j), q.shape), c[:, None] * q], -1)
    N_ = np.broadcast_to(np.stack([s, 0 * s, c], 1)[:, None], P.shape)
    rayon = float(np.mean(q))
    uv = np.stack([np.repeat((a / TAU * max(1, round(TAU * rayon / TILE['corde'][0])))[:, None], len(j), 1), np.repeat((j * 0.25)[None], len(a), 0)], -1)
    t = teinte(tint) * np.where(j % 2 == 0, 0.46, 1.0 - 0.07 * ((j // 2) % 2))[None, :, None]
    o = Bag()
    grid(o, 'corde', P, uv, np.broadcast_to(t, P.shape), N_, True)
    return bag.merge(o, at, matrix=vers(axe))


At.ligature = Ob.ligature = ligature                                                          # les objets du village s'en servent aussi, ici seulement


def balustre_fin(bag, a, haut, r, mat, tint, cotes=6):
    """Un balustre tourné, en peu de triangles."""
    prof = np.array([(1.0, 0.0), (1.0, 0.09), (0.52, 0.15), (0.98, 0.36), (0.80, 0.50), (0.46, 0.80), (0.95, 0.90), (0.95, 1.0)]) * (r, haut)
    return tournage(bag, mat, prof, a, Y, cotes, tint)


def sangle(bag, pts, dehors, large, epais=0.006, tint=1.0, mat='basane', n=0):
    """Une courroie libre : elle se voit des deux côtés."""
    dehors = np.asarray(dehors, float)
    bande(bag, mat, pts, dehors, large, epais / 2, tint, n=n)
    return bande(bag, mat, pts, -dehors, large, epais / 2, teinte(tint) * 0.8, n=n)


def frette(bag, mat, at, axe, demi, large=0.04, epais=0.006, tint=FER, clous=0.0, haut=Y):
    """Un collier de fer autour d'une pièce carrée ; demi : ses demi-largeurs (côté, haut)."""
    d = unit(axe)
    u = unit(np.asarray(haut, float) - d * np.dot(haut, d))
    w = np.cross(d, u)
    a, b = np.broadcast_to(np.asarray(demi, float), (2,))
    c = np.array(((0, -1), (-1, -1), (-1, 1), (1, 1), (1, -1), (0, -1)), float)
    pts = np.asarray(at, float) + c[:, :1] * a * w + c[:, 1:] * b * u
    bande(bag, mat, pts, unit(c[:, :1] * w + c[:, 1:] * u), large, epais, tint, caps=False)
    if clous:
        for s in (-1, 1):
            rivet(bag, np.asarray(at, float) + s * w * (a + epais), s * w, clous, mat, np.clip(teinte(tint) * 1.35, 0, 1))
    return bag


def chaine_le_long(bag, pts, maillon=0.045, fil=0.0055, mat='forge', tint=FER, cotes=4, n=9, serre=0.78):
    """Une chaîne qui suit une ligne (un chemin de points)."""
    p = np.asarray(pts, float)
    s = lengths(p)
    count = max(2, int(s[-1] / (maillon * serre)))
    lu = lambda q: np.array([np.interp(np.clip(q, 0, 1) * s[-1], s, p[:, k]) for k in range(3)])
    for i in range(count):
        at, d = lu((i + 0.5) / count), unit(lu((i + 0.7) / count) - lu((i + 0.3) / count))
        side = unit(np.cross(d, Y if abs(d[1]) < 0.9 else X))
        o = side if i % 2 else np.cross(d, side)
        w = np.cross(o, d)
        a = np.linspace(0, TAU, n)
        ring = at + np.sin(a)[:, None] * w * maillon * 0.30 + np.cos(a)[:, None] * d * maillon * 0.5
        tube(bag, mat, ring, fil, cotes, up=np.broadcast_to(o, ring.shape), tint=tint, caps=False)
    return bag


def frise_de_roue(bag, fam, nom, r, large, z, tint=1.0, n=40, mat=None):
    """Une frise en anneau sur la face (+z) d'une roue ou d'un disque debout."""
    o = Bag()
    trait_rond(o, fam, nom, r, large, 0.0, n, tint, mat=mat or 'frise%d' % fam)
    m = np.stack([X, Z, -Y], 1)                                                              # y (le dessus de la frise à plat) devient z
    return bag.merge(o, (0, 0, z), matrix=m)


# --- Lumière au sol, colonne, signes ----------------------------------------------------------------------------------

def jante(bag, mat, coupe, n=72, tint=1.0, ferme=True, tuile=None):
    """Un anneau de section anguleuse autour de y : coupe [(rayon, hauteur), …], le dehors à droite ; chaque pan garde ses arêtes."""
    c = [tuple(p) for p in coupe] + ([tuple(coupe[0])] if ferme else [])
    for p, q in zip(c, c[1:]):
        ruban_rond(bag, mat, [p, q], n, tint, tuile=tuile)
    return bag


def filet(bag, fam, pts, large, y=0.0, tint=1.0, ferme=True, normale=Y, mat=None):
    """Un trait de lumière qui suit une ligne (points (x, z) à la hauteur y, ou (x, y, z)) : le cœur vif, les bords fondus. tint : une couleur, ou une par point."""
    p = np.asarray(pts, float)
    if p.shape[1] == 2:
        p = np.stack([p[:, 0], np.full(len(p), float(y)), p[:, 1]], 1)
    if ferme:
        p = np.vstack([p, p[:1]])
    d = np.gradient(p, axis=0)
    if ferme:
        d[0] = d[-1] = p[1] - p[-2]
    s = unit(np.cross(np.broadcast_to(np.asarray(normale, float), p.shape), d))
    w = np.broadcast_to(np.asarray(large, float), (len(p),))[:, None] / 2
    P = np.stack([p - s * w, p + s * w], 1)
    c = np.asarray(tint, float)
    if c.ndim == 1 and len(c) == len(p) - ferme and len(c) != 3:
        c = np.append(c, c[:1]) if ferme else c
        c = np.repeat(c[:, None], 3, 1)
    c = np.broadcast_to(c[:, None] if c.ndim == 2 else teinte(c), P.shape)
    uv = np.broadcast_to(np.array(((0.5, 0.01), (0.5, 0.99))), (len(p), 2, 2))
    haut_ = np.asarray(normale, float)
    return grid(bag, mat or 'etincelle%d' % fam, P, uv, c, np.broadcast_to(haut_[:, None] if haut_.ndim == 2 else haut_, P.shape))


def rond(r, n=72, dec=0.0):
    """Les points d'un cercle à plat."""
    a = np.linspace(0, TAU, n, endpoint=False) + dec
    return np.stack([np.sin(a) * r, np.cos(a) * r], 1)


def noue(fn, n=360, tours=1, trou=0.10, large=0.05):
    """Une ligne fermée qui se croise (fn(angle) -> (x, z)) : ses points, et la clarté de chacun, éteinte là où un autre brin passe par-dessus."""
    t = np.linspace(0, TAU * tours, n, endpoint=False)
    p = np.stack(fn(t), 1)
    q = np.roll(p, -1, 0)
    d, e = q - p, q - p
    w = p[None] - p[:, None]
    den = d[:, None, 0] * e[None, :, 1] - d[:, None, 1] * e[None, :, 0]
    den = np.where(np.abs(den) < 1e-12, 1e-12, den)
    a = (w[..., 0] * e[None, :, 1] - w[..., 1] * e[None, :, 0]) / den
    b = (w[..., 0] * d[:, None, 1] - w[..., 1] * d[:, None, 0]) / den
    i, j = np.nonzero((a >= 0) & (a < 1) & (b >= 0) & (b < 1))
    far = np.minimum((i - j) % n, (j - i) % n) > 3
    s = lengths(np.vstack([p, p[:1]]))
    c = np.ones(n)
    passages = sorted({int(k) for k in i[far]})
    for rang, k in enumerate(passages):                                                     # un croisement sur deux, le long du brin : dessous
        if rang % 2:
            away = np.abs((s[:-1] - s[k] + s[-1] / 2) % s[-1] - s[-1] / 2)
            c *= step(large * 0.5 + trou * 0.35, large * 0.5 + trou, away)
    return p, c


def colonne(bag, fam, couches, haut=160.0, plans=5, y=0.0, rangs=(0.0, 0.6, 1.6, 3.4, 8.0, 24.0, 60.0, 110.0, 160.0), pied=0.35):
    """La colonne : des voiles debout qui se croisent sur l'axe, clairs au milieu, fondus aux bords. couches : [(rayon, force), …] ; pied : ce qui reste de clarté au sol."""
    x = np.linspace(-1, 1, 9)
    h = np.asarray(rangs, float) / 160.0 * haut
    for q, (r, force) in enumerate(couches):
        for k in range(plans):
            a = math.pi * (k + 0.37 * q) / plans
            s = np.array((math.cos(a), 0.0, -math.sin(a)))
            P = (x[:, None, None] * r) * s + np.stack([0 * h, h + y, 0 * h], 1)[None]
            uv = np.stack([np.repeat((0.31 * k + 0.17 * q + x * 0.5 * max(0.35, r / 2.6))[:, None], len(h), 1), np.repeat((1 - h / haut * 0.996 - 0.002)[None], len(x), 0)], -1)
            clair = force * ((1 - x ** 2) ** 1.6)[:, None] * (pied + (1 - pied) * step(0.4, 4.2, h))[None]
            grid(bag, 'rayon%d' % fam, P, uv, np.repeat(clair[..., None], 3, 2), np.broadcast_to(np.cross(s, Y), P.shape))
    return bag


def signes_ronds(bag, mat, mot, r, haut, trait, y=0.0, tint=1.0, ecart=0.55, dehors=True):
    """Des signes inventés (../armes/dessin.py) tout autour d'un cercle à plat, leur tête vers le dehors ; mot : seulement o, s, t, y, z et des points."""
    import dessin
    assert set(mot) <= set('ostyz. ')
    marques = dessin.runes(mot, haut, 0, 0, ecart)
    lo, hi = min(q[:, 0].min() for q in marques), max(q[:, 0].max() for q in marques)
    tuile = np.asarray(TILE[mat])
    for q in marques:
        a = (q[:, 0] - lo) / (hi - lo + ecart * haut) * TAU
        rr = r + (q[:, 1] if dehors else -q[:, 1])
        p = np.stack([np.sin(a) * rr, np.cos(a) * rr], 1)
        d = unit(p[1] - p[0])
        w = np.array((-d[1], d[0])) * trait / 2
        c = np.array([p[0] - d * trait * 0.2 - w, p[1] + d * trait * 0.2 - w, p[1] + d * trait * 0.2 + w, p[0] - d * trait * 0.2 + w])
        v = np.stack([c[:, 0], np.full(4, float(y)), c[:, 1]], 1)
        f = ((0, 1, 2), (0, 2, 3))
        if np.cross(v[1] - v[0], v[2] - v[0])[1] < 0:
            f = ((0, 2, 1), (0, 3, 2))
        bag.add(mat, v, f, c / tuile, tint, np.broadcast_to(Y, (4, 3)))
    return bag


def ame_en_feu(bag, fam, at, haut, r, cap=0.0, langues=5, voile=1.0, case=0, plans=2, n=9, cotes=7):
    """Une flamme d'âme, comme celle du jeton : des langues pleines qui montent en se tordant, blanches au pied, leur couleur aux pointes ; autour, une lueur."""
    at = np.asarray(at, float)
    b = Bag()
    w = math.radians(cap)
    t = np.linspace(0, 1, n)
    for k in range(langues + 1):
        coeur = k == langues
        a = w + TAU * k / max(langues, 1)
        h = haut * (1.0 if coeur else (0.62, 0.80, 0.52, 0.72, 0.58, 0.68)[k % 6])
        q = r * (0.72 if coeur else (0.46, 0.52, 0.42, 0.48, 0.44, 0.50)[k % 6])
        o = np.stack([np.sin(a + 0.9 * t), 0 * t, np.cos(a + 0.9 * t)], 1)
        ventre = np.sin(np.pi * np.clip(t, 0, 1) ** 0.62)
        away = (0.10 * np.sin(5.0 * t) * r if coeur else r * (0.30 + 0.62 * ventre + 0.20 * t ** 3))
        p = at + Y * (h * t)[:, None] + o * np.broadcast_to(away, (n,))[:, None]
        rayon = q * np.clip(0.50 + 0.75 * np.sin(np.pi * np.clip(t * 0.86 + 0.02, 0, 1)) ** 0.9 - 0.50 * t ** 0.8, 0.0, None) * np.clip((1.0 - t) / 0.30, 0, 1) ** 0.75 + q * 0.012
        sect = round_section(cotes)
        sweep(b, 'feu%d' % fam, p, sect * q, o[0], 1.0, scale=np.stack([rayon, rayon], 1) / q, caps=False)
    parts = b.mats['feu%d' % fam]
    for i, (v, f, uv, c, nn) in enumerate(parts):
        hauteur = np.clip((v[:, 1] - at[1]) / (0.30 * haut + 0.70 * (v[:, 1].max() - at[1])), 0, 1)
        parts[i] = (v, f, np.stack([(v[:, 0] - at[0]) * 1.1 / haut + (v[:, 2] - at[2]) * 0.8 / haut + 0.23 * i, 1 - (0.02 + 0.96 * hauteur)], 1), c, nn)
    bag.merge(b)
    if voile:
        flamme(bag, fam, at - Y * haut * 0.04, haut * 1.24, haut * 0.72 * voile, cap + 35, case, 0.62, plans)
    return bag


def manchon(bag, fam, nom, mat, p, rayons, i0, i1, cotes=10, flat=1.0, up=Y, jeu=0.0035, tint=1.0):
    """Une frise tout autour d'une tige courbe (points p, leurs rayons), entre deux de ses points ; mêmes cotes, même aplati que la tige."""
    q, r = np.asarray(p, float)[i0:i1 + 1], np.asarray(rayons, float)[i0:i1 + 1] + jeu
    b = Bag()
    sweep(b, mat, q, round_section(cotes, flat) * r.max(), up, tint, scale=np.stack([r, r], 1) / r.max(), caps=False)
    v, f, uv, c, n = b.mats[mat][0]
    m, haut = len(q), float(lengths(q)[-1])
    tour = float(np.linalg.norm(np.diff(np.vstack([round_section(cotes, flat), round_section(cotes, flat)[:1]]), axis=0), axis=1).sum() * r.mean())
    fois = max(1, round(tour / (MOTIFS[nom] * haut / 0.12)))
    i, j = np.meshgrid(np.arange(m), np.arange(cotes + 1), indexing='ij')
    s_ = lengths(q)[i] / haut
    uv = np.stack([j / cotes * fois * MOTIFS[nom] / 0.96, (At.V.FRISES[fam].index(nom) + 0.012 + 0.976 * (1 - s_)) / 8], -1).reshape(-1, 2)
    b.mats[mat][0] = (v, f, uv, c, n)
    return bag.merge(b)
