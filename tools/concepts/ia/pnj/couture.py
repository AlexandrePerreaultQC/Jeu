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
SOUS = 0.011             # l'éventail tourne un peu sous la couture : le creux de l'aisselle est rond


class Tout(L.Field):
    """Un tronc et ses manches. pli : le creux de l'aisselle droite (x, y), repère du modèle."""
    pli, pente = (0.227, 1.272), 0.15

    def anneau(self, q):
        """Distance à la coupe, positive du côté du bras ; elle ne vaut qu'au-dessus de l'aisselle."""
        x0, y0 = self.pli
        return np.abs(q[..., 0]) - (F(x0) + F(self.pente) * (F(y0) - q[..., 1]))

    @property
    def aisselle(self):
        return [round(float(self.pli[0] - SHOULDER[0]), 4), round(float(self.pli[1] - SOUS - SHOULDER[1]), 4)]


def _fond(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * F(0.25)


def _pose(bras, tout, s):
    """Le volume d'une manche (repère de l'épaule), relu sur la grille du tronc, côté s."""
    a, b = np.array([ax[0] for ax in bras.ax]), np.array([ax[-1] for ax in bras.ax])
    lo, hi = a + SHOULDER, b + SHOULDER
    if s < 0:
        lo, hi = np.array([-hi[0], lo[1], lo[2]]), np.array([-lo[0], hi[1], hi[2]])
    sl = tuple(slice(max(int(np.searchsorted(ax, u)), 0), int(np.searchsorted(ax, v, 'right'))) for ax, u, v in zip(tout.ax, lo, hi))
    X, Y, Z = np.meshgrid(*[ax[k] for ax, k in zip(tout.ax, sl)], indexing='ij')
    out = np.full(tout.d.shape, 0.05, F)
    out[sl] = bras.value(np.stack([(s * X - F(SHOULDER[0])).ravel(), (Y - F(SHOULDER[1])).ravel(), Z.ravel()], 1)).reshape(X.shape)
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


def coudre(tronc, bras, gauche=None, pli=None, epaule=None, aisselle=None, col=COL):
    """Un seul volume : le tronc (repère du modèle), la manche droite (repère de l'épaule) et la même à
    gauche, ou une autre. epaule, aisselle : rayons du raccord ; pli : le creux, imposé."""
    out = Tout(*tronc.ax)
    k0, k1 = aisselle or FONDU['aisselle'], epaule or FONDU['epaule']
    k = (F(k0) + F(k1 - k0) * L.step(FONDU['bas'], FONDU['haut'], out.ax[1]))[None, :, None]
    out.tronc = tronc
    out.bras = {1: _pose(bras, out, 1), -1: _pose(gauche or bras, out, -1)}
    out.d = _fond(_fond(tronc.d, out.bras[1], k), out.bras[-1], k)
    if gauche is None and np.allclose(out.ax[0], -out.ax[0][::-1], atol=1e-4):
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
    out.d = np.minimum(haut, bas).astype(F)
    return out


def _rogne(ob, tout, cote):
    """Coupe la maille juste sur l'anneau et jette ce qui dépasse."""
    y0 = tout.pli[1]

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
            if t < 0.10:
                a[layer] = 0.0
            elif t > 0.90:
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
    bm.verts.layers.float.remove(layer)
    if cote:
        _rentre(bm, tout, cote)
    for name in ('wn',):
        old = bm.loops.layers.float_vector.get(name)
        if old is not None:
            bm.loops.layers.float_vector.remove(old)
    bm.to_mesh(ob.data)
    bm.free()


def _rentre(bm, tout, cote):
    """Le bord de la manche continue sous le buste : aucun jour entre deux mailles allégées à part."""
    y0 = tout.pli[1]
    game = lambda w: np.array([w.co[0], w.co[2], -w.co[1]])
    edge = []
    for e in bm.edges:
        if e.is_boundary:
            q = np.array([game(w) for w in e.verts])
            if np.abs(tout.anneau(q)).max() < 0.004 and q[:, 1].min() > y0 - 0.010:
                edge.append(e)
    made = [w for w in bmesh.ops.extrude_edge_only(bm, edges=edge)['geom'] if isinstance(w, bmesh.types.BMVert)] if edge else []
    if not made:
        return
    q = np.array([game(w) for w in made])
    n = tout.normal(q)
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


def couche(p, tout, where, thick, name, mats, tris, relief=None, weight=None, lo=None, hi=None, band=0.055, base=None, sides='d', hidden=None):
    """Une épaisseur (pèlerine, fourrure) posée sur le vêtement cousu : du buste aux bras, coupée au
    même anneau. base : le vêtement et ce qui s'y ajoute (une capuche) ; mats, tris : au buste, aux
    bras. Rend son volume."""
    dessous = base or tout
    _, out = H.couche(dessous, where, thick, 'x', 'x', 1, relief, lo=lo, hi=hi, band=band, mesh=False)

    def fine(q):
        w = np.ones(len(q), F) if weight is None else np.asarray(weight(q), F)
        return np.where(np.abs(where(q.astype(F))) < 2.2, np.minimum(w, 0.30), w)

    def cache(q):
        return (dessous.value(q) < -0.0060) | (where(q.astype(F)) < -0.75)
    for part, piece, mat, n in [(0, 'torse', mats[0], tris[0])] + [(1 if s == 'd' else -1, 'bras_' + s, mats[1], tris[1]) for s in sides]:
        f = _volume(tout, out.d, out.d, part)
        if part:
            f = _fenetre(f, part)
        ob = f.object('%s_%s' % (name, piece), mat, n, fine, detail=out)
        L.cull(ob, cache)
        if hidden is not None:
            L.cull(ob, hidden)
        _rogne(ob, tout, part)
        _normales(ob, out)
        if part:
            L.place(ob, -SHOULDER * (part, 1, 1))
        p.poser(piece, ob)
    out.pli, out.pente = tout.pli, tout.pente
    return out
