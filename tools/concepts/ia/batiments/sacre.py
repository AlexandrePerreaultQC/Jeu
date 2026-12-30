"""Églises, beffrois, tours de ville : vitraux, remplages, rosaces, cadrans d'horloge, contreforts, jupes de toit, pignonnets, abat-sons."""
from noble import *  # noqa: F401,F403


# --- Vitraux -----------------------------------------------------------------------------------------------------------------------

BLEUS = ((0.20, 0.36, 0.62), (0.15, 0.29, 0.54), (0.25, 0.44, 0.68), (0.30, 0.52, 0.72))
ROUGES = ((0.56, 0.12, 0.10), (0.48, 0.10, 0.09), (0.62, 0.18, 0.12))
ORS = ((0.92, 0.66, 0.24), (0.98, 0.78, 0.38), (0.86, 0.56, 0.18))
GLACES = ((0.62, 0.74, 0.82), (0.52, 0.66, 0.76), (0.72, 0.82, 0.88), (0.44, 0.58, 0.68))
MERS = ((0.16, 0.42, 0.44), (0.12, 0.34, 0.40), (0.24, 0.52, 0.50), (0.30, 0.58, 0.60))


def _flamme(u, v, t):
    """Une flamme au milieu, son halo, un bord."""
    if abs(u) > 0.74 or v > 0.93:
        return t['bord']
    q = (v - 0.20) / 0.46
    if 0 <= q <= 1:
        l = 0.44 * math.sin(math.pi * q ** 0.62) + 0.02
        if abs(u) < l * 0.45 and q < 0.7:
            return t['coeur']
        if abs(u) < l:
            return t['motif']
    if (u / 0.72) ** 2 + ((v - 0.45) / 0.36) ** 2 < 1:
        return t['halo']
    return t['fond']


def _vagues(u, v, t):
    if abs(u) > 0.76 or v > 0.94:
        return t['bord']
    if (u / 0.40) ** 2 + ((v - 0.70) / 0.13) ** 2 < 1:
        return t['coeur']
    if v < 0.42 + 0.05 * math.sin(u * 5):
        return t['motif'] if int(v * 14 + 0.6 * math.sin(u * 5)) % 2 else t['halo']
    return t['fond']


def _losanges(u, v, t):
    if abs(u) > 0.76 or v > 0.94:
        return t['bord']
    q = abs(u) / 0.62 + abs(((v * 4) % 1) - 0.5) / 0.5
    return t['coeur'] if q < 0.45 else (t['motif'] if q < 0.95 else t['fond'])


DESSINS = {'flamme': _flamme, 'vagues': _vagues, 'losanges': _losanges}


def vitrail(b, vb, m, s, y, w, h, arc, rng, tons, n=0.0, profond=0.24, motif='flamme', pas=0.15, mur_=('taille', CALCAIRE), pierre=('taille', CALCAIRE), meneau=True, percer=True, appui=0.0, force=0.85):
    """Un vitrail de verres teints, plombés, dans sa baie de pierre ; tons : dict(bord, fond, motif, halo, coeur), des listes de teintes."""
    s0, s1, y1 = s - w / 2, s + w / 2, y + h
    if percer:
        m.percer(s0, s1, y, y1)
    top = arc_plein(w, h, arc)
    z = n - profond
    nx, ny = max(3, int(round(w / pas))), max(3, int(round(h / pas / 1.25)))
    f = DESSINS[motif]
    V_, F_, C_ = [], [], []
    for i in range(nx):
        a, c = i * w / nx, (i + 1) * w / nx
        ha, hc = float(top(a)), float(top(c))
        for j in range(ny):
            p, q = j * h / ny, (j + 1) * h / ny
            if p >= max(ha, hc):
                continue
            u = (a + c) / w - 1.0
            t = f(2 * abs(u) - 1 if meneau else u, (p + q) / 2 / h * (1.0 if not meneau else 1.12), tons)                       # deux lancettes : un motif dans chacune
            col = np.asarray(t[int(rng.integers(len(t)))]) * rng.uniform(0.78, 1.18) * force
            k = len(V_) * 4
            V_.append(m.at(np.array((s0 + a, s0 + c, s0 + c, s0 + a)), y + np.array((min(p, ha), min(p, hc), min(q, hc), min(q, ha))), np.full(4, z)))
            F_ += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
            C_.append(np.repeat(np.clip(col, 0, 1)[None], 4, 0))
    v = np.concatenate(V_)
    vb.add('vitrail', v, F_, np.tile(rng.random((1, 2)), (len(v), 1)) + np.stack([v @ m.d, v[:, 1]], 1) / 0.8, np.concatenate(C_), np.broadcast_to(m.n, v.shape))
    plombs(vb, m, s0, s1, y, y1, z + 0.008, pas, (0.10, 0.10, 0.12), 0.018, top, 'carreaux')
    tympan(b, m, s0, w, y, top, h, mur_[0], mur_[1], n, rng)
    embrasure(b, m, s0, s1, y, y1, profond + 0.004, mur_[0], np.asarray(teinte(mur_[1])) * 0.9, top, n=n)
    if meneau:
        remplage(b, m, s, y, w, h, arc, z + 0.05, *pierre)
    if appui:
        poutre(b, pierre[0], m.at(s0 - 0.10, y - 0.05, n + appui * 0.4), m.at(s1 + 0.10, y - 0.05, n + appui * 0.4), 0.24 + appui, 0.12, UP, pierre[1], 0.02, rng)
    return b


def remplage(b, m, s, y, w, h, arc, n, mat, tint, large=0.075):
    """Le meneau d'une grande baie, qui s'ouvre en deux lancettes sous l'arc."""
    top = arc_plein(w, h, arc)
    hs = float(top(0.0))
    sect = pan(large, large * 1.2, 0.014)
    prisme(b, mat, [m.at(s, y, n), m.at(s, y + hs * 0.5, n), m.at(s, y + hs, n)], sect, m.n, tint)
    xi, yi = trace_arc(w, h, arc, np.linspace(-1, 0, 19))
    x = np.maximum(xi + w / 2, 0)
    ok = yi <= top(np.minimum(x + w / 2, w)) + 0.02
    x, yy = x[ok], yi[ok]
    for sg in (-1, 1):
        prisme(b, mat, m.at(s + sg * x, y + yy, np.full(len(x), n)), sect, m.n, tint)
    for f in (0.36, 0.72):
        prisme(b, 'forge', [m.at(s - w / 2, y + hs * f, n - 0.02), m.at(s + w / 2, y + hs * f, n - 0.02)], pan(0.022, 0.022, 0.003), UP, (0.20, 0.20, 0.22))
    return b


def rosace(b, vb, m, s, y, r, rng, tons, petales=8, n=0.0, pierre=('taille', CALCAIRE), sors=0.10, force=0.85):
    """Une rose : l'anneau de claveaux, les pétales de pierre, les verres. Elle se pose sur le mur, sans le percer."""
    P = lambda q, a, z: m.at(s + np.sin(a) * q, y + np.cos(a) * q, np.broadcast_to(z, np.shape(a)))
    k = petales * 2
    for i in range(k):
        a = np.linspace(i, i + 1, 4) * 2 * np.pi / k
        poly = np.vstack([np.stack([s + np.sin(a) * r * 1.30, y + np.cos(a) * r * 1.30], 1), np.stack([s + np.sin(a) * r, y + np.cos(a) * r], 1)[::-1]])
        pave(b, m.at, poly[::-1], n + sors, 0.014, pierre[0], tints(rng, pierre[1], 0.05, 0.01), rng, 0.008, n - 0.02)
    V_, F_, C_ = [], [], []
    for (q0, q1, cle), div in zip(((0.0, 0.24, 'coeur'), (0.24, 0.56, 'motif'), (0.56, 0.82, 'fond'), (0.82, 1.0, 'bord')), (1, 2, 3, 4)):
        for i in range(petales * div):
            a = np.linspace(i, i + 1, 3) * 2 * np.pi / (petales * div)
            j = len(V_) * 6
            V_.append(np.concatenate([P(r * q0, a, n + 0.030), P(r * q1, a, n + 0.030)]))
            F_ += [(j, j + 1, j + 4), (j, j + 4, j + 3), (j + 1, j + 2, j + 5), (j + 1, j + 5, j + 4)]
            t = tons[cle] if cle != 'fond' or i % 3 else tons['halo']
            C_.append(np.repeat(np.clip(np.asarray(t[int(rng.integers(len(t)))]) * rng.uniform(0.8, 1.15) * force, 0, 1)[None], 6, 0))
    v = np.concatenate(V_)
    vb.add('vitrail', v, oriente(v, F_, m.n), np.stack([v @ m.d, v[:, 1]], 1) / 0.8, np.concatenate(C_), np.broadcast_to(m.n, v.shape))
    sect = pan(0.050, 0.075, 0.010)
    a = np.linspace(0, 2 * np.pi, 25)
    prisme(b, pierre[0], P(np.full(25, r * 0.24), a, n + 0.06), sect, m.n, pierre[1])
    for i in range(petales):
        c = i * 2 * np.pi / petales
        t = np.linspace(0, 1, 15)                                                                                   # un pétale : il part du cœur, s'arrondit au bord et revient
        w = np.pi / petales * 0.94
        q = r * (0.25 + 0.72 * np.sin(np.pi * t) ** 0.55)
        prisme(b, pierre[0], P(q, c + w * (2 * t - 1) * np.clip(np.sin(np.pi * t) * 1.5, 0.45, 1.0), n + 0.055), sect, m.n, pierre[1])
    return b


# --- Tours et contreforts ----------------------------------------------------------------------------------------------------------

def pile_(b, at, w, d, y0, y1, rng, mat='taille', tint=CALCAIRE, rang=0.32, long=(0.34, 0.60), faces=(0, 1, 2, 3), chanfrein=0.016, mousse=0.0):
    """Un pilier de pierre carré, assise par assise ; at : (x, z) de son axe."""
    x, z = at
    coins = [(x - w / 2, y0, z + d / 2), (x + w / 2, y0, z + d / 2), (x + w / 2, y0, z - d / 2), (x - w / 2, y0, z - d / 2)]
    for i in faces:
        f = Mur(coins[i], coins[(i + 1) % 4], y1 - y0)
        appareiller(b, f, 0, y1 - y0, rng, rang, long, mat, tint, (0.0, 0.010), chanfrein, 0.010, 0.05, mousse=mousse)
    quad(b, mat, *[(p[0], y1, p[2]) for p in coins], np.asarray(teinte(tint)) * 0.9)
    return b


def contrefort(b, m, s, large, etages, rng, mat='taille', tint=CALCAIRE, n=0.0, rang=0.32, mousse=0.0, glacis=1.25):
    """Un contrefort contre un mur : etages [(y0, y1, saillie)…], chacun fini par un glacis de pierre en pente."""
    d, o = m.d, m.n
    for i, (y0, y1, p) in enumerate(etages):
        q = etages[i + 1][2] if i + 1 < len(etages) else 0.0
        A = [m.at(s - large / 2, y0, n - 0.02), m.at(s - large / 2, y0, n + p), m.at(s + large / 2, y0, n + p), m.at(s + large / 2, y0, n - 0.02)]
        for a, z in zip(A[:-1], A[1:]):
            appareiller(b, Mur(a, z, y1 - y0), 0, y1 - y0, rng, rang, (0.34, 0.62), mat, tint, (0.0, 0.010), 0.016, 0.010, 0.05, mousse=mousse)
        h = (p - q) * glacis
        e = 0.05
        c = np.asarray(tints(rng, tint, 0.04)) * 1.04
        q0, q1, q2, q3 = m.at(s - large / 2 - e, y1, n + p + e), m.at(s + large / 2 + e, y1, n + p + e), m.at(s + large / 2 + e, y1 + h, n + q), m.at(s - large / 2 - e, y1 + h, n + q)
        b0, b1, b2, b3 = (v - UP * 0.10 for v in (q0, q1, q2, q3))
        quad(b, mat, q0, q1, q2, q3, c)
        quad(b, mat, b0, b1, q1, q0, c * 0.86)
        for a, z, zz, sg in ((b0, q0, q3, -1), (b1, q1, q2, 1)):
            t = np.array((a, z, zz, m.at(s + sg * (large / 2 + e), y1 - 0.10, n + q)))
            b.add(mat, t, oriente(t, ((0, 1, 2), (0, 2, 3)), d * sg), np.stack([t @ o, t[:, 1]], 1) / np.asarray(TILE[mat]), c * 0.90, np.broadcast_to(d * sg, t.shape))
    return b


def abat_sons(b, m, s, y, w, h, arc, rng, bois=('chene', FUME), n=0.0, profond=0.34, mur_=('taille', CALCAIRE), lames=6, percer=True, fond=(0.05, 0.05, 0.06), cloche_=None):
    """Une baie de clocher : ses lames de bois penchées, ou rien devant une cloche."""
    s0, s1 = s - w / 2, s + w / 2
    if percer:
        m.percer(s0, s1, y, y + h)
    top = arc_plein(w, h, arc) if arc else None
    embrasure(b, m, s0, s1, y, y + h, profond, mur_[0], np.asarray(teinte(mur_[1])) * 0.85, top, n=n)
    if arc:
        tympan(b, m, s0, w, y, top, h, mur_[0], mur_[1], n, rng)
    lim = top or (lambda q: h)
    k = np.linspace(0, w, 11)
    P = np.stack([m.at(s0 + k, np.full(11, y), np.full(11, n - profond)), m.at(s0 + k, y + np.array([float(lim(q)) for q in k]), np.full(11, n - profond))], 1)
    grid(b, 'lisse', P, np.zeros((11, 2, 2)), np.broadcast_to(fond, P.shape), np.broadcast_to(m.n, P.shape), True)
    for i in range(lames):
        yy = h * (i + 0.5) / lames
        q = 0.02
        while q < w / 2 and float(lim(q)) < yy + 0.05:
            q += 0.02
        if w - 2 * q > 0.12:
            planche(b, bois[0], m.at(s0 + q, y + yy, n - 0.12), m.at(s1 - q, y + yy, n - 0.12), h / lames * 1.05, 0.035, unit(m.n + UP * 0.9), tints(rng, bois[1], 0.06), 0.006, rng)
    return b


def pan_de_toit(t, F_, E_, rng, cv, dessous=None):
    """Un pan de toit quelconque, vu de dehors : F_ (haut gauche, haut droite), E_ (bas gauche, bas droite)."""
    F_, E_ = [np.asarray(q, float) for q in F_], [np.asarray(q, float) for q in E_]
    L = float(np.linalg.norm((F_[0] + F_[1] - E_[0] - E_[1]) / 2))
    bardeaux(t, tuple(F_), tuple(E_), max(1, int(round(L / cv['rang']))), cv['mat'], cv['tint'], rng, cv['large'], cv['epais'], forme=cv['forme'], mousse=cv.get('mousse', 0.0), spread=cv.get('spread', 0.09), vert=cv.get('vert', (0.70, 0.76, 0.56)))
    if dessous:
        o = unit(np.cross(E_[1] - E_[0], F_[0] - E_[0])) * 0.02
        quad(t, dessous[0], *(q - o for q in (E_[1], E_[0], F_[0], F_[1])), np.asarray(teinte(dessous[1])) * 0.55)
    return t


def jupe(t, centre, d0, y0, d1, y1, rng, cv, arete=('chene', FUME, 0.055), dessous=('chene', FUME), cotes=(0, 1, 2, 3)):
    """Un toit en jupe autour d'une tour ou d'une nef : du bord (demi-x, demi-z) d0, à la hauteur y0, jusqu'au mur d1, à y1."""
    cx, cz = centre
    c0 = [np.array((cx + sx * d0[0], y0, cz + sz * d0[1])) for sx, sz in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    c1 = [np.array((cx + sx * d1[0], y1, cz + sz * d1[1])) for sx, sz in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    for i in cotes:
        j = (i + 1) % 4
        pan_de_toit(t, (c1[i], c1[j]), (c0[i], c0[j]), rng, cv, dessous)
    for a, z in zip(c0, c1):
        o = unit((a - z) * (1, 0, 1)) * 0.02 + UP * 0.035
        poutre(t, arete[0], a + o, z + o, arete[2] * 2, arete[2] * 1.4, UP, arete[1], 0.012, rng)
    for i in cotes:
        j = (i + 1) % 4
        planche(t, dessous[0], c0[i] - UP * 0.02, c0[j] - UP * 0.02, 0.10, 0.04, unit(np.cross(c0[j] - c0[i], UP)) * 1.0, np.asarray(teinte(dessous[1])), 0.008, rng)
    return t


def pignonnet(rng, demi, avance, pente, cv, bois=('chene', FUME), frise_=(1, 'tresse', GRAVE[1]), tete='dragon', k=0.6, croise=0.35, large=0.22, fond=None, recul=0.0, ton_tete=1.12):
    """Un petit toit à deux pans vu de face (vers +z), à poser sur une porte ou au pied d'une flèche. L'origine : le milieu, à la hauteur de l'égout, contre le mur.
    ton_tete : l'éclat des têtes, en part de celui du bois."""
    o = Bag()
    yr = pente * demi
    k_ = math.hypot(1, pente)
    for sg in (1, -1):
        up = np.array((sg * pente, 1, 0)) / k_ * 0.05
        f0, f1, e0, e1 = (np.array(q, float) + up for q in ((0, yr, avance), (0, yr, -recul), (sg * demi, 0, avance), (sg * demi, 0, 0)))
        F_, E_ = ((f0, f1), (e0, e1)) if sg > 0 else ((f1, f0), (e1, e0))
        pan_de_toit(o, F_, E_, rng, cv, bois)
        u = unit((-sg, pente, 0))
        a, z = np.array((sg * (demi + 0.03), -0.03, avance)) + up, np.array((0, yr, avance)) + up + u * croise
        dec = Z * (0.026 if sg > 0 else -0.004) if croise else 0 * Z
        planche(o, bois[0], a + dec + Z * 0.03, z + dec + Z * 0.03, large, 0.045, Z, tints(rng, np.asarray(teinte(bois[1])) * 1.05, 0.05), 0.010, rng)
        if frise_:
            i0, i1 = a + u * 0.08 + dec + Z * 0.031, z - u * 0.05 + dec + Z * 0.031
            frise(o, frise_[0], frise_[1], *((i0, i1) if sg < 0 else (i1, i0)), Z, large * 0.70, frise_[2], retrait=0.003)
        if tete:
            sculpture(o, tete, bois[0], z + dec - u * 0.10, unit(u + UP * 0.12), unit(np.cross(Z, u) * (1 if np.dot(np.cross(Z, u), UP) > 0 else -1)), k, np.asarray(teinte(bois[1])) * ton_tete, 2000, sg < 0)
    tube(o, cv['mat'], [(0, yr + 0.06, avance + 0.03), (0, yr + 0.06, -recul)], 0.055, 7, tint=np.asarray(teinte(cv['tint'])) * 0.92)
    if fond:
        f = Mur((-demi + 0.05, 0, avance - 0.30), (demi - 0.05, 0, avance - 0.30), 0.0, pente)
        Ch.boarding(o, f.at, f.n, lambda s: float(f.top(s)) - 0.02, f.long, (), fond[0], fond[1], 0.18, 0.04, 0.006, rng, lambda s: 0.0, 0.0, False, spread=0.08)
    return o, yr


# --- Horloges -------------------------------------------------------------------------------------------------------------------------

def cadran(b, m, s, y, r, rng, fam=2, heure=(10, 9), n=0.03):
    """Le cadran d'une horloge sans chiffres : douze marques, deux aiguilles, un verre pâle éclairé du dedans."""
    o = m.at(s, y, n)
    e, u, z = m.d, UP, m.n
    P = lambda a, q, h=0.0: o + e * math.sin(a) * q * r + u * math.cos(a) * q * r + z * h
    verre_, cercle, marque, aig, fond = {
        1: ((0.96, 0.99, 1.06), ('forge', FER), ('forge', (0.16, 0.16, 0.19)), ('forge', (0.12, 0.12, 0.14)), None),
        2: ((0.95, 0.86, 0.62), ('laiton', OR), ('laiton', OR), ('laiton', (0.60, 0.42, 0.20)), (0.12, 0.17, 0.30)),
        3: ((0.86, 0.94, 0.92), ('blanc', (0.95, 0.95, 0.92)), ('blanc', (0.20, 0.42, 0.46)), ('blanc', (0.62, 0.17, 0.13)), None)}[fam]
    M = face(z, u)

    def disque(q, h, mat, c, ring=None):
        a = np.linspace(0, 2 * np.pi, 41)
        i = np.stack([o + (e * math.sin(t) + u * math.cos(t)) * (ring or 0.0) * r + z * h for t in a])
        x = np.stack([o + (e * math.sin(t) + u * math.cos(t)) * q * r + z * h for t in a])
        G = np.stack([i, x], 1)
        N = np.broadcast_to(z, G.shape)
        grid(b, mat, G, np.stack([(G - o) @ e, (G - o) @ u], -1) / np.asarray(TILE[mat]), np.broadcast_to(teinte(c), G.shape), N, False)
        grid(b, mat, G, np.stack([(G - o) @ e, (G - o) @ u], -1) / np.asarray(TILE[mat]), np.broadcast_to(teinte(c), G.shape), N, True)
    disque(1.0, 0.02, 'vitrail', np.asarray(verre_) * 0.80)
    if fond is not None:                                                                                             # l'anneau d'émail bleu
        disque(1.0, 0.026, 'lisse', fond, 0.66)
        disque(0.30, 0.028, 'lisse', fond)
        for i in range(24):
            a = i * math.pi / 12 + 0.13
            boule(b, 'laiton', P(a, 0.72 if i % 2 else 0.92, 0.030), 0.012 * r, OR, 6, 4)
    a = np.linspace(0, 2 * np.pi, 41)
    ring = lambda q, h: np.stack([P(t, q, h) for t in a])
    prisme(b, cercle[0], ring(1.06, 0.05), pan(0.15 * r, 0.13, 0.02), z, cercle[1])
    prisme(b, cercle[0], ring(0.66, 0.035), pan(0.030 * r, 0.03, 0.004), z, cercle[1])
    for i in range(60):
        t = i * math.pi / 30
        if i % 5:
            planche(b, marque[0], P(t, 0.945, 0.034), P(t, 0.98, 0.034), 0.014 * r, 0.012, z, marque[1], 0.001)
    for i in range(12):
        t = i * math.pi / 6
        gros = i % 3 == 0
        if fam == 1:                                                                                                 # des entailles, comme sur un bâton
            for q in ((-0.026, 0.026) if gros else (0.0,)):
                planche(b, marque[0], P(t + q * 1.4, 0.72, 0.036), P(t + q * 1.4, 0.91, 0.036), 0.032 * r, 0.02, z, marque[1], 0.003)
        elif fam == 2:
            silhouette(b, marque[0], [(0, 0.0), (0.034, 0.10), (0, 0.20), (-0.034, 0.10)] if gros else [(0, 0.04), (0.022, 0.10), (0, 0.16), (-0.022, 0.10)], P(t, 0.72, 0.040), e * math.cos(t) - u * math.sin(t), e * math.sin(t) + u * math.cos(t), r, 0.02, marque[1])
        else:
            tournage(b, marque[0], [(0.0, 0.0), (0.050 * r, 0.0), (0.045 * r, 0.02), (0.0, 0.025)] if gros else [(0.0, 0.0), (0.028 * r, 0.0), (0.024 * r, 0.02), (0.0, 0.025)], P(t, 0.82, 0.026), z, 12, marque[1])
    h_, mn = heure
    for t, L, w, q in (((h_ % 12 + mn / 60) * math.pi / 6, 0.52, 0.085, 0.062), (mn * math.pi / 30, 0.84, 0.060, 0.082)):
        pts = [(-0.35 * w, -0.16), (0.35 * w, -0.16), (0.55 * w, L * 0.62), (1.05 * w, L * 0.70), (0.0, L), (-1.05 * w, L * 0.70), (-0.55 * w, L * 0.62)]
        silhouette(b, aig[0], pts, P(0, 0, q), e * math.cos(t) - u * math.sin(t), e * math.sin(t) + u * math.cos(t), r, 0.022, aig[1])
    tournage(b, cercle[0], [(0.0, 0.0), (0.075 * r, 0.0), (0.065 * r, 0.05), (0.0, 0.07)], P(0, 0, 0.07), z, 14, cercle[1])
    del M
    return b


def lanterne_des_ames(b, at, rng, k=1.0, fer=('forge', FER), force=2.2):
    """La lumière blanche des églises, celle qui ramène les joueurs : une flamme pâle dans une cage de fer."""
    at = np.asarray(at, float)
    tournage(b, 'lueur', [(0.0, 0.10 * k), (0.10 * k, 0.16 * k), (0.15 * k, 0.32 * k), (0.11 * k, 0.55 * k), (0.03 * k, 0.80 * k), (0.0, 0.86 * k)], at, UP, 12, (0.90, 0.96, 1.0))
    tournage(b, fer[0], [(0.0, 0.0), (0.26 * k, 0.0), (0.27 * k, 0.05 * k), (0.16 * k, 0.10 * k), (0.0, 0.10 * k)], at, UP, 8, fer[1])
    for i in range(6):
        a = i * math.pi / 3
        d = np.array((math.sin(a), 0, math.cos(a)))
        tube(b, fer[0], [at + d * 0.24 * k + UP * 0.04 * k, at + d * 0.27 * k + UP * 0.45 * k, at + d * 0.20 * k + UP * 0.85 * k, at + UP * 1.05 * k], 0.013 * k, 5, tint=fer[1])
    b.lights.append([*(at + UP * 0.5 * k), 'dcecff', 15.0, force, 0.35])
    b.halos.append([*(at + UP * 0.45 * k), 'cfe4ff', 2.6 * k])
    return b


def soleil(b, at, n, r, mat='laiton', tint=OR, rayons=12, fil=0.045):
    """Un soleil doré au bout d'une flèche : un disque bombé dans son anneau, des rayons longs et courts tour à tour. n : vers qui il regarde."""
    at, n = np.asarray(at, float), unit(n)
    e = unit(np.cross(UP, n))
    for sg in (1, -1):
        tournage(b, mat, [(0.0, 0.10 * r), (0.26 * r, 0.075 * r), (0.40 * r, 0.02 * r), (0.42 * r, 0.0)][::-1], at, n * sg, 18, tint)
    anneau(b, mat, at, n, 0.62 * r, fil * r * 1.2, tint, 28, 7)
    for i in range(rayons):
        a = i * 2 * math.pi / rayons
        d = e * math.sin(a) + UP * math.cos(a)
        s = np.cross(n, d)
        l = 1.0 if i % 2 == 0 else 0.84
        for sg in (1, -1):
            q = np.array((at + d * r * 0.40 + s * r * 0.075, at + d * r * 0.40 - s * r * 0.075, at + d * r * l, at + d * r * 0.55 + n * sg * r * 0.05))
            b.add(mat, q, oriente(q, ((0, 1, 3), (1, 2, 3), (2, 0, 3)), n * sg), np.stack([q @ e, q[:, 1]], 1) * 0.6, tint, np.broadcast_to(n * sg, q.shape))
    return b


# --- Beffrois -----------------------------------------------------------------------------------------------------------------------

SILHOUETTES.update(baleine=[(-0.50, 0.30), (-0.44, 0.20), (-0.36, 0.17), (-0.34, 0.28), (-0.29, 0.31), (-0.27, 0.19), (-0.20, 0.17), (0.05, 0.27), (0.25, 0.30), (0.42, 0.25), (0.50, 0.14), (0.49, 0.06), (0.36, 0.07), (0.24, 0.03),
                            (0.17, -0.09), (0.08, -0.06), (0.12, 0.04), (-0.05, 0.03), (-0.24, 0.08), (-0.38, 0.09), (-0.46, 0.10), (-0.56, 0.22)])


def mur_vers(centre, angle, apo, large, haut, pente=0.0, base=0.0):
    """Un mur tourné vers cet angle (0 devant, 90 à droite), à « apo » du centre : le pan d'une tour à huit côtés, ou d'une tour carrée."""
    a = math.radians(angle)
    n, d = np.array((math.sin(a), 0, math.cos(a))), np.array((math.cos(a), 0, -math.sin(a)))
    m = np.array((centre[0], base, centre[1])) + n * apo
    return Mur(m - d * large / 2, m + d * large / 2, haut, pente)


def nef(rng, k=1.0, coque=('bois', [(0.80, 0.80, 0.76)] * 2 + [(0.44, 0.60, 0.62)] * 4), voile=('laine', (0.95, 0.94, 0.88)), bois=('bois', (0.62, 0.54, 0.46)), mats=2):
    """Un petit navire votif, sa quille à l'origine, sa proue vers +x : longueur k."""
    o = Bag()

    def S(t, f):
        t, f = np.broadcast_arrays(np.asarray(t, float), np.asarray(f, float))
        a = f * np.pi / 2
        l = 0.150 * np.clip(np.sin(np.clip(t * 1.06, 0, 1) * np.pi) ** 0.55 * (1 - 0.30 * t) + 0.45 * np.clip(t - 0.75, 0, 1), 0.004, 1)
        h = 0.215 + 0.14 * (2 * t - 0.9) ** 2
        return np.stack([0.46 - 0.92 * t + 0.10 * (1 - f) * (1 - t) ** 3, h * (1 - np.sin(a) ** 1.2) + 0.015, l * np.cos(a) ** 0.62], -1)
    bordage(o, coque[0], S, len(coque[1]), coque[1], rng, 20, 0.006, 0.6, np.asarray(teinte(bois[1])) * 0.7, 0.05)
    t = np.linspace(0, 1, 20)
    for sg in (-1, 1):
        poutre(o, bois[0], S(t, np.zeros(20)) * (1, 1, sg), None, 0.018, 0.016, UP, bois[1], 0.003)
    tube(o, bois[0], [S(0.0, f)[0:3] * (1, 1, 0) for f in np.linspace(0, 1, 7)], 0.014, 6, tint=bois[1])
    quad(o, bois[0], *[np.array(q) for q in ((0.36, 0.20, 0.05), (0.36, 0.20, -0.05), (-0.42, 0.23, -0.09), (-0.42, 0.23, 0.09))][::-1], bois[1], two=True)
    for x, h in ((0.02, 0.92), (-0.26, 0.70), (0.26, 0.64))[:mats]:
        tube(o, bois[0], [(x, 0.05, 0), (x, h, 0)], (0.013, 0.007), 7, tint=bois[1])
        y0, y1 = h * 0.44, h * 0.90
        tube(o, bois[0], [(x, y1, -0.19), (x, y1, 0.19)], 0.007, 5, tint=bois[1])
        u, w = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(0, 1, 7), indexing='ij')
        P = np.stack([x + 0.10 * np.sin(np.pi * np.clip(w * 0.85 + 0.05, 0, 1)) * (1 - 0.5 * u ** 2) + 0.01, y1 - w * (y1 - y0), u * (0.175 + 0.03 * w)], -1)
        toile(o, P, voile[0], voile[1])
        a = np.array(((x, h, 0), (x - 0.16, h - 0.015, 0.012), (x, h - 0.075, 0)))
        o.add('laine', a, ((0, 1, 2), (0, 2, 1)), a[:, :2] * 3, GARANCE)
        for sg in (-1, 1):
            for q in (-0.13, 0.13):
                tube(o, 'forge', [(x, h * 0.92, 0), (x + q, 0.23, sg * 0.10)], 0.0022, 4, tint=FER)
    tube(o, bois[0], [(0.44, 0.33, 0), (0.70, 0.45, 0)], (0.012, 0.006), 6, tint=bois[1])
    q = np.array(((0.68, 0.44, 0.0), (0.05, 0.80, 0.0), (0.34, 0.36, 0.05)))
    o.add(voile[0], q, ((0, 1, 2), (0, 2, 1)), q[:, :2] * 2, voile[1])
    r = Bag()
    return r.merge(o, scale=k)


PAVOIS = (((0.72, 0.20, 0.16), (0.95, 0.95, 0.90)), ((0.16, 0.30, 0.46), (0.95, 0.95, 0.90)), ((0.90, 0.70, 0.26), (0.16, 0.30, 0.46)), ((0.95, 0.95, 0.90), (0.72, 0.20, 0.16)), ((0.30, 0.56, 0.56), (0.92, 0.76, 0.34)))


def pavois(b, a, z, rng, n=9, mou=0.5, k=0.34, couleurs=PAVOIS):
    """Une ligne de pavillons de signaux entre deux points : chacun à deux couleurs, coupé, barré, écartelé ou à disque."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    t = np.linspace(0, 1, 4 * n + 1)
    P = a + (z - a) * t[:, None] - UP * (mou * 4 * t * (1 - t))[:, None]
    cord(b, P, 0.011, 5, 0.85)
    cote = unit(np.cross(z - a, UP))
    for i in range(n):
        p, q = P[4 * i + 1], P[4 * i + 4]
        d = unit(q - p) * min(k * 1.15, np.linalg.norm(q - p) * 0.92)
        c0, c1 = couleurs[int(rng.integers(len(couleurs)))]
        genre = int(rng.integers(4))
        u, v = np.meshgrid(np.linspace(0, 1, 7), np.linspace(0, 1, 7), indexing='ij')
        ph = rng.uniform(0, 6.28)
        pointe = 1 - 0.55 * u if i % 3 == 2 else 1.0
        G = p + u[..., None] * d - UP * (v * pointe * k)[..., None] + cote * ((0.055 * np.sin(4.5 * u + 3 * v + ph) + 0.03) * v ** 0.7)[..., None]
        m = {0: u > 0.5, 1: np.abs(v - 0.5) < 0.18, 2: (u + v) > 1.0, 3: (u - 0.5) ** 2 + (v - 0.5) ** 2 < 0.075}[genre][..., None]
        C = np.where(m, np.asarray(c1), np.asarray(c0))
        N = np.broadcast_to(cote, G.shape)
        uv = np.stack([u * k, v * k], -1) / np.asarray(TILE['laine'])
        grid(b, 'laine', G, uv, C, N, False)
        grid(b, 'laine', G - cote * 0.004, uv, C * 0.92, -N, True)
    return b


def jaquemart(rng, cote=1, champ=GARANCE, k=1.0):
    """Un sonneur de bois et de laiton, son marteau levé, tourné vers +x : il frappe la cloche à chaque heure."""
    o = Bag()
    c = np.asarray(champ)
    for z in (-0.10, 0.10):
        tournage(o, 'chene', [(0.075, 0.0), (0.085, 0.06), (0.060, 0.12), (0.075, 0.42), (0.085, 0.58)], (0.0, 0, z), UP, 9, NOIR)
    tournage(o, 'brocart', [(0.25, 0.46), (0.23, 0.60), (0.17, 0.80), (0.155, 0.90)], (0, 0, 0), UP, 16, c)
    tournage(o, 'acier', [(0.165, 0.88), (0.20, 1.02), (0.215, 1.16), (0.17, 1.28), (0.07, 1.33)], (0, 0, 0), UP, 16, (0.72, 0.73, 0.76))
    tournage(o, 'laiton', [(0.175, 0.87), (0.185, 0.90), (0.172, 0.93)], (0, 0, 0), UP, 16, OR)
    boule(o, 'chene', (0.01, 1.42, 0), 0.105, (0.98, 0.80, 0.66), 12, 8, 1.15)
    casque(o, (0, 1.44, 0), 90, 1.0)
    for sg in (-1, 1):
        ep = np.array((0, 1.20, sg * 0.21))
        co = ep + (0.16, 0.02 if sg == cote else -0.05, sg * 0.10)
        ma = co + (0.22, 0.20 if sg == cote else 0.17, -sg * 0.13)
        tube(o, 'laine', [ep, co, ma], (0.062, 0.055, 0.042), 9, tint=c * 1.05)
        boule(o, 'chene', ma, 0.045, (0.98, 0.80, 0.66), 8, 5)
        boule(o, 'laiton', ep, 0.082, OR, 10, 6)
    h0, h1 = np.array((0.33, 1.28, -0.02)), np.array((0.60, 1.86, 0.0))
    tube(o, 'chene', [h0 - (0.10, 0.20, 0), h1], 0.020, 7, tint=MIEL)
    d = unit(np.cross(h1 - h0, Z))
    tournage(o, 'laiton', [(0.0, -0.15), (0.075, -0.15), (0.085, -0.10), (0.060, 0.0), (0.085, 0.10), (0.075, 0.15), (0.0, 0.15)], h1, d, 12, OR)
    r = Bag()
    return r.merge(o, scale=k)
