"""Les têtes du joueur proposées (74) : par famille, un homme et une femme, cinq coiffures et le crâne rasé, quatre barbes. Mêmes clés que
cosmetics.gd (HAIRSTYLES, BEARDS). Cheveux et barbes sont peints gris : le jeu les teint."""
import contextlib
import types

from scipy.spatial import cKDTree

from voyageur import *  # noqa: F401,F403

# --- Visages ---------------------------------------------------------------------------

VISAGES = {
    (1, 'h'): ({'age': 0.44, 'fat': -0.12, 'jaw': 3.0, 'chin': 1.5, 'chin_wide': 15, 'cleft': 0.35, 'nose': 1.06, 'hump': 1.5, 'crooked': 2.4, 'brow': 1.32, 'frown': 0.30, 'cheekbone': 1.18, 'smile': -0.04, 'squint': 0.34, 'mouth': 25, 'neck': 1.08, 'fold': 0.42, 'bag': 0.30},
               dict(red=0.7, tired=0.25, dirt=0.10, beard=0.55, beard_color=(74, 58, 48), brows=(58, 44, 34), brow_size=1.45, scars=[([(46, 34, 78), (43, 20, 86), (38, 6, 90)], 1.6), ([(41, -16, 84), (38, -30, 88), (33, -42, 88)], 1.4)],
                    eyes=dict(iris=((104, 122, 130), (54, 68, 78), (128, 126, 104)), red=0.15))),
    (1, 'f'): ({**V.FEMME, 'age': 0.28, 'jaw': -2.5, 'cheekbone': 1.18, 'nose': 0.90, 'hump': 0.5, 'brow': 0.45, 'brow_tail': 4.0, 'mouth': 23.5, 'smile': 0.02, 'chin_wide': 12, 'squint': 0.10, 'eye': 1.10, 'soft': 0.72, 'fold': 0.18, 'bag': 0.14},
               dict(red=0.6, tired=0.12, freckles=0.30, brows=(74, 56, 42), brow_size=1.05, makeup=0.18, lips=(158, 86, 74), scars=[([(-46, -20, 80), (-40, -34, 84), (-36, -46, 82)], 1.2)], eyes=dict(iris=((108, 128, 128), (56, 74, 78), (138, 134, 104)), red=0.08))),
    (2, 'h'): ({'age': 0.24, 'fat': 0.02, 'soft': 0.25, 'jaw': 1.0, 'chin': 1.2, 'chin_wide': 13, 'nose': 1.0, 'nose_wide': 0.94, 'brow': 0.95, 'brow_tail': 1.5, 'smile': 0.14, 'squint': 0.20, 'mouth': 25, 'neck': 1.0, 'cheekbone': 1.08, 'fold': 0.24, 'bag': 0.12, 'eye': 1.04},
               dict(red=0.55, tired=0.05, beard=0.18, beard_color=(92, 72, 58), brows=(62, 44, 32), brow_size=1.15, eyes=dict(iris=((112, 92, 58), (66, 48, 30), (150, 122, 74)), red=0.05))),
    (2, 'f'): ({**V.JEUNE_FEMME, 'age': 0.16, 'jaw': -5, 'nose': 0.82, 'mouth': 22.5, 'smile': 0.14, 'cheekbone': 1.06, 'full': 0.9},
               dict(red=0.6, tired=0.02, brows=(66, 46, 34), brow_size=0.92, makeup=0.42, lips=(170, 72, 66), eyes=dict(iris=((98, 116, 84), (54, 68, 50), (140, 136, 84)), red=0.04))),
    (3, 'h'): ({'age': 0.40, 'fat': 0.10, 'jaw': 3.0, 'nose': 1.12, 'nose_wide': 1.10, 'tip_up': 1.0, 'brow': 1.10, 'squint': 0.30, 'smile': 0.22, 'cheekbone': 1.12, 'mouth': 26, 'neck': 1.08, 'fold': 0.46, 'bag': 0.26, 'ear': 1.04},
               dict(red=1.15, tired=0.10, freckles=0.35, beard=0.45, beard_color=(96, 74, 58), brows=(92, 72, 52), brow_size=1.35, eyes=dict(iris=((92, 124, 140), (46, 72, 88), (126, 136, 120)), red=0.18))),
    (3, 'f'): ({**V.FEMME, 'age': 0.24, 'nose': 0.88, 'tip_up': 1.6, 'smile': 0.30, 'mouth': 24, 'cheekbone': 1.14, 'eye': 1.12, 'soft': 0.78, 'fold': 0.18, 'bag': 0.10, 'jaw': -3.5},
               dict(red=1.0, tired=0.05, freckles=1.0, brows=(98, 72, 48), brow_size=1.0, makeup=0.10, lips=(172, 92, 78), eyes=dict(iris=((96, 134, 130), (48, 82, 82), (140, 142, 104)), red=0.10))),
}
TEINT = {1: 'halé', 2: 'halé', 3: 'halé'}


def ras(recette, hd, ligne, force=0.62, teinte=(52, 42, 36), limite=None):
    """Cheveux ras peints sur la peau, au-dessus de ligne [(avant, hauteur)…] en mm."""
    fs, ys = [p[0] for p in ligne], [p[1] for p in ligne]

    def peint(t):
        c, h = recette(t)
        x, y, z = hd.local(t.P)
        n = L.pmap(lambda p: L.gnoise(p, 41), np.stack([t.P[:, 0] * 1500, t.P[:, 1] * 420, t.P[:, 2] * 420], 1).astype(F))
        w = L.step(-5, 9, y - np.interp(z, fs, ys).astype(F) + 4 * L.gnoise(t.P * 60, 7)) * L.step(24, 34, np.hypot(y + 6, z + 14) + 40 * (np.abs(x) < 50))
        if limite is not None:
            w = w * limite(x, y, z)
        return L.mix(c, teinte, w * (force + 0.30 * n).clip(0, 1)), h + F(0.00018) * n * w
    return peint


# --- Outils --------------------------------------------------------------------------

@contextlib.contextmanager
def naissance(hd, milieu=3.0, coins=9.0):
    """Pendant ce temps, la ligne des cheveux tirés est arrondie, comme une vraie : une petite pointe au milieu du front, un peu plus
    haute à côté (milieu, mm), plus basse vers la tempe (coins, mm), et jamais tout à fait droite."""
    lire = hd.local

    def local(v):
        x, y, z = lire(v)
        a = np.abs(x)
        w = L.step(24, 50, z)
        d = -milieu * np.exp(-((a - 19) / 12) ** 2) + 2.0 * np.exp(-((a / 6) ** 2)) + coins * np.exp(-((a - 51) / 11) ** 2)
        d = d + 2.2 * np.sin(x * 0.33 + 1.1) * np.sin(x * 0.121 + 0.4)
        return x, y + (d * w).astype(y.dtype), z
    hd.local = local
    try:
        yield
    finally:
        hd.local = lire


def nuque(h, vol, nom, haut=-14.0, line=None, length=0.030, gap=0.0098, size=0.0084, seed=31, curl=0.0):
    """Des mèches sous l'occiput, où Q.hair n'en plante pas (il y regarde trop vers le bas)."""
    hd = h.head

    def ou(v):
        x, y, z = hd.local(v)
        bas = np.interp(z, [p[0] for p in line or FRONT], [p[1] for p in line or FRONT]) + 5
        return (y < haut) & (y > bas) & (z < -34) & (hd.field.normal(v, 0.012)[:, 2] > 0.05)
    lk = H.cover(vol, ou, lambda p, n: np.array([0.22 * p[0] / 0.06, -1.0, -0.25]), length, gap, size, seed=seed, lift=(-0.0015, 0.0030, 0.0008), gravity=0.30, free=0.10, steps=6, curl=curl, sway=0.35, profile=(0.45, 0.95, 1.0, 0.82, 0.18), under=-2.0)
    lk.near([vol, hd.field], 0.010)
    h.hair(nom, None, lk, POIL, 0, rows=4)


def range_(h, piece, faire):
    """Ce que faire() ajoute à la tête va dans une pièce à part."""
    avant = list(h.pieces['tete'])
    out = faire()
    h.pieces.setdefault(piece, []).extend(ob for ob in h.pieces['tete'] if ob not in avant)
    h.pieces['tete'] = avant
    return out


def sans_miettes(h, piece, front=(20, 66), large=46):
    """Retire d'une coiffure les mèches dont seul le bout ressort, au milieu du front nu. front : hauteurs du front nu (mm)."""
    hd = h.head
    for ob in h.pieces.get(piece, []):
        me = ob.data
        co = np.empty(len(me.vertices) * 3, F)
        me.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3)
        co = np.stack([co[:, 0], co[:, 2], -co[:, 1]], 1)
        ed = np.empty(len(me.edges) * 2, np.int32)
        me.edges.foreach_get('vertices', ed)
        ed = ed.reshape(-1, 2)
        n, part = connected_components(coo_matrix((np.ones(len(ed)), (ed[:, 0], ed[:, 1])), (len(co), len(co))), directed=False)
        dehors = hd.field.value(co) > 0.0004
        x, y, z = hd.local(co)
        nu = (np.abs(x) < large) & (z > 40) & (y > front[0]) & (y < front[1])
        bad = np.array([dehors[part == k].any() and nu[(part == k) & dehors].all() for k in range(n)])
        if bad.any() and n > 1:
            bm = bmesh.new()
            bm.from_mesh(me)
            bm.verts.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.flatnonzero(bad[part])], context='VERTS')
            bm.to_mesh(me)
            bm.free()
            print('miettes : %s, %d mèches retirées du front' % (ob.name, bad.sum()), flush=True)


def posee(hd, vol, pts, n=26, off=0.0, enfoui=0.0075, bouts=(3, 0)):
    """Une ligne (mm) couchée sur un volume ; ses bouts (nombre de points) y rentrent."""
    out = []
    line = L.spline(np.array(pts, float), n)
    for i, p in enumerate(line):
        q = hd.at(*p)
        o = L.unit(q - hd.at(0, 8, -14))
        e = vol.cast(q + o * 0.10, -o)
        w = max(1 - i / bouts[0] if bouts[0] else 0, 1 - (n - 1 - i) / bouts[1] if bouts[1] else 0, 0)
        out.append((e if e is not None else q) + o * (off - enfoui * w))
    return np.array(out)


def anneau(bag, mat, at, way, r=0.0085, haut=0.012, fil=0.0016):
    """Une bague autour d'une natte."""
    O.lathe(bag, mat, np.asarray(at, float) - L.unit(way) * haut / 2, L.unit(way), [(r, 0), (r + fil, 0.0012), (r + fil * 0.6, haut * 0.5), (r + fil, haut - 0.0012), (r, haut)], 10)


def natte(h, nom, pts, r=0.0100, tours=9, taper=0.8, up=(0, 0, -1.0), tris=520):
    return Q.braid(h, 'tete', nom, np.asarray(pts, float), r, tours, POIL, taper=taper, up=up, tris=tris)


def touffe(h, nom, at, way, size=1.0, lien='cuir_lien'):
    """Le bout d'une natte, lié."""
    Q.braid_end(h, 'tete', at, way, tie=lien, mat='poil_bout', size=size, name=nom, colors=POIL)


def queue(h, nom, pts, radii, n=12, seed=3, tris=700):
    """Une queue de cheveux libre : une masse effilée et ses mèches."""
    k = h.head.scale / 1000
    line = L.spline(np.asarray(pts, float), 16)
    f = L.Field(*[L.ticks(a - 0.045, b + 0.045, 0.0022 * h.step) for a, b in zip(line.min(0), line.max(0))])
    f.path(line, np.asarray(radii, float) * k, 0.010, 26)
    w = lambda p, nn: L.unit(np.gradient(line, axis=0)[int(np.argmin(np.linalg.norm(line - p, axis=1)))])
    lk = H.cover(f, lambda v: np.ones(len(v), bool), w, 0.060, 0.0125, 0.0085, seed=seed, lift=(-0.0010, 0.0030, 0.0010), gravity=0.25, free=0.7, steps=8, sway=0.20, profile=(0.45, 0.95, 1.0, 0.82, 0.18), under=-2.0)
    base, meche = 'poil_' + nom, 'meche_' + nom
    h.pieces['tete'].append(f.object('masse_' + nom, base, tris))
    h.recipes[base] = lambda t: lk.paint(t, *POIL, seed=seed)
    h.dense[base] = 1.0
    h.pieces['tete'].append(lk.ribbons('meches_' + nom, meche, 5, 1.15, seed=seed))
    h.swatches[meche] = H.lock_swatch(*POIL, seed)
    return line


def devant_buste(h, x, ys, ecart=0.030):
    """Des points posés devant la poitrine, pour ce qui pend des cheveux."""
    if not hasattr(h, 'nu'):
        h.nu = h.envelope()
    out = []
    for y in ys:
        p = h.nu.front(x, y)
        out.append(np.array([x, y, -0.13]) if p is None else np.asarray(p, float) + [0, 0, -ecart])
    return out


FRONT = [(-120, -96), (-72, -84), (-46, -58), (-26, -14), (4, 8), (18, 12), (48, 52), (72, 72), (100, 78)]      # nuque, oreille dégagée, tempe, front
LISSE = [(-120, -86), (-64, -78), (-47, -62), (-40, -14), (-32, 20), (-15, 31), (1, 26), (10, 6), (18, -2), (32, 18), (48, 42), (70, 61), (100, 68)]      # cheveux tirés, au ras de l'oreille (ears=False)
HAUT = [(-120, 30), (-60, 40), (-10, 46), (20, 50), (48, 58), (72, 72), (100, 80)]                              # le dessus seul, tempes rases
SOYEUX = ((74,) * 3, (112,) * 3, (150,) * 3)                                                                    # cheveux tirés : moins de contraste


def masse_dos(hd, bas=-150, large=1.0, cotes=True):
    """Le volume de cheveux longs derrière la nuque et de chaque côté du cou."""
    k = hd.scale / 1000
    w = large

    def faire(g):
        g.path(hd.pts([(0, 0, -78), (0, -62, -80), (0, (bas - 62) / 2, -76), (0, bas, -70)]), np.array([34, 42 * w, 40 * w, 20 * w]) * k, 0.030, 20, flat=((0, 0, 1), 0.70))
        if cotes:
            for s in (-1, 1):
                g.path(hd.pts([(s * 62, 12, -18), (s * 74, -44, -18), (s * 72, -96, -22), (s * 58, bas + 6, -40)]), np.array([20, 24 * w, 24 * w, 13 * w]) * k, 0.018, 18)
                g.path(hd.pts([(s * 50, -20, -58), (s * 52, -96, -54), (s * 40, bas, -58)]), np.array([26, 28 * w, 14 * w]) * k, 0.020, 14)
    return faire


# --- Coiffures -----------------------------------------------------------------------

def courts(h, k):
    hd = h.head
    y0 = hd.at(0, 0, 0)[1]
    if k == 1:                                                              # en bataille sur le dessus, tempes rases
        Q.hair(h, 'courts', POIL, line=HAUT, thick=11, soft=20, length=lambda p: 0.060 if p[1] > hd.at(0, 60, 0)[1] else 0.034, gap=0.0118, size=0.0098, sway=0.50, curl=0.004, gravity=0.30, free=0.6, tris=900, part=-22, style='raie', ears=False, far=0.0100, seed=9)
        h.recipes['derme_visage'] = ras(h.recipes['derme_visage'], hd, [(-120, -80), (-60, -70), (-10, -30), (16, 16), (46, 50), (74, 80), (100, 90)])
    elif k == 2:                                                            # à l'écuelle, frange droite
        masse = lambda g: [g.path(hd.pts([(s * 64, 30, 6), (s * 73, 0, -8), (s * 70, -26, -20)]), np.array([15, 17, 9]) * hd.scale / 1000, 0.016, 14) for s in (-1, 1)]
        Q.hair(h, 'courts', POIL, line=[(-120, -74), (-60, -52), (-10, -30), (16, -14), (40, 26), (64, 52), (100, 50)], thick=9.5, length=0.072, gap=0.0124, size=0.0092, sway=0.05, gravity=0.55, free=0.35, tris=1100, style='frange', ears=False, extra=masse, far=0.006)
    else:                                                                   # boucles au vent
        vol = Q.hair(h, 'courts', POIL, line=FRONT, thick=12, length=lambda p: 0.052 if p[1] > y0 else 0.036, gap=0.0104, size=0.0090, curl=0.0046, sway=0.55, gravity=0.26, free=0.6, tris=1000, far=0.0125, seed=12,
                     way=lambda p, n: np.array([0.55, 0.05 - 0.55 * float(hd.local(p[None])[1][0] < 10), 0.55]))
        nuque(h, vol, 'courts_nuque', haut=2.0, length=0.034, curl=0.0040)


def longs(h, k):
    hd = h.head
    if k == 1:                                                              # rejetés en arrière, deux petites nattes baguées aux tempes
        vol = Q.hair(h, 'longs', POIL, line=FRONT, thick=9, length=0.120, gap=0.0130, size=0.0105, sway=0.25, curl=0.004, gravity=0.42, free=0.5, tris=1500, extra=masse_dos(hd, -150), far=0.010, style='arriere')
        bag = L.Kitbag()
        for s in (-1, 1):
            haut = posee(hd, vol, [(s * 54, 52, 44), (s * 70, 26, 26), (s * 78, -10, 16)], 12, 0.002)
            bas = [hd.at(s * 80, -50, 22), hd.at(s * 74, -92, 34), hd.at(s * 66, -128, 46)]
            pts = np.vstack([haut, bas])
            natte(h, 'natte_%s' % 'gd'[s > 0], pts, 0.0066, 12, 0.85, (s, 0, -0.3), 360)
            touffe(h, 'bout_%s' % 'gd'[s > 0], pts[-1], (0, -1.0, -0.10), 0.62, 'metal_bague')
            anneau(bag, 'metal_bague', (pts[-3] + pts[-2]) / 2, pts[-2] - pts[-3], 0.0066)
        h.add('tete', bag, 'bagues', 60)
    elif k == 2:                                                            # lisses, partagés, retenus par un galon
        vol = Q.hair(h, 'longs', SOYEUX, line=LISSE, thick=8.5, soft=30, length=0.150, gap=0.0110, size=0.0085, sway=0.05, gravity=0.55, smooth=True, tris=2100, extra=masse_dos(hd, -152, 0.96), style='raie', ears=False)
        Q.headband(h, vol, 'laine_ruban', [(0, 66, 94), (80, 26, -10), (0, -18, -112)], width=0.012, thick=0.0026, lift=0.0014, n=52, name='bandeau')
    else:                                                                   # salés, ondulés, perles d'os et coquillage
        vol = Q.hair(h, 'longs', POIL, line=FRONT, thick=11, length=0.120, gap=0.0130, size=0.0108, sway=0.30, curl=0.0052, gravity=0.50, free=0.55, tris=1500, extra=masse_dos(hd, -158, 1.06), far=0.011, style='raie', part=14, seed=8 if h.b['sex'] == 'h' else 19)
        bag = L.Kitbag()
        for j, (s, x, y, z) in enumerate(((1, 60, 46, 50), (-1, 66, 34, 34), (1, 74, 14, 6))):
            haut = posee(hd, vol, [(s * x, y, z), (s * (x + 12), y - 34, z - 8), (s * (x + 12), y - 62, z - 6)], 10, 0.003)
            pts = np.vstack([haut, [hd.at(s * 80, -72, z - 2), hd.at(s * 74, -112, z + 8), hd.at(s * 68, -140, z + 16)]])
            H_ = L.spline(pts, 20)
            L.tube(bag, 'poil_corde', H_, np.interp(np.linspace(0, 1, 20), [0, 0.15, 1], [0.004, 0.0062, 0.0046]), 7)
            for m, q in ((13, 'os_perle'), (16, 'verre_perle' if j == 0 else 'os_perle')):
                K.ball(bag, q, H_[m], 0.0084, L.unit(H_[m + 1] - H_[m - 1]), 6, 9, 0.9)
        h.add('tete', bag, 'cordelettes', 60)
        h.recipes['poil_corde'] = corde_de_cheveux


def corde_de_cheveux(t):
    """Une mèche roulée : des torons serrés, en gris."""
    n = L.pmap(lambda p: L.gnoise(p, 5), np.stack([(t.S + 0.35 * t.V) * 900, t.V * 60, 0 * t.S], 1).astype(F))
    d = np.sin(math.tau * (t.S / 0.0085 + t.V / 0.028))
    v = 104 + 34 * d + 30 * n
    return np.repeat(v[:, None], 3, 1).astype(F), F(0.0006) * d


def queue_(h, k):
    hd = h.head
    if k == 1:                                                              # haute, tempes nattées serré
        masse = lambda g: g.ell(hd.at(0, 60, -92), np.array([24, 22, 20]) * hd.scale / 1000, 0.012)
        vol = Q.hair(h, 'queue', SOYEUX, line=LISSE, ears=False, thick=7.0, soft=26, length=0.110, gap=0.0108, size=0.0078, gravity=0.0, sway=0.05, smooth=True, tris=1700, extra=masse, style='arriere', way=lambda p, n: L.unit(hd.at(0, 62, -96) - p))
        for s in (-1, 1):
            for j, (a, b) in enumerate(((58, 50), (40, 72))):
                pts = posee(hd, vol, [(s * a, b, 52 - 16 * j), (s * (a + 13), b + 2, 8), (s * (a + 4), b + 2, -46), (s * 20, 58, -92)], 24)
                natte(h, 'tempe_%s%d' % ('gd'[s > 0], j), pts, 0.0072, 11, 0.95, (0, 1, 0), 380)
        at = hd.at(0, 62, -108)
        line = queue(h, 'tail', [hd.at(0, 60, -98), hd.at(0, 70, -122), hd.at(0, 44, -146), hd.at(0, -20, -150), hd.at(0, -92, -138), hd.at(0, -140, -128)], [13, 17, 21, 22, 17, 5], seed=5)
        bag = L.Kitbag()
        for j in range(4):
            q = line[2] * (1 - j * 0.22) + line[4] * j * 0.22
            K.closed_tube(bag, 'cuir_lien', cercle(q, line[4] - line[2], 0.0195), 0.0030, 5, None)
        h.add('tete', bag, 'lien_queue', 60)
    elif k == 2:                                                            # basse, nouée d'un ruban
        masse = lambda g: g.ell(hd.at(0, -30, -88), np.array([30, 26, 22]) * hd.scale / 1000, 0.014)
        vol = Q.hair(h, 'queue', SOYEUX, line=LISSE, ears=False, thick=7.5, soft=28, length=0.120, gap=0.0110, size=0.0080, gravity=0.10, sway=0.05, smooth=True, tris=1700, extra=masse, style='raie', part=10)
        line = queue(h, 'tail', [hd.at(0, -34, -98), hd.at(0, -52, -114), hd.at(0, -90, -112), hd.at(0, -140, -104), hd.at(0, -176, -104)], [14, 19, 21, 16, 5], seed=6)
        p, w = line[3], L.unit(line[5] - line[2])
        bag = L.Kitbag()
        for j in range(3):
            K.closed_tube(bag, 'laine_ruban', cercle(p + w * 0.0045 * (j - 1), w, 0.0215), 0.0034, 5, None)
        n = np.array([0, 0.15, 1.0])
        Q.bow(bag, 'laine_ruban', p + n * 0.024, L.unit(n), (1.0, 0, 0), 0.62, 1.0, tails=(((0.30, -1.0, 0.20), 0.105, 0.011), ((-0.34, -1.0, 0.20), 0.092, 0.011)), knot=0.013)
        h.add('tete', bag, 'ruban', 60)
    else:                                                                   # chignon à l'épingle d'os, mèches folles
        c = hd.at(0, 112, -66)
        q = hd.scale / 1000

        def masse(g):
            g.ell(c, np.array([36, 30, 36]) * q, 0.008)
            for j in range(4):
                a = j / 4 * math.tau
                g.path([c + np.array([math.cos(a + b) * 29, 10 * math.sin(b * 1.5 + j) + 5, math.sin(a + b) * 29]) * q for b in np.linspace(0, 1.9, 6)], 12.5 * q, 0.003, 12)

        def peigne(p, n):
            d = c - p
            return np.cross([0.05, 1.0, 0.1], -d) / q * 0.02 if np.linalg.norm(d) < 40 * q else L.unit(d)
        Q.hair(h, 'queue', SOYEUX, line=LISSE, ears=False, thick=7.5, soft=26, length=0.090, gap=0.0118, size=0.0088, way=peigne, gravity=0.0, sway=0.10, smooth=True, tris=1900, extra=masse, room=0.045,
               loose=[([(62, 44, 44), (72, 20, 46), (74, -14, 44), (66, -46, 52), (70, -66, 50)], 4.0), ([(-62, 42, 42), (-74, 14, 42), (-72, -20, 46), (-67, -44, 50)], 3.8), ([(24, -72, -72), (30, -96, -66), (24, -118, -58)], 3.6), ([(-18, -74, -74), (-24, -100, -68), (-16, -122, -60)], 3.4), ([(20, 74, 78), (32, 52, 92), (30, 34, 96)], 3.0)])
        bag = L.Kitbag()
        a, b = c + np.array([-72, 16, 20]) * q, c + np.array([72, -8, -16]) * q
        L.tube(bag, 'os_epingle', [a, a * 0.7 + b * 0.3, b], [0.0052, 0.0040, 0.0012], 7)
        K.ball(bag, 'os_epingle', a, 0.0085, L.unit(b - a), 6, 9, 1.0)
        h.add('tete', bag, 'epingle', 60)


def cercle(c, axe, r, n=16):
    a = L.unit(np.asarray(axe, float))
    u = L.unit(np.cross(a, (0.31, 0.2, 0.93)))
    v = np.cross(a, u)
    return np.array([np.asarray(c, float) + (u * math.cos(q) + v * math.sin(q)) * r for q in np.arange(n) / n * math.tau])


def tresses(h, k):
    hd = h.head
    if k == 2:                                                              # en couronne, un ruban pris dedans
        masse = lambda g: g.ell(hd.at(0, -6, -72), np.array([56, 52, 40]) * hd.scale / 1000, 0.02)
        vol = Q.hair(h, 'tresses', SOYEUX, line=LISSE, ears=False, thick=7.5, soft=28, length=0.075, gap=0.012, size=0.0085, style='raie', smooth=True, tris=1500, extra=masse)
        ring = []
        for q in np.linspace(0, math.tau, 40, endpoint=False):
            d = np.array([math.sin(q), 0, -math.cos(q)])
            c = hd.at(0, 62 + 23 * math.cos(q), -8)
            p = vol.cast(c + d * 0.24, -d)
            ring.append((p if p is not None else c + d * 0.09) + d * 0.0020)
        ring = np.array(ring + ring[:1])
        b = Q.braid(h, 'tete', 'couronne', ring, 0.0172, 13, POIL, taper=1.0, up=(0, 1, 0), tris=1300)
        bag = L.Kitbag()
        t = np.linspace(0, 1, 121)
        T_, N_, B_ = L.frames(L.spline(ring, 121), np.broadcast_to([0, 1.0, 0], (121, 3)))
        c = L.spline(ring, 121)
        o = L.unit((c - hd.at(0, 60, -8)) * [1, 0.2, 1])
        ph = math.tau * t * 13
        up = np.cross(T_, o)
        L.tube(bag, 'laine_ruban', c + o * 0.0140 + up * (np.sin(ph) * 0.0110)[:, None], 0.0019, 5, flat=2.4, up=o)
        h.add('tete', bag, 'ruban_couronne', 60)
        return b
    lisse = dict(line=LISSE, ears=False, thick=7.5, soft=28, length=0.080, gap=0.012, size=0.0085, style='raie', smooth=True, tris=1500)
    cotes = lambda g: [g.path(hd.pts([(s * 24, -14, -74), (s * 54, -46, -46), (s * 67, -66, -14)]), np.array([24, 22, 16]) * hd.scale / 1000, 0.018, 16) for s in (-1, 1)]
    vol = Q.hair(h, 'tresses', SOYEUX, extra=cotes, **lisse)
    bag = L.Kitbag()
    for s in (-1, 1):                                                       # deux nattes qui passent devant les épaules
        g = 'gd'[s > 0]
        ch = devant_buste(h, s * 0.092, (1.415, 1.345, 1.270, 1.205), 0.034)
        ch[0] = ch[0] + [-s * 0.004, 0.014, 0.022]
        pts = np.vstack([[hd.at(s * 64, -50, -22), hd.at(s * 72, -78, -2), hd.at(s * 74, -110, 14)], ch])
        r = 0.0150 if k == 1 else 0.0135
        natte(h, 'natte_' + g, pts, r, 10 if k == 1 else 12, 0.72, (0, 0, -1.0), 760)
        fin = L.spline(pts, 40)
        w = L.unit(fin[-1] - fin[-3])
        touffe(h, 'bout_' + g, fin[-1], w, 0.86, 'metal_bague' if k == 1 else 'corde_lien')
        if k == 1:                                                          # bagues d'argent
            for i in (15, 27):
                anneau(bag, 'metal_bague', fin[i], fin[i + 1] - fin[i - 1], np.interp(i / 39, [0, 1], [r, r * 0.72]) * 0.90, 0.013)
        else:                                                               # verre de mer et os au bout
            K.ball(bag, 'verre_perle', fin[-1] - w * 0.012 + [0, 0, -0.012], 0.0095, (0, 0, -1.0), 6, 10, 0.8)
            for i in (10, 24):
                K.ball(bag, 'os_perle', fin[i] + [0, 0, -0.0125], 0.0062, (0, 0, -1.0), 5, 8, 0.8)
    h.add('tete', bag, 'bagues', 60)
    return vol


def crete(h, k):
    hd = h.head
    TEMPES = [(-120, -80), (-60, -70), (-10, -30), (16, 16), (46, 48), (74, 74), (100, 86)]
    if k == 1:                                                              # une grosse natte du front à la nuque, tempes rases
        bande = lambda v: (lambda x, y, z: np.abs(x) < 25)(*hd.local(v))
        vol = Q.hair(h, 'crete', POIL, line=HAUT, thick=6.0, soft=16, length=0.050, gap=0.0110, size=0.0078, sway=0.05, gravity=0.0, smooth=True, tris=700, style='arriere', ears=False, want=bande, keep=lambda v: np.abs(hd.local(v)[0]) > 27)
        pts = posee(hd, vol, [(0, 82, 72), (0, 104, 30), (0, 112, -20), (0, 92, -68), (0, 48, -96), (0, 0, -98), (0, -40, -86)], 44, 0.006, bouts=(4, 0))
        pts = np.vstack([pts, [hd.at(0, -84, -92), hd.at(0, -130, -104), hd.at(0, -168, -110)]])
        natte(h, 'arete', pts, 0.0225, 17, 0.55, (0, 1, 0), 1300)
        fin = L.spline(pts, 40)
        touffe(h, 'bout_arete', fin[-1], fin[-1] - fin[-4], 0.95, 'metal_bague')
        for s in (-1, 1):
            p = posee(hd, vol, [(s * 30, 74, 70), (s * 36, 92, 24), (s * 36, 92, -34), (s * 28, 58, -82), (s * 14, 8, -98)], 26, 0.0)
            natte(h, 'bord_' + 'gd'[s > 0], p, 0.0070, 13, 0.95, (0, 1, 0), 420)
    elif k == 2:                                                            # brossés hauts, côtés courts et nets
        masse = lambda g: g.path(hd.pts([(0, 82, 66), (0, 104, 42), (0, 107, -8), (0, 90, -56)]), np.array([27, 33, 32, 27]) * hd.scale / 1000, 0.024, 20, flat=((0, 1, 0), 0.86))
        Q.hair(h, 'crete', POIL, line=HAUT, thick=8, soft=16, length=0.074, gap=0.0104, size=0.0086, sway=0.10, curl=0.002, gravity=0.14, free=0.3, tris=1100, extra=masse, way=lambda p, n: np.array([0.35 * p[0] / 0.08, 0.16, 1.0]), ears=False, far=0.0080, room=0.012)
    else:                                                                   # une crête de cordelettes, comme une nageoire
        rnd = np.random.default_rng(7)
        vol = Q.hair(h, 'crete', POIL, line=HAUT, thick=4.0, soft=16, length=0.030, gap=0.0110, size=0.0070, gravity=0.0, smooth=True, tris=500, style='arriere', ears=False, keep=lambda v: np.abs(hd.local(v)[0]) > 30)
        bag = L.Kitbag()
        ligne = posee(hd, vol, [(0, 84, 72), (0, 104, 30), (0, 110, -20), (0, 90, -66), (0, 48, -94), (0, 4, -98), (0, -38, -88)], 17)
        c = hd.at(0, 8, -14)
        for i, p in enumerate(ligne):
            for x in ((-0.013, 0.013) if i % 2 else (-0.022, 0.0, 0.022)):
                o = L.unit(p - c)
                t = L.unit(np.gradient(ligne, axis=0)[i])
                ln = float(np.interp(i, [0, 4, 9, 16], [0.040, 0.066, 0.074, 0.070])) * rnd.uniform(0.85, 1.15)
                a = p + X * x - o * 0.007
                L.tube(bag, 'poil_corde', [a, a + o * ln * 0.45 + t * ln * 0.12 + X * x * 0.35, a + o * ln * 0.72 + t * ln * 0.55 + X * x * 0.7 + X * rnd.normal(0, 0.003), a + o * ln * 0.60 + t * ln * 1.05 + X * x * 0.9 + X * rnd.normal(0, 0.005)], [0.0072, 0.0070, 0.0058, 0.0022], 7, n=8)
                if (i + (x > 0)) % 5 == 2:
                    K.ball(bag, 'os_perle', a + o * ln * 0.71 + t * ln * 0.60 + X * x * 0.72, 0.0078, t, 5, 8, 0.9)
        h.add('tete', bag, 'cordelettes', 60)
        h.recipes['poil_corde'] = corde_de_cheveux
    h.recipes['derme_visage'] = ras(h.recipes['derme_visage'], hd, TEMPES, 0.50 if k == 2 else 0.60)


def rase(h, k):
    hd = h.head
    h.recipes['derme_visage'] = ras(h.recipes['derme_visage'], hd, [(-120, -80), (-60, -70), (-10, -30), (16, 18), (46, 50), (74, 78), (100, 86)], (0.30, 0.42, 0.36)[k - 1])
    if k == 1:                                                              # un entrelacs tatoué sur la tempe
        peau = h.recipes['derme_visage']

        def tatoue(t):
            c, hh = peau(t)
            x, y, z = hd.local(t.P)
            u, v = (z + 22) / 34.0, (y - 48) / 34.0
            r = np.hypot(u, v)
            a = np.arctan2(v, u)
            d = np.minimum(np.abs(r - (0.62 + 0.20 * np.cos(3 * a))), np.abs(r - (0.62 - 0.20 * np.cos(3 * a))))
            on = L.step(0.085, 0.050, np.minimum(d, np.abs(r - 0.98) * 0.9)) * (x > 40)
            n = L.pmap(lambda p: L.fbm(p, 90, 3, 5), t.P)
            return L.mix(c, (46, 62, 78), on * (0.62 + 0.25 * n)), hh
        h.recipes['derme_visage'] = tatoue


TIRES = {('longs', 2), ('queue', 1), ('queue', 2), ('queue', 3), ('tresses', 1), ('tresses', 2), ('tresses', 3)}      # le front et les tempes s'y voient
COIFFURES = {'courts': courts, 'longs': longs, 'queue': queue_, 'tresses': tresses, 'crete': crete, 'rase': rase}


# --- Barbes --------------------------------------------------------------------------

def fine(h, r, bas=0.42):
    """Des mèches de barbe qui s'affinent vers l'oreille et le haut de la joue."""
    def rayon(p):
        x, y, z = (float(q[0]) for q in h.head.local(np.asarray(p, float)[None]))
        return r * (bas + (1 - bas) * float(L.step(-6, 34, np.array([z]))[0]))
    return rayon


def barbe(h, k, genre):
    hd = h.head
    if genre == 'courte':
        if k == 3:                                                          # un collier de marin, sans moustache
            Q.beard(h, 'barbe', POIL, thick=7, edge=[-104, -104, -92, -62, -22, 6], length=0.024, gap=0.0102, size=fine(h, 0.0080), low=-132, mustache=0.0, curl=0.003, seed=6, tris=560)
        else:
            Q.beard(h, 'barbe', POIL, thick=3.6 if k == 1 else 2.6, edge=[-74, -66, -60, -46, -28, 4] if k == 1 else [-78, -72, -72, -62, -40, 4], length=0.021 if k == 1 else 0.015, gap=0.0106 if k == 1 else 0.0102, size=fine(h, 0.0080 if k == 1 else 0.0070), low=-120, mustache=1.0 if k == 1 else 0.8,
                    droop=0.5, lips=(12.5, 16.5), seed=6, tris=520)
    elif genre == 'pleine':
        more = {1: dict(thick=9, long=34, wide=1.05, length=0.046, curl=0.003), 2: dict(thick=8, long=18, wide=1.0, length=0.034, curl=0.001, gap=0.0118, size=0.0082), 3: dict(thick=11, long=30, wide=1.12, length=0.044, curl=0.009)}[k]
        more['size'] = fine(h, more.get('size', 0.0092))
        Q.beard(h, 'barbe', POIL, top=2, mustache=1.25, seed=7, tris=900, **more)
    elif genre == 'longue':
        if k == 1:                                                          # fourchue : deux nattes baguées
            Q.beard(h, 'barbe', POIL, thick=9, long=48, wide=1.0, length=0.052, fork=15, mustache=1.35, seed=8, tris=900)
            bag = L.Kitbag()
            for s in (-1, 1):
                pts = np.array([hd.at(s * 15, -134, 84), hd.at(s * 23, -160, 84), hd.at(s * 27, -190, 86), hd.at(s * 28, -222, 90)])
                natte(h, 'barbe_natte_' + 'gd'[s > 0], pts, 0.0098, 6, 0.75, (0, 0, -1.0), 420)
                touffe(h, 'barbe_bout_' + 'gd'[s > 0], pts[-1], (0.02 * s, -1.0, -0.08), 0.70, 'metal_bague')
                anneau(bag, 'metal_bague', (pts[1] + pts[2]) / 2, pts[2] - pts[1], 0.0086, 0.012)
            h.add('tete', bag, 'bagues_barbe', 60)
        elif k == 2:                                                        # longue, peignée en pointe
            Q.beard(h, 'barbe', POIL, thick=8, long=96, wide=0.92, length=0.066, gap=0.0118, size=0.0088, mustache=1.45, droop=0.75, seed=9, tris=1100)
        else:                                                               # tressée comme un cordage
            Q.beard(h, 'barbe', POIL, thick=10, long=34, wide=1.0, length=0.044, curl=0.006, mustache=1.5, seed=10, tris=900)
            pts = np.array([hd.at(0, -124, 88), hd.at(0, -152, 92), hd.at(0, -190, 92), hd.at(0, -232, 96)])
            natte(h, 'barbe_natte', pts, 0.0175, 7, 0.62, (0, 0, -1.0), 760)
            touffe(h, 'barbe_bout', pts[-1], (0, -1.0, -0.06), 0.95, 'corde_lien')
            bag = L.Kitbag()
            K.ball(bag, 'os_perle', pts[2] + [0, 0.006, -0.0165], 0.0088, (0, 0, -1.0), 6, 9, 0.8)
            h.add('tete', bag, 'perle_barbe', 60)
    elif genre == 'moustache':
        if k == 1:                                                          # tombante, jusque sous le menton
            my = hd.mouth[1]
            lk = H.Locks()
            rnd = np.random.default_rng(5)
            for s in (-1, 1):
                for j in range(10):
                    u = j / 9 * 2 - 1                                       # du bord dehors (-1) au bord dedans (1)
                    q = [(2.5 + 2 * rnd.random(), my + 14 - 4 * u, 98), (15, my + 11 - 5 * u, 95), (27 - 3 * u, my + 4 - 5 * u, 88), (32 - 4.5 * u, my - 14, 82), (31 - 4.5 * u, my - 34, 80), (28 - 4 * u, my - 50 - 5 * rnd.random(), 80)]
                    p = hd.skin([(s * x, y, f) for x, y, f in q], 14)
                    n = hd.field.normal(p, 0.010).astype(float)
                    up = np.interp(np.linspace(0, 1, 14), [0, 0.2, 0.8, 1.0], [0.0008, 0.0046, 0.0050, 0.0060]) * (1 + 0.28 * (1 - u * u))
                    lk.add(p + n * up[:, None], np.interp(np.linspace(0, 1, 14), [0, 0.18, 0.75, 1.0], [0.5, 1.0, 0.9, 0.12]) * 0.0056 * hd.scale, n, 0.55)
            h.hair('moustache', hd.field, lk, POIL, 0)
        elif k == 2:                                                        # cirée, pointes relevées
            Q.handlebar(h, 'moustache', POIL, reach=44.0, rise=17.0, size=4.4, count=9, lift=4.2, dip=3.0, start=(1.6, 3.0))
        else:                                                               # épaisse, en morse
            Q.handlebar(h, 'moustache', POIL, reach=40.0, rise=-16.0, size=6.4, count=11, lift=6.0, dip=2.0, start=(2.0, 3.6))


# --- Matières ------------------------------------------------------------------------

def matieres(h):
    """Recettes de ce que portent les cheveux."""
    for m, r in {'metal_bague': lambda t: Mt.metal(t, (104, 104, 104), (214, 214, 210), 5, polish=0.75, amount=0.20, tarnish=(58, 58, 60)), 'cuir_lien': lambda t: Mt.leather(t, (48, 34, 26), (104, 74, 50), 0.0, seed=4),
                 'os_perle': lambda t: M.ivory(t, (150, 130, 98), (222, 210, 182), 6), 'os_epingle': lambda t: M.ivory(t, (156, 136, 104), (226, 214, 188), 7), 'corde_lien': lambda t: M.cord(t, (84, 66, 42), (170, 144, 100), K.CORD, seed=3),
                 'laine_ruban': lambda t: Mt.cloth(t, gris(146), gris(118), 'toile', 0.0016, wear=0.3, seed=9)}.items():
        h.recipes.setdefault(m, r)

    def verre(t):
        n = L.pmap(lambda p: L.fbm(p, 120, 3, 3), t.P)
        return L.mix(np.tile(np.array([54, 118, 116], F), (len(t), 1)), (152, 206, 196), np.clip(0.35 + 0.8 * n + 0.4 * t.N[:, 1], 0, 1)), np.zeros(len(t), F)
    h.recipes.setdefault('verre_perle', verre)


ZONES_TETE = {'laine_ruban': GALON}


def meches_du_front(h, longueur, nom='meches'):
    """Ce qui dépasse d'un capuchon."""
    hd = h.head
    front = lambda v: (lambda x, y, z: (z > 26) & (np.hypot(x / 55, (y + 6) / 80) < 1))(*hd.local(v))
    with naissance(hd):
        return Q.hair(h, nom, POIL, line=[(-20, 26), (30, 40), (60, 52), (100, 58)], thick=4, length=longueur, gap=0.0108, size=0.0082, curl=0.003, sway=0.35, tris=300, style='raie', part=8, want=front, keep=lambda v: ~front(v), far=0.0070)


def tete(h, k, coiffure, poil=None, meches=False, encolure=None, plein=False):
    """Le visage, la coiffure et la barbe d'un joueur. meches : aussi ce qui dépasse d'un capuchon ; encolure : le haut
    du col (points P et normales N) où le cou s'arrête ; plein : le cou entier, qu'une étoffe viendra couper (Habitant.tuck)."""
    sexe = h.b['sex']
    cou = lambda v: v[:, 1] < np.interp(v[:, 2], [-0.055, 0.045], [1.395, 1.470])
    h.visage(hide=cou if encolure is None and not plein else None, **VISAGES[(k, sexe)][1])
    if encolure is not None:
        col = types.SimpleNamespace(**encolure, tree=cKDTree(encolure['P'].reshape(-1, 3)))
        h.tuck(col)
    if coiffure:
        with naissance(h.head) if (coiffure, k) in TIRES else contextlib.nullcontext():
            range_(h, 'cheveux', lambda: COIFFURES[coiffure](h, k))
        sans_miettes(h, 'cheveux')
    if poil:
        range_(h, 'barbe', lambda: barbe(h, k, poil))
    if meches:
        range_(h, 'meches', lambda: meches_du_front(h, 0.044 if sexe == 'h' else 0.058))
    matieres(h)


def nouvelle(k, sexe, nom, draft, seed=None, build=None):
    base = {'h': {'muscle': 0.45, 'fat': 0.0, 'shoulders': 10, 'limb': 1.0}, 'f': {'sex': 'f', 'muscle': 0.40, 'fat': 0.0, 'shoulders': 4}}[sexe]
    return B.Habitant(nom, {**base, **(build or {})}, VISAGES[(k, sexe)][0], TEINT[k], seed or 700 + 10 * k + (sexe == 'f'), draft)
