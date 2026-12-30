"""Les maisons de bourg du jeu (planche 102), dans leurs trois styles, sur n'importe quel plan : un étage ou aucun, une aile ou deux."""
from plan_de_maison import *  # noqa: F401,F403

ARDOISE, TUILE, SARCELLE = np.array((0.70, 0.695, 0.71)), np.array((0.60, 0.43, 0.37)), np.array((0.42, 0.54, 0.53))
MORTIER = (0.52, 0.53, 0.56)                                                                                       # froid : la lumière du jeu dore le reste


def niveaux(mai):
    """Les murs du bas, ceux de l'étage, et la hauteur où s'arrête le bas."""
    bas, haut = [m for m in mai.murs if m.niveau == 0], [m for m in mai.murs if m.niveau == 1]
    return bas, haut, mai.etage if haut else mai.H


def a_la_porte(mai):
    """Les travées d'un mur, celle de la porte à part : son abscisse et la demi-place qu'elle prend."""
    f = mai.facade
    return f, f.porte, mai.p['door_w'] / 2


def lucarnes(mai, a, large, combien, recul=0.8):
    """Où poser des lucarnes sur le devant de cette aile : loin des noues et de la cheminée."""
    if a.k or a.axe:
        return
    x0, _, z0, x1, _, z1 = mai.p['chimney'][0] if mai.p['chimney'] else (99, 0, 99, 99, 0, 99)
    demi, z = a.c.W / 2, a.c.D / 2 - recul
    for x in ([0.0] if combien == 1 else np.linspace(-0.30, 0.30, combien) * a.c.W):
        X_, Z_ = a.monde(x, z)
        coins = [a.monde(x + s * (large / 2 + 0.3), q) for s in (-1, 1) for q in (0.4, z + 0.3)]
        if abs(x) + large / 2 < demi - 0.4 and all(mai.garde(a.k, *q, 0.25) for q in coins) and not (x0 - large < X_ < x1 + large and z1 > 0):
            yield float(x)


def pans_de_bois(b, m, y0, y1, rng, tint, bande, haut, porte=None, pas=1.10, **k):
    """Un étage de pans de bois coupé au droit de la porte, s'il y en a une."""
    P_ = appuyer(m, pas)
    bas_, haut_ = y0 + 0.16, y1 - 0.20
    appui = min([f[1] for f in m.fenetres] or [1.0]) - 0.07                                                        # la lisse des allèges court sous les appuis
    mo = motifs(m, P_, bande, haut, part=(appui - bas_) / (haut_ - bas_))
    if porte is None:
        return colombage(b, m, y0, y1, P_, mo, rng, tint, 0.16, arc=0.07, sabliere=(0.16, 0.20), **k)
    i = next(i for i in range(len(P_) - 1) if P_[i] < porte < P_[i + 1])
    colombage(b, m, y0, y1, P_[:i + 1], mo[:i], rng, tint, 0.16, arc=0.07, sabliere=(0.16, 0.20), **k)
    colombage(b, m, y0, y1, P_[i + 1:], mo[i + 1:], rng, tint, 0.16, arc=0.07, sabliere=(0.16, 0.20), **k)
    return piece(b, m, (0, y1 - 0.10), (m.long, y1 - 0.10), 0.20, 0.18, tint, rng, 0.046)


def devant_la_porte(b, mai, rng, tint, mat='roc', large=2.1):
    """Une dalle usée au pied du seuil."""
    f, s, _ = a_la_porte(mai)
    q = f.at(s, 0.0, 0.62)
    cote = (large, 0.55) if abs(f.n[2]) > 0.5 else (0.55, large)
    return dalles(b, [(q[0], q[2], *cote)], rng, tint, mat)


def coucher(sac, mat):
    """L'image de cette matière tournée d'un quart de tour : ses planches se couchent."""
    a, b = TILE[mat]
    sac.mats[mat] = [(v, f, uv[:, ::-1] * (b / a, a / b), c, n) for v, f, uv, c, n in sac.mats[mat]]
    return sac


# --- 102.1 La maison aux corbeaux -----------------------------------------------------------------------------------

def aux_corbeaux(e, mai):
    b, rng, t = e.partie('maison'), e.rng, mai.t
    bas, etage, S = niveaux(mai)
    F, BL = np.asarray(FUME), np.array((0.67, 0.69, 0.72))
    PI, CLE = np.array((0.66, 0.67, 0.69)), (0.82, 0.82, 0.83)
    vol = dict(tint=F * 1.0, sorte='planches', ferrure=(FER, 'lance'), ouvert=168)

    def une_porte(m, s, w, h, droite, angle):
        porte(b, m, s, w, h, rng, ('chene', F * 1.05), arc=0.10, ouverte=angle, encadre=False, ferrure=(FER, 'crosses'), profond=t, mur_=('taille', PI * 0.8), droite=droite, gonds=t + 0.05)
        voussoirs(b, m, s, 0, w, h, 0.10, 0.28, 0.075, rng, 'taille', CLE, 11, 0.022, cle=(0.46, 0.50, 0.60))

    def une_fenetre(m, s, y, w, h):
        if m.niveau == 0:
            fenetre(b, m, s, y, w, h, rng, ('chene', F), t, volets=vol, encadre=False, sors=0.075, mur_=('taille', PI * 0.8), vb=Bag())
            cadre_de_pierre(b, m, s, y, w, h, rng, 0.14, 0.05, 'taille', CLE)
        else:
            fenetre(b, m, s, y, w, h, rng, ('chene', F), t, 0.11, 0.055, volets=vol, mur_=('crepi', BL * 0.9), linteau=0.02, vb=Bag())

    ouvertures(b, mai, rng, une_porte, une_fenetre)
    for m in bas:
        y = S - 0.05 if etage else m.haut
        appareiller(b, m, PIED, y, rng, 0.29, (0.40, 0.86), 'taille', PI, (0.004, 0.034), 0.018, 0.012, 0.09, 0.016, fond=MORTIER, jeu=0.005, inegal=0.16, mousse=0.10)
        appareiller(b, m.decale(0.085), PIED, 0.46, rng, 0.23, (0.50, 0.95), 'taille', PI * 0.88, (0.0, 0.03), 0.022, 0.012, 0.09, fond=MORTIER, mousse=0.35)
    for p, n1, n2 in mai.angles():
        chaine_d_angle(b, p, n1, n2, 0.0, S - 0.05, rng, 0.33, (0.30, 0.56), 'taille', CLE, 0.10, 0.03)
    if etage:                                                                                                      # les solives à têtes de corbeau, sous l'étage
        tete = lambda b_, at, n, i: sculpture(b_, 'corbeau', 'chene', at - n * 0.05 - UP * 0.01, n, UP, 0.34, F * 1.1, 500, i % 2 == 0) if i % 4 == 0 else None
        abouts(b, mai.facade, S - 0.12, rng, 0.62, 0.20, 0.15, 0.17, F * 1.02, tete=tete)
    for m in etage:
        crepir(b, m, BL, rng=rng, sale=0.30)
        pans_de_bois(b, m, 0.12, m.haut, rng, F * 0.92, ['v'], ['.', '.', '^'], pas=1.15)
        sommiers(b, m, 0.03, rng, F * 1.0, 0.25, 1, 'tresse')
        if not m.pignon:
            frise(b, 1, 'runes', m.at(0.2, m.haut - 0.10, 0.048), m.at(m.long - 0.2, m.haut - 0.10, 0.048), m.n, 0.15, GRAVE[1])
    for m in (bas if not etage else ()):
        couchee(b, m, m.haut - 0.11, 0.20, 0.20, rng, F, 0.06, depasse=0.08)
        frise(b, 1, 'tresse' if m.pignon else 'runes', m.at(0.2, m.haut - 0.11, 0.063), m.at(m.long - 0.2, m.haut - 0.11, 0.063), m.n, 0.15, GRAVE[1])
    for i, m in enumerate(pignons(mai)):
        if not etage:
            crepir(b, m, BL, rng=rng, y0=m.haut - 0.02, sale=0.30)
        colombage_pignon(b, m, m.haut, rng, F * 0.92, entraits=(0.52,), montants=(-0.5, 0.5, -1.7, 1.7), arc=0.05)
        if etage:
            frise(b, 1, 'corbeaux', m.at(0.35, m.haut - 0.10, 0.048), m.at(m.long - 0.35, m.haut - 0.10, 0.048), m.n, 0.15, GRAVE[1])
        signe(b, 1, 'corbeau', m.at(m.long / 2, m.haut + 0.92 * min(1.0, m.long * m.pignon / 6.6), 0.02), m.n, 0.80, UP, (0.86, 0.88, 0.92), 0.006)
    for a in mai.ailes:                                                                                            # le toit d'ardoise, sa crête de fer, ses lucarnes
        c, T = a.c, Bag()
        y = couvrir(T, c, rng, 0.42, 0.42, 'ardoise', ARDOISE, 0.20, 0.21, 0.013, 'droit', 0.08, 0.075, 0.012, bois=('chene', F), coule=0.0)
        faitieres(T, c, rng, y, 0.42, 0.11, 0.44, 'ardoise', ARDOISE * 0.82, 0.0, mortier=(0.45, 0.47, 0.52))
        rives(T, c, rng, y, 0.42, 0.42, 0.25, 0.05, 'chene', F, (1, 'entailles', GRAVE[1]), coule=0.0, cotes=a.bouts())
        crete(T, -c.W / 2 - 0.2, c.W / 2 + 0.2, y + 0.04, 0.0, rng, 0.30, 0.36, coule=lambda x: 0 * x)
        for sg in a.bouts():
            epi(T, (sg * (c.W / 2 + 0.44), y + 0.02, 0.0), 1.05, rng, 'fer', 1.1)
        for x in lucarnes(mai, a, 1.32, 2):
            lucarne(T, None, c, x, rng, 1.32, 0.80, 1, 0.80, 1.20, ('crepi', BL), ('chene', F), dict(mat='ardoise', tint=ARDOISE, rang=0.17, large=0.17, epais=0.012, forme='ecaille', mousse=0.10), (0.70, 0.62), 'carreaux', leve=0.07)
        mai.poser_toit(b, T, a.k, 0.10)
    souche(b, mai, rng, 'moellon', (0.70, 0.70, 0.72), 'dalle', 0.18, mousse=0.15)
    devant_la_porte(b, mai, rng, (0.74, 0.77, 0.83))
    dedans_de_maison(b, mai, 1, rng)


# --- 102.2 La maison des guildes ------------------------------------------------------------------------------------

def des_guildes(e, mai):
    b, rng, t = e.partie('maison'), e.rng, mai.t
    bas, etage, S = niveaux(mai)
    BRUN, ROUGE = np.array((0.46, 0.42, 0.42)), (0.52, 0.17, 0.135)
    CR, OCRE, PI = np.array((0.93, 0.90, 0.83)), np.array((0.93, 0.86, 0.75)), (0.86, 0.84, 0.79)
    orne = lambda leaf, w, h: signe(leaf, 2, 'cles' if h < 0.9 else 'tour', (w / 2, h / 2, 0.026), Z, min(w, h) * 0.55, UP, DORE)
    vol = dict(tint=ROUGE, mat='blanc', sorte='panneaux', ferrure=None, ouvert=172, decor=orne)
    fl = dict(tons=((0.98, 0.46, 0.42), (1.0, 0.98, 0.94), (0.96, 0.78, 0.44)), bac=('chene', MIEL), haut=(0.10, 0.17))

    def une_porte(m, s, w, h, droite, angle):
        porte(b, m, s, w, h, rng, ('blanc', ROUGE), ('chene', BRUN), 0.20, 0.10, angle, 'planches', ((0.56, 0.52, 0.44), 'crosses'), t, mur_=('crepi', CR), droite=droite, gonds=t + 0.05)

    def une_fenetre(m, s, y, w, h):
        fleurie = m.cote in (0, 2) and (m.niveau == 1 or m.cote == 2 or not etage)
        fenetre(b, m, s, y, w, h, rng, ('chene', BRUN), t, 0.11, 0.055, volets=vol, fleurs=fl if fleurie else None, mur_=('crepi', CR if m.niveau == 0 else OCRE), linteau=0.02, vb=Bag())

    ouvertures(b, mai, rng, une_porte, une_fenetre)
    f, sp, demi = a_la_porte(mai)
    for m in bas:
        crepir(b, m, CR, rng=rng, y0=0.5, y1=m.haut, sale=0.30)
        appareiller(b, m.decale(0.06), PIED, 0.50, rng, 0.25, (0.40, 0.75), 'taille', PI, (0.0, 0.02), 0.018, 0.010, fond=MORTIER, mousse=0.08)
        for u, v in ([(0, m.long)] if m is not f else [(0, sp - demi - 0.22), (sp + demi + 0.22, m.long)]):
            poutre(b, 'taille', m.at(u, 0.52, 0.01), m.at(v, 0.52, 0.01), 0.18, 0.055, UP, np.asarray(PI) * 1.06, 0.012, rng)
        pans_de_bois(b, m, 0.52, S - 0.02 if etage else m.haut, rng, BRUN, ['.'], ['.', '='], sp if m is f else None)
        if not etage:
            frise(b, 2, 'pampre', m.at(0.3, m.haut - 0.10, 0.050), m.at(m.long - 0.3, m.haut - 0.10, 0.050), m.n, 0.15, GRAVE[2])
    if etage:
        abouts(b, f, S - 0.12, rng, 0.58, 0.20, 0.15, 0.17, BRUN * 1.05)
        for s in (0.12, sp - demi - 0.42, sp + demi + 0.42, f.long - 0.12):
            console(b, f, s, S - 0.20, 0.22, 0.50, rng, BRUN * 1.05, large=0.16)
    for m in etage:
        crepir(b, m, OCRE, rng=rng, sale=0.25)
        pans_de_bois(b, m, 0.12, m.haut, rng, BRUN, ['x', 'x', 'o'], ['.', '.', '^'], pas=1.05)
        sommiers(b, m, 0.03, rng, BRUN * 1.05, 0.26, 2, 'pampre')
        frise(b, 2, 'losanges', m.at(0.35, m.haut - 0.10, 0.048), m.at(m.long - 0.35, m.haut - 0.10, 0.048), m.n, 0.15, GRAVE[2])
    for m in pignons(mai):
        if not etage:
            crepir(b, m, OCRE, rng=rng, y0=m.haut - 0.02, sale=0.25)
        fenetre(b, m, m.long / 2, m.haut + 0.55, 0.72, 0.80, rng, ('chene', BRUN), 0.10, 0.09, 0.05, (1, 0), plomb='losanges', mur_=('crepi', OCRE), percer=False)
        colombage_pignon(b, m, m.haut, rng, BRUN, entraits=(0.56,), montants=(-0.56, 0.56, -1.45, 1.45, -2.5, 2.5), arc=0.07)
    for a in mai.ailes:                                                                                            # le toit de tuiles et son fronton
        c, T = a.c, Bag()
        y = couvrir(T, c, rng, 0.42, 0.45, 'tuile', TUILE, 0.22, 0.20, 0.018, 'ecaille', 0.10, 0.13, 0.016, bois=('chene', BRUN), coule=0.0)
        faitieres(T, c, rng, y, 0.45, 0.135, 0.36, 'tuile', TUILE * 1.02, 0.0)
        rives(T, c, rng, y, 0.45, 0.42, 0.24, 0.05, 'chene', BRUN * 1.1, (2, 'rosettes', GRAVE[2]), coule=0.0, cotes=a.bouts())
        for x in lucarnes(mai, a, 1.9, 1, 0.6):
            lucarne(T, None, c, x, rng, 1.9, 0.85, 1, 0.60, 1.0, ('crepi', OCRE), ('chene', BRUN), dict(mat='tuile', tint=TUILE, rang=0.20, large=0.18, forme='ecaille', mousse=0.05), (0.80, 0.66), 'losanges', (0.20, 0.26), 0.07,
                    fronton=lambda L, q: signe(L, 2, 'cles', q.at(q.long / 2, q.haut + 0.34, 0.02), q.n, 0.42, UP, DORE, 0.006))
        for sg in a.bouts():
            epi(T, (sg * (c.W / 2 + 0.46), y + 0.04, 0.0), 0.80, rng, 'or', 0.95)
        mai.poser_toit(b, T, a.k, 0.10)
    souche(b, mai, rng, 'brique', None, 'mitre', 0.30, mitre=2)
    libre = [(u, v) for u, v in hors(f, 0.0, 2.6, 0.62) if v - u > 0.7]
    if libre:                                                                                                      # un rosier, là où le mur est nu
        grimpante(b, f, libre[0][0] + 0.45, 0.02, 2.65, rng, 0.70, 0.06, 'feuillu', (0, 2), (0.80, 0.98, 0.72), 26, (0.22, 0.34), fleurs=((0.94, 0.80, 0.52), 22))
    devant_la_porte(b, mai, rng, PI, 'taille', 2.3)
    dedans_de_maison(b, mai, 2, rng)


# --- 102.3 La maison du canal -----------------------------------------------------------------------------------------

def du_canal(e, mai):
    b, rng, t = e.partie('maison'), e.rng, mai.t
    bas, etage, S = niveaux(mai)
    MER, BL, SAR = np.array((0.75, 0.79, 0.79)), np.array((0.95, 0.95, 0.92)), (0.30, 0.44, 0.46)
    PI = np.array((0.80, 0.80, 0.80))
    vol = dict(tint=SAR, mat='blanc', sorte='lames', ferrure=None, ouvert=170)

    def une_porte(m, s, w, h, droite, angle):
        porte(b, m, s, w, h, rng, ('blanc', SAR), arc=0.10, ouverte=angle, encadre=False, sorte='planches', ferrure=((0.50, 0.58, 0.62), 'droit'), profond=t, mur_=('taille', PI), droite=droite, gonds=t + 0.05)
        voussoirs(b, m, s, 0, w, h, 0.10, 0.24, 0.06, rng, 'taille', BL, 13, 0.02, cle=SAR)

    ouvertures(b, mai, rng, une_porte, lambda m, s, y, w, h: fenetre(b, m, s, y, w, h, rng, ('blanc', BL), t, 0.11, 0.06, volets=vol, mur_=('taille', PI) if m.niveau == 0 else ('blanc', BL), linteau=0.06, vb=Bag()))
    for m in bas:
        appareiller(b, m, PIED, S - 0.12 if etage else m.haut, rng, 0.24, (0.38, 0.62), 'taille', PI, (0.0, 0.014), 0.014, 0.010, 0.06, 0.014, fond=MORTIER)
        appareiller(b, m.decale(0.09), PIED, 0.52, rng, 0.26, (0.55, 0.95), 'taille', (0.46, 0.50, 0.52), (0.0, 0.02), 0.022, 0.010, 0.08, fond=MORTIER, mousse=0.30)
    for p, n1, n2 in mai.angles():
        chaine_d_angle(b, p, n1, n2, 0.52, S - 0.12, rng, 0.30, (0.28, 0.50), 'taille', BL, 0.055, 0.02)

    def planches(m, y0):
        haut = float(m.top(m.long / 2))
        span = lambda y: (0.0, m.long) if y <= m.haut or not m.pignon else ((y - m.haut) / m.pignon, m.long - (y - m.haut) / m.pignon)
        plein = Bag()
        Ch.siding(plein, lambda s, y, n=0.0: m.at(s, np.asarray(y) + y0, n), m.n, lambda y: span(y + y0), haut - y0, [(p, q, lo - y0, hi - y0) for p, q, lo, hi in m.trous], 'blanc', MER, 0.165, rng, 0.022, 0.05, 0.045)
        de_loin.a_plat(b, plein, 'bardage', lambda sac, ton: coucher(crepir(sac, m, ton, 'bardage', y0, haut, None, 0.0, 3.0, 0.0), 'bardage'), m.n)
        piece(b, m, (-0.06, y0), (m.long + 0.06, y0), 0.24, 0.22, BL, rng, 0.09, 'blanc')
        frise(b, 3, 'vagues', m.at(0.05, y0, 0.092), m.at(m.long - 0.05, y0, 0.092), m.n, 0.18, (0.36, 0.56, 0.58))
        for s in (0.09, m.long - 0.09):
            if m.haut - y0 > 0.4:
                piece(b, m, (s, y0 + 0.10), (s, m.haut), 0.18, 0.10, BL, rng, 0.055, 'blanc')

    for m in etage:
        planches(m, 0.0)
        if not m.pignon:
            piece(b, m, (0, m.haut - 0.10), (m.long, m.haut - 0.10), 0.18, 0.10, BL, rng, 0.055, 'blanc')
    for m in (bas if not etage else ()):
        if m.pignon:
            planches(m, m.haut - 0.12)
        else:
            couchee(b, m, m.haut - 0.12, 0.22, 0.20, rng, BL, 0.08, 'blanc')
            frise(b, 3, 'vagues', m.at(0.05, m.haut - 0.12, 0.082), m.at(m.long - 0.05, m.haut - 0.12, 0.082), m.n, 0.17, (0.36, 0.56, 0.58))
    for m in pignons(mai):
        hublot(b, b, m, m.long / 2, m.haut + 1.05, 0.38, rng, ('blanc', BL))
        for s in (1.2, m.long - 1.2):
            if etage:
                ancre_de_mur(b, m, s, m.haut - 0.45, 0.62, 0.075)
    for a in mai.ailes:                                                                                            # le toit sarcelle entre ses pignons à redans
        c, T = a.c, Bag()
        y = couvrir(T, c, rng, 0.42, 0.05, 'tuile', SARCELLE, 0.23, 0.21, 0.018, 'ecaille', 0.08, 0.13, 0.016, bois=('blanc', BL * 0.8), coule=0.0)
        faitieres(T, c, rng, y, -0.10, 0.13, 0.36, 'tuile', SARCELLE * 1.05, 0.0)
        for sg in a.bouts():
            o = redans(T, c, sg, rng, 8, 0.34, 0.06, 'crepi', BL, ('taille', PI * 0.95), 0.42)
            if sg > 0 and not a.k:
                girouette(T, o + (0, 0.08, 0), rng, 'poisson', 1.0, 35, 0.85)
            else:
                epi(T, o + (0, 0.05, 0), 0.6, rng, 'os', 0.9)
        for x in lucarnes(mai, a, 1.6, 1, 0.5):
            lucarne(T, None, c, x, rng, 1.6, 0.95, 1, 0.50, 0.95, ('blanc', MER * 1.02), ('blanc', BL), dict(mat='tuile', tint=SARCELLE, rang=0.20, large=0.18, forme='ecaille'), (0.72, 0.74), 'carreaux', (0.18, 0.26), 0.07)
        mai.poser_toit(b, T, a.k, 0.10)
    x0, _, z0, x1, y1, z1 = mai.p['chimney'][0]
    souche(b, mai, rng, 'chaux', BL * 0.98, 'plat', 0.12)
    for dx in (-0.18, 0.18):
        tournage(b, 'tuile', [(0.12, 0), (0.12, 0.05), (0.10, 0.08), (0.09, 0.34), (0.115, 0.38), (0.115, 0.43), (0.08, 0.43), (0.08, 0.2)], ((x0 + x1) / 2 + dx, y1 - 0.02, (z0 + z1) / 2), Y, 12, (0.30, 0.50, 0.50), rng)
    if etage:                                                                                                      # le médaillon de la baleine, au-dessus de la porte
        f, sp, _ = a_la_porte(mai)
        m = next((q for q in etage if q.cote == f.cote and q.aile == f.aile), None)
        if m and any(u < sp - 0.95 and v > sp + 0.95 for u, v in hors(m, 0.6, 2.3, 0.1)):
            medaillon(b, m, sp, 1.42, 0.78, rng, 3, 'baleine', (0.18, 0.36, 0.40), (0.95, 0.94, 0.88), ('blanc', BL))
    devant_la_porte(b, mai, rng, PI, 'taille', 2.2)
    dedans_de_maison(b, mai, 3, rng)
