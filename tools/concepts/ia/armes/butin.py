"""L'atelier du butin posé au sol (76 à 81) : rouleaux de lin, tissus noués, herbes, pains, verres et flammes. Repère d'un objet au sol :
son milieu à l'origine, +y en haut, sa face vers -z ; les tailles sont celles d'aujourd'hui (src/view/loot_view.gd), plus grandes que nature
pour se voir de loin."""
from teintes import *  # noqa: F401,F403

LIN = ((150, 140, 118), (206, 197, 174))
GARANCE = (138, 34, 30)                                                    # le rouge de garance des lisières


def rouleau(bag, mat, c, axe, r, long, sides=22, up=Y, creux=0.10):
    """Une bande roulée serré : flancs un peu creusés, bords ronds. S suit le profil : flanc, bande, flanc."""
    e = 0.012
    prof = [(0.0006, r * creux), (r * 0.30, r * creux * 0.72), (r * 0.72, r * 0.02), (r - e * 0.5, 0.0), (r, e), (r * 1.006, long / 2), (r, long - e), (r - e * 0.5, long), (r * 0.72, long - r * 0.02), (r * 0.30, long - r * creux * 0.72), (0.0006, long - r * creux)]
    a = L.unit(np.asarray(axe, float))
    O.lathe(bag, mat, np.asarray(c, float) - a * long / 2, a, prof, sides, up, wobble=lambda t, k: 1 + 0.010 * np.sin(3 * t + k) + 0.006 * np.sin(7 * t))


def lin(r, long, seed=1, teinte=LIN, lisere=GARANCE, tours=11, tache=0.25):
    """La toile d'un rouleau : tissage, spirale des tours sur les flancs, une lisière rouge à chaque bord."""
    def peint_(t):
        flanc = r + 0.003
        s1 = np.where(t.S < flanc, t.S, np.where(t.S > flanc + long, 2 * flanc + long - t.S, -1.0))                       # rayon sur un flanc, -1 sur la bande
        n, m = bruit(t, 14, 3, seed + 1), bruit(t, 70, 2, seed + 2)
        c, h = Mt.cloth(t, teinte[1], teinte[0], 'toile', 0.0042, wear=0.5, dirt=tache * 0.6, seed=seed)
        x = t.S - flanc
        bord_ = np.minimum(x, long - x)
        if lisere is not None:
            for at, w in ((0.026, 0.0052), (0.040, 0.0020)):
                on = L.step(w + 0.0008, w - 0.0008, np.abs(bord_ - at)) * (s1 < 0)
                c = L.mix(c, np.asarray(lisere, F) * (0.9 + 0.35 * m)[:, None].clip(0.6, 1.3), on * 0.92)
        k = s1 / (r / tours) + t.V / (math.tau * r) + 0.10 * n
        y = k - np.floor(k)
        ligne = L.step(0.24, 0.05, np.minimum(y, 1 - y))
        side = L.mix(teinte[0], teinte[1], np.clip(0.55 + 0.4 * n + 0.25 * m + 0.3 * np.sin(y * math.pi), 0, 1)) * (1 - 0.46 * ligne)[:, None]
        on = (s1 >= 0).astype(F)
        c = L.mix(c, side, on)
        c = L.mix(c, (122, 100, 70), L.step(0.25, 0.75, n + 0.3 * m) * tache * 0.6)
        return c * (1 - 0.30 * t.D)[:, None], h * (1 - on) - 0.0016 * ligne * on
    return peint_


def pan(bag, mat, points, out, large, seed=1, plis=0.010, n=22, cols=9, epais=0.0030, effiloche=0.0):
    """Le bout libre d'une bande : une nappe étroite qui ondule. points : son milieu ; out : son endroit ; large : demi-largeur."""
    rnd = np.random.default_rng(seed)
    P_ = L.spline(np.asarray(points, float), n)
    T_ = L.unit(np.gradient(P_, axis=0))
    N_ = np.broadcast_to(np.asarray(out, float), P_.shape) if np.ndim(out) == 1 else L.spline(np.asarray(out, float), n)
    N_ = L.unit(N_ - T_ * (N_ * T_).sum(1, keepdims=True))
    B_ = np.cross(T_, N_)
    u = np.linspace(-1, 1, cols)
    w = np.linspace(0, 1, n)
    ph = rnd.uniform(0, 6)
    onde = plis * np.sin(u[None] * 3.2 + w[:, None] * 5.0 + ph) * np.clip(w[:, None] * 2.2, 0, 1)
    G = P_[:, None] + B_[:, None] * (u[None] * large)[..., None] + N_[:, None] * onde[..., None]
    if effiloche:
        G[-1] += T_[-1] * rnd.uniform(-effiloche, effiloche, cols)[:, None]
    S = L.arc_length(P_)
    full = np.concatenate([G + N_[:, None] * epais / 2, (G - N_[:, None] * epais / 2)[:, ::-1]], 1)
    V = np.append(np.concatenate([(u + 1) * large, 2 * large + 0.003 + (u + 1) * large]), 4 * large + 0.006)
    bag.grid(mat, full, S, V, closed=True, caps=True)


def toile_pan(large, seed=1, teinte=LIN, lisere=GARANCE):
    """La toile d'un pan (V : 0 à 4 fois la demi-largeur, endroit puis envers)."""
    def peint_(t):
        c, h = Mt.cloth(t, teinte[1], teinte[0], 'toile', 0.0042, wear=0.5, dirt=0.15, seed=seed)
        v = np.where(t.V > 2 * large + 0.0015, 4 * large + 0.003 - t.V, t.V)
        d = np.minimum(v, 2 * large - v)
        if lisere is not None:
            for at, w in ((0.026, 0.0052), (0.040, 0.0020)):
                c = L.mix(c, np.asarray(lisere, F) * (0.95 + 0.3 * bruit(t, 70, 2, seed + 2))[:, None], L.step(w + 0.0008, w - 0.0008, np.abs(d - at)) * 0.92)
        return c, h
    return peint_


def enveloppe(centres, axe, ecart=0.0):
    """Ce qui serre plusieurs rouleaux de même axe. centres : [(point, rayon)…]. Rend f(angles) -> (points, normales), l'angle tournant
    autour de l'axe depuis « u » vers « w » (objets.basis)."""
    a, u, w = O.basis(axe)
    c = np.array([p for p, _ in centres], float)
    rr = np.array([k for _, k in centres], float)
    m = c.mean(0)

    def ligne(q):
        q = np.atleast_1d(np.asarray(q, float))
        fd = np.cos(q)[:, None] * u + np.sin(q)[:, None] * w
        i = np.argmax(fd @ (c - m).T + rr, 1)
        flat = c[i] - a * ((c[i] - m) @ a)[:, None]
        return flat + fd * (rr[i] + ecart)[:, None], fd
    return ligne


def tour_de_corde(bag, mat, centres, corde, axe=Z, n=40, lift=0.0):
    """Une corde qui serre plusieurs rouleaux de même axe : droite d'un rouleau à l'autre, courbe autour de chacun."""
    a, _, _ = O.basis(axe)
    pts, _ = enveloppe(centres, axe, corde * 0.8 + lift)(np.linspace(0, math.tau, 720, endpoint=False))
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([pts, pts[:1]]), axis=0), axis=1))])
    at = np.linspace(0, s[-1], n, endpoint=False)
    P_ = np.stack([np.interp(at, s, np.append(pts[:, k], pts[0, k])) for k in range(3)], 1)
    K.closed_tube(bag, mat, P_, corde, 6, a, ref=K.CORD)
    return P_


def noeud(bag, mat, at, normal, side, r, taille=0.034, bouts=(0.10, 0.085), n=9, seed=2):
    """Un nœud de corde à deux boucles et deux bouts qui pendent."""
    at, nrm = np.asarray(at, float), L.unit(np.asarray(normal, float))
    s = L.unit(np.asarray(side, float) - nrm * (np.asarray(side, float) @ nrm))
    b = np.cross(nrm, s)
    b = b if b[1] > 0 else -b
    K.ball(bag, mat, at + nrm * r * 0.9, r * 1.75, s, 6, 9, 1.1)
    for k in (-1, 1):
        loop = [at + nrm * r, at + s * k * taille * 0.55 + b * taille * 0.42 + nrm * r * 2.2, at + s * k * taille * 1.25 + b * taille * 0.20 + nrm * r * 2.0, at + s * k * taille * 1.05 - b * taille * 0.30 + nrm * r * 1.4, at + s * k * taille * 0.35 - b * taille * 0.10 + nrm * r * 1.2]
        L.tube(bag, mat, loop, r, 6, n=14, ref=K.CORD)
        ln = bouts[(k + 1) // 2]
        L.tube(bag, mat, [at + nrm * r, at + s * k * taille * 0.35 - b * ln * 0.35 + nrm * r * 2.4, at + s * k * taille * 0.55 - b * ln * 0.75 + nrm * r * 1.6, at + s * k * taille * 0.45 - b * ln + nrm * r * 1.0], [r, r, r, r * 0.8], 6, n=10, ref=K.CORD)


def achillee(bag, foot, way, up, long, seed=1, fleurs=9, tige='tige_herbe', feuille='feuille_herbe', fleur='fleur_herbe', r=0.0036):
    """Un brin d'herbe à soigner : tige, feuilles finement découpées, une ombelle de petites fleurs."""
    rnd = np.random.default_rng(seed)
    w, u = L.unit(np.asarray(way, float)), np.asarray(up, float)
    u = L.unit(u - w * (u @ w))
    s = np.cross(w, u)
    o = np.asarray(foot, float)
    line = L.spline([o, o + w * long * 0.5 + u * long * 0.03, o + w * long + u * long * 0.10], 12)
    L.tube(bag, tige, line, np.linspace(r, r * 0.6, 12), 5)
    for k in range(6):
        i = 1 + k
        a = k * 2.4
        d = L.unit(s * math.cos(a) * 1.0 + u * (0.55 + 0.25 * math.sin(a)) + w * 0.75)
        ln = long * (0.30 - 0.022 * k)
        p = line[i]
        c = L.unit(np.cross(d, w))
        prof = [(0.0, 0.10), (0.22, 0.72), (0.5, 1.0), (0.8, 0.62), (1.0, 0.04)]
        G = np.array([[p + d * ln * q - c * ln * 0.17 * h - w * ln * 0.10 * q * q, p + d * ln * q + u * ln * 0.03 * h, p + d * ln * q + c * ln * 0.17 * h - w * ln * 0.10 * q * q] for q, h in prof])
        bag.grid(feuille, np.concatenate([G, G[:, ::-1] - u * 0.0016], 1), np.array([q for q, _ in prof]), np.array([0, 0.5, 1.0, 1.0, 0.5, 0.0, 0.0]), closed=True, caps=False)
    top = line[-1]
    for k in range(fleurs):
        a, q = k * 2.39996, math.sqrt((k + 0.5) / fleurs)
        p = top + (s * math.cos(a) + u * math.sin(a)) * long * 0.17 * q + w * long * (0.075 - 0.05 * q * q)
        L.tube(bag, tige, [line[-2], top - w * long * 0.02, p], [r * 0.5, r * 0.45, r * 0.35], 3)
        K.ball(bag, fleur, p, long * 0.052 * rnd.uniform(0.85, 1.15), w, 4, 7, 0.55)


def herbes(e, seed=5, fleur=((166, 160, 140), (222, 218, 200)), vert_=((40, 52, 34), (92, 108, 70))):
    """Les matières d'achillee."""
    e.recipes['tige_herbe'] = lambda t: (L.mix((58, 62, 38), (112, 108, 66), np.clip(0.5 + 0.6 * bruit(t, 60, 2, seed), 0, 1)), 0 * t.S)

    def feuille_(t):
        v = np.abs(t.V - 0.5) * 2
        dents = np.sin((t.S * 34 - v * 5) * math.tau * 0.5)
        c = L.mix(vert_[0], vert_[1], np.clip(0.45 + 0.35 * dents + 0.3 * bruit(t, 40, 2, seed + 1), 0, 1))
        return L.mix(c, (126, 132, 88), L.step(0.16, 0.04, v)), 0 * v
    e.recipes['feuille_herbe'] = feuille_

    def fleur_(t):
        d, _, k = L.pmap(lambda p: L.cells(p, 230, seed + 2), t.P)
        c = L.mix(fleur[0], fleur[1], np.clip(0.7 - 0.6 * d + 0.3 * k, 0, 1))
        return L.mix(c, (178, 148, 70), L.step(0.22, 0.10, d) * (k > 0.45)), (0.0004 * (1 - d)).astype(F)
    e.recipes['fleur_herbe'] = fleur_


def flamme(g, base, haut, r, seed=1, langues=5, tors=0.9):
    """Sculpte une flamme : un cœur en goutte et des langues qui montent en tournant."""
    b = np.asarray(base, float)
    rnd = np.random.default_rng(seed)
    g.path([b + [0, haut * q, 0] + np.array([math.cos(q * 3 + seed), 0, math.sin(q * 3 + seed)]) * r * 0.16 * q for q in (0.10, 0.30, 0.52, 0.76, 1.0)], np.array([0.62, 0.86, 0.62, 0.32, 0.05]) * r, r * 0.25, 22)
    for k in range(langues):
        a = k / langues * math.tau + rnd.uniform(-0.3, 0.3)
        h = haut * rnd.uniform(0.55, 0.86)
        pts = [b + np.array([math.cos(a + tors * q) * r * (0.52 + 0.42 * math.sin(q * math.pi * 0.9)), haut * 0.08 + h * q, math.sin(a + tors * q) * r * (0.52 + 0.42 * math.sin(q * math.pi * 0.9))]) for q in (0.0, 0.25, 0.5, 0.75, 1.0)]
        g.path(pts, np.array([0.40, 0.42, 0.30, 0.16, 0.03]) * r, r * 0.16, 18)


def feu_blanc(base, haut, seed=3, coeur=(216, 230, 238), corps=(112, 154, 184), pointe=(34, 78, 128)):
    """La flamme d'une âme : blanche au cœur, bleue vers ses pointes et ses creux. Matière « lueur_… » : elle luit la nuit. Le jeu ajoute 1,3 fois
    cette couleur à la lumière du jour : la peindre sombre, sinon tout devient blanc."""
    b = np.asarray(base, F)

    def peint_(t):
        q = np.clip((t.P[:, 1] - b[1]) / haut, 0, 1)
        n = L.pmap(lambda p: L.fbm(p, 1.0, 3, seed), (t.P * np.array([22, 7, 22], F)).astype(F))
        k = np.clip(q * 1.05 + 0.38 * n - 0.10 + 0.30 * (1 - t.O) + 0.20 * L.step(20, -160, t.C1), 0, 1)
        c = L.mix(coeur, corps, L.step(0.10, 0.52, k))
        return L.mix(c, pointe, L.step(0.55, 1.0, k)), 0 * q
    return peint_
