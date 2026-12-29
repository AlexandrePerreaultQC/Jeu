"""Faire pousser un arbre : la charpente cherche la lumière (colonisation de l'espace), le bois s'épaissit à chaque fourche, puis viennent les
rameaux peints (matieres_nature.py). Mètres, y vers le haut, le pied en (0, 0, 0). Près du sol, tout est en triangles ; le feuillage est en cartes
découpées, une seule face chacune (le jeu les montre des deux côtés), éclairées comme la touffe qui les porte."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '../village')]

import numpy as np  # noqa: E402
from scipy import ndimage  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

import matieres_nature  # noqa: E402,F401  (ajoute les images)
from atelier import *  # noqa: E402,F401,F403
from atelier import Ch, TILE, along, boulder, lengths, mix, spline, step, tints, unit  # noqa: E402
from chantier import turn  # noqa: E402

UP = np.array((0.0, 1.0, 0.0))


def wave(p, size, seed=0):
    """Bruit doux (somme d'ondes), entre -1 et 1 environ : celui de ../lieux/roche.py."""
    rng = np.random.default_rng(seed)
    out = 0
    for _ in range(6):
        w = unit(rng.normal(size=3)) * 2 * np.pi / (size * rng.uniform(0.55, 1.6))
        out = out + np.sin(p @ w + rng.uniform(0, 6.3) + 1.2 * np.sin(p @ w[[1, 2, 0]] * 0.7))
    return out / 2.9


FEUILLAGE = ('chenaie', 'feuillu', 'aiguille', 'lierre', 'mousse', 'palmes', 'eventail', 'fleurs', 'moisson', 'baies', 'broussaille')
Ch.SPARSE.update({'ecorce1': 0.25, 'ecorce2': 0.25, 'ecorce3': 0.25, 'chenaie': 0.50, 'feuillu': 0.50, 'aiguille': 0.42, 'lierre': 0.3, 'palmes': 0.40, 'eventail': 0.40, 'stipe': 0.4, 'baies': 0.0, 'broussaille': 0.5, 'tapis': 0.0, 'fleurs': 0.12, 'moisson': 0.25, 'mousse': 0.0})
Ch.SOFT.update({**{m: 0.92 for m in FEUILLAGE}, 'aiguille': 0.62, 'palmes': 0.65, 'eventail': 0.65, 'stipe': 0.75, 'ecorce1': 0.75, 'ecorce2': 0.75, 'ecorce3': 0.70})


# --- La charpente ----------------------------------------------------------------------------------------------------------

def couronne(rng, bulles, n, creux=0.55):
    """Où vont les feuilles : n points dans des bulles [(centre, demi-axes, poids)…], surtout près de leur bord (creux : le rayon où ils commencent)."""
    w = np.array([b[2] if len(b) > 2 else np.prod(b[1]) ** (2 / 3) for b in bulles], float)
    who = rng.choice(len(bulles), n, p=w / w.sum())
    d = unit(rng.normal(size=(n, 3)))
    r = (creux ** 3 + (1 - creux ** 3) * rng.random(n)) ** (1 / 3)
    return np.array([b[0] for b in bulles], float)[who] + d * r[:, None] * np.array([b[1] for b in bulles], float)[who]


def pousser(rng, cibles, tiges, pas=0.24, portee=2.4, tue=0.55, biais=(0, 0.10, 0), inertie=0.45, bruit=0.16, tours=300):
    """Des tiges de départ [(n, 3)…] (chacune commence sur la première, sauf elle), des branches gagnent les cibles. Rend nœuds, parents."""
    N_, P_ = [], []
    for t in tiges:
        t = np.asarray(t, float)
        s = lengths(t)
        q = np.linspace(0, s[-1], max(2, int(round(s[-1] / pas)) + 1))
        t = np.stack([np.interp(q, s, t[:, i]) for i in range(3)], 1)
        near = -1 if not N_ else int(np.argmin(np.linalg.norm(np.array(N_) - t[0], axis=1)))
        for k, p in enumerate(t):
            if k == 0 and near >= 0:
                continue
            N_.append(p)
            P_.append(near)
            near = len(N_) - 1
    left = np.asarray(cibles, float)
    biais = np.asarray(biais, float)
    for _ in range(tours):
        if not len(left):
            break
        nodes = np.array(N_)
        d, who = cKDTree(nodes).query(left)
        ok = d < portee
        if not ok.any():
            portee *= 1.3
            if portee > 9:
                break
            continue
        pull = np.zeros_like(nodes)
        np.add.at(pull, who[ok], unit(left[ok] - nodes[who[ok]]))
        grow = np.unique(who[ok])
        added = 0
        for g in grow:
            old = unit(nodes[g] - nodes[P_[g]]) if P_[g] >= 0 else UP
            v = unit(unit(pull[g]) + inertie * old + biais + rng.normal(0, bruit, 3))
            q = nodes[g] + v * pas
            if len(N_) > 20 and np.min(np.linalg.norm(nodes - q, axis=1)) < pas * 0.45:
                continue
            N_.append(q)
            P_.append(int(g))
            added += 1
        d, _ = cKDTree(np.array(N_)).query(left)
        left = left[d > tue]
        if not added:
            left = left[rng.random(len(left)) < 0.7]
    return np.array(N_), np.array(P_)


def epaisseurs(parents, tronc=0.42, fourche=0.43, fin=0.74, seuil=0.03):
    """Ce qui passe dans une branche passe dans ses filles : une branche qui porte la part f de l'arbre a le rayon tronc x f^fourche ;
    sous le seuil, les brindilles s'affinent plus vite (fin). Rend les rayons et les bouts."""
    n = len(parents)
    flow = np.zeros(n)
    feuille = np.ones(n, bool)
    feuille[parents[parents >= 0]] = False
    flow[feuille] = 1.0
    for k in range(n - 1, -1, -1):
        if parents[k] >= 0:
            flow[parents[k]] += flow[k]
    f = flow / flow[0]
    return tronc * np.where(f > seuil, f ** fourche, seuil ** fourche * (f / seuil) ** fin), feuille


def chaines(parents, r):
    """La plus grosse fille continue la branche, les autres en commencent une. Rend des listes de nœuds, chacune partant du nœud parent."""
    filles = [[] for _ in parents]
    for k, p in enumerate(parents):
        if p >= 0:
            filles[p].append(k)
    out, todo = [], [(int(np.flatnonzero(parents < 0)[0]), None)]
    while todo:
        k, start = todo.pop()
        line = [start] if start is not None else []
        while True:
            line.append(k)
            if not filles[k]:
                break
            kids = sorted(filles[k], key=lambda q: -r[q])
            todo += [(q, k) for q in kids[1:]]
            k = kids[0]
        out.append(line)
    return out


def tige(bag, mat, pts, rayons, cotes, tint=1.0, rng=None, cannelures=None, bosses=0.0, tour=0.0, bout=True, sombre=None, evase=None):
    """Un tronc ou une branche. cannelures : [(nombre, profondeur au pied, profondeur au bout)…], qui tournent de « tour » radians ;
    bosses : renflements ; evase : (part de rayon en plus au pied, hauteur où elle a disparu)."""
    p = np.asarray(pts, float)
    m, k = len(p), int(cotes)
    r = along(np.asarray(rayons, float), m) if len(rayons) != m else np.asarray(rayons, float)
    rng = rng or np.random.default_rng(1)
    if evase:
        r = r * (1 + evase[0] * np.clip(1 - (p[:, 1] - p[0, 1]) / evase[1], 0, 1) ** 2.2)
    d = unit(np.gradient(p, axis=0))
    n = np.zeros_like(p)
    ref = np.array((0.0, 0, 1)) if abs(d[0][2]) < 0.9 else np.array((1.0, 0, 0))
    n[0] = unit(ref - d[0] * np.dot(ref, d[0]))
    for i in range(1, m):
        n[i] = unit(n[i - 1] - d[i] * np.dot(n[i - 1], d[i]))
    w = np.cross(d, n)
    a = -np.linspace(0, 2 * np.pi, k + 1)
    t = np.linspace(0, 1, m)
    R = np.repeat(r[:, None], k + 1, 1)
    for num, e0, e1 in cannelures or ():
        ph = rng.uniform(0, 6.28)
        R = R * (1 + (e0 + (e1 - e0) * t ** 0.6)[:, None] * np.cos(num * a[None] + ph + tour * t[:, None]))
    if bosses:
        g = rng.normal(0, 1, (m, k))
        g = (g + np.roll(g, 1, 1) + np.roll(g, -1, 1)) / 1.7
        g = np.concatenate([g, g[:, :1]], 1)
        R = R * (1 + bosses * np.clip(g, -1.5, 2.0))
    P = p[:, None] + R[..., None] * (np.cos(a)[None, :, None] * w[:, None] + np.sin(a)[None, :, None] * n[:, None])
    s = lengths(p)
    tours = max(1, round(2 * np.pi * float(np.median(r)) / TILE[mat][1]))
    uv = np.stack(np.broadcast_arrays((s / TILE[mat][0] + rng.random())[:, None], np.linspace(0, tours, k + 1)[None] + rng.random()), -1)
    e1, e2 = np.gradient(P, axis=1), np.gradient(P, axis=0)
    e1[:, 0] = e1[:, -1] = (P[:, 1] - P[:, -2]) / 2
    N = unit(np.cross(e1, e2))
    c = np.broadcast_to(teinte(tint), (m, k + 1, 3)).copy()
    if sombre is not None:
        c *= along(np.asarray(sombre, float), m)[:, None, None]
    c *= rng.uniform(0.94, 1.06, (m, 1, 1))
    Ch.grid(bag, mat, P, uv, c, N, True)
    if bout and r[-1] > 0.004:
        pts_ = P[-1, :-1]
        mid = p[-1] + d[-1] * r[-1] * 0.5
        v = np.vstack([pts_, mid[None]])
        f = np.array([(q, (q + 1) % k, k) for q in range(k)])
        face_ = np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]])
        if np.dot(face_, d[-1]) < 0:
            f = f[:, ::-1]
        bag.add(mat, v, f, np.stack([v[:, 0], v[:, 2]], 1) / TILE[mat][0], teinte(tint) * 0.9, smooth=True)
    return P, N


def bois(bag, mat, noeuds, parents, r, rng, tint, mini=0.018, cotes=(14, 9, 7, 5, 4, 3), pas=2.6, tronc=None, lisse=1, bosses=0.05, tours=0.0, mousse=0):
    """Toute la charpente. mini : plus mince, le bois est peint dans les rameaux ; tronc : réglages de tige() pour la première chaîne. Rend les chaînes posées :
    (points, rayons, peau (anneaux, tour, 3), normales)."""
    pose = []
    for i, line in enumerate(chaines(parents, r)):
        idx = np.array(line)
        rr = r[idx].copy()
        if i and len(rr) > 1:
            old = rr[0]
            rr[0] = min(old * 0.80, rr[1] * 1.10)
            if len(rr) > 3:
                rr[1] = min(old * 0.88, rr[1] * 1.18)                                                           # la branche s'élargit dans la fourche
                rr[2] *= 1.06
            if rr[1] > 0.045:                                                                                    # une grosse branche suit d'abord le fil du tronc, au-dedans, et en sort peu à peu
                for _ in range(max(1, int(round(old / 0.24)))):
                    up_ = parents[idx[0]]
                    if up_ < 0:
                        break
                    idx, rr = np.concatenate([[up_], idx]), np.concatenate([[rr[0] * 0.72], rr])
        keep = np.flatnonzero(rr >= mini)
        if len(keep) < 2:
            continue
        end = min(keep[-1] + 1, len(idx) - 1)
        p, rr = noeuds[idx[:end + 1]].copy(), rr[:end + 1]
        for _ in range(lisse):
            p[1:-1] = p[1:-1] * 0.5 + (p[:-2] + p[2:]) * 0.25
        s = lengths(p)
        if i and s[-1] < rr[1] * 2.0:
            continue
        at = [0.0]
        while at[-1] < s[-1] - 1e-6:                                                                             # un anneau tous les « pas » rayons, au plus 0,6 m
            at.append(min(s[-1], at[-1] + float(np.clip(np.interp(at[-1], s, rr) * pas, 0.14, 0.62))))
        if len(at) > 2 and at[-1] - at[-2] < 0.08:
            at.pop(-2)
        q = np.stack([np.interp(at, s, p[:, k]) for k in range(3)], 1)
        rq = np.interp(at, s, rr)
        big = rq.max()
        sides = cotes[int(np.searchsorted((-0.20, -0.10, -0.055, -0.032, -0.022), -big))]
        more = dict(tronc) if tronc and i == 0 else {}
        skin = tige(bag, mat, q, rq, more.pop('cotes', sides), tints(rng, tint, 0.03, 0.008), rng, bosses=more.pop('bosses', bosses if big > 0.05 else 0.0), **more)
        pose.append((q, rq, *skin))
    return pose


def racines(bag, mat, rng, n, r, tint, loin=1.3, haut=0.7, creux=0.10, cotes=8, sol=0.0, pied=(0, 0, 0), jeu=0.25, cap0=0.0, gros=0.42, bosses=0.06):
    """Des racines qui se détachent peu à peu du pied (rayon r), courent sur le sol et s'y enfoncent. Rend leurs lignes (pour y poser la mousse)."""
    out = []
    for k in range(n):
        a = cap0 + 2 * np.pi * (k + rng.uniform(-jeu, jeu)) / n
        d = np.array((math.cos(a), 0, math.sin(a)))
        side = np.array((-d[2], 0, d[0]))
        L = loin * rng.uniform(0.65, 1.2)
        wig = rng.uniform(-0.28, 0.28) * L
        h = haut * rng.uniform(0.75, 1.2)
        rr = r * gros * rng.uniform(0.75, 1.15)
        P = [d * r * 0.40 + UP * h * 1.25, d * r * 0.66 + UP * h * 0.72, d * r * 1.00 + UP * h * 0.30, d * (r * 1.25 + L * 0.22) + UP * rr * 0.36 + side * wig * 0.2,
             d * (r + L * 0.60) + UP * rr * 0.05 + side * wig * 0.75, d * (r + L) - UP * (creux + rr * 0.3) + side * wig]
        q = spline(np.array(P) + np.asarray(pied, float) + UP * sol, 11)
        ray = along((rr * 0.50, rr * 1.05, rr * 1.05, rr * 0.80, rr * 0.52, rr * 0.20), 11)
        skin = tige(bag, mat, q, ray, cotes, tints(rng, tint, 0.02, 0.005), rng, bosses=bosses, bout=False, sombre=(1.0, 1.0, 0.96, 0.92))
        out.append((q, ray, *skin))
    return out


# --- Le feuillage -----------------------------------------------------------------------------------------------------------

def rameaux(bag, mat, pieds, sens, regard, tailles, cases, teintes, lumiere=None, grille=2, large=1.0, sombre=(0.74, 1.06), courbe=0.0, rng=None):
    """n cartes : leur pied, où elles poussent, vers où leur face regarde, leur longueur, leur case dans l'image, leur teinte, la normale qui les éclaire.
    courbe : la pointe retombe (part de la longueur) ; la carte se plie alors en deux."""
    pieds, sens, regard = (np.asarray(x, float).reshape(-1, 3) for x in (pieds, sens, regard))
    m = len(pieds)
    if not m:
        return bag
    s = unit(sens)
    n = unit(regard - s * np.sum(regard * s, 1, keepdims=True))
    w = np.cross(s, n)
    L = np.broadcast_to(np.asarray(tailles, float), (m,))[:, None]
    W = L * np.broadcast_to(np.asarray(large, float), (m,))[:, None] * 0.5
    cases = np.asarray(cases, int)
    u0, v0 = (cases % grille) / grille, (cases // grille) / grille
    e = 0.004
    rows = (0.0, 0.52, 1.0) if courbe else (0.0, 1.0)
    V, UV, C, NN = [], [], [], []
    light = n if lumiere is None else unit(np.asarray(lumiere, float))
    c = np.broadcast_to(np.asarray(teintes, float), (m, 3))
    for t in rows:
        mid = pieds + s * L * t - UP * (L * courbe * t * t)
        for side, u in ((-1, e), (1, 1 / grille - e)):
            V.append(mid + side * w * W)
            UV.append(np.stack([u0 + u, v0 + (1 - t) / grille * (1 - 2 * e * grille) + e], 1))
            C.append(c * (sombre[0] + (sombre[1] - sombre[0]) * t))
            NN.append(light)
    k = len(rows) * 2
    V, UV, C, NN = (np.stack(x, 1).reshape(m * k, -1) for x in (V, UV, C, NN))
    base = np.arange(m)[:, None, None] * k
    f = []
    for q in range(len(rows) - 1):
        o = q * 2
        f += [(o, o + 1, o + 3), (o, o + 3, o + 2)]
    return bag.add(mat, V, (base + np.array(f)[None]).reshape(-1, 3), UV, np.clip(C, 0, 1), NN)


def feuiller(bag, mat, noeuds, parents, r, bulles, rng, teintes, cases=(0, 1, 2, 3), taille=(0.95, 1.30), par=2, mince=0.024, ciel=0.35, dehors=0.75, ouvert=0.55, spread=0.09, hue=0.03, courbe=0.0, garde=1.0,
             moelle=0.7, large=1.0, grille=2, bas=-9.0, sortent=0.30, pose=(0.25, 0.60)):
    """Des rameaux au bout des branches minces. bulles : les touffes de la couronne (chaque carte s'éclaire du centre de la sienne)."""
    fin = np.ones(len(parents), bool)
    fin[parents[parents >= 0]] = False
    who = np.flatnonzero(((r < mince) | fin) & (noeuds[:, 1] > bas) & (rng.random(len(r)) < np.where(fin, 1.0, garde)) & (parents >= 0))
    who = np.repeat(who, par)
    base = noeuds[who]
    return habiller(bag, mat, base, unit(base - noeuds[parents[who]]), bulles, rng, teintes, cases, taille, ciel, dehors, ouvert, spread, hue, courbe, moelle, large, grille, sortent, pose)


def habiller(bag, mat, base, d, bulles, rng, teintes, cases=(0, 1, 2, 3), taille=(0.95, 1.30), ciel=0.35, dehors=0.75, ouvert=0.55, spread=0.09, hue=0.03, courbe=0.0, moelle=0.7, large=1.0, grille=2, sortent=0.30, pose=(0.25, 0.60)):
    """Un rameau à chaque point « base », poussé vers « d ». pose : quelle part du rameau reste en arrière du point."""
    C = np.array([b[0] for b in bulles], float)
    A = np.array([b[1] for b in bulles], float)
    rel = (base[:, None] - C[None]) / A[None]
    near = np.linalg.norm(rel, axis=2).argmin(1)
    out = unit((base - C[near]) / A[near])
    m = len(base)
    s = unit(d * 0.7 + out * dehors + UP * ciel + rng.normal(0, ouvert, (m, 3)))
    # deux cartes sur trois sont couchées sur la touffe, face à qui la regarde de loin ; les autres en sortent et découpent sa silhouette
    look = unit(out * (1, 0.35, 1) + UP * 0.12 + rng.normal(0, 1, (m, 3)) * (0.38, 0.22, 0.38))
    sort_ = rng.random(m) < sortent
    look[sort_] = unit(rng.normal(0, 1, (int(sort_.sum()), 3)) * (1, 0.35, 1))
    s = np.where(sort_[:, None], s, s + UP * 0.25)
    s = unit(s - look * np.sum(s * look, 1, keepdims=True))
    L = rng.uniform(*taille, m) * np.interp(rng.random(m), (0, 1), (0.85, 1.1))
    pied = base - s * (L * rng.uniform(*pose, m))[:, None]
    pal = np.asarray(teintes, float).reshape(-1, 3)
    tuft = np.random.default_rng(int(rng.integers(1 << 30))).integers(len(pal), size=len(bulles))
    pick = np.where(rng.random(m) < 0.6, tuft[near], rng.integers(len(pal), size=m))
    c = tints(rng, pal[pick], spread, hue, m)
    light = unit(out * moelle + rng.normal(0, 0.5, (m, 3)) * (1 - moelle) + UP * 0.25)
    rameaux(bag, mat, pied, s, look, L, np.asarray(cases)[rng.integers(len(cases), size=m)], c, light, grille, large, courbe=courbe, rng=rng)
    return m


def barbes(bag, lignes, rng, n, long=(0.5, 1.1), teintes=((0.86, 0.94, 0.84),), cases=(0, 1), haut=1.6, large=0.8, mini=0.0):
    """Lichens et mousses qui pendent du dessous des branches (lignes : [(points, rayons)…])."""
    L_ = [(x[0], x[1]) for x in lignes for p, r in [x[:2]] if len(p) > 1 and p[:, 1].max() > haut and r.max() > mini]
    w = np.array([lengths(p)[-1] for p, _ in L_])
    pied, sens, look, size, cas, tint = [], [], [], [], [], []
    for k in rng.choice(len(L_), n, p=w / w.sum()):
        p, r = L_[k]
        t = rng.uniform(0.12, 1.0) * (len(p) - 1)
        i = min(int(t), len(p) - 2)
        at = p[i] + (p[i + 1] - p[i]) * (t - i)
        d = unit(p[i + 1] - p[i])
        if at[1] < haut or abs(d[1]) > 0.93:
            continue
        side = unit(np.array((d[0], 0.0, d[2])))
        pied.append(at - UP * r[i] * 0.6)
        sens.append(-UP + rng.normal(0, 0.05, 3))
        look.append(np.cross(side, UP) + rng.normal(0, 0.25, 3))
        size.append(min(rng.uniform(*long), at[1] - 0.5))
        cas.append(cases[rng.integers(len(cases))])
        tint.append(tints(rng, teintes[rng.integers(len(teintes))], 0.10, 0.02))
    if not pied:
        return bag
    m = len(pied)
    pied, sens, look = map(np.array, (pied, sens, look))
    # l'image a son attache en haut : la carte pousse vers le haut depuis sa pointe
    L = np.array(size)
    return rameaux(bag, 'lierre', pied + unit(sens) * L[:, None], -unit(sens), look, L, np.array(cas), np.array(tint), unit(look + UP * 1.2), 2, large, sombre=(1.0, 0.86))


def plaque(bag, mat, ligne, vers_, demi, t0, t1, rangs, colonnes, epais, uv, tint, rng, vague=0.0, haut=0.35, creux=False):
    """Une peau posée sur une tige déjà faite (ligne : ce que rendent bois et racines), du côté « vers_ » : mousse, lierre. demi : demi-largeur en radians."""
    P, N = ligne[2], ligne[3]
    m, k = P.shape[0], P.shape[1] - 1
    side = N[int(t0 * (m - 1)):int(math.ceil(t1 * (m - 1))) + 1, :k].mean(0) @ unit(np.asarray(vers_, float))
    mid = int(side.argmax())
    cols = mid + np.linspace(-demi, demi, colonnes) / (2 * np.pi) * k
    rows = np.linspace(t0, t1, rangs) * (m - 1)
    i, j = np.meshgrid(rows, cols, indexing='ij')
    get = lambda G: np.stack([ndimage.map_coordinates(np.concatenate([G[:, :k]] * 3, 1)[..., q], (i, j + k), order=1, mode='nearest') for q in range(3)], -1)
    p, n = get(P), unit(get(N))
    x = np.linspace(-1, 1, colonnes)
    lift = epais * (1 - x[None] ** 4) * (rng.uniform(0.7, 1.4, (rangs, colonnes)) if vague else 1.0) + 0.005
    p = p + n * lift[..., None]
    c = np.broadcast_to(teinte(tint), (rangs, colonnes, 3)) * rng.uniform(0.90, 1.10, (rangs, colonnes, 1))
    look = unit(n + UP * haut + (rng.normal(0, vague, n.shape) if vague else 0))
    flip = np.dot(np.cross(p[1, colonnes // 2] - p[0, colonnes // 2], p[0, colonnes // 2 + 1] - p[0, colonnes // 2]), n[0, colonnes // 2]) > 0
    return Ch.grid(bag, mat, p, uv, np.clip(c, 0, 1), look, flip)


def mousse_sur(bag, ligne, rng, t0=0.0, t1=1.0, demi=1.0, tint=(0.60, 0.66, 0.58), epais=0.014, vers_=UP, colonnes=9):
    """Une bande de mousse couchée sur le dessus d'une branche, d'une racine, ou sur un côté du tronc."""
    L = lengths(ligne[0])[-1] * (t1 - t0)
    rangs = max(4, int(L / 0.20) + 1)
    x = np.linspace(-1, 1, colonnes)
    t = np.linspace(0, 1, rangs)
    bout = rng.uniform(0.9, 1.3, rangs) + 9 * np.clip((np.abs(t - 0.5) * 2 - 0.55) / 0.45, 0, 1) ** 2               # aux deux bouts, la bande s'effile
    uv = np.stack(np.broadcast_arrays((t * L / TILE['mousse'][0] + rng.random())[:, None], np.clip(0.5 + 0.5 * x[None] * bout[:, None], 0.002, 0.998)), -1)
    return plaque(bag, 'mousse', ligne, vers_, demi, t0, t1, rangs, colonnes, epais, uv, tint, rng)


def lierre_haut(bag, ligne, rng, haut, vers_, tint=(1, 1, 1), morceau=1.05, demi=0.85, **k):
    """Du lierre jusqu'à une hauteur : des morceaux d'un mètre qui se chevauchent et se décalent."""
    L, y = lengths(ligne[0])[-1], 0.0
    v = unit(np.asarray(vers_, float))
    while y < haut:
        h = morceau * rng.uniform(0.85, 1.15)
        lierre_sur(bag, ligne, rng, y / L, min(1.0, (y + h) / L), v + rng.normal(0, 0.32, 3) * (1, 0, 1), demi * rng.uniform(0.75, 1.1) * (1 - 0.35 * y / haut), tints(rng, tint, 0.08, 0.02), **k)
        y += h * 0.62


def lierre_sur(bag, ligne, rng, t0, t1, vers_, demi=1.1, tint=(1, 1, 1), epais=0.05, cases=(2, 3), rangs=7, colonnes=7):
    """Un morceau de lierre plaqué contre un tronc, le pied des tiges en bas."""
    o = cases[rng.integers(len(cases))]
    u = (o % 2) / 2 + 0.004 + 0.492 * np.linspace(0, 1, colonnes)
    v = (o // 2) / 2 + 0.004 + 0.492 * (1 - np.linspace(0, 1, rangs))
    return plaque(bag, 'lierre', ligne, vers_, demi, t0, t1, rangs, colonnes, epais, np.stack(np.broadcast_arrays(u[None], v[:, None]), -1), tint, rng, 0.18, 0.2)


# --- Conifères et palmes ------------------------------------------------------------------------------------------------------

class Rubans:
    """Des rameaux pliés en toit le long d'une ligne : trois points de large (bord, arête, bord), les bords plus bas que l'arête."""

    def __init__(self, mat, colonnes=2, rangees=2):
        self.mat, self.nx, self.ny = mat, colonnes, rangees
        self.V, self.F, self.UV, self.C, self.N, self.n = [], [], [], [], [], 0

    def pose(self, P, large, case, tint, lumiere, tombe=0.45, sombre=(0.62, 1.08), haut=None, bout=(0.0, 1.0), bords=1.0):
        """P : la ligne, du pied à la pointe ; large : largeur (m), un nombre ou une par point ; tombe : pente des deux pans ; lumiere : normale(s)."""
        P = np.asarray(P, float)
        m = len(P)
        d = unit(np.gradient(P, axis=0))
        up = np.broadcast_to(UP if haut is None else np.asarray(haut, float), P.shape)
        side = np.cross(d, up)
        bad = np.linalg.norm(side, axis=1) < 0.15
        side = unit(np.where(bad[:, None], np.cross(d, (1.0, 0.0, 0.17)), side))
        over = np.cross(side, d)
        w = np.broadcast_to(np.asarray(large, float), (m,))[:, None] * 0.5
        c, s = 1 / math.hypot(1, tombe), tombe / math.hypot(1, tombe)
        left, right = P - side * w * c - over * w * s, P + side * w * c - over * w * s
        V = np.stack([left, P, right], 1).reshape(-1, 3)
        u0, v0, e = (case % self.nx) / self.nx, (case // self.nx) / self.ny, 0.003
        t = np.linspace(*bout, m)
        u = np.array((u0 + e, u0 + 0.5 / self.nx, u0 + 1 / self.nx - e))
        UV = np.stack(np.broadcast_arrays(u[None], (v0 + (1 - t) / self.ny * (1 - 2 * e) + e)[:, None]), -1).reshape(-1, 2)
        tone = (sombre[0] + (sombre[1] - sombre[0]) * np.linspace(0, 1, m) ** 0.8)[:, None, None] * np.array((bords, 1.0, bords))[None, :, None]
        C = np.broadcast_to(teinte(tint), (m, 3, 3)) * tone
        lum = np.broadcast_to(np.asarray(lumiere, float).reshape(-1, 1, 3), (m, 3, 3)) + np.stack([-side * 0.35, over * 0.15, side * 0.35], 1)
        i, j = np.meshgrid(np.arange(m - 1), np.arange(2), indexing='ij')
        o = (i * 3 + j).ravel() + self.n
        self.F.append(np.concatenate([np.stack([o, o + 1, o + 3], 1), np.stack([o + 1, o + 4, o + 3], 1)]))
        self.V.append(V)
        self.UV.append(UV)
        self.C.append(np.clip(C, 0, 1).reshape(-1, 3))
        self.N.append(unit(lum).reshape(-1, 3))
        self.n += m * 3

    def dans(self, bag):
        if self.V:
            bag.add(self.mat, *(np.concatenate(x) for x in (self.V, self.F, self.UV, self.C, self.N)))
        return bag


def resineux(bag, rng, axe, rayon_pied, rayon_couronne, bas, etages, par_etage, ecorce, vert, case=0, galbe=0.85, monte=(0.55, -0.12), tombe=0.42, releve=0.20, large=0.62, trous=0.0, rideaux=0.0,
              jeu=0.14, toit=0.55, pointe=0.9, sombre=(0.50, 1.10), petits=2, serre=0.85, bois_mat='ecorce2', evase=(0.35, 0.8), cannelures=((4, 0.05, 0.0), (7, 0.03, 0.0)), sec=0):
    """Un sapin : axe (spline du tronc), des couronnes de branches de plus en plus courtes. bas : hauteur des premières ; monte : pente des branches en haut, en bas ;
    tombe, releve : elles ploient, leur pointe se redresse ; rideaux : rameaux qui pendent sous elles (épicéa) ; sec : étages de branches mortes sous le vert. Rend les branches."""
    H = lengths(axe)[-1]
    at = lambda s: np.array([np.interp(s, lengths(axe), axe[:, k]) for k in range(3)])
    ray = lambda t: rayon_pied * (1 - t) ** 0.85 + 0.012
    q = np.linspace(0, 1, 18)
    skin = tige(bag, bois_mat, np.array([at(t * H) for t in q]), ray(q), 12, ecorce, rng, cannelures, 0.03, 0.4, evase=evase)
    feuilles, lignes = Rubans('aiguille'), []
    turn_ = rng.uniform(0, 6.28)
    ys = bas + (H - 0.45 - bas) * np.linspace(0, 1, etages) ** serre
    for i, y in enumerate(ys):
        t = (y - bas) / (H - bas)
        n = max(3, int(round(par_etage * (1 - 0.35 * t))))
        turn_ += 2.4
        for k in range(n):
            if rng.random() < trous:
                continue
            a = turn_ + 2 * np.pi * (k + rng.uniform(-0.28, 0.28)) / n
            d = np.array((math.cos(a), 0, math.sin(a)))
            L = (rayon_couronne * (1 - t) ** galbe + 0.16) * rng.uniform(1 - jeu * 1.4, 1 + jeu)
            if i == 0:
                L *= 0.86
            o = at(y + rng.uniform(-0.12, 0.12)) + d * ray(y / H) * 0.6
            up_ = monte[1] + (monte[0] - monte[1]) * t ** 1.4 + rng.normal(0, 0.05)
            side = np.array((-d[2], 0, d[0])) * rng.normal(0, 0.07)
            line = lambda u: o + d * L * u + side * L * u * u + UP * L * (up_ * u - tombe * (1 - 0.6 * t) * u ** 2 + releve * u ** 3.2)
            P = np.array([line(x) for x in np.linspace(0, 1, 5)])
            lignes.append((P, np.linspace(0.030, 0.010, 5) * (0.6 + 0.6 * L)))
            if L > 0.7:
                tige(bag, bois_mat, np.array([line(x) for x in np.linspace(0, 0.72, 4)]), np.array((0.040, 0.030, 0.020, 0.010)) * (0.55 + 0.35 * L), 4, np.asarray(ecorce) * 0.8, rng, bout=False)
            tint = tints(rng, vert[rng.integers(len(vert))], 0.08, 0.02)
            lum = unit(d * 0.75 + UP * 0.55)
            w = max(0.42, L * large)
            feuilles.pose(np.array([line(x) for x in np.linspace(0.08, 1.12, 4)]), w * 1.05, case, tint, lum, toit, sombre)
            for g in range(petits if L > 0.55 else 0):                                                               # des rameaux de côté, qui ferment l'étage
                f = 0.30 + 0.34 * g + rng.uniform(-0.05, 0.05)
                for s_ in (-1, 1):
                    c, z = math.cos(0.80), math.sin(0.80) * s_
                    e_ = np.array((d[0] * c - d[2] * z, 0, d[2] * c + d[0] * z))
                    l = L * (0.52 - 0.13 * g) * rng.uniform(0.85, 1.12)
                    root = line(f)
                    feuilles.pose(np.array([root + e_ * l * x + UP * l * (-0.10 * x - tombe * 0.55 * x * x) for x in np.linspace(-0.05, 1.05, 3)]), l * 0.72, case, tints(rng, tint, 0.05, 0.01), unit(e_ * 0.6 + d * 0.3 + UP * 0.5), toit, (sombre[0] * 1.15, sombre[1]))
            if rideaux:
                for x in np.arange(0.22, 1.0, 0.17 / max(L, 0.5)):
                    if rng.random() < rideaux:                                                                      # leur pied est en haut, leur face suit la branche ou regarde dehors
                        l = rng.uniform(0.45, 0.80) * (0.62 + 0.32 * min(L, 1.6)) * (1 - 0.20 * x)
                        root = line(x) + np.array((-d[2], 0, d[0])) * rng.normal(0, 0.05 * L)
                        look = unit(np.array((-d[2], 0, d[0])) * rng.choice((-1, 1)) + d * rng.uniform(-0.3, 1.6))
                        feuilles.pose(np.array([root + UP * 0.05, root - UP * l * 0.5 + d * 0.03, root - UP * l]), l * 0.80, 1, tints(rng, tint, 0.07, 0.015), unit(look * 0.3 + d * 0.6 + UP * 0.5), 0.25, (0.80, 1.08), look)
    top = at(H)
    for k in range(3):                                                                                              # la flèche
        a = turn_ + k * 2.1
        feuilles.pose(np.array([top - UP * pointe * 0.75, top - UP * pointe * 0.25, top + UP * 0.25]), 0.42, case, vert[0], (math.cos(a), 0.5, math.sin(a)), 0.35, (0.8, 1.1), (math.cos(a), 0, math.sin(a)))
    feuilles.dans(bag)
    for i in range(sec):                                                                                              # branches mortes, sous le vert
        y = bas * (0.35 + 0.65 * (i + rng.random()) / max(sec, 1))
        a = rng.uniform(0, 6.28)
        d = np.array((math.cos(a), rng.uniform(-0.25, 0.15), math.sin(a)))
        L = rng.uniform(0.35, 1.0)
        o = at(y)
        P = np.array([o, o + d * L * 0.5 + rng.normal(0, 0.03, 3), o + d * L + UP * rng.uniform(-0.12, 0.04)])
        tige(bag, bois_mat, P, (0.032, 0.022, 0.007), 5, np.asarray(ecorce) * 0.9, rng, bout=False)
        lignes.append((P, np.array((0.032, 0.022, 0.007))))
    return (np.array([at(t * H) for t in q]), ray(q), *skin), lignes


def cone(bag, at, sens, long, tint, rng, mat='ecorce2', gros=0.34, rangs=5, cotes=7):
    """Une pomme de pin ou de sapin : des écailles en couronnes."""
    u = np.linspace(0, 1, rangs * 2 + 1)
    r = long * gros * 0.5 * np.sin(np.pi * np.clip(u * 0.88 + 0.10, 0, 1)) ** 0.7
    r[1::2] *= 0.72
    d = unit(np.asarray(sens, float))
    P = np.asarray(at, float) + d * long * u[:, None]
    tige(bag, mat, P, np.maximum(r, 0.003), cotes, tint, rng, bout=False)


def arc_de_palme(centre, cap, leve, long, ploie, n=9, vent=(0, 0, 0), depart=0.10, puissance=1.25):
    """La ligne d'une palme : elle part à « leve » radians au-dessus de l'horizon et ploie de « ploie » radians jusqu'à sa pointe."""
    p, out = np.asarray(centre, float).copy(), []
    d0 = np.array((math.cos(cap), 0, math.sin(cap)))
    p = p + d0 * depart * math.cos(leve) + UP * depart * math.sin(leve)
    vent = np.asarray(vent, float)
    for k in range(n):
        out.append(p.copy())
        u = (k + 0.5) / (n - 1)
        a = leve - ploie * u ** puissance
        p = p + unit(d0 * math.cos(a) + UP * math.sin(a) + vent * u) * long / (n - 1)
    return np.array(out)


def palme(rubans, bag, P, large, case, tint, tombe, nervure=(0.028, 0.007), bois_tint=(0.80, 0.80, 0.55), sombre=(0.70, 1.08), rng=None, mat='lisse'):
    """Une palme : le ruban plié et sa côte."""
    d = unit(P[-1] - P[0])
    out = unit(d * (1, 0, 1) * 0.6 + UP * 0.7)
    rubans.pose(P, large, case, tint, out, tombe, sombre)
    k = max(3, int(len(P) * 0.7))
    tige(bag, mat, P[:k], np.linspace(*nervure, k), 4, bois_tint, rng, bout=False)


def feuille_en_eventail(bag, rng, P, rayon, regard, tint, ploie=0.35, creux=0.18, petiole=0.013, secteur=2.58, cote=11, bois_tint=(0.66, 0.72, 0.40)):
    """Un éventail au bout de son pétiole (P). regard : le dessus de la feuille ; ploie : le bord retombe ; creux : pli en gouttière."""
    tige(bag, 'lisse', P, np.linspace(petiole, petiole * 0.7, len(P)), 4, bois_tint, rng, bout=False)
    c, d = P[-1], unit(P[-1] - P[-2])
    n = unit(np.asarray(regard, float) - d * np.dot(regard, d))
    side = np.cross(d, n)
    a = np.linspace(-secteur, secteur, cote)
    r = np.array((0.0, 0.52, 1.0))
    ray = np.cos(a)[None, :, None] * d + np.sin(a)[None, :, None] * side
    V = c + ray * (r[:, None, None] * rayon) + n * (creux * rayon * np.abs(np.sin(a))[None] * r[:, None] - ploie * rayon * r[:, None] ** 2.2 * (1 + 0.3 * np.cos(3 * a)[None]))[..., None]
    V = V - UP * (0.22 * rayon * r[:, None, None] ** 2)
    uv = np.stack([0.5 + 0.43 * r[:, None] * np.sin(a)[None], 0.56 - 0.43 * r[:, None] * np.cos(a)[None]], -1)
    N = unit(np.broadcast_to(n * 0.6 + UP * 0.45, V.shape) + ray * 0.35 * r[:, None, None])
    C = np.broadcast_to(teinte(tint), V.shape) * np.array((0.66, 0.95, 1.10))[:, None, None]
    return Ch.grid(bag, 'eventail', V, uv, np.clip(C, 0, 1), N)


# --- Buissons, rochers, plantes ---------------------------------------------------------------------------------------------------

def buissonner(bag, mat, rng, bulles, n, teintes, cases, taille, creux=0.80, sol=0.12, monte=0.35, sors=0.0, **k):
    """n rameaux sur la peau des touffes, sans charpente. sors : à combien de la peau (m), pour des baies par-dessus les feuilles."""
    p = couronne(rng, bulles, n * 2, creux)
    p = p[p[:, 1] > sol][:n]
    C, A = np.array([b[0] for b in bulles], float), np.array([b[1] for b in bulles], float)
    near = np.linalg.norm((p[:, None] - C[None]) / A[None], axis=2).argmin(1)
    out = unit((p - C[near]) / A[near])
    return habiller(bag, mat, p + out * sors, unit(out + UP * monte), bulles, rng, teintes, cases, taille, **k)


def coeur(bag, rng, bulles, tint=(0.34, 0.38, 0.30), part=0.70, sol=0.0):
    """Le dedans sombre et plein d'un buisson : on ne voit pas au travers."""
    for c, a, *_ in bulles:
        a = np.asarray(a, float) * part
        boulder(bag, (c[0], max(c[1], sol + a[1] * 0.8), c[2]), a * 2, int(rng.integers(9999)), 2, 'gazon', tint, cuts=3, rough=0.10, soft=1.0)


def cepee(bag, mat, rng, bulles, n, r, tint, ecart=0.35, cotes=5):
    """Les tiges d'un buisson, du pied vers les touffes."""
    out = []
    for k in range(n):
        c, a = np.asarray(bulles[k % len(bulles)][0], float), np.asarray(bulles[k % len(bulles)][1], float)
        t = rng.uniform(0, 6.28)
        foot = np.array((math.cos(t), 0, math.sin(t))) * ecart * rng.uniform(0.2, 1.0) - UP * 0.05
        goal = c + np.clip(rng.normal(0, 0.40, 3), -0.55, 0.55) * a
        mid = foot + (goal - foot) * 0.45 + UP * 0.12 + rng.normal(0, 0.07, 3)
        P = spline(np.array((foot, mid, goal)), 6)
        R = r * rng.uniform(0.7, 1.2) * np.linspace(1, 0.35, 6)
        out.append((P, R, *tige(bag, mat, P, R, cotes, tints(rng, tint, 0.08), rng, bout=False)))
    return out


_ICO4 = Ch._ico(4)


def rocher(rng, taille, plans=15, sub=4, dur=0.035, strates=None, bosses=((0.9, 0.05), (0.32, 0.018)), aplati=0.8, bas=0.35):
    """La forme d'un rocher : une boule taillée par des plans (dur : largeur des arêtes, en part du rayon), puis bosselée.
    strates : (direction, nombre de lits, saillie) : des couches qui avancent et reculent. Rend sommets et faces, le pied vers y = 0."""
    v, f = _ICO4 if sub == 4 else Ch._ICO[sub]
    v = v.copy()
    d = unit(rng.normal(size=(plans, 3)) * (1, aplati, 1))
    h = rng.uniform(0.66, 0.97, plans)
    q = v @ d.T
    r = h[None] / np.maximum(q, 1e-2)
    r = -dur * np.log(np.exp(-np.minimum(r, 3.0) / dur).sum(1) + math.exp(-1.0 / dur))
    p = v * r[:, None] * np.asarray(taille, float) / 2
    big = float(np.max(taille)) / 2
    if strates:
        s, beds, out = unit(np.asarray(strates[0], float)), strates[1], strates[2]
        c = p @ s
        lo, hi = c.min(), c.max()
        cut = np.sort(np.concatenate([[lo - 1], lo + (hi - lo) * (np.arange(1, beds) + rng.uniform(-0.32, 0.32, beds - 1)) / beds, [hi + 1]]))
        c = c + 0.02 * big * wave(p, 0.7 * big, int(rng.integers(999)))
        k = np.clip(np.searchsorted(cut, c, 'right') - 1, 0, beds - 1)
        amp = rng.uniform(-1, 1, beds)
        edge = np.minimum(c - cut[k], cut[k + 1] - c)
        flat = unit(p - s * (p @ s)[:, None])
        p = p + flat * (out * (amp[k] * step(0.0, 0.035 * big, edge) - 0.55 * (1 - step(0.0, 0.03 * big, edge))))[:, None]
    n = unit(p / (np.asarray(taille, float) / 2) ** 2)
    for size, amp in bosses:
        p = p + n * (amp * big * wave(p, size * big, int(rng.integers(9999))))[:, None]
    p[:, 1] -= p[:, 1].min() * (1 - bas)
    return p, f


def normales(p, f):
    n = np.zeros_like(p)
    face_ = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    for k in range(3):
        np.add.at(n, f[:, k], face_)
    return unit(n)


def poser_rocher(bag, rng, p, f, at=(0, 0, 0), mat='roc', tint=(0.80, 0.80, 0.82), soft=0.45, cap=0.0, veine=0.10, pied=None, lit=None):
    """Pose la pierre : teinte qui varie par grandes taches. lit : la direction des couches, que suit alors l'image.
    Rend ses sommets en place, leurs normales et ses faces (pour la mousse, le givre)."""
    m = turn(cap)
    p = p @ m.T + np.asarray(at, float)
    keep = (p[f][:, :, 1] > -0.18).any(1)
    c = np.asarray(tint, float) * (1 + veine * wave(p, 0.9, int(rng.integers(999))))[:, None]
    if pied is not None:                                                                                                            # le bas, taché de terre
        c = mix(c, c * np.asarray(pied, float), np.clip(1 - p[:, 1] / 0.45, 0, 1)[:, None])
    c = np.clip(c, 0, 1)
    if lit is None:
        bag.boxed(mat, p, f[keep], c, soft, rng)
    else:
        s = m @ unit(np.asarray(lit, float))
        x = unit(np.cross(s, (0.0, 0.0, 1.0)))
        R = np.stack([x, s, np.cross(x, s)], 1)
        bag.merge(Ch.Bag().boxed(mat, p @ R, f[keep], c, soft, rng), matrix=R)
    return p, normales(p, f), f[keep]


def _partager(p, f):
    """Chaque triangle en quatre, sur la même peau."""
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
    u, back = np.unique(e, axis=0, return_inverse=True)
    k = len(f)
    ab, bc, ca = (len(p) + back.reshape(-1)[i * k:(i + 1) * k] for i in range(3))
    a, b, c = f.T
    return np.vstack([p, (p[u[:, 0]] + p[u[:, 1]]) / 2]), np.vstack([np.stack(q, 1) for q in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])


def tapisser(bag, pierre, rng, mat='tapis', tint=(0.62, 0.67, 0.58), seuil=0.55, epais=0.05, vers_=UP, tache=0.8, force=0.45, uv=0.9, graine=0, fin=1):
    """Ce qui se pose sur une pierre (mousse, neige, sel) : la même peau, un peu gonflée là où elle prend, et qui plonge sous la pierre à ses bords.
    fin : combien de fois la peau est partagée, pour des bords qui ne montrent pas les triangles de la pierre."""
    p, n, f = pierre
    s = graine or int(rng.integers(999))
    v = unit(np.asarray(vers_, float))

    def prise(p, n):
        return step(seuil, seuil + 0.26, n @ v + force * (0.8 * wave(p, tache, s) + 0.32 * wave(p, tache * 0.24, s + 1)))

    f = f[(prise(p, n)[f] > 0).any(1)]
    if not len(f):
        return bag
    for _ in range(fin):
        p, f = _partager(p, f)
        n = normales(p, f)
    m = prise(p, n)
    f = f[(m[f] > 0.03).any(1)]
    if not len(f):
        return bag
    q = p + n * (m * epais * (1 + 0.30 * wave(p, 0.20, 7)) - 0.012)[:, None]
    g = np.unique(f)
    back = np.full(len(p), -1)
    back[g] = np.arange(len(g))
    ax = np.abs(n[g])                                                                                                                # la nappe est plaquée de dessus, sauf sur les flancs
    UV = np.where((ax[:, 1] > 0.45)[:, None], q[g][:, [0, 2]], np.where((ax[:, 0] > ax[:, 2])[:, None], q[g][:, [2, 1]], q[g][:, [0, 1]])) / uv
    c = np.asarray(tint, float) * (0.80 + 0.24 * m[g] + 0.12 * wave(p[g], 0.5, 3))[:, None]
    return bag.add(mat, q[g], back[f], UV, np.clip(c, 0, 1), unit(normales(q, f)[g] + UP * 0.2))


def plantes(bag, rng, points, case, haut, tint=(1, 1, 1), cartes_=2, large=0.75, spread=0.10, penche=0.10, vers_=None, creux=0.04, mat='fleurs', colonnes=4, rangs=2, sombre=(0.62, 1.05)):
    """Des plantes de l'image « fleurs » (case : 0 à 7), en cartes croisées, le pied au sol. vers_ : elles se penchent de ce côté."""
    points = np.asarray(points, float).reshape(-1, 3)
    P, S, L_, H, C, K, N = [], [], [], [], [], [], []
    cases = np.atleast_1d(case)
    for q in points:
        h = rng.uniform(*haut)
        a = rng.uniform(0, np.pi)
        t = unit(UP + np.clip(rng.normal(0, penche, 3), -1.5 * penche, 1.5 * penche) + (0 if vers_ is None else np.asarray(vers_, float)))
        c = tints(rng, tint, spread, 0.02)
        k = int(cases[rng.integers(len(cases))])
        for j in range(cartes_):
            b = a + j * np.pi / cartes_ + rng.normal(0, 0.10)
            P.append(q - UP * creux)
            S.append(t)
            L_.append((math.cos(b), 0, math.sin(b)))
            H.append(h)
            C.append(c)
            K.append(k)
            N.append(unit(UP + 0.25 * rng.normal(size=3)))
    P, S, L_, H, C, K = map(np.array, (P, S, L_, H, C, K))
    s = unit(S)
    n = unit(L_ - s * np.sum(L_ * s, 1, keepdims=True))
    w = np.cross(s, n) * (H * large * 0.5)[:, None]
    m, e = len(P), 0.003
    top = P + s * H[:, None]
    V = np.stack([P - w, P + w, top + w, top - w], 1).reshape(-1, 3)
    u0, v0 = (K % colonnes) / colonnes, (K // colonnes) / rangs
    UV = np.stack([np.stack([u0 + e, v0 + 1 / rangs - e], 1), np.stack([u0 + 1 / colonnes - e, v0 + 1 / rangs - e], 1), np.stack([u0 + 1 / colonnes - e, v0 + e], 1), np.stack([u0 + e, v0 + e], 1)], 1).reshape(-1, 2)
    col = np.repeat(C[:, None], 4, 1) * np.array((sombre[0], sombre[0], sombre[1], sombre[1]))[None, :, None]
    f = (np.arange(m)[:, None, None] * 4 + np.array(((0, 1, 2), (0, 2, 3)))[None]).reshape(-1, 3)
    return bag.add(mat, V, f, UV, np.clip(col, 0, 1).reshape(-1, 3), np.repeat(np.array(N)[:, None], 4, 1).reshape(-1, 3))


def autour(rng, n, r0, r1, creux=0.0):
    """n points au sol, en couronne autour du centre."""
    a, r = rng.uniform(0, 2 * np.pi, n), np.sqrt(rng.uniform(r0 ** 2, r1 ** 2, n))
    return np.stack([r * np.cos(a), np.zeros(n) - creux, r * np.sin(a)], 1)


def prism(bag, a, b, r, rng, tint=(0.62, 0.64, 0.68), mat='basalte', cap='roc', cap_tint=(0.8, 0.8, 0.8), taper=1.0, slant=0.10, spin=None, bevel=0.05, sides=6, rough=0.04, fond=False):
    """Colonne de basalte de a (pied) à b (tête), hexagone un peu irrégulier, tête cassée en biais : celle de ../lieux/montagne_3.py, sans sa neige.
    fond : on voit aussi le dessous (colonne tombée)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    m = vers(b - a)
    L = np.linalg.norm(b - a)
    t = np.arange(sides) * 2 * np.pi / sides + (rng.uniform(0, 1.05) if spin is None else spin)
    k = rng.uniform(1 - rough, 1 + rough, sides)
    ring = np.stack([np.cos(t) * k, np.zeros(sides), np.sin(t) * k], 1)
    tilt = rng.normal(0, slant, 2)
    top = L + (ring[:, 0] * tilt[0] + ring[:, 2] * tilt[1]) * r * taper
    R = [ring * r, ring * r * taper + UP * (top - bevel)[:, None], ring * max(r * taper - bevel, 0.02) + UP * top[:, None]]
    R = [q @ m.T + a for q in R]
    j = np.arange(sides)
    n = (j + 1) % sides
    tone = np.clip(np.asarray(tint, float) * rng.normal(1, 0.10) * (1 + rng.normal(0, 0.008, 3)), 0, 1)
    o = rng.random(2)
    for q in range(sides):                                                                  # chaque face, avec le fil de l'image debout
        P = np.array((R[0][q], R[0][n[q]], R[1][n[q]], R[1][q]))
        wide = np.linalg.norm(P[1] - P[0]) / TILE[mat][1]
        uv = np.array(((0, 0), (0, wide), (L / TILE[mat][0], wide), (L / TILE[mat][0], 0))) + o + (0, q * 0.37)
        N = np.cross(P[1] - P[0], P[3] - P[0])
        f = ((0, 1, 2), (0, 2, 3)) if N @ (P.mean(0) - (a + b) / 2) > 0 else ((0, 2, 1), (0, 3, 2))
        bag.add(mat, P, f, uv, tone * np.array((0.78, 0.78, 1.0, 1.0))[:, None])
    c = np.clip(np.asarray(cap_tint, float) * rng.normal(1, 0.10), 0, 1)
    v = np.vstack([R[1], R[2]])
    f = np.vstack([np.stack([j, n, sides + n], 1), np.stack([j, sides + n, sides + j], 1), [(sides, sides + q, sides + q + 1) for q in range(1, sides - 1)]])
    out = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]) @ m[:, 1]
    f = np.where((out < 0)[:, None], f[:, ::-1], f)
    bag.boxed(cap, v, f, c, 0.2, rng)
    if fond:
        g = np.array([(0, q + 1, q) for q in range(1, sides - 1)])
        g = g if np.cross(R[0][g[0, 1]] - R[0][g[0, 0]], R[0][g[0, 2]] - R[0][g[0, 0]]) @ m[:, 1] < 0 else g[:, ::-1]
        bag.boxed(cap, R[0], g, c * 0.85, 0.0, rng)
    return bag


# --- Un arbre entier d'un seul coup --------------------------------------------------------------------------------------------------

def arbre(b, rng, tronc, bulles, r0, ecorce, teinte_, feuille, vers_=(), n=420, pas=0.22, portee=1.2, tue=0.46, creux=0.35, bruit=0.30, inertie=0.5, biais=(0, 0.10, 0), fourche=0.45, mini=0.020,
          fut=None, bosses=0.06, touffes=None, large_=1.0, **k):
    """La charpente, l'écorce et les feuilles d'un arbre au pied (0, 0, 0). tronc : points ; bulles : ses touffes ; vers_ : (rang du point de départ sur le tronc, touffe, flèche)
    pour les grosses branches, que la croissance prolonge ; feuille : (image, cases, teintes, tailles) ou rien ; fut : réglages du tronc. Rend les tiges posées et les nœuds."""
    tronc = np.asarray(tronc, float)
    tiges = [tronc]
    for i, j, u in vers_:
        o, c, a = tronc[i], np.asarray(bulles[j][0], float), np.asarray(bulles[j][1], float)
        q = np.array([o, o + (c - o) * 0.40 + UP * u, o + (c - o) * 0.76 + UP * u * 0.4, c - UP * a[1] * 0.65])
        tiges.append(spline(q + rng.normal(0, 0.06 * np.linalg.norm(c - o) ** 0.5, q.shape) * ((0,), (1,), (1,), (0.3,)), 14))
    N_, P_ = pousser(rng, couronne(rng, bulles, n, creux), tiges, pas, portee, tue, biais, inertie, bruit)
    r, _ = epaisseurs(P_, r0, fourche)
    pose = bois(b, ecorce, N_, P_, r, rng, teinte_, mini, tronc={**dict(cotes=16, cannelures=((3, 0.08, 0.03), (6, 0.05, 0.02)), tour=0.6, bosses=0.04, evase=(0.45, 0.9)), **(fut or {})}, bosses=bosses)
    if feuille:
        mat, cases, teintes, tailles = feuille
        feuiller(b, mat, N_, P_, r, touffes or bulles, rng, teintes, cases, tailles, large=large_, **k)
    return pose, (N_, P_, r)


def squelette(bag, mat, rng, ligne, rayons, tint, branches, fut=None, bosses=0.10, tordu=0.35, tombe=0.0, enfants=(5, 4, 3), etages=3, cotes=(15, 9, 7, 5, 4), bout=(0.16, 0.10), pas=9, vers_=(0, 0, 0)):
    """Un arbre mort, sans une feuille : le tronc (ligne, rayons), puis chaque branche (rang sur le tronc, sens, longueur, rayon) et ses filles, en griffes qui s'affinent jusqu'à rien.
    tordu : combien elles zigzaguent ; tombe : elles retombent ; vers_ : le vent qui les couche ; bout : part du rayon qui reste à leur pointe. Rend les tiges, comme bois."""
    ligne, rayons = np.asarray(ligne, float), np.asarray(rayons, float)
    pose = [(ligne, rayons, *tige(bag, mat, ligne, rayons, cotes[0], tint, rng, **{**dict(cannelures=((3, 0.10, 0.05), (6, 0.06, 0.03)), tour=1.0, bosses=0.05, evase=(0.5, 0.8)), **(fut or {})}))]

    def pousse(o, fil, d, L, r, etage, R):
        d, q = unit(np.asarray(d, float)), np.asarray(o, float)
        cote = unit(d - fil * (d @ fil) + 1e-6)
        p = [q - fil * r * 1.2 + cote * R * 0.25, q + cote * R * 0.62, q + cote * R * 1.05 + d * r * 0.5]                          # elle sort peu à peu du bois qui la porte
        q = p[-1]
        k = max(4, pas - 2 * etage)
        e = unit(rng.normal(size=3))
        for i in range(k):
            e = unit(e * 0.35 + rng.normal(size=3))                                                    # un coude, puis un autre
            d = unit(d + e * tordu * rng.uniform(0.5, 1.2) + UP * (0.10 - tombe) * (1 + 0.6 * i / k) + np.asarray(vers_, float))
            q = q + d * L / k
            p.append(q)
        p = np.array(p)
        t = np.linspace(0, 1, len(p) - 1)
        rr = r * (1 - t * (1 - bout[min(etage, 1)])) ** 0.85
        rr = np.concatenate([[r * 0.80], rr])
        rr[1] *= 1.22
        rr[2] *= 1.10
        big = r
        n = cotes[int(np.searchsorted((-0.14, -0.06, -0.030, -0.014), -big)) if big < 0.14 else 1]
        pose.append((p, rr, *tige(bag, mat, p, rr, n, tints(rng, tint, 0.03, 0.008), rng, bosses=bosses if r > 0.03 else 0.0, bout=False)))
        if etage < etages:
            m, side = enfants[min(etage - 1, len(enfants) - 1)], rng.uniform(0, 6.28)
            for i, u in enumerate(np.linspace(0.30, 0.93, m)):
                x = 2 + u * (len(p) - 3)
                j = int(x)
                a = p[j] + (p[min(j + 1, len(p) - 1)] - p[j]) * (x - j)
                f = unit(p[min(j + 1, len(p) - 1)] - p[max(j - 1, 0)])
                w = unit(np.cross(f, (0.31, 0.2, 0.93)))
                ang = side + i * 2.4 + rng.normal(0, 0.3)
                out = w * math.cos(ang) + np.cross(f, w) * math.sin(ang)
                g = rng.uniform(0.65, 1.0)
                pousse(a, f, f * (1 - 0.35 * g) + out * g + UP * 0.12, L * rng.uniform(0.36, 0.60) * (1.15 - 0.45 * u), float(np.interp(x, np.arange(len(p)), rr)) * rng.uniform(0.55, 0.75), etage + 1, float(np.interp(x, np.arange(len(p)), rr)))

    for i, d, L, r in branches:
        fil = unit(ligne[min(i + 1, len(ligne) - 1)] - ligne[max(i - 1, 0)])
        pousse(ligne[i], fil, d, L, r, 1, float(rayons[i]) if i < len(ligne) - 1 else float(rayons[i]) * 0.5)
    return pose


def nid(bag, rng, at, r=0.62, haut=0.34, n=120):
    """Un grand nid de branches (balbuzard) : des bâtons en couronne, une litière d'herbes, deux œufs."""
    at = np.asarray(at, float)
    for k in range(n):
        a, u = rng.uniform(0, 6.28), rng.random()
        rr = r * (0.62 + 0.42 * u + rng.normal(0, 0.05))
        c = at + np.array((math.cos(a) * rr, haut * (0.05 + u * 0.95) * rng.uniform(0.75, 1.1), math.sin(a) * rr))
        d = unit(np.array((-math.sin(a), rng.normal(0, 0.20), math.cos(a))) + 0.35 * rng.normal(size=3) * (1, 0.35, 1))
        L = rng.uniform(0.22, 0.46) * r / 0.62
        ww = rng.uniform(0.007, 0.016)
        tige(bag, 'bois' if rng.random() < 0.55 else 'ecorce1', [c - d * L, c + rng.normal(0, 0.02, 3), c + d * L], (ww * 0.8, ww, ww * 0.4), 4, tints(rng, (0.86, 0.80, 0.72), 0.16), rng, bout=False)
    boule(bag, 'paille', at + UP * haut * 0.40, r * 0.80, (0.80, 0.76, 0.62), 14, 6, 0.30)
    for s in (-1, 1):
        boule(bag, 'lisse', at + (s * 0.07, haut * 0.40 + r * 0.24, 0.03 * s), 0.055, (0.92, 0.88, 0.78), 9, 6, 1.25)
    return bag


def cavite(bag, ligne, rng, t, vers_, haut, large, mat='ecorce1', tint=(0.7, 0.7, 0.72), noir=(0.05, 0.045, 0.045)):
    """Un trou dans un tronc (ligne : ce que rend bois) : un bourrelet d'écorce autour, le noir dedans, plaqué sur la peau. t : où, en part de la longueur ; haut, large : m."""
    P, N = ligne[2], ligne[3]
    m, k = P.shape[0], P.shape[1] - 1
    s = lengths(ligne[0])
    row = lambda y: np.interp(np.clip(y, 0, s[-1]), s, np.arange(m))
    y0 = t * s[-1]
    mid = int((N[int(row(y0)), :k] @ unit(np.asarray(vers_, float))).argmax())
    tour = np.linalg.norm(np.diff(P[int(round(float(row(y0))))], axis=0), axis=1).sum()
    a = np.linspace(0, 2 * np.pi, 23)
    jeu = 1 + 0.10 * np.sin(a * 2 + rng.uniform(0, 6)) + 0.06 * np.sin(a * 3 + rng.uniform(0, 6))
    get = lambda G, i, j: np.stack([ndimage.map_coordinates(np.concatenate([G[:, :k]] * 3, 1)[..., q], (np.clip(i, 0, m - 1), j + k), order=1) for q in range(3)], -1)

    def anneau_(f):
        i = row(y0 + np.sin(a) * jeu * haut / 2 * f)
        j = mid + np.cos(a) * jeu * (0.78 + 0.22 * np.cos(a + 1.57)) * large / 2 * f / tour * k                  # plus étroit en haut
        return get(P, i, j), unit(get(N, i, j))

    w = min(haut, large) * 0.17
    lisse_ = lambda q: q                                                                                            # la peau du tronc, telle quelle
    ring, nn = anneau_(1.0)
    tige(bag, mat, ring + nn * w * 0.20, w * (1 + 0.25 * np.sin(a * 3 + 1)), 8, tint, rng, bout=False)
    V, NN, C, F = [], [], [], []
    for q, (f, c) in enumerate(((1.0, np.asarray(tint) * 0.40), (0.80, np.asarray(tint) * 0.14), (0.45, np.asarray(noir)), (0.0, np.asarray(noir)))):
        p, n_ = anneau_(f)
        V.append(lisse_(p) + n_ * (0.010 + 0.012 * (1 - f) + w * 0.10))
        NN.append(n_)
        C.append(np.broadcast_to(np.clip(c, 0, 1), p.shape))
        if q:
            o = (q - 1) * len(a)
            F += [(o + i, o + i + 1, o + len(a) + i + 1) for i in range(len(a) - 1)] + [(o + i, o + len(a) + i + 1, o + len(a) + i) for i in range(len(a) - 1)]
    V, NN, C, F = np.vstack(V), np.vstack(NN), np.vstack(C), np.array(F)
    if np.cross(V[F[0, 1]] - V[F[0, 0]], V[F[0, 2]] - V[F[0, 0]]) @ NN[0] < 0:
        F = F[:, ::-1]
    return bag.add(mat, V, F, V[:, :2], C, NN)


def polypores(bag, ligne, rng, n, t0, t1, vers_, r=(0.06, 0.14), tint=(0.62, 0.44, 0.28)):
    """Des champignons en console, étagés sur un tronc."""
    P, N = ligne[2], ligne[3]
    m, k = P.shape[0], P.shape[1] - 1
    for t in np.sort(rng.uniform(t0, t1, n)):
        i = int(t * (m - 1))
        j = int((N[i, :k] @ unit(np.asarray(vers_, float) + rng.normal(0, 0.35, 3))).argmax())
        o, d = P[i, j], unit(N[i, j] * (1, 0, 1))
        q = rng.uniform(*r)
        c = tints(rng, tint, 0.10)
        boule(bag, 'lisse', o + d * q * 0.35, q, mix(c, (0.90, 0.84, 0.72), 0.35), 13, 6, 0.32, unit(UP + d * 0.10), c * 0.86)
        boule(bag, 'lisse', o + d * q * 0.38 - UP * q * 0.10, q * 1.02, (0.93, 0.88, 0.78), 11, 4, 0.18, unit(UP + d * 0.10))


def gui(bag, rng, at, r=0.32, tint=(0.96, 1.0, 0.62)):
    """Une boule de gui."""
    bulles = [(np.asarray(at, float), (r, r * 0.92, r))]
    return buissonner(bag, 'feuillu', rng, bulles, 26, (tint,), (0,), (r * 0.95, r * 1.35), 0.55, sol=0.0, ouvert=0.9, sortent=0.6)


def fruits(bag, rng, noeuds, bulles, n, r=0.055, teintes=((0.78, 0.16, 0.12), (0.86, 0.36, 0.16)), bas=1.4, sors=(0.14, 0.26), queue=0.05, dessous=(0.80, 0.62, 0.26), ecart=0.20):
    """Des pommes, pendues aux brindilles du bord des touffes (noeuds : ce que rend arbre) ; dessous : la teinte de leur ventre."""
    N_, _, rr = noeuds
    C, A = np.array([b[0] for b in bulles], float), np.array([b[1] for b in bulles], float)
    rel = (N_[:, None] - C[None]) / A[None]
    near = np.linalg.norm(rel, axis=2).argmin(1)
    out = (N_ - C[near]) / A[near]
    ok = np.flatnonzero((rr < 0.05) & (N_[:, 1] > bas) & (np.linalg.norm(out, axis=1) > 0.55) & (out[:, 1] < 0.60))
    pris = []
    for i in rng.permutation(ok):
        q = N_[i] + unit(out[i] * (1, 0.6, 1)) * rng.uniform(*sors) - UP * (queue + r)
        if len(pris) >= n:
            break
        if any(np.linalg.norm(q - x) < ecart * rng.uniform(0.4, 1.0) for x in pris):
            continue
        pris.append(q)
        c = tints(rng, teintes[rng.integers(len(teintes))], 0.12, 0.03)
        k = r * rng.uniform(0.85, 1.12)
        boule(bag, 'glacis', q, k, mix(np.asarray(dessous, float), c, rng.uniform(0.35, 0.9)), 9, 6, 0.92, UP, c)
        tube(bag, 'bois', np.array((q + UP * k * 0.8, q + UP * (k * 0.8 + queue))), 0.005, 4, tint=(0.6, 0.5, 0.4))
    return pris
