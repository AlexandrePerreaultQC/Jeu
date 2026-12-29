"""Ce qu'il faut pour une forteresse : son plateau et son fossé, sa chaussée, ses tours rondes, leurs créneaux, ses baies de feu, ses cristaux."""
from sacre import *  # noqa: F401,F403
from e108_rempart import dallage
from e90_puits import bordage_retourne

BRAISE = ((1.0, 0.76, 0.36), (1.0, 0.47, 0.16), (0.74, 0.16, 0.08))                                                 # le verre d'une baie : en bas, au milieu, en haut
Z0 = 20.0                                                                                                          # l'enceinte de devant ; la salle du trône commence à z = 0, le donjon est derrière
XC, RC, HC, TC = 31.0, 6.0, 21.0, 12.0                                                                             # les tours d'angle : place, rayon, mur, toit
XP, RP, HP, TP = 7.0, 3.6, 17.5, 9.0                                                                               # celles de la porte
XS, RS, HS, TS = 22.0, 4.0, 20.0, 12.0                                                                             # celles de la salle du trône
ZD, WD, HD, DD, RD, TD, FD = -47.5, 20.0, 25.0, 7.0, 4.2, 37.0, 15.0                                                # le donjon : place, corps de logis ; sa haute tour : rayon, mur, flèche


def lueur_de(b, at, couleur, portee, force, halo=0.0):
    x, y, z = at
    b.lights.append([x, y, z, couleur, portee, force])
    if halo:
        b.halos.append([x, y, z, couleur, halo])


def baie_ardente(b, m, s, y, w, h, rng, mat, tint, n=0.0, arc=None, cadre=0.28, sors=0.16, plomb=0.24, appui=True, tons=BRAISE, force=1.0, meneau=True):
    """Une haute fenêtre éclairée du dedans, posée sur un mur plein (droit, ou le « plat » d'une tour) : verre de feu, plombs, voussoirs, appui."""
    arc = Ogive(w * 0.95) if arc is None else arc
    top = arc_plein(w, h, arc)
    ss, q = np.linspace(0, w, 13), np.linspace(0, 1, 6)
    haut = np.array([float(top(k)) for k in ss])
    P = np.stack([m.at(s - w / 2 + ss, y + haut * v, np.full(13, n + 0.055)) for v in q], 1)                          # devant la plus saillante des pierres
    C = np.stack([np.stack([np.interp(haut * v / h, (0, 0.5, 1.0), [t[i] for t in tons]) for i in range(3)], -1) for v in q], 1) * force
    uv = np.stack([np.stack([ss, haut * v], 1) for v in q], 1) / np.asarray(TILE['vitrail'])
    grid(b, 'vitrail', P, uv, np.clip(C, 0, 1), np.broadcast_to(m.n, P.shape), True)
    plombs(b, m, s - w / 2, s + w / 2, y, y + h, n + 0.07, plomb, (0.10, 0.10, 0.12), 0.030, top)
    if meneau and w > 0.7:
        poutre(b, mat, m.at(s, y, n + 0.08), m.at(s, y + h * 0.985, n + 0.08), 0.11, 0.12, m.n, tints(rng, tint, 0.04), 0.02, rng)
    voussoirs(b, m, s, y, w, h, arc, cadre, sors, rng, mat, tint, max(8, int(w * 9)), nu=n)
    if appui:
        block(b, mat, m.at(s, y - 0.10, n + sors * 0.6), np.abs(m.d) * (w + 2 * cadre + 0.16) + np.abs(m.n) * (sors * 1.6 + 0.10) + UP * 0.22, tints(rng, tint, 0.04), None, 0.03, 0.004, rng, 0.2) if np.max(np.abs(m.d)) > 0.999 else \
            poutre(b, mat, m.at(s - w / 2 - cadre - 0.06, y - 0.10, n + sors * 0.5), m.at(s + w / 2 + cadre + 0.06, y - 0.10, n + sors * 0.5), sors * 1.5 + 0.10, 0.22, UP, tints(rng, tint, 0.04), 0.03, rng)
    return b


def pilastre(b, m, s, large, y0, y1, saillie, rng, mat, tint, rang=0.95, fin=None, chute=0.0):
    """Une nervure de gros blocs empilés ; chute : ce qu'elle perd de saillie en montant ; fin : hauteur du glacis qui la coiffe."""
    k = max(1, int(round((y1 - y0) / rang)))
    r = np.stack([m.d, UP, m.n], 1)
    for i in range(k):
        y, h = y0 + (y1 - y0) * (i + 0.5) / k, (y1 - y0) / k
        p = saillie - chute * i / max(1, k - 1)
        w = large * (1.0 if i % 2 else 1.06)
        block(b, mat, m.at(s, y, p / 2 - 0.05), (w, h - 0.018, p + 0.10), tints(rng, tint, 0.09, 0.01), r, 0.035, 0.008, rng, 0.25)
    if fin:
        p = saillie - chute
        q = [m.at(s - large / 2 - 0.05, y1 - 0.02, p + 0.07), m.at(s + large / 2 + 0.05, y1 - 0.02, p + 0.07), m.at(s + large / 2 + 0.05, y1 + fin, 0.0), m.at(s - large / 2 - 0.05, y1 + fin, 0.0)]
        c = np.asarray(tints(rng, tint, 0.04)) * 1.05
        quad(b, mat, *q, c)
        quad(b, mat, q[0] - UP * 0.16, q[1] - UP * 0.16, q[1], q[0], c * 0.85)
        for a, z, sg in ((q[0], q[3], -1), (q[1], q[2], 1)):
            t = np.array((a - UP * 0.16, a, z, m.at(s + sg * (large / 2 + 0.05), y1 - 0.18, 0.0)))
            b.add(mat, t, oriente(t, ((0, 1, 2), (0, 2, 3)), m.d * sg), np.stack([t @ m.n, t[:, 1]], 1) / np.asarray(TILE[mat]), c * 0.9, np.broadcast_to(m.d * sg, t.shape))
    return b


def pointe(b, mat, at, w, d, haut, cap, tint, fer=None):
    """Une pyramide posée sur un bloc de w x d ; fer : la teinte de sa pique."""
    o = Bag()
    tournage(o, mat, [(math.sqrt(0.5), 0.0), (0.03, haut)], (0, 0, 0), UP, 4, tint, facettes=True)
    q = Bag()
    q.merge(o, yaw=45)
    b.merge(q, at, cap, scale=(w, 1.0, d))
    if fer is not None:
        tournage(b, 'forge', [(0.07, haut * 0.80), (0.05, haut * 0.95), (0.075, haut * 1.0), (0.0, haut * 1.55 + 0.25)], at, UP, 6, fer, facettes=True)
    return b


def couronne(b, c, r, y, n, rng, mat, tint, forme='croc', haut=0.95, epais=0.62, part=0.60, chaperon=None, fer=None, decale=0.0):
    """Les créneaux d'une tour ronde : « croc » (pointu), « carre » (sous un chaperon), « vague »."""
    chaperon = tint if chaperon is None else chaperon
    for i in range(n):
        a = 360.0 * (i + decale) / n
        w = 2 * math.pi * r / n * part
        R = turn(a)
        at = np.array((c[0], y, c[1])) + R @ np.array((0, 0, r - epais / 2))
        block(b, mat, at + UP * (haut / 2 - 0.02), (w, haut + 0.04, epais), tints(rng, tint, 0.09, 0.01), R, 0.04, 0.008, rng, 0.25)
        if forme == 'croc':
            block(b, mat, at + UP * (haut + 0.05), (w + 0.14, 0.14, epais + 0.14), tints(rng, chaperon, 0.05), R, 0.03, 0.004, rng, 0.2)
            pointe(b, mat, at + UP * (haut + 0.12), w + 0.02, epais, haut * 1.25, a, tints(rng, chaperon, 0.05), fer if i % 2 == 0 else None)
        else:
            block(b, mat, at + UP * (haut + 0.06), (w + 0.16, 0.16, epais + 0.18), tints(rng, chaperon, 0.05), R, 0.04, 0.004, rng, 0.2)
            pointe(b, mat, at + UP * (haut + 0.13), w + 0.10, epais + 0.12, 0.26, a, tints(rng, chaperon, 0.05))
    return b


def creneaux(b, x0, x1, z, y, sens, rng, mat, tint, forme='croc', pas=2.1, haut=0.95, epais=0.62, part=0.60, chaperon=None, fer=None):
    """Les mêmes le long d'un mur droit, dehors en z (sens : +1 ou -1)."""
    chaperon = tint if chaperon is None else chaperon
    n = max(1, int(round((x1 - x0) / pas)))
    p = (x1 - x0) / n
    for i in range(n):
        at, w = np.array((x0 + p * (i + 0.5), y, z - sens * epais / 2)), p * part
        block(b, mat, at + UP * (haut / 2 - 0.02), (w, haut + 0.04, epais), tints(rng, tint, 0.09, 0.01), None, 0.04, 0.008, rng, 0.25)
        block(b, mat, at + UP * (haut + 0.05), (w + 0.15, 0.15, epais + 0.16), tints(rng, chaperon, 0.05), None, 0.03, 0.004, rng, 0.2)
        if forme == 'croc':
            pointe(b, mat, at + UP * (haut + 0.12), w + 0.02, epais, haut * 1.25, 0, tints(rng, chaperon, 0.05), fer if i % 2 == 0 else None)
        else:
            pointe(b, mat, at + UP * (haut + 0.12), w + 0.10, epais + 0.12, 0.26, 0, tints(rng, chaperon, 0.05))
    return b


def anneau_plein(b, c, r0, r1, y, mat, tint, n=36):
    """Le sol d'un chemin de ronde, au sommet d'une tour."""
    a = np.linspace(0, 2 * np.pi, n + 1)
    P = np.stack([np.stack([c[0] + np.sin(a) * r, np.full(n + 1, y), c[1] + np.cos(a) * r], 1) for r in (r1, r0)], 1)
    uv = P[..., (0, 2)] / np.asarray(TILE[mat])
    return grid(b, mat, P, uv, np.broadcast_to(teinte(tint), P.shape), np.broadcast_to(UP, P.shape), False)


def cristal_rouge(b, at, rng, k=1.0, tint=(0.62, 0.05, 0.09), socle=(0.40, 0.40, 0.46)):
    """Des cristaux rouges jaillis des dalles, comme dans la cour du château."""
    at = np.asarray(at, float)
    for i in range(6):
        a = i * 1.05 + rng.uniform(-0.2, 0.2)
        boulder(b, at + np.array((math.sin(a) * 1.05 * k, 0.12 * k, math.cos(a) * 1.05 * k)), np.array((1.1, 0.8, 1.0)) * k * rng.uniform(0.7, 1.15), int(rng.integers(9999)), 1, 'roc', tints(rng, socle, 0.08), cuts=6, rough=0.06)
    for i in range(9):
        a = i * 2.399 + rng.uniform(-0.2, 0.2)
        l = 0.0 if i == 0 else rng.uniform(0.30, 0.62)
        d = unit(np.array((math.sin(a) * l, 1.0, math.cos(a) * l)))
        h, r = k * (4.6 if i == 0 else rng.uniform(1.5, 3.2)), k * (0.46 if i == 0 else rng.uniform(0.20, 0.32))
        c = np.asarray(tint) * rng.uniform(0.75, 1.0)
        p = at + np.array((math.sin(a), 0, math.cos(a))) * (0.0 if i == 0 else rng.uniform(0.35, 0.75)) * k
        u, w = face(d, X)[:, 0], face(d, X)[:, 1]
        for j in range(6):                                                                                         # six pans, chacun sa valeur : la lumière accroche les arêtes
            a0, a1 = (j + 0.1 * i) * np.pi / 3, (j + 1 + 0.1 * i) * np.pi / 3
            e0, e1 = u * math.cos(a0) + w * math.sin(a0), u * math.cos(a1) + w * math.sin(a1)
            no, ton = unit(e0 + e1), (0.55, 1.0, 0.72, 1.18, 0.62, 0.88)[j]
            P = np.array([[p + e0 * r * 0.72, p + e0 * r + d * h * 0.62], [p + e1 * r * 0.72, p + e1 * r + d * h * 0.62]])
            cc = np.clip(np.stack([c * 0.45 * ton, c * ton], 0)[None].repeat(2, 0), 0, 1)
            grid(b, 'vitrail', P, np.zeros((2, 2, 2)) + rng.random(2), cc, np.broadcast_to(no, P.shape), np.dot(np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0]), no) < 0)
            q = np.array((p + e0 * r + d * h * 0.62, p + e1 * r + d * h * 0.62, p + d * h))
            b.add('vitrail', q, [(0, 1, 2)] if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), no) > 0 else [(0, 2, 1)], np.zeros((3, 2)) + 0.5, np.clip(np.stack([c * ton, c * ton, c * ton * 1.7 + 0.05]), 0, 1), np.broadcast_to(unit(no + d * 0.7), (3, 3)))
    lueur_de(b, at + UP * 2.0 * k, 'ff3a48', 13.0 * k, 2.2, 2.4 * k)
    return b


def _hors(x, z, cx=0.0, cz=-14.0, hx=40.0, hz=43.0, r=12.0):
    """La distance hors du rectangle arrondi qui porte le château."""
    qx, qz = np.abs(x - cx) - hx + r, np.abs(z - cz) - hz + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - r


def plateau(b, rng, roche=(0.58, 0.59, 0.64), dalle=(0.66, 0.66, 0.70), eau=(0.40, 0.045, 0.045), herbe=(0.36, 0.44, 0.33), rochers=34, fond=-4.6):
    """Le plateau du château, son fossé d'eau rouge, ses rochers : le même pour les trois (le site est celui du 42.2). Le haut est à y = 0, le pied à « fond »."""
    x, z = np.linspace(-92, 92, 155), np.linspace(-104, 84, 159)
    X_, Z_ = np.meshgrid(x, z, indexing='ij')
    d = _hors(X_, Z_)
    lisse = lambda a, b_, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b_ - a), 0, 1))
    fosse = 1 - lisse(3.2, 6.6, np.abs(d - 13.5))
    n1 = np.sin(X_ * 0.33 + 1.7 * np.sin(Z_ * 0.21)) * np.sin(Z_ * 0.29 + 1.1 * np.sin(X_ * 0.17 + 2.0))
    n2 = np.sin(X_ * 1.1 + 0.6) * np.sin(Z_ * 1.3 + 2.1)
    n = (0.35 * n1 + 0.14 * n2) * lisse(2.0, 9.0, d)
    chemin = 1 - lisse(4.6, 8.0, np.abs(X_)) * 1.0
    talus = lisse(24, 42, d + 1.6 * n1)
    y = n * (1 - 0.9 * chemin * (Z_ > 0)) - 4.2 * fosse + (fond - 0.12) * talus * (1 - fosse) - 0.02
    y = np.where((np.abs(X_) < 9) & (Z_ > 44), np.maximum(y, y * (1 - chemin) + chemin * fond * lisse(60, 82, Z_)), y)
    P = np.stack([X_, y, Z_], -1)
    N = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    g = np.random.default_rng(5).normal(0, 1, X_.shape)
    ton = np.clip(0.5 + 0.35 * n1 + 0.12 * g, 0, 1)[..., None]
    c = np.asarray(roche) * (0.86 + 0.24 * ton)
    vert = lisse(20, 30, d + 3 * n1)[..., None] * np.clip(N[..., 1:2] * 1.6 - 0.6, 0, 1)
    c = c * (1 - 0.85 * vert) + np.asarray(herbe) * (0.8 + 0.4 * ton) * 0.85 * vert
    c = np.where((d < 2.5)[..., None], np.asarray(dalle) * (0.92 + 0.12 * ton), c)
    c = np.where(((chemin > 0.5) & (Z_ > 40))[..., None], np.asarray(dalle) * (0.80 + 0.2 * ton), c)
    c = c * (1 - 0.45 * np.clip(-y / 4.0, 0, 1) * fosse)[..., None]
    grid(b, 'roc', P, np.stack([X_, Z_], -1) / 3.2, np.clip(c, 0, 1), N, False)
    W = np.stack([X_, np.full_like(X_, -1.55) + 0.03 * n2, Z_], -1)
    ici = np.abs(d - 13.5) < 7.2
    i, j = np.meshgrid(np.arange(len(x) - 1), np.arange(len(z) - 1), indexing='ij')
    o = (i * len(z) + j)[ici[:-1, :-1]]
    f = np.concatenate([np.stack([o, o + 1, o + len(z)], 1), np.stack([o + 1, o + len(z) + 1, o + len(z)], 1)])
    b.add('crepi', W.reshape(-1, 3), f, (np.stack([X_, Z_], -1) / 4.0).reshape(-1, 2), (np.asarray(eau) * (0.72 + 0.5 * ton)).reshape(-1, 3), unit(np.stack([0.10 * np.cos(X_ * 1.1 + Z_ * 0.4), np.ones_like(X_), 0.10 * np.sin(Z_ * 1.4 - X_ * 0.5)], -1)).reshape(-1, 3))
    for k in range(rochers):                                                                                       # les rochers noirs, sur les deux bords du fossé
        a = rng.uniform(0, 2 * np.pi)
        for dist in np.arange(20.0, 90.0, 0.5):
            px, pz = dist * math.sin(a), -14 + dist * math.cos(a)
            if _hors(np.array(px), np.array(pz)) > (6.2 if k % 4 == 0 else 21.5):
                break
        if abs(px) < 8.5 and pz > 0:
            continue
        s = rng.uniform(0.55, 1.0) * (0.55 if k % 4 == 0 else 1.0)
        boulder(b, (px, 0.6 * s, pz), (rng.uniform(3.5, 7) * s, rng.uniform(4, 9) * s, rng.uniform(3.5, 7) * s), int(rng.integers(9999)), 2, 'roc', tints(rng, np.asarray(roche) * 0.9, 0.08), None, 9, 0.08, 0.6, np.asarray(roche) * 1.15)
    return b


def chaussee(b, rng, mat, tint, clair, garde, z0=26.5, z1=57.0, demi=4.0):
    """La chaussée de pierre par-dessus le fossé : deux murs percés d'arches, un pavage ; garde(sac, sens) dessine son parapet."""
    dallage(b, -demi, demi, z1, z0, 0.05, rng, mat, np.asarray(tint) * 1.12, (1.15, 0.95))
    for sg in (-1, 1):
        a, z = ((sg * demi, -4.6, z1), (sg * demi, -4.6, z0)) if sg > 0 else ((sg * demi, -4.6, z0), (sg * demi, -4.6, z1))
        m = Mur(a, z, 4.6)
        S = [m.long * q for q in (0.30, 0.50, 0.70)]
        for s in S:
            m.percer(s - 1.9, s + 1.9, 1.6, 4.0)
        appareiller(b, m, 1.6, 4.6, rng, 0.50, (0.7, 1.4), mat, tint, (0.0, 0.04), 0.02, 0.014, spread=0.10)
        for s in S:
            tympan(b, m, s - 1.9, 3.8, 1.6, arc_plein(3.8, 2.3, 1.7), 2.4, mat, tint, 0.0, rng, 16)
            voussoirs(b, m, s, 1.6, 3.8, 2.3, 1.7, 0.36, 0.10, rng, mat, clair, 13)
            q = np.linspace(0, 3.8, 13)
            h = arc_plein(3.8, 2.3, 1.7)
            P = np.stack([m.at(s - 1.9 + q, np.full(13, 1.6), np.full(13, -0.55)), m.at(s - 1.9 + q, 1.6 + np.array([float(h(k)) for k in q]), np.full(13, -0.55))], 1)
            grid(b, 'lisse', P, P[..., :2], np.broadcast_to((0.03, 0.03, 0.04), P.shape), np.broadcast_to(m.n, P.shape), True)
        garde(b, m, sg)
    return b


def passage(b, z0, z1, w, h, arc, rng, mat, tint, nervures=3, clair=None, x=0.0):
    """Le dedans d'une porte : deux murs et une voûte, de z0 (devant) à z1 (derrière), ses nervures."""
    top = arc_plein(w, h, arc)
    s = np.linspace(0, w, 25)
    y = np.array([float(top(k)) for k in s])
    pied = float(top(0.0))
    k = max(2, int((z0 - z1) / 0.8))
    q = np.linspace(z0, z1, k + 1)
    P = np.stack([np.stack([x - w / 2 + s, y, np.full(25, v)], 1) for v in q], 1)
    N = np.stack([np.gradient(y, s), -np.ones(25), 0 * s], 1)
    N = np.repeat(unit(N * np.array((1, 1, 1)))[:, None], k + 1, 1)
    uv = np.stack([np.repeat(np.concatenate([[0], np.cumsum(np.hypot(np.diff(s), np.diff(y)))])[:, None], k + 1, 1), np.broadcast_to(q, (25, k + 1))], -1) / np.asarray(TILE[mat])
    for f in (False, True):
        grid(b, mat, P, uv, np.broadcast_to(np.asarray(teinte(tint)) * 0.62, P.shape), N, f)
    for sg in (-1, 1):
        a, z = ((x - w / 2, 0, z0), (x - w / 2, 0, z1)) if sg < 0 else ((x + w / 2, 0, z1), (x + w / 2, 0, z0))
        appareiller(b, Mur(a, z, pied), 0, pied, rng, 0.52, (0.8, 1.5), mat, tint, (0.0, 0.03), 0.02, 0.014, spread=0.09)
    if clair is not None:
        for v in np.linspace(z0 - 0.6, z1 + 0.6, nervures):
            poutre(b, mat, np.stack([x - w / 2 + s, y - 0.04, np.full(25, v)], 1)[1:-1], None, 0.42, 0.24, Z, tints(rng, clair, 0.04), 0.04, rng)
    return b


def herse(b, z, w, h, arc, rng, baisse=1.5, tint=(0.40, 0.41, 0.45), pas=0.62, pique=None, x=0.0):
    """La herse à demi levée : ce qui pend sous l'arche."""
    top = arc_plein(w, h, arc)
    n = int(round((w - 0.5) / pas))
    bas = float(top(w / 2)) - baisse - 1.2
    for i in range(n + 1):
        s = 0.25 + (w - 0.5) * i / n
        y1 = float(top(s)) + 0.2
        y0 = min(bas, y1 - 0.4)
        poutre(b, 'forge', (x - w / 2 + s, y0, z), (x - w / 2 + s, y1, z), 0.13, 0.12, Z, tint, 0.02)
        tournage(b, 'forge' if pique is None else 'laiton', [(0.0, -0.52), (0.115, -0.10), (0.10, 0.0)], (x - w / 2 + s, y0, z), UP, 4, tint if pique is None else pique, facettes=True)
    for y in np.arange(bas + 0.35, h - 0.3, 0.85):
        ok = [s for s in np.linspace(0.1, w - 0.1, 60) if float(top(s)) > y + 0.1]
        if len(ok) > 2:
            poutre(b, 'forge', (x - w / 2 + ok[0], y, z + 0.02), (x - w / 2 + ok[-1], y, z + 0.02), 0.13, 0.09, Z, tint, 0.02)
    return b


def couronne_royale(b, at, r, haut, rng, mat='laiton', tint=OR, pointes=8, pierres=(0.90, 0.12, 0.15), epais=0.10, evase=0.12):
    """Une couronne à la taille d'une tour : un bandeau, des pointes hautes et basses, des gemmes."""
    at = np.asarray(at, float)
    n = pointes * 2
    a = np.linspace(0, 2 * np.pi, 49)
    for y0, y1, k in ((0.0, haut * 0.10, 1.05), (haut * 0.10, haut * 0.36, 1.0), (haut * 0.36, haut * 0.46, 1.05)):
        tournage(b, mat, [(r * k, y0), (r * (k + evase * (y1 - y0) / haut), y1)], at, UP, 40, tint)
        tournage(b, mat, [(r * (k + evase * (y1 - y0) / haut) - epais, y1), (r * (k + evase * (y1 - y0) / haut), y1 + 0.001)], at, UP, 40, np.asarray(teinte(tint)) * 1.05)
    for i in range(n):
        t = 2 * np.pi * i / n
        o, d = np.array((math.sin(t), 0, math.cos(t))), np.array((math.cos(t), 0, -math.sin(t)))
        g = i % 2 == 0
        w, h = 2 * math.pi * r / n * (0.86 if g else 0.62), haut * (1.0 if g else 0.72)
        base = at + o * r * 1.03 + UP * haut * 0.44
        out = o * evase * r * 0.9
        prof = np.array([(-0.5, 0.0), (0.5, 0.0), (0.34, 0.30), (0.12, 0.62), (0.0, 1.0), (-0.12, 0.62), (-0.34, 0.30)])
        for sg in (1, -1):
            q = base + d * (prof[:, :1] * w) + UP * (prof[:, 1:] * (h - haut * 0.44)) + out * prof[:, 1:] + o * sg * epais * 0.35
            f = [(0, j, j + 1) for j in range(1, len(prof) - 1)]
            b.add(mat, q, oriente(q, f, o * sg), prof * 0.6, np.asarray(teinte(tint)) * (1.0 if sg > 0 else 0.75), np.broadcast_to(o * sg, q.shape))
        boule(b, mat, base + UP * (h - haut * 0.44) + out, r * (0.052 if g else 0.040), tint, 9, 5)
        if pierres is not None:
            boule(b, 'vitrail', at + o * (r * 1.03) + UP * haut * 0.24, r * (0.075 if g else 0.045), pierres if g else (1.0, 0.70, 0.30), 9, 5)
    del a
    return b


# --- La houle : un parapet qui roule comme des vagues, droit ou rond ----------------------------------------------------------------

_VAGUE = (np.array((0.0, 0.06, 0.16, 0.28, 0.40, 0.50, 0.57, 0.62, 0.645, 0.64, 0.66, 0.70, 0.78, 0.88)), np.array((0.0, 0.02, 0.09, 0.25, 0.52, 0.78, 0.93, 1.0, 0.95, 0.62, 0.34, 0.16, 0.05, 0.01)))


def houle(b, m, y, n, rng, mat, tint, cope, plein=0.9, haut=0.8, epais=0.5, bourrelet=0.16):
    """Un parapet posé sur le mur m (droit ou rond), sa face dehors au nu du mur : n vagues, leur ourlet de pierre."""
    q, h = _VAGUE
    L = m.long / n
    s = np.concatenate([(i + q) * L for i in range(n)] + [[m.long]])
    f = plein + haut * np.concatenate([h] * n + [[0.0]])
    k = len(s)
    for e, sg in ((0.0, 1), (-epais, -1)):
        P = np.stack([m.at(s, y + f * v, np.full(k, e)) for v in (0.0, 0.55, 1.0)], 1)
        N = np.repeat((m.dn(s)[1] * sg)[:, None], 3, 1)
        C = np.broadcast_to(teinte(tint), P.shape) * np.array((0.80, 0.98, 1.05))[None, :, None]
        grid(b, mat, P, np.stack([np.repeat(s[:, None], 3, 1), -P[..., 1]], -1) / np.asarray(TILE[mat]), np.clip(C, 0, 1), N, sg > 0)
    poutre(b, mat, m.at(s, y + f + 0.03, np.full(k, -epais / 2)), None, epais + 0.20, bourrelet, UP, cope, 0.04, rng)
    return b


# --- Les frises et les emblèmes à la taille d'un château -----------------------------------------------------------------------------

def frise_large(b, fam, nom, a, z, dessus, haut, tint, k=4.0):
    """Une frise k fois plus grande que celles des meubles : son dessin garde ses proportions."""
    o = Bag()
    frise(o, fam, nom, np.asarray(a, float) / k, np.asarray(z, float) / k, dessus, haut / k, tint, retrait=0.004)
    return b.merge(o, scale=k)


def frise_de_tour(b, fam, nom, c, r, y0, y1, tint, k=4.0):
    """La même autour d'une tour ronde."""
    o = Bag()
    frise_ronde(o, fam, nom, lambda y: r / k, y0 / k, y1 / k, tint, 48, 0.004)
    return b.merge(o, (c[0], 0, c[1]), scale=k)


# --- Pour un château de la mer ---------------------------------------------------------------------------------------------------------

def hublot_ardent(b, m, s, y, r, rng, cercle=('laiton', BRONZE), n=0.02, tons=BRAISE, pierre=None, force=1.0):
    """Une fenêtre ronde éclairée du dedans, posée sur un mur plein : verre de feu, cercle de bronze boulonné, trois barres."""
    a, q = np.linspace(0, 2 * np.pi, 25), np.linspace(0.0, 1.0, 5)
    P = np.stack([m.at(s + np.sin(a) * r * v, y + np.cos(a) * r * v, np.full(25, n + 0.055)) for v in q], 1)
    h = (P[..., 1] - y) / (2 * r) + 0.5
    C = np.stack([np.interp(h, (0, 0.5, 1.0), [k[i] for k in tons]) for i in range(3)], -1) * force
    grid(b, 'vitrail', P, np.stack([np.sin(a)[:, None] * q, np.cos(a)[:, None] * q], -1) * r / 0.8, np.clip(C, 0, 1), np.broadcast_to(m.n, P.shape), np.dot(np.cross(P[0, 2] - P[0, 1], P[1, 1] - P[0, 1]), m.n) < 0)
    if pierre is not None:
        for i in range(12):
            u = np.linspace(i, i + 1, 4) * 2 * np.pi / 12
            poly = np.vstack([np.stack([s + np.sin(u) * r * 1.62, y + np.cos(u) * r * 1.62], 1), np.stack([s + np.sin(u) * r * 1.14, y + np.cos(u) * r * 1.14], 1)[::-1]])
            pave(b, m.at, poly[::-1], n + 0.10, 0.02, pierre[0], tints(rng, pierre[1], 0.05, 0.01), rng, 0.01, n - 0.02)
    prisme(b, cercle[0], m.at(s + np.sin(a) * r * 1.07, y + np.cos(a) * r * 1.07, np.full(25, n + 0.08)), pan(0.20 * r + 0.05, 0.12, 0.02), m.n, cercle[1])
    for i in range(3):
        u = i * np.pi / 3 + 0.15
        poutre(b, cercle[0], m.at(s - math.sin(u) * r, y - math.cos(u) * r, n + 0.07), m.at(s + math.sin(u) * r, y + math.cos(u) * r, n + 0.07), 0.085, 0.07, m.n, np.asarray(teinte(cercle[1])) * 0.85, 0.012, rng)
    for i in range(12):
        u = (i + 0.5) * np.pi / 6
        rivet(b, m.at(s + math.sin(u) * r * 1.07, y + math.cos(u) * r * 1.07, n + 0.14), m.n, 0.045, cercle[0], np.asarray(teinte(cercle[1])) * 1.2, 0.6, 6)
    return b


def phare_ardent(b, c, y, r, h, rng, dome=(0.33, 0.48, 0.46), fer=('laiton', BRONZE), k=1.0, force=1.6, portee=20, baies=8):
    """La lanterne d'une tour : un tambour de verre de feu dans sa cage de bronze, un dôme vert-de-gris à côtes, sa flèche. Rend le sommet."""
    at = np.array((c[0], y, c[1]))
    tournage(b, 'taille', [(r * 1.16, 0.0), (r * 1.16, 0.34 * k), (r * 1.04, 0.44 * k), (r * 0.98, 0.44 * k)], at, UP, 24, (0.50, 0.55, 0.58))
    t = np.linspace(0, 1, 6)
    C = np.stack([np.interp(t, (0, 0.5, 1.0), [q[i] for q in BRAISE]) for i in range(3)], -1)
    tournage(b, 'vitrail', [(r * 0.96, 0.40 * k + (h - 0.4 * k) * q) for q in t], at, UP, baies * 3, C)
    for i in range(baies):
        a = 2 * np.pi * i / baies
        o = np.array((math.sin(a), 0, math.cos(a))) * r
        poutre(b, fer[0], at + o + UP * 0.40 * k, at + o + UP * h, 0.17 * k, 0.17 * k, unit(o), fer[1], 0.02, rng)
    for q in (0.36, 0.70):
        anneau(b, fer[0], at + UP * (0.4 * k + (h - 0.4 * k) * q), UP, r * 1.0, 0.055 * k, fer[1], 32, 6)
    prof = np.array([(1.26, 0.00), (1.30, 0.05), (1.24, 0.12), (1.08, 0.17), (1.05, 0.30), (1.00, 0.52), (0.88, 0.78), (0.68, 1.02), (0.44, 1.22), (0.24, 1.38), (0.15, 1.56), (0.12, 1.80)]) * r
    prof[:, 1] += h
    D = np.asarray(dome, float)
    tournage(b, 'lisse', prof, at, UP, 40, np.stack([D * q for q in np.linspace(0.80, 1.12, len(prof))]))
    tournage(b, 'lisse', [(r * 0.2, h - 0.01), (r * 1.26, h)], at, UP, 24, (0.10, 0.10, 0.11))
    for i in range(baies * 2):
        a = 2 * np.pi * (i + 0.5) / (baies * 2)
        d = np.array((math.sin(a), 0, math.cos(a)))
        tube(b, 'lisse', [at + d * (q[0] + 0.02 * r) + UP * q[1] for q in prof[4:]], 0.036 * r, 6, tint=D * 0.86)
    s = h + 1.80 * r
    tournage(b, fer[0], np.array([(0.13, -0.05), (0.20, 0.0), (0.20, 0.08), (0.08, 0.16), (0.23, 0.38), (0.23, 0.50), (0.07, 0.68), (0.05, 1.10), (0.0, 1.55)]) * r, at + UP * s, UP, 12, fer[1])
    lueur_de(b, at + UP * (h * 0.6), 'ff8a3c', portee, force, 2.6 * r)
    return y + s + 1.55 * r


def chapelet_d_os(b, c, rayon, y0, y1, a0, a1, rng, k=1.0, tint=IVOIRE, pas=0.46, cotes_=0.74, triangles=900):
    """L'échine d'une bête de mer enroulée autour d'une tour : vertèbre contre vertèbre, ses côtes serrées sur la pierre.
    rayon(y) : celui de la tour ; angles en degrés, de la nuque (en bas) à la queue ; k : la grosseur ; cotes_ : jusqu'où elle porte des côtes."""
    R = float(rayon((y0 + y1) / 2))
    L = math.hypot(math.radians(a1 - a0) * R, y1 - y0)
    pente = math.atan2(y1 - y0, math.radians(a1 - a0) * R)
    ici = lambda s, y, p: np.array((c[0] + math.sin(s) * (float(rayon(y)) + p), y, c[1] + math.cos(s) * (float(rayon(y)) + p)))
    s, i = 0.0, 0
    while s < L:
        u = s / L
        t = k * (0.72 + 0.28 * math.sin(math.pi * min(1, u * 1.5 + 0.2))) * (1.0 if u < 0.55 else 1.0 - 0.76 * (u - 0.55) / 0.45)
        a, y = math.radians(a0 + (a1 - a0) * u), y0 + (y1 - y0) * u + 0.30 * k * math.sin(u * 9.0)
        d = np.array((math.sin(a), 0, math.cos(a)))
        va = unit(np.array((math.cos(a), 0, -math.sin(a))) * math.cos(pente) + UP * math.sin(pente))
        cc = tints(rng, tint, 0.05, 0.01)
        sculpture(b, 'dorsale', 'os', ici(a, y, 0.21 * t), -unit(va + rng.normal(0, 0.03, 3)), d, tint=cc, triangles=triangles, taille=pas * t / 0.047)
        if u < cotes_:
            long = 1.15 * t * (0.72 + 0.28 * math.sin(math.pi * u / cotes_))
            for sg in (-1, 1):
                pts = []
                for v in np.linspace(0, 1, 7):
                    ds, dy = -math.sin(pente) * sg * long * v, math.cos(pente) * sg * long * v
                    back = 0.50 * long * v ** 1.7
                    ds, dy = ds + math.cos(pente) * back, dy + math.sin(pente) * back
                    pts.append(ici(a + ds / float(rayon(y)), y + dy, 0.24 * t + 0.20 * t * math.sin(math.pi * min(v * 1.15, 1)) - 0.19 * t * v))
                tube(b, 'os', pts, np.interp(np.linspace(0, 1, 7), (0, 0.6, 1), (0.085, 0.068, 0.018)) * t, 7, 13, 0.72, UP, cc * 0.98, rng, bump=0.03, seed=i)
        s, i = s + pas * t * 0.94, i + 1
    return b


def salle_a_ciel_ouvert(b, rng, mat, tint, joint, haut=11.0, dedans=18.0):
    """La salle du trône derrière sa façade : le dessus de ses murs, leurs faces de dedans, son dallage. (Le dehors et la façade ont leurs propres pierres.)"""
    for x0, x1, z0, z1 in ((-XS, -dedans, -4.0, -40.0), (dedans, XS, -4.0, -40.0), (-XS, XS, -40.0, -44.0)):
        dallage(b, x0, x1, z0, z1, haut, rng, mat, np.asarray(tint) * 0.95, (1.7, 1.4))
    for a, z in (((-dedans, 0, -4.0), (-dedans, 0, -40.0)), ((dedans, 0, -40.0), (dedans, 0, -4.0)), ((-dedans, 0, -40.0), (dedans, 0, -40.0)), ((dedans, 0, -4.0), (-dedans, 0, -4.0))):
        appareiller(b, Mur(a, z, haut), 0, haut, rng, 1.10, (1.6, 3.2), mat, tint, (0.0, 0.04), 0.03, 0.02, spread=0.10, fond=joint)
    appareiller(b, Mur((XS, 0, -44.0), (-XS, 0, -44.0), haut), 0, haut, rng, 1.10, (1.6, 3.2), mat, tint, (0.0, 0.04), 0.03, 0.02, spread=0.10, fond=joint)
    dallage(b, -dedans, dedans, -4.0, -40.0, 0.03, rng, mat, np.asarray(tint) * 0.8, (3.0, 3.0))
    return b
