"""101. La chaumière (« hut ») : 7.2 x 6.2 m, murs de 2.8 m, pente du toit 0.95, porte 1.5 x 2.2 à x = -0.9, une fenêtre devant, une à gauche.
python e101_chaumiere.py <dossier> [choix] [brouillon]"""
import sys

from batir import *  # noqa: F401,F403
from e92_lanternes import lanterne_du_bourg, potence_dragon  # noqa: F401

W, D, H, P = 7.2, 6.2, 2.8, 0.95
PORTE, FEN, CHEM = -0.90, 1.98, (2.30, -2.55)


def corps():
    c = Corps(W, D, H, P)
    return c, W / 2 + PORTE, W / 2 + FEN


# --- 1. Les hautes terres ------------------------------------------------------------------------------------------------

def brumes(e):
    b, v, rng = e.partie('murs'), e.partie('vitres'), e.rng
    c, sp, sf = corps()
    F, N_ = np.asarray(FUME), np.asarray(FUME) * 1.12
    porte(b, c.avant, sp, 1.5, 2.2, rng, ('chene', F * 0.92), ('chene', F), 0.22, ouverte=64, ferrure=(FER, 'crosses'), mur_=('chene', F * 0.7), linteau=0.20)
    vol = dict(tint=F * 0.86, sorte='planches', ferrure=(FER, 'lance'), ouvert=160)
    fenetre(b, c.avant, sf, 1.1, 1.0, 0.8, rng, ('chene', F), mur_=('chene', F * 0.7), volets=vol, linteau=0.10, vb=v)
    fenetre(b, c.gauche, c.gauche.long / 2 + 0.78, 1.1, 1.0, 0.8, rng, ('chene', F), mur_=('chene', F * 0.7), volets=vol, linteau=0.10, vb=v)
    fenetre(b, c.droite, c.droite.long / 2, 3.35, 0.44, 0.62, rng, ('chene', F), mur_=('chene', F * 0.7), meneaux=(1, 1), linteau=0.08, vb=v)
    for m in c.murs:
        moellons(b, m.decale(0.05), 0, 0.72, rng, (0.50, 0.27), (0.70, 0.73, 0.78), profond=(0.03, 0.10), mousse=0.42)
        haut = (lambda s, m=m: float(m.top(s)) - 0.02)
        Ch.boarding(b, m.at, m.n, haut, m.long, m.trous, 'chene', N_, 0.24, 0.05, 0.008, rng, lambda s: 0.70, 0.0, True, spread=0.13)
        piece(b, m, (-0.05, 0.80), (m.long + 0.05, 0.80), 0.20, 0.22, F, rng, 0.09, c=0.02) if m is not c.avant else None
        piece(b, m, (-0.10, H - 0.12), (m.long + 0.10, H - 0.12), 0.22, 0.20, F, rng, 0.08, c=0.02)
    for a, z in ((-0.05, sp - 0.97), (sp + 0.97, W + 0.05)):                                                       # la sablière s'arrête à la porte
        piece(b, c.avant, (a, 0.80), (z, 0.80), 0.20, 0.22, F, rng, 0.09, c=0.02)
    for x in (-W / 2, W / 2):                                                                                      # les poteaux d'angle, ronds, ferrés
        for z in (-D / 2, D / 2):
            tournage(b, 'chene', [(0.21, 0.70), (0.215, 0.9), (0.19, 1.8), (0.185, H + 0.02)], (x, 0, z), Y, 10, tints(rng, F * 0.95, 0.05), rng)
            for y in (0.98, 2.10):
                tournage(b, 'forge', [(0.208, y), (0.214, y + 0.004), (0.214, y + 0.056), (0.206, y + 0.06)], (x, 0, z), Y, 12, FER)
    # l'encadrement sculpté
    for sg in (-1, 1):
        s = sp + sg * (0.75 + 0.11)
        frise(b, 1, 'tresse', c.avant.at(s, 2.12, 0.052), c.avant.at(s, 0.16, 0.052), c.avant.n, 0.16, GRAVE[1])
    frise(b, 1, 'runes', c.avant.at(sp - 1.0, 2.2 + 0.121, 0.072), c.avant.at(sp + 1.0, 2.2 + 0.121, 0.072), c.avant.n, 0.17, GRAVE[1])
    for m in (c.droite, c.gauche):                                                                                 # l'entrait des pignons
        frise(b, 1, 'corbeaux', m.at(0.25, H - 0.12, 0.082), m.at(m.long - 0.25, H - 0.12, 0.082), m.n, 0.17, GRAVE[1])
        piece(b, m, (1.25, 4.42), (m.long - 1.25, 4.42), 0.18, 0.18, F, rng, 0.07, c=0.02)
    # le toit : chaume noirci, mousse, bois croisés sur le faîte
    t = e.partie('toit')
    ch = Chaume(c, rng, 0.62, 0.62, 0.44, 0.24, 0.045, ((PORTE, 1.15, 0.26, 1),), 0.13, 5, 0.07)
    ch.poser(t, CHAUME_GRIS, 0.50, (0.74, 0.84, 0.62), frange=0.21, serre=0.095, coupe=(0.40, 0.38, 0.38), dessous=('chene', F))
    ch.faitage(t, np.asarray(CHAUME_GRIS) * 1.1, 0.52, 0.10, 0.9, 0.05, 'droit', None)
    for x in np.arange(-W / 2 - 0.25, W / 2 + 0.3, 0.62):                                                          # les fourches qui tiennent le faîte
        for sg in (-1, 1):
            d = 0.03 * sg
            a = np.array((x + d, float(ch.y(x, -0.20 * sg)) + 0.36, -0.24 * sg))
            z = np.array((x + d, float(ch.y(x, 0.92 * sg, False)) + 0.075, 0.92 * sg))
            poutre(t, 'chene', a, z, 0.085, 0.07, unit((0, 1, sg * 0.9)), tints(rng, F * 1.05, 0.07), 0.012, rng, bouts=1)
    y = float(ch.y(ch.xm, 0)) + 0.02
    for p, u, o, sz in rives(t, c, rng, y, 0.63, 0.62, 0.26, 0.055, 'chene', F * 1.05, (1, 'tresse', GRAVE[1]), 0.62):
        sculpture(t, 'dragon', 'chene', p - u * 0.10, unit(u + UP * 0.1), unit(np.cross(o, u) * (1 if np.dot(np.cross(o, u), UP) > 0 else -1)), 0.62, F * 1.12, 2200, sz * o[0] < 0)
    cheminee(t, (CHEM[0], 3.0, CHEM[1]), 6.75, 0.95, 0.80, rng, 'moellon', (0.66, 0.69, 0.74), mousse=0.25)
    # la lanterne, le massacre de cerf au pignon
    potence_dragon(b_ := Bag(), rng)
    b.merge(b_, c.avant.at(sp + 1.38, 2.12, 0.05), scale=0.85)
    bois_de_cerf(b, c.droite.at(D / 2, 2.30, 0.06), 1.05, 90)
    dalles(b, [(PORTE - 0.1, D / 2 + 0.75, 1.3, 0.6), (PORTE + 0.35, D / 2 + 1.45, 0.9, 0.62), (PORTE - 0.55, D / 2 + 1.55, 0.7, 0.55)], rng)
    herbes_au_pied(b, c, rng, 90, (0, 0, 6, 1), (0.24, 0.55), (0.78, 0.92, 0.80), [(PORTE, D / 2 + 0.3, 1.0)])
    dedans(b, c, rng, murs=(0.34, 0.32, 0.31), plancher=('chene', F), ou=(1.6, 1.0, -1.2))


# --- 2. Le bourg ------------------------------------------------------------------------------------------------------------

def bourg(e):
    b, v, rng = e.partie('murs'), e.partie('vitres'), e.rng
    c, sp, sf = corps()
    BRUN, ROUGE = np.array((0.42, 0.40, 0.42)), (0.54, 0.17, 0.135)
    porte(b, c.avant, sp, 1.5, 2.2, rng, ('blanc', ROUGE), ('chene', BRUN), 0.17, 0.36, 62, 'planches', ((0.55, 0.50, 0.42), 'crosses'), mur_=('crepi', CREME))
    vol = dict(tint=ROUGE, mat='blanc', sorte='panneaux', ferrure=None, ouvert=172)
    f_ = dict(tons=((0.98, 0.50, 0.44), (1.0, 0.98, 0.94)), bac=('chene', MIEL))
    fenetre(b, c.avant, sf, 1.1, 1.0, 0.8, rng, ('chene', BRUN), plomb='losanges', meneaux=(1, 0), volets=vol, fleurs=f_, mur_=('crepi', CREME), vb=v)
    fenetre(b, c.gauche, D / 2 + 0.78, 1.1, 1.0, 0.8, rng, ('chene', BRUN), plomb='losanges', meneaux=(1, 0), volets=vol, fleurs=f_, mur_=('crepi', CREME), vb=v)
    fenetre(b, c.droite, D / 2, 3.45, 0.62, 0.74, rng, ('chene', BRUN), plomb='losanges', meneaux=(0, 0), mur_=('crepi', CREME), arc=0.0, vb=v)
    fenetre(b, c.gauche, D / 2, 3.45, 0.62, 0.74, rng, ('chene', BRUN), plomb='losanges', meneaux=(0, 0), mur_=('crepi', CREME), arc=0.0, vb=v)
    for m in c.murs:
        crepir(b, m, CREME, rng=rng, y0=0.42)
        s = m.decale(0.055)
        appareiller(b, s, 0, 0.42, rng, 0.21, (0.34, 0.62), 'taille', (0.80, 0.77, 0.71), (0.0, 0.02), 0.016, 0.010, mousse=0.12)
        for t in [(0, m.long)] if m is not c.avant else [(0, sp - 0.92), (sp + 0.92, W)]:                            # l'appui du soubassement
            poutre(b, 'taille', m.at(t[0], 0.44, 0.01), m.at(t[1], 0.44, 0.01), 0.16, 0.05, UP, (0.86, 0.83, 0.77), 0.012, rng)
    z = 0.44
    colombage(b, c.avant, z, H, (0.10, 1.00, sp - 0.84), ('\\', '='), rng, BRUN, arc=0.10)
    colombage(b, c.avant, z, H, (sp + 0.84, 4.28, sf - 0.62, sf + 0.62, W - 0.10), ('/', '=', [('x', 0.0, 0.20)], '/'), rng, BRUN, arc=0.10)
    piece(b, c.avant, (0, H - 0.10), (W, H - 0.10), 0.20, 0.18, BRUN, rng, 0.05)
    colombage(b, c.arriere, z, H, (0.10, 1.35, 2.7, 4.5, 5.85, W - 0.10), ('\\', '=', 'k', '=', '/'), rng, BRUN, arc=0.10)
    colombage(b, c.droite, z, H, (0.10, 1.45, 2.45, 3.75, 4.75, D - 0.10), ('/', '=', 'x', '=', '\\'), rng, BRUN, arc=0.10)
    g = D / 2 + 0.78
    colombage(b, c.gauche, z, H, (0.10, 1.30, 2.30, g - 0.62, g + 0.62, D - 0.10), ('/', '=', '=', [('x', 0.0, 0.20)], '='), rng, BRUN, arc=0.10)
    for m in (c.droite, c.gauche):
        colombage_pignon(b, m, H, rng, BRUN, entraits=(0.60,), poincon=True, montants=(-0.45, 0.45, -1.35, 1.35), arc=0.06)
        frise(b, 2, 'pampre', m.at(0.3, H - 0.10, 0.047), m.at(m.long - 0.3, H - 0.10, 0.047), m.n, 0.14, GRAVE[2])
    # le chaume neuf, son faîte à festons, la lucarne en sourcil
    t = e.partie('toit')
    xl, zl = 1.75, 2.05
    ch = Chaume(c, rng, 0.60, 0.50, 0.40, 0.20, 0.018, ((PORTE, 0.95, 0.34, 1),), 0.03, 0, bout=0.6, yeux=((xl, zl, 0.92, 0.98),))
    ch.poser(t, CHAUME_OR, 0.0, frange=0.10, serre=0.075, tache=0.07, brins=1.2, dessous=('chene', VIEUX))
    ch.faitage(t, np.asarray(CHAUME_OR) * (0.90, 0.88, 0.84), 0.80, 0.22, 0.72, 0.065, 'festons', ('chene', MIEL))
    lucarne_sourcil(t, v, ch, xl, zl, 0.92, 0.98, rng, BRUN)
    cheminee(t, (CHEM[0], 3.2, CHEM[1]), 6.55, 0.86, 0.66, rng, 'brique', chapeau='mitre', mitre=2, solin=float(ch.y(CHEM[0], CHEM[1])) + 0.02)
    # la lanterne de laiton, le rosier
    b.merge(lanterne_du_bourg(0.95, rng), c.avant.at(sp + 1.30, 2.05, 0.30))
    tube(b, 'laiton', c.avant.at(np.full(5, sp + 1.30), (1.80, 1.98, 2.10, 2.12, 2.05), (0.03, 0.05, 0.12, 0.24, 0.30)), 0.012, 6, 14, tint=VIEIL_OR)
    grimpante(b, c.avant, 0.62, 0.02, 2.55, rng, 0.75, 0.05, 'feuillu', (0, 2), (0.80, 0.98, 0.72), 34, (0.22, 0.34), fleurs=((0.92, 0.42, 0.40), 34))
    dalles(b, [(PORTE, D / 2 + 0.72, 1.5, 0.55), (PORTE + 0.12, D / 2 + 1.35, 1.2, 0.5), (PORTE - 0.1, D / 2 + 1.95, 1.0, 0.5)], rng, (0.90, 0.87, 0.80), 'taille')
    herbes_au_pied(b, c, rng, 80, (4, 5, 7, 2, 6), (0.22, 0.46), (0.94, 1.0, 0.88), [(PORTE, D / 2 + 0.3, 1.05)])
    dedans(b, c, rng, ou=(1.6, 1.0, -1.2))


def lucarne_sourcil(t, v, ch, x, z, large, haut, rng, bois):
    """La petite fenêtre sous le sourcil de chaume, et le bourrelet qui la coiffe."""
    xs = np.linspace(x - 1.55 * large, x + 1.55 * large, 23)
    lo, hi = ch.y(xs, np.full(23, z + 0.01)) - 0.10, ch.y(xs, np.full(23, z - 0.01)) - 0.05
    P_ = np.stack([np.stack([xs, lo, np.full(23, z + 0.015)], 1), np.stack([xs, np.maximum(hi, lo), np.full(23, z + 0.015)], 1)], 1)
    uv = P_[..., :2] * (1, -1) / TILE['crepi']
    grid(t, 'crepi', P_, uv, np.broadcast_to(np.asarray(CREME) * 0.92, P_.shape), np.broadcast_to((0, 0, 1.0), P_.shape), True)
    m = Mur((x - 1.0, 0, z + 0.07), (x + 1.0, 0, z + 0.07), 9)
    y0 = float(ch.y(x, z + 0.01)) + 0.10
    fenetre(t, m, 1.0, y0, 0.86, haut - 0.34, rng, ('chene', bois), 0.035, 0.075, 0.03, (1, 0), 0.035, 'losanges', arc=0.16, mur_=('crepi', CREME), vb=v, plomb_pas=0.13)
    # le bourrelet : une gerbe roulée qui suit la courbe
    xs = np.linspace(x - 1.75 * large, x + 1.75 * large, 25)
    yy = ch.y(xs, np.full(25, z - 0.01)) - 0.07
    fin = np.clip(1 - (np.abs(xs - x) / (1.75 * large)) ** 4, 0.12, 1)
    pts = np.stack([xs, yy, np.full(25, z + 0.04) + 0.10 * fin], 1)
    tube(t, 'chaume', pts, 0.13 * fin, 9, tint=np.asarray(CHAUME_OR) * 0.94, up=Z)
    k = 46
    q = np.linspace(x - 1.5 * large, x + 1.5 * large, k)
    f = np.clip(1 - (np.abs(q - x) / (1.75 * large)) ** 4, 0.12, 1)
    feet = np.stack([q, ch.y(q, np.full(k, z - 0.01)) - 0.10, z + 0.04 + 0.19 * f], 1)
    cartes(t, 'fetus', feet, (0, -0.8, 0.5), X, 0.10 * rng.uniform(0.7, 1.2, k), (0, 1), np.asarray(CHAUME_OR), rng, unit((0, 0.4, 1)), 0.15, 2.1)


# --- 3. Le rivage ---------------------------------------------------------------------------------------------------------------

def rivage(e):
    b, v, rng = e.partie('murs'), e.partie('vitres'), e.rng
    c, sp, sf = corps()
    BLEU = (0.30, 0.52, 0.55)
    BL = np.array((0.95, 0.96, 0.94))
    porte(b, c.avant, sp, 1.5, 2.2, rng, ('blanc', BLEU), ('bois', DERIVE), 0.17, 0.0, 62, 'z', (FER, 'droit'), mur_=('crepi', BL), linteau=0.14)
    vol = dict(tint=BLEU, mat='blanc', sorte='z', ferrure=None, ouvert=165)
    fenetre(b, c.avant, sf, 1.1, 1.0, 0.8, rng, ('blanc', (0.92, 0.94, 0.92)), 0.20, 0.09, volets=vol, mur_=('crepi', BL), vb=v)
    fenetre(b, c.gauche, D / 2 + 0.78, 1.1, 1.0, 0.8, rng, ('blanc', (0.92, 0.94, 0.92)), 0.20, 0.09, volets=vol, mur_=('crepi', BL), vb=v)
    for m in c.murs:
        moellons(b, m, 0.30, 9 if m.pignon else H, rng, (0.52, 0.30), BL, 'taille', (0.015, 0.055), 0.07, 0.03, joint=(0.93, 0.94, 0.92), chaux=0.62)
        moellons(b, m.decale(0.06), 0, 0.34, rng, (0.60, 0.34), (0.70, 0.73, 0.76), profond=(0.03, 0.10), mousse=0.2)
    for m1, m2 in zip(c.murs, c.murs[1:] + c.murs[:1]):                                                            # les angles, à la chaux aussi
        chaine_d_angle(b, m1.b, m1.n, m2.n, 0.34, H, rng, 0.34, (0.30, 0.52), 'taille', BL, 0.05, 0.055, 0.03)
    t = e.partie('toit')
    ch = Chaume(c, rng, 0.52, 0.34, 0.50, 0.55, 0.035, ((PORTE, 1.05, 0.22, 1),), 0.10, 0, bout=0.85)
    ch.poser(t, CHAUME_SEL, 0.26, (0.76, 0.82, 0.72), frange=0.13, serre=0.08, tache=0.12, dessous=('bois', DERIVE), brins=0.8)
    # le filet de cordes et ses pierres
    ze = ch.zm + 0.02
    for x in np.linspace(-ch.xm + 0.30, ch.xm - 0.30, 10):
        z = np.concatenate([np.linspace(-ze, ze, 33)])
        pts = np.stack([np.full(33, x) + 0.03 * np.sin(z * 2 + x), ch.y(np.full(33, x), np.clip(z, -ch.zm, ch.zm), False) + 0.022, z], 1)
        cord(t, pts, 0.020, 5, 0.92)
        for sg in (-1, 1):
            if sg > 0 and abs(x - PORTE) < 0.95:
                continue
            q = pts[-1 if sg > 0 else 0]
            long = rng.uniform(0.42, 0.62)
            o = q + (0, -long, 0.03 * sg)
            cord(t, [q, q + (0, -0.12, 0.05 * sg), o], 0.018, 5, 0.92)
            boulder(t, o - UP * 0.10, (0.20, 0.25, 0.18), int(rng.integers(99)), 2, 'roc', tints(rng, (0.74, 0.77, 0.80), 0.10), rough=0.06)
            for k in range(2):
                a = np.linspace(0, 2 * np.pi, 11)
                d = np.array((math.cos(k * 1.57), 0, math.sin(k * 1.57)))
                cord(t, o - UP * 0.10 + np.outer(np.cos(a), UP) * 0.135 + np.outer(np.sin(a), d) * 0.112, 0.010, 4, 0.9)
    for z in (0.55, 1.35, 2.15, 2.95):
        for sg in (-1, 1):
            x = np.linspace(-ch.xm + 0.02, ch.xm - 0.02, 30)
            zz = np.full(30, z * sg) + 0.04 * np.sin(x * 1.7 + z)
            cord(t, np.stack([x, ch.y(x, zz, False) + 0.030, zz], 1), 0.017, 5, 0.88)
    cheminee(t, (CHEM[0], 3.1, CHEM[1]), 6.55, 0.90, 0.74, rng, 'chaux', (0.93, 0.94, 0.92), 'plat')
    tournage(t, 'tuile', [(0.15, 0), (0.15, 0.05), (0.12, 0.08), (0.11, 0.36), (0.14, 0.40), (0.14, 0.45), (0.10, 0.45), (0.10, 0.2)], (CHEM[0], 6.65, CHEM[1]), Y, 12, (0.66, 0.40, 0.31), rng)
    # l'arche d'os de baleine devant la porte
    zo = D / 2 + 0.98
    for sg in (-1, 1):
        u = np.linspace(0, 1, 13)
        x = PORTE + sg * (1.28 * np.sin(np.pi * (0.30 + 0.70 * u)) ** 0.8 * (1 - 0.0 * u) + 0.03)
        x[-1] = PORTE + sg * 0.05
        pts = np.stack([x, -0.10 + 3.25 * np.sin(u * np.pi / 2) ** 1.05, np.full(13, zo) + 0.10 * np.sin(u * 3)], 1)
        tube(b, 'os', pts, np.interp(u, (0, 0.12, 0.5, 0.9, 1), (0.150, 0.115, 0.10, 0.075, 0.055)), 9, 0, 0.72, Z, tints(rng, IVOIRE, 0.03), rng)
    ligature(b, (PORTE, 3.12, zo + 0.02), X, 0.075, 0.22, 0.014)
    b.merge(lanterne(3, 0.95, rng), (PORTE, 2.92, zo + 0.02))
    # filets, flotteurs, avirons au pignon droit
    m = c.droite
    P_ = np.stack([m.at(np.linspace(0.9, 3.9, 13), np.full(13, 2.55 - 0.32 * k / 7 * 5) - 0.16 * np.sin(np.linspace(0, np.pi * 2, 13)) ** 2 * (1 - k / 9), np.full(13, 0.11 + 0.012 * k)) for k in range(8)], 1)
    filet_jete(b, P_, (0.50, 0.60, 0.56), 0.85, (), rng)
    for s in (0.9, 1.9, 2.9, 3.9):
        poutre(b, 'bois', m.at(s, 2.58, 0.0), m.at(s, 2.64, 0.16), 0.04, 0.04, UP, DERIVE, 0.006, rng)
    for s, y, ton in ((1.35, 1.30, (0.44, 0.66, 0.60)), (2.3, 1.02, (0.40, 0.60, 0.66)), (3.35, 1.25, (0.56, 0.70, 0.56))):
        boule(b, 'verre', m.at(s, y, 0.24), 0.13, ton, 14, 9)
        tour_de_corde(b, m.at(s + 0.135 * np.sin(np.linspace(0, 6.28, 14)), y + 0.135 * np.cos(np.linspace(0, 6.28, 14)), np.full(14, 0.24)), 0.008)
    for s, r in ((4.70, 0.10), (5.02, -0.06)):
        aviron(b, m.at(s, 0.05, 0.42), m.at(s + r, 2.75, 0.12), rng)
    bouee(b, m.at(5.45, 1.75, 0.16), 0.12, 0.30, axe=UP)
    dalles(b, [(PORTE, D / 2 + 0.70, 1.4, 0.55), (PORTE - 0.2, D / 2 + 1.45, 0.9, 0.6), (PORTE + 0.4, D / 2 + 1.95, 0.8, 0.55)], rng, (0.82, 0.84, 0.86))
    for x, z in ((-2.9, 3.45), (-2.65, 3.62), (0.35, 3.55), (0.55, 3.42), (3.1, 3.5)):
        coquille(b, (x, 0.03, z), (rng.normal(0, 0.3), 1, 0.4), 0.09)
    herbes_au_pied(b, c, rng, 60, (6, 7, 6), (0.26, 0.55), (0.96, 0.98, 0.86), [(PORTE, D / 2 + 0.3, 1.2)])
    dedans(b, c, rng, murs=(0.60, 0.60, 0.56), plancher=('bois', DERIVE), ou=(1.6, 1.0, -1.2))


CHOIX = {'numero': 101, 'element': "La chaumière", 'boite': (W + 1.2, 6.5, D + 1.3), 'choix': {
    1: {'titre': 'La hutte des brumes', 'texte': "planches noires sur pierres moussues, chaume sombre, dragons croisés aux pignons, bois de cerf", 'fait': brumes},
    2: {'titre': 'La chaumière du bourg', 'texte': "pans de bois et torchis crème, chaume doré à festons, lucarne en sourcil, rosier, volets rouges", 'fait': bourg},
    3: {'titre': 'La cabane du rivage', 'texte': "pierres blanchies à la chaux, chaume tenu par des cordes et des pierres, arche d'os de baleine", 'fait': rivage}}}


def rang(scene, homme=('villager', 3.05, 4.1, 24, 3, ''), **k):
    vue = {'scene': scene, 'look': [0.1, 2.80, 0], 'lentille': 28, 'creux': [-W / 2, W / 2, -D / 2, D / 2], **k}
    return [(860, [{**vue, 'cap': 30, 'plongee': 8, 'half': 4.55, 'large': 1.42, 'gens': [list(homme)]}, {**vue, 'cap': -142, 'plongee': 12, 'half': 4.75, 'large': 1.0}]),
            (640, [{**vue, 'look': [PORTE + 0.35, 1.55, D / 2], 'half': 1.75, 'cap': 12, 'plongee': 3, 'large': 1.0}, {**vue, 'look': [W / 2, 3.35, 0.1], 'half': 3.75, 'cap': 74, 'plongee': 6, 'large': 1.0},
                   {**vue, 'nuit': 1, 'cap': 24, 'plongee': 7, 'half': 4.2, 'large': 1.40}])]


VUES = {'groupe_haut': 560, 'jeu': {'decor': 'maison:hut', 'cap': 30, 'plongee': 10}, 'groupe': [('r0_0', 1.0)], 'rangs': rang(2)}
CHOIX['choix'][3]['vues'] = {'rangs': rang(3, ('villager', 3.05, 4.1, 24, 1, ''))}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
