# The nerves outside the brain and cord: cranial nerves, spinal nerves with their roots, the plexuses, the nerves of the limbs
# and the trunk, and the sympathetic trunk. Each is a tree of tubes written as a table: name, the nerve it starts from,
# radius along it, the places it passes. A branch starts inside its parent and runs along it a little before it leaves.
import re
import numpy
from scipy.spatial import cKDTree
from shapes import *
from shapes import _smooth_min
import abdomen, chest, heart
from armbones import FINGER_JOINTS, FINGER_WIDTHS, BACKS
from brain import CANAL_BELOW, CORD_DEEP, CORD_LINE, CORD_WIDE, ROOT_GAPS
from legbones import TOE_JOINTS
from senses import DISC, EYE, GLOBE, HALL, SNAIL
from skull import CRANIAL_CAVITY, HYPOGLOSSAL_CANAL, INFRAORBITAL_FORAMEN, LOWER_ROW, MANDIBULAR_FORAMEN, MENTAL_FORAMEN, OPTIC_CANAL, ROUND_FORAMEN, SUPERIOR_ORBITAL_FISSURE
from trunkbones import CARTILAGES, DISCS, RIBS, RIB_HEADS, SACRAL_HOLES, VERTEBRAE
from trunkmuscles import angle_of, front, wall_point

GROUP = 'nerves'


# ---- the solid of a whole tree of tubes: one flat loop over the branches, so that a hundred of them cost no more than their own length
def line_field(line, radius):
    """the distance to a round tube along a dense line"""
    way = numpy.gradient(line, axis=0); gap = numpy.linalg.norm(way, axis=1); way = way / numpy.maximum(gap, 1e-9)[:, None]; swell = numpy.gradient(radius) / numpy.maximum(gap, 1e-9); tree = cKDTree(line); last = len(line) - 1
    def f(p):
        i = tree.query(p)[1]; d = p - line[i]; t = numpy.clip((d * way[i]).sum(1), numpy.where(i == 0, 0, -0.5 * gap[i]), numpy.where(i == last, 0, 0.5 * gap[i]))
        return numpy.linalg.norm(d - t[:, None] * way[i], axis=1) - radius[i] - t * swell[i]
    big = radius.max(); return Shape(f, line.min(0) - big, line.max(0) + big)
def cluster(pieces, k=0.05, reach=0.5):
    """many small shapes joined at once"""
    lows, highs = numpy.array([s.lo for s in pieces]), numpy.array([s.hi for s in pieces])
    def f(p):
        best = numpy.full(len(p), FAR)
        for shape, lo, hi in zip(pieces, lows, highs):
            d = outside(p, lo, hi); close = d < reach
            if close.any(): own = shape.f(p[close]); d[close] = numpy.where(d[close] > 0, numpy.maximum(own, d[close]), own)
            best = _smooth_min(best, d, k)
        return best
    return Shape(f, lows.min(0) - k / 4, highs.max(0) + k / 4)
def steer(line, room, obstacles, fixed, passes=3):
    """the line moved just clear of the obstacles, as far as room, with the move spread smoothly along it. Like shapes.route, but the obstacles
    are asked only a few times: between, they are taken as flat, so a line past a slow shape costs a fifth as much"""
    line = line.copy()
    for _ in range(passes):
        walls = []
        for o in obstacles:
            away = outside(line, o.lo, o.hi); close = numpy.flatnonzero(away < room + 0.25)
            if not len(close): continue
            d = o.f(line[close]); d = numpy.where(away[close] > 0, numpy.maximum(d, away[close]), d); touch = d < room + 0.2
            if (d < room - 0.005).any(): walls.append((close[touch], d[touch], slope(o, line[close[touch]])))
        if not walls: break
        move = numpy.zeros_like(line)
        for turn in range(45):
            if turn < 44: move[1:-1] = 0.5 * move[1:-1] + 0.25 * (move[:-2] + move[2:])
            for at, d, out in walls: move[at] += out * numpy.clip(room - d - (out * move[at]).sum(1), 0, 0.5)[:, None]
            for end in fixed: move[end] = 0
        line += move
    for _ in range(5 * bool(len(obstacles))): line[1:-1] = 0.5 * line[1:-1] + 0.25 * (line[:-2] + line[2:])       # no corners where it leaves a bone
    return line
def thread(line, radius, muscles, fixed):
    """the way between the muscles nearest to this line: at every step along it a disc of places across it is weighed by how deep each lies in a muscle and how far
    aside, and the cheapest smooth way through all the discs is taken; first in coarse steps, then in fine ones round that way. muscles: (shape, from which share of the way it may be entered)"""
    points, s, way = curve(line, count=max(8, int(numpy.linalg.norm(numpy.diff(line, axis=0), axis=1).sum() / 0.55))); aside = numpy.zeros((len(points), 2)); room = min(radius, 0.1)          # a thick nerve presses its bed into the muscles round it: only its middle has to be clear of them
    across = [numpy.cross(way[0], numpy.eye(3)[numpy.abs(way[0]).argmin()])]
    for w in way[1:]: across.append(across[-1] - (across[-1] @ w) * w)
    across = numpy.array(across); across /= numpy.linalg.norm(across, axis=1, keepdims=True); other = numpy.cross(way, across)
    for reach, grain in ((0.9, 0.3), (0.2, 0.1)):
        steps = numpy.arange(-3, 4) * grain; discs = numpy.stack(numpy.meshgrid(steps, steps), -1).reshape(-1, 2); discs = aside[:, None] + discs[numpy.linalg.norm(discs, axis=1) <= reach + 1e-6]
        places = points[:, None] + discs[:, :, :1] * across[:, None] + discs[:, :, 1:] * other[:, None]; cost = 0.12 * (discs ** 2).sum(2)
        for shape, enter in muscles:
            close = (outside(places.reshape(-1, 3), shape.lo, shape.hi) < room).reshape(cost.shape) & (s < enter)[:, None]
            if close.any(): deep = numpy.maximum(room - shape.f(places[close]), 0); cost[close] += deep + 2 * deep ** 2
        for end in fixed: cost[end] = FAR * (discs[end] ** 2).sum(1)
        total, back = cost[0], []
        for k in range(1, len(points)): step = total[None] + 0.6 * ((discs[k][:, None] - discs[k - 1][None]) ** 2).sum(2); best = step.argmin(1); back.append(best); total = step[numpy.arange(len(best)), best] + cost[k]
        chosen = [total.argmin()]
        for best in back[::-1]: chosen.append(best[chosen[-1]])
        aside = discs[numpy.arange(len(points)), chosen[::-1]]
    soft = aside.copy()
    for _ in range(3): soft[1:-1] = 0.5 * soft[1:-1] + 0.25 * (soft[:-2] + soft[2:])
    return points + soft[:, :1] * across + soft[:, 1:] * other
def bead(centre, along, long, wide, deep=None, side=(0, 0, 1)):
    """a ganglion: a spindle lying along the nerve"""
    axes = frame(along, side); return ellipsoid(centre, (wide, deep or wide, long), axes=axes)


class Trees:
    """the nerves as they are drawn: for each name its branches (dense line, radius along it) and its swellings"""
    def __init__(self, body):
        self.lines, self.lumps, self.body, self.limb = {}, {}, body, False          # limb: from here on the nerves keep between the muscles
        soft = {'lung': chest.LUNGS[1], 'other lung': chest.LUNGS[-1], 'heart': heart.SOLID_HEART, 'arch': heart.ARCH_OUTER, 'aorta': heart.AORTA_OUTER, 'pulmonary': heart.TRUNK_OUTER, 'windpipe': chest.TRACHEA_OUTER, 'belly aorta': abdomen.AORTA, 'eyeball': ball(EYE, GLOBE + 0.03)}
        for name in body.present(('Left kidney', 'Right kidney', 'Oesophagus', 'Stomach', 'Hypothalamus', 'Left cerebral peduncle')): soft[name] = body.parts[name]['shape']
        liver = [body.parts[name]['shape'] for name in body.present(('Caudate lobe of liver', *[f'Hepatovenous segment {k}' for k in ('II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII')]))]
        if liver: soft['Liver'] = join(*liver)          # (none in a build without the abdomen)
        self.obstacles = {**body.bones, **soft}; self.muscles = {name: part['shape'] for name, part in body.parts.items() if part['layer'] == 'muscles' and not re.search('fascia|bursa|retinac|sheath|tract', name, re.I)}

    def around(self, points, free, reach=0.7, among=None):
        """what stands in the way near these points: bones and solid organs (or the muscles), except those named in free"""
        if free is True: return []
        lo, hi = numpy.min(points, 0) - reach, numpy.max(points, 0) + reach
        return [o for name, o in (among or self.obstacles).items() if (o.lo <= hi).all() and (o.hi >= lo).all() and not (free and re.search(free, name, re.I))]

    def meet(self, name, place, other, leaving):
        """where a branch leaves (or joins) the nerve called name, near a place: two points on that nerve, so that the two run together a little"""
        best = None
        for line, radius in self.lines[name]:
            i = numpy.linalg.norm(line - place, axis=1).argmin(); far = numpy.linalg.norm(line[i] - place)
            if best is None or far < best[0]: best = (far, line, i, radius[i])
        _, line, i, radius = best; way = line[min(i + 2, len(line) - 1)] - line[max(i - 2, 0)]; sign = 1 if way @ (vec(other) - line[i]) >= 0 else -1
        gap = numpy.linalg.norm(line[1] - line[0]); step = max(1, int((0.25 + 1.2 * radius) / gap)); back = numpy.clip(i - sign * step, 0, len(line) - 1)
        if back == i: return [line[i]]          # it goes on from the nerve's very end
        return [line[back], line[i]]

    def draw(self, name, parent, radius, points, into=None, free=None, gap=0.04, flat=None, through=None):
        """one branch. parent: the nerve it starts from ('own': another branch of the same name); into: the nerve it runs into at its end
        free: a pattern of the bones it may pass through (its true canals), True for all; flat: (side, share): drawn wider than deep
        through: a pattern of the muscles it pierces. It may always enter the muscle it ends in, near its end"""
        points = [vec(p) for p in points]; parent, into = (name if other == 'own' else other for other in (parent, into))
        if parent: points[:1] = self.meet(parent, points[0], points[1], True)
        if into: points[-1:] = self.meet(into, points[-1], points[-2], False)[::-1]
        radius = numpy.atleast_1d(numpy.asarray(radius, float)); long = numpy.linalg.norm(numpy.diff(points, axis=0), axis=1).sum(); near = self.around(points, free); soft = self.around(points, through, 0.7, self.muscles) if self.limb and free is not True else []
        if near or soft:
            fixed = [end for end, held in ((0, True), (-1, bool(into))) if held]; points = curve(points, count=max(12, int(long / 0.22)))[0]
            if soft:
                end = points[-1:]; ends_in = [not into and outside(end, m.lo, m.hi)[0] <= 0 and m.f(end)[0] < -0.05 for m in soft]; share = 1 - min(0.35, 2.5 / long)
                points = curve(thread(points, radius.max(), [(m, share if own else 2) for m, own in zip(soft, ends_in)], fixed), count=len(points))[0]
            points = steer(points, radius.max() + gap, near, fixed)
        line, s, _ = curve(points, count=int(numpy.clip(long / 0.06, 16, 1800))); r = spread(radius, None, s)
        self.lines.setdefault(name, []).append((line, r))
        if flat: self.lumps.setdefault(name, []).append(sweep(line[::max(1, len(line) // 120)], [x * flat[1] for x in radius], [x / flat[1] for x in radius], side=flat[0], at=numpy.linspace(0, 1, len(radius)) if len(radius) > 1 else None, step=0.06, cap=0.6))
        return line
    def lump(self, name, *solids): self.lumps.setdefault(name, []).extend(solids)
    def table(self, rows):
        for name, parent, radius, points, *more in rows: self.draw(name, parent, radius, points, **(more[0] if more else {}))

    def finish(self):
        """every name to the parts list, at the coarsest grain that keeps its thinnest branch round"""
        for name in list(dict.fromkeys([*self.lines, *self.lumps])):
            lines, lumps = self.lines.get(name, []), self.lumps.get(name, []); flat = lumps and lines and name in FLAT
            thin = min([r.min() for _, r in lines] or [0.09]); voxel = float(min(thin / 1.8, 0.05)); pieces = [line_field(line, r) for line, r in lines if not flat] + lumps
            yield name, cluster(pieces, 0.6 * thin), voxel
FLAT = {'Left sciatic nerve', 'Left optic tract'}         # drawn only as flat bands


# ---- the places where the spinal nerves leave the spine
NUMBERS = [*[f'C{n}' for n in range(2, 9)], *[f'T{n}' for n in range(1, 13)], *[f'L{n}' for n in range(1, 6)]]
_canal = curve(list(CORD_LINE[:-1]) + CANAL_BELOW, count=1200)[0]
def in_canal(y): return _canal[numpy.abs(_canal[:, 1] - y).argmin()]
def along_rib(n, x): line = curve(RIBS[n], count=400)[0]; return line[numpy.argmax(line[:, 0] >= x)]
def _gaps():
    ganglion, leave = {'C2': vec(1.45, 153.12, -2.4)}, {'C2': vec(2.45, 153.0, -2.0)}
    for k, name in enumerate(NUMBERS[1:19]):
        d = DISCS[k]; number = int(name[1:])
        ganglion[name] = vec(ROOT_GAPS[k][:3]) + (0.2, 0, 0.03)
        if name in ('C3', 'C4', 'C5', 'C6'): leave[name] = VERTEBRAE[name].wing + vec(-0.1, 0.55, 0.2)
        elif name == 'C7': leave[name] = vec(2.75, 145.75, -2.2)
        elif name == 'C8': leave[name] = vec(2.85, 144.65, -2.6)
        elif name == 'T12': leave[name] = d.at(2.6, 0.35, d.deep + 0.2)
        else: leave[name] = along_rib(number + 1, 2.4) + vec(0, 0.72, -0.1)
    for k, place in enumerate([(1.7, 110.15, -2.1), (1.7, 107.0, -2.1), (1.8, 103.8, -2.15), (1.85, 100.4, -2.1), (2.1, 97.3, -2.5)]): ganglion[f'L{k + 1}'] = vec(place); leave[f'L{k + 1}'] = vec(place) + ((0.65, -0.35, 0.05) if k < 4 else (0.75, -0.95, 0.35))
    for k in range(4): leave[f'S{k + 1}'] = vec(SACRAL_HOLES[k])
    return ganglion, leave
GANGLION, LEAVE = _gaps()          # by the nerve's number (C2 to S4): its ganglion in the gap, and where it comes out


# ---- fingers and toes
def digit(joints, widths, back, sign, toward, count=None, lift=0.3):
    """a nerve's line along one side of a finger or toe. sign: 1 the outer side of the body, -1 the inner; toward: 1 on the palm's side, -1 on the back's"""
    out = []; joints = [vec(j) for j in joints][:count]
    for k, j in enumerate(joints):
        way = unit(joints[min(k + 1, len(joints) - 1)] - joints[max(k - 1, 0)]); up = unit(vec(back) - (vec(back) @ way) * way); aside = numpy.cross(way, up); aside = aside if aside[0] > 0 else -aside
        out.append(j + sign * aside * (widths[min(k, len(widths) - 1)] - 0.02) - (lift if toward > 0 else 0.6 * lift) * toward * up)
    out[-1] = out[-1] - 0.15 * unit(joints[-1] - joints[-2]); return out
def finger(f, sign, toward, count=None):
    line = digit(FINGER_JOINTS[f], [*FINGER_WIDTHS[f], 0.4], BACKS[f], sign, toward, count); return [0.62 * line[0] + 0.38 * line[1], *line[1:]]
def toe(t, sign, toward, count=None):
    line = digit(TOE_JOINTS[t], [[0.85, 0.72, 0.6], [0.55, 0.45, 0.4, 0.36], [0.53, 0.43, 0.38, 0.34], [0.52, 0.42, 0.37, 0.33], [0.52, 0.4, 0.36, 0.34]][t], (0, 1, 0), sign, toward, count, 0.25); return [0.65 * line[0] + 0.35 * line[1], *line[1:]]
def between(table, k, off, back=0.35):
    """the web between two neighbours, a little behind the knuckles and moved by off"""
    a, b = vec(table[k][0]), vec(table[k + 1][0]); way = unit((a - vec(table[k][1])) + (b - vec(table[k + 1][1]))); return (a + b) / 2 + back * way + vec(off)


# ---- the head
def cranial(t):
    eye_way = unit(EYE - DISC); fissure = vec(SUPERIOR_ORBITAL_FISSURE)
    # I: the tract under the frontal lobe, the bulb on the sieve plate, and the threads down through its holes
    n = 'Left olfactory nerve'
    t.draw(n, None, [0.058, 0.05, 0.067, 0.09], [(1.45, 161.2, 1.9), (1.0, 161.0, 2.8), (0.55, 160.62, 4.2), (0.36, 160.36, 5.0)], free=True)
    t.draw(n, 'own', [0.042, 0.035], [(1.45, 161.2, 1.9), (2.0, 161.3, 1.75), (2.35, 161.35, 1.6)], free=True); t.draw(n, 'own', [0.042, 0.035], [(1.3, 161.15, 2.1), (0.9, 161.25, 1.75)], free=True)
    t.lump(n, ellipsoid((0.35, 160.28, 5.45), (0.21, 0.15, 0.68)))
    for x in (0.24, 0.46):
        for z in numpy.arange(4.3, 6.4, 0.36): t.draw(n, None, [0.03, 0.03, 0.03], [(0.35, 160.3, numpy.clip(z, 4.85, 6.0)), (x, 160.05, z), (x + 0.02, 159.75, z), (x + (0.1 if x > 0.3 else -0.06), 159.2 - 0.25 * numpy.sin(z * 3), z + 0.15)], free=True)
    # II: from the eye, with the slack that lets it turn, through its canal to the crossing, and on round the brainstem
    t.draw('Left optic nerve', None, [0.165, 0.21, 0.21, 0.2, 0.21, 0.22], [DISC + 0.12 * eye_way, DISC - 0.35 * eye_way, (2.28, 159.42, 4.2), OPTIC_CANAL[0], OPTIC_CANAL[1], (0.36, 161.02, 2.0)], free=True)
    t.draw('Left optic tract', None, [0.19, 0.165, 0.165, 0.165, 0.135], [(0.4, 161.04, 1.85), (0.85, 161.0, 1.25), (1.5, 161.08, 0.5), (1.95, 161.2, -0.45), (2.12, 161.3, -1.2)], free='^(?!Hypothalamus|Left cerebral peduncle)', gap=0.0, flat=((0.6, 0.5, 0.6), 1.25))

    t.table([
        # III: out between the feet of the midbrain, beside the pituitary, two branches in the orbit
        ('Left oculomotor nerve', None, [0.067, 0.079, 0.079, 0.067], [(0.32, 160.55, 0.3), (0.62, 160.35, 1.05), (1.25, 160.25, 2.0), fissure + (0, 0.08, 0.05), (2.0, 159.95, 3.35)], dict(free=True)),
        ('Superior branch of left oculomotor nerve', 'Left oculomotor nerve', [0.043, 0.04, 0.035], [(2.0, 159.95, 3.3), (2.25, 160.35, 4.1), (2.65, 160.62, 5.0), (2.85, 160.75, 5.75)]),
        ('Inferior branch of left oculomotor nerve', 'Left oculomotor nerve', [0.05, 0.046, 0.043, 0.037], [(2.0, 159.95, 3.3), (2.1, 159.2, 3.8), (2.5, 158.35, 4.6), (3.0, 157.72, 5.4), (3.6, 157.55, 6.15)]),
        ('Inferior branch of left oculomotor nerve', 'own', [0.037, 0.032], [(2.1, 159.2, 3.8), (1.75, 159.0, 4.4), (1.5, 159.0, 5.0)]), ('Inferior branch of left oculomotor nerve', 'own', [0.037, 0.032], [(2.4, 158.6, 4.35), (2.75, 158.05, 4.7), (2.9, 157.75, 5.1)]),
        # IV: the only one from the back of the brainstem
        ('Left trochlear nerve', None, 0.032, [(0.28, 160.2, -1.7), (0.85, 160.25, -1.75), (1.42, 160.3, -1.1), (1.62, 160.3, -0.2), (1.4, 160.3, 1.0), (1.5, 160.32, 2.1), (1.85, 160.2, 3.0), (1.8, 160.42, 4.0), (1.65, 160.6, 5.2)], dict(free=True)),
        # VI: from the lower edge of the pons, up the slope of the skull base
        ('Left abducens nerve', None, 0.035, [(0.3, 157.68, -0.62), (0.45, 157.95, -0.2), (0.75, 159.1, 0.42), (1.15, 159.85, 1.05), (1.4, 159.85, 2.0), fissure + (0.1, -0.15, 0.1), (2.75, 159.5, 3.9), (3.35, 159.35, 4.75)], dict(free=True)),
    ])
    # V: two roots from the side of the pons, the half-moon ganglion, three divisions
    t.draw('Left sensory root of trigeminal nerve', None, [0.165, 0.2, 0.22], [(1.35, 159.0, -0.35), (1.62, 159.45, 0.3), (1.86, 159.55, 0.95)], free=True)
    t.draw('Left motor root of trigeminal nerve', None, [0.043, 0.046, 0.05], [(1.25, 159.3, -0.2), (1.42, 159.55, 0.3), (1.72, 159.35, 0.9), (2.1, 159.0, 1.35)], free=True)
    half_moon = sweep([(2.42, 159.05, 1.05), (2.08, 159.42, 1.32), (1.72, 159.68, 1.72)], [0.26, 0.36, 0.26], [0.16, 0.2, 0.15], side=(0.45, 0.35, -0.8), cap=1.0); t.lump('Left trigeminal nerve', half_moon)
    t.table([
        ('Left trigeminal nerve', None, 0.15, [(1.85, 159.42, 0.9), (2.05, 159.4, 1.3)], dict(free=True)),
        ('Left trigeminal nerve', None, 0.105, [(1.75, 159.6, 1.6), (1.72, 159.9, 2.2)], dict(free=True)), ('Left trigeminal nerve', None, 0.135, [(1.9, 159.45, 1.5), (1.7, 159.3, 2.1)], dict(free=True)),
        ('Left trigeminal nerve', None, 0.19, [(2.3, 159.15, 1.2), (2.35, 158.3, 1.45), (2.35, 157.5, 1.55)], dict(free=True)),
        # V1 and its branches in the orbit
        ('Left ophthalmic nerve', 'Left trigeminal nerve', [0.09, 0.09, 0.079], [(1.72, 159.85, 2.1), (1.82, 160.05, 2.7), fissure + (0.05, 0.3, 0.3), (2.05, 160.3, 3.5)], dict(free=True)),
        ('Left frontal nerve', 'Left ophthalmic nerve', [0.058, 0.058, 0.05], [(2.0, 160.25, 3.4), (2.15, 160.58, 4.1), (2.35, 160.7, 5.0), (2.42, 160.7, 5.6)]),
        ('Left supra-orbital nerve', 'Left frontal nerve', [0.05, 0.05, 0.043, 0.032], [(2.42, 160.7, 5.5), (2.6, 160.65, 6.6), (2.75, 160.55, 7.8), (2.8, 161.1, 8.75), (2.85, 162.4, 8.95), (2.95, 164.6, 8.4)]),
        ('Left supra-orbital nerve', 'own', [0.037, 0.03], [(2.82, 161.9, 8.95), (3.35, 163.2, 8.45), (3.75, 164.5, 7.85)]),
        ('Left supratrochlear nerve', 'Left frontal nerve', [0.037, 0.035, 0.03], [(2.36, 160.7, 5.2), (1.9, 160.68, 6.3), (1.5, 160.55, 7.6), (1.2, 161.0, 8.7), (1.1, 162.6, 9.05)]),
        ('Left lacrimal nerve', 'Left ophthalmic nerve', [0.035, 0.032], [(1.95, 160.2, 3.2), (2.75, 160.5, 4.0), (3.7, 160.6, 5.1), (4.3, 160.55, 6.5)]),
        ('Left nasociliary nerve', 'Left ophthalmic nerve', [0.043, 0.04, 0.037], [(1.95, 160.15, 3.2), (2.2, 159.98, 3.75), (1.75, 160.05, 4.35), (1.4, 160.0, 5.2), (1.3, 159.95, 6.2), (1.2, 160.0, 7.1)]),
        ('Left infratrochlear nerve', 'Left nasociliary nerve', [0.035, 0.03], [(1.2, 160.0, 7.1), (1.1, 160.05, 7.8), (1.05, 159.85, 8.2), (1.05, 159.45, 8.4)]),
        ('Left anterior ethmoidal nerve', 'Left nasociliary nerve', [0.032, 0.03], [(1.38, 160.0, 5.4), (1.12, 160.12, 5.6), (0.8, 160.15, 5.7)], dict(free=True)), ('Left posterior ethmoidal nerve', 'Left nasociliary nerve', [0.03, 0.03], [(1.65, 160.05, 4.45), (1.2, 160.15, 4.6), (0.85, 160.15, 4.62)], dict(free=True)),
        ('Left long ciliary nerve', 'Left nasociliary nerve', [0.03, 0.03], [(2.1, 160.0, 3.95), (2.15, 159.95, 4.6), (2.35, 159.75, 5.1), (2.48, 159.72, 5.42)], dict(free=True)), ('Left long ciliary nerve', 'own', [0.03, 0.03], [(2.15, 159.95, 4.5), (2.65, 160.0, 4.95), (2.95, 159.85, 5.3)], dict(free=True)),
        # V2: the round opening, the space behind the cheek, the floor of the orbit, and out on the cheek
        ('Left maxillary nerve', 'Left trigeminal nerve', [0.12, 0.12, 0.105, 0.09, 0.09, 0.079], [(1.75, 159.33, 1.95), ROUND_FORAMEN[0], ROUND_FORAMEN[1], (2.25, 157.75, 4.55), (2.55, 157.35, 5.6), (2.4, 156.95, 6.7), INFRAORBITAL_FORAMEN, (2.3, 156.45, 7.75)], dict(free=True)),
        ('Left maxillary nerve', 'own', [0.037, 0.03], [(2.3, 156.55, 7.65), (2.7, 156.9, 7.95), (3.3, 157.25, 7.85)], dict(free=True)), ('Left maxillary nerve', 'own', [0.037, 0.03], [(2.3, 156.55, 7.65), (1.9, 156.2, 8.25), (1.75, 155.8, 8.75)], dict(free=True)), ('Left maxillary nerve', 'own', [0.043, 0.03], [(2.3, 156.55, 7.65), (2.35, 155.6, 8.05), (2.1, 154.4, 8.5), (1.8, 153.7, 8.8)], dict(free=True)),
        ('Left maxillary nerve', 'own', [0.035, 0.03], [(2.2, 157.85, 4.4), (2.95, 157.0, 4.55), (3.0, 156.0, 4.7), (2.75, 155.6, 5.2), (2.55, 155.6, 6.2), (2.0, 155.75, 7.3), (1.1, 155.7, 8.0)], dict(free=True)),
        ('Left maxillary nerve', 'own', [0.04, 0.032], [(2.1, 158.05, 4.1), (1.75, 156.8, 4.0), (1.6, 155.3, 4.1), (1.45, 154.95, 4.9), (1.05, 155.05, 6.4)], dict(free=True)),
        ('Left maxillary nerve', 'own', [0.035, 0.03], [(2.25, 157.8, 4.5), (3.4, 157.5, 5.0), (4.15, 157.75, 5.9), (4.4, 157.7, 6.9)], dict(free=True)),
        # V3: the oval opening, then a small division in front and a large one behind
        ('Left anterior division of mandibular nerve', 'Left trigeminal nerve', [0.067, 0.058, 0.05], [(2.35, 157.6, 1.52), (2.6, 157.15, 1.8), (3.0, 156.5, 2.2)], dict(free=True)),
        ('Left anterior division of mandibular nerve', 'own', [0.035, 0.03], [(2.6, 157.15, 1.8), (3.5, 157.75, 2.35), (4.6, 158.6, 2.8), (5.35, 159.9, 2.8)], dict(free=True)), ('Left anterior division of mandibular nerve', 'own', [0.035, 0.03], [(2.6, 157.15, 1.8), (3.6, 156.9, 2.1), (4.6, 156.2, 2.35), (5.05, 155.3, 2.7)], dict(free=True)),
        ('Left posterior division of mandibular nerve', 'Left trigeminal nerve', [0.12, 0.105, 0.079], [(2.35, 157.6, 1.52), (2.55, 156.7, 1.5), (2.95, 155.7, 1.65)], dict(free=True)),
        ('Left posterior division of mandibular nerve', 'own', [0.043, 0.04, 0.032], [(2.5, 157.0, 1.5), (3.2, 156.35, 0.8), (4.4, 155.95, 0.3), (5.6, 156.1, 0.25), (6.35, 156.9, 0.45), (6.7, 158.3, 0.7), (6.85, 160.2, 0.85), (6.95, 162.2, 0.7)], dict(free='temporal')),        # round behind the neck of the jaw to the temple
        ('Left buccal nerve', 'Left anterior division of mandibular nerve', [0.043, 0.04, 0.032], [(3.0, 156.5, 2.2), (3.3, 155.5, 2.9), (3.4, 154.5, 4.0), (3.6, 153.7, 5.2), (3.45, 153.1, 6.3)]),
        ('Left lingual nerve', 'Left posterior division of mandibular nerve', [0.058, 0.058, 0.05, 0.037], [(2.8, 156.0, 1.6), (2.92, 155.0, 2.1), (2.95, 153.8, 2.9), (2.45, 152.6, 3.7), (2.0, 151.8, 4.7), (1.45, 151.8, 5.8), (0.95, 152.2, 6.5)]),
        ('Left inferior alveolar nerve', 'Left posterior division of mandibular nerve', [0.067, 0.058, 0.05, 0.046, 0.043, 0.032], [(2.85, 155.85, 1.62), (3.4, 155.05, 2.0), MANDIBULAR_FORAMEN, (3.85, 153.4, 3.05), (3.35, 152.05, 3.7), (2.75, 151.25, 4.95), (2.15, 150.8, 6.15), (1.75, 150.75, 6.8), (1.0, 150.6, 7.4), (0.25, 150.6, 7.65)], dict(free=True)),
        ('Left mental nerve', 'Left inferior alveolar nerve', [0.042, 0.04, 0.037], [(2.0, 150.8, 6.4), MENTAL_FORAMEN, (2.3, 151.05, 7.4)], dict(free=True)), ('Left mental nerve', 'own', [0.035, 0.03], [(2.25, 151.02, 7.25), (2.2, 151.8, 7.95), (1.75, 152.1, 8.45)], dict(free=True)), ('Left mental nerve', 'own', [0.035, 0.03], [(2.25, 151.02, 7.25), (1.9, 150.9, 7.95), (1.35, 150.85, 8.4)], dict(free=True)),
        ('Left nerve to mylohyoid muscle', 'Left inferior alveolar nerve', [0.037, 0.032], [(3.55, 154.85, 2.2), (3.5, 153.6, 2.65), (2.95, 152.2, 3.15), (2.3, 150.9, 4.3), (1.6, 150.25, 5.4)]),
    ])
    for k, (x, y, z) in enumerate(curve(LOWER_ROW, count=9)[0][1:-1]): t.draw('Left inferior alveolar nerve', 'own', [0.032, 0.03], [(x, 150.9 + 0.12 * k, z), (x, y - 0.35, z)], free=True)      # to the roots of the teeth
    dura = CRANIAL_CAVITY; inside = lambda *p: vec(p) - (dura.f(vec(p)[None])[0] + 0.06) * slope(dura, vec(p)[None])[0]          # against the inner face of the skull
    n = 'Left meningeal branch of maxillary nerve'; t.draw(n, 'Left maxillary nerve', [0.045, 0.035], [(1.7, 159.28, 2.1), inside(2.6, 158.9, 2.0), inside(4.2, 159.2, 1.9), inside(5.9, 160.6, 1.7), inside(6.7, 162.5, 1.5), inside(6.9, 164.4, 0.9)], free=True)
    t.draw(n, 'own', 0.03, [inside(5.9, 160.6, 1.7), inside(6.7, 161.7, 0.2), inside(7.1, 163.2, -1.3)], free=True); t.draw(n, 'own', 0.03, [inside(6.7, 162.5, 1.5), inside(6.2, 164.3, 2.6), inside(5.6, 165.8, 3.0)], free=True)
    # the ganglion of the eye, and its short nerves into the back of the globe round the optic nerve
    knot = vec(2.86, 159.42, 4.3); t.lump('Left ciliary ganglion', bead(knot, (0, 0, 1), 0.17, 0.09, 0.07)); t.draw('Left ciliary ganglion', 'Inferior branch of left oculomotor nerve', 0.03, [(2.15, 159.05, 3.95), (2.5, 159.15, 4.05), knot], free=True)
    for a in (-70, -20, 25, 70, 115): place = DISC + 0.42 * (numpy.cos(numpy.radians(a)) * vec(1, 0, 0.1) + numpy.sin(numpy.radians(a)) * vec(0, 1, 0)); on_globe = EYE + (GLOBE + 0.01) * unit(place - EYE); t.draw('Short ciliary nerve', None, [0.03, 0.03], [knot + vec(0, 0, 0.08), 0.5 * knot + 0.5 * on_globe + 0.12 * vec(numpy.cos(numpy.radians(a)), numpy.sin(numpy.radians(a)), 0), on_globe], free=True)

    t.table([
        # VII: with the hearing nerve into the ear bone, back over the oval window, down and out behind the jaw, and fanned over the face
        ('Left facial nerve', None, [0.08, 0.08, 0.08, 0.085, 0.09, 0.095], [(1.15, 157.95, -1.0), (1.7, 158.3, -1.42), (2.5, 158.5, -0.95), (3.05, 158.6, -0.3), (3.5, 158.5, -0.75), (4.05, 158.15, -1.15), (4.35, 157.3, -1.25), (4.4, 156.2, -1.1), (4.75, 155.6, -0.3), (5.2, 155.3, 0.7)], dict(free=True)),
        ('Left facial nerve', 'own', [0.054, 0.043, 0.035], [(5.05, 155.4, 0.4), (5.75, 156.3, 1.5), (6.45, 157.7, 2.4), (6.6, 159.6, 3.4), (6.1, 161.3, 5.1), (5.0, 162.3, 6.8)]),
        ('Left facial nerve', 'own', [0.035, 0.03], [(6.6, 159.0, 3.1), (6.2, 159.9, 5.0), (5.2, 160.6, 6.9)]),
        ('Left facial nerve', 'own', [0.047, 0.037, 0.032], [(5.6, 156.0, 1.2), (6.0, 156.4, 2.8), (5.95, 156.75, 4.6), (4.9, 156.9, 6.9), (3.5, 156.75, 8.0)]),
        ('Left facial nerve', 'own', [0.05, 0.037, 0.032], [(5.2, 155.3, 0.7), (5.75, 155.1, 2.4), (5.6, 154.7, 4.3), (4.6, 154.3, 6.3), (3.3, 154.1, 7.9)]),
        ('Left facial nerve', 'own', [0.035, 0.03], [(5.65, 154.85, 3.7), (4.9, 155.2, 6.0), (3.6, 155.4, 7.6), (2.5, 155.0, 8.5)]),
        ('Left facial nerve', 'own', [0.046, 0.037, 0.032], [(5.1, 155.35, 0.55), (5.45, 154.0, 1.6), (4.95, 151.9, 3.1), (4.05, 150.7, 4.9), (3.1, 150.9, 7.0), (2.2, 151.3, 8.2)]),
        ('Left facial nerve', 'own', [0.037, 0.03], [(5.4, 153.7, 1.6), (4.6, 150.9, 1.8), (3.95, 148.4, 2.2), (3.6, 146.0, 2.4)]),
        ('Left facial nerve', 'own', [0.037, 0.03], [(4.45, 156.0, -0.95), (5.1, 155.9, -1.85), (6.0, 156.7, -2.9), (6.6, 158.0, -4.0)]),
        ('Left chorda tympani', 'Left facial nerve', 0.03, [(4.36, 157.2, -1.22), (4.35, 157.95, -0.75), (4.15, 158.12, -0.2), (3.75, 157.55, 0.55), (3.3, 156.6, 1.2), (2.9, 155.3, 1.95)], dict(free=True, into='Left lingual nerve')),
        # VIII: the hearing part to the snail, the balance part to the hall
        ('Left vestibulocochlear nerve', None, [0.09, 0.09, 0.067, 0.05], [(1.1, 157.75, -1.45), (1.7, 158.05, -1.5), (2.5, 158.2, -1.0), SNAIL + (-0.35, 0, -0.3), SNAIL], dict(free=True)), ('Left vestibulocochlear nerve', 'own', [0.058, 0.046], [(2.1, 158.15, -1.25), (2.8, 158.3, -1.0), HALL], dict(free=True)), ('Left vestibulocochlear nerve', 'own', [0.043, 0.037], [(2.4, 158.2, -1.1), (3.0, 158.0, -1.1), HALL + (0.1, -0.15, -0.3)], dict(free=True)),
        # IX
        ('Left glossopharyngeal nerve', None, [0.046, 0.046, 0.05, 0.046, 0.043, 0.037], [(0.95, 157.4, -1.6), (1.6, 157.55, -1.62), (2.5, 157.4, -1.25), (2.5, 156.0, -1.0), (2.75, 154.6, -0.3), (2.75, 152.9, 0.95), (2.1, 152.0, 2.3), (1.3, 152.15, 3.1)], dict(free=True)),
        ('Left glossopharyngeal nerve', 'own', [0.035, 0.03], [(2.75, 153.3, 0.7), (2.0, 153.4, 1.2), (1.75, 153.0, 1.5)], dict(free=True)), ('Left glossopharyngeal nerve', 'own', [0.032, 0.03], [(2.6, 155.3, -0.7), (2.85, 152.6, -0.1), (2.85, 149.5, 0.45)]),
        # XI: rootlets from the neck part of the cord climb into the skull and leave it again by the jugular opening
        ('Left accessory nerve', None, [0.032, 0.043, 0.05, 0.054, 0.054, 0.05, 0.046, 0.043, 0.037], [(0.62, 148.0, -2.45), (0.78, 151.0, -2.45), (0.95, 154.2, -2.5), (1.25, 156.4, -2.2), (2.75, 157.4, -1.5), (2.9, 156.0, -1.25), (3.85, 153.9, -0.45), (4.95, 151.3, -1.7), (5.6, 148.0, -3.6), (5.75, 144.6, -5.8), (5.3, 141.0, -8.6), (4.8, 136.0, -10.7), (4.2, 129.4, -11.1)], dict(free=True)),
        # XII: between the pyramid and the olive, through its own canal, down and forward over the arteries to the tongue
        ('Left hypoglossal nerve', None, [0.032, 0.05, 0.058, 0.058, 0.054, 0.05, 0.037], [(0.55, 157.1, -1.1), (0.95, 156.75, -1.05), HYPOGLOSSAL_CANAL[1], HYPOGLOSSAL_CANAL[2], (2.95, 154.2, 0.0), (3.05, 152.0, 0.95), (2.6, 150.95, 2.2), (2.0, 150.95, 3.7), (1.4, 151.5, 4.9), (0.95, 151.9, 5.7)], dict(free=True)),
        ('Left hypoglossal nerve', 'own', [0.035, 0.03], [(1.6, 151.35, 4.6), (1.1, 151.2, 4.4), (0.75, 151.6, 4.3)], dict(free=True)), ('Left hypoglossal nerve', 'own', 0.032, [(1.3, 156.65, -0.95), (0.9, 156.4, -1.1), (0.5, 156.5, -1.25)], dict(free=True)),
    ])
    for k, y in enumerate((149.0, 150.3, 151.6, 152.9)): t.draw('Left accessory nerve', 'own', 0.03, [(0.8, y + 0.5, -2.45), (0.62, y + 0.1, -2.42), (0.4, y - 0.15, -2.4)], free=True)
    for y in (156.95, 156.6): t.draw('Left glossopharyngeal nerve', 'own', 0.03, [(1.7, 157.55, -1.6), (1.3, y + 0.55, -1.65), (0.9, y + 0.5, -1.65)], free=True)


# ---- the vagus and the phrenic nerve run differently on the two sides of the chest
def long_neck_nerves(t):
    flip = lambda points: [(-p[0], p[1], p[2]) for p in points]
    from_skull = [(0.95, 156.95, -1.75), (1.7, 157.3, -1.75), (2.7, 157.4, -1.4), (2.68, 156.0, -1.2), (2.72, 154.4, -0.55), (2.85, 151.5, 0.0), (2.95, 148.0, 0.3), (2.75, 144.5, 0.75)]
    thick = [0.08, 0.1, 0.115, 0.125, 0.125, 0.12]; larynx = [(2.7, 154.2, -0.45), (2.45, 152.4, 0.6), (2.1, 150.3, 1.2), (1.75, 149.3, 1.9), (1.15, 149.2, 2.4)]; outer = [(2.35, 151.7, 0.85), (2.1, 148.8, 1.45), (1.75, 146.9, 1.9)]
    for side, way in (('Left', lambda points: points), ('Right', flip)):
        n = f'{side} vagus nerve'
        if side == 'Left':
            t.draw(n, None, thick, from_skull[:6], free=True); t.draw(n, 'own', [0.12, 0.105, 0.105, 0.09, 0.09], [from_skull[5], from_skull[6], from_skull[7], (2.75, 142.0, 0.9), (2.95, 139.6, 0.5), (3.05, 137.9, -0.3), (2.85, 136.0, -1.5), (2.1, 134.2, -2.4), (1.28, 132.6, -2.5), (1.18, 131.8, -2.55)], free='Oesoph')
            t.draw(n, 'own', [0.054, 0.05, 0.046], [(2.95, 137.1, -0.85), (2.35, 136.0, -0.75), (1.35, 136.55, -0.75), (0.95, 137.8, -1.45), (0.95, 139.6, -1.6), (1.1, 142.6, -0.7), (1.15, 145.2, -0.1), (1.0, 146.3, 0.2)], free='arch|Oesoph')          # the voice nerve, hooked under the arch of the aorta
            t.draw(n, 'own', [0.037, 0.032], [(2.8, 143.2, 0.85), (2.2, 141.0, 1.2), (2.0, 139.2, 1.8), (1.9, 137.6, 2.2)])
        else:
            t.draw(n, None, thick, flip(from_skull[:6]), free=True); t.draw(n, 'own', [0.12, 0.105, 0.105, 0.09, 0.09], flip(from_skull[5:8]) + [(-2.85, 142.0, 1.05), (-2.7, 140.3, 0.8), (-2.2, 138.4, 0.1), (-1.75, 136.4, -1.2), (-1.4, 134.4, -2.35), (-0.85, 132.8, -2.6), (-0.76, 131.9, -2.65)], free='Oesoph')
            t.draw(n, 'own', [0.054, 0.05, 0.046], [(-2.78, 141.2, 0.95), (-2.75, 139.9, 0.35), (-2.2, 139.95, -0.65), (-1.5, 141.4, -0.95), (-1.2, 143.6, -0.45), (-1.15, 145.2, -0.1), (-1.0, 146.3, 0.2)], free='Oesoph')                         # on this side under the artery to the arm
            t.draw(n, 'own', [0.037, 0.032], [(-2.8, 143.0, 0.95), (-1.9, 140.2, 0.9), (-1.2, 138.0, 0.9)])
        t.lump(n, bead(way([(2.72, 154.6, -0.62)])[0], way([(0.05, -1, 0.3)])[0], 0.85, 0.2))
        t.draw(n, 'own', [0.043, 0.037, 0.032], way(larynx)); t.draw(n, 'own', [0.032, 0.03], way(outer)); t.draw(n, 'own', [0.035, 0.03], way([(2.7, 154.9, -0.7), (2.3, 153.6, 0.3), (1.85, 152.6, 0.9)]))
        for y in (156.65, 156.35): t.draw(n, 'own', 0.03, way([(1.8, 157.32, -1.72), (1.35, y + 0.35, -1.8), (0.85, y + 0.1, -1.85)]), free=True)
    # below the lungs' roots the two make a net round the gullet, which gathers again into a trunk in front and one behind, through the diaphragm to the stomach
    n = 'Oesophageal plexus and vagal trunk'; gullet = numpy.array([(0.2, 133.0, -2.72), (0.2, 131.0, -2.75), (0.3, 128.5, -2.35), (0.4, 126.4, -1.85), (0.75, 124.0, -0.9)]); line = curve(gullet, count=60)[0]; wide = spread([0.95, 0.98, 0.95, 0.9], None, numpy.linspace(0, 1, 60))
    around = lambda s, a: (lambda c, r: c + r * vec(numpy.sin(numpy.radians(a)), 0, 0.88 * numpy.cos(numpy.radians(a))))(line[int(s * 59)], wide[int(s * 59)] + 0.06)
    winding = [(70, 45, 20, 12), (70, 95, 130, 178), (110, 60, 40, 15), (110, 140, 145, 180), (-70, -45, -25, 5), (-70, -100, -135, -180), (-110, -60, -30, 0), (-110, -140, -145, -180), (30, -10, 25, -5), (140, 150, 145, 180), (90, 60, 100, 60, 10), (-90, -120, -80, -120, -170)]
    for angles in winding: t.draw(n, None, [0.046, 0.037, 0.046], [around(s, a) for s, a in zip(numpy.linspace(0, 1, len(angles)), angles)], free='Oesoph|lung|heart|aorta', gap=0.02)
    front_, behind = around(1, 8), around(1, 178)
    t.draw(n, None, [0.058, 0.058, 0.05, 0.037, 0.032], [front_, (1.2, 122.4, 0.6), (1.75, 120.9, 1.55), (2.6, 119.0, 2.8), (2.75, 116.6, 3.6), (1.9, 114.8, 4.6), (0.4, 114.2, 5.2)], free='Oesoph'); t.draw(n, None, [0.063, 0.058, 0.05, 0.043], [behind, (1.0, 122.3, -0.9), (1.35, 120.6, -0.35), (1.75, 118.6, 0.6), (1.85, 116.6, 1.55)], free='Oesoph')
    t.draw(n, 'own', [0.037, 0.03], [(1.75, 120.9, 1.55), (3.3, 119.6, 2.7), (4.3, 117.6, 3.9)], free='Oesoph'); t.draw(n, 'own', [0.035, 0.03], [(1.75, 120.9, 1.55), (0.6, 119.4, 2.6), (-0.7, 118.0, 3.4), (-1.3, 116.6, 3.7)], free='Oesoph'); t.draw(n, 'own', [0.037, 0.03], [(1.6, 119.5, 0.1), (3.0, 117.8, 1.4), (3.2, 115.6, 2.8), (2.2, 114.0, 3.7)], free='Oesoph')
    in_dome = lambda x, z: vec(x, chest.DIAPHRAGM_DOME(numpy.array([x]), numpy.array([z]))[0] - 0.15, z)          # within the diaphragm, under its upper face
    # the phrenic nerves: C3 to C5, down the front of the scalene, past the root of the lung on the side of the heart, to the dome
    n = 'Left phrenic nerve'; t.draw(n, None, [0.06, 0.055, 0.045], [LEAVE['C4'] + (0.05, -0.1, 0.1), (3.6, 147.6, -0.5), (4.2, 145.2, 0.5), (4.45, 143.0, 1.15), (3.95, 141.0, 1.5), (3.5, 139.0, 1.4), (3.6, 137.0, 1.3), (4.1, 134.8, 1.3), (5.2, 132.3, 1.6), (6.7, 129.6, 2.4), (7.9, 127.1, 3.4), (8.6, 124.9, 4.3), in_dome(8.7, 4.65)], free='lung', gap=0.12)
    m = 'Right phrenic nerve'
    t.draw(m, None, [0.06, 0.055, 0.045], [LEAVE['C4'] * (-1, 1, 1) + (-0.05, -0.1, 0.1), (-3.6, 147.6, -0.5), (-4.2, 145.2, 0.5), (-4.45, 143.0, 1.15), (-3.8, 141.0, 1.6), (-3.1, 138.8, 1.9), (-2.95, 136.5, 1.75), (-3.1, 134.3, 1.7), (-3.7, 131.5, 2.2), (-3.9, 128.5, 2.6), (-3.5, 125.8, 2.4), in_dome(-2.95, 2.0)], free='lung', gap=0.12)
    for name, s in ((n, 1), (m, -1)):
        for level in ('C3', 'C5'): t.draw(name, 'own', 0.04, [(s * 3.9, 146.6, 0.0) if level == 'C3' else (s * 4.25, 144.8, 0.6), LEAVE[level] * (s, 1, 1) + (s * 0.3, -0.3, 0.2), LEAVE[level] * (s, 1, 1)], free=True)
    # each ends in the dome of its side, and its branches spread within that thin muscle, between lung and liver
    def over_dome(*places): x, z = curve([vec(x, 0, z) for x, z in places], count=9)[0].T[[0, 2]]; return [in_dome(*place) for place in zip(x, z)]
    for name, places in ((n, [[(8.7, 4.65), (9.8, 4.0), (10.8, 3.0)], [(8.7, 4.65), (8.3, 6.2), (7.6, 7.6)], [(8.7, 4.65), (7.6, 3.0), (6.2, 1.2)]]), (m, [[(-2.95, 2.0), (-4.6, 2.2), (-6.6, 1.8)], [(-2.95, 2.0), (-3.8, 4.0), (-4.6, 6.0)], [(-2.95, 2.0), (-3.8, 0.4), (-4.8, -1.6)]])):
        for line in places: t.draw(name, 'own', [0.037, 0.032], over_dome(*line), free=True)


# ---- the roots, the ganglia, the nerves between the ribs and the sympathetic trunk
def spinal(t):
    own = stations(CORD_LINE); points, s, _ = curve(CORD_LINE, count=900); wide, deep = spread(CORD_WIDE, own, s), spread(CORD_DEEP, own, s)
    before, after, knots = 'Left anterior root of spinal nerve', 'Left posterior root of spinal nerve', 'Left spinal ganglion'
    for k, name in enumerate(['C1', *NUMBERS]):
        g = GANGLION.get(name, vec(1.35, 154.55, -2.6)); out = LEAVE.get(name, vec(2.2, 154.75, -2.7)); way = unit(out - g)
        if name != 'C1': t.lump(knots, bead(g, way, 0.36 if name[0] != 'L' else 0.42, 0.25 if name[0] == 'L' else 0.21 if name == 'C2' else 1.1 * ROOT_GAPS[k - 2][3])); t.draw(knots, None, [0.09, 0.135], [g, out], free=True)
        beyond = g + 0.42 * way
        if name[0] != 'L':
            height = g[1] + numpy.interp(k, [0, 7, 19], [0.0, 0.8, 2.3]); gather = in_canal(g[1] + 0.25); gather = vec(0.78, gather[1], gather[2]) + vec(0, 0.1, 0)
            for step in (-0.32, 0, 0.32):       # each root starts as a fan of rootlets on the cord
                i = numpy.abs(points[:, 1] - numpy.clip(height + step, 111.8, 154.3)).argmin(); c, a, b = points[i], wide[i], deep[i]; low = numpy.clip(height - g[1], 0, 9)
                t.draw(before, None, 0.03, [c + vec(0.4 * a, 0, 0.72 * b), c + vec(0.62 * a, -0.15, 1.0 * b), gather + vec(-0.05, 0.12 * low, 0.2), gather + vec(0.1, 0, 0.14)], free=True); t.draw(after, None, 0.032, [c + vec(0.55 * a, 0, -0.62 * b), c + vec(0.72 * a, -0.12, -0.9 * b), gather + vec(-0.02, 0.12 * low, -0.2), gather + vec(0.1, 0, -0.16)], free=True)
            t.draw(before, None, [0.046, 0.05], [gather + vec(0.08, 0.02, 0.14), g + vec(-0.05, -0.05, 0.27), beyond + (0, 0, 0.05)], free=True); t.draw(after, None, [0.058, 0.067], [gather + vec(0.08, 0.02, -0.16), g - 0.1 * way] if name != 'C1' else [gather + vec(0.08, 0.02, -0.16), g, out], free=True)
        else:
            start = in_canal(g[1] + 0.6) + vec(0.5, 0, 0); t.draw(before, None, [0.043, 0.054], [start + vec(0, 0, 0.15), g + vec(-0.3, 0.1, 0.27), beyond], free=True); t.draw(after, None, [0.05, 0.067], [start + vec(0.05, 0, -0.1), g + vec(-0.4, 0.2, -0.05), g], free=True)
    # each nerve between the ribs keeps to the groove under its rib, on the inner side, and gives a branch to the skin of the flank
    n = 'Left intercostal nerves'; belly = lambda x, y, d=0.0: wall_point(*front(x, y), d)
    fronts = {7: [belly(9.4, 116.6, -0.75), belly(7.0, 117.2, -0.5), belly(5.0, 117.9), belly(3.3, 118.4, 0.1)], 8: [belly(10.0, 112.7, -0.7), belly(7.2, 113.6, -0.25), belly(5.2, 114.0), belly(3.3, 114.2, 0.1)], 9: [belly(11.0, 109.0, -0.55), belly(8.6, 109.6, -0.1), belly(5.5, 109.9), belly(3.3, 109.9, 0.1)],
              10: [belly(11.6, 105.8, -0.3), belly(9.2, 104.9), belly(6.2, 104.4), belly(3.3, 104.3, 0.1)], 11: [belly(11.4, 103.1), belly(9.6, 101.2), belly(6.4, 99.9), belly(3.2, 99.6, 0.1)]}
    for k in range(1, 12):
        line, s, _ = curve(RIBS[k], count=200); outward = numpy.stack([line[:, 0], 0 * s, line[:, 2] + 0.5], 1); outward /= numpy.linalg.norm(outward, axis=1, keepdims=True); tall = {1: 0.25, 2: 0.42, 3: 0.7, 11: 0.64}.get(k, 0.79); drop = 0.62 * tall + 0.24
        under = line - (0.4 if k > 2 else 0.6) * outward - vec(0, drop, 0); begin = {1: 0.42, 2: 0.36}.get(k, 0.25); places = [under[int(199 * u)] for u in numpy.linspace(begin, 0.98 if k > 1 else 0.9, 7)]
        points = [GANGLION[f'T{k}'], LEAVE[f'T{k}']] + ([along_rib(k, 4.2) - (0, 0.85, 0.1)] if k > 2 else []) + places
        if k in fronts: points += fronts[k]
        elif k > 1:
            rim = curve(CARTILAGES[k], count=50)[0]; points += [q + vec(-0.05, -0.72, -0.2) for q in (rim[18], rim[34])] + [rim[42] + vec(0.3, -0.85, 0.2)]
        t.draw(n, None, [0.1, 0.095, 0.085, 0.07, 0.05], points, free='lung', gap=0.03)
        if k > 2:
            q = under[int(199 * (0.62 if k < 11 else 0.7))]; a = float(angle_of(*q)); t.draw(n, 'own', [0.05, 0.045, 0.035], [q, wall_point(a - 2.5, q[1] - 0.5, 0.25), wall_point(a - 7, q[1] - 1.1, 0.85), wall_point(a - 13, q[1] - 1.8, 1.15), wall_point(a - 22, q[1] - 2.7, 1.1)], free='lung', gap=0.03)
    t.draw(n, None, [0.1, 0.095, 0.085, 0.05], [GANGLION['T12'], LEAVE['T12'], (4.6, 111.3, -4.9), (6.7, 108.4, -5.4), (8.7, 105.0, -4.7), wall_point(105, 102.9), wall_point(80, 101.3), belly(10.3, 98.9), belly(6.6, 96.3), belly(3.2, 95.2, 0.1)], gap=0.03)      # the nerve below the last rib

    # the chain beside the spine, from under the skull to the tail bone, a ganglion at each level and three in the neck
    chain, ganglia, others = 'Left sympathetic trunk', 'Ganglia of left sympathetic trunk', 'Left sympathetic nerves'
    V = VERTEBRAE; beside = {'C2': (vec(1.95, 151.9, -0.1), 1.05, 0.2), 'C6': (vec(1.95, 146.6, -0.4), 0.32, 0.16), 'T1': (vec(2.35, 143.75, -1.95), 0.55, 0.2)}
    for k in range(2, 11): beside[f'T{k}'] = (RIB_HEADS[k] + vec(0.48, -0.05, 0.36), 0.26, 0.13)
    for k in (11, 12): v = V[f'T{k}']; beside[f'T{k}'] = (v.at(v.wide + 0.22, 0, 0.35 * v.deep), 0.25, 0.13)
    for k in range(1, 6): v = V[f'L{k}']; beside[f'L{k}'] = (v.at(0.9 * v.wide + 0.1, 0.1, -0.5 * v.deep), 0.3, 0.14)
    for k in range(4): beside[f'S{k + 1}'] = (vec(SACRAL_HOLES[k]) + vec(-0.62, 0.1, 0.35), 0.22, 0.11)
    order = list(beside); stops = [vec(1.9, 153.6, -0.35)] + [beside[k][0] for k in order] + [vec(0.12, 86.9, -7.5)]; stops.insert(2, vec(1.9, 149.3, -0.15))
    line = t.draw(chain, None, [0.032, 0.043, 0.046, 0.05, 0.05, 0.046, 0.037], stops, free='lung', gap=0.05)
    for k in order:
        centre, long, thick = beside[k]; i = numpy.linalg.norm(line - centre, axis=1).argmin(); way = line[min(i + 3, len(line) - 1)] - line[i - 3]; t.lump(ganglia, bead(line[i], way, long, thick, 0.75 * thick, side=(0, 0, 1))); spot = line[i]
        if k in LEAVE and k[0] in 'TL' and k not in ('L3', 'L4', 'L5'):         # two fine cords tie it to the spinal nerve
            for by in (0.1, -0.12): t.draw(others, None, 0.032, [spot + vec(0, by, 0), 0.5 * spot + 0.5 * LEAVE[k] + vec(0.12, by * 1.4, 0), LEAVE[k] + vec(-0.05, by * 0.4, 0)], free=True)
        elif k in LEAVE: t.draw(others, None, 0.032, [spot, 0.5 * spot + 0.5 * LEAVE[k] + vec(0.05, 0.05, 0.05), LEAVE[k]], free=True)
    coeliac = vec(2.15, 116.3, 1.25); t.lump(others, ellipsoid(coeliac, (0.22, 0.5, 0.14)))
    t.draw(others, None, [0.037, 0.05, 0.058, 0.054], [line[numpy.linalg.norm(line - beside['T5'][0], axis=1).argmin()], V['T7'].at(1.75, 0, -0.35), V['T9'].at(1.85, 0, -0.65), V['T11'].at(2.0, 0, -0.75), (2.35, 116.9, 0.0), coeliac], free='lung')          # the greater splanchnic nerve, to the knot beside the aorta
    for k, onto in (('T6', 'T7'), ('T7', 'T8'), ('T8', 'T9'), ('T9', 'T10')): v = V[onto]; t.draw(others, None, 0.035, [line[numpy.linalg.norm(line - beside[k][0], axis=1).argmin()], v.at(1.95, 0.6, 0.2), v.at(1.85, -0.3, -0.4)], into=others, free='lung')
    t.draw(others, None, 0.037, [line[numpy.linalg.norm(line - beside['T10'][0], axis=1).argmin()], V['T12'].at(2.35, 0.8, 0.1), (2.6, 114.6, -0.4), (2.5, 113.3, 0.3)], free='lung')
    t.draw(others, None, [0.035, 0.032, 0.032], [line[numpy.linalg.norm(line - (1.9, 150.9, -0.1), axis=1).argmin()], (2.15, 148.0, 0.1), (2.1, 144.0, 0.2), (2.0, 141.2, 0.35), (1.75, 139.9, 0.3)], free='lung|arch')          # to the heart


# ---- neck and arm
def arm(t):
    G, L = GANGLION, LEAVE
    # the plexus of the neck: the loops between C2, C3 and C4, and its branches to the skin
    n = 'Left cervical plexus'
    t.table([(n, None, 0.067, [G['C2'], L['C2'], (3.0, 152.0, -1.2), (3.1, 150.8, -1.1), (3.15, 149.4, -1.05)]), (n, 'own', 0.067, [(3.05, 150.7, -1.1), L['C3'], G['C3']], dict(free=True)), (n, 'own', 0.067, [(3.15, 149.45, -1.05), L['C4'], G['C4']], dict(free=True)),
             (n, 'own', [0.05, 0.043, 0.032], [(3.05, 151.8, -1.2), (4.1, 151.4, -2.3), (4.6, 152.8, -3.5), (4.75, 155.2, -4.3), (5.7, 158.3, -5.3)]), (n, 'own', [0.058, 0.05, 0.032], [(3.1, 150.9, -1.1), (4.5, 150.0, -1.7), (5.3, 150.9, -0.9), (5.55, 153.0, -0.4), (5.9, 155.0, -0.5)]),
             (n, 'own', [0.05, 0.043, 0.032], [(3.1, 150.6, -1.1), (4.5, 149.4, -1.5), (5.05, 149.2, 0.0), (3.95, 149.2, 2.0), (2.7, 149.1, 3.3)]),
             (n, 'own', [0.067, 0.05, 0.037], [(3.15, 149.45, -1.05), (4.6, 147.3, -1.3), (5.5, 145.2, -0.6), (5.7, 142.9, 2.4), (5.2, 140.0, 4.7), (5.0, 138.0, 5.9)]), (n, 'own', [0.043, 0.032], [(5.4, 145.6, -0.8), (7.4, 143.4, 0.2), (8.8, 141.9, 1.1), (9.6, 139.0, 2.6)]), (n, 'own', [0.043, 0.032], [(5.3, 145.8, -0.9), (8.2, 144.2, -2.2), (12.0, 143.1, -3.5), (15.6, 142.6, -3.6)]),
             (n, 'own', 0.032, [(3.05, 151.9, -1.2), (3.15, 150.4, 0.3), (3.0, 147.2, 1.3), (2.7, 145.0, 1.7), (2.3, 146.0, 2.0)]), (n, 'own', 0.032, [(3.1, 150.5, -1.1), (3.5, 148.4, 0.6), (2.75, 145.1, 1.7)], dict(into=n))])      # the last two: the loop to the strap muscles
    # the plexus of the arm: five roots, three trunks, six divisions, three cords round the artery
    upper, middle, lower, roots, back = *[f'Left {k} trunk of brachial plexus' for k in ('superior', 'middle', 'inferior')], 'Left roots of brachial plexus', 'Left posterior cord of brachial plexus'
    t.table([(upper, None, [0.2, 0.23, 0.22], [(5.35, 145.3, -1.35), (7.1, 143.55, -2.2), (8.8, 142.0, -2.85)]), (middle, None, [0.19, 0.2, 0.19], [(5.2, 144.35, -2.35), (6.9, 142.95, -2.65), (8.45, 141.55, -2.5)]), (lower, None, [0.19, 0.2, 0.19], [(5.5, 143.75, -1.35), (6.9, 142.75, -1.5), (8.4, 141.3, -1.75)]),
             (roots, None, [0.12, 0.15, 0.15], [G['C5'], L['C5'], (4.0, 146.7, -1.25), (5.35, 145.3, -1.35)], dict(into=upper)), (roots, None, [0.135, 0.19, 0.19], [G['C6'], L['C6'], (4.0, 146.05, -1.75), (5.35, 145.3, -1.35)], dict(into=upper)), (roots, None, [0.15, 0.2, 0.19], [G['C7'], L['C7'], (4.0, 145.2, -2.3), (5.2, 144.35, -2.35)], dict(into=middle)),
             (roots, None, [0.135, 0.177, 0.177], [G['C8'], L['C8'], (4.1, 144.45, -2.0), (5.5, 143.75, -1.35)], dict(into=lower)), (roots, None, [0.12, 0.135, 0.135], [G['T1'], L['T1'], (3.4, 143.1, -2.5), (4.35, 143.75, -1.7), (5.5, 143.75, -1.35)], dict(into=lower)),
             (back, None, [0.2, 0.22, 0.21], [(10.15, 139.95, -2.6), (11.2, 138.95, -2.4), (12.25, 137.85, -2.3)])])
    # the outer cord runs on into the median nerve and the inner cord into the ulnar nerve
    t.limb = True
    median, ulnar, radial, muscle = 'Left median nerve', 'Left ulnar nerve', 'Left radial nerve', 'Left musculocutaneous nerve'
    t.table([(median, None, [0.19, 0.19, 0.177, 0.19, 0.177, 0.165, 0.165, 0.15, 0.165], [(10.7, 140.0, -1.15), (11.8, 139.0, -0.7), (13.1, 137.55, -0.6), (14.5, 135.45, -0.65), (15.9, 132.4, -1.0), (16.85, 128.5, -1.55), (17.7, 125.8, -2.2), (18.6, 123.0, -2.35), (19.1, 118.5, -2.1), (20.3, 112.8, -1.7), (21.2, 109.4, -1.0), (22.5, 105.0, -0.55), (23.4, 101.0, 0.38), (23.9, 97.5, 1.3), (24.3, 95.0, 1.55), (24.7, 93.0, 1.85), (25.9, 89.0, 2.6), (26.25, 87.0, 2.95), (26.4, 85.1, 3.4), (26.4, 83.7, 3.6)], dict(through='pronator teres')),
             (ulnar, None, [0.177, 0.177, 0.15, 0.135, 0.135, 0.135, 0.12, 0.105], [(9.9, 139.75, -1.45), (11.0, 138.3, -1.45), (12.5, 136.6, -1.65), (14.4, 134.0, -1.95), (16.3, 129.6, -2.25), (17.3, 124.5, -2.6), (17.9, 118.5, -3.3), (18.6, 114.0, -4.2), (19.4, 111.0, -4.95), (20.0, 108.4, -4.6), (20.5, 104.5, -3.1), (21.6, 99.0, -1.5), (23.1, 93.0, 0.4), (23.6, 88.4, 1.95)], dict(through='flexor carpi ulnaris')),
             (median, ulnar, [0.135, 0.135], [(12.0, 137.2, -1.6), (13.1, 136.5, -0.95), (14.6, 135.3, -0.65)], dict(into=median, through='pronator teres'))])
    for trunk, k, end, bend in ((upper, 'superior', (8.8, 142.0, -2.85), (9.8, 140.75, -2.3)), (middle, 'middle', (8.45, 141.55, -2.5), (9.6, 140.55, -1.85))):
        t.draw(f'Left anterior division of {k} trunk of brachial plexus', trunk, [0.135, 0.135], [end, bend, (10.9, 139.85, -1.0)], into=median); t.draw(f'Left posterior division of {k} trunk of brachial plexus', trunk, [0.12, 0.12], [end, vec(bend) + (-0.1, -0.05, -0.55), (10.4, 139.7, -2.55)], into=back)
    t.draw('Left anterior division of inferior trunk of brachial plexus', lower, [0.15, 0.15], [(8.4, 141.3, -1.75), (9.2, 140.5, -1.6), (10.1, 139.5, -1.45)], into=ulnar); t.draw('Left posterior division of inferior trunk of brachial plexus', lower, [0.079, 0.079], [(8.4, 141.3, -1.75), (9.3, 140.65, -2.2), (10.6, 139.5, -2.5)], into=back)
    t.table([
        # from the roots and trunks
        ('Left dorsal scapular nerve', roots, [0.043, 0.043, 0.037], [(2.9, 147.75, -1.35), (4.0, 146.5, -2.6), (5.2, 143.4, -5.4), (5.7, 140.3, -8.0), (5.5, 136.5, -9.7), (5.4, 131.0, -10.6)]),
        ('Left long thoracic nerve', roots, [0.043, 0.05, 0.05, 0.043], [(3.2, 146.7, -1.6), (4.9, 144.9, -2.9), (7.2, 142.0, -3.9), (10.4, 139.2, -3.6), (12.6, 135.6, -2.6), (13.8, 131.0, -1.6), (14.5, 125.5, -1.2), (14.5, 119.6, -1.3)]), ('Left long thoracic nerve', roots, 0.037, [(2.8, 147.7, -1.4), (3.6, 146.6, -2.4), (5.2, 144.5, -3.2)], dict(into='Left long thoracic nerve')), ('Left long thoracic nerve', roots, 0.037, [(3.4, 145.5, -2.3), (4.4, 144.6, -3.1), (6.2, 143.2, -3.6)], dict(into='Left long thoracic nerve')),
        ('Left suprascapular nerve', upper, [0.067, 0.067, 0.058, 0.05, 0.037], [(6.3, 144.35, -1.8), (8.0, 143.0, -3.6), (9.7, 141.2, -4.6), (10.95, 139.85, -4.8), (12.0, 139.5, -5.5), (12.9, 139.4, -5.5), (13.7, 139.15, -5.4), (14.15, 138.7, -5.75), (13.9, 138.0, -6.15), (13.2, 137.2, -6.7), (12.4, 136.0, -7.45), (11.4, 133.9, -8.9), (10.6, 131.8, -9.9)], dict(free='scapula')), ('Left suprascapular nerve', 'own', [0.037, 0.032], [(11.7, 139.45, -5.5), (10.6, 139.75, -7.4), (9.2, 139.8, -8.4)]), ('Left suprascapular nerve', 'own', [0.037, 0.032], [(12.4, 136.0, -7.45), (12.8, 134.6, -7.4), (12.4, 132.9, -8.0)]),
        ('Left subclavian nerve', upper, [0.035, 0.032], [(5.7, 145.0, -1.45), (6.5, 143.4, -0.4), (7.5, 141.5, -0.3), (7.4, 139.9, 0.75), (6.5, 139.4, 2.0)]),
        # from the cords
        ('Left lateral pectoral nerve', median, [0.046, 0.043, 0.037], [(11.0, 139.75, -1.0), (10.9, 138.5, 0.9), (10.2, 136.9, 3.2), (8.9, 135.2, 5.5), (7.4, 134.2, 7.3)], dict(gap=0.35)), ('Left lateral pectoral nerve', 'own', [0.04, 0.032], [(9.9, 136.4, 3.9), (9.95, 134.0, 5.2), (9.3, 131.0, 6.55), (8.7, 129.0, 8.2), (8.4, 127.6, 9.5)], dict(gap=0.35)), ('Left lateral pectoral nerve', 'own', [0.037, 0.032], [(10.6, 137.6, 2.2), (11.6, 136.2, 3.2), (12.2, 134.0, 4.0)], dict(gap=0.3)),
        ('Left medial pectoral nerve', ulnar, [0.043, 0.04, 0.035], [(10.6, 138.8, -1.45), (10.9, 137.6, 0.4), (10.4, 136.0, 2.9), (9.2, 134.2, 5.4)], dict(gap=0.12)), ('Left medial pectoral nerve', 'own', [0.035, 0.032], [(10.5, 136.4, 2.4), (10.9, 134.4, 3.4), (10.5, 132.2, 4.8)], dict(gap=0.12)), ('Left medial pectoral nerve', 'own', [0.032, 0.032], [(10.9, 137.5, 0.5), (11.3, 138.0, 0.5), (11.0, 138.6, 0.6)], dict(into='Left lateral pectoral nerve')),
        ('Left superior subscapular nerve', back, [0.043, 0.037], [(10.9, 139.3, -2.5), (11.7, 138.6, -3.0), (12.2, 137.6, -3.3), (12.4, 136.4, -4.0)]), ('Left superior subscapular nerve', 'own', [0.035, 0.032], [(12.0, 138.0, -3.15), (12.6, 136.8, -3.2), (12.9, 135.4, -3.9)]),
        ('Left inferior subscapular nerve', back, [0.043, 0.037], [(11.8, 138.35, -2.35), (12.5, 136.5, -3.1), (12.9, 134.5, -3.7), (13.2, 132.5, -4.4), (13.3, 130.9, -5.2), (13.0, 129.8, -6.0)]), ('Left inferior subscapular nerve', 'own', [0.035, 0.032], [(12.8, 135.0, -3.6), (12.5, 133.8, -4.6), (12.0, 132.8, -5.6)]),
        ('Left thoracodorsal nerve', back, [0.05, 0.046, 0.037], [(11.5, 138.6, -2.4), (13.2, 135.2, -3.6), (14.2, 131.0, -4.7), (14.4, 127.0, -6.2), (13.7, 122.5, -8.2)]), ('Left thoracodorsal nerve', 'own', [0.035, 0.032], [(14.3, 128.2, -5.7), (13.4, 125.8, -7.9), (12.0, 123.6, -9.7)]),
        # round the neck of the humerus
        ('Left axillary nerve', back, [0.12, 0.12, 0.105, 0.09], [(11.9, 138.2, -2.3), (13.2, 136.0, -2.4), (14.3, 134.2, -2.5), (15.2, 133.3, -3.4), (16.2, 133.7, -4.6), (17.4, 134.5, -5.0)]), ('Left muscular branches of axillary nerve', 'Left axillary nerve', [0.067, 0.058, 0.043], [(17.2, 134.6, -4.95), (18.9, 134.9, -4.85), (20.2, 135.1, -3.6), (20.5, 135.2, -2.0)], dict(gap=0.15)), ('Left muscular branches of axillary nerve', 'own', [0.043, 0.032], [(18.7, 134.9, -4.9), (19.9, 136.5, -4.6), (20.4, 137.6, -3.9)], dict(gap=0.15)), ('Left muscular branches of axillary nerve', 'own', [0.043, 0.032], [(17.2, 134.6, -4.95), (17.0, 135.4, -5.8), (15.8, 136.0, -6.7)], dict(gap=0.1)),
        ('Left superior lateral brachial cutaneous nerve', 'Left axillary nerve', [0.043, 0.037, 0.032], [(17.1, 134.6, -4.95), (18.0, 133.6, -6.2), (19.9, 132.2, -6.4), (21.5, 131.3, -5.4), (22.5, 130.7, -3.8)], dict(gap=0.2)),
        # spiralling behind the shaft, then forward to the front of the elbow's outer side
        (radial, back, [0.2, 0.2, 0.19, 0.177, 0.165, 0.15], [(12.15, 137.95, -2.3), (14.0, 135.2, -2.4), (15.8, 131.3, -2.8), (16.45, 129.2, -2.75), (16.95, 127.8, -3.3), (17.5, 126.9, -4.5), (18.7, 125.4, -5.45), (19.8, 124.0, -5.65), (20.7, 122.9, -5.55), (21.25, 121.8, -5.1), (21.9, 120.2, -4.7), (22.25, 119.0, -4.5), (23.1, 116.2, -4.0), (23.55, 114.0, -3.4), (23.7, 112.0, -2.3), (23.75, 109.6, -1.75)], dict(gap=0.02)),
        ('Left muscular branches of radial nerve', radial, [0.043, 0.032], [(16.9, 129.8, -3.6), (16.9, 126.6, -5.0), (17.2, 122.5, -6.0)]), ('Left muscular branches of radial nerve', radial, [0.043, 0.037, 0.032], [(19.6, 124.7, -5.05), (19.9, 121.0, -6.0), (20.5, 116.5, -6.4), (22.6, 111.9, -5.9), (23.4, 109.6, -5.6)]), ('Left muscular branches of radial nerve', radial, [0.037, 0.032], [(22.6, 117.2, -4.0), (24.0, 114.4, -2.9), (24.9, 111.5, -1.9)]), ('Left muscular branches of radial nerve', radial, [0.037, 0.032], [(23.2, 114.2, -2.9), (24.7, 111.9, -2.6), (25.8, 109.0, -2.5)]),
        ('Left inferior lateral brachial cutaneous nerve', radial, [0.037, 0.032], [(21.2, 121.9, -5.15), (22.6, 120.6, -4.7), (23.6, 118.6, -3.6), (24.1, 116.6, -2.5)]),
        ('Left posterior antebrachial cutaneous nerve', radial, [0.043, 0.037, 0.032], [(21.8, 120.4, -4.95), (23.2, 116.4, -5.3), (24.6, 112.0, -5.4), (25.3, 106.5, -4.9), (25.7, 100.0, -3.8), (25.9, 94.0, -2.6), (26.0, 88.8, -0.8)]),
        ('Left deep branch of radial nerve', radial, [0.09, 0.079, 0.067, 0.062], [(23.75, 109.7, -1.75), (24.4, 107.8, -1.75), (25.05, 106.3, -2.6), (25.0, 104.9, -3.5), (24.35, 103.2, -4.05)], dict(gap=0.1, through='supinator')), ('Left deep branch of radial nerve', 'own', [0.037, 0.032], [(25.0, 104.2, -3.7), (25.9, 101.2, -3.6), (26.6, 96.0, -2.6), (27.1, 91.0, -1.0)], dict(through='supinator')), ('Left deep branch of radial nerve', 'own', [0.037, 0.032], [(24.95, 103.6, -3.85), (24.1, 101.0, -4.2), (23.8, 97.0, -3.4)], dict(through='supinator')),
        ('Left posterior interosseous nerve of forearm', 'Left deep branch of radial nerve', [0.05, 0.046, 0.037], [(24.4, 103.4, -4.0), (24.5, 99.5, -3.1), (24.7, 95.0, -2.2), (25.2, 90.0, -0.7), (25.7, 86.7, 0.45)]),
        ('Left superficial branch of radial nerve', radial, [0.085, 0.078, 0.068, 0.06], [(23.75, 109.7, -1.75), (24.9, 106.0, -0.75), (26.1, 101.0, -0.3), (27.0, 95.5, 0.05), (27.75, 91.0, 0.35), (28.45, 87.4, 0.75), (29.0, 84.9, 1.2), (29.35, 83.2, 1.75)]),
        # the front of the arm and forearm
        (muscle, median, [0.105, 0.09, 0.079, 0.067], [(12.6, 138.15, -0.6), (14.8, 135.7, -0.3), (16.8, 132.0, -0.6), (18.4, 127.8, -0.95), (19.9, 122.0, -1.3), (21.2, 115.5, -1.3), (22.3, 109.6, -1.0)], dict(through='coracobrach')), (muscle, 'own', [0.043, 0.032], [(17.4, 130.5, -0.75), (18.5, 128.0, 0.0), (19.3, 125.0, 0.4)], dict(through='coracobrach')), (muscle, 'own', [0.043, 0.032], [(19.6, 123.2, -1.25), (20.2, 119.5, -1.9), (21.0, 116.0, -2.3)], dict(through='coracobrach')),
        ('Left lateral antebrachial cutaneous nerve', muscle, [0.05, 0.046, 0.037], [(22.3, 109.6, -1.0), (23.5, 106.5, 0.3), (25.0, 102.0, 0.9), (26.4, 97.0, 1.1), (27.4, 92.5, 1.5)]),
        ('Left medial brachial cutaneous nerve', ulnar, [0.037, 0.035, 0.032], [(11.2, 138.05, -1.45), (13.0, 135.0, -2.4), (15.2, 130.6, -2.5), (16.0, 127.6, -2.5), (16.9, 124.8, -3.7), (17.1, 119.7, -5.0)]),
        ('Left medial antebrachial cutaneous nerve', ulnar, [0.05, 0.046, 0.043], [(12.4, 136.7, -1.65), (14.4, 133.3, -1.45), (16.2, 128.9, -1.4), (17.4, 123.3, -1.4), (18.4, 116.8, -1.4)]), ('Left anterior branch of medial antebrachial cutaneous nerve', 'Left medial antebrachial cutaneous nerve', [0.04, 0.035, 0.032], [(18.4, 116.8, -1.4), (19.5, 111.5, -1.0), (20.2, 106.0, -0.2), (21.2, 99.5, 0.95), (22.8, 93.0, 2.1)]), ('Left posterior branch of medial antebrachial cutaneous nerve', 'Left medial antebrachial cutaneous nerve', [0.04, 0.035, 0.032], [(18.35, 117.2, -1.4), (18.35, 112.4, -2.6), (18.9, 108.0, -3.6), (20.1, 103.3, -3.6), (21.5, 97.7, -2.4), (22.4, 93.7, -1.3)], dict(gap=0.15)),
        ('Left muscular branches of median nerve', median, [0.037, 0.032], [(21.0, 110.1, -1.2), (20.7, 107.2, -0.8), (20.9, 103.4, -0.6)]), ('Left muscular branches of median nerve', median, [0.037, 0.032], [(21.7, 107.5, -0.9), (22.8, 104.6, 0.1), (23.4, 101.2, 0.6)]), ('Left anterior interosseous nerve of forearm', median, [0.05, 0.046, 0.037], [(21.6, 107.8, -0.95), (22.9, 104.6, -1.7), (24.1, 100.0, -1.8), (24.6, 95.0, -0.9), (25.1, 90.5, 0.3), (25.35, 88.4, 0.95)]),
        ('Left muscular branches of ulnar nerve', ulnar, [0.037, 0.032], [(19.8, 109.3, -4.75), (19.9, 106.0, -3.2), (20.6, 101.8, -1.9)]), ('Left muscular branches of ulnar nerve', ulnar, [0.037, 0.032], [(20.1, 107.9, -4.45), (21.5, 104.8, -2.9), (22.4, 100.4, -1.5)]),
        ('Left palmar branch of median nerve', median, [0.035, 0.032], [(24.9, 92.5, 2.0), (25.7, 90.2, 2.95), (26.2, 88.0, 3.55), (26.7, 86.2, 3.9), (27.2, 84.4, 4.4), (27.7, 83.2, 4.7)]), ('Left palmar branch of ulnar nerve', ulnar, [0.035, 0.032], [(22.5, 94.2, -0.35), (23.3, 91.4, 1.0), (24.2, 89.0, 2.55), (24.55, 87.2, 3.15), (25.1, 84.3, 4.1), (25.75, 82.2, 4.5)]),
        # past the pea-shaped bone into the palm
        ('Left superficial branch of ulnar nerve', ulnar, [0.09, 0.082, 0.076], [(23.6, 88.4, 1.95), (24.25, 86.9, 2.85), (25.05, 85.1, 3.65), (25.15, 83.7, 3.95)]), ('Left deep branch of ulnar nerve', 'Left superficial branch of ulnar nerve', [0.068, 0.06, 0.045], [(25.0, 85.2, 3.6), (25.0, 83.7, 3.3), (25.5, 82.4, 3.2), (26.9, 81.7, 3.15), (28.3, 81.9, 3.6)]),
        ('Left dorsal branch of ulnar nerve', ulnar, [0.066, 0.062, 0.056], [(23.1, 91.0, 0.85), (23.1, 88.2, 0.5), (23.6, 85.3, 0.8), (23.95, 82.6, 1.55), (23.85, 80.3, 2.25)]),
    ])
    # the hand: common nerves to the webs, then one down each side of each finger. The median serves the thumb and the next two and a half fingers
    palm = lambda k: between(FINGER_JOINTS, k, (0, 0, 0.65), 0.7); common, proper = 'Left common palmar digital branches of median nerve', 'Left proper palmar digital branches of median nerve'
    first = vec(28.7, 82.3, 4.8); t.table([(common, median, [0.07, 0.062], [(26.4, 83.8, 3.6), (27.4, 83.0, 4.4), first]), (common, median, [0.07, 0.055], [(26.4, 83.8, 3.6), (27.3, 81.4, 4.4), palm(1)]), (common, median, [0.07, 0.055], [(26.4, 83.8, 3.6), (26.4, 81.2, 4.45), palm(2)]), (common, 'own', [0.046, 0.042], [(27.6, 82.9, 4.5), (28.3, 83.7, 4.8), (29.1, 84.1, 4.8)])])
    for start, f, sign in ((first, 0, -1), (first, 0, 1), (first, 1, 1), (palm(1), 1, -1), (palm(1), 2, 1), (palm(2), 2, -1), (palm(2), 3, 1)): t.draw(proper, common, [0.05, 0.043, 0.04], [start, *finger(f, sign, 1)], free='Left lung')
    common, proper, stem = 'Left common palmar digital branches of ulnar nerve', 'Left proper palmar digital branches of ulnar nerve', 'Left superficial branch of ulnar nerve'
    t.draw(common, stem, [0.062, 0.054], [(25.15, 83.7, 3.95), (24.95, 81.4, 4.4), palm(3)]); t.draw(proper, common, [0.046, 0.04], [palm(3), *finger(3, -1, 1)]); t.draw(proper, common, [0.046, 0.04], [palm(3), *finger(4, 1, 1)]); t.draw(proper, stem, [0.05, 0.043, 0.04], [(25.15, 83.9, 3.95), (24.1, 81.4, 4.25), *finger(4, -1, 1)])
    t.draw('Left communicating branch of median nerve with ulnar nerve', 'Left common palmar digital branches of median nerve', 0.043, [(26.4, 80.6, 4.5), (25.7, 81.3, 4.65), (24.95, 82.1, 4.4)], into=common)
    # on the back of the hand
    behind = lambda k: between(FINGER_JOINTS, k, (0, 0, -0.75), 0.6); stem, n = 'Left superficial branch of radial nerve', 'Left dorsal digital branches of radial nerve'
    t.table([(n, stem, [0.046, 0.043, 0.04], [(29.3, 83.4, 1.7), (30.2, 82.6, 2.7), *finger(0, 1, -1)]), (n, stem, [0.046, 0.043, 0.04], [(29.35, 83.2, 1.75), (30.0, 81.6, 2.7), *finger(0, -1, -1)]), (n, stem, [0.05, 0.043, 0.04], [(29.2, 83.8, 1.55), (29.3, 81.0, 1.55), (29.9, 78.2, 2.3), *finger(1, 1, -1, 3)]), (n, stem, [0.05, 0.046, 0.043], [(29.1, 84.4, 1.35), (28.5, 81.2, 1.35), behind(1)]), (n, 'own', [0.041, 0.04], [behind(1), *finger(1, -1, -1, 3)]), (n, 'own', [0.041, 0.04], [behind(1), *finger(2, 1, -1, 3)])])
    stem, n = 'Left dorsal branch of ulnar nerve', 'Left dorsal digital branches of ulnar nerve'
    t.table([(n, stem, [0.046, 0.043, 0.04], [(23.72, 80.7, 2.05), (23.3, 78.7, 3.3), *finger(4, -1, -1)]), (n, stem, [0.048, 0.044], [(23.72, 81.0, 1.95), (24.4, 79.6, 2.3), behind(3)]), (n, 'own', [0.041, 0.04], [behind(3), *finger(4, 1, -1)]), (n, 'own', [0.041, 0.04], [behind(3), *finger(3, -1, -1, 3)])])


# ---- belly, hip and leg
def leg(t):
    G, L = GANGLION, LEAVE; belly = lambda x, y, d=0.0: wall_point(*front(x, y), d)
    femoral, obturator, sciatic, saphenous = 'Left femoral nerve', 'Left obturator nerve', 'Left sciatic nerve', 'Left saphenous nerve'
    t.table([
        # from the lumbar plexus, inside the psoas muscle
        ('Left iliohypogastric nerve', None, [0.09, 0.058, 0.05, 0.043, 0.037], [G['L1'], L['L1'], (3.9, 109.0, -3.4), (6.6, 106.9, -4.7), wall_point(128, 104.6), wall_point(108, 102.6), wall_point(88, 101.0), belly(9.9, 97.3), belly(6.6, 93.6), belly(3.3, 91.6, 0.4)], dict(through='oblique|transversus|rectus abdom|psoas')), ('Left ilio-inguinal nerve', 'Left iliohypogastric nerve', [0.05, 0.046, 0.043, 0.037], [(2.8, 109.6, -2.7), (4.6, 107.4, -3.5), (7.0, 104.7, -4.3), wall_point(118, 102.2), wall_point(100, 101.1), wall_point(80, 99.0), belly(10.8, 95.8), belly(7.6, 91.0), (4.6, 87.9, 5.9), (3.0, 85.9, 6.0), (2.55, 84.0, 5.9)], dict(through='oblique|transversus|rectus abdom|psoas')),
        ('Left genitofemoral nerve', None, [0.067, 0.05, 0.046], [G['L2'], L['L2'], (2.9, 105.0, -0.7), (3.7, 103.5, 1.2), (4.1, 101.6, 1.95)], dict(through='psoas')), ('Left genitofemoral nerve', 'own', 0.037, [(2.6, 105.4, -1.1), (2.6, 107.6, -1.2), L['L1']], dict(gap=0.02, through='psoas')),
        ('Left genital branch of genitofemoral nerve', 'Left genitofemoral nerve', [0.04, 0.037, 0.032], [(4.1, 101.7, 1.95), (4.5, 97.0, 2.2), (4.9, 92.0, 3.5), (5.0, 88.9, 4.8), (3.4, 86.6, 5.6), (2.2, 84.0, 5.7), (1.9, 80.0, 5.3), (1.85, 76.3, 5.0)], dict(through='oblique|transversus|rectus abdom|psoas')), ('Left femoral branch of genitofemoral nerve', 'Left genitofemoral nerve', [0.04, 0.037, 0.032], [(4.1, 101.7, 1.95), (5.1, 96.5, 2.4), (6.1, 91.5, 4.0), (6.35, 88.0, 5.1), (6.2, 84.0, 5.6), (5.9, 80.0, 5.7)]),
        ('Left lateral femoral cutaneous nerve', None, [0.067, 0.054, 0.05, 0.043, 0.035], [L['L2'], (3.6, 104.6, -2.4), (5.9, 102.6, -3.1), (8.6, 100.0, -1.8), (10.4, 97.3, 0.9), (10.7, 95.3, 3.6), (10.9, 93.4, 5.1), (12.1, 88.5, 5.2), (13.3, 81.0, 4.6), (14.6, 75.0, 4.3), (14.9, 71.0, 3.9), (14.3, 65.5, 4.2), (13.4, 58.0, 4.2), (13.0, 55.5, 4.0)], dict(through='psoas')), ('Left lateral femoral cutaneous nerve', 'own', [0.037, 0.032], [(12.0, 89.0, 5.0), (13.8, 85.0, 3.3), (15.5, 79.0, 0.0), (16.2, 73.5, -1.6)], dict(gap=0.3, through='psoas')),
        (femoral, None, [0.105, 0.19, 0.25, 0.25, 0.24, 0.2], [G['L3'], L['L3'], (3.7, 100.7, -2.2), (5.4, 98.0, -1.6), (6.7, 95.0, -0.2), (7.2, 91.6, 2.3), (7.25, 88.6, 3.8), (7.3, 85.6, 4.0), (7.5, 83.2, 3.9)]), (femoral, None, [0.09, 0.12, 0.12], [G['L2'], L['L2'], (3.4, 103.4, -2.4), (4.6, 100.2, -2.1), (5.7, 97.4, -1.3)], dict(into=femoral, through='psoas')), (femoral, None, [0.105, 0.15, 0.15], [G['L4'], L['L4'], (3.9, 97.9, -2.2), (5.2, 96.5, -1.5), (6.4, 95.6, -0.5)], dict(into=femoral, through='psoas')),
        (femoral, 'own', [0.09, 0.058, 0.037], [(7.45, 83.8, 3.95), (8.0, 78.0, 3.6), (7.6, 70.0, 2.7), (6.9, 63.0, 1.8)], dict(through='psoas')), (femoral, 'own', [0.09, 0.05, 0.037], [(7.4, 84.3, 3.95), (8.4, 81.9, 3.4), (9.0, 80.0, 2.4), (10.0, 78.0, 1.6), (11.6, 76.0, 1.95), (12.8, 73.8, 2.5), (13.6, 71.0, 2.3)], dict(through='psoas')), (femoral, 'own', [0.067, 0.043, 0.037], [(7.45, 83.9, 3.95), (8.9, 79.5, 4.1), (9.6, 74.5, 3.9)], dict(through='psoas')), (femoral, 'own', [0.058, 0.037], [(7.8, 80.5, 3.75), (8.6, 77.8, 2.95), (9.6, 75.5, 2.75), (10.3, 73.8, 2.6), (10.9, 71.5, 2.0)], dict(through='psoas')),
        ('Left anterior cutaneous branches of femoral nerve', femoral, [0.043, 0.037, 0.032], [(7.3, 86.2, 4.0), (7.9, 81.0, 5.0), (8.5, 73.0, 5.0), (8.6, 63.0, 4.2), (8.2, 53.5, 3.0)]), ('Left anterior cutaneous branches of femoral nerve', femoral, [0.043, 0.037, 0.032], [(7.3, 85.8, 4.0), (6.4, 79.5, 4.7), (5.7, 70.5, 4.2), (4.6, 60.5, 2.9), (3.35, 51.0, 0.9)]),
        (saphenous, femoral, [0.067, 0.063, 0.058, 0.054, 0.043, 0.037], [(7.35, 84.8, 3.95), (6.7, 78.0, 3.7), (6.1, 70.0, 2.9), (5.6, 62.0, 1.3), (4.9, 55.5, -0.7), (3.7, 49.5, -2.7), (2.95, 44.5, -3.5), (4.0, 39.0, -3.3), (5.3, 32.0, -3.4), (6.1, 24.0, -3.6), (6.1, 17.5, -3.9), (6.15, 14.6, -2.6), (6.65, 12.0, -1.5), (6.35, 9.6, -1.35), (6.1, 8.0, -1.0), (6.0, 6.6, -0.9)], dict(gap=0.03)),
        ('Left infrapatellar branch of saphenous nerve', saphenous, [0.04, 0.032], [(3.1, 46.0, -3.3), (4.3, 42.3, -1.2), (6.0, 40.2, 0.4), (8.0, 39.6, 0.9)], dict(gap=0.15)), ('Left medial crural cutaneous branches of saphenous nerve', saphenous, [0.037, 0.032], [(3.2, 41.6, -3.35), (5.2, 35.0, -2.4), (6.0, 28.5, -2.2), (6.2, 22.0, -2.9), (6.0, 18.5, -3.4)], dict(gap=0.15)), ('Left medial crural cutaneous branches of saphenous nerve', saphenous, [0.037, 0.032], [(4.2, 38.0, -2.95), (5.0, 32.0, -4.7), (5.7, 24.0, -5.2), (6.0, 17.5, -4.9)], dict(gap=0.15)),
        (obturator, None, [0.09, 0.12, 0.12, 0.105], [G['L3'], L['L3'], (3.3, 100.0, -2.9), (3.9, 97.0, -3.3), (4.7, 93.5, -2.6), (5.0, 90.0, -0.8), (4.6, 87.2, 0.8), (4.35, 85.5, 1.45), (4.2, 84.2, 2.0)], dict(through='psoas')), (obturator, None, [0.067, 0.067, 0.067], [G['L2'], L['L2'], (2.9, 103.2, -2.5), (3.35, 99.6, -3.0)], dict(into=obturator, through='psoas')), (obturator, None, [0.079, 0.079, 0.079], [G['L4'], L['L4'], (3.35, 97.7, -2.8), (4.2, 95.2, -3.1)], dict(into=obturator, through='psoas')),
        ('Left anterior branch of obturator nerve', obturator, [0.058, 0.05, 0.037], [(4.3, 85.0, 1.65), (4.0, 82.2, 2.9), (4.2, 77.5, 3.0), (4.0, 70.0, 2.0), (3.6, 62.5, 0.5), (3.1, 56.0, -0.9)], dict(through='obturator externus')), ('Left posterior branch of obturator nerve', obturator, [0.058, 0.05, 0.037], [(4.3, 85.0, 1.65), (4.7, 82.0, 1.2), (5.2, 77.5, 0.9), (5.6, 70.5, 0.3), (5.8, 63.0, -1.0)], dict(through='obturator externus')),
        # the sacral plexus gathers on the front of the piriformis; the sciatic nerve leaves below that muscle through the greater notch
        (sciatic, None, [0.24, 0.4, 0.46, 0.46, 0.45, 0.43, 0.41, 0.39, 0.36], [(4.35, 91.4, -3.75), (4.95, 89.9, -4.95), (5.6, 88.6, -5.7), (6.5, 87.0, -6.1), (7.4, 83.8, -5.9), (7.9, 80.0, -4.8), (8.05, 76.0, -3.6), (8.05, 71.5, -3.0), (8.0, 66.0, -3.05), (7.85, 60.5, -3.4), (7.8, 56.5, -4.4), (7.85, 53.8, -5.2)], dict(flat=((1, 0, 0), 1.38))),
        (sciatic, None, [0.15, 0.2, 0.22], [G['L5'], L['L5'], (3.75, 94.4, -1.65), (4.15, 93.0, -1.9), (4.35, 91.9, -3.1), (4.6, 90.9, -4.15)], dict(into=sciatic, flat=((1, 0, 0), 1.1))), (sciatic, None, [0.09, 0.105, 0.12], [L['L4'], (3.3, 97.0, -2.2), (4.0, 95.0, -1.6), (4.55, 93.3, -1.6), (4.55, 91.8, -2.9), (4.7, 90.7, -4.3)], dict(into=sciatic, flat=((1, 0, 0), 1.0))),
        (sciatic, None, [0.2, 0.24, 0.24], [L['S1'] + (-0.2, 0.1, -0.2), (2.65, 92.5, -3.0), (3.4, 91.8, -3.35), (4.6, 90.6, -4.4)], dict(into=sciatic, free='sacrum', flat=((1, 0, 0), 1.1))), (sciatic, None, [0.165, 0.2, 0.2], [L['S2'] + (-0.15, 0.1, -0.2), (2.5, 90.75, -5.15), (3.4, 90.35, -4.8), (4.9, 89.9, -4.95)], dict(into=sciatic, free='sacrum', flat=((1, 0, 0), 1.1))), (sciatic, None, [0.09, 0.12, 0.12], [L['S3'] + (-0.15, 0.1, -0.2), (2.4, 89.3, -6.4), (3.5, 89.3, -5.75), (5.1, 89.5, -5.2)], dict(into=sciatic, free='sacrum', flat=((1, 0, 0), 1.0))),
        ('Left superior gluteal nerve', sciatic, [0.067, 0.058, 0.05, 0.037], [(4.5, 92.0, -3.1), (4.95, 91.2, -4.1), (5.75, 90.8, -5.0), (6.7, 91.6, -5.8), (8.0, 93.0, -5.4), (9.9, 93.4, -3.9), (11.7, 92.3, -2.0), (12.6, 91.0, 0.2)], dict(gap=0.12)), ('Left superior gluteal nerve', 'own', [0.037, 0.032], [(8.0, 93.0, -5.4), (9.3, 95.0, -4.9), (10.9, 95.8, -3.4)], dict(gap=0.12)),
        ('Left inferior gluteal nerve', sciatic, [0.067, 0.05], [(4.9, 89.5, -5.3), (5.5, 88.0, -6.1), (5.95, 87.5, -7.2), (6.4, 88.0, -8.3), (6.9, 88.9, -8.9)]), ('Left inferior gluteal nerve', 'own', [0.043, 0.032], [(6.1, 87.6, -7.5), (6.9, 86.0, -8.5), (7.6, 82.6, -8.8)]), ('Left inferior gluteal nerve', 'own', [0.043, 0.032], [(6.3, 87.9, -8.0), (8.0, 88.2, -8.0), (9.8, 87.6, -7.0)]),
        ('Left posterior femoral cutaneous nerve', None, [0.09, 0.067, 0.058, 0.05, 0.043, 0.035], [(4.1, 90.1, -5.85), (5.0, 88.6, -6.6), (6.1, 86.2, -7.2), (7.0, 82.6, -7.7), (7.4, 76.0, -7.9), (7.5, 67.0, -7.5), (7.4, 57.0, -7.1), (7.4, 49.5, -7.15)]), ('Left posterior femoral cutaneous nerve', 'own', [0.037, 0.032], [(6.8, 83.6, -7.6), (5.6, 80.2, -7.8), (4.0, 79.0, -6.6), (2.6, 79.6, -4.2)]), ('Left anterior root of posterior femoral cutaneous nerve', None, [0.067, 0.058], [L['S2'] + (-0.05, 0.05, 0.1), (2.8, 90.4, -5.6), (4.1, 90.1, -5.85)], dict(free=True, into='Left posterior femoral cutaneous nerve')), ('Left anterior root of posterior femoral cutaneous nerve', None, [0.05, 0.043], [L['S3'] + (-0.05, 0.05, 0.1), (2.6, 89.5, -6.35), (4.1, 90.1, -5.85)], dict(free=True, into='Left posterior femoral cutaneous nerve')), ('Left posterior root of posterior femoral cutaneous nerve', None, [0.05, 0.05], [L['S1'] + (0.0, 0.05, 0.1), (2.75, 92.2, -3.15), (3.6, 91.0, -4.0), (4.1, 90.1, -5.85)], dict(free=True, into='Left posterior femoral cutaneous nerve')),
        # round the spine of the seat bone and forward along its inner wall to the skin between the legs
        ('Left pudendal nerve', None, [0.067, 0.079, 0.079, 0.067, 0.05, 0.037], [L['S3'] + (-0.05, 0.05, 0.1), (2.9, 88.9, -6.6), (4.2, 87.8, -6.2), (4.95, 86.8, -5.8), (4.75, 85.5, -5.1), (4.35, 83.6, -4.2), (3.7, 82.2, -2.0), (2.7, 82.3, 0.4), (1.7, 82.7, 2.1)]), ('Left pudendal nerve', None, [0.05, 0.043], [L['S2'] + (-0.05, 0.05, 0.1), (2.6, 89.9, -5.75), (3.8, 88.3, -6.3)], dict(free=True, into='Left pudendal nerve')), ('Left pudendal nerve', None, [0.043, 0.043], [L['S4'] + (-0.05, 0.05, 0.1), (2.3, 88.1, -7.0), (3.6, 88.2, -6.4)], dict(free=True, into='Left pudendal nerve')), ('Left pudendal nerve', 'own', [0.037, 0.032], [(4.6, 84.8, -4.8), (3.0, 82.4, -5.9), (1.6, 81.2, -6.3)], dict(gap=0.1)), ('Left pudendal nerve', 'own', [0.043, 0.032], [(4.1, 83.0, -3.4), (3.1, 81.0, -3.3), (2.2, 79.4, -2.0), (1.8, 78.7, -0.3), (1.5, 78.5, 1.5), (1.3, 78.5, 3.0)]),
        ('Left nerve to piriformis muscle', sciatic, [0.043, 0.037], [(3.4, 91.8, -3.35), (3.75, 90.8, -4.2), (4.5, 90.0, -5.8), (5.6, 89.7, -6.3)]), ('Left nerve to piriformis muscle', sciatic, [0.037, 0.035], [(3.2, 90.4, -4.9), (3.7, 89.9, -5.9), (4.7, 90.0, -6.3)]), ('Left nerve to quadratus femoris muscle', sciatic, [0.05, 0.046, 0.037], [(5.2, 89.4, -5.3), (6.1, 87.7, -5.45), (7.6, 85.0, -5.0), (8.9, 82.3, -4.5), (9.2, 80.6, -4.4)]),
        # above the knee it divides
        ('Left tibial nerve', sciatic, [0.28, 0.25, 0.23, 0.21, 0.2, 0.19, 0.177], [(7.9, 54.2, -5.5), (7.75, 49.0, -6.4), (7.75, 44.0, -7.0), (8.05, 41.0, -6.7), (8.25, 38.7, -5.9), (8.4, 37.0, -4.9), (8.4, 35.5, -4.75), (8.3, 33.5, -4.65), (8.2, 31.0, -4.6), (8.25, 28.0, -4.72), (8.35, 25.0, -4.85), (8.35, 22.0, -5.0), (8.1, 19.0, -5.25), (7.8, 16.0, -5.5), (7.4, 14.5, -5.7), (6.4, 10.8, -5.8), (5.7, 7.6, -5.5), (5.55, 5.9, -4.9)], dict(gap=0.02)), ('Left tibial nerve', 'own', [0.058, 0.05], [(7.75, 47.0, -6.7), (6.2, 43.4, -8.0), (5.6, 39.5, -8.1)], dict(free='gastroc')), ('Left tibial nerve', 'own', [0.058, 0.05], [(7.72, 46.0, -6.8), (9.4, 43.0, -7.8), (10.0, 39.5, -8.0)], dict(free='gastroc')), ('Left tibial nerve', 'own', [0.058, 0.05], [(5.75, 7.8, -5.5), (5.7, 5.2, -7.3), (6.0, 2.6, -8.2)], dict(gap=0.15)),
        ('Left common fibular nerve', sciatic, [0.2, 0.19, 0.177, 0.177], [(7.95, 54.2, -5.5), (9.1, 50.0, -6.3), (10.6, 45.6, -6.6), (11.8, 42.0, -6.2), (12.55, 39.6, -5.4), (12.45, 38.0, -4.5)], dict(gap=0.06, through='fibularis longus')),
        ('Left deep fibular nerve', 'Left common fibular nerve', [0.105, 0.09, 0.079, 0.067, 0.058], [(12.45, 38.1, -4.55), (12.0, 36.6, -3.5), (10.5, 34.2, -2.85), (10.0, 29.5, -2.9), (9.75, 22.0, -2.95), (9.25, 15.5, -2.4), (8.9, 12.5, -1.5), (8.4, 9.5, -0.6), (8.1, 7.7, 0.9), (8.05, 6.2, 3.2), (8.15, 4.4, 5.8)], dict(gap=0.07, through='fibularis longus|extensor digitorum longus')), ('Left deep fibular nerve', 'own', [0.043, 0.032], [(11.2, 34.8, -2.9), (10.0, 32.0, -1.4), (9.7, 27.5, -1.0)], dict(through='fibularis longus|extensor digitorum longus')), ('Left deep fibular nerve', 'own', [0.037, 0.032], [(9.95, 28.0, -2.7), (9.9, 23.0, -1.7), (9.6, 18.0, -1.4)], dict(through='fibularis longus|extensor digitorum longus')),
        ('Left muscular branches of deep fibular nerve', 'Left deep fibular nerve', [0.04, 0.035], [(8.5, 9.9, -0.75), (9.3, 7.7, 0.2), (10.2, 6.3, 0.5), (10.9, 5.0, 1.4)], dict(gap=0.12)),
        ('Left superficial fibular nerve', 'Left common fibular nerve', [0.1, 0.09, 0.08, 0.072], [(12.45, 38.1, -4.55), (12.3, 36.5, -3.7), (12.05, 34.0, -3.35), (12.05, 31.0, -3.2), (12.12, 28.0, -3.3), (11.95, 21.0, -3.4), (11.1, 14.8, -2.75), (9.95, 10.3, -1.9)]), ('Left superficial fibular nerve', 'own', [0.037, 0.032], [(12.35, 30.0, -4.1), (12.9, 25.5, -4.4), (12.4, 20.5, -4.6)]),
        ('Left medial dorsal cutaneous nerve of foot', 'Left superficial fibular nerve', [0.062, 0.057, 0.05], [(10.0, 10.6, -1.95), (9.3, 8.5, -0.3), (8.6, 7.4, 1.6), (7.8, 6.0, 3.9), (6.95, 4.4, 6.2), (6.45, 3.3, 7.9)], dict(gap=0.15)), ('Left medial dorsal cutaneous nerve of foot', 'own', [0.052, 0.048], [(8.6, 7.4, 1.6), (9.2, 5.7, 3.9), (9.75, 3.9, 6.3)], dict(gap=0.15)),
        ('Left intermediate dorsal cutaneous nerve of foot', 'Left superficial fibular nerve', [0.062, 0.057, 0.05], [(10.0, 10.6, -1.95), (10.0, 8.1, -1.0), (10.35, 6.2, 1.3), (10.85, 4.7, 3.8), (11.15, 3.8, 5.3)], dict(gap=0.15)), ('Left intermediate dorsal cutaneous nerve of foot', 'own', [0.052, 0.048], [(10.4, 6.3, 1.5), (11.5, 4.6, 2.7), (12.4, 3.2, 4.5)], dict(gap=0.15)),
        # down the back of the calf and round the outer ankle
        ('Left medial sural cutaneous nerve', 'Left tibial nerve', [0.063, 0.06], [(7.8, 50.5, -6.2), (7.8, 46.5, -7.6), (7.7, 42.0, -8.8), (7.8, 37.0, -9.6), (8.1, 33.0, -9.7)]), ('Left sural nerve', 'Left medial sural cutaneous nerve', [0.059, 0.056, 0.052, 0.048, 0.04], [(8.1, 33.2, -9.7), (8.7, 27.0, -9.0), (9.4, 20.0, -7.8), (10.0, 13.5, -6.9), (10.3, 8.6, -6.3), (10.7, 5.6, -5.0), (11.3, 4.2, -2.6), (12.4, 3.4, 0.6), (13.2, 2.8, 3.3), (13.9, 2.2, 5.9)], dict(gap=0.18)), ('Left sural communicating branch of common fibular nerve', 'Left common fibular nerve', [0.046, 0.043], [(10.9, 44.8, -6.6), (11.0, 41.0, -8.0), (10.1, 36.5, -9.1), (8.8, 31.0, -9.6), (8.7, 27.5, -9.1)], dict(into='Left sural nerve')),
        # the sole
        ('Left medial plantar nerve', 'Left tibial nerve', [0.12, 0.105, 0.09], [(5.56, 6.05, -4.95), (5.5, 4.6, -4.0), (5.9, 3.7, -2.3), (6.5, 3.0, -0.2), (7.2, 2.5, 1.9), (7.6, 2.1, 3.2)], dict(gap=0.12)), ('Left lateral plantar nerve', 'Left tibial nerve', [0.105, 0.09, 0.079], [(5.56, 6.05, -4.95), (5.7, 4.0, -5.0), (6.9, 2.3, -4.2), (8.5, 1.9, -2.2), (10.0, 1.9, 0.0), (10.9, 1.8, 1.4)], dict(gap=0.12)), ('Left lateral plantar nerve', 'own', [0.043, 0.035], [(10.3, 1.85, 0.5), (10.6, 2.0, 2.2), (9.6, 2.0, 3.4), (8.3, 2.1, 3.6)], dict(gap=0.08)),
    ])
    inner, outer = 'Left medial plantar nerve', 'Left lateral plantar nerve'; sole = lambda k: between(TOE_JOINTS, k, (0, -0.8, 0), 0.8); top = lambda k: between(TOE_JOINTS, k, (0, 0.85, 0), 0.9)
    n = 'Left common plantar digital branches of medial plantar nerve'; m = 'Left proper plantar digital branches of medial plantar nerve'
    for k, bend in ((0, (7.9, 1.75, 4.8)), (1, (8.7, 1.75, 4.6)), (2, (9.4, 1.75, 4.2))): t.draw(n, inner, [0.062, 0.054], [(7.4, 2.3, 2.5), bend, sole(k)], gap=0.08)
    t.draw(m, inner, [0.062, 0.054, 0.043], [(7.0, 2.65, 1.3), (6.1, 1.7, 4.5), (5.9, 1.2, 7.0), *toe(0, -1, 1)], gap=0.06)
    for k, sign, f in ((0, 1, 0), (0, -1, 1), (1, 1, 1), (1, -1, 2), (2, 1, 2), (2, -1, 3)): t.draw(m, n, [0.046, 0.042, 0.04], [sole(k), *toe(f, sign, 1)], gap=0.03)
    n = 'Left common plantar digital branches of lateral plantar nerve'; m = 'Left proper plantar digital branches of lateral plantar nerve'
    t.draw(n, outer, [0.062, 0.054], [(10.7, 1.8, 1.1), (11.6, 1.35, 3.0), sole(3)], gap=0.08); t.draw(m, n, [0.046, 0.042, 0.04], [sole(3), *toe(3, 1, 1)], gap=0.03); t.draw(m, n, [0.046, 0.042, 0.04], [sole(3), *toe(4, -1, 1)], gap=0.03); t.draw(m, outer, [0.054, 0.046, 0.04], [(10.8, 1.8, 1.2), (12.3, 1.1, 3.0), (13.7, 0.95, 5.0), *toe(4, 1, 1)], gap=0.05)
    # the top of the foot
    n = 'Left dorsal digital branches of deep fibular nerve'; t.draw(n, 'Left deep fibular nerve', [0.054, 0.05], [(8.15, 4.5, 5.7), (8.2, 3.6, 7.2), top(0)]); t.draw(n, 'own', [0.042, 0.04], [top(0), *toe(0, 1, -1)], gap=0.03); t.draw(n, 'own', [0.042, 0.04], [top(0), *toe(1, -1, -1, 3)], gap=0.03)
    n, one, two = 'Left dorsal digital branches of superficial fibular nerve', 'Left medial dorsal cutaneous nerve of foot', 'Left intermediate dorsal cutaneous nerve of foot'
    t.draw(n, one, [0.046, 0.043, 0.04], [(6.6, 3.35, 7.8), (6.65, 2.6, 9.2), *toe(0, -1, -1)], gap=0.05)
    for k, stem, place in ((1, one, (9.7, 4.3, 6.4)), (2, two, (11.15, 4.25, 5.4)), (3, two, (12.5, 3.65, 4.6))):
        t.draw(n, stem, [0.047, 0.044], [place, top(k)], gap=0.06); t.draw(n, 'own', [0.042, 0.04], [top(k), *toe(k, 1, -1, 3)], gap=0.03); t.draw(n, 'own', [0.042, 0.04], [top(k), *toe(k + 1, -1, -1, 3)], gap=0.03)


def chiasm(body):
    """half of the crossing of the two optic nerves, under the front of the brain's floor"""
    cross = join(ellipsoid((0, 161.06, 1.98), (0.42, 0.16, 0.24)), sweep([(0, 161.06, 1.98), (0.5, 160.98, 2.0)], 0.22, 0.19), sweep([(0, 161.06, 1.95), (0.55, 161.03, 1.65)], 0.2, 0.17), k=0.12)
    under = [body.parts[n]['shape'] for n in body.present(('Hypothalamus',))]; return fit(cross.join(cross.mirror(), k=0.05), under, 0.01).keep(half((0.004, 0, 0), (-1, 0, 0)))


# the pudendal nerve's last branch, from under the pubic arch along the top of the penis or of the clitoris
DORSAL_HIS = [(0.9, 82.88, 2.8), (0.66, 82.97, 4.2), (0.66, 82.7, 6.15), (0.66, 81.45, 7.95), (0.66, 79.55, 9.2), (0.62, 78.2, 9.75)]
DORSAL_HERS = [(0.75, 82.55, 3.0), (0.32, 82.46, 3.6), (0.24, 82.12, 4.14), (0.22, 81.6, 4.5), (0.2, 81.0, 4.62)]
LINES = {}          # name -> its branches as (line, radius), for modules after this one
def add(body):
    for place in [GANGLION['C2'], *[GANGLION[f'L{k}'] for k in range(1, 6)], *[LEAVE[name] for name in NUMBERS]]:        # the ganglia that lie freely and the places where the nerves come out, moved clear of the bone round them
        near = [b for b in body.bones.values() if outside(place[None], b.lo, b.hi)[0] < 0.4]
        for _ in range(12):
            for b in near: place += slope(b, place[None])[0] * min(0.06, max(0, 0.24 - b.f(place[None])[0]))
    t = Trees(body); cranial(t); long_neck_nerves(t); spinal(t); arm(t); leg(t)
    solid = {name: (shape, voxel) for name, shape, voxel in t.finish()}; LINES.update(t.lines)
    solid['Left optic chiasm'] = (chiasm(body), 0.04); shape, voxel = solid['Short ciliary nerve']; solid['Short ciliary nerve'] = (shape.join(shape.mirror()), voxel)
    trunk, voxel = solid.pop('Left pudendal nerve'); end = LINES['Left pudendal nerve'][0][0][[-8, -1]]
    ends = [line_field(line, numpy.full(len(line), 0.037)) for line in (curve([*end, *points], step=0.06)[0] for points in (DORSAL_HIS, DORSAL_HERS))]
    body.in_each('Left pudendal nerve', *[cluster([trunk, branch], 0.02) for branch in ends], 'nerves', GROUP, voxel=voxel)
    single = {'Left vagus nerve', 'Right vagus nerve', 'Left phrenic nerve', 'Right phrenic nerve', 'Short ciliary nerve', 'Oesophageal plexus and vagal trunk'}          # each side has its own way, or it lies across the middle
    for name, (shape, voxel) in solid.items(): body.add(name, shape, 'nerves', GROUP, voxel=voxel, paired=False if name in single else None)
