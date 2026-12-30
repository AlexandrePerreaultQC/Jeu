"""Les bâtiments de ferme du jeu (planches 105 et 106), d'après leur plan : deux granges et trois écuries.
Le porche de la grange, son pigeonnier et son clocheton ont leur boîte dans src/world/home_families.gd (PARTS). Rien ne traîne devant les
portes : barres d'attache, foin et abreuvoirs sont des objets du jeu, posés par lui."""
from bourgs import MORTIER, a_la_porte, coucher
from chaumieres import filet_du_toit
from e90_puits import bordage_retourne
from e92_lanternes import lanterne_du_bourg, potence_dragon
from e105_grange import pigeonnier
from manoirs import ajouts, perron
from noble import *  # noqa: F401,F403
from plan_de_maison import *  # noqa: F401,F403
from sellerie import *  # noqa: F401,F403


def milieu(q):
    """Le milieu d'une boîte, vu de dessus, et ses trois tailles."""
    return (q[0] + q[3]) / 2, (q[2] + q[5]) / 2, q[3] - q[0], q[4] - q[1], q[5] - q[2]


def travees(m, f, sp, demi, pas):
    """Des poteaux à peu près réguliers, écartés de ce qui perce le mur."""
    libre = lambda s, r=0.10: all(s < q[0] - r or s > q[1] + r for q in m.trous) and not (m is f and abs(s - sp) < demi + 0.30)
    n = max(2, int(round(m.long / pas)))
    ici = [s if libre(s) else min((q for q in np.arange(0.3, m.long - 0.3, 0.05) if libre(q, 0.14)), key=lambda q: abs(q - s)) for s in np.linspace(0.10, m.long - 0.10, n + 1)[1:-1]]
    return [0.10] + ici + [m.long - 0.10]


# --- 105.2 La grange des moissons -----------------------------------------------------------------------------------------

def des_moissons(e, mai):
    b, rng, t, H = e.partie('maison'), e.rng, mai.t, mai.H
    BRUN, CR, RO = np.array((0.50, 0.42, 0.40)), np.array((0.95, 0.92, 0.84)), np.array((1.0, 0.92, 0.90))
    TU, PI, BR = np.array((0.60, 0.43, 0.37)), np.array((0.80, 0.78, 0.74)), np.array((0.60, 0.40, 0.33))
    f, sp, demi = a_la_porte(mai)
    bat = dict(tint=RO, croix=CR, mat='rouge')
    porte_de_grange(b, f, sp, 2 * demi, mai.p['door_h'], rng, bat, ('blanc', CR), mur_=('blanc', CR * 0.8), large=0.18, n=0.03, profond=t)
    vol = dict(tint=RO, mat='rouge', sorte='z', ferrure=None, ouvert=172)
    fl = dict(tons=((0.98, 0.80, 0.44), (1.0, 0.98, 0.94), (0.98, 0.50, 0.42)), bac=('chene', MIEL), haut=(0.10, 0.17))
    for m in mai.murs:
        for s, y, w, h in m.fenetres:
            glisse = m is f and abs(s - sp) < 3 * demi + 0.8                                                       # la grande porte roule devant ce mur-là
            fenetre(b, m, s, y, w, h, rng, ('blanc', CR), t, 0.12, 0.055, volets=None if m.cote == 1 or glisse else vol, fleurs=fl if m.cote == 0 else None, mur_=('blanc', CR * 0.8), linteau=0.04, vb=Bag())
    droite = next(m for m in pignons(mai) if m.cote == 2)
    fenil(b, droite, droite.long / 2, H + 0.18, 1.15, 1.25, rng, ('blanc', CR), bat, saillie=1.10, bois=('chene', BRUN))
    for m in mai.murs:
        appareiller(b, m.decale(0.07), PIED, 0.34, rng, 0.17, (0.42, 0.80), 'taille', PI * 0.95, (0.0, 0.02), 0.020, 0.010, 0.05, fond=MORTIER, mousse=0.10)
        appareiller(b, m.decale(0.03), 0.34, 0.98, rng, 0.080, (0.20, 0.25), 'tuile', BR, (0.0, 0.006), 0.005, 0.011, 0.13, 0.02, fond=MORTIER)
        bardage(b, m, mai.dessus(m), 'rouge', RO, 0.24, 0.05, 0.007, rng, lambda s: 0.98, spread=0.08)
        for u, v in ([(0, m.long)] if m is not f else [(0, sp - demi - 0.19), (sp + demi + 0.19, m.long)]):
            piece(b, m, (u, 1.0), (v, 1.0), 0.15, 0.16, BRUN, rng, 0.085)
        piece(b, m, (0, H - 0.10), (m.long, H - 0.10), 0.20, 0.16, BRUN, rng, 0.085)
        for s in travees(m, f, sp, demi, 2.6):
            piece(b, m, (s, 1.0), (s, H), 0.18, 0.15, BRUN, rng, 0.080)
            for sg in (-1, 1):                                                                                    # les écharpes en haut des poteaux
                q = s + sg * 0.72
                if 0.1 < q < m.long - 0.1 and not (m is f and abs(q - sp) < 1.0):
                    piece(b, m, (s, H - 0.88), (q, H - 0.18), 0.12, 0.13, BRUN, rng, 0.070, arc=0.06 * sg)
        if m.pignon:
            frise(b, 2, 'arcs', m.at(0.35, H - 0.10, 0.087), m.at(m.long - 0.35, H - 0.10, 0.087), m.n, 0.15, GRAVE[2])
    a, T = mai.ailes[0], Bag()
    c = a.c
    y = couvrir(T, c, rng, 0.45, 0.45, 'tuile', TU, 0.225, 0.20, 0.018, 'ecaille', 0.10, 0.10, 0.016, bois=('chene', BRUN), coule=0.0)
    faitieres(T, c, rng, y, 0.45, 0.14, 0.36, 'tuile', TU * 1.02, 0.0)
    rives(T, c, rng, y, 0.45, 0.45, 0.28, 0.055, 'blanc', CR, None, coule=0.0)
    for q in ajouts(mai, 'dovecote'):
        x, _, w, _, _ = milieu(q)
        pigeonnier(T, None, c, x, rng, q[1], w - 0.14, 1.72, BRUN, CR, dict(mat='tuile', tint=TU, rang=0.17, large=0.15))
        for x_, cap in ((x + 1.9, 150), (x + 2.35, 30), (x + 6.6, 200)):
            sculpture(T, 'corbeau', 'blanc', (x_, y + 0.05, 0), (math.cos(math.radians(cap)), 0, math.sin(math.radians(cap))), UP, 0.32, (0.92, 0.92, 0.94), 700)
    # --- le porche charretier, sur ses bras, et sa gerbe
    porche = ajouts(mai, 'porch')[0]
    x0, z0, larg, avance = mai.p['door_x'], mai.p['door_z'], (porche[3] - porche[0]) / 2, porche[5] - porche[2]
    cv = dict(mat='tuile', tint=TU, rang=0.20, large=0.19, forme='ecaille', mousse=0.05)
    _, yp = pignon_avant(T, c, x0, rng, larg, avance - 0.06, porche[1] + 0.10, 1.0, cv, ('blanc', CR), ('chene', BRUN), 0.0, None, 0.24)
    mai.poser_toit(b, T, 0, 0.10)
    yb, zp = porche[1] + 0.20, z0 + avance - 0.26
    for sg in (-1, 1):
        x = x0 + sg * (larg - 0.32)
        poutre(b, 'chene', (x, yb, z0 - 0.05), (x, yb, zp + 0.14), 0.18, 0.20, UP, BRUN, 0.02, rng, bouts=1)
        poutre(b, 'chene', (x, yb - 1.10, z0 + 0.09), (x, yb + 0.04, z0 + 0.09), 0.18, 0.14, Z, BRUN, 0.02, rng)
        poutre(b, 'chene', (x, yb - 0.98, z0 + 0.10), (x, yb - 0.02, zp - 0.10), 0.14, 0.14, X, BRUN, 0.02, rng)
    poutre(b, 'chene', (x0 - larg + 0.06, yb + 0.04, zp), (x0 + larg - 0.06, yb + 0.04, zp), 0.20, 0.24, UP, BRUN, 0.02, rng, bouts=1)
    frise(b, 2, 'pampre', (x0 - larg + 0.2, yb + 0.04, zp + 0.103), (x0 + larg - 0.2, yb + 0.04, zp + 0.103), Z, 0.18, GRAVE[2])
    hp = yp - (yb + 0.16)
    f_, planches = Mur((x0 - hp, yb + 0.16, zp - 0.02), (x0 + hp, yb + 0.16, zp - 0.02), 0.0, 1.0), Bag()
    Ch.boarding(planches, f_.at, f_.n, (lambda s: float(f_.top(s)) - 0.06), f_.long, (), 'blanc', CR, 0.19, 0.04, 0.006, rng, lambda s: 0.0, 0.0, False, spread=0.05)
    ajoute(b, planches, de_loin.TOUT)
    gerbe(b, (x0, yb + 0.30, zp + 0.16), 1.0, 0.17, rng, (1.0, 0.90, 0.62), (0.72, 0.12, 0.09))
    b.merge(lanterne_du_bourg(0.62, rng), (x0, yb - 0.06, zp - 0.05))
    perron(b, mai, rng, PI, 'taille', 2.3)
    dedans_de_maison(b, mai, 2, rng)


# --- 105.3 La grange des embruns --------------------------------------------------------------------------------------------

def clins(b, m, H, rng, mat, tint, bas, large=0.20):
    """Un mur de planches couchées, pignon compris, et sa surface de loin."""
    haut = float(m.top(m.long / 2))
    span = lambda y: (0.0, m.long) if y <= m.haut or not m.pignon else ((y - m.haut) / m.pignon, m.long - (y - m.haut) / m.pignon)
    plein = Bag()
    Ch.siding(plein, m.at, m.n, span, haut, m.trous, mat, tint, large, rng, 0.024, bas, 0.09)
    return de_loin.a_plat(b, plein, 'bardage', lambda sac, ton: coucher(crepir(sac, m, ton, 'bardage', bas, haut, None, 0.0, 3.0, 0.0), 'bardage'), m.n)


def des_embruns(e, mai):
    b, rng, t, H = e.partie('maison'), e.rng, mai.t, mai.H
    BL, RO, GR = np.array((0.95, 0.95, 0.92)), np.array((0.86, 0.80, 0.80)), np.array((0.72, 0.73, 0.75))
    TOIT, ZINC = np.array((0.66, 0.70, 0.73)), (0.42, 0.44, 0.47)
    f, sp, demi = a_la_porte(mai)
    bat = dict(tint=RO, croix=BL, mat='rouge')
    porte_de_grange(b, f, sp, 2 * demi, mai.p['door_h'], rng, bat, ('blanc', BL), mur_=('blanc', BL * 0.8), n=0.02, large=0.18, fer=ZINC, profond=t)
    vol = dict(tint=BL, mat='blanc', sorte='z', ferrure=None, ouvert=170)
    for m in mai.murs:
        for s, y, w, h in m.fenetres:
            fenetre(b, m, s, y, w, h, rng, ('blanc', BL), t, 0.11, 0.06, volets=vol if m.cote in (2, 3) or (m is f and abs(s - sp) > 3 * demi + 0.8) else None, mur_=('blanc', BL * 0.8), linteau=0.05, vb=Bag())
    droite = next(m for m in pignons(mai) if m.cote == 2)
    fenil(b, droite, droite.long / 2, H + 0.18, 1.15, 1.25, rng, ('blanc', BL), bat, (0.90, 0.92, 0.80), saillie=1.10, bois=('bois', DERIVE), fer=ZINC)
    for m in mai.murs:
        clins(b, m, H, rng, 'rouge', RO, 0.52)
        moellons(b, m.decale(0.07), PIED, 0.58, rng, (0.58, 0.30), GR, profond=(0.03, 0.11), mousse=0.18, chaux=0.0)
        for s in (0.10, m.long - 0.10):
            piece(b, m, (s, 0.55), (s, m.haut), 0.22, 0.10, BL, rng, 0.06, 'blanc')
        piece(b, m, (0, H - 0.09), (m.long, H - 0.09), 0.20, 0.10, BL, rng, 0.06, 'blanc')
        if m.pignon:
            frise(b, 3, 'cordage', m.at(0.3, H - 0.09, 0.062), m.at(m.long - 0.3, H - 0.09, 0.062), m.n, 0.13, (0.80, 0.86, 0.86))
    a, T = mai.ailes[0], Bag()
    c = a.c
    y = couvrir(T, c, rng, 0.45, 0.45, 'bois', TOIT, 0.25, 0.20, 0.020, 'droit', 0.08, 0.10, 0.012, bois=('blanc', BL * 0.8), coule=0.0, vert=(0.78, 0.86, 0.60))
    faitieres(T, c, rng, y, 0.45, 0.12, 0.8, 'bois', TOIT * 0.92, 0.0, mortier=(0.4, 0.42, 0.44))
    rives(T, c, rng, y, 0.45, 0.45, 0.28, 0.055, 'blanc', BL, None, coule=0.0)
    for q in ajouts(mai, 'cupola'):                                                                                # le clocheton de lattes, sa baleine au vent
        x, _, w, _, _ = milieu(q)
        q0, hh = w - 0.10, 1.65
        tour = Corps(q0, q0, hh, 0.0, (x, 0), q[1])
        for m in tour.murs:
            clins(T, m, hh, rng, 'blanc', BL, 0.0, 0.15)
            for s in (0.07, m.long - 0.07):
                piece(T, m, (s, 0), (s, hh), 0.15, 0.10, BL, rng, 0.055, 'blanc')
            poser_vantail(T, m, m.long / 2 - 0.43, 0.76, 0.035, vantail(rng, 0.86, 0.72, (0.62, 0.70, 0.72), 'blanc', 'lames'), 0)
            piece(T, m, (0, hh - 0.06), (m.long, hh - 0.06), 0.13, 0.12, BL, rng, 0.07, 'blanc')
        fleche(T, (x, 0), q0 / 2 + 0.22, q[1] + hh - 0.05, q[1] + hh + 1.05, rng, 4, mat='bois', tint=TOIT, rang=0.16, large=0.15)
        girouette(T, (x, q[1] + hh + 1.0, 0), rng, 'poisson', 1.35, 20)
    mai.poser_toit(b, T, 0, 0.10)
    demi_barque(b, f, f.long - 1.02, rng, BL)
    for sg in (-1, 1):                                                                                             # les bouées pendues à chaque pignon
        m = next(q for q in pignons(mai) if q.cote == (2 if sg > 0 else 3))
        for s, yy, ton in ((1.0, 2.5, (0.70, 0.22, 0.17)), (1.45, 2.2, BL), (1.9, 2.5, (0.30, 0.44, 0.48))):
            tournage(b, 'blanc', [(0.0, -0.22), (0.07, -0.20), (0.13, -0.05), (0.13, 0.08), (0.05, 0.22), (0.0, 0.23)], m.at(s, yy, 0.17), UP, 12, ton, rng)
            cord(b, [m.at(s, yy + 0.22, 0.17), m.at(s, yy + 0.52, 0.05)], 0.010, 5, 0.9)
    perron(b, mai, rng, GR * 1.08, 'taille', 2.2)
    dedans_de_maison(b, mai, 3, rng)


def demi_barque(b, m, s, rng, BL):
    """Une demi-barque pendue à plat contre le mur, la quille dehors."""
    SAR = (0.30, 0.44, 0.48)

    def S(u, f):
        u, f = np.broadcast_arrays(np.asarray(u, float), np.asarray(f, float))
        g = np.maximum(np.sin(np.clip(u * 0.52, 0, 1) * np.pi), 0) ** 0.62 * 0.95 + 0.04
        a = f * np.pi / 2
        return np.stack([2.5 * u - 0.25 * np.sin(a) * (1 - u) ** 2, (0.30 * g + 0.04) * np.sin(a) ** 0.90, 0.60 * g * np.cos(a) ** 0.78], -1)
    q = Bag()
    bordage_retourne(q, S, 7, ((0.24, 0.42, 0.45), BL, BL * 0.98, SAR, BL, BL * 0.97, BL * 0.95), rng)
    quille = np.stack([S(u, 1.0) for u in np.linspace(0.0, 1.0, 13)]) + (0, 0.030, 0)
    prisme(q, 'bois', quille, pan(0.07, 0.11, 0.012), Z, np.asarray(DERIVE) * 0.92, None, rng)
    for sg in (1, -1):
        prisme(q, 'blanc', np.stack([S(u, 0.0) for u in np.linspace(0.0, 1.0, 15)]) * (1, 1, sg) + (0, 0.02, sg * 0.014), pan(0.07, 0.07, 0.010), Y, SAR, None, rng)
    b.merge(q, m.at(s, 3.02, 0.08), matrix=np.stack([-UP, m.n, np.cross(-UP, m.n)], 1))
    return b


# --- Les écuries -------------------------------------------------------------------------------------------------------------

def bas_de_porte(b, m, s, rng, *a, **k):
    """Sous chaque fenêtre de la façade, le bas d'une porte de stalle, fermé."""
    porte_coupee(b, m, s, 1.12, 0.94, rng, *a, **k)


def aux_tetes_de_bois(e, mai):
    """106.1"""
    b, rng, t, H = e.partie('maison'), e.rng, mai.t, mai.H
    F, LO, TOIT = np.asarray(FUME), np.array((0.62, 0.58, 0.58)), np.array((0.52, 0.55, 0.60))
    f, sp, demi = a_la_porte(mai)
    bord, vol = ('chene', F * 0.7), dict(tint=F * 0.88, sorte='planches', ferrure=(FER, 'lance'), ouvert=162)

    def une_porte(m, s, w, h, droite, angle):
        porte(b, m, s, w, h, rng, ('chene', F * 0.98), ('chene', F), 0.30, ouverte=mai.gonds(m, True)[1], deux=True, ferrure=(FER, 'crosses'), mur_=bord, linteau=0.10, sors=0.12, profond=t, seuil=None, gonds=t + 0.05)
        for sg in (-1, 1):
            q = s + sg * (w / 2 + 0.15)
            frise(b, 1, 'tresse', m.at(q, h - 0.08, 0.122), m.at(q, 0.14, 0.122), m.n, 0.23, GRAVE[1])
            u, v = sorted((s + sg * 0.42, s + sg * (w / 2 + 0.28)))
            frise(b, 1, 'runes', m.at(u, h + 0.15, 0.142), m.at(v, h + 0.15, 0.142), m.n, 0.22, GRAVE[1])
        fer_a_cheval(b, m.at(s, h + 0.17, 0.16), m.n, UP, 0.46, 'forge', FER_CLAIR)

    ouvertures(b, mai, rng, une_porte, lambda m, s, y, w, h: fenetre(b, m, s, y, w, h, rng, ('chene', F), t, mur_=bord, linteau=0.08, volets=vol, sors=0.12, n=0.04, vb=Bag()))
    for s, *_ in f.fenetres:
        bas_de_porte(b, f, s, rng, F * 0.95, F * 1.30, 'chene', 'chene', ('chene', F * 1.05), n=0.16, y=0.03)
    for i, m in enumerate(mai.murs):
        pair = m.cote in (0, 1)
        moellons(b, m.decale(0.10), PIED, 0.42, rng, (0.60, 0.34), (0.62, 0.64, 0.68), profond=(0.04, 0.13), mousse=0.40)
        rondins(b, m, 0.40, H - 0.02 if pair else H - 0.30, 0.145, rng, LO, depasse=0.36, decale=0.0 if pair else 0.145, bout=(0.80, 0.72, 0.64))
        if m.pignon:                                                                                              # le haut du pignon : planches debout
            avant = Mur(m.at(0, 0, 0.13), m.at(m.long, 0, 0.13), m.haut, m.pignon)
            bardage(b, avant, (lambda s, m=m: float(m.top(s)) - 0.02), 'chene', F * 1.10, 0.25, 0.05, 0.008, rng, lambda s: H - 0.16, spread=0.12)
            piece(b, m, (0.05, H + 0.10), (m.long - 0.05, H + 0.10), 0.22, 0.16, F, rng, 0.25)
            frise(b, 1, 'spirales', m.at(0.4, H + 0.10, 0.252), m.at(m.long - 0.4, H + 0.10, 0.252), m.n, 0.17, GRAVE[1])
            fer_a_cheval(b, m.at(m.long / 2, H + 1.15, 0.17), m.n, UP, 0.62, 'forge', FER_CLAIR)
    c, T = mai.ailes[0].c, Bag()                                                                                   # le toit de bardeaux moussus, les têtes de cheval croisées
    y = couvrir(T, c, rng, 0.50, 0.50, 'chene', TOIT, 0.29, 0.23, 0.026, 'pointu', 0.42, 0.13, 0.014, bois=('chene', F), coule=0.0, vert=(0.66, 0.74, 0.50))
    faitieres(T, c, rng, y, 0.50, 0.13, 0.9, 'chene', TOIT * 0.9, 0.0, mortier=(0.3, 0.3, 0.32))
    for p, u, o, sz in rives(T, c, rng, y, 0.50, 0.50, 0.34, 0.07, 'chene', F * 1.05, (1, 'tresse', GRAVE[1]), 0.62, coule=0.0):
        ex = np.array((0, 0, -float(sz)))
        tete_de_cheval(T, p - u * 0.10 - ex * 0.02, ex, UP * 0.92 + ex * 0.10, 0.98, 'chene', F * 1.15, 0.075)
    mai.poser_toit(b, T, 0, 0.10)
    for sg in (-1, 1):
        potence_dragon(o_ := Bag(), rng)
        b.merge(o_, f.at(sp + sg * (demi + 0.56), 2.62, 0.14), scale=0.8)
        fer_a_cheval(b, f.at(sp + sg * (demi + 0.66), 1.60, 0.16), f.n, UP, 0.24, 'forge', FER)
    q = f.at(sp, 0.0, 0.62)
    dalles(b, [(q[0], q[2], 2.8, 0.60)], rng, (0.62, 0.64, 0.68))
    dedans_de_maison(b, mai, 1, rng, terre=True)


def du_relais(e, mai):
    """106.2"""
    b, rng, t, H = e.partie('maison'), e.rng, mai.t, mai.H
    BRUN, ROUGE = np.array((0.46, 0.42, 0.42)), np.array((0.52, 0.17, 0.135))
    CR, CL = np.array((0.93, 0.88, 0.77)), np.array((0.95, 0.90, 0.80))
    PI, TU, BR = np.array((0.82, 0.79, 0.73)), np.array((0.60, 0.42, 0.36)), np.array((0.62, 0.41, 0.33))
    f, sp, demi = a_la_porte(mai)
    vol = dict(tint=ROUGE, mat='blanc', sorte='z', ferrure=None, ouvert=170)

    def une_porte(m, s, w, h, droite, angle):
        porte(b, m, s, w, h, rng, ('blanc', ROUGE), arc=0.10, ouverte=mai.gonds(m, True)[1], ferrure=((0.56, 0.52, 0.44), 'crosses'), mur_=('taille', PI * 0.8), deux=True, encadre=False, seuil=None, profond=t, gonds=t + 0.05)
        voussoirs(b, m, s, 0, w, h, 0.10, 0.30, 0.12, rng, 'taille', PI * 1.05, 15, cle=0.10)

    ouvertures(b, mai, rng, une_porte, lambda m, s, y, w, h: fenetre(b, m, s, y, w, h, rng, ('chene', BRUN), t, 0.11, 0.055, mur_=('crepi', CR), linteau=0.04, volets=vol, appui=m is not f, vb=Bag()))
    for s, *_ in f.fenetres:
        bas_de_porte(b, f, s, rng, ROUGE, CL, 'blanc', 'blanc', ('chene', BRUN), n=0.09, y=0.03)
    for m in mai.murs:
        crepir(b, m, CR, rng=rng, y0=0.80, sale=0.28)
        appareiller(b, m.decale(0.07), PIED, 0.34, rng, 0.17, (0.42, 0.80), 'taille', PI * 0.95, (0.0, 0.02), 0.020, 0.010, 0.05, fond=MORTIER, mousse=0.10)
        appareiller(b, m.decale(0.03), 0.34, 0.84, rng, 0.080, (0.20, 0.25), 'tuile', BR, (0.0, 0.006), 0.005, 0.011, 0.13, 0.02, fond=MORTIER)
        P_ = appuyer(m, 1.10)
        mo = motifs(m, P_, ['x', '.', 'x'], ['.', '='], '/', 0.07)
        if m is f:
            i = next(i for i in range(len(P_) - 1) if P_[i] < sp < P_[i + 1])
            for bouts, ornes in ((P_[:i + 1], mo[:i]), (P_[i + 1:], mo[i + 1:])):
                colombage(b, m, 0.86, H, bouts, ornes, rng, BRUN, 0.17, arc=0.08, sabliere=(0.16, 0.20))
        else:
            colombage(b, m, 0.86, H, P_, mo, rng, BRUN, 0.17, arc=0.08, sabliere=(0.16, 0.20))
        if m.pignon:
            colombage_pignon(b, m, H, rng, BRUN, entraits=(0.45,), montants=(-0.62, 0.62, -1.9, 1.9), arc=0.07)
            frise(b, 2, 'pampre', m.at(0.35, H - 0.10, 0.048), m.at(m.long - 0.35, H - 0.10, 0.048), m.n, 0.15, GRAVE[2])
            fer_a_cheval(b, m.at(m.long / 2, H + 0.78, 0.06), m.n, UP, 0.74, 'laiton', OR)
    c, T = mai.ailes[0].c, Bag()                                                                                   # le toit, la grande lucarne à foin
    y = couvrir(T, c, rng, 0.45, 0.45, 'tuile', TU, 0.225, 0.20, 0.018, 'ecaille', 0.08, 0.10, 0.016, bois=('chene', BRUN), coule=0.0)
    faitieres(T, c, rng, y, 0.45, 0.14, 0.36, 'tuile', TU * 1.02, 0.0)
    rives(T, c, rng, y, 0.45, 0.45, 0.28, 0.055, 'chene', BRUN * 1.1, (2, 'losanges', GRAVE[2]), coule=0.0)

    def fronton(L, q):
        n = q.long
        o = battant_croise(rng, 0.62, 1.12, ROUGE, CL, 'blanc', 'blanc', 0.09, 1, 0.04)
        for droite, x in ((False, n / 2 - 0.62), (True, n / 2 + 0.62)):
            poser_vantail(L, q, x, 0.16, 0.05, o, 0, droite)
        for s_ in (n / 2 - 0.70, n / 2 + 0.70, 0.10, n - 0.10):
            piece(L, q, (s_, 0.05), (s_, q.haut), 0.15, 0.13, BRUN, rng, 0.05)
        piece(L, q, (0, 0.06), (n, 0.06), 0.18, 0.16, BRUN * 1.05, rng, 0.07)
        for a_, z_ in (((0.18, 0.18), (n / 2 - 0.80, q.haut - 0.1)), ((n - 0.18, 0.18), (n / 2 + 0.80, q.haut - 0.1))):
            piece(L, q, a_, z_, 0.12, 0.12, BRUN, rng, 0.045)
        medaillon(L, q, n / 2, q.haut + 0.52, 0.42, rng, 2, 'soleil', (0.48, 0.14, 0.11), (0.48, 0.14, 0.11), ('laiton', OR), 0.05)
        silhouette(L, 'laiton', 'cheval', q.at(n / 2 - 0.06, q.haut + 0.22, 0.13), q.d, UP, 0.62, 0.03, OR)
        poutre(L, 'chene', q.at(n / 2, q.haut + 1.08, -0.2), q.at(n / 2, q.haut + 1.08, 0.80), 0.13, 0.15, UP, BRUN, 0.016, rng, bouts=1)
        o_ = q.at(n / 2, q.haut + 0.88, 0.68)
        tournage(L, 'chene', [(0.0, -0.03), (0.11, -0.03), (0.092, 0.0), (0.11, 0.03), (0.0, 0.03)], o_, q.d, 16, MIEL)
        planche(L, 'forge', o_ + UP * 0.16, o_ - UP * 0.04, 0.05, 0.075, q.n, FER, 0.004)

    lucarne(T, None, c, mai.p['door_x'], rng, 3.0, 1.35, 1, 0.35, 1.05, ('crepi', CR), ('chene', BRUN), dict(mat='tuile', tint=TU, rang=0.20, large=0.18, forme='ecaille', mousse=0.05), None, 'losanges', (0.20, 0.24), 0.07, rive=('chene', BRUN * 1.1), fronton=fronton, entrait=False)
    girouette(T, (-0.33 * c.W, y + 0.02, 0), rng, 'cheval', 1.30, 20)
    for sx in (-1, 1):
        epi(T, (sx * (c.W / 2 + 0.46), y + 0.05, 0), 0.80, rng, 'or', 1.0)
    mai.poser_toit(b, T, 0, 0.10)
    for sg in (-1, 1):
        q = f.at(sp + sg * (demi + 0.62), 2.72, 0.05)
        poutre(b, 'forge', q, q + f.n * 0.42, 0.03, 0.035, UP, FER, 0.004, rng)
        b.merge(lanterne_du_bourg(0.80, rng), q + f.n * 0.38 - UP * 0.04)
    fer_a_cheval(b, f.at(sp, mai.p['door_h'] + 0.32, 0.16), f.n, UP, 0.42, 'laiton', OR)
    perron(b, mai, rng, PI, 'taille', 3.2)
    dedans_de_maison(b, mai, 2, rng, terre=True)


def des_dunes(e, mai):
    """106.3"""
    b, rng, t, H = e.partie('maison'), e.rng, mai.t, mai.H
    BL, BLEU, GR = np.array((0.95, 0.96, 0.94)), np.array((0.30, 0.50, 0.53)), np.array((0.70, 0.73, 0.76))
    f, sp, demi = a_la_porte(mai)
    bord, vol = ('crepi', BL), dict(tint=BLEU, mat='blanc', sorte='z', ferrure=None, ouvert=166)
    une_porte = lambda m, s, w, h, droite, angle: porte(b, m, s, w, h, rng, ('blanc', BLEU), ('bois', DERIVE), 0.18, 0.0, mai.gonds(m, True)[1], 'z', ((0.50, 0.58, 0.62), 'droit'), t, mur_=bord, linteau=0.14, deux=True, seuil=None, gonds=t + 0.05)
    ouvertures(b, mai, rng, une_porte, lambda m, s, y, w, h: fenetre(b, m, s, y, w, h, rng, ('blanc', (0.92, 0.94, 0.92)), t, 0.10, 0.06, volets=vol, mur_=bord, appui=m is not f, vb=Bag()))
    for s, *_ in f.fenetres:
        bas_de_porte(b, f, s, rng, BLEU, BL * 0.97, 'blanc', 'blanc', ('blanc', BL * 0.97), n=0.07, y=0.03)
    for m in mai.murs:
        moellons(b, m, 0.30, 9 if m.pignon else H + mai.cache, rng, (0.60, 0.34), BL, 'taille', (0.015, 0.060), 0.07, 0.03, joint=(0.93, 0.94, 0.92), chaux=0.62)
        moellons(b, m.decale(0.06), PIED, 0.34, rng, (0.60, 0.34), GR, profond=(0.03, 0.10), mousse=0.2)
        if m.pignon:
            b.merge(hippocampe(Bag(), (0, 0, 0), X, UP, 1.55, 'blanc', BLEU * 1.05), m.at(m.long / 2 - 0.05, H + 1.18, 0.16), matrix=np.stack([m.d, UP, m.n], 1))
    for p, n1, n2 in mai.angles():
        chaine_d_angle(b, p, n1, n2, 0.34, H, rng, 0.34, (0.30, 0.52), 'taille', BL, 0.05, 0.055, 0.03)
        chaine_d_angle(b, p, n1, n2, PIED, 0.34, rng, 0.40, (0.21, 0.56), 'roc', GR, 0.11, 0.05, 0.08)
    a, T = mai.ailes[0], Bag()                                                                                     # le chaume de roseau, ses cordes et ses pierres
    ch = Chaume(a.c, rng, 0.45, 0.45, 0.44, 0.30, 0.030, leve_de_porte(mai, a, 1.75, 0.26), 0.05, 0, bout=0.75)
    ch.poser(T, CHAUME_SEL, 0.26, (0.76, 0.82, 0.72), frange=0.13, serre=0.08, tache=0.12, dessous=('bois', DERIVE), brins=0.8)
    filet_du_toit(T, ch, mai, a, rng)
    mai.poser_toit(b, T, 0, 0.14)
    for sg in (-1, 1):                                                                                             # le grand fer à cheval d'os, au ras de la porte
        u = np.linspace(0, 1, 17)
        x = sp + sg * ((demi + 0.52) * np.sin(np.pi * (0.30 + 0.70 * u)) ** 0.85 + 0.03)
        x[-1] = sp + sg * 0.06
        pts = f.at(x, -0.12 + 3.42 * np.sin(u * np.pi / 2) ** 1.05, 0.36 + 0.06 * np.sin(u * 3))
        tube(b, 'os', pts, np.interp(u, (0, 0.10, 0.5, 0.9, 1), (0.19, 0.145, 0.125, 0.095, 0.070)), 11, 0, 0.72, f.n, tints(rng, IVOIRE, 0.03), rng)
    ligature(b, f.at(sp, 3.26, 0.37), f.d, 0.095, 0.28, 0.016)
    for s in (0.55, f.long - 0.55):
        q = f.at(s, 2.55, 0.0)
        poutre(b, 'bois', q, q + f.n * 0.42 + UP * 0.05, 0.07, 0.07, UP, DERIVE, 0.010, rng)
        filet_a_foin(b, q + f.n * 0.38, rng, 0.85, (0.86, 0.90, 0.78))
    q = f.at(sp, 0.0, 0.62)
    dalles(b, [(q[0], q[2], 2.6, 0.60)], rng, (0.80, 0.82, 0.84))
    dedans_de_maison(b, mai, 3, rng, {0: ch.dessous}, terre=True)
