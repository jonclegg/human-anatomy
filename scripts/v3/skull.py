# The skull: one vault field shared by the bones of the braincase, one orbit, one nasal cavity, divided along the sutures;
# then the mandible, the teeth, the hyoid, the cartilages of the nose and the joint of the jaw.
import numpy
from scipy.interpolate import PchipInterpolator
from shapes import *

# landmarks other modules can use (left side; mirror x for the right)
EYEBALL = vec(3.05, 159.07, 6.35)             # centre of the left eyeball
EYEBALL_RADIUS = 1.27
ORBIT_CENTRE = vec(3.05, 159.25, 6.5)         # middle of the opening of the left orbit
ORBIT_APEX = vec(1.45, 160.05, 2.9)
FORAMEN_MAGNUM = vec(0, 155.8, -2.8)
SELLA = vec(0, 160.1, 1.7)                    # where the pituitary sits
OPTIC_CANAL = [(1.55, 160.2, 3.25), (0.8, 160.85, 1.9)]
SUPERIOR_ORBITAL_FISSURE = vec(1.95, 159.85, 2.9)
ROUND_FORAMEN = [(1.65, 159.2, 2.2), (1.85, 158.55, 3.7)]
OVAL_FORAMEN = [(2.35, 159.2, 1.4), (2.35, 156.6, 1.65)]
SPINOUS_FORAMEN = [(2.95, 159.2, 0.75), (2.95, 156.6, 0.8)]
CAROTID_CANAL = [(2.75, 156.0, -0.25), (2.7, 157.5, -0.1), (2.2, 158.0, 0.25), (1.35, 158.55, 0.8), (1.2, 159.3, 1.0)]
JUGULAR_FORAMEN = [(2.65, 156.0, -1.3), (2.75, 157.3, -1.35), (3.0, 158.5, -1.7)]
HYPOGLOSSAL_CANAL = [(0.6, 157.0, -1.75), (1.6, 156.55, -1.1), (2.4, 156.1, -0.5)]
INTERNAL_ACOUSTIC_MEATUS = [(1.6, 158.2, -1.5), (2.5, 158.35, -1.0)]
EXTERNAL_ACOUSTIC_MEATUS = [(6.9, 157.6, -0.55), (5.6, 157.65, -0.4), (4.3, 157.75, -0.2)]
JAW_JOINT = vec(4.38, 157.35, 0.85)           # middle of the condyle of the mandible
STYLOID_TIP = vec(3.92, 154.95, 0.05)
MASTOID_TIP = vec(5.35, 156.2, -1.5)
MENTAL_FORAMEN = vec(2.12, 150.95, 6.95)
MANDIBULAR_FORAMEN = vec(3.85, 154.3, 2.6)
INFRAORBITAL_FORAMEN = vec(2.3, 156.75, 7.3)
HYOID_BODY = vec(0, 149.85, 3.45)
HYOID_HORN_TIP = vec(2.15, 150.9, 0.5)

# the ridges the teeth stand in: points along the middle of each, half-widths, and which way is outward there
UPPER_ROW = [(0, 154.65, 8.56), (0.75, 154.65, 8.44), (1.66, 154.68, 7.95), (2.06, 154.7, 7.2), (2.32, 154.7, 6.2), (2.42, 154.85, 5.0), (2.35, 155.1, 4.4)]; UPPER_ROW_WIDTH = [0.48, 0.48, 0.52, 0.56, 0.64, 0.64, 0.5]
UPPER_ROW_OUT = [(0, 0, 1), (0.3, 0, 1), (0.8, 0, 0.6), (1, 0, 0.3), (1, 0, 0.1), (1, 0, 0), (1, 0, 0)]
LOWER_ROW = [(0, 151.1, 8.08), (0.7, 151.1, 7.95), (1.3, 151.15, 7.52), (1.72, 151.35, 6.9), (2.12, 151.65, 5.9), (2.62, 152.08, 4.65), (2.95, 152.45, 3.9)]; LOWER_ROW_WIDTH = [0.42, 0.42, 0.44, 0.46, 0.54, 0.56, 0.4]
LOWER_ROW_OUT = [(0, 0, 1), (0.35, 0, 1), (0.75, 0, 0.7), (0.9, 0, 0.45), (0.95, 0, 0.3), (0.95, 0, 0.3), (0.95, 0, 0.3)]

GAP = 0.05                                    # the hairline left at a suture


def both(shape):
    """a shape modelled on the left, on both sides"""
    reach = numpy.maximum(numpy.abs(shape.lo[0]), numpy.abs(shape.hi[0]))
    def f(p): q = p.copy(); q[:, 0] = numpy.abs(q[:, 0]); return shape.f(q)
    tone = shape.tone and (lambda p: shape.tone(numpy.abs(p) * [1, 0, 0] + p * [0, 1, 1]))
    return Shape(f, (-reach, *shape.lo[1:]), (reach, *shape.hi[1:]), tone)
def true(function, lo=(-FAR,) * 3, hi=(FAR,) * 3, h=0.04):
    """a Shape from any function of the points that is below 0 inside, its values turned into distances"""
    def f(p):
        g = function(p); steps = [(function(p + numpy.eye(3)[c] * h) - g) / h for c in range(3)]
        return g / numpy.maximum(numpy.sqrt(sum(s * s for s in steps)), 0.35)
    return Shape(f, lo, hi)
def through(points):
    """a function of one number that runs smoothly through (place, value) pairs and stays level beyond them"""
    points = numpy.array(sorted(points), float); fine = numpy.linspace(points[0, 0], points[-1, 0], 400); values = PchipInterpolator(points[:, 0], points[:, 1])(fine)
    return lambda t: numpy.interp(t, fine, values)
def rise(t): t = numpy.clip(t, 0, 1); return t * t * (3 - 2 * t)
def wave(t, seed=0): return 0.11 * numpy.sin(2 * numpy.pi * t / 0.62 + 1.6 * numpy.sin(2 * numpy.pi * t / 2.3 + seed)) + 0.06 * numpy.sin(2 * numpy.pi * t / 0.37 + seed)


# ---- the braincase. Its outline on the midline (y, z), from the brow over the top to the back and along the base
MIDDLE = vec(0, 163.0, -1.2); HALF_WIDTH = 7.38
OUTLINE = [(161.7, 8.62), (163.2, 8.62), (165.0, 8.2), (166.8, 7.15), (168.6, 5.2), (169.9, 2.3), (170.5, -0.8), (170.1, -3.8), (168.85, -6.9), (166.7, -8.95), (164.9, -9.95), (163.0, -10.3), (161.2, -10.05), (159.6, -9.4), (158.1, -8.3), (156.8, -6.75),
           (155.85, -4.8), (155.6, -2.8), (155.75, -1.1), (156.4, 0.4), (157.0, 1.8), (157.4, 3.0), (158.3, 4.3), (159.7, 5.7), (160.4, 7.0), (160.9, 8.1)]
_turn = numpy.array([numpy.arctan2(y - MIDDLE[1], z - MIDDLE[2]) for y, z in OUTLINE]); _turn[_turn < _turn[0] - 1e-6] += 2 * numpy.pi; _far = numpy.array([numpy.hypot(y - MIDDLE[1], z - MIDDLE[2]) for y, z in OUTLINE])
_fine = numpy.linspace(0, 2 * numpy.pi, 1441); _reach = CubicSpline(numpy.append(_turn, _turn[0] + 2 * numpy.pi), numpy.append(_far, _far[0]), bc_type='periodic')(_fine)
_full = through([(0, 2.2), (45, 2.1), (90, 2.15), (150, 2.1), (180, 2.05), (240, 2.2), (300, 2.2), (360, 2.2)])   # how square the cross-section is, by the angle

def vault():
    """the whole braincase as one solid"""
    def f(p):
        q = p - MIDDLE; pinch = 0.17 * numpy.exp(-((p[:, 2] - 4.3) / 2.3) ** 2 - ((p[:, 1] - 161.0) / 3.4) ** 2)   # narrower behind the eyes
        x = numpy.abs(q[:, 0]) / (1 - pinch); r = numpy.hypot(q[:, 1], q[:, 2]); rho = numpy.sqrt(x * x + r * r).clip(1e-6)
        turn = numpy.mod(numpy.arctan2(q[:, 1], q[:, 2]), 2 * numpy.pi); reach = numpy.interp(turn, _fine, _reach); n = _full(numpy.degrees(turn))
        return rho - ((x / rho / HALF_WIDTH) ** n + (r / rho / reach) ** n + 1e-12) ** (-1 / n)
    near = true(f); return Shape(lambda p: numpy.where(numpy.linalg.norm((p - MIDDLE) / (1, 1, 1.3), axis=1) < 4, -2.0, near.f(p)), (-7.5, 155.4, -10.5), (7.5, 170.7, 8.9))
VAULT = vault()

def orbit():
    """the eye socket: a cone lying on its side, its inner wall straight back, its outer wall at 45 degrees"""
    places = [2.5, 2.9, 4.0, 5.2, 6.5, 8.6]; cx, cy, wide, high, square = [through(list(zip(places, v))) for v in ([1.36, 1.45, 2.15, 2.75, 3.05, 3.15], [160.12, 160.05, 159.65, 159.35, 159.25, 159.25], [0.1, 0.3, 0.93, 1.52, 1.84, 1.95], [0.1, 0.34, 0.95, 1.5, 1.76, 1.8], [2, 2, 2.1, 2.3, 2.5, 2.6])]
    def f(p):
        x, y, z = p.T; w, h, n = wide(z), high(z), square(z); e = ((numpy.abs(x - cx(z)) / w) ** n + (numpy.abs(y - cy(z)) / h) ** n + 1e-9) ** (1 / n)
        return numpy.maximum(numpy.maximum((e - 1) * numpy.minimum(w, h), 2.6 - z), z - 8.8)
    return true(f, (1.0, 157.3, 2.6), (5.3, 161.2, 8.8))
ORBIT = orbit()
ORBIT_WALL = ORBIT.grow(0.23).keep(half((3.0, 159.2, 6.75), (0.42, -0.2, 1)), k=0.1)
NOSE = join(sweep([(0, 156.35, 9.8), (0, 156.35, 8.0), (0, 156.4, 6.0), (0, 156.45, 2.2)], [1.05, 1.18, 1.32, 1.2], [1.15, 1.27, 1.32, 1.25], power=2.6, cap=0.2),
            sweep([(0, 158.0, 10.4), (0, 158.35, 7.6), (0, 158.6, 5.2), (0, 158.3, 3.5)], [0.42, 0.52, 0.55, 0.5], [0.9, 1.35, 1.25, 1.0], power=2.4, cap=0.2), k=0.5)

JAW_SOCKET = ellipsoid(JAW_JOINT + (0.05, 0.1, 0.02), (1.15, 0.92, 0.85), axes=[(1, 0, 0.25), (0, 1, 0), (-0.25, 0, 1)])   # mandibular fossa
EAR_CANAL = sweep(EXTERNAL_ACOUSTIC_MEATUS, [0.42, 0.36, 0.34], cap=0.3)
CLIVUS = plate([(-z, y) for z, y in [(-1.3, 155.3), (-0.75, 156.1), (-0.02, 157.8), (0.55, 159.2), (0.95, 160.0), (2.4, 159.4), (2.8, 157.6), (1.8, 156.4), (0.2, 155.4)]], 1.15, right=(0, 0, -1), up=(0, 1, 0), round=0.3)
def base_inside():
    """what stands up from the floor of the braincase: the three steps of the skull base"""
    front = join(both(ORBIT.grow(0.26).keep(half((0, 0, 7.6), (0, 0, 1)))), box((0, 158.7, 5.75), (1.2, 1.45, 2.3), round=0.2), k=0.3)
    body = join(box((0, 158.4, 2.35), (0.98, 1.3, 1.3), round=0.25), box((0, 159.7, 3.15), (1.05, 0.95, 0.75), round=0.2), k=0.25)                                          # body of the sphenoid
    back = join(box((0, 159.8, 0.98), (0.6, 0.88, 0.17), axes=[(1, 0, 0), (0, 1, -0.08), (0, 0.08, 1)], round=0.12), both(ball((0.62, 160.62, 1.02), 0.18)), k=0.15)          # dorsum sellae
    wing = both(join(sweep([(0.4, 160.62, 3.1), (1.6, 160.75, 3.45), (2.9, 161.1, 3.9), (4.0, 161.6, 4.1), (5.0, 162.0, 3.9)], [0.6, 0.55, 0.5, 0.45, 0.4], [0.2, 0.2, 0.24, 0.28, 0.35], side=(0, 0, 1)), cone((1.05, 160.95, 3.0), (0.98, 160.95, 2.12), 0.24, 0.12), k=0.25))   # lesser wing, anterior clinoid process
    rock = both(join(sweep([(5.9, 158.5, -2.2), (4.6, 158.7, -1.6), (3.2, 158.7, -0.85), (2.0, 158.55, -0.05), (1.25, 158.45, 0.65)], [1.3, 1.1, 0.88, 0.66, 0.42], [1.0, 1.0, 0.98, 0.82, 0.55], side=(0.5, 0, 1)), sweep([(4.6, 157.7, -1.7), (3.2, 157.4, -0.95), (2.0, 157.3, -0.15), (1.2, 157.5, 0.65)], [1.0, 0.95, 0.8, 0.55], 0.9, side=(0.5, 0, 1)), ellipsoid((3.7, 159.4, -0.95), (0.5, 0.42, 0.4)), k=0.4))   # petrous pyramid, with the bump of the anterior canal
    bumps = both(join(JAW_SOCKET.grow(0.2), EAR_CANAL.grow(0.3), k=0.2))
    crest = join(sweep([(0, 156.0, -4.8), (0, 157.6, -7.1), (0, 160.2, -9.4)], [0.14, 0.2, 0.3], 0.32, side=(1, 0, 0)), ellipsoid((0, 160.2, -9.55), (0.7, 0.55, 0.4)), sweep([(0, 160.2, -9.4), (0, 163.5, -9.75), (0, 167.5, -7.6)], [0.25, 0.2, 0.12], 0.22), k=0.4)   # inner occipital crest and bump
    return front, body.cut(ellipsoid(SELLA, (0.72, 0.68, 0.56)), k=0.12), back, wing, rock, bumps, crest, CLIVUS
def cavity():
    wall = through([(155, 0.36), (158, 0.38), (160, 0.45), (162, 0.5), (171, 0.5)])
    inner = Shape(lambda p: VAULT.f(p) + wall(p[:, 1]), VAULT.lo, VAULT.hi)
    front, body, back, wing, rock, bumps, crest, slope_ = base_inside()
    return inner.cut(front, body, slope_, k=0.25).cut(back, wing, k=0.12).cut(rock, k=0.35).cut(bumps, crest, k=0.3)
CRANIAL_CAVITY = cavity()                     # the inside of the braincase: the brain and its coverings fill it (negative inside)
WALL = VAULT.cut(CRANIAL_CAVITY)

# ---- the sutures, as lines the regions are drawn from
_coronal = through([(161.0, 4.75), (161.9, 4.15), (163.2, 3.95), (165.0, 3.3), (167.5, 2.45), (169.2, 1.95), (170.6, 1.7)])       # y -> z
_lambdoid = through([(0, 165.45), (0.35, 165.25), (0.8, 164.9), (2.2, 163.7), (4.0, 161.7), (5.1, 160.35), (5.9, 159.05), (6.6, 158.3)])             # |x| -> y
_squamous = through([(-30, 140), (-5.6, 140), (-5.5, 158.95), (-4.4, 159.6), (-3.4, 159.95), (-2.9, 160.7), (-1.9, 161.75), (-0.4, 162.3), (1.0, 162.3), (2.4, 161.9), (3.1, 161.75), (3.5, 162.0), (6, 162.0)])   # z -> y
_occipital = through([(-5.6, 7.2), (-5.3, 6.0), (-4.4, 5.0), (-3.4, 4.35), (-2.4, 3.75), (-1.75, 3.2), (-1.2, 2.3), (-0.6, 1.75), (0.2, 1.3), (1.2, 1.05)])   # z -> |x|
_sphenoid = through([(0, 1.15), (0.9, 1.12), (1.5, 1.05), (2.2, 0.75), (2.9, 0.42), (3.3, 0.6), (3.9, 1.5), (4.7, 2.35), (5.6, 2.75)])  # |x| -> z

def _front_side(p):
    """below 0 on the frontal bone's side of the coronal and sphenofrontal sutures"""
    x, y, z = numpy.abs(p[:, 0]), p[:, 1], p[:, 2]; roof = 3.85 + 0.75 * rise((x - 3.4) / 1.2); line = numpy.where(y > 161.9, _coronal(y), roof + (4.15 - roof) * rise((y - 161.0) / 0.9))
    return line - z + wave(y, 1) * rise((y - 163) / 2)
def _above_face(p):
    """below 0 above the sutures between the frontal bone and the face"""
    x, y, z = numpy.abs(p[:, 0]), p[:, 1], p[:, 2]; return 160.08 + 0.4 * rise((x - 3.5) / 1.2) + 0.42 * rise((1.7 - x) / 0.4) * rise((z - 6.7) / 0.4) - y
def _above_lambdoid(p): return _lambdoid(numpy.abs(p[:, 0])) + 1.1 * wave(p[:, 0] * 1.25, 2) - p[:, 1]
def _inside_occipital(p): return numpy.abs(p[:, 0]) - _occipital(p[:, 2]) - 0.35 * wave(p[:, 2], 4) * rise((-2.0 - p[:, 2]) / 1.5)
def _above_squamous(p): return _squamous(p[:, 2]) + 0.35 * wave(p[:, 2] * 0.8, 3) - p[:, 1]
def _back(p): return rise((p[:, 1] - 158.9) / 0.5) * rise((1.25 - numpy.abs(p[:, 0])) / 0.3)      # the dorsum sellae stands behind the line of the clivus
def _sphenoid_side(p): x, y, z = numpy.abs(p[:, 0]), p[:, 1], p[:, 2]; return _sphenoid(x) + 0.22 * numpy.clip(y - 158.6, 0, 3.4) * rise((x - 3.4) / 1.5) - 0.45 * _back(p) - z
def region(*functions, lo, hi):
    """where all the functions are below 0, drawn in by half a suture"""
    parts = [true(f) for f in functions]
    def f(p): return numpy.max([part.f(p) for part in parts], 0) + GAP / 2
    return Shape(f, lo, hi)
def other(function): return lambda p: -function(p)

ARCH = sweep([(4.75, 157.05, 5.75), (5.6, 157.2, 4.85), (6.1, 157.5, 3.7), (6.32, 157.85, 2.4), (6.28, 158.1, 1.2), (6.1, 158.3, -0.2), (6.35, 158.9, -2.0)], [0.75, 0.62, 0.42, 0.34, 0.36, 0.28, 0.1], [0.36, 0.3, 0.24, 0.22, 0.32, 0.4, 0.2], side=(0, 1, 0))   # the cheek arch, one rod for both its bones
ARCH_SUTURE = half((6.1, 157.65, 3.85), (0, -1.0, 0.75)).keep(half((0, 0, 4.9), (0, 0, 1)))      # behind and above it the temporal bone, before and below the zygomatic
CHEEK_SUTURE = half((3.85, 156.65, 6.4), numpy.cross((1.3, -2.4, -1.1), (0.62, 0.0, 0.78)) * -1)   # medial of it the maxilla


def frontal():
    brow = join(sweep([(0.3, 161.4, 8.2), (1.4, 161.75, 8.1), (2.6, 162.1, 7.65), (3.5, 162.2, 7.1)], [0.3, 0.42, 0.36, 0.2], 0.34), k=0.3)                                   # superciliary arch
    rim = sweep([(1.1, 160.35, 7.75), (1.55, 161.05, 7.75), (2.5, 161.45, 7.65), (3.6, 161.4, 7.2), (4.55, 160.95, 6.45), (5.0, 160.2, 5.85)], [0.42, 0.38, 0.36, 0.36, 0.38, 0.36], [0.4, 0.45, 0.5, 0.5, 0.45, 0.42])
    line = sweep([(4.95, 160.5, 5.85), (5.05, 161.5, 5.35), (5.15, 163.0, 4.75), (5.35, 164.6, 3.9)], [0.36, 0.3, 0.24, 0.1], [0.4, 0.28, 0.2, 0.1])                               # temporal line
    whole = WALL.join(both(join(brow, rim, line, k=0.5)), k=0.9).join(both(ORBIT_WALL.keep(box((3, 161, 6), (2.6, 1.4, 2.6)))), k=0.25).join(ellipsoid((0, 160.75, 7.6), (0.95, 0.6, 0.62)), k=0.7)
    notch = both(cone((2.35, 160.7, 8.6), (2.35, 160.95, 7.0), 0.13, 0.1))                                                                                                    # supraorbital notch
    whole = whole.cut(both(ORBIT), k=0.12).cut(notch, k=0.1).cut(box((0, 159.9, 5.3), (0.72, 0.75, 1.75), round=0.2), k=0.1).cut(both(ellipsoid((4.3, 160.6, 6.2), (0.5, 0.42, 0.6))), k=0.2).cut(CRANIAL_CAVITY, k=0.0)
    return whole.keep(region(_front_side, _above_face, lo=(-6.6, 159.6, 1.2), hi=(6.6, 170.6, 9.1)))
def parietal(side):
    split = lambda p: wave(p[:, 2] * 1.1, 5) * rise((p[:, 2] + 11) / 2) - p[:, 0]                                                                                              # sagittal suture
    lo, hi = ((-0.4, 158.0, -10.6), (7.7, 170.8, 4.6)) if side > 0 else ((-7.7, 158.0, -10.6), (0.4, 170.8, 4.6))
    return WALL.keep(region(split if side > 0 else other(split), other(_front_side), _above_lambdoid, _above_squamous, lo=lo, hi=hi))
def occipital():
    condyles = both(ellipsoid((1.72, 155.55, -1.65), (0.52, 0.52, 1.2), axes=[(0.92, 0.25, 0.36), (-0.25, 0.97, 0), (-0.36, -0.05, 0.93)]))
    bump = ellipsoid((0, 160.35, -9.6), (0.7, 0.42, 0.35)).join(both(sweep([(0, 160.5, -9.65), (1.8, 160.65, -9.2), (3.8, 160.0, -7.65), (5.3, 159.0, -5.4)], [0.2, 0.16, 0.16, 0.1], 0.14)), sweep([(0, 160.1, -9.45), (0, 158.1, -8.12), (0, 156.2, -5.6)], [0.14, 0.1, 0.08], 0.1),
           both(sweep([(0.1, 158.0, -7.95), (1.7, 158.05, -7.55), (3.4, 157.5, -5.6)], [0.12, 0.1, 0.06], 0.08)), k=0.4)                                                      # protuberance, nuchal lines, outer crest
    side = both(ellipsoid((2.9, 156.25, -1.75), (0.7, 0.42, 0.42)))                                                                                                           # jugular process
    tubercle = ball((0, 156.35, 0.05), 0.2)
    hole = sweep([(0, 153.0, -2.75), (0, 158.0, -2.75)], 1.52, 1.82, cap=0.1)
    whole = WALL.join(bump, tubercle, k=0.55).join(side, k=0.5).join(condyles, k=0.6).cut(hole, k=0.3)
    whole = whole.cut(both(sweep(HYPOGLOSSAL_CANAL, 0.2)), k=0.08).cut(both(sweep(JUGULAR_FORAMEN, [0.45, 0.42, 0.35])), k=0.15).cut(CRANIAL_CAVITY).cut(base_inside()[4].keep(half((0, 157.2, 0), (0, -1, 0)), k=0.8), k=0.12).cut(both(ball((3.25, 157.4, -1.95), 0.5)), k=0.1)        # nothing of the petrous part
    return whole.keep(region(_inside_occipital, other(_above_lambdoid), lambda p: p[:, 2] - 1.12 + 0.45 * _back(p), lo=(-6.6, 154.6, -10.7), hi=(6.6, 165.9, 1.2))).toned(lambda p: (numpy.abs(numpy.abs(p[:, 0]) - 1.75) < 0.75) & (p[:, 1] < 155.5) & (p[:, 2] > -2.9) & (p[:, 2] < -0.45))
def temporal():
    mastoid = join(ellipsoid((5.6, 158.0, -2.4), (0.92, 1.3, 1.6)), cone((5.6, 157.4, -2.0), MASTOID_TIP + (0.0, 0.48, 0.0), 0.85, 0.48), k=0.6).rough(0.03, 0.6, 31)
    tympanic = cone((5.75, 157.5, -0.4), (4.4, 157.45, -0.2), 0.62, 0.6)
    styloid = sweep([(4.35, 157.3, -0.55), (4.15, 156.2, -0.25), STYLOID_TIP + (0, 0.05, 0)], [0.24, 0.16, 0.09]); sheath = ellipsoid((4.25, 156.95, -0.45), (0.45, 0.4, 0.3))
    tubercle = sweep([(3.75, 158.1, 2.0), (4.9, 157.9, 2.05), (6.0, 157.85, 1.95)], [0.22, 0.32, 0.3], 0.3)
    under = ellipsoid((3.2, 157.05, -0.5), (1.1, 0.5, 0.75)).rough(0.05, 0.5, 33)                                                                                             # rough under face of the petrous part
    whole = WALL.join(ARCH, k=0.35).join(mastoid, under, tympanic, k=0.55).join(tubercle, k=0.35).cut(JAW_SOCKET, k=0.15).join(sheath, k=0.3).join(styloid, k=0.2)
    whole = whole.cut(ellipsoid((1.9, 155.6, 0.4), (1.1, 1.15, 1.1)), k=0.5).cut(EAR_CANAL, k=0.1).cut(sweep(CAROTID_CANAL, 0.3), k=0.1).cut(sweep(JUGULAR_FORAMEN, [0.45, 0.42, 0.35]), k=0.15).cut(sweep(INTERNAL_ACOUSTIC_MEATUS, 0.2), k=0.12)
    whole = whole.cut(sweep([(4.75, 156.3, -3.6), (4.75, 156.4, -2.2), (4.6, 156.7, -1.0)], [0.2, 0.28, 0.2], [0.45, 0.5, 0.4]), k=0.25).cut(sweep([(5.6, 159.35, -4.4), (4.95, 158.5, -3.2), (4.1, 157.9, -2.5), (3.2, 157.8, -1.9)], [0.2, 0.3, 0.34, 0.34]), k=0.25)   # digastric notch; groove of the sigmoid sinus
    arch = lambda p: ARCH_SUTURE.f(p) - 9 * rise((4.9 - p[:, 0]) / 0.7)
    return whole.keep(region(other(_above_squamous), other(_inside_occipital), other(_sphenoid_side_outer), arch, lo=(0.8, 154.5, -5.7), hi=(7.7, 162.7, 4.8)))
def _within_arch(p): return numpy.abs(p[:, 0]) - 5.25 - 3 * rise((p[:, 1] - 158.9) / 0.8)
def _sphenoid_side_outer(p):
    """the sphenoid's side, but never out at the cheek arch, which is the temporal bone's all along"""
    return numpy.maximum(_sphenoid_side(p), _within_arch(p))
def sphenoid():
    middle = plate([(0, 158.1), (0, 156.8), (0.05, 155.6), (0.55, 155.4), (0.95, 155.65), (1.2, 156.5), (1.5, 157.4), (1.6, 158.1)], 0.115, origin=(1.3, 0, 3.4), right=(0.03, 0, -1), up=(0, 1, 0), round=0.1)
    outer = plate([(0, 158.1), (0, 156.8), (0.05, 155.75), (0.7, 155.5), (1.5, 155.65), (2.05, 156.3), (1.9, 157.2), (1.95, 158.1)], 0.115, origin=(1.5, 0, 3.4), right=(0.48, 0, -0.88), up=(0, 1, 0), round=0.1)
    root = sweep([(1.5, 158.4, 2.95), (1.45, 157.0, 3.2), (1.5, 155.8, 3.3)], [0.6, 0.42, 0.28], [0.65, 0.32, 0.2]); hook = sweep([(1.32, 155.5, 2.5), (1.4, 155.15, 2.35), (1.62, 155.1, 2.25)], [0.12, 0.09, 0.07])      # pterygoid process and hamulus
    spine = cone((3.0, 157.6, 0.7), (3.05, 156.95, 0.62), 0.25, 0.12)
    whole = WALL.join(both(ORBIT_WALL.keep(box((3.1, 159.6, 3.9), (2.6, 2.0, 2.0)))), k=0.2).join(both(join(root, middle, outer, k=0.2).join(hook, k=0.1).join(spine, k=0.3)), k=0.25)
    whole = whole.cut(both(ORBIT), k=0.1).cut(NOSE, k=0.15)
    slit = sweep([(1.45, 159.35, 3.0), (1.95, 159.9, 3.05), (2.75, 160.6, 3.4)], [0.13, 0.12, 0.07], [0.75, 0.75, 0.7], side=(-0.7, 0.75, 0))                                    # superior orbital fissure
    above_fissure = lambda p: 158.25 - p[:, 1] - 0.8 * (numpy.abs(p[:, 0]) - 2.9) - 6 * rise((3.75 - p[:, 2]) / 0.6)              # below the inferior orbital fissure lies the maxilla
    holes = [sweep(OPTIC_CANAL, 0.21), slit, sweep(ROUND_FORAMEN, 0.17), sweep(OVAL_FORAMEN, 0.2, 0.36, side=(0.5, 0, -0.5)), sweep(SPINOUS_FORAMEN, 0.12), cone((1.35, 158.2, 0.95), (1.35, 156.6, 1.0), 0.28, 0.28), sweep(CAROTID_CANAL, 0.3)]
    whole = whole.cut(*[both(h) for h in holes], k=0.05).cut(both(JAW_SOCKET), k=0.1)
    behind = lambda p: _sphenoid_side(p); front = lambda p: p[:, 2] - 3.55 - 1.45 * rise((numpy.abs(p[:, 0]) - 2.0) / 1.0)
    outside_frontal = lambda p: numpy.minimum(-_front_side(p), p[:, 1] - 160.08 - 0.4 * rise((numpy.abs(p[:, 0]) - 3.5) / 1.2))
    under_parietal = lambda p: p[:, 1] - 162.0 - 3 * rise((p[:, 2] - 4.2) / 0.8)
    return whole.keep(region(behind, front, outside_frontal, under_parietal, _within_arch, above_fissure, lo=(-6.0, 154.8, 0.1), hi=(6.0, 162.4, 5.3)))


# ---- the face
BRIDGE = sweep([(0, 161.2, 7.35), (0, 160.3, 7.5), (0, 159.2, 7.85), (0, 158.0, 8.45), (0, 156.9, 9.2), (0, 156.0, 9.95), (0, 155.2, 10.75)], [0.95, 0.88, 0.8, 0.95, 1.2, 1.3, 1.05], [0.72, 0.75, 0.85, 1.02, 1.12, 1.1, 0.95], power=1.85, cap=0.4)   # the nose as a solid: bones and cartilages are its skin
NASAL_EDGE = through([(157.3, 0.86), (158.2, 0.7), (159.2, 0.6), (160.6, 0.74)])                            # y -> |x|: where the nasal bones meet the maxillae
_nasal = true(lambda p: numpy.max([numpy.abs(p[:, 0]) - NASAL_EDGE(p[:, 1]), 157.5 - p[:, 1], p[:, 1] - 160.46, 7.9 - p[:, 2]], 0))
NASAL_BONES = BRIDGE.cut(BRIDGE.grow(-0.26)).keep(Shape(_nasal.f, (-1.0, 157.4, 7.8), (1.0, 160.6, 10.4)))
TEAR_DUCT = sweep([(1.12, 159.1, 7.12), (1.1, 158.2, 7.0), (1.02, 157.2, 6.7), (0.98, 155.6, 6.2)], [0.2, 0.27, 0.22, 0.2])
def maxilla(teeth):
    core = sweep([(2.45, 157.3, 5.75), (2.45, 156.0, 5.85), (2.35, 154.7, 5.9)], [1.3, 1.1, 0.85], [1.6, 1.65, 1.7], power=2.6, cap=0.3)
    arch = sweep(UPPER_ROW, UPPER_ROW_WIDTH, 0.72, side=UPPER_ROW_OUT, power=3.2, cap=0.4, step=0.05)
    up = sweep([(1.65, 156.2, 7.65), (1.42, 157.4, 7.65), (1.14, 158.8, 7.6), (0.98, 159.8, 7.58), (0.92, 160.6, 7.6)], [0.75, 0.62, 0.45, 0.38, 0.35], [0.42, 0.34, 0.27, 0.25, 0.24], side=(0.45, 0, -0.9))                                                            # frontal process
    out = sweep([(2.6, 156.9, 6.35), (3.7, 156.65, 6.25), (4.7, 156.6, 5.9)], [1.05, 0.95, 0.8], [0.85, 0.72, 0.6], side=(0, 1, 0))                                                 # zygomatic process
    rim = sweep([(1.5, 157.35, 7.55), (2.4, 157.05, 7.5), (3.4, 157.15, 7.05), (4.2, 157.5, 6.6)], [0.3, 0.34, 0.36, 0.3])
    palate = box((0.9, 154.88, 6.2), (1.35, 0.2, 2.0), round=0.18); spine = cone((0.06, 155.3, 8.3), (0.06, 155.45, 9.2), 0.26, 0.1); eminence = sweep([(1.72, 154.4, 8.05), (1.68, 155.6, 7.95), (1.62, 156.4, 7.75)], [0.32, 0.28, 0.15])                        # hard palate, nasal spine, canine eminence
    whole = join(core, arch, k=0.9).join(up, out, k=0.7).join(rim, k=0.45).join(eminence, k=0.4).join(palate, k=0.3).join(ORBIT_WALL.keep(half((0, 158.0, 0), (0, 1, 0))), k=0.3).join(BRIDGE.cut(BRIDGE.grow(-0.3)).keep(true(lambda p: 157.2 - p[:, 1] + 0.9 * (p[:, 2] - 8.9))).keep(box((0.8, 158.7, 8.2), (0.8, 2.2, 1.5))), k=0.6)
    whole = whole.cut(ellipsoid((2.95, 155.95, 8.05), (0.85, 0.75, 0.45)), k=0.8).cut(ORBIT, k=0.12).cut(NOSE, k=0.15).join(spine, k=0.25).cut(TEAR_DUCT, k=0.1)                      # canine fossa
    whole = whole.cut(cone(INFRAORBITAL_FORAMEN + (0.1, -0.15, 0.4), INFRAORBITAL_FORAMEN + (0.1, 0.2, -0.8), 0.17, 0.12), k=0.08).cut(ellipsoid((0, 153.95, 6.4), (1.25, 0.72, 2.0)), k=0.3).cut(cone((0, 154.0, 7.75), (0, 155.2, 7.55), 0.12, 0.1), k=0.1)
    whole = whole.cut(sweep([(1.5, 158.5, 3.6), (2.6, 158.0, 4.3), (3.7, 157.9, 5.1)], [0.16, 0.2, 0.15], 0.5, side=(0.4, 0, 0.9)), k=0.05).keep(CHEEK_SUTURE.grow(-GAP / 2))
    behind = lambda p: 4.05 + 0.6 * rise((1.8 - p[:, 0]) / 0.4) * rise((155.6 - p[:, 1]) / 0.4) + 2.95 * rise((1.9 - p[:, 0]) / 0.4) * rise((p[:, 1] - 157.6) / 0.35) - p[:, 2]
    whole = whole.keep(region(lambda p: -p[:, 0], lambda p: p[:, 1] - 160.5, behind, lo=(-0.05, 153.5, 3.9), hi=(5.0, 160.6, 9.5)))
    return whole.cut(*[t.grow(0.025) for t in teeth]).cut(Shape(_nasal.f, (-1.1, 157.3, 7.8), (1.1, 160.7, 10.4)).grow(0.04))
def zygomatic():
    body = ellipsoid((4.5, 157.0, 6.1), (1.25, 1.35, 0.5), axes=[(0.78, 0.0, -0.62), (0.0, 1, 0), (0.62, 0.0, 0.78)]); corner = ellipsoid((4.45, 156.1, 5.95), (0.65, 0.65, 0.42), axes=[(0.78, 0.0, -0.62), (0.0, 1, 0), (0.62, 0.0, 0.78)])
    up = sweep([(4.7, 157.6, 6.15), (5.02, 158.7, 5.85), (5.08, 159.7, 5.75), (5.0, 160.7, 5.85)], [0.6, 0.42, 0.37, 0.38], [0.34, 0.32, 0.32, 0.32], side=(0.5, 0, -0.85)); rim = sweep([(2.9, 157.05, 7.35), (3.7, 157.2, 7.0), (4.45, 157.7, 6.5), (4.88, 158.5, 6.05)], [0.24, 0.3, 0.3, 0.26])
    whole = join(body, corner, k=0.6).join(up, ARCH, k=0.6).join(rim, k=0.4).join(ORBIT_WALL.keep(half((3.2, 0, 0), (-1, 0, 0))), k=0.25).cut(ORBIT, k=0.12)
    whole = whole.cut(cone((4.3, 157.3, 7.4), (4.3, 157.2, 5.9), 0.07, 0.07), k=0.06).keep(ARCH_SUTURE_FRONT).keep(half((3.85, 156.65, 6.4), numpy.cross((1.3, -2.4, -1.1), (0.62, 0.0, 0.78))).grow(-GAP / 2))
    lower = sweep([(1.5, 158.5, 3.6), (2.6, 158.0, 4.3), (3.7, 157.9, 5.1)], [0.16, 0.2, 0.15], 0.5, side=(0.4, 0, 0.9))
    deep = lambda p: 5.0 - 3 * rise((p[:, 0] - 4.9) / 0.5) - p[:, 2]
    return whole.cut(lower, k=0.05).keep(region(_above_face_not, deep, lo=(2.7, 155.1, 3.0), hi=(6.7, 160.75, 7.7)))
def _above_face_not(p): return -_above_face(p)
ARCH_SUTURE_FRONT = Shape(lambda p: -ARCH_SUTURE.f(p) + GAP / 2, [-FAR] * 3, [FAR] * 3)
def lacrimal():
    leaf = ORBIT.grow(0.2).cut(ORBIT).join(sweep([(1.05, 159.8, 6.95), (1.08, 158.4, 6.75), (1.05, 157.5, 6.6)], [0.16, 0.18, 0.14], [0.25, 0.25, 0.2]), k=0.15)
    return leaf.keep(region(lambda p: 6.12 - p[:, 2], lambda p: p[:, 2] - 7.05, lambda p: p[:, 1] - 159.95, lambda p: 157.55 - p[:, 1], lambda p: p[:, 0] - 1.7, lo=(0.6, 157.4, 6.0), hi=(1.8, 160.1, 7.2))).cut(TEAR_DUCT, k=0.1).cut(ORBIT)
def upright(outline, half_thick):
    """a leaf standing on the midline, its outline as (z, y)"""
    return plate([(-z, y) for z, y in outline], half_thick, right=(0, 0, -1), up=(0, 1, 0), round=0.05)
def ethmoid():
    sieve = box((0, 160.0, 5.35), (0.68, 0.11, 1.62), round=0.08).cut(*[both(cone((x, 159.7, z), (x, 160.3, z), 0.075, 0.075)) for x in (0.24, 0.46) for z in numpy.arange(4.3, 6.8, 0.36)])
    comb = upright([(4.6, 160.0), (5.6, 160.3), (6.3, 160.62), (6.75, 160.35), (6.85, 159.95), (5.5, 159.85)], 0.13)
    leaf = upright([(3.7, 160.0), (6.8, 160.05), (7.7, 159.2), (7.95, 158.1), (7.4, 156.75), (6.0, 157.0), (4.6, 157.45), (3.65, 158.1)], 0.09)
    cells = join(*[ellipsoid((0.86, y, z), (0.36, 0.42, 0.45)) for y in (158.35, 159.0, 159.55) for z in (3.85, 4.55, 5.25, 5.9)], box((0.95, 158.95, 4.85), (0.28, 0.85, 1.2), round=0.1), k=0.25).keep(box((0.9, 158.9, 4.95), (0.4, 1.1, 1.5), round=0.1), k=0.1)
    curl = lambda top, low, x, z0, z1: sheet([[(x + 0.12, top, z), (x - 0.1, top - 0.35 * (top - low), z), (x - 0.12, low + 0.15, z), (x + 0.06, low, z), (x + 0.2, low + 0.12, z)] for z in numpy.linspace(z0, z1, 4)], 0.13)
    sides = join(cells, curl(158.4, 157.3, 0.62, 3.7, 6.7), curl(159.3, 158.55, 0.56, 3.6, 4.9), k=0.12)                                                                          # with the middle and upper conchae
    return join(sieve, leaf, comb, k=0.08).join(both(sides), k=0.08).join(both(ORBIT_WALL.keep(box((1.1, 158.95, 4.8), (0.5, 1.0, 1.25), round=0.05))), k=0.1).cut(both(ORBIT.grow(0.01))).cut(both(TEAR_DUCT.grow(0.05)))
def palatine():
    leaf = sheet([[(1.34, 158.2, z), (1.36, 156.6, z), (1.38, 155.1, z)] for z in (3.65, 4.1, 4.7)], 0.17); floor = box((0.75, 154.88, 4.1), (0.8, 0.18, 0.55), round=0.14)
    wedge = cone((1.6, 155.0, 3.75), (1.95, 155.0, 3.4), 0.28, 0.18); top = ellipsoid((1.4, 158.2, 4.15), (0.2, 0.2, 0.34)); spine = cone((0.12, 154.9, 3.7), (0.1, 154.85, 3.3), 0.16, 0.1)
    whole = join(leaf, floor, k=0.15).join(wedge, top, spine, k=0.2).keep(half((GAP / 2, 0, 0), (-1, 0, 0)))
    return whole.cut(ORBIT.grow(0.02)).cut(cone((1.55, 154.4, 4.15), (1.5, 156.0, 4.1), 0.1, 0.09), k=0.05)
def vomer():
    leaf = upright([(2.7, 157.65), (3.4, 157.75), (4.6, 157.15), (6.2, 156.65), (7.9, 155.6), (7.9, 155.25), (5.6, 155.15), (4.15, 155.2), (3.4, 156.3)], 0.09)
    return leaf.join(both(sheet([[(0.02, 157.55, 2.75), (0.02, 157.6, 3.3)], [(0.45, 157.72, 2.6), (0.4, 157.75, 3.2)]], 0.16)), k=0.12)
def lower_concha(): return sheet([[(1.28 - 0.1 * abs(t), 156.95, z), (0.95, 157.0, z), (0.66, 156.6, z), (0.62, 156.0, z), (0.85, 155.62 + 0.2 * abs(t), z), (1.05, 155.85, z)] for t, z in zip((-1, -0.3, 0.4, 1), (4.15, 5.3, 6.4, 7.4))], 0.19, along=120, across=80)


# ---- the mandible
_lean = through([(151.2, -0.5), (152.4, -0.4), (153.6, -0.08), (155.0, 0.1), (157.0, 0.24)])                   # how the ramus leans out toward the top
CONDYLE = ellipsoid(JAW_JOINT, (0.82, 0.42, 0.42), axes=[(1, 0, 0.25), (0, 1, 0), (-0.25, 0, 1)])
def mandible(teeth):
    body = sweep([(0, 150.72, 7.72), (0.9, 150.74, 7.5), (1.85, 151.0, 6.6), (2.6, 151.5, 5.2), (3.2, 152.15, 3.9), (3.6, 152.95, 2.7)], [0.46, 0.48, 0.48, 0.5, 0.46, 0.38], [1.08, 1.05, 1.0, 1.02, 1.0, 0.9], side=[(0, 0, 1), (0.35, 0, 1), (0.8, 0, 0.6), (0.85, 0, 0.5), (0.9, 0, 0.45), (0.95, 0, 0.3)], power=2.5, cap=0.4, step=0.05)
    gums = sweep(LOWER_ROW, LOWER_ROW_WIDTH, 0.68, side=LOWER_ROW_OUT, power=3.4, cap=0.4, step=0.05)
    ramus = plate([(-0.75, 157.0), (-1.0, 155.2), (-1.3, 153.4), (-1.75, 152.45), (-2.6, 151.95), (-3.9, 151.3), (-4.9, 151.6), (-4.75, 153.2), (-4.55, 154.6), (-4.8, 156.0), (-4.75, 156.95), (-4.3, 156.7), (-3.6, 155.95), (-2.7, 155.8), (-1.9, 156.35), (-1.35, 157.1)],
                  lambda z, y: 0.27 + 0.06 * numpy.clip(154.5 - y, -1.5, 2), origin=(4.08, 0, 0), right=(0, 0, -1), up=(0, 1, 0), round=0.24, bulge=lambda z, y: _lean(y) - 0.2 * rise((-z - 2.6) / 2.0) * rise((153.6 - y) / 1.6) * 2.2)   # leaning out toward the top, in toward the teeth
    neck = sweep([JAW_JOINT + (0, -0.1, 0.02), (4.4, 156.5, 1.05), (4.3, 155.4, 1.6)], [0.62, 0.36, 0.3], [0.32, 0.36, 0.5], side=(1, 0, 0))
    chin = join(ellipsoid((0, 150.3, 7.95), (0.85, 0.6, 0.4)), ellipsoid((0.85, 150.0, 7.72), (0.45, 0.32, 0.38)), k=0.5)
    ridge = sweep([(4.02, 154.2, 4.55), (3.75, 153.0, 4.6), (3.3, 152.3, 5.0), (2.75, 151.8, 5.9)], [0.24, 0.26, 0.22, 0.1])                                                            # oblique line
    line = sweep([(3.1, 152.4, 3.9), (2.2, 151.4, 5.4), (1.2, 150.6, 6.8)], [0.16, 0.15, 0.08]); spines = both(ball((0.14, 150.4, 7.2), 0.14))                                          # mylohyoid line, mental spines
    half_ = join(body, gums, k=0.5).join(ramus, k=1.1).join(neck, k=0.5).join(CONDYLE, k=0.3).join(chin, ridge, k=0.5).join(line, k=0.3)
    half_ = half_.cut(cone(MENTAL_FORAMEN + (0.5, 0.1, 0.25), MENTAL_FORAMEN - (0.45, 0.1, 0.1), 0.15, 0.1), k=0.08).cut(sweep([(3.4, 154.75, 2.2), MANDIBULAR_FORAMEN, (3.95, 153.6, 3.0)], [0.2, 0.16, 0.12]), k=0.1).join(cone((3.72, 154.1, 2.95), (3.66, 154.5, 2.85), 0.12, 0.08), k=0.1)
    pit = ellipsoid((4.1, 156.75, 1.35), (0.35, 0.3, 0.2))
    return both(half_.cut(pit, k=0.15)).join(spines, k=0.12).cut(*[both(t.grow(0.025)) for t in teeth]).toned(lambda p: (p[:, 1] > 157.35) & (p[:, 2] < 1.4))


# ---- the teeth: (tip of the crown, neck, tip of the root), width along the row, depth across it, kind
UPPER = {'central secondary incisor': [(0.445, 152.66, 9.1), (0.44, 153.8, 8.85), (0.42, 155.2, 8.2), 0.85, 0.66, 'incisor'], 'lateral secondary incisor': [(1.17, 152.68, 8.78), (1.13, 153.8, 8.52), (0.98, 155.35, 8.0), 0.7, 0.58, 'incisor'], 'secondary canine': [(1.78, 152.7, 8.24), (1.73, 153.85, 8.08), (1.58, 155.75, 7.8), 0.76, 0.78, 'canine'],
         'first secondary premolar': [(2.08, 152.92, 7.47), (2.04, 153.8, 7.4), (1.95, 155.6, 7.3), 0.7, 0.88, 'premolar'], 'second secondary premolar': [(2.3, 153.02, 6.77), (2.28, 153.85, 6.73), (2.2, 155.5, 6.7), 0.67, 0.88, 'premolar'],
         'first secondary molar': [(2.44, 153.22, 5.9), (2.42, 153.95, 5.88), (2.42, 155.55, 5.85), 0.98, 1.08, 'molar'], 'second secondary molar': [(2.42, 153.55, 4.95), (2.42, 154.25, 4.93), (2.42, 155.7, 4.88), 0.9, 1.04, 'molar']}
LOWER = {'central secondary incisor': [(0.285, 152.72, 8.72), (0.28, 151.8, 8.4), (0.27, 150.3, 7.6), 0.54, 0.56, 'incisor'], 'lateral secondary incisor': [(0.86, 152.72, 8.56), (0.83, 151.8, 8.22), (0.74, 150.32, 7.5), 0.58, 0.6, 'incisor'], 'secondary canine': [(1.44, 152.76, 8.1), (1.37, 151.85, 7.8), (1.15, 150.2, 7.15), 0.68, 0.74, 'canine'],
         'first secondary premolar': [(1.8, 152.82, 7.42), (1.73, 152.05, 7.22), (1.56, 150.7, 6.8), 0.68, 0.76, 'premolar'], 'second secondary premolar': [(2.08, 152.93, 6.7), (2.02, 152.2, 6.52), (1.88, 150.75, 6.15), 0.7, 0.8, 'premolar'],
         'first secondary molar': [(2.38, 153.1, 5.78), (2.33, 152.45, 5.64), (2.25, 151.4, 5.4), 1.06, 1.0, 'molar'], 'second secondary molar': [(2.7, 153.5, 4.72), (2.66, 152.88, 4.56), (2.6, 151.9, 4.25), 1.02, 0.96, 'molar']}
def tooth(tip, neck, root, wide, deep, kind, outward, upper):
    tip, neck, root = vec(tip), vec(neck), vec(root); up = unit(tip - neck); L = numpy.linalg.norm(tip - neck); out = vec(outward) - (vec(outward) @ up) * up; out = unit(out); along = numpy.cross(up, out); w, d = wide / 2, deep / 2
    at = lambda a, o, u: neck + along * a * w + out * o * d + up * u * L
    if kind == 'incisor':    # a chisel, thick at the neck, thin and wide at the edge
        crown = sweep([at(0, 0, -0.12), at(0, 0.05, 0.25), at(0, 0.1, 0.65), at(0, 0.02, 0.93)], [w * 0.78, w * 0.9, w * 0.99, w * 0.95], [d * 0.88, d * 0.82, d * 0.46, d * 0.22], side=along, power=[2, 2.3, 3, 3.5], cap=0.5)
        crown = crown.cut(ellipsoid(at(0, -1.0, 0.62), (w * 0.7, L * 0.34, d * 0.42), axes=[along, up, out]), k=0.1)
        ends = [(0, 0)]
    elif kind == 'canine':
        crown = sweep([at(0, 0, -0.12), at(0, 0.05, 0.3), at(0, 0.08, 0.62), at(0, 0.0, 0.96)], [w * 0.8, w * 0.96, w * 0.98, w * 0.42], [d * 0.86, d * 0.95, d * 0.66, d * 0.2], side=along, cap=0.7)
        crown = crown.join(cone(at(0, 0.5, 0.2), at(0, 0.12, 0.92), 0.14, 0.09), k=0.2); ends = [(0, 0)]
    else:
        cusps = [(0, 0.55, 1.0), (0, -0.55, 0.88)] if kind == 'premolar' else [(0.48, 0.55, 0.95), (-0.48, 0.55, 0.95), (0.48, -0.55, 0.97), (-0.48, -0.55, 0.9)]
        crown = sweep([at(0, 0, -0.18), at(0, 0, 0.25), at(0, 0, 0.6), at(0, 0, 0.78)], [w * 0.78, w * 0.94, w * 0.99, w * 0.85], [d * 0.78, d * 0.96, d * 0.98, d * 0.82], side=along, power=[2.2, 2.6, 3.0, 3.0], cap=0.25)
        crown = crown.join(*[ellipsoid(at(a, o, h - 0.24), ((w * 0.5 if kind == 'molar' else w * 0.75), L * 0.26, d * 0.44), axes=[along, up, out]) for a, o, h in cusps], k=0.12)
        grooves = [cone(at(-0.8, 0, 1.0), at(0.8, 0, 1.0), 0.085, 0.085)] + ([cone(at(0, -0.85, 1.0), at(0, 0.85, 1.0), 0.075, 0.075)] if kind == 'molar' else [])
        crown = crown.cut(*grooves, k=0.1)
        ends = {'premolar': [(0, 0.32), (0, -0.32)] if upper and neck[2] > 7 else [(0, 0)], 'molar': [(0.5, 0.45), (-0.5, 0.45), (0, -0.62)] if upper else [(0.52, 0), (-0.52, 0)]}[kind]
    stem = root - neck; deepest = numpy.linalg.norm(stem); roots = []
    for a, o in ends:
        thick_a, thick_o = (w * 0.72, d * 0.78) if ends == [(0, 0)] else ((w * 0.42, d * 0.42) if len(ends) > 2 else ((w * 0.7, d * 0.42) if kind == 'premolar' else (w * 0.38, d * 0.72)))
        start = neck + along * a * w * 0.75 + out * o * d * 0.8 + up * 0.08; shift = along * a * w + out * o * d
        roots.append(sweep([start, start + stem * 0.35 + shift * 0.12, start + stem * 0.72 + shift * 0.1, neck + shift * 0.75 + stem * 0.97 - along * 0.05], [thick_a, thick_a * 0.9, thick_a * 0.62, thick_a * 0.2], [thick_o, thick_o * 0.88, thick_o * 0.58, thick_o * 0.18], side=along, cap=0.8))
    whole = roots[0].join(*roots[1:], k=0.05)
    if len(ends) > 1: whole = whole.join(sweep([neck + up * 0.05, neck + stem / deepest * (0.42 if kind == 'molar' else 0.6)], [w * 0.75, w * 0.62], [d * 0.78, d * 0.62], side=along, power=2.4, cap=0.3), k=0.12)   # the trunk the roots part from
    return whole.join(crown, k=0.1)
def teeth(table, upper):
    middle = (0, 5.2) if upper else (0, 4.6); out = {}
    for name, (tip, neck, root, wide, deep, kind) in table.items():
        z = neck[2]; way = (0.1 if 'central' in name else 0.5, 0, 1.0) if 'incisor' in name else ((0.85, 0, 0.55) if 'canine' in name else ((1, 0, 0.32) if 'first secondary premolar' in name else (1, 0, 0.12 if upper else 0.28)))
        out[name] = tooth(tip, neck, root, wide, deep, kind, way, upper)
    return out


# ---- hyoid, nose cartilages, jaw joint, ligaments
def hyoid():
    body = sweep([(0, 149.85, 3.5), (0.7, 149.9, 3.35), (1.2, 150.0, 3.0)], [0.55, 0.52, 0.42], [0.3, 0.27, 0.24], side=(0, 1, 0), power=2.4)
    great = sweep([(1.1, 150.0, 3.05), (1.65, 150.1, 2.3), (2.0, 150.4, 1.4), (2.1, 150.75, 0.65)], [0.34, 0.26, 0.2, 0.2], [0.18, 0.14, 0.13, 0.18], side=(0, 1, 0)).join(ball(HYOID_HORN_TIP, 0.21), k=0.15)
    small = sweep([(1.2, 150.2, 3.0), (1.33, 150.6, 2.75), (1.4, 150.95, 2.6)], [0.2, 0.14, 0.09])
    return both(join(body, great, k=0.2).join(small, k=0.12).cut(ellipsoid((0.45, 149.85, 3.05), (0.6, 0.4, 0.17)), k=0.15)).rough(0.01, 0.5, 43)
def nose_cartilages():
    """the gristle that carries the nose below its bones, more than 1 mm under the skin of both faces (face.py): the side plates, the wings and the wall between"""
    # a side plate: from the lower edge of the nasal bone down to the wing, its inner edge along the septum, its outer edge at the opening in the skull
    side = sheet([[(-0.12, 158.0, 9.74), (0.34, 157.92, 9.62), (0.66, 157.8, 9.22), (0.9, 157.68, 8.6), (1.0, 157.6, 8.1)], [(-0.1, 157.42, 10.24), (0.4, 157.34, 10.04), (0.78, 157.24, 9.55), (1.04, 157.14, 8.9), (1.16, 157.1, 8.3)],
                  [(-0.1, 156.85, 10.7), (0.42, 156.78, 10.46), (0.86, 156.72, 9.9), (1.17, 156.68, 9.1), (1.28, 156.66, 8.4)], [(-0.08, 156.3, 11.12), (0.38, 156.24, 10.92), (0.86, 156.2, 10.25), (1.22, 156.2, 9.3), (1.36, 156.2, 8.5)], [(-0.08, 155.85, 11.36), (0.32, 155.8, 11.2), (0.8, 155.78, 10.5), (1.22, 155.78, 9.5), (1.4, 155.78, 8.6)]], 0.14, along=90, across=90)
    side = side.keep(upright([(10.0, 158.0), (11.6, 156.6), (11.25, 156.15), (10.95, 156.3), (10.45, 156.54), (9.8, 156.62), (9.2, 156.46), (8.85, 156.42), (8.62, 156.75), (8.72, 157.2), (9.0, 157.5), (9.4, 157.8)], 1.6), k=0.09).keep(half((0.09, 0, 0), (-1, 0, 0)), k=0.05)
    # a wing: one curled leaf. The inner limb runs up the pillar between the nostrils, turns over at the tip in a dome, and the broad outer limb arches back over the nostril
    middle = [(0.18, 155.06, 9.6), (0.145, 155.25, 10.2), (0.15, 155.54, 10.8), (0.31, 155.93, 11.3), (0.66, 156.05, 11.08), (0.97, 156.08, 10.6), (1.24, 156.07, 10.05), (1.42, 156.06, 9.5), (1.5, 156.04, 9.15)]
    across = [(0.3, 1, 0), (0, 1, -0.3), (0, 0.6, -0.8), (0, 0.9, -0.45), (-0.15, 1, -0.3), (-0.3, 1, -0.15), (-0.2, 1, 0), (-0.1, 1, 0), (0, 1, 0)]
    wing = sweep(middle, [0.11, 0.14, 0.17, 0.23, 0.34, 0.38, 0.37, 0.31, 0.2], [0.06, 0.055, 0.06, 0.085, 0.085, 0.08, 0.075, 0.07, 0.06], side=across, power=2.3, step=0.04).join(ellipsoid((0.4, 155.95, 11.2), (0.25, 0.26, 0.15), axes=[(1, 0, -0.5), (0, 1, 0), (0.5, 0, 1)]), k=0.12)
    for place, size, back in (((1.58, 155.9, 8.72), (0.06, 0.21, 0.19), middle[-1]), ((1.7, 155.62, 8.4), (0.055, 0.16, 0.15), (1.58, 155.9, 8.72))):      # the minor cartilages behind it, on a thread of tissue
        wing = wing.join(ellipsoid(place, size, axes=[(1, 0, 0.3), (0, 1, 0), (-0.3, 0, 1)]), cone(back, place, 0.055, 0.055), k=0.12)
    wall = upright([(8.05, 158.0), (8.7, 158.4), (9.6, 157.72), (10.12, 157.42), (10.52, 156.98), (10.95, 156.5), (11.16, 156.12), (11.0, 155.82), (10.5, 155.55), (9.6, 155.43), (8.6, 155.5), (8.05, 155.75), (7.55, 156.4)], 0.08)
    return side, wing, wall


def add(body):
    b, c = lambda name, shape, group='skull', **more: body.bone(name, shape, group, **more), lambda name, shape, group='skull', **more: body.bone(name, shape.toned(True), group, **more)
    upper, lower = teeth(UPPER, True), teeth(LOWER, False)
    b('Frontal bone', frontal(), voxel=0.075); b('Left parietal bone', parietal(1), paired=False, voxel=0.09); b('Right parietal bone', parietal(-1), paired=False, voxel=0.09)
    b('Occipital bone', occipital(), voxel=0.08); b('Left temporal bone', temporal(), voxel=0.065); b('Sphenoid bone', sphenoid(), voxel=0.06)
    b('Ethmoid', ethmoid(), voxel=0.045); b('Left maxilla', maxilla(list(upper.values())), voxel=0.06); b('Left zygomatic bone', zygomatic(), voxel=0.06); b('Left nasal bone', NASAL_BONES.keep(half((GAP / 2, 0, 0), (-1, 0, 0))), voxel=0.045)
    b('Left lacrimal bone', lacrimal(), voxel=0.045); b('Left palatine bone', palatine(), voxel=0.045); b('Vomer', vomer(), voxel=0.045); b('Left inferior nasal concha', lower_concha().cut(TEAR_DUCT.grow(0.02)), voxel=0.045)
    b('Mandible', mandible(list(lower.values())), 'mandible', voxel=0.07); b('Hyoid bone', hyoid(), 'hyoid', voxel=0.05)
    for jaw, row in (('upper', upper), ('lower', lower)):
        for name, shape in row.items():
            b(f'Left {jaw} {name} tooth', shape, 'teeth', voxel=0.04)
    side, wing, wall = nose_cartilages()
    c('Left lateral nasal cartilage', side.cut(wall.grow(0.01), join(NASAL_BONES, body.bones['Left maxilla'], k=0.25).grow(0.02)), voxel=0.035); c('Left major alar cartilage', wing.cut(wall.grow(0.02), side.grow(0.02), body.bones['Left maxilla'].grow(0.02)), voxel=0.03); c('Septal nasal cartilage', wall.cut(NASAL_BONES.grow(0.03), body.bones['Ethmoid'].grow(0.02)), voxel=0.045)

    temple, jaw = body.bones['Left temporal bone'], body.bones['Mandible']; joint = 'jointCapsules'
    disc_ = ellipsoid(JAW_JOINT + (0.05, 0.28, 0.02), (0.98, 0.5, 0.68), axes=[(1, 0, 0.25), (0, 1, 0), (-0.25, 0, 1)]).cut(CONDYLE.grow(0.06)).keep(JAW_SOCKET.grow(-0.04)).keep(half(JAW_JOINT + (0, 0.05, 0), (0, -1, 0)))
    c('Left articular disc of temporomandibular joint', disc_, joint, voxel=0.045)
    sleeve = sweep([JAW_JOINT + (0.04, 0.6, 0.05), JAW_JOINT + (0.04, 0.1, 0.05), JAW_JOINT + (0.0, -0.62, 0.1)], [1.05, 1.08, 0.72], [0.82, 0.76, 0.5], side=(1, 0, 0.25), cap=0.1); inside = sweep([JAW_JOINT + (0.04, 1.0, 0.05), JAW_JOINT + (0.04, 0.1, 0.05), JAW_JOINT + (0.0, -1.0, 0.1)], [0.9, 0.94, 0.5], [0.68, 0.62, 0.3], side=(1, 0, 0.25), cap=0.1)
    c('Left articular capsule of temporomandibular joint', fit(sleeve.cut(inside), [temple, jaw, disc_], 0.02).keep(half((0, 157.98, 0), (0, 1, 0))).keep(half((0, 156.88, 0), (0, -1, 0))), joint, voxel=0.045)
    band = lambda rows, thick, clear=(), **more: fit(sheet(rows, thick, **more), [temple, jaw, *clear], 0.02)
    c('Left lateral temporomandibular ligament', band([[(5.95, 157.6, 1.95), (5.6, 156.8, 1.5), (5.05, 155.95, 1.25)], [(5.9, 157.7, 1.4), (5.6, 157.0, 1.1), (5.1, 156.2, 0.95)]], 0.17), joint, voxel=0.045)
    c('Left sphenomandibular ligament', band([[(3.05, 156.9, 0.75), (3.35, 155.7, 1.3), (3.62, 154.45, 2.0)], [(3.15, 156.85, 0.95), (3.45, 155.7, 1.65), (3.6, 154.6, 2.6)]], 0.14, [body.bones['Sphenoid bone']]), joint, voxel=0.045)
    c('Left stylomandibular ligament', band([[(4.0, 155.4, -0.02), (4.05, 154.3, 0.45), (4.0, 153.15, 1.05)], [(4.08, 155.6, 0.1), (4.15, 154.6, 0.6), (4.05, 153.5, 1.05)]], 0.14), joint, voxel=0.045)
    c('Left stylohyoid ligament', fit(tube([STYLOID_TIP + (0, -0.05, 0), (2.9, 153.0, 1.3), (1.42, 151.0, 2.62)], 0.09), [temple, body.bones['Hyoid bone']], 0.01), 'ligaments', voxel=0.04)
    c('Left pterygospinous ligament', fit(sweep([(3.05, 156.95, 0.6), (2.8, 156.8, 1.2), (2.42, 156.65, 1.75)], 0.12, 0.07, side=(0, 1, 0)), [body.bones['Sphenoid bone']], 0.0), joint, voxel=0.035)
    nape = upright([(-9.35, 159.6), (-7.75, 157.6), (-5.75, 155.6), (-4.8, 154.4), (-5.2, 152.0), (-5.4, 150.2), (-5.6, 148.6), (-6.7, 146.6), (-7.9, 144.9), (-8.25, 145.1), (-7.9, 149.0), (-7.9, 153.0), (-8.6, 156.5), (-9.45, 158.9)], 0.07)
    c('Nuchal ligament', fit(nape, [body.bones['Occipital bone']], 0.02), 'spinalLigaments', voxel=0.05)
