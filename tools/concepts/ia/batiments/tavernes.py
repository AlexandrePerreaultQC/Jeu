"""Les tavernes du jeu (planche 104), d'après leur plan : la halle des brumes, l'auberge du Luth d'or et le Ventre de la baleine.
Le porche, le lanterneau, la galerie et l'étage en saillie ont leur boîte dans src/world/home_families.gd (PARTS) : le dessin la suit.
Rien ne descend jusqu'au sol devant la façade : le porche tient au mur, on entre et on sort sans rien contourner."""
from bourgs import MORTIER, a_la_porte
from chaumieres import filets_et_avirons
from e104_taverne import crane_de_baleine, enseigne_chope, luth, os_courbe
from e90_puits import bordage_retourne
from e92_lanternes import lanterne_du_bourg
from fermes import clins
from manoirs import ajouts, perron
from noble import *  # noqa: F401,F403
from plan_de_maison import *  # noqa: F401,F403


def entre_les_baies(mai, y0, y1, marge):
    """Les milieux des pans libres de la façade, à cette hauteur."""
    return [(u + v) / 2 for u, v in hors(mai.facade, y0, y1, marge) if v - u > 0.5]


# --- 104.1 La halle des brumes ------------------------------------------------------------------------------------------

def des_brumes(e, mai):
    b, rng, t, H = e.partie('maison'), e.rng, mai.t, mai.H
    F, OC, PI = np.asarray(FUME), np.array((0.80, 0.69, 0.50)), (0.66, 0.68, 0.72)
    BO, TOIT = np.array((0.60, 0.62, 0.67)), np.array((0.50, 0.55, 0.62))
    bord = ('chene', F * 0.7)
    vol = dict(tint=F * 0.86, sorte='planches', ferrure=(FER, 'lance'), ouvert=165)
    f, sp, demi = a_la_porte(mai)

    def une_porte(m, s, w, h, droite, angle):
        porte(b, m, s, w, h, rng, ('chene', F * 0.98), ('chene', F), 0.30, ouverte=mai.gonds(m, True)[1], deux=True, ferrure=(FER, 'crosses'), profond=t, mur_=bord, linteau=0.06, sors=0.09, seuil=None, gonds=t + 0.05)
        for sg in (-1, 1):
            q = s + sg * (w / 2 + 0.15)
            frise(b, 1, 'tresse', m.at(q, h - 0.08, 0.092), m.at(q, 0.16, 0.092), m.n, 0.23, GRAVE[1])
        frise(b, 1, 'corbeaux', m.at(s - w / 2 - 0.25, h + 0.15, 0.112), m.at(s + w / 2 + 0.25, h + 0.15, 0.112), m.n, 0.24, GRAVE[1])

    ouvertures(b, mai, rng, une_porte, lambda m, s, y, w, h: fenetre(b, m, s, y, w, h, rng, ('chene', F), t, mur_=bord, volets=vol, linteau=0.10, sors=0.07, vb=Bag()))
    for m in mai.murs:
        moellons(b, m.decale(0.07), PIED, 0.66, rng, (0.54, 0.30), PI, profond=(0.03, 0.11), mousse=0.35)
        ajoute(b, crepir(Bag(), m, (0.10, 0.10, 0.10), 'crepi', 0.62, float(m.top(m.long / 2)), rng, 0.0, 3.0, 0.0, -0.045), PRES)      # le noir derrière les planches
        bardage(b, m, mai.dessus(m), 'chene', BO, 0.29, 0.05, 0.008, rng, lambda s: 0.62, spread=0.12)
        for y, nom in ((0.74, None), (2.62, 'runes'), (H - 0.13, 'corbeaux')):                                    # les lisses sculptées
            couchee(b, m, y, 0.22, 0.20, rng, F, 0.09, depasse=0.10, marge=0.32)
            for a, z in hors(m, y - 0.11, y + 0.11, 0.32) if nom else ():
                if z - a > 0.8:
                    frise(b, 1, nom, m.at(a + 0.22, y, 0.092), m.at(z - 0.22, y, 0.092), m.n, 0.17, GRAVE[1])
        if m.pignon:
            for part, motif in ((0.40, 'spirales'), (0.70, None)):
                y = H + part * m.pignon * m.long / 2
                g = (y - H) / m.pignon
                piece(b, m, (g, y), (m.long - g, y), 0.20, 0.18, F, rng, 0.08, c=0.02)
                if motif:
                    frise(b, 1, motif, m.at(g + 0.3, y, 0.082), m.at(m.long - g - 0.3, y, 0.082), m.n, 0.15, GRAVE[1])
            bois_de_cerf(b, m.at(m.long / 2, H + 0.70 * m.pignon * m.long / 2 + 0.12, 0.09), 0.8, math.degrees(math.atan2(m.n[0], m.n[2])))
    poteaux = [(p, None) for p, _, _ in mai.angles()] + [(f.at(s, 0, 0.05), f) for s in entre_les_baies(mai, 0.8, 2.4, 0.30) if 1.0 < s < f.long - 1.0]
    for p, m in poteaux:                                                                                          # les poteaux ronds, sculptés de tresses, cerclés de fer
        o_ = tournage(Bag(), 'chene', [(0.235, 0.55), (0.24, 0.8), (0.205, 1.8), (0.20, H + 0.02)], (0, 0, 0), UP, 12, tints(rng, F * 1.0, 0.05), rng)
        frise_ronde(o_, 1, 'tresse', lambda y: 0.212, 1.40, 1.66, GRAVE[1], 24, 0.004)
        frise_ronde(o_, 1, 'spirales', lambda y: 0.208, 2.90, 3.12, GRAVE[1], 24, 0.004)
        for y in (0.92, 2.25, 3.55):
            tournage(o_, 'forge', [(0.225, y), (0.232, y + 0.004), (0.232, y + 0.056), (0.222, y + 0.06)], (0, 0, 0), UP, 14, FER)
        block(o_, 'roc', (0, 0.0, 0), (0.60, 1.14, 0.60), PI, None, 0.05, 0.015, rng, 0.4)
        b.merge(o_, p)
    porche = ajouts(mai, 'porch')[0]
    ecus = ((OC, SUIE, 4), (SUIE, CENDRE, 6), (CENDRE, SUIE, 2), (SUIE, OC, 8))
    fen = sorted(q[0] for q in f.fenetres)
    for i, s in enumerate(fen + [0.62, f.long - 0.62]):                                                           # les boucliers de la maison
        bouclier_rond(b, f.at(s, 3.42 if s in fen else 1.66, 0.16), unit(f.n - UP * 0.10), 0.47, rng, *ecus[i % 4][:2], quartiers=ecus[i % 4][2])
    for a in mai.ailes:                                                                                           # le toit d'écailles de bois, ses dragons, son lanterneau
        c, T = a.c, Bag()
        y = couvrir(T, c, rng, 0.50, 0.45, 'chene', TOIT, 0.30, 0.24, 0.026, 'pointu', 0.16, 0.13, 0.014, bois=('chene', F), coule=0.0, vert=(0.72, 0.78, 0.58))
        faitieres(T, c, rng, y, 0.45, 0.13, 0.9, 'chene', TOIT * 0.9, 0.0, mortier=(0.3, 0.3, 0.32))
        for p, u, o, sz in rives(T, c, rng, y, 0.45, 0.50, 0.34, 0.07, 'chene', F * 1.05, (1, 'tresse', GRAVE[1]), 1.05, coule=0.0, cotes=a.bouts()):
            sculpture(T, 'dragon', 'chene', p - u * 0.14, unit(u + UP * 0.15), unit(np.cross(o, u) * (1 if np.dot(np.cross(o, u), UP) > 0 else -1)), 1.05, F * 1.12, 1600, sz * o[0] < 0)
        mai.poser_toit(b, T, a.k, 0.10)
    for q in ajouts(mai, 'louver'):
        lanterneau(b, q, rng, BO, F, TOIT)
    # --- le porche : une toiture en écailles sur deux bras à tête de dragon
    c0, T = mai.ailes[0].c, Bag()
    larg, avance = (porche[3] - porche[0]) / 2, porche[5] - porche[2]
    cv = dict(mat='chene', tint=TOIT, rang=0.27, large=0.22, epais=0.024, forme='pointu', mousse=0.10, spread=0.13)
    PP = 1.10
    bouts, yp = pignon_avant(T, c0, mai.p['door_x'], rng, larg, avance - 0.08, porche[1] + 0.10, PP, cv, ('chene', F * 1.05), ('chene', F), 0.62, (1, 'tresse', GRAVE[1]), 0.26)
    for p, u, o, sg in bouts:
        sculpture(T, 'dragon', 'chene', p - u * 0.10, unit(u + UP * 0.12), unit(np.cross(o, u) * (1 if np.dot(np.cross(o, u), UP) > 0 else -1)), 0.70, F * 1.12, 1500, sg < 0)
    b.merge(T)
    x0, z0, yb = mai.p['door_x'], mai.p['door_z'], porche[1] + 0.16
    for sg in (-1, 1):
        x = x0 + sg * (larg - 0.36)                                                                                # sans masquer les fenêtres
        poutre(b, 'chene', (x, yb, z0 - 0.05), (x, yb, z0 + avance - 0.18), 0.18, 0.20, UP, F, 0.02, rng, bouts=1)
        u = np.linspace(0, 1, 9)
        poutre(b, 'chene', np.stack([np.full(9, x), yb - 1.05 * (1 - u) ** 1.1, z0 + 0.10 + (avance - 0.45) * u ** 1.6], 1), None, 0.19, 0.17, X, F * 1.05, 0.02, rng)
        sculpture(b, 'dragon', 'chene', (x, yb + 0.02, z0 + avance - 0.22), Z, UP, 0.52, F * 1.12, 1100, sg < 0)
    zt = z0 + avance - 0.34
    poutre(b, 'chene', (x0 - larg + 0.05, yb + 0.20, zt), (x0 + larg - 0.05, yb + 0.20, zt), 0.20, 0.22, UP, F * 1.05, 0.02, rng, bouts=1)
    frise(b, 1, 'runes', (x0 - larg + 0.2, yb + 0.20, zt + 0.103), (x0 + larg - 0.2, yb + 0.20, zt + 0.103), Z, 0.18, GRAVE[1])
    hp = yp - (yb + 0.28)
    f_ = Mur((x0 - hp / PP, yb + 0.28, zt - 0.06), (x0 + hp / PP, yb + 0.28, zt - 0.06), 0.0, PP)                  # le fronton peint d'ocre, derrière les bois
    planches = Bag()
    Ch.boarding(planches, f_.at, f_.n, (lambda s: float(f_.top(s)) - 0.06), f_.long, (), 'ocre', (0.80, 0.84, 0.88), 0.20, 0.04, 0.006, rng, lambda s: 0.0, 0.0, False, spread=0.07)
    ajoute(b, planches, de_loin.TOUT)
    for sg in (-1, 1):
        signe(b, 1, 'corbeau', f_.at(f_.long / 2 + sg * 0.80, 0.36, 0.03), Z, 0.42, UP, SUIE)
    bois_de_cerf(b, (x0, yb + 0.80, zt + 0.14), 1.05)
    libres = [s for s in entre_les_baies(mai, 2.8, 3.8, 0.0) if s > sp] or [f.long - 1.0]
    droite = [s for s in fen if s > sp]
    enseigne_chope(b, f, (sum(droite) / len(droite)) if droite else libres[0], 3.66, rng, 1.45, 0.92, bois=OC, n=0.24, lampe=False)
    souche(b, mai, rng, 'moellon', (0.62, 0.64, 0.68), 'dalle', 0.18, mousse=0.2)
    dalles(b, [(x0, z0 + 0.62, 2.7, 0.60)], rng, PI)
    dedans_de_maison(b, mai, 1, rng)


def lanterneau(b, q, rng, BO, F, TOIT):
    """Le lanterneau à fumée, à cheval sur le faîte, dans sa boîte ; ses ouïes luisent."""
    T, w, d = Bag(), q[3] - q[0] - 0.7, q[5] - q[2] - 0.5
    lc = Corps(w, d, 1.30, 0.95, base=q[1])
    for m in lc.murs:
        bardage(T, m, (lambda s, m=m: float(m.top(s)) - 0.02), 'chene', BO * 0.95, 0.24, 0.05, 0.008, rng, lambda s: 0.0, spread=0.12)
        if not m.pignon:
            for s in np.linspace(0.55, m.long - 0.55, 4):
                fenetre(T, m, s, 0.72, 0.62, 0.38, rng, ('chene', F), 0.0, 0.07, 0.05, (2, 0), 0.03, None, mur_=('chene', F * 0.7), percer=False, n=0.04, appui=False)
        piece(T, m, (-0.08, lc.H - 0.07), (m.long + 0.08, lc.H - 0.07), 0.16, 0.16, F, rng, 0.08)
        for s in (0.0, m.long):
            piece(T, m, (s, 0), (s, lc.H), 0.16, 0.16, F, rng, 0.06)
    y = couvrir(T, lc, rng, 0.24, 0.32, 'chene', TOIT, 0.26, 0.21, 0.024, 'pointu', 0.08, 0.13, 0.014, bois=('chene', F), coule=0.0, vert=(0.72, 0.78, 0.58))
    faitieres(T, lc, rng, y, 0.32, 0.10, 0.7, 'chene', TOIT * 0.9, 0.0, mortier=(0.3, 0.3, 0.32))
    for p, u, o, sz in rives(T, lc, rng, y, 0.32, 0.24, 0.20, 0.05, 'chene', F * 1.05, (1, 'entailles', GRAVE[1]), 0.36, coule=0.0):
        sculpture(T, 'corbeau', 'chene', p - u * 0.06, unit(u * 0.4 + np.array((0, 0, -sz)) * 1.0 + UP * 0.1), UP, 0.42, F * 1.12, 700, sz * o[0] < 0)
    b.merge(T, ((q[0] + q[3]) / 2, 0, (q[2] + q[5]) / 2))


# --- 104.2 L'auberge du Luth d'or ------------------------------------------------------------------------------------------

def du_luth(e, mai):
    b, rng, t, H = e.partie('maison'), e.rng, mai.t, mai.H
    BRUN, ROUGE = np.array((0.46, 0.42, 0.42)), np.array((0.52, 0.17, 0.135))
    OC, PI, TU = np.array((0.93, 0.82, 0.62)), np.array((0.80, 0.78, 0.74)), np.array((0.60, 0.42, 0.36))
    orne = lambda leaf, w, h: signe(leaf, 2, 'soleil', (w / 2, h / 2, 0.026), Z, min(w, h) * 0.60, UP, DORE)
    vol = dict(tint=ROUGE, mat='blanc', sorte='panneaux', ferrure=None, ouvert=172, decor=orne)
    fl = dict(tons=((0.98, 0.46, 0.42), (1.0, 0.98, 0.94), (0.96, 0.78, 0.44)), bac=('chene', MIEL), haut=(0.10, 0.17))
    f, sp, demi = a_la_porte(mai)
    porte_ = lambda m, s, w, h, droite, angle: porte(b, m, s, w, h, rng, ('blanc', ROUGE), ('chene', BRUN), 0.22, 0.10, mai.gonds(m, True)[1], 'planches', ((0.56, 0.52, 0.44), 'crosses'), t, mur_=('crepi', OC), deux=True, seuil=None, gonds=t + 0.05)
    ouvertures(b, mai, rng, porte_, lambda m, s, y, w, h: fenetre(b, m, s, y, w, h, rng, ('chene', BRUN), t, 0.11, 0.055, volets=vol, fleurs=fl if m.cote == 0 else None, mur_=('crepi', OC), linteau=0.02, vb=Bag()))
    for m in mai.murs:
        crepir(b, m, OC, rng=rng, y0=0.55, sale=0.28)
        appareiller(b, m.decale(0.07), PIED, 0.58, rng, 0.29, (0.42, 0.80), 'taille', PI * 0.95, (0.0, 0.02), 0.020, 0.010, 0.05, fond=MORTIER, mousse=0.10)
        for u, v in ([(0, m.long)] if m is not f else [(0, sp - demi - 0.24), (sp + demi + 0.24, m.long)]):
            poutre(b, 'taille', m.at(u, 0.60, 0.02), m.at(v, 0.60, 0.02), 0.20, 0.06, UP, PI * 1.08, 0.012, rng)
        P_ = appuyer(m, 1.15)
        mo = motifs(m, P_, ['x', '.', 'x'], ['.', '='], '/', 0.12)
        if m is f:
            i = next(i for i in range(len(P_) - 1) if P_[i] < sp < P_[i + 1])
            for bouts, ornes in ((P_[:i + 1], mo[:i]), (P_[i + 1:], mo[i + 1:])):
                colombage(b, m, 0.62, 2.78, bouts, ornes, rng, BRUN, 0.17, arc=0.08, sabliere=(0.16, 0.18))
        else:
            colombage(b, m, 0.62, 2.78, P_, mo, rng, BRUN, 0.17, arc=0.08, sabliere=(0.16, 0.18))
        n = max(3, int(round(m.long / 1.15)))
        colombage(b, m, 2.86, H, list(np.linspace(0.11, m.long - 0.11, n + 1)), [('^', 'v')[j % 2] for j in range(n)], rng, BRUN, 0.16, arc=0.10, sabliere=(0.18, 0.20))
    for m in pignons(mai):
        colombage_pignon(b, m, H, rng, BRUN, entraits=(0.42, 0.72), montants=(-0.62, 0.62, -1.9, 1.9, -3.1, 3.1), arc=0.07)
        frise(b, 2, 'pampre', m.at(0.35, H - 0.10, 0.048), m.at(m.long - 0.35, H - 0.10, 0.048), m.n, 0.15, GRAVE[2])
        medaillon(b, m, m.long / 2, H + 1.05, 0.52, rng, 2, 'soleil', (0.50, 0.15, 0.12), (0.98, 0.80, 0.42), ('chene', BRUN), 0.05)
    cv = dict(tint=TU, rang=0.20, large=0.19, forme='ecaille', mousse=0.05)
    for q in ajouts(mai, 'awning'):                                                                                # la galerie de tuiles au-dessus des fenêtres, ses lanternes
        s0, s1 = sorted((f.s(q[0], q[5]), f.s(q[3], q[5])))
        appentis(b, f, s0, s1, q[1] + 0.10, q[5] - q[2] - 0.05, 0.42, rng, cv, ('chene', BRUN), 9.0)
        for s in (s0 + 0.55, s1 - 0.55):
            b.merge(lanterne_du_bourg(0.62, rng), f.at(s, q[1] + 0.08, q[5] - q[2] - 0.16))
    c, T = mai.ailes[0].c, Bag()                                                                                   # le grand toit, l'étage en saillie, deux lucarnes
    y = couvrir(T, c, rng, 0.45, 0.45, 'tuile', TU, 0.225, 0.20, 0.018, 'ecaille', 0.10, 0.10, 0.016, bois=('chene', BRUN), coule=0.0)
    faitieres(T, c, rng, y, 0.45, 0.14, 0.36, 'tuile', TU * 1.02, 0.0)
    rives(T, c, rng, y, 0.45, 0.45, 0.28, 0.055, 'chene', BRUN * 1.1, (2, 'pampre', GRAVE[2]), coule=0.0)
    saillie = ajouts(mai, 'jetty')[0]
    LW, SA = saillie[3] - saillie[0] - 0.24, saillie[5] - c.D / 2 - 0.06
    LH, LP = 1.55, 1.02

    def fronton(L, q):
        n = q.long
        for s_ in (0.92, n - 0.92):
            fenetre(L, q, s_, (q.haut - 0.98) * 0.62, 0.78, 0.98, rng, ('chene', BRUN), 0.012, 0.09, 0.05, (1, 0), 0.036, 'losanges', mur_=('crepi', OC), percer=False, n=0.035, plomb_pas=0.13)
        for s_ in (1.56, n - 1.56, 0.38, n - 0.38):
            piece(L, q, (s_, 0.1), (s_, q.haut), 0.13, 0.13, BRUN, rng, 0.05)
        piece(L, q, (0, 0.08), (n, 0.08), 0.20, 0.18, BRUN * 1.05, rng, 0.09)
        frise(L, 2, 'pampre', q.at(0.08, 0.08, 0.092), q.at(n - 0.08, 0.08, 0.092), q.n, 0.15, GRAVE[2])
        k = q.pignon * n / 2
        for a_, z_ in (((n / 2, q.haut), (n / 2, q.haut + k - 0.2)), ((n / 2 - 1.0, q.haut), (n / 2, q.haut + 1.0)), ((n / 2 + 1.0, q.haut), (n / 2, q.haut + 1.0))):
            piece(L, q, a_, z_, 0.13, 0.12, BRUN, rng, 0.045)
        luth(L, q.at(n / 2 + 0.02, q.haut + 0.60, 0.11), unit(UP * 0.80 + q.d * 0.6), q.n, 1.25, table=(1.0, 0.84, 0.50))

    xd = mai.p['door_x']
    lucarne(T, None, c, xd, rng, LW, LH, 1, -SA, LP, ('crepi', OC), ('chene', BRUN), dict(mat='tuile', tint=TU, rang=0.21, large=0.19, forme='ecaille', mousse=0.05), (1.05, 1.10), 'losanges', (0.12, 0.06), 0.07, rive=('chene', BRUN * 1.1), fronton=fronton)
    zf = c.D / 2 + SA
    yf = c.faite + 0.07 * math.hypot(1, c.pente) - c.pente * zf - 0.12
    q = Mur((xd - LW / 2, yf - 0.02, c.D / 2), (xd + LW / 2, yf - 0.02, c.D / 2), 1)
    quad(T, 'chene', (xd - LW / 2, yf, c.D / 2 - 0.1), (xd + LW / 2, yf, c.D / 2 - 0.1), (xd + LW / 2, yf, zf), (xd - LW / 2, yf, zf), BRUN * 0.6, two=True)
    for s_ in np.linspace(0.14, LW - 0.14, 8):
        poutre(T, 'chene', q.at(s_, -0.08, -0.05), q.at(s_, -0.08, SA + 0.05), 0.13, 0.16, UP, tints(rng, BRUN, 0.05), 0.015, rng, bouts=1)
    for s_ in (0.16, 0.95, LW - 0.95, LW - 0.16):
        console(T, q, s_, -0.16, SA - 0.02, 0.66, rng, BRUN * 1.05, large=0.16)
    epi(T, (xd, yf + 0.12 + LH + LP * LW / 2 + 0.10, zf - 0.10), 0.90, rng, 'or', 1.15)
    x0, x1 = mai.p['chimney'][0][0], mai.p['chimney'][0][3]
    for x in (xd - 0.35 * c.W, xd + 0.35 * c.W):
        if mai.p['chimney'][0][5] < 0.6 or not x0 - 1.0 < x < x1 + 1.0:
            lucarne(T, None, c, x, rng, 1.40, 0.88, 1, 1.25, 1.05, ('crepi', OC), ('chene', BRUN), dict(mat='tuile', tint=TU, rang=0.18, large=0.17, forme='ecaille', mousse=0.05), (0.78, 0.76), 'losanges')
    for sx in (-1, 1):
        epi(T, (sx * (c.W / 2 + 0.46), y + 0.05, 0), 0.90, rng, 'or', 1.05)
    mai.poser_toit(b, T, 0, 0.10)
    souche(b, mai, rng, 'brique', None, 'mitre', 0.30, mitre=2)
    enseigne_chope(b, f, sp + 1.72, 3.60, rng, 1.60, 0.92, ('forge', FER), OC * 0.95, n=0.05, lampe=False)
    for bout, sens in ((0.40, 1), (f.long - 0.40, -1)):                                                            # une vigne à chaque bout de la façade
        grimpante(b, f, bout, 0.02, 2.2, rng, 0.35, 0.07, 'feuillu', (0, 2), (0.80, 0.98, 0.72), 20, (0.18, 0.28), fleurs=((0.94, 0.80, 0.52), 14))
    perron(b, mai, rng, PI, 'taille', 2.9)
    dedans_de_maison(b, mai, 2, rng)


# --- 104.3 Le Ventre de la baleine -----------------------------------------------------------------------------------------

def de_la_baleine(e, mai):
    b, rng, t, H = e.partie('maison'), e.rng, mai.t, mai.H
    BL, SAR, OC = np.array((0.95, 0.95, 0.92)), np.array((0.30, 0.44, 0.46)), np.array((0.90, 0.82, 0.68))
    GR, TOIT = np.array((0.72, 0.73, 0.75)), np.array((0.60, 0.67, 0.72))
    bord = ('blanc', BL * 0.8)
    f, sp, demi = a_la_porte(mai)
    porte_ = lambda m, s, w, h, droite, angle: porte(b, m, s, w, h, rng, ('blanc', SAR), ('blanc', BL), 0.18, 0.0, mai.gonds(m, True)[1], 'z', ((0.50, 0.58, 0.62), 'droit'), t, mur_=bord, deux=True, seuil=None, gonds=t + 0.05)
    vol = dict(tint=SAR, mat='blanc', sorte='z', ferrure=None, ouvert=170)
    ouvertures(b, mai, rng, porte_, lambda m, s, y, w, h: fenetre(b, m, s, y, w, h, rng, ('blanc', BL), t, 0.11, 0.06, volets=vol if m.cote != 1 else None, mur_=bord, linteau=0.05, vb=Bag()))
    for m in mai.murs:
        clins(b, m, H, rng, 'blanc', OC, 0.62, 0.185)
        moellons(b, m.decale(0.07), PIED, 0.68, rng, (0.60, 0.32), GR, profond=(0.03, 0.11), mousse=0.20, chaux=0.0)
        for s in (0.10, m.long - 0.10):
            piece(b, m, (s, 0.64), (s, m.haut), 0.22, 0.10, BL, rng, 0.06, 'blanc')
        piece(b, m, (0, H - 0.10), (m.long, H - 0.10), 0.22, 0.10, BL, rng, 0.06, 'blanc')
        if m.pignon:
            frise(b, 3, 'vagues', m.at(0.3, H - 0.10, 0.062), m.at(m.long - 0.3, H - 0.10, 0.062), m.n, 0.16, (0.36, 0.56, 0.58))
            hublot(b, b, m, m.long / 2, H + 1.55, 0.48, rng, ('blanc', BL))
    c, T = mai.ailes[0].c, Bag()
    y = couvrir(T, c, rng, 0.45, 0.45, 'bois', TOIT, 0.26, 0.20, 0.020, 'droit', 0.10, 0.10, 0.012, bois=('blanc', BL * 0.8), coule=0.0, vert=(0.72, 0.80, 0.62))
    faitieres(T, c, rng, y, 0.45, 0.12, 0.8, 'bois', TOIT * 0.92, 0.0, mortier=(0.4, 0.42, 0.44))
    rives(T, c, rng, y, 0.45, 0.45, 0.30, 0.055, 'blanc', BL, (3, 'cordage', (0.96, 0.95, 0.88)), coule=0.0)
    squelette(T, c, y, rng)
    mai.poser_toit(b, T, 0, 0.10)
    barque_du_porche(b, ajouts(mai, 'porch')[0], rng, BL, SAR)
    x0, _, z0, x1, y1, z1 = mai.p['chimney'][0]
    souche(b, mai, rng, 'chaux', (0.93, 0.94, 0.92), 'plat', 0.12)
    for x in (x0 + 0.22, x1 - 0.22):
        tournage(b, 'tuile', [(0.13, 0), (0.13, 0.05), (0.10, 0.08), (0.09, 0.36), (0.12, 0.40), (0.12, 0.45), (0.08, 0.45), (0.08, 0.2)], (x, y1 - 0.02, (z0 + z1) / 2), Y, 12, (0.66, 0.40, 0.31), rng)
    enseigne_chope(b, f, sp + 3.0, 3.55, rng, 1.65, 0.95, ('laiton', BRONZE), OC, ('laiton', BRONZE), n=0.06)
    s = np.linspace(0.45, 3.10, 13)                                                                                # un filet et ses flotteurs de verre, au-dessus des fenêtres
    P_ = np.stack([f.at(s, np.full(13, 3.80 - 0.09 * k) - 0.20 * np.sin(np.linspace(0, np.pi * 2, 13)) ** 2 * (1 - k / 9), np.full(13, 0.12 + 0.012 * k)) for k in range(8)], 1)
    filet_jete(b, P_, (0.50, 0.60, 0.56), 0.85, (1, 4, 7, 10), rng)
    for q, yy, ton in ((0.95, 3.12, (0.44, 0.66, 0.60)), (1.80, 2.92, (0.40, 0.60, 0.66)), (2.65, 3.15, (0.56, 0.70, 0.56))):
        boule(b, 'verre', f.at(q, yy, 0.28), 0.14, ton, 14, 9)
        tour_de_corde(b, f.at(q + 0.145 * np.sin(np.linspace(0, 6.28, 14)), yy + 0.145 * np.cos(np.linspace(0, 6.28, 14)), np.full(14, 0.28)), 0.008)
    nu = next(m for m in pignons(mai) if not m.fenetres)
    filets_et_avirons(b, nu, 1.2, nu.long - 1.2, rng)
    perron(b, mai, rng, GR * 1.08, 'taille', 2.9)
    dedans_de_maison(b, mai, 3, rng)


def squelette(T, c, y, rng):
    """La baleine en os couchée sur le toit : l'échine sur la faîte, douze paires de côtes à plat sur les pans, le crâne et la queue au vent."""
    A, P = c.W / 2, c.pente
    x0, x1, n = A - 0.25, -A - 1.9, 41
    ech = lambda x: y + 0.20 + 0.95 * max(0.0, (-A - 0.5 - x) / 1.6) ** 1.6
    k_ = 1.0 - 0.74 * np.linspace(0, 1, n) ** 1.7                                                                  # l'écart suit la taille des vertèbres
    xs = x0 + (x1 - x0) * np.concatenate([[0], np.cumsum((k_[1:] + k_[:-1]) / 2)]) / ((k_[1:] + k_[:-1]) / 2).sum()
    for i, x in enumerate(xs):
        q, k = i / (n - 1), float(k_[i])
        d = unit((-0.05, ech(x - 0.05) - ech(x), 0))
        u = np.cross(Z, d) * (1 if np.cross(Z, d)[1] > 0 else -1)
        o = np.array((x, ech(x), 0))
        tournage(T, 'os', [(0.0, -0.15 * k), (0.185 * k, -0.15 * k), (0.15 * k, -0.06 * k), (0.15 * k, 0.06 * k), (0.185 * k, 0.15 * k), (0.0, 0.15 * k)], o, d, 11, tints(rng, IVOIRE, 0.05), rng)
        if q < 0.93:
            h_ = (0.50 * math.sin(math.pi * min(0.25 + q, 1.0)) + 0.10) * (1 if q > 0.05 else 0.6)
            poutre(T, 'os', o + u * 0.12 * k, o + u * (0.14 * k + h_) + d * 0.10, 0.055, 0.17 * k, d, tints(rng, IVOIRE, 0.05), 0.02, rng, scale=None)
            for s in (-1, 1):
                poutre(T, 'os', o + Z * s * 0.13 * k, o + Z * s * 0.65 * k - UP * 0.16 * k, 0.15 * k, 0.05, UP, tints(rng, IVOIRE, 0.05), 0.016, rng)
    for i in range(12):
        x = A - 0.95 - i * (2 * A - 3.0) / 11
        L = (c.D / 2 + 0.36) * (0.62 + 0.38 * math.sin(math.pi * min(1.0, 0.18 + i / 12))) * (0.9 if i < 1 else 1.0)
        for s in (-1, 1):
            w = np.linspace(0, 1, 13)
            z = 0.12 + (L - 0.12) * np.sin(w * np.pi / 2) ** 0.92
            yy = c.faite + 0.21 - P * z + 0.13 * np.sin(np.pi * w) ** 0.8                                          # presque à plat : on marche sur ce toit
            xx = x + 0.62 * np.sin(np.pi * w ** 0.9) - 0.42 * w + rng.normal(0, 0.02)
            os_courbe(T, np.stack([xx, yy, s * z], 1), np.interp(w, (0, 0.1, 0.6, 1), (0.085, 0.105, 0.085, 0.045)), rng, 0.62, 8, 0, X)
        if i % 3 == 1:                                                                                             # amarrées à la faîte
            for s in (-1, 1):
                cord(T, spline(np.array([(x - 0.06, ech(x) + 0.05, s * 0.05), (x - 0.02, ech(x) - 0.10, s * 0.32), (x + 0.03, c.faite - P * 0.75 + 0.18, s * 0.75)]), 9), 0.018, 5, 0.9)
    crane_de_baleine(T, (A - 0.15, y + 0.40, 0), rng, 1.0, 0, -14)


def barque_du_porche(b, boite, rng, BL, SAR):
    """Le porche : une demi-barque retournée, dans sa boîte, sur deux côtes de baleine qui partent du mur au-dessus des volets."""
    x, y0, z0 = (boite[0] + boite[3]) / 2, boite[1] + 0.07, boite[2]
    demi, prof, haut = (boite[3] - boite[0]) / 2 - 0.05, (boite[5] - z0) / 2 - 0.02, boite[4] - y0 - 0.18

    def S(u, f):
        u, f = np.broadcast_arrays(np.asarray(u, float), np.asarray(f, float))
        g = (np.maximum(np.sin(np.clip(u, 0, 1) * np.pi), 0) ** 0.5 * 0.94 + 0.06) * np.interp(u, (0, 0.04, 0.96, 1.0), (0.10, 1, 1, 0.55))
        a = f * np.pi / 2
        yb = 0.16 * np.abs(2 * u - 1) ** 2.2 + (haut - 0.14 * np.abs(2 * u - 1) ** 3) * np.sin(a) ** 0.92
        return np.stack([demi * (1 - 2 * u) - 0.24 * np.cos(np.pi * u) * (1 - f), yb, prof * g * np.cos(a) ** 0.80], -1)
    q = Bag()
    bordage_retourne(q, S, 8, ((0.24, 0.42, 0.45), BL, BL * 0.98, (0.70, 0.20, 0.15), BL, BL * 0.97, BL * 0.95, BL * 0.95), rng)
    prisme(q, 'bois', np.stack([S(u, 1.0) for u in np.linspace(0.0, 1.0, 15)]) + (0, 0.030, 0), pan(0.07, 0.13, 0.012), Z, np.asarray(DERIVE) * 0.92, None, rng)
    for s in (1, -1):
        prisme(q, 'blanc', np.stack([S(u, 0.0) for u in np.linspace(0.0, 1.0, 17)]) * (1, 1, s) + (0, 0, s * 0.014), pan(0.06, 0.06, 0.010), Y, SAR, None, rng)
    for u in (0.14, 0.28, 0.42, 0.58, 0.72, 0.86):
        r = np.stack([S(u, w) for w in np.linspace(0, 1, 7)])
        prisme(q, 'bois', np.concatenate([r, (r * (1, 1, -1))[::-1][1:]]) - (0, 0.05, 0), pan(0.045, 0.045, 0.006), X, np.asarray(DERIVE) * 0.85, None, rng)
    b.merge(q, (x, y0, z0 + prof))
    for sg in (-1, 1):
        u = np.linspace(0, 1, 11)
        pts = np.stack([x + sg * (1.30 + 0.30 * u), y0 - 0.70 + 0.72 * np.sin(u * np.pi / 2) ** 0.8, z0 + 0.06 + (2 * prof - 0.36) * (1 - np.cos(u * np.pi / 2))], 1)
        os_courbe(b, pts, np.interp(u, (0, 0.2, 0.7, 1), (0.125, 0.105, 0.095, 0.080)), rng, 0.78, 10, 0, X)
        ligature(b, pts[-2], unit(pts[-1] - pts[-3]), 0.11, 0.16, 0.016)
        b.merge(lanterne(3, 0.85, rng), (x + sg * 1.30, y0 - 0.04, z0 + 2 * prof - 0.42))
