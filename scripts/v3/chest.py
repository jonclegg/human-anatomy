# The windpipe, the bronchi as one branching tree, and the five lobes of the lungs. (The larynx is in throat.py.)
# The lungs are the room inside the ribs, less what lies between them (the heart, the great vessels, the spine) and what bulges up from below (the diaphragm), then split along their fissures.
import functools
import numpy
from scipy.spatial import cKDTree
from shapes import *
import heart


# ---- the diaphragm's upper surface: two domes, the right one higher, and the flat middle the heart rests on
def DIAPHRAGM_DOME(x, z):
    """how high the top of the diaphragm stands at these places (cm above the ground); the diaphragm's own thickness lies below it.
    Each dome is flat on top and falls away faster and faster to the ribs: little in front (to the 6th rib and its cartilage), far at the side and behind"""
    x, z = numpy.asarray(x, float), numpy.asarray(z, float)
    def dome(top, middle, reach, drop, power):      # reach and drop: toward the midline, outward, forward, backward
        out = (x - middle[0]) * numpy.sign(middle[0] + 1e-9); a = (out / numpy.where(out < 0, reach[0], reach[1])) ** 2; b = ((z - middle[1]) / numpy.where(z > middle[1], reach[2], reach[3])) ** 2; far = a + b + 1e-9
        return top - (numpy.where(out < 0, drop[0], drop[1]) * a + numpy.where(z > middle[1], drop[2], drop[3]) * b) / far * far ** (power / 2)
    right, left, middle = dome(126.0, (-6.1, 1.0), (5.9, 6.7, 9.2, 8.5), (6.0, 9.5, 4.4, 9.5), 3.0), dome(124.1, (8.3, 1.0), (5.5, 4.4, 8.8, 8.3), (6.0, 8.5, 2.7, 8.5), 3.0), dome(122.9, (0.7, 1.8), (9.0, 9.0, 8.4, 6.9), (3.0, 3.0, 2.3, 6.0), 3.0)
    def higher(a, b, k=2.8): h = numpy.maximum(k - numpy.abs(a - b), 0) / k; return numpy.maximum(a, b) + h * h * k / 4
    return higher(higher(right, middle), left)
def below_diaphragm(gap):
    """everything at least this far below the top of the diaphragm: the room for the liver and the stomach"""
    over = above_diaphragm(-gap); return Shape(lambda p: -over.f(p), over.lo, over.hi)
def above_diaphragm(gap):
    """everything more than this far above the diaphragm"""
    def f(p):
        y = DIAPHRAGM_DOME(p[:, 0], p[:, 2]); e = 0.1; dx, dz = (DIAPHRAGM_DOME(p[:, 0] + e, p[:, 2]) - y) / e, (DIAPHRAGM_DOME(p[:, 0], p[:, 2] + e) - y) / e; return (y - p[:, 1]) / numpy.sqrt(1 + dx * dx + dz * dz) + gap
    return Shape(f, [-FAR] * 3, [FAR] * 3)


# ---- the room inside the ribs, level by level: height, half its width, how far it reaches in front and behind
ROOM = [(144, 4.8, -0.8, -3.2), (141.5, 6.3, 0.8, -4.9), (139.5, 7.5, 2.1, -5.8), (138, 8.3, 3.25, -6.4), (136.5, 9.25, 4.6, -6.9), (134.7, 10.1, 5.6, -7.35), (133, 10.85, 6.45, -7.7), (131.5, 11.45, 7.15, -7.95), (129.5, 12.1, 8.0, -8.2), (125.5, 12.7, 9.5, -8.2), (121, 13.0, 9.8, -7.35), (117, 12.9, 9.2, -6.65), (113, 12.6, 8.4, -6.5)]
def chest_room():
    levels = numpy.array(ROOM); middle = [(0, y, (front + back) / 2) for y, _, front, back in ROOM]
    return sweep(middle, levels[:, 1], (levels[:, 2] - levels[:, 3]) / 2, power=[2, 2, 2, 2, 2, 2, 2, 2.05, 2.15, 2.3, 2.3, 2.3, 2.3], cap=0.2)
DESCENDING_AORTA = [heart.AORTA_ARCH[-1], (2.05, 131, -4.0), (1.45, 126, -3.9), (0.95, 121, -2.6)]        # only a guide here: the groove it presses in the left lung
def between_the_lungs(side):
    """what keeps the lungs apart, smoothed over as the pleura does; side: 1 left, -1 right"""
    spine = sweep([(0, 145, -2.8), (0, 140, -4.2), (0, 135, -5.6), (0, 130, -6.5), (0, 124, -6.6), (0, 115, -5.6)], 2.0, 2.5)
    heads = sweep([(1.9 * side, 134.5, -6.6), (2.3 * side, 131, -7.1), (2.4 * side, 127, -7.0), (2.5 * side, 123.3, -6.6), (2.6 * side, 119.5, -6.0), (2.8 * side, 116, -5.3)], [1.0, 1.4, 1.5, 1.7, 1.7, 1.6], [1.6, 2.3, 2.5, 2.7, 2.7, 2.6])            # the heads and necks of the ribs
    middle = sweep([(0, 146, 0), (0, 141, 1.0), (0, 137, 3), (0, 131, 5), (0, 126, 5), (0, 122.5, 5), (0, 118, 5), (0, 112, 5)], [2.4, 1.9, 1.3, 0.8, 1.2, 2.6, 4.4, 5.6], [4, 6, 9, 13, 13, 13, 13, 13], power=4)
    below_heart = sweep([(-2.0, 122.6, 2.0), (2.0, 122.2, 3.0), (6.3, 122.4, 4.2)], [1.9, 2.2, 1.7], [3.0, 4.5, 3.6], side=(0, 1, 0)); behind_heart = sweep([(0.4, 134, -3.6), (0.4, 126, -3.8), (0.4, 115, -3.4)], [1.9, 2.3, 2.6], 2.8); middle = middle.join(below_heart, k=2.0).join(behind_heart, k=1.2)
    vessels = [heart.ARCH_OUTER, heart.TRUNK_OUTER, sweep(DESCENDING_AORTA, 1.15)] if side > 0 else [
        heart.AORTA_OUTER, sweep(heart.SUPERIOR_VENA_CAVA, 1.0), sweep([(-1.8, 137.4, 2.0), (-2.6, 140.5, 1.2)], 0.9), sweep([(-1.6, 136.3, 0.6), (-1.7, 136.5, -1.4), (-1.2, 136.0, -3.6), (-0.9, 128, -4.2)], 0.4)]
    vessels += [sweep([(1.2, 138.5, 0.2), (1.2, 135, 0.8), (1.4, 132, 1.4)], [1.8, 2.0, 2.0], [2.6, 3.4, 3.0]), ellipsoid((3.1, 132.5, 2.1), (1.6, 1.4, 1.8))]                # the great vessels lie in one bundle, with no lung between them
    if side > 0: vessels.append(sweep([(3.0, 134.7, 2.3), (2.9, 134.8, 0.8), (3.5, 134.8, -0.2), (4.6, 134.2, -1.8)], [1.15, 1.15, 1.05, 0.95]))
    return heart.SOLID_HEART.grow(0.3).join(middle, k=1.2).join(spine.join(heads, k=1.5), TRACHEA_OUTER.grow(0.15), *[v.grow(0.12) for v in vessels], k=0.7)

# ---- the windpipe: sixteen or so rings, open at the back, in a tube flat behind
TRACHEA = [(0.0, 146.05, 0.85), (-0.03, 143, 0.2), (-0.25, 139.5, -0.6), (-0.33, 137.6, -1.05), (-0.3, 136.2, -1.35)]
_down = unit(vec(TRACHEA[-1]) - TRACHEA[0]); _behind = unit(vec(0, 0, -1) + _down[2] * _down)
_flat = lambda out: half(vec(TRACHEA[2]) + _behind * out, _behind)
TRACHEA_OUTER = sweep(TRACHEA, 1.0, 0.92, cap=0.15).keep(_flat(0.62), k=0.35)
def trachea():
    def ringed(p):
        t = (p - TRACHEA[0]) @ _down; back = (p - TRACHEA[2]) @ _behind; wave = numpy.clip(1.3 * numpy.cos(2 * numpy.pi * t / 0.6) + 0.35, 0, 1); return TRACHEA_OUTER.f(p) - 0.1 * wave * numpy.clip((0.5 - back) / 0.15, 0, 1)
    lumen = sweep([vec(TRACHEA[0]) - _down * 0.6, *TRACHEA, vec(TRACHEA[-1]) + _down * 0.6], 0.82, 0.74, cap=0.15).keep(_flat(0.46), k=0.3); ends = half(TRACHEA[0], -_down), half((0, 135.95, 0), (0, -1, 0))
    return Shape(ringed, TRACHEA_OUTER.lo - 0.12, TRACHEA_OUTER.hi + 0.12).cut(lumen).keep(ends[0]).keep(ends[1])

# ---- the lungs
def hollow_at_the_root(side):
    """the hilum: the hollow on the inner side where the bronchus and the vessels go in"""
    return ellipsoid((3.3, 132.0, -1.5), (1.9, 3.4, 2.1)) if side > 0 else ellipsoid((-2.8, 132.0, -1.4), (1.8, 3.5, 2.1))
def lung(side):
    s = numpy.array([side, 1, 1.0]); peak = sweep([vec(4.3, 141.0, -1.9) * s, vec(5.2, 138.3, -0.9) * s, vec(6.5, 134, 0.5) * s, vec(7, 126, 0.9) * s, vec(7, 110, 0.9) * s], [2.25, 3.9, 6.8, 9.5, 9.5], [2.6, 4.9, 8.7, 12, 12], cap=0.95)
    lower_edge = Shape(lambda p: (116.8 + 1.05 * numpy.logaddexp(0, (p[:, 2] - 4.2) * 2) / 2 - p[:, 1]) * 0.72, [-FAR] * 3, [FAR] * 3)      # its lower edge climbs toward the front
    own_side = half((0.75 * side, 0, 0), (-side, 0, 0))
    out = chest_room().keep(peak, k=1.4).keep(own_side, k=0.9).keep(above_diaphragm(0.05), k=0.35).keep(lower_edge, k=0.7).cut(between_the_lungs(side), k=0.8).cut(hollow_at_the_root(side), k=0.7)
    if side > 0: out = out.cut(ellipsoid((2.0, 126.2, 9.4), (3.9, 4.4, 5.5)).join(ellipsoid((0.6, 121.5, 8.5), (3.5, 3.6, 5)), ellipsoid((0.9, 131.0, 7.5), (2.1, 4.6, 3.5)), ellipsoid((4.6, 120.3, 9.2), (3.4, 2.3, 3.0)), k=1.0), k=1.0)                                                        # the cardiac notch; the tongue below it is the lingula
    return out
LUNGS = {1: lung(1), -1: lung(-1)}
def slit(height, slant):
    """the surface of a fissure as a Shape, less than 0 below it: height(x, z)"""
    return Shape(lambda p: (p[:, 1] - height(p[:, 0], p[:, 2])) / numpy.hypot(1, slant), [-FAR] * 3, [FAR] * 3)
LEFT_OBLIQUE = slit(lambda x, z: 134.9 - 0.76 * (z + 7.5) - 0.05 * (x - 6), 0.76)
RIGHT_OBLIQUE = slit(lambda x, z: 134.5 - 0.75 * (z + 8) + 0.05 * (x + 6), 0.75)
RIGHT_HORIZONTAL = slit(lambda x, z: 131.2 - 0.17 * (z + 4) + 0.2 * numpy.sin(x * 0.5), 0.17)
NARROW = 0.06                                                                                                                              # half the gap of a fissure
under = lambda surface: Shape(lambda p: surface.f(p) + NARROW, surface.lo, surface.hi)
over = lambda surface: Shape(lambda p: NARROW - surface.f(p), surface.lo, surface.hi)
def lobes():
    left, right, k = LUNGS[1], LUNGS[-1], 0.25
    return {'Superior lobe of left lung': left.keep(over(LEFT_OBLIQUE), k=k), 'Inferior lobe of left lung': left.keep(under(LEFT_OBLIQUE), k=k),
            'Superior lobe of right lung': right.keep(over(RIGHT_OBLIQUE), k=k).keep(over(RIGHT_HORIZONTAL), k=k), 'Middle lobe of right lung': right.keep(over(RIGHT_OBLIQUE), k=k).keep(under(RIGHT_HORIZONTAL), k=k), 'Inferior lobe of right lung': right.keep(under(RIGHT_OBLIQUE), k=k)}
LOBES = lobes()

# ---- the bronchi: name -> its line from the parent's to its own end, thick at the start and the end
MAIN = {
    'Right main bronchus': ([(-0.45, 136.15, -1.35), (-0.9, 135.55, -1.45), (-1.8, 134.75, -1.65)], 0.76, 0.68),
    'Left main bronchus': ([(-0.1, 136.15, -1.35), (0.6, 135.4, -1.45), (2.3, 134.0, -1.65), (4.3, 132.65, -1.85)], 0.7, 0.58),
    'Right superior lobar bronchus': ([(-1.5, 134.95, -1.6), (-2.3, 135.1, -1.65), (-3.15, 135.15, -1.65)], 0.5, 0.45),
    'Right intermediate bronchus': ([(-1.75, 134.8, -1.65), (-2.45, 133.5, -1.95), (-3.2, 131.75, -2.15)], 0.62, 0.55),
    'Right middle lobar bronchus': ([(-3.0, 132.1, -2.05), (-3.8, 131.2, -1.0), (-4.55, 130.4, 0.05)], 0.42, 0.36),
    'Right inferior lobar bronchus': ([(-3.15, 131.85, -2.1), (-3.75, 129.8, -2.6), (-4.4, 128.0, -3.2), (-5.0, 126.2, -4.1)], 0.54, 0.38),
    'Left superior lobar bronchus': ([(4.1, 132.75, -1.8), (5.5, 132.95, -1.35), (6.8, 132.75, -0.6), (7.9, 132.0, 0.1)], 0.5, 0.36),
    'Left inferior lobar bronchus': ([(4.15, 132.7, -1.85), (5.1, 131.4, -2.1), (6.2, 129.9, -2.2), (7.4, 128.6, -2.1)], 0.54, 0.4)}
# each segment's bronchus: parent, the share of the parent it leaves at, where it ends, its radius, its lobe
SEGMENTS = {
    'Apical segmental bronchus of right lung': ('Right superior lobar bronchus', 0.85, (-3.9, 141.9, -1.0), 0.3, 'Superior lobe of right lung'),
    'Posterior segmental bronchus of right lung': ('Right superior lobar bronchus', 0.95, (-8.6, 137.4, -5.6), 0.3, 'Superior lobe of right lung'),
    'Anterior segmental bronchus of right lung': ('Right superior lobar bronchus', 1.0, (-6.9, 134.4, 5.2), 0.31, 'Superior lobe of right lung'),
    'Lateral segmental bronchus of right lung': ('Right middle lobar bronchus', 1.0, (-11.3, 127.9, 3.2), 0.27, 'Middle lobe of right lung'),
    'Medial segmental bronchus of right lung': ('Right middle lobar bronchus', 1.0, (-5.9, 127.4, 7.3), 0.27, 'Middle lobe of right lung'),
    'Superior segmental bronchus of right lung': ('Right inferior lobar bronchus', 0.1, (-7.4, 131.2, -7.0), 0.31, 'Inferior lobe of right lung'),
    'Medial basal segmental bronchus of right lung': ('Right inferior lobar bronchus', 0.42, (-3.6, 125.3, -2.2), 0.26, 'Inferior lobe of right lung'),
    'Anterior basal segmental bronchus of right lung': ('Right inferior lobar bronchus', 0.6, (-11.2, 124.3, 0.1), 0.29, 'Inferior lobe of right lung'),
    'Lateral basal segmental bronchus of right lung': ('Right inferior lobar bronchus', 0.8, (-11.6, 120.3, -2.9), 0.29, 'Inferior lobe of right lung'),
    'Posterior basal segmental bronchus of right lung': ('Right inferior lobar bronchus', 1.0, (-6.2, 119.0, -6.3), 0.31, 'Inferior lobe of right lung'),
    'Apicoposterior segmental bronchus of left lung': ('Left superior lobar bronchus', 0.45, (5.3, 141.6, -2.2), 0.32, 'Superior lobe of left lung'),
    'Anterior segmental bronchus of left lung': ('Left superior lobar bronchus', 0.6, (6.8, 135.2, 5.4), 0.3, 'Superior lobe of left lung'),
    'Superior lingular segmental bronchus of left lung': ('Left superior lobar bronchus', 1.0, (10.2, 129.4, 6.7), 0.26, 'Superior lobe of left lung'),
    'Inferior lingular segmental bronchus of left lung': ('Left superior lobar bronchus', 1.0, (9.3, 125.4, 8.1), 0.26, 'Superior lobe of left lung'),
    'Superior segmental bronchus of left lung': ('Left inferior lobar bronchus', 0.22, (6.8, 131.3, -7.1), 0.31, 'Inferior lobe of left lung'),
    'Medial basal segmental bronchus of left lung': ('Left inferior lobar bronchus', 0.7, (4.8, 119.5, -5.9), 0.26, 'Inferior lobe of left lung'),
    'Anterior basal segmental bronchus of left lung': ('Left inferior lobar bronchus', 0.95, (11.7, 124.4, 3.9), 0.25, 'Inferior lobe of left lung'),
    'Anteromedial basal segmental bronchus of left lung': ('Left inferior lobar bronchus', 0.9, (10.9, 119.8, 2.6), 0.29, 'Inferior lobe of left lung'),
    'Lateral basal segmental bronchus of left lung': ('Left inferior lobar bronchus', 1.0, (11.8, 118.9, -2.9), 0.28, 'Inferior lobe of left lung'),
    'Posterior basal segmental bronchus of left lung': ('Left inferior lobar bronchus', 1.0, (8.9, 119.4, -6.0), 0.29, 'Inferior lobe of left lung')}
def grow_tree(name, seed):
    """a segment's bronchus and its branches: [(points, radius at the start, radius at the end)], each point kept inside its lobe"""
    parent, share, end, radius, lobe = SEGMENTS[name]; line, s, way = curve(MAIN[parent][0]); i = int(share * (len(line) - 1)); start, onward = line[i], way[i]; end = vec(end); chance = numpy.random.default_rng(seed); room = LOBES[lobe]
    def inside(points, deep=0.45, back=None):
        points = numpy.array(points); back = start if back is None else numpy.array(back)
        for _ in range(8): points -= slope(room, points, 0.1) * numpy.clip(room.f(points) + deep, 0, 0.6)[:, None]
        for _ in range(12): points += (room.f(points) > -0.2)[:, None] * 0.15 * (back - points)          # one that found no room goes back the way it came
        return points
    far = numpy.linalg.norm(end - start); trunk = curve([start, start + (onward * 0.5 + unit(end - start) * 0.7) * far * 0.22, start + (end - start) * 0.62 + chance.normal(size=3) * 0.04 * far, end], count=60)[0]
    stops = trunk[[0, 10, 20, 30, 40, 50, 59]]; stops[2:] = inside(stops[2:], 0.4); trunk = curve(stops, count=60)[0]; out = [(trunk[::6].tolist() + [trunk[-1]], radius, 0.12)]
    leaving = []
    for k, share in enumerate((0.3, 0.45, 0.6, 0.75)):
        i = int(share * 59); at = trunk[i]; ahead = unit(trunk[min(59, i + 3)] - trunk[i - 3]); aside = unit(numpy.cross(ahead, (0.31, 0.4, 0.86))); turn = chance.uniform(0, 0.8) + k * 2.3; aside = aside * numpy.cos(turn) + numpy.cross(ahead, aside) * numpy.sin(turn)
        reach = max(1.6, far * (0.5 - 0.07 * k) * chance.uniform(0.85, 1.15)); leaving.append((at, ahead, aside, reach, radius * (1 - 0.5 * share)))
    tips = inside([at + unit(ahead + aside * 0.75) * reach for at, ahead, aside, reach, _ in leaving], back=[l[0] for l in leaving]); twigs = []
    for k, ((at, ahead, aside, reach, size), tip) in enumerate(zip(leaving, tips)):
        branch = curve([at, at + (tip - at) * 0.4 + ahead * 0.1 * reach, tip], count=24)[0]; out.append((branch[[0, 4, 8, 12, 16, 20, 23]], size * 0.75, 0.095))
        for m, where in enumerate((10, 16)): twigs.append((branch[where], branch[where] + unit(ahead * 0.9 + numpy.cross(ahead, aside) * (0.8 if (k + m) % 2 else -0.8) + aside * 0.5) * reach * (0.5 - 0.15 * m), size * 0.52))
    for (at, _, size), tip in zip(twigs, inside([t[1] for t in twigs], back=[t[0] for t in twigs])): out.append((numpy.array([at, tip]), size, 0.085))
    return out
@functools.cache
def bronchial_lines():
    """name of a segmental bronchus -> its lines, as grow_tree gives them: the segment's artery and vein can run beside these"""
    return {name: grow_tree(name, 50 + k) for k, name in enumerate(SEGMENTS)}


def add(body):
    part = lambda name, shape, voxel, **more: body.add(name, shape, 'organs', 'respiratory', voxel=voxel, paired=False, **more)
    part('Trachea', trachea(), 0.06)
    # the main and lobar bronchi, each cut clear of the ones it springs from
    solid = {}
    for name, (line, thick, thin) in MAIN.items():
        shape = sweep(line, numpy.linspace(thick, thin, len(line)), cap=0.6)
        fine, share, _ = curve(line, step=0.03); finder, long = cKDTree(fine), 0.03 * len(fine)                                                                                     # the plates of cartilage in its wall, as rings
        beaded = Shape(lambda p, s=shape, finder=finder, share=share, long=long: s.f(p) - 0.045 * numpy.clip(1.3 * numpy.cos(2 * numpy.pi * share[finder.query(p)[1]] * round(long / 0.5)) + 0.3, 0, 1), shape.lo - 0.05, shape.hi + 0.05)
        earlier = [solid[n].grow(0.03) for n in solid if (solid[n].lo <= shape.hi).all() and (solid[n].hi >= shape.lo).all()]; solid[name] = beaded; part(name, beaded.cut(TRACHEA_OUTER.keep(half((0, 135.95, 0), (0, -1, 0))), *earlier), 0.055)
    for name, branches in bronchial_lines().items():
        tree = join(*[sweep(points, numpy.linspace(first ** 0.5, last ** 0.5, len(points)) ** 2, cap=0.7) for points, first, last in branches], k=0.1); part(name, tree.cut(*[solid[n] for n in solid if n == SEGMENTS[name][0]]), 0.05)
    for name, shape in LOBES.items(): part(name, shape.cut(*[solid[n].grow(0.05) for n in solid], k=0.2), 0.1)          # hollowed round the large bronchi at its root
