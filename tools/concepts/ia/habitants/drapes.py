"""Étoffes ouvertes : écharpe en bandoulière, châle croisé, tablier, tabard, cape. Toutes tombent sur
ce qui est déjà porté (Habitant.envelope) et gardent les coordonnées de tissu pour la peinture."""
import math

import numpy as np
from scipy.spatial import cKDTree

import etoffe as E
import maille
import coiffes as Q
import coutures as Co
import matieres as Mt
import opus_atours as K
import opus_lib as L
import poils as H
from peinture import shift as shifted

F = np.float32
OVER_SHOULDER = 1.40                                                # une nappe qui monte si haut passe sur les épaules (m)
UNDER_COAT = ((1.12, 0.22), (0.96, 0.62))       # au-delà du bord d'un manteau ouvert, ce qu'on garde dessous : (hauteur (m), angle (rad)) ; aux hanches, un pan s'écarte de dix centimètres en pleine course


def rays(env, C, D, far=0.46, near=0.03, n=90):
    """Distance au volume le long de rayons venus du dehors : C + D * r. Rend r (nan : rien)."""
    rr = np.linspace(far, near, n)
    q = C[..., None, :] + D[..., None, :] * rr[:, None]
    inside = np.ones(q.shape[:-1], bool)
    for k in range(3):
        inside &= (q[..., k] > env.ax[k][0] + 1e-4) & (q[..., k] < env.ax[k][-1] - 1e-4)
    v = np.where(inside, env.value(q.reshape(-1, 3).astype(F)).reshape(q.shape[:-1]), 1.0)
    hit = (v < 0).argmax(-1)
    ok = (v < 0).any(-1)
    i = np.maximum(hit, 1)
    a, b = np.take_along_axis(v, (i - 1)[..., None], -1)[..., 0], np.take_along_axis(v, i[..., None], -1)[..., 0]
    k = np.clip(a / np.maximum(a - b, 1e-6), 0, 1)
    r = rr[i - 1] + (rr[i] - rr[i - 1]) * k
    return np.where(ok, r, np.nan)


def sling(h, env, low, top, width, rest=None, slack=1.05, rows=30, cols=150, lift=0.010, fabric='laine', frames=45, seed=1, pins=((0.0, 0.25), (math.pi, 0.20)), colliders=(), shift=0.0, soften=1, **more):
    """Écharpe large en bandoulière : anneau d'étoffe de l'épaule (top) à la hanche opposée (low).
    width : largeur au départ ; rest : vraie largeur du tissu (le surplus fait des plis).
    Rangées en travers, colonnes le long du tour (0 : sur l'épaule, puis devant, hanche, dos)."""
    low, top = np.asarray(low, float), np.asarray(top, float)
    c, u = (low + top) / 2, L.unit(top - low)
    w = np.array([0, 0, -1.0])
    n = np.cross(u, w)
    a = np.arange(cols) / cols * math.tau
    D = np.cos(a)[:, None] * u + np.sin(a)[:, None] * w
    off = np.linspace(-0.5, 0.5, rows) * width + shift
    C = c + off[:, None, None] * n + 0 * D[None]
    r = rays(env, C, np.broadcast_to(D, C.shape))
    bad = np.isnan(r)
    r = np.where(bad, np.nanmedian(r), r)
    k = np.exp(-0.5 * (np.arange(-4, 5) / 1.8) ** 2)
    k /= k.sum()
    r = np.apply_along_axis(lambda x: np.convolve(np.pad(x, 4, 'wrap'), k, 'valid'), 1, r)
    P = C + D * (r + lift)[..., None]
    ring = np.linalg.norm(np.diff(np.concatenate([P, P[:, :1]], 1), axis=1), axis=2).sum(1).mean() * slack
    rest = rest or width
    R = np.stack([np.sin(a)[None] * ring / math.tau + 0 * off[:, None], -(np.linspace(0, 1, rows) * rest)[:, None] + 0 * a[None], -np.cos(a)[None] * ring / math.tau + 0 * off[:, None]], -1)
    W = np.zeros((rows, cols))
    mid = np.abs(np.linspace(-1, 1, rows)) < 0.35
    for at, half in pins:
        near_ = np.abs((a - at + math.pi) % math.tau - math.pi) < half * 0.35
        W[np.ix_(mid, near_)] = 1.0
    Q = E.simulate(P, R, W, None, [*colliders], True, frames, fabric, seed=seed, **more)
    S, V, wide = E.lengths(R)
    cloth = E.Etoffe(E.relax(Q, soften), S, V, wide, True, False)
    # l'endroit est dehors
    out = (cloth.N * (cloth.P - c)).sum(2).mean()
    if out < 0:
        cloth = E.Etoffe(cloth.P, S, V, wide, True, True)
    cloth.angles = a
    return cloth


def trimmed(cloth, keep):
    """La même étoffe raccourcie : keep (m,) part gardée de chaque colonne, depuis le haut."""
    n, m = cloth.P.shape[:2]
    out = E.Etoffe.__new__(E.Etoffe)
    P, S = cloth.P.copy(), cloth.S.copy()
    t = np.linspace(0, 1, n)
    for k in range(m):
        q = t * float(keep[k])
        for c in range(3):
            P[:, k, c] = np.interp(q, t, cloth.P[:, k, c])
        S[:, k] = np.interp(q, t, cloth.S[:, k])
    out.__init__(P, S, cloth.V, cloth.wide, cloth.closed, cloth.flip)
    for name in ('ys', 'row', 'axis', 'angles'):
        if hasattr(cloth, name):
            setattr(out, name, getattr(cloth, name))
    return out


def ends(cloth, env, y, off, reach, lift, high=False, flat=0.030):
    """Remet à sa place le bord d'une nappe qui a glissé : son bas (ou son haut, avec high) finit à la
    hauteur y + off ; l'écart se fond sur reach (m). Près du bord, sur flat (m), elle est posée à plat
    sur le volume porté, sans pli : ses colonnes se répartissent d'un côté à l'autre et chaque point
    vient du dehors jusqu'au volume. Change l'étoffe."""
    P = cloth.P
    n, m = P.shape[:2]
    edge = P[0] if high else P[-1]
    move = y + off - edge[:, 1]                                     # colonne par colonne
    S = np.abs(cloth.S - (cloth.S[:1] if high else cloth.S[-1:]))
    P[..., 1] += move * (1 - L.step(0.0, 1.0, S / np.maximum(reach + np.abs(move) * 1.6, 1e-6)))
    k = 1 - L.step(flat, flat + 0.050, np.abs(P[..., 1] - (y + off)))
    for i in np.nonzero(k.max(1) > 0.002)[0]:
        turn = np.arctan2(P[i, :, 0], -P[i, :, 2])
        even = np.linspace(turn[0], turn[-1], m)
        on = np.array([env.around(*at) for at in zip(P[i, :, 1], turn + (even - turn) * k[i])], float)
        on += env.normal(on, 0.02) * lift
        P[i] += (on - P[i]) * k[i][:, None]
    refresh(cloth)
    return cloth


def level(cloth, y=None, rounded=0.030, wave=0.0):
    """Coupe le bas d'une nappe d'équerre : le bord finit à la hauteur y (par défaut, la sienne en
    moyenne), les coins arrondis d'autant. L'écart se répartit sur toute la longueur."""
    P = cloth.P
    n, m = P.shape[:2]
    u = np.linspace(-1, 1, m)
    y = float(np.median(P[-1, m // 6:-m // 6, 1])) if y is None else y
    aim = y + rounded * np.abs(u) ** 5 + wave * np.sin(u * 7.0)
    top = P[0, :, 1]
    k = (top - aim) / np.maximum(top - P[-1, :, 1], 1e-6)
    P[..., 1] = top - (top - P[..., 1]) * k
    refresh(cloth)
    return cloth


def refresh(cloth):
    """Recalcule les normales d'une étoffe dont on a déplacé les points."""
    keep = {k: getattr(cloth, k) for k in ('ys', 'row', 'axis', 'angles') if hasattr(cloth, k)}
    cloth.__init__(cloth.P, cloth.S, cloth.V, cloth.wide, cloth.closed, cloth.flip)
    for k, v in keep.items():
        setattr(cloth, k, v)


def fringe(h, piece, mat, cloth, length=0.045, gap=2, r=0.0016, edge='low', cols=None, seed=1, name='franges', clump=1.0):
    """Franges tordues au bord d'un châle."""
    rnd = np.random.default_rng(seed)
    n, m = cloth.P.shape[:2]
    i = n - 1 if edge == 'low' else 0
    j = n - 4 if edge == 'low' else 3
    bag = L.Kitbag()
    c0, c1 = cols or (0, m - 1)
    for k in range(c0, c1 + 1, gap):
        p = cloth.P[i, k]
        way = L.unit(cloth.P[i, k] - cloth.P[j, k]) * 0.35 + np.array([0, -0.85, 0]) + cloth.N[i, k] * rnd.normal(0.10, 0.10) + cloth.Tv[i, k] / (np.linalg.norm(cloth.Tv[i, k]) + 1e-9) * rnd.normal(0, 0.12)
        way = L.unit(way)
        ln = length * rnd.uniform(0.75, 1.15)
        K.rope(bag, mat, [p - way * 0.004, p + way * ln * 0.5 + cloth.N[i, k] * 0.002, p + way * ln], [r, r * 1.05 * clump, r * 0.7], 4, 3)
    return h.add(piece, bag, name, 80)


def shawl(h, env, top=1.500, low=1.02, neck=0.40, cross=0.62, fabric='laine', m=132, step=0.0095, side=0.42, back=1.0, front=0.92, over=0.012, seed=1, frames=42, ease=0.14, pinned=1.09, **more):
    """Châle croisé sur la poitrine. neck : demi-ouverture au cou (rad) ; cross : dépassement des pans
    au bas (rad) ; side, back, front : longueur gardée sur les bras, dans le dos, devant (part)."""
    def span(y):
        k = np.clip((top - y) / (top - pinned), 0, 1.25)
        e = -neck + (neck + cross) * k
        return -e, math.tau + e
    lift = lambda u: 0.009 + over * L.step(0.70, 0.84, u)
    pins = lambda y, a: ((np.abs(y - pinned) < 0.008) & ((a < 0.35) | (a > math.tau - 0.35))).astype(float)
    cloth = h.wear(top, low, None, over=env, flare=0.02, m=m, step=step, frames=frames, lift=lift, arms=None, fabric=fabric, span=span, pins=pins, seed=seed, ease=ease, **more)
    u = np.linspace(0, 1, m)
    P = cloth.P + cloth.N * (over * L.step(0.70, 0.84, u) - 0.003 * L.step(0.28, 0.16, u))[None, :, None]     # le pan du dessus, celui du dessous
    a = E.angles(cloth.ys, m, span)[len(cloth.ys) // 2]
    out = E.Etoffe(P, cloth.S, cloth.V, cloth.wide, False, cloth.flip)
    out.ys, out.row, out.angles = cloth.ys, cloth.row, a
    c = np.cos(a)
    keep = side + (np.where(c > 0, front, back) - side) * np.abs(c) ** 1.15
    out = trimmed(out, np.clip(keep, 0.1, 1.0))
    h.worn[-1] = out
    return out


def sheet(h, cloth, mat, piece, tris, name, hem=0.010, thick=0.0035, edges='low,high,sides', hem_mat=None, inside=0.012, lining=None, halves=False, deep=None):
    """Range une nappe ouverte, vue des deux côtés, avec ses ourlets. halves : en deux moitiés
    (les pans d'un châle croisé se recouvrent). deep : l'envers s'arrête à cette hauteur au-dessus du
    bord du bas, quand la nappe est posée sur un autre vêtement."""
    if lining is None:
        h.inside(mat, 0.80, 0.35)
    if piece == 'torse' and cloth.P[..., 1].max() > OVER_SHOULDER:
        h.draped.append((cloth, list(h.clothes)))
    if halves:
        m = cloth.P.shape[1]
        obs = []
        for k, (a, b) in enumerate(((0, m // 2), (m // 2, m - 1))):
            half = cloth.part(a, b)
            two = half.object('%s_%d' % (name, k), mat, tris // 2, back=thick, lining=lining or mat + '_envers')
            hems = half.turned().hem('%s_%d_cote' % (name, k), hem_mat or mat, 'high' if k == 0 else 'low', hem, inside)
            for e in ('low', 'high'):
                hems += half.hem('%s_%d_%s' % (name, k, e), hem_mat or mat, e, hem, inside)
            obs += two + maille.hemmed(two, hems)
        h.pieces[piece] += obs
        return obs
    obs = cloth.object(name, mat, tris, back=thick, lining=lining or mat + '_envers')
    if deep:
        rim = cKDTree(cloth.P[-1])
        maille.clip(obs[1], lambda v: deep - rim.query(v.astype(float))[0])
    if hem:
        hems = []
        for e in ('low', 'high'):
            if e in edges:
                hems += cloth.hem(name + '_' + e, hem_mat or mat, e, hem, inside)
        if 'sides' in edges:
            t = cloth.turned()
            for e in ('low', 'high'):
                hems += t.hem(name + '_cote_' + e, hem_mat or mat, e, hem, inside)
        obs += maille.hemmed(obs, hems)
    h.pieces[piece] += obs
    return obs


def apron(h, env, top=0.965, low=0.42, half=0.80, fabric='lin', m=64, flare=0.075, seed=3, step=0.0095, frames=40, **more):
    """Tablier noué à la taille, posé sur la jupe."""
    return h.wear(top, low, None, **{**dict(over=env, flare=flare, m=m, step=step, frames=frames, lift=0.006, arms=None, fabric=fabric, span=(-half, half), seed=seed, ease=0.10), **more})


BELT_OVER = 0.0130                                                  # la ceinture passe par-dessus un tablier de cuir


def bib_apron(h, cloths, mat, top=1.335, low=0.400, half=(0.60, 0.84, 1.12), skirt=1.05, waist=0.985, belt=0.036, fabric='cuir', flare=0.09, seed=3, thick=0.005, strap='cuir_sangle', wide=0.022, tris=(750, 950), stiff=16, **more):
    """Tablier de métier à bavette : la bavette tient au buste, la jupe au bassin, la ceinture cache
    la coupe, une bride passe derrière le cou. cloths : ce qui est déjà porté ; half : demi-angles de
    la bavette, du haut à la taille ; belt : hauteur de la ceinture qui viendra par-dessus ; stiff :
    raideur (plis adoucis). Rend (volume porté, bavette, jupe) ; la ceinture se règle sur le volume
    d'avant le tablier (env.under), avec BELT_OVER de jeu."""
    env = under = h.envelope(cloths)
    w = lambda y: float(np.interp(y, [waist - 0.02, (waist + top) / 2, top], half[::-1]))
    bib = h.wear(top, waist - 0.030, None, over=env, lift=0.006, arms=None, fabric=fabric, span=lambda y: (-w(y), w(y)), m=44, ease=0.03, stretch=1.0, frames=26, seed=seed)
    bib.P[:] = E.relax(bib.P, stiff // 2, False, 0.5, False)
    ends(bib, env, waist, -belt * 0.30, 0.045, 0.0055, flat=belt * 0.9)              # le bas finit net, à plat sous la ceinture
    sheet(h, bib, mat, 'torse', tris[0], 'bavette', hem=0.008, thick=thick, edges='high,sides')
    bas = apron(h, env, waist + 0.016, low, skirt, fabric, m=60, flare=flare, seed=seed + 1, **{'ease': 0.02, 'stretch': 1.0, **more})
    bas.P[:] = E.relax(bas.P, stiff, False, 0.5, False)             # un cuir épais ne garde que de grands plis
    level(bas)
    ends(bas, env, waist, belt * 0.30, 0.060, 0.0055, high=True, flat=belt * 0.9)    # le haut aussi
    sheet(h, bas, mat + '_bas', 'bas', tris[1], 'tablier', hem=0.008, thick=thick, edges='low,sides')
    for name in list(h.clothes):                                    # ce qui est dessous n'en ressort pas
        h.beneath(bib, 'torse', name, 0.006, 0.030)
        h.beneath(bas, 'bas', name, 0.006, 0.040)
    h.clothes += ['bavette', 'tablier']
    env = h.envelope([*cloths, bib, bas])
    env.under = under
    c0, c1 = bib.P[0][0], bib.P[0][-1]                              # les coins du haut
    x = abs(c0[0]) * 0.5 + abs(c1[0]) * 0.5
    way = [c1 - [0, 0.012, 0], c1 + [0, 0.010, 0], env.front(x * 0.96, 1.405), env.top(x * 0.92, -0.012), env.back(x * 0.62, 1.455), env.back(0.0, 1.440), env.back(-x * 0.62, 1.455), env.top(-x * 0.92, -0.012), env.front(-x * 0.96, 1.405), c0 + [0, 0.010, 0], c0 - [0, 0.012, 0]]
    if c1[0] < c0[0]:
        way[0], way[1], way[-2], way[-1] = way[-1], way[-2], way[1], way[0]
    bag = L.Kitbag()
    info = K.strap(bag, strap, env, np.array([p for p in way if p is not None]), wide, 0.0040, 0.003, 50, smooth=4)
    for e in (2, -3):                                               # un rivet à chaque coin
        K.dome(bag, 'metal_rivet', info[0][e] + info[1][e] * 0.0035, info[1][e], 0.0058, 0.5, 8, 2)
    h.add('torse', bag, 'bride')
    return env, bib, bas


def bell(cloth, top, low, flare, m=72, rows=24):
    """Volume invisible qui garde une cape écartée des jambes : une cloche, du tour du vêtement à la
    hauteur top jusqu'à low, où elle a gagné flare (m). Étoffe à joindre au volume porté (envelope) et
    aux obstacles de la cape (extra) ; elle n'est pas rangée dans le modèle."""
    ring = cloth.P[int(np.argmin(np.abs(cloth.P[..., 1].mean(1) - top)))]
    mid, rx, rz = (ring[:, 2].min() + ring[:, 2].max()) / 2, np.abs(ring[:, 0]).max(), (ring[:, 2].max() - ring[:, 2].min()) / 2
    a, t = np.arange(m) / m * math.tau, np.linspace(0, 1, rows)[:, None]
    P = np.stack([(rx - 0.008 + flare * t) * np.sin(a), np.broadcast_to(top + (low - top) * t, (rows, m)), mid - (rz - 0.008 + flare * t) * np.cos(a)], 2)
    S, wide = np.broadcast_to((top - low) * t, (rows, m)).copy(), math.tau * float(rx + rz) / 2
    out = E.Etoffe(P, S, a / math.tau * wide, wide)
    if (out.N[..., 0] * np.sin(a)).sum() < 0:
        out = E.Etoffe(P, S, a / math.tau * wide, wide, True, True)
    return out


def cushion(back=0.12, r=0.10, low=0.24):
    """Volume invisible entre les jambes, à donner en obstacle (extra) : sans lui, une cape portée sur
    une robe étroite s'enfonce entre elles d'un seul pli noir. back : recul du bas (m) ; r : sa grosseur."""
    f = L.Field(L.ticks(-0.30, 0.30, 0.008), L.ticks(low - 0.14, 0.95, 0.008), L.ticks(-0.20, 0.36, 0.008))
    f.path([(0, 0.86, 0.04), (0, low, back)], np.array([0.09, r]), 0.01, 16)
    return E.collider(f)


def cape(h, env, top=1.505, low=0.30, half=1.25, fabric='laine', m=96, flare=0.16, step=0.0125, frames=44, lift=0.010, seed=6, ease=0.16, **more):
    """Cape ouverte, posée sur les épaules et tombant dans le dos : elle laisse les bras libres.
    half : demi-ouverture devant, au cou (rad) ; elle s'écarte jusque derrière les bras plus bas."""
    def span(y):
        k = float(np.clip((top - y) / 0.17, 0, 1))
        a = half + (1.95 - half) * k ** 0.8 if half < 1.95 else half
        return a, math.tau - a
    return h.wear(top, low, None, over=env, flare=lambda y: flare * np.clip((1.30 - y) / (1.30 - low), 0, 1), m=m, step=step, frames=frames, lift=lift, arms=None, fabric=fabric, span=span, seed=seed, ease=ease, **{'unfolded': True, **more})


def mantle(h, env, top=1.510, low=1.215, fabric='laine', side=0.50, front=0.95, back=1.0, flare=0.045, m=132, step=0.009, frames=34, lift=0.010, seed=6, ease=0.08, neck=None, **more):
    """Collet court et fermé qui couvre les épaules (chaperon, pèlerine). side : part gardée sur les
    épaules, pour que les bras bougent dessous."""
    cloth = h.wear(top, low, None, over=env, flare=lambda y: flare * np.clip((1.42 - y) / (1.42 - low), 0, 1), m=m, step=step, frames=frames, lift=lift, arms=None, fabric=fabric, seed=seed, ease=ease, neck=neck, **more)
    a = np.arange(m) / m * math.tau
    c = np.cos(a)
    keep = side + (np.where(c > 0, front, back) - side) * np.abs(c) ** 1.3
    out = trimmed(cloth, keep)
    h.worn[-1] = out
    return out


def dags(cloth, count, depth=0.18, shape='pointe', start=0.0):
    """Bord découpé en dents. depth : part de la hauteur ; shape : pointe, feston ou creneau. Rend
    (étoffe, colonnes des pointes)."""
    n, m = cloth.P.shape[:2]
    t = (np.arange(m) / m * count + start) % 1
    u = np.abs(t - 0.5) * 2
    cut = {'pointe': u, 'feston': 1 - np.sqrt(np.clip(1 - u ** 2, 0, 1)), 'creneau': L.step(0.55, 0.70, u)}[shape]
    out = trimmed(cloth, 1 - depth * cut)
    tips = [int(round((k + 0.5 - start) / count * m)) % m for k in range(count)]
    return out, tips


# --- Laine et fourrure aux bords --------------------------------------------------------

def edges(cloth, sides='low,high,cotes', out=False):
    """Bords d'une nappe ouverte, en lignes qui se suivent : (points, normales), et avec out ce qui
    s'écarte de l'étoffe. « gauche » et « droite » : un seul des deux côtés."""
    P, N = cloth.P, cloth.N
    parts = []
    if 'gauche' in sides:
        parts.append((P[::-1, 0], N[::-1, 0], P[::-1, 0] - P[::-1, 1]))
    if 'high' in sides:
        parts.append((P[0], N[0], P[0] - P[1]))
    if 'cotes' in sides or 'droite' in sides:
        parts.append((P[:, -1], N[:, -1], P[:, -1] - P[:, -2]))
    if 'low' in sides:
        parts.append((P[-1][::-1], N[-1][::-1], P[-1][::-1] - P[-2][::-1]))
    if 'cotes' in sides:
        parts.append((P[::-1, 0], N[::-1, 0], P[::-1, 0] - P[::-1, 1]))
    a, b, c = (np.concatenate(k) for k in zip(*parts))
    return (a, b, L.unit(c)) if out else (a, b)


def hang(cloth, start=-0.250, over=0.090, narrow=0.35, arm=0.040, wave=0.007, cell=0.052, thin=0.45, seed=1):
    """Manche large qui pend sous l'avant-bras (vers +z, le dessous quand le coude plie), au lieu de
    rester en cloche. start : hauteur où elle commence à tomber (repère de l'épaule), over : sur
    quelle longueur ; narrow : ce qui lui reste de largeur ; wave, cell : plis qui tombent (m) ;
    thin : le bas s'aplatit."""
    P = cloth.P
    for i in range(len(P)):
        c = cloth.axis[i]
        t = float(np.clip((start - c[1]) / over, 0, 1))
        t = t * t * (3 - 2 * t)
        if t <= 0:
            continue
        o = P[i] - c
        r_ = np.hypot(o[:, 0], o[:, 2])
        r = float(r_.mean())
        a = min(arm, r * 0.96)
        w = a + (r - a) * narrow
        D_ = math.pi * (r - w)                                               # même tour d'étoffe, en forme de goutte
        phi = np.arctan2(o[:, 0], -o[:, 2])                                  # 0 : dessus
        s = np.abs(phi) / math.pi * (math.pi * w + D_)
        q = math.pi * w / 2
        x = np.where(s < q, w * np.sin(np.minimum(s, q) / w), np.where(s < q + D_, w, w * np.cos(np.clip(s - q - D_, 0, q) / w)))
        z = np.where(s < q, -a + w - w * np.cos(np.minimum(s, q) / w), np.where(s < q + D_, -a + w + (s - q), -a + w + D_ + w * np.sin(np.clip(s - q - D_, 0, q) / w)))
        f = np.clip((z + a) / (2 * w + D_), 0, 1)
        x = x * (1 - thin * f ** 1.5) * np.sign(phi) + (r_ - r) * np.sign(phi) * 0.8 * np.sin(np.abs(phi))
        x = x + wave * f * (np.sin(c[1] / cell * math.tau + seed) + 0.5 * np.sin(c[1] / cell * math.tau * 1.7 + 2 * seed))
        new = np.stack([x, o[:, 1], z], 1)
        P[i] = c + o * (1 - t) + new * t
    refresh(cloth)
    return cloth


def bare(h, piece, name, keep, vest=None, reach=0.070):
    """Retire d'une pièce ce qu'on ne voit jamais (sous un autre vêtement) : keep(points) > 0 reste.
    vest : ce vêtement est un gilet, on voit aussi dessous par ses emmanchures, à reach près (m)."""
    seen = keep if vest is None else lambda v: np.maximum(keep(v), (reach - vest.open.near(np.asarray(v, float))) * 6)
    left = []
    for ob in h.pieces[piece]:
        if ob.name.startswith(name):
            maille.clip(ob, seen)
            if len(ob.data.polygons) == 0:
                continue
        left.append(ob)
    h.pieces[piece] = left


def around(v):
    """Angle de points avec le devant du corps, d'un côté ou de l'autre (rad)."""
    v = np.asarray(v, float)
    return np.arctan2(np.abs(v[:, 0]), -v[:, 2])


def under_coat(h, name, opening, low, lining, vest=None):
    """Ce qui ne se voit jamais sous un manteau ouvert s'en va : la robe (name) loin de l'ouverture, et le fond de
    la doublure (lining). opening(y) : demi-ouverture du manteau à cette hauteur (rad) ; low : hauteur sous
    laquelle tout reste, on y regarde par-dessous. vest : comme pour bare."""
    (high, still), (hips, swings) = UNDER_COAT
    past = lambda v, more=0.0: opening(v[:, 1]) + np.interp(v[:, 1], [hips, high], [swings, still]) + more - around(v)
    for piece in ('torse', 'bas'):
        bare(h, piece, name, lambda v: np.maximum.reduce([past(v), (low - v[:, 1]) * 6, (v[:, 1] - OVER_SHOULDER) * 6]), vest)
    bare(h, 'torse', lining, lambda v: np.maximum(past(v, 0.20), (low + 0.34 - v[:, 1]) * 4))


def fluff(h, piece, name, mat, line, r=0.012, tris=900, closed=False, lumps=0.0035, freq=95.0, flat=0.85, normals=None, seed=1, gap=0.010):
    """Bourrelet de laine bouclée le long d'une ligne : bord de gilet, revers, tour de capuche."""
    line = np.asarray(line, float)
    keep = np.concatenate([[True], np.linalg.norm(np.diff(line, axis=0), axis=1) > 1e-5])
    line = line[keep]
    if closed:
        line = np.vstack([line, line[:1]])
    s = L.arc_length(line)
    n = max(int(s[-1] / gap), 8)
    q = np.linspace(0, s[-1], n)
    P = np.stack([np.interp(q, s, line[:, k]) for k in range(3)], 1)
    rnd = np.random.default_rng(seed)
    R = r * (1 + 0.16 * np.convolve(rnd.normal(0, 1, n + 2), np.ones(3) / 3, 'valid')[:n])
    if closed:
        R[-1] = R[0]
    big = float(R.max()) + 0.014
    f = L.Field(*[L.ticks(a - big, b + big, 0.0026 * h.step) for a, b in zip(P.min(0), P.max(0))])
    for a in range(0, n - 1, 24):                                            # par tronçons : le volume reste étroit
        b = min(a + 25, n)
        f.path(P[a:b], R[a:b], 0.004, max(b - a, 4))

    def curl(p, _):
        d, _, k = L.cells(p, freq, seed)
        return (lumps * (0.75 - d) + 0.0012 * (k - 0.5)).astype(F)
    f.push(curl)
    ob = f.object(name, mat, int(tris * (0.8 if h.draft else 1)))
    h.pieces[piece].append(ob)
    h.dense.setdefault(mat, 0.8)
    return ob


class Nowhere:
    """Une peau absente : une fourrure loin de la tête n'a rien dessous."""

    def value(self, v):
        return np.full(len(np.asarray(v).reshape(-1, 3)), 1.0, F)

    def normal(self, v, e=0.0):
        return np.tile(np.array([0, 1.0, 0], F), (len(np.asarray(v).reshape(-1, 3)), 1))


def pelt(h, piece, name, line, r=0.016, colors=((58, 48, 40), (112, 96, 80), (168, 152, 130)), length=0.028, gap=0.019, size=0.0070, closed=False, way=(0, -1.0, 0), out=0.8, tris=700, rows=4, seed=1, flat=None, shift=None, grey=None, gravity=0.25, want=None, profile=(0.60, 1.0, 0.95, 0.60, 0.10), wide=1.3, jitter=0.18):
    """Bordure de fourrure à longs poils : un boudin le long d'une ligne, et ses mèches. way : où va
    le poil ; out : part qui s'écarte du boudin ; flat : (direction, facteur) pour l'aplatir ; shift :
    déplacement vers le repère de la pièce (avant-bras)."""
    line = np.asarray(line, float)
    keep = np.concatenate([[True], np.linalg.norm(np.diff(line, axis=0), axis=1) > 1e-5])
    line = line[keep]
    if closed:
        line = np.vstack([line, line[:1]])
    s = L.arc_length(line)
    n = max(int(s[-1] / 0.010), 8)
    q = np.linspace(0, s[-1], n)
    P = np.stack([np.interp(q, s, line[:, k]) for k in range(3)], 1)
    rnd = np.random.default_rng(seed)
    R = r * (1 + 0.14 * np.convolve(rnd.normal(0, 1, n + 2), np.ones(3) / 3, 'valid')[:n])
    if closed:
        R[-1] = R[0]
    big = float(R.max()) + 0.012
    f = L.Field(*[L.ticks(a - big, b + big, max(r * 0.18, 0.0026) * h.step) for a, b in zip(P.min(0), P.max(0))])
    for a in range(0, n - 1, 24):
        b = min(a + 25, n)
        f.path(P[a:b], R[a:b], 0.004, max(b - a, 4), flat=flat)
    f.push(lambda p, _: 0.10 * r * L.fbm(p, 60, 2, seed + 4))
    tree = cKDTree(P)
    w = np.asarray(way, float)

    def flow(p, nor):
        c = P[tree.query(p)[1]]
        return w + out * L.unit(p - c + 1e-9)
    test = want or (lambda v: np.ones(len(v), bool))
    lk = H.cover(f, test, flow, length, gap, size, seed=seed, lift=(-0.0010, 0.0035, 0.0045), gravity=gravity, free=0.7, steps=5, sway=0.35, profile=profile, stray=0.05, jitter=jitter)
    first = len(h.pieces.setdefault(piece, []))
    h.hair(name, f, lk, colors, tris, piece=piece, skin=Nowhere(), rows=rows, wide=wide, grey=grey)
    if shift is not None:
        shifted(h.pieces[piece][first:], shift)
    return f, lk


def fur(h, piece, name, line, r=0.016, colors=((58, 48, 40), (112, 96, 80), (168, 152, 130)), way=(0, -1.0, 0), closed=False, rows=(-0.4, 0.5, 1.4, 2.2), back=1, teeth=0.0125, length=1.9, out=0.36, rough=0.16, sides=6, seed=1, shift=None, res=2.2, front=None):
    """Bordure de fourrure fournie : un boudin et des rangs de poils serrés, aux pointes inégales
    (poils.pelage). way : sens du poil, pour toute la ligne ou à chaque point ; front : à chaque point,
    le côté qu'on voit ; rows, back, teeth, length, out : voir pelage. shift : comme pelt."""
    line = np.asarray(line, float)
    way = np.broadcast_to(np.asarray(way, float), line.shape)
    front = None if front is None else np.asarray(front, float)
    keep = np.concatenate([[True], np.linalg.norm(np.diff(line, axis=0), axis=1) > 1e-5])
    line, way, front = line[keep], way[keep], None if front is None else front[keep]
    if closed:
        line, way = np.vstack([line, line[:1]]), np.vstack([way, way[:1]])
        front = None if front is None else np.vstack([front, front[:1]])
    s = L.arc_length(line)
    q = np.linspace(0, s[-1], max(int(s[-1] / 0.024), 8))
    even = lambda a: np.stack([np.interp(q, s, a[:, k]) for k in range(3)], 1)
    P_, W, N = even(line), even(way), None if front is None else even(front)
    n = len(q)
    rnd = np.random.default_rng(seed)
    R = r * (1 + rough * np.convolve(rnd.normal(0, 1, n + 2), np.ones(3) / 3, 'valid')[:n] * 1.6)
    if closed:
        R[-1] = R[0]
    base, lock = 'poil_' + name, 'meche_' + name
    bag = L.Kitbag()
    if closed:
        K.closed_tube(bag, base, P_[:-1], R[:-1] * 0.92, sides, tuple(-W.mean(0)))
    else:
        L.tube(bag, base, P_, R * 0.92, sides)
    first = len(h.pieces.setdefault(piece, []))
    h.add(piece, bag, 'boudin_' + name, 80)
    h.pieces[piece].append(H.pelage('pelage_' + name, lock, P_, R, W, rows, teeth, length, out, back, closed, seed=seed, front=N))
    mid, tip = (np.clip(np.asarray(c, F) * 1.25, 0, 240) for c in colors[1:3])                          # le duvet, plus clair : il reste dans l'ombre des pointes
    h.recipes[base] = lambda t: (L.mix(mid, tip, np.clip(0.45 + 0.7 * Mt.noise(t, 220, 3, seed), 0, 1)), np.zeros(len(t), F))
    h.dense.setdefault(base, 0.6)
    if lock not in h.swatches:
        h.swatches[lock] = H.lock_swatch(np.asarray(colors[0]) * 1.10, colors[1], colors[2], seed, res=res, strands=20, gloss=0.06, edge=0.14, contrast=0.26)
    if shift is not None:
        shifted(h.pieces[piece][first:], shift)


def fleece(light=(196, 180, 148), dark=(104, 86, 62), freq=95.0, seed=1, dirt=0.3):
    """Laine de mouton bouclée, peinte sur les bosses de fluff."""
    def paint(t):
        d, e, k = L.pmap(lambda p: L.cells(p, freq, seed), t.P)
        n = Mt.noise(t, 30, 3, seed + 2)
        turn = np.sin(d * 26 + 6 * k + 2.5 * L.pmap(lambda p: L.gnoise(p * 300, seed + 3), t.P))         # la mèche s'enroule
        c = L.mix(dark, light, np.clip(L.step(0.75, 0.20, d) * 0.75 + 0.18 * turn + 0.12 * n + 0.16, 0, 1))
        c = L.mix(c, np.asarray(dark, F) * 0.8, L.step(0.10, 0.0, e - d) * 0.55)
        if dirt:
            c = L.mix(c, c * np.array((0.80, 0.70, 0.56), F), L.step(0.0, 0.6, n) * dirt)
        return c, (0.0007 * turn).astype(F)
    return paint


def vest(h, env, top=1.485, low=0.80, gap=0.32, open_=None, fabric='cuir', m=112, step=0.0095, frames=36, lift=0.010, seed=5, ease=0.07, flare=0.02, belt=None, neck=None, **more):
    """Gilet ouvert devant, posé sur ce qui est porté. gap : demi-ouverture en bas (rad), ou une
    fonction de la hauteur."""
    wide = gap if callable(gap) else lambda y: gap
    cloth = h.wear(top, low, belt, over=env, flare=flare, m=m, step=step, frames=frames, lift=lift, fabric=fabric, span=lambda y: (wide(y), math.tau - wide(y)), neck=neck, seed=seed, ease=ease, **more)
    cloth.open = Co.armhole(cloth, h.seam_x() - 0.012)
    return snug(cloth, env, cloth.open)


def snug(cloth, env, hole, gap=0.006, reach=0.085):
    """Autour de ses emmanchures, un vêtement ample se pose sur ce qui est porté dessous (env) : on ne
    voit pas au travers, du devant au dos. Change l'étoffe."""
    P = cloth.P.reshape(-1, 3)
    w = 1 - L.step(0.010, reach, hole.near(P))
    k = np.nonzero(w > 0.002)[0]
    for _ in range(4):
        up = np.maximum(env.value(P[k].astype(F)) - gap, 0)
        P[k] -= env.normal(P[k].astype(F), 0.010) * (up * w[k] * 0.6)[:, None]
    cloth.P = P.reshape(cloth.P.shape)
    refresh(cloth)
    return cloth


def pompon(h, at, r, mat, piece='tete', tris=420, seed=3):
    """Boule de laine coupée."""
    at = np.asarray(at, float)
    f = L.Field(*[L.ticks(c - r - 0.010, c + r + 0.010, 0.0022 * h.step) for c in at])
    f.ell(at, (r, r * 0.92, r), 0.001)

    def cut_(p, _):
        d, _, k = L.cells(p, 190.0, seed)
        return (0.0040 * (0.8 - d) + 0.0022 * (k - 0.5)).astype(F)
    f.push(cut_)
    h.pieces[piece].append(f.object('pompon', mat, tris))
    h.dense.setdefault(mat, 1.0)


def neckcloth(h, env, mat, y=1.497, r=0.0120, tilt=0.030, at=0.0, tails=(0.095, 0.036), folds=3, name='mouchoir', seed=2, piece='torse', knot=0.016, slack=0.004):
    """Mouchoir noué au cou : étoffe roulée, plissée, qui serre le cou au-dessus de l'encolure, nœud et
    deux bouts. at : angle du nœud (0 : devant, + : à droite) ; tails : longueur et largeur des bouts
    (None : cachés) ; slack : jeu autour du cou (m)."""
    n, m = 60, 13
    neck = h.envelope(fields=[h.head.field], lo=(-0.16, y - 0.10, -0.16), hi=(0.16, y + 0.06, 0.18), step=0.004)
    line = K.smooth_line(np.asarray(K.ring(neck, y, n, tilt=tilt, sway=lambda a: 0.004 * math.sin(2 * a + seed) + 0.003 * math.sin(5 * a + seed))), 5, True)
    c = line.mean(0)
    out = L.unit((line - c) * np.array([1, 0, 1]))
    s = np.arange(n) / n * math.tau
    near = 0.55 + 0.45 * L.step(0.0, 0.9, np.abs((s - at + math.pi) % math.tau - math.pi))        # il s'amincit vers le nœud
    rows = []
    for k in range(m + 1):
        q = k / m * math.tau
        turn = q + 0.9 * np.sin(s + seed) + 2 * (s - at)                                           # les plis tournent autour du boudin
        rr = r * near * (1 + 0.20 * np.sin(folds * turn) + 0.09 * np.sin((folds * 2 + 1) * turn + 1.3))
        rows.append(line + out * (slack + r * 0.62 * near + rr * math.cos(q) * 0.80)[:, None] + np.array([0, 1.0, 0]) * (rr * math.sin(q) * 1.75)[:, None])
    bag = L.Kitbag()
    around = np.linalg.norm(np.roll(line, -1, 0) - line, axis=1)
    bag.grid(mat, np.array(rows), np.linspace(0, math.tau * r * 1.3, m + 1), np.concatenate([[0], np.cumsum(around)]), closed=True)
    d = np.array([math.sin(at), 0, -math.cos(at)])
    side = np.array([math.cos(at), 0, math.sin(at)])
    p = line[int(np.argmax((line - c) @ d))] + d * r * 1.35 - [0, 0.004, 0]
    if knot:
        K.ball(bag, mat, p + d * 0.004, knot, d, 6, 10, 0.80)
        K.ball(bag, mat, p + d * 0.010 - [0, 0.002, 0], knot * 0.62, side, 6, 8, 1.5)
    if tails:
        for k in (-1, 1):
            ln = tails[0] * (1.0 if k > 0 else 0.82)
            low = env.around(p[1] - ln, at + k * 0.16)
            low = low + d * 0.012 if low is not None else p + side * k * 0.03 - [0, ln, 0]
            mid = env.around(p[1] - ln * 0.5, at + k * 0.10)
            mid = (p + low) / 2 + d * 0.010 + side * k * 0.010 if mid is None else np.where(np.arange(3) == 1, p[1] - ln * 0.5, mid + d * 0.014)
            Q.tail(bag, mat, [p + d * 0.004, p + d * 0.012 + side * k * 0.014 - [0, 0.012, 0], mid, low], np.array([0.35, 0.80, 1.0, 1.0]) * tails[1], d + side * k * 0.3, seed + 3 + k)
    h.add(piece, bag, name, 70)
    return p
