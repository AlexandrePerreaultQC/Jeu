"""139. Le rituel de résurrection : ce qui sort de terre autour de celui qui prie, et sa lumière. Aucun symbole religieux.
python e139_rituel.py <dossier> [choix,…] [brouillon]

Le rituel est centré sur l'origine, à la place de celui qui le fait ; mêmes mesures que ritual_view.gd : le cercle a 2,30 m de rayon, l'onde va
à 8 m, la colonne monte à 160 m. Pièces communes aux trois :
    socle     ce qui descend sous terre, là où le sol est en pente
    cercle    ce qui est posé au sol, d'un seul tenant (il sort de terre en 1,6 s et y retourne)
    flamme    douze fois la même, une par douzième du temps : elles s'allument l'une après l'autre
    ame       les trois âmes dépensées, qui tournent autour de l'officiant
    dessin, trainee, colonne, onde, etincelle    des images de lumière : elles s'ajoutent au fond, sans ombre
    l'onde est faite à 5 m de rayon, à mi-course ; l'étincelle est un petit carré tourné vers la caméra."""
from atelier_divers import *  # noqa: F401,F403

R = 2.30                    # le grand cercle, comme aujourd'hui
R2 = R * 0.82
DOUZE = 12
BLANC = (1.0, 1.0, 1.0)


def dehors(a):
    return np.array((math.sin(a), 0.0, math.cos(a)))


def heure(k, dec=0.0):
    """L'angle du k-ième douzième, dans le sens des aiguilles d'une montre vu du ciel."""
    return -TAU * (k + dec) / DOUZE


def angles(m):
    """Cap, tangage et roulis d'une rotation (l'ordre de turn)."""
    b = math.asin(float(np.clip(-m[1, 2], -1, 1)))
    out = (math.degrees(math.atan2(m[0, 2], m[2, 2])), math.degrees(b), math.degrees(math.atan2(m[1, 0], m[1, 1])))
    assert np.abs(turn(*out) - m).max() < 1e-6, out
    return out


def socle(e, mat, r0, r1, bas=-0.30, tint=1.0):
    """Ce qui descend sous terre, pour un sol en pente : une pièce à part, qu'on ne voit que là où le terrain baisse."""
    b = e.partie('socle')
    jante(b, mat, [(r1 + 0.02, bas), (r1, 0.0)], 72, tint, ferme=False)
    if r0:
        jante(b, mat, [(r0, 0.0), (r0 - 0.02, bas)], 72, tint, ferme=False)


def lumiere(e, fam, forces=(0.85, 0.46, 0.20), graine=5, grains=84):
    """La colonne, l'onde et les étincelles : la même chose pour les trois, à la couleur de chacun."""
    colonne(e.legere('colonne'), fam, [(0.42, forces[0]), (1.15, forces[1]), (2.45, forces[2])])
    t = e.legere('trainee')                                                                    # trois filets montent des âmes et s'enroulent autour de la colonne
    for k in range(3):
        q = np.linspace(0, 1, 46)
        a = TAU * k / 3 + 0.62 + 7.4 * q ** 0.85
        r = 0.92 * (1 - q) ** 0.9 + 0.20
        p = np.stack([np.sin(a) * r, 1.52 + 7.6 * q ** 1.25, np.cos(a) * r], 1)
        haut_ = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
        filet(t, fam, p, 0.050 * (1 - q) ** 0.6 + 0.006, 0, 0.55 * step(0.0, 0.10, q) * (1 - q) ** 0.8, False, haut_)
        filet(t, fam, p, 0.340 * (1 - q) ** 0.5 + 0.020, 0, 0.42 * step(0.0, 0.16, q) * (1 - q) ** 0.9, False, haut_, 'halo%d' % fam)
    o = e.legere('onde')
    couronne_plate(o, 'onde%d' % fam, 3.10, 5.0, 0.09, 72, 1.0, 4)
    g = e.legere('etincelle')
    q = np.array(((-0.5, -0.5, 0), (0.5, -0.5, 0), (0.5, 0.5, 0), (-0.5, 0.5, 0)))
    g.add('etincelle%d' % fam, q, ((0, 1, 2), (0, 2, 3)), ((0, 1), (1, 1), (1, 0), (0, 0)), 1.0, np.broadcast_to(Z, (4, 3)))
    rng, places = np.random.default_rng(graine), []
    for k in range(grains):                                                                    # elles montent en spirale vers la colonne, comme dans le jeu
        vie = (k * 0.618) % 1
        a = TAU * ((k * 0.755) % 1) + 2.5 * vie
        r = R * (1.0 - 0.80 * vie) * rng.uniform(0.72, 1.08)
        places.append((dehors(a) * r + Y * (0.15 + vie * 6.6), (0, 0, 0), rng.uniform(0.09, 0.22) * (0.55 + 0.45 * math.sin(math.pi * vie))))
    e.semer('etincelle', places)


# --- 139.1 ----------------------------------------------------------------------------------------------------------

def serre(b, rng, tint=(1.0, 1.0, 1.0)):
    """Trois griffes de fer qui sortent d'une embase et se referment sur la flamme."""
    tournage(b, 'forge', [(0.128, 0.0), (0.132, 0.016), (0.112, 0.034), (0.074, 0.046), (0.060, 0.062), (0.074, 0.080), (0.080, 0.092), (0.0, 0.098)], (0, 0, 0), Y, 12, FER)
    for k in range(3):
        a = TAU * k / 3 + 0.5
        o = dehors(a)
        pts = spline([o * 0.050 + Y * 0.070, o * 0.120 + Y * 0.115, o * 0.168 + Y * 0.200, o * 0.150 + Y * 0.310, o * 0.082 + Y * 0.395, o * 0.052 + Y * 0.450], 13)
        tube(b, 'fer_nuit', pts, (0.028, 0.033, 0.025, 0.029, 0.021, 0.024, 0.016, 0.010, 0.0015), 6, tint=tint)
        for t, r in ((2, 0.036), (5, 0.033)):                                                    # les anneaux d'une patte d'oiseau
            anneau(b, 'argent_vieux', pts[t], unit(pts[t + 1] - pts[t - 1]), r - 0.004, 0.0056, 1.0, 10, 4)
        d = dehors(a + math.pi / 3)
        tube(b, 'fer_nuit', spline([d * 0.060 + Y * 0.045, d * 0.125 + Y * 0.045, d * 0.150 + Y * 0.012], 6), (0.018, 0.015, 0.002), 5, tint=tint)
    return b


def cercle_forge(b, r, large, epais, n=84, tint=1.0, mat='fer_nuit'):
    """Un cercle plat de fer, couché : ses arêtes abattues, un jonc d'argent au bord de chaque face."""
    c, h, r0, r1 = 0.012, epais / 2, r - large / 2, r + large / 2
    jante(b, mat, [(r1 - c, -h), (r1, -h + c), (r1, h - c), (r1 - c, h), (r0 + c, h), (r0, h - c), (r0, -h + c), (r0 + c, -h)], n, tint)
    for s in (-1, 1):
        for q in (r1 - c - 0.004, r0 + c + 0.004):
            anneau(b, 'argent_vieux', (0, s * h, 0), Y, q, 0.0120, (0.86, 0.87, 0.92), n, 5)
    return b


def deux_faces(b, deco):
    """Le même décor sur les deux faces d'un cercle couché."""
    b.merge(deco)
    return b.merge(deco, matrix=np.diag((1.0, -1.0, -1.0)))


def veilleurs(e):
    rng = e.rng
    c = e.partie('cercle')
    # l'anneau au sol : du fer noir, une tresse d'argent, un filet de lumière de chaque côté
    r0, r1, h = R - 0.150, R + 0.150, 0.062
    jante(c, 'fer_nuit', [(r1 + 0.014, 0.0), (r1 + 0.012, 0.022), (r1 - 0.020, h), (r0 + 0.020, h), (r0 - 0.012, 0.022), (r0 - 0.014, 0.0)], 96, 1.0, ferme=False)
    socle(e, 'fer_nuit', r0 - 0.014, r1 + 0.014)
    trait_rond(c, 1, 'tresse', R, 0.200, h + 0.0015, 120, 1.0, mat='orfevre1')
    for q in (r1 - 0.028, r0 + 0.028):
        anneau(c, 'argent_vieux', (0, h, 0), Y, q, 0.0110, (0.86, 0.87, 0.92), 96, 5)
    griffe = serre(Bag(), rng)
    for k in range(DOUZE):
        a = heure(k)
        c.merge(griffe, dehors(a) * R + Y * (h - 0.004), yaw=math.degrees(a) + 40 * (k % 3))
        m = heure(k, 0.5)
        o = dehors(m)
        if k % 4 == 1:                                                                          # trois corbeaux veillent, tournés vers la nuit
            p = o * R + Y * h
            tournage(c, 'forge', [(0.120, 0.0), (0.124, 0.014), (0.092, 0.032), (0.050, 0.052), (0.040, 0.090), (0.058, 0.118), (0.062, 0.132), (0.0, 0.138)], p, Y, 12, FER)
            for s in (-1, 1):
                w = np.cross(Y, o) * s
                tube(c, 'fer_nuit', spline([p + w * 0.055 + Y * 0.030, p + w * 0.150 + Y * 0.060, p + w * 0.215 + Y * 0.022, p + w * 0.255 + Y * 0.052], 9), (0.020, 0.017, 0.013, 0.002), 5)
            tw = unit(o + np.cross(Y, o) * (0.55 if k == 1 else -0.45))
            sculpture(c, 'corbeau', 'forge', p + Y * 0.128, unit(tw + Y * 0.10), Y, 0.84, (0.80, 0.81, 0.86), 1700, creux=0.50)
        else:
            cabochon(c, 'saphir', o * R + Y * (h + 0.004), Y, 0.040, 0.62, 1.0, 1.0, 12, 4, haut_=o, serti=('argent_vieux', (0.86, 0.87, 0.92), 0.34), griffes=4)
            for s in (-1, 1):
                rivet(c, dehors(m + s * 0.050) * R + Y * (h + 0.002), Y, 0.016, 'forge', FER_CLAIR, 0.7, 7)
        c.lights.append([*(dehors(heure(k)) * R + Y * 0.45), '8fc4ff', 3.0, 0.42])
        c.halos.append([*(dehors(heure(k)) * R + Y * 0.42), '8fc4ff', 0.62])

    f = e.partie('flamme')
    ame_en_feu(f, 1, (0, 0, 0), 0.54, 0.088, 0)
    e.semer('flamme', [(dehors(heure(k)) * R + Y * (h + 0.090), (37 * k % 360, 0, 0), (1.0, 0.90, 1.08, 0.95)[k % 4]) for k in range(DOUZE)])

    # la sphère : trois cercles l'un dans l'autre, chacun porté par le précédent
    C = np.array((0, 2.06, 0))
    debout = turn(0, 90, 0)
    m1 = turn(24)
    m2 = m1 @ turn(0, 48, 0)
    m3 = m2 @ turn(118)
    a1 = e.partie('anneau_1')
    b = Bag()
    cercle_forge(b, 1.900, 0.190, 0.076)
    signes = Bag()
    signes_ronds(signes, 'vif1', '.'.join(['ostyz', 'tsozy', 'yotsz'] * 4) + '.', 1.900, 0.104, 0.0155, 0.0395, 1.0)
    deux_faces(b, signes)
    for q in range(8):                                                                          # des brides rivetées, comme sur une roue de char
        if q % 2 == 0:
            continue
        w = heure(q * 1.5)
        for s in (-1, 1):
            o, t = dehors(w), np.cross(Y, dehors(w))
            bande(b, 'forge', [o * (1.900 + z_) + Y * s * 0.0400 for z_ in (-0.100, 0.100)], Y * s, 0.080, 0.008, FER)
            for z_ in (-0.060, 0.060):
                for u_ in (-0.024, 0.024):
                    rivet(b, o * (1.900 + z_) + t * u_ + Y * s * 0.0470, Y * s, 0.0100, 'argent_vieux', 1.0, 0.6, 6)
    for s in (-1, 1):                                                                           # les tourillons, à gauche et à droite
        tournage(b, 'forge', [(0.030, 1.700), (0.034, 1.720), (0.058, 1.760), (0.060, 1.800)], (0, 0, 0), X * s, 12, FER)
        tournage(b, 'forge', [(0.062, 1.985), (0.068, 2.000), (0.052, 2.028), (0.070, 2.050), (0.052, 2.078), (0.020, 2.100), (0.0, 2.150)], (0, 0, 0), X * s, 12, FER)
    # en haut une pointe forgée, en bas son contrepoids
    tournage(b, 'forge', [(0.062, 1.985), (0.072, 2.000), (0.050, 2.026), (0.074, 2.052), (0.074, 2.072), (0.040, 2.100), (0.026, 2.130), (0.036, 2.160), (0.024, 2.190), (0.0, 2.360)], (0, 0, 0), -Z, 12, FER)
    for s in (-1, 1):
        for q, (long_, ouvre) in enumerate(((0.30, 0.36), (0.20, 0.62))):
            tube(b, 'fer_nuit', spline([(s * 0.03, 0, -2.04), (s * (0.05 + ouvre * 0.20), 0, -2.04 - long_ * 0.42), (s * ouvre * 0.44, 0, -2.04 - long_ * 0.74), (s * ouvre * 0.40, 0, -2.04 - long_)], 8), (0.017, 0.015, 0.011, 0.002), 5)
    a1.merge(b, matrix=debout)
    for s in (-1, 1):                                                                           # des plumes pendues aux tourillons
        p = np.array((s * 2.050, -0.050, 0.0))
        chaine_le_long(a1, [p, p - Y * 0.17], 0.060, 0.0070, 'argent_vieux', 1.0)
        for q in range(3):
            plume_d_acier(a1, p + (0.012 * (q - 1), -0.175, 0.010 * (q - 1)), unit((0.16 * (q - 1), -1, 0.05 * (q - 1))), unit((0.3 * (q - 1), 0, 1.0)), (0.46, 0.58, 0.42)[q], 0.115, rng, 0.05, 0.02, (1, -1, -1)[q], 2, (0.42, 0.44, 0.56), 0.0050, 9, 0.05)
    e.semer('anneau_1', [(C, angles(m1), 1.0)])

    a2 = e.partie('anneau_2')
    b = Bag()
    cercle_forge(b, 1.620, 0.140, 0.060)
    noeuds = Bag()
    trait_rond(noeuds, 1, 'tresse', 1.620, 0.100, 0.0312, 108, 1.0, mat='orfevre1')
    deux_faces(b, noeuds)
    for s in (-1, 1):
        tournage(b, 'forge', [(0.058, 1.672), (0.062, 1.690), (0.044, 1.712), (0.0, 1.716)], (0, 0, 0), X * s, 12, FER)
        tournage(b, 'forge', [(0.024, 1.470), (0.028, 1.490), (0.048, 1.520), (0.050, 1.552)], (0, 0, 0), Z * s, 10, FER)
    a2.merge(b, matrix=debout)
    e.semer('anneau_2', [(C, angles(m2), 1.0)])

    a3 = e.partie('anneau_3')
    b = Bag()
    barre_torse(b, 'fer_nuit', 1.420, 0.0, 0.036, 30, (1.0, 1.0, 1.0), 180)
    for k in range(9):
        o = dehors(TAU * (k + 0.5) / 9)
        tournage(b, 'argent_vieux', [(0.044, -0.030), (0.048, -0.014), (0.048, 0.014), (0.044, 0.030)], o * 1.420, np.cross(Y, o), 10, (0.90, 0.91, 0.96))
        tube(b, 'fer_nuit', [o * 1.44, o * 1.475 + np.cross(Y, o) * 0.012, o * 1.515 + np.cross(Y, o) * 0.036], (0.017, 0.012, 0.001), 5)
    for s in (-1, 1):
        tournage(b, 'forge', [(0.046, 1.436), (0.050, 1.450), (0.030, 1.468), (0.0, 1.472)], (0, 0, 0), Z * s, 10, FER)
    a3.merge(b, matrix=debout)
    e.semer('anneau_3', [(C, angles(m3), 1.0)])

    # les trois âmes : le jeton du jeu, sa flamme dans deux cercles
    j = e.partie('ame')
    ame_en_feu(j, 1, (0, -0.115, 0), 0.250, 0.050, 20)
    for q, (r_, m_) in enumerate(((0.190, turn(30, 90, 0)), (0.158, turn(-48, 90, 14)))):
        b = Bag()
        ruban_rond(b, 'fer_nuit', [(r_ + 0.013, -0.010), (r_ + 0.013, 0.010), (r_ - 0.013, 0.010), (r_ - 0.013, -0.010), (r_ + 0.013, -0.010)], 32, 1.0)
        for y_ in (-0.0095, 0.0095):
            anneau(b, 'argent_vieux', (0, y_, 0), Y, r_, 0.0050, 1.0, 32, 4)
        j.merge(b, matrix=m_)
    e.semer('ame', [(dehors(TAU * k / 3 + 0.62) * 0.92 + Y * (1.50, 1.72, 1.36)[k], (120 * k + 20, 0, 0), 1.0) for k in range(3)])
    for k in range(3):
        c.halos.append([*(dehors(TAU * k / 3 + 0.62) * 0.92 + Y * (1.50, 1.72, 1.36)[k]), '9fd0ff', 0.50])

    # la lumière
    d = e.legere('dessin')
    disque(d, 'halo1', 3.6, 0.05, 40, tint=0.80)
    for r_, w_, t_ in ((r1 + 0.075, 0.070, 0.75), (r0 - 0.075, 0.070, 0.75), (R2 - 0.100, 0.055, 0.85), (0.700, 0.055, 0.80)):
        filet(d, 1, rond(r_, 96), w_, 0.075, t_)
    P, k_ = noue(lambda t: ((1.245 + 0.330 * np.cos(4.5 * t)) * np.sin(t), (1.245 + 0.330 * np.cos(4.5 * t)) * np.cos(t)), 360, 2, 0.085, 0.05)
    filet(d, 1, P, 0.075, 0.078, 0.95 * k_)
    P, k_ = noue(lambda t: ((1.245 - 0.330 * np.cos(4.5 * t)) * np.sin(t), (1.245 - 0.330 * np.cos(4.5 * t)) * np.cos(t)), 360, 2, 0.085, 0.05)
    filet(d, 1, P, 0.040, 0.077, 0.55 * k_)
    signes_ronds(d, 'vif1', '.'.join(['ostyz'] * 3) + '.', 0.835, 0.130, 0.018, 0.079, 1.0)
    lumiere(e, 1)
    c.lights.append([0, 2.4, 0, 'a9d2ff', 9.0, 1.5])
    e.pose, e.force, e.moins = True, 0.66, 0.30


# --- 139.2 ----------------------------------------------------------------------------------------------------------

LAQUE = np.array((0.62, 0.120, 0.105))
OR_DOUX = (0.94, 0.92, 0.90)


def secteur(b, mat, r0, r1, a0, a1, y, tint, rng, n=7):
    """Une dalle en part de couronne, vue de dessus."""
    a = np.linspace(a0, a1, n)
    r = np.array((r1, r0))
    P = np.stack([np.sin(a)[:, None] * r, np.full((n, 2), y), np.cos(a)[:, None] * r], -1)
    w = rng.uniform(0, TAU)
    uv = P[..., (0, 2)] @ np.array(((math.cos(w), -math.sin(w)), (math.sin(w), math.cos(w)))) / np.asarray(TILE[mat]) + rng.random(2)
    return grid(b, mat, P, uv, np.broadcast_to(teinte(tint), P.shape), np.broadcast_to(Y, P.shape), a1 > a0)


def rayon_de_soleil(b, a, r0, r1, large, y, tint=1.0, onde=0.0, mat='or_ancien', n=9):
    """Un rayon d'or incrusté : droit, ou qui ondule comme une flamme ; son arête au milieu."""
    t = np.linspace(0, 1, n)
    r = r0 + (r1 - r0) * t
    w = large / 2 * (1 - t) ** 0.75 * (1 if not onde else 0.9 + 0.1 * np.cos(9 * t)) + 0.0006
    d = onde * np.sin(TAU * 1.15 * t) * (0.3 + 0.7 * t)
    o, s = dehors(a), np.cross(Y, dehors(a))
    P = np.stack([o * r[:, None] + s * (d + g * w)[:, None] + Y * (y + (0.012 if g == 0 else 0.0) * (1 - t))[:, None] for g in (1, 0, -1)], 1)
    N_ = np.stack([np.broadcast_to(unit(Y + g * 0.7 * s), (n, 3)) for g in (1, 0, -1)], 1)
    P2, N2 = np.concatenate([P[:, :2], P[:, 1:]], 0), None
    for q, g in ((slice(0, 2), 1), (slice(1, 3), -1)):                                       # deux pans, l'arête vive
        grid(b, mat, P[:, q], P[:, q][..., (0, 2)] / np.asarray(TILE[mat]), np.broadcast_to(teinte(tint), P[:, q].shape), np.broadcast_to(unit(Y + g * 0.20 * s), P[:, q].shape), np.cross(P[1, q][0] - P[0, q][0], P[0, q][1] - P[0, q][0])[1] > 0)
    return b


def feuille(b, at, sens, plat, long, large, mat='or_ancien', tint=1.0, epais=0.012):
    """Une feuille d'orfèvre, pointue, sa nervure au milieu."""
    c = np.array([(0, 0.10), (0.18, 0.42), (0.40, 0.50), (0.68, 0.32), (1.0, 0.0), (0.68, -0.32), (0.40, -0.50), (0.18, -0.42), (0, -0.10)]) * (long, large)
    return lame(b, c, at, sens, np.cross(unit(plat), unit(sens)), epais, 0.42, tint, 1.0, mat)


def volute(b, at, sens, monte, r, tours=1.4, gros=0.012, mat='or_ancien', tint=1.0, n=16, cotes=5):
    """Une volute : part de « at » vers « sens », s'enroule du côté de « monte »."""
    d, u = unit(sens), unit(np.asarray(monte, float) - unit(sens) * np.dot(monte, unit(sens)))
    a = np.linspace(0, tours * TAU, n)
    q = r * (1 - 0.86 * a / a[-1])
    c = np.asarray(at, float) + u * r
    p = c + np.sin(a)[:, None] * q[:, None] * d - np.cos(a)[:, None] * q[:, None] * u
    tube(b, mat, p, (gros, gros * 0.9, gros * 0.6), cotes, up=np.broadcast_to(np.cross(d, u), p.shape), tint=tint, caps=False)
    return boule(b, mat, p[-1], gros * 1.25, tint, 7, 5)


def lampe_d_or(rng):
    """Un pied tourné, un bulbe de laque rouge, une corolle : la flamme se pose à 0,43 m."""
    b = Bag()
    tournage(b, 'or_ancien', [(0.100, 0.0), (0.106, 0.012), (0.092, 0.028), (0.050, 0.044), (0.034, 0.066), (0.044, 0.084), (0.030, 0.100)], (0, 0, 0), Y, 14, 1.0)
    tournage(b, 'lisse', [(0.030, 0.098), (0.058, 0.130), (0.062, 0.160), (0.046, 0.210), (0.026, 0.262)], (0, 0, 0), Y, 12, LAQUE)
    for k in range(6):                                                                        # des fils d'or courent sur la laque
        a = TAU * k / 6
        tube(b, 'or_ancien', [dehors(a) * r_ + Y * y_ for r_, y_ in ((0.031, 0.100), (0.060, 0.132), (0.064, 0.160), (0.048, 0.210), (0.028, 0.262))], 0.0042, 4, tint=1.0, caps=False)
    tournage(b, 'or_ancien', [(0.030, 0.256), (0.046, 0.268), (0.046, 0.280), (0.024, 0.296), (0.022, 0.320), (0.040, 0.340), (0.078, 0.368), (0.092, 0.402), (0.086, 0.410), (0.060, 0.392), (0.0, 0.386)], (0, 0, 0), Y, 14, 1.0)
    for k in range(7):
        a = TAU * (k + 0.5) / 7
        o = dehors(a)
        feuille(b, o * 0.062 + Y * 0.352, unit(Y * 1.0 + o * 0.62), unit(o - Y * 0.62), 0.128, 0.076, tint=1.0, epais=0.009)
    return b


def lanterne_tour(rng):
    """Un petit donjon d'or : huit colonnettes, une galerie crénelée, une flèche de laque rouge. La flamme se pose à 0,115 m."""
    b = Bag()
    tournage(b, 'marbre', [(0.156, 0.0), (0.156, 0.046), (0.136, 0.060)], (0, 0, 0), Y, 8, (0.68, 0.64, 0.58), facettes=True)
    tournage(b, 'or_ancien', [(0.140, 0.056), (0.148, 0.070), (0.134, 0.088), (0.118, 0.098), (0.118, 0.106), (0.0, 0.110)], (0, 0, 0), Y, 16, 1.0)
    n = 8
    for k in range(n):
        a, a2 = TAU * k / n, TAU * (k + 1) / n
        o, o2 = dehors(a), dehors(a2)
        tournage(b, 'or_ancien', [(0.0155, 0.0), (0.0155, 0.012), (0.0085, 0.022), (0.0075, 0.300), (0.0145, 0.316), (0.0155, 0.330)], o * 0.108 + Y * 0.104, Y, 6, 1.0)
        tip = unit(o + o2) * 0.108 * 0.95 + Y * 0.500                                             # un arc brisé entre deux colonnettes
        for p in (o, o2):
            tube(b, 'or_ancien', [p * 0.108 + Y * 0.432, p * 0.108 * 0.90 + tip * 0.10 + Y * (0.432 * 0.0) + Y * 0.0 + (Y * 0.475 - Y * (tip[1] * 0.10)), tip], 0.0062, 4, tint=1.0, caps=False)
    tournage(b, 'or_ancien', [(0.100, 0.470), (0.118, 0.480), (0.148, 0.512), (0.150, 0.532), (0.134, 0.532), (0.130, 0.520), (0.0, 0.520)], (0, 0, 0), Y, 16, 1.0)
    for k in range(10):
        a = TAU * (k + 0.5) / 10
        block(b, 'or_ancien', dehors(a) * 0.140 + Y * 0.552, (0.046, 0.046, 0.020), 1.0, turn(math.degrees(a)), 0.003)
    tournage(b, 'lisse', [(0.122, 0.520), (0.106, 0.590), (0.066, 0.720), (0.028, 0.870), (0.010, 0.960)], (0, 0, 0), Y, 8, LAQUE, facettes=True)
    for k in range(8):
        o = dehors(TAU * k / 8)
        tube(b, 'or_ancien', [o * r_ + Y * y_ for r_, y_ in ((0.124, 0.520), (0.108, 0.590), (0.068, 0.720), (0.030, 0.870), (0.011, 0.960))], 0.0052, 4, tint=1.0, caps=False)
    tournage(b, 'or_ancien', [(0.012, 0.950), (0.026, 0.968), (0.010, 0.986), (0.022, 1.010), (0.014, 1.030), (0.0, 1.080)], (0, 0, 0), Y, 10, 1.0)
    return b


def horloge(e):
    rng = e.rng
    c = e.partie('cercle')
    y = 0.056
    # le cadran : deux moulures d'or, douze dalles de marbre, une piste de minutes, une guirlande
    ruban_rond(c, 'or_ancien', [(2.476, 0.0), (2.480, 0.020), (2.462, 0.036), (2.470, 0.054), (2.452, 0.074), (2.420, 0.078), (2.404, 0.066), (2.400, y)], 96, 1.0)
    ruban_rond(c, 'or_ancien', [(1.946, y), (1.940, 0.070), (1.918, 0.072), (1.908, 0.060)], 96, 1.0)
    ruban_rond(c, 'or_ancien', [(1.838, 0.060), (1.826, 0.074), (1.796, 0.070), (1.780, 0.050), (1.784, 0.022), (1.772, 0.0)], 96, 1.0)
    trait_rond(c, 2, 'losanges', 2.350, 0.100, y + 0.0015, 120, 1.0, mat='orfevre2')
    ruban_rond(c, 'or_ancien', [(2.304, y), (2.298, 0.066), (2.286, 0.066), (2.280, y)], 96, 1.0)
    trait_rond(c, 2, 'pampre', 1.873, 0.076, 0.0615, 120, 1.0, mat='orfevre2')
    socle(e, 'marbre_noir', 1.772, 2.476)
    lampe, tour = lampe_d_or(rng), lanterne_tour(rng)
    places = []
    for k in range(DOUZE):
        a, m = heure(k), heure(k, 0.5)
        o, om = dehors(a), dehors(m)
        noir = k % 2 == 1
        secteur(c, 'marbre_noir' if noir else 'marbre', 1.944, 2.284, heure(k), heure(k + 1), y, 1.0 if noir else (0.70, 0.66, 0.60), rng)
        block(c, 'or_ancien', o * 2.114 + Y * (y + 0.004), (0.026, 0.016, 0.350), 1.0, turn(math.degrees(a)), 0.004)
        if noir:
            signe(c, 2, 'tour' if k % 4 == 1 else 'soleil', om * 2.114 + Y * y, Y, 0.300, om, (0.92, 0.58, 0.22))
        else:                                                                                  # une rosace d'or et de marbre noir, un rubis au coeur
            for q in range(8):
                w = TAU * q / 8
                d = math.cos(w) * om + math.sin(w) * np.cross(Y, om)
                feuille(c, om * 2.114 + d * 0.026 + Y * (y + 0.001), d, Y, 0.108 if q % 2 == 0 else 0.082, 0.040, 'or_ancien' if q % 2 == 0 else 'marbre_noir', 1.0, 0.010)
            cabochon(c, 'rubis', om * 2.114 + Y * (y + 0.004), Y, 0.026, 0.62, 1.0, 1.0, 10, 3, haut_=om, serti=('or_ancien', 1.0, 0.30))
        grand = k % 3 == 0
        c.merge(tour if grand else lampe, o * 2.114 + Y * (y + 0.002), yaw=math.degrees(a) + (22.5 if grand else 0))
        places.append((o * 2.114 + Y * (y + (0.112 if grand else 0.392)), (53 * k % 360, 0, 0), 0.94 if grand else 1.0))
        c.lights.append([*(o * 2.114 + Y * 0.55), 'ffb85a', 2.8, 0.42])
        c.halos.append([*(places[-1][0] + Y * 0.16), 'ffb45a', 0.56])
    for k in range(60):                                                                       # soixante clous : les minutes de ce cadran-là durent moins d'une seconde
        w = TAU * (k + 0.5) / 60
        if k % 5 != 4:
            rivet(c, dehors(w) * 2.435 + Y * 0.077, Y, 0.0125, 'or_ancien', 1.0, 0.7, 6)
    # sous les pieds de l'officiant, un soleil
    disque(c, 'marbre_noir', 0.800, 0.012, 48)
    ruban_rond(c, 'or_ancien', [(0.836, 0.0), (0.832, 0.018), (0.806, 0.024), (0.786, 0.018), (0.782, 0.010)], 72, 1.0)
    for k in range(16):
        rayon_de_soleil(c, TAU * (k + 0.5) / 16, 0.300, 0.760 if k % 2 == 0 else 0.640, 0.092 if k % 2 == 0 else 0.076, 0.0135, 1.0, 0.0 if k % 2 == 0 else 0.026)
    ruban_rond(c, 'or_ancien', [(0.312, 0.012), (0.306, 0.022), (0.280, 0.022), (0.274, 0.012)], 48, 1.0)

    f = e.partie('flamme')
    ame_en_feu(f, 2, (0, 0, 0), 0.340, 0.056, 0)
    e.semer('flamme', places)

    # l'aiguille : un tour en vingt-cinq secondes ; faite pointée sur la première heure
    g = e.partie('aiguille')
    ruban_rond(g, 'or_ancien', [(1.000, 0.040), (1.006, 0.052), (0.990, 0.069), (0.930, 0.069), (0.914, 0.052), (0.920, 0.040), (1.000, 0.040)], 72, 1.0)
    trait_rond(g, 2, 'perles', 0.960, 0.050, 0.0702, 90, 1.0, mat='orfevre2')
    h = 0.050
    poutre(g, 'or_ancien', (0, h, 0.985), (0, h, 1.640), 0.046, 0.018, Y, 1.0, 0.006)
    poutre(g, 'lisse', (0, h + 0.006, 1.010), (0, h + 0.006, 1.600), 0.026, 0.018, Y, LAQUE, 0.005)
    for s in (-1, 1):
        volute(g, (s * 0.024, h, 1.030), Z, X * s, 0.078, 1.25, 0.0125)
        feuille(g, (s * 0.020, h, 1.250), unit((s * 0.62, 0, 1.0)), Y, 0.170, 0.062)
        volute(g, (s * 0.020, h, 1.500), -Z, X * s, 0.046, 1.15, 0.0090)
    pointe = np.array([(0.0, 0.10), (0.16, 0.30), (0.30, 0.50), (0.44, 0.34), (0.56, 0.20), (0.72, 0.13), (1.0, 0.0), (0.72, -0.13), (0.56, -0.20), (0.44, -0.34), (0.30, -0.50), (0.16, -0.30), (0.0, -0.10)])
    lame(g, pointe * (0.600, 0.330), (0, h, 1.545), Z, X, 0.020, 0.20, 1.0, 1.0, 'or_ancien')
    lame(g, pointe * (0.470, 0.230), (0, h + 0.006, 1.590), Z, X, 0.026, 0.30, LAQUE, 1.25, 'lisse')
    cabochon(g, 'rubis', (0, h + 0.016, 1.728), Y, 0.044, 0.50, 1.25, 1.0, 14, 4, haut_=Z, serti=('or_ancien', 1.0, 0.24), griffes=6)
    ico_ = 7                                                                                  # à l'autre bout, un petit soleil pour contrepoids
    poutre(g, 'or_ancien', (0, h, -0.985), (0, h, -1.180), 0.030, 0.020, Y, 1.0, 0.006)
    for q in range(ico_ * 2):
        w = TAU * q / (ico_ * 2)
        rayon_de_soleil_plat = np.array((math.sin(w), 0, math.cos(w)))
        feuille(g, np.array((0, h, -1.260)) + rayon_de_soleil_plat * 0.050, rayon_de_soleil_plat, Y, 0.085 if q % 2 else 0.060, 0.032, epais=0.012)
    cabochon(g, 'or_ancien', (0, h + 0.004, -1.260), Y, 0.060, 0.45, 1.0, 1.0, 14, 4, haut_=Z)
    e.pivot('aiguille', (0, 0, 0))

    # l'horlogerie : trois bras d'or portent les âmes sur leur orbite penchée
    p = Bag()
    jante(p, 'or_ancien', [(1.436, 0.046), (1.448, 0.062), (1.436, 0.090), (1.372, 0.090), (1.360, 0.062), (1.372, 0.046)], 84, 1.0)
    trait_rond(p, 2, 'rosettes', 1.404, 0.052, 0.0912, 108, 1.0, mat='orfevre2')
    A3 = [TAU * k / 3 + 0.62 for k in range(3)]
    H3 = (1.32, 1.78, 2.24)
    ro = 1.40
    plan = np.linalg.solve(np.array([[1.0, math.sin(a), math.cos(a)] for a in A3]), np.array(H3))
    haut_de = lambda a: plan[0] + plan[1] * np.sin(a) + plan[2] * np.cos(a)
    for a, H in zip(A3, H3):
        o, s = dehors(a), np.cross(Y, dehors(a))
        pts = [o * 1.404 + Y * 0.080, o * 1.560 + Y * 0.250, o * 1.730 + Y * (0.25 + 0.34 * (H - 0.4)), o * 1.700 + Y * (0.25 + 0.72 * (H - 0.4)), o * 1.500 + Y * (H - 0.215), o * ro + Y * (H - 0.150)]
        torse(p, 'or_ancien', pts, (0.050, 0.044, 0.038, 0.033, 0.027, 0.025), 4.2 * H / 1.7, 4, 0.36, 1.0, 40, 12)
        tournage(p, 'or_ancien', [(0.092, 0.086), (0.096, 0.104), (0.074, 0.124), (0.056, 0.150), (0.064, 0.166), (0.044, 0.184)], o * 1.404 + o * 0.030, unit(Y + o * 0.45), 14, 1.0)
        q = spline(pts, 40)
        for t, k_ in ((8, 1.0), (19, 0.86), (29, 0.70)):                                        # des feuilles et des volutes le long du bras
            d = unit(q[t + 1] - q[t - 1])
            n_ = unit(np.cross(d, s))
            boule(p, 'or_ancien', q[t], 0.050 * k_, 1.0, 12, 8, 0.72, d)
            for w in range(4):
                e_ = math.cos(TAU * w / 4 + 0.6) * s + math.sin(TAU * w / 4 + 0.6) * n_
                rivet(p, q[t] + e_ * 0.047 * k_, e_, 0.0125 * k_, 'rubis', 1.0, 0.9, 7)
            for w in (-1, 1):
                feuille(p, q[t] + d * 0.024, unit(d + n_ * w * 0.75), s, 0.190 * k_, 0.074 * k_)
                volute(p, q[t] + d * 0.030 + n_ * w * 0.022, unit(d + n_ * w * 0.25), n_ * w, 0.062 * k_, 1.2, 0.0100 * k_, n=13)
        at = o * ro + Y * H
        tournage(p, 'or_ancien', [(0.022, -0.170), (0.040, -0.156), (0.030, -0.144), (0.062, -0.130), (0.082, -0.112), (0.074, -0.108), (0.0, -0.118)], at, Y, 14, 1.0)
        for w in range(5):
            e_ = dehors(a + TAU * (w + 0.5) / 5)
            tube(p, 'or_ancien', [at + e_ * 0.062 - Y * 0.122, at + e_ * 0.122 - Y * 0.090, at + e_ * 0.146 - Y * 0.020, at + e_ * 0.128 + Y * 0.038], (0.0105, 0.0100, 0.0080, 0.0030), 5, 7, tint=1.0, caps=False)
    a = np.linspace(0, TAU, 109)
    for r0_, r1_, sens in ((ro + 0.010, ro + 0.010, 1), (ro - 0.010, ro - 0.010, -1)):              # l'anneau de l'orbite : un ruban d'or gradué, dehors et dedans
        w = a if sens > 0 else a[::-1]
        P = np.stack([np.stack([np.sin(w) * r0_, haut_de(w) + dy, np.cos(w) * r0_], 1) for dy in (0.034, -0.034)], 1)
        frise_sur(p, 2, 'perles', P, 1.0, mat='orfevre2')
    for dy, flip in ((0.034, 1), (-0.034, -1)):
        ring = np.stack([np.sin(a) * ro, haut_de(a) + dy, np.cos(a) * ro], 1)
        sweep(p, 'or_ancien', ring, round_section(6) * 0.0150, np.stack([np.sin(a), 0 * a, np.cos(a)], 1), 1.0, caps=False)
    leve = Y * 0.070                                                                           # le rail flotte au-dessus de l'aiguille : ils se croisent sans se toucher
    e.partie('orbite').merge(p, leve)
    e.pivot('orbite', (0, 0, 0))

    j = e.partie('ame')
    boule(j, 'ame2', (0, 0, 0), 0.112, 1.0, 18, 12)
    for q, m_ in enumerate((turn(0, 62, 0), turn(60, 62, 0), turn(120, 62, 0))):
        anneau(j, 'or_ancien', (0, 0, 0), m_ @ Y, 0.1145, 0.0050, 1.0, 26, 4)
    b = Bag()
    ruban_rond(b, 'or_ancien', [(0.188, -0.004), (0.188, 0.004), (0.152, 0.005), (0.152, -0.005), (0.188, -0.004)], 36, 1.0)
    j.merge(b, yaw=20, pitch=24)
    e.semer('ame', [(dehors(a_) * ro + Y * H + leve, (math.degrees(a_), 0, 0), 1.0) for a_, H in zip(A3, H3)])
    for a_, H in zip(A3, H3):
        c.halos.append([*(dehors(a_) * ro + Y * H), 'ffc266', 0.95])
        c.lights.append([*(dehors(a_) * (ro - 0.3) + Y * H), 'ffc266', 3.5, 0.6])

    # la lumière
    d = e.legere('dessin')
    disque(d, 'halo2', 3.6, 0.05, 40, tint=0.70)
    for r_, w_, t_ in ((2.560, 0.070, 0.75), (1.700, 0.060, 0.85), (1.060, 0.050, 0.70)):
        filet(d, 2, rond(r_, 96), w_, 0.080, t_)
    for k in range(24):
        o = dehors(TAU * k / 24)
        grand = k % 2 == 0
        t = np.linspace(0, 1, 7)
        filet(d, 2, np.stack([o[0] * (1.10 + (0.27 if grand else 0.16) * t), o[2] * (1.10 + (0.27 if grand else 0.16) * t)], 1), 0.066 * (1 - t) + 0.004, 0.078, 0.9, False)
    trait_rond(d, 2, 'arcs', 1.590, 0.190, 0.079, 120, 0.80)
    lumiere(e, 2)
    c.lights.append([0, 2.4, 0, 'ffd48a', 9.0, 1.5])
    e.pose, e.force, e.moins = True, 0.62, 0.34


# --- 139.3 ----------------------------------------------------------------------------------------------------------

VERT_BRONZE = (0.62, 0.72, 0.72)


def flotteur(b, r=0.092):
    """Un flotteur de verre de pêcheur dans son filet, une âme au fond ; pendu par l'origine."""
    y = -r * 2.05
    boule(b, 'vif3', (0, y, 0), r * 0.60, 1.0, 10, 7)
    boule(b, 'verre', (0, y, 0), r, (0.62, 0.92, 0.86), 16, 11)
    for ax in (X, unit((0.5, 0, 0.87)), unit((-0.5, 0, 0.87))):
        a = np.linspace(0, TAU, 21)
        p = np.stack([0 * a, np.cos(a), np.sin(a)], 1) * r * 1.03
        cord(b, p @ np.stack([ax, Y, np.cross(ax, Y)], 1).T + (0, y, 0), 0.0055, 4, 0.92)
    for h in (-0.42, 0.0, 0.42):
        a = np.linspace(0, TAU, 21)
        q = r * 1.035 * math.sqrt(1 - h * h)
        cord(b, np.stack([np.sin(a) * q, 0 * a + y + h * r, np.cos(a) * q], 1), 0.0055, 4, 0.92)
    cord(b, [(0, y + r, 0), (0, y * 0.4, 0), (0, 0, 0)], 0.0075, 5, 0.92)
    return boule(b, 'corde', (0, y + r * 1.08, 0), 0.018, 0.9, 7, 4)


def berceau(e):
    rng = e.rng
    c = e.partie('cercle')
    places = []
    os_ = np.asarray(IVOIRE)
    pieds = []
    for k in range(DOUZE):
        a = heure(k)
        o, s = dehors(a), np.cross(Y, dehors(a))
        H = 2.36 if k % 2 == 0 else 1.78
        H *= rng.uniform(0.97, 1.03)
        lean = s * rng.uniform(-0.05, 0.05)
        pts = [o * 2.18 - Y * 0.02, o * 2.33 + Y * 0.16 * H, o * 2.50 + Y * 0.38 * H + lean * 0.5, o * 2.44 + Y * 0.62 * H + lean, o * 2.12 + Y * 0.86 * H + lean, o * 1.68 + Y * 0.985 * H + lean, o * 1.38 + Y * 0.965 * H + lean]
        q = spline(pts, 26)
        t = np.linspace(0, 1, 26)
        base = np.array((0.850, 0.825, 0.765)) * rng.uniform(0.92, 1.06)
        col = np.stack([mix(np.array((0.50, 0.50, 0.41)), base, step(0.0, 0.30, u)) * (1.0 - 0.16 * step(0.70, 1.0, u)) for u in t])
        tube(c, 'os', q, (0.108, 0.082, 0.072, 0.066, 0.058, 0.044, 0.018), 10, flat=0.60, up=s, tint=np.clip(col, 0, 1), rng=rng, bump=0.05, seed=int(rng.integers(999)))
        gros = np.interp(t, np.linspace(0, 1, 7), (0.108, 0.082, 0.072, 0.066, 0.058, 0.044, 0.018))
        for i, large in ((4, 0.110), (13, 0.070)):                                              # des tours de corde
            ligature(c, q[i], unit(q[i + 1] - q[i - 1]), float(gros[i]) - 0.004, large, 0.0125, 0.92)
        manchon(c, 3, ('vagues', 'poissons', 'ecailles')[k % 3], 'gravure3', q, gros, 8, 10, 10, 0.60, s, 0.0040, (0.86, 0.82, 0.74))      # une bande gravée à la pointe
        d = unit(q[5] - q[3])
        n_ = unit(np.cross(s, d))
        (coquille if k % 2 else etoile)(c, q[4] + n_ * 0.098 if k % 2 else q[4] + n_ * 0.092, *((n_, 0.135, Y, (1.0, 0.90, 0.82)) if k % 2 else (0.085, 20 * k, n_, (0.66, 0.42, 0.31))))
        # au bout, un anneau de bronze et son flotteur
        d = unit(q[-2] - q[-4])
        tournage(c, 'laiton', [(0.034, -0.020), (0.040, -0.014), (0.040, 0.012), (0.034, 0.018)], q[-3], d, 10, VERT_BRONZE)
        anneau(c, 'laiton', q[-3] - Y * 0.050, s, 0.022, 0.0060, VERT_BRONZE, 12, 5)
        places.append((q[-3] - Y * 0.068, (30 * k, 0, 0), 1.0 if k % 2 == 0 else 0.92))
        c.halos.append([*(q[-3] - Y * 0.26), '7ff0d0', 0.72])
        c.lights.append([*(q[-3] - Y * 0.26), '7ff0d0', 3.0, 0.42])
        pieds.append(q)
    # une échine couchée en rond : une vertèbre au pied de chaque côte, une autre entre deux
    for k in range(24):
        a = heure(k * 0.5)
        o, s = dehors(a), np.cross(Y, dehors(a))
        gros = 0.46 if k % 2 == 0 else 0.40
        sculpture(c, 'dorsale' if k % 2 else 'vertebre', 'os', o * 2.26 + Y * (0.062 if k % 2 else 0.050), unit(s + Y * rng.uniform(-0.04, 0.04)), unit(Y + o * (0.30 if k % 2 == 0 else 0.04)), gros, np.array((0.800, 0.775, 0.710)) * rng.uniform(0.90, 1.08), 640, creux=0.36)
    for s_, r_ in ((1, 2.47), (-1, 2.06)):                                                     # deux grosses cordes tiennent le rond
        a = np.linspace(0, TAU, 97)
        cord(c, np.stack([np.sin(a) * (r_ + 0.018 * np.sin(12 * a)), 0.030 + 0 * a, np.cos(a) * (r_ + 0.018 * np.sin(12 * a))], 1), 0.026, 6, 0.90)
    # d'une côte à l'autre, une guirlande : coquilles, perles de verre
    for k in range(DOUZE):
        p, q = pieds[k][13], pieds[(k + 1) % DOUZE][13]
        t = np.linspace(0, 1, 11)
        g = p + (q - p) * t[:, None] - Y * (0.30 * 4 * t * (1 - t))[:, None]
        cord(c, g, 0.0100, 5, 0.90)
        o = unit((p + q) / 2 * (1, 0, 1))
        for i, sorte in ((2, 0), (3, 1), (5, 2), (7, 1), (8, 0)):
            if sorte == 2:
                cord(c, [g[i], g[i] - Y * 0.050], 0.0060, 4, 0.9)
                coquille(c, g[i] - Y * 0.110, o, 0.120, Y, (1.0, 0.92, 0.86))
            elif sorte == 1:
                boule(c, 'verre_mer', g[i] - Y * 0.034, 0.032, 1.0, 9, 6)
            else:
                boule(c, 'nacre', g[i] - Y * 0.026, 0.022, (0.86, 0.835, 0.80), 8, 5)
    # au sol, trois bras de coquilles, d'étoiles et de verre roulé s'enroulent jusqu'à l'officiant
    for bras in range(3):
        for i in range(13):
            t = i / 12
            r_ = 1.86 * math.exp(-1.02 * t)
            a = heure(0) + TAU * bras / 3 + 2.7 * t
            at = dehors(a) * r_ + Y * 0.012
            k_ = 1.15 - 0.55 * t
            if i % 4 == 0:
                coquille(c, at + Y * 0.004, unit(Y + dehors(a) * 0.25), 0.150 * k_, dehors(a), (1.0, 0.90, 0.82))
            elif i % 4 == 2:
                etoile(c, at, 0.090 * k_, 37 * i, Y, (0.70, 0.44, 0.32)) if i % 8 == 2 else coquille(c, at + Y * 0.004, unit(Y - dehors(a) * 0.2), 0.110 * k_, -dehors(a), (0.94, 0.86, 0.90))
            else:
                boulder(c, at, (0.085 * k_, 0.050 * k_, 0.070 * k_), int(rng.integers(999)), 1, 'verre_mer', 1.0, soft=0.9)
    f = e.partie('flamme')
    flotteur(f)
    e.semer('flamme', places)

    # les trois âmes : des perles qui luisent dans leur coquille ouverte
    j = e.partie('ame')
    boule(j, 'perle_vive', (0, 0.030, 0.012), 0.088, 1.0, 18, 12)
    coquille(j, (0, -0.050, 0.030), unit((0, 1.0, 0.28)), 0.250, -Z, (0.80, 0.70, 0.64), fine=True)
    coquille(j, (0, 0.092, -0.112), unit((0, 0.10, 1.0)), 0.270, Y, (0.80, 0.70, 0.65), fine=True)
    e.semer('ame', [(dehors(TAU * k / 3 + 0.62) * 0.92 + Y * (1.42, 1.66, 1.30)[k], (math.degrees(TAU * k / 3 + 0.62), 0, 0), 1.25) for k in range(3)])
    for k in range(3):
        c.halos.append([*(dehors(TAU * k / 3 + 0.62) * 0.92 + Y * (1.45, 1.69, 1.33)[k]), '8ff5da', 0.70])

    # la lumière
    d = e.legere('dessin')
    disque(d, 'halo3', 3.6, 0.05, 40, tint=0.75)
    trait_rond(d, 3, 'vagues', 1.900, 0.170, 0.075, 120, 0.85)
    trait_rond(d, 3, 'baleines', 1.020, 0.300, 0.076, 96, 0.95)
    for r_, w_, t_ in ((2.600, 0.070, 0.75), (1.790, 0.045, 0.70), (0.800, 0.050, 0.75)):
        filet(d, 3, rond(r_, 96), w_, 0.080, t_)
    for bras in range(6):
        t = np.linspace(0, 1, 28)
        r_ = 1.76 * np.exp(-0.62 * t) + 0.24 * 0
        a = TAU * (bras + 0.5) / 6 + 1.75 * t
        filet(d, 3, np.stack([np.sin(a) * r_, np.cos(a) * r_], 1), 0.070 * (1 - t) ** 0.7 + 0.012, 0.077, 0.80 * step(0, 0.08, t), False)
    lumiere(e, 3)
    c.lights.append([0, 2.4, 0, '9ff0dc', 9.0, 1.5])
    e.pose, e.force, e.moins = True, 0.70, 0.28


# --- Planche --------------------------------------------------------------------------------------------------------

CHOIX = {'numero': 139, 'element': 'Le rituel de résurrection', 'boite': (4.6, 160, 4.6), 'choix': {
    1: {'titre': 'La sphère des veilleurs', 'texte': 'le jeton d’âme devenu géant : trois cercles de fer aux signes d’argent tournent autour de l’officiant, douze flammes blanches dans des serres, trois corbeaux', 'fait': veilleurs},
    2: {'titre': 'L’horloge des âmes', 'texte': 'un cadran de marbre et d’or : l’aiguille fait un seul tour et les lampes s’allument une à une, tout le monde voit le temps qui reste ; trois âmes sur leur orbite', 'fait': horloge},
    3: {'titre': 'Le berceau de la baleine', 'texte': 'douze côtes de baleine sortent de terre, un flotteur de verre s’éclaire au bout de chacune ; coquillages en spirale, perles dans leur coquille, baleines de lumière', 'fait': berceau}}}

OFFICIANT = {'x': 0, 'z': 0, 'cap': 25, 'qui': 5, 'armure': 2}
GARDE = [{'x': -2.93, 'z': 0.47, 'cap': -55, 'qui': 3, 'armure': 1, 'arme': 'sword'}, {'x': 2.86, 'z': -1.36, 'cap': 125, 'qui': 7, 'armure': 1, 'arme': 'bow'}]
REVENU = {'x': 1.15, 'z': 0.55, 'cap': -100, 'qui': 9, 'armure': 0}
AUJOURDHUI = {'scene': 2, 'joueurs': [{**OFFICIANT, 'cap': 10}], 'cap': 0, 'decor': 'rituel'}
SCENE = {'scene': 2, 'joueurs': [OFFICIANT], 'cap': 15}
FAIT = {'sans': ['onde']}
SEUL = {'sans': ['onde', 'colonne', 'etincelle', 'trainee', 'socle']}
TIERS = {'sans': ['onde', 'etincelle'] + ['flamme__%02d' % k for k in range(4, DOUZE)]}


def vues(haut, seul, details, tourne=None):
    """La même suite de photos pour les trois : seul, la nuit, le jour, deux détails, le tiers du temps, la fin, de loin."""
    au = lambda part: {'ouvre': {'aiguille': [0, 0, 0, 0, -360 * part, 0]}} if tourne else {}
    return {'rangs': [
        (haut, [{**SEUL, **au(0.79), **seul, 'large': 1.0}, {**SCENE, **FAIT, **au(0.94), 'nuit': 1, 'joueurs': [OFFICIANT, *GARDE], 'look': [0, 1.95 if haut > 800 else 1.55, 0], 'half': 2.95 if haut > 800 else 2.45, 'plongee': 12, 'large': 1.15}]),
        (540, [{**SCENE, **FAIT, **au(0.94), 'jour': 0.6, 'look': [0, 1.70, 0], 'half': 2.55, 'plongee': 15, 'cap': -15, 'joueurs': [{**OFFICIANT, 'cap': -10}], 'large': 1.1, 'mot': 'le jour'}] + [{**SEUL, **au(0.79), **d, 'large': 0.85} for d in details]),
        (460, [{**SCENE, **TIERS, **au(4 / 12), 'nuit': 1, 'look': [0, 1.15, 0], 'half': 2.0, 'plongee': 16, 'large': 1.0, 'mot': 'au tiers du temps : quatre lumières sur douze'},
               {**SCENE, **au(1.0), 'nuit': 1, 'joueurs': [OFFICIANT, REVENU], 'look': [0, 0.9, 0], 'half': 2.9, 'plongee': 20, 'large': 1.15, 'mot': 'à la fin, l’allié revient et l’onde part'},
               {**SCENE, **FAIT, 'joueurs': [OFFICIANT], 'cap': 0, 'look': [0, 26, 0], 'half': 34, 'loin': 5, 'plongee': 2, 'large': 0.55, 'mot': 'de loin'}])]}


for k_, v_ in {1: vues(860, {'cap': 16, 'plongee': 15, 'look': [0, 1.80, 0], 'half': 2.74}, [{'cap': -52, 'plongee': 15, 'look': [-1.68, 0.38, 1.55], 'half': 0.62}, {'cap': 20, 'plongee': 4, 'look': [-1.70, 2.0, 0.75], 'half': 0.72}]),
               2: vues(760, {'cap': 15, 'plongee': 30, 'look': [0, 0.70, 0], 'half': 2.24, 'sans': SEUL['sans'] + ['flamme__10', 'flamme__11']}, [{'cap': 74, 'plongee': 26, 'look': [1.52, 0.30, 0.42], 'half': 0.66, 'sans': SEUL['sans'] + ['flamme__10', 'flamme__11']}, {'cap': 36, 'plongee': 8, 'look': [0.90, 1.18, 1.14], 'half': 0.50}], True),
               3: vues(760, {'cap': 15, 'plongee': 22, 'look': [0, 1.02, 0], 'half': 2.32}, [{'cap': 15, 'plongee': 24, 'look': [0.10, 0.22, 1.95], 'half': 0.70}, {'cap': 47, 'plongee': 5, 'look': [0.62, 1.52, 0.80], 'half': 0.56}])}.items():
    CHOIX['choix'][k_]['vues'] = v_

VUES = {
    'avant': (400, [
        {**AUJOURDHUI, 'look': [0, 1.5, 0], 'half': 2.5, 'plongee': 12, 'large': 1.0, 'mot': 'le jour'},
        {**AUJOURDHUI, 'nuit': 1, 'look': [0, 1.5, 0], 'half': 2.5, 'plongee': 12, 'large': 1.0, 'mot': 'la nuit'},
        {**AUJOURDHUI, 'look': [0, 26, 0], 'half': 34, 'loin': 5, 'plongee': 2, 'large': 0.8, 'mot': 'de loin'}]),
    'rangs': []}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
