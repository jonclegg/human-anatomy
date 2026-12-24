# The ligaments, joint capsules and other soft parts of the joints of the hip, leg and foot; and the helpers for such parts, which the arm uses too.
import numpy
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
from shapes import *
from shapes import _near, _smooth_max
from legbones import HIP, METATARSALS, TOE_JOINTS, TOES, FORWARD, soft, sweep, _soft_min


# ---- helpers. All lie on the bones named for them, sunk a hair (0.03 cm) into the surface so that nothing floats.
def over(bones, k=0.5):
    """one smooth skin over several bones, bridging the gaps between them"""
    def f(p):
        d = _near(bones[0], p, 1.2)
        for bone in bones[1:]: d = _soft_min(d, _near(bone, p, 1.2), 1.4 * k)
        return d
    return Shape(f, numpy.min([b.lo for b in bones], 0), numpy.max([b.hi for b in bones], 0))
def layer(skin, region, thick, lift=0.0, soften=0.05, down=0.5):
    """the part of a layer on the skin that lies in the region; lift: how far off the bone it lies (over another ligament): a number, coming down to the bone within `down` of its rim, or a function of points"""
    def f(p):
        r = region.f(p); d = numpy.full(len(p), 1.0); close = r < 0.4; d[~close] = r[~close]; q, r = p[close], r[close]; h = skin.f(q)
        up = lift(q) if callable(lift) else lift * numpy.clip(-r / down, 0, 1); d[close] = numpy.maximum(_smooth_max(h - up - thick, r, soften), up - 0.03 - h); return d
    return Shape(f, region.lo, region.hi)
def settle(points, skin, lift=0.0, count=11, side=None):
    """a line laid on the skin: from outside along `side` when given (each point is let down onto the surface), else to the nearest surface"""
    line = curve(points, count=count)[0]
    if side is not None:
        s = numpy.broadcast_to(numpy.asarray(side, float), line.shape); s = s / numpy.linalg.norm(s, axis=1, keepdims=True); start = line + 1.6 * s; gone = numpy.zeros(len(line))
        for _ in range(60): d = skin.f(start - gone[:, None] * s) - lift; gone = numpy.minimum(gone + d.clip(0) * 0.7, 2.6)
        line = start - gone[:, None] * s
    for _ in range(8 if side is None else 1): line = line - (0.8 * (skin.f(line) - lift))[:, None].clip(-0.4, 0.4) * slope(skin, line, 0.03)
    line[1:-1] = 0.5 * line[1:-1] + 0.25 * (line[:-2] + line[2:]); return line
def strap(points, wide, bones, thick=0.09, lift=0.0, side=None, k=0.5, deep=0.32):
    """a flat ligament lying on bones. points: its middle line, near the surface; wide: half its width (one number, or several along it)"""
    skin = over(bones, k); line = settle(points, skin, lift, side=side); normal = slope(skin, line, 0.05); way = numpy.gradient(line, axis=0); across = numpy.cross(way, normal); across /= numpy.maximum(numpy.linalg.norm(across, axis=1, keepdims=True), 1e-9)
    w = numpy.atleast_1d(numpy.asarray(wide, float)); w = numpy.interp(numpy.linspace(0, 1, len(line)), numpy.linspace(0, 1, len(w)), w) if len(w) > 1 else numpy.full(len(line), w[0])
    fine, share, _ = curve(line, count=90); tree = cKDTree(fine); up = lift * numpy.clip(numpy.minimum(share, 1 - share) / 0.22, 0, 1)      # its ends come down to the bone
    return layer(skin, sweep(line, w, deep + 0.4 * w.max(), side=across, power=3.0, cap=0.3), thick, (lambda p: up[tree.query(p)[1]]) if lift else 0.0)
def band(points, wide, thick, side=(1, 0, 0), clear=(), gap=0.0, fixed=(0, -1)):
    """a ligament that crosses free from bone to bone: half-width, half-thickness; clear: bones its middle must not run through (its ends go in)"""
    line = numpy.asarray(points, float)
    if clear: line = route(points, float(numpy.max(thick)), clear, gap, fixed=fixed)
    return sweep(line, wide, thick, side=side, power=2.4, cap=0.5)
def capsule(bones, centre, radii, thick=0.09, lift=0.0, k=0.7, axes=None):
    """the sleeve round a joint: a skin over the bone ends, inside an egg about the joint"""
    return layer(over(bones, k), ellipsoid(centre, radii, axes), thick, lift, 0.08)
def stub(centre, half, axes=None): return ellipsoid(centre, numpy.maximum(half, 0.07), axes)      # a short ligament hidden between two bones
def together(parts): parts = list(parts); return parts[0].join(*parts[1:]) if len(parts) > 1 else parts[0]
def web(edge_a, edge_b, thick, low, high):
    """a membrane between two bone borders that run up and down"""
    a, b = (numpy.asarray(sorted(e, key=lambda q: q[1]), float) for e in (edge_a, edge_b)); at = lambda e, y: numpy.stack([PchipInterpolator(e[:, 1], e[:, c], extrapolate=True)(y) for c in (0, 2)], 1)
    grid = numpy.linspace(low - 0.5, high + 0.5, 300); ga, gb = at(a, grid.clip(a[0, 1], a[-1, 1])), at(b, grid.clip(b[0, 1], b[-1, 1]))
    def f(p):
        y = p[:, 1].clip(low, high); s, e = (numpy.stack([numpy.interp(y, grid, g[:, c]) for c in (0, 1)], 1) for g in (ga, gb)); q = p[:, [0, 2]]; d = e - s; t = (((q - s) * d).sum(1) / (d * d).sum(1).clip(1e-9)).clip(0, 1)
        return _smooth_max(numpy.linalg.norm(q - s - t[:, None] * d, axis=1) - thick / 2, numpy.maximum(p[:, 1] - high, low - p[:, 1]), 0.04)
    every = numpy.vstack([ga, gb]); return Shape(f, (every[:, 0].min() - 0.2, low - 0.1, every[:, 1].min() - 0.2), (every[:, 0].max() + 0.2, high + 0.1, every[:, 1].max() + 0.2))


def finger_joint(near_bone, far_bone, joint, before, after, wide, back):
    """a knuckle's soft parts: (capsule, the two side ligaments, the plate on the bending side)"""
    j, a, z = vec(joint), vec(before), vec(after); way = unit(unit(j - a) + unit(z - j)); lift = unit(vec(back) - (vec(back) @ way) * way); side = numpy.cross(lift, way); bones = [near_bone, far_bone]
    sleeve = capsule(bones, j, (wide * 1.6, wide * 1.6, wide * 0.95), 0.07, axes=[side, lift, way], k=0.35)
    into, on = unit(j - a), unit(z - j)
    sides = [strap([j - into * wide * 0.75 + s * side * wide + lift * wide * 0.2, j + s * side * wide, j + on * wide * 0.7 + s * side * wide - lift * wide * 0.2], wide * 0.3, bones, 0.07, 0.05, k=0.35, deep=0.2) for s in (-1, 1)]
    under = strap([j - into * wide * 0.8 - lift * wide, j - lift * wide * 1.05, j + on * wide * 0.7 - lift * wide], wide * 0.5, bones, 0.08, 0.05, k=0.35, deep=0.2)
    return sleeve, together(sides), under


# ---- where the bones of the foot lie, for the ligaments between them
FOOT = dict(calcaneus=(9.1, 4.6, -2.9), talus=(7.1, 6.5, -1.7), navicular=(7.4, 6.2, -0.05), cuboid=(9.7, 4.5, -0.6), inner=(7.1, 5.2, 1.5), middle=(8.4, 6.1, 1.0), outer=(9.45, 5.4, 0.7), **{f'ray{n + 1}': vec(base) + 0.12 * (vec(head) - vec(base)) for n, (base, head, *_) in enumerate(METATARSALS)})
FOOT_NAMES = dict(calcaneus='Left calcaneus', talus='Left talus', navicular='Navicular bone of left foot', cuboid='Left cuboid bone', inner='Left medial cuneiform bone', middle='Left intermediate cuneiform bone', outer='Left lateral cuneiform bone', **{f'ray{n + 1}': f'Left {o} metatarsal bone' for n, o in enumerate(['first', 'second', 'third', 'fourth', 'fifth'])})
TOP, SOLE = unit((0.35, 1, 0.1)), unit((0, -1, 0))


def add(body):
    b = body.bones
    def put(name, shape, group='leg', voxel=0.045, tone=True): return body.add(name, shape.toned(tone), 'skeleton', group, voxel=voxel)
    femur, tibia, fibula, patella = (b[f'Left {n}'] for n in ('femur', 'tibia', 'fibula', 'patella')); talus, heel = b['Left talus'], b['Left calcaneus']; hip = [b[n] for n in b if n == 'Left hip bone']
    inner_disc, outer_disc = b['Left medial meniscus'], b['Left lateral meniscus']; on_femur, on_tibia = b['Left articular cartilage of femur at knee'], b['Left articular cartilage of tibia']

    # ---- the hip
    look = unit((0.8, -0.54, 0.24)); rim = lambda a, r=2.52: HIP + 0.28 * look + r * (numpy.cos(a) * unit(numpy.cross(look, (0, 0, 1))) + numpy.sin(a) * unit(numpy.cross(look, numpy.cross(look, (0, 0, 1)))))
    down = unit(vec(-1.5, -2.0, 0.4) - look * (vec(-1.5, -2.0, 0.4) @ look)); angles = numpy.linspace(0, 2 * numpy.pi, 73)[:-1]; lowest = angles[numpy.argmax([(rim(a) - HIP) @ down for a in angles])]
    put('Left acetabular labrum', sweep([rim(lowest + a) for a in numpy.linspace(0.6, 2 * numpy.pi - 0.6, 25)], 0.36, 0.2, side=look, three=0.12).cut(femur.grow(0.02), k=0.03))
    put('Left transverse acetabular ligament', sweep([rim(lowest + a) - 0.12 * look for a in numpy.linspace(-0.62, 0.62, 9)], 0.27, 0.14, side=look).cut(femur.grow(0.02), k=0.03))
    pit = HIP + 2.12 * unit((-0.92, -0.25, -0.2)); put('Left ligament of head of femur', sweep([pit, HIP + 2.5 * unit((-0.92, -0.38, 0.05)), HIP + 2.62 * unit((-0.82, -0.55, 0.25)), rim(lowest) - 0.35 * look], [0.22, 0.3, 0.38, 0.5], [0.2, 0.12, 0.11, 0.1], side=(0.1, 0.4, -0.9)))
    around = over([femur, ball(HIP, 2.62)] + hip, 0.6)      # the hip's ligaments run over the head in its capsule
    def hip_band(points, wide, thick): line = settle(points, around, 0.05); n = slope(around, line, 0.05); return sweep(line, wide, thick, side=numpy.cross(numpy.gradient(line, axis=0), n), power=2.5, cap=0.4)
    put('Left descending part of iliofemoral ligament', hip_band([(8.7, 88.5, 0.7), (9.1, 86.6, 1.7), (9.6, 84.0, 1.4), (10.2, 81.2, 0.3)], [0.5, 0.55, 0.6, 0.7], 0.15), voxel=0.06)
    put('Left transverse part of iliofemoral ligament', hip_band([(9.2, 88.5, 0.6), (10.2, 87.0, 1.2), (11.2, 85.2, 0.8), (12.1, 83.4, 0.4)], [0.45, 0.5, 0.55, 0.65], 0.14), voxel=0.06)
    put('Left pubofemoral ligament', hip_band([(6.3, 84.9, 1.3), (7.4, 83.7, 1.35), (8.6, 82.4, 0.7), (9.7, 80.9, -0.5)], [0.6, 0.55, 0.5, 0.45], 0.12), voxel=0.06)
    neck = unit((0.72, -0.68, -0.1)); put('Left zona orbicularis', layer(femur, disc(HIP + 3.35 * neck, neck, 2.4, 0.34, 0.15), 0.16), voxel=0.06)

    # ---- the knee
    pouch = ellipsoid((8.0, 47.8, 0.35), (1.8, 1.95, 0.6)); filler = ellipsoid((7.5, 44.3, -4.2), (1.6, 1.9, 1.5)); knee = [femur, tibia, patella, pouch, filler]
    put('Left articular capsule of knee joint', layer(over(knee, 0.9), ellipsoid((7.55, 45.4, -2.5), (6, 7, 6)).keep(half((7.5, 41.3, -2.5), (0, -1, 0.05)), k=0.1).keep(half((7.6, 48.6, -2.5), (0, 1, -0.3)), k=0.1).cut(ellipsoid((8.4, 44.45, 3.0), (2.45, 2.5, 3.0)), k=0.1), 0.13, 0.1), voxel=0.06)
    put('Left anterior cruciate ligament', band([(6.95, 42.6, -2.1), (7.6, 43.9, -3.2), (8.55, 45.6, -4.35)], [0.55, 0.4, 0.55], [0.3, 0.26, 0.3], side=(0.6, 0, 1)))
    put('Left posterior cruciate ligament', band([(7.7, 41.5, -5.15), (7.3, 43.0, -4.75), (6.55, 45.0, -3.55)], [0.5, 0.42, 0.65], [0.32, 0.3, 0.28], side=(0.9, 0, 0.5)))
    put('Left anterior ligament of fibular head', strap([(11.6, 39.9, -3.3), (11.0, 40.5, -2.9), (10.5, 41.1, -2.5)], 0.42, [tibia, fibula], 0.09, 0.08)); put('Left posterior ligament of fibular head', strap([(11.3, 40.2, -5.3), (10.6, 40.9, -5.3), (9.9, 41.4, -5.3)], 0.38, [tibia, fibula], 0.09, 0.08))
    put('Left articular capsule of superior tibiofibular joint', capsule([tibia, fibula], (10.85, 40.6, -3.85), (1.15, 1.25, 1.35), 0.08))
    plateau = [on_tibia, tibia]
    for name, points in {'anterior meniscotibial ligament (lateral meniscus)': [(8.35, 43.0, -1.6), (7.95, 42.95, -1.9), (7.65, 42.8, -2.2)], 'anterior meniscotibial ligament (medial meniscus)': [(6.75, 43.0, -2.1), (7.0, 42.95, -1.75), (7.25, 42.75, -1.4)],
                         'posterior meniscotibial ligament (lateral meniscus)': [(8.4, 42.85, -4.3), (8.0, 42.85, -4.25), (7.65, 42.7, -4.15)], 'posterior meniscotibial ligament (medial meniscus)': [(6.75, 42.6, -5.3), (7.05, 42.45, -5.15), (7.35, 42.25, -5.0)]}.items(): put(f'Left {name}', band(points, 0.2, 0.13, side=(0, 0, 1)))
    put('Left transverse ligament of knee', band([(6.5, 43.05, -1.85), (7.2, 43.15, -1.0), (8.0, 43.15, -0.95), (8.6, 43.05, -1.45)], 0.14, 0.11, side=(0, 1, 0), clear=[tibia, on_femur], gap=0.02))
    put('Left infrapatellar fat pad', ellipsoid((8.1, 43.1, 0.1), (1.25, 0.95, 0.85)).join(ellipsoid((7.9, 43.35, -0.9), (0.7, 0.5, 0.9)), k=0.6).cut(on_femur.grow(0.03), femur.grow(0.05), tibia.grow(0.05), patella.grow(0.03), b['Left articular cartilage of patella'].grow(0.03), k=0.1))
    put('Left meniscopatellar ligament', together([band([(7.0, 43.9, 0.75), (6.0, 43.6, 0.3), (4.75, 43.15, -1.6)], [0.3, 0.28, 0.35], 0.07, side=(0, 1, 0), clear=[on_femur, femur], gap=0.03), band([(9.9, 43.9, 0.75), (10.6, 43.6, 0.2), (10.75, 43.15, -1.6)], [0.3, 0.28, 0.35], 0.07, side=(0, 1, 0), clear=[on_femur, femur], gap=0.03)]))
    side_knee = [femur, tibia, inner_disc]
    beside = dict(side=(0, 0.1, 1), clear=side_knee, fixed=(0, -1))
    put('Left deep part of tibial collateral ligament', band([(3.6, 45.3, -2.9), (3.45, 43.3, -2.95), (4.2, 41.0, -2.7)], [0.45, 0.65, 0.6], 0.06, gap=-0.02, **beside)); put('Left superficial part of tibial collateral ligament', band([(3.42, 46.1, -2.8), (3.3, 43.3, -2.8), (4.15, 41.0, -2.4), (5.6, 38.5, -1.8)], [0.42, 0.55, 0.5, 0.42], 0.06, gap=0.1, **beside))
    put('Left fibular collateral ligament', band([(11.3, 46.4, -3.1), (11.75, 44.0, -3.6), (11.75, 41.0, -4.2)], 0.22, 0.16, side=(0, 0, 1)))
    behind = [femur, tibia, fibula]; back = dict(clear=[femur, tibia, filler, inner_disc, outer_disc], gap=0.16)
    put('Left arcuate popliteal ligament', together([band([(11.5, 41.0, -5.0), (11.2, 42.8, -5.5), (10.5, 45.0, -6.0), (9.9, 47.5, -4.6)], [0.28, 0.4, 0.5, 0.5], 0.07, **back), band([(11.4, 42.0, -5.4), (10.0, 43.1, -6.3), (8.4, 42.7, -6.4), (7.6, 41.7, -5.2)], [0.25, 0.4, 0.4, 0.3], 0.07, side=(0, 1, 0), **back)]))
    put('Left oblique popliteal ligament', band([(5.3, 41.3, -5.4), (6.3, 42.7, -6.5), (7.7, 45.0, -6.5), (9.2, 47.7, -4.3)], [0.45, 0.5, 0.55, 0.6], 0.07, side=(0.85, -0.5, 0), **back))
    put('Left popliteofibular ligament', strap([(11.55, 41.3, -5.0), (10.9, 42.4, -5.6), (9.8, 43.4, -5.9)], [0.2, 0.22, 0.2], behind, 0.08, 0.42, k=0.9))
    put('Left patellar ligament', band([(8.45, 43.4, 0.85), (8.42, 42.0, 0.85), (8.35, 40.6, 0.7), (8.2, 38.9, 0.36), (8.15, 37.2, 0.0)], [1.5, 1.38, 1.15, 0.8, 0.45], [0.2, 0.2, 0.18, 0.15, 0.1], side=(1, 0, 0), clear=[tibia], gap=-0.05, fixed=()), voxel=0.06)
    # the membrane between tibia and fibula
    put('Interosseous membrane of left leg', web([(9.35, 39.4, -3.2), (9.25, 36, -2.8), (9.0, 30, -2.9), (8.9, 24, -3.15), (8.75, 16, -3.6), (8.95, 10.4, -3.9)], [(11.2, 39.4, -3.9), (11.0, 36, -4.1), (10.7, 29, -4.2), (10.25, 20, -4.2), (9.65, 12, -4.25), (9.55, 10.4, -4.3)], 0.13, 10.4, 39.3), voxel=0.05)

    # ---- the ankle
    ankle = [tibia, fibula, talus, heel]
    def tie(name, points, wide, bones, lift=0.0, thick=0.09, **more): put(f'Left {name}', strap(points, wide, bones, thick, lift, **more), 'foot', 0.04)
    tie('anterior tibiofibular ligament', [(9.4, 9.7, -2.2), (9.95, 8.8, -2.7), (10.4, 7.8, -3.4)], 0.45, [tibia, fibula]); tie('posterior tibiofibular ligament', [(8.4, 9.8, -5.6), (9.1, 9.1, -5.7), (9.8, 8.3, -5.7)], 0.42, [tibia, fibula])
    tie('transverse tibiofibular ligament', [(6.0, 8.5, -5.5), (7.6, 8.3, -5.8), (9.6, 8.0, -5.65)], 0.22, [tibia, fibula])
    tie('anterior talofibular ligament', [(10.15, 6.8, -3.75), (9.7, 6.65, -3.3), (9.15, 6.5, -2.95)], 0.36, [fibula, talus]); tie('posterior talofibular ligament', [(10.1, 6.4, -5.5), (9.4, 6.35, -5.75), (8.6, 6.4, -5.9)], 0.28, [fibula, talus])
    put('Left calcaneofibular ligament', band([(10.35, 6.3, -5.1), (9.85, 5.6, -5.6), (9.1, 4.95, -6.1)], 0.28, 0.08, side=(0, -0.7, 0.9), clear=[heel, fibula], gap=0.0), 'foot', 0.04)
    tie('posterior tibiotalar ligament', [(5.0, 7.7, -4.0), (5.4, 7.0, -4.6), (6.0, 6.3, -5.2)], [0.45, 0.45, 0.4], [tibia, talus]); tie('tibiocalcaneal ligament', [(4.8, 7.6, -3.5), (5.1, 6.6, -3.5), (5.6, 5.4, -3.6)], [0.4, 0.42, 0.45], [tibia, talus, heel], lift=0.05)
    tie('tibionavicular ligament', [(4.9, 7.8, -2.8), (5.3, 7.0, -1.9), (5.5, 6.0, -0.8)], [0.35, 0.4, 0.45], [tibia, talus, b['Navicular bone of left foot']], lift=0.05)
    two = [talus, heel]; tie('lateral talocalcaneal ligament', [(9.6, 5.5, -4.3), (9.45, 4.9, -4.8), (9.2, 4.2, -5.2)], 0.2, two); tie('medial talocalcaneal ligament', [(5.5, 6.2, -4.9), (5.5, 5.7, -4.5), (5.5, 5.3, -4.0)], 0.22, two)
    tie('posterior talocalcaneal ligament', [(6.5, 6.1, -6.1), (6.4, 5.5, -6.4), (6.4, 4.9, -6.9)], 0.24, two)
    put('Left anterior talocalcaneal ligament', band([(8.8, 6.1, -2.9), (8.95, 5.5, -2.8), (9.05, 4.9, -2.85)], 0.35, 0.09, side=(0.5, 0, 1)), 'foot'); put('Left talocalcaneal interosseous ligament', band([(7.2, 6.1, -3.7), (7.55, 5.4, -3.8), (7.8, 4.7, -3.9)], [0.75, 0.65, 0.7], 0.16, side=(0.85, 0, 0.5)), 'foot')

    # ---- the foot: short bands from bone to bone, over the top or under the sole
    bone = {k: b[n] for k, n in FOOT_NAMES.items()}; centre = {k: vec(v) for k, v in FOOT.items()}
    def link(start, end, side, wide=0.28, reach=(0.22, 0.78), lift=0.0):
        if not isinstance(start, str): near = [shape for shape in bone.values() if (shape.lo - 0.5 < numpy.maximum(start, end)).all() and (shape.hi + 0.5 > numpy.minimum(start, end)).all()]; return strap([start, (vec(start) + vec(end)) / 2, end], wide, near, 0.075, lift, side=side, k=0.65)
        a, z = centre[start], centre[end]; near = [bone[start], bone[end]]; return strap([a + (z - a) * t for t in (reach[0], 0.5, reach[1])], wide, near, 0.075, lift, side=side, k=0.65)
    outward = unit((0.75, 0.65, 0)); inward = unit((-0.7, 0.7, 0))
    groups = {
        'dorsal calcaneocuboid ligament': [((10.0, 4.8, -3.1), (10.3, 4.9, -1.7), unit((1, 0.3, 0)))],
        'dorsal cuneocuboid ligament': [('outer', 'cuboid', unit((0.6, 0.8, 0)), 0.35)], 'dorsal cuneonavicular ligaments': [((6.6, 6.9, -0.3), (6.9, 6.6, 1.0), unit((-0.2, 1, 0))), ((8.0, 7.2, -0.2), (8.2, 6.9, 0.8), TOP), ((8.9, 6.9, -0.4), (9.4, 6.4, 0.5), TOP)],
        'dorsal intercuneiform ligaments': [('inner', 'middle', TOP), ('middle', 'outer', TOP)], 'dorsal metatarsal ligaments': [('ray2', 'ray3', TOP, 0.2), ('ray3', 'ray4', TOP, 0.2), ('ray4', 'ray5', TOP, 0.2)],
        'dorsal tarsometatarsal ligaments': [('inner', 'ray1', unit((-0.2, 1, 0)), 0.35), ('inner', 'ray2', TOP, 0.18), ('middle', 'ray2', TOP), ('outer', 'ray2', TOP, 0.18), ('outer', 'ray3', TOP), ('cuboid', 'ray4', TOP), ('cuboid', 'ray5', unit((0.7, 0.8, 0)))],
        'talonavicular ligament': [('talus', 'navicular', unit((0.15, 1, 0)), 0.55)],
        'plantar calcaneocuboid ligament': [('calcaneus', 'cuboid', SOLE, 0.5)], 'plantar cuneonavicular ligaments': [((6.2, 5.0, -0.5), (6.6, 4.4, 0.8), SOLE, 0.35), ((8.2, 5.4, -0.3), (8.5, 4.8, 0.6), SOLE, 0.2)],
        'plantar intercuneiform ligaments': [('inner', 'middle', SOLE, 0.22), ('middle', 'outer', SOLE, 0.2)], 'plantar metatarsal ligaments': [('ray2', 'ray3', SOLE, 0.2), ('ray3', 'ray4', SOLE, 0.2), ('ray4', 'ray5', SOLE, 0.2)],
        'plantar tarsometatarsal ligaments': [('inner', 'ray1', SOLE, 0.35), ('inner', 'ray2', SOLE, 0.18), ('outer', 'ray3', SOLE, 0.2), ('cuboid', 'ray4', SOLE), ('cuboid', 'ray5', SOLE)]}
    for name, links in groups.items(): put(f'Left {name}', together(link(*one) for one in links), 'foot', 0.035)
    for name, points, wide, side in (('calcaneocuboid', [(8.95, 5.7, -2.2), (9.3, 5.82, -1.85), (9.65, 5.8, -1.45)], 0.2, (0.6, 0, 0.8)), ('calcaneonavicular', [(9.2, 5.65, -2.1), (8.85, 5.98, -1.6), (8.45, 6.35, -1.0)], 0.22, (0.7, 0.3, 0.6)), ('dorsal cuboideonavicular', [(8.85, 6.3, -0.85), (9.25, 6.02, -1.25), (9.6, 5.7, -1.6)], 0.24, (0.6, 0, 0.7)),
            ('plantar cuboideonavicular', [(7.5, 5.25, -0.55), (7.9, 5.0, -0.85), (8.35, 4.75, -1.15)], 0.24, (0.5, 0, 0.8)), ('plantar cuneocuboid', [(8.6, 4.15, 0.8), (9.0, 3.98, 0.55), (9.4, 3.85, 0.3)], 0.25, (0.4, 0, 0.8))): put(f'Left {name} ligament', band(points, wide, 0.07, side=side), 'foot', 0.035)
    put('Left plantar calcaneonavicular ligament', band([(6.4, 5.05, -3.0), (6.45, 5.0, -2.0), (6.5, 5.0, -0.7)], [0.5, 0.6, 0.55], 0.13, side=(1, 0.2, 0)), 'foot')      # the spring ligament, under the head of the talus
    between = lambda one, two, half=(0.12, 0.35, 0.3): stub((centre[one] + centre[two]) / 2, half)
    put('Left cuneocuboid interosseous ligament', stub((9.35, 4.75, 0.3), (0.3, 0.25, 0.22)), 'foot', 0.04); put('Left intercuneiform interosseous ligaments', together([stub((7.85, 5.75, 1.25), (0.3, 0.35, 0.4)), stub((9.0, 5.75, 0.95), (0.3, 0.35, 0.4))]), 'foot', 0.04)
    put('Left cuneometatarsal interosseous ligaments', together([stub((7.95, 5.0, 2.2), (0.4, 0.3, 0.25)), stub((9.0, 4.95, 1.75), (0.35, 0.3, 0.25))]), 'foot', 0.04)
    put('Left metatarsal interosseous ligaments', together([stub((centre[f'ray{n}'] + centre[f'ray{n + 1}']) / 2, (0.32, 0.3, 0.3)) for n in (2, 3, 4)]), 'foot', 0.04)
    under_foot = [heel, bone['cuboid'], bone['outer'], bone['ray2'], bone['ray3'], bone['ray4'], bone['ray5']]      # it fans out to the bases of the second to fifth metatarsals
    put('Left long plantar ligament', together([band([(7.7, 2.2, -6.3), (8.5, 2.3, -4.0), (9.3, 2.75, -1.9), (9.8, 2.75, -0.3)], [0.55, 0.75, 0.95, 1.0], 0.16, side=(1, 0.05, -0.15), clear=under_foot, gap=-0.03)] +
        [band([(9.2 + 0.18 * n, 2.7, -1.9), (9.45 + 0.35 * n, 2.7, -0.2), end], [0.3, 0.26, 0.2], [0.15, 0.13, 0.09], side=(1, 0, -0.15), clear=under_foot, gap=-0.03) for n, end in enumerate([(8.75, 4.2, 2.6), (9.75, 3.85, 2.4), (10.65, 3.2, 1.7), (11.3, 2.4, 1.0)])]), 'foot', 0.05)

    # ---- the toes
    capsules, sides, plates = {}, {}, {}
    for n, joints in enumerate(TOE_JOINTS):
        toe = TOES[n]; parts = [b[FOOT_NAMES[f'ray{n + 1}']]] + [b[f'{p} phalanx of left {toe} toe'] for p in (('Proximal', 'Distal') if n == 0 else ('Proximal', 'Middle', 'Distal'))]; line = [METATARSALS[n][0], *joints]; wide = [0.95, 0.75] if n == 0 else [0.6, 0.45, 0.38]
        for j in range(len(joints) - 1): capsules[n, j], sides[n, j], plates[n, j] = finger_joint(parts[j], parts[j + 1], joints[j], line[j], joints[j + 1], wide[j], (0, 1, 0))
    fine = dict(group='foot', voxel=0.035); pick = lambda store, want: together(shape for key, shape in store.items() if want(*key))
    put('Left articular capsules of metatarsophalangeal joints', pick(capsules, lambda n, j: j == 0), **fine); put('Left articular capsule of interphalangeal joint of great toe', capsules[0, 1], **fine)
    put('Left articular capsules of proximal interphalangeal joints of foot', pick(capsules, lambda n, j: n and j == 1), **fine); put('Left articular capsules of distal interphalangeal joints of foot', pick(capsules, lambda n, j: n and j == 2), **fine)
    put('Left collateral metatarsophalangeal ligaments', pick(sides, lambda n, j: j == 0), **fine); put('Left collateral interphalangeal ligaments of foot', pick(sides, lambda n, j: j > 0), **fine)
    put('Left plantar metatarsophalangeal ligaments', pick(plates, lambda n, j: j == 0), **fine); put('Left plantar interphalangeal ligaments', pick(plates, lambda n, j: j > 0), **fine)
    heads = [vec(head) - 0.6 * unit(vec(head) - vec(base)) for base, head, *_ in METATARSALS]
    put('Left deep transverse metatarsal ligament', together(band([heads[n] - (0, 0.55, 0), (heads[n] + heads[n + 1]) / 2 - (0, 0.62, 0), heads[n + 1] - (0, 0.5, 0)], 0.36, 0.07, side=FORWARD) for n in range(4)), **fine)
    put('Left intersesamoid ligament', band([(6.75, 1.25, 7.1), (7.2, 1.2, 7.12), (7.6, 1.25, 7.15)], 0.3, 0.09, side=(0, 0, 1)), 'foot', 0.035)
