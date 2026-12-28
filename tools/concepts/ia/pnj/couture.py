"""Couture des bras : le vêtement est sculpté d'un seul tenant, buste et manches au repos, puis sa
maille est coupée à l'emmanchure. Le jeu garde le bord de la manche au buste et tourne le reste avec
le bras (src/view/soft_joints.gd) : rien ne se décolle quand le bras bouge.

    tout = J.coudre(gambison, manche)          # un seul volume, l'épaule fondue
    J.buste(p, tout, 'gambison_haut', ...)     # le buste s'arrête à l'emmanchure
    J.manche(p, tout, 'manche_d', ...)         # la manche part du même anneau et rentre dessous
    J.couche(p, tout, ou, 0.010, ...)          # une pèlerine, coupée au même endroit

base.haut_bas et base.manche s'en servent d'eux-mêmes. L'aisselle (Tout.aisselle) est écrite à côté du
modèle : le jeu ouvre la manche en éventail autour d'elle."""
import math

import bmesh
import numpy as np
from scipy import ndimage

import habits as H
import opus_lib as L
from atelier import SHOULDER, say

F = np.float32
# Le col de l'anneau : il monte de l'aisselle vers le dessus de l'épaule en penchant vers le cou.
COL = (0.205, 1.420)
CREUX = 1.262            # hauteur de l'aisselle quand le bras touche le corps jusqu'en bas (m)
FONDU = {'aisselle': 0.016, 'epaule': 0.046, 'bas': 1.235, 'haut': 1.340}   # rayon du raccord : sous le bras, puis sur l'épaule
MARGE = 0.018            # la maille dépasse la coupe d'autant avant d'être rognée : l'arête est nette
RENTRE = (0.0065, 0.0018)   # la manche continue sous le buste : longueur, profondeur (m)
POINTS = 34              # sommets communs aux deux bords d'une emmanchure
AUTOUR = 0.045           # une manche se prolonge d'autant hors de sa grille (m)
PRES = 0.0030            # un sommet plus près que ça de la coupe y est posé, au lieu de couper son arête (m)
COUVERT = 5.0            # ce qu'une pèlerine couvre n'est plus gardé, aussi loin de son bord (« where » de couche)
ENFONCE = 0.0060         # et plus près du bord, il est enfoncé d'autant (m)
BISEAU = 0.9             # pente du flanc et du bras juste sous l'aisselle
SOUS = 0.011             # l'éventail tourne un peu sous la couture : le creux de l'aisselle est rond


class Tout(L.Field):
    """Un tronc et ses manches. pli : le creux de l'aisselle droite (x, y), repère du modèle."""
    pli, pente = (0.227, 1.272), 0.15

    def anneau(self, q):
        """Distance à la coupe, positive du côté du bras ; elle ne vaut qu'au-dessus de l'aisselle."""
        x0, y0 = self.pli
        return np.abs(q[..., 0]) - (F(x0) + F(self.pente) * (F(y0) - q[..., 1]))

    def corps(self):
        """Le vêtement sans ses bras : cousu au-dessus de l'aisselle, le tronc seul au-dessous. Base de ce
        qui s'enfile par-dessus sans couvrir les bras (un sac, un corset)."""
        out = L.Field(*self.ax)
        out.d = np.where(self.ax[1][None, :, None] >= F(self.pli[1]), self.d, self.tronc.d)
        return out

    def epaule(self, dessus=None):
        """Le bras droit seul, repère de l'épaule, avec ce qu'on y a posé (dessus : le volume rendu par
        couche). Pour y planter des feuilles ou des plumes ; None du côté de la coupe."""
        f = _fenetre(_volume(self, (dessus or self).d, np.minimum(self.bras[1], dessus.d) if dessus else self.bras[1], 1), 1)
        out = L.Field(*[a - F(o) for a, o in zip(f.ax, SHOULDER)])
        out.d = f.d
        return out

    @property
    def aisselle(self):
        return [round(float(self.pli[0] - SHOULDER[0]), 4), round(float(self.pli[1] - SOUS - SHOULDER[1]), 4)]


def _fond(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * F(0.25)


def _prolonge(f):
    """Une forme n'est sculptée que dans sa fenêtre (opus_lib.ell) : au-delà, la distance saute à un mètre,
    et une étoffe épaisse posée dessus s'y coupait net, avec une tache sombre. Rend le même volume, la
    distance prolongée."""
    vide = f.d > 0.2
    if not vide.any() or vide.all():
        return f
    loin, pres = ndimage.distance_transform_edt(vide, sampling=[float(a[1] - a[0]) for a in f.ax], return_indices=True)
    out = L.Field(*f.ax)
    out.d = np.where(vide, f.d[tuple(pres)] + loin.astype(F), f.d)
    return out


def _pose(bras, tout, s):
    """Le volume d'une manche (repère de l'épaule), relu sur la grille du tronc, côté s. Il se prolonge
    un peu hors de sa propre grille, sinon une pèlerine posée dessus s'y couperait net."""
    a, b = np.array([ax[0] for ax in bras.ax]), np.array([ax[-1] for ax in bras.ax])
    lo, hi = a - AUTOUR + SHOULDER, b + AUTOUR + SHOULDER
    if s < 0:
        lo, hi = np.array([-hi[0], lo[1], lo[2]]), np.array([-lo[0], hi[1], hi[2]])
    sl = tuple(slice(max(int(np.searchsorted(ax, u)), 0), int(np.searchsorted(ax, v, 'right'))) for ax, u, v in zip(tout.ax, lo, hi))
    X, Y, Z = np.meshgrid(*[ax[k] for ax, k in zip(tout.ax, sl)], indexing='ij')
    q = np.stack([(s * X - F(SHOULDER[0])).ravel(), (Y - F(SHOULDER[1])).ravel(), Z.ravel()], 1).astype(F)
    d = bras.value(q)
    loin = np.linalg.norm(q - np.clip(q, a, b), axis=1)
    out = np.full(tout.d.shape, 0.05, F)
    out[sl] = np.where((loin > 0) & (d < 0), 0.05, d + loin).reshape(X.shape)      # dedans, le bras reste coupé net
    return out


def _creux(tronc, tout, bras):
    """Le point le plus bas de la couture : là où l'arrondi referme le jour entre le bras et le flanc.
    Quand le bras touche le corps, elle s'arrête à CREUX."""
    ici = lambda y: (tronc.cast((0.50, y, 0.0), (-1, 0, 0)), bras.cast((-0.30, y - SHOULDER[1], 0.0), (1, 0, 0)))
    flanc, dedans = ici(CREUX)
    a = float(flanc[0]) if flanc is not None else COL[0]
    b = float(dedans[0]) + SHOULDER[0] if dedans is not None else a
    best = None
    for z in (-0.012, 0.0, 0.012):
        for x in np.linspace(min(a, b) - 0.012, max(a, b) + 0.012, 17):
            y = np.arange(CREUX - 0.02, 1.350, 0.001)
            v = tout.value(np.stack([np.full(len(y), x), y, np.full(len(y), z)], 1))
            if v[0] > 0 and (v < 0).any():
                top = float(y[int(np.argmax(v < 0))])
                if best is None or top > best[1]:
                    best = (float(x), top)
    if best is None:
        return (max((a + b) / 2, a + 0.004), CREUX), False
    return (best[0], best[1] - 0.004), True


def tour(q, bras=0.235, rayon=0.118, axe=0.012):
    """Longueur le long du tour d'épaules, signée : 0 au milieu de la poitrine, puis par-dessus le bras
    jusqu'au milieu du dos. Pour des dents ou des plis réguliers d'un bout à l'autre d'une pèlerine."""
    x, z = np.abs(q[:, 0]), q[:, 2] - axe
    rond = np.arctan2(np.maximum(x - bras, 0), -z)
    s = np.where(z < 0, np.minimum(x, bras), 2 * bras + math.pi * rayon - np.minimum(x, bras))
    return np.sign(q[:, 0] + 1e-9) * np.where(x > bras, bras + rayon * rond, s)


TOUR = 2 * (2 * 0.235 + math.pi * 0.118)      # le tour complet


def coudre(tronc, bras, gauche=None, pli=None, epaule=None, aisselle=None, col=COL):
    """Un seul volume : le tronc (repère du modèle), la manche droite (repère de l'épaule) et la même à
    gauche, ou une autre. epaule, aisselle : rayons du raccord ; pli : le creux, imposé."""
    out, pareil = Tout(*tronc.ax), gauche is None
    k0, k1 = aisselle or FONDU['aisselle'], epaule or FONDU['epaule']
    k = (F(k0) + F(k1 - k0) * L.step(FONDU['bas'], FONDU['haut'], out.ax[1]))[None, :, None]
    out.tronc = tronc
    bras, gauche = _prolonge(bras), _prolonge(gauche or bras)
    out.bras = {1: _pose(bras, out, 1), -1: _pose(gauche, out, -1)}
    out.d = _fond(_fond(tronc.d, out.bras[1], k), out.bras[-1], k)
    if pareil and np.allclose(out.ax[0], -out.ax[0][::-1], atol=1e-4):
        # l'épaule gauche est le miroir de la droite : la manche recopiée tombe juste sur son anneau
        w = (L.step(0.120, 0.165, np.abs(out.ax[0])) * (out.ax[0] < 0))[:, None, None] * L.step(1.18, 1.23, out.ax[1])[None, :, None]
        out.d = out.d * (1 - w) + out.d[::-1] * w
    out.pli, libre = (pli, True) if pli else _creux(tronc, out, bras)
    out.pente = max((out.pli[0] - col[0]) / (col[1] - out.pli[1]), 0.0)
    say('couture : aisselle à x %.3f, y %.3f%s' % (*out.pli, '' if libre else ' (bras contre le corps)'))
    return out


def _grilles(tout):
    x, y = tout.ax[0][:, None, None], tout.ax[1][None, :, None]
    x0, y0 = tout.pli
    return x, y - F(y0), np.abs(x) - (F(x0) + F(tout.pente) * (F(y0) - y))


def _volume(tout, plein, seul, cote):
    """Une moitié de l'étoffe, qui dépasse un peu la coupe. plein : le volume cousu ; seul : le tronc
    ou le bras sans l'autre, sous l'aisselle. cote : 0 le buste, 1 ou -1 un bras."""
    x, h, P = _grilles(tout)
    if cote:
        P = np.where(x * cote > 0, -P, F(1.0))
    out = Tout(*tout.ax)
    out.pli, out.pente = tout.pli, tout.pente
    haut = np.maximum(np.maximum(plein, P - F(MARGE)), -h)
    bas = np.maximum(seul, np.minimum(P, h))
    # juste sous l'aisselle, ni le flanc ni le bras ne traverse la coupe : un biseau, caché par le bras
    bas = np.maximum(bas, (F(tout.pli[0]) - np.abs(x) if cote else np.abs(x) - F(tout.pli[0])) + F(BISEAU) * h)
    out.d = np.minimum(haut, bas).astype(F)
    return out


def _fil(tout, plein):
    """La ligne où l'étoffe traverse la coupe, à droite, vue de son centre : (hauteur du centre, points).
    Les deux bords y passent exactement : ni jour ni marche entre deux mailles allégées à part."""
    x0, y0 = tout.pli
    haut = plein.cast((x0 - tout.pente * 0.17, 1.75, 0.0), (0, -1, 0))
    yc = (y0 + (float(haut[1]) if haut is not None else 1.43)) / 2
    a = np.arange(POINTS) / POINTS * math.tau
    r = np.linspace(0.26, 0.004, 1025)
    y, z = yc - np.outer(np.cos(a), r), np.outer(np.sin(a), r)
    q = np.stack([x0 + tout.pente * (y0 - y), y, z], -1)
    v = np.maximum(plein.value(q.reshape(-1, 3)).reshape(y.shape), y0 - y)
    k = np.argmax(v < 0, 1)                       # le premier point dedans, en venant de dehors
    row = np.arange(POINTS)
    v0, v1 = v[row, np.maximum(k - 1, 0)], v[row, k]
    t = np.where(k > 0, v0 / np.maximum(v0 - v1, 1e-9), 0)
    return yc, q[row, np.maximum(k - 1, 0)] * (1 - t[:, None]) + q[row, k] * t[:, None]


def _passe(bm, tout, fil, s, coupe):
    """Fait passer le bord coupé par les points du fil (s : 1 à droite, -1 à gauche ; coupe : les
    sommets nés de la coupe ou posés dessus)."""
    yc, knots = fil
    y0, n = tout.pli[1], len(knots)
    step = math.tau / n
    game = lambda w: np.array([w.co[0] * s, w.co[2], -w.co[1]])
    angle = lambda q: math.atan2(q[2], yc - q[1]) % math.tau

    def pose(w, q):
        w.co = (float(q[0]) * s, -float(q[2]), float(q[1]))

    def bord(e):
        if not e.is_boundary or not all(w in coupe for w in e.verts):
            return False
        q = np.array([game(w) for w in e.verts])
        return bool(q[:, 0].min() > 0.05 and np.abs(tout.anneau(q)).max() < 2 * PRES and q[:, 1].min() > y0 - 0.0035 - PRES)
    edges = [e for e in bm.edges if bord(e)]
    seen = {w: angle(game(w)) / step for e in edges for w in e.verts}
    for w, a in list(seen.items()):               # un sommet proche d'un point du fil y est posé
        k = round(a)
        if abs(a - k) < 0.22:
            seen[w] = float(k % n)
    for e in edges:
        a, b = seen[e.verts[0]], seen[e.verts[1]]
        turn = (b - a + n / 2) % n - n / 2
        first, last = e.verts
        inner = range(math.floor(a) + 1, math.ceil(a + turn)) if turn > 0 else range(math.ceil(a) - 1, math.floor(a + turn), -1)
        rest, done = e, 0.0
        for k in inner:
            t = (k - a) / turn
            if not 0 < t < 1:
                continue
            part, new = bmesh.utils.edge_split(rest, first, (t - done) / (1 - done))
            seen[new], done = float(k % n), t
            rest = next(x for x in new.link_edges if last in x.verts)
            first = new
    for w, a in seen.items():
        k = int(math.floor(a + 1e-6))
        t = max(a - k, 0.0)
        p, q = knots[k % n], knots[(k + 1) % n]
        if t > 1e-5:                              # sur le segment, vu du centre
            c, d = np.array([yc - p[1], p[2]]), np.array([yc - q[1], q[2]])
            way = np.array([math.cos(a * step), math.sin(a * step)])
            u = c[0] * way[1] - c[1] * way[0]
            v = d[0] * way[1] - d[1] * way[0]
            t = float(np.clip(u / (u - v), 0, 1)) if abs(u - v) > 1e-9 else t
        pose(w, p * (1 - t) + q * t)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])


def _rogne(ob, tout, cote, plein=None):
    """Coupe la maille juste sur l'anneau, jette ce qui dépasse et fait passer le bord par le fil."""
    y0 = tout.pli[1]
    fil = _fil(tout, plein or tout)

    def champ(q):
        P = tout.anneau(q)
        P = np.where(q[:, 0] * cote > 0, -P, 1.0) if cote else P
        return np.minimum(P, q[:, 1] - y0 + 0.003)
    v = L.points(ob)
    s = np.asarray(champ(v), float)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    layer = bm.verts.layers.float.new('cote')
    for w in bm.verts:
        w[layer] = s[w.index]
    for e in bm.edges:                          # un sommet presque sur la coupe y est posé : pas d'éclat
        a, b = e.verts
        if a[layer] * b[layer] < 0:
            t = a[layer] / (a[layer] - b[layer])
            if t < 0.10 and abs(a[layer]) < PRES:
                a[layer] = 0.0
            elif t > 0.90 and abs(b[layer]) < PRES:
                b[layer] = 0.0
    for e in [e for e in bm.edges if e.verts[0][layer] * e.verts[1][layer] < 0]:
        a, b = e.verts
        t = a[layer] / (a[layer] - b[layer])
        _, new = bmesh.utils.edge_split(e, a, t)
        new[layer] = 0.0
    for f in bm.faces[:]:
        if len(f.verts) > 3:
            zero = [w for w in f.verts if w[layer] == 0.0]
            sides = {w[layer] > 0 for w in f.verts if w[layer] != 0.0}
            if len(zero) == 2 and len(sides) == 2:
                bmesh.utils.face_split(f, zero[0], zero[1])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    gone = [f for f in bm.faces if max(w[layer] for w in f.verts) > 0 and min(w[layer] for w in f.verts) >= 0]
    bmesh.ops.delete(bm, geom=gone, context='FACES')
    coupe = {w for w in bm.verts if w[layer] == 0.0}
    for s_ in ((cote,) if cote else (1, -1)):
        _passe(bm, tout, fil, s_, coupe)
    bm.verts.layers.float.remove(layer)
    if cote:
        _rentre(bm, plein or tout, tout, cote)
    for name in ('wn',):
        old = bm.loops.layers.float_vector.get(name)
        if old is not None:
            bm.loops.layers.float_vector.remove(old)
    bm.to_mesh(ob.data)
    bm.free()


def _rentre(bm, plein, tout, cote):
    """Le bord de la manche continue un peu sous le buste : aucun pixel ne passe entre les deux."""
    y0 = tout.pli[1]
    game = lambda w: np.array([w.co[0], w.co[2], -w.co[1]])
    edge = []
    for e in bm.edges:
        if e.is_boundary:
            q = np.array([game(w) for w in e.verts])
            if np.abs(tout.anneau(q)).max() < 0.0008 and q[:, 1].min() > y0 - 0.002:
                edge.append(e)
    made = [w for w in bmesh.ops.extrude_edge_only(bm, edges=edge)['geom'] if isinstance(w, bmesh.types.BMVert)] if edge else []
    if not made:
        return
    q = np.array([game(w) for w in made])
    n = plein.normal(q)
    order = np.argsort(np.arctan2(q[:, 2], q[:, 1].mean() - q[:, 1]))      # l'ourlet reste lisse dans le pli
    m = n[order]
    for _ in range(3):
        m = L.unit(np.roll(m, 1, 0) + 2 * m + np.roll(m, -1, 0))
    n[order] = m
    way = np.stack([np.full(len(q), -float(cote)), np.full(len(q), -tout.pente), np.zeros(len(q))], 1)
    way = L.unit(way - (way * n).sum(1, keepdims=True) * n)
    q = q + way * RENTRE[0] - n * RENTRE[1]
    for w, p in zip(made, q):
        w.co = (float(p[0]), -float(p[2]), float(p[1]))


def _normales(ob, field):
    if 'wn' in ob.data.attributes:
        ob.data.attributes.remove(ob.data.attributes['wn'])
    L.own_normals(ob, field)


def buste(p, tout, name, mat, tris, weight=None, cut=None):
    """Le haut du vêtement, sans les bras. cut : hauteur sous laquelle on s'arrête (la taille)."""
    f = _volume(tout, tout.d, tout.tronc.d, 0)
    if cut is not None:
        f.d = np.maximum(f.d, (F(cut) - f.ax[1])[None, :, None])
    ob = f.object(name, mat, tris, weight, detail=tout)
    if cut is not None:
        L.cull(ob, lambda q: q[:, 1] < cut + 0.0015)
    _rogne(ob, tout, 0)
    _normales(ob, tout)
    if p is not None:
        p.poser('torse', ob)
    return ob


def manche(p, tout, name, mat, tris, side='d', weight=None):
    """Une manche, de l'emmanchure au coude, dans le repère de l'épaule."""
    s = 1 if side == 'd' else -1
    f = _fenetre(_volume(tout, tout.d, tout.bras[s], s), s)
    ob = f.object(name, mat, tris, weight and (lambda q: weight(q - SHOULDER * (s, 1, 1))), detail=tout)
    _rogne(ob, tout, s)
    _normales(ob, tout)
    L.place(ob, -SHOULDER * (s, 1, 1))
    if p is not None:
        p.poser('bras_' + side, ob)
    return ob


def _fenetre(f, s, x0=0.150, y0=0.94):
    """Seulement la partie du volume autour d'un bras : bien plus vite maillée."""
    ax = f.ax[0] * s
    keep = [np.nonzero(ax >= x0)[0], np.nonzero(f.ax[1] >= y0)[0]]
    sl = tuple(slice(k[0], k[-1] + 1) for k in keep) + (slice(None),)
    out = Tout(*[a[q] for a, q in zip(f.ax, sl)])
    out.pli, out.pente, out.d = f.pli, f.pente, f.d[sl]
    return out


def _dessous(ob, at, where, out, tout):
    """Ce qu'une épaisseur couvre, enfoncé près de son bord et retiré plus loin : deux mailles allégées
    à part se traverseraient. at : l'origine de la pièce dans le repère du modèle."""
    q = L.points(ob) + at
    w = np.asarray(where(q.astype(F)), float)
    under = out.value(q)
    deep = ENFONCE * L.step(0.5, 2.5, w) * (under < 0.004)
    L.set_points(ob, q - tout.normal(q) * deep[:, None] - at)
    L.cull(ob, lambda _: (w > COUVERT) & (under < -0.002))


def couche(p, tout, where, thick, name, mats, tris, relief=None, weight=None, lo=None, hi=None, band=0.055, base=None, sides='d', hidden=None, flanc=False):
    """Une épaisseur (pèlerine, fourrure) posée sur le vêtement cousu : du buste aux bras, coupée au
    même anneau. where : distance à son bord, en 4 à 6 mm ; base : le vêtement et ce qui s'y ajoute (une
    capuche) ; mats, tris : au buste, aux bras (« x_bras » : la recette de x, dans le repère du modèle,
    voir atelier._secours) ; flanc : sous l'aisselle elle habille le flanc, pas le bras (un vêtement
    sans manches).
    Rend son volume."""
    dessous = base or tout
    _, out = H.couche(dessous, where, thick, 'x', 'x', 1, relief, lo=lo, hi=hi, band=band, mesh=False)

    def fine(q):
        w = np.ones(len(q), F) if weight is None else np.asarray(weight(q), F)
        return np.where(np.abs(where(q.astype(F))) < 2.2, np.minimum(w, 0.30), w)

    def cache(q):
        return (dessous.value(q) < -0.0060) | (where(q.astype(F)) < -0.75)
    for part, piece in [(0, 'torse')] + [(1 if s == 'd' else -1, 'bras_' + s) for s in sides]:
        for ob in p.pieces.get(piece, []):
            if ob.name in L.FIELDS:         # une étoffe sculptée, pas un accessoire
                _dessous(ob, SHOULDER * (part, 1, 1) if part else np.zeros(3), where, out, tout)
    for part, piece, mat, n in [(0, 'torse', mats[0], tris[0])] + [(1 if s == 'd' else -1, 'bras_' + s, mats[1], tris[1]) for s in sides]:
        f = _volume(tout, out.d, np.full_like(out.d, 0.05) if part and flanc else out.d, part)
        if part:
            f = _fenetre(f, part)
        ob = f.object('%s_%s' % (name, piece), mat, n, fine, detail=out, cache=cache)
        L.cull(ob, cache)
        if hidden is not None:
            L.cull(ob, hidden)
        _rogne(ob, tout, part, out)
        _normales(ob, out)
        if part:
            L.place(ob, -SHOULDER * (part, 1, 1))
        p.poser(piece, ob)
    out.pli, out.pente = tout.pli, tout.pente
    return out


def pelerine(p, tout, name, mat, tris, bas, cou=1.474, fente=None, epais=0.011, plis=0.008, nombre=9, monte=0.040, dents=None, base=None, relief=None, seed=4, weight=None, large=None, encolure=None, cape=0.0):
    """Une pèlerine, un collet, un mantelet : la poitrine, le dos et le dessus des bras d'un seul tenant.
    bas, cou : hauteurs du bord et du col, nombres ou fonctions de l'angle (0 devant, pi derrière) ;
    encolure : au lieu de cou, demi-largeur d'une encolure en ovale, pour une épaule aussi haute que lui ;
    monte : de combien le bord remonte sur le bras ; fente : demi-ouverture devant, au col puis en bas ;
    dents(s) : bord déchiqueté, selon la longueur s depuis le milieu du devant (m), le même des deux
    côtés ; plis, nombre : creux et serré des plis tombants ; large : demi-largeur, pour un collet qui
    s'arrête avant les bras ; cape : de combien elle se soulève au dos, sur la cape qui en sort. Rend son
    volume."""
    of = lambda v, a: np.asarray(v(a), F) if callable(v) else np.full(len(a), v, F)

    def where(q):
        x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
        a = np.arctan2(x, -(z - 0.012))
        low = of(bas, a) + monte * L.step(0.150, 0.345, x) + (dents(np.abs(tour(q))) if dents else 0)
        haut = of(cou, a) - y
        if encolure:
            haut = (np.sqrt((x / encolure) ** 2 + ((y - 1.475) / 0.120) ** 2 + ((z + 0.015) / 0.155) ** 2) - 1) * 0.120
        d = np.minimum(y - low, haut)
        if fente:
            half = fente[0] + (fente[1] - fente[0]) * np.clip((1.450 - y) / 0.150, 0, 1.3)
            d = np.where(z < 0.010, np.minimum(d, x - half), d)
        if large:
            d = np.minimum(d, large - x)
        return (d / 0.004).astype(F)

    def drape(q, n):
        x = np.abs(q[:, 0])
        h = plis * (H.plis(np.stack([x, q[:, 1], q[:, 2]], 1), np.stack([x, -x * 0.6 - 0.05, q[:, 2]], 1), nombre, 0.2, seed) - 0.35)
        h = h * L.step(1.470, 1.400, q[:, 1]) + cape * L.step(-0.03, 0.04, q[:, 2]) * L.step(1.400, 1.340, q[:, 1])
        return h + (relief(q, n) if relief else 0)
    return couche(p, tout, where, epais, name, (mat, mat + '_bras'), tris, drape, weight=weight, lo=(-0.45, 1.12, -0.36), hi=(0.45, 1.56, 0.36), base=base, sides='' if large else 'd')


def lambeaux(creux, pas=0.075, seed=1):
    """Bord en lambeaux pour pelerine : des languettes inégales, creusées jusqu'à creux (m)."""
    return lambda s: creux * np.abs(np.sin(s * math.pi / pas + seed)) * (0.4 + 0.6 * np.abs(np.sin(s * math.pi / pas * 0.41 + 2.1 * seed)))
