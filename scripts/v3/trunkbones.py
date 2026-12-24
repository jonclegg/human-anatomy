# The bones of the trunk: spine, ribs, breastbone, sacrum, tailbone and hip bones, with their discs, cartilages and ligaments.
# Exported for later modules: CANAL (centre line of the vertebral canal), VERTEBRAE, DISCS, FORAMINA (path of the vertebral artery),
# RIBS and CARTILAGES (centre lines, left side), STERNUM, SACRUM_LINE and HIPBONE (named points).
import numpy
from shapes import *
from matplotlib.path import Path
from scipy.interpolate import CubicSpline, RBFInterpolator
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from legbones import HIP, femur

# ---- where the spine runs. Discs from C2-C3 down to L5-S1: (y, z) of the middle, half-width, half-depth, height
DISC_NAMES = ['C2-C3', 'C3-C4', 'C4-C5', 'C5-C6', 'C6-C7', 'C7-T1', *[f'T{n}-T{n + 1}' for n in range(1, 12)], 'T12-L1', 'L1-L2', 'L2-L3', 'L3-L4', 'L4-L5', 'L5-S1']
DISC_TABLE = [(151.82, -0.88, 1.2, 0.84, 0.5), (150.29, -0.80, 1.22, 0.78, 0.5), (148.62, -0.85, 1.35, 0.76, 0.55), (147.03, -1.05, 1.48, 0.76, 0.55), (145.57, -1.43, 1.52, 0.8, 0.5), (144.22, -1.94, 1.65, 0.85, 0.45),
              (142.48, -2.58, 1.66, 0.98, 0.42), (140.48, -3.27, 1.68, 1.1, 0.42), (138.38, -4.05, 1.64, 1.27, 0.45), (136.11, -4.68, 1.6, 1.42, 0.48), (133.55, -4.95, 1.6, 1.55, 0.52), (130.85, -5.05, 1.68, 1.68, 0.56),
              (128.05, -4.80, 1.78, 1.75, 0.6), (125.35, -4.36, 1.86, 1.74, 0.65), (122.47, -3.78, 1.88, 1.73, 0.7), (119.6, -3.04, 2.0, 1.78, 0.78), (116.5, -2.17, 2.1, 1.85, 0.85), (113.25, -1.28, 2.18, 1.88, 0.9),
              (110.05, -0.48, 2.2, 1.88, 0.95), (106.64, -0.06, 2.28, 1.88, 1.0), (103.0, -0.02, 2.34, 1.86, 1.1), (99.63, -0.52, 2.5, 1.86, 1.15), (96.18, -1.51, 2.5, 1.9, 1.05)]
_y, _z = numpy.array([d[0] for d in DISC_TABLE]), numpy.array([d[1] for d in DISC_TABLE])
_lean = numpy.degrees(numpy.arctan2(numpy.r_[0, _z[:-2] - _z[2:], 0], numpy.r_[1, _y[:-2] - _y[2:], 1])); _lean[0], _lean[-1] = -2, 30      # the front of each disc dips by this many degrees


class Place:
    """a point on the spine with its own directions: at(side, up, back) gives the point there"""
    def __init__(self, y, z, lean): t = numpy.radians(lean); self.centre, self.up, self.back = vec(0, y, z), vec(0, numpy.cos(t), numpy.sin(t)), vec(0, numpy.sin(t), -numpy.cos(t))
    def at(self, x, up=0.0, back=0.0): return self.centre + vec(x, 0, 0) + up * self.up + back * self.back
    def way(self, x, up, back): return unit(vec(x, 0, 0) + up * self.up + back * self.back)

DISCS = [Place(_y[k], _z[k], _lean[k]) for k in range(23)]
for place, name, row in zip(DISCS, DISC_NAMES, DISC_TABLE): place.name, place.wide, place.deep, place.tall = name, *row[2:]

# ---- the vertebrae from C3 to L5: tip of the spine (y, z), tip of the transverse process (x, y, z)
ORDER = ['First', 'Second', 'Third', 'Fourth', 'Fifth', 'Sixth', 'Seventh', 'Eighth', 'Ninth', 'Tenth', 'Eleventh', 'Twelfth']
LEVELS = [(f'C{n}', f'{ORDER[n - 1]} cervical vertebra') for n in range(3, 8)] + [(f'T{n}', f'{ORDER[n - 1]} thoracic vertebra') for n in range(1, 13)] + [(f'L{n}', f'{ORDER[n - 1]} lumbar vertebra') for n in range(1, 6)]
SPINE_TIPS = [(149.75, -5.0), (148.45, -4.9), (147.15, -5.4), (145.85, -6.3), (144.45, -7.45), (142.85, -8.05), (140.85, -8.65), (138.3, -9.75), (135.85, -9.8), (132.55, -9.65), (128.8, -9.75), (125.95, -9.55), (123.1, -9.75), (120.45, -9.35), (117.25, -8.9), (114.7, -8.1), (111.9, -7.3), (108.45, -6.65), (105.95, -6.2), (103.2, -6.2), (100.6, -6.25), (98.0, -6.6)]
TRANSVERSE_TIPS = [(2.45, 150.55, -1.55), (2.5, 149.1, -1.5), (2.65, 147.45, -1.65), (2.65, 145.95, -2.0), (3.15, 145.25, -3.5), (3.4, 144.0, -4.3), (3.3, 142.3, -5.2), (3.0, 140.4, -6.15), (3.1, 138.2, -7.0), (3.3, 135.75, -7.75), (3.35, 133.0, -8.25), (3.35, 129.9, -8.2), (3.1, 126.8, -8.0), (3.2, 123.7, -7.5), (3.3, 120.6, -6.85), (2.55, 117.8, -6.0), (2.0, 114.7, -5.0), (3.45, 111.2, -4.1), (3.9, 108.4, -3.6), (3.9, 105.3, -3.15), (4.1, 102.1, -3.2), (4.75, 99.55, -3.4)]
# the canal behind each body: how far its centre is behind the body's back edge, half-width, half-depth, how three-cornered
CANAL_TABLE = [(0.62, 1.16, 0.74, 0.05)] * 4 + [(0.6, 1.14, 0.74, 0.05), (0.48, 1.0, 0.76, 0), (0.35, 0.9, 0.8, 0), (0.22, 0.86, 0.83, 0)] + [(0.15, 0.84, 0.84, 0)] * 6 + [(0.18, 0.86, 0.84, 0), (0.28, 0.92, 0.84, 0), (0.38, 1.0, 0.86, 0.03), (0.48, 1.08, 0.88, 0.07), (0.5, 1.12, 0.88, 0.09), (0.5, 1.15, 0.88, 0.1), (0.52, 1.2, 0.88, 0.11), (0.6, 1.3, 0.86, 0.11)]
VERTEBRAE = {}
for k, ((short, name), spine, wing, row) in enumerate(zip(LEVELS, SPINE_TIPS, TRANSVERSE_TIPS, CANAL_TABLE)):
    above, below = DISCS[k], DISCS[k + 1]; v = Place(*((above.centre + below.centre) / 2)[1:], (_lean[k] + _lean[k + 1]) / 2); VERTEBRAE[short] = v
    v.short, v.name, v.index, v.kind, v.above, v.below = short, name, k, short[0], above, below; v.wide, v.deep = (above.wide + below.wide) / 2, (above.deep + below.deep) / 2
    v.half = numpy.linalg.norm(above.centre - below.centre) / 2 - (above.tall + below.tall) / 4; v.spine, v.wing = vec(0, *spine), vec(wing)
    v.canal_back, v.canal_wide, v.canal_deep, v.canal_three = v.deep + row[0], *row[1:]; v.canal = v.at(0, 0, v.canal_back)
    if v.kind == 'C': v.foramen = v.at(1.82, 0, 0.42) if short != 'C7' else v.at(2.05, 0, 0.75)
# atlas and axis, which have shapes of their own
AXIS_CENTRE, DENS_TIP = vec(0, 152.75, -0.85), vec(0, 155.1, -0.95)

# the open tube down the whole spine, from the skull's great opening to the sacral hiatus
CANAL = [vec(0, 156.2, -2.75), vec(0, 154.4, -2.5), vec(0, 152.7, -2.3)] + [v.canal for v in VERTEBRAE.values()] + [vec(0, 95.6, -4.75), vec(0, 93.3, -6.35), vec(0, 91.0, -7.75), vec(0, 89.2, -8.5), vec(0, 87.6, -9.1)]
CANAL_WIDE = [1.35, 1.35, 1.2] + [v.canal_wide for v in VERTEBRAE.values()] + [1.3, 1.0, 0.75, 0.6, 0.55]
CANAL_DEEP = [1.35, 1.2, 0.8] + [v.canal_deep for v in VERTEBRAE.values()] + [0.72, 0.5, 0.4, 0.36, 0.35]
CANAL_THREE = [0, 0, 0] + [v.canal_three for v in VERTEBRAE.values()] + [0.12, 0.12, 0.1, 0.05, 0]
def canal(): return sweep(CANAL, CANAL_WIDE, CANAL_DEEP, three=CANAL_THREE, phase=-90, cap=0.2)

# the facet joints between neighbours: x, how far behind the disc's back edge, up, the way the lower one's face looks (side, up, back), half-width, half-height
JOINT_TABLE = [(1.62, 0.72, -0.25, (0.05, 0.72, 0.69), 0.5, 0.5)] * 5 + [(1.55, 0.95, -0.1, (0.1, 0.5, 0.86), 0.5, 0.52), (1.35, 0.9, 0.05, (0.15, 0.32, 0.93), 0.48, 0.6), (1.22, 0.75, 0.1, (0.18, 0.25, 0.95), 0.45, 0.65)] + [(1.18, 0.62, 0.1, (0.2, 0.22, 0.95), 0.44, 0.7)] * 7 + [(1.2, 0.68, 0.1, (0.15, 0.2, 0.96), 0.44, 0.7), (1.2, 0.75, 0.1, (0.05, 0.2, 0.97), 0.44, 0.68)] + \
              [(1.22, 1.15, 0.05, (-0.82, 0, 0.57), 0.42, 0.68), (1.3, 1.3, 0.0, (-0.84, 0, 0.55), 0.45, 0.72), (1.36, 1.35, 0.0, (-0.82, 0, 0.57), 0.48, 0.74), (1.5, 1.35, 0.0, (-0.76, 0, 0.65), 0.52, 0.76), (1.75, 1.3, 0.0, (-0.66, 0, 0.75), 0.55, 0.76), (1.95, 1.3, 0.1, (-0.5, 0.1, 0.86), 0.58, 0.72)]
for d, (x, back, up, face, wide, tall) in zip(DISCS, JOINT_TABLE):
    d.joint, d.face = d.at(x, up, d.deep + back), d.way(*face); lift = unit(d.up - (d.up @ d.face) * d.face); d.joint_axes = [numpy.cross(lift, d.face), lift, d.face]; d.joint_size = (wide, tall)
def both(shape): return shape.join(shape.mirror())
def facet(d, side, thick=0.2):
    """the plate that carries a joint face: side -1 the lower vertebra's, +1 the upper one's"""
    w, t = d.joint_size; return ellipsoid(d.joint + side * (thick * 0.8 + 0.03) * d.face, (w, t, thick), axes=d.joint_axes).keep(half(d.joint + side * 0.035 * d.face, -side * d.face), k=0.05)
def on_surface(shape, start, way):
    """the first point of a shape met from start in this direction"""
    p, way = vec(start), unit(way)
    for _ in range(60): p = p + way * 0.7 * float(shape.f(p[None])[0])
    return p
def marks(*spots):
    """the smooth cartilage-covered places: (centre, radius)"""
    def tone(p):
        out = numpy.zeros(len(p), bool)
        for spot, radius in spots: d = p - spot; d[:, 0] = numpy.abs(p[:, 0]) - spot[0]; out |= (d * d).sum(1) < radius * radius
        return out
    return tone


def leaf(rim, inside, origin, right, up):
    """a slab whose rim and middle run smoothly through points in space: each (x, y, z, half its thickness there).
    Its outline, rise and thickness are worked out once on a flat grid and read off it, which keeps large bones quick."""
    o, r = vec(origin), unit(right); u = vec(up); u = unit(u - (u @ r) * r); n = numpy.cross(r, u); points = numpy.array([*rim, *inside], float); d = points[:, :3] - o; flat = numpy.stack([d @ r, d @ u], 1)
    lo, hi = flat.min(0) - 1.0, flat.max(0) + 1.0; step = 0.05; size = numpy.ceil((hi - lo) / step).astype(int) + 1; grid = numpy.stack(numpy.meshgrid(*[lo[c] + step * numpy.arange(size[c]) for c in (0, 1)], indexing='ij'), -1).reshape(-1, 2)
    outline = closed_line(flat[:len(rim)])
    edge = cKDTree(outline).query(grid)[0]; edge = numpy.where(Path(outline).contains_points(grid), -edge, edge)
    tables = [t.reshape(size).astype(numpy.float32) for t in (edge, RBFInterpolator(flat, d @ n, smoothing=0.02)(grid), RBFInterpolator(flat, points[:, 3], smoothing=0.02)(grid).clip(0.05))]
    steep = numpy.sqrt(1 + sum(g ** 2 for g in numpy.gradient(tables[1], step))); tables.append(steep)
    def f(p):
        q = p - o; x, y, z = q @ r, q @ u, q @ n; at = numpy.stack([(x - lo[0]) / step, (y - lo[1]) / step]); e, rise, h, lean = [map_coordinates(t, at, order=1, mode='nearest') for t in tables]
        beyond = numpy.linalg.norm(numpy.stack([x, y], 1) - numpy.clip(numpy.stack([x, y], 1), lo, hi), axis=1); e = e + beyond; z = numpy.abs(z - rise) / lean; round_ = h * 0.95
        a, b = numpy.maximum(e + round_, 0), numpy.maximum(z - h + round_, 0); return numpy.hypot(a, b) + numpy.minimum(numpy.maximum(e + round_, z - h + round_), 0) - round_
    reach = points[:, 3].max() + 0.25; return Shape(f, points[:, :3].min(0) - reach, points[:, :3].max(0) + reach)
def closed_line(corners):
    """a smooth closed line through corners on a plane, as closely spaced points"""
    closed = numpy.vstack([corners, corners[:1]]); t = numpy.r_[0, numpy.cumsum(numpy.linalg.norm(numpy.diff(closed, axis=0), axis=1) ** 0.5)]; return CubicSpline(t, closed, bc_type='periodic')(numpy.linspace(0, t[-1], 3000))


def body_column(v):
    """the drum of the vertebra: waisted, cut by its two end plates"""
    a, b = v.above, v.below; w = 0.9 if v.kind != 'C' else 0.93; three = {'C': 0.0, 'T': 0.045, 'L': 0.0}[v.kind]
    middle = w + 0.02; share = [1.02, 1.02, middle, w, middle, 1.02, 1.02]; mix = lambda low, mid, high: [q * x for q, x in zip(share, (low, low, mid, mid, mid, high, high))]
    drum = sweep([b.at(0, -0.1), v.at(0, 0, 0.05), a.at(0, 0.1)], mix(b.wide, v.wide, a.wide), mix(b.deep, v.deep, a.deep), at=[0, 0.24, 0.4, 0.5, 0.6, 0.76, 1], power=2.35, three=three, phase=-90, cap=0.1, step=0.05)
    drum = drum.keep(half(a.at(0, -a.tall / 2), a.up), k=0.16).keep(half(b.at(0, b.tall / 2), -b.up), k=0.16)
    dish = 0.13 if v.kind != 'C' else 0.08
    return drum.cut(ellipsoid(a.at(0, -a.tall / 2 + 0.6 - dish), (a.wide * 1.1, 0.6, a.deep * 1.1), axes=[(1, 0, 0), a.up, a.back]), ellipsoid(b.at(0, b.tall / 2 - 0.6 + dish), (b.wide * 1.1, 0.6, b.deep * 1.1), axes=[(1, 0, 0), b.up, b.back]), k=0.1)

def pillar(v, thick):
    """the post between the upper and the lower joint of one side, with both joint plates"""
    a, b = v.above, v.below; top, foot = a.joint - 0.32 * a.face - 0.1 * a.up, b.joint + 0.32 * b.face + 0.1 * b.up
    return sweep([top, (top + foot) / 2, foot], [thick, thick * 1.05, thick], cap=0.8).join(facet(a, -1), facet(b, 1), k=0.3)

def vertebra(v, tube):
    c, kind = v.canal_back, v.kind; w, d, h = v.wide, v.deep, v.half; number = int(v.short[1:]); a, b = v.above, v.below
    shape = body_column(v); post = pillar(v, {'C': 0.42, 'T': 0.36, 'L': 0.48}[kind]); middle = (a.joint + b.joint) / 2; spots = [(a.joint, 0.5 * sum(a.joint_size)), (b.joint, 0.5 * sum(b.joint_size))]
    if kind == 'C':
        low = [v.at(0.88 * w, 0.0, 0.55 * d), v.at(1.42, 0.05, c - 0.25)]; pedicle = sweep(low, 0.34, 0.36)
        arch = sweep([v.at(x, u, back) for x, u, back in ((-1.6, -0.05, c + 0.15), (-0.95, -0.12, c + 0.72), (0, -0.2, c + 1.02), (0.95, -0.12, c + 0.72), (1.6, -0.05, c + 0.15))], 0.5, 0.2, side=v.way(0, 1, 0.25))
        root = v.at(0, -0.2, c + 0.95); tip = v.spine; long = number == 7
        v.ridge = [root, (root + tip) / 2, tip]
        spine = sweep([root, (root + tip) / 2 + 0.08 * v.up, tip], [0.22, 0.17, 0.2 if not long else 0.32], [0.5, 0.36, 0.26 if not long else 0.42])
        if long: spine = spine.join(ellipsoid(tip, (0.34, 0.42, 0.3)), k=0.2)
        else: back = unit(tip - root); spine = spine.join(*[cone(tip - 0.55 * back, tip + 0.18 * back + vec(s * 0.36, -0.1, 0), 0.22, 0.17) for s in (1, -1)], k=0.18)       # the forked tip
        # the side process: a front and a back bar round the hole for the vertebral artery, each ending in a tubercle, a trough between them for the nerve
        x = v.wing[0]; hole = v.foramen
        if long: side = sweep([v.at(1.35, 0.05, d + 0.15), v.at(2.2, 0.05, d + 0.3), v.wing], [0.5, 0.55, 0.36], [0.4, 0.34, 0.32], side=v.back).join(sweep([v.at(1.3, -0.1, 0.3), v.at(2.0, -0.12, 0.35), v.at(2.45, 0, 0.9)], 0.2), k=0.25)
        else:
            front, behind = v.wing + 0.42 * vec(0, 0, 1) + vec(-0.1, 0.05, 0), v.wing - 0.38 * vec(0, 0, 1) + vec(0.1, -0.12, 0)
            side = join(sweep([v.at(0.95 * w, 0.0, 0.1), v.at(1.75, 0.0, 0.02), front], [0.33, 0.3, 0.32], 0.24, side=v.up), sweep([v.at(1.5, 0.0, c - 0.2), v.at(1.95, -0.05, 0.88), behind], [0.38, 0.34, 0.32], 0.25, side=v.up), ellipsoid((front + behind) / 2 - 0.12 * v.up - vec(0.03, 0, 0), (0.27, 0.2, 0.52)), k=0.25)
            if number == 6: side = side.join(ball(front + vec(0.03, 0.05, 0.1), 0.3), k=0.2)
        side = side.cut(cone(hole - 0.9 * v.up, hole + 0.9 * v.up, 0.3 if not long else 0.24, 0.3 if not long else 0.24), k=0.06)
        # raised rims on both sides of the upper face
        rim = sweep([a.at(0.93 * a.wide, -a.tall / 2 - 0.12, -0.3 * a.deep), a.at(0.97 * a.wide, -a.tall / 2 + 0.05, 0.15 * a.deep), a.at(0.88 * a.wide, -a.tall / 2 + 0.05, 0.62 * a.deep)], [0.15, 0.2, 0.19], [0.24, 0.32, 0.3])
        lip = sweep([b.at(-0.6 * b.wide, b.tall / 2 + 0.02, -0.78 * b.deep), b.at(0, b.tall / 2 - 0.05, -0.93 * b.deep), b.at(0.6 * b.wide, b.tall / 2 + 0.02, -0.78 * b.deep)], 0.11)
        shape = shape.join(both(rim), lip, k=0.3).join(both(pedicle.join(post, k=0.35)), arch, k=0.35).join(spine, k=0.35).join(both(side), k=0.18)
    elif kind == 'T':
        small = number >= 11; q = a.joint - 0.35 * a.face - 0.75 * a.up; pedicle = sweep([v.at(0.74 * w, 0.42 * h, 0.55 * d), v.at(v.canal_wide + 0.3, 0.42 * h, c - 0.1), q], [0.58, 0.5, 0.45], [0.42, 0.33, 0.35], side=v.up)
        arch = sweep([v.at(x, u, back) for x, u, back in ((-1.12, -0.25, c + 0.42), (-0.62, -0.45, c + 0.9), (0, -0.6, c + 1.15), (0.62, -0.45, c + 0.9), (1.12, -0.25, c + 0.42))], 1.18 * h if number > 3 else 1.0 * h, 0.21, side=v.way(0, 1, -0.3), step=0.03)
        root = v.at(0, -0.2 * h, c + 0.95); tip = v.spine; bow = 0.22 * unit(numpy.cross(tip - root, (1, 0, 0)))
        v.ridge = [root, (root + tip) / 2, tip]
        spine = sweep([root, root * 0.5 + tip * 0.5 - bow, tip], [0.62, 0.24, 0.2 if number > 1 else 0.28], [0.95 * h, 0.58 if not small else 0.66, 0.32 if not small else 0.52], power=[2, 2.2, 2.2]).join(ellipsoid(tip + 0.05 * unit(root - tip), (0.22, 0.34, 0.24) if not small else (0.27, 0.55, 0.28)), k=0.25)
        ridge = sweep([v.at(0, 0.45 * h, c + 0.98), v.at(0, -0.4 * h, c + 1.5)], [0.2, 0.3])
        start = middle + 0.25 * v.up
        if number < 12: wing = sweep([start, start * 0.45 + v.wing * 0.55, v.wing], [0.66, 0.54, 0.54], [0.5, 0.42, 0.4], side=v.up, cap=0.8); spots.append((v.wing + vec(0.12, 0, 0.4), 0.3))
        else: wing = join(ellipsoid(v.wing, (0.36, 0.42, 0.36)), ellipsoid(v.at(1.75, 0.75 * h, c + 0.7), (0.32, 0.42, 0.32)), ellipsoid(v.at(1.75, -0.35 * h, c + 0.35), (0.3, 0.35, 0.3)), sweep([start, v.wing], 0.42), k=0.35)
        shape = shape.join(both(pedicle.join(post, k=0.35)), arch, k=0.4).join(spine, ridge, k=0.4).join(both(wing), k=0.35)
        if number >= 11: spots.append((RIB_HEADS[number] - vec(0.35, 0, 0), 0.42))
        elif number == 1: spots += [(RIB_HEADS[1] - vec(0.35, 0, 0), 0.4), (RIB_HEADS[2] - vec(0.35, 0, 0), 0.4)]
        else: spots += [(RIB_HEADS[number] - vec(0.35, 0, 0), 0.45), (RIB_HEADS[number + 1] - vec(0.35, 0, 0), 0.45)] if number < 10 else [(RIB_HEADS[number] - vec(0.35, 0, 0), 0.45)]
    else:
        q = a.joint - 0.45 * a.face - 0.7 * a.up; pedicle = sweep([v.at(0.74 * w, 0.4 * h, 0.55 * d), v.at(v.canal_wide + 0.42, 0.42 * h, c - 0.25), q], [0.78, 0.74, 0.62], [0.42, 0.42 + 0.06 * (number - 1), 0.5], side=v.up)
        x = b.joint[0]; arch = sweep([v.at(s * k, u, back) for s, k, u, back in ((-1, 0.85 * x, -0.62 * h, c + 0.72), (-1, 0.62, -0.55 * h, c + 1.0), (1, 0, -0.45 * h, c + 1.22), (1, 0.62, -0.55 * h, c + 1.0), (1, 0.85 * x, -0.62 * h, c + 0.72))], [0.75, 0.85, 0.8, 0.85, 0.75] if number < 5 else [0.55, 0.65, 0.6, 0.65, 0.55], 0.27, side=v.way(0, 1, -0.3))
        root = v.at(0, -0.45 * h, c + 1.05); tip = v.spine; tall = 0.95 if number < 5 else 0.68
        v.ridge = [root, (root + tip) / 2, tip]
        spine = sweep([root, root * 0.45 + tip * 0.55, tip - 0.35 * unit(tip - root)], [0.5, 0.2, 0.3], [0.72, tall * 0.95, tall * 0.88], power=[2, 2.4, 2.4], cap=1.6)
        start = a.joint * 0.55 + v.at(1.75, 0.35 * h, c - 0.2) * 0.45 + 0.1 * v.up; stout = 1.35 if number == 5 else 1.0
        wing = sweep([start, start * 0.5 + v.wing * 0.5 - vec(0, 0.05, 0), v.wing], [0.62 * stout, 0.46 * stout, 0.42 * stout], [0.5 * stout, 0.28 * stout, 0.23 * stout], side=v.up, cap=0.8)
        knob = ellipsoid(a.joint - 0.42 * a.face + 0.3 * a.back + 0.1 * a.up, (0.4, 0.55, 0.42)); knob2 = ellipsoid(start - 0.62 * v.up + 0.25 * v.back + vec(0.12, 0, 0), (0.22, 0.28, 0.22))                      # mammillary and accessory processes
        neck = ellipsoid(middle + 0.25 * v.up - 0.1 * v.back, (0.52, 0.8, 0.55)); shape = shape.join(both(join(pedicle, post, knob, neck, k=0.45)), arch, k=0.45).join(spine, k=0.42).join(both(join(wing, knob2, k=0.3)), k=0.4)
        if number == 5: shape = shape.join(both(sweep([v.at(0.85 * w, 0.35 * h, 0.35 * d), v.wing * 0.6 + start * 0.4], [0.6, 0.4], [0.5, 0.3], side=v.up)), k=0.4)
    end = lambda p, d, s: ((p - d.at(0, s * d.tall / 2)) @ d.up * s < 0.16) & ((p[:, 0] / d.wide) ** 2 + ((p - d.centre) @ d.back / d.deep) ** 2 < 0.78)
    ends = lambda p: end(p, a, -1) | end(p, b, 1)
    faces = marks(*spots)
    # keep clear of the joint partners above and below, then open the canal
    clear = [both(facet(a, 1).grow(0.05)), both(facet(b, -1).grow(0.05))]
    return shape.cut(*clear).cut(tube, k=0.1).rough(0.007, 1.9, 100 + v.index).toned(lambda p: faces(p) | ends(p))

def disc_between(d, tube):
    lip = sweep([d.at(0, -0.5), d.at(0, 0), d.at(0, 0.5)], [d.wide * 0.98, d.wide * 1.03, d.wide * 0.98], [d.deep * 0.98, d.deep * 1.03, d.deep * 0.98], power=2.35, three=0.03 if d.name[0] == 'T' else 0, phase=-90, cap=0.05)
    dome = 0.1 if d.name[0] != 'C' else 0.05; return lip.keep(ellipsoid(d.at(0), (d.wide * 2.2, d.tall / 2 + dome, d.deep * 2.2), axes=[(1, 0, 0), d.up, d.back])).keep(half(d.at(0, d.tall / 2 + 0.02), d.up)).keep(half(d.at(0, -d.tall / 2 - 0.02), -d.up)).cut(tube.grow(0.04), k=0.08).toned(True)


# ---- atlas and axis
ATLAS_HOLE, AXIS_HOLE = vec(2.95, 154.0, -1.45), vec(2.0, 152.0, -1.25)
def atlas(tube):
    front = sweep([(-1.75, 154.2, -0.95), (-1.0, 154.25, -0.35), (0, 154.25, -0.02), (1.0, 154.25, -0.35), (1.75, 154.2, -0.95)], [0.5, 0.45, 0.55, 0.45, 0.5], [0.32, 0.24, 0.27, 0.24, 0.32], side=(0, 1, 0)).join(ellipsoid((0, 154.15, 0.12), (0.3, 0.4, 0.17)), k=0.25)
    back = sweep([(-1.95, 154.05, -2.2), (-1.75, 154.0, -3.0), (-1.0, 153.9, -3.85), (0, 153.85, -4.2), (1.0, 153.9, -3.85), (1.75, 154.0, -3.0), (1.95, 154.05, -2.2)], [0.42, 0.28, 0.4, 0.45, 0.4, 0.28, 0.42], [0.4, 0.28, 0.27, 0.28, 0.27, 0.28, 0.4], side=(0, 1, 0)).join(ellipsoid((0, 153.9, -4.4), (0.3, 0.33, 0.2)), k=0.25)
    mass = sweep([(1.66, 154.85, -1.3), (1.82, 153.6, -1.35)], [0.66, 0.94], [1.02, 1.05], side=(0.95, 0, -0.25), power=2.2, cap=0.6)
    mass = mass.cut(ellipsoid((1.55, 155.55, -1.2), (0.85, 0.78, 1.2), axes=[(0.9, 0.4, -0.2), (-0.4, 0.92, 0), (0.2, 0, 0.98)]), k=0.12).keep(half((1.6, 153.42, -1.3), (-0.42, -0.9, 0)), k=0.12)        # hollow above for the skull, sloped below for the axis
    side = join(sweep([(2.3, 154.1, -0.95), (3.1, 153.95, -0.92), (3.85, 153.8, -1.45)], [0.32, 0.25, 0.36], [0.26, 0.22, 0.3], side=(0, 1, 0)), sweep([(2.2, 154.05, -1.95), (3.1, 153.95, -2.02), (3.85, 153.8, -1.55)], [0.34, 0.27, 0.36], [0.26, 0.24, 0.3], side=(0, 1, 0)), ellipsoid((3.88, 153.75, -1.5), (0.45, 0.3, 0.52), axes=[(1, -0.45, 0), (0.45, 1, 0), (0, 0, 1)]), k=0.3)
    groove = sweep([(2.75, 154.55, -2.2), (2.0, 154.55, -2.75), (1.2, 154.5, -3.0)], 0.27)                                                                                          # where the vertebral artery crosses the back arch
    shape = front.join(back, both(mass), k=0.4).join(both(side), k=0.3).cut(both(cone(ATLAS_HOLE - vec(0, 1, 0), ATLAS_HOLE + vec(0, 1, 0), 0.33, 0.33)), k=0.05).cut(both(groove), k=0.15)
    dens = sweep([(0, 152.9, -0.9), DENS_TIP + vec(0, 0.3, 0)], 0.62)
    return shape.cut(dens, tube.keep(half((0, 154, -1.62), (0, 0, 1))), k=0.08).rough(0.007, 1.9, 98).toned(marks((vec(1.6, 154.9, -1.2), 0.7), (vec(1.65, 153.45, -1.3), 0.62), (vec(0, 154.25, -0.35), 0.35)))
def axis(tube):
    d = DISCS[0]; c = AXIS_CENTRE
    drum = sweep([(0, 151.8, -0.88), (0, 152.4, -0.86), (0, 153.4, -0.9)], [1.25, 1.22, 1.1], [0.85, 0.8, 0.66], power=2.3, cap=0.2).keep(half(d.at(0, d.tall / 2), -d.up), k=0.12).join(sweep([(0, 151.95, -0.12), (0, 152.6, -0.2), (0, 153.4, -0.4)], [0.28, 0.17, 0.12], 0.13), k=0.25)
    dens = sweep([(0, 153.1, -0.9), (0, 153.85, -0.92), (0, 154.45, -0.9), DENS_TIP - vec(0, 0.22, 0)], [0.66, 0.48, 0.54, 0.4], [0.52, 0.43, 0.48, 0.36], cap=0.8)
    shoulder = ellipsoid((1.45, 152.95, -1.15), (1.0, 0.55, 0.9), axes=[(0.9, -0.4, 0), (0.4, 0.9, 0), (0, 0, 1)]).keep(half((1.5, 153.24, -1.1), (0.4, 0.92, 0)), k=0.08)
    post = sweep([(1.6, 152.8, -1.5), (1.62, 152.2, -1.95), d.joint + 0.35 * d.face], [0.5, 0.45, 0.42]).join(facet(d, 1), k=0.3)
    arch = sweep([(-1.6, 152.35, -2.1), (-1.0, 152.3, -2.95), (0, 152.2, -3.4), (1.0, 152.3, -2.95), (1.6, 152.35, -2.1)], [0.5, 0.62, 0.65, 0.62, 0.5], 0.3, side=(0, 1, 0.15))
    spine = sweep([(0, 152.2, -3.3), (0, 151.85, -4.1), (0, 151.45, -4.7)], [0.36, 0.28, 0.33], [0.7, 0.58, 0.45]).join(*[cone((s * 0.1, 151.6, -4.4), (s * 0.42, 151.15, -4.98), 0.3, 0.22) for s in (1, -1)], k=0.2)
    side = join(sweep([(1.0, 152.2, -0.75), (1.75, 151.95, -0.85), (2.35, 151.85, -1.25)], [0.45, 0.34, 0.3], [0.3, 0.25, 0.27], side=(0, 1, 0)), sweep([(1.5, 152.2, -1.9), (2.0, 152.0, -1.75), (2.35, 151.85, -1.4)], [0.4, 0.34, 0.3], [0.3, 0.25, 0.27], side=(0, 1, 0)), k=0.25)
    slant = sweep([(1.45, 152.7, -1.15), (1.95, 152.3, -1.3), (2.3, 151.9, -1.35)], [0.75, 0.62, 0.35], [0.45, 0.4, 0.3], side=(0, 0, 1)); shape = drum.join(dens, k=0.35).join(both(shoulder.join(post, slant, k=0.45)), arch, k=0.4).join(spine, k=0.4).join(both(side), k=0.2)
    hole = sweep([(1.95, 151.1, -1.3), AXIS_HOLE, (2.5, 152.4, -1.3), (3.4, 152.75, -1.35)], 0.27)          # the artery comes up from below and leaves to the side
    return shape.cut(both(hole), k=0.05).cut(both(facet(d, -1).grow(0.05))).cut(tube, k=0.1).rough(0.007, 1.9, 99).toned(marks((vec(1.5, 153.2, -1.15), 0.72), (d.joint, 0.5), (vec(0, 154.4, -0.42), 0.3)))
FORAMINA = [VERTEBRAE[f'C{n}'].foramen for n in (6, 5, 4, 3)] + [AXIS_HOLE, ATLAS_HOLE]          # the left vertebral artery's way up


# ---- ribs. Head on the side of the spine, neck to the tubercle against the transverse process, round the back at the angle, forward and down to the cartilage
def head_of_rib(n):
    if n in (1, 11, 12): v = VERTEBRAE[f'T{n}']; back = 0.62 * v.deep; return v.at(v.wide * 0.88 + 0.3, 0.42 * v.half, back)
    d = DISCS[4 + n]; return d.at(d.wide * 0.82 + 0.32, 0.0, 0.62 * d.deep)
RIB_HEADS = {n: head_of_rib(n) for n in range(1, 13)}
RIB_TUBERCLES = {n: VERTEBRAE[f'T{n}'].wing + vec(0.08, 0.02, 0.8) for n in range(1, 11)}
# the back of the shaft (x, y, z), its side (x, z), its front end (x, y, z)
RIB_TABLE = {3: ((5.7, 140.1, -5.95), (10.95, -0.5), (5.15, 131.85, 7.55)), 4: ((6.1, 138.0, -7.3), (12.15, -0.4), (6.95, 128.6, 9.15)), 5: ((6.4, 135.0, -8.35), (12.85, -0.4), (8.35, 125.1, 10.0)), 6: ((6.6, 131.8, -9.3), (13.5, -0.4), (9.4, 121.7, 9.65)),
             7: ((6.6, 128.6, -9.25), (13.8, -0.6), (11.2, 118.1, 8.1)), 8: ((6.4, 125.2, -9.2), (13.6, -0.8), (11.8, 114.5, 6.4)), 9: ((6.2, 121.6, -8.9), (13.15, -1.1), (12.45, 111.1, 3.7)), 10: ((5.8, 118.2, -8.1), (12.8, -1.5), (12.6, 107.9, 2.1))}
def rib_line(n):
    head = RIB_HEADS[n]
    if n == 1: return [head, RIB_TUBERCLES[1], (5.15, 143.35, -2.3), (6.05, 142.0, -0.4), (5.85, 140.45, 1.8), (4.95, 139.15, 3.45)]
    if n == 2: return [head, RIB_TUBERCLES[2], (6.0, 141.75, -4.05), (8.3, 140.35, -2.4), (9.2, 138.85, -0.2), (8.1, 137.0, 2.7), (6.1, 135.6, 5.1), (4.45, 135.0, 6.35)]
    if n == 11: return [head, (3.4, 117.9, -5.9), (4.9, 116.7, -7.1), (6.9, 114.9, -7.15), (8.9, 112.5, -5.8), (10.5, 109.6, -3.4), (11.3, 107.5, -1.2), (11.55, 106.55, -0.2)]
    if n == 12: return [head, (3.4, 114.2, -5.2), (5.0, 112.5, -6.3), (6.7, 110.0, -6.1), (7.8, 107.6, -4.9), (8.2, 106.15, -4.0)]
    B, (sx, sz), E = vec(RIB_TABLE[n][0]), RIB_TABLE[n][1], vec(RIB_TABLE[n][2]); T = RIB_TUBERCLES[n]; pts = [head, T, vec((T[0] + B[0]) / 2 + 0.1, T[1] * 0.45 + B[1] * 0.55 + 0.1, B[2] + (T[2] - B[2]) * 0.2)]
    for t in (0, 25, 50, 72, 90): t = numpy.radians(t); pts.append((B[0] + (sx - B[0]) * numpy.sin(t), None, sz - (sz - B[2]) * numpy.cos(t)))
    last = numpy.radians(58)
    for t in (0.35, 0.65, 0.85, 1.0): pts.append((sx - (sx - E[0]) * (1 - numpy.cos(t * last)) / (1 - numpy.cos(last)), None, sz + (E[2] - sz) * numpy.sin(t * last) / numpy.sin(last)))
    level = lambda z: B[1] + (E[1] - B[1]) * (z - B[2]) / (E[2] - B[2]) - 0.35 * numpy.sin(numpy.pi * (z - B[2]) / (E[2] - B[2]))
    return [vec(p[0], level(p[2]), p[2]) if p[1] is None else p for p in pts]
RIBS = {n: [vec(p) for p in rib_line(n)] for n in range(1, 13)}
def rib(n):
    line = RIBS[n]; head = line[0]; count = len(line); at = stations(line); tip = 1.0
    if n == 1:
        shape = sweep(line, [0.36, 0.42, 0.8, 1.0, 0.98, 0.9], [0.3, 0.32, 0.27, 0.24, 0.26, 0.32], side=[(0, 1, 0), (-0.4, 0.9, 0.2), (-0.75, 0.25, 0.5), (-0.95, -0.2, 0.0), (-0.85, -0.3, -0.4), (-0.5, -0.4, -0.75)], cap=0.3, step=0.04)
        # on its upper face: the groove of the great artery to the arm, and the small tubercle in front of it at the inner edge
        middle, inner = vec(5.97, 141.35, 0.55), vec(-0.95, -0.2, 0.0); shape = shape.cut(sweep([on_surface(shape, middle + inner * w + vec(0, 1.2, 0), (0, -1, 0)) + vec(0, 0.1, 0) for w in (-0.85, -0.3, 0.3, 0.85)], 0.22), k=0.25)
        shape = shape.join(ellipsoid(on_surface(shape, (5.2, 142.2, 1.35), (0, -1, 0)), (0.3, 0.2, 0.3)), k=0.35)
    elif n == 2: shape = sweep(line, [0.4, 0.42, 0.6, 0.72, 0.75, 0.7, 0.66, 0.68], [0.32, 0.32, 0.3, 0.3, 0.28, 0.27, 0.27, 0.32], step=0.04, side=[(0, 1, 0), (0, 1, 0), (0.3, 0.9, -0.3), (-0.45, 0.85, 0.35), (-0.7, 0.7, 0.1), (-0.6, 0.75, 0), (-0.4, 0.9, -0.2), (-0.2, 1, -0.2)], cap=0.3)
    else:
        big = {3: 0.7, 4: 0.74, 5: 0.78, 6: 0.81, 7: 0.82, 8: 0.81, 9: 0.78, 10: 0.74, 11: 0.64, 12: 0.52}[n]
        places = [0, at[1], 0.18, 0.35, 0.6, 0.85, 1] if n < 11 else [0, 0.12, 0.3, 0.5, 0.7, 0.85, 1]
        # the shaft is a flat strap set on edge, twisted so that its outer face looks down at the back and up in front
        shape = sweep(line, [0.44, 0.44, 0.92 * big, big, 0.95 * big, big, 1.02 * big] if n < 11 else [0.45, 0.42, big, big, 0.9 * big, 0.75 * big, 0.45 * big], [0.34, 0.33, 0.36, 0.32, 0.3, 0.3, 0.34] if n < 11 else [0.32, 0.28, 0.3, 0.28, 0.26, 0.24, 0.2], side=(0, 1, 0), at=places, power=[2, 2, 2.3, 2.5, 2.5, 2.5, 2.3], roll=[0, 0, 14, 8, 0, -8, -14], cap=0.35 if n < 11 else 0.9, step=0.04)
        # the groove along the lower inner edge, for the vessels and the nerve
        fine, s, way = curve(line, count=80); keep = fine[(s > 0.2) & (s < 0.72)]; out = numpy.stack([keep[:, 0], 0 * keep[:, 0], keep[:, 2] + 0.5], 1); out /= numpy.linalg.norm(out, axis=1, keepdims=True)
        if n < 12: shape = shape.cut(sweep(keep[::6] - 0.36 * out[::6] - vec(0, big * 0.62, 0), 0.22), k=0.12)
    shape = shape.join(ellipsoid(head + vec(0.05, 0, 0), (0.42, 0.52, 0.42)), k=0.3)
    if n < 11:
        T = RIB_TUBERCLES[n]; out = unit(line[2] - line[1]); shape = shape.join(ellipsoid(T + 0.18 * out + vec(0.05, -0.05, -0.12), (0.4, 0.42, 0.36)), k=0.3)
        if n > 2: shape = shape.join(ellipsoid(curve(line, count=200)[0][int(200 * (at[2] + 0.06))] - vec(0, 0, 0.12), (0.7, big * 0.75, 0.3)), k=0.4)          # the angle, where the back muscles stop
    return shape.rough(0.007, 1.9, 130 + n)

# ---- the cartilages: from the rib's end to the breastbone; the eighth to tenth run up to the lower edge of the one above
STERNAL_ENDS = {1: (2.45, 138.25, 4.85), 2: (1.35, 135.15, 7.65), 3: (1.75, 132.35, 8.35), 4: (1.8, 129.8, 9.05), 5: (2.0, 127.4, 9.7), 6: (1.8, 125.5, 10.15), 7: (1.25, 124.2, 10.4)}
CARTILAGE_MIDDLES = {1: [], 2: [], 3: [(3.5, 131.75, 8.15)], 4: [(4.8, 128.6, 9.35)], 5: [(6.3, 124.9, 10.45), (4.2, 125.9, 10.45)], 6: [(7.6, 121.2, 10.4), (5.4, 121.9, 10.85), (3.4, 124.0, 10.75)], 7: [(9.2, 117.5, 9.5), (6.8, 118.2, 10.5), (4.6, 120.3, 10.85), (2.7, 122.7, 10.85)],
                     8: [(10.0, 113.6, 8.4), (7.9, 114.7, 9.7), (6.2, 116.9, 10.4), (4.8, 119.0, 10.65)], 9: [(11.3, 110.0, 5.9), (9.7, 110.5, 7.8), (8.4, 112.1, 9.0), (7.3, 113.9, 9.7)], 10: [(12.0, 106.9, 4.1), (10.9, 107.3, 5.9), (10.0, 108.6, 7.2), (9.3, 109.9, 8.0)]}
CARTILAGES = {n: [RIBS[n][-1]] + [vec(p) for p in CARTILAGE_MIDDLES[n]] + ([vec(STERNAL_ENDS[n])] if n < 8 else []) for n in range(1, 11)}
def cartilage(n):
    line = CARTILAGES[n]; big = {1: 0.85, 2: 0.7, 3: 0.72, 4: 0.76, 5: 0.78, 6: 0.78, 7: 0.84, 8: 0.82, 9: 0.8, 10: 0.76}[n]
    side = (0, 1, 0) if n > 1 else [(-0.5, -0.4, -0.75), (0, 1, -0.4)]; m = len(line); wide = numpy.linspace(big, big * (0.72 if n > 1 else 0.7), m); wide[-1] *= 1.0 if n < 8 else 0.8
    return sweep(line, wide, numpy.linspace(0.34, 0.36 if n < 8 else 0.3, m), side=side if n > 1 else numpy.array(side), power=2.3, cap=0.4 if n < 8 else 1.6, step=0.05).toned(True)

# ---- the breastbone
STERNUM = dict(notch=vec(0, 139.55, 4.35), angle=vec(0, 135.4, 7.85), foot=vec(0, 124.2, 10.4), xiphoid=vec(0, 122.15, 10.3), clavicle=vec(1.75, 139.75, 4.3))
def sternum():
    top, angle, foot = STERNUM['notch'], STERNUM['angle'], STERNUM['foot']; up = unit(vec(0, 139.9, 4.0) - vec(0, 135.4, 7.75))
    half_outline = [(0.0, 5.45), (0.75, 5.68), (1.35, 6.0), (2.25, 5.55), (2.55, 4.75), (2.85, 3.95), (2.6, 3.0), (1.95, 1.7), (1.5, 0.55), (1.15, 0.08), (0.0, 0.0)]
    manubrium = plate(half_outline + [(-x, y) for x, y in half_outline[-2:0:-1]], lambda x, y: 0.55 + 0.08 * y - 0.03 * x * x, origin=(0, 135.45, 7.8), up=up, round=0.38, bulge=lambda x, y: -0.035 * x * x)
    manubrium = manubrium.cut(*[ellipsoid((s * 1.95, 140.25, 4.0), (0.85, 0.65, 0.75), axes=[(0.86, -s * 0.5, 0), (s * 0.5, 0.86, 0), (0, 0, 1)]) for s in (1, -1)], k=0.12).cut(*[ball((s * 3.05, 138.1, 5.1), 0.5) for s in (1, -1)], k=0.15)
    down = unit(foot - angle); side = [(0, 1.32), (1.0, 1.55), (2.1, 1.38), (3.1, 1.72), (4.2, 1.5), (5.4, 1.85), (6.6, 1.72), (7.9, 2.15), (8.8, 2.05), (9.8, 2.1), (10.6, 1.75), (11.35, 1.15), (11.6, 0.6)]
    flank = [(w, -t) for t, w in side]; body = plate(flank + [(-x, y) for x, y in flank[::-1]], lambda x, y: 0.52 + 0.012 * -y - 0.02 * x * x, origin=angle - 0.05 * down, up=-down, round=0.34, bulge=lambda x, y: 0.12 * numpy.sin(-y / 11.6 * numpy.pi) - 0.02 * x * x)
    ridges = [sweep([angle + down * t + vec(s, 0, 0.44) for s in (-1.2, 0, 1.2)], 0.12, 0.09) for t in (3.1, 5.4, 7.8)]; body = body.join(*ridges, k=0.35)
    tip = sweep([(0, 124.35, 10.3), (0, 123.3, 10.45), (0, 122.35, 10.35)], [0.95, 0.72, 0.28], [0.3, 0.26, 0.18], cap=0.8)
    joint = half(angle, down); return manubrium.keep(half(angle - 0.06 * down, down)).rough(0.007, 1.9, 150), body.cut(half(angle + 0.06 * down, down)).rough(0.007, 1.9, 151), tip.toned(lambda p: p[:, 1] < 122.7)


# ---- sacrum and tailbone
SACRUM_LINE = [vec(0, 95.75, -1.85), vec(0, 94.4, -2.8), vec(0, 92.5, -4.45), vec(0, 90.65, -6.05), vec(0, 88.9, -7.3), vec(0, 87.3, -8.05), vec(0, 86.6, -8.15)]
SACRAL_HOLES = [vec(2.25, 93.0, -3.95), vec(1.85, 91.1, -5.65), vec(1.55, 89.4, -7.0), vec(1.3, 88.0, -7.8)]          # front openings, left
SACRUM_RIM = [(2.6, 95.0, -3.5, 1.0), (4.5, 95.7, -4.3, 1.1), (5.75, 94.2, -4.2, 1.0), (5.75, 92.5, -4.35, 1.0), (4.9, 91.4, -5.25, 0.95), (4.05, 90.6, -6.4, 0.75), (3.55, 89.2, -7.2, 0.58), (2.85, 88.0, -7.9, 0.48), (1.8, 87.25, -8.2, 0.38), (0.9, 86.75, -8.2, 0.36)]
SIDE = lambda p: numpy.stack([numpy.sign(p[:, 0]) + (p[:, 0] == 0), numpy.ones(len(p)), numpy.ones(len(p))], 1)          # folds the right half onto the left
def sacrum(tube):
    d = DISCS[-1]; middle = sweep(SACRUM_LINE, [2.45, 2.3, 2.05, 1.75, 1.45, 1.1, 0.95], [1.75, 1.45, 1.0, 0.72, 0.56, 0.45, 0.4], power=2.3, cap=0.3).keep(half(d.at(0, -d.tall / 2), d.up), k=0.12)
    # the slab of the grown-together side parts, and the wing beside the first two bodies, dipping between the body and the joint face
    slab = leaf([(0, 95.0, -3.2, 1.0), *SACRUM_RIM, (0, 86.6, -8.2, 0.4), *[(-x, *more) for x, *more in SACRUM_RIM[::-1]]], [(0, 93.0, -4.6, 1.0), (0, 91.0, -6.1, 0.8), (0, 89.0, -7.5, 0.6)] + [(s * x, *more) for x, *more in ((3.2, 92.6, -4.75, 1.25), (2.2, 91.0, -6.3, 0.85), (1.6, 89.0, -7.55, 0.6)) for s in (1, -1)], (0, 91.3, -5.1), (1, 0, 0), (0, 0.834, 0.552))
    wing = sweep([(1.7, 94.5, -2.5), (3.4, 94.4, -3.1), (4.6, 94.7, -3.4), (5.6, 94.75, -3.6)], [1.2, 1.7, 2.3, 2.55], [1.2, 1.0, 1.05, 1.15], side=(0, 0.92, -0.39), power=2.2, cap=0.45)
    fill = sweep([(1.35, 95.0, -5.1), (1.25, 93.2, -6.4), (1.1, 91.3, -7.65), (0.9, 89.5, -8.35)], [0.7, 0.62, 0.52, 0.42])          # the side walls of the canal
    # the roof of the canal, with the middle crest, and a row of knobs on each side of it
    roof = sweep([(0, 95.9, -5.1), (0, 94.0, -6.6), (0, 92.2, -7.75), (0, 90.3, -8.65), (0, 88.9, -9.0)], [1.75, 1.65, 1.4, 1.1, 0.85], [0.75, 0.8, 0.72, 0.6, 0.45], cap=0.3)
    crest = sweep([(0, 95.7, -6.0), (0, 94.4, -7.3), (0, 92.6, -8.45), (0, 90.8, -9.1), (0, 89.6, -9.15)], [0.22, 0.2, 0.18, 0.17, 0.12], [0.35, 0.42, 0.42, 0.32, 0.2]).join(*[ellipsoid(c, (0.24, 0.5, 0.3)) for c in ((0, 95.6, -6.35), (0, 93.6, -8.1), (0, 91.5, -9.05), (0, 89.95, -9.2))], k=0.3)
    inner_row = sweep([(1.45, 94.2, -6.7), (1.4, 93.4, -7.2), (1.3, 92.4, -7.75), (1.2, 91.4, -8.25), (1.1, 90.6, -8.55), (1.0, 89.7, -8.8)], [0.2, 0.32, 0.18, 0.3, 0.17, 0.26])
    outer_row = sweep([(4.1, 95.6, -5.3), (3.8, 94.4, -5.95), (3.6, 93.2, -6.4), (3.4, 92.2, -6.85), (3.1, 91.2, -7.35), (2.8, 90.3, -7.75), (2.5, 89.5, -8.1), (2.1, 88.7, -8.4)], [0.4, 0.62, 0.4, 0.52, 0.32, 0.44, 0.28, 0.34])
    upper = sweep([(1.95, 95.4, -4.6), d.joint - 0.4 * d.face - 0.3 * d.up], [1.05, 0.72]).join(facet(d, -1, 0.3), k=0.5)
    horn = sweep([(0.85, 88.9, -8.95), (0.9, 87.9, -9.05), (0.95, 87.35, -8.9)], [0.28, 0.25, 0.2]); corner = ellipsoid((1.55, 87.45, -8.05), (0.5, 0.5, 0.35))
    shape = middle.join(slab, k=0.6).join(both(wing), k=1.2).join(both(fill), k=0.5).join(roof, k=0.6).join(crest, k=0.4).join(both(inner_row), k=0.4).join(both(outer_row), k=0.8).join(both(upper), k=0.4).join(both(join(horn, corner, k=0.2)), k=0.3)
    n = vec(0, -0.55, 0.83); holes = []
    for q, hole in enumerate(SACRAL_HOLES): r = (0.72, 0.68, 0.56, 0.44)[q]; holes.append(sweep([hole + 1.6 * n + vec(0.75, 0, 0), hole + 0.45 * n + vec(0.12, 0, 0), hole - 0.9 * n, hole - (3.6 - 0.45 * q) * n - vec(0.15, 0, 0)], [r * 1.5, r * 1.05, r * 0.82, r * 0.85], [r * 1.2, r * 0.9, r * 0.75, r * 0.75]))
    front = lambda x, y, z: on_surface(shape, vec(x, y, z) + 2.5 * n, -n); lines = [sweep([front(f * w, *c) - 0.07 * n for f in (-1, -0.5, 0, 0.5, 1)], 0.1) for w, c in ((1.5, (92.9, -4.2)), (1.25, (91.0, -5.9)), (1.05, (89.4, -7.2)))]           # low ridges where the five bodies grew together
    gap = sweep([(0, 88.8, -9.4), (0, 87.9, -9.35), (0, 86.4, -9.1)], [0.35, 0.45, 0.5], [0.45, 0.5, 0.5])                                                                             # the hiatus at the canal's lower end
    against = leaf(ILIUM_RIM, ILIUM_INSIDE, *ILIUM_PLANE); ear = lambda p: (against.f(p * SIDE(p)) < 0.12) & (p[:, 2] > -6.2)
    plate_ = lambda p: ((p - d.at(0, -d.tall / 2)) @ d.up > -0.16) & (numpy.abs(p[:, 0]) < 2.1) & (((p - d.centre) @ d.back) < 1.8); faces = marks((d.joint, 0.6))
    return shape.join(*lines, k=0.12).cut(*[both(h) for h in holes], k=0.3).cut(both(facet(d, 1).grow(0.05))).cut(tube, k=0.08).cut(gap, k=0.15).rough(0.007, 1.9, 160).toned(lambda p: ear(p) | plate_(p) | faces(p))
def coccyx():
    first = ellipsoid((0, 85.55, -7.95), (0.95, 0.55, 0.42)).join(both(cone((0.7, 85.6, -7.9), (1.45, 85.35, -7.75), 0.34, 0.2)), both(cone((0.5, 85.6, -8.2), (0.62, 86.0, -8.5), 0.22, 0.14)), k=0.25)
    rest = [ellipsoid(c, r) for c, r in (((0, 84.75, -7.85), (0.68, 0.42, 0.36)), ((0, 84.1, -7.55), (0.5, 0.36, 0.32)), ((0, 83.5, -7.15), (0.34, 0.4, 0.3)))]
    return first.join(*rest, k=0.4).rough(0.007, 1.9, 161)


# ---- the hip bone
HIPBONE = dict(crest_top=vec(9.9, 100.95, -2.8), front_upper_spine=vec(12.0, 94.6, 5.0), front_lower_spine=vec(9.95, 89.9, 2.5), back_upper_spine=vec(3.85, 95.6, -8.2), back_lower_spine=vec(4.8, 91.9, -5.8), ischial_spine=vec(4.45, 86.6, -5.0), tuberosity=vec(5.9, 81.7, -4.6), pubic_tubercle=vec(2.1, 85.5, 5.0), symphysis=vec(0.35, 84.4, 4.4), greater_notch=vec(5.9, 90.4, -3.4), lesser_notch=vec(5.6, 85.6, -4.5), obturator=vec(3.6, 83.6, -0.3))
CREST = [vec(3.95, 95.3, -8.15), vec(4.7, 97.2, -7.75), vec(5.9, 98.9, -6.5), vec(7.6, 100.3, -4.7), vec(9.8, 100.9, -2.7), vec(11.6, 99.8, -0.2), vec(12.7, 97.7, 2.3), vec(12.55, 96.0, 4.0), vec(12.0, 94.75, 4.95)]
SOCKET_WAY = unit((0.79, -0.48, 0.32))          # the way the hip socket opens
ILIUM_RIM = [(4.0, 95.6, -8.3, 0.5), (4.7, 97.4, -7.75, 0.5), (6.0, 99.1, -6.4, 0.45), (7.7, 100.5, -4.6, 0.42), (9.8, 101.05, -2.7, 0.45), (11.6, 100.1, -0.2, 0.52), (12.75, 98.2, 2.2, 0.62), (12.65, 96.4, 4.2, 0.52), (12.0, 94.6, 5.2, 0.5), (11.5, 93.2, 4.6, 0.45), (10.8, 91.9, 3.2, 0.5), (10.3, 90.7, 2.95, 0.6), (9.9, 89.7, 2.7, 0.65),
             (9.2, 88.3, 1.9, 0.8), (8.0, 87.2, 0.8, 1.0), (6.8, 87.2, -2.0, 1.0), (6.1, 88.4, -3.8, 0.7), (5.9, 89.8, -3.75, 0.65), (5.8, 90.75, -3.4, 0.75), (5.6, 91.25, -4.3, 0.75), (5.0, 91.6, -5.7, 0.6), (4.6, 92.8, -6.9, 0.6), (4.2, 94.2, -7.9, 0.55)]
ILIUM_INSIDE = [(7.3, 90.4, -0.8, 0.95), (6.3, 92.0, -3.0, 1.0), (5.8, 94.2, -5.6, 0.9), (7.1, 94.2, -3.5, 0.75), (8.4, 94.0, -1.4, 0.42), (9.8, 93.8, 0.9, 0.5), (10.9, 94.5, 2.9, 0.5), (9.2, 97.6, -1.9, 0.32), (7.3, 97.4, -4.6, 0.42), (5.4, 96.4, -7.0, 0.65), (11.1, 97.2, 1.0, 0.42), (8.5, 91.5, 0.6, 0.85)]
ILIUM_PLANE = ((8.0, 94.0, -1.5), (0.523, 0, 0.852), (0, 1, 0))
SEAT_RIM = [(0.9, 83.4, 3.6, 0.5), (0.8, 84.3, 4.7, 0.55), (0.95, 85.3, 5.0, 0.55), (2.0, 85.9, 4.8, 0.5), (3.3, 86.5, 3.5, 0.5), (4.8, 87.4, 2.1, 0.75), (6.0, 88.5, 0.6, 1.0), (6.3, 88.8, -1.8, 1.0), (5.9, 88.0, -3.6, 0.65), (5.5, 86.9, -3.9, 0.5), (5.8, 85.8, -4.3, 0.7), (6.2, 84.6, -5.2, 0.95), (6.4, 83.2, -5.7, 1.1), (6.2, 81.6, -5.5, 1.1), (5.5, 80.3, -4.6, 0.95), (4.9, 80.0, -3.5, 0.8), (4.2, 80.3, -2.1, 0.55), (3.3, 81.1, -0.5, 0.45), (2.3, 82.2, 1.5, 0.42)]
OBTURATOR_RIM = [(2.25, 84.2, 2.5), (3.8, 85.45, 1.95), (5.1, 85.5, 0.5), (5.8, 84.4, -1.3), (5.4, 82.5, -2.5), (4.1, 81.85, -1.6), (2.95, 82.6, 0.7)]
SEAT_PLANE = ((3.4, 83.8, 0.2), (0.465, -0.257, -0.851), (3.7, 3.9, -0.5))
def hip_bone(holy):
    wing = leaf(ILIUM_RIM, ILIUM_INSIDE, *ILIUM_PLANE)
    crest = sweep([vec(p[:3]) - vec(0, 0.42, 0) + 0.12 * unit(vec(8.4, 95, -2) - vec(p[:3])) for p in ILIUM_RIM[:9]], [0.42, 0.5, 0.55, 0.52, 0.55, 0.62, 0.7, 0.56, 0.42], cap=1, step=0.05).join(ellipsoid((12.8, 98.35, 1.5), (0.5, 0.75, 1.6)), k=0.9)
    lower_spine = sweep([(10.4, 91.0, 2.6), HIPBONE['front_lower_spine'], (9.3, 88.9, 1.8)], [0.45, 0.62, 0.6])
    root = ellipsoid((7.85, 89.3, -0.35), (1.2, 2.3, 2.45), axes=[(1, -0.25, 0), (0.25, 1, 0), (0, 0, 1)])
    seat_part = leaf(SEAT_RIM, [(5.8, 86.5, -1.5, 0.9), (4.5, 86.0, 1.8, 0.7)], *SEAT_PLANE).cut(leaf([(*p, 2.0) for p in OBTURATOR_RIM], [], *SEAT_PLANE), k=0.25)
    seat = ellipsoid((6.0, 82.2, -4.75), (1.15, 1.8, 1.0), axes=[(1, 0.2, 0), (-0.25, 1, -0.2), (0, 0.2, 1)])
    spine = sweep([(5.7, 87.1, -3.3), (5.0, 86.85, -4.3), HIPBONE['ischial_spine']], [1.25, 0.72, 0.26], [0.5, 0.36, 0.22], side=(0, 1, 0))
    pubis = sweep([(0.85, 83.75, 3.5), (0.85, 84.5, 4.25), (1.0, 85.15, 4.75)], [0.52, 0.56, 0.6], [0.62, 0.72, 0.6], power=2.5, cap=0.7)
    high_ramus = sweep([(1.3, 85.1, 4.4), (3.1, 85.8, 3.6), (4.9, 86.5, 2.4), (6.6, 87.2, 1.0)], [0.6, 0.6, 0.8, 1.3], [0.55, 0.55, 0.75, 1.1], side=(0, 1, 0.1))
    comb = sweep([(2.0, 85.6, 4.75), (3.4, 86.25, 3.6), (4.9, 87.25, 2.0), (5.75, 88.8, 0.3), (5.95, 90.6, -1.5), (6.1, 92.2, -2.9)], [0.28, 0.24, 0.3, 0.35, 0.35, 0.3])                      # pectineal and arcuate lines
    knob = ball(HIPBONE['pubic_tubercle'], 0.32)
    a = SOCKET_WAY; cup = ball(HIP, 3.15).keep(half(HIP + 0.5 * a, a), k=0.35)
    shape = wing.join(crest, k=0.7).join(lower_spine, k=0.8).join(root, k=1.6).join(seat_part, k=0.9).join(cup, k=1.0).join(seat, k=0.8).join(spine, k=0.6).join(high_ramus, k=0.6).join(pubis, k=0.6).join(comb, knob, k=0.5)
    down = unit(vec(0, -1, 0) + (a[1]) * a); fossa = sweep([HIP - 1.75 * a - 0.2 * down, HIP - 1.45 * a + 1.2 * down, HIP - 0.4 * a + 2.2 * down, HIP + 0.3 * a + 2.85 * down, HIP + 0.6 * a + 3.6 * down], [1.0, 1.0, 0.85, 0.85, 0.9], side=numpy.cross(a, down))
    shape = shape.cut(ball(HIP, 2.5), k=0.12).cut(fossa, k=0.12).keep(half((0.34, 84, 4), (-1, 0, 0)), k=0.12)
    lunate = lambda p: (numpy.linalg.norm(p - HIP, axis=1) < 2.58) & (fossa.f(p) > 0.05); face = lambda p: (p[:, 0] < 0.55) & (p[:, 1] > 83.3)
    ear = lambda p: (holy.f(p) < 0.2) & (p[:, 2] > -6.2)
    return shape.rough(0.007, 1.9, 170).toned(lambda p: lunate(p) | face(p) | ear(p))


# ---- ligaments
_tube_line, _tube_share, _tube_way = curve(CANAL, count=2400); _tube_at = stations(CANAL); _tube_wide, _tube_deep = spread(CANAL_WIDE, _tube_at, _tube_share), spread(CANAL_DEEP, _tube_at, _tube_share)
def canal_at(y):
    """the canal at this height: (centre, half-width, half-depth, the way to the back)"""
    k = int(numpy.argmin(numpy.abs(_tube_line[:, 1] - y))); way = _tube_way[k]; return _tube_line[k], _tube_wide[k], _tube_deep[k], unit(numpy.cross(way, (1, 0, 0))) * (1 if numpy.cross(way, (1, 0, 0))[2] < 0 else -1)
def wall(y, degrees, clear=0.0):
    """a point on the canal's wall: 0 degrees straight back, 180 straight in front, positive to the left"""
    c, w, d, back = canal_at(y); t = numpy.radians(degrees); return c + vec((w - clear) * numpy.sin(t), 0, 0) + back * (d - clear) * numpy.cos(t)
def strap(points, wide, thick, side=(1, 0, 0), **more): return sweep(points, wide, thick, side=side, power=2.6, cap=0.3, step=0.06, **more)
def fan(starts, ends, thick, middles=None): return sheet([[vec(a), (vec(a) + vec(b)) / 2 if middles is None else vec(middles[k]), vec(b)] for k, (a, b) in enumerate(zip(starts, ends))], thick, edge=0.004, along=110, across=110)
SPINE = list(VERTEBRAE.values())

def front_ligament():
    rows = []
    for f in (-1, -0.5, 0, 0.5, 1):
        row = [vec(f * 0.28, 154.1, 0.36), vec(f * 0.4, 153.2, 0.08), vec(f * 0.5, 152.4, 0.14)]
        for k, d in enumerate(DISCS):
            half_wide = numpy.interp(k, [0, 6, 14, 22], [0.65, 1.05, 1.45, 1.9]); x = f * half_wide; row.append(d.at(x, 0, -d.deep * 1.03 * numpy.sqrt(1 - (x / d.wide / 1.03) ** 2) - 0.12))
            if k < 22: v = SPINE[k]; row.append(v.at(x * 0.9, 0, -v.deep * 0.95 * numpy.sqrt(1 - (0.9 * x / v.wide / 0.95) ** 2) - 0.12))
        rows.append(row + [vec(f * 1.8, 94.35, -0.75 - 0.25 * f * f), vec(f * 1.7, 93.2, -2.05 - 0.2 * f * f)])
    return sheet(rows, 0.18, along=900, edge=0.004)
def back_ligament():
    line = [vec(0, 152.7, 0)] + [p.centre for pair in zip(DISCS, SPINE) for p in pair] + [DISCS[-1].centre, vec(0, 95.0, 0)]; rows = []
    for f in (-1, -0.5, 0, 0.5, 1):
        row = []
        for k, c in enumerate(line):          # broad over the discs, narrow over the bodies
            disc = k % 2 == 1 and k < len(line) - 1; place = (DISCS + SPINE)[k // 2 if disc else 23 + min(max(k // 2 - 1, 0), 21)]; y = (place.at(0, 0, place.deep) if 0 < k < len(line) - 1 else c)[1]
            row.append(wall(y, 180 - f * (48 if disc else 24), 0.05))
        rows.append(row)
    return sheet(rows, 0.13, along=900, edge=0.004)
def yellow_ligaments():
    parts = []
    for k, d in enumerate(DISCS):
        y = d.at(0, 0, d.deep + 0.9)[1]; tall = 0.42 * (SPINE[min(k, 21)].half + 0.35)
        for s in (1, -1): parts.append(sheet([[wall(y + tall * u, s * angle, 0.045) for u in (-1, 0, 1)] for angle in (4, 30, 58)], 0.13, edge=0.004))
    return join(parts)
def between_spines():
    parts = []; lines = [[vec(0, 152.2, -3.6), vec(0, 151.8, -4.2), vec(0, 151.45, -4.75)]] + [v.ridge for v in SPINE] + [[vec(0, 95.7, -6.2), vec(0, 95.3, -6.6), vec(0, 94.9, -7.0)]]
    for a, b in zip(lines, lines[1:]): parts.append(sheet([[p * (1 - t) + q * t for t in (0, 0.33, 0.67, 1)] for p, q in zip([0.5 * a[0] + 0.5 * a[1], a[1], 0.6 * a[2] + 0.4 * a[1]], [0.5 * b[0] + 0.5 * b[1], b[1], 0.6 * b[2] + 0.4 * b[1]])], 0.12, edge=0.004))
    return join(parts)
def over_spines():
    tips = [v.spine + 0.27 * unit(v.spine - v.ridge[0]) for v in SPINE[4:21]]; return strap(tips, 0.3, 0.1)
def between_wings():
    tips = [vec(3.7, 153.6, -1.75), vec(2.35, 151.8, -1.5)] + [v.wing - vec(0.12, 0, 0.12) for v in SPINE]; return join([strap([a, (a + b) / 2, b], 0.22, 0.08, side=(0.7, 0, -0.7)) for a, b in zip(tips, tips[1:])])
def rib_to_wing():
    parts = []
    for n in range(2, 12):
        neck = curve(RIBS[n], count=100)[0][5 if n < 11 else 10]; above = VERTEBRAE[f'T{n - 1}'].wing; parts.append(strap([neck + vec(0.2, 0.35, 0.05), above * 0.75 + VERTEBRAE[f'T{n - 1}'].centre * 0.25 + vec(0, -0.35, 0)], 0.32, 0.08, side=(1, 0, -0.5)))
        if n < 11: v = VERTEBRAE[f'T{n}']; parts.append(strap([v.wing + vec(0.25, 0.05, -0.38), RIB_TUBERCLES[n] + vec(0.75, 0, -0.35)], 0.25, 0.09, side=(0, 1, 0)))
    return join(parts)
def rib_rays():
    parts = []
    for n in range(1, 13):
        head = RIB_HEADS[n] + vec(0.12, 0, 0.42); v = VERTEBRAE[f'T{n}']; over = VERTEBRAE[f'T{n - 1}'] if n > 1 else VERTEBRAE['C7']; surface = lambda place, up, x: place.at(x, up, -place.deep * numpy.sqrt(max(1 - (x / place.wide) ** 2, 0.02)) - 0.05)
        targets = [surface(over, -0.75 * over.half, 0.8 * over.wide), surface(v.above, 0, 0.86 * v.above.wide), surface(v, 0.55 * v.half, 0.8 * v.wide)]
        parts += [strap([head, (head + t) / 2 + 0.16 * unit((head + t) / 2 - v.centre), t], [0.16, 0.2, 0.22], 0.12, side=(0, 1, 0)) for t in targets]
    return join(parts)
def rib_head_cords():
    return join([strap([RIB_HEADS[n] + vec(-0.3, 0, 0), DISCS[4 + n].at(0.74 * DISCS[4 + n].wide, 0, 0.56 * DISCS[4 + n].deep)], 0.2, 0.1, side=(0, 0, 1)) for n in range(2, 11)])
def front_membrane():
    parts = []
    for n in range(2, 10):
        a, b = curve(CARTILAGES[n], count=100)[0], curve(CARTILAGES[n + 1], count=100)[0]; last = 1.0 if n < 7 else 0.8
        parts.append(sheet([[a[int(99 * t * last)] * (1 - u) + b[int(99 * t)] * u for u in (0, 0.5, 1)] for t in (0.02, 0.25, 0.5, 0.75, 0.96)], 0.13, edge=0.004, along=90, across=130))
    return join(parts)
def back_membrane():
    parts = []
    for n in range(1, 12):
        a, b = curve(RIBS[n], count=100)[0], curve(RIBS[n + 1], count=100)[0]; reach = 24 if n > 2 else 34
        parts.append(sheet([[a[int(9 + t * (reach - 9))] * (1 - u) + b[int(9 + t * (reach - 9))] * u + 0.1 * vec(-0.4, 0, 1) for u in (0, 0.5, 1)] for t in (0, 0.33, 0.67, 1)], 0.13, edge=0.004, along=90, across=130))
    return join(parts)

SOCKET_DOWN = unit(vec(0, -1, 0) + SOCKET_WAY[1] * SOCKET_WAY); SOCKET_FRONT = numpy.cross(SOCKET_DOWN, SOCKET_WAY)
NECK_END = vec(11.35, 83.3, -1.2)
def hip_sleeve(hip, thigh):
    line = [HIP - 0.2 * SOCKET_WAY, HIP + 0.9 * SOCKET_WAY, vec(10.35, 84.35, -0.85), NECK_END, NECK_END + vec(0.7, -0.65, -0.2)]
    sleeve = sweep(line, [3.0, 2.78, 2.35, 2.15, 2.2], [3.0, 2.75, 2.2, 1.95, 1.95], side=(0.5, 0.85, 0), cap=0.2, step=0.05); way = unit(NECK_END - line[2])
    return fit(sleeve.shell(0.2).keep(half(HIP + 0.42 * SOCKET_WAY, -SOCKET_WAY)).keep(half(NECK_END, way)), [hip, thigh], 0.02)

def ligaments(body, made, holy, hip):
    soft = lambda name, shape, group, **more: body.bone(name, shape.toned(True), group, **{'voxel': 0.05, **more}); spine = list(made.values()); ribs = [body.bones[f'Left {ORDER[n].lower()} rib'] for n in range(12)]; thigh = femur()
    soft('Anterior longitudinal ligament', front_ligament(), 'trunk', voxel=0.07); soft('Posterior longitudinal ligament', back_ligament(), 'trunk'); soft('Ligamenta flava', yellow_ligaments(), 'trunk')
    soft('Interspinous ligaments', fit(between_spines(), spine + [holy], 0.0), 'trunk'); soft('Supraspinous ligament', fit(over_spines(), spine, 0.0), 'trunk'); soft('Left intertransverse ligaments', fit(between_wings(), spine, 0.0), 'trunk')
    soft('Left costotransverse ligament', fit(rib_to_wing(), spine[7:19] + ribs, 0.0), 'trunk'); soft('Left radiate ligament of head of rib', fit(rib_rays(), spine[7:20] + ribs, 0.0), 'chest'); soft('Left intra-articular ligament of head of rib', rib_head_cords(), 'chest', voxel=0.04)
    chest = [body.bones[n] for n in ('Manubrium', 'Body of sternum')] + [body.bones[f'Left {ORDER[n].lower()} costal cartilage'] for n in range(10)]
    soft('Left external intercostal membrane', fit(front_membrane(), chest + ribs, 0.01), 'chest', voxel=0.055); soft('Left internal intercostal membrane', fit(back_membrane(), ribs, 0.01), 'chest', voxel=0.055)
    # the two bands from the shoulder blade's hook to the collar bone
    soft('Left conoid ligament', fan([(10.35, 139.45, -2.1), (10.5, 139.4, -2.3), (10.6, 139.5, -2.5)], [(10.35, 141.35, -2.6), (10.85, 141.4, -3.05), (11.3, 141.4, -3.4)], 0.28), 'trunk'); soft('Left trapezoid ligament', fan([(11.75, 139.8, -1.25), (12.0, 139.8, -1.6), (12.2, 139.8, -2.0)], [(12.5, 141.75, -1.45), (12.85, 141.8, -1.9), (13.1, 141.8, -2.45)], 0.28), 'trunk')
    # the sacro-iliac joint and the bands of the pelvis
    S, tuber = HIPBONE, HIPBONE['tuberosity']
    soft('Left anterior sacro-iliac ligament', fit(fan([(4.4, 97.0, -3.3), (4.1, 95.7, -2.0), (4.1, 94.2, -1.75), (4.2, 92.6, -2.6), (4.2, 91.6, -4.0)], [(6.7, 97.0, -3.4), (7.3, 95.6, -2.2), (7.2, 94.2, -1.6), (6.7, 92.6, -1.7), (6.1, 91.5, -2.9)], 0.16, middles=[(5.6, 97.3, -3.1), (5.9, 95.8, -1.8), (5.9, 94.3, -1.35), (5.6, 92.6, -1.75), (5.3, 91.4, -3.2)]), [holy, hip], 0.0), 'pelvis')
    soft('Left posterior sacro-iliac ligament', fit(fan([(4.0, 96.6, -7.9), (3.9, 95.6, -8.6), (4.0, 94.5, -8.4), (4.35, 93.2, -7.5), (4.7, 92.2, -6.5)], [(1.4, 95.0, -7.2), (1.3, 93.6, -8.0), (1.3, 91.9, -8.75), (1.3, 90.2, -9.1), (1.5, 88.5, -8.9)], 0.22), [holy, hip], 0.0), 'pelvis')
    soft('Left interosseous sacro-iliac ligament', fit(join([strap([a, b], 0.35, 0.22, side=(0, 1, 0)) for a, b in (((3.5, 96.0, -5.2), (5.0, 96.6, -6.2)), ((3.4, 95.0, -5.7), (5.0, 95.4, -6.9)), ((3.4, 94.0, -6.1), (4.9, 94.2, -6.9)), ((3.4, 92.9, -6.4), (5.0, 92.8, -6.5)), ((3.5, 92.0, -6.5), (5.1, 91.9, -5.9)))], k=0.15), [holy, hip], 0.0), 'pelvis')
    L4, L5 = VERTEBRAE['L4'].wing, VERTEBRAE['L5'].wing
    soft('Left iliolumbar ligament', fit(join(fan([L5 + vec(-0.3, 0.4, 0), L5 + vec(0.1, 0, 0), L5 + vec(-0.2, -0.4, 0)], [(8.3, 100.6, -4.0), (7.9, 100.0, -4.2), (7.4, 99.2, -4.0)], 0.2), strap([L4 + vec(0.1, -0.1, 0), (6.4, 101.0, -3.9), (7.9, 100.5, -4.4)], 0.3, 0.1, side=(0, 1, 0))), spine + [hip], 0.0), 'trunk')
    soft('Left sacrospinous ligament', fit(fan([(3.85, 90.5, -6.6), (2.7, 88.4, -7.75), (1.8, 87.4, -8.1), (1.0, 86.9, -8.1)], [S['ischial_spine'] + vec(0, 0.25, 0.1), S['ischial_spine'] + vec(0, 0.1, 0), S['ischial_spine'], S['ischial_spine'] - vec(0, 0.2, 0)], [0.2, 0.22, 0.34]), [holy, hip, body.bones['Coccyx']], 0.0), 'pelvis')
    soft('Left sacrotuberous ligament', fit(fan([(3.8, 90.3, -7.0), (3.1, 88.9, -7.9), (2.2, 87.9, -8.5), (1.3, 87.1, -8.5)], [(6.2, 82.6, -5.7), (5.7, 81.9, -5.7), (5.2, 81.3, -5.2), (4.7, 80.9, -4.4)], [0.22, 0.4, 0.3], middles=[(5.1, 86.0, -6.7), (4.8, 85.7, -6.8), (4.45, 85.4, -6.8), (4.15, 85.2, -6.7)]), [holy, hip], 0.0), 'pelvis')
    grown = [vec(p) + 0.35 * unit(vec(p) - vec(4.2, 83.8, 0)) for p in OBTURATOR_RIM]; grown[1] = vec(3.7, 84.9, 1.75)          # the gap left in front, above, is the obturator canal
    soft('Left obturator membrane', fit(leaf([(*p, 0.07) for p in grown], [], *SEAT_PLANE), [hip], 0.0), 'pelvis', voxel=0.04)
    pubes = [hip, hip.mirror()]
    soft('Interpubic disc', fit(sweep([(0, 83.75, 3.45), (0, 84.5, 4.25), (0, 85.1, 4.75)], 0.6, [0.55, 0.64, 0.5], power=2.5, cap=0.6), pubes, 0.0), 'pelvis', voxel=0.04)
    soft('Pubic symphysis', fit(sweep([(0, 83.7, 4.05), (0, 84.5, 4.95), (0, 85.15, 5.3)], [1.3, 1.6, 1.3], [0.16, 0.22, 0.16], power=2.4, cap=0.5), pubes + [body.bones['Interpubic disc']], 0.0), 'pelvis')
    soft('Superior pubic ligament', fit(sweep([(-1.5, 85.5, 4.95), (0, 85.45, 5.0), (1.5, 85.5, 4.95)], 0.15, 0.4, side=(0, 1, 0)), pubes, 0.0), 'pelvis'); soft('Inferior pubic ligament', fit(sweep([(-1.5, 83.3, 3.2), (-0.7, 83.45, 3.45), (0, 83.5, 3.55), (0.7, 83.45, 3.45), (1.5, 83.3, 3.2)], [0.12, 0.2, 0.22, 0.2, 0.12], 0.4, side=(0, 0.8, -0.6)), pubes + [body.bones['Interpubic disc']], 0.0), 'pelvis')
    soft('Left intercornual ligament', fit(strap([(1.0, 87.5, -8.85), (0.95, 86.7, -8.85), (0.72, 85.95, -8.55)], 0.16, 0.12), [holy, body.bones['Coccyx']], 0.0), 'pelvis', voxel=0.04)
    soft('Sacrococcygeal symphysis', fit(ellipsoid((0, 86.3, -8.05), (0.95, 0.4, 0.45)), [holy, body.bones['Coccyx']], 0.0), 'pelvis', voxel=0.04)
    sleeve = hip_sleeve(hip, thigh); soft('Left articular capsule of hip joint', sleeve, 'pelvis')
    soft('Left ischiofemoral ligament', fit(fan([(8.0, 86.1, -4.15), (7.9, 85.3, -4.2), (8.0, 84.5, -4.05)], [(11.9, 85.5, -1.6), (11.75, 84.9, -2.3), (11.5, 84.2, -2.8)], 0.2, middles=[(10.0, 86.2, -3.2), (10.0, 85.4, -3.4), (9.9, 84.6, -3.45)]), [hip, thigh, sleeve], 0.0), 'pelvis')
    soft('Left frenula of capsule of hip joint', fit(join([strap([a, (vec(a) + vec(b)) / 2 - vec(0.1, 0.1, 0), b], 0.2, 0.07, side=(0, 0, 1)) for a, b in (((9.1, 83.9, -2.1), (10.7, 82.3, -2.3)), ((9.2, 83.5, -0.9), (10.8, 81.9, -1.2)), ((9.6, 83.9, 0.3), (11.3, 82.8, 0.1)))]).keep(half(NECK_END, NECK_END - vec(10.35, 84.35, -0.85))), [thigh], 0.0), 'pelvis', voxel=0.04)


def add(body):
    bone, soft = body.bone, lambda name, shape, group, **more: body.bone(name, shape.toned(True), group, **{'voxel': 0.05, **more})
    tube = canal(); made = {}
    made['C1'], made['C2'] = atlas(tube), axis(tube); bone('Atlas', made['C1'], 'spine', voxel=0.05); bone('Axis', made['C2'], 'spine', voxel=0.05)
    raw = [axis(tube)] + [vertebra(v, tube) for v in SPINE]
    for v, over, own in zip(SPINE, raw, raw[1:]): made[v.short] = fit(own, [over], 0.04); bone(v.name, made[v.short], 'spine', voxel=0.05 if v.kind == 'C' else 0.065)
    holy = sacrum(tube); bone('Sacrum', holy, 'spine', voxel=0.06); bone('Coccyx', coccyx(), 'spine', voxel=0.05)
    for d, over, under in zip(DISCS, raw, raw[1:] + [holy]): soft(f'Intervertebral disc {d.name}', fit(disc_between(d, tube), [over, under], 0.0), 'spine', voxel=0.06)
    for n in range(1, 13): bone(f'Left {ORDER[n - 1].lower()} rib', fit(rib(n), [raw[5 + m] for m in (n - 1, n) if m] + ([raw[5]] if n == 1 else []) + ([body.bones[f'Intervertebral disc {DISCS[4 + n].name}']] if 1 < n < 11 else []), 0.05), 'chest', voxel=0.065)
    top, breast, tip = sternum(); bone('Manubrium', top, 'chest'); bone('Body of sternum', breast, 'chest'); bone('Xiphoid process', fit(tip, [breast], 0.02), 'chest', voxel=0.05); above = []
    for n in range(1, 11): shape = fit(cartilage(n), [top, breast, body.bones[f'Left {ORDER[n - 1].lower()} rib'], *above[-1:]], 0.0); above.append(shape); soft(f'Left {ORDER[n - 1].lower()} costal cartilage', shape, 'chest', voxel=0.06)
    hip = fit(hip_bone(holy), [holy], 0.1); bone('Left hip bone', hip, 'pelvis')
    ligaments(body, made, holy, hip)
