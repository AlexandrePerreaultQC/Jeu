"""80. Le coffre des maisons et des plages, fermé et ouvert : le coffre du jarl, celui du receveur, la malle du naufrage.
python e80_coffre.py <dossier> [choix] [brouillon]   (pièces : coffre, 1,10 x 0,42 x 0,68 m, posé sur y = 0, sa face vers -z ; couvercle, son
origine à la charnière (0, HAUT, FOND) : il s'ouvre en tournant autour de x, de +109°)"""
from menuiserie import *  # noqa: F401,F403

DEMI, HAUT, FOND = 0.52, 0.400, 0.305
GOND = np.array([0, HAUT, FOND])


def paroi(bag, mat, x0, x1, y0, y1, n, epais=0.014, jeu=0.0015, dessus=None, at=FOND, axe='x', **k):
    """n planches couchées qui ferment un côté. axe « x » : un long côté, à z = at ; « z » : un bout, à x = at ; dessus : son dehors."""
    h = (y1 - y0) / n
    for j in range(n):
        y = y0 + h * (j + 0.5)
        a, b = ((x0, y, at), (x1, y, at)) if axe == 'x' else ((at, y, x0), (at, y, x1))
        planche(bag, mat, a, b, h / 2 - jeu, epais, dessus, **k)


def fond(bag, mat, y, n=4, epais=0.011):
    large = (2 * FOND - 0.03) / n
    for j in range(n):
        z = -FOND + 0.015 + large * (j + 0.5)
        planche(bag, mat, (-DEMI + 0.01, y, z), (DEMI - 0.01, y, z), large / 2 - 0.001, epais, Y)


def voute(h, z0, z1, n=24, pli=0.0):
    """La ligne d'un couvercle bombé, vu de côté, dans son repère : (z, y) et ses normales, de l'avant (z1 < 0) à la charnière (z0)."""
    q = np.linspace(0, math.pi, n)
    m, r = (z0 + z1) / 2, abs(z0 - z1) / 2
    P_ = np.stack([m - r * np.cos(q) * np.abs(np.cos(q)) ** pli, h * np.sin(q)], 1)
    T_ = L.unit(np.gradient(P_, axis=0))
    return P_, np.stack([-T_[:, 1], T_[:, 0]], 1)


def douves(bag, mat, prof, n, x, epais=0.012, jeu=0.0012, **k):
    """n planches le long de x sur le dos d'une voûte."""
    P_, _ = prof
    s = L.arc_length(np.column_stack([0 * P_[:, 0], P_]))
    at = lambda q: np.array([np.interp(q, s, P_[:, 0]), np.interp(q, s, P_[:, 1])])
    for j in range(n):
        a, b = at(s[-1] * j / n), at(s[-1] * (j + 1) / n)
        m, w = (a + b) / 2, np.linalg.norm(b - a)
        d = np.array([-(b - a)[1], (b - a)[0]]) / w
        planche(bag, mat, (-x, m[1], m[0]), (x, m[1], m[0]), w / 2 - jeu, epais, (0, d[1], d[0]), **k)


def joue(bag, mat, prof, x, way, epais=0.012, bas=0.0):
    """Le bout plein d'une voûte."""
    P_, N_ = prof
    out = P_ - N_ * 0.013                                                  # à l'intérieur des planches du dos
    out = np.vstack([[(out[0, 0], bas)], out, [(out[-1, 0], bas)]])
    no = numero()
    for s, q in ((way, 1), (-way, -1)):
        V_ = np.array([(x * way + s * epais, y, z) for z, y in out])
        c = np.array([[x * way + s * epais, bas, out[:, 0].mean()]])
        V_ = np.vstack([V_, c])
        n = len(out)
        faces = [(i, i + 1, n) if s > 0 else (i + 1, i, n) for i in range(n - 1)]
        uv = lambda i: (no + 1 + V_[i][2], V_[i][1])
        bag.add(mat, V_, faces, [uv(i) for f in faces for i in f])
    G = np.array([[(x * way - way * epais, y, z), (x * way + way * epais, y, z)] for z, y in out])
    bag.grid(mat, G if way < 0 else G[:, ::-1], no + 2 + L.arc_length(np.column_stack([0 * out[:, 0], out])), np.array([0, 2 * epais]))


def poignee(bag, mat, at, way, r=0.052, fil_=0.0072, plaque=0.040):
    """Une poignée de côté : une plaque, deux pitons, un anneau qui retombe."""
    at, way = np.asarray(at, float), np.asarray(way, float)
    s = np.cross(Y, way)
    CP.box(bag, mat, at + way * 0.004, (plaque * 1.45, plaque * 0.62, 0.004), (s, Y, way), 0.0014)
    for k in (-1, 1):
        K.ball(bag, mat, at + s * k * r * 0.86 + way * 0.014, 0.0120, way, 6, 9)
        rivet(bag, mat, at + s * k * plaque * 1.18 - Y * plaque * 0.36 + way * 0.007, way, 0.0066, 0.6)
    q = np.linspace(0, math.pi, 13)
    pts = [at + s * math.cos(a) * r * 0.86 + (way * 0.42 - Y * 0.91) * math.sin(a) * r * 1.05 + way * 0.014 for a in q]
    L.tube(bag, mat, pts, fil_ * (0.80 + 0.45 * np.sin(q)), 8)


# --- 80.1 Le coffre du jarl ---------------------------------------------------------------

def jarl(e):
    """Chêne noirci, deux bêtes gravées qui s'affrontent, pentures à volutes, une tête de loup qui tient le moraillon, faîte à dragons."""
    bag = L.Kitbag()
    paroi(bag, 'chene_grave', -DEMI + 0.02, DEMI - 0.02, 0.050, HAUT, 2, dessus=-Z, at=-FOND)
    paroi(bag, 'chene', -DEMI + 0.02, DEMI - 0.02, 0.050, HAUT, 2, dessus=Z, at=FOND)
    for s in (-1, 1):
        paroi(bag, 'chene', -FOND + 0.02, FOND - 0.02, 0.050, HAUT, 2, dessus=X * s, at=s * DEMI, axe='z')
    fond(bag, 'chene', 0.062)
    planche(bag, 'chene', (-DEMI + 0.180, 0.310, -FOND + 0.02), (-DEMI + 0.180, 0.310, FOND - 0.02), 0.060, 0.007, X)      # l'équipet, à gauche
    planche(bag, 'chene', (-DEMI + 0.096, 0.254, -FOND + 0.02), (-DEMI + 0.096, 0.254, FOND - 0.02), 0.080, 0.006, Y)
    for sx in (-1, 1):                                                      # quatre poteaux qui font les pieds
        for sz in (-1, 1):
            planche(bag, 'chene', (sx * (DEMI + 0.004), 0, sz * (FOND + 0.004)), (sx * (DEMI + 0.004), HAUT - 0.004, sz * (FOND + 0.004)), 0.034, 0.034, Z * sz, biseau=0.010, n=2)
        planche(bag, 'chene', (sx * (DEMI + 0.017), 0.030, -FOND + 0.03), (sx * (DEMI + 0.017), 0.030, FOND - 0.03), 0.024, 0.012, X * sx, biseau=0.005)
    e.add('coffre', bag, 'bois', 30, sheets=('chene_bout', 'chene_grave_bout'))

    bag = L.Kitbag()                                                        # les fers de la caisse
    zf = -FOND - 0.017
    for x in (-0.300, 0.300):
        penture(bag, 'metal_noir', [(x, HAUT - 0.006, zf), (x, 0.200, zf), (x, 0.086, zf), (x, 0.070, zf), (x, 0.058, zf)], -Z, [0.018, 0.018, 0.020, 0.014, 0.004], 0.006, 0, (0.08, 0.38, 0.62, 0.88), 0.0088)
        for k in (-1, 1):
            volute(bag, 'metal_noir', (x + k * 0.050, 0.262, zf), X * k, Y, 0.031, 1.45, -1, math.pi, 0.0074, 0.0032)
            volute(bag, 'metal_noir', (x + k * 0.046, 0.165, zf), X * k, -Y, 0.027, 1.45, -1, math.pi, 0.0070, 0.0032)
    for s in (-1, 1):
        poignee(bag, 'metal_noir', (s * (DEMI + 0.014), 0.262, 0), X * s)
        for z in (-FOND, FOND):                                             # cornières
            w = 1 if z > 0 else -1
            for y in (0.090, 0.330):
                penture(bag, 'metal_noir', [(s * (DEMI - 0.055), y, w * (FOND + 0.040)), (s * (DEMI + 0.026), y, w * (FOND + 0.040)), (s * (DEMI + 0.040), y, w * (FOND + 0.026)), (s * (DEMI + 0.040), y, w * (FOND - 0.055))],
                        [(0, 0, w), (0.35 * s, 0, w), (s, 0, 0.35 * w), (s, 0, 0)], 0.0140, 0.005, 0, (0.10, 0.90), 0.0074)
    # la serrure : une rondelle runée
    O.lathe(bag, 'metal_serrure', (0, 0.300, zf + 0.004), -Z, [(0.0004, 0.0), (0.0660, 0.0), (0.0660, 0.0045), (0.0620, 0.0075), (0.0400, 0.0070), (0.0380, 0.0090), (0.0004, 0.0090)], 28)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        rivet(bag, 'metal_argent', (math.sin(a) * 0.0575, 0.300 + math.cos(a) * 0.0575, zf - 0.0030), -Z, 0.0055, 0.6)
    e.add('coffre', bag, 'fers', 34)

    # --- le couvercle, dans le repère de sa charnière
    prof = voute(0.150, 0.0, -2 * FOND - 0.024, 26, 0.10)
    bag = L.Kitbag()
    base = [(z, y + 0.026) for z, y in prof[0]]
    prof2 = (np.array(base), prof[1])
    douves(bag, 'chene', prof2, 6, DEMI + 0.030, 0.0125)
    for s in (-1, 1):
        joue(bag, 'chene_joue', prof2, DEMI + 0.004, s, 0.014, 0.0)
        planche(bag, 'chene', (s * (DEMI + 0.018), 0.013, -2 * FOND - 0.020), (s * (DEMI + 0.018), 0.013, -0.004), 0.013, 0.014, X * s)
    planche(bag, 'chene', (-DEMI - 0.032, 0.013, -2 * FOND - 0.026), (DEMI + 0.032, 0.013, -2 * FOND - 0.026), 0.0135, 0.013, -Z)
    planche(bag, 'chene', (-DEMI - 0.032, 0.013, -0.006), (DEMI + 0.032, 0.013, -0.006), 0.0135, 0.010, Z)
    e.add('couvercle', bag, 'bois', 30, sheets=('chene_bout', 'chene_joue'))
    bag = L.Kitbag()
    P_, N_ = prof2
    for x in (-0.300, 0.300):
        pts = [(x, y + n[1] * 0.0165, z + n[0] * 0.0165) for (z, y), n in zip(P_, N_)]
        nor = [(0, n[1], n[0]) for n in N_]
        pts = [(x, 0.002, -2 * FOND - 0.042)] + pts[1:-1]
        nor = [(0, 0.05, -1)] + nor[1:-1]
        penture(bag, 'metal_noir', pts, nor, 0.0180, 0.006, 0, (0.05, 0.22, 0.40, 0.60, 0.80, 0.95), 0.0088)
        for k in (-1, 1):
            i = 8
            t_ = L.unit(np.array([0, P_[i + 1][1] - P_[i - 1][1], P_[i + 1][0] - P_[i - 1][0]]))
            n_ = np.array([0, N_[i][1], N_[i][0]])
            volute(bag, 'metal_noir', np.array([x + k * 0.050, P_[i][1], P_[i][0]]) + n_ * 0.0150, X * k, t_, 0.031, 1.45, -1, math.pi, 0.0074, 0.0032)
        O.lathe(bag, 'metal_noir', (x - 0.028, 0.000, 0.012), X, [(0.0004, 0), (0.0105, 0), (0.0105, 0.056), (0.0004, 0.056)], 9)
    # le moraillon, tenu par une tête de loup
    penture(bag, 'metal_noir', [(0, 0.060, -2 * FOND - 0.050), (0, 0.012, -2 * FOND - 0.056), (0, -0.040, -2 * FOND - 0.050), (0, -0.086, -2 * FOND - 0.040)], [(0, 0.1, -1), (0, 0, -1), (0, 0, -1), (0, 0, -1)], [0.020, 0.023, 0.020, 0.015], 0.007)
    anneau(bag, 'metal_argent', (0, -0.112, -2 * FOND - 0.050), Z, 0.025, 0.0056, 18, 7)
    e.add('couvercle', bag, 'fers', 34)
    g = volume((-0.055, -0.045, -2 * FOND - 0.150), (0.055, 0.125, -2 * FOND - 0.010), 0.0022)
    at = loup(g, (0, 0.048, -2 * FOND - 0.066), (0, -0.62, -0.78), (1, 0, 0), (0, 0.78, -0.62), 1.45, 0.012)
    e.put('couvercle', g.object('loup', 'metal_loup', 1500))
    bag = L.Kitbag()
    for s in (-1, 1):
        K.ball(bag, 'oeil', at(0.0163, s * 0.0152, 0.0100), 0.0058, (0, 0, -1), 5, 8)
    e.add('couvercle', bag, 'yeux', 60)
    top = P_[13]                                                            # le faîte : une tête de dragon à chaque bout
    for s in (-1, 1):
        c = np.array([s * (DEMI + 0.060), top[1] + 0.046, top[0]])
        g = volume(c - [0.12, 0.09, 0.05], c + [0.12, 0.10, 0.05], 0.0026)
        g.path([(s * (DEMI - 0.130), top[1] + 0.006, top[0]), (s * (DEMI - 0.040), top[1] + 0.012, top[0]), (s * (DEMI + 0.020), top[1] + 0.024, top[0]), (s * (DEMI + 0.052), top[1] + 0.044, top[0])], [0.0110, 0.0165, 0.0200, 0.0225], 0.004, 18)
        drake(g, c, (s, 0.10, 0), (0, 0, s), (-0.10 * s, 1, 0), 1.65, 0.0)
        e.put('couvercle', g.object('drake', 'chene_drake', 1300))
    bag = L.Kitbag()
    planche(bag, 'chene', (-DEMI + 0.110, top[1] + 0.016, top[0]), (DEMI - 0.110, top[1] + 0.016, top[0]), 0.013, 0.007, Y)
    e.add('couvercle', bag, 'faite', 30, sheets=('chene_bout',))

    # deux bêtes enlacées sur la façade, taillées en réserve dans deux tableaux creusés
    bete, creux = De.Dessin(1.04, 0.30, -0.52, 0.08, 0.0007), De.Dessin(1.04, 0.30, -0.52, 0.08, 0.0007)
    for s in (-1, 1):
        m = lambda P: np.asarray(P, float) * [s, 1]
        cadre = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        creux.area(m(cadre(0.084, 0.274, 0.094, 0.368)))
        creux.area(m(cadre(0.328, 0.470, 0.094, 0.368)))
        corps = De.curve([(0.128, 0.292), (0.170, 0.318), (0.222, 0.316), (0.246, 0.276), (0.222, 0.236), (0.170, 0.218), (0.122, 0.196), (0.112, 0.152), (0.146, 0.120), (0.202, 0.118), (0.244, 0.146), (0.240, 0.192), (0.190, 0.214), (0.136, 0.226), (0.104, 0.250)], 110)
        patte = De.curve([(0.234, 0.292), (0.260, 0.246), (0.252, 0.196), (0.206, 0.166), (0.166, 0.150), (0.152, 0.106)], 60)
        queue = De.curve([(0.104, 0.250), (0.090, 0.226), (0.096, 0.196), (0.140, 0.168), (0.196, 0.160)], 40)
        bete.knot([m(corps), m(patte), m(queue)], 0.0150, 0.0040, 0.0, vein=0.0026)
        bete.area(m(De.smooth([(0.142, 0.318), (0.150, 0.346), (0.132, 0.358), (0.108, 0.350), (0.088, 0.330), (0.090, 0.318), (0.112, 0.324), (0.090, 0.306), (0.096, 0.296), (0.128, 0.296), (0.150, 0.300)], 2)))
        bete.disk(s * 0.126, 0.338, 0.0050, 0.0)
        bete.stroke(m(De.curve([(0.140, 0.348), (0.166, 0.362), (0.190, 0.350), (0.184, 0.336)], 24)), 0.0070)
        noeud_ = De.triquetra(0.062, 90)
        for y in (0.300, 0.162):
            bete.knot([q * [s, 1] + [s * 0.399, y] for q in (noeud_ if isinstance(noeud_, list) else [noeud_])], 0.0110, 0.0034, 0.0, vein=0.0020)
        bete.stroke(m([(0.336, 0.231), (0.462, 0.231)]), 0.0050)
    rn = De.Dessin(0.14, 0.14, -0.07, -0.07, 0.0004)
    mots = De.runes('garde.le.bien.des.absents', 0.0135, 0, 0, 0.55)
    lo, hi = min(q[:, 0].min() for q in mots), max(q[:, 0].max() for q in mots)
    for q in mots:
        a = math.pi / 2 - (q[:, 0] - lo) / (hi - lo + 0.010) * math.tau
        r = 0.0512 + q[:, 1] - 0.0068
        rn.stroke(np.stack([np.cos(a) * r, np.sin(a) * r], 1), 0.0018)
    trou = De.Dessin(0.05, 0.05, -0.025, -0.025, 0.0003)
    trou.disk(0, 0.0065, 0.0065)
    trou.area([(-0.0032, 0.004), (0.0032, 0.004), (0.0062, -0.0170), (-0.0062, -0.0170)])

    def grave(t):
        c, h = chene(*CHENE_NOIR, 3, 0.35)(t)
        on = (t.N[:, 2] < -0.7).astype(F)
        x, y = t.P[:, 0], t.P[:, 1]
        fond_, m = creux.read(x, y, 1.0) * on, bete.read(x, y, 1.0) * on
        ombre = bete.read(x - 0.0030, y + 0.0030, 2.4) * on                   # l'ombre portée du relief, sous la lumière d'en haut
        c = L.mix(c, np.asarray(CHENE_NOIR[0], F) * 0.62, fond_ * (1 - m) * 0.70)
        c = L.mix(c, np.asarray(CHENE_NOIR[0], F) * 0.24, np.clip(ombre - m, 0, 1) * 0.80)
        return L.mix(c, np.asarray(CHENE_NOIR[1], F) * 1.42 + 14, m * (0.52 + 0.22 * bruit(t, 30, 2, 4))), h - 0.0030 * fond_ * (1 - m)
    def serrure(t):
        c, h = fer(t, *METAUX['noirci'], 5, 0.05, 0.45)
        x, y = -t.P[:, 0], t.P[:, 1] - 0.300
        on = (t.N[:, 2] < -0.6).astype(F)
        c, h = incruster(t, c, h, rn.read(-x, y) * on, ((112, 110, 104), (206, 204, 196)), 6, worn=0.08)
        return graver(t, c, h, trou.read(-x, y) * on, (10, 10, 12), 0.0010, 0.95)
    bois_de(e, 'chene', CHENE_NOIR, 3, 0.45)
    e.recipes['chene_joue'] = chene(*CHENE_NOIR, 8, 0.3, 0.10)
    e.recipes['chene_grave'] = grave
    e.recipes['chene_grave_bout'] = e.recipes['chene_bout']
    e.recipes.update({'metal_noir': fer_noir(12, 0.10, 0.8, 0.52), 'metal_serrure': serrure, 'metal_argent': metal('argent', 13), 'metal_loup': lambda t: pelage_fer(t, low=(36, 34, 33), high=(98, 95, 92)),
                      'chene_drake': lambda t: sculpte(t, np.asarray(CHENE_NOIR[0]) * 1.05, np.asarray(CHENE_NOIR[1]) * 1.25, 9, axis=0),
                      'oeil': lambda t: (L.mix((150, 96, 20), (244, 196, 84), L.step(-0.2, 0.5, bruit(t, 200, 1, 3))), 0 * t.S)})


# --- 80.2 Le coffre du receveur ------------------------------------------------------------

def receveur(e):
    """Cuir rouge clouté sur une caisse, cornières et ceintures de laiton, rebord crénelé, serrure en tour de garde, soie matelassée au dedans."""
    D, H_, Fd = 0.510, HAUT, 0.300
    bag = L.Kitbag()
    for z, w in ((-Fd, -1), (Fd, 1)):                                       # les quatre côtés, tendus de cuir
        CP.box(bag, 'cuir_panneau', (0, 0.225, z), (D, 0.165, 0.016), (X * -w, Y, Z * w), 0.004)
    for s in (-1, 1):
        CP.box(bag, 'cuir_panneau', (s * D, 0.225, 0), (Fd - 0.010, 0.165, 0.016), (np.cross(Y, X * s), Y, X * s), 0.004)
    e.add('coffre', bag, 'panneaux', 30)
    bag = L.Kitbag()
    for z, w in ((-Fd + 0.018, 1), (Fd - 0.018, -1)):                       # la doublure
        CP.box(bag, 'soie', (0, 0.235, z), (D - 0.020, 0.158, 0.004), (X * w, Y, Z * w), 0)
    for s in (-1, 1):
        CP.box(bag, 'soie', (s * (D - 0.018), 0.235, 0), (Fd - 0.022, 0.158, 0.004), (np.cross(Y, X * -s), Y, X * -s), 0)
    CP.box(bag, 'soie', (0, 0.085, 0), (D - 0.02, Fd - 0.02, 0.006), (X, -Z, Y), 0)
    e.add('coffre', bag, 'doublure', 40)

    bag = L.Kitbag()

    def ceinture(bag, y, h, o, piece='metal_laiton', z0=0.0):
        """Une bande de laiton tout autour, à la hauteur y ; h : demi-hauteur ; o : ce qu'elle dépasse ; z0 : le milieu."""
        a, b = D + 0.016 + o, Fd + 0.016 + o
        for z, w in ((-b, -1), (b, 1)):
            CP.box(bag, piece, (0, y, z0 + z - w * 0.006), (a, h, 0.006), (X * -w, Y, Z * w), 0.0024)
        for s in (-1, 1):
            CP.box(bag, piece, (s * (a - 0.006), y, z0), (b - 0.001, h, 0.006), (np.cross(Y, X * s), Y, X * s), 0.0024)

    ceinture(bag, 0.068, 0.020, 0.012)
    ceinture(bag, 0.090, 0.007, 0.006)
    ceinture(bag, HAUT - 0.014, 0.013, 0.007)
    for sx in (-1, 1):                                                      # quatre montants d'angle et quatre pieds en tourelle
        for sz in (-1, 1):
            c = np.array([sx * (D + 0.004), 0, sz * (Fd + 0.004)])
            O.lathe(bag, 'metal_laiton', c, Y, [(0.0004, 0.0), (0.0330, 0.0), (0.0350, 0.004), (0.0350, 0.020), (0.0290, 0.027), (0.0260, 0.044), (0.0300, 0.052), (0.0300, 0.100), (0.0215, 0.108), (0.0205, 0.340), (0.0290, 0.350), (0.0290, HAUT - 0.002), (0.0004, HAUT - 0.002)], 14)
    for x in (-0.262, 0.262):                                               # deux sangles de cuir sombre, à boucle
        bande(bag, 'cuir_sangle', [(x, HAUT - 0.030, -Fd - 0.022), (x, 0.240, -Fd - 0.0235), (x, 0.092, -Fd - 0.022)], -Z, 0.0240, 0.0060, 5)
        for y in (0.100, 0.360):
            rivet(bag, 'metal_or', (x, y, -Fd - 0.025), -Z, 0.0088, 0.6, 9)
        o = np.array([x, 0.262, -Fd - 0.0275])
        K.closed_tube(bag, 'metal_or', [o + X * a + Y * b for a, b in ((-0.032, -0.024), (0.032, -0.024), (0.032, 0.024), (-0.032, 0.024))], 0.0052, 6, Z)
        L.tube(bag, 'metal_or', [o + X * -0.032, o + X * 0.002 - Z * 0.006, o + X * 0.031 - Z * 0.004], 0.0038, 6)
    for z, w in ((-Fd - 0.0195, -1), (Fd + 0.0195, 1)):                      # des clous dorés au bord de chaque panneau
        for x in np.linspace(-0.462, 0.462, 23):
            for y in (0.114, 0.372):
                if abs(abs(x) - 0.262) > 0.034 and (w > 0 or abs(x) > 0.105 or y < 0.2):
                    rivet(bag, 'metal_or', (x, y, z), Z * w, 0.0062, 0.62, 6)
    for s in (-1, 1):
        for z in np.linspace(-0.250, 0.250, 13):
            for y in (0.114, 0.372):
                rivet(bag, 'metal_or', (s * (D + 0.0195), y, z), X * s, 0.0062, 0.62, 6)
        poignee(bag, 'metal_or', (s * (D + 0.016), 0.262, 0), X * s, 0.056, 0.0080)
    e.add('coffre', bag, 'laitons', 34)
    # la serrure : une tour de garde en relief, sa herse pour entrée de clé
    tour = np.array([(-0.074, 0.0), (0.074, 0.0), (0.074, 0.016), (0.060, 0.030), (0.060, 0.122), (0.074, 0.136), (0.074, 0.166), (0.049, 0.166), (0.049, 0.150), (0.0165, 0.150), (0.0165, 0.166), (-0.0165, 0.166), (-0.0165, 0.150), (-0.049, 0.150), (-0.049, 0.166), (-0.074, 0.166), (-0.074, 0.136), (-0.060, 0.122), (-0.060, 0.030), (-0.074, 0.016)])
    arche = np.array([(-0.026, 0.018), (0.026, 0.018)] + [(0.026 * math.cos(a), 0.062 + 0.034 * math.sin(a)) for a in np.linspace(0, math.pi, 11)])
    bag = L.Kitbag()
    tole(bag, 'metal_or', tour, lambda x, y: 0.0110 + 0 * x, (0, 0.176, -Fd - 0.028), (-X, Y, -Z), (arche,), 0.03, 0)
    CP.box(bag, 'metal_noir', (0, 0.226, -Fd - 0.022), (0.030, 0.044, 0.004), (-X, Y, -Z), 0)
    for x in (-0.017, 0.0, 0.017):
        L.tube(bag, 'metal_laiton', [(x, 0.196, -Fd - 0.030), (x, 0.268, -Fd - 0.030)], 0.0032, 5)
    for y in (0.216, 0.240):
        L.tube(bag, 'metal_laiton', [(-0.026, y, -Fd - 0.030), (0.026, y, -Fd - 0.030)], 0.0030, 5)
    e.add('coffre', bag, 'serrure', 34)

    # --- le couvercle : un plat à gradins, un rebord crénelé qui descend sur la caisse
    zc, a, b = -GOND[2], D + 0.026, Fd + 0.026                              # le centre du couvercle dans son repère
    bag = L.Kitbag()

    def gradin(bag, mat, y0, y1, a0, b0, a1, b1):
        """Un étage en pente : du rectangle (a0, b0) en y0 au rectangle (a1, b1) en y1."""
        R = lambda a_, b_, y: [(-a_, y, zc - b_), (a_, y, zc - b_), (a_, y, zc + b_), (-a_, y, zc + b_)]
        P_ = np.array([R(a0, b0, y0), R(a1, b1, y1)])
        for k in range(4):
            l = (k + 1) % 4
            w = np.linalg.norm(P_[0, l] - P_[0, k])
            h = np.linalg.norm(P_[1].mean(0) - P_[0].mean(0)) + abs(a0 - a1) + 1e-4
            bag.add(mat, [P_[0, k], P_[0, l], P_[1, l], P_[1, k]], [(3, 2, 1, 0)], [(a0 - a1, h), (w - (a0 - a1), h), (w, 0), (0, 0)])
    gradin(bag, 'metal_laiton', 0.044, 0.052, a - 0.004, b - 0.004, a - 0.014, b - 0.014)
    gradin(bag, 'cuir_talus', 0.050, 0.112, a - 0.010, b - 0.010, a - 0.095, b - 0.095)
    gradin(bag, 'metal_laiton', 0.112, 0.120, a - 0.093, b - 0.093, a - 0.093, b - 0.093)
    gradin(bag, 'metal_laiton', 0.120, 0.126, a - 0.093, b - 0.093, a - 0.103, b - 0.103)
    e.add('couvercle', bag, 'gradins', 30, sheets=('metal_laiton', 'cuir_talus'))
    bag = L.Kitbag()
    ceinture(bag, 0.026, 0.020, 0.010, z0=zc)
    ceinture(bag, 0.026, 0.0075, 0.0135, 'metal_or', zc)
    CP.box(bag, 'cuir_dessus', (0, 0.121, zc), (a - 0.102, b - 0.102, 0.004), (X, -Z, Y), 0)
    CP.box(bag, 'soie', (0, 0.012, zc), (a - 0.012, b - 0.012, 0.004), (X, Z, -Y), 0)
    e.add('couvercle', bag, 'dessus', 30)
    bag = L.Kitbag()
    n1, n2 = 15, 8                                                          # les créneaux pendants du rebord
    for z, w in ((zc - b, -1), (zc + b, 1)):
        for k in range(n1):
            x = -a + 0.020 + (2 * a - 0.040) * k / (n1 - 1)
            if w < 0 and abs(x) < 0.05:
                continue
            CP.box(bag, 'metal_laiton', (x, -0.007, z - w * 0.004), (0.0195, 0.0145, 0.004), (X * -w, Y, Z * w), 0.0016)
    for s in (-1, 1):
        for k in range(n2):
            z = zc - b + 0.030 + (2 * b - 0.060) * k / (n2 - 1)
            CP.box(bag, 'metal_laiton', (s * (a - 0.004), -0.007, z), (0.0185, 0.0145, 0.004), (np.cross(Y, X * s), Y, X * s), 0.0016)
        for sz in (-1, 1):                                                  # une échauguette à chaque angle
            c = np.array([s * (a - 0.006), 0, zc + sz * (b - 0.006)])
            O.lathe(bag, 'metal_or', c, Y, [(0.0004, -0.026), (0.0120, -0.022), (0.0250, 0.002), (0.0260, 0.044), (0.0310, 0.052), (0.0310, 0.066), (0.0225, 0.067), (0.0225, 0.058), (0.0004, 0.058)], 12)
            for k in range(5):
                q_ = k * math.tau / 5
                d = np.array([math.cos(q_), 0, math.sin(q_)])
                CP.box(bag, 'metal_or', c + d * 0.0268 + Y * 0.0715, (0.0072, 0.0060, 0.0042), (np.cross(Y, d), Y, d), 0.0010)
    for x in (-0.262, 0.262):                                               # les sangles passent par-dessus
        pts = [(x, 0.000, zc - b - 0.004), (x, 0.045, zc - b - 0.003), (x, 0.055, zc - b + 0.012), (x, 0.113, zc - b + 0.094), (x, 0.129, zc - b + 0.106), (x, 0.1295, zc), (x, 0.129, zc + b - 0.106), (x, 0.113, zc + b - 0.094), (x, 0.055, zc + b - 0.012), (x, 0.045, zc + b + 0.003), (x, 0.004, zc + b + 0.004)]
        nor = [(0, 0, -1), (0, 0.3, -1), (0, 0.8, -0.6), (0, 0.8, -0.6), (0, 1, -0.2), (0, 1, 0), (0, 1, 0.2), (0, 0.8, 0.6), (0, 0.8, 0.6), (0, 0.3, 1), (0, 0, 1)]
        bande(bag, 'cuir_sangle', pts, nor, 0.0240, 0.0060)
        for z in (zc - 0.15, zc, zc + 0.15):
            rivet(bag, 'metal_or', (x, 0.1325, z), Y, 0.0088, 0.6, 9)
    for s in (-1, 1):
        for k in range(8):
            rivet(bag, 'metal_or', (s * 0.1 * (k % 4 + 0.5) * 0.44, 0.1255, zc + (b - 0.118) * (1 if k < 4 else -1)), Y, 0.0056, 0.6, 6)
    # le moraillon : un battant de porte qui ferme la tour, et une poignée de dessus
    CP.box(bag, 'metal_or', (0, 0.004, zc - b - 0.012), (0.034, 0.046, 0.0065), (-X, Y, -Z), 0.0030)
    rivet(bag, 'rubis', (0, 0.022, zc - b - 0.018), -Z, 0.0135, 0.75, 12)
    for sx in (-1, 1):
        rivet(bag, 'metal_laiton', (sx * 0.022, -0.024, zc - b - 0.018), -Z, 0.0064, 0.6, 8)
        O.lathe(bag, 'metal_or', (sx * 0.085, 0.124, zc), Y, [(0.0220, 0.0), (0.0220, 0.006), (0.0140, 0.012), (0.0120, 0.022), (0.0004, 0.030)], 12)
        O.lathe(bag, 'metal_laiton', (sx * 0.330 - 0.036, 0.000, 0.012), X, [(0.0004, 0), (0.0120, 0), (0.0120, 0.072), (0.0004, 0.072)], 9)
    L.tube(bag, 'metal_or', [(-0.085, 0.142, zc), (-0.076, 0.166, zc), (-0.040, 0.176, zc), (0.040, 0.176, zc), (0.076, 0.166, zc), (0.085, 0.142, zc)], [0.0070, 0.0085, 0.0100, 0.0100, 0.0085, 0.0070], 9, n=16)
    e.add('couvercle', bag, 'laitons', 34)

    motif = De.Dessin(0.90, 0.32, -0.45, 0.07, 0.0007)                       # estampé sur la façade : une tour dans un quadrilobe
    grande = tour * [1.0, 1.0]
    for x0 in (-0.378, 0.378):
        motif.stroke(De.foil(4, 0.092, 45) + [x0, 0.243], 0.0050, closed=True)
        motif.area(grande * [0.62, 0.62] + [x0, 0.192])
        motif.area(arche * [0.62, 0.62] + [x0, 0.192], 0.0)
    for sx in (-1, 1):
        for y in np.arange(0.140, 0.36, 0.044):
            for i, x in enumerate(np.arange(0.110, 0.232, 0.044)):
                motif.stroke([(sx * x, y - 0.018), (sx * (x + 0.018), y), (sx * x, y + 0.018), (sx * (x - 0.018), y)], 0.0026, closed=True)
                motif.disk(sx * x, y, 0.0032)
    haut_ = De.Dessin(0.90, 0.42, -0.45, -0.21, 0.0008)
    haut_.area(grande * [1.30, 1.30] + [0, -0.112])
    haut_.area(arche * [1.30, 1.30] + [0, -0.112], 0.0)
    for x0 in (-0.350, 0.350):
        for k in range(3):
            haut_.stroke(De.arc(x0, 0, 0.022 + 0.018 * k, 0, 360, 40), 0.0036, closed=True)
    base_ = cuir_gras(((52, 14, 13), (108, 32, 26)), 7, 0.4, 0.5)

    def estampe(d, u, v, on):
        def peint_(t):
            c, h = base_(t)
            m = d.read(u(t), v(t), 1.0) * on(t)
            c = L.mix(c, (198, 150, 66), m * (0.62 + 0.3 * bruit(t, 60, 2, 8)).clip(0, 1) * 0.85)
            return c, h - 0.0008 * m
        return peint_
    def soie(t):
        x, y, z = t.P.T
        a_ = np.where(np.abs(t.N[:, 1]) > 0.6, z, y)
        b_ = np.where(np.abs(t.N[:, 0]) > 0.6, z, x)
        u_, v_ = (b_ + a_) / 0.075, (b_ - a_) / 0.075
        fu, fv = np.abs(u_ - np.round(u_)), np.abs(v_ - np.round(v_))
        couture = np.minimum(fu, fv)
        c = L.mix((158, 136, 104), (226, 210, 178), np.clip(0.18 + 1.7 * couture + 0.18 * bruit(t, 26, 3, 9), 0, 1))
        c = L.mix(c, (122, 40, 34), L.step(0.085, 0.060, np.hypot(fu, fv)))
        return c * (1 - 0.35 * t.D)[:, None], (0.004 * couture).astype(F)
    talus = lambda t: (lambda c, h: (L.mix(c, (198, 150, 66), (L.step(0.0042, 0.0026, np.abs(np.abs(t.V - 0.062) - 0.040))) * 0.75), h))(*base_(t))
    e.fine = {'soie': 0.62, 'cuir_panneau': 1.35, 'cuir_dessus': 1.2}
    e.recipes = {'cuir_panneau': estampe(motif, lambda t: t.P[:, 0], lambda t: t.P[:, 1], lambda t: (np.abs(t.N[:, 2]) > 0.7).astype(F)),
                 'cuir_dessus': estampe(haut_, lambda t: t.P[:, 0], lambda t: t.P[:, 2] - zc, lambda t: (t.N[:, 1] > 0.7).astype(F)),
                 'cuir_talus': talus, 'cuir_sangle': cuir_gras(((44, 18, 14), (92, 44, 32)), 9, 0.5, 0.6), 'soie': soie,
                 'metal_laiton': metal('laiton', 24), 'metal_or': metal('or', 26), 'metal_noir': fer_noir(12, 0.05, 0.6, 0.5),
                 'rubis': lambda t: (L.mix((64, 4, 10), (196, 26, 34), np.clip(0.4 + 36 * (t.P[:, 1] - 0.022) + 0.3 * bruit(t, 90, 2, 5), 0, 1)), 0 * t.S)}


# --- 80.3 La malle du naufrage --------------------------------------------------------------

def naufrage(e):
    """Bordés de navire à la peinture usée, côtes de baleine en guise de cercles, poignées de cordage, serrure de bronze, bernacles et filet."""
    D, Fd, ev = 0.500, 0.290, 0.030                                         # ev : la caisse s'évase vers le haut
    bag = L.Kitbag()
    n = 3
    h = (HAUT - 0.045) / n
    for j in range(n):
        y = 0.045 + h * (j + 0.5)
        k = (y - 0.045) / (HAUT - 0.045) * ev
        for z, w in ((-Fd - k, -1), (Fd + k * 0.4, 1)):
            planche(bag, 'borde', (-D - k + 0.012, y, z), (D + k - 0.012, y, z), h / 2 - 0.0016, 0.0145, Z * w, biseau=0.006)
        for s in (-1, 1):
            planche(bag, 'borde', (s * (D + k), y, -Fd - k + 0.016), (s * (D + k), y, Fd + k * 0.4 - 0.016), h / 2 - 0.0016, 0.0145, X * s, biseau=0.006)
    for j in range(4):
        z = -Fd + 0.02 + (2 * Fd - 0.04) * (j + 0.5) / 4
        planche(bag, 'borde', (-D + 0.004, 0.055, z), (D - 0.004, 0.055, z), (Fd - 0.02) / 4 - 0.001, 0.010, Y)
    for x in (-0.33, 0.33):                                                 # deux patins
        planche(bag, 'borde', (x, 0.021, -Fd - 0.014), (x, 0.021, Fd + 0.014), 0.030, 0.021, Y, biseau=0.008)
    e.add('coffre', bag, 'bois', 30, sheets=('borde_bout',))
    zf = lambda y: -Fd - (y - 0.045) / (HAUT - 0.045) * ev - 0.0155
    bag = L.Kitbag()
    cotes = (-0.440, -0.225, 0.225, 0.440)
    for i, x in enumerate(cotes):                                           # les côtes de baleine, devant puis dessous
        K_ = 1 + (0.06 if x > 0 else 0)
        ys = np.array([HAUT - 0.004, 0.30, 0.18, 0.09, 0.040])
        pts = [(x * K_ * (1 + 0.02 * (y - 0.2)), y, zf(max(y, 0.045)) - 0.006) for y in ys] + [(x * K_, 0.016, -Fd + 0.030)]
        J.section(bag, 'os_cote', L.spline(pts, 12), np.interp(np.linspace(0, 1, 12), [0, 0.5, 1], [0.0225, 0.0200, 0.0130]), np.interp(np.linspace(0, 1, 12), [0, 0.5, 1], [0.0125, 0.0120, 0.0090]), (0, 0, -1), 8, power=2.6)
        pts = [(x * K_, y, Fd + (y - 0.045) / 0.355 * ev * 0.4 + 0.020) for y in (HAUT - 0.004, 0.22, 0.05)]
        J.section(bag, 'os_cote', L.spline(pts, 6), 0.0190, 0.0095, (0, 0, 1), 7, power=2.6)
    e.add('coffre', bag, 'cotes', 50)
    bag = L.Kitbag()
    for i, x in enumerate(cotes):
        K_ = 1 + (0.06 if x > 0 else 0)
        for y in (0.345, 0.105):
            rivet(bag, 'metal_bronze', (x * K_, y, zf(y) - 0.0185), -Z, 0.0088, 0.7, 8)
    for s in (-1, 1):                                                       # cornières de bronze
        for y in (0.330, 0.085):
            k = (y - 0.045) / 0.355 * ev
            xx, zz = D + k + 0.016, Fd + k + 0.017
            penture(bag, 'metal_bronze', [(s * (xx - 0.050), y, -zz - 0.002), (s * (xx - 0.004), y, -zz - 0.002), (s * (xx + 0.002), y, -zz + 0.004), (s * (xx + 0.002), y, -zz + 0.062)], [(0, 0, -1), (0.4 * s, 0, -1), (s, 0, -0.4), (s, 0, 0)], 0.0190, 0.005, 0, (0.20, 0.82), 0.0072)
        # la poignée : une corde passée dans deux taquets d'os
        c = np.array([s * (D + 0.034), 0.268, 0])
        for z in (-0.074, 0.074):
            O.lathe(bag, 'os_taquet', c + [0, 0, z], X * s, [(0.0240, -0.004), (0.0250, 0.006), (0.0190, 0.015), (0.0105, 0.017)], 12)
        L.tube(bag, 'corde', [c + [-s * 0.004, 0, -0.074], c + [s * 0.034, -0.010, -0.076], c + [s * 0.052, -0.046, -0.050], c + [s * 0.056, -0.062, 0], c + [s * 0.052, -0.046, 0.050], c + [s * 0.034, -0.010, 0.076], c + [-s * 0.004, 0, 0.074]], 0.0125, 8, n=20, ref=K.CORD)
        for z in (-0.024, -0.012, 0.0, 0.012, 0.024):
            K.closed_tube(bag, 'corde', [c + [s * 0.0555, -0.0612, z] + (X * math.cos(b) + Y * math.sin(b)) * 0.0155 for b in np.linspace(0, math.tau, 10, endpoint=False)], 0.0062, 5, None, ref=K.CORD)
    # la serrure : une coquille de bronze
    zl = zf(0.30)
    O.lathe(bag, 'metal_bronze', (0, 0.292, zl + 0.004), -Z, [(0.0004, 0.0), (0.0600, 0.0), (0.0620, 0.004), (0.0580, 0.010), (0.0420, 0.012), (0.0004, 0.012)], 22)
    e.add('coffre', bag, 'garniture', 40)
    r_ = np.random.default_rng(5)
    bag = L.Kitbag()
    for x0, y0, m in ((-0.350, 0.085, 11), (0.300, 0.075, 7)):              # des bernacles au bas de la caisse
        for k in range(m):
            x, y = x0 + r_.normal(0, 0.040), y0 + abs(r_.normal(0, 0.030)) - 0.018
            K.barnacle(bag, 'bernacle', (x, y, zf(y) + 0.002), L.unit(np.array([r_.normal(0, 0.15), 0.1, -1])), r_.uniform(0.0105, 0.0200), int(r_.integers(1, 99)))
    for k in range(6):
        z, y = -0.21 + r_.normal(0, 0.03), 0.075 + abs(r_.normal(0, 0.022))
        K.barnacle(bag, 'bernacle', (D + 0.017, y, z), X, r_.uniform(0.0110, 0.0190), int(r_.integers(1, 99)))
    e.add('coffre', bag, 'bernacles', 50)
    bag = L.Kitbag()
    etoile(bag, 'etoile_mer', (0.360, 0.255, zf(0.255) - 0.001), -Z, 0.060, Y, 0.5, 3)
    for k, (x, l) in enumerate(((-0.395, 0.17), (-0.372, 0.13), (0.268, 0.12))):   # varech
        pan(bag, 'algue', [(x, 0.120 + l * 0.6, zf(0.2) - 0.004), (x + 0.012, 0.120 + l * 0.2, zf(0.13) - 0.012), (x - 0.006, 0.090, zf(0.09) - 0.016), (x + 0.010, 0.040, zf(0.05) - 0.022), (x + 0.004, 0.008, zf(0.045) - 0.046)], -Z, 0.0135, 30 + k, 0.006, 14, 5, 0.0026)
    e.add('coffre', bag, 'varech', 60)

    # --- le couvercle : sept bordés en dos d'âne, les côtes par-dessus
    prof = voute(0.175, 0.012, -2 * GOND[2] - 0.018, 30, 0.0)
    prof = (prof[0] + [0, 0.012], prof[1])
    X_ = D + ev + 0.012
    bag = L.Kitbag()
    douves(bag, 'borde', prof, 7, X_, 0.0135)
    for s in (-1, 1):
        joue(bag, 'borde_joue', prof, X_ - 0.030, s, 0.014, 0.0)
    e.add('couvercle', bag, 'bois', 30, sheets=('borde_bout', 'borde_joue'))
    bag = L.Kitbag()
    P_, N_ = prof
    for i, x in enumerate(cotes):
        K_ = 1 + (0.06 if x > 0 else 0)
        pts = [(x * K_, y + n_[1] * 0.0195, z + n_[0] * 0.0195) for (z, y), n_ in zip(P_, N_)]
        pts = [(x * K_, -0.004, P_[0][0] - 0.026)] + pts[1:-1]
        nor = [(0, 0, -1)] + [(0, n_[1], n_[0]) for n_ in N_[1:-1]]
        m = len(pts)
        J.section(bag, 'os_cote', pts[::2] + ([pts[-1]] if m % 2 == 0 else []), np.interp(np.linspace(0, 1, len(pts[::2]) + (m % 2 == 0)), [0, 0.45, 1], [0.0215, 0.0245, 0.0170]), 0.0125, Y, 8, power=2.6)
    e.add('couvercle', bag, 'cotes', 50)
    bag = L.Kitbag()
    for i, x in enumerate(cotes):
        K_ = 1 + (0.06 if x > 0 else 0)
        for q in (3, 10, 19):
            (z, y), n_ = P_[q], N_[q]
            rivet(bag, 'metal_bronze', (x * K_, y + n_[1] * 0.0325, z + n_[0] * 0.0325), (0, n_[1], n_[0]), 0.0084, 0.7, 8)
    for x in (-0.30, 0.30):
        O.lathe(bag, 'metal_bronze', (x - 0.034, 0.002, 0.014), X, [(0.0004, 0), (0.0120, 0), (0.0120, 0.068), (0.0004, 0.068)], 9)
    # le moraillon : une coquille Saint-Jacques de bronze, tenue par une cheville d'os
    zz = P_[0][0] - 0.030
    n_c = 15
    R_ = np.linspace(-1, 1, n_c)
    G = []
    for q in (0.10, 0.35, 0.62, 0.86, 1.0):
        row = []
        for u in R_:
            a = u * 1.05
            r = 0.092 * q * (1 + (0.030 * math.cos(u * 7 * math.pi)) * q)
            row.append((math.sin(a) * r, 0.040 - math.cos(a) * r, zz - 0.006 - 0.020 * math.sin(math.pi * min(q * 0.85 + 0.10, 1)) * (1 - 0.5 * u * u) - 0.0045 * q * math.cos(u * 7 * math.pi)))
        G.append(row)
    G = np.array(G)
    bag.grid('metal_coquille', np.concatenate([G, G[:, ::-1] + [0, 0, 0.007]], 1), np.array([0.10, 0.35, 0.62, 0.86, 1.0]), np.concatenate([(R_ + 1) / 2, (R_[::-1] + 1) / 2, [0.0]]), closed=True, caps=True)
    CP.box(bag, 'metal_bronze', (0, 0.046, zz - 0.006), (0.034, 0.014, 0.008), (-X, Y, -Z), 0.003)
    L.tube(bag, 'os_taquet', [(-0.050, -0.066, zz - 0.004), (0.0, -0.068, zz - 0.014), (0.054, -0.066, zz - 0.004)], [0.0060, 0.0082, 0.0055], 8, n=7)
    e.add('couvercle', bag, 'garniture', 44)
    # un bout de filet jeté sur le couvercle, son flotteur de verre
    bag = L.Kitbag()
    s_ = L.arc_length(np.column_stack([0 * P_[:, 0], P_]))
    sur = lambda x, q, o=0.0165: (lambda z, y, nz, ny: np.array([x, y + ny * o, z + nz * o]))(*[np.interp(q * s_[-1], s_, c_) for c_ in (P_[:, 0], P_[:, 1], N_[:, 0], N_[:, 1])])
    r2 = np.random.default_rng(8)
    ax, bx = -0.205, 0.205
    nx, nq = 6, 8
    jeu_ = {(i, j): (r2.uniform(-0.010, 0.010), r2.uniform(-0.012, 0.012)) for i in range(nx + 1) for j in range(nq + 1)}
    pt = lambda i, j: sur(ax + (bx - ax) * (i + 0.5 * (j % 2)) / (nx + 0.5) + jeu_[(i, j)][0], 0.13 + 0.62 * j / nq + jeu_[(i, j)][1])
    for j in range(nq):
        for i in range(nx + 1):
            for di in ((0, -1) if j % 2 == 0 else (0, 1)):
                if 0 <= i + di <= nx:
                    a_, b_ = pt(i, j), pt(i + di, j + 1)
                    m_ = (a_ + b_) / 2
                    L.tube(bag, 'corde_filet', [a_, m_ * [1, 1, 1] + L.unit(m_ - [m_[0], 0.0, -0.30]) * 0.0030, b_], 0.0030, 4, n=4, ref=K.CORD)
    for i in range(nx):
        L.tube(bag, 'corde_filet', [pt(i, 0), pt(i + 1, 0)], 0.0052, 5, n=3, ref=K.CORD)
    L.tube(bag, 'corde_filet', [pt(0, 0), sur(-0.150, 0.075, 0.034), sur(-0.120, 0.035, 0.050)], 0.0042, 5, n=8, ref=K.CORD)
    e.add('couvercle', bag, 'filet', 60)
    bag = L.Kitbag()
    boule = sur(-0.112, 0.045, 0.062)
    K.ball(bag, 'verre_flotteur', boule, 0.044, Y, 10, 16)
    for ax_ in (X, L.unit(Z + Y * 0.3), Y):
        a0, u0, w0 = O.basis(ax_)
        K.closed_tube(bag, 'corde_filet', [boule + (u0 * math.cos(b) + w0 * math.sin(b)) * 0.0455 for b in np.linspace(0, math.tau, 22, endpoint=False)], 0.0036, 5, a0, ref=K.CORD)
    e.add('couvercle', bag, 'flotteur', 60)

    vieux = veines(*FLOTTE, 11, 0.7, 0.5, 0.45)

    def borde(t):
        """Bois flotté gris, une vieille peinture vert de mer par plaques, le bas noirci par l'eau."""
        c, h = vieux(t)
        no = np.floor(t.P[:, 1] / 0.417 + 0.5)
        plaque = bruit(t, 11, 4, 12) + 0.6 * bruit(t, 48, 3, 13) + 0.45 * np.sin(no * 2.7)
        on = L.step(0.06, 0.20, plaque) * (1 - 0.85 * t.E)
        teinte = L.mix((38, 60, 58), (70, 94, 86), np.clip(0.5 + 0.8 * bruit(t, 26, 3, 14), 0, 1))
        c = L.mix(c, teinte, on * 0.90)
        return L.mix(c, (30, 34, 34), L.step(0.02, 0.12, plaque) * L.step(0.20, 0.10, plaque) * 0.35), h + 0.0006 * on
    e.recipes = {'borde': fil(borde, 0.10, 11), 'borde_joue': fil(borde, 0.10, 11), 'borde_bout': bout(np.asarray(FLOTTE[0]) * 0.8, np.asarray(FLOTTE[1]) * 0.9, 11),
                 'os_cote': os_vieux(7, 1, 0.4, 0.86), 'os_taquet': os_vieux(8, 1, 0.2, 0.86), 'metal_bronze': bronze(9, 0.30), 'metal_coquille': bronze(10, 0.24, 0.6),
                 'verre_flotteur': lambda t: (lambda q, m: (L.mix(L.mix((12, 48, 48), (54, 116, 108), np.clip(0.42 + 0.55 * q[:, 1] - 0.35 * q[:, 2] + 0.2 * m, 0, 1)), (226, 246, 240), L.step(0.34, 0.14, np.linalg.norm(q - np.array([-0.34, 0.62, -0.70], F), axis=1)) * 0.9), 0 * m))((t.P - boule.astype(F)) / 0.044, bruit(t, 30, 3, 15)),
                 'algue': lambda t: (L.mix((24, 28, 18), (70, 70, 36), np.clip(0.50 + 0.6 * bruit(t, 34, 3, 49), 0, 1)), 0 * t.S),
                 'etoile_mer': lambda t: (L.mix((116, 48, 34), (190, 104, 70), np.clip(0.5 + 0.6 * bruit(t, 90, 3, 40), 0, 1)), 0.0008 * bruit(t, 160, 2, 41))}
    e.cord('corde', (92, 78, 54), (178, 156, 116))
    e.cord('corde_filet', (70, 66, 54), (146, 136, 110), 1.2, 5)
    e.swatches['bernacle'] = T.Swatch(M.barnacle_tile((188, 180, 160), (118, 110, 98), (66, 60, 56)), 0.05, 0.05, 1.0, unit=True, lie='across')


CHOIX = {'numero': 80, 'element': 'Le coffre', 'image': 2048, 'choix': {
    1: {'titre': 'Le coffre du jarl', 'texte': "chêne noirci, deux bêtes gravées, pentures à volutes, tête de loup, faîte à dragons", 'fait': jarl},
    2: {'titre': 'Le coffre du receveur', 'texte': "cuir rouge estampé et clouté, laiton crénelé, serrure en tour de garde, soie matelassée", 'fait': receveur},
    3: {'titre': 'La malle du naufrage', 'texte': "bordés de navire, côtes de baleine, poignées de corde, coquille de bronze, filet et bernacles", 'fait': naufrage}}}

_ferme = [['coffre', [0, 0, 0]], ['couvercle', [0, HAUT, FOND]]]
_ouvert = [['coffre', [0, 0, 0]], ['couvercle', [0, HAUT, FOND], [104, 0, 0]]]
VUES = {'jeu': {'meuble': 'chest', 'boite': [1.1, 0.6, 0.7], 'pose': 'debout', 'turn': [16, -26, 0], 'marge': 1.12}, 'groupe': [('r0_0', 0.5), ('r0_1', 0.5)], 'rangs': [
    (560, [{'pieces': _ferme, 'pose': 'debout', 'turn': [16, -26, 0], 'marge': 1.08}, {'pieces': _ouvert, 'pose': 'debout', 'turn': [22, 28, 0], 'marge': 1.08}])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
