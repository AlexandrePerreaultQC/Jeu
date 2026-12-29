"""105. La grange (« farm_barn ») : 13 x 7.2 m, murs de 3.6 m, pente 0.85, porte 1.6 x 2.4 à x = 0.65 ; fenêtres à -4.68, -2.08 et 3.58 devant,
-3.9, 0 et 3.9 derrière, une au milieu de chaque pignon. Elle reste rouge dans les trois choix : la ferme « 45.1 » qu'Alexandre a choisie.
La maison de la ferme a le plan de la 102 : elle prendra le style retenu là-bas.
python e105_grange.py <dossier> [choix] [brouillon]"""
import sys

from noble import *  # noqa: F401,F403
from e90_puits import bordage_retourne
from e92_lanternes import lanterne_du_bourg, potence_dragon
from e87_bois import bois_flotte
from e91_clotures import auge_1, auge_2

W, D, H, P = 13.0, 7.2, 3.6, 0.85
A = W / 2
DP = 0.65


def baies(c):
    out = [(c.avant, c.avant.s(x, 0), 'avant') for x in (-4.68, -2.08, 3.58)]
    out += [(c.arriere, c.arriere.s(x, 0), 'arriere') for x in (-3.9, 0.0, 3.9)]
    return out + [(c.droite, c.droite.long / 2, 'droite'), (c.gauche, c.gauche.long / 2, 'gauche')]


def tas_de_foin(b, at, rng, k=1.0, tint=(1.0, 0.95, 0.82), outil=True):
    """Du foin versé au pied d'un mur, une fourche plantée."""
    o = Bag()
    ou = meule(o, (0, 0, 0), 0.95 * k, 0.62 * k, 0.85 * k, rng, tint, 26, 9, 170, ((0, 0.10, 0.30, 0.55, 0.78, 0.92, 1.0), (1.10, 1.02, 0.92, 0.72, 0.46, 0.24, 0.05)))
    for i in range(16):
        a = rng.uniform(0, 6.28)
        bouchon(o, (math.cos(a) * k * rng.uniform(0.9, 1.25), 0.02, math.sin(a) * k * rng.uniform(0.6, 0.85)), Y, rng, 0.17, tint, penche=1.2)
    if outil:
        p, n = ou(60, 0.62)
        fourche(o, p - n * 0.16 - (0.02, 0.10, 0), p + unit(n * 0.35 + Y) * 1.15, rng, 3, 0.20, MIEL)
    return b.merge(o, at, rng.uniform(-14, 14))


def echelle(b, a, z, rng, tint=MIEL, large=0.42, pas=0.30, mat='chene'):
    """Une échelle appuyée, de a (au sol) à z (en haut)."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    d = unit(z - a)
    s = unit(np.cross(d, UP if abs(d[1]) < 0.99 else X))
    for q in (-1, 1):
        tube(b, mat, [a + s * q * large * 0.54, z + s * q * large * 0.46], (0.030, 0.024), 7, 4, tint=tints(rng, tint, 0.04), rng=rng)
    L = float(np.linalg.norm(z - a))
    for i in range(1, int(L / pas)):
        o = a + d * i * pas
        tube(b, mat, [o - s * large * 0.55, o + s * large * 0.55], 0.017, 6, tint=tints(rng, tint, 0.08))
    return b


# --- 1. La grange au toit d'herbe -----------------------------------------------------------------------------------------------

def herbe(e):
    b, v, t, rng = e.partie('murs'), e.partie('vitres'), e.partie('toit'), e.rng
    c = Corps(W, D, H, P)
    F, RO = np.asarray(FUME), np.array((0.98, 0.88, 0.88))
    sp = c.avant.s(DP, 0)
    porte_de_grange(b, c.avant, sp, 1.6, 2.4, rng, dict(tint=F * 0.92, croix=F * 1.25, mat='chene', mat_croix='chene'), ('chene', F * 1.05), n=0.05, mur_=('chene', F * 0.7), large=0.20)
    vol = dict(tint=F * 0.90, sorte='planches', ferrure=(FER, 'lance'), ouvert=165)
    for m, s, ou in baies(c):
        fenetre(b, m, s, 1.10, 1.0, 0.95, rng, ('chene', F), mur_=('chene', F * 0.7), volets=vol if ou in ('avant', 'gauche') else None, linteau=0.08, vb=v, sors=0.07)
    fenil(b, c.droite, c.droite.long / 2, 3.72, 1.10, 1.25, rng, ('chene', F * 1.05), dict(tint=F * 0.92, croix=F * 1.25, mat='chene', mat_croix='chene'), saillie=1.25, n=0.05, bois=('chene', F))
    for m in c.murs:
        moellons(b, m.decale(0.08), 0, 0.62, rng, (0.56, 0.32), (0.64, 0.66, 0.70), profond=(0.03, 0.12), mousse=0.40)
        Ch.boarding(b, m.at, m.n, (lambda s, m=m: float(m.top(s)) - 0.02), m.long, m.trous, 'rouge', RO, 0.27, 0.05, 0.008, rng, lambda s: 0.60, 0.0, True, spread=0.11)
        for s in (0.10, m.long - 0.10):                                                                                  # les poteaux d'angle goudronnés
            piece(b, m, (s, 0.60), (s, m.haut), 0.26, 0.16, F, rng, 0.085)
        if m.pignon:
            piece(b, m, (0.0, H - 0.05), (m.long, H - 0.05), 0.22, 0.16, F, rng, 0.085)
            frise(b, 1, 'spirales', m.at(0.35, H - 0.05, 0.087), m.at(m.long - 0.35, H - 0.05, 0.087), m.n, 0.17, GRAVE[1])
        else:
            piece(b, m, (0.0, H - 0.12), (m.long, H - 0.12), 0.20, 0.16, F, rng, 0.085)
            frise(b, 1, 'entailles', m.at(0.35, H - 0.12, 0.087), m.at(m.long - 0.35, H - 0.12, 0.087), m.n, 0.15, GRAVE[1])
        n = max(1, int(round(m.long / 3.3)))
        for i in range(1, n):
            s = m.long * i / n
            if all(abs(s - (q[0] + q[1]) / 2) > (q[1] - q[0]) / 2 + 0.2 for q in m.trous) and not (m is c.avant and abs(s - sp) < 2.1):
                piece(b, m, (s, 0.60), (s, m.haut), 0.22, 0.14, F, rng, 0.080)
    # le toit
    y, sur = toit_d_herbe(t, c, rng, 0.55, 0.62, 0.27, (0.74, 0.76, 0.66), 0.14, ('chene', F), 1300, ((6, 10, (0.22, 0.44), (0.82, 0.88, 0.74)), (4, 1.6, (0.22, 0.40), (0.92, 0.92, 0.90)), (1, 1.2, (0.18, 0.30), (0.86, 0.84, 0.90))))
    for p, u, o, sz in rives(t, c, rng, y - 0.18, 0.64, 0.55, 0.40, 0.07, 'chene', F * 1.05, (1, 'tresse', GRAVE[1]), 0.95):
        sculpture(t, 'corbeau', 'chene', p - u * 0.02 + UP * 0.05, unit(np.array((0, 0, -sz)) * 1.0 + UP * 0.35), UP, 0.62, F * 1.12, 1400, sz * o[0] < 0)
    for x, z, cap in ((-3.2, 0.25, 40), (-2.55, 0.10, -30), (1.9, 0.15, 160)):                                              # de vrais corbeaux sur le faîte
        q = np.array((x, float(sur(x, z)) + 0.02, z))
        sculpture(t, 'corbeau', 'forge', q, (math.cos(math.radians(cap)), 0, math.sin(math.radians(cap))), UP, 0.46, (0.22, 0.23, 0.27), 1100)
    # devant : foin, échelle, auge, lanterne
    potence_dragon(o_ := Bag(), rng)
    b.merge(o_, c.avant.at(sp - 1.98, 2.86, 0.09))
    tas_de_foin(b, (-6.35 + 0.9, 0, D / 2 + 0.95), rng, 1.05, (0.96, 0.92, 0.84))
    o_ = Bag()
    auge_1(o_, rng)
    b.merge(o_, (4.55, 0, D / 2 + 0.95))
    echelle(b, (-3.35, 0, D / 2 + 1.25), (-3.35, 4.05, D / 2 + 0.50), rng, F * 1.6)
    b.merge(tonneau(0.33, 0.92, 18, 'chene', F * 1.1, 'fer', rng), (2.62, 0, D / 2 + 0.55))
    dalles(b, [(DP, D / 2 + 0.55, 2.2, 0.8), (DP + 0.3, D / 2 + 1.4, 1.8, 0.7), (DP - 0.3, D / 2 + 2.2, 1.4, 0.7)], rng, (0.64, 0.66, 0.70))
    herbes_au_pied(b, c, rng, 130, (0, 6, 1, 4), (0.26, 0.58), (0.80, 0.92, 0.80), [(DP, D / 2 + 0.5, 1.7)])
    dedans(b, c, rng, murs=(0.40, 0.34, 0.30), plancher=('chene', F), haut=H - 0.1, force=0.8)


# --- 2. La grange des moissons --------------------------------------------------------------------------------------------------------

def pigeonnier(t, vb, c, x, rng, y0, cote_, haut, bois, creme, toit, k=1.0):
    """Le clocheton à pigeons, à cheval sur le faîte : trous en arc, planchettes, toit pointu, coq doré."""
    tour = Corps(cote_, cote_, haut, 0.0, (x, 0), y0)
    for m in tour.murs:
        Ch.boarding(t, m.at, m.n, lambda s, m=m: haut, m.long, (), 'blanc', creme, 0.20, 0.04, 0.006, rng, lambda s: 0.0, 0.0, False, spread=0.05)
        for s in (0.06, m.long - 0.06):
            piece(t, m, (s, 0), (s, haut), 0.16, 0.10, bois, rng, 0.05)
        for yy in (0.62, haut - 0.08):
            piece(t, m, (0, yy), (m.long, yy), 0.14, 0.12, bois, rng, 0.06)
        for r, yy in ((3, 0.78), (2, 1.18)):
            for i in range(r):
                s = m.long / 2 + (i - (r - 1) / 2) * 0.36
                a = np.linspace(0, np.pi, 9)
                q = np.vstack([[(s + 0.085, yy)], np.stack([s + 0.085 * np.cos(a), yy + 0.12 + 0.085 * np.sin(a)], 1), [(s - 0.085, yy)]])
                V = m.at(q[:, 0], q[:, 1], np.full(len(q), 0.012 + 0.02))
                f_ = [(0, j, j + 1) for j in range(1, len(q) - 1)]
                t.add('lisse', V, oriente(V, f_, m.n), q, (0.05, 0.045, 0.045), np.broadcast_to(m.n, V.shape))
            planche(t, 'chene', m.at(m.long / 2 - r * 0.19, yy - 0.025, 0.09), m.at(m.long / 2 + r * 0.19, yy - 0.025, 0.09), 0.15, 0.03, UP, np.asarray(teinte(bois)) * 1.15, 0.006, rng)
    fleche(t, (x, 0), cote_ / 2 + 0.24, y0 + haut - 0.06, y0 + haut + 1.30 * k, rng, 4, **toit)
    girouette(t, (x, y0 + haut + 1.25 * k, 0), rng, 'coq', 1.0, 25)
    return tour


def moissons(e):
    b, v, t, rng = e.partie('murs'), e.partie('vitres'), e.partie('toit'), e.rng
    c = Corps(W, D, H, P)
    BRUN, CR, RO = np.array((0.50, 0.42, 0.40)), np.array((0.95, 0.92, 0.84)), np.array((1.0, 0.92, 0.90))
    TU, PI = np.array((0.60, 0.43, 0.37)), np.array((0.80, 0.78, 0.74))
    BR = np.array((0.60, 0.40, 0.33))
    sp = c.avant.s(DP, 0)
    porte_de_grange(b, c.avant, sp, 1.6, 2.4, rng, dict(tint=RO, croix=CR, mat='rouge'), ('blanc', CR), mur_=('blanc', CR * 0.8), large=0.18, n=0.03)
    vol = dict(tint=RO, mat='rouge', sorte='z', ferrure=None, ouvert=172)
    fl = dict(tons=((0.98, 0.80, 0.44), (1.0, 0.98, 0.94), (0.98, 0.50, 0.42)), bac=('chene', MIEL))
    for m, s, ou in baies(c):
        fenetre(b, m, s, 1.10, 1.0, 0.95, rng, ('blanc', CR), 0.14, 0.12, 0.055, (1, 1), volets=vol if ou != 'arriere' else None, fleurs=fl if ou == 'avant' else None, mur_=('blanc', CR * 0.8), linteau=0.04, vb=v)
    fenil(b, c.droite, c.droite.long / 2, 3.78, 1.15, 1.25, rng, ('blanc', CR), dict(tint=RO, croix=CR, mat='rouge'), saillie=1.25, bois=('chene', BRUN))
    for m in c.murs:
        appareiller(b, m.decale(0.07), 0, 0.34, rng, 0.17, (0.42, 0.80), 'taille', PI * 0.95, (0.0, 0.02), 0.020, 0.010, 0.05, mousse=0.10)
        appareiller(b, m.decale(0.03), 0.34, 0.98, rng, 0.080, (0.20, 0.25), 'tuile', BR, (0.0, 0.006), 0.005, 0.011, 0.13, 0.02, fond=(0.74, 0.70, 0.62))
        Ch.boarding(b, m.at, m.n, (lambda s, m=m: float(m.top(s)) - 0.02), m.long, m.trous, 'rouge', RO, 0.24, 0.05, 0.007, rng, lambda s: 0.98, 0.0, True, spread=0.08)
        L = [(0, m.long)] if m is not c.avant else [(0, sp - 0.99), (sp + 0.99, W)]
        for a_, z_ in L:
            piece(b, m, (a_, 1.0), (z_, 1.0), 0.15, 0.16, BRUN, rng, 0.085)
        piece(b, m, (0, H - 0.10), (m.long, H - 0.10), 0.20, 0.16, BRUN, rng, 0.085)
        n = max(2, int(round(m.long / 2.6)))
        libre = lambda s, r=0.10: all(s < q[0] - r or s > q[1] + r for q in m.trous) and not (m is c.avant and abs(s - sp) < 1.1)
        P_ = [0.10] + [s for s in np.linspace(0.10, m.long - 0.10, n + 1)[1:-1]] + [m.long - 0.10]
        P_ = [s if libre(s) else min((q for q in np.arange(0.3, m.long - 0.3, 0.05) if libre(q, 0.14)), key=lambda q: abs(q - s)) for s in P_]
        for s in P_:
            piece(b, m, (s, 1.0), (s, H), 0.18, 0.15, BRUN, rng, 0.080)
        for i, s in enumerate(P_):                                                                                       # les écharpes en haut des poteaux
            for sg in (-1, 1):
                q = s + sg * 0.72
                if 0.1 < q < m.long - 0.1 and not (m is c.avant and abs(q - sp) < 1.0):
                    piece(b, m, (s, H - 0.88), (q, H - 0.18), 0.12, 0.13, BRUN, rng, 0.070, arc=0.06 * sg)
        if m.pignon:
            frise(b, 2, 'arcs', m.at(0.35, H - 0.10, 0.087), m.at(m.long - 0.35, H - 0.10, 0.087), m.n, 0.15, GRAVE[2])
    # --- le toit de tuiles, le pigeonnier, le grand porche
    y = couvrir(t, c, rng, 0.55, 0.60, 'tuile', TU, 0.225, 0.20, 0.018, 'ecaille', 0.10, 0.10, 0.016, bois=('chene', BRUN), coule=0.08)
    faitieres(t, c, rng, y, 0.60, 0.14, 0.36, 'tuile', TU * 1.02, 0.08)
    rives(t, c, rng, y, 0.62, 0.55, 0.28, 0.055, 'blanc', CR, None)
    pigeonnier(t, v, c, -3.0, rng, c.faite - 0.62, 1.46, 1.72, BRUN, CR, dict(mat='tuile', tint=TU, rang=0.17, large=0.15))
    for x, z, cap, dy in ((-3.0 + 0.86, 0.0, 20, 0.80), (-1.2, 0.0, 150, None), (-0.75, 0.0, 30, None), (3.9, 0.0, 200, None)):
        yy = c.faite - 0.62 + dy if dy else y + 0.05
        sculpture(t, 'corbeau', 'blanc', (x, yy, z), (math.cos(math.radians(cap)), 0, math.sin(math.radians(cap))), UP, 0.32, (0.92, 0.92, 0.94), 900)
    cv = dict(mat='tuile', tint=TU, rang=0.20, large=0.19, forme='ecaille', mousse=0.05)
    x0, zp = DP, D / 2 + 1.70
    _, yp = pignon_avant(t, c, x0, rng, 1.95, 2.0, 2.90, 1.0, cv, ('blanc', CR), ('chene', BRUN), 0.0, None, 0.24)
    for sg in (-1, 1):
        q = np.array((x0 + sg * 1.55, 0, zp))
        block(b, 'taille', q + UP * 0.22, (0.40, 0.46, 0.40), PI, None, 0.04, 0.006, rng, 0.2)
        poutre(b, 'chene', q + UP * 0.44, q + UP * 3.18, 0.20, 0.20, Z, BRUN, 0.03, rng)
        poutre(b, 'chene', (q[0], 3.10, D / 2), (q[0], 3.10, zp + 0.16), 0.18, 0.20, UP, BRUN, 0.02, rng, bouts=1)
        poutre(b, 'chene', q + UP * 2.35, q + UP * 3.02 - X * sg * 0.62, 0.13, 0.13, Z, BRUN, 0.02, rng)
        poutre(b, 'chene', q + UP * 2.35, q + UP * 3.02 - Z * 0.62, 0.13, 0.13, X, BRUN, 0.02, rng)
    poutre(b, 'chene', (x0 - 1.85, 3.14, zp), (x0 + 1.85, 3.14, zp), 0.20, 0.24, UP, BRUN, 0.02, rng, bouts=1)
    frise(b, 2, 'pampre', (x0 - 1.7, 3.14, zp + 0.103), (x0 + 1.7, 3.14, zp + 0.103), Z, 0.18, GRAVE[2])
    f_ = Mur((x0 - (yp - 3.26), 3.26, zp - 0.02), (x0 + (yp - 3.26), 3.26, zp - 0.02), 0.0, 1.0)
    Ch.boarding(b, f_.at, f_.n, (lambda s: float(f_.top(s)) - 0.06), f_.long, (), 'blanc', CR, 0.19, 0.04, 0.006, rng, lambda s: 0.0, 0.0, False, spread=0.05)
    g = Bag()
    gerbe(g, (0, 0, 0), 1.05, 0.17, rng, (1.0, 0.90, 0.62), (0.72, 0.12, 0.09))
    b.merge(g, (x0, 3.42, zp + 0.16))
    # --- la cour : gerbes, foin, échelle, auge
    for x, z, k, pe in ((-0.62 + 0.0, 0.42, 1.0, 5), (-0.95, 0.62, 0.95, -6), (2.30, 0.44, 1.0, -5), (2.62, 0.66, 0.92, 7)):
        gerbe(b, (x, 0, D / 2 + z), 1.0 * k, 0.15, rng, penche=pe, yaw=rng.uniform(0, 360))
    tas_de_foin(b, (A + 1.05, 0, 1.55), rng, 1.05)
    echelle(b, (A + 1.55, 0, -1.0), (A + 0.12, 3.62, -0.72), rng)
    o_ = Bag()
    auge_2(o_, rng)
    b.merge(o_, (4.9, 0, D / 2 + 0.95))
    b.merge(lanterne_du_bourg(0.95, rng), (x0, 2.98, zp - 0.05))
    marches(b, D / 2, 1, 2.2, rng, 'taille', PI, 0.085, 0.6, x=DP)
    herbes_au_pied(b, c, rng, 130, (4, 5, 7, 2, 6), (0.24, 0.50), (0.94, 1.0, 0.88), [(DP, D / 2 + 0.5, 2.0)])
    dedans(b, c, rng, murs=(0.46, 0.36, 0.30), haut=H - 0.1, force=0.8)


# --- 3. La grange des embruns -----------------------------------------------------------------------------------------------------------

def embruns(e):
    b, v, t, rng = e.partie('murs'), e.partie('vitres'), e.partie('toit'), e.rng
    c = Corps(W, D, H, P)
    BL, RO, GR = np.array((0.95, 0.95, 0.92)), np.array((0.86, 0.80, 0.80)), np.array((0.72, 0.73, 0.75))
    TOIT = np.array((0.66, 0.70, 0.73))
    sp = c.avant.s(DP, 0)
    bat = dict(tint=RO, croix=BL, mat='rouge')
    porte_de_grange(b, c.avant, sp, 1.6, 2.4, rng, bat, ('blanc', BL), mur_=('blanc', BL * 0.8), n=0.02, large=0.18, fer=(0.42, 0.44, 0.47))
    vol = dict(tint=BL, mat='blanc', sorte='z', ferrure=None, ouvert=170)
    for m, s, ou in baies(c):
        fenetre(b, m, s, 1.10, 1.0, 0.95, rng, ('blanc', BL), 0.14, 0.11, 0.06, (1, 1), volets=vol if ou == 'avant' and s < 5 else None, mur_=('blanc', BL * 0.8), linteau=0.05, vb=v)
    fenil(b, c.droite, c.droite.long / 2, 3.78, 1.15, 1.25, rng, ('blanc', BL), bat, (0.90, 0.92, 0.80), saillie=1.25, bois=('bois', DERIVE), fer=(0.42, 0.44, 0.47))
    for m in c.murs:
        haut = float(m.top(m.long / 2))
        span = (lambda y, m=m: (0.0, m.long) if y <= m.haut or not m.pignon else ((y - m.haut) / m.pignon, m.long - (y - m.haut) / m.pignon))
        Ch.siding(b, m.at, m.n, span, haut, m.trous, 'rouge', RO, 0.20, rng, 0.024, 0.52, 0.09)
        moellons(b, m.decale(0.07), 0, 0.58, rng, (0.58, 0.30), GR, profond=(0.03, 0.11), mousse=0.18, chaux=0.0)
        for s in (0.10, m.long - 0.10):
            piece(b, m, (s, 0.55), (s, m.haut), 0.22, 0.10, BL, rng, 0.06, 'blanc')
        piece(b, m, (0, H - 0.09), (m.long, H - 0.09), 0.20, 0.10, BL, rng, 0.06, 'blanc')
        if m.pignon:
            frise(b, 3, 'cordage', m.at(0.3, H - 0.09, 0.062), m.at(m.long - 0.3, H - 0.09, 0.062), m.n, 0.13, (0.80, 0.86, 0.86))
    # --- le toit, son clocheton de lattes et sa baleine au vent
    y = couvrir(t, c, rng, 0.52, 0.55, 'bois', TOIT, 0.25, 0.20, 0.020, 'droit', 0.08, 0.10, 0.012, bois=('blanc', BL * 0.8), coule=0.10, vert=(0.78, 0.86, 0.60))
    faitieres(t, c, rng, y, 0.55, 0.12, 0.8, 'bois', TOIT * 0.92, 0.10, mortier=(0.4, 0.42, 0.44))
    rives(t, c, rng, y, 0.57, 0.52, 0.28, 0.055, 'blanc', BL, None)
    y0, q0, hh = c.faite - 0.60, 1.55, 1.65
    tour = Corps(q0, q0, hh, 0.0, (-2.6, 0), y0)
    for m in tour.murs:
        Ch.siding(t, m.at, m.n, lambda y_, m=m: (0.0, m.long), hh, (), 'blanc', BL, 0.15, rng, 0.018, 0.0, 0.05)
        for s in (0.07, m.long - 0.07):
            piece(t, m, (s, 0), (s, hh), 0.15, 0.10, BL, rng, 0.055, 'blanc')
        o = vantail(rng, 0.86, 0.72, (0.62, 0.70, 0.72), 'blanc', 'lames')
        poser_vantail(t, m, m.long / 2 - 0.43, 0.76, 0.035, o, 0)
        piece(t, m, (0, hh - 0.06), (m.long, hh - 0.06), 0.13, 0.12, BL, rng, 0.07, 'blanc')
    fleche(t, (-2.6, 0), q0 / 2 + 0.22, y0 + hh - 0.05, y0 + hh + 1.05, rng, 4, mat='bois', tint=TOIT, rang=0.16, large=0.15)
    girouette(t, (-2.6, y0 + hh + 1.0, 0), rng, 'poisson', 1.35, 20)
    # --- la demi-barque debout contre la façade : l'abri des cirés et des rames
    def S(u, f):
        u, f = np.broadcast_arrays(np.asarray(u, float), np.asarray(f, float))
        g = np.maximum(np.sin(np.clip(u * 0.52 + 0.0, 0, 1) * np.pi), 0) ** 0.62 * 0.95 + 0.04
        a = f * np.pi / 2
        x = 3.0 * u - 0.30 * np.sin(a) * (1 - u) ** 2
        return np.stack([x, 1.0 + (0.62 * g + 0.05) * np.sin(a) ** 0.90 * 1.0, 0.70 * g * np.cos(a) ** 0.78], -1)
    q = Bag()
    bordage_retourne(q, S, 8, ((0.24, 0.42, 0.45), BL, BL * 0.98, (0.30, 0.44, 0.48), BL, BL * 0.97, BL * 0.95, BL * 0.95), rng)
    for u in (0.22, 0.42, 0.62, 0.82, 0.99):
        r = np.stack([S(u, w) for w in np.linspace(0, 1, 7)])
        prisme(q, 'bois', np.concatenate([r, (r * (1, 1, -1))[::-1][1:]]) - (0, 0.05, 0), pan(0.045, 0.045, 0.006), X, np.asarray(DERIVE) * 0.85, None, rng)
    quille = np.stack([S(u, 1.0) for u in np.linspace(0.0, 1.0, 13)]) + (0, 0.030, 0)
    prisme(q, 'bois', quille, pan(0.07, 0.13, 0.012), Z, np.asarray(DERIVE) * 0.92, None, rng)
    for s in (1, -1):
        prisme(q, 'blanc', np.stack([S(u, 0.0) for u in np.linspace(0.0, 1.0, 15)]) * (1, 1, s) + (0, 0, s * 0.014), pan(0.07, 0.07, 0.010), Y, (0.30, 0.44, 0.48), None, rng)
    # x (la longueur) va vers le bas, y (la quille) vers le mur, z (la largeur) le long du mur
    M = np.stack([np.array((0, -1.0, 0)), np.array((0, 0, -1.0)), np.array((1.0, 0, 0))], 1)
    b.merge(q, (5.55, 3.02, D / 2 + 1.80), matrix=M)
    for x, a in ((5.35, 6), (5.72, -5)):                                                                                        # deux rames dedans
        rame = [np.array((x, 0.02, D / 2 + 0.62)), np.array((x + math.sin(math.radians(a)) * 2.3, 2.45, D / 2 + 0.42))]
        tube(b, 'bois', rame, 0.026, 7, tint=np.asarray(MIEL) * 1.05)
        d = unit(rame[1] - rame[0])
        planche(b, 'blanc', rame[0] + UP * 0.02, rame[0] + d * 0.62, 0.15, 0.022, Z, (0.70, 0.22, 0.17), 0.006, rng)
    bois_flotte(b, (4.75, 0.24, D / 2 + 1.05), (6.35, 0.26, D / 2 + 1.12), 0.12, rng)
    # --- le séchoir à poissons, à gauche ; les bouées, les filets
    x0 = -5.95
    for z in (D / 2 + 0.55, D / 2 + 1.75):
        for sg in (-1, 1):
            bois_flotte(b, (x0 - 0.0 + sg * 0.62, -0.05, z), (x0 - sg * 0.12, 2.15, z), 0.050, rng)
    for sg, yy in ((-0.24, 1.55), (0.24, 1.55), (0.0, 1.96)):
        bois_flotte(b, (x0 + sg, yy, D / 2 + 0.35), (x0 + sg, yy + 0.02, D / 2 + 1.98), 0.034, rng)
        for z in np.arange(D / 2 + 0.68, D / 2 + 1.70, 0.17):
            poisson(b, (x0 + sg + rng.uniform(-0.02, 0.02), yy - 0.05, z), -UP + 0.05 * rng.normal(size=3), Z, rng.uniform(0.30, 0.40), (0.72, 0.68, 0.60), (0.90, 0.86, 0.76), rng, 0.8)
    m = c.gauche
    for i, (s, yy, ton) in enumerate(((1.0, 2.5, (0.70, 0.22, 0.17)), (1.45, 2.2, BL), (1.9, 2.5, (0.30, 0.44, 0.48)))):
        tournage(b, 'blanc', [(0.0, -0.22), (0.07, -0.20), (0.13, -0.05), (0.13, 0.08), (0.05, 0.22), (0.0, 0.23)], m.at(s, yy, 0.17), UP, 12, ton, rng)
        cord(b, [m.at(s, yy + 0.22, 0.17), m.at(s, yy + 0.52, 0.05)], 0.010, 5, 0.9)
    b.merge(lanterne(3, 1.3, rng), c.avant.at(sp, 2.98, 0.42))
    poutre(b, 'forge', c.avant.at(sp, 3.05, 0.02), c.avant.at(sp, 3.05, 0.46), 0.03, 0.035, UP, FER, 0.004, rng)
    # le foin salé sous son filet, les tonneaux
    tas_de_foin(b, (A + 1.15, 0, 1.6), rng, 1.05, (0.86, 0.90, 0.78))
    b.merge(tonneau(0.31, 0.88, 18, 'chene', DERIVE, 'corde', rng), (-3.35, 0, D / 2 + 0.62))
    dalles(b, [(DP, D / 2 + 0.55, 2.2, 0.8), (DP + 0.3, D / 2 + 1.4, 1.8, 0.7), (DP - 0.3, D / 2 + 2.2, 1.4, 0.7)], rng, (0.80, 0.82, 0.84))
    herbes_au_pied(b, c, rng, 130, (6, 7, 6), (0.28, 0.58), (0.96, 0.98, 0.86), [(DP, D / 2 + 0.5, 1.9)])
    dedans(b, c, rng, murs=(0.50, 0.42, 0.38), plancher=('bois', DERIVE), haut=H - 0.1, force=0.8)


CHOIX = {'numero': 105, 'element': "La grange", 'boite': (W + 1.6, 8.0, D + 1.6), 'choix': {
    1: {'titre': "La grange au toit d'herbe", 'texte': "bois rouge et poteaux goudronnés, toit de gazon fleuri, corbeaux, grandes portes sur rail", 'fait': herbe},
    2: {'titre': 'La grange des moissons', 'texte': "brique, bois rouge et croix blanches, porche charretier à la gerbe, pigeonnier au coq doré", 'fait': moissons},
    3: {'titre': 'La grange des embruns', 'texte': "clins rouges et blanc, bardeaux gris, demi-barque debout, séchoir à poissons, clocheton à la baleine", 'fait': embruns}}}


def rang(scene=2, haut=3.55, demi=8.3, detail=((6.6, 4.6, 0.4), 2.5, 62), porche=2.6, look_x=0.1, **k):
    vue = {'scene': scene, 'creux': [-A, A, -D / 2, D / 2], 'look': [look_x, haut, 0.2], 'lentille': 28, **k}
    gens = [['farmer', -1.35, 6.4, 24, 4, ''], ['farmer', 3.3, 6.6, -30, 4, '']]
    return [(960, [{**vue, 'cap': 30, 'plongee': 7, 'half': demi, 'large': 1.28, 'gens': gens}, {**vue, 'cap': -146, 'plongee': 12, 'half': demi, 'large': 0.98}]),
            (640, [{**vue, 'look': [DP, 1.95, D / 2 + 0.6], 'half': porche, 'cap': 14, 'plongee': 3, 'large': 0.95}, {**vue, 'look': list(detail[0]), 'half': detail[1], 'cap': detail[2], 'plongee': 6, 'large': 1.0},
                   {**vue, 'nuit': 1, 'cap': 24, 'plongee': 7, 'half': demi - 0.2, 'large': 1.2, 'gens': gens}])]


VUES = {'groupe_haut': 520, 'jeu': {'decor': 'maison:farm_barn', 'cap': 30, 'plongee': 10}, 'groupe': [('r0_0', 1.0)], 'rangs': rang()}
CHOIX['choix'][2]['vues'] = {'rangs': rang(detail=((-2.6, 6.9, 0.4), 2.3, 24), porche=3.0)}
CHOIX['choix'][3]['vues'] = {'rangs': rang(3, detail=((5.2, 1.9, 4.2), 2.5, 34))}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
