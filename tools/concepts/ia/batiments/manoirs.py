"""Les manoirs du jeu (planche 103), dans leurs trois styles, sur n'importe quel plan : le manoir, le manoir en équerre, le domaine à deux ailes.
Ce qui sort des murs (tourelle, balcon, château de poupe, vigie) a sa boîte dans src/world/home_families.gd (PARTS) : le dessin la suit."""
from bourgs import ARDOISE, MORTIER, a_la_porte, niveaux
from e103_manoir import grossir
from noble import *  # noqa: F401,F403
from plan_de_maison import *  # noqa: F401,F403

RAMPANT = 0.12                                                                                                     # de combien un pignon de pierre dépasse le toit


def ajouts(mai, nom):
    """Les boîtes [x0, y0, z0, x1, y1, z1] de ce nom, dans le repère de la maison."""
    return [box for quoi, box in mai.p['parts'] if quoi == nom]


def ceinture(b, m, y, haut, sors, rng, profil, tint, mat='taille', marge=0.0):
    """Une moulure tout le long d'un mur, coupée par ses baies, qui tourne aux vrais angles."""
    for a, z in hors(m, y, y + haut, marge):
        moulure(b, m, y, haut, sors, rng, profil, mat, tint, a, z, coins=(a < 0.01 and m.bouts[0] == 1, z > m.long - 0.01 and m.bouts[1] == 1))


def corniche(b, m, haut, sors, rng, tint, mat='taille', dents=None):
    """La corniche sous l'égout ; dents : (pas, large, haut) de ses modillons."""
    y = m.haut - m.pente_toit * sors + 0.02 - haut
    moulure(b, m, y, haut, sors, rng, 'corniche', mat, tint, coins=(False, False))
    if dents:
        modillons(b, m, y - dents[2] * 0.8, dents[2], sors * 0.72, rng, dents[0], dents[1], mat, np.asarray(tint) * 0.95)


def rampants(T, c, sg, rng, tint, mat='taille', large=0.42, bete=None, sommet=None):
    """Les pierres couchées d'un pignon, un peu plus hautes que le toit, dans le repère de son aile."""
    m, D = (c.droite if sg > 0 else c.gauche), c.D
    for q in (-1, 1):
        o = unit(UP + m.d * q * c.pente)
        poutre(T, mat, m.at(D / 2 + q * (D / 2 + 0.16), m.haut - 0.10, -0.05), m.at(D / 2, m.haut + c.pente * D / 2 + RAMPANT - 0.02, -0.05), large, 0.20, o, tint, 0.035, rng, bouts=1)
        block(T, mat, m.at(D / 2 + q * (D / 2 + 0.06), m.haut - 0.16, -0.04), np.abs(m.d) * 0.44 + np.abs(m.n) * (large + 0.06) + UP * 0.32, np.asarray(tint) * 1.04, None, 0.04, 0.004, rng, 0.2)
        if bete:
            bete(T, m.at(D / 2 + q * (D / 2 + 0.20), m.haut - 0.18, 0.02), m.d * q)
    if sommet:
        sommet(T, m.at(D / 2, m.haut + c.pente * D / 2 + RAMPANT + 0.06, -0.05))


def places(m, y0, y1, large):
    """Où pendre une bannière de cette largeur entre deux baies : le milieu de chaque pan libre."""
    return [(a + z) / 2 for a, z in hors(m, y0, y1, 0.22) if z - a > large + 0.35]


def pres_de_la_porte(mai):
    """La place, de chaque côté du milieu de la porte, avant la première fenêtre ou le bout du mur de l'étage."""
    f, s, _ = a_la_porte(mai)
    m = next(q for q in mai.murs if q.niveau == 1 and q.cote == f.cote and q.aile == f.aile)
    return m, min([abs(t[0] - s) - t[2] / 2 for t in m.fenetres] + [s, m.long - s])


def grand_fronton(mai, T, rng, a, demi, dessin):
    """Le fronton de pierre au-dessus de la porte, à cheval sur l'égout, s'il a la place entre deux ailes."""
    f = mai.facade
    if a.k or f.aile != a.k:
        return None
    p = f.at(f.porte, 0.0)
    x, z = a.local(p[0], p[2])
    if not all(mai.garde(0, *a.monde(x + q * (demi + 0.2), z), 0.0) for q in (-1, 1)):
        return None
    return x, dessin(T, x)


# --- 103.1 Le manoir des corbeaux ---------------------------------------------------------------------------------------

def aux_loups(e, mai):
    b, rng, t = e.partie('maison'), e.rng, mai.t
    bas, etage, S = niveaux(mai)
    F, ARD = np.asarray(FUME), np.array((0.66, 0.66, 0.68))
    PI, CLE = np.array((0.60, 0.605, 0.63)), np.array((0.78, 0.78, 0.80))
    vol = dict(tint=F * 0.95, sorte='planches', ferrure=(FER, 'lance'), ouvert=170)
    f, sp, demi = a_la_porte(mai)
    _, place = pres_de_la_porte(mai)
    XP, HP, PP = (2.15, 3.30, 1.10) if place > 2.4 else (demi + 0.50, 3.05, 0.88)
    av = Mur(f.at(sp - XP, 0, 0.14), f.at(sp + XP, 0, 0.14), HP, PP)                                               # le porche plaqué, sous son petit pignon

    def une_porte(m, s, w, h, droite, angle):
        m.percer(s - w / 2, s + w / 2, 0, h)
        porte(b, av, XP, w, h, rng, ('chene', F * 1.02), arc=0.10, ouverte=mai.gonds(m, True)[1], deux=True, encadre=False, ferrure=(FER, 'crosses'), profond=t + 0.14, mur_=('taille', PI * 0.85), seuil=None, gonds=t + 0.19)
        voussoirs(b, av, XP, 0, w, h, 0.10, 0.27, 0.06, rng, 'taille', CLE, 13, 0.022, cle=(0.50, 0.53, 0.62))

    def une_fenetre(m, s, y, w, h):
        fenetre(b, m, s, y, w, h, rng, ('chene', F), t, volets=vol if m.niveau == 0 and m.cote != 1 else None, encadre=False, sors=0.085, mur_=('taille', PI * 0.85), vb=Bag())
        cadre_de_pierre(b, m, s, y, w, h, rng, 0.16, 0.06, 'taille', CLE)
        if m.niveau == 1:                                                                                          # l'étage garde son ogive, en relief au-dessus de la baie
            x, q = trace_arc(w + 0.24, 1.10, Ogive(1.08), np.linspace(-1, 1, 21), 0.06)
            tube(b, 'taille', m.at(s + x, y + h + 0.02 + q, np.full(21, 0.05)), 0.060, 6, tint=CLE * 0.94)
            for sg in (-1, 1):
                boule(b, 'taille', m.at(s + sg * (w / 2 + 0.20), y + h + 0.06, 0.07), 0.090, CLE * 0.95, 9, 6)

    ouvertures(b, mai, rng, une_porte, une_fenetre)
    appareiller(b, av, 0, 9, rng, 0.30, (0.40, 0.80), 'taille', PI * 1.05, (0.004, 0.02), 0.016, 0.010, 0.07, 0.012, fond=MORTIER, mousse=0.06)
    for sg in (-1, 1):
        q = Mur(av.a if sg < 0 else av.b, (av.a if sg < 0 else av.b) - av.n * 0.14, HP)
        crepir(b, q if sg > 0 else Mur(q.b, q.a, HP), PI * 0.80, 'taille')
        a, z = av.at(XP + sg * (XP + 0.12), HP - 0.06, -0.02), av.at(XP, HP + PP * XP + 0.10, -0.02)
        o = unit(UP + av.d * sg * PP)
        poutre(b, 'taille', a, z, 0.30, 0.16, o, CLE * 0.95, 0.03, rng, bouts=1)
        for k in range(1, 4 if XP < 2 else 6):
            p = a + (z - a) * (k / (4 if XP < 2 else 6))
            tube(b, 'taille', Ch.spline(np.array([p + o * 0.05, p + o * 0.15, p + o * 0.20 + av.d * sg * 0.08]), 6), (0.050, 0.042, 0.038, 0.046, 0.040, 0.02), 6, tint=CLE * 0.95)
    if XP > 2:
        signe(b, 1, 'corbeau', av.at(XP, 4.10, 0.030), av.n, 0.95, UP, (0.88, 0.89, 0.92), 0.006)
        a_ = np.linspace(0, 2 * np.pi, 29)
        tube(b, 'taille', av.at(XP + np.cos(a_) * 0.56, 4.10 + np.sin(a_) * 0.56, np.full(29, 0.03)), 0.045, 7, tint=CLE * 0.9, caps=False)
    else:
        signe(b, 1, 'corbeau', av.at(XP, 3.62, 0.030), av.n, 0.60, UP, (0.88, 0.89, 0.92), 0.006)
    sculpture(b, 'corbeau', 'taille', av.at(XP, HP + PP * XP + 0.20, 0.0), av.n * 0.45 - av.d, UP, 0.80, CLE * 0.62, 1200)

    for m in mai.murs:
        bas_ = m.niveau == 0
        appareiller(b, m, PIED if bas_ else 0.0, S if bas_ else 12 if m.pignon else m.haut, rng, 0.31, (0.44, 0.92), 'taille', PI, (0.004, 0.032), 0.018, 0.012, 0.085, 0.014, fond=MORTIER, jeu=0.005, inegal=0.14, mousse=0.05)
        m.pente_toit = mai.pente
        if bas_:
            for q0, q1 in ([(0, m.long)] if m is not f else [(0, sp - XP), (sp + XP, m.long)]):
                if q1 - q0 > 0.2:
                    appareiller(b, m.decale(0.12), PIED, 0.66, rng, 0.33, (0.60, 1.10), 'taille', PI * 0.86, (0.0, 0.035), 0.026, 0.012, 0.09, fond=MORTIER, mousse=0.35, s0=q0, s1=q1)
                    moulure(b, m, 0.66, 0.12, 0.17, rng, 'larmier', 'taille', PI * 1.05, q0, q1, coins=(q0 == 0 and m.bouts[0] == 1, q1 == m.long and m.bouts[1] == 1))
        else:
            ceinture(b, m, 0.10, 0.20, 0.12, rng, 'bandeau', CLE * 0.95)
            if not m.pignon:
                corniche(b, m, 0.28, 0.28, rng, CLE * 0.86, dents=(0.52, 0.17, 0.22))
    tours = ajouts(mai, 'turret')
    for p, n1, n2 in mai.angles():
        sous = any(q[0] < p[0] < q[3] and q[2] < p[2] < q[5] for q in tours)
        chaine_d_angle(b, p, n1, n2, 0.0, 2.3 if sous else mai.H - 0.3, rng, 0.36, (0.32, 0.62), 'taille', CLE, 0.10, 0.032)
    loup = lambda T, at, vers: sculpture(T, 'loup', 'taille', at, vers + UP * 0.10, UP, 0.62, CLE * 0.86, 700)
    for a in mai.ailes:
        c, T = a.c, Bag()
        y = couvrir(T, c, rng, 0.42, -0.15, 'ardoise', ARD, 0.22, 0.23, 0.014, 'droit', 0.07, 0.07, 0.012, bois=('chene', F), coule=0.0)
        faitieres(T, c, rng, y, -0.15, 0.12, 0.46, 'ardoise', ARD * 0.85, 0.0, mortier=(0.45, 0.47, 0.52))
        crete(T, -c.W / 2 + 0.5, c.W / 2 - 0.5, y + 0.05, 0, rng, 0.34, 0.40)
        for sg in a.bouts():
            rampants(T, c, sg, rng, CLE * 0.82, bete=loup, sommet=lambda T_, at: epi(T_, at, 0.9, rng, 'fer', 1.1))
        XL = 1.55 if XP > 2 else 1.25

        def fronton(T_, x, XL=XL, c=c):
            def face_(L, q):
                appareiller(L, q, 0, 9, rng, 0.29, (0.36, 0.70), 'taille', PI * 1.04, (0.012, 0.03), 0.016, 0.010, 0.07, fond=MORTIER)
                voussoirs(L, q, q.long / 2, 0.50, 0.90, 1.35, Ogive(0.62), 0.16, 0.08, rng, 'taille', CLE, 8, 0.016)
            lucarne(T_, None, c, x, rng, 2 * XL, 1.40, 1, -0.05, 1.22, ('crepi', PI * 0.8), ('taille', CLE * 0.94), dict(mat='ardoise', tint=ARD, rang=0.19, large=0.19, epais=0.013, forme='ecaille', mousse=0.06), (0.90, 1.35), 'carreaux',
                    (0.10, 0.20), 0.07, Ogive(0.62), rive=('taille', CLE * 0.86), fronton=face_, entrait=False)
            return c.faite + 0.09 - c.pente * (c.D / 2 + 0.05) + 1.40 + 1.22 * XL
        ici = grand_fronton(mai, T, rng, a, XL, fronton)
        if ici:
            epi(T, (ici[0], ici[1] + 0.05, c.D / 2 + 0.14), 0.95, rng, 'fer', 1.0)
        mai.poser_toit(b, T, a.k, 0.10)
    for m in pignons(mai):
        haut = min(1.05, m.long * m.pente_toit / 2 * 0.24)
        y = m.haut + m.long * m.pente_toit / 2 * 0.40
        signe(b, 1, 'noeud', m.at(m.long / 2, y, 0.045), m.n, haut, UP, (0.82, 0.84, 0.88), 0.006)
        a_ = np.linspace(0, 2 * np.pi, 29)
        tube(b, 'taille', m.at(m.long / 2 + np.cos(a_) * haut * 0.63, y + np.sin(a_) * haut * 0.63, np.full(29, 0.04)), 0.055, 7, tint=CLE * 0.92, caps=False)
        for s in places(m, 0.45, 2.90, 1.05)[:3]:
            if all(abs(m.at(s, 0)[k] - (q[k] + q[k + 3]) / 2) > 0.9 for q in tours for k in ((0,) if abs(m.n[2]) > 0.5 else (2,))):
                banniere(b, m, s, 2.85, 0.95, 2.05, rng, 1, 'corbeau', (0.34, 0.36, 0.43), (0.95, 0.96, 0.98), (0.80, 0.82, 0.86), 'queue', 0.28, 'laine', pommes=('forge', FER_CLAIR), frise_=('runes', (0.06, 0.80)))
    for q in tours:
        tourelle(b, mai, q, rng, PI, CLE, ARD, F)
    souche(b, mai, rng, 'taille', PI * 1.02, 'dalle', 0.18, mousse=0.08)
    perron(b, mai, rng, PI * 1.10, 'taille', 2.9)
    dedans_de_maison(b, mai, 1, rng)


def perron(b, mai, rng, tint, mat, large):
    """Une marche basse devant la porte."""
    f, s, _ = a_la_porte(mai)
    q = f.at(s, 0.03, 0.42)
    block(b, mat, q, np.abs(f.d) * large + np.abs(f.n) * 0.80 + UP * 0.14, tint, None, 0.03, 0.004, rng, 0.2)


def tourelle(b, mai, q, rng, PI, CLE, ARD, F):
    """La tourelle d'angle sur son cul-de-lampe, dans sa boîte."""
    x, z, R, y0 = (q[0] + q[3]) / 2, (q[2] + q[5]) / 2, (q[3] - q[0]) / 2, q[1]
    vers = 1 if x > (mai.ailes[0].rect[0] + mai.ailes[0].rect[2]) / 2 else -1
    a0, a1 = (-93, 183) if vers > 0 else (-183, 93)
    H, y1 = mai.H, 3.40
    culot(b, (x, z), R + 0.08, y0, y1, rng, 'taille', CLE * 0.92, 4, 0.16, 30, a0, a1)
    corps, haut = MurRond((x, z), R, H - 0.05 - y1, a0, a1, base=y1), MurRond((x, z), R, 1.30, base=H - 0.10)
    for cap in (45, -28, 118):
        cap *= vers
        s, m = corps.cap(cap), corps.plat(cap, 1.0, 0.0, 0.0)
        corps.percer(s - 0.25, s + 0.25, 0.85, 2.05)
        fenetre(b, m, 0.5, 0.85, 0.50, 1.20, rng, ('chene', F), 0.14, plomb='carreaux', meneaux=(0, 1), encadre=False, arc=Ogive(0.36), mur_=('taille', PI * 0.85), percer=False, n=0.02, plomb_pas=0.14)
        voussoirs(b, m, 0.5, 0.85, 0.50, 1.20, Ogive(0.36), 0.13, 0.05, rng, 'taille', CLE, 6, 0.012, nu=0.01)
        block(b, 'taille', m.at(0.5, 0.79, 0.04), np.array((0.85, 0.11, 0.24)), CLE, turn(cap), 0.02, 0.003, rng, 0.2)
    for m in (corps, haut):
        appareiller(b, m, 0, m.haut, rng, 0.29, (0.34, 0.62), 'taille', PI * 1.05, (0.004, 0.022), 0.016, 0.010, 0.07, fond=MORTIER)
    moulure(b, corps, 0.0, 0.18, 0.12, rng, 'tore', 'taille', CLE * 0.95)
    moulure(b, corps, corps.haut - 0.28, 0.16, 0.10, rng, 'bandeau', 'taille', CLE * 0.95)
    modillons(b, haut, 0.82, 0.22, 0.18, rng, 0.42, 0.15, 'taille', CLE * 0.9, bord=0.21)
    moulure(b, haut, 1.04, 0.24, 0.22, rng, 'corniche', 'taille', CLE * 0.92)
    e = H + 1.12
    toit_rond(b, (x, z), [(R + 0.36, e), (R - 0.02, e + 0.62), (0.60, e + 2.3), (0.004, e + 4.3)], rng, 'ardoise', ARD, 0.20, 0.20, 0.013, forme='ecaille', mousse=0.05, mur=R)
    tournage(b, 'forge', [(0.13, e + 4.08), (0.10, e + 4.21), (0.05, e + 4.34), (0.0, e + 4.36)], (x, 0, z), UP, 10, FER)
    girouette(b, (x, e + 4.26, z), rng, 'corbeau', 1.05, 30 * vers, 1.1)


# --- 103.2 L'hôtel des guildes --------------------------------------------------------------------------------------------

def au_soleil(e, mai):
    b, rng, t = e.partie('maison'), e.rng, mai.t
    bas, etage, S = niveaux(mai)
    BRUN, ROUGE = np.array((0.46, 0.42, 0.42)), np.array((0.52, 0.17, 0.135))
    PI, CLE, TU = np.array((0.77, 0.755, 0.72)), np.array((0.88, 0.865, 0.83)), np.array((0.58, 0.42, 0.36))
    orne = lambda leaf, w, h: signe(leaf, 2, 'tour', (w / 2, h / 2, 0.026), Z, min(w, h) * 0.60, UP, DORE)
    vol = dict(tint=ROUGE, mat='blanc', sorte='panneaux', ferrure=None, ouvert=172, decor=orne)
    f, sp, demi = a_la_porte(mai)
    dessus, place = pres_de_la_porte(mai)

    def une_porte(m, s, w, h, droite, angle):
        porte(b, m, s, w, h, rng, ('blanc', ROUGE), arc=0.10, ouverte=mai.gonds(m, True)[1], deux=True, encadre=False, sorte='panneaux', ferrure=None, profond=t, mur_=('taille', PI * 0.95), seuil=None, gonds=t + 0.05)
        voussoirs(b, m, s, 0, w, h, 0.10, 0.22, 0.08, rng, 'taille', CLE, 13, 0.022, cle=(0.98, 0.94, 0.84))

    def orner(L, q, i):
        signe(L, 2, 'cles' if i == 1 else 'soleil', q.at(q.long / 2, 0.33, 0.012), q.n, 0.36 if i == 1 else 0.30, UP, DORE, 0.006)
        if i == 1:
            frise(L, 2, 'pampre', q.at(0.05, 0.085, 0.072), q.at(q.long - 0.05, 0.085, 0.072), q.n, 0.12, GRAVE[2])

    def une_fenetre(m, s, y, w, h):
        libre = m.niveau == 1 and m.cote == 0 and all(abs(o[0] - s) > 2.6 for o in m.fenetres if o[0] != s) and min(s, m.long - s) > 1.35 and (m is not dessus or abs(s - sp) > 3.3)
        if libre:                                                                                                  # un oriel : la vraie baie est celle de devant, et le mur derrière elle est percé
            m.percer(s - w / 2, s + w / 2, y, y + h)
            embrasure(b, m, s - w / 2, s + w / 2, y, y + h, t + 0.02, 'crepi', PI * 0.95)
            return oriel(b, Bag(), b, m, s, y - 0.66, y + h + 0.38, rng, 1.70, 0.50, 0.40, (w, h), 0.66, ('crepi', (0.90, 0.85, 0.76)), ('chene', BRUN), couverture=dict(tint=TU), pierre=CLE, avant=orner, toit=0.50, plomb=None, meneaux=(0, 0))
        fenetre(b, m, s, y, w, h, rng, ('chene', BRUN), t, volets=vol if m.niveau == 0 and m.cote != 1 else None, encadre=False, sors=0.085, mur_=('taille', PI * 0.95), vb=Bag())
        cadre_de_pierre(b, m, s, y, w, h, rng, 0.16, 0.06, 'taille', CLE)
        ceinture_ = min(0.24, (S if m.niveau == 0 else m.haut) - y - h - 0.30)
        moulure(b, m, y + h + ceinture_, 0.13, 0.15, rng, 'corniche', 'taille', CLE, s - 0.88, s + 0.88, coins=(True, True))

    ouvertures(b, mai, rng, une_porte, une_fenetre)
    for x0, y0, z0, x1, y1, z1 in ajouts(mai, 'balcony'):                                                          # le balcon sur ses corbeaux, la fenêtre d'apparat
        m = Mur((x0, 0, z0), (x1, 0, z0), S)
        prof, k = z1 - z0, (x1 - x0) / 2
        for s in (0.17, 0.62, 2 * k - 0.62, 2 * k - 0.17) if k > 1.8 else (0.14, 2 * k - 0.14):
            modillons(b, m, y0 - 0.62, 0.62, prof * 0.78, rng, 1.0, 0.24, 'taille', CLE, bord=0.0, s0=s, s1=s + 0.001)
        block(b, 'taille', ((x0 + x1) / 2, y0 + 0.14, z0 + prof / 2), (x1 - x0 - 0.10, 0.28, prof - 0.04), CLE, None, 0.02, 0.003, rng, 0.2)
        q = Mur((x0 + 0.05, y0, z1 - 0.02), (x1 - 0.05, y0, z1 - 0.02), 0.3)
        frise(b, 2, 'rosettes', q.at(0.06, 0.14, 0.004), q.at(q.long - 0.06, 0.14, 0.004), q.n, 0.18, GRAVE[2])
        block(b, 'taille', ((x0 + x1) / 2, y0 + 0.35, z0 + prof / 2 + 0.02), (x1 - x0 + 0.10, 0.12, prof + 0.06), CLE * 1.02, None, 0.03, 0.003, rng, 0.2)
        balustrade(b, [(x0 + 0.10, y1, z0 + 0.05), (x0 + 0.10, y1, z1 - 0.08), (x1 - 0.10, y1, z1 - 0.08), (x1 - 0.10, y1, z0 + 0.05)], 0.72, rng, 'taille', CLE, 'balustre', 0.23, 0.062)
        for x in (x0 + 0.10, x1 - 0.10):
            boule(b, 'laiton', (x, y1 + 0.90, z1 - 0.08), 0.105, OR, 14, 9)
        dessus.percer(sp - 0.50, sp + 0.50, 0.44, 2.40)
        fenetre(b, dessus, sp, 0.44, 1.00, 1.96, rng, ('chene', BRUN), 0.16, plomb='losanges', meneaux=(1, 1), arc=0.48, encadre=False, appui=False, mur_=('taille', PI), percer=False, n=0.02)
        voussoirs(b, dessus, sp, 0.44, 1.00, 1.96, 0.48, 0.18, 0.07, rng, 'taille', CLE, 9, 0.018, cle=(0.98, 0.94, 0.84))
    for m in mai.murs:
        m.pente_toit = mai.pente
        if m.niveau == 0:
            appareiller(b, m, 0.62, S, rng, 0.36, (0.62, 1.05), 'taille', PI, (0.018, 0.026), 0.036, 0.010, 0.045, 0.008, fond=MORTIER)
            appareiller(b, m.decale(0.09), PIED, 0.62, rng, 0.31, (0.60, 1.05), 'taille', PI * 0.88, (0.0, 0.02), 0.022, 0.010, 0.05, fond=MORTIER, mousse=0.08)
            ceinture(b, m, 0.62, 0.12, 0.13, rng, 'larmier', CLE, marge=0.24)
            continue
        appareiller(b, m, 0.0, 12 if m.pignon else m.haut, rng, 0.31, (0.50, 0.86), 'taille', PI * 1.05, (0.002, 0.008), 0.008, 0.007, 0.045, 0.010, fond=MORTIER)
        ceinture(b, m, 0.04, 0.22, 0.13, rng, 'bandeau', CLE)
        for a, z in hors(m, m.haut - 0.90, m.haut - 0.66, 0.30):
            if z - a > 1.0:
                frise(b, 2, 'arcs' if m.pignon else 'losanges', m.at(a + 0.6 * (a < 0.01), m.haut - 0.78, 0.012), m.at(z - 0.6 * (z > m.long - 0.01), m.haut - 0.78, 0.012), m.n, 0.20, GRAVE[2])
        if m.pignon:
            ceinture(b, m, m.haut - 0.50, 0.20, 0.16, rng, 'corniche', CLE)
        else:
            corniche(b, m, 0.30, 0.32, rng, CLE, dents=(0.42, 0.13, 0.14))
    for m in mai.murs:                                                                                             # les pilastres des vrais angles
        y0, y1 = (0.74, S - 0.02) if m.niveau == 0 else (0.28, m.haut - 0.52)
        for bout, s in ((0, 0.28), (1, m.long - 0.28)):
            if m.bouts[bout] == 1:
                block(b, 'taille', m.at(s, (y0 + y1) / 2, 0.02), np.abs(m.d) * 0.50 + np.abs(m.n) * 0.09 + UP * (y1 - y0), CLE * 0.97, None, 0.012, 0.002, rng, 0.2)
                for yy, hh in ((y0 + 0.08, 0.16), (y1 - 0.10, 0.20)):
                    block(b, 'taille', m.at(s, yy, 0.05), np.abs(m.d) * 0.60 + np.abs(m.n) * 0.18 + UP * hh, CLE, None, 0.02, 0.003, rng, 0.2)
    vernis, dore = np.array((0.36, 0.33, 0.33)), np.array((0.76, 0.69, 0.53))

    def losange(x, y, q):                                                                                          # des losanges vernissés, comptés en tuiles : filet doré, cœur noir
        i, j = x / 0.20, y / 0.215
        u, w = (i + j + 0.2) % 11, (i - j + 0.2) % 11
        if min(u, w) < 1.45:
            return dore * (q.mean() / TU.mean())
        return vernis * (q.mean() / TU.mean()) if 4.6 < u < 7.9 and 4.6 < w < 7.9 else q
    for a in mai.ailes:
        c, T = a.c, Bag()
        y = couvrir(T, c, rng, 0.46, -0.15, 'tuile', TU, 0.215, 0.20, 0.018, 'ecaille', 0.0, 0.085, 0.014, bois=('chene', BRUN), coule=0.0, dessin=losange)
        faitieres(T, c, rng, y, -0.15, 0.14, 0.36, 'tuile', TU * 1.02, 0.0)
        crete(T, -c.W / 2 + 0.5, c.W / 2 - 0.5, y + 0.10, 0, rng, 0.30, 0.40, tint=OR, mat='laiton')
        for sg in a.bouts():
            rampants(T, c, sg, rng, CLE, bete=lambda T_, at, vers: pinacle(T_, at - vers * 0.16 + UP * 0.24, 1.0, 0.15, rng, 'taille', CLE, 'or'), sommet=lambda T_, at: epi(T_, at, 1.0, rng, 'or', 1.2))
        XL, HL = (1.75, 1.35) if place > 2.4 else (1.25, 1.10)

        def fronton(T_, x, XL=XL, HL=HL, c=c):
            def face_(L, q):
                appareiller(L, q, 0, 9, rng, 0.30, (0.42, 0.76), 'taille', PI * 1.05, (0.010, 0.016), 0.008, 0.007, 0.045, fond=MORTIER)
                medaillon(L, q, q.long / 2, HL + 0.05, XL * 0.38, rng, 2, 'soleil', (0.26, 0.32, 0.42), (0.98, 0.80, 0.42), ('taille', CLE), 0.0)
            lucarne(T_, None, c, x, rng, 2 * XL, HL, 1, -0.03, 1.05, ('crepi', PI), ('taille', CLE), dict(mat='tuile', tint=TU, rang=0.20, large=0.18, forme='ecaille'), None, None, (0.06, 0.10), 0.07, fronton=face_, entrait=False)
            yb = c.faite + 0.09 - c.pente * (c.D / 2 + 0.03)
            for i in range(5):                                                                                     # ses redans
                q_, h_ = XL + 0.02 - i * XL / 5, yb + HL + 1.05 * i * XL / 5
                for sg in (-1, 1):
                    block(T_, 'taille', (x + sg * (q_ - XL / 10), h_ + 0.16, c.D / 2 + 0.10), (XL / 5 + 0.04, 0.62, 0.34), PI * 1.05, None, 0.012, 0.003, rng, 0.2)
                    block(T_, 'taille', (x + sg * (q_ - XL / 10), h_ + 0.50, c.D / 2 + 0.10), (XL / 5 + 0.12, 0.09, 0.46), CLE, None, 0.02, 0.003, rng, 0.2)
                    if i in (0, 2):
                        pinacle(T_, (x + sg * (q_ - XL / 10), h_ + 0.54, c.D / 2 + 0.10), 0.72, 0.095, rng, 'taille', CLE, 'or')
            return yb + HL + 1.05 * XL
        ici = grand_fronton(mai, T, rng, a, XL, fronton)
        if ici:
            epi(T, (ici[0], ici[1] + 0.42, c.D / 2 + 0.10), 1.0, rng, 'or', 1.2)
        if place > 2.4:
            for x in (-3.6, 3.6):
                lucarne(T, None, c, x, rng, 1.25, 0.86, 1, 1.35, 1.15, ('crepi', (0.93, 0.86, 0.75)), ('chene', BRUN), dict(mat='tuile', tint=TU, rang=0.17, large=0.16, forme='ecaille'), (0.66, 0.72), 'losanges')
        mai.poser_toit(b, T, a.k, 0.10)
    for m in pignons(mai):
        r = min(0.72, m.long * mai.pente * 0.085)
        medaillon(b, m, m.long / 2, m.haut + m.long * mai.pente / 2 * 0.42, r, rng, 2, 'balance', (0.26, 0.32, 0.42), (0.98, 0.80, 0.42), ('taille', CLE), 0.02)
        for s in places(m, 0.45, 2.60, 1.05)[:3] if m.cote != 0 else ():
            banniere(b, m, s, 2.62, 1.0, 1.95, rng, 2, 'tour', GARANCE, DORE, DORE, 'pointe', 0.28, frise_=('losanges', (0.06, 0.78)))
    souche(b, mai, rng, 'brique', None, 'mitre', 0.30, mitre=2)
    perron(b, mai, rng, PI, 'taille', 3.2)
    for sg in (-1, 1):
        s = sp + sg * (demi + 0.85)
        if min(s, f.long - s) > 0.5 and all(not (q[0] - 0.4 < s < q[1] + 0.4) for q in f.trous):
            topiaire(b, f.at(s, 0, 0.40), rng, 1.10, 0.30, boules=2)
    dedans_de_maison(b, mai, 2, rng)


# --- 103.3 La maison de l'armateur ------------------------------------------------------------------------------------------

BRONZE_, SAR, BL = (0.47, 0.55, 0.55), np.array((0.30, 0.44, 0.46)), np.array((0.95, 0.95, 0.92))


def de_l_armateur(e, mai):
    b, rng, t = e.partie('maison'), e.rng, mai.t
    bas, etage, S = niveaux(mai)
    MUR, GR, TU = np.array((0.83, 0.845, 0.835)), np.array((0.66, 0.67, 0.69)), np.array((0.42, 0.54, 0.53))
    vol = dict(tint=SAR, mat='blanc', sorte='lames', ferrure=None, ouvert=172)
    f, sp, demi = a_la_porte(mai)
    dessus, place = pres_de_la_porte(mai)

    def une_porte(m, s, w, h, droite, angle):
        porte(b, m, s, w, h, rng, ('blanc', SAR), arc=0.10, ouverte=mai.gonds(m, True)[1], deux=True, encadre=False, sorte='planches', ferrure=((0.50, 0.58, 0.62), 'droit'), profond=t, mur_=('taille', GR), seuil=None, gonds=t + 0.05)
        voussoirs(b, m, s, 0, w, h, 0.10, 0.20, 0.07, rng, 'taille', GR, 11, 0.024, cle=SAR)

    def une_fenetre(m, s, y, w, h):
        fenetre(b, m, s, y, w, h, rng, ('blanc', BL), t, volets=vol if m.cote != 1 else None, encadre=False, sors=0.08, mur_=('crepi', BL), vb=Bag())
        cadre_de_pierre(b, m, s, y, w, h, rng, 0.15, 0.05, 'taille', GR)

    ouvertures(b, mai, rng, une_porte, une_fenetre)
    for m in mai.murs:
        m.pente_toit = mai.pente
        crepir(b, m, MUR, rng=rng, y0=0.7 if m.niveau == 0 else 0.0, bosse=0.012, sale=0.30)
        if m.niveau == 0:
            q = m.decale(0.08)
            moellons(b, q, PIED, 0.80, rng, (0.62, 0.34), GR * 0.92, profond=(0.02, 0.10), joint=MORTIER, mousse=0.22)
            continue
        ceinture(b, m, 0.06, 0.20, 0.12, rng, 'bandeau', SAR, 'blanc')
        frise(b, 3, 'cordage', m.at(0.05, 0.17, 0.124), m.at(m.long - 0.05, 0.17, 0.124), m.n, 0.12, (0.94, 0.94, 0.90))
        if not m.pignon:
            corniche(b, m, 0.28, 0.26, rng, BL, 'blanc')
    for p, n1, n2 in mai.angles():
        chaine_d_angle(b, p, n1, n2, 0.0, mai.H - 0.05, rng, 0.36, (0.32, 0.62), 'taille', GR, 0.07, 0.03)
    vague = lambda x, y, q: q * 0.60 if abs((y - 0.22 * math.sin(x * 1.9) - 0.55) % 1.55 - 0.2) < 0.11 else q
    vigies = ajouts(mai, 'lookout')
    for a in mai.ailes:
        c, T = a.c, Bag()
        y = couvrir(T, c, rng, 0.46, 0.06, 'tuile', TU, 0.215, 0.20, 0.018, 'ecaille', 0.05, 0.10, 0.016, bois=('blanc', BL * 0.8), coule=0.0, dessin=vague)
        faitieres(T, c, rng, y, 0.06, 0.14, 0.36, 'tuile', TU * 1.05, 0.0)
        rives(T, c, rng, y, 0.06, 0.46, 0.30, 0.055, 'blanc', BL, (3, 'vagues', (0.40, 0.60, 0.62)), coule=0.0, cotes=a.bouts())
        for sg in a.bouts():
            sculpture(T, 'queue', 'blanc', (sg * (c.W / 2 + 0.08), y - 0.10, 0), Z, UP, 1.15, BL, 700)
        for x in lucarnes_du_toit(mai, a, vigies):
            lucarne(T, None, c, x, rng, 1.30, 0.90, 1, 0.95, 1.05, ('blanc', BL * 0.97), ('blanc', BL), dict(mat='tuile', tint=TU, rang=0.17, large=0.16, forme='ecaille'), (0.70, 0.78), 'carreaux', arc=0.26)
        mai.poser_toit(b, T, a.k, 0.10)
    for q in vigies:
        vigie(b, mai, q, rng, TU)
    for m in pignons(mai):
        hublot(b, b, m, m.long / 2, m.haut + m.long * mai.pente / 2 * 0.40, min(0.55, m.long * 0.075), rng, ('blanc', BL))
        for s in (1.3, m.long - 1.3):
            if all(not (o[0] - 0.4 < s < o[1] + 0.4) or o[3] < m.haut - 1.4 for o in m.trous):
                ancre_de_mur(b, m, s, m.haut - 0.75, 0.62, 0.02)
    poupes = ajouts(mai, 'stern')
    for q in poupes:
        poupe(b, q, rng, TU)
    if not poupes and place > 0.70:                                                                                # sans château de poupe, l'enseigne à la baleine au-dessus de la porte
        medaillon(b, dessus, sp, 1.45, min(0.80, place - 0.12), rng, 3, 'baleine', (0.18, 0.36, 0.40), (0.95, 0.94, 0.88), ('blanc', BL))
    x0, _, z0, x1, y1, z1 = mai.p['chimney'][0]
    souche(b, mai, rng, 'chaux', BL * 0.98, 'plat', 0.12)
    for dx in (-0.18, 0.18):
        tournage(b, 'tuile', [(0.12, 0), (0.12, 0.05), (0.10, 0.08), (0.09, 0.34), (0.115, 0.38), (0.115, 0.43), (0.08, 0.43), (0.08, 0.2)], ((x0 + x1) / 2 + dx, y1 - 0.02, (z0 + z1) / 2), Y, 12, (0.30, 0.50, 0.50), rng)
    for sg in (-1, 1):                                                                                             # les côtes de baleine qui encadrent la porte
        for ecart, r_ in ((demi + 0.62, 0.115),) + (((demi + 1.25, 0.125),) if poupes else ()):
            if not poupes and min(sp + sg * ecart, f.long - sp - sg * ecart) < 0.2:
                continue
            u = np.linspace(0, 1, 13)
            avance = (0.16 + 0.86 * (1 - np.cos(u * np.pi / 2)) ** 1.1) if poupes else 0.16 + 0.16 * np.sin(u * np.pi)
            pts = f.at(sp + sg * (ecart - (0.45 if poupes else 0.62) * u ** 1.6), -0.10 + (3.02 if poupes else 3.35) * np.sin(u * np.pi / 2) ** 0.92, avance)
            tube(b, 'os', pts, np.interp(u, (0, 0.10, 0.5, 0.9, 1), (1.35, 1.0, 0.95, 0.85, 1.05)) * r_, 10, 0, 0.72, X, tints(rng, IVOIRE, 0.03), rng)
    perron(b, mai, rng, GR * 1.08, 'taille', 2.9)
    dedans_de_maison(b, mai, 3, rng)


def lucarnes_du_toit(mai, a, vigies):
    """Deux lucarnes sur le devant du corps principal, loin de la vigie, des noues et de la cheminée."""
    if a.k:
        return
    cx0, _, cz0, cx1, _, cz1 = mai.p['chimney'][0]
    z = a.c.D / 2 - 0.95
    for x in (-0.325 * a.c.W, 0.325 * a.c.W):
        coins = [a.monde(x + s * 1.0, q) for s in (-1, 1) for q in (0.3, z + 0.3)]
        X_, _ = a.monde(x, z)
        if all(mai.garde(0, *q, 0.2) for q in coins) and not (cx0 - 1.0 < X_ < cx1 + 1.0 and cz1 > a.travers) and all(X_ + 1.0 < q[0] or X_ - 1.0 > q[3] for q in vigies):
            yield float(x)


def vigie(b, mai, q, rng, TU):
    """La vigie vitrée à cheval sur le faîte, et sa galerie : la boîte s'arrête au plancher de celle-ci."""
    x, z, w, d = (q[0] + q[3]) / 2, (q[2] + q[5]) / 2, q[3] - q[0], q[5] - q[2]
    T, p, sol = Bag(), mai.pente, q[4]
    faite = mai.ailes[0].c.faite
    block(T, 'blanc', (0, sol - 0.08, 0), (w + 0.16, 0.16, d + 0.16), BL, None, 0.02, 0, rng, 0.2)
    for sg in (-1, 1):
        ye = faite - p * (d / 2 - 0.10) - 0.05
        c = np.array(((-w / 2, ye, sg * (d / 2 - 0.10)), (w / 2, ye, sg * (d / 2 - 0.10)), (w / 2, sol - 0.10, sg * (d / 2 - 0.10)), (-w / 2, sol - 0.10, sg * (d / 2 - 0.10))))
        quad(T, 'blanc', *(c if sg > 0 else c[[1, 0, 3, 2]]), BL * 0.80)
        g = np.array(((sg * w / 2, ye, d / 2 - 0.10), (sg * w / 2, ye, 0.10 - d / 2), (sg * w / 2, sol - 0.10, 0.10 - d / 2), (sg * w / 2, sol - 0.10, d / 2 - 0.10)))
        quad(T, 'blanc', *(g if sg > 0 else g[[1, 0, 3, 2]]), BL * 0.75)
        for x_ in np.linspace(-w / 2 + 0.2, w / 2 - 0.2, 5):
            poutre(T, 'blanc', (x_, sol - 0.85, sg * (d / 2 - 0.10)), (x_, sol - 0.14, sg * (d / 2 + 0.02)), 0.10, 0.10, X, BL, 0.012, rng)
    a, c = w / 2 - 0.02, d / 2 - 0.02
    balustrade(T, [(-a, sol, c), (a, sol, c), (a, sol, -c), (-a, sol, -c), (-a, sol, c)], 0.80, rng, 'blanc', BL, 'bois', 0.20)
    R8 = 0.92
    for i in range(8):
        a0, a1 = (i - 0.5) * math.pi / 4, (i + 0.5) * math.pi / 4
        k8 = R8 / math.cos(math.pi / 8)
        m = Mur((math.sin(a0) * k8, sol, math.cos(a0) * k8), (math.sin(a1) * k8, sol, math.cos(a1) * k8), 2.05)
        fenetre(T, m, m.long / 2, 0.58, m.long - 0.18, 1.18, rng, ('blanc', BL), 0.05, 0.06, 0.02, (0, 2), 0.030, None, mur_=('blanc', SAR), appui=False)
        crepir(T, m, SAR, 'blanc', rng=rng, bosse=0.0, pas=0.6, sale=0.05)
        poutre(T, 'blanc', m.at(0, 0, 0.0), m.at(0, 2.05, 0.0), 0.12, 0.12, unit((math.sin(a0), 0, math.cos(a0))), BL, 0.014, rng)
        for y_, h_, sa in ((0.0, 0.10, 0.06), (1.86, 0.19, 0.12)):
            moulure(T, m, y_, h_, sa, rng, 'corniche', 'blanc', BL)
    fleche(T, (0, 0), 1.12, sol + 2.03, sol + 3.55, rng, 8, 0.0, (0.42, 0.30), 'tuile', TU, 0.17, 0.16, 0.014, 'ecaille', arete=('laiton', BRONZE_, 0.028), mur=0.9, dessous=('blanc', BL))
    epi(T, (0, sol + 3.46, 0), 0.5, rng, 'os', 1.0)
    girouette(T, (0, sol + 3.75, 0), rng, 'poisson', 1.25, 35, 1.0)
    b.merge(T, (x, 0, z))


def poupe(b, q, rng, TU):
    """Le château de poupe au-dessus de la porte, avec ses fenêtres d'arrière, son tableau à la rose des vents et ses fanaux."""
    x0, y0, z0, x1, y1, z1 = q
    o, y0 = np.array(((x0 + x1) / 2, 0, 0)), y0 + 0.15
    ext, dedans_, av = (x1 - x0) / 2 + 0.32, (x1 - x0) / 2 - 0.36, z1 - z0 - 0.16
    V0 = np.array(((-ext, z0), (-dedans_, z0 + av), (dedans_, z0 + av), (ext, z0)))
    coin = lambda i, y, k=1.0: o + np.array((V0[i][0] * k, y, z0 + (V0[i][1] - z0) * k + 0.10 * (y - y0) * (V0[i][1] > z0)))
    faces = [Mur(coin(i, y0), coin(i + 1, y0), y1 - y0) for i in range(3)]
    for i, f in enumerate(faces):
        n = 4 if i == 1 else 1
        for j in range(n):
            fenetre(b, f, f.long * (j + 0.5) / n, 0.88, 0.60 if i == 1 else 0.70, 1.18, rng, ('blanc', BL), 0.10, 0.07, 0.03, (1, 2), 0.032, None, arc=0.22, mur_=('blanc', SAR))
        crepir(b, f, SAR, 'blanc', rng=rng, bosse=0.0, pas=0.6, sale=0.1)
        for j in range(n + 1):
            tournage(b, 'laiton', [(0.085, 0.74), (0.085, 0.80), (0.055, 0.84), (0.070, 1.05), (0.055, 1.55), (0.045, 1.95), (0.075, 2.02), (0.085, 2.08), (0.085, 2.14)], f.at(f.long * j / n, 0, 0.06), UP, 10, BRONZE_)
        for y, h_, sa in ((0.0, 0.17, 0.10), (0.66, 0.12, 0.09), (2.14, 0.14, 0.12), (2.40, 0.22, 0.24)):
            moulure(b, f, y, h_, sa, rng, 'corniche' if y > 2.3 else 'tore', 'blanc', BL)
        frise(b, 3, 'vagues', f.at(0.03, 0.42, 0.012), f.at(f.long - 0.03, 0.42, 0.012), f.n, 0.44, (0.96, 0.95, 0.88), mat=None)
        frise(b, 3, 'ecailles', f.at(0.03, 2.34, 0.012), f.at(f.long - 0.03, 2.34, 0.012), f.n, 0.14, (0.96, 0.95, 0.88))
    n = 5                                                                                                          # la voûte bordée qui le porte, moins creuse que sur la planche : la porte passe dessous
    ring = lambda u: np.array([coin(i, y0 - 0.30 * (1 - (1 - u) ** 2.2), (1 - u) ** 0.62 + 0.02) for i in range(4)])
    for i in range(n):
        r0, r1 = ring(i / n), ring(min((i + 1) / n, 0.985))
        for j in range(3):
            quad(b, 'blanc', r1[j], r1[j + 1], r0[j + 1], r0[j], np.asarray(tints(rng, (SAR if i % 2 else BL) * 0.95, 0.05)) * 0.92)
            tube(b, 'blanc', [r0[j], r0[j + 1]], 0.028, 5, tint=BL)
    medaillon(b, faces[1], faces[1].long / 2, 0.42, 0.40, rng, 3, 'baleine', (0.18, 0.36, 0.40), (0.95, 0.94, 0.88), ('laiton', BRONZE_), 0.02)
    L_ = dedans_ + 0.10                                                                                            # le tableau cintré, la rose des vents, trois fanaux
    xs = np.linspace(-L_, L_, 25)
    hy, zt = y1 + 0.14 + 0.72 * np.cos(xs / L_ * np.pi / 2) ** 0.8, z0 + av + 0.10 * (y1 - y0) + 0.06
    P_ = np.stack([np.stack([xs, np.full(25, y1 - 0.02), np.full(25, zt)], 1), np.stack([xs, hy, np.full(25, zt + 0.05)], 1)], 1) + o
    uv = np.stack([np.stack([xs, 0 * xs], 1), np.stack([xs, -(hy - y1)], 1)], 1)
    grid(b, 'blanc', P_, uv, np.broadcast_to(SAR, P_.shape), np.broadcast_to(Z, P_.shape), True)
    grid(b, 'blanc', P_ - (0, 0, 0.09), uv, np.broadcast_to(SAR * 0.8, P_.shape), np.broadcast_to(-Z, P_.shape), False)
    poutre(b, 'blanc', np.stack([xs, hy + 0.03, np.full(25, zt)], 1) + o, None, 0.17, 0.10, UP, BL, 0.015, rng)
    signe(b, 3, 'rose', o + (0, y1 + 0.42, zt + 0.045), Z, 0.72, UP, (0.95, 0.94, 0.88), 0.006)
    for x in (-1.05, 1.05):
        signe(b, 3, 'poissons', o + (x, y1 + 0.24, zt + 0.045), Z, 0.40, UP, (0.95, 0.94, 0.88), 0.006)
    q0, q1, mur = coin(1, y1), coin(2, y1), z0 + 0.02
    haut = lambda x: np.array((o[0] + x, y1 + 0.62, mur))
    for a_, z_, f0, f1 in ((coin(0, y1) - (0.16, 0, 0), q0 + (-0.10, 0, 0.16), haut(-1.3), haut(-1.29)), (q0 + (-0.10, 0, 0.16), q1 + (0.10, 0, 0.16), haut(-1.3), haut(1.3)), (q1 + (0.10, 0, 0.16), coin(3, y1) + (0.16, 0, 0), haut(1.29), haut(1.3))):
        bardeaux(b, (f0, f1), (a_ + (0, 0.02, 0), z_ + (0, 0.02, 0)), 6, 'tuile', TU, rng, 0.17, 0.014, forme='ecaille')
    for x in (-L_ * 0.93, 0.0, L_ * 0.93):
        at = o + (x, float(np.interp(x, xs, hy)) + 0.06, zt)
        tournage(b, 'laiton', [(0.10, 0), (0.11, 0.03), (0.05, 0.08), (0.04, 0.16), (0.09, 0.20)], at, UP, 10, BRONZE_)
        tournage(b, 'verre', [(0.09, 0.20), (0.145, 0.32), (0.150, 0.40), (0.10, 0.52)], at, UP, 12, (1.0, 0.86, 0.60))
        tournage(b, 'laiton', [(0.115, 0.52), (0.12, 0.55), (0.07, 0.62), (0.03, 0.68), (0.035, 0.73), (0, 0.76)], at, UP, 10, BRONZE_)
