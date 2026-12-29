"""106. L'écurie (« stable ») : 11 x 7 m, murs de 3.4 m, pente 0.85, grande porte 2.6 x 2.7 au milieu ; fenêtres à x = ±3.41 devant et au milieu de
chaque pignon. Quatre stalles au fond ; devant, deux barres où attacher les chevaux.
python e106_ecurie.py <dossier> [choix] [brouillon]"""
import sys

from noble import *  # noqa: F401,F403
from sellerie import *  # noqa: F401,F403
from e91_clotures import attache_1, attache_2, attache_3, auge_1, auge_2, auge_3
from e92_lanternes import lanterne_du_bourg, potence_dragon
from e105_grange import tas_de_foin

W, D, H, P = 11.0, 7.0, 3.4, 0.85
A = W / 2


def baies(c):
    return [(c.avant, c.avant.s(-3.41, 0), 'avant'), (c.avant, c.avant.s(3.41, 0), 'avant'), (c.droite, c.droite.long / 2, 'droite'), (c.gauche, c.gauche.long / 2, 'gauche')]


def poser(b, faire, at, rng, yaw=0.0, scale=1.0):
    o = Bag()
    faire(o, rng)
    return b.merge(o, at, yaw, scale=scale)


def porte_selle(b, at, yaw, rng, tint, mat='chene', haut=1.0, **k):
    """Un chevalet et sa selle."""
    o = Bag()
    tube(o, mat, [(-0.42, haut - 0.10, 0), (0.42, haut - 0.10, 0)], 0.095, 10, tint=tint, rng=rng)
    for x in (-0.30, 0.30):
        for sg in (-1, 1):
            poutre(o, mat, (x, haut - 0.12, sg * 0.03), (x * 1.12, 0.0, sg * 0.30), 0.065, 0.055, X, tints(rng, tint, 0.05), 0.010, rng)
        poutre(o, mat, (x * 1.06, 0.36, -0.20), (x * 1.06, 0.36, 0.20), 0.045, 0.045, X, tints(rng, tint, 0.05), 0.008, rng)
    selle(o, (0, haut, 0), 0, rng, **k)
    return b.merge(o, at, yaw)


# --- 1. L'écurie aux têtes de bois ------------------------------------------------------------------------------------------------

def brumes(e):
    b, v, t, rng = e.partie('murs'), e.partie('vitres'), e.partie('toit'), e.rng
    c = Corps(W, D, H, P)
    F, LO = np.asarray(FUME), np.array((0.62, 0.58, 0.58))
    porte(b, c.avant, A, 2.6, 2.7, rng, ('chene', F * 0.98), ('chene', F), 0.34, ouverte=66, deux=True, ferrure=(FER, 'crosses'), mur_=('chene', F * 0.7), linteau=0.10, sors=0.12, profond=0.26, seuil=None)
    for m, s, ou in baies(c):
        fenetre(b, m, s, 1.10, 1.0, 0.95, rng, ('chene', F), mur_=('chene', F * 0.7), linteau=0.08, plomb='carreaux', meneaux=(1, 0), vb=v, sors=0.12, plomb_pas=0.17, n=0.04,
                volets=dict(tint=F * 0.88, sorte='planches', ferrure=(FER, 'lance'), ouvert=162))
        if ou == 'avant':
            porte_coupee(b, m, s, 1.12, 0.96, rng, F * 0.95, F * 1.30, 'chene', 'chene', ('chene', F * 1.05), n=0.16, y=0.03)
    for i, m in enumerate(c.murs):
        moellons(b, m.decale(0.10), 0, 0.42, rng, (0.60, 0.34), (0.62, 0.64, 0.68), profond=(0.04, 0.13), mousse=0.40)
        rondins(b, m, 0.40, H - 0.02 if i % 2 == 0 else H - 0.30, 0.145, rng, LO, depasse=0.36, decale=0.0 if i % 2 == 0 else 0.145, bout=(0.80, 0.72, 0.64))
        if m.pignon:                                                                                                       # le haut du pignon : planches debout, pointes en bas
            Ch.boarding(b, lambda s, y, n=0.0, m=m: m.at(s, y, n + 0.13), m.n, (lambda s, m=m: float(m.top(s)) - 0.02), m.long, m.trous, 'chene', F * 1.10, 0.25, 0.05, 0.008, rng, lambda s: H - 0.16, 0.10, False, spread=0.12)
            piece(b, m, (0.05, H + 0.10), (m.long - 0.05, H + 0.10), 0.22, 0.16, F, rng, 0.25)
            frise(b, 1, 'spirales', m.at(0.4, H + 0.10, 0.252), m.at(m.long - 0.4, H + 0.10, 0.252), m.n, 0.17, GRAVE[1])
            fer_a_cheval(b, m.at(m.long / 2, H + 1.15, 0.17), m.n, UP, 0.62, 'forge', FER_CLAIR)
    # le portail : montants tressés, un grand fer cloué au linteau
    for sg in (-1, 1):
        s = A + sg * 1.47
        frise(b, 1, 'tresse', c.avant.at(s, 2.62, 0.122), c.avant.at(s, 0.14, 0.122), c.avant.n, 0.25, GRAVE[1])
    frise(b, 1, 'runes', c.avant.at(A - 1.62, 2.90, 0.142), c.avant.at(A - 0.42, 2.90, 0.142), c.avant.n, 0.24, GRAVE[1])
    frise(b, 1, 'runes', c.avant.at(A + 0.42, 2.90, 0.142), c.avant.at(A + 1.62, 2.90, 0.142), c.avant.n, 0.24, GRAVE[1])
    fer_a_cheval(b, c.avant.at(A, 2.92, 0.16), Z, UP, 0.50, 'forge', FER_CLAIR)
    # --- le toit de bardeaux moussus, les têtes de cheval croisées
    TOIT = np.array((0.50, 0.53, 0.58))
    y = couvrir(t, c, rng, 0.80, 0.78, 'chene', TOIT, 0.29, 0.23, 0.026, 'pointu', 0.42, 0.13, 0.014, bois=('chene', F), coule=0.14, vert=(0.66, 0.74, 0.50))
    faitieres(t, c, rng, y, 0.78, 0.13, 0.9, 'chene', TOIT * 0.9, 0.14, mortier=(0.3, 0.3, 0.32))
    for p, u, o, sz in rives(t, c, rng, y, 0.80, 0.80, 0.36, 0.07, 'chene', F * 1.05, (1, 'tresse', GRAVE[1]), 0.62):
        ex = np.array((0, 0, -float(sz)))
        tete_de_cheval(t, p - u * 0.10 - ex * 0.02, ex, UP * 0.92 + ex * 0.10, 0.98, 'chene', F * 1.15, 0.075)
    for sg in (-1, 1):
        potence_dragon(o_ := Bag(), rng)
        b.merge(o_, c.avant.at(A + sg * 1.86, 2.36, 0.14))
    # devant : barres, auge, selles, foin
    for sg in (-1, 1):
        poser(b, attache_1, (sg * 3.41, 0, D / 2 + 2.6), rng)
    poser(b, auge_1, (A - 0.6, 0, D / 2 + 1.05), rng)
    porte_selle(b, (1.98, 0, D / 2 + 0.85), 20, rng, F * 1.2, cuir=(0.34, 0.30, 0.30), tapis=(0.42, 0.44, 0.50), bord=(0.20, 0.20, 0.23), ornement=('forge', FER_CLAIR))
    tas_de_foin(b, (-A + 0.35, 0, D / 2 + 1.05), rng, 0.98, (0.96, 0.92, 0.84))
    for x in (-1.98, -2.32):
        fer_a_cheval(b, c.avant.at(c.avant.s(x, 0), 1.80, 0.16), Z, UP, 0.24, 'forge', FER)
    dalles(b, [(0.0, D / 2 + 0.6, 2.8, 0.9), (0.4, D / 2 + 1.55, 2.3, 0.8), (-0.4, D / 2 + 2.45, 1.8, 0.8)], rng, (0.62, 0.64, 0.68))
    herbes_au_pied(b, c, rng, 110, (0, 6, 1, 4), (0.26, 0.58), (0.78, 0.92, 0.80), [(0, D / 2 + 0.5, 2.3)])
    dedans(b, c, rng, murs=(0.42, 0.36, 0.32), plancher=('chene', F), haut=H - 0.1, ou=(0, 1.5, -1.5), force=1.3)


# --- 2. L'écurie du relais ------------------------------------------------------------------------------------------------------------

def relais(e):
    b, v, t, rng = e.partie('murs'), e.partie('vitres'), e.partie('toit'), e.rng
    c = Corps(W, D, H, P)
    BRUN, ROUGE = np.array((0.46, 0.42, 0.42)), np.array((0.52, 0.17, 0.135))
    CR, CL = np.array((0.93, 0.88, 0.77)), np.array((0.95, 0.90, 0.80))
    PI, TU, BR = np.array((0.82, 0.79, 0.73)), np.array((0.58, 0.40, 0.34)), np.array((0.62, 0.41, 0.33))
    arc = 0.95
    porte(b, c.avant, A, 2.6, 2.7, rng, ('blanc', ROUGE), arc=arc, ouverte=66, ferrure=((0.56, 0.52, 0.44), 'crosses'), mur_=('taille', PI * 0.8), deux=True, encadre=False, seuil=None, profond=0.24)
    voussoirs(b, c.avant, A, 0, 2.6, 2.7, arc, 0.34, 0.12, rng, 'taille', PI * 1.05, 15, cle=0.10)
    croix = dict(tint=ROUGE, mat='blanc', croix=CL, mat_croix='blanc')
    for m, s, ou in baies(c):
        fenetre(b, m, s, 1.10, 1.0, 0.95, rng, ('chene', BRUN), 0.16, 0.11, 0.055, (1, 0), plomb='losanges', mur_=('crepi', CR), linteau=0.04, vb=v,
                volets=dict(tint=ROUGE, mat='blanc', sorte='z', ferrure=None, ouvert=170), appui=ou != 'avant')
        if ou == 'avant':
            porte_coupee(b, m, s, 1.12, 0.98, rng, ROUGE, CL, 'blanc', 'blanc', ('chene', BRUN), n=0.09, y=0.03)
    for m in c.murs:
        crepir(b, m, CR, rng=rng, y0=0.80, sale=0.28)
        appareiller(b, m.decale(0.07), 0, 0.34, rng, 0.17, (0.42, 0.80), 'taille', PI * 0.95, (0.0, 0.02), 0.020, 0.010, 0.05, mousse=0.10)
        appareiller(b, m.decale(0.03), 0.34, 0.84, rng, 0.080, (0.20, 0.25), 'tuile', BR, (0.0, 0.006), 0.005, 0.011, 0.13, 0.02, fond=(0.74, 0.70, 0.62))
        P_ = appuyer(m, 1.10)
        mo = motifs(m, P_, ['x', '.', 'x'], ['.', '='], '/', 0.16)
        if m is c.avant:
            i = next(i for i in range(len(P_) - 1) if P_[i] < A < P_[i + 1])
            colombage(b, m, 0.86, H, P_[:i + 1], mo[:i], rng, BRUN, 0.17, arc=0.08, sabliere=(0.16, 0.20))
            colombage(b, m, 0.86, H, P_[i + 1:], mo[i + 1:], rng, BRUN, 0.17, arc=0.08, sabliere=(0.16, 0.20))
        else:
            colombage(b, m, 0.86, H, P_, mo, rng, BRUN, 0.17, arc=0.08, sabliere=(0.16, 0.20))
        if m.pignon:
            colombage_pignon(b, m, H, rng, BRUN, entraits=(0.45,), montants=(-0.62, 0.62, -1.9, 1.9), arc=0.07)
            frise(b, 2, 'pampre', m.at(0.35, H - 0.10, 0.048), m.at(m.long - 0.35, H - 0.10, 0.048), m.n, 0.15, GRAVE[2])
            fer_a_cheval(b, m.at(m.long / 2, H + 0.78, 0.06), m.n, UP, 0.74, 'laiton', OR)
    # --- le toit, la grande lucarne à foin
    y = couvrir(t, c, rng, 0.60, 0.60, 'tuile', TU, 0.225, 0.20, 0.018, 'ecaille', 0.08, 0.10, 0.016, bois=('chene', BRUN), coule=0.08)
    faitieres(t, c, rng, y, 0.60, 0.14, 0.36, 'tuile', TU * 1.02, 0.08)
    rives(t, c, rng, y, 0.62, 0.60, 0.28, 0.055, 'chene', BRUN * 1.1, (2, 'losanges', GRAVE[2]))
    LW, LH, LP = 3.1, 1.40, 1.05

    def fronton(L, f):
        n = f.long
        o = battant_croise(rng, 0.62, 1.12, ROUGE, CL, 'blanc', 'blanc', 0.09, 1, 0.04)
        for droite, x in ((False, n / 2 - 0.62), (True, n / 2 + 0.62)):
            poser_vantail(L, f, x, 0.16, 0.05, o, 0, droite)
        for s_ in (n / 2 - 0.70, n / 2 + 0.70, 0.10, n - 0.10):
            piece(L, f, (s_, 0.05), (s_, f.haut), 0.15, 0.13, BRUN, rng, 0.05)
        piece(L, f, (0, 0.06), (n, 0.06), 0.18, 0.16, BRUN * 1.05, rng, 0.07)
        for a_, z_ in (((0.18, 0.18), (n / 2 - 0.80, f.haut - 0.1)), ((n - 0.18, 0.18), (n / 2 + 0.80, f.haut - 0.1))):
            piece(L, f, a_, z_, 0.12, 0.12, BRUN, rng, 0.045)
        medaillon(L, f, n / 2, f.haut + 0.52, 0.42, rng, 2, 'soleil', (0.48, 0.14, 0.11), (0.48, 0.14, 0.11), ('laiton', OR), 0.05)
        silhouette(L, 'laiton', 'cheval', f.at(n / 2 - 0.06, f.haut + 0.22, 0.13), f.d, UP, 0.62, 0.03, OR)
        poutre(L, 'chene', f.at(n / 2, f.haut + 1.08, -0.2), f.at(n / 2, f.haut + 1.08, 0.95), 0.13, 0.15, UP, BRUN, 0.016, rng, bouts=1)
        o_ = f.at(n / 2, f.haut + 0.88, 0.82)
        tournage(L, 'chene', [(0.0, -0.03), (0.11, -0.03), (0.092, 0.0), (0.11, 0.03), (0.0, 0.03)], o_, f.d, 16, MIEL)
        planche(L, 'forge', o_ + UP * 0.16, o_ - UP * 0.04, 0.05, 0.075, f.n, FER, 0.004)
        filet_a_foin(L, o_ + f.n * 0.10 + f.d * 0.02 - UP * 1.12, rng, 0.90)
        cord(L, [o_ + f.n * 0.10, o_ + f.n * 0.10 - UP * 1.14], 0.013, 5, 0.9)
    lucarne(t, v, c, 0, rng, LW, LH, 1, 0.35, LP, ('crepi', CR), ('chene', BRUN), dict(mat='tuile', tint=TU, rang=0.20, large=0.18, forme='ecaille', mousse=0.05), None, 'losanges', (0.40, 0.40), 0.07, rive=('chene', BRUN * 1.1), fronton=fronton,
            entrait=False)
    girouette(t, (-3.6, y + 0.02, 0), rng, 'cheval', 1.30, 20)
    for sx in (-1, 1):
        epi(t, (sx * (A + 0.62), y + 0.05, 0), 0.80, rng, 'or', 1.0)
    # --- la cour : lanternes, barres, abreuvoir, selle d'apparat, montoir
    for sg in (-1, 1):
        q = c.avant.at(A + sg * 1.98, 2.62, 0.05)
        poutre(b, 'forge', q, q + Z * 0.42, 0.03, 0.035, UP, FER, 0.004, rng)
        b.merge(lanterne_du_bourg(0.92, rng), q + Z * 0.38 - UP * 0.04)
        poser(b, attache_2, (sg * 3.41, 0, D / 2 + 2.6), rng)
    fer_a_cheval(b, c.avant.at(A, 3.02, 0.22), Z, UP, 0.46, 'laiton', OR)
    poser(b, auge_2, (-A + 0.35, 0, D / 2 + 1.15), rng, 0)
    porte_selle(b, (2.12, 0, D / 2 + 1.0), 24, rng, MIEL, cuir=(0.52, 0.27, 0.20), tapis=(0.50, 0.13, 0.10), bord=(0.95, 0.76, 0.40), ornement=('laiton', OR))
    for i in range(3):
        block(b, 'taille', (A - 0.35, 0.10 + 0.19 * i, D / 2 + 1.20), (0.98 - 0.30 * i, 0.20, 0.62), PI * (0.96 + 0.03 * i), None, 0.02, 0.008, rng, 0.3)
    marches(b, D / 2, 1, 3.0, rng, 'taille', PI, 0.085, 0.6)
    herbes_au_pied(b, c, rng, 110, (4, 5, 7, 2, 6), (0.24, 0.50), (0.94, 1.0, 0.88), [(0, D / 2 + 0.5, 2.4)])
    dedans(b, c, rng, murs=(0.58, 0.50, 0.40), haut=H - 0.1, ou=(0, 1.5, -1.5), force=1.3)


# --- 3. L'écurie des dunes ----------------------------------------------------------------------------------------------------------------

def dunes(e):
    b, v, rng = e.partie('murs'), e.partie('vitres'), e.rng
    c = Corps(W, D, H, P)
    BL, BLEU, GR = np.array((0.95, 0.96, 0.94)), np.array((0.30, 0.50, 0.53)), np.array((0.70, 0.73, 0.76))
    porte(b, c.avant, A, 2.6, 2.7, rng, ('blanc', BLEU), ('bois', DERIVE), 0.18, 0.0, 66, 'z', ((0.50, 0.58, 0.62), 'droit'), mur_=('crepi', BL), linteau=0.14, deux=True, seuil=None)
    for m, s, ou in baies(c):
        fenetre(b, m, s, 1.10, 1.0, 0.95, rng, ('blanc', (0.92, 0.94, 0.92)), 0.20, 0.10, 0.06, (1, 1), volets=dict(tint=BLEU, mat='blanc', sorte='z', ferrure=None, ouvert=166), mur_=('crepi', BL), vb=v, appui=ou != 'avant')
        if ou == 'avant':
            porte_coupee(b, m, s, 1.12, 0.98, rng, BLEU, BL * 0.97, 'blanc', 'blanc', ('blanc', BL * 0.97), n=0.07, y=0.03)
    for m in c.murs:
        moellons(b, m, 0.30, 9 if m.pignon else H, rng, (0.60, 0.34), BL, 'taille', (0.015, 0.060), 0.07, 0.03, joint=(0.93, 0.94, 0.92), chaux=0.62)
        moellons(b, m.decale(0.06), 0, 0.34, rng, (0.60, 0.34), GR, profond=(0.03, 0.10), mousse=0.2)
        if m.pignon:
            b2 = Bag()
            hippocampe(b2, (0, 0, 0), X, UP, 1.55, 'blanc', BLEU * 1.05)
            b.merge(b2, m.at(m.long / 2 - 0.05, H + 1.18, 0.16), matrix=np.stack([m.d, UP, m.n], 1))
    for m1, m2 in zip(c.murs, c.murs[1:] + c.murs[:1]):
        chaine_d_angle(b, m1.b, m1.n, m2.n, 0.34, H, rng, 0.34, (0.30, 0.52), 'taille', BL, 0.05, 0.055, 0.03)
    # --- le chaume de roseau, ses cordes et ses pierres
    t = e.partie('toit')
    ch = Chaume(c, rng, 0.60, 0.44, 0.50, 0.55, 0.035, ((0.0, 1.75, 0.30, 1),), 0.14, 0, bout=0.85)
    ch.poser(t, CHAUME_SEL, 0.24, (0.76, 0.82, 0.72), frange=0.13, serre=0.08, tache=0.12, dessous=('bois', DERIVE), brins=0.8)
    ze = ch.zm + 0.02
    for x in np.linspace(-ch.xm + 0.35, ch.xm - 0.35, 13):
        z = np.linspace(-ze, ze, 33)
        pts = np.stack([np.full(33, x) + 0.03 * np.sin(z * 2 + x), ch.y(np.full(33, x), np.clip(z, -ch.zm, ch.zm), False) + 0.022, z], 1)
        cord(t, pts, 0.021, 5, 0.92)
        for sg in (-1, 1):
            if sg > 0 and abs(x) < 1.7:
                continue
            q = pts[-1 if sg > 0 else 0]
            o = q + (0, -rng.uniform(0.42, 0.62), 0.03 * sg)
            cord(t, [q, q + (0, -0.12, 0.05 * sg), o], 0.018, 5, 0.92)
            boulder(t, o - UP * 0.10, (0.20, 0.25, 0.18), int(rng.integers(99)), 2, 'roc', tints(rng, (0.74, 0.77, 0.80), 0.10), rough=0.06)
    for z in (0.6, 1.45, 2.3, 3.15):
        for sg in (-1, 1):
            x = np.linspace(-ch.xm + 0.02, ch.xm - 0.02, 36)
            zz = np.full(36, z * sg) + 0.04 * np.sin(x * 1.7 + z)
            cord(t, np.stack([x, ch.y(x, zz, False) + 0.030, zz], 1), 0.018, 5, 0.88)
    # --- le grand fer à cheval d'os : deux mâchoires de baleine autour de la porte
    zo = D / 2 + 1.15
    for sg in (-1, 1):
        u = np.linspace(0, 1, 17)
        x = sg * (2.05 * np.sin(np.pi * (0.26 + 0.74 * u)) ** 0.85 + 0.03)
        x[-1] = sg * 0.06
        pts = np.stack([x, -0.12 + 4.25 * np.sin(u * np.pi / 2) ** 1.05, np.full(17, zo) + 0.14 * np.sin(u * 3)], 1)
        tube(b, 'os', pts, np.interp(u, (0, 0.10, 0.5, 0.9, 1), (0.215, 0.165, 0.145, 0.105, 0.075)), 11, 0, 0.72, Z, tints(rng, IVOIRE, 0.03), rng)
    ligature(b, (0, 4.10, zo + 0.02), X, 0.105, 0.30, 0.018)
    b.merge(lanterne(3, 1.35, rng), (0, 3.86, zo + 0.02))
    # --- la cour : barres d'attache, auge, filets à foin, selle
    for sg in (-1, 1):
        poser(b, attache_3, (sg * 3.41, 0, D / 2 + 2.6), rng)
    for s in (0.55, W - 0.55):
        q = c.avant.at(s, 2.55, 0.0)
        poutre(b, 'bois', q, q + Z * 0.42 + UP * 0.05, 0.07, 0.07, UP, DERIVE, 0.010, rng)
        filet_a_foin(b, q + Z * 0.38, rng, 1.0, (0.86, 0.90, 0.78))
    poser(b, auge_3, (-A + 0.6, 0, D / 2 + 1.2), rng)
    porte_selle(b, (2.75, 0, D / 2 + 0.95), 200, rng, DERIVE, 'bois', cuir=(0.62, 0.54, 0.46), tapis=(0.36, 0.52, 0.55), bord=(0.92, 0.92, 0.86), mat_tapis='laine', etriers=('laiton', BRONZE), ornement=('os', IVOIRE))
    m = c.droite
    for i, (s, yy, ton) in enumerate(((1.1, 2.3, (0.70, 0.22, 0.17)), (5.9, 2.3, BL))):
        tournage(b, 'blanc', [(0.0, -0.22), (0.07, -0.20), (0.13, -0.05), (0.13, 0.08), (0.05, 0.22), (0.0, 0.23)], m.at(s, yy, 0.19), UP, 12, ton, rng)
        cord(b, [m.at(s, yy + 0.22, 0.19), m.at(s, yy + 0.52, 0.07)], 0.010, 5, 0.9)
    dalles(b, [(0.0, D / 2 + 0.6, 2.6, 0.9), (0.4, D / 2 + 1.55, 2.1, 0.8), (-0.4, D / 2 + 2.45, 1.7, 0.8)], rng, (0.80, 0.82, 0.84))
    herbes_au_pied(b, c, rng, 110, (6, 7, 6), (0.26, 0.55), (0.96, 0.98, 0.86), [(0, D / 2 + 0.5, 2.3)])
    dedans(b, c, rng, murs=(0.60, 0.60, 0.56), plancher=('bois', DERIVE), haut=H - 0.1, ou=(0, 1.5, -1.5), force=1.3)


CHOIX = {'numero': 106, 'element': "L'écurie", 'boite': (W + 1.6, 7.6, D + 1.6), 'choix': {
    1: {'titre': "L'écurie aux chevaux de bois", 'texte': "rondins et bardeaux moussus, têtes de cheval croisées aux pignons, grands fers cloués", 'fait': brumes},
    2: {'titre': "L'écurie du relais", 'texte': "porche de pierre en arc, colombages, portes rouges à croix, lucarne à foin au cheval doré", 'fait': relais},
    3: {'titre': "L'écurie des dunes", 'texte': "murs blanchis, chaume tenu de cordes, porte en fer à cheval d'os de baleine, hippocampes", 'fait': dunes}}}


def rang(scene=2, haut=3.2, demi=7.3, detail=((0.0, 5.6, 3.6), 2.2, 20), porche=2.7, look_x=0.1, **k):
    vue = {'scene': scene, 'creux': [-A, A, -D / 2, D / 2], 'look': [look_x, haut, 0.4], 'lentille': 28, **k}
    gens = [['farmer', 0.35, 7.0, 20, 4, '']]
    betes = [['horse', -3.3, 7.4, 62, 1], ['pony', 3.55, 7.3, -70, 0]]
    return [(940, [{**vue, 'cap': 28, 'plongee': 7, 'half': demi, 'large': 1.28, 'gens': gens, 'betes': betes}, {**vue, 'cap': -146, 'plongee': 12, 'half': demi, 'large': 0.98}]),
            (640, [{**vue, 'look': [0.3, 1.95, D / 2 + 0.6], 'half': porche, 'cap': 14, 'plongee': 3, 'large': 1.0}, {**vue, 'look': list(detail[0]), 'half': detail[1], 'cap': detail[2], 'plongee': 6, 'large': 0.95},
                   {**vue, 'nuit': 1, 'cap': 24, 'plongee': 7, 'half': demi - 0.2, 'large': 1.2, 'gens': gens, 'betes': betes}])]


VUES = {'groupe_haut': 520, 'jeu': {'decor': 'maison:stable', 'cap': 30, 'plongee': 10}, 'groupe': [('r0_0', 1.0)], 'rangs': rang(detail=((A + 0.4, 5.2, 0.0), 2.4, 60))}
CHOIX['choix'][2]['vues'] = {'rangs': rang()}
CHOIX['choix'][3]['vues'] = {'rangs': rang(3, detail=((A, 3.6, 0.0), 2.6, 62), porche=2.9)}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
