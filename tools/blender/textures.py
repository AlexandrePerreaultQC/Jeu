"""Textures peintes par code, sans raccord. python textures.py <dossier>
Sols et murs : la clarté est dans le rouge (autour du milieu : le jeu garde ses couleurs), le
relief dans le vert et le bleu (pente en x et en y).
Lancer photos.py ensuite : il remplace les sols et les murs par de vraies photos."""
import math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
OUT = sys.argv[1]
N = 512


def noise(cells, seed, n=N):
    r = np.random.default_rng(seed)
    cx, cy = cells if isinstance(cells, tuple) else (cells, cells)
    g = r.random((cy, cx), dtype='float32')
    x, y = np.arange(n) / n * cx, np.arange(n) / n * cy
    x0, y0 = x.astype(int), y.astype(int)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = g[np.ix_(y0 % cy, x0 % cx)]; b = g[np.ix_(y0 % cy, (x0 + 1) % cx)]
    c = g[np.ix_((y0 + 1) % cy, x0 % cx)]; d = g[np.ix_((y0 + 1) % cy, (x0 + 1) % cx)]
    return (a * (1 - fx) + b * fx) * (1 - fy)[:, None] + (c * (1 - fx) + d * fx) * fy[:, None]


def cloud(cells, seed, octaves=5):
    out, top = 0, 0
    for k in range(octaves):
        c = tuple(v * 2 ** k for v in cells) if isinstance(cells, tuple) else cells * 2 ** k
        out, top = out + noise(c, seed + k) * 0.5 ** k, top + 0.5 ** k
    return out / top


def save(name, tone, height, force):
    """height en « pixels de haut » : force règle la profondeur des creux."""
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * force
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * force
    out = np.stack([tone, 0.5 - dx * 0.5, 0.5 - dy * 0.5], -1)
    Image.fromarray((np.clip(out, 0, 1) * 255).astype('uint8')).save(f'{OUT}/{name}.png')


gy, gx = np.mgrid[0:N, 0:N].astype('float32')


def cells(count, seed, warp=0.0):
    """Distances aux deux points les plus proches, et le numéro du plus proche."""
    pts = np.random.default_rng(seed).random((count, 2)) * N
    x = gx + (cloud(6, seed + 1) - 0.5) * warp
    y = gy + (cloud(6, seed + 9) - 0.5) * warp
    d = np.stack([np.hypot((x - p[0] + N / 2) % N - N / 2, (y - p[1] + N / 2) % N - N / 2) for p in pts])
    who = d.argmin(0)
    d = np.partition(d, 1, 0)
    return d[0], d[1], who


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def tones(count, seed, low, high):
    return np.random.default_rng(seed).uniform(low, high, count)


# Herbe vue de haut : brins couchés en mèches, très doux ; les vrais brins poussent dessus.
big = Image.new('L', (N * 3, N * 3), 110)
d = ImageDraw.Draw(big)
r = np.random.default_rng(1)
flow = cloud(4, 3, 3)
for k in range(9000):
    x, y = r.integers(0, N, 2)
    a, l = flow[y, x] * 9.0 + r.uniform(-0.5, 0.5), r.uniform(10, 24)
    tone = int(84 + 74 * k / 9000 + r.uniform(-14, 14))
    for ox in (0, N, 2 * N):
        for oy in (0, N, 2 * N):
            if (ox == N or x < 30 or x > N - 30) and (oy == N or y < 30 or y > N - 30):
                d.line([(x + ox, y + oy), (x + ox + math.cos(a) * l, y + oy + math.sin(a) * l)], fill=tone, width=2)
lawn = np.asarray(big.filter(ImageFilter.GaussianBlur(0.8)).crop((N, N, 2 * N, 2 * N)), 'float32') / 255
save('herbe_sol', lawn * 0.75 + cloud(5, 2) * 0.34 - 0.02, lawn, 2.2)

# Terre : mottes douces et cailloux ronds.
near, second, who = cells(150, 11, 30)
size = tones(150, 12, 3.0, 13.0)[who]
stone = step(size, size * 0.55, near)
base = cloud(6, 13)
dome = np.sqrt(np.clip(1 - (near / size) ** 2, 0, 1)) * size * 0.05
save('terre', base * 0.62 + 0.18 + stone * (tones(150, 14, 0.02, 0.20)[who]) - 0.05 * step(size * 1.5, size, near) * (1 - stone), base * 2.2 + dome, 0.8)

# Roche : plans cassés, fissures, usure.
near, second, who = cells(34, 21, 70)
crack = step(5.0, 0.6, second - near)
tilt = tones(34, 22, 0.42, 0.58)[who]
layers = cloud((3, 14), 23)
fine = cloud(14, 24, 4)
save('roche', tilt * 0.55 + layers * 0.34 + fine * 0.20 - 0.05 - crack * 0.20, tilt * 7 + layers * 5 + fine * 2.2 - crack * 2.5, 0.42)

# Planches : fil, noeuds, clous, joints.
tone, high = np.zeros((N, N), 'float32'), np.zeros((N, N), 'float32')
r = np.random.default_rng(31)
for k in range(4):
    x = slice(k * 128, k * 128 + 128)
    u = gx[:, x] - k * 128
    bend = (cloud((2, 3), 32 + k * 7, 3)[:, x] - 0.5) * 46
    kx, ky = r.uniform(35, 93), r.uniform(60, N - 60)
    far = np.hypot(u - kx, (gy[:, x] - ky) * 0.55)
    bend = bend + 16 * np.exp(-far / 16) * np.sign(u - kx)
    fil = 0.5 + 0.5 * np.sin((u + bend) * 0.42 + 3 * noise((6, 3), 33 + k)[:, x])
    fibre = noise((180, 9), 60 + k)[:, x]
    t = 0.36 + 0.13 * fil + 0.17 * fibre + r.uniform(-0.07, 0.07) - 0.20 * step(11, 4, far)
    h = fil * 0.9 + fibre * 0.8
    side = np.minimum(u, 127 - u)
    t = t * (0.45 + 0.55 * step(0, 6, side))
    h = h + 3.2 * step(0, 7, side)
    for ny in (22, N - 22):
        for nx in (34, 94):
            nail = np.hypot(u - nx, gy[:, x] - ny)
            t = np.where(nail < 5, 0.20, t)
    tone[:, x], high[:, x] = t, h
save('bois', tone, high, 0.42)

# Enduit à la chaux : passes de taloche, quelques écailles et fissures fines.
hand = cloud((5, 7), 61)
near, second, who = cells(9, 62, 160)
crack = step(2.6, 0.4, second - near) * step(0.46, 0.60, cloud(3, 65))
chip = step(0.655, 0.675, cloud(7, 66))
save('enduit', hand * 0.30 + cloud(24, 67, 3) * 0.10 + 0.31 - crack * 0.15 - chip * 0.13, hand * 5 + cloud(24, 67, 3) * 1.4 - crack * 1.2 - chip * 2.0, 0.42)

# Tuiles en écaille : bout arrondi, chaque rang couvre le suivant.
row = np.floor(gy / 64)
tone, high = np.zeros((N, N), 'float32'), np.zeros((N, N), 'float32')
pick = tones((9, 9), 71, 0.36, 0.60)
for back in (1, 0): # le rang du dessus déborde sur celui-ci
    line = row - back
    down = gy - line * 64
    x = gx + (line % 2) * 32
    col = np.floor(x / 64)
    u = x - col * 64 - 32
    wide = np.clip(1 - ((down - 58) / 24), 0, 1)
    inside = (np.abs(u) < 30.5 * np.sqrt(np.clip(np.where(down > 58, 1 - ((down - 58) / 24) ** 2, 1), 0, 1))) & (down < 82)
    t = pick[(line % 8).astype(int), (col % 8).astype(int)] * (0.70 + 0.34 * np.clip(down / 80, 0, 1)) * (0.80 + 0.2 * step(31, 24, np.abs(u)))
    h = down * 0.10 - (u / 32) ** 2 * 2.2 + 3
    if back == 1:
        tone, high = np.where(inside, t, 0.2), np.where(inside, h, 0)
    else:
        covered = (gy - (row - 1) * 64 < 82) & (np.abs(gx + ((row - 1) % 2) * 32 - np.floor((gx + ((row - 1) % 2) * 32) / 64) * 64 - 32) < 30.5 * np.sqrt(np.clip(1 - np.clip((gy - (row - 1) * 64 - 58) / 24, 0, 1) ** 2, 0, 1)))
        under = np.clip((gy - row * 64) / 30, 0, 1)
        tone = np.where(covered, tone, np.where(np.abs(u) < 30.5, t * (0.55 + 0.45 * under), 0.14))
        high = np.where(covered, high, np.where(np.abs(u) < 30.5, h, 0))
save('tuiles', tone + cloud(16, 73, 4) * 0.14 - 0.05, high + cloud(16, 73, 4) * 2, 0.34)

# Moellons : pierres de tailles variées, bords usés, joints de mortier.
tone, high = np.full((N, N), 0.25, 'float32'), np.zeros((N, N), 'float32')
r = np.random.default_rng(74)
wob_x, wob_y = (cloud(12, 75) - 0.5) * 11, (cloud(12, 76) - 0.5) * 11
for k in range(8):
    x, off = 0, int(r.integers(0, N))
    while x < N:
        w = min(int(r.integers(62, 130)), N - x)
        w = N - x if N - x - w < 44 else w
        u = (gx - off - x + wob_x) % N
        v = (gy - k * 64 + wob_y) % N
        ex, ey = np.minimum(u, w - u), np.minimum(v, 64 - v)
        edge = np.where((u < w) & (v < 64), np.where((ex < 14) & (ey < 14), 14 - np.hypot(14 - np.clip(ex, 0, 14), 14 - np.clip(ey, 0, 14)), np.minimum(ex, ey)), -1)
        on = step(2.5, 5.5, edge)
        t = r.uniform(0.38, 0.60)
        tone, high = tone * (1 - on) + t * on, np.maximum(high, step(2, 13, edge) * (4 + r.uniform(0, 2)))
        x += w
save('pierre', tone * 0.82 + cloud(20, 77, 4) * 0.20, high + cloud(20, 77, 4) * 3, 0.36)

# Bruit doux sans raccord (32 cases) : remplace un calcul par une lecture dans les shaders.
Image.fromarray((noise(32, 101, 256) * 255).astype('uint8')).save(f'{OUT}/bruit.png')


# Chaume : longues tiges couchées dans la pente, par bottes, avec quelques brins clairs.
big = Image.new('L', (N, N * 3), 90)
d = ImageDraw.Draw(big)
r = np.random.default_rng(31)
for k in range(5200):
    x, y, l = r.uniform(0, N), r.uniform(0, N), r.uniform(60, 190)
    lean = r.normal(0, 0.05) * l
    tone = int(62 + 92 * k / 5200 + r.uniform(-34, 34))
    for ox in (-N, 0, N):
        for oy in (0, N, 2 * N):
            if -20 < x + ox < N + 20:
                d.line([(x + ox, y + oy), (x + ox + lean, y + oy + l)], fill=tone, width=int(r.integers(1, 4)))
stalks = np.asarray(big.filter(ImageFilter.GaussianBlur(0.6)).crop((0, N, N, 2 * N)), 'float32') / 255
save('chaume', stalks * 0.95 + cloud((9, 3), 33) * 0.30 - 0.03, stalks, 2.0)
# Comme les photos : l'alpha dit si le point est plus chaud ou plus froid (mousse, paille neuve).
straw = Image.open(f'{OUT}/chaume.png')
straw.putalpha(Image.fromarray(((0.5 + (cloud(6, 35) - 0.5) * 0.35) * 255).astype('uint8')))
straw.save(f'{OUT}/chaume.png')

# Bouffée de fumée : blanche, ronde, au bord mangé par le bruit ; tout est dans l'alpha.
S = 128
y, x = np.mgrid[0:S, 0:S].astype('float32') / (S - 1) * 2 - 1
soft = np.array(Image.fromarray((cloud(5, 41) * 255).astype('uint8')).resize((S, S)), 'float32') / 255
puff = np.clip(1 - np.hypot(x, y) - (soft - 0.5) * 0.7, 0, 1) * (np.hypot(x, y) < 0.98)
shade = np.clip(0.86 + (soft - 0.5) * 0.5 - y * 0.08, 0, 1)
alpha = np.clip(puff * 1.5, 0, 1) ** 1.3 * step(0, 0.2, 1 - np.hypot(x, y))
Image.fromarray((np.stack([shade] * 3 + [alpha], -1) * 255).astype('uint8'), 'RGBA').save(f'{OUT}/fumee.png')
