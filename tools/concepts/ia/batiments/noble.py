"""Ce qui fait les grandes maisons, les églises et le château : tours rondes et leurs toits en poivrière, flèches à pans, colonnes,
balustrades, corniches, oriels, bannières, marches, arbustes taillés. Suite de batir.py : mêmes murs (s, y, n), mêmes unités.
"""
from batir import *  # noqa: F401,F403
from batir import Ch, _partager, de_loin  # noqa: F401


# --- Toits ronds et flèches ------------------------------------------------------------------------------------------------

_BAS = {'droit': ((0, 0), (1, 0)), 'pointu': ((0, 0.42), (0.5, 0), (1, 0.42)), 'ecaille': ((0, 0.46), (0.14, 0.17), (0.36, 0.0), (0.64, 0.0), (0.86, 0.17), (1, 0.46))}


def toit_rond(b, centre, profil, rng, mat='ardoise', tint=ARDOISE, rang=0.22, large=0.20, epais=0.014, recouvre=1.45, forme='ecaille', spread=0.075, hue=0.012, mousse=0.0, vert=(0.70, 0.76, 0.56),
              mur=None, dessous=('chene', FUME), a0=0.0, a1=360.0, dessin=None):
    """Un toit en poivrière, couvert pièce à pièce : profil [(rayon, hauteur)…] de l'égout à la pointe ; un point de plus près du pied fait la doucine.
    mur : le rayon du mur dessous (on voit alors l'envers du toit) ; dessin(angle, longueur, teinte) : un motif de couleurs."""
    P_ = np.asarray(profil, float)
    if len(P_) > 2:                                                                                               # la doucine, lissée
        P_ = Ch.spline(np.stack([P_[:, 0], P_[:, 1], 0 * P_[:, 0]], 1), 24)[:, :2]
        P_[:, 0] = np.maximum(P_[:, 0], 0.004)
    L_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))])
    L = L_[-1]
    rangs = max(2, int(round(L / rang)))
    ici = lambda s: (np.interp(s, L_, P_[:, 0]), np.interp(s, L_, P_[:, 1]))
    bas = np.array(_BAS[forme])
    k = len(bas)
    cx, cz = centre
    f = np.array([(0, i, i + 1) for i in range(1, k + 1)] + [(k + 2 + i, k + 2 + i + 1, i + 1) for i in range(k - 1)] + [(k + 2 + i, i + 1, i) for i in range(k - 1)])
    A0, tour = math.radians(a0), math.radians(a1 - a0)
    V_, N_, U_, C_ = [], [], [], []
    for i in range(rangs):
        s0, s1 = i * L / rangs, min((i + recouvre) * L / rangs, L)
        r0 = float(ici(s0)[0])
        n = max(5, int(round(tour * r0 / large)))
        a = A0 + (np.arange(n) + 0.5 * (i % 2) + rng.uniform(-0.10, 0.10, n)) * tour / n
        w = tour / n * 0.985
        x = np.concatenate([bas[:, 0], [1, 0], bas[:, 0]])
        s = np.concatenate([s0 + bas[:, 1] * 0.55 * L / rangs, [s1, s1], s0 + bas[:, 1] * 0.55 * L / rangs])
        s = np.clip(s[None] + rng.uniform(-1, 1, (n, 1)) * 0.05 * L / rangs * (np.arange(len(x)) % (k + 2) < k), 0, L)
        q = a[:, None] + (x[None] - 0.5) * w
        r, y = ici(s)
        e = 0.02
        dr, dy = (ici(np.minimum(s + e, L))[0] - ici(np.maximum(s - e, 0))[0]), (ici(np.minimum(s + e, L))[1] - ici(np.maximum(s - e, 0))[1])
        g = np.maximum(np.hypot(dr, dy), 1e-9)
        no = np.stack([np.sin(q) * dy / g, -dr / g, np.cos(q) * dy / g], -1)
        lift = np.concatenate([np.full(k, 1.0), [0.0, 0.0], np.full(k, 0.0)])[None] * epais * rng.uniform(0.9, 1.35, (n, 1)) + 0.002
        V_.append((np.stack([np.sin(q) * r + cx, y, np.cos(q) * r + cz], -1) + no * lift[..., None]).reshape(-1, 3))
        mid = np.repeat(no[:, k // 2][:, None], len(x), 1)
        N_.append(unit(0.65 * no + 0.35 * mid).reshape(-1, 3))
        U_.append((np.stack([s, (x[None] - 0.5) * w * r0 + rng.random((n, 1))], -1) / np.asarray(TILE[mat]) + rng.random((n, 1, 2))).reshape(-1, 2))
        c = np.array([tints(rng, tint, spread, hue) for _ in range(n)])
        if dessin:
            c = np.array([dessin(a_, s0, c_) for a_, c_ in zip(a, c)])
        if mousse:
            m = np.clip((wave(np.stack([np.sin(a) * r0, np.full(n, s0), np.cos(a) * r0], 1), 1.4, 5) * 0.5 + 0.5 + 0.25 * (1 - s0 / L) - (1 - mousse * 0.9)) * 2.6 + rng.normal(0, 0.16, n), 0, 0.85)[:, None]
            c = c * ((1 - m) + m * np.asarray(vert))
        ton = np.concatenate([np.ones(k), [0.72, 0.72], np.full(k, 0.55)])
        C_.append((c[:, None] * ton[None, :, None]).reshape(-1, 3))
    v = np.concatenate(V_)
    m = len(v) // (2 * k + 2)
    F = (f[None] + (np.arange(m) * (2 * k + 2))[:, None, None]).reshape(-1, 3)
    pieces = Bag()
    pieces.add(mat, v, F, np.concatenate(U_), np.clip(np.concatenate(C_), 0, 1), np.concatenate(N_))

    def cone(sac, teinte_, uni=UNIS.get(mat, 'bardage')):
        s, q = np.linspace(0, L, 6), A0 + np.linspace(0, tour, 13)
        r, y = ici(s)
        Q = np.stack([np.stack([np.sin(t) * r + cx, y, np.cos(t) * r + cz], -1) for t in q], 0)
        no = np.stack([np.stack([np.sin(t) * np.ones(6), np.full(6, 0.4), np.cos(t) * np.ones(6)], -1) for t in q], 0)
        uv = np.stack(np.broadcast_arrays((q * P_[0, 0])[:, None], -s[None]), -1) / np.asarray(TILE[uni])
        grid(sac, uni, Q, uv, np.broadcast_to(teinte_, Q.shape), unit(no), False)
    de_loin.a_plat(b, pieces, UNIS.get(mat, 'bardage'), cone)
    s_, a_ = np.linspace(0, L, 9), A0 + np.linspace(0, tour, 25)                                                  # dessous, un cône sombre bouche les jours
    r_, y_ = ici(s_)
    r_ = np.maximum(r_ - 0.6 * epais - 0.004, 0.002)
    P = np.stack([np.stack([np.sin(q) * r_ + cx, y_, np.cos(q) * r_ + cz], -1) for q in a_], 0)
    no = np.stack([np.stack([np.sin(q) * np.ones(9), np.full(9, 0.4), np.cos(q) * np.ones(9)], -1) for q in a_], 0)
    de_loin.ajoute(b, grid(Bag(), mat, P, P[..., :2] / np.asarray(TILE[mat]), np.broadcast_to(teinte(tint) * 0.38, P.shape), unit(no), False), de_loin.PRES)
    if mur is not None:                                                                                           # l'envers : un anneau de planches entre le mur et l'égout
        r1, y1 = P_[0]
        a = np.linspace(A0, A0 + tour, max(9, int(tour * r1 / 0.35)))
        y_ = np.interp(mur, P_[::-1, 0], P_[::-1, 1]) - 0.03
        Q = np.stack([np.stack([np.sin(a) * q + cx, np.full(len(a), h), np.cos(a) * q + cz], 1) for q, h in ((r1 * 0.995, y1 - 0.005), (mur - 0.02, y_))], 1)
        no = np.array((0, -1.0, 0))
        uv = np.stack([np.stack([a * r1, 0 * a], 1), np.stack([a * r1, 0 * a + r1 - mur], 1)], 1) / TILE[dessous[0]]
        grid(b, dessous[0], Q, uv, np.broadcast_to(np.asarray(teinte(dessous[1])) * 0.62, Q.shape), np.broadcast_to(no, Q.shape), False)
        grid(b, dessous[0], Q, uv, np.broadcast_to(np.asarray(teinte(dessous[1])) * 0.62, Q.shape), np.broadcast_to(no, Q.shape), True)
    return b


def fleche(b, centre, demi, y0, y1, rng, cotes=4, cap=0.0, coyau=(0.16, 0.32), mat='ardoise', tint=ARDOISE, rang=0.24, large=0.22, epais=0.014, forme='droit', mousse=0.0, spread=0.075, arete=('forge', (0.40, 0.42, 0.46), 0.035),
           dessous=('chene', FUME), mur=None):
    """Une flèche à pans (quatre, six, huit) couverte pièce à pièce. demi : de l'axe au milieu d'un pan, à l'égout ; coyau : (part de la hauteur, part du rayon)
    où la pente se casse ; arete : ce qui couvre les angles."""
    cx, cz = centre
    k = 1 / math.cos(math.pi / cotes)
    coin = lambda i, q, y: np.array((cx + math.sin(math.radians(cap) + (i + 0.5) * 2 * math.pi / cotes) * q * k, y, cz + math.cos(math.radians(cap) + (i + 0.5) * 2 * math.pi / cotes) * q * k))
    prof = [(demi, y0)]
    if coyau:
        prof.append((demi * (1 - coyau[1]), y0 + (y1 - y0) * coyau[0]))
    prof.append((0.012, y1))
    for i in range(cotes):
        for (q0, h0), (q1, h1) in zip(prof[:-1], prof[1:]):
            e0, e1, f0, f1 = coin(i - 1, q0, h0), coin(i, q0, h0), coin(i - 1, q1, h1), coin(i, q1, h1)
            n = max(2, int(round(np.linalg.norm((f0 + f1 - e0 - e1) / 2) / rang)))
            bardeaux(b, (f0, f1), (e0, e1), n, mat, tint, rng, large, epais, 1.45, forme, 0.4, spread, 0.012, mousse, (0.70, 0.76, 0.56))
        tube(b, arete[0], [coin(i, q, h) for q, h in prof], arete[2], 6, tint=arete[1])
        if mur is not None:
            a, z = coin(i - 1, demi, y0 - 0.01), coin(i, demi, y0 - 0.01)
            q0, q1 = coin(i - 1, mur, y0 + 0.02), coin(i, mur, y0 + 0.02)
            quad(b, dessous[0], a, q0, q1, z, np.asarray(teinte(dessous[1])) * 0.62, two=True)
    return np.array((cx, y1, cz))


def culot(b, centre, r, y0, y1, rng, mat='taille', tint=CALCAIRE, rangs=5, pointe=0.12, cotes=30, a0=0.0, a1=360.0):
    """Le cul-de-lampe d'une tourelle : des assises rondes, chacune un peu plus large que celle d'en dessous."""
    h = (y1 - y0) / rangs
    for i in range(rangs):
        t0, t1 = (i / rangs) ** 0.75, ((i + 1) / rangs) ** 0.75
        r0, r1 = pointe + (r - pointe) * t0, pointe + (r - pointe) * t1
        y = y0 + i * h
        m = MurRond(centre, 1.0, h, a0, a1, base=y)
        prof = [(r0, 0.0), (r1 - 0.05, h * 0.42), (r1, h * 0.55), (r1, h * 0.94), (r1 - 0.012, h)]
        a = np.linspace(0, m.long, cotes + 1)
        P = np.stack([m.at(a, np.full(len(a), q), np.full(len(a), rr - 1.0)) for rr, q in prof], 1)
        n2 = np.array([unit((prof[min(j + 1, 4)][1] - prof[max(j - 1, 0)][1], -(prof[min(j + 1, 4)][0] - prof[max(j - 1, 0)][0]))) for j in range(5)])
        o = m.dn(a)[1]
        N = o[:, None] * n2[None, :, :1] + UP * n2[None, :, 1:]
        s = np.array([0, 0.3, 0.42, 0.7, 0.8]) * h
        uv = np.stack(np.broadcast_arrays((a * r1)[:, None], -(y + s)[None]), -1) / np.asarray(TILE[mat]) + rng.random(2)
        c = tints(rng, tint, 0.05, 0.01) * np.array((0.55, 0.80, 1.0, 1.0, 0.95))[None, :, None] * np.ones(P.shape)
        grid(b, mat, P, uv, np.clip(c, 0, 1), N, True)
    return b


# --- Moulures ----------------------------------------------------------------------------------------------------------------

PROFILS = {'bandeau': ((0, 0), (0.55, 0.0), (1.0, 0.22), (1.0, 0.62), (0.80, 0.70), (0.80, 1.0), (0, 1.0)),                      # (part de la saillie, part de la hauteur)
           'corniche': ((0, 0), (0.18, 0.0), (0.22, 0.20), (0.45, 0.34), (0.55, 0.52), (0.92, 0.60), (1.0, 0.70), (1.0, 0.94), (0.96, 1.0), (0, 1.0)),
           'tore': ((0, 0), (0.6, 0.02), (0.92, 0.22), (1.0, 0.5), (0.92, 0.78), (0.6, 0.98), (0, 1.0)),
           'larmier': ((0, 0), (0.70, 0.0), (1.0, 0.18), (1.0, 0.45), (0, 1.0))}


def moulure(b, m, y, haut, saillie, rng, profil='bandeau', mat='taille', tint=CALCAIRE, s0=0.0, s1=None, n=0.0, coins=(True, True), pas=0.9, spread=0.04):
    """Une moulure le long d'un mur (droit ou rond), en pierres d'environ « pas » ; coins : elle tourne l'angle du mur (le bout est prolongé de sa saillie)."""
    s1 = m.long if s1 is None else s1
    P2 = np.array(PROFILS[profil]) * (saillie, haut)
    rond = isinstance(m, MurRond)
    a, z = s0, s1
    N = max(1, int(round((z - a) / pas)))
    cut = np.linspace(a, z, N + 1)
    d2 = np.diff(P2, axis=0)
    n2 = np.stack([d2[:, 1], -d2[:, 0]], 1) / np.maximum(np.linalg.norm(d2, axis=1, keepdims=True), 1e-9)                         # dehors de chaque facette : (dehors, haut)
    for i in range(N):
        c = tints(rng, tint, spread, 0.008)
        q = np.linspace(cut[i], cut[i + 1], max(2, int((cut[i + 1] - cut[i]) / 0.3) + 1) if rond else 2)
        o = rng.random(2)
        for j in range(len(P2) - 1):
            (e0, h0), (e1, h1) = P2[j], P2[j + 1]
            k = 0.62 if n2[j, 1] < -0.5 else (1.06 if n2[j, 1] > 0.5 else 0.94)
            lo, hi = q.copy(), q.copy()
            if coins[0] and i == 0 and not rond:
                lo[0], hi[0] = q[0] - e0, q[0] - e1
            if coins[1] and i == N - 1 and not rond:
                lo[-1], hi[-1] = q[-1] + e0, q[-1] + e1
            P = np.stack([m.at(lo, np.full(len(q), y + h0), np.full(len(q), n + e0)), m.at(hi, np.full(len(q), y + h1), np.full(len(q), n + e1))], 1)
            nn = np.repeat((m.dn(q)[1] * n2[j, 0] + UP * n2[j, 1])[:, None], 2, 1)
            uv = np.stack([np.stack([q, np.full(len(q), -(h0 + e0))], 1), np.stack([q, np.full(len(q), -(h1 + abs(e1 - e0) + e0))], 1)], 1) / np.asarray(TILE[mat]) + o
            grid(b, mat, P, uv, np.broadcast_to(np.clip(c * k, 0, 1), P.shape), nn, True)
    return b


def modillons(b, m, y, haut, saillie, rng, pas=0.55, large=0.16, mat='taille', tint=CALCAIRE, n=0.0, bord=0.20, s0=0.0, s1=None):
    """Les petits corbeaux de pierre sous une corniche."""
    s1 = m.long if s1 is None else s1
    k = max(2, int(round((s1 - s0 - 2 * bord) / pas)))
    sec = np.array([(0, 0), (0.30, 0.10), (0.62, 0.36), (0.90, 0.62), (1.0, 0.72), (1.0, 1.0), (0, 1.0)]) * (saillie, haut)
    for s in np.linspace(s0 + bord, s1 - bord, k + 1):
        d, o = (q[0] for q in m.dn(np.array((s,))))
        P = m.at(np.array((s,)), y, n)[0] + o * sec[:, :1] + UP * sec[:, 1:]
        c = tints(rng, tint, 0.05, 0.01)
        V_, F_, U_, N_ = [], [], [], []
        for sg in (-1, 1):
            i0 = len(V_)
            V_ += list(P + d * sg * large / 2)
            U_ += list(sec / np.asarray(TILE[mat]) + 0.3)
            N_ += [d * sg] * len(sec)
            F_ += [((i0, i0 + i, i0 + i + 1) if sg > 0 else (i0, i0 + i + 1, i0 + i)) for i in range(1, len(sec) - 1)]
        b.add(mat, np.array(V_), F_, np.array(U_), c * 0.86, np.array(N_))
        for i in range(len(sec) - 2):
            q0, q1 = P[i], P[i + 1]
            nn = unit(o * (sec[i + 1, 1] - sec[i, 1]) - UP * (sec[i + 1, 0] - sec[i, 0]))
            q = np.array((q0 - d * large / 2, q0 + d * large / 2, q1 + d * large / 2, q1 - d * large / 2))
            b.add(mat, q, ((0, 1, 2), (0, 2, 3)), np.array(((0, 0), (large, 0), (large, 0.1), (0, 0.1))) / np.asarray(TILE[mat]) + rng.random(2), c * (0.70 if nn[1] < -0.3 else 1.0), np.broadcast_to(nn, (4, 3)))
    return b


def colonne(b, at, haut, r, rng, mat='taille', tint=CALCAIRE, cotes=16, socle=0.0, chapiteau='simple', galbe=0.05, bague=None):
    """Une colonne : son socle carré, sa base, son fût un peu galbé, son chapiteau et son tailloir. chapiteau : « simple » ou « feuilles »."""
    at = np.asarray(at, float)
    y = 0.0
    if socle:
        block(b, mat, at + UP * socle / 2, (r * 2.9, socle, r * 2.9), tints(rng, tint, 0.04, 0.008), None, 0.02, 0.003, rng, 0.2)
        y = socle
    c = tints(rng, tint, 0.04, 0.008)
    block(b, mat, at + UP * (y + r * 0.18), (r * 2.7, r * 0.36, r * 2.7), c, None, 0.012, 0.002, rng, 0.2)
    hb, hc = r * 0.95, r * (1.5 if chapiteau == 'simple' else 1.9)
    y1 = haut - r * 0.36 - hc
    tournage(b, mat, [(r * 1.28, y + r * 0.36), (r * 1.34, y + r * 0.46), (r * 1.28, y + r * 0.58), (r * 1.10, y + r * 0.66), (r * 1.12, y + r * 0.76), (r * 1.16, y + r * 0.82), (r * 1.08, y + hb)], at, UP, cotes, np.clip(c * 1.02, 0, 1))
    tt = np.linspace(0, 1, 7)
    tournage(b, mat, [(r * (1 + galbe * math.sin(math.pi * min(q * 1.2, 1)) - 0.12 * q), y + hb + (y1 - y - hb) * q) for q in tt], at, UP, cotes, tints(rng, tint, 0.04, 0.008))
    rh = r * 0.88
    tournage(b, mat, [(rh, y1), (rh * 1.16, y1 + r * 0.07), (rh * 1.16, y1 + r * 0.16), (rh * 1.0, y1 + r * 0.22), (rh * 1.06, y1 + hc * 0.45), (rh * 1.28, y1 + hc * 0.80), (rh * 1.42, y1 + hc)], at, UP, cotes, np.clip(c * 1.03, 0, 1))
    block(b, mat, at + UP * (haut - r * 0.18), (r * 2.9, r * 0.36, r * 2.9), np.clip(c * 1.05, 0, 1), None, 0.012, 0.002, rng, 0.2)
    if chapiteau == 'feuilles':
        for rang_, (h_, ec) in enumerate(((0.55, 1.05), (0.92, 1.35))):
            for i in range(8):
                a = (i + 0.5 * rang_) * math.pi / 4
                o = np.array((math.sin(a), 0, math.cos(a)))
                pts = [at + UP * (y1 + r * 0.2) + o * rh * 1.02, at + UP * (y1 + hc * h_ * 0.7) + o * rh * 1.12, at + UP * (y1 + hc * h_) + o * rh * ec, at + UP * (y1 + hc * h_ * 0.92) + o * rh * (ec + 0.16)]
                tube(b, mat, Ch.spline(np.array(pts), 7), np.array((0.9, 1.1, 1.0, 0.8, 0.7, 0.55, 0.3)) * r * 0.26, 5, tint=np.clip(c * 1.06, 0, 1), flat=0.45, up=o)
    if bague:
        for q in bague:
            tournage(b, 'laiton', [(r * 1.03, y + (y1 - y) * q - 0.02), (r * 1.10, y + (y1 - y) * q), (r * 1.03, y + (y1 - y) * q + 0.02)], at, UP, cotes, OR)
    return b


def balustrade(b, pts, haut, rng, mat='taille', tint=CALCAIRE, sorte='balustre', pas=0.24, r=0.055, des=True, cotes=8):
    """Une balustrade de pierre (« balustre »), de planches découpées (« bois ») ou de fer (« fer ») le long de points au sol."""
    pts = np.asarray(pts, float)
    fer = sorte == 'fer'
    for a, z in zip(pts[:-1], pts[1:]):
        L = np.linalg.norm(z - a)
        d = (z - a) / L
        o = unit(np.cross(d, UP))
        g = 0.10 if des else 0.0
        if fer:
            planche(b, 'forge', a + UP * haut, z + UP * haut, 0.045, 0.018, UP, tint, 0.004)
            planche(b, 'forge', a + UP * 0.07, z + UP * 0.07, 0.030, 0.014, UP, tint, 0.003)
        else:
            poutre(b, mat, a + UP * (haut - 0.045), z + UP * (haut - 0.045), 0.20, 0.09, UP, tints(rng, tint, 0.04), 0.018, rng)
            poutre(b, mat, a + UP * 0.05, z + UP * 0.05, 0.18, 0.10, UP, tints(rng, np.asarray(teinte(tint)) * 0.95, 0.04), 0.014, rng)
        n = max(1, int(round((L - 2 * g) / pas)))
        h0, h1 = (0.07, haut) if fer else (0.10, haut - 0.09)
        for i in range(n):
            q = a + d * (g + (L - 2 * g) * (i + 0.5) / n)
            c = tints(rng, tint, 0.04, 0.008)
            if sorte == 'balustre':
                H = h1 - h0
                tournage(b, mat, [(r * x, h0 + H * y) for x, y in ((0.85, 0), (0.85, 0.07), (0.55, 0.12), (0.95, 0.28), (1.0, 0.38), (0.78, 0.55), (0.50, 0.78), (0.72, 0.88), (0.85, 0.93), (0.85, 1.0))], q, UP, cotes, c)
            elif sorte == 'bois':
                for w, y0, y1 in ((0.13, h0, h0 + (h1 - h0) * 0.36), (0.07, h0 + (h1 - h0) * 0.36, h0 + (h1 - h0) * 0.50), (0.13, h0 + (h1 - h0) * 0.50, h1)):
                    planche(b, mat, q + UP * y0, q + UP * y1, w, 0.035, o, c, 0.006, rng)
            else:
                tube(b, 'forge', [q + UP * h0, q + UP * h1], 0.010, 5, tint=tint)
                if i % 2 == 0:
                    anneau(b, 'forge', q + UP * (h1 - 0.075), o, 0.055, 0.007, tint, 12, 4)
    if des:
        for q in pts:
            if fer:
                tube(b, 'forge', [q, q + UP * (haut + 0.06)], 0.020, 7, tint=tint)
                boule(b, 'forge', q + UP * (haut + 0.09), 0.036, tint, 9, 5)
            else:
                block(b, mat, q + UP * (haut + 0.02) / 2, (0.24, haut + 0.02, 0.24), tints(rng, tint, 0.04, 0.008), None, 0.015, 0.003, rng, 0.2)
                block(b, mat, q + UP * (haut + 0.05), (0.30, 0.07, 0.30), tints(rng, tint, 0.04, 0.008), None, 0.018, 0.003, rng, 0.2)
    return b


def pinacle(b, at, haut, r, rng, mat='taille', tint=CALCAIRE, boule_=None):
    """Un petit pinacle : un dé, une pyramide et sa boule (de pierre, ou « or »)."""
    at = np.asarray(at, float)
    c = tints(rng, tint, 0.04, 0.008)
    block(b, mat, at + UP * haut * 0.13, (r * 2, haut * 0.26, r * 2), c, None, 0.015, 0.003, rng, 0.2)
    block(b, mat, at + UP * haut * 0.29, (r * 2.5, haut * 0.07, r * 2.5), np.clip(c * 1.05, 0, 1), None, 0.012, 0.003, rng, 0.2)
    tournage(b, mat, [(r * 1.25, haut * 0.32), (r * 0.62, haut * 0.52), (r * 0.28, haut * 0.86), (r * 0.22, haut * 0.88)], at, UP, 4, np.clip(c * 0.98, 0, 1), facettes=True)
    m, t = ('laiton', OR) if boule_ == 'or' else (mat, np.clip(c * 1.06, 0, 1))
    boule(b, m, at + UP * haut * 0.93, r * 0.52, t, 10, 6)
    return b


# --- Oriels et bannières ----------------------------------------------------------------------------------------------------------

def oriel(b, vb, t, m, s, y0, y1, rng, w=1.70, d=0.60, biais=0.42, baie=(1.0, 1.04), allege=0.66, mur_=('crepi', CREME), bois=('chene', FUME), cotes=(0.42, None), plomb='losanges', couverture=None, dessous='pierre', pierre=CALCAIRE, toit=0.55, meneaux=(1, 0), avant=None):
    """Une fenêtre en saillie : son pied sculpté, son allège, trois baies vitrées, son petit toit. s : son milieu sur le mur ; y0 : le bas de l'allège ;
    baie : la fenêtre de devant (celle du jeu), posée à y0 + allege ; avant(b, mur) : ce qui orne chacune des trois faces (rang 0, 1, 2)."""
    A, B_, C, D = m.at(s - w / 2 - biais, y0, 0.0), m.at(s - w / 2, y0, d), m.at(s + w / 2, y0, d), m.at(s + w / 2 + biais, y0, 0.0)
    H = y1 - y0
    faces = [Mur(A, B_, H), Mur(B_, C, H), Mur(C, D, H)]
    for i, f in enumerate(faces):
        bw, bh = (baie[0], baie[1]) if i == 1 else (min(cotes[0], f.long - 0.24), cotes[1] or baie[1])
        fenetre(b, f, f.long / 2, allege, bw, bh, rng, bois, 0.09, 0.09 if i == 1 else 0.07, 0.04, meneaux if i == 1 else (0, 0), 0.036, plomb, mur_=mur_, vb=vb, plomb_pas=0.14)
        crepir(b, f, mur_[1], mur_[0], rng=rng, bosse=0.0, pas=0.5, sale=0.15)
        for q, dehors in (((0.0, 0.09), 1), ((f.long, 0.09), 1)):
            piece(b, f, (q[0] + (0.055 if q[0] == 0 else -0.055), 0), (q[0] + (0.055 if q[0] == 0 else -0.055), H), 0.11, 0.12, bois[1], rng, 0.05, bois[0])
        for y in (0.06, H - 0.07):
            piece(b, f, (-0.02, y), (f.long + 0.02, y), 0.13, 0.14, bois[1], rng, 0.065, bois[0])
        if avant:
            avant(b, f, i)
    # le pied : des assises qui rentrent vers le mur
    n = 4
    P0 = np.array((A, B_, C, D))
    cen = m.at(s, y0, 0.0)
    for i in range(n):
        k0, k1 = 1.05 - 0.92 * (i / n) ** 1.25, 1.05 - 0.92 * ((i + 0.72) / n) ** 1.25
        ya, yz = -i * 0.17, -(i + 1) * 0.17
        ring = lambda k, y: cen + (P0 - cen) * k + UP * y
        r0, r1, r2 = ring(k0, ya), ring(k0, ya - 0.07), ring(k1, yz)
        mt, tn = ('taille', pierre) if dessous == 'pierre' else bois
        c = tints(rng, tn, 0.04, 0.008)
        for j in range(3):
            quad(b, mt, r1[j], r1[j + 1], r0[j + 1], r0[j], c)
            quad(b, mt, r2[j], r2[j + 1], r1[j + 1], r1[j], np.asarray(c) * 0.72)
        b.add(mt, r0, ((0, 1, 2), (0, 2, 3)), P0[:, (0, 2)] / np.asarray(TILE[mt]), np.asarray(c) * 1.05, np.broadcast_to(UP, (4, 3)))
    boule(b, 'taille' if dessous == 'pierre' else bois[0], cen + m.n * 0.10 - UP * (n * 0.17 + 0.02), 0.10, tn, 10, 6)
    # le toit : trois pans couverts, un filet de plomb aux arêtes
    cv = {'mat': 'tuile', 'tint': TERRE_CUITE, 'rang': 0.17, 'large': 0.16, 'epais': 0.014, 'forme': 'ecaille', 'mousse': 0.0, **(couverture or {})}
    o = 0.16
    E = np.array((A - m.d * o, B_ - m.d * o * 0.5 + m.n * o, C + m.d * o * 0.5 + m.n * o, D + m.d * o)) + UP * (H + 0.02)
    f0, f1 = m.at(s - w * 0.34, y1 + toit, 0.0), m.at(s + w * 0.34, y1 + toit, 0.0)
    for (e0, e1), (g0, g1) in (((E[0], E[1]), (f0, f0 + m.d * 0.01)), ((E[1], E[2]), (f0, f1)), ((E[2], E[3]), (f1 - m.d * 0.01, f1))):
        bardeaux(t, (g0, g1), (e0, e1), max(2, int(round(np.linalg.norm((g0 + g1 - e0 - e1) / 2) / cv['rang']))), cv['mat'], cv['tint'], rng, cv['large'], cv['epais'], forme=cv['forme'], mousse=cv['mousse'])
        quad(t, 'chene', e1, e0, g0, g1, np.asarray(teinte(bois[1])) * 0.55)
    for e, f in ((E[1], f0), (E[2], f1)):
        tube(t, cv['mat'], [e + UP * 0.03, f + UP * 0.03], 0.040, 6, tint=np.asarray(teinte(cv['tint'])) * 0.95)
    tube(t, 'forge', [f0 + UP * 0.03 - m.d * 0.05, f1 + UP * 0.03 + m.d * 0.05], 0.030, 6, tint=(0.46, 0.48, 0.52))
    return faces


def banniere(b, m, s, y, large, haut, rng, fam, motif, champ=GARANCE, dessin=DORE, bord=DORE, bas='pointe', avance=0.26, mat='brocart', fer=('forge', FER), pommes=('laiton', OR), taille=0.62, rayures=None, frise_=None):
    """Une bannière pendue à sa traverse devant un mur (droit). y : le haut de l'étoffe ; bas : « pointe », « queue » (d'aronde) ou « droit »."""
    nu, nv = 13, 15
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing='ij')
    pointe = {'pointe': 0.26 * large * (1 - np.abs(2 * u - 1)), 'queue': -0.30 * large * (1 - np.abs(2 * u - 1)) + 0.0, 'droit': 0 * u}[bas]
    drop = v * (haut + pointe * v ** 2)
    ph = rng.uniform(0, 6.28, 3)
    onde = v ** 0.8 * (0.045 * np.sin(5.2 * u + 2.6 * v + ph[0]) + 0.022 * np.sin(11.0 * u - 1.5 * v + ph[1])) + 0.03 * v * np.sin(2.2 * v * 2 + ph[2])
    P = m.at((s - large / 2 + u * large).ravel(), (y - drop).ravel(), (avance + onde).ravel()).reshape(nu, nv, 3)
    toile(b, P, mat, champ, rayures, ourlet=(0.011, 'laine', bord))
    sheet(b, mat, P[::-1] - m.n * 0.014, np.asarray(teinte(champ)) * 0.8)                                        # son envers, vu de côté
    # l'emblème, au tiers du haut, un galon en bas
    k = taille * large / 2
    c = min(0.42, (k + 0.16) / haut)
    uu, vv = np.meshgrid(np.linspace(0.5 - k / large, 0.5 + k / large, 9), np.linspace(c - k / haut, c + k / haut, 9), indexing='ij')
    iu, iv = uu * (nu - 1), vv * (nv - 1)
    a, e = np.clip(iu.astype(int), 0, nu - 2), np.clip(iv.astype(int), 0, nv - 2)
    fu, fv = (iu - a)[..., None], (iv - e)[..., None]
    Q = (P[a, e] * (1 - fu) + P[a + 1, e] * fu) * (1 - fv) + (P[a, e + 1] * (1 - fu) + P[a + 1, e + 1] * fu) * fv
    signe_sur(b, fam, motif, Q + m.n * 0.010, dessin)
    if frise_:
        for v0 in frise_[1]:
            j = int(v0 * (nv - 1))
            q = np.stack([P[:, j] + m.n * 0.008, P[:, j + 1] + m.n * 0.008], 1)
            frise_sur(b, fam, frise_[0], q, dessin)
    # la traverse et ses deux potences
    a0, a1 = m.at(s - large / 2 - 0.10, y + 0.03, avance), m.at(s + large / 2 + 0.10, y + 0.03, avance)
    tube(b, fer[0], [a0, a1], 0.018, 7, tint=fer[1])
    for q, sg in ((a0, -1), (a1, 1)):
        boule(b, pommes[0], q + m.d * sg * 0.03, 0.036, pommes[1], 9, 5)
    for x in (-0.32, 0.32):
        q = s + x * large
        tube(b, fer[0], [m.at(q, y + 0.16, -0.02), m.at(q, y + 0.15, avance * 0.6), m.at(q, y + 0.03, avance)], 0.012, 5, 8, tint=fer[1])
    for x in np.linspace(-0.44, 0.44, 5):
        anneau(b, fer[0], m.at(s + x * large, y + 0.022, avance), m.d, 0.026, 0.005, fer[1], 10, 4)
    return b


# --- Au sol -------------------------------------------------------------------------------------------------------------------------

def marches(b, z0, n, large, rng, mat='taille', tint=CALCAIRE, haut=0.10, pas=0.36, x=0.0, ronde=False):
    """Un petit perron devant une façade (vers +z), de n marches basses ; ronde : en demi-cercle."""
    for i in range(n):
        y = haut * (n - i) - haut / 2
        prof = pas * (i + 1)
        if ronde:
            k = max(7, int(large * 3))
            a = np.linspace(-math.pi / 2, math.pi / 2, k)
            for a0, a1 in zip(a[:-1], a[1:]):
                q = lambda r_, w: np.array((x + math.sin(w) * (large / 2 + r_), 0, z0 + math.cos(w) * r_ * 1.0 + (0 if r_ else 0)))
                poly = np.array((q(prof - pas - 0.05, a0), q(prof, a0), q(prof, a1), q(prof - pas - 0.05, a1)))
                c = tints(rng, tint, 0.05, 0.01)
                top = poly + UP * (y + haut / 2)
                b.add(mat, top, ((0, 1, 2), (0, 2, 3)), top[:, (0, 2)] / np.asarray(TILE[mat]) + rng.random(2), c, np.broadcast_to(UP, (4, 3)))
                quad(b, mat, poly[1] + UP * (y - haut / 2 - 0.04), poly[2] + UP * (y - haut / 2 - 0.04), poly[2] + UP * (y + haut / 2), poly[1] + UP * (y + haut / 2), c * 0.85)
            continue
        W = large + 2 * pas * i * 0.7
        k = max(1, int(round(W / 1.1)))
        cut = np.linspace(-W / 2, W / 2, k + 1)
        for a, z in zip(cut[:-1], cut[1:]):
            block(b, mat, (x + (a + z) / 2, y - 0.02, z0 + prof - pas / 2 - 0.03), (z - a - 0.008, haut + 0.04, pas + 0.06), tints(rng, tint, 0.05, 0.01), None, 0.018, 0.004, rng, 0.25)
    return b


def topiaire(b, at, rng, haut=1.25, r=0.34, pot=('tuile', (0.72, 0.46, 0.36)), feuille=(0.62, 0.80, 0.50), boules=1, n=170):
    """Un arbuste taillé en boule dans son pot."""
    at = np.asarray(at, float)
    tournage(b, pot[0], [(0.15, 0), (0.17, 0.03), (0.22, 0.30), (0.255, 0.36), (0.255, 0.42), (0.215, 0.42), (0.20, 0.36), (0, 0.36)], at, UP, 14, pot[1], rng)
    y = 0.36
    tube(b, 'ecorce', [at + UP * y, at + UP * (haut - r)], (0.030, 0.024), 6, tint=(0.62, 0.56, 0.50))
    for i in range(boules):
        q = r * (1 - 0.28 * i)
        c = at + UP * (haut + i * r * 1.35)
        g = rng.normal(size=(int(n * (q / r) ** 2), 3))
        g = unit(g)
        boule(b, 'lisse', c, q * 0.84, np.asarray(feuille) * 0.42, 12, 8)
        s = unit(np.cross(g, rng.normal(size=g.shape)) + 0.45 * g)
        rameaux(b, 'feuillu', c + g * q * 0.80, s, g, rng.uniform(0.16, 0.24, len(g)) * q / 0.34, rng.integers(0, 4, len(g)), np.asarray(feuille) * rng.uniform(0.80, 1.12, (len(g), 1)), g, 2, 1.0, (0.70, 1.05), 0.0, rng)
    return b


# --- Porches et appentis -------------------------------------------------------------------------------------------------------------

def pignon_avant(t, c, x, rng, demi, avance, y_egout, pente, couverture, rive=('chene', FUME), dessous=('chene', FUME), croise=0.0, frise_=None, large=0.22, chevrons=0.50):
    """Le toit d'un porche : deux pans en travers de la façade, de « avance » devant le mur jusque dans le grand toit. demi : du milieu à l'égout ;
    y_egout : la hauteur de ce bord ; croise : ses planches de rive se croisent d'autant. Rend le bout des rives (point, sens, dehors, côté) et la hauteur du faîte."""
    cx, cz = c.centre
    x += cx
    zf, zw = cz + c.D / 2 + avance, cz + c.D / 2 - 0.03
    yr, k = y_egout + pente * demi, math.hypot(1, pente)
    zb = min(zw, cz + (c.faite + 0.07 - yr) / max(c.pente, 1e-3))
    cv = {'mat': 'tuile', 'tint': TERRE_CUITE, 'rang': 0.20, 'large': 0.18, 'epais': 0.016, 'forme': 'ecaille', 'mousse': 0.0, 'spread': 0.08, **couverture}
    out = []
    for sg in (1, -1):
        up = np.array((sg * pente, 1, 0)) / k * 0.06
        f0, f1, e0, e1 = (np.array(q) + up for q in ((x, yr, zf), (x, yr, zb), (x + sg * demi, y_egout, zf), (x + sg * demi, y_egout, zw)))
        F_, E_ = ((f0, f1), (e0, e1)) if sg > 0 else ((f1, f0), (e1, e0))
        bardeaux(t, F_, E_, max(2, int(round(demi * k / cv['rang']))), cv['mat'], cv['tint'], rng, cv['large'], cv['epais'], forme=cv['forme'], mousse=cv['mousse'], spread=cv['spread'], vert=(0.70, 0.76, 0.56))
        q = np.array((f0, e0, e1, f1)) - up * 0.15
        t.add(dessous[0], q, ((0, 1, 2), (0, 2, 3)) if sg < 0 else ((0, 2, 1), (0, 3, 2)), np.array(((0, 0), (0, demi * k), (zf - zw, demi * k), (zf - zb, 0))) / np.asarray(TILE[dessous[0]]), np.asarray(teinte(dessous[1])) * 0.60)
        for z in np.arange(zf - 0.12, zw, -chevrons):
            a, e = np.array((x + sg * (demi - 0.03), y_egout + 0.03 * pente, z)), np.array((x, yr, z))
            poutre(t, dessous[0], a, e, 0.075, 0.10, up / 0.06, tints(rng, dessous[1], 0.06), 0.010, rng, sans=('dessus',))
        u = unit((-sg, pente, 0))
        a = np.array((x + sg * (demi + 0.02), y_egout - 0.02, zf + 0.02)) + up * 0.4
        z_ = np.array((x, yr, zf + 0.02)) + up * 0.4 + u * croise
        dec = Z * (0.030 if sg > 0 else -0.004) if croise else 0 * Z
        planche(t, rive[0], a + dec + Z * 0.02, z_ + dec + Z * 0.02, large, 0.045, Z, tints(rng, rive[1], 0.05), 0.010, rng)
        if frise_:
            fam, nom, ton = frise_
            i0, i1 = a + u * 0.08 + dec + Z * 0.021, z_ - u * 0.05 + dec + Z * 0.021
            frise(t, fam, nom, *((i0, i1) if sg < 0 else (i1, i0)), Z, large * 0.70, ton, retrait=0.003)
        out.append((z_ + dec, u, Z, sg))
    tube(t, cv['mat'], [(x, yr + 0.075, zf + 0.03), (x, yr + 0.075, zb - 0.1)], 0.070, 7, tint=np.asarray(teinte(cv['tint'])) * 0.92)
    return out, yr


def appentis(t, m, s0, s1, y, prof, pente, rng, couverture, bois=('chene', FUME), consoles=1.9, plein=True):
    """Un petit toit à un pan contre un mur (au-dessus des fenêtres, d'une galerie). y : la hauteur de son égout."""
    cv = {'mat': 'tuile', 'tint': TERRE_CUITE, 'rang': 0.20, 'large': 0.18, 'epais': 0.016, 'forme': 'ecaille', 'mousse': 0.0, **couverture}
    k = math.hypot(1, pente)
    n = unit(m.n * pente + UP)
    f0, f1, e0, e1 = m.at(s0, y + pente * prof, 0.0), m.at(s1, y + pente * prof, 0.0), m.at(s0, y, prof), m.at(s1, y, prof)
    bardeaux(t, (f0 + n * 0.05, f1 + n * 0.05), (e0 + n * 0.05, e1 + n * 0.05), max(2, int(round(prof * k / cv['rang']))), cv['mat'], cv['tint'], rng, cv['large'], cv['epais'], forme=cv['forme'], mousse=cv['mousse'], spread=0.08, vert=(0.70, 0.76, 0.56))
    q = np.array((e1, e0, f0, f1)) + n * 0.035
    t.add(bois[0], q, ((0, 1, 2), (0, 2, 3)), np.array(((0, 0), (s1 - s0, 0), (s1 - s0, prof * k), (0, prof * k))) / np.asarray(TILE[bois[0]]), np.asarray(teinte(bois[1])) * 0.55)
    poutre(t, bois[0], m.at(s0 - 0.04, y - 0.02, prof - 0.10), m.at(s1 + 0.04, y - 0.02, prof - 0.10), 0.12, 0.13, UP, tints(rng, bois[1], 0.05), 0.014, rng, bouts=1)
    for s in np.linspace(s0 + 0.08, s1 - 0.08, max(2, int(round((s1 - s0) / 0.55)) + 1)):
        poutre(t, bois[0], m.at(s, y + 0.02, prof + 0.05), m.at(s, y + pente * prof + 0.0, 0.0), 0.07, 0.09, n, tints(rng, bois[1], 0.06), 0.010, rng, sans=('dessus',), bouts=1)
    planche(t, bois[0], m.at(s0, y + pente * prof + 0.09, 0.02), m.at(s1, y + pente * prof + 0.09, 0.02), 0.12, 0.05, unit(m.n + UP * 0.5), tints(rng, bois[1], 0.05), 0.010, rng)
    if consoles:
        for s in np.linspace(s0 + 0.12, s1 - 0.12, max(2, int(round((s1 - s0) / consoles)) + 1)):
            console(t, m, s, y - 0.06, prof - 0.12, 0.75, rng, bois[1], bois[0], 0.12)
            poutre(t, bois[0], m.at(s, y - 0.82, 0.03), m.at(s, y + 0.02, 0.03), 0.13, 0.08, m.n, tints(rng, bois[1], 0.05), 0.012, rng)
    return t


def guirlande(b, a, z, n, mou, rng, fam=2, taille=0.62, lampes=2, corde=0.010):
    """Une corde de petites lanternes tendue entre deux points ; lampes : combien éclairent vraiment (les autres brillent)."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    t = np.linspace(0, 1, 25)
    P = a + (z - a) * t[:, None] - UP * (mou * 4 * t * (1 - t))[:, None]
    cord(b, P, corde, 5, 0.75)
    vraies = set(int(round(q)) for q in np.linspace(0, n - 1, lampes + 2)[1:-1]) if lampes else set()
    for i in range(n):
        q = (i + 0.5) / n
        p = a + (z - a) * q - UP * mou * 4 * q * (1 - q)
        b.merge(lanterne(fam, taille, rng, i in vraies), p, rng.uniform(0, 360))
    return b


# --- Granges : toit d'herbe, porte à deux battants qui glissent, porte du foin ------------------------------------------------------------

def toit_d_herbe(b, c, rng, debord=0.50, cote=0.50, epais=0.27, tint=(0.86, 0.90, 0.74), coule=0.10, bois=('chene', FUME), n=900, semis=((6, 4, (0.22, 0.46), (0.86, 0.95, 0.80)), (4, 2, (0.24, 0.42), (0.95, 0.95, 0.92)), (1, 1, (0.18, 0.30), (0.95, 0.90, 0.95)))):
    """Un toit de gazon : voliges et chevrons, une épaisse couche de terre et d'herbe, un rondin sur des crochets à l'égout, des herbes et des fleurs.
    semis : [(case de « fleurs », part, hauteurs, teinte)]. Rend la hauteur du faîte fini."""
    t = Bag()
    p, k = c.pente, math.hypot(1, c.pente)
    ze, xm, yr = c.D / 2 + debord, c.W / 2 + cote, c.faite
    couvrir(t, Corps(c.W, c.D, c.H, c.pente, base=c.base), rng, debord, cote, coule=0, bois=bois, tuiles=False)
    ph = rng.uniform(0, 6.28, 6)

    def dessus(x, z, bord=True):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        r = 0.45
        y = yr + 0.06 * k - p * (np.sqrt(z * z + r * r) - r * 0.55) - coule * (1 - np.clip(np.abs(x) / xm, 0, 1) ** 2) * (1 - np.abs(z) / ze)
        e = epais * (1 + 0.16 * np.sin(1.3 * x + ph[0]) * np.sin(1.7 * z + ph[1]) + 0.10 * np.sin(3.1 * x + ph[2] + z) * np.sin(2.7 * z + ph[3]) + 0.05 * np.sin(6.3 * x + ph[4]) * np.sin(5.9 * z + ph[5]))
        if bord:                                                                                                       # le bord s'arrondit
            w = np.minimum((xm - np.abs(x)) / 0.16, (ze - np.abs(z)) / 0.16)
            e = e * np.sqrt(np.clip(1 - (1 - np.clip(w, 0, 1)) ** 2, 0, 1))
        return y + e * k
    x = np.concatenate([[-xm, -xm + 0.03, -xm + 0.09], np.linspace(-xm + 0.17, xm - 0.17, int(2 * xm / 0.24)), [xm - 0.09, xm - 0.03, xm]])
    z = np.concatenate([[-ze, -ze + 0.03, -ze + 0.09], np.linspace(-ze + 0.17, ze - 0.17, 2 * int(ze / 0.22) + 1), [ze - 0.09, ze - 0.03, ze]])
    G, H_ = np.meshgrid(x, z, indexing='ij')
    P = np.stack([G, dessus(G, H_), H_], -1)
    e1, e2 = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N = unit(np.cross(e2, e1))
    N = np.where(N[..., 1:2] < 0, -N, N)
    ton = np.asarray(teinte(tint)) * (0.92 + 0.20 * nappes(G, H_, 0.5, int(rng.integers(99)), 0.9)[..., None] - 0.16 * nappes(G, H_, 0.4, int(rng.integers(99)), 0.6)[..., None])
    bord = np.clip(np.minimum((xm - np.abs(G)) / 0.14, (ze - np.abs(H_)) / 0.14), 0, 1)[..., None]
    ton = ton * (0.52 + 0.48 * bord)
    grid(t, 'gazon', P, np.stack([G, H_ * k], -1) / np.asarray(TILE['gazon']), np.clip(ton, 0, 1), N, False)
    for s in (1, -1):                                                                                                 # le rondin de l'égout, ses crochets
        y0 = float(c.H + c.base - p * debord)
        xs = np.linspace(-xm - 0.06, xm + 0.06, 12)
        tube(t, bois[0], np.stack([xs, y0 + 0.30 + 0.012 * np.sin(xs * 1.7 + ph[0]), np.full(12, s * (ze + 0.015))], 1), 0.088, 9, tint=np.asarray(teinte(bois[1])) * 1.12, rng=rng, bump=0.02)
        for xx in np.linspace(-xm + 0.45, xm - 0.45, max(3, int(2 * xm / 1.7))):
            poutre(t, bois[0], (xx, y0 + 0.12 + 0.35 * p, s * (ze - 0.35)), (xx, y0 + 0.13, s * (ze + 0.12)), 0.075, 0.085, UP, tints(rng, bois[1], 0.05), 0.012, rng, bouts=1)
            tube(t, bois[0], [(xx, y0 + 0.10, s * (ze + 0.10)), (xx, y0 + 0.30, s * (ze + 0.145)), (xx, y0 + 0.50, s * (ze + 0.13))], (0.036, 0.032, 0.022), 6, tint=np.asarray(teinte(bois[1])) * 0.95)
    tot = sum(q[1] for q in semis)
    for case, part, haut, ton in semis:
        m = int(n * part / tot)
        px, pz = rng.uniform(-xm + 0.10, xm - 0.10, 3 * m), rng.uniform(-ze + 0.12, ze - 0.12, 3 * m)
        ok = np.sin(1.1 * px + case * 1.7 + ph[1]) * np.sin(1.4 * pz + case + ph[2]) + rng.uniform(-1, 1, 3 * m) > 0.0                    # par nappes, pas partout pareil
        px, pz = px[ok][:m], pz[ok][:m]
        plantes(t, rng, np.stack([px, dessus(px, pz), pz], 1), case, haut, ton, 2, 0.85, 0.10, 0.14)
    b.merge(t, (c.centre[0], 0, c.centre[1]))
    return yr + 0.06 * k, (lambda x_, z_: dessus(np.asarray(x_) - c.centre[0], np.asarray(z_) - c.centre[1]))


def battant_croise(rng, w, h, tint, croix, mat='blanc', mat_croix='blanc', large=0.13, etages=1, epais=0.05):
    """Un grand battant de grange : planches debout, cadre et croix d'une autre couleur. Belle face vers +z, gonds en s = 0."""
    o = vantail(rng, w, h, tint, mat, 'nu', None, None, epais)
    z = epais * 0.5 + 0.004
    t = np.asarray(teinte(croix))
    for s in (large / 2, w - large / 2):
        planche(o, mat_croix, (s, 0.0, z), (s, h, z), large, 0.030, Z, tints(rng, t, 0.04), 0.007, rng)
    ys = np.linspace(large / 2, h - large / 2, etages + 1)
    for y in ys:
        planche(o, mat_croix, (large, y, z), (w - large, y, z), large, 0.030, Z, tints(rng, t, 0.04), 0.007, rng)
    for y0, y1 in zip(ys[:-1], ys[1:]):
        a, e = large * 0.95, large * 0.5
        planche(o, mat_croix, (a, y0 + e, z - 0.002), (w - a, y1 - e, z - 0.002), large * 0.86, 0.026, Z, tints(rng, t, 0.04), 0.006, rng)
        planche(o, mat_croix, (a, y1 - e, z + 0.004), (w - a, y0 + e, z + 0.004), large * 0.86, 0.026, Z, tints(rng, t, 0.04), 0.006, rng)
    return o


def porte_de_grange(b, m, s, w, h, rng, battant, cadre=('blanc', (0.95, 0.95, 0.92)), fer=FER, sorte='glisse', large=0.16, n=0.0, trop=0.06, etages=1, mur_=('chene', FUME), profond=0.20):
    """La grande porte : son cadre et deux battants croisés, qui glissent sur un rail (« glisse ») ou s'ouvrent dehors (« gonds »).
    battant : dict(tint, croix, mat, mat_croix). À appeler avant de dessiner le mur."""
    s0, s1 = s - w / 2, s + w / 2
    m.percer(s0, s1, 0, h)
    embrasure(b, m, s0, s1, 0, h, profond, *mur_, n=n)
    for x in (s0 - large / 2, s1 + large / 2):
        planche(b, cadre[0], m.at(x, 0.0, n + 0.03), m.at(x, h + large, n + 0.03), large, 0.06, m.n, tints(rng, cadre[1], 0.04), 0.010, rng)
    planche(b, cadre[0], m.at(s0 - large, h + large / 2, n + 0.036), m.at(s1 + large, h + large / 2, n + 0.036), large, 0.06, m.n, tints(rng, cadre[1], 0.04), 0.010, rng)
    lw, lh = w / 2 + trop, h + 0.10
    if sorte == 'glisse':
        y = h + large + 0.20
        poutre(b, 'forge', m.at(s0 - lw - 0.22, y, n + 0.115), m.at(s1 + lw + 0.22, y, n + 0.115), 0.022, 0.060, m.n, fer, 0.003)
        for x in np.linspace(s0 - lw - 0.10, s1 + lw + 0.10, 6):
            planche(b, 'forge', m.at(x, y - 0.10, n + 0.09), m.at(x, y + 0.10, n + 0.09), 0.06, 0.03, m.n, fer, 0.004)
        for x0 in (s0 - lw - 0.04, s1 + 0.04):
            o = battant_croise(rng, lw, lh, battant['tint'], battant['croix'], battant.get('mat', 'blanc'), battant.get('mat_croix', 'blanc'), etages=etages)
            poser_vantail(b, m, x0, 0.05, n + 0.105, o, 0)
            for x in (x0 + 0.16, x0 + lw - 0.16):                                                                    # les roulettes
                planche(b, 'forge', m.at(x, lh - 0.10, n + 0.150), m.at(x, y + 0.02, n + 0.150), 0.055, 0.014, m.n, fer, 0.003)
                tournage(b, 'forge', [(0.0, -0.016), (0.070, -0.016), (0.076, 0.0), (0.070, 0.016), (0.0, 0.016)], m.at(x, y + 0.075, n + 0.118), m.n, 14, np.asarray(teinte(fer)) * 1.3)
            anneau(b, 'forge', m.at(x0 + (lw - 0.18 if x0 < s else 0.18), lh * 0.46, n + 0.175), m.n, 0.065, 0.011, FER_CLAIR, 14, 5)
    else:
        for droite, x0 in ((False, s0 + 0.01), (True, s1 - 0.01)):
            o = battant_croise(rng, w / 2 - 0.015, h - 0.04, battant['tint'], battant['croix'], battant.get('mat', 'blanc'), battant.get('mat_croix', 'blanc'), etages=etages)
            poser_vantail(b, m, x0, 0.03, n + 0.06, o, battant.get('ouvert', 112), droite)
    return b


def fenil(b, m, s, y, w, h, rng, cadre, battant, foin=(0.98, 0.93, 0.80), saillie=1.05, n=0.0, sorte='ballot', bois=('chene', FUME), fer=FER, ouvert=150, larg=0.12):
    """La porte du foin en haut d'un pignon : ses battants ouverts, le foin qui déborde, la potence, sa poulie et ce qu'on monte. À appeler avant le mur."""
    s0, s1 = s - w / 2, s + w / 2
    m.percer(s0, s1, y, y + h)
    embrasure(b, m, s0, s1, y, y + h, 0.22, bois[0], np.asarray(teinte(bois[1])) * 0.7, n=n)
    # le foin : une nappe bombée qui sort de l'ouverture
    u, v = np.meshgrid(np.linspace(0, 1, 15), np.linspace(0, 1, 11), indexing='ij')
    q = rng.uniform(0, 6.28, 4)
    haut = 0.80 + 0.06 * np.sin(5 * u + q[0])
    bombe = 0.16 * np.sin(np.pi * u) ** 0.6 * (1 - v ** 2.2) + 0.03 * np.sin(9 * u + q[1]) * np.sin(7 * v + q[2]) - 0.14
    P = m.at(s0 + u * w, y + v * h * haut, n + bombe)
    e1, e2 = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N = unit(np.cross(e1, e2))
    grid(b, 'paille', P, np.stack([u * w, v * h], -1) / np.asarray(TILE['paille']), np.clip(np.asarray(teinte(foin)) * (0.62 + 0.40 * v[..., None]), 0, 1), np.where((N @ m.n)[..., None] < 0, -N, N), False)
    grid(b, 'paille', P, np.stack([u * w, v * h], -1) / np.asarray(TILE['paille']), np.clip(np.asarray(teinte(foin)) * (0.62 + 0.40 * v[..., None]), 0, 1), np.where((N @ m.n)[..., None] < 0, -N, N), True)
    quad(b, 'lisse', m.at(s0, y, n - 0.20), m.at(s1, y, n - 0.20), m.at(s1, y + h, n - 0.20), m.at(s0, y + h, n - 0.20), (0.05, 0.045, 0.04), two=True)
    k = 90
    a, z = rng.uniform(0.03, 0.97, k), rng.uniform(0.0, 0.85, k)
    p = m.at(s0 + a * w, y + z * h * 0.84, n - 0.13 + 0.16 * np.sin(np.pi * a) ** 0.6 * (1 - z ** 2.2))
    d = m.n * 0.8 - UP * rng.uniform(0.2, 1.4, k)[:, None] + m.d * rng.normal(0, 0.5, k)[:, None]
    cartes(b, 'fetus', p, d, np.cross(np.broadcast_to(m.n, d.shape), d), 0.26 * rng.uniform(0.7, 1.4, k), (0, 1), np.clip(np.asarray(teinte(foin)) * 1.05, 0, 1), rng, unit(m.n + 0.4 * UP), 0.0, 1.8)
    for x in (s0 - larg / 2, s1 + larg / 2):
        planche(b, cadre[0], m.at(x, y - larg, n + 0.03), m.at(x, y + h + larg, n + 0.03), larg, 0.05, m.n, tints(rng, cadre[1], 0.04), 0.008, rng)
    for yy in (y - larg / 2, y + h + larg / 2):
        planche(b, cadre[0], m.at(s0, yy, n + 0.034), m.at(s1, yy, n + 0.034), larg, 0.05, m.n, tints(rng, cadre[1], 0.04), 0.008, rng)
    for droite, x0 in ((False, s0 - 0.02), (True, s1 + 0.02)):
        o = battant_croise(rng, w / 2, h, battant['tint'], battant['croix'], battant.get('mat', 'blanc'), battant.get('mat_croix', 'blanc'), 0.085, 1, 0.035)
        poser_vantail(b, m, x0, y, n + 0.075, o, ouvert, droite)
    # la potence
    yb = y + h + 0.42
    poutre(b, bois[0], m.at(s, yb, n - 0.30), m.at(s, yb, n + saillie + 0.10), 0.15, 0.17, UP, np.asarray(teinte(bois[1])), 0.018, rng, bouts=1)
    poutre(b, bois[0], m.at(s, yb - 0.42, n + 0.02), m.at(s, yb - 0.06, n + 0.42), 0.10, 0.10, m.d, np.asarray(teinte(bois[1])) * 0.95, 0.012, rng)
    o = m.at(s, yb - 0.24, n + saillie - 0.06)
    for q in (-1, 1):
        planche(b, 'forge', o + m.d * q * 0.045 + UP * 0.18, o + m.d * q * 0.045 - UP * 0.06, 0.045, 0.010, m.d, fer, 0.002)
    tournage(b, 'chene', [(0.0, -0.034), (0.125, -0.034), (0.105, 0.0), (0.125, 0.034), (0.0, 0.034)], o, m.d, 16, np.asarray(teinte(bois[1])) * 1.25)
    L = yb - 0.24 - (y - 0.55)
    if sorte:
        bas = o + m.n * 0.115 - UP * L
        cord(b, [o + m.n * 0.115, bas], 0.014, 5, 0.9)
        arr = m.at(s + w * 0.62, 1.2, n + 0.12)
        cord(b, spline(np.array([o - m.n * 0.115, (o - m.n * 0.115 + arr) / 2 - UP * 0.10, arr]), 13), 0.014, 5, 0.9)
        if sorte == 'ballot':
            g = Bag()
            boulder(g, (0, -0.30, 0), (0.80, 0.58, 0.66), int(rng.integers(999)), 3, 'paille', foin, cuts=4, rough=0.07, soft=0.9)
            r = rng.normal(size=(110, 3))
            r = unit(r)
            cartes(g, 'fetus', r * (0.38, 0.27, 0.31) + (0, -0.30, 0), r * 0.7 - UP * 0.5, np.cross(r, UP + 0.01), 0.20 * rng.uniform(0.7, 1.4, 110), (0, 1), np.clip(np.asarray(teinte(foin)) * 1.05, 0, 1), rng, unit(r + 0.3 * UP), 0.0, 1.8)
            for ax in (X, Z):
                w_ = np.linspace(0, 2 * np.pi, 19)
                cord(g, np.outer(np.cos(w_), ax) * 0.405 * (1 if ax is X else 0.82) + np.outer(np.sin(w_), UP) * 0.30 - UP * 0.30, 0.013, 5, 0.9)
            b.merge(g, bas, rng.uniform(0, 90))
    return b
