"""102. La maison de bourg à étage (« house_two ») : 10 x 7.8 m, étage à 3 m, murs de 6.1 m, pente 0.85, porte 1.6 x 2.4 au milieu ;
fenêtres à x = -3 et 3 devant, 0 derrière, z = 1.17 à droite et -1.56 à gauche, aux deux niveaux ; le foyer contre le mur de gauche.
python e102_maison_de_bourg.py <dossier> [choix] [brouillon]"""
import sys

from batir import *  # noqa: F401,F403
from e92_lanternes import lanterne_du_bourg, potence_dragon  # noqa: F401

W, D, H, S, P = 10.0, 7.8, 6.1, 3.0, 0.85
FOYER = (-4.42, 0.45)


def corps(saillie):
    """Le rez-de-chaussée et l'étage, qui avance de « saillie » sur la rue."""
    return Corps(W, D, S, 0), Corps(W, D + saillie, H - S, P, (0, saillie / 2), S)


def baies(lo, up):
    """Toutes les fenêtres du jeu : (mur, abscisse, bas, hauteur, étage, face)."""
    out = []
    for c, y, h, k in ((lo, 1.10, 0.95, 0), (up, 0.90, 0.76, 1)):
        for x in (-3.0, 3.0):
            out.append((c.avant, c.avant.s(x, 0), y, h, k, 'avant'))
        out.append((c.arriere, c.arriere.s(0, 0), y, h, k, 'arriere'))
        out.append((c.droite, c.droite.s(0, 1.17), y, h, k, 'droite'))
        out.append((c.gauche, c.gauche.s(0, -1.56), y, h, k, 'gauche'))
    return out


# --- 1. Près de la cité d'ardoise ------------------------------------------------------------------------------------------

def corbeaux(e):
    b, v, t, rng = e.partie('murs'), e.partie('vitres'), e.partie('toit'), e.rng
    lo, up = corps(0.34)
    F, BL = np.asarray(FUME), np.array((0.67, 0.69, 0.72))
    PI, CLE = np.array((0.66, 0.67, 0.69)), (0.82, 0.82, 0.83)
    A = W / 2
    porte(b, lo.avant, A, 1.6, 2.4, rng, ('chene', F * 1.05), arc=0.62, ouverte=62, encadre=False, ferrure=(FER, 'crosses'), mur_=('taille', PI * 0.8))
    voussoirs(b, lo.avant, A, 0, 1.6, 2.4, 0.62, 0.30, 0.075, rng, 'taille', CLE, 11, 0.022, cle=(0.46, 0.50, 0.60))
    vol = dict(tint=F * 1.0, sorte='planches', ferrure=(FER, 'lance'), ouvert=168)
    for m, s, y, h, k, ou in baies(lo, up):
        if k == 0:
            fenetre(b, m, s, y, 1.0, h, rng, ('chene', F), 0.18, plomb='carreaux', meneaux=(1, 0), volets=vol if ou != 'arriere' else None, encadre=False, sors=0.075, mur_=('taille', PI * 0.8), vb=v, plomb_pas=0.17)
            cadre_de_pierre(b, m, s, y, 1.0, h, rng, 0.14, 0.05, 'taille', CLE)
        else:
            fenetre(b, m, s, y, 1.0, h, rng, ('chene', F), 0.16, 0.11, 0.055, (1, 0), plomb='carreaux', volets=vol if ou != 'arriere' else None, mur_=('crepi', BL * 0.9), linteau=0.02, vb=v, plomb_pas=0.17)
    for m in lo.murs:
        appareiller(b, m, 0.0, S - 0.05, rng, 0.29, (0.40, 0.86), 'taille', PI, (0.004, 0.034), 0.018, 0.012, 0.09, 0.016, jeu=0.005, inegal=0.16, mousse=0.10)
        s = m.decale(0.085)
        appareiller(b, s, 0, 0.46, rng, 0.23, (0.50, 0.95), 'taille', PI * 0.88, (0.0, 0.03), 0.022, 0.012, 0.09, mousse=0.35)
    for m1, m2 in zip(lo.murs, lo.murs[1:] + lo.murs[:1]):
        chaine_d_angle(b, m1.b, m1.n, m2.n, 0.0, S - 0.05, rng, 0.33, (0.30, 0.56), 'taille', CLE, 0.10, 0.03)
    # l'étage : solives à têtes de corbeau, pans de bois noirs
    tete = lambda b_, at, n, i: sculpture(b_, 'corbeau', 'chene', at - n * 0.05 - UP * 0.01, n, UP, 0.36, F * 1.1, 700, i % 2 == 0) if i % 4 == 0 else None
    abouts(b, lo.avant, S - 0.10, rng, 0.60, 0.42, 0.15, 0.17, F * 1.02, tete=tete)
    for m in up.murs:
        crepir(b, m, BL, rng=rng, sale=0.30)
        P_ = appuyer(m, 1.15)
        colombage(b, m, 0.12, H - S, P_, motifs(m, P_, ['v'], ['.', '.', '^']), rng, F * 0.92, 0.16, arc=0.07, sabliere=(0.16, 0.20))
        sommiers(b, m, 0.03, rng, F * 1.0, 0.25, 1, 'tresse')
    frise(b, 1, 'runes', up.avant.at(0.2, H - S - 0.10, 0.048), up.avant.at(W - 0.2, H - S - 0.10, 0.048), up.avant.n, 0.15, GRAVE[1])
    for m in (up.droite, up.gauche):
        colombage_pignon(b, m, H - S, rng, F * 0.92, entraits=(0.52,), montants=(-0.5, 0.5, -1.7, 1.7), arc=0.05)
        frise(b, 1, 'corbeaux', m.at(0.35, H - S - 0.10, 0.048), m.at(m.long - 0.35, H - S - 0.10, 0.048), m.n, 0.15, GRAVE[1])
    signe(b, 1, 'corbeau', up.droite.at(up.droite.long / 2, H - S + 0.92, 0.02), up.droite.n, 0.86, UP, (0.86, 0.88, 0.92), 0.006)
    # le toit d'ardoise, sa crête de fer, deux lucarnes
    ARD = np.array((0.70, 0.695, 0.71))
    y = couvrir(t, up, rng, 0.40, 0.42, 'ardoise', ARD, 0.20, 0.21, 0.013, 'droit', 0.08, 0.075, 0.012, bois=('chene', F), coule=0.03)
    faitieres(t, up, rng, y, 0.42, 0.11, 0.44, 'ardoise', ARD * 0.82, 0.03, mortier=(0.45, 0.47, 0.52))
    rives(t, up, rng, y, 0.42, 0.40, 0.25, 0.05, 'chene', F, (1, 'entailles', GRAVE[1]))
    zc = up.centre[1]
    crete(t, -W / 2 - 0.2, W / 2 + 0.2, y + 0.04, zc, rng, 0.30, 0.36)
    for sx in (-1, 1):
        epi(t, (sx * (W / 2 + 0.44), y + 0.02, zc), 1.15, rng, 'fer', 1.15)
    for x in (-3.0, 3.0):
        lucarne(t, v, up, x, rng, 1.32, 0.92, 1, 0.80, 1.30, ('crepi', BL), ('chene', F), dict(mat='ardoise', tint=ARD, rang=0.17, large=0.17, epais=0.012, forme='ecaille', mousse=0.10), (0.70, 0.78), 'carreaux', leve=0.07)
        epi(t, (x, float(up.faite + 0.09 - P * (up.D / 2 - 0.80)) + 0.92 + 1.30 * 0.66 + 0.08, zc + up.D / 2 - 0.80 + 0.20), 0.55, rng, 'fer', 0.7)
    cheminee(t, (FOYER[0], H + 0.4, FOYER[1]), 10.75, 0.95, 0.86, rng, 'moellon', (0.70, 0.70, 0.72), mousse=0.15)
    # la lanterne au dragon, l'enseigne, les marches
    potence_dragon(b_ := Bag(), rng)
    b.merge(b_, lo.avant.at(A + 1.52, 2.18, 0.05), scale=0.9)
    enseigne(b, lo.avant, A - 1.75, 2.62, rng, 1, 'corbeau', 1.05, 1.0, (0.20, 0.21, 0.25), (0.86, 0.88, 0.92), n=0.03, forme='ecu')
    dalles(b, [(0, D / 2 + 0.62, 2.1, 0.55), (0.1, D / 2 + 1.25, 1.6, 0.6), (-0.25, D / 2 + 1.9, 1.1, 0.55)], rng, (0.74, 0.77, 0.83))
    herbes_au_pied(b, lo, rng, 90, (0, 0, 6, 1), (0.22, 0.5), (0.76, 0.86, 0.78), [(0, D / 2 + 0.3, 1.3)])
    dedans(b, lo, rng, 0.30, murs=(0.44, 0.45, 0.48), plancher=('chene', F), haut=S - 0.15, ou=(-2.8, 1.0, 0.4), force=2.2)


# --- 2. Le bourg à colombages ------------------------------------------------------------------------------------------------

def guildes(e):
    b, v, t, rng = e.partie('murs'), e.partie('vitres'), e.partie('toit'), e.rng
    lo, up = corps(0.44)
    BRUN, ROUGE = np.array((0.46, 0.42, 0.42)), (0.52, 0.17, 0.135)
    CR, OCRE = np.array((0.93, 0.90, 0.83)), np.array((0.93, 0.86, 0.75))
    PI = (0.86, 0.84, 0.79)
    A = W / 2
    porte(b, lo.avant, A, 1.6, 2.4, rng, ('blanc', ROUGE), ('chene', BRUN), 0.20, 0.50, 62, 'planches', ((0.56, 0.52, 0.44), 'crosses'), mur_=('crepi', CR))
    orne = lambda leaf, w, h: signe(leaf, 2, 'cles' if h < 0.9 else 'tour', (w / 2, h / 2, 0.026), Z, min(w, h) * 0.55, UP, DORE)
    vol = dict(tint=ROUGE, mat='blanc', sorte='panneaux', ferrure=None, ouvert=172, decor=orne)
    fl = dict(tons=((0.98, 0.46, 0.42), (1.0, 0.98, 0.94), (0.96, 0.78, 0.44)), bac=('chene', MIEL))
    for m, s, y, h, k, ou in baies(lo, up):
        fenetre(b, m, s, y, 1.0, h, rng, ('chene', BRUN), 0.16, 0.11, 0.055, (1, 0), plomb='losanges', volets=vol if ou != 'arriere' else None, fleurs=fl if (k, ou) in ((1, 'avant'), (0, 'droite'), (1, 'droite')) else None,
                mur_=('crepi', CR), linteau=0.02, vb=v)
    for m in lo.murs:
        crepir(b, m, CR, rng=rng, y0=0.5, sale=0.30)
        s = m.decale(0.06)
        appareiller(b, s, 0, 0.50, rng, 0.25, (0.40, 0.75), 'taille', PI, (0.0, 0.02), 0.018, 0.010, mousse=0.08)
        for u in [(0, m.long)] if m is not lo.avant else [(0, A - 1.02), (A + 1.02, W)]:
            poutre(b, 'taille', m.at(u[0], 0.52, 0.01), m.at(u[1], 0.52, 0.01), 0.18, 0.055, UP, np.asarray(PI) * 1.06, 0.012, rng)
        P_ = appuyer(m, 1.10)
        mo = motifs(m, P_, ['.'], ['.', '='], '/', 0.24)
        if m is lo.avant:                                                                                        # la porte prend toute sa travée
            i = next(i for i in range(len(P_) - 1) if P_[i] < A < P_[i + 1])
            colombage(b, m, 0.52, S - 0.02, P_[:i + 1], mo[:i], rng, BRUN, 0.17, arc=0.08, sabliere=(0.16, 0.20))
            colombage(b, m, 0.52, S - 0.02, P_[i + 1:], mo[i + 1:], rng, BRUN, 0.17, arc=0.08, sabliere=(0.16, 0.20))
            piece(b, m, (0, S - 0.12), (W, S - 0.12), 0.20, 0.18, BRUN, rng, 0.05)
        else:
            colombage(b, m, 0.52, S - 0.02, P_, mo, rng, BRUN, 0.17, arc=0.08, sabliere=(0.16, 0.20))
    abouts(b, lo.avant, S - 0.10, rng, 0.58, 0.50, 0.15, 0.17, BRUN * 1.05)
    for s in (0.12, 1.32, 3.70, W - 3.70, W - 1.32, W - 0.12):                                                      # les corbeaux sculptés
        console(b, lo.avant, s, S - 0.20, 0.44, 0.62, rng, BRUN * 1.05, large=0.16)
    for m in up.murs:
        crepir(b, m, OCRE, rng=rng, sale=0.25)
        P_ = appuyer(m, 1.05)
        colombage(b, m, 0.12, H - S, P_, motifs(m, P_, ['x', 'x', 'o'], ['.', '.', '^']), rng, BRUN, 0.16, arc=0.08, sabliere=(0.16, 0.20))
        sommiers(b, m, 0.03, rng, BRUN * 1.05, 0.26, 2, 'pampre')
        frise(b, 2, 'losanges', m.at(0.35, H - S - 0.10, 0.048), m.at(m.long - 0.35, H - S - 0.10, 0.048), m.n, 0.15, GRAVE[2])
    for m in (up.droite, up.gauche):                                                                               # les pignons avancent encore un peu
        q = m.decale(0.0)
        fenetre(b, q, m.long / 2, H - S + 0.62, 0.80, 0.92, rng, ('chene', BRUN), 0.10, 0.09, 0.05, (1, 0), plomb='losanges', mur_=('crepi', OCRE), percer=False, vb=v)
        colombage_pignon(b, m, H - S, rng, BRUN, entraits=(0.56,), montants=(-0.56, 0.56, -1.45, 1.45, -2.5, 2.5), arc=0.07)
    # le toit de tuiles, le grand fronton du milieu
    TU = np.array((0.62, 0.425, 0.355))
    y = couvrir(t, up, rng, 0.42, 0.45, 'tuile', TU, 0.22, 0.20, 0.018, 'ecaille', 0.10, 0.13, 0.016, bois=('chene', BRUN), coule=0.05)
    faitieres(t, up, rng, y, 0.45, 0.135, 0.36, 'tuile', TU * 1.02, 0.05)
    rives(t, up, rng, y, 0.45, 0.42, 0.24, 0.05, 'chene', BRUN * 1.1, (2, 'rosettes', GRAVE[2]))

    def fronton(L, f):
        signe(L, 2, 'cles', f.at(f.long / 2, f.haut + 0.52, 0.02), f.n, 0.62, UP, DORE, 0.006)
        for s_ in (0.62, f.long - 0.62):
            piece(L, f, (s_, 0), (s_, f.haut), 0.11, 0.12, BRUN, rng, 0.045)
        for a_, z_ in (((0.08, 0.04), (0.58, f.haut - 0.06)), ((f.long - 0.08, 0.04), (f.long - 0.58, f.haut - 0.06))):
            piece(L, f, a_, z_, 0.10, 0.10, BRUN, rng, 0.035)
    lucarne(t, v, up, 0, rng, 3.0, 1.05, 1, 0.42, 1.0, ('crepi', OCRE), ('chene', BRUN), dict(mat='tuile', tint=TU, rang=0.20, large=0.18, forme='ecaille', mousse=0.05), (1.0, 0.86), 'losanges', (0.24, 0.30), 0.07, fronton=fronton)
    zc = up.centre[1]
    for sx in (-1, 1):
        epi(t, (sx * (W / 2 + 0.46), y + 0.04, zc), 0.85, rng, 'or', 1.0)
    girouette(t, (0, up.faite + 0.09 - P * (up.D / 2 - 0.42) + 1.05 + 1.5 + 0.12, zc + up.D / 2 - 0.42 + 0.20), rng, 'fanion', 0.9, 40, 0.95)
    cheminee(t, (FOYER[0], H + 0.4, FOYER[1]), 10.9, 1.05, 0.72, rng, 'brique', chapeau='mitre', mitre=2)
    # lanternes, enseigne, marches, un rosier
    for sg in (-1, 1):
        b.merge(lanterne_du_bourg(0.95, rng), lo.avant.at(A + sg * 1.42, 2.16, 0.32))
        tube(b, 'laiton', lo.avant.at(np.full(5, A + sg * 1.42), (1.90, 2.08, 2.20, 2.22, 2.16), (0.03, 0.05, 0.12, 0.25, 0.32)), 0.012, 6, 14, tint=VIEIL_OR)
    enseigne(b, up.avant, A + 1.55, 0.62, rng, 2, 'balance', 1.05, 1.05, GARANCE, DORE, ('laiton', VIEIL_OR), n=0.05)
    grimpante(b, lo.avant, 0.55, 0.02, 2.75, rng, 0.70, 0.06, 'feuillu', (0, 2), (0.80, 0.98, 0.72), 34, (0.22, 0.34), fleurs=((0.94, 0.80, 0.52), 30))
    for i, (w_, z_) in enumerate(((2.3, 0.55), (2.8, 0.95))):
        block(b, 'taille', (0, 0.10 - 0.10 * i, D / 2 + z_ - 0.1), (w_, 0.20, 0.62), tints(rng, PI, 0.04), None, 0.02, 0.006, rng, 0.2)
    herbes_au_pied(b, lo, rng, 80, (4, 5, 7, 2, 6), (0.22, 0.44), (0.94, 1.0, 0.88), [(0, D / 2 + 0.3, 1.5)])
    dedans(b, lo, rng, 0.30, haut=S - 0.15, ou=(-2.8, 1.0, 0.4), force=2.2)


# --- 3. Les canaux ------------------------------------------------------------------------------------------------------------

def canal(e):
    b, v, t, rng = e.partie('murs'), e.partie('vitres'), e.partie('toit'), e.rng
    lo, up = corps(0.0)
    MER, BL, SAR = np.array((0.75, 0.79, 0.79)), np.array((0.95, 0.95, 0.92)), (0.30, 0.44, 0.46)
    PI = np.array((0.80, 0.80, 0.80))
    A = W / 2
    porte(b, lo.avant, A, 1.6, 2.4, rng, ('blanc', SAR), arc=0.80, ouverte=62, encadre=False, sorte='planches', ferrure=((0.50, 0.58, 0.62), 'droit'), mur_=('taille', PI))
    voussoirs(b, lo.avant, A, 0, 1.6, 2.4, 0.80, 0.24, 0.06, rng, 'taille', BL, 13, 0.02, cle=SAR)
    vol = dict(tint=SAR, mat='blanc', sorte='lames', ferrure=None, ouvert=170)
    for m, s, y, h, k, ou in baies(lo, up):
        fenetre(b, m, s, y, 1.0, h, rng, ('blanc', BL), 0.16, 0.11, 0.06, (1, 1), volets=vol if ou != 'arriere' else None, mur_=('taille', PI) if k == 0 else ('blanc', BL), linteau=0.06, vb=v)
    for m in lo.murs:
        appareiller(b, m, 0.0, S - 0.12, rng, 0.24, (0.38, 0.62), 'taille', PI, (0.0, 0.014), 0.014, 0.010, 0.06, 0.014)
        s = m.decale(0.09)                                                                                         # le pied goudronné et sa ligne d'algues
        appareiller(b, s, 0, 0.52, rng, 0.26, (0.55, 0.95), 'taille', (0.46, 0.50, 0.52), (0.0, 0.02), 0.022, 0.010, 0.08, mousse=0.30)
    for m1, m2 in zip(lo.murs, lo.murs[1:] + lo.murs[:1]):
        chaine_d_angle(b, m1.b, m1.n, m2.n, 0.52, S - 0.12, rng, 0.30, (0.28, 0.50), 'taille', BL, 0.055, 0.02)
    for m in up.murs:
        haut = float(m.top(m.long / 2))
        span = (lambda y, m=m: (0.0, m.long) if y <= m.haut or not m.pignon else ((y - m.haut) / m.pignon, m.long - (y - m.haut) / m.pignon))
        Ch.siding(b, m.at, m.n, span, haut, m.trous, 'blanc', MER, 0.165, rng, 0.022, 0.05, 0.045)
        piece(b, m, (-0.06, 0.0), (m.long + 0.06, 0.0), 0.24, 0.22, BL, rng, 0.09, 'blanc')
        frise(b, 3, 'vagues', m.at(0.05, 0.0, 0.092), m.at(m.long - 0.05, 0.0, 0.092), m.n, 0.18, (0.36, 0.56, 0.58))
        for s in (0.09, m.long - 0.09):
            piece(b, m, (s, 0.10), (s, m.haut), 0.18, 0.10, BL, rng, 0.055, 'blanc')
        if not m.pignon:
            piece(b, m, (0, m.haut - 0.10), (m.long, m.haut - 0.10), 0.18, 0.10, BL, rng, 0.055, 'blanc')
    # le toit de tuiles sarcelle entre deux pignons à redans
    TU = np.array((0.40, 0.55, 0.54))
    y = couvrir(t, up, rng, 0.38, -0.12, 'tuile', TU, 0.23, 0.21, 0.018, 'ecaille', 0.08, 0.13, 0.016, bois=('blanc', BL * 0.8), coule=0.0)
    faitieres(t, up, rng, y, -0.12, 0.13, 0.36, 'tuile', TU * 1.05, 0.0)
    for sx in (-1, 1):
        o = redans(t, up, sx, rng, 7, 0.34, 0.06, 'crepi', BL, ('taille', PI * 0.95), 0.62)
        if sx > 0:
            girouette(t, o + (0, 0.08, 0), rng, 'poisson', 1.1, 35, 0.95)
        else:
            epi(t, o + (0, 0.05, 0), 0.7, rng, 'os', 1.0)
    for m, sx in ((up.droite, 1), (up.gauche, -1)):                                                                  # œil-de-bœuf et ancres de fer
        hublot(b, v, m, m.long / 2, H - S + 1.15, 0.42, rng, ('blanc', BL))
        for s in (1.2, m.long - 1.2):
            ancre_de_mur(b, m, s, H - S - 0.45, 0.62, 0.075)
    # la lucarne à palan et sa charge
    lucarne(t, v, up, 0, rng, 1.75, 1.15, 1, 0.36, 0.95, ('blanc', MER * 1.02), ('blanc', BL), dict(mat='tuile', tint=TU, rang=0.20, large=0.18, forme='ecaille'), (0.78, 0.90), 'carreaux', (0.20, 0.34), 0.07, 0.30)
    zf, yf = up.D / 2 - 0.36, up.faite + 0.09 - P * (up.D / 2 - 0.36) + 1.15 + 0.95 * 0.875
    poutre(t, 'chene', (0, yf - 0.36, zf - 0.3), (0, yf - 0.36, zf + 1.05), 0.14, 0.17, UP, VIEUX, 0.015, rng, bouts=1)
    q = np.array((0, yf - 0.62, zf + 0.92))
    roue_ = Bag()
    tournage(roue_, 'chene', [(0, -0.035), (0.13, -0.035), (0.10, 0.0), (0.13, 0.035), (0, 0.035)], cotes=12, tint=MIEL)
    t.merge(roue_, q, roll=90)
    for s in (-1, 1):
        planche(t, 'forge', q + (s * 0.05, 0.22, 0), q + (s * 0.05, -0.16, 0), 0.045, 0.010, (s, 0, 0), FER, 0.002)
    bas = np.array((0, 5.62, zf + 1.04))
    cord(t, np.array((q + (0, 0, 0.12), bas + (0, 0.62, 0))), 0.015, 5)
    cord(t, np.array((q + (0, 0, -0.12), (0.10, 6.9, zf + 0.62), (0.34, 5.6, zf + 0.55))), 0.013, 5)
    t.merge(tonneau(0.24, 0.62, 16, 'chene', DERIVE, 'corde', rng), bas - (0, 0.10, 0))
    for a in range(4):
        d = np.array((math.sin(a * np.pi / 2 + 0.7), 0, math.cos(a * np.pi / 2 + 0.7)))
        cord(t, np.array((bas + (0, 0.66, 0), bas + d * 0.27 + (0, 0.40, 0), bas + d * 0.25 - (0, 0.10, 0))), 0.012, 4)
    cheminee(t, (FOYER[0] + 0.25, H + 0.4, FOYER[1]), 10.55, 0.95, 0.72, rng, 'chaux', BL * 0.98, 'plat')
    for x in (-0.22, 0.22):
        tournage(t, 'tuile', [(0.12, 0), (0.12, 0.05), (0.10, 0.08), (0.09, 0.34), (0.115, 0.38), (0.115, 0.43), (0.08, 0.43), (0.08, 0.2)], (FOYER[0] + 0.25 + x, 10.65, FOYER[1]), Y, 12, (0.30, 0.50, 0.50), rng)
    # le médaillon de la baleine, la lanterne de verre, des nasses
    medaillon(b, up.avant, A, 1.42, 0.82, rng, 3, 'baleine', (0.18, 0.36, 0.40), (0.95, 0.94, 0.88), ('blanc', BL))
    tube(b, 'laiton', lo.avant.at(np.full(4, A + 1.45), (2.02, 2.28, 2.36, 2.30), (0.04, 0.08, 0.22, 0.34)), 0.014, 6, 12, tint=BRONZE)
    b.merge(lanterne(3, 1.15, rng), lo.avant.at(A + 1.45, 2.29, 0.34))
    enseigne(b, lo.avant, A - 1.75, 2.58, rng, 3, 'ancre', 0.95, 0.95, (0.90, 0.92, 0.88), (0.16, 0.34, 0.38), ('laiton', BRONZE), n=0.05, forme='rond')
    nasse(b, (W / 2 - 0.65, 0.30, D / 2 + 0.55), 0.80, 0.27, rng, 15)
    nasse(b, (W / 2 - 0.75, 0.82, D / 2 + 0.50), 0.72, 0.25, rng, -8)
    for i, (w_, z_) in enumerate(((2.2, 0.55), (2.7, 0.98))):
        block(b, 'taille', (0, 0.10 - 0.10 * i, D / 2 + z_ - 0.08), (w_, 0.20, 0.62), tints(rng, PI, 0.05), None, 0.025, 0.008, rng, 0.25)
    herbes_au_pied(b, lo, rng, 60, (6, 7, 6), (0.24, 0.5), (0.94, 0.98, 0.86), [(0, D / 2 + 0.3, 1.5), (W / 2 - 0.7, D / 2 + 0.5, 0.9)])
    dedans(b, lo, rng, 0.30, murs=(0.56, 0.60, 0.60), plancher=('bois', DERIVE), haut=S - 0.15, ou=(-2.8, 1.0, 0.4), force=2.2)


CHOIX = {'numero': 102, 'element': "La maison de bourg", 'boite': (W + 0.9, 9.5, D + 0.9), 'choix': {
    1: {'titre': 'La maison aux corbeaux', 'texte': "pierre sombre, étage à pans de bois noirs, solives à têtes de corbeau, ardoises et crête de fer", 'fait': corbeaux},
    2: {'titre': 'La maison des guildes', 'texte': "torchis crème et ocre, étage en saillie, tuiles rousses, grand fronton, volets rouges, fleurs", 'fait': guildes},
    3: {'titre': 'La maison du canal', 'texte': "planches vert d'eau, pignons à redans blancs, tuiles sarcelle, lucarne à palan, baleine", 'fait': canal}}}


def rang(scene=2, qui=3, **k):
    vue = {'scene': scene, 'look': [0.1, 4.95, 0.3], 'lentille': 28, 'creux': [-W / 2, W / 2, -D / 2, D / 2], **k}
    return [(980, [{**vue, 'cap': 30, 'plongee': 6, 'half': 7.0, 'large': 1.22, 'gens': [['burgher', 3.5, 5.6, 20, qui, '']]}, {**vue, 'cap': -146, 'plongee': 10, 'half': 7.1, 'large': 1.0}]),
            (640, [{**vue, 'look': [0.35, 1.75, D / 2], 'half': 1.95, 'cap': 14, 'plongee': 2, 'large': 0.95}, {**vue, 'look': [1.7, 6.2, 3.2], 'half': 2.7, 'cap': 24, 'plongee': 4, 'large': 1.05},
                   {**vue, 'nuit': 1, 'cap': 24, 'plongee': 6, 'half': 6.8, 'large': 1.20}])]


VUES = {'groupe_haut': 560, 'jeu': {'decor': 'maison:house_two', 'cap': 30, 'plongee': 10}, 'groupe': [('r0_0', 1.0)], 'rangs': rang()}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
