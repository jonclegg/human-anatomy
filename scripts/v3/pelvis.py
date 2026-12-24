# The organs of the pelvis in both sexes, the bladder and urethra, and the breast. Her parts are placed in his body, like everything
# else (female.py carries them to her build): between his pubic bone and sacrum, and on the front of his chest muscle.
import numpy
from scipy.interpolate import RectBivariateSpline
from shapes import *
from abdomen import whole


# ---- the bladder and the urethra: one shape for each sex
def bladder_his(): return join(ellipsoid((0, 85.5, -1.0), (3.35, 2.5, 2.75)), ellipsoid((0, 85.75, 0.9), (2.75, 1.85, 2.1)), k=1.2).join(cone((0, 86.1, 1.4), (0, 86.3, 2.4), 1.4, 1.0), k=1.5).join(cone((0, 84.0, -1.4), (0, 83.2, -1.5), 0.9, 0.45), k=0.9)
def bladder_hers(): return join(ellipsoid((0, 84.85, 0.0), (2.85, 2.0, 2.05)), ellipsoid((0, 85.2, 1.1), (2.5, 1.55, 1.5)), k=1.0).join(cone((0, 85.5, 1.4), (0, 85.8, 2.2), 1.0, 0.65), k=1.1).join(cone((0, 83.5, 0.1), (0, 82.95, 0.2), 0.8, 0.4), k=0.8)
URETHRA_HIS = [(0, 83.2, -1.5), (0, 82.1, -1.55), (0, 81.0, -1.15), (0, 80.05, -0.65), (0, 79.95, 0.6), (0, 80.75, 2.4), (0, 81.2, 4.0), (0, 80.95, 5.55), (0, 79.95, 6.9), (0, 78.3, 7.9), (0, 76.5, 8.7), (0, 75.5, 9.2), (0, 74.85, 9.38)]
URETHRA_HERS = [(0, 82.95, 0.15), (0, 81.6, 0.6), (0, 80.4, 0.95), (0, 79.3, 1.15)]
def urethra_his(): return tube(URETHRA_HIS, [0.24, 0.28, 0.17, 0.24, 0.24, 0.19, 0.19, 0.19, 0.19, 0.19, 0.2, 0.25, 0.16])
def urethra_hers(): return tube(URETHRA_HERS, [0.27, 0.25, 0.25, 0.22])


# ---- his
def cavernous():
    """the two cavernous bodies: a leg fixed along each side of the pubic arch, side by side along the shaft"""
    side = tube([(4.25, 80.2, -3.1), (3.3, 80.85, -1.5), (2.1, 81.55, 0.3), (0.85, 81.95, 2.2), (0.6, 82.15, 4.2), (0.6, 81.85, 5.85), (0.6, 80.8, 7.45), (0.6, 79.2, 8.6), (0.55, 77.5, 9.3), (0.38, 76.35, 9.45)], [0.28, 0.52, 0.66, 0.7, 0.72, 0.74, 0.74, 0.73, 0.66, 0.42])
    return side.join(side.mirror(), k=0.12)
def spongy(): return tube([(0, 79.95, 0.4), (0, 80.72, 2.4), (0, 81.15, 4.0), (0, 80.9, 5.5), (0, 79.9, 6.8), (0, 78.25, 7.8), (0, 76.9, 8.4)], [0.62, 0.52, 0.5, 0.5, 0.5, 0.52, 0.55]).join(sweep([(0, 80.35, -2.0), (0, 79.95, -1.0), (0, 79.9, 0.3)], [0.6, 1.1, 0.75], [0.5, 0.95, 0.68], cap=0.7), k=0.7)
def glans():
    cap = sweep([(0, 77.55, 9.15), (0, 76.75, 9.3), (0, 75.7, 9.4), (0, 74.95, 9.4)], [1.35, 1.52, 1.25, 0.72], [1.15, 1.35, 1.12, 0.68], cap=0.55)
    return cap.keep(half((0, 77.25, 9.4), (0, 1, -0.42)), k=0.35).cut(ellipsoid((0, 74.45, 9.4), (0.07, 0.32, 0.3)), k=0.12)       # the rim rides higher on the upper side; the slit
def prostate(): return join(ellipsoid((0, 82.35, -1.55), (1.85, 1.15, 1.55)), ellipsoid((0, 81.6, -1.35), (1.05, 0.95, 1.0)), k=0.9).cut(ellipsoid((0, 82.3, -3.45), (0.3, 1.5, 0.42)), k=0.55).rough(0.02, 0.9, 51)
def seminal():
    """a coiled pouch: lobes set to and fro along a line"""
    line = curve([(0.75, 83.35, -3.65), (1.5, 84.3, -4.15), (2.4, 85.1, -4.05), (3.35, 85.75, -3.4)], count=9)[0]; across = unit((-0.65, 0.76, 0))
    return join(*[ellipsoid(p + across * 0.2 * (-1) ** k * min(1, k / 2), (0.34 + 0.02 * min(k, 6), 0.42, 0.34)) for k, p in enumerate(line)], k=0.16).join(tube(line, [0.16, 0.3, 0.32, 0.24]), k=0.15).rough(0.02, 0.4, 52)
TESTIS = ellipsoid((2.08, 74.1, 5.6), (1.08, 1.56, 1.2), axes=[(1, 0.05, 0), (-0.05, 1, 0.2), (0, -0.2, 1)])
DEFERENT = [(2.25, 72.85, 4.35), (1.95, 73.0, 4.05), (1.75, 74.2, 3.95), (1.85, 76.5, 4.3), (2.0, 79.0, 4.95), (2.0, 81.6, 5.75), (2.1, 83.9, 6.25), (2.75, 85.6, 6.15), (3.9, 87.0, 5.55), (4.75, 88.0, 4.95), (4.6, 88.1, 4.2), (4.3, 88.0, 2.9), (4.35, 87.95, 0.9), (4.4, 88.0, -1.0), (4.0, 87.75, -2.6), (3.0, 87.1, -3.4), (2.0, 86.2, -3.9), (1.15, 85.2, -3.98), (0.62, 84.2, -3.85), (0.45, 83.55, -3.55)]


# ---- hers
WOMB = [(0, 86.05, -3.75), (0, 86.8, -3.35), (0, 87.5, -2.8), (0, 88.05, -2.1), (0, 88.6, -1.15), (0, 88.95, -0.1), (0, 89.2, 0.85)]      # from the outer mouth of the cervix to the fundus
def womb(): return sweep(WOMB, [1.0, 1.2, 1.08, 1.2, 1.95, 2.45, 2.1], [0.85, 0.95, 0.9, 1.05, 1.4, 1.5, 1.2], power=2.1, cap=0.5)
def womb_cavity(): return sweep([WOMB[2], WOMB[3], WOMB[4], (0, 88.95, -0.1), (0, 89.15, 0.5)], [0.16, 0.3, 0.75, 1.35, 1.5], [0.13] * 5, cap=0.2).join(tube(WOMB[:3], [0.14, 0.2, 0.14]), k=0.1)
TUBE = [(2.3, 89.2, 0.55), (3.0, 89.35, 0.75), (3.65, 89.5, 0.85), (4.4, 89.65, 0.85), (5.0, 89.9, 0.6), (5.25, 90.25, 0.05), (5.15, 90.5, -0.5), (4.95, 90.4, -0.95), (4.75, 90.05, -1.3)]
OVARY = ellipsoid((4.25, 88.35, -1.2), (0.68, 1.38, 0.92), axes=[(1, -0.1, 0.15), (0.12, 1, -0.1), (-0.15, 0.1, 1)])
def funnel(out): return sweep(TUBE[6:], [0.4 + out, 0.5 + out, 0.8 + out], cap=0.05)
def fringe():
    """the fimbriae: soft fingers round the mouth of the tube, the longest reaching the ovary"""
    mouth, way = vec(TUBE[-1]), unit(vec(TUBE[-1]) - vec(TUBE[-2])); a = unit(numpy.cross(way, (1, 0, 0))); b = numpy.cross(way, a); fingers = []
    for k in range(13):
        t = 2 * numpy.pi * k / 13; out = numpy.cos(t) * a + numpy.sin(t) * b; long = 0.62 + 0.18 * numpy.sin(k * 2.4) + (0.25 if k == 3 else 0); start = mouth + out * 0.65 - way * 0.1
        fingers.append(tube([start, mouth + out * (0.84 + 0.08 * numpy.sin(k)) + way * 0.45 * long, mouth + out * (0.77 + 0.12 * numpy.cos(3 * k)) + way * long], [0.17, 0.13, 0.08], step=0.05))
    return join(*fingers, ring(mouth - way * 0.05, way, 0.65, 0.14), k=0.1)
def vagina():
    line = [(0, 79.55, -0.9), (0, 80.6, -1.5), (0, 82.2, -2.4), (0, 84.0, -3.1), (0, 85.6, -3.45)]
    wall = sweep(line, [0.78, 1.15, 1.45, 1.5, 1.45], [0.8, 0.62, 0.55, 0.56, 0.7], cap=0.5).join(ellipsoid((0, 86.1, -3.45), (1.72, 1.1, 0.98)), k=0.9)
    return wall.keep(half((0, 79.62, 0), (0, -1, 0))).cut(sweep([(0, 79.0, -0.7), *line], [0.4, 0.42, 0.75, 1.05, 1.1, 1.2], [0.42, 0.42, 0.14, 0.12, 0.12, 0.2], cap=0.3))
# The clitoris after published averages (Longhurst 2024): the body 25 mm long and 9 wide, the glans 6 by 5, each crus 52 by 9, each bulb 52 by 10, the hood 23 mm long.
# The two crura are fixed along the pubic arch and meet right under it; the body goes forward from there, bends, and comes down a short way to the glans.
CLITORIS = [(0, 82.1, 3.15), (0, 82.1, 3.75), (0, 81.6, 4.2), (0, 80.9, 4.34), (0, 80.2, 4.32)]
def clitoris_body(): side = tube([vec(p) + vec(0.12, 0, 0) for p in CLITORIS], [0.25, 0.27, 0.25, 0.2, 0.15]); return side.join(side.mirror(), k=0.12)
GLANS_HERS = ellipsoid((0, 79.85, 4.28), (0.22, 0.34, 0.25), axes=[(1, 0, 0), (0, 1, 0.2), (0, -0.2, 1)])
def hood():
    """a fold of skin over the body and the glans, like a small tent: narrow and flat where it starts above, widest below, where its two sides run back and down into the inner lips. The tip of the glans shows under its edge"""
    ridge = sweep([(0, 81.25, 4.42), (0, 80.8, 4.48), (0, 80.3, 4.49), (0, 79.85, 4.45)], [0.14, 0.24, 0.32, 0.37], [0.1, 0.15, 0.2, 0.25], cap=0.8)
    side = sweep([(0.16, 80.7, 4.45), (0.31, 80.2, 4.25), (0.38, 79.8, 4.0), (0.42, 79.5, 3.65)], [0.08, 0.1, 0.11, 0.11], [0.12, 0.22, 0.27, 0.22], side=(1, 0, 0)); fold = ridge.join(side, side.mirror(), k=0.16)
    beneath = tube([(0, 80.1, 4.3), (0, 79.75, 4.28), (0, 79.2, 4.15)], [0.23, 0.26, 0.3])      # the room under the fold, open below
    return fold.cut(beneath, k=0.06).cut(clitoris_body().grow(0.02), GLANS_HERS.grow(0.03), k=0.05)
def inner_lip():
    root = [(0.38, 79.72, 3.95), (0.52, 79.5, 3.1), (0.74, 79.38, 1.7), (0.8, 79.35, 0.3), (0.68, 79.35, -0.9), (0.36, 79.35, -1.7)]; edge = [(0.34, 79.4, 3.98), (0.3, 78.75, 3.25), (0.34, 78.05, 1.9), (0.36, 77.95, 0.5), (0.32, 78.35, -0.75), (0.26, 78.95, -1.62)]
    middle = [(vec(a) + vec(b)) / 2 + vec(0.08 + 0.04 * (-1) ** k, 0, 0) for k, (a, b) in enumerate(zip(root, edge))]; return sheet([root, middle, edge], [0.22, 0.25, 0.27, 0.27, 0.25, 0.22], along=150, across=60)


# ---- the breast
CHEST = RectBivariateSpline([119, 122, 125, 128, 131, 134, 137], [1, 4, 7, 10, 13, 16], [[11.2, 11.0, 10.3, 8.6, 5.8, 2.0], [11.8, 12.0, 11.7, 10.3, 7.4, 3.4], [12.1, 12.3, 12.0, 10.8, 8.2, 4.4], [11.6, 11.8, 11.4, 10.2, 8.3, 5.0], [10.5, 10.8, 10.5, 9.3, 7.3, 4.6], [9.7, 9.9, 9.6, 8.6, 6.9, 4.6], [8.6, 8.8, 8.5, 7.7, 6.3, 4.4]], kx=3, ky=3)     # the front of the chest muscle: z for some heights and distances from the middle
OUTWARD = unit((0.33, -0.06, 0.94))
def behind_breast(gap): return Shape(lambda p: (CHEST.ev(numpy.clip(p[:, 1], 119, 137), numpy.clip(p[:, 0], 1, 16)) + gap - p[:, 2]) * 0.8, [-FAR] * 3, [FAR] * 3)
def mound():
    """a teardrop laid on the chest muscle: a long gentle slope from the second rib, fullest low and outward, a round fold beneath, its upper outer part running on toward the armpit"""
    def front(x, y):
        up = y - 126.2; out = x - 8.9 - 0.2 * numpy.clip(up, 0, 9); far = numpy.hypot(out / numpy.where(out > 0, 6.6, 6.1), up / numpy.where(up > 0, 12.0, 5.7)); t = numpy.clip((up + 3) / 9, 0, 1); share = t * t * (3 - 2 * t)
        return CHEST.ev(numpy.clip(y, 119, 137), numpy.clip(x, 1, 16)) + numpy.where(far < 1, 4.4 * (1 - far.clip(0, 1) ** 2) ** (0.75 + 0.7 * share), -1.5 * (far - 1))
    def f(p):
        x, y, z = p.T; e = 0.1; at = front(x, y); steep = numpy.hypot(front(x + e, y) - front(x - e, y), front(x, y + e) - front(x, y - e)) / (2 * e); return numpy.maximum((z - at) / numpy.sqrt(1 + steep.clip(0, 2.5) ** 2), at - 7.5 - z)
    return Shape(f, (1.5, 118.5, 0.0), (17.0, 139.5, 17.5))
def onto(shape, start, way, far=9.0):
    """where a line leaves a shape"""
    steps = numpy.linspace(0, far, 600); d = shape.f(vec(start) + steps[:, None] * unit(way)); return vec(start) + steps[numpy.argmax(d > 0)] * unit(way)


def add(body):
    def organ(name, shape, only, group='reproductive', voxel=0.06, **more): return body.add(name, shape, 'organs', group, voxel=voxel, only=only, **more)
    def both(name, shape, only, **more): return organ(name, shape.join(shape.mirror()), only, **more)      # two sides under one name
    bones = lambda shape: body.near(shape); his, hers = dict(only='male'), dict(only='female'); have = lambda *names: [body.parts[n]['shape'] for n in body.present(names)]
    rectum = [s.grow(0.05) for s in have('Rectum')]; ureters = have('Left ureter', 'Right ureter')

    # ---- bladder and urethra
    sac, sac_hers, pipe, pipe_hers = bladder_his(), bladder_hers(), urethra_his(), urethra_hers()
    body.in_each('Urinary bladder', fit(sac, bones(sac)).cut(pipe.grow(0.02)), fit(sac_hers, bones(sac_hers)).cut(pipe_hers.grow(0.02)), 'organs', 'urinary', voxel=0.1); body.in_each('Urethra', pipe, pipe_hers, 'organs', 'urinary', voxel=0.05)

    # ---- his
    spongiosum, tip, gland, vesicle = spongy(), glans(), prostate(), seminal(); shafts = cavernous(); shafts = fit(shafts, bones(shafts))
    organ('Corpus cavernosum of penis', shafts.cut(spongiosum.grow(0.04), k=0.08), **his, voxel=0.07); organ('Corpus spongiosum of penis', spongiosum.cut(pipe.grow(0.02)), **his)
    organ('Glans penis', whole(tip.cut(shafts.grow(0.04), spongiosum.grow(0.04), pipe.grow(0.02)), 0.06), **his)
    organ('Prostate', whole(gland.cut(sac.grow(0.04), pipe.grow(0.02), spongiosum.grow(0.03), *rectum), 0.08), **his)
    duct = tube(DEFERENT, [0.17, 0.14, 0.13, 0.13, 0.13, 0.13, 0.13, 0.13, 0.13, 0.13, 0.13, 0.13, 0.13, 0.13, 0.13, 0.15, 0.2, 0.25, 0.22, 0.13]); organ('Left deferent duct', duct, **his, voxel=0.045)
    organ('Left seminal vesicle', whole(vesicle.cut(duct.grow(0.03), sac.grow(0.04), gland.grow(0.03), *[u.grow(0.03) for u in ureters[:1]], *rectum), 0.08), **his, voxel=0.05)
    organ('Left ejaculatory duct', tube([(0.47, 83.6, -3.6), (0.3, 83.0, -2.9), (0.12, 82.35, -1.85)], [0.12, 0.1, 0.07]), **his, voxel=0.03)
    organ('Left testis', TESTIS, **his)
    organ('Left epididymis', whole(sweep([(1.95, 75.75, 6.15), (2.05, 75.95, 5.35), (2.3, 75.35, 4.45), (2.45, 74.3, 4.15), (2.4, 73.3, 4.2), (2.25, 72.8, 4.55)], [0.42, 0.5, 0.32, 0.2, 0.22, 0.32], [0.34, 0.4, 0.26, 0.17, 0.2, 0.28]).cut(TESTIS.grow(0.03), duct.grow(0.02)).rough(0.008, 0.45, 53), 0.035), **his, voxel=0.035)

    # ---- hers: uterus and cervix, in zones along its axis
    solid = womb(); hollow = solid.cut(womb_cavity()); line = [vec(p) for p in WOMB]; along = lambda k: unit(line[min(k + 1, 6)] - line[max(k - 1, 0)])
    past = lambda k, gap=0.005: Shape((lambda q, n: lambda p: (q - p) @ n + gap)(line[k], along(k)), [-FAR] * 3, [FAR] * 3)      # what lies beyond place k of the axis, and before it
    before = lambda k, gap=0.005: Shape((lambda q, n: lambda p: (p - q) @ n + gap)(line[k], along(k)), [-FAR] * 3, [FAR] * 3)
    front = Shape(lambda p: (lambda y: (p[:, 1] - y) * 0.85 + 0.006)(numpy.interp(p[:, 2], [q[2] for q in line], [q[1] for q in line])), [-FAR] * 3, [FAR] * 3); back = Shape(lambda p: 0.012 - front.f(p), [-FAR] * 3, [FAR] * 3)      # she leans forward, so the front wall faces down
    vault, neck = vagina(), hollow.keep(before(2)); horn = sweep([(1.7, 88.95, 0.3), (2.1, 89.12, 0.45), (2.6, 89.27, 0.65)], [0.5, 0.42, 0.24]); core = solid.grow(-0.45)
    organ('Cervix', neck, **hers); organ('Lower uterine segment', hollow.keep(past(2)).keep(before(3)), **hers)
    middle = hollow.keep(past(3)).keep(before(5)).cut(horn.grow(0.03), horn.mirror().grow(0.03)); organ('Body of uterus', middle.keep(core.grow(-0.005)), **hers); shell = middle.cut(core.grow(0.005)); organ('Anterior wall of uterus', whole(shell.keep(front), 0.08), **hers); organ('Posterior wall of uterus', whole(shell.keep(back), 0.08), **hers)
    organ('Fundus of uterus', whole(hollow.keep(past(5)).cut(horn.grow(0.03), horn.mirror().grow(0.03)), 0.06), **hers); both('Cornua', horn.cut(womb_cavity().grow(0.05)), **hers, voxel=0.05)
    organ('Internal cervical os', ring(line[2], along(2), 0.24, 0.09), **hers, voxel=0.03); mouth = line[0] - 0.42 * along(0); organ('External cervical os', ellipsoid(mouth, (0.4, 0.15, 0.12), axes=[(1, 0, 0), numpy.cross(along(0), (1, 0, 0)), along(0)]).cut(ellipsoid(mouth, (0.28, 0.05, 0.4), axes=[(1, 0, 0), numpy.cross(along(0), (1, 0, 0)), along(0)])), **hers, voxel=0.03)
    collar = solid.grow(0.3).cut(solid.grow(0.03)).keep(past(1, -0.1)).keep(Shape(lambda p: (p - line[1]) @ along(1) - 0.5, [-FAR] * 3, [FAR] * 3), k=0.1); organ('Cervicovaginal junction', collar.cut(*rectum), **hers, voxel=0.05)
    organ('Vagina', whole(vault.cut(solid.grow(0.03), collar.grow(0.03), *rectum), 0.06), **hers)

    # ---- tubes, ovaries and their folds
    pipe_wall = tube(TUBE[:7], [0.17, 0.17, 0.2, 0.3, 0.38, 0.42, 0.42]); share = lambda k: unit(vec(TUBE[k + 1]) - vec(TUBE[k - 1]))
    first = lambda k, sign: Shape(lambda p: sign * ((p - vec(TUBE[k])) @ share(k)) + 0.01, [-FAR] * 3, [FAR] * 3)
    organ('Left isthmus of fallopian tube', tube(TUBE[:4], [0.18, 0.17, 0.2, 0.3]).cut(horn.grow(0.02)).keep(first(2, 1)), **hers, voxel=0.045); organ('Left ampulla of uterine tube', tube(TUBE[1:8], [0.17, 0.2, 0.3, 0.38, 0.42, 0.42, 0.5]).keep(first(2, -1).join(half((4.6, 0, 0), (-1, 0, 0)))).keep(first(6, 1).join(half((0, 0, -0.2), (0, 0, -1)))), **hers, voxel=0.05)
    trumpet = funnel(0).cut(sweep(TUBE[6:] + [tuple(vec(TUBE[-1]) + 0.4 * (vec(TUBE[-1]) - vec(TUBE[-2])))], [0.12, 0.24, 0.6, 0.87], cap=0.05)).keep(first(6, -1)); organ('Left uterine tube infundibulum', trumpet, **hers, voxel=0.045)
    organ('Left fimbriae of uterine tube', whole(fringe().cut(trumpet.grow(0.01), OVARY.grow(0.02)), 0.035), **hers, voxel=0.035); both('Abdominal ostium of uterine tube', ring(TUBE[7], share(7), 0.29, 0.07), **hers, voxel=0.03)
    organ('Left ovary', OVARY.rough(0.045, 0.55, 54), **hers)
    fold = dict(hers, voxel=0.045); clear = [solid.grow(0.04), pipe_wall.grow(0.03), horn.grow(0.03), OVARY.grow(0.06)]
    hem = [(2.9, 88.45, 0.3), (3.6, 88.25, 0.2), (4.3, 88.2, 0.12), (5.0, 88.4, 0.05)]
    organ('Left mesosalpinx', whole(sheet([[(2.8, 89.2, 0.65), (3.6, 89.35, 0.8), (4.4, 89.4, 0.8), (5.1, 89.75, 0.5)], [(2.85, 88.85, 0.5), (3.6, 88.8, 0.5), (4.35, 88.8, 0.45), (5.05, 89.05, 0.3)], hem], 0.16, along=110, across=50).cut(*clear), 0.08), **fold)
    wing = sheet([[(1.9, 88.35, 0.1), *[vec(p) - vec(0, 0.12, 0.02) for p in hem]], [(1.55, 87.6, -1.3), (2.6, 87.35, -1.2), (3.6, 87.15, -1.0), (4.1, 87.2, -0.9), (4.65, 87.6, -0.9)], [(1.2, 86.7, -2.7), (2.3, 86.3, -2.6), (3.3, 86.15, -2.6), (4.0, 86.2, -2.5), (4.5, 86.55, -2.4)]], 0.18, along=150, across=130)
    both('Broad ligament', whole(fit(wing.cut(*clear, sac_hers.grow(0.05), *[u.grow(0.04) for u in ureters[:1]]), bones(wing)), 0.08), **fold)
    organ('Left mesovarium', whole(sheet([[(4.25, y, 0.02 + 0.1 * (y - 88.2)), (4.25, y + 0.03, -0.2), (4.25, y + 0.06, -0.6)] for y in (87.7, 88.15, 88.6)], 0.15, along=40, across=50).cut(OVARY.grow(0.03), wing.grow(0.02)), 0.08), **fold)
    organ('Left ovarian ligament', whole(tube([(2.15, 88.5, 0.05), (3.0, 87.7, -0.4), (3.8, 87.15, -0.85), (4.35, 86.95, -1.15)], [0.15, 0.12, 0.12, 0.14]).cut(solid.grow(0.03), OVARY.grow(0.03)), 0.045), **fold)
    organ('Left suspensory ligament of ovary', whole(sweep([(4.5, 89.3, -1.2), (4.15, 90.4, -0.7), (3.85, 91.8, -0.3), (3.65, 93.0, 0.25)], [0.16, 0.2, 0.2, 0.26], [0.1, 0.12, 0.12, 0.14], side=(0, 0, 1)).cut(OVARY.grow(0.03), fringe().grow(0.03), funnel(0.03)), 0.045), **fold)
    organ('Left round ligament of uterus', tube([(2.25, 88.75, 1.0), (3.4, 88.2, 1.9), (4.35, 87.95, 3.0), (4.75, 87.95, 4.3), (4.5, 87.5, 5.05), (3.5, 86.5, 5.75), (2.45, 85.2, 6.15), (1.95, 83.6, 6.05), (1.75, 82.2, 5.5)], [0.2, 0.17, 0.16, 0.16, 0.16, 0.16, 0.16, 0.14, 0.09]).cut(solid.grow(0.03), horn.grow(0.03)), **fold)
    strands = [sweep([(0.95, 87.2 - 0.15 * k, -3.05 - 0.08 * k), (2.4, 86.95 - 0.28 * k, -3.0 - 0.06 * k), (3.8 - 0.04 * k, 87.05 - 0.25 * k, -2.85 - 0.05 * k), (4.6 - 0.07 * (k - 1.5) ** 2, 87.5 - 0.35 * k, -2.5 - 0.1 * k)], [0.2, 0.18, 0.23, 0.17], [0.13, 0.1, 0.1, 0.09], side=(0, 1, 0), cap=0.9) for k in range(5)]      # a fan of fibres to the side wall
    organ('Left cardinal ligament of uterus', whole(fit(join(*strands, k=0.12).cut(solid.grow(0.03), collar.grow(0.03), vault.grow(0.03), *[u.grow(0.05) for u in ureters[:1]]), bones(wing)), 0.06), **fold)
    organ('Left uterosacral ligament', fit(sweep([(1.0, 87.25, -3.7), (2.15, 87.9, -4.6), (2.65, 88.9, -5.6), (2.5, 90.0, -6.3)], [0.3, 0.3, 0.32, 0.4], [0.12, 0.12, 0.12, 0.12], side=(0, 1, 0)).cut(solid.grow(0.03), collar.grow(0.03), *rectum), bones(solid.grow(3))), **fold)
    organ('Uterovesical pouch', whole(sheet([[(x, 87.55 - 0.02 * x * x, -1.75), (x, 86.95 - 0.03 * x * x, -1.45), (x, 87.05 - 0.05 * x * x, -0.4), (x, 87.05 - 0.06 * x * x, 1.0), (x * 0.8, 86.75 - 0.06 * x * x, 2.1)] for x in (-2.6, -1.3, 0, 1.3, 2.6)], 0.16, along=130, across=150).keep(ellipsoid((0, 87, 0.1), (2.75, 3, 2.15)), k=0.1).cut(solid.grow(0.03), sac_hers.grow(0.03)), 0.08), **fold)

    # ---- the outer parts
    shaft = clitoris_body(); opening = ellipsoid((0, 79.4, -0.85), (0.47, 1.2, 0.62)); lip = inner_lip()
    organ('Body of clitoris', shaft, **hers, voxel=0.04); organ('Glans of clitoris', GLANS_HERS.cut(shaft.grow(0.02)), **hers, voxel=0.03)
    crus = tube([(0.2, 82.1, 3.1), (1.45, 82.2, 2.2), (2.5, 81.55, 0.9), (3.25, 80.95, -0.35), (3.6, 80.7, -0.9)], [0.24, 0.34, 0.38, 0.34, 0.22]); organ('Left crus of clitoris', fit(crus, bones(crus)).cut(shaft.grow(0.02), Shape(lambda p: p[:, 0] - 0.02, [-FAR] * 3, [0.02, FAR, FAR])), **hers, voxel=0.05)
    bulb = sweep([(0.2, 81.2, 3.0), (0.5, 80.9, 2.3), (0.84, 80.5, 1.2), (1.06, 80.2, 0.0), (1.08, 80.02, -1.15)], [0.1, 0.17, 0.27, 0.36, 0.38], [0.14, 0.24, 0.4, 0.52, 0.46]); organ('Left bulb of vestibule', bulb.cut(vault.grow(0.04), pipe_hers.grow(0.04), crus.grow(0.04)), **hers, voxel=0.05)
    organ('Prepuce of clitoris', whole(hood().cut(lip.grow(0.01), lip.mirror().grow(0.01), k=0.05), 0.03), **hers, voxel=0.025)
    organ('Left labium minus', whole(lip.cut(GLANS_HERS.grow(0.04)), 0.05), **hers, voxel=0.04)
    dish = plate([(0.12, 3.7), (0.5, 2.0), (0.76, 0.7), (0.76, -0.8), (0.25, -1.8), (-0.25, -1.8), (-0.76, -0.8), (-0.76, 0.7), (-0.5, 2.0), (-0.12, 3.7)], 0.13, origin=(0, 79.42, 0), right=(1, 0, 0), up=(0, 0, 1), bulge=lambda x, z: -0.35 * (0.5 - x * x))
    organ('Vestibule of vagina', whole(dish.cut(opening, pipe_hers.grow(0.02), ball(URETHRA_HERS[-1], 0.27), GLANS_HERS.grow(0.04), hood().grow(0.03), lip.grow(0.02), lip.mirror().grow(0.02)), 0.04), **hers, voxel=0.04)
    organ('External urethral orifice', ring((0, 79.42, 1.15), (0, 1, 0.1), 0.17, 0.075), **hers, voxel=0.025)
    organ('Hymen', disc((0, 79.5, -0.85), (0, 1, 0.04), 0.45, 0.08, 0.06).scale((1, 1, 1.32), about=(0, 79.5, -0.85)).cut(sweep([(0, 79.1, -0.75), (0, 79.9, -0.75)], [0.25, 0.25], [0.36, 0.36])).cut(vault.grow(0.02)), **hers, voxel=0.03)
    organ('Left greater vestibular gland', ellipsoid((0.98, 79.95, -1.95), (0.27, 0.33, 0.36)).join(tube([(0.95, 79.8, -1.7), (0.8, 79.55, -1.2)], [0.1, 0.07]), k=0.1).rough(0.02, 0.3, 55).cut(bulb.grow(0.03), vault.grow(0.03)), **hers, voxel=0.03)
    organ('Left paraurethral gland', ellipsoid((0.38, 80.1, 0.95), (0.13, 0.62, 0.2)).cut(pipe_hers.grow(0.02), bulb.grow(0.03)), **hers, voxel=0.03)
    breast(body, organ)


def breast(body, organ):
    more = dict(only='female', group='breast'); flesh = mound(); a = unit(numpy.cross((0, 1, 0), OUTWARD)); b = numpy.cross(OUTWARD, a); heart = vec(8.6, 126.4, 10.8)
    peak = onto(flesh, heart, OUTWARD); at = lambda deep, out, turn: peak - deep * OUTWARD + out * (numpy.cos(turn) * a + numpy.sin(turn) * b)
    teat = cone(peak - 0.4 * OUTWARD, peak + 0.41 * OUTWARD, 0.6, 0.47).cut(*[ball(peak + 0.91 * OUTWARD + 0.22 * (numpy.cos(t) * a + numpy.sin(t) * b), 0.1) for t in numpy.arange(6) * numpy.pi / 3], k=0.08)
    reach = Shape(lambda p: numpy.linalg.norm(numpy.cross(p - peak, OUTWARD), axis=1) - 1.95, peak - 2.6, peak + 2.6)
    organ('Left areola', flesh.grow(0.08).cut(flesh.grow(-0.09)).keep(reach, k=0.12).cut(teat.grow(0.02)), **more); organ('Left nipple', teat, **more, voxel=0.04)
    organ('Left areolar tubercles', join(*[ball(onto(flesh, heart, at(0, 1.35 + 0.12 * numpy.sin(5 * k), 2 * numpy.pi * k / 11) - heart) + 0.05 * OUTWARD, 0.115) for k in range(11)]).cut(flesh.grow(0.07)), **more, voxel=0.03)
    turns = [2 * numpy.pi * (k + 0.14 * numpy.sin(k * 2.1)) / 16 for k in range(16)]; lobes, ducts, sinuses = [], [], []
    for k, t in enumerate(turns):
        far = 2.95 + 0.3 * numpy.sin(1.7 * k); low = 0.18 * numpy.cos(2.3 * k)
        start, mid, end = at(1.9, 0.95, t), at(2.55 + low * 0.5, 0.55 * far + 0.35, t + 0.05), at(3.3 + low, far, t + 0.1 * numpy.sin(k)); side = -numpy.sin(t) * a + numpy.cos(t) * b
        lobes.append(sweep([start, mid, end], [0.15, 0.36, 0.56], [0.15, 0.32, 0.42], side=side, cap=0.75)); ducts.append(tube([at(1.95, 1.0, t), at(1.2, 0.62, t), at(0.55, 0.3, t), at(-0.45, 0.2, t)], [0.09, 0.075, 0.06, 0.05])); sinuses.append(sweep([at(1.28, 0.66, t), at(0.92, 0.47, t), at(0.6, 0.32, t)], [0.05, 0.135, 0.05]))
    gland = join(*lobes, k=0.05).rough(0.065, 0.45, 61).join(ring(at(1.95, 0, 0), OUTWARD, 1.0, 0.13), k=0.1).keep(behind_breast(0.45), k=0.2); organ('Left mammary lobes', whole(gland, 0.06), **more)
    pool = join(*sinuses); organ('Left main lactiferous ducts', join(*ducts, k=0.03).cut(pool.grow(0.005), gland.grow(0.01)), **more, voxel=0.03); organ('Left main lactiferous sinuses', pool, **more, voxel=0.03)
    straps = []
    for k in range(12):      # fibrous sheets from the muscle's cover, between the lobes, to the skin
        t = 2 * numpy.pi * (k + 0.5) / 12; skin = onto(flesh, heart, at(1.0, 2.6, t) - heart); skin = skin - 0.22 * unit(skin - heart); inner = at(3.9, 2.2, t); side = -numpy.sin(t) * a + numpy.cos(t) * b
        straps.append(sheet([[inner + side * w * 0.45, inner * 0.6 + skin * 0.4 + side * (w * 0.3 + 0.14 * (-1) ** k), inner * 0.25 + skin * 0.75 + side * (w * 0.5 - 0.08 * (-1) ** k), skin + side * w * 0.85 + 0.12 * (0.36 - w * w) * OUTWARD] for w in (-0.6, -0.3, 0, 0.3, 0.6)], 0.13, along=90, across=36))
    organ('Left suspensory ligaments', join(*straps).cut(gland.grow(0.03)).keep(flesh.grow(-0.02)).keep(behind_breast(0.1)), **more, voxel=0.045)
    room = sweep([at(0.75, 0, 0), at(1.9, 0, 0), at(3.0, 0, 0), at(3.75, 0, 0)], [1.0, 2.2, 3.75, 3.9], side=a, cap=0.25).keep(behind_breast(0.4), k=0.2)
    organ('Fat of left breast', whole(flesh.keep(behind_breast(0.05), k=0.3).cut(room, k=0.2).cut(teat.grow(0.02), reach.keep(flesh.cut(flesh.grow(-0.11)))), 0.15), **more, voxel=0.12)
