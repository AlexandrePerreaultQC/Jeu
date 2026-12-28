"""Têtes de cheval (PNJ 35 à 38). La forme de base vient de mesures relevées sur un vrai cheval vu de
côté ; chaque visage de VISAGES n'en change que quelques nombres (chanfrein, joue, bout du nez, œil,
oreilles). Repère de la tête : x vers la droite, y vers le chanfrein, f de la nuque au bout du nez, en
mètres pour une tête de 0,60 m."""
import math

import numpy as np
from scipy.interpolate import CubicSpline, make_interp_spline

import atelier as At
from atelier import F, L, T
import pelage
import tetes

HAUT = (.06, .20, .40, .60, .80, .94)                                    # hauteurs des demi-largeurs, du dessus (0) au dessous (1)
COUPES = np.array([  # f, dessus, dessous, demi-largeurs à ces hauteurs
    (-.056, -.020, -.032, .004, .007, .008, .008, .006, .004),
    (-.040, .022, -.074, .022, .038, .044, .042, .034, .020),
    (-.010, .046, -.098, .034, .056, .062, .060, .050, .030),
    (.040, .066, -.120, .040, .068, .076, .074, .062, .038),
    (.090, .080, -.150, .044, .078, .086, .084, .074, .048),
    (.140, .086, -.182, .046, .083, .089, .087, .080, .060),
    (.190, .083, -.206, .044, .080, .085, .086, .080, .061),
    (.240, .080, -.215, .039, .069, .078, .081, .076, .057),
    (.290, .080, -.202, .033, .056, .071, .069, .061, .044),
    (.340, .081, -.167, .029, .047, .062, .056, .046, .030),
    (.400, .083, -.134, .026, .041, .053, .049, .039, .026),
    (.460, .085, -.105, .026, .041, .052, .049, .040, .026),
    (.520, .083, -.086, .027, .046, .056, .052, .043, .028)])
BOUT = (.520, .604, 2.3, -.016)                                          # le bout du nez : début, fin, arrondi, descente de l'axe
AUGE = ((.02, .12, .30, .44), (0, .017, .015, 0), (.020, .034, .026, .012))   # creux entre les mâchoires : f, profondeur, demi-écart des deux branches

BASE = dict(
    bosse=0.0,          # chanfrein : + busqué, - creux (m)
    bosse_f=.330,       # où il l'est le plus
    front=0.0,          # front bombé (m)
    joue=1.0,           # hauteur de la ganache
    nez=1.0,            # hauteur du bout du nez
    large=1.0,          # largeur du crâne
    nez_large=1.0,      # largeur du bout du nez
    oeil=(.0650, .0310, .2080), oeil_r=.0265, regard=(.91, .05, .41), fente=(.0285, .0185, .0130), penche=.50,
    sec=1.0,            # os, muscles et veines visibles sous la peau
    naseau=1.0,         # ouverture des naseaux
    levre=0.0,          # lèvres pendantes (m)
    oreille=dict(pied=(.0500, .0360, .0380), long=.158, large=.0315, axe=(.12, .74, -.66), lyre=.012, ouvre=(.62, .30, .72)),
    mors=(.0540, -.0680, .4420))

VISAGES = {
    'selle': dict(),                                                     # le cheval de la photo : chanfrein droit, tête sèche
    'arabe': dict(                                                       # fine : chanfrein creux, grand œil, petit bout du nez, oreilles en lyre
        bosse=-.0180, bosse_f=.350, front=.0060, joue=1.02, nez=.83, nez_large=.92, large=1.03, sec=1.35, naseau=1.22,
        oeil=(.0640, .0270, .2140), oeil_r=.0295, fente=(.0325, .0225, .0150), penche=.46,
        oreille=dict(long=.142, large=.0295, lyre=.020)),
    'trait': dict(                                                       # puissante : chanfrein busqué, grosse mâchoire, lèvres épaisses
        bosse=.0190, bosse_f=.370, front=-.0030, joue=1.08, nez=1.14, nez_large=1.22, large=1.10, sec=.70, naseau=1.05, levre=.0070,
        oeil=(.0725, .0300, .2040), oeil_r=.0255, fente=(.0275, .0165, .0130), penche=.54,
        oreille=dict(long=.152, large=.0345, lyre=.006)),
}


def visage(name):
    """Les nombres d'un visage : BASE, sauf ce qu'il change."""
    v = VISAGES[name]
    return {**BASE, **v, 'oreille': {**BASE['oreille'], **v.get('oreille', {})}}


def lignes(v):
    """Le long de la tête, aux nombres du visage v : f -> (dessus, dessous, demi-largeurs)."""
    c = COUPES.copy()
    f = c[:, 0]
    c[:, 1] += v['bosse'] * np.exp(-((f - v['bosse_f']) / .13) ** 2) + v['front'] * np.exp(-((f - .150) / .07) ** 2)
    jowl, nose = np.exp(-((f - .215) / .10) ** 2), np.interp(f, [.33, .47], [0, 1])
    c[:, 2] = np.where(c[:, 2] < -.05, -.05 + (c[:, 2] + .05) * (1 + (v['joue'] - 1) * jowl), c[:, 2])
    c[:, 1:3] *= (1 + (v['nez'] - 1) * nose)[:, None]
    c[:, 3:] *= (v['large'] + (v['nez_large'] - v['large']) * nose)[:, None]
    return CubicSpline(c[:, 0], c[:, 1:], axis=0, bc_type='natural')


def peau(v, n=240, m=140):
    """La peau de la tête, sans ses détails : (n sections, m points, 3)."""
    f0, f1, pw, dip = BOUT
    f = np.concatenate([np.linspace(COUPES[0, 0], f0, n - 60, endpoint=False), f0 + (f1 - f0) * np.sin(np.linspace(0, math.pi / 2, 60)) * .9999])
    rows = lignes(v)(np.minimum(f, f0))
    u = np.clip((f - f0) / (f1 - f0), 0, 1)[:, None]
    k = np.maximum((1 - u ** pw) ** (1 / pw), .01)                               # le bout se referme en boule un peu carrée
    mid = rows[:, :2].mean(1, keepdims=True)
    rows[:, :2] = mid + dip * u ** 1.5 + (rows[:, :2] - mid) * k
    top, low, w = rows[:, :1], rows[:, 1:2], np.maximum(rows[:, 2:] * k, .0004)
    smooth = CubicSpline(AUGE[0], np.array(AUGE[1:]).T, bc_type='clamped')(np.clip(f, AUGE[0][0], AUGE[0][-1]))
    deep, apart = smooth[:, :1], np.minimum(smooth[:, 1:] * k, w[:, -1:] * .80)
    y = top + (low - top) * np.array(HAUT)[None]
    X = np.concatenate([top * 0, w, apart, top * 0, -apart, -w[:, ::-1], top * 0], 1)
    Y = np.concatenate([top, y, low, low + deep, low, y[:, ::-1], top], 1)
    t = np.linspace(0, 1, X.shape[1])
    s = np.linspace(0, 1, m, endpoint=False)
    XY = make_interp_spline(t, np.stack([X, Y], -1).transpose(1, 0, 2), k=3, bc_type='periodic')(s).transpose(1, 0, 2)
    return np.concatenate([XY, np.broadcast_to(f[:, None, None], (n, m, 1))], -1)


def modeler(f, hd, traits):
    """Creux et bosses doux de la peau, des deux côtés. traits : [(points, largeur, hauteur)], repère
    de la tête ; hauteur < 0 : creux. Chaque trait s'éteint en pente vers ses bords et ses bouts."""
    rows = [(L.spline(np.array(pts, float), 24).astype(F), wide, high) for pts, wide, high in traits]
    every = np.concatenate([r[0] for r in rows])
    pad = max(r[1] for r in rows) * 2.6
    box = hd.pts([(x, y, z) for x in (-every[:, 0].max() - pad, every[:, 0].max() + pad) for y in (every[:, 1].min() - pad, every[:, 1].max() + pad) for z in (every[:, 2].min() - pad, every[:, 2].max() + pad)])

    def fn(P, N):
        H = hd.inv(P)
        H[:, 0] = np.abs(H[:, 0])
        out = np.zeros(len(P), F)
        for line, wide, high in rows:
            d, along = L.seg_dist(H, line)
            total = float(np.linalg.norm(np.diff(line, axis=0), axis=1).sum())
            t = along / max(total, 1e-6)
            ends = L.step(0, .22, t) * L.step(1, .78, t) * .75 + .25 if total > 3 * wide else 1
            out += high * np.exp(-(d / wide) ** 2 * 1.4) * ends
        return out * hd.s
    f.push(fn, box.min(0), box.max(0), .03 * hd.s + .01)


def fente(v):
    """Repère d'un œil droit (repère de la tête) : centre, vers le nez, vers le haut, vers le dehors."""
    g = L.unit(np.array(v['regard'], float))
    e1 = L.unit(np.array([0, 0, 1.0]) - g * g[2])
    e2 = np.cross(g, e1)
    e2 = e2 if e2[1] > 0 else -e2
    a = v['penche']
    return np.array(v['oeil'], float), e1 * math.cos(a) + e2 * math.sin(a), e2 * math.cos(a) - e1 * math.sin(a), g


def paupieres(f, hd, v, lid=.0066):
    """L'œil : une bille sous deux paupières ; la fente est une amande, plus arrondie en haut, dont le
    coin de devant descend vers le nez. fente : demi-longueur, hauteur en haut, en bas."""
    c, e1, e2, g = fente(v)
    r, s, (wide, up, low) = v['oeil_r'], hd.s, v['fente']
    arc = lambda x, h: h * (1 - np.clip(np.abs(x + .12 * wide) / (wide * 1.12), 0, 1) ** 2.1)      # le plus haut vers l'arrière
    hd.ell(c, (r + lid,) * 3, .016, None, both=True)
    m = hd.pts([c + e1 * x + e2 * y + g * z for x in (-.05, .05) for y in (-.05, .05) for z in (-.01, .07)])
    lo, hi = np.minimum(m.min(0), m.min(0) * [1, 1, 1]), m.max(0)

    def almond(X, Y, Z):
        H = hd.inv(np.stack(np.broadcast_arrays(X, Y, Z), -1).reshape(-1, 3).astype(F))
        q = np.stack([np.abs(H[:, 0]), H[:, 1], H[:, 2]], 1) - c.astype(F)
        x, y, z = q @ e1.astype(F), q @ e2.astype(F), q @ g.astype(F)
        d = np.maximum(np.maximum(y - arc(x, up), -arc(x, low) - y) * .85, np.abs(x) - wide)
        return (np.maximum(d, .004 - z) * s).reshape(np.broadcast_shapes(X.shape, Y.shape, Z.shape))
    for box in ((lo, hi), (np.array([-hi[0], lo[1], lo[2]]), np.array([-lo[0], hi[1], hi[2]]))):
        f.shape(almond, *box, .0025 * s, 'cut')                 # la chair reste pleine derrière la paupière : creusée, elle se percerait
    x = np.linspace(-1, 1, 11) * wide
    R_ = r + lid * .55
    for h, fat in ((up, (.0022, .0036, .0044, .0042, .0034, .0022)), (-low, (.0020, .0028, .0031, .0030, .0026, .0020))):
        y = np.sign(h) * arc(x, abs(h)) + np.sign(h) * .0010
        z = np.sqrt(np.maximum(R_ * R_ - x * x - y * y, 1e-5))
        hd.path(c + e1 * x[:, None] + e2 * y[:, None] + g * z[:, None], fat, .0032, 26, both=True)
    y = arc(x, up) + .0095
    z = np.sqrt(np.maximum((r + lid * 1.2) ** 2 - x * x * .8 - y * y, 2e-4))
    hd.stroke((c + e1 * x[:, None] + e2 * y[:, None] + g * z[:, None])[1:-1], .0060, .0014, 0, .7, 20, both=True)       # pli de la paupière


def sculpter(f, hd, v, p):
    """La tête, posée dans le volume f : crâne et mâchoires, muscles, naseaux, lèvres, paupières. Rend
    les lignes des lèvres."""
    s, dry, w, nw, nh = hd.s, v['sec'], v['large'], v['nez_large'], v['nez']
    G = peau(v)
    f.coque(hd.pts(G.reshape(-1, 3)).reshape(G.shape), .012 * s)
    both = dict(both=True)
    hd.ell((.0600 * w, .0330, .2050), (.0290, .0340, .0500), .030, **both)                                        # orbite
    o = v['oreille']['pied']
    hd.path([np.array(o) + [-.004, -.010, .006], np.array(o) + [.002, .012, -.008]], [.0250, .0200], .022, **both)   # pied de l'oreille
    modeler(f, hd, [
        ([(.074 * w, .030, .070), (.083 * w, .026, .120), (.088 * w, .040, .165)], .015, .0050 * dry),              # arcade, de l'oreille à l'œil
        ([(.060 * w, .070, .118), (.064 * w, .066, .150)], .023, -.0062 * dry),                                   # salière
        ([(.080 * w, -.026, .240), (.074 * w, -.027, .300), (.060 * w, -.020, .365)], .0105, .0062 * dry),          # crête de la joue
        ([(.078 * w, -.056, .300), (.064 * w, -.050, .360), (.052, -.036, .430)], .020, -.0050 * dry),              # sous la crête
        ([(.078 * w, -.062, .322), (.062 * w, -.105, .334), (.046 * w, -.140, .335)], .015, -.0050 * dry),          # devant la ganache
        ([(.084 * w, -.100, .235), (.080 * w, -.150, .225)], .050, .0040),                                          # la joue, pleine
        ([(.060 * w, .040, .275), (.046 * w, .040, .350), (.042, .044, .430)], .019, -.0062 * dry),                 # le long de l'os du nez
        ([(.066 * w, .030, -.020), (.074 * w, -.030, .020), (.078 * w, -.090, .055), (.066 * w, -.150, .095)], .021, -.0095),   # derrière la ganache
        ([(.040, .062, .300), (.034 * nw, .064, .400), (.028 * nw, .066, .490)], .010, .0026 * dry),                # muscle du nez
    ])
    # naseaux : une virgule ouverte sur le devant, ses ailes gonflées autour
    a = v['naseau']
    at = lambda *rows: np.array(rows) * [nw, nh, 1]
    hd.path(at((.0400, .0560, .5150), (.0450, .0380, .5400), (.0430, .0140, .5620), (.0330, -.0050, .5740)), np.array([.0110, .0180, .0200, .0140]), .016, 22, **both)
    hole = at((.0510, .0600, .5020), (.0590, .0490, .5320), (.0590, .0230, .5620), (.0480, .0030, .5790))
    hd.trou = hole
    hd.path(np.vstack([hole[:1] * .35 + hole[1:2] * .65, hole[1:]]), np.array([.0042, .0072, .0130, .0125]) * a, .0050, 26, 'cut', **both)
    hd.path(hole[1:] + [-.012, -.003, -.007], np.array([.0050, .0110, .0105]) * a, .004, 26, 'cut', **both)
    hd.stroke([(0, .0400, .5920), (0, .0100, .6040), (0, -.0250, .6040)], .0220, .0036, 0, .5, 12)                # gouttière entre les naseaux
    # lèvres et menton
    drop = v['levre']
    hd.ell((0, -.0240 - drop * .5, .5720), (.0420 * nw, .0250, .0270), .016)
    hd.ell((0, -.0640 - drop, .5360), (.0290 * nw, .0190, .0270), .014)
    mouth = [(0, -.0420, .6040), (.0230, -.0420, .5920), (.0390, -.0420, .5700), (.0470, -.0460, .5350), (.0510, -.0540, .4900), (.0520, -.0680, .4450)]
    lips = [f.line(hd.pts([(k * x * nw, y - drop * .6, z) for x, y, z in mouth]), 30) for k in (-1, 1)]
    for one in lips:
        f.stroke(one, .0085 * s, .0066 * s, 0, .35)
    # veines
    if dry > .5:
        modeler(f, hd, [([(.050, -.140, .347), (.0620, -.0900, .3560), (.0600, -.0300, .3800), (.0520, .0120, .3900), (.0440, .0480, .3600), (.0480, .0560, .3000)], .0042, .0015 * dry),
                        ([(.0540, .0060, .3880), (.0500, .0180, .4300), (.0470, .0320, .4850)], .0040, .0014 * dry)])
    paupieres(f, hd, v)
    return lips


def tete(b, q, p, neck, up, drop):
    """L'encolure (neck : ses lignes, up : son dessus) et la tête du visage p['visage'], penchée de drop.
    Rend le volume, le repère de la tête et les lignes des lèvres ; le repère porte ce que les autres
    demandent (œil, naseaux, bride)."""
    v, s, o = visage(p['visage']), q.head * p.get('head', 1.0), b.neck
    f = At.vol((-.30 * q.X, .30 * q.X), (o[1] - .46 * q.Y, q.poll[1] + .30), (q.poll[2] - .62 * s, o[2] + .42 * q.Z), .0052)
    hd = At.Tete(f, q.poll + np.array([0, -.010, .015]), drop + p.get('pitch', 0.0), s)
    P, *R = neck
    f.loft(L.spline(P, 48)[18:], *(L.spread(k, 48)[18:] for k in R), .04, 30, up=up)
    hd.v, hd.oeil, hd.oeil_r, hd.regard, hd.mors = v, v['oeil'], v['oeil_r'], v['regard'], v['mors']
    lips = sculpter(f, hd, v, p)
    return f, hd, lips


# --- Oreilles, sens du poil, couleurs ----------------------------------------------------------------

CORNET = dict(  # le long de l'oreille : demi-largeur, demi-profondeur (part de la largeur), ouverture (degrés)
    t=(0, .18, .30, .42, .56, .72, .86, .95, 1), large=(.44, .54, .74, .95, 1.0, .82, .50, .24, .02), creux=(.46, .56, .66, .70, .64, .48, .28, .13, .02), ouvert=(180, 178, 158, 126, 108, 97, 90, 86, 80))


def oreille(side, v, p):
    """Cornet : pied, deux points du dos, pointe ; et le sens de l'ouverture."""
    e, back, open_ = v['oreille'], p.get('ear_back', 0.0), p.get('ear_open', 0.0)
    flip = np.array([side, 1, 1.0])
    foot = np.array(e['pied']) * flip
    n = e['long'] * p.get('ear', 1.0)
    ax = L.unit((np.array(e['axe']) + [.25 * open_, -.30 * back, -.45 * back]) * flip)
    out = L.unit((np.array(e['ouvre']) - [0, 0, 1.2 * back]) * flip)
    out = L.unit(out - ax * (out @ ax))
    side_ = np.array([side * e['lyre'], 0, 0])
    return foot, [foot - ax * .034, foot + ax * n * .33 + side_, foot + ax * n * .68 + side_ * 1.15, foot + ax * n - side_ * .35], out


def poil(g, hd, r):
    """Lignes du sens du poil sur la tête (repères de pelage) ; r : longueur du poil."""
    at, k = lignes(hd.v), np.array([.010, .014, .018, .022, .028]) * r
    f = np.array([.560, .420, .260, .120, -.020])
    top, low, wide = (at(np.minimum(f, .52))[:, i] for i in (0, 1, 4))
    g.ligne(hd.pts([(0, y - .010, z) for y, z in zip(top, f)]), k, .06)
    for share in (.30, .72):
        g.ligne(hd.pts([(x * .92, a + (c - a) * share, z) for x, a, c, z in zip(wide, top, low, f)]), k * 1.1, .06)
    g.ligne(hd.pts([(0, y + .012, z) for y, z in zip(low, f)]), k * 1.3, .05)
    foot, P, _ = oreille(1, hd.v, {})
    g.ligne(hd.pts(P), np.array([.015, .015, .013, .012]) * r, .035)


def masque(H, room=0.0):
    """1 sur la tête, 0 sur l'encolure : la limite suit l'arrière de la joue, reculée de room (m)."""
    edge = np.interp(H[:, 1], [-.22, -.145, -.08, -.02, .04, .10], [.17, .105, .065, .030, -.015, -.040]) - room
    return (L.step(-.018 - room * .5, .020 + room * .5, H[:, 2] - edge) * L.step(-.28 - room, -.22 - room, H[:, 1])).astype(F)


def bout_du_nez(H):
    """Part de la peau sombre du bout du nez : plus haute sur les lèvres que sur le chanfrein."""
    y = H[:, 1]
    return L.step(.465, .560, H[:, 2] - .35 * np.maximum(y, 0) + .10 * L.step(-.02, -.08, y)) * L.step(-.17, -.13, y)   # pas plus bas : le poitrail


def naseaux(hd, A):
    """1 au fond des naseaux, 0 dehors ; A : points de la tête, côté droit."""
    d, along = L.seg_dist(A, (L.spline(hd.trou, 16) + [-.006, -.002, -.003]).astype(F))
    t = along / float(np.linalg.norm(np.diff(hd.trou, axis=0), axis=1).sum())
    r = np.interp(t, [0, .25, .5, .75, 1], [.0020, .0062, .0110, .0150, .0146]).astype(F) * F(hd.v['naseau'])
    return L.step(1.06, .74, d / r)


def levres(hd, lips, P):
    """La fente de la bouche, qui s'amincit vers la commissure ; lips : ses deux lignes, du nez vers la joue."""
    out = np.zeros(len(P), F)
    for line in lips:
        d, along = L.seg_dist(P, np.asarray(line, F))
        t = along / float(np.linalg.norm(np.diff(line, axis=0), axis=1).sum())
        w = np.interp(t, [0, .5, .85, 1], [.0034, .0034, .0022, .0006]).astype(F) * F(hd.s)
        out = np.maximum(out, L.step(w * 1.25, w * .55, d) * L.step(1.0, .90, t))
    return out


def dedans_oreille(t, coat, dark, hair):
    """Couleur du cornet : la robe dehors, une peau sombre au fond, des poils clairs qui partent des bords."""
    streak = L.gnoise(np.stack([t.V * 90, t.S * 6, t.P[:, 0] * 9], 1).astype(F), 3)
    v = (t.V - .5) * 2
    inside = (t.V > .505) & (t.V < .995)
    edge = np.abs(v * 2 - 1)                                                     # 0 au fond, 1 au bord
    skin = L.mix(dark * .42, dark, L.step(.10, .80, t.S + .35 * edge))
    fur = L.step(.42, .92, edge + .45 * streak) * L.step(1.0, .45, t.S) * L.step(.05, .25, t.S)
    c = np.where(inside[:, None], L.mix(skin, hair, np.clip(fur * .80, 0, 1)), coat * (1 + .18 * streak)[:, None])
    rim = L.step(.040, .012, np.minimum(np.abs(t.V - .5), np.minimum(t.V, 1 - t.V)))
    return L.mix(c, coat * .42, np.clip(rim * .85 + L.step(.80, 1.0, t.S) * .5, 0, 1)), .0003 * streak


def modele(t):
    """Lumière des os et des muscles de la tête, que le jeu n'éclaire pas : creux sombres, arêtes claires."""
    k = np.clip(t.C2 / 26.0, -1, 1)
    return 1 + np.where(k < 0, .27, .20) * k


# --- Bride et toupet : où ils passent sur cette tête ---------------------------------------------------

def bride(v):
    """Lignes de la bride, repère de la tête : montant et sous-gorge (côté droit), frontal, muserolle
    (centre, demi-largeur, demi-hauteur), chanfrein, anneau du mors."""
    at, n = lignes(v), .385
    top, low, *w = at(n)
    mx, my, mf = v['mors']
    wide = lambda f, k: float(at(f)[2 + k])
    side = [(.028, .066, -.040), (.066, .036, -.020), (wide(.05, 3) + .004, -.020, .052), (wide(.16, 3) + .004, -.050, .160), (wide(.28, 3) + .003, -.056, .290), (wide(.38, 3) + .002, my + .010, .385), (mx, my + .004, mf - .010)]
    start = [a * .40 + b * .60 for a, b in zip(side[1], side[2])]                                 # le frontal part du montant, sous l'oreille
    brow = [start, (wide(.055, 2) + .003, .016, .062), (.064, .064, .086)]
    return dict(
        montant=side,
        gorge=[(.066, .030, -.024), (.080, -.045, .022), (.082, -.115, .066), (.056, float(at(.12)[1]) - .006, .112), (0, float(at(.13)[1]) + .004, .124)],
        frontal=[*brow, (0, float(at(.095)[0]) + .004, .096), *((-x, y, z) for x, y, z in brow[::-1])],
        muserolle=((0, (top + low) / 2, n), max(w) + .004, (top - low) / 2 + .003),
        chanfrein=[(0, float(at(f)[0]) + .004, f) for f in (.100, .200, .300, .380)],
        mors=v['mors'])
