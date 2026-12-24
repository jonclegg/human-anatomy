# The bones of the shoulder, arm and hand, with their joint cartilage, ligaments and joint capsules. Palms face forward, so the radius lies on the outer side.
import numpy
from shapes import *
from scipy.interpolate import RBFInterpolator, RectBivariateSpline
from legbones import sweep, hull, share, soft, join, ray_bone, phalanx, tip_bone, head_cartilage, ORDER
from ligaments import layer, strap, band, capsule, stub, together, web, finger_joint

# ---- landmarks for the muscles: joint centres, bone axes and points of attachment (left side, cm)
SHOULDER = vec(16.68, 138.2, -3.0)         # centre of the head of the humerus
ELBOW = vec(22.2, 110.4, -3.4)             # middle of the hinge
ELBOW_AXIS = unit((1, 0.13, -0.08))        # the hinge line, inner to outer side
WRIST = vec(26.6, 86.2, 1.5)
GLENOID, GLENOID_FACE = vec(14.7, 137.65, -3.62), unit((0.83, 0.08, 0.5))      # the socket and the way it looks
CLAVICLE = [(1.75, 140.15, 3.95), (4.1, 140.6, 3.5), (6.8, 140.7, 1.75), (8.8, 141.05, -0.7), (10.6, 141.6, -2.8), (12.6, 141.85, -3.95), (14.75, 141.65, -3.75)]
HUMERUS_SHAFT = [(17.6, 137.0, -2.9), (18.35, 134, -2.75), (19.2, 131, -2.75), (19.9, 127, -3.05), (20.35, 123, -3.5), (20.8, 119, -4.0), (21.55, 115, -4.3), (21.95, 112.6, -4.3)]
ULNA_SHAFT = [(21.75, 108.6, -4.95), (22.4, 106.3, -4.6), (22.95, 103.6, -3.9), (23.2, 101, -3.0), (23.35, 98.3, -2.15), (23.5, 95.5, -1.3), (23.75, 92.5, -0.45), (24.15, 89.5, 0.4), (24.55, 87.3, 1.15)]
RADIUS_SHAFT = [(23.85, 108.5, -3.1), (23.85, 107.2, -2.9), (24.0, 105.6, -2.3), (24.55, 103.6, -1.95), (25.05, 101, -1.85), (25.5, 98.3, -1.75), (25.95, 95.7, -1.35), (26.35, 93, -0.7), (26.7, 90.3, 0.15), (26.95, 88.2, 0.85), (27.05, 87.0, 1.2)]
RADIAL_HEAD = vec(23.85, 108.6, -3.1)
SCAPULA = dict(superior_angle=(8.4, 140.4, -7.9), inferior_angle=(9.46, 125.8, -10.26), spine_root=(6.5, 137.35, -10.0), acromion=(16.2, 141.4, -3.2), acromion_corner=(16.9, 140.7, -6.2), coracoid_tip=(13.35, 139.4, -0.5), notch=(10.95, 139.2, -4.75),
               infraglenoid=(14.1, 135.7, -4.3), supraglenoid=(13.95, 139.5, -3.3), medial_border=[(8.4, 140.4, -7.9), (6.9, 138.8, -9.3), (6.15, 136.7, -10.1), (6.15, 134, -10.5), (6.6, 131.3, -11.0), (7.4, 128.6, -11.1), (8.69, 126.0, -10.62)],
               lateral_border=[(14.0, 135.8, -4.4), (13.46, 133.4, -5.77), (12.51, 130.5, -7.64), (11.48, 128.1, -8.9), (10.26, 126.0, -9.87)], spine_crest=[(6.5, 137.3, -10.1), (9.2, 137.45, -10.2), (11.3, 138.2, -9.6), (13.2, 139.3, -8.5), (14.8, 140.2, -7.5)])
HUMERUS = dict(greater_tubercle=(19.3, 138.6, -2.6), lesser_tubercle=(17.0, 138.4, -0.6), groove=[(17.95, 140.0, -0.9), (18.15, 137, -1.05), (18.55, 133.5, -1.4)], deltoid_tuberosity=(21.1, 124.3, -2.9), medial_epicondyle=(18.7, 110.75, -3.7), lateral_epicondyle=(24.75, 111.1, -3.9))
FOREARM = dict(olecranon=(21.5, 110.9, -5.5), coronoid=(21.7, 108.3, -2.5), ulnar_tuberosity=(22.3, 106.6, -3.55), radial_tuberosity=(23.6, 105.7, -1.5), radial_styloid=(28.5, 85.8, 1.7), ulnar_styloid=(24.45, 85.75, 1.0))
CARPAL_CENTRES = dict(scaphoid=(27.0, 85.5, 1.75), lunate=(25.25, 85.45, 1.75), triquetral=(24.5, 84.6, 2.05), pisiform=(24.4, 84.6, 3.2), trapezium=(28.25, 84.55, 2.6), trapezoid=(27.65, 83.95, 2.0), capitate=(26.45, 84.3, 1.8), hamate=(25.15, 83.9, 2.0))
# base, head, half-width and half-depth of the base, waist, half-width of the head
METACARPALS = [((28.75, 84.25, 2.85), (31.4, 81.35, 4.85), 0.78, 0.72, 0.5, 0.76), ((27.95, 83.5, 2.1), (29.5, 76.75, 3.55), 0.85, 0.78, 0.43, 0.76), ((26.65, 83.35, 1.85), (27.4, 76.95, 3.5), 0.78, 0.8, 0.42, 0.76), ((25.55, 83.3, 2.1), (25.5, 77.35, 3.6), 0.6, 0.68, 0.34, 0.66), ((24.6, 83.35, 2.5), (23.85, 78.05, 3.8), 0.72, 0.62, 0.36, 0.64)]
# the joints of each finger from knuckle to tip: thumb, index, middle, ring, little; and the half-widths there
FINGERS = ['thumb', 'index finger', 'middle finger', 'ring finger', 'little finger']
FINGER_JOINTS = [[(31.5, 81.2, 5.0), (32.45, 78.7, 6.15), (33.15, 76.75, 7.3)], [(29.6, 76.75, 3.75), (30.95, 73.55, 5.45), (31.55, 72.0, 6.95), (31.9, 70.8, 8.75)], [(27.45, 76.95, 3.75), (28.05, 73.35, 6.0), (28.4, 71.35, 7.85), (28.65, 69.95, 9.6)],
                 [(25.5, 77.35, 3.8), (25.6, 73.95, 5.85), (25.75, 72.0, 7.8), (25.8, 71.2, 9.5)], [(23.8, 78.05, 4.0), (23.3, 75.25, 5.7), (23.15, 73.6, 6.95), (23.0, 72.35, 8.3)]]
FINGER_WIDTHS = [(0.78, 0.68, 0.62), (0.76, 0.62, 0.5), (0.78, 0.64, 0.52), (0.72, 0.58, 0.48), (0.64, 0.52, 0.42)]
BACKS = [unit((0.75, 0.25, -0.6))] + [vec(0, 0, -1)] * 4      # the way the back of each finger looks


def clavicle():
    line = sweep(CLAVICLE, [1.12, 0.74, 0.62, 0.6, 0.62, 0.5, 0.42], [1.0, 0.75, 0.66, 0.7, 0.85, 1.12, 0.95], side=(0, 1, 0), power=[2.4, 2.2, 2, 2, 2, 2.3, 2.4], cap=0.35)
    conoid = ellipsoid((11.3, 141.25, -3.85), (0.8, 0.42, 0.45), axes=[(1, 0.1, -0.5), (0, 1, 0), (0.5, 0, 1)]); trapezoid_line = ellipsoid((12.7, 141.45, -3.5), (1.2, 0.25, 0.25), axes=[(1, 0, 0.25), (0, 1, 0), (-0.25, 0, 1)])
    groove = sweep([(5.5, 139.75, 2.6), (7.6, 140.1, 0.7), (9.6, 140.6, -1.9)], 0.35)      # the hollow under it, for the subclavius
    return soft(line).join(ellipsoid((1.95, 139.75, 4.05), (0.75, 0.85, 1.0)), k=0.5).join(conoid, trapezoid_line, k=0.6).cut(groove, k=0.4).toned(lambda p: (p[:, 0] < 1.55 + 0.25 * (p[:, 1] - 139.3)) & (p[:, 0] < 2.1) | (p[:, 0] > 15.0 - 0.3 * (p[:, 1] - 141.6)))


def scapula_neck():
    """the thick outer corner that carries the socket: tall, egg-shaped, a little hollow"""
    up = unit(vec(0, 1, 0) - GLENOID_FACE * GLENOID_FACE[1]); aside = numpy.cross(GLENOID_FACE, up); ring = lambda back, tall, deep: [GLENOID - back * GLENOID_FACE + up * tall * numpy.cos(a) + aside * deep * numpy.sin(a) for a in numpy.linspace(0, 2 * numpy.pi, 13)[:-1]]
    neck = hull(ring(-0.1, 1.72, 1.2) + ring(0.5, 1.6, 1.05) + ring(1.6, 1.15, 0.6) + [(11.85, 138.1, -6.0), (11.7, 136.6, -6.6), (12.1, 138.0, -5.8), (11.95, 136.6, -6.4)], 0.3)      # it tapers into the blade
    face = sweep([GLENOID + vec(-0.02, 1.0, 0.1), GLENOID + vec(0.02, -0.6, -0.05)], [0.85, 1.3], [0.4, 0.5], side=numpy.cross(GLENOID_FACE, (0, 1, 0)), cap=0.9)
    return neck.join(face, k=0.4).cut(ball(SHOULDER, 2.36), k=0.1)
def leaf(outline, stand, thick, origin, right, up):
    """a thin curved plate: outline [(x, y)] on a plane, how far its middle stands off the plane there and half its thickness. All read once onto a fine grid, so asking it is quick"""
    flat_plate = plate(outline, 1.0, round=0.0); points = numpy.asarray(outline, float); lo, hi = points.min(0) - 1.2, points.max(0) + 1.2; x, y = (numpy.arange(lo[c], hi[c] + 0.06, 0.06) for c in (0, 1))
    X, Y = numpy.meshgrid(x, y, indexing='ij'); at = numpy.stack([X.ravel(), Y.ravel()], 1);
    rim = flat_plate.f(numpy.stack([at[:, 0], at[:, 1], 0 * at[:, 0]], 1)).reshape(X.shape)      # a slab 1 cm thick each way: in its middle plane this is the way to the rim, down to -1
    maps = [RectBivariateSpline(x, y, g, kx=1, ky=1) if g is rim else RectBivariateSpline(x, y, g) for g in (rim, stand(at).reshape(X.shape), thick(at).reshape(X.shape))]; slant = numpy.sqrt(1 + maps[1](x, y, dx=1) ** 2 + maps[1](x, y, dy=1) ** 2); maps.append(RectBivariateSpline(x, y, slant))
    o, r = vec(origin), unit(right); u = unit(up); n = numpy.cross(r, u)
    def f(p):
        d = p - o; a, b, h = d @ r, d @ u, d @ n; ca, cb = a.clip(x[0], x[-1]), b.clip(y[0], y[-1]); off = numpy.hypot(a - ca, b - cb); edge, middle, half, lean = (m.ev(ca, cb) for m in maps); e = half * 0.95
        q = numpy.stack([edge + off + e, numpy.abs(h - middle) / lean - half + e], 1); return numpy.linalg.norm(numpy.maximum(q, 0), axis=1) + numpy.minimum(q.max(1), 0) - e
    grid = o + at[:, :1] * r + at[:, 1:] * u + maps[1].ev(at[:, 0], at[:, 1])[:, None] * n; own = rim.ravel() < 0.3; return soft(Shape(f, grid[own].min(0) - 0.4, grid[own].max(0) + 0.4))
def scapula():
    s = {k: numpy.asarray(v, float) for k, v in SCAPULA.items()}
    # the blade: an outline on a slanting plane; how far its middle stands off the plane (hollow in front, over the ribs) and how thick it is, typed in at some places
    right, middle = unit((0.82, 0, 0.57)), vec(10, 133, -8.4); ahead = numpy.cross(right, (0, 1, 0)); flat = lambda q: numpy.stack([(numpy.asarray(q, float) - middle) @ right, numpy.asarray(q, float)[:, 1] - middle[1]], 1)
    rim = [*SCAPULA['medial_border'][::-1], (9.1, 140.2, -7.1), (10.0, 139.8, -5.9), (10.5, 139.45, -5.3), (12.6, 139.0, -4.3), (13.9, 137.4, -4.2), *SCAPULA['lateral_border'], (9.51, 125.55, -10.31)]
    inside = [(8.4, 138.4, -8.6), (10.0, 137.95, -7.45), (11.6, 137.6, -6.1), (8.0, 136.5, -9.7), (10.0, 136.2, -8.6), (12.0, 136.0, -6.8), (8.0, 133.8, -10.35), (10.0, 133.6, -9.4), (11.91, 133.5, -7.86), (8.2, 131.0, -10.7), (10.0, 130.8, -10.14), (11.53, 130.6, -9.17), (8.5, 128.4, -10.85), (9.7, 128.2, -10.59), (10.7, 128.1, -9.92), (9.46, 125.9, -10.26)]
    known = numpy.array(rim + inside, float); stand = RBFInterpolator(flat(known), (known - middle) @ ahead, smoothing=0.02); thick = RBFInterpolator(flat(known), [0.24] * 7 + [0.15] * 3 + [0.35, 0.45] + [0.42, 0.36, 0.3, 0.28, 0.28] + [0.27] + [0.15, 0.15, 0.2, 0.16, 0.14, 0.22, 0.17, 0.14, 0.2, 0.18, 0.15, 0.2, 0.2, 0.18, 0.2, 0.26], kernel='linear', smoothing=0.02)
    blade = leaf(flat(rim), lambda q: stand(q), lambda q: thick(q).clip(0.13, 0.5), middle, right, (0, 1, 0))
    outer = sweep(s['lateral_border'], [0.7, 0.55, 0.45, 0.36, 0.2], [0.55, 0.42, 0.34, 0.28, 0.2], side=(0.5, 0, 0.9)); inner = sweep(s['medial_border'], [0.12, 0.2, 0.26, 0.25, 0.24, 0.26, 0.25])
    # the spine: a plate standing up from the blade, low at the inner border and tall at the outer end, with a thick crest
    base = numpy.array([(6.7, 137.35, -9.8), (8.6, 137.3, -9.0), (10.3, 137.45, -7.8), (11.9, 137.85, -6.4), (13.1, 138.2, -5.5)]); base = base - numpy.array([0.2, 0.17, 0.12, 0.06, 0.04])[:, None] * ahead; crest = s['spine_crest']; half_tall = numpy.linalg.norm(crest - base, axis=1) / 2
    spine = sweep((base + crest) / 2, half_tall - 0.02, [0.2, 0.19, 0.2, 0.27, 0.4], side=[unit(c - b) if n else (0, 0.3, -1) for n, (b, c) in enumerate(zip(base, crest))], power=2.5, cap=0.35)
    edge = sweep(crest, [0.24, 0.36, 0.42, 0.42, 0.5], [0.22, 0.28, 0.32, 0.34, 0.36], side=(0, 1, 0), cap=1.0)
    acromion = sweep([(13.9, 139.75, -7.95), (15.4, 140.5, -7.0), (16.35, 140.95, -5.1), (16.05, 141.3, -3.25)], [0.45, 0.85, 1.08, 0.95], [0.38, 0.42, 0.42, 0.36], side=[(0.45, 0.25, -0.85), (0.8, 0.0, -0.6), (1, -0.25, 0.05), (1, -0.2, 0.25)], power=2.6, cap=0.8)
    coracoid = sweep([(13.1, 138.4, -4.2), (12.55, 139.6, -3.35), (12.4, 140.1, -2.3), (12.85, 139.9, -1.25), (13.4, 139.35, -0.55)], [0.8, 1.05, 0.88, 0.75, 0.62], [0.6, 0.72, 0.62, 0.55, 0.5], side=(1, 0.3, 0.2), cap=0.8)
    corner = ellipsoid((9.5, 126.2, -10.3), (0.8, 0.95, 0.24), axes=[right, (0, 1, 0), ahead])          # the rounded lower corner, where the two borders meet
    whole = blade.join(outer, k=1.0).join(inner, k=0.5).join(corner, k=0.6).join(scapula_neck(), k=0.9).join(spine.cut(ball((14.75, 138.75, -5.75), 0.85), k=0.3), k=0.4).join(edge, k=0.35).join(acromion, k=0.45).join(coracoid, k=0.5)
    whole = whole.cut(ball((11.0, 139.35, -4.75), 0.42), k=0.2).cut(ball(SHOULDER, 2.36), k=0.08)      # the notch for the suprascapular nerve; the socket
    end = clavicle().grow(0.14)
    return whole.cut(end, k=0.1).toned(lambda p: (numpy.abs(numpy.linalg.norm(p - SHOULDER, axis=1) - 2.36) < 0.06) & ((p - GLENOID) @ GLENOID_FACE > -0.7) | (end.f(p) < 0.05))


def trochlea():
    """the spool of the hinge, higher at its inner lip"""
    a, b = vec(20.45, 110.0, -3.2), vec(22.75, 110.35, -3.4)
    return sweep([a + (b - a) * t for t in (0, 0.12, 0.35, 0.62, 0.85, 1)], [1.26, 1.26, 0.98, 0.82, 0.92, 0.95], side=(0, 1, 0), at=[0, 0.12, 0.35, 0.62, 0.85, 1], cap=0.25)
def humerus():
    shaft = soft(sweep(HUMERUS_SHAFT, [2.0, 1.45, 1.1, 1.06, 1.02, 1.06, 1.5, 2.1], [1.6, 1.35, 1.15, 1.15, 1.06, 0.92, 0.88, 0.75], three=[0, 0, 0.05, 0.08, 0.08, 0.1, 0.05, 0], phase=90, cap=1.0))
    great = join(ellipsoid((18.6, 138.45, -2.8), (1.0, 1.5, 1.65)), ellipsoid((18.35, 139.1, -2.4), (0.95, 0.85, 1.15)), k=0.6); small = ellipsoid((16.95, 138.4, -1.12), (0.8, 1.25, 0.95), axes=[(1, 0.15, 0.2), (-0.15, 1, 0), (-0.2, 0, 1)])
    ridges = [sweep([(18.75, 138.4, -1.6), (19.0, 134.5, -1.75), (19.6, 129.5, -2.3)], [0.5, 0.35, 0.1], cap=1.0), sweep([(17.2, 138.0, -1.3), (17.8, 134.3, -1.75), (18.6, 130.5, -2.4)], [0.5, 0.32, 0.1], cap=1.0)]
    groove = sweep([(17.8, 140.6, -1.0), (17.92, 138.6, -0.7), (18.12, 136.5, -0.85), (18.6, 132.0, -1.0)], [0.36, 0.42, 0.34, 0.1], cap=1.0)      # for the long head of the biceps
    deltoid = ellipsoid((20.75, 124.6, -2.9), (0.55, 2.6, 0.6), axes=[(1, 0.12, 0), (-0.12, 1, 0.1), (0, -0.1, 1)]); spiral = ellipsoid((20.3, 124.6, -5.0), (0.55, 4.2, 0.5), axes=[(1, 0.4, 0), (-0.4, 1, 0), (0, 0, 1)])
    outer = sweep([(24.45, 111.3, -4.1), (23.75, 113.2, -4.4), (22.4, 116.6, -4.35), (21.4, 120, -4.0)], [0.45, 0.33, 0.28, 0.08], cap=1.0); inner = sweep([(19.1, 111.3, -3.9), (19.85, 112.9, -4.15), (20.6, 117.0, -4.1)], [0.5, 0.35, 0.08], cap=1.0)
    low = ellipsoid((21.9, 111.5, -4.0), (2.6, 1.3, 0.85)); medial = join(ellipsoid((18.95, 110.75, -3.75), (0.68, 1.0, 0.72), axes=[(1, 0.25, 0.1), (-0.25, 1, 0), (0, 0, 1)]), cone((19.2, 110.9, -3.75), (20.6, 111.3, -3.85), 0.75, 0.85), k=0.5)
    lateral = ellipsoid((24.35, 111.0, -3.95), (0.5, 0.95, 0.75)); capitulum = ellipsoid((23.82, 110.65, -3.45), (0.95, 1.05, 1.08))
    pits = [ellipsoid((21.65, 112.0, -5.3), (1.55, 1.0, 1.05)), ellipsoid((21.55, 112.0, -2.75), (0.75, 0.6, 0.62)), ellipsoid((23.5, 112.25, -2.75), (0.55, 0.45, 0.5))]      # olecranon, coronoid and radial pits
    whole = shaft.join(great, small, k=0.7).join(*ridges, k=0.6).join(deltoid, k=0.9).cut(spiral, k=0.6).join(outer, inner, k=0.5).join(low, k=1.0).join(medial, lateral, k=0.6)
    whole = whole.cut(*pits, k=0.45).join(ellipsoid(SHOULDER, (2.25, 2.25, 2.25)), k=0.3).cut(groove, k=0.3).join(trochlea(), k=0.35).join(capitulum, k=0.22); spool = trochlea()
    def tone(p):
        head = (numpy.linalg.norm(p - SHOULDER, axis=1) < 2.3) & ((p - SHOULDER) @ unit((0.8, -0.5, 0.35)) < 0.75)
        return head | (spool.f(p) < 0.05) & (p[:, 0] > 20.4) | (capitulum.f(p) < 0.05) & (p[:, 2] > -4.1)
    return whole.toned(tone)


def ulna():
    shaft = soft(sweep(ULNA_SHAFT, [0.95, 0.85, 0.72, 0.66, 0.63, 0.58, 0.52, 0.52, 0.6], [1.05, 1.05, 0.92, 0.78, 0.66, 0.58, 0.52, 0.52, 0.6], three=[0, 0.05, 0.1, 0.12, 0.12, 0.1, 0.05, 0, 0], phase=20, cap=0.8))
    olecranon = hull([(20.4, 110.6, -5.5), (22.5, 110.6, -5.5), (20.5, 111.15, -4.7), (22.4, 111.15, -4.7), (20.6, 110.9, -4.15), (22.3, 110.9, -4.15), (20.7, 109.3, -6.05), (22.3, 109.3, -6.05), (21.1, 107.0, -5.75), (22.6, 107.0, -5.75), (20.4, 109.0, -4.2), (22.6, 109.0, -4.2), (21.0, 107.0, -4.2), (22.8, 107.0, -4.2)], 0.45)
    coronoid = hull([(20.3, 108.6, -4.6), (22.7, 108.5, -4.6), (20.35, 108.55, -2.9), (21.6, 108.95, -2.2), (22.4, 108.6, -2.6), (22.75, 108.3, -3.6), (21.2, 107.0, -3.4), (22.5, 106.8, -3.5), (21.4, 106.2, -5.0), (22.9, 106.2, -5.0)], 0.3)
    rough = ellipsoid((22.3, 106.5, -3.75), (0.4, 0.8, 0.35)); edge = sweep([(23.3, 105.8, -3.9), (23.75, 102, -2.75), (23.95, 97, -1.35), (24.2, 91, 0.05)], [0.12, 0.28, 0.25, 0.08], cap=1.0)      # the sharp border toward the radius
    head = ellipsoid((24.85, 86.95, 1.4), (0.75, 0.68, 0.74)); styloid = cone((24.4, 87.1, 1.0), (24.45, 85.82, 1.0), 0.48, 0.2)
    hinge = trochlea().join(ellipsoid((23.82, 110.6, -3.4), (0.98, 1.1, 1.12)), k=0.2).grow(0.13); rim = sweep([(23.85, 109.9, -3.1), (23.85, 107.3, -3.0)], 1.22, cap=0.1)
    whole = shaft.join(olecranon, k=0.6).join(coronoid, k=0.6).join(rough, k=0.4).join(edge, k=0.35).cut(hinge, k=0.12).cut(rim, k=0.15).join(head, k=0.5).join(styloid, k=0.25).cut(ellipsoid((24.75, 85.95, 1.55), (0.4, 0.22, 0.45)), k=0.12)
    return whole.toned(lambda p: (hinge.f(p) < 0.05) | (rim.f(p) < 0.05) & (p[:, 1] > 107.45) | (p[:, 1] < 87.4) & ((p - vec(24.35, 87, 0.95)) @ unit((0.75, 0, 0.6)) > 0.2))
def radius():
    shaft = soft(sweep(RADIUS_SHAFT, [0.95, 0.74, 0.8, 0.72, 0.78, 0.78, 0.74, 0.74, 0.92, 1.3, 1.5], [0.95, 0.74, 0.75, 0.66, 0.62, 0.58, 0.55, 0.56, 0.68, 0.9, 0.95], three=[0, 0, 0, 0.08, 0.13, 0.14, 0.12, 0.08, 0.03, 0, 0], phase=180, cap=0.5))
    head = disc(RADIAL_HEAD, (0.05, 1, -0.1), 1.13, 0.62, 0.52).cut(ball(RADIAL_HEAD + vec(0, 2.35, -0.15), 1.95), k=0.15); lump = ellipsoid((23.65, 105.7, -1.85), (0.5, 1.15, 0.6))      # tuberosity, for the biceps
    end = hull([(25.45, 86.3, 0.95), (25.45, 86.3, 2.1), (26.2, 86.2, 2.65), (28.3, 86.0, 2.35), (28.75, 85.75, 1.6), (28.2, 85.7, 1.9), (27.4, 86.1, 0.15), (26.0, 86.3, 0.45), (28.35, 86.6, 0.75), (25.7, 87.6, 0.8), (25.7, 87.6, 1.9), (28.0, 88.0, 1.9), (28.0, 88.0, 0.6), (26.9, 87.9, 0.3), (26.8, 88.0, 2.2), (26.4, 89.8, 0.0), (27.2, 89.8, 1.0), (26.3, 89.8, 0.9), (27.3, 89.7, 0.1)], 0.28)
    lister = sweep([(27.35, 88.0, 0.2), (27.4, 86.8, 0.15)], [0.15, 0.25]); edge = sweep([(24.0, 104.0, -2.35), (24.35, 101, -2.2), (24.8, 97.5, -1.7), (25.3, 94, -0.85), (25.85, 89.5, 0.6)], [0.08, 0.25, 0.25, 0.22, 0.08], cap=1.0)
    wrist = ellipsoid((26.85, 84.6, 1.5), (2.05, 1.85, 1.5)); beside = ellipsoid((24.85, 86.95, 1.4), (0.86, 0.95, 0.85))
    whole = shaft.join(head, k=0.4).join(lump, k=0.5).join(edge, k=0.35).join(end, k=0.7).join(lister, cone((28.0, 87.2, 1.5), (28.5, 85.85, 1.65), 0.5, 0.22), k=0.3).cut(wrist, k=0.12).cut(beside, k=0.12)
    return whole.toned(lambda p: ((p[:, 1] > 108.05) & (p[:, 1] < 110)) | (wrist.f(p) < 0.05) | (beside.f(p) < 0.05))


def carpals():
    """eight small bones in two rows, drawn overlapping a little (share() parts them)"""
    scaphoid = soft(sweep([(26.35, 85.75, 1.5), (27.0, 85.6, 1.6), (27.55, 85.3, 1.85), (28.0, 85.0, 2.2)], [0.62, 0.6, 0.48, 0.5], [0.66, 0.6, 0.5, 0.52], cap=0.8))
    lunate = hull([(24.45, 85.4, 1.2), (24.4, 85.3, 2.2), (25.1, 86.05, 1.3), (25.1, 86.1, 2.1), (26.1, 85.9, 1.25), (26.1, 85.95, 2.1), (25.9, 85.0, 0.95), (25.8, 85.0, 2.65), (24.8, 84.75, 1.1), (24.8, 84.7, 2.5), (25.3, 85.5, 0.9), (25.3, 85.5, 2.65)], 0.35)
    triquetral = hull([(24.1, 85.1, 1.5), (24.6, 85.35, 1.6), (25.1, 85.0, 1.6), (25.1, 84.6, 2.3), (24.0, 84.5, 1.6), (24.0, 84.6, 2.6), (24.5, 85.1, 2.6), (24.4, 83.85, 1.6), (24.5, 83.85, 2.3), (24.9, 84.1, 1.5), (24.2, 84.2, 2.95), (24.6, 84.4, 2.9)], 0.35)
    pisiform = ellipsoid((24.38, 84.58, 3.22), (0.43, 0.61, 0.52))
    trapezium = hull([(27.4, 85.1, 2.0), (28.0, 85.6, 2.2), (28.4, 85.5, 2.9), (28.9, 84.9, 1.9), (29.15, 84.5, 2.7), (28.7, 83.8, 1.7), (28.6, 83.5, 2.6), (27.9, 83.6, 2.7), (27.5, 84.2, 2.9), (27.6, 84.9, 3.4), (28.2, 84.9, 3.45), (27.8, 84.0, 1.8)], 0.3).join(sweep([(27.75, 85.1, 3.1), (27.65, 84.1, 3.0)], 0.22), k=0.2)
    trapezoid = hull([(27.1, 84.5, 1.25), (28.0, 84.6, 1.3), (28.3, 83.9, 1.3), (27.9, 83.2, 1.35), (27.0, 83.35, 1.4), (27.2, 84.4, 2.7), (27.7, 84.5, 2.7), (27.8, 83.5, 2.7), (27.3, 83.5, 2.7)], 0.25)
    capitate = join(ellipsoid((26.25, 84.95, 1.75), (0.6, 0.62, 0.66)), hull([(25.75, 84.7, 1.1), (27.2, 84.6, 1.05), (25.7, 83.2, 1.0), (27.3, 83.25, 0.95), (27.1, 83.2, 2.5), (25.95, 83.2, 2.6), (26.0, 84.7, 2.6), (26.9, 84.6, 2.65), (26.5, 83.8, 2.75)], 0.25), k=0.3)
    hamate = hull([(25.4, 85.15, 1.4), (25.7, 85.0, 2.2), (24.4, 83.8, 1.4), (24.45, 83.3, 1.3), (25.9, 83.05, 1.05), (25.95, 84.3, 1.05), (24.6, 83.1, 2.4), (25.9, 83.05, 2.5), (25.85, 84.2, 2.5), (24.8, 84.0, 2.5)], 0.25).join(sweep([(25.15, 83.6, 2.3), (25.05, 83.65, 2.95), (25.2, 83.75, 3.25)], [0.38, 0.28, 0.24], [0.5, 0.36, 0.3], side=(1, 0, 0)), k=0.25)
    return {name: shape.grow(0.07) for name, shape in dict(scaphoid=scaphoid, lunate=lunate, triquetral=triquetral, trapezium=trapezium, trapezoid=trapezoid, capitate=capitate, hamate=hamate).items()}, pisiform


def add(body):
    b, k = body.bone, body.bones
    b('Left clavicle', clavicle(), 'chest'); b('Left scapula', scapula(), 'chest'); b('Left humerus', humerus(), 'arm'); b('Left ulna', ulna(), 'arm'); b('Left radius', radius(), 'arm')
    small, pisiform = carpals(); hand = {f'Left {name}': shape for name, shape in small.items()}
    for n, (base, head, wide, deep, waist, tip) in enumerate(METACARPALS):
        hand[f'Left {ORDER[n]} metacarpal bone'] = ray_bone(base, head, wide, deep, waist, tip, 70 + n, bow=0.18, up=BACKS[n])
    parted = share(hand, gap=0.08, k=0.08, reach=0.05); parted['Left pisiform'] = fit(pisiform, [parted['Left triquetral']], 0.06)
    for n, (base, head, wide, deep, waist, tip) in enumerate(METACARPALS): name = f'Left {ORDER[n]} metacarpal bone'; parted[name] = head_cartilage(parted[name], head, base, tip)
    for name, shape in parted.items(): b(name, shape, 'hand', voxel=0.045)
    for n, joints in enumerate(FINGER_JOINTS):
        for j in range(len(joints) - 1):
            start, end = vec(joints[j]), vec(joints[j + 1]); way = unit(end - start); last = j == len(joints) - 2; start, end = start + (-0.02 if last else 0.05) * way, end - 0.05 * way; w = FINGER_WIDTHS[n]
            shape = tip_bone(start, end, w[j] * 0.92, 80 + 5 * n + j, up=BACKS[n]) if last else phalanx(start, end, w[j], w[j + 1] * 0.92, 80 + 5 * n + j, up=BACKS[n], waist=w[j] * 0.66)
            b(f"{'Distal' if last else ('Proximal', 'Middle')[j]} phalanx of left {FINGERS[n]}", shape, 'hand', voxel=0.04)
    ligaments(body)


PALM, BACK = vec(0, 0, 1), vec(0, 0, -1)
def ligaments(body):
    b = body.bones; bone = lambda name: b[f'Left {name}']; put = lambda name, shape, group='arm', voxel=0.045: body.add(f'Left {name}', shape.toned(True), 'skeleton', group, voxel=voxel)
    collar, blade, upper, ulna_, radius_ = (bone(n) for n in ('clavicle', 'scapula', 'humerus', 'ulna', 'radius'))

    # ---- between breastbone and collarbone (the breastbone and first rib are in trunkbones.py)
    chest = [b[n] for n in ('Manubrium', 'Left first rib') if n in b]; inner_end = [collar] + chest
    put('anterior sternoclavicular ligament', strap([(2.6, 140.7, 5.2), (1.9, 140.2, 5.4), (1.2, 139.5, 5.2)], 0.65, inner_end, 0.09, 0.1, k=0.9), 'neck'); put('posterior sternoclavicular ligament', strap([(2.4, 140.3, 2.6), (2.1, 139.5, 2.6), (1.85, 138.7, 2.8)], 0.55, inner_end, 0.09, 0.1, k=0.9), 'trunk')
    put('articular capsule of sternoclavicular joint', capsule(inner_end, (1.85, 140.05, 3.95), (1.25, 1.65, 1.75), 0.08, k=0.9), 'neck')
    put('articular disc of sternoclavicular joint', disc((1.2, 139.95, 3.9), (0.93, 0.33, 0.1), 1.2, 0.11, 0.1).cut(*[shape.grow(0.02) for shape in inner_end], k=0.03), 'neck')
    put('interclavicular ligament', band([(-0.1, 140.0, 3.6), (0.7, 140.15, 3.7), (1.75, 140.95, 3.8)], 0.42, 0.13, side=(0, 0, 1), clear=chest, gap=0.02, fixed=(0, -1)), 'neck')
    put('costoclavicular ligament', band([(2.75, 138.8, 4.4), (3.1, 139.4, 4.05), (3.5, 140.1, 3.65)], [0.6, 0.55, 0.6], 0.16, side=(0.5, 0, 1)), 'trunk')

    # ---- the shoulder
    tip = [collar, blade]; put('acromioclavicular ligament', strap([(14.1, 142.1, -3.9), (15.0, 142.0, -4.1), (16.0, 141.5, -4.3)], 0.65, tip, 0.09, 0.05, side=(0, 1, 0), k=1.0))
    put('articular capsule of acromioclavicular joint', capsule(tip, (15.0, 141.5, -3.85), (1.25, 0.95, 1.5), 0.08), 'trunk'); put('articular disc of acromioclavicular joint', disc((15.1, 141.45, -3.85), (0.9, 0.35, 0.2), 0.75, 0.08, 0.07).keep(half((15.1, 140.95, -3.9), (0, -1, 0))).cut(collar.grow(0.015), blade.grow(0.015), k=0.02))
    put('coraco-acromial ligament', band([(13.1, 139.9, -1.0), (14.5, 140.75, -1.75), (16.0, 141.25, -2.7)], [0.8, 0.6, 0.45], 0.09, side=(-0.2, 1, 0), clear=[upper], gap=0.05), 'trunk')
    put('coracohumeral ligament', band([(12.95, 139.9, -1.9), (14.8, 140.75, -1.75), (16.8, 140.6, -1.6), (18.2, 139.5, -1.35)], [0.4, 0.5, 0.55, 0.5], 0.1, side=(0, 0.7, 0.7), clear=[upper], gap=0.1))
    socket = scapula_neck(); joint = [upper, socket]
    put('articular capsule of glenohumeral joint', capsule(joint, (16.1, 137.9, -3.0), (2.55, 3.0, 2.5), 0.1, k=1.1, axes=[(1, 0.25, 0), (-0.25, 1, 0), (0, 0, 1)]), voxel=0.06)
    for name, points, wide in (('superior', [(14.2, 139.5, -2.9), (15.4, 140.1, -1.4), (16.9, 139.4, -0.4)], 0.3), ('middle', [(14.0, 138.9, -2.3), (15.2, 138.9, -0.9), (16.7, 137.9, -0.6)], 0.4), ('inferior', [(14.2, 137.4, -2.4), (15.4, 137.0, -1.1), (16.8, 136.2, -1.1)], 0.55)): put(f'{name} glenohumeral ligament', strap(points, wide, joint, 0.08, 0.09, k=0.9))
    up = unit(vec(0, 1, 0) - GLENOID_FACE * GLENOID_FACE[1]); aside = numpy.cross(GLENOID_FACE, up); turn = numpy.linspace(0, 2 * numpy.pi, 29)
    rim = [GLENOID + 0.26 * GLENOID_FACE + up * (0.06 + 1.68 * numpy.cos(a)) + aside * ((1.14 - 0.16 * numpy.cos(a)) * numpy.sin(a) - 0.04) for a in turn]; whole = rim + rim[1:3]      # the last bit runs over the first, so the ring closes
    put('glenoid labrum', sweep(whole, 0.23, 0.17, side=GLENOID_FACE, cap=0.2).cut(ball(SHOULDER, 2.3), k=0.03), 'trunk')
    put('inferior transverse scapular ligament', band([(13.95, 138.95, -6.4), (14.6, 138.5, -5.7), (14.75, 138.0, -4.9)], 0.22, 0.07, side=(0, 1, 0)), 'chest'); put('superior transverse scapular ligament', band([(10.3, 139.65, -5.45), (10.9, 139.65, -4.8), (11.7, 139.4, -4.0)], 0.18, 0.08, side=(0, 1, 0)), 'chest')
    put('transverse humeral ligament', strap([(17.2, 138.7, -0.4), (17.9, 138.75, -0.5), (18.7, 138.6, -0.9)], 0.75, [upper], 0.08, side=(0.15, 0, 1), k=0.3))

    # ---- the elbow and forearm
    elbow = [upper, ulna_, radius_, ellipsoid((22.3, 109.8, -3.5), (2.55, 1.15, 1.0))]      # with the joint space filled in
    put('articular capsule of elbow joint', capsule(elbow, (22.15, 110.5, -3.75), (2.75, 2.45, 2.3), 0.09, k=0.8), voxel=0.06)
    put('annular ligament of radius', layer(radius_, disc((23.85, 108.35, -3.08), (0.05, 1, -0.1), 1.6, 0.42, 0.05), 0.12).cut(ulna_.grow(-0.02), k=0.02))
    put('radial collateral ligament', band([(24.75, 111.3, -3.8), (25.1, 110.0, -3.4), (25.05, 108.4, -3.15)], [0.35, 0.45, 0.6], 0.07, side=(0, 0, 1), clear=[upper, radius_], fixed=()))
    put('ulnar collateral ligament', together([band([(18.95, 110.25, -3.45), (19.75, 109.15, -3.0), (20.65, 107.95, -2.85)], [0.3, 0.42, 0.5], 0.07, side=(0.2, 0.2, 1), clear=[upper, ulna_], fixed=(0, -1)), band([(18.95, 110.3, -3.9), (19.65, 109.65, -4.5), (20.55, 109.1, -5.0)], [0.3, 0.45, 0.6], 0.07, side=(0.2, 0.9, 0.5), clear=[upper, ulna_], fixed=(0, -1)), band([(20.3, 109.5, -5.0), (20.15, 108.6, -4.0), (20.3, 108.3, -3.1)], 0.18, 0.07, side=(0, 1, 0), clear=[ulna_], gap=-0.02)]))
    put('quadrate ligament', band([(22.75, 107.3, -3.6), (23.05, 107.25, -3.4), (23.35, 107.2, -3.2)], 0.3, 0.07, side=(0, 0, 1))); put('oblique cord', band([(22.55, 106.9, -3.3), (23.0, 105.7, -2.75), (23.75, 104.1, -2.2)], 0.14, 0.09, side=(1, 0, 0)))
    ulna_edge = [(22.95 + 0.62, 103.6, -3.55), (23.8, 101, -2.75), (23.9, 98.3, -1.85), (24.0, 95.5, -1.05), (24.2, 92.5, -0.2), (24.55, 89.5, 0.65), (24.9, 87.2, 1.2)]; radius_edge = [(23.95, 103.6, -2.3), (24.35, 101, -2.15), (24.75, 98.3, -1.85), (25.2, 95.7, -1.3), (25.6, 93, -0.6), (25.75, 90.3, 0.25), (25.7, 87.2, 1.1)]
    body.add('Interosseous membrane of left forearm', web(ulna_edge, radius_edge, 0.11, 87.6, 103.3).toned(True), 'skeleton', 'arm', voxel=0.045)

    # ---- the wrist: short bands from bone to bone, on the back of the hand or in the palm
    centre = {**CARPAL_CENTRES, 'radius': (27.0, 87.2, 1.4), 'ulna': (24.85, 87.1, 1.4), **{f'ray{n + 1}': vec(base) + 0.09 * (vec(head) - vec(base)) for n, (base, head, *_) in enumerate(METACARPALS)}}
    small = {**{n: bone(n) for n in CARPAL_CENTRES}, 'radius': radius_, 'ulna': ulna_, **{f'ray{n + 1}': bone(f'{ORDER[n]} metacarpal bone') for n in range(5)}}
    def near(points, but=('pisiform',)): lo, hi = numpy.min(points, 0) - 0.35, numpy.max(points, 0) + 0.35; return [s for n, s in small.items() if n not in but and (s.lo < hi).all() and (s.hi > lo).all()]
    def link(start, end, side, wide=0.2, reach=(0.2, 0.8), lift=0.0):
        a, z = (vec(centre[q]) if isinstance(q, str) else vec(q) for q in (start, end)); points = [a + (z - a) * t for t in ((reach[0], 0.5, reach[1]) if isinstance(start, str) else (0, 0.5, 1))]; own = [small[start], small[end]] if isinstance(start, str) and isinstance(end, str) else near(points)
        return strap(points, wide, own, 0.07, lift, side=side, k=0.6)
    thumb_back = unit((0.7, 0.3, -0.6)); thumb_palm = unit((0.1, -0.1, 1))
    put('articular capsule of radiocarpal joint', capsule([radius_, ulna_] + [small[n] for n in ('scaphoid', 'lunate', 'triquetral')], (26.3, 85.9, 1.7), (2.8, 2.0, 1.85), 0.07, k=0.6), 'hand')
    groups = {'dorsal carpometacarpal ligaments': [('trapezium', 'ray1', thumb_back), ('trapezoid', 'ray2', BACK), ('capitate', 'ray3', BACK), ('capitate', 'ray2', BACK, 0.13), ('hamate', 'ray4', BACK), ('hamate', 'ray5', BACK)],
        'palmar carpometacarpal ligaments': [('trapezium', 'ray1', thumb_palm), ((27.6, 84.0, 2.7), (27.95, 82.9, 2.9), PALM, 0.18), ('capitate', 'ray3', PALM), ('hamate', 'ray4', PALM), ('hamate', 'ray5', PALM)],
        'dorsal intercarpal ligaments': [('scaphoid', 'trapezoid', BACK), ('trapezoid', 'capitate', BACK), ('capitate', 'hamate', BACK), ('triquetral', 'hamate', BACK), ('scaphoid', 'lunate', BACK)],
        'dorsal metacarpal ligaments': [('ray2', 'ray3', BACK, 0.17), ('ray3', 'ray4', BACK, 0.17), ('ray4', 'ray5', BACK, 0.17)], 'palmar metacarpal ligaments': [('ray2', 'ray3', PALM, 0.17), ('ray3', 'ray4', PALM, 0.17), ('ray4', 'ray5', PALM, 0.17)],
        'dorsal radiocarpal ligament': [((27.1, 86.7, 0.6), (24.8, 85.0, 1.2), BACK, 0.28)], 'dorsal scaphotriquetral ligament': [((26.8, 85.3, 1.0), (24.6, 84.7, 1.2), BACK, 0.17, None, 0.06)], 'dorsal ulnocarpal ligament': [((24.5, 86.0, 0.9), (25.6, 85.0, 1.0), BACK, 0.17)],
        'palmar capitohamate ligament': [('capitate', 'hamate', PALM, 0.17)], 'palmar lunotriquetral ligament': [('lunate', 'triquetral', PALM, 0.16)], 'palmar scaphotriquetral ligament': [((26.8, 85.4, 2.4), (24.7, 85.0, 2.5), PALM, 0.16, None, 0.06)], 
        'radiate carpal ligament': [((26.45, 84.2, 2.6), end, PALM, 0.21) for end in ((25.4, 84.0, 2.3), (25.4, 85.4, 2.4), (27.4, 85.4, 2.3), (27.5, 83.9, 2.4), (25.7, 83.3, 2.4), (26.9, 83.3, 2.4), (26.5, 85.6, 2.4))],
        'radioscaphocapitate ligament': [((27.9, 86.5, 2.2), (26.6, 85.0, 2.3), PALM, 0.22, None, 0.05)], 'radiocapitate ligament': [((27.5, 86.6, 2.3), (26.4, 84.4, 2.5), PALM, 0.22, None, 0.08)], 'scaphotrapeziotrapezoidal ligament': [((27.5, 85.4, 2.2), (27.4, 84.2, 2.6), PALM, 0.17)],
        'triquetrocapitate ligament': [((24.7, 84.8, 2.6), (26.1, 84.3, 2.6), PALM, 0.14, None, 0.04)], 'triquetrohamate ligament': [('triquetral', 'hamate', PALM, 0.17)],
        'ulnocapitate ligament': [((24.4, 87.2, 2.0), (26.4, 84.3, 2.6), PALM, 0.2, None, 0.09)], 'ulnolunate ligament': [((24.7, 87.2, 2.1), (25.4, 85.6, 2.4), PALM, 0.16, None, 0.04)]}
    for name, links in groups.items(): put(name, together(link(*[(0.2, 0.8) if value is None else value for value in one]) for one in links), 'hand', 0.036)
    put('dorsal radio-ulnar ligament', strap([(24.8, 86.8, 0.7), (25.4, 86.8, 0.6), (26.1, 86.8, 0.5)], 0.25, [radius_, ulna_], 0.07, side=BACK), voxel=0.03); put('palmar radio-ulnar ligament', strap([(24.6, 87.0, 2.2), (25.4, 87.0, 2.3), (26.1, 87.0, 2.5)], 0.25, [radius_, ulna_], 0.07, side=PALM), 'hand', 0.03)
    put('articular disc of distal radio-ulnar joint', hull([(25.75, 86.3, 0.85), (25.75, 86.3, 2.15), (24.75, 86.15, 1.0), (24.75, 86.15, 1.6), (25.75, 86.08, 0.85), (25.75, 86.08, 2.15), (24.75, 85.93, 1.0), (24.75, 85.93, 1.6)], 0.08).cut(bone('lunate').grow(0.02), k=0.02), voxel=0.03)
    side_in = vec(-1, 0, 0)
    put('radial collateral ligament of wrist joint', band([(28.5, 86.1, 1.7), (28.5, 85.6, 1.95), (28.3, 85.0, 2.2)], 0.2, 0.06, side=(0, 0, 1)), voxel=0.03); put('ulnar collateral ligament of wrist joint', band([(24.4, 85.95, 1.15), (24.05, 85.3, 1.9), (24.05, 84.65, 2.75)], 0.2, 0.06, side=(0, 0.6, 0.8), clear=[small['triquetral']], gap=0.0), voxel=0.03)
    put('ulnotriquetral ligament', band([(24.4, 86.5, 1.4), (24.1, 85.8, 1.65), (24.15, 85.1, 1.9)], 0.16, 0.06, side=(0, 0.3, 1)), 'hand', 0.03); put('palmar trapezoideocapitate ligament', band([(27.5, 83.95, 2.55), (27.1, 84.1, 2.68), (26.7, 84.25, 2.55)], 0.2, 0.06, side=(0, 1, 0)), 'hand', 0.03); put('scaphocapitate ligament', band([(27.0, 85.75, 2.4), (26.75, 85.45, 2.5), (26.5, 85.0, 2.4)], 0.18, 0.06, side=(1, -0.6, 0)), 'hand', 0.03)
    put('ulnopisiform ligament', band([(24.25, 87.1, 1.6), (24.05, 86.1, 2.2), (24.25, 85.0, 3.0)], 0.13, 0.06, side=(0, 0, 1)), 'hand', 0.03)
    put('pisohamate ligament', band([(24.55, 84.4, 3.2), (24.8, 84.1, 3.15), (25.1, 83.75, 3.15)], 0.14, 0.08, side=(0, 0, 1)), 'hand', 0.03); put('pisometacarpal ligament', band([(24.4, 84.2, 3.2), (24.45, 83.7, 3.15), (24.55, 83.1, 2.95)], 0.16, 0.08, side=(1, 0, 0)), 'hand', 0.03)
    put('pisotriquetral ligament', strap([(24.1, 84.9, 2.4), (24.0, 84.7, 2.75), (24.1, 84.5, 3.1)], 0.22, [small['pisiform'], small['triquetral']], 0.07, side=side_in), 'hand', 0.03)
    # those hidden between two bones
    for name, spot, size in (('capitohamate interosseous ligament', (25.88, 84.2, 1.45), (0.13, 0.12, 0.25)), ('lunotriquetral interosseous ligament', (24.85, 85.1, 1.95), (0.13, 0.15, 0.2)), ('scapholunate interosseous ligament', (26.1, 85.7, 1.4), (0.13, 0.2, 0.22)), ('trapeziotrapezoidal interosseous ligament', (27.85, 84.45, 2.35), (0.18, 0.14, 0.22)), ('trapezoideocapitate interosseous ligament', (27.2, 83.9, 1.85), (0.18, 0.1, 0.25))): put(name, stub(spot, size), 'hand', 0.03)
    put('interosseous metacarpal ligaments', together(stub((centre[f'ray{n}'] + centre[f'ray{n + 1}']) / 2, (0.18, 0.25, 0.25)) for n in (2, 3, 4)).join(stub((28.4, 83.2, 2.5), (0.3, 0.25, 0.25))), 'hand', 0.03)

    # ---- the knuckles
    capsules, sides, plates = {}, {}, {}
    for n, joints in enumerate(FINGER_JOINTS):
        parts = [bone(f'{ORDER[n]} metacarpal bone')] + [b[f'{p} phalanx of left {FINGERS[n]}'] for p in (('Proximal', 'Distal') if n == 0 else ('Proximal', 'Middle', 'Distal'))]; line = [METACARPALS[n][0], *joints]
        for j in range(len(joints) - 1): capsules[n, j], sides[n, j], plates[n, j] = finger_joint(parts[j], parts[j + 1], joints[j], line[j], joints[j + 1], FINGER_WIDTHS[n][j], BACKS[n])
    pick = lambda store, want: together(shape for key, shape in store.items() if want(*key))
    put('articular capsules of metacarpophalangeal joints', pick(capsules, lambda n, j: j == 0), 'hand', 0.035); put('articular capsules of proximal interphalangeal joints', pick(capsules, lambda n, j: n and j == 1), 'hand', 0.035); put('articular capsules of distal interphalangeal joints', pick(capsules, lambda n, j: n and j == 2 or not n and j == 1), 'hand', 0.035)
    put('collateral metacarpophalangeal ligaments', pick(sides, lambda n, j: j == 0), 'hand', 0.035); put('collateral interphalangeal ligaments of hand', pick(sides, lambda n, j: j > 0), 'hand', 0.035); put('palmar interphalangeal ligaments', pick(plates, lambda n, j: j > 0), 'hand', 0.035)
    heads = [vec(head) - 0.55 * unit(vec(head) - vec(base)) + (0, 0, 0.62) for base, head, *_ in METACARPALS]
    put('deep transverse metacarpal ligament', together(band([heads[n], (heads[n] + heads[n + 1]) / 2 + (0, 0, 0.05), heads[n + 1]], 0.4, 0.07, side=(0, 1, 0)) for n in (1, 2, 3)), 'hand', 0.035)
