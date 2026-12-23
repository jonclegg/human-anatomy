# The bones of the leg and foot, with their joint cartilage. The hip bone is in trunkbones.py.
import numpy
from shapes import *

HIP = vec(8.35, 86.0, -0.75)          # centre of the head of the femur
KNEE = vec(7.45, 43.6, -2.7)
ANKLE = vec(7.3, 7.9, -3.6)
FEMUR_SHAFT = [(12.7, 80.6, -1.9), (12.3, 75, -1.2), (11.2, 67, -0.55), (10.0, 59, -0.7), (8.7, 51.5, -1.6), (7.75, 47.5, -2.2)]


def femur():
    shaft = sweep(FEMUR_SHAFT, [1.75, 1.45, 1.32, 1.38, 1.95, 2.9], [1.45, 1.35, 1.35, 1.32, 1.5, 1.7], cap=0.3)
    crest = sweep([(12.0, 75.5, -2.5), (11.0, 67, -1.95), (9.9, 59, -2.05), (9.1, 53.5, -2.6)], [0.3, 0.42, 0.4, 0.25], [0.35, 0.5, 0.45, 0.2])   # linea aspera, splitting toward each condyle
    lines = join(cone((9.4, 54.5, -2.45), (10.6, 48.4, -3.2), 0.32, 0.3), cone((9.2, 54.5, -2.45), (5.6, 48.6, -3.3), 0.32, 0.25), cone((11.9, 76, -2.45), (13.0, 80, -3.0), 0.35, 0.5), cone((11.8, 75.5, -2.4), (11.0, 78, -2.9), 0.3, 0.4), k=0.4)
    neck = sweep([HIP, (10.2, 84.3, -0.9), (12.3, 82.2, -1.5)], [1.75, 1.55, 2.3], [1.65, 1.25, 1.55], side=(0.55, 0.8, 0))
    great = join(ellipsoid((13.45, 81.7, -1.9), (1.3, 2.6, 1.95)), ellipsoid((13.0, 84.0, -2.9), (0.95, 1.35, 1.1)), k=1.0).cut(ball((12.1, 83.6, -3.3), 0.75), k=0.6)   # the pit behind its tip
    small = ellipsoid((10.75, 77.9, -2.85), (0.95, 1.25, 0.95), axes=[(1, 0.3, 0), (-0.3, 1, 0), (0, 0, 1)])
    crest2 = sweep([(12.9, 84.2, -3.5), (12.1, 81.2, -3.45), (11.0, 78.6, -3.2)], 0.42)
    line2 = sweep([(12.9, 83.2, -0.1), (11.6, 80.2, 0.0), (10.6, 77.8, -0.9)], [0.35, 0.3, 0.2])
    head = ball(HIP, 2.36).cut(ball(HIP + 2.5 * unit((-0.92, -0.25, -0.2)), 0.55), k=0.35)
    top = join(shaft, neck, great, k=1.3).join(small, k=0.9).join(crest2, line2, crest, lines, k=0.6).join(head, k=0.55)
    # the lower end: two condyles rolled back behind the shaft, a groove for the kneecap in front, a notch behind
    inner = join(ellipsoid((5.4, 45.55, -3.35), (1.62, 2.45, 2.55), axes=[(1, 0, 0.16), (0, 1, 0), (-0.16, 0, 1)]), ellipsoid((5.7, 46.2, -1.7), (1.65, 2.6, 1.85)), k=1.3)
    outer = join(ellipsoid((9.55, 45.7, -3.15), (1.55, 2.4, 2.45), axes=[(1, 0, -0.08), (0, 1, 0), (0.08, 0, 1)]), ellipsoid((9.35, 46.4, -1.25), (1.6, 2.7, 1.75)), k=1.3)
    knobs = join(ellipsoid((3.95, 47.0, -2.9), (0.75, 1.2, 1.1)), ellipsoid((10.95, 47.0, -2.9), (0.55, 1.0, 0.95)), ball((4.45, 48.6, -3.2), 0.5), k=0.8)   # epicondyles, adductor tubercle
    ends = join(inner, outer, k=0.9).join(knobs, k=0.9).join(ellipsoid((7.6, 47.9, -2.3), (2.9, 1.8, 1.65)), k=1.2)
    notch = sweep([(7.5, 42.6, -2.6), (7.5, 44.2, -4.0), (7.5, 46.3, -6.2)], [0.85, 1.0, 1.15], [1.15, 1.35, 1.2])
    groove = sweep([(7.75, 50.0, 1.75), (7.75, 47.0, 1.65), (7.6, 43.9, 0.55), (7.5, 42.0, -1.2)], [1.5, 1.4, 1.1, 0.7], [1.25, 1.3, 1.1, 0.8])
    return top.join(ends, k=1.3).cut(notch, k=0.5).cut(groove, k=0.8).rough(0.025, 1.6, 3)


def tibia():
    shaft = sweep([(7.5, 40.5, -2.7), (7.45, 36, -2.3), (7.05, 29, -2.35), (6.75, 21, -2.9), (6.8, 13.5, -3.45), (7.1, 9.8, -3.6)], [3.1, 1.95, 1.45, 1.25, 1.3, 2.0], [2.2, 1.95, 1.65, 1.4, 1.35, 1.8], three=[0.05, 0.13, 0.16, 0.14, 0.05, 0.02], phase=-82, cap=0.35)
    top = join(ellipsoid((5.65, 41.3, -3.2), (2.05, 1.9, 2.75)), ellipsoid((9.4, 41.35, -3.2), (2.05, 1.8, 2.5)), ellipsoid((7.5, 40.4, -1.7), (2.8, 2.6, 2.0)), k=1.4)
    top = top.keep(half((7.5, 42.45, -2.9), (0, 1, -0.12)), k=0.35)
    top = top.cut(ellipsoid((5.6, 43.2, -3.3), (1.5, 1.05, 2.0)), ellipsoid((9.4, 43.15, -3.2), (1.4, 0.95, 1.7)), k=0.3)
    spine = join(cone((7.0, 41.9, -3.0), (7.05, 42.95, -3.05), 0.6, 0.28), cone((8.05, 41.9, -3.1), (7.95, 42.85, -3.2), 0.55, 0.25), k=0.35)
    knob = join(ellipsoid((8.0, 37.2, -0.55), (1.0, 1.8, 0.75)), ellipsoid((8.0, 39.2, -0.55), (0.9, 1.2, 0.65)), k=0.8)      # tuberosity
    edge = sweep([(8.0, 35.5, -0.55), (7.5, 30, -0.75), (6.9, 23, -1.55), (6.45, 15.5, -2.4)], [0.35, 0.3, 0.27, 0.2])         # the shin's edge
    line = sweep([(9.4, 39.0, -4.6), (8.0, 35.8, -4.35), (6.9, 32.6, -4.0)], [0.35, 0.3, 0.2])                                  # soleal line
    foot = join(ellipsoid((7.35, 9.6, -3.65), (2.2, 1.9, 1.95)), ellipsoid((5.45, 8.75, -3.5), (0.72, 1.55, 1.35)), k=0.9)
    plafond = sweep([(6.2, 6.85, -3.65), (9.8, 6.85, -3.65)], 1.35, 1.75, side=(0, 1, 0))
    fibular = ball((9.95, 9.9, -4.1), 0.85)
    return shaft.join(top, k=1.6).join(spine, k=0.4).join(knob, k=0.9).join(edge, line, k=0.55).join(foot, k=1.4).cut(plafond, k=0.25).cut(fibular, k=0.5).rough(0.022, 1.5, 5)


def fibula():
    shaft = sweep([(11.55, 39.6, -4.3), (11.55, 36, -4.35), (11.3, 29, -4.45), (10.7, 20, -4.35), (10.1, 12, -4.35), (10.05, 9.0, -4.45)], [0.9, 0.55, 0.62, 0.6, 0.62, 0.85], [0.95, 0.6, 0.72, 0.68, 0.68, 1.0], three=0.13, phase=[80, 80, 60, 30, 10, 0][0], cap=0.4)
    head = join(ellipsoid((11.5, 40.1, -4.3), (1.0, 1.15, 1.15)), cone((11.6, 40.6, -4.7), (11.65, 41.45, -4.95), 0.5, 0.25), k=0.5)
    ankle = ellipsoid((9.95, 7.6, -4.6), (0.78, 2.05, 1.12)).cut(ellipsoid((8.85, 6.7, -5.2), (0.6, 0.7, 0.5)), k=0.3)
    return shaft.join(head, k=0.7).join(ankle, k=0.8).rough(0.018, 1.2, 7)


def patella():
    flat = plate([(-1.55, 0.95), (-0.85, 1.9), (0.0, 2.02), (0.95, 1.85), (1.95, 0.95), (1.8, -0.1), (0.95, -1.35), (0.05, -2.02), (-0.75, -1.35), (-1.65, -0.1)], lambda x, y: 0.78 - 0.05 * (x * x) - 0.05 * y * y, origin=(8.4, 44.45, 1.05), right=(1, 0, 0.0), round=0.5, bulge=lambda x, y: -0.06 * x * x - 0.03 * y * y)
    ridge = sweep([(8.2, 45.8, 0.35), (8.25, 43.6, 0.3)], [0.5, 0.4], 0.35)
    return flat.join(ridge, k=0.7).cut(ellipsoid((9.65, 44.8, -0.75), (1.2, 1.9, 1.0)), ellipsoid((7.0, 44.7, -0.65), (0.95, 1.7, 0.9)), k=0.35).rough(0.03, 0.8, 9)


# ---- the foot. Each small bone is a block with its joint faces hollowed or rounded where it meets its neighbours.
def calcaneus():
    body = sweep([(7.0, 3.55, -8.1), (7.4, 3.75, -6.2), (8.1, 3.75, -4.0), (9.1, 3.75, -2.6)], [1.35, 1.15, 1.2, 1.25], [2.05, 1.75, 1.55, 1.3], power=2.5, cap=0.5)
    heel = join(ellipsoid((6.85, 3.3, -8.0), (1.45, 2.15, 1.1)), ellipsoid((6.3, 1.65, -7.5), (0.85, 0.55, 0.9)), ellipsoid((7.9, 1.75, -7.3), (0.6, 0.5, 0.75)), k=0.8)
    shelf = join(ellipsoid((6.35, 4.95, -3.95), (1.1, 0.5, 0.95)), k=0.5)                        # sustentaculum tali
    saddle = ellipsoid((8.0, 5.35, -5.0), (1.15, 0.95, 1.15), axes=[(1, 0.1, 0.2), (0, 1, -0.4), (0, 0.4, 1)])
    front = ellipsoid((8.6, 4.8, -2.4), (0.95, 0.85, 0.75))
    return body.join(heel, k=1.0).join(shelf, k=0.7).join(saddle, k=0.8).join(front, k=0.7).cut(ellipsoid((8.7, 5.9, -3.5), (1.5, 0.75, 0.6)), k=0.4).rough(0.03, 0.9, 11)
def talus():
    dome = sweep([(5.9, 6.85, -4.0), (8.75, 6.85, -4.15)], [1.55, 1.6], [1.62, 1.62], side=(0, 1, 0), power=2.2, cap=0.25).cut(sweep([(7.35, 8.75, -6), (7.35, 8.95, -4), (7.3, 8.6, -2.0)], 0.55, 0.4), k=0.5)
    neck = sweep([(7.1, 6.5, -3.0), (6.9, 6.35, -1.9)], [1.15, 1.2], [0.95, 1.05]); head = ellipsoid((6.85, 6.2, -1.65), (1.35, 1.05, 1.0), axes=[(1, 0.25, 0), (-0.25, 1, 0), (0, 0, 1)])
    side = ellipsoid((9.05, 6.1, -4.3), (0.5, 0.75, 0.85)); tail = join(cone((7.4, 6.1, -5.4), (7.55, 5.95, -6.35), 0.6, 0.28), cone((6.6, 6.1, -5.3), (6.4, 5.9, -6.05), 0.5, 0.25), k=0.3)
    return dome.join(neck, k=0.7).join(head, k=0.6).join(side, tail, k=0.6)
def block(centre, half, axes, round=0.35, seed=0): return box(centre, half, axes, round).rough(0.035, 0.7, seed)
FORWARD = unit((0.22, 0.0, 1))      # the way the foot points

def ray_bone(base, head, wide, deep, waist, tip, seed, bow=0.25, up=(0, 1, 0)):
    """a metatarsal, metacarpal or toe or finger bone: a square base, a thin bowed shaft, a round head"""
    b, h = vec(base), vec(head); way = unit(h - b); lift = unit(vec(up) - (vec(up) @ way) * way); L = numpy.linalg.norm(h - b); side = numpy.cross(lift, way)
    shaft = sweep([b + way * 0.12 * L, b + way * 0.35 * L + lift * bow * 0.7, b + way * 0.62 * L + lift * bow, h - way * 0.12 * L], [wide * 0.85, waist, waist * 0.95, tip * 0.8], [deep * 0.85, waist, waist, tip * 0.85], side=side, cap=0.3)
    foot = sweep([b + way * wide * 0.25, b + way * wide * 0.95], [wide, wide * 0.8], [deep, deep * 0.8], side=side, power=3.0, cap=0.28)
    head_ = join(ellipsoid(h - way * tip * 0.75, (tip * 0.95, tip * 1.02, tip * 0.95), axes=[side, lift, way]), *[ellipsoid(h - way * tip * 0.8 - lift * tip * 0.55 + side * s * tip * 0.55, (tip * 0.45, tip * 0.5, tip * 0.75), axes=[side, lift, way]) for s in (-1, 1)], k=tip * 0.4)
    return shaft.join(foot, k=wide * 0.7).join(head_, k=tip * 0.7).rough(0.012, 0.5, seed)
def phalanx(base, head, wide, tip, seed, up=(0, 1, 0), waist=None):
    """a proximal or middle toe or finger bone: a hollowed base, a waisted shaft, a pulley at the end"""
    b, h = vec(base), vec(head); way = unit(h - b); lift = unit(vec(up) - (vec(up) @ way) * way); side = numpy.cross(lift, way); L = numpy.linalg.norm(h - b); w = waist or 0.62 * wide
    shaft = sweep([b + way * 0.1 * L, b + way * 0.3 * L, b + way * 0.65 * L, h - way * 0.12 * L], [wide * 0.92, w * 1.05, w, tip * 0.85], [wide * 0.78, w * 0.8, w * 0.72, tip * 0.66], side=side, cap=0.35)
    pulley = join(*[ellipsoid(h - way * tip * 0.6 + side * s * tip * 0.48, (tip * 0.52, tip * 0.74, tip * 0.66), axes=[side, lift, way]) for s in (-1, 1)], k=tip * 0.35)
    base_ = sweep([b + way * wide * 0.22, b + way * wide * 0.6], [wide, wide * 0.9], [wide * 0.86, wide * 0.75], side=side, power=2.5, cap=0.3)
    return shaft.join(base_, k=wide * 0.5).join(pulley, k=tip * 0.4).cut(ball(b - way * wide * 1.15, wide * 1.3), k=0.1).rough(0.008, 0.4, seed)
def tip_bone(base, head, wide, seed, up=(0, 1, 0)):
    """a last finger or toe bone: a broad base and a flat spade at the end"""
    b, h = vec(base), vec(head); way = unit(h - b); lift = unit(vec(up) - (vec(up) @ way) * way); side = numpy.cross(lift, way); L = numpy.linalg.norm(h - b)
    shaft = sweep([b + way * 0.12 * L, b + way * 0.45 * L, b + way * 0.8 * L], [wide, wide * 0.55, wide * 0.6], [wide * 0.72, wide * 0.42, wide * 0.32], side=side, cap=0.4)
    spade = ellipsoid(h - way * wide * 0.45, (wide * 0.78, wide * 0.3, wide * 0.5), axes=[side, lift, way]).rough(0.03, 0.25, seed)
    return shaft.join(spade, k=wide * 0.35).cut(ball(b - way * wide * 0.95, wide * 1.05), k=0.06)

ORDER = ['first', 'second', 'third', 'fourth', 'fifth']; TOES = ['big', 'second', 'third', 'fourth', 'little']
# base, head, half-width and half-depth of the base, waist, half-width of the head
METATARSALS = [((7.05, 4.15, 2.35), (7.1, 2.35, 8.25), 0.98, 1.4, 0.62, 0.92), ((8.6, 5.15, 1.75), (9.25, 2.1, 8.4), 0.72, 1.0, 0.4, 0.58), ((9.75, 4.75, 1.55), (10.65, 2.05, 7.95), 0.68, 0.95, 0.38, 0.56), ((10.65, 3.95, 0.75), (11.85, 1.95, 7.1), 0.66, 0.85, 0.38, 0.56), ((11.55, 2.95, 0.0), (13.2, 1.8, 5.85), 0.88, 0.72, 0.4, 0.56)]
# the three joints of each toe from base to tip, with half-widths
TOE_JOINTS = [[(7.2, 2.1, 8.45), (7.95, 1.75, 11.1), (8.15, 1.55, 13.4)], [(9.4, 2.0, 8.6), (10.0, 1.75, 11.05), (10.3, 1.5, 12.5), (10.45, 1.3, 13.7)], [(10.85, 1.95, 8.05), (11.45, 1.65, 10.5), (11.8, 1.45, 11.95), (11.95, 1.25, 13.0)], [(12.1, 1.85, 7.25), (12.8, 1.55, 9.35), (13.1, 1.35, 10.5), (13.3, 1.2, 11.5)], [(13.4, 1.7, 6.0), (14.0, 1.4, 8.05), (14.2, 1.25, 8.7), (14.3, 1.15, 9.6)]]


def add(body):
    b, c = body.bone, lambda name, shape, **more: body.bone(name, shape.toned(True), **more)
    f, t, p = femur(), tibia(), patella()
    b('Left femur', f); b('Left tibia', t); b('Left fibula', fibula(), voxel=0.06); b('Left patella', p, voxel=0.05)
    low = lambda y: half((0, y, 0), (0, 1, 0))
    c('Left articular cartilage of femur at knee', f.grow(0.2).cut(f.grow(0.01)).keep(half((7.5, 45.6, -2.6), (0, 0.72, -0.3)).join(ellipsoid((7.6, 46.2, -0.2), (3.1, 1.6, 1.4)))).keep(box((7.45, 45, -2.6), (3.55, 3, 4))), voxel=0.06)
    c('Left articular cartilage of tibia', t.grow(0.2).cut(t.grow(0.01)).keep(join(ellipsoid((5.6, 42.3, -3.3), (1.75, 0.9, 2.4)), ellipsoid((9.4, 42.3, -3.2), (1.7, 0.9, 2.1)))), voxel=0.06)
    c('Left articular cartilage of patella', p.grow(0.18).cut(p.grow(0.01)).keep(half((8.4, 44.4, 0.75), (0, 0, 1))).keep(ellipsoid((8.4, 44.75, 0.4), (2.05, 1.7, 1.5))), voxel=0.05)
    def meniscus(centre, wide, long, gap, side):
        x, z = centre; turn = numpy.radians(numpy.linspace(gap, 360 - gap, 9)); ringed = [(x - side * wide * numpy.cos(a), 42.75, z + long * numpy.sin(a)) for a in turn]
        return sweep(ringed, [0.35, 0.5, 0.55, 0.55, 0.6, 0.6, 0.6, 0.5, 0.35], [0.14, 0.3, 0.34, 0.34, 0.36, 0.36, 0.34, 0.3, 0.14], side=[(x - q[0], 0, z - q[2]) for q in ringed], three=0.2, phase=0)
    for name, shape in (('medial', meniscus((5.6, -3.55), 1.45, 1.9, 48, 1)), ('lateral', meniscus((9.35, -3.1), 1.3, 1.45, 30, -1))): c(f'Left {name} meniscus', fit(shape, [f, t], 0.02), voxel=0.05)

    fine = dict(voxel=0.05); b('Left calcaneus', calcaneus(), **fine); b('Left talus', talus(), **fine); heel, tal = body.bones['Left calcaneus'], body.bones['Left talus']
    body.parts['Left calcaneus']['shape'] = body.bones['Left calcaneus'] = heel = fit(heel, [tal], 0.1); body.parts['Right calcaneus']['shape'] = body.bones['Right calcaneus'] = heel.mirror()
    A = numpy.array([(0.97, 0.1, -0.2), (-0.1, 0.99, 0.0), FORWARD]); done = [tal, heel]
    def small(name, shape): shape = fit(shape, done, 0.1); done.append(shape); b(name, shape, **fine)
    small('Navicular bone of left foot', sweep([(5.75, 5.85, -0.75), (7.3, 6.35, 0.1), (8.95, 6.35, -0.35)], [0.95, 1.2, 0.85], [0.6, 0.62, 0.55], side=(0, 1, 0), power=2.4, cap=0.6).rough(0.03, 0.7, 13))
    small('Left cuboid bone', block((9.6, 4.45, -0.65), (1.15, 1.15, 1.6), [(0.95, -0.3, -0.25), (0.3, 0.95, 0), (0.28, 0, 0.96)], 0.4, 14).cut(sweep([(8.4, 2.9, 0.3), (9.8, 3.05, 0.0), (11.2, 3.7, -0.2)], 0.35), k=0.3))
    small('Left medial cuneiform bone', block((6.95, 5.1, 1.5), (0.82, 1.5, 1.2), A, 0.4, 15)); small('Left intermediate cuneiform bone', block((8.35, 5.95, 1.0), (0.72, 1.05, 0.85), A, 0.25, 16)); small('Left lateral cuneiform bone', block((9.4, 5.45, 0.7), (0.72, 1.15, 1.15), A, 0.28, 17))
    for k, (base, head, wide, deep, waist, tip) in enumerate(METATARSALS):
        shape = ray_bone(base, head, wide, deep, waist, tip, 20 + k)
        if k == 4: shape = shape.join(ellipsoid((12.25, 2.65, -0.65), (0.6, 0.6, 1.0)), k=0.5)
        small(f'Left {ORDER[k]} metatarsal bone', shape)
    for k, joints in enumerate(TOE_JOINTS):
        toe = TOES[k]; w = [0.92, 0.6, 0.58, 0.56, 0.56][k]
        for j in range(len(joints) - 1):
            a, z = vec(joints[j]), vec(joints[j + 1]); way = unit(z - a); a, z = a + 0.06 * way, z - 0.06 * way; last = j == len(joints) - 2; name = 'Distal' if last else ('Proximal', 'Middle')[j]
            shape = tip_bone(a, z, w * (0.95 if k == 0 else 0.72), 40 + 5 * k + j) if last else phalanx(a, z, w * (1, 0.82)[j], w * (0.8, 0.72)[j], 40 + 5 * k + j)
            b(f'{name} phalanx of left {toe} toe', shape, voxel=0.04)
    b('Sesamoid bones of left foot', join(ellipsoid((6.65, 1.3, 7.05), (0.38, 0.3, 0.52)), ellipsoid((7.7, 1.3, 7.15), (0.36, 0.28, 0.5))), voxel=0.04)
