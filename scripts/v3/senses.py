# The eye with its lids and tear system, and the ear: the auricle, the three small bones and the inner ear.
# The eyeball is nested shells about one centre, so that every coat is concentric with the next.
import numpy
from scipy.spatial import cKDTree
from shapes import *
from shapes import _smooth_max, _smooth_min

EYE = vec(3.05, 159.07, 6.37)         # centre of the left eyeball; it looks straight ahead
GLOBE = 1.22                          # radius of the sclera
LIMBUS = 0.58                         # radius of the ring where the cornea takes over from the sclera
CORNEA_RADIUS = 0.78                  # the cornea curves more steeply
CORNEA_BEHIND = numpy.sqrt(GLOBE ** 2 - LIMBUS ** 2) - numpy.sqrt(CORNEA_RADIUS ** 2 - LIMBUS ** 2)     # how far in front of the eye's centre the cornea's own centre lies
DISC = EYE + GLOBE * unit((-0.27, 0.03, -0.96))      # where the optic nerve leaves, toward the nose
LENS = 0.82                           # how far in front of the centre the lens has its rim


def eye_places(p):
    """from the eye's centre: distance, distance forward, distance out from the axis, angle round it"""
    d = p - EYE; return numpy.linalg.norm(d, axis=1), d[:, 2], numpy.hypot(d[:, 0], d[:, 1]), numpy.arctan2(d[:, 1], d[:, 0])
def eye_shape(f, reach=GLOBE + 0.2, low=None): return Shape(lambda p: f(*eye_places(p)), EYE - (reach, reach, reach if low is None else -low), EYE + reach)
def nerve_hole(radius): return cone(EYE + (DISC - EYE) * 0.7, EYE + (DISC - EYE) * 1.2, radius, radius)
def coat(outer, thick, front, hole):
    """a hollow ball open in front, where front(angle) says how far forward it reaches"""
    return eye_shape(lambda r, z, out, a: numpy.maximum(numpy.maximum(r - outer, outer - thick - r), z - front(a))).cut(nerve_hole(hole))
def cornea_distance(z, out): return numpy.hypot(z - CORNEA_BEHIND, out)
def sclera(): return eye_shape(lambda r, z, out, a: numpy.maximum(numpy.maximum(r - GLOBE, GLOBE - 0.1 - r), numpy.where(z > 0, (LIMBUS + 0.2 * (GLOBE - r) - out) * 0.9, -1))).cut(nerve_hole(0.13))
def cornea(): return eye_shape(lambda r, z, out, a: numpy.maximum(numpy.maximum(cornea_distance(z, out) - CORNEA_RADIUS, CORNEA_RADIUS - 0.065 - cornea_distance(z, out)), (out - LIMBUS - 0.2 * (GLOBE - r) + 0.012) * 0.9), low=0.6)
def lens():
    front, back = LENS + 0.122 - 1.0, LENS - 0.24 + 0.6                 # flatter in front, rounder behind
    return eye_shape(lambda r, z, out, a: _smooth_max(numpy.hypot(z - front, out) - 1.0, numpy.hypot(z - back, out) - 0.6, 0.06), low=0.4)
def iris():
    """a ring with a ruffled face, resting on the front of the lens; its hole is the pupil"""
    def f(r, z, out, a):
        middle = 0.985 - 0.075 * ((out - 0.2) / 0.37) ** 2; face = 0.03 + 0.006 * numpy.cos(44 * a) * numpy.clip((out - 0.25) * 8, 0, 1) * numpy.clip((0.52 - out) * 12, 0, 1) + 0.014 * numpy.exp(-((out - 0.29) / 0.035) ** 2)
        return numpy.maximum(numpy.maximum(z - middle - face, middle - 0.024 - z), numpy.maximum(0.2 - out, out - 0.565))
    return eye_shape(f, low=0.7)
def ciliary_body():
    """the ring behind the iris, its inner face pleated into some seventy ridges"""
    def f(r, z, out, a):
        thick = 0.05 + 0.2 * numpy.clip((z - 0.6) / 0.3, 0, 1) ** 1.3; pleat = 0.045 * (0.5 - 0.5 * numpy.cos(70 * a)) * numpy.clip((z - 0.66) * 7, 0, 1)
        return numpy.maximum(numpy.maximum(r - GLOBE + 0.112, GLOBE - 0.112 - thick + pleat - r), numpy.maximum(0.6 - z, z - 0.895))
    return eye_shape(f, low=0.5)
def zonule():
    """the fine fibres that sling the lens from the ciliary body"""
    def f(r, z, out, a): return numpy.maximum(numpy.abs(z - LENS - 0.02 * numpy.cos(24 * a)) - 0.011 - 0.012 * numpy.cos(48 * a) ** 2, numpy.maximum(0.485 - out, out - 0.68))
    return eye_shape(f, low=0.6)
def chamber(): return eye_shape(lambda r, z, out, a: numpy.maximum(cornea_distance(z, out) - CORNEA_RADIUS + 0.075, numpy.maximum(out - 0.55, 0.9 - z)), low=0.8)
def vitreous(): return eye_shape(lambda r, z, out, a: numpy.maximum(r - 1.0, z - 0.8))
def tarsus(upper):
    """the stiff plate of a lid: a crescent bent round the eyeball"""
    def f(p):
        d = p - EYE - (0, 0, 0.1); r = numpy.linalg.norm(d, axis=1); x, y = d[:, 0] - 0.03, d[:, 1] if upper else -d[:, 1]; tall, start = (0.84, 0.3) if upper else (0.6, 0.36)
        rim = (0.42 if upper else 0.46) - 0.24 * x * x; round_ = (numpy.hypot(x / 1.27, (y - start) / tall) - 1) * tall
        return _smooth_max(numpy.abs(r - 1.33) - 0.045, _smooth_max(rim - y, numpy.where(d[:, 2] < 0, 1.0, round_), 0.12), 0.05)
    return Shape(f, EYE + (-1.45, -1.45, 0.2), EYE + (1.5, 1.6, 1.6))
def lacrimal_gland():
    """two lobes behind the upper outer rim of the socket, bent round the eyeball between it and the wall, of many small grains"""
    def bent(radius, degrees, forward, size): e = ellipsoid((0, 0, 0), size); return lambda p: e.f(numpy.stack([numpy.hypot(p[:, 0] - EYE[0], p[:, 1] - EYE[1]) - radius, (numpy.arctan2(p[:, 1] - EYE[1], p[:, 0] - EYE[0]) - numpy.radians(degrees)) * radius, p[:, 2] - EYE[2] - forward], 1))
    upper, lower = bent(1.74, 44, -0.08, (0.19, 0.78, 0.56)), bent(1.52, 30, 0.22, (0.13, 0.42, 0.3))
    return Shape(lambda p: _smooth_min(upper(p), lower(p), 0.15) + 0.035 * noise(p / 0.34, 3) + 0.016 * noise(p / 0.19, 5), EYE + (0.2, -0.3, -0.8), EYE + (2.1, 2.1, 0.75)).cut(ball(EYE, GLOBE + 0.1))
def hammock():
    """the sling the eyeball lies in: a band under it, tied to the inner and outer walls of the socket by the two check ligaments"""
    def f(p):
        d = p - EYE; r = numpy.linalg.norm(d, axis=1); low = numpy.arctan2(-d[:, 1], numpy.abs(d[:, 0])); wide = 0.52 - 0.14 * numpy.sin(low.clip(0, 1.6)); return _smooth_max(numpy.abs(r - GLOBE - 0.075) - 0.035, _smooth_max(numpy.abs(d[:, 2] + 0.1) - wide, d[:, 1] - 0.5, 0.5), 0.04)
    band = Shape(f, EYE - (1.4, 1.4, 0.8), EYE + (1.4, 0.7, 0.7)); inner = sweep([EYE + (-1.24, 0.05, -0.15), EYE + (-1.5, 0.08, -0.1), EYE + (-1.86, 0.1, 0.1)], [0.42, 0.22, 0.3], [0.1, 0.07, 0.05], side=(0, 1, 0), cap=0.3); outer = sweep([EYE + (1.24, 0.05, -0.15), EYE + (1.5, 0.08, -0.2), EYE + (1.85, 0.12, -0.2)], [0.42, 0.24, 0.34], [0.1, 0.07, 0.05], side=(0, 1, 0), cap=0.3)
    return band.join(inner, outer, k=0.12).cut(ball(EYE, GLOBE + 0.03))


# ---- the auricle, drawn on its own plane: u back, v up, w out from the head
AURICLE = vec(7.38, 157.75, -0.15); UP = unit((0.1, 1, -0.2)); BACK = unit(vec(0.45, 0, -0.9) - (vec(0.45, 0, -0.9) @ UP) * UP); OUT = numpy.cross(BACK, UP)
HELIX = [(0.8, 0.3), (0.3, 0.55), (-0.02, 1.25), (0.08, 2.25), (0.65, 3.05), (1.55, 3.28), (2.3, 2.82), (2.62, 1.9), (2.58, 0.8), (2.3, -0.3), (1.95, -1.15)]          # the rolled rim, from its root in the bowl round to the lobe
ANTIHELIX = [(1.2, -1.02), (1.62, -0.45), (1.8, 0.4), (1.62, 1.25), (1.4, 1.95), (1.3, 2.75)]; LOWER_CRUS = [(1.45, 1.3), (1.1, 1.44), (0.6, 1.48), (0.0, 1.35)]                   # the inner ridge and its two arms
OUTLINE = [(-0.12, 0.7), (-0.2, 1.5), (-0.02, 2.45), (0.6, 3.25), (1.6, 3.48), (2.48, 2.95), (2.83, 1.95), (2.78, 0.75), (2.48, -0.45), (2.12, -1.4), (1.75, -2.1), (1.15, -2.5), (0.5, -2.25), (0.12, -1.5), (-0.08, -0.7), (-0.15, 0.0)]
def auricle():
    ways = {name: curve([(u, v, 0) for u, v in line], step=0.04)[0][:, :2] for name, line in (('helix', HELIX), ('antihelix', ANTIHELIX), ('crus', LOWER_CRUS))}; trees = {name: cKDTree(line) for name, line in ways.items()}
    def off(name, q): return trees[name].query(q)[0]
    bump = lambda q, u, v, wide, high: numpy.exp(-((q[:, 0] - u) / wide) ** 2 - ((q[:, 1] - v) / high) ** 2)
    def lift(u, v):
        """how far the front of the ear stands out from its plane"""
        q = numpy.stack([u, v], 1); from_ridge = off('antihelix', q); rim = numpy.exp(-(off('helix', q) / 0.24) ** 2) * numpy.clip(0.45 + 0.4 * (v + 0.6), 0.25, 1)
        bowl = 0.95 * bump(q, 0.55, -0.15, 0.72, 0.72) + 0.55 * bump(q, 0.95, 0.85, 0.62, 0.38); ridge = numpy.interp(v, [-1.1, -0.4, 1.0, 2.7], [0.25, 0.42, 0.4, 0.12]) * numpy.exp(-(from_ridge / 0.27) ** 2) + 0.2 * numpy.exp(-(off('crus', q) / 0.17) ** 2); scapha = 0.16 * bump(q, 2.25, 0.9, 0.3, 1.5)
        return 0.3 * rim + ridge - bowl - scapha - 0.15 * bump(q, 0.8, 2.15, 0.35, 0.42) + 0.05 * (u - 1)        # the dip between the two arms is the triangular fossa
    def thick(u, v):
        e = 0.03; steep = numpy.hypot(lift(u + e, v) - lift(u - e, v), lift(u, v + e) - lift(u, v - e)) / (2 * e); return (0.12 + 0.1 * numpy.clip((-1.3 - v) / 0.7, 0, 1)) * numpy.sqrt(1 + numpy.minimum(steep, 2.5) ** 2)
    at = lambda u, v, w: AURICLE + u * BACK + v * UP + w * OUT
    leaf = plate(OUTLINE, thick, origin=AURICLE, right=BACK, up=UP, round=0.1, bulge=lift)
    roll = sweep([at(u, v, w) for (u, v), w in zip(HELIX, [-0.45, -0.12, 0.2, 0.33, 0.4, 0.45, 0.47, 0.47, 0.42, 0.3, 0.15])], [0.1, 0.15, 0.19, 0.22, 0.24, 0.25, 0.24, 0.21, 0.18, 0.15, 0.08], [0.1, 0.14, 0.15, 0.16, 0.17, 0.17, 0.16, 0.15, 0.14, 0.12, 0.08], side=OUT)
    tragus = join(ellipsoid(at(0.02, -0.18, 0.02), (0.36, 0.5, 0.17), axes=[unit(BACK + 0.45 * OUT), UP, unit(OUT - 0.45 * BACK)]), ellipsoid(at(-0.16, -0.2, -0.25), (0.17, 0.62, 0.4), axes=[BACK, UP, OUT]), k=0.35); antitragus = ellipsoid(at(0.95, -1.05, 0.08), (0.36, 0.2, 0.2), axes=[unit(BACK + 0.4 * UP), unit(UP - 0.4 * BACK), OUT]); lobe = ellipsoid(at(1.05, -1.85, 0.05), (0.72, 0.68, 0.2), axes=[BACK, UP, OUT])
    notch = cone(at(0.45, -0.98, 0.0), at(0.45, -0.98, 0.6), 0.1, 0.2)                              # between the tragus and the antitragus
    passage = sweep([(6.3, 157.6, -0.5), (6.9, 157.6, -0.55), (7.25, 157.65, -0.6)], [0.25, 0.27, 0.27])
    return leaf.join(lobe, k=0.35).join(roll, k=0.18).join(antitragus, k=0.2).join(tragus, k=0.35).cut(notch, k=0.12).cut(passage, k=0.12)
FLARE, TALL = 17.0, 5.75                 # how far the ears stand off the head, in degrees, and how tall they are
def laid_back(ear):
    """the auricle turned back toward the head about its front edge, and made no taller than TALL"""
    turn = numpy.radians(FLARE) - numpy.arctan2(BACK[0], -BACK[2]); size = min(1.0, TALL / (ear.hi - ear.lo)[1]); c, s = numpy.cos(turn), numpy.sin(turn); K = numpy.array([[0, -UP[2], UP[1]], [UP[2], 0, -UP[0]], [-UP[1], UP[0], 0]]); spin = numpy.eye(3) - s * K + (1 - c) * K @ K
    return Shape(lambda p: size * ear.f((p - AURICLE) @ spin / size + AURICLE), ear.lo - 0.8, ear.hi + 0.5)
EAR = laid_back(auricle())            # the left auricle: the skin takes it from here
def auricle_cartilage(): return EAR.grow(-0.025).keep(half(AURICLE - 1.35 * UP + 1.0 * BACK, unit(-UP + 0.35 * BACK)), k=0.15)      # there is none in the lobe


# ---- the middle ear: the drum, and the hammer, anvil and stirrup that carry its movement to the inner ear
DRUM = vec(4.28, 157.72, -0.2); DRUM_OUT = unit((0.8, -0.42, 0.35)); DRUM_UP = unit(vec(0, 1, 0) - DRUM_OUT[1] * DRUM_OUT); DRUM_BACK = numpy.cross(DRUM_UP, DRUM_OUT)
if DRUM_BACK[2] > 0: DRUM_BACK = -DRUM_BACK
NAVEL = DRUM - 0.14 * DRUM_OUT                                                                       # the drum is drawn in here by the tip of the hammer
def ear_at(back, up, inward): return DRUM + back * DRUM_BACK + up * DRUM_UP - inward * DRUM_OUT
def eardrum():
    ring = [(0.43 * numpy.cos(a), 0.47 * numpy.sin(a)) for a in numpy.linspace(0, 2 * numpy.pi, 17)[:-1]]; right = DRUM_BACK; way = numpy.sign(numpy.cross(right, DRUM_UP) @ DRUM_OUT)
    return plate(ring, 0.02, origin=DRUM, right=right, up=DRUM_UP, round=0.015, bulge=lambda x, y: -way * 0.14 * numpy.clip(1 - numpy.hypot(x / 0.43, y / 0.47), 0, 1) ** 0.85)
HAMMER_HEAD = ear_at(-0.02, 0.72, 0.24); ANVIL_BODY = ear_at(0.22, 0.7, 0.28); STIRRUP_HEAD = ear_at(0.22, 0.12, 0.44)
OVAL_WINDOW = STIRRUP_HEAD + 0.33 * unit((-0.95, 0.12, -0.25))
def hammer():
    handle = sweep([NAVEL - 0.035 * DRUM_OUT, ear_at(-0.03, 0.2, 0.1), ear_at(-0.04, 0.42, 0.09), ear_at(-0.03, 0.56, 0.17)], [0.045, 0.04, 0.05, 0.055]); spur = cone(ear_at(-0.04, 0.42, 0.1), ear_at(-0.04, 0.42, 0.02), 0.045, 0.025); thorn = cone(ear_at(-0.04, 0.5, 0.13), ear_at(-0.24, 0.42, 0.12), 0.035, 0.012)
    return handle.join(spur, thorn, k=0.03).join(ellipsoid(HAMMER_HEAD, (0.115, 0.14, 0.11), axes=[DRUM_BACK, DRUM_UP, DRUM_OUT]), k=0.05)
def anvil():
    short = cone(ANVIL_BODY, ear_at(0.52, 0.66, 0.26), 0.08, 0.03); long = sweep([ANVIL_BODY, ear_at(0.27, 0.45, 0.27), ear_at(0.27, 0.25, 0.3), ear_at(0.25, 0.14, 0.35), STIRRUP_HEAD + 0.05 * DRUM_OUT], [0.08, 0.045, 0.036, 0.034, 0.034])
    return ellipsoid(ANVIL_BODY, (0.115, 0.125, 0.085), axes=[DRUM_BACK, DRUM_UP, DRUM_OUT]).join(short, long, k=0.05).cut(ellipsoid(HAMMER_HEAD, (0.13, 0.155, 0.125), axes=[DRUM_BACK, DRUM_UP, DRUM_OUT]))
def stirrup():
    way = unit(OVAL_WINDOW - STIRRUP_HEAD); along = unit(vec(0.25, 0, -0.97) - (vec(0.25, 0, -0.97) @ way) * way); start = STIRRUP_HEAD + 0.03 * way
    legs = [sweep([start + 0.05 * way, start + 0.11 * way + s * 0.075 * along, start + 0.2 * way + s * 0.12 * along, OVAL_WINDOW + s * 0.115 * along], [0.028, 0.024, 0.023, 0.026]) for s in (-1, 1)]
    plate_ = ellipsoid(OVAL_WINDOW, (0.16, 0.08, 0.022), axes=[along, numpy.cross(way, along), way]); return cone(start, start + 0.05 * way, 0.035, 0.033).join(*legs, k=0.02).join(plate_, k=0.02)

# ---- the inner ear: a hall with the snail in front of it and three hoops behind
RIDGE = unit((0.8, 0, -0.6))          # the way the petrous bone runs, outward and back
HALL = OVAL_WINDOW + 0.2 * unit((-0.9, 0.05, -0.4))
def vestibule(): return join(ellipsoid(HALL, (0.15, 0.22, 0.27), axes=[(0.9, 0, 0.44), (0, 1, 0), (-0.44, 0, 0.9)]), ellipsoid(HALL + (-0.02, 0.09, -0.12), (0.13, 0.13, 0.17)), k=0.1).cut(ellipsoid(OVAL_WINDOW, (0.03, 0.08, 0.16), axes=[(0.95, 0, 0.3), (0, 1, 0), (-0.3, 0, 0.95)]), k=0.02)
SNAIL_AXIS = unit((0.62, -0.15, 0.77)); SNAIL = HALL + vec(-0.12, -0.08, 0.4)
def cochlea():
    """two and a half turns, narrowing as they climb"""
    a = unit(numpy.cross(SNAIL_AXIS, (0, 1, 0))); b = numpy.cross(SNAIL_AXIS, a); turn = numpy.linspace(0, 2.5 * 2 * numpy.pi, 60); share = turn / turn[-1]; wide = 0.33 * (1 - share) ** 0.8 + 0.06; start = numpy.arctan2((HALL - SNAIL) @ b, (HALL - SNAIL) @ a) + 0.5
    line = SNAIL + (wide * numpy.cos(start + turn))[:, None] * a + (wide * numpy.sin(start + turn))[:, None] * b + (0.42 * share ** 0.9)[:, None] * SNAIL_AXIS
    tube_ = sweep([HALL + (0, -0.05, 0.12)] + [tuple(q) for q in line], numpy.concatenate([[0.13], 0.118 - 0.07 * share]), at=numpy.linspace(0, 1, 61), step=0.03); return tube_.join(cone(SNAIL, SNAIL + 0.36 * SNAIL_AXIS, 0.13, 0.05), k=0.05)      # wound about a pillar of bone
def hoops():
    """the three canals, each square to the other two, each with a swelling at one foot"""
    across = unit(numpy.cross((0, 1, 0), RIDGE)); foot = HALL + vec(0.03, 0.12, -0.2); up = vec(0, 1, 0); out = []
    for name, a, b, middle, swell in (('front', across, up, foot + 0.23 * up + 0.05 * across, 0), ('back', RIDGE, up, foot + 0.22 * RIDGE + 0.06 * up, 1), ('side', unit(RIDGE - 0.35 * across), across, foot + 0.17 * RIDGE + 0.02 * across - 0.02 * up, 0)):
        gap = {'front': -90, 'back': 180, 'side': 180}[name]; angles = numpy.radians(gap + numpy.linspace(38, 322, 14)); line = [middle + 0.3 * numpy.cos(t) * a + 0.3 * numpy.sin(t) * b for t in angles]; line = [foot] + line + [foot]
        out.append(sweep(line, [0.055] * len(line), step=0.03)); out.append(ellipsoid(line[2 if not swell else -3], (0.085, 0.085, 0.085)))
    return join(*out, k=0.03)


def add(body):
    def e(name, shape, voxel=0.022, **more): return body.add(name, shape, 'organs', 'senses', voxel=voxel, **more)
    nest = e('Left lens', lens(), 0.02); ring = ciliary_body(); veil = iris()
    e('Left sclera', sclera(), 0.026); e('Left cornea', cornea(), 0.02, smooth=1); e('Left choroid', coat(GLOBE - 0.112, 0.05, lambda a: 0.592, 0.1), 0.02); e('Left retina', coat(GLOBE - 0.17, 0.046, lambda a: 0.5 + 0.025 * numpy.abs(numpy.cos(22 * a)), 0.075), 0.02)      # its front edge is scalloped
    e('Left corona ciliaris', ring, 0.014, smooth=1); e('Left iris', veil.cut(nest.grow(0.006)), 0.013, smooth=1); e('Suspensory ligament of left lens', zonule(), 0.0095, smooth=1)
    e('Anterior chamber of left eyeball', chamber().cut(veil.grow(0.008), nest.grow(0.008)), 0.02); e('Left vitreous body', vitreous().cut(nest.grow(0.012), ring.grow(0.008)), 0.028)
    e('Suspensory ligament of left eyeball', hammock(), 0.026); e('Tarsal plate of left upper eyelid', tarsus(True), 0.028); e('Tarsal plate of left lower eyelid', tarsus(False), 0.028)
    e('Left lacrimal gland', lacrimal_gland(), 0.032)
    sac = e('Left lacrimal sac', sweep([(1.12, 159.25, 7.13), (1.12, 158.8, 7.12), (1.1, 158.2, 7.0), (1.06, 157.55, 6.82)], [0.1, 0.18, 0.17, 0.12]), 0.028); e('Left nasolacrimal duct', sweep([(1.06, 157.53, 6.81), (1.02, 157.0, 6.64), (1.0, 156.2, 6.38), (0.98, 155.55, 6.18)], [0.12, 0.11, 0.12, 0.16], [0.12, 0.11, 0.12, 0.13]), 0.028)
    drains = [[(1.76, 159.07 + s * 0.17, 7.42), (1.72, 159.07 + s * 0.27, 7.42), (1.55, 159.04 + s * 0.2, 7.38), (1.3, 158.93 + s * 0.07, 7.25), (1.16, 158.9 + s * 0.03, 7.15)] for s in (1, -1)]; bulbs = [ellipsoid(vec(d[1]), (0.07, 0.055, 0.055)) for d in drains]
    e('Left lacrimal canaliculus', join(*[tube(d, 0.032) for d in drains], k=0.02).cut(sac), 0.012)
    e('Left ampulla of lacrimal canaliculus', join(*bulbs, sweep([d[1] for d in drains], 0.018), k=0.01), 0.01)
    e('Left auricular cartilage', auricle_cartilage(), 0.045)
    e('Left tympanic membrane', eardrum(), 0.013, smooth=1); e('Left malleus', hammer(), 0.012); e('Left incus', anvil(), 0.012); e('Left stapes', stirrup(), 0.009)
    hall = vestibule(); e('Left vestibule of ear', hall, 0.014); e('Left cochlea', cochlea().cut(hall.grow(0.004)), 0.014); e('Left semicircular canals', hoops().cut(hall.grow(0.004)), 0.012)
