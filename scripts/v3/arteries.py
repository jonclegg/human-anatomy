# The arteries, as one tree: every vessel is a line of points with its half-width along the way, and springs from the vessel named as its parent, whose middle line it starts on.
# (The aorta's first part, the pulmonary arteries at the heart and the coronary arteries are in heart.py.)
# Exported for the veins, the nerves and the lymph nodes: Vessels (the tool that draws a tree), LINES (name -> its lines as laid, [(points, half-widths)]), beside, digits, between_rays.
# Laying a line clear of the bones, organs and muscles is slow, so the laid lines are kept in vessel_lines.npz and used again as long as the plan of a vessel stays the same.
# After a change to the bones, organs or muscles lay them all again, for the veins and lymph nodes too: python scripts/v3/arteries.py again [how many processes, else 10]   (without `again`: only those whose plan changed)
import hashlib, importlib, os, re, sys, time
from multiprocessing import get_context
import numpy
from scipy import ndimage
from scipy.spatial import cKDTree
from shapes import *
from shapes import _near, _smooth_min
import heart, chest, skull, brain, trunkbones, armbones, legbones

KEPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vessel_lines.npz')
kept, used = dict(numpy.load(KEPT)) if os.path.exists(KEPT) else {}, set()
LINES = {}      # name -> [(points, half-widths)], filled as the vessels are laid
FINEST = 0.026  # no voxel smaller than this


# ---- one solid from many lines
def bundle(strands, k=0.0, flat=None):
    """The lines of a vessel and its branches as one solid. strands: [(points, half-widths)], close together; k: how softly a branch runs into its stem
    flat: (a direction, a share): the vessel is this much thinner that way, as a slack vein is"""
    pieces = [(line, r, cKDTree(line), line.min(0) - r.max() - 0.01, line.max(0) + r.max() + 0.01) for line, r in strands]; low, high = numpy.min([q[3] for q in pieces], 0), numpy.max([q[4] for q in pieces], 0)
    way, share = (unit(flat[0]), flat[1]) if flat else (None, 1.0)
    def one(p, line, r, finder):
        i = finder.query(p)[1]; best = None
        for j in (numpy.maximum(i - 1, 0), numpy.minimum(i, len(line) - 2)):          # the two stretches that meet at the nearest point
            a, ab = line[j], line[j + 1] - line[j]; t = numpy.clip(((p - a) * ab).sum(1) / numpy.maximum((ab * ab).sum(1), 1e-12), 0, 1); off = p - a - t[:, None] * ab
            if flat: off = off + ((off @ way) * (1 / share - 1))[:, None] * way
            d = (numpy.linalg.norm(off, axis=1) - r[j] - t * (r[j + 1] - r[j])) * share; best = d if best is None else numpy.minimum(best, d)
        return best
    def f(p):
        out = None
        for line, r, finder, lo, hi in pieces:
            d = outside(p, lo, hi); close = d < 0.5
            if close.any(): d[close] = numpy.maximum(one(p[close], line, r, finder), numpy.where(d[close] > 0, d[close] * share, -FAR))
            out = d if out is None else _smooth_min(out, d, k)
        return out
    return Shape(f, low, high)
def strand(points, radii, at=None):
    """a smooth line and its half-width at each of its samples"""
    points = numpy.asarray(points, float); radii = numpy.atleast_1d(numpy.asarray(radii, float)); step = float(numpy.clip(radii.min() * 0.8, 0.05, 0.25)); line, share, _ = curve(points, step=step)
    return line, spread(radii, at if at is not None else stations(points) if len(radii) == len(points) else None, share)
def inside(name, low, high, r):
    """a thin line along the middle of a vessel between two heights: hidden in it, it makes one piece of the branches of one name"""
    line = LINES[name][0][0]; line = line[(line[:, 1] > low) & (line[:, 1] < high)]; return numpy.vstack([line[:-1:6], line[-1:]]), r, dict(clear=False, free=True)
def snaking(points, amount, length, seed=0):
    """a winding vessel: this far to and fro, one wave in about this many cm"""
    line, share, way = curve(points, step=0.1); long = 0.1 * len(line); chance = numpy.random.default_rng(seed); a = unit(chance.normal(size=3)); one = numpy.cross(way, a); one /= numpy.maximum(numpy.linalg.norm(one, axis=1, keepdims=True), 1e-9); two = numpy.cross(way, one)
    turn = share[:, None] * long / length * 2 * numpy.pi; hush = numpy.clip(numpy.minimum(share, 1 - share) * long / length * 1.5, 0, 1)[:, None]
    return (line + amount * hush * (one * numpy.sin(turn + chance.uniform(0, 6)) + two * numpy.sin(turn * 0.63 + chance.uniform(0, 6))))[::max(1, int(length / 0.8))]


# ---- lines beside others
def mirrored(points): return [vec(p) * (-1, 1, 1) for p in points]
def shifted(points, by): return [vec(p) + by for p in points]
def beside(points, out, up=(0, 1, 0), turn=0.0):
    """the line this far beside another; turn: the side, in degrees round it from `up`"""
    points = numpy.asarray(points, float); way = numpy.gradient(points, axis=0) if len(points) > 2 else numpy.repeat(points[-1:] - points[:1], len(points), 0); way /= numpy.maximum(numpy.linalg.norm(way, axis=1, keepdims=True), 1e-9)
    u = vec(up) - (way @ vec(up))[:, None] * way; u /= numpy.maximum(numpy.linalg.norm(u, axis=1, keepdims=True), 1e-6); v = numpy.cross(way, u); t = numpy.radians(turn); return points + numpy.broadcast_to(numpy.asarray(out, float), (len(points),))[:, None] * (u * numpy.cos(t) + v * numpy.sin(t))
def digits(joints, widths, backs, side, face, reach=1.0, deep=0.75):
    """The lines along a finger or toe. joints: its joints from knuckle to tip; side: -1 or 1 across; face: 1 on the back, -1 on the pad; reach: how much of its length"""
    joints = numpy.asarray(joints, float); line, share, way = curve(joints, count=24); back = numpy.asarray(backs, float) - (way @ vec(backs))[:, None] * way; back /= numpy.linalg.norm(back, axis=1, keepdims=True); across = numpy.cross(back, way); w = numpy.interp(share, numpy.linspace(0, 1, len(widths)), widths)[:, None]
    out = line + across * side * (w + 0.06) * 0.8 + back * face * w * deep; keep = share <= reach; pull = 1 - 0.45 * numpy.clip((share - 0.8) / 0.2, 0, 1)[:, None]          # the two sides draw together at the tip
    out = line + (out - line) * pull; return out[keep][1::3]
def between_rays(a, b, shares, off):
    """points in the gap between two long bones of the hand or foot (base, head, ...), at these shares of their length, shifted by off"""
    a0, a1, b0, b1 = (vec(v) for v in (a[0], a[1], b[0], b[1])); return [((a0 + (a1 - a0) * t) + (b0 + (b1 - b0) * t)) / 2 + vec(off) for t in shares]


# ---- laying a vessel among what is round it
ROUND = numpy.cos(numpy.arange(12) * numpy.pi / 6), numpy.sin(numpy.arange(12) * numpy.pi / 6)
def ease(line, r, obstacles, fixed=(), gap=0.03, rounds=16):
    """like shapes.route, but the shift is spread along the vessel, the farther the wider it is: a wide vessel bends round a thing in one sweep and does not buckle"""
    first = line.copy(); long = numpy.r_[0, numpy.cumsum(numpy.linalg.norm(numpy.diff(line, axis=0), axis=1))]; spread_ = float(numpy.clip(1.1 * r, 0.1, 0.45)); sigma = spread_ / max(long[-1] / (len(line) - 1), 1e-6); shift = numpy.zeros_like(line); held = numpy.ones(len(line))
    if 0 in fixed: held = numpy.minimum(held, long / (3 * spread_))
    if -1 in fixed: held = numpy.minimum(held, (long[-1] - long) / (3 * spread_))
    near = [o for o in obstacles if (o.lo - r - gap <= line.max(0) + 0.3).all() and (o.hi + r + gap >= line.min(0) - 0.3).all()]
    for turn in range(rounds):
        most = 0.0
        for o in near:
            d = _near(o, line, r + 0.6); bad = numpy.flatnonzero(d < r + gap)
            if not len(bad): continue
            if r < 0.18: push = numpy.minimum(r + gap - d[bad], 0.4)[:, None] * slope(o, line[bad])
            else:          # many shapes' fields read too near from afar: ask at the wall of a wide vessel itself, all round it
                way = numpy.gradient(line, axis=0)[bad]; way /= numpy.maximum(numpy.linalg.norm(way, axis=1, keepdims=True), 1e-9); one = numpy.cross(way, numpy.where(numpy.abs(way[:, 1:2]) < 0.8, vec(0, 1, 0), vec(1, 0, 0))); one /= numpy.linalg.norm(one, axis=1, keepdims=True); two = numpy.cross(way, one)
                out = one[:, None] * ROUND[0][None, :, None] + two[:, None] * ROUND[1][None, :, None]; deep = numpy.maximum(-o.f((line[bad][:, None] + out * (r + gap)).reshape(-1, 3)).reshape(len(bad), -1), 0); push = -(out * deep[:, :, None]).sum(1); far = numpy.linalg.norm(push, axis=1, keepdims=True); push *= numpy.minimum(deep.max(1, keepdims=True), 0.4) / numpy.maximum(far, 1e-9)
            shift[bad] += push; most = max(most, float((numpy.linalg.norm(push, axis=1) * held[bad]).max()))
        shift = ndimage.gaussian_filter1d(shift, sigma, axis=0, mode='nearest') * held[:, None]; line = first + shift
        if most < 0.02: break
    if turn: shift = ndimage.gaussian_filter1d(shift, sigma * float(numpy.clip(3 * r, 0.15, 1.5)) / spread_, axis=0, mode='nearest') * held[:, None]          # where there is no room at all: smooth rather than clear
    return first + shift
class Vessels:
    """Draws vessels one after another, each from a parent already drawn (or from a line put in with `line`)."""
    # for laying many at once (see lay_all): the work put off, by key; the (name, number) of the lines that are still a guess; every line drawn and what it should be clear of
    later, guessed, drawn = None, set(), []

    def __init__(self, body, group, clear):
        """clear: a pattern: the organs a vessel has to go round"""
        self.body, self.group = body, group; self.bones = list(body.bones.values()); self.organs = [p['shape'] for p in body.parts.values() if p['layer'] == 'organs' and p['only'] is None and re.search(clear, p['name'])]
        self.muscles = [p['shape'] for p in body.parts.values() if p['layer'] == 'muscles' and not re.search('raphe|fascia|sheath|Diaphragm|alba|[Pp]latysma', p['name'])]; self.apart = False; self.unsure, self.beside, self.boxes = False, None, {}          # apart: keep clear of the vessels drawn before

    def touching(self, points, r):
        """the bones a wide vessel would run into"""
        line = curve(points, count=60)[0]; return [b for b in self.bones if (b.lo - r <= line.max(0)).all() and (b.hi + r >= line.min(0)).all() and (_near(b, line, r) < r + 0.05).any()]
    def line(self, name, points, radii): LINES[name] = [strand(points, radii)]
    def start(self, parent, toward):
        """the place on the parent's middle line nearest to a point, and the parent's half-width there"""
        best = None
        for k, (line, r) in enumerate(LINES[parent]):
            far = numpy.linalg.norm(line - vec(toward), axis=1); i = int(far.argmin())
            if best is None or far[i] < best[0]: best = far[i], line[i], r[i]; self.unsure = (parent, k) in self.guessed
        return best[1], best[2]

    def settle(self, line, r, reach=1.2):
        """into the clefts between the muscles: pushed out of each it would run through, and held near its place"""
        near = [m for m in self.muscles if (m.lo - 0.1 <= line.max(0)).all() and (m.hi + 0.1 >= line.min(0)).all()]; first = line.copy(); spacing = numpy.linalg.norm(numpy.diff(line, axis=0), axis=1).mean(); sigma = 0.35 / max(spacing, 1e-6)
        for _ in range(9):
            push = numpy.zeros_like(line)
            for m in near:
                bad = numpy.flatnonzero(((line > m.lo - r) & (line < m.hi + r)).all(1))
                if not len(bad): continue
                d = m.f(line[bad]); deep = d < r * 0.9
                if deep.any(): push[bad[deep]] += slope(m, line[bad[deep]]) * numpy.minimum(r * 0.9 - d[deep], 0.2)[:, None]
            if not push.any(): break
            move = line + push - first; far = numpy.linalg.norm(move, axis=1, keepdims=True); move *= numpy.minimum(1, reach / numpy.maximum(far, 1e-9))
            move = ndimage.gaussian_filter1d(move, sigma, axis=0, mode='nearest') * numpy.minimum(1, numpy.arange(len(line)) * spacing / 0.8)[:, None]; line = first + move
        return line

    def around(self, line, r, but):
        """the vessels already drawn near a line, as one obstacle; but: names to leave out"""
        low, high = line.min(0) - r - 0.8, line.max(0) + r + 0.8; at, wide = [], []; near, far = low.tolist(), high.tolist()
        for name, strands in LINES.items():
            if name in but: continue
            for k, (other, thick) in enumerate(strands):
                if id(other) not in self.boxes: self.boxes[id(other)] = other, *other.min(0).tolist(), *other.max(0).tolist()          # (the line is kept with its box, so its id stays its own)
                _, x, y, z, right, top, front = self.boxes[id(other)]
                if x > far[0] or y > far[1] or z > far[2] or right < near[0] or top < near[1] or front < near[2]: continue
                close = ((other > low) & (other < high)).all(1)
                if close.any(): at.append(other[close]); wide.append(thick[close]); self.unsure |= (name, k) in self.guessed
        if not at: return None
        at, wide = numpy.concatenate(at), numpy.concatenate(wide); finder = cKDTree(at); many = min(6, len(at))
        def f(p): far, i = finder.query(p, k=many); return (far - wide[i]).reshape(len(p), -1).min(1)
        return Shape(f, at.min(0) - wide.max(), at.max(0) + wide.max()), numpy.round(at, 2).tobytes() + numpy.round(wide, 3).tobytes()

    def lay(self, points, r, clear=True, muscles=True, organs=True, fixed=(0,), over=None, apart=None):
        """the line moved clear of the bones, the organs and, as far as it can, the muscles
        over: instead, this far outside the muscles and bones, as the veins under the skin. apart: also clear of every vessel drawn before but those named"""
        points = numpy.asarray(points, float); others = self.around(points, r, apart) if apart is not None else None; self.beside = others and others[0]
        if not clear and others is None: return points
        plan = (numpy.round(points, 2).tolist(), round(r, 3), muscles, organs, tuple(fixed)) + ((over, clear, others and hashlib.md5(others[1]).hexdigest()),) * (over is not None or others is not None)
        key = hashlib.md5(repr(plan).encode()).hexdigest()[:12]; used.add(key)
        def work():
            hard = [others[0]] if others else []; return self.outward(points, over, hard, r) if over is not None else self._lay(points, r, muscles, organs, fixed, hard) if clear else ease(curve(points, count=max(12, 4 * len(points)))[0], r, hard, fixed)
        return self.laid(key, work, lambda: curve(points, count=max(12, 4 * len(points)))[0], 0.01 * len(points))
    def laid(self, key, work, guess, effort):
        """the line kept under this key, worked out now if there is none; while many are laid at once it is put off, and a guess stands in for it"""
        if key not in kept and self.later is not None:
            if not self.unsure: self.later[key] = work, effort
            self.unsure = True; return guess()
        if key not in kept: kept[key] = numpy.round(work() * 100).astype(numpy.int16)
        return kept[key] / 100.0
    def outward(self, points, over, hard, r):
        """a line held this far outside everything firm under the skin"""
        line = curve(points, count=max(12, 4 * len(points)))[0]; near = [m for m in self.bones + self.muscles if (m.lo - 2 <= line.max(0)).all() and (m.hi + 2 >= line.min(0)).all()]
        for turn in range(10):
            d = numpy.full(len(line), 9.0); which = numpy.full(len(line), -1)
            for k, m in enumerate(near):
                own = _near(m, line, over + 1.0); closer = own < d; d[closer] = own[closer]; which[closer] = k
            step = numpy.zeros_like(line)
            for k in set(which) - {-1}: mine = which == k; step[mine] = slope(near[k], line[mine]) * numpy.clip(over - d[mine], -0.35, 0.6)[:, None]
            step[0] = 0; line = line + step
            for _ in range(5 if turn < 9 else 2): line[1:-1] = 0.5 * line[1:-1] + 0.25 * (line[:-2] + line[2:])
        return ease(line, r, hard, (0,)) if hard else line
    def _lay(self, points, r, muscles, organs, fixed, others=()):
        hard = self.bones + (self.organs if organs else []) + list(others); line = curve(points, count=max(12, 4 * len(points)))[0]
        if muscles and self.muscles: line = self.settle(line, r)
        return ease(line, r, hard, fixed)

    def add(self, name, parent, points, radii, twigs=(), k=None, flat=None, paired=None, only=None, voxel=None, own=True, snake=None, beside_of=(), **how):
        """parent: the vessel it springs from (None: it starts at its first point). radii: half-widths, one a point or a few along it
        twigs: more lines of the same vessel, (points, half-widths) from the nearest place on it, or (points, half-widths, another vessel); a last item {...} lays that one its own way
        snake: (how far, wave length) of a winding vessel; how: clear, muscles, organs, fixed, over (see lay); beside_of: vessels it may touch; free: it may touch any"""
        made = []
        for n, (line, thick, *source) in enumerate([(points, radii), *twigs]):
            own_way = {**how, **(source.pop() if source and isinstance(source[-1], dict) else {})}; source = source[0] if source else parent if n == 0 else None; line = [vec(p) for p in line]; thick = numpy.atleast_1d(numpy.asarray(thick, float)); at = stations(line) if len(thick) == len(line) and len(line) > 1 else None
            if n and not source: LINES[name] = made; source = name
            self.unsure, self.beside = False, None
            if source:
                begin, wide = self.start(source, line[0])
                if numpy.linalg.norm(begin - line[0]) < max(wide * 1.2, 0.08): line[0] = begin          # its first point already lies in the parent
                else: line = [begin, *line]
                if at is not None: grown = stations(line); at = grown[-len(at):]; at[0] = 0
            if snake: line = snaking(line, *snake, seed=n + len(name))
            if not own_way.pop('free', False) and self.apart: own_way['apart'] = tuple(sorted({name, parent, source, *beside_of} - {None}))
            laid = self.lay(line, float(thick.max()), **({**own_way, 'fixed': (0,)} if source else own_way)); made.append(strand(laid, thick, at))
            if self.unsure: self.guessed.add((name, n))
            self.drawn.append((name, *made[-1], (self.bones if own_way.get('clear', True) else []) + (self.organs if own_way.get('clear', True) and own_way.get('organs', True) and own_way.get('over') is None else []), self.beside))
        LINES[name] = made; thinnest, typical = min(r.min() for _, r in made), numpy.median(numpy.concatenate([r for _, r in made]))
        voxel = voxel or max(FINEST, min(typical / 1.85, thinnest / 1.05)); shape = bundle(made, thinnest * 0.6 if k is None else k, flat)
        if own:
            self.body.add(name, shape, 'vessels', self.group, voxel=voxel, paired=paired, only=only, smooth=3); twin = re.sub('Left', 'Right', re.sub('left', 'right', name))
            if twin != name and paired is not False: LINES[twin] = [(line * (-1, 1, 1), r) for line, r in made]; self.guessed |= {(twin, k) for k in range(len(made)) if (name, k) in self.guessed}
        return shape


CLEAR = r'^(Trachea|Oesophagus|Stomach|Duodenum|Pancreas|Left kidney|Right kidney|Spleen|Thyroid gland|Urinary bladder|Rectum|Sigmoid colon|Descending colon|Ascending colon|Transverse colon|Caecum|Appendix|Thyroid cartilage|Cricoid cartilage|(Left|Right) (main|superior lobar|inferior lobar) bronchus|Prostate|(Left|Right) testis|Corpus cavernosum.*|Glans penis|(Proximal|Middle|Distal) part of (jejunum|ileum))$'


# ---- the trunk of the tree
THORACIC_AORTA = [heart.AORTA_ARCH[-1], (2.2, 133.6, -3.8), (2.2, 131.0, -3.72), (2.0, 128, -3.3), (1.55, 124.6, -2.4), (0.87, 121.0, -0.82)]
ABDOMINAL_AORTA = [(0.87, 121.0, -0.82), (0.9, 117, 0.72), (0.85, 112, 1.9), (0.8, 107, 2.72), (0.74, 103.3, 3.02)]
def aorta(body, a):
    even = lambda line: line[numpy.linspace(0, len(line) - 1, 7).round().astype(int)]; clear = lambda points, r: even(a.lay(points, r, muscles=False, organs=False, fixed=(0, -1))); thoracic, abdominal = clear(THORACIC_AORTA, 1.08), ABDOMINAL_AORTA          # just in front of the spine
    first, last = unit(vec(heart.AORTA_ARCH[-1]) - heart.AORTA_ARCH[-2]), unit(vec(-0.12, -1, 0.42)); outer, way = heart.hollow(thoracic, numpy.linspace(1.1, 1.02, len(thoracic)), first=first, last=last)
    bones = a.touching(thoracic, 1.1); body.add('Descending thoracic aorta', fit(outer.cut(way), bones, 0.02), 'vessels', a.group, voxel=0.07, paired=False); LINES['Descending thoracic aorta'] = [strand(thoracic, [1.1, 1.0])]
    outer, way = heart.hollow(abdominal, numpy.linspace(1.02, 0.86, len(abdominal)), first=last, last=(-0.15, -1, -0.1)); foot = ball((0.72, 103.35, 3.0), 0.86); inside = way.keep(half((0, 104.2, 0), (0, -1, 0)))
    body.add('Abdominal aorta', fit(outer.keep(half((0, 103.4, 0), (0, -1, 0))).join(foot).cut(inside), a.touching(abdominal, 1.02), 0.02), 'vessels', a.group, voxel=0.07, paired=False); LINES['Abdominal aorta'] = [strand(abdominal, [1.0, 0.86])]

def great_vessels(a):
    for name, points, r in (('Arch of aorta', heart.AORTA_ARCH, 1.1), ('Left pulmonary artery', heart.LEFT_PULMONARY_ARTERY, 0.8), ('Right pulmonary artery', heart.RIGHT_PULMONARY_ARTERY, 0.8)): a.line(name, points, [r, r])


# ---- the neck, and the way out to the arms
def neck(a):
    one = dict(paired=False, muscles=False)
    a.add('Brachiocephalic trunk', 'Arch of aorta', [(0.95, 138.4, 1.4), (0.35, 139.75, 1.75), (-0.7, 140.75, 1.5), (-1.55, 141.4, 1.05)], [0.62, 0.6, 0.57, 0.55], **one)
    a.add('Left common carotid artery', 'Arch of aorta', [(1.5, 138.5, 0.35), (1.65, 139.9, 0.25), (2.2, 142, 0.1), (2.75, 144.2, 0.1), (3.15, 146.5, -0.1), (3.2, 148.7, 0.0)], [0.4, 0.38, 0.36, 0.36, 0.36, 0.43], **one)
    a.add('Right common carotid artery', 'Brachiocephalic trunk', [(-1.65, 141.5, 1.0), (-2.2, 142.7, 0.7), (-2.8, 144.4, 0.2), (-3.15, 146.5, -0.1), (-3.2, 148.7, 0.0)], [0.4, 0.38, 0.36, 0.36, 0.43], **one)
    over_rib = [(4.3, 142.5, -0.2), (5.7, 142.3, 0.05), (6.8, 141.75, -0.2), (7.6, 141.2, -0.45), (8.4, 140.6, -0.65)]
    a.add('Left subclavian artery', 'Arch of aorta', [(1.85, 138.4, -0.95), (2.1, 140.0, -0.95), (3.0, 141.8, -0.6), *over_rib], [0.5, 0.48, 0.45, 0.43, 0.42, 0.41, 0.4, 0.4], **one)
    a.add('Right subclavian artery', 'Brachiocephalic trunk', [(-1.65, 141.45, 0.9), (-2.8, 141.95, 0.5), *mirrored(over_rib)], [0.46, 0.45, 0.43, 0.42, 0.41, 0.4, 0.4], **one)
    a.add('Left thyrocervical trunk', 'Left subclavian artery', [(4.1, 142.5, -0.15), (4.1, 143.2, 0.05), (4.05, 143.6, 0.05)], [0.17, 0.15, 0.14])
    a.add('Left inferior thyroid artery', 'Left thyrocervical trunk', [(4.05, 143.6, 0.05), (4.05, 145.0, 0.0), (3.7, 145.9, -0.45), (3.0, 146.05, -0.7), (2.45, 146.4, -0.4)], [0.11, 0.1, 0.1, 0.09, 0.07], [([(2.95, 146.05, -0.7), (2.7, 146.9, -0.55), (2.6, 147.6, -0.2)], 0.06)])
    a.add('Left transverse cervical artery', 'Left thyrocervical trunk', [(4.1, 143.3, 0.05), (4.8, 143.75, 0.65), (5.8, 144.0, -0.2), (6.4, 144.0, -1.9)], [0.13, 0.12, 0.12, 0.11])
    a.add('Left superficial branch of transverse cervical artery', 'Left transverse cervical artery', [(6.4, 144.0, -1.9), (6.7, 143.6, -4.0), (6.7, 141.8, -7.0), (6.3, 138.5, -9.5), (5.6, 134, -10.6), (5.2, 129.2, -10.6)], [0.1, 0.09, 0.08, 0.06], [([(6.8, 142.8, -5.4), (7.7, 142.6, -6.5), (8.6, 142.0, -7.0)], [0.07, 0.055])])
    a.add('Left deep branch of transverse cervical artery', 'Left transverse cervical artery', [(6.3, 144.0, -1.7), (7.3, 143.0, -4.6), (7.8, 141.3, -7.0), (6.5, 139.2, -8.6), (5.7, 136.0, -9.7), (5.8, 132.0, -10.4), (6.8, 128.2, -10.8), (7.9, 125.9, -10.4)], [0.1, 0.1, 0.09, 0.09, 0.08, 0.08, 0.07, 0.06])
    a.add('Left suprascapular artery', 'Left thyrocervical trunk', [(4.1, 143.1, 0.1), (5.4, 142.9, 0.75), (7.7, 142.2, -1.3), (9.6, 141.0, -3.7), (10.95, 140.2, -4.75), (11.7, 139.6, -6.3), (13.0, 138.8, -7.1), (13.6, 137.7, -7.2), (12.7, 136.4, -7.8), (11.3, 135.6, -8.8)], [0.13, 0.13, 0.12, 0.12, 0.11, 0.1, 0.1, 0.09, 0.08, 0.06], [([(11.8, 139.6, -6.4), (10.5, 139.2, -7.7), (9.4, 138.9, -8.8)], [0.07, 0.055])])
    a.add('Left costocervical trunk', 'Left subclavian artery', [(4.6, 142.45, -0.2), (4.65, 142.75, -0.9), (4.6, 142.75, -1.5)], [0.13, 0.12, 0.11])
    a.add('Left deep cervical artery', 'Left costocervical trunk', [(4.6, 142.75, -1.5), (4.0, 143.6, -2.6), (3.1, 144.75, -4.1), (2.6, 146.3, -4.7), (2.5, 148.2, -4.4), (2.4, 150.2, -4.3)], [0.09, 0.09, 0.08, 0.07, 0.06, 0.05])
    a.add('Left supreme intercostal artery', 'Left costocervical trunk', [(4.6, 142.75, -1.4), (4.1, 142.6, -2.2), (3.4, 141.9, -3.0), (3.1, 140.9, -3.6)], [0.1, 0.09, 0.08, 0.075])
    vertebral = [(3.45, 142.4, -0.4), (3.1, 143.4, -1.0), (2.45, 144.7, -1.55), *trunkbones.FORAMINA[:5], (2.55, 152.65, -1.35), trunkbones.ATLAS_HOLE, (2.95, 154.65, -1.8), (2.5, 154.85, -2.6), (1.6, 154.75, -2.95), (1.15, 155.2, -2.75), (1.0, 156.2, -1.75), (0.75, 156.95, -0.85), (0.35, 157.5, -0.42), (0.0, 157.85, -0.2)]
    a.add('Left vertebral artery', 'Left subclavian artery', vertebral, [0.19, 0.18, 0.17, 0.16], clear=False)
    a.add('Left external carotid artery', 'Left common carotid artery', [(3.2, 148.7, 0), (3.2, 149.6, 0.4), (3.4, 151, 0.5), (3.85, 152.5, 0.25), (4.3, 154, 0.05), (4.5, 155.2, 0.05), (4.55, 156, 0.05)], [0.27, 0.27, 0.25, 0.23, 0.22, 0.2, 0.19])
    canal = skull.CAROTID_CANAL
    a.add('Left internal carotid artery', 'Left common carotid artery', [(3.25, 148.6, -0.05), (3.35, 149.7, -0.35), (3.1, 151.5, -0.45), (2.85, 153.6, -0.4), canal[0], canal[1], canal[2], canal[3], (1.15, 159.15, 1.05), (1.0, 159.65, 1.75), (1.0, 159.95, 2.4), (1.1, 160.35, 2.5), (1.25, 160.6, 2.1), (1.3, 160.75, 1.85)], [0.38, 0.32, 0.26, 0.25, 0.25, 0.24, 0.24, 0.23, 0.22, 0.21, 0.2, 0.19, 0.18, 0.18], clear=False)


# ---- the head
def head(a):
    bare = dict(clear=False); scalp = skull.VAULT; over = lambda points, height: heart.lay(points, scalp, height, rounds=8)[::4]
    a.add('Left maxillary artery', 'Left external carotid artery', [(4.5, 155.5, 0.1), (4.25, 156.0, 0.35), (3.7, 156.1, 1.0), (3.1, 156.1, 1.9), (2.8, 156.6, 3.0), (2.3, 157.35, 3.95)], [0.17, 0.16, 0.15, 0.14, 0.13, 0.11], muscles=False)
    inner = lambda points: [p for p in heart.lay(points, skull.CRANIAL_CAVITY, -0.09, rounds=10, free=1)[::4]]      # on the inside of the skull
    trunk = inner([(2.95, 159.3, 0.75), (4.2, 159.5, 1.3), (5.3, 160.2, 1.5), (5.9, 161.2, 1.3)])
    a.add('Left middle meningeal artery', 'Left maxillary artery', [(3.35, 156.1, 1.2), (3.0, 156.6, 0.85), (2.95, 158.2, 0.78), *trunk], [0.085, 0.08, 0.08, 0.07], [
        (inner([trunk[-1], (6.2, 162.6, 2.2), (6.0, 164.8, 2.6), (5.0, 167.2, 2.2), (3.4, 169.0, 1.6)]), [0.065, 0.045]), (inner([trunk[-3], (6.6, 161.0, -0.6), (6.8, 162.4, -2.8), (6.4, 164.4, -4.8), (5.4, 166.2, -6.2)]), [0.065, 0.045]),
        (inner([(6.1, 164.0, 2.5), (6.2, 165.6, 0.8), (5.4, 167.6, -0.2)]), [0.05, 0.04])], **bare)
    a.add('Left accessory branch of middle meningeal artery', 'Left middle meningeal artery', [(3.05, 156.45, 0.9), (2.6, 156.6, 1.4), (2.38, 157.6, 1.55), (2.35, 159.1, 1.45)], [0.05, 0.045], **bare)
    a.add('Left superficial temporal artery', 'Left external carotid artery', [(4.55, 155.95, 0.05), (5.1, 156.6, 0.1), (5.9, 157.2, 0.2), (6.75, 158.2, 0.45), *over([(7.1, 159.3, 0.5), (7.4, 161.2, 0.1), (7.6, 163.4, -0.9), (7.0, 165.9, -2.2), (5.8, 167.9, -3.4)], 0.42)], [0.17, 0.13, 0.1, 0.06], [(over([(7.5, 163.0, -0.8), (7.2, 164.2, -3.0), (6.4, 165.4, -5.0)], 0.4), [0.07, 0.05])], muscles=False)
    a.add('Left frontal branch of superficial temporal artery', 'Left superficial temporal artery', over([(7.3, 160.8, 0.3), (7.0, 161.9, 2.3), (6.1, 163.0, 4.6), (4.6, 164.0, 7.0), (2.9, 165.0, 8.4), (2.2, 166.6, 8.0)], 0.4), [0.09, 0.08, 0.07, 0.055], [(over([(5.9, 163.1, 5.0), (5.4, 164.9, 5.4), (4.3, 166.6, 5.6)], 0.38), [0.06, 0.05])], muscles=False)
    a.add('Left transverse facial artery', 'Left superficial temporal artery', [(5.6, 157.0, 0.15), (6.25, 156.8, 1.2), (6.45, 156.6, 2.8), (6.0, 156.3, 4.4), (5.0, 156.0, 6.0), (3.9, 155.8, 7.0)], [0.07, 0.065, 0.055, 0.045])
    # the deep face, off the maxillary artery
    a.add('Left inferior alveolar artery', 'Left maxillary artery', [(3.5, 156.0, 1.4), (3.6, 155.2, 2.2), skull.MANDIBULAR_FORAMEN, (3.4, 152.7, 3.9), (2.8, 151.3, 5.2), (2.3, 150.85, 6.4), (1.6, 150.6, 7.2), (0.8, 150.5, 7.6)], [0.07, 0.065, 0.06, 0.05], **bare)
    a.add('Left mental branch of inferior alveolar artery', 'Left inferior alveolar artery', [(2.2, 150.85, 6.6), (2.2, 150.95, 7.2), (1.75, 151.1, 7.9), (1.1, 151.4, 8.5)], [0.05, 0.04], [([(2.2, 150.97, 7.25), (1.95, 151.6, 7.9), (1.5, 152.1, 8.6)], [0.045, 0.04])], **bare)
    a.add('Left mylohyoid branch of inferior alveolar artery', 'Left inferior alveolar artery', [(3.75, 154.7, 2.4), (3.45, 153.7, 2.7), (3.0, 152.5, 3.4), (2.45, 151.5, 4.6), (1.8, 150.8, 5.7)], [0.045, 0.04], muscles=False)
    a.add('Left buccal artery', 'Left maxillary artery', [(2.95, 156.4, 2.5), (3.5, 156.1, 3.6), (3.6, 155.3, 4.8), (3.4, 154.5, 6.2)], [0.05, 0.04])
    a.add('Left anterior deep temporal artery', 'Left maxillary artery', [(2.85, 156.5, 2.8), (3.7, 157.3, 3.4), (4.6, 158.8, 3.7), (5.3, 160.3, 3.4), (5.7, 162.0, 3.0)], [0.065, 0.06, 0.055, 0.045])
    a.add('Left posterior deep temporal artery', 'Left maxillary artery', [(3.2, 156.1, 1.7), (4.3, 157.2, 2.3), (5.1, 158.5, 2.2), (5.8, 160.2, 1.6), (6.3, 162.2, 1.0)], [0.065, 0.06, 0.055, 0.045])
    a.add('Left posterior superior alveolar artery', 'Left maxillary artery', [(2.55, 157.0, 3.6), (2.9, 156.6, 4.3), (3.15, 156.0, 4.8), (3.1, 155.6, 5.3)], [0.05, 0.04], [([(3.0, 156.4, 4.5), (3.2, 156.5, 5.3), (3.2, 156.3, 6.0)], 0.04)])
    a.add('Left infra-orbital artery', 'Left maxillary artery', [(2.4, 157.3, 3.9), (2.5, 157.65, 4.7), (2.55, 157.55, 5.8), (2.4, 157.1, 6.8), (2.3, 156.7, 7.45), (2.35, 156.1, 7.85)], [0.06, 0.055, 0.045], [([(2.3, 156.7, 7.45), (1.9, 156.3, 8.1), (1.7, 155.6, 8.6)], 0.04), ([(2.35, 156.75, 7.5), (2.0, 157.3, 8.0), (1.7, 157.7, 8.4)], 0.04)], **bare)
    a.add('Left descending palatine artery', 'Left maxillary artery', [(2.3, 157.35, 3.95), (1.95, 156.9, 4.2), (1.75, 156.1, 4.4), (1.65, 155.35, 4.6)], [0.055, 0.05], **bare)
    a.add('Left greater palatine artery', 'Left descending palatine artery', [(1.65, 155.35, 4.6), (1.6, 155.15, 5.6), (1.35, 155.1, 6.6), (0.85, 155.05, 7.5), (0.3, 154.95, 8.0)], [0.05, 0.04])
    a.add('Left artery of pterygoid canal', 'Left maxillary artery', [(2.3, 157.4, 3.95), (1.8, 157.75, 3.3), (1.5, 157.75, 2.3), (1.45, 157.7, 1.3)], [0.04, 0.036], **bare)
    a.add('Left posterior lateral nasal branches of sphenopalatine artery', 'Left maxillary artery', [(2.2, 157.45, 4.0), (1.5, 158.0, 4.15), (1.3, 157.8, 5.0), (1.25, 157.5, 6.2), (1.2, 157.3, 7.2)], [0.055, 0.045, 0.036], [([(1.32, 157.8, 4.8), (1.25, 156.7, 5.5), (1.2, 156.1, 6.6)], 0.036), ([(1.35, 157.9, 4.6), (1.2, 158.8, 5.4), (1.1, 159.2, 6.5)], 0.036)], **bare)
    a.add('Left posterior septal branches of sphenopalatine artery', 'Left posterior lateral nasal branches of sphenopalatine artery', [(1.5, 158.0, 4.15), (0.8, 158.35, 4.1), (0.2, 158.0, 4.5), (0.18, 157.2, 5.6), (0.18, 156.2, 7.0), (0.2, 155.4, 7.9)], [0.045, 0.036], [([(0.18, 157.8, 4.8), (0.17, 157.9, 6.2), (0.17, 157.5, 7.4)], 0.036)], **bare)
    a.add('Left ascending pharyngeal artery', 'Left external carotid artery', [(3.2, 149.2, 0.25), (2.75, 150.6, -0.25), (2.35, 152.2, -0.1), (2.15, 153.8, 0.0), (2.05, 155.3, 0.2)], [0.065, 0.06, 0.055, 0.045], [([(2.2, 153.4, 0.0), (2.0, 154.3, 0.9), (1.8, 154.7, 1.8)], 0.04)])
    # the outer face
    a.add('Left facial artery', 'Left external carotid artery', [(3.55, 151.4, 0.45), (3.3, 152.0, 1.5), (3.3, 151.5, 2.8), (3.5, 150.75, 3.9), (3.8, 151.1, 4.7), (4.0, 152.2, 5.2), (3.85, 153.3, 5.9), (3.4, 154.2, 6.8), (2.9, 155.1, 7.6)], [0.14, 0.13, 0.13, 0.12, 0.11, 0.1, 0.1, 0.09, 0.08], snake=(0.05, 1.4), muscles=False)
    a.add('Left submental artery', 'Left facial artery', [(3.45, 150.8, 3.8), (2.8, 150.0, 4.9), (1.9, 149.7, 6.1), (0.8, 149.6, 7.0), (0.25, 149.8, 7.5)], [0.07, 0.06, 0.05, 0.045])
    a.add('Left inferior labial artery', 'Left facial artery', [(3.9, 153.0, 5.7), (3.2, 152.7, 7.0), (2.2, 152.6, 8.2), (1.2, 152.5, 8.95), (0.3, 152.5, 9.2)], [0.065, 0.06, 0.05, 0.045], snake=(0.05, 1.1))
    a.add('Left superior labial artery', 'Left facial artery', [(3.4, 154.2, 6.8), (2.8, 154.3, 7.9), (1.9, 154.4, 8.9), (0.9, 154.4, 9.5), (0.2, 154.4, 9.65)], [0.07, 0.06, 0.05, 0.045], snake=(0.05, 1.1))
    a.add('Left angular artery', 'Left facial artery', [(2.9, 155.1, 7.6), (2.2, 156.3, 8.3), (1.75, 157.4, 8.6), (1.4, 158.7, 8.5), (1.15, 160.0, 8.4), (1.0, 160.9, 8.65)], [0.08, 0.07, 0.06, 0.05], [([(2.3, 156.2, 8.2), (1.7, 156.2, 9.0), (1.0, 156.7, 9.8)], [0.05, 0.04])], snake=(0.04, 1.3), muscles=False)
    a.add('Left occipital artery', 'Left external carotid artery', [(3.8, 152.4, 0.3), (4.0, 153.6, -0.8), (4.45, 154.9, -2.0), (4.8, 155.9, -3.4), *over([(4.6, 157.4, -6.0), (3.9, 159.5, -8.4), (3.3, 162.2, -9.7), (3.5, 165.0, -9.3), (3.9, 167.4, -7.6)], 0.38)], [0.12, 0.11, 0.09, 0.055], [(over([(3.4, 161.6, -9.6), (2.3, 163.6, -10.1), (1.5, 166.0, -9.4)], 0.36), [0.065, 0.05]), (over([(3.8, 159.7, -8.6), (5.0, 161.6, -8.2), (5.4, 163.6, -7.4)], 0.36), [0.06, 0.05])], snake=(0.05, 1.8), muscles=False)


# ---- the eye socket
def orbit(a):
    bare = dict(clear=False); ball_ = skull.EYEBALL; back = ball_ + vec(-0.55, 0.1, -1.12)
    a.add('Left ophthalmic artery', 'Left internal carotid artery', [(1.05, 160.2, 2.5), (1.25, 160.15, 2.95), (1.6, 159.95, 3.4), (2.05, 160.0, 3.9), (1.85, 160.4, 4.5), (1.4, 160.45, 5.2), (1.25, 160.5, 5.9)], [0.085, 0.08, 0.075, 0.07, 0.065, 0.055, 0.045], **bare)
    a.add('Left lacrimal artery', 'Left ophthalmic artery', [(2.05, 160.05, 3.95), (2.7, 160.5, 4.5), (3.6, 160.75, 5.4), (4.4, 160.6, 6.5)], [0.05, 0.036], **bare)
    a.add('Left supra-orbital artery', 'Left ophthalmic artery', [(1.9, 160.35, 4.4), (2.1, 160.8, 5.2), (2.3, 160.95, 6.8), (2.35, 161.1, 8.3), (2.5, 162.2, 8.9), (2.7, 164.4, 8.65)], [0.05, 0.045, 0.036], [([(2.45, 161.9, 8.85), (2.0, 163.0, 9.0), (1.7, 164.5, 8.9)], 0.036)], **bare)
    a.add('Left supratrochlear artery', 'Left ophthalmic artery', [(1.25, 160.5, 5.9), (1.2, 160.65, 7.2), (1.1, 161.0, 8.4), (1.0, 162.2, 9.0), (0.9, 164.2, 8.95)], [0.045, 0.036], **bare)
    a.add('Left anterior ethmoidal artery', 'Left ophthalmic artery', [(1.3, 160.45, 5.7), (0.9, 160.5, 5.95), (0.45, 160.75, 6.3), (0.35, 160.1, 7.1), (0.4, 158.8, 7.9), (0.5, 157.8, 8.5)], [0.045, 0.036], **bare)
    a.add('Left posterior ethmoidal artery', 'Left ophthalmic artery', [(1.75, 160.4, 4.6), (1.2, 160.5, 4.6), (0.6, 160.65, 4.6)], [0.045, 0.036], **bare)
    a.add('Left anterior septal branches of anterior ethmoidal artery', 'Left anterior ethmoidal artery', [(0.38, 160.3, 7.0), (0.2, 159.6, 6.9), (0.17, 158.7, 7.2), (0.17, 157.7, 7.9)], [0.038, 0.034], [([(0.19, 159.4, 6.95), (0.17, 158.5, 6.2), (0.17, 157.6, 6.0)], 0.034)], **bare)
    a.add('Left septal branches of posterior ethmoidal artery', 'Left posterior ethmoidal artery', [(0.7, 160.6, 4.6), (0.3, 160.0, 4.6), (0.17, 159.2, 4.6), (0.17, 158.2, 4.9)], [0.038, 0.034], [([(0.18, 159.4, 4.6), (0.17, 159.0, 5.4), (0.17, 158.4, 6.0)], 0.034)], **bare)
    # to the retina: up the middle of the nerve, then four branches spread inside the back of the eye
    round_ = lambda turn, far, r=1.13: ball_ + r * numpy.array([numpy.sin(far) * numpy.cos(turn), numpy.sin(far) * numpy.sin(turn), -numpy.cos(far)]); disc_ = numpy.array([-0.36, 0.06, -1.07]); spray = []
    for turn in numpy.radians((55, 125, 235, 305)):
        line = [ball_ + disc_ * 1.02] + [round_(turn + bend, far) for far, bend in ((0.62, 0.0), (0.95, 0.12), (1.3, 0.05))]; spray.append((line, [0.036, 0.03])); spray.append(([line[2], round_(turn + 0.45, 1.05), round_(turn + 0.6, 1.4)], 0.03))
    a.add('Left central retinal artery', 'Left ophthalmic artery', [(1.65, 159.93, 3.45), (2.0, 159.6, 3.9), (2.35, 159.35, 4.5), ball_ + disc_ * 1.35, ball_ + disc_ * 1.02], [0.045, 0.04, 0.036], spray, voxel=0.024, **bare)
    edge = lambda turn, far, r=1.3: round_(numpy.radians(turn), far, r); on_nerve = [(1.9, 159.95, 3.75), (2.15, 159.75, 4.3)]
    a.add('Left short posterior ciliary arteries', 'Left ophthalmic artery', [*on_nerve, (2.4, 159.75, 4.75), edge(130, 0.62)], [0.04, 0.034], [([(2.2, 159.75, 4.4), (2.75, 159.75, 4.8), edge(70, 0.5)], 0.034), ([(2.25, 159.75, 4.5), (2.0, 159.3, 4.7), edge(200, 0.75)], 0.034), ([(2.15, 159.75, 4.3), (2.95, 159.3, 4.6), edge(10, 0.35)], 0.034)], voxel=0.026, **bare)
    a.add('Left long posterior ciliary arteries', 'Left ophthalmic artery', [(1.95, 160.0, 3.85), (2.7, 159.9, 4.4), edge(20, 0.75, 1.34), edge(5, 1.15, 1.34), edge(0, 1.6, 1.34)], [0.042, 0.036], [([(2.0, 160.0, 3.95), (1.75, 159.6, 4.7), edge(178, 0.95, 1.34), edge(180, 1.3, 1.34), edge(182, 1.7, 1.34)], 0.036)], voxel=0.026, **bare)


# ---- the brain: the ring at its base, and the branches over its surface
def brain_(a):
    bare = dict(clear=False); form = brain.FORM; on = lambda points, height=0.05, free=1: [p for p in heart.lay(points, form, height, rounds=9, free=free)[::3]]
    inner = 0.11      # how far from the midline the arteries on the inner face run
    a.add('Basilar artery', None, [(0, 157.8, -0.25), (0, 158.5, 0.12), (0, 159.4, 0.6), (0, 160.25, 0.85)], [0.16, 0.16, 0.15], paired=False, **bare)
    ring = [(1.3, 160.75, 1.9), (0.85, 161.0, 2.5), (0.45, 161.2, 3.0), (0.3, 161.5, 3.5)]
    a.add('Left anterior cerebral artery', 'Left internal carotid artery', ring, [0.13, 0.12, 0.12, 0.11], **bare)
    a.add('Anterior communicating artery', None, [(-0.45, 161.2, 3.0), (0, 161.22, 3.08), (0.45, 161.2, 3.0)], [0.075], paired=False, **bare)
    a.add('Left posterior cerebral artery', 'Basilar artery', [(0.05, 160.25, 0.85), (0.7, 160.45, 0.7), (1.3, 160.6, 0.05), (1.6, 160.9, -1.0), (1.55, 161.15, -2.2), (1.2, 161.45, -3.4), (0.8, 161.8, -4.4)], [0.12, 0.12, 0.11, 0.11, 0.1, 0.09, 0.08], [([(1.6, 160.95, -1.2), (2.6, 160.7, -2.0), (3.7, 160.3, -3.0), (4.7, 160.2, -4.0)], [0.07, 0.045]), ([(1.55, 160.85, -0.7), (2.5, 160.0, -0.5), (3.4, 159.3, -0.2)], [0.065, 0.045])], **bare)
    a.add('Left posterior communicating artery', 'Left internal carotid artery', [(1.25, 160.65, 1.9), (1.05, 160.6, 1.4), (0.85, 160.5, 0.75)], [0.065], **bare)
    a.add('Left pericallosal artery', 'Left anterior cerebral artery', [(0.3, 161.5, 3.5), (inner + .06, 162.4, 4.25), (inner, 163.6, 4.3), (inner, 165.0, 3.3), (inner, 165.75, 1.5), (inner, 165.75, -0.6), (inner, 165.2, -2.8), (inner, 164.2, -4.4)], [0.11, 0.1, 0.1, 0.09, 0.08, 0.07, 0.06, 0.05], [
        ([(inner, 165.4, -2.3), (inner, 166.8, -3.6), (inner, 168.0, -4.6), (0.9, 168.95, -5.2)], [0.06, 0.04]), ([(inner, 165.75, -0.2), (inner, 167.2, -1.6), (inner, 168.8, -2.4), (0.9, 169.75, -2.7)], [0.055, 0.04])], **bare)
    a.add('Left callosomarginal artery', 'Left pericallosal artery', [(inner, 163.4, 4.35), (inner, 164.6, 5.3), (inner, 166.0, 4.7), (inner, 167.2, 3.2), (inner, 167.9, 1.2), (inner, 168.8, 0.0), (0.7, 169.95, -0.3), (1.9, 169.9, -0.6)], [0.09, 0.085, 0.08, 0.07, 0.065, 0.055, 0.05, 0.04], [([(inner, 167.4, 2.8), (inner, 168.8, 2.7), (0.8, 169.6, 2.6), (1.8, 169.5, 2.4)], [0.055, 0.04])], **bare)
    a.add('Left frontal branches of callosomarginal artery', 'Left callosomarginal artery', [(inner, 165.6, 5.05), (inner, 166.6, 5.8), (0.5, 167.6, 5.9), (1.6, 167.9, 5.6)], [0.06, 0.05, 0.04], [([(inner, 164.5, 5.25), (inner, 165.0, 6.6), (0.4, 165.6, 7.55), (1.4, 166.1, 7.2)], [0.055, 0.04]), ([(inner, 164.2, 5.0), (inner, 163.6, 6.6), (0.4, 163.6, 8.0), (1.3, 164.2, 7.9)], [0.055, 0.04])], **bare)
    a.add('Left orbitofrontal branches of anterior cerebral artery', 'Left anterior cerebral artery', [(0.35, 161.3, 3.25), (0.4, 161.1, 4.2), (0.55, 161.0, 5.6), (0.7, 161.3, 7.0), (0.9, 162.1, 7.9)], [0.06, 0.05, 0.04], [([(0.45, 161.05, 4.7), (1.2, 160.95, 5.2), (1.9, 161.2, 6.2)], 0.04)], **bare)
    a.add('Sphenoid part of left middle cerebral artery', 'Left internal carotid artery', [(1.3, 160.75, 1.9), (2.0, 161.1, 2.2), (3.0, 161.6, 2.35), (3.9, 161.9, 2.2)], [0.17, 0.16, 0.15, 0.14], **bare)
    core = lambda names, k: [(LINES[n][0][0][::max(1, len(LINES[n][0][0]) // 6)], 0.04) for n in names][k]
    up = lambda x, z, lean: ([(x, 161.1 + 0.2 * (x - 1.3), z), (x + 0.1, 161.9, z - 0.3 + lean), (x + 0.35, 162.7, z - 0.9 + lean)], 0.036)
    inside = [(1.35, 160.8, 1.92), (1.7, 160.97, 2.1), (2.0, 161.1, 2.2)]; a.add('Left proximal lateral striate branches', None, inside, 0.04, [up(1.35, 1.95, 0.0), up(1.6, 2.05, -0.2), up(1.85, 2.15, 0.1)], voxel=0.03, **bare)
    inside = [(2.0, 161.1, 2.2), (2.5, 161.35, 2.3), (3.0, 161.6, 2.35)]; a.add('Left distal lateral striate branches', None, inside, 0.04, [([(x, 161.1 + 0.5 * (x - 2.0), 2.25), (x + 0.15, 162.0, 1.8), (x + 0.2 * k, 162.9, 1.2 - 0.25 * k)], 0.036) for k, x in enumerate((2.1, 2.4, 2.7, 2.95))], voxel=0.03, **bare)
    middle = 'Sphenoid part of left middle cerebral artery'
    a.add('Insular branches of left middle cerebral artery', middle, [(3.9, 161.9, 2.2), (4.35, 162.6, 1.6), (4.55, 163.5, 1.1), (4.5, 164.3, 0.7)], [0.08, 0.06, 0.045], [([(4.1, 162.2, 1.95), (4.45, 162.5, 0.7), (4.5, 163.2, -0.4), (4.3, 163.9, -1.2)], [0.06, 0.045]), ([(3.95, 161.95, 2.15), (4.2, 162.8, 2.4), (4.1, 163.9, 2.4)], [0.06, 0.045])], **bare)
    a.add('Opercular part of left middle cerebral artery', middle, [(3.9, 161.9, 2.2), (4.7, 162.1, 1.7), (5.3, 162.8, 0.4), (5.6, 163.45, -1.4), (5.8, 164.2, -3.2), (5.85, 164.8, -4.6)], [0.14, 0.13, 0.12, 0.11, 0.1, 0.09], **bare)
    stem = 'Opercular part of left middle cerebral artery'; wind = lambda points, seed: snaking([vec(p) for p in points], 0.13, 1.7, seed)          # they wind in and out of the furrows, with a short side twig here and there
    def over(name, points, r=(0.07, 0.065, 0.055, 0.042), twigs=()):
        seed = len(name) + int(points[1][1] * 10) % 7; line = on(wind(points, seed)); sprouts = []
        for k, share in enumerate((0.45, 0.62, 0.8)):
            i = int(share * (len(line) - 2)); way = unit(vec(line[i + 1]) - line[i]); out = unit(slope(form, vec(line[i])[None])[0]); side = numpy.cross(way, out) * (1 if (k + seed) % 2 else -1); sprouts.append((on([line[i], line[i] + side * 0.45 + way * 0.3, line[i] + side * 0.75 + way * 0.85]), 0.034))
        a.add(name, stem, points[:1] + list(line[1:]), r, [(on(wind(t, seed + 1)), [0.05, 0.036]) for t in twigs] + sprouts, **bare)
    over('Left lateral frontobasal artery', [(4.6, 162.05, 1.8), (5.3, 162.0, 3.4), (4.9, 162.2, 5.2), (3.7, 162.4, 6.7), (2.2, 162.8, 7.7)], twigs=[[(5.0, 162.15, 5.0), (4.3, 163.9, 6.2), (3.4, 165.3, 6.5)]])
    over('Left prefrontal artery', [(4.9, 162.3, 1.3), (5.9, 163.2, 2.8), (5.8, 164.9, 3.6), (4.9, 166.8, 3.8), (3.3, 168.1, 3.8)], twigs=[[(5.8, 164.5, 3.5), (4.9, 165.4, 5.0), (3.8, 166.7, 5.4)]])
    over('Left artery of precentral sulcus', [(5.2, 162.7, 0.6), (6.3, 163.7, 1.4), (6.3, 165.6, 1.4), (5.3, 167.8, 1.3), (3.3, 169.2, 1.0)], twigs=[[(6.0, 166.4, 1.4), (5.2, 167.4, 2.4), (4.2, 168.2, 2.7)]])
    over('Left artery of central sulcus', [(5.4, 163.0, -0.1), (6.5, 164.0, -0.2), (6.4, 165.9, -0.7), (5.3, 168.0, -1.5), (3.2, 169.4, -2.1)], twigs=[[(5.9, 167.0, -1.1), (4.9, 168.4, -0.4), (3.7, 169.2, 0.0)]])
    over('Left postcentral arterial branch', [(5.6, 163.5, -1.5), (6.6, 164.6, -1.8), (6.4, 166.1, -2.5), (5.2, 168.0, -3.3), (3.4, 169.0, -3.8)])
    over('Parietal branches of left middle cerebral artery', [(5.7, 164.0, -2.7), (6.6, 165.2, -3.4), (6.0, 166.7, -4.2), (4.8, 167.8, -4.9)], twigs=[[(6.4, 165.8, -3.8), (5.9, 166.6, -5.2), (4.9, 167.2, -5.9)]])
    over('Left posterior parietal artery', [(5.85, 164.7, -4.4), (6.2, 165.4, -5.4), (5.3, 166.4, -6.5), (3.8, 167.1, -7.1)])
    over('Artery of left angular gyrus', [(5.85, 164.8, -4.6), (6.3, 164.7, -5.7), (5.7, 164.6, -7.0), (4.6, 164.9, -8.0)])
    over('Left temporo-occipital branch', [(5.85, 164.7, -4.5), (6.5, 163.8, -5.5), (5.8, 162.9, -7.0), (4.3, 162.4, -8.4), (2.8, 162.4, -9.3)], twigs=[[(5.9, 163.0, -6.9), (5.2, 161.9, -7.2), (4.2, 161.3, -7.8)]])
    over('Left posterior temporal branch', [(5.7, 163.9, -2.6), (6.8, 163.2, -3.7), (6.7, 161.9, -4.7), (6.0, 160.8, -5.4)], twigs=[[(6.8, 162.4, -4.3), (6.5, 161.9, -5.9), (5.8, 161.5, -6.8)]])
    over('Temporal branches of left middle cerebral artery', [(5.45, 163.1, -0.5), (6.7, 162.4, -1.2), (6.7, 161.0, -2.0), (6.1, 159.9, -2.6)], twigs=[[(6.7, 161.8, -1.6), (6.8, 161.4, -3.1), (6.3, 160.4, -3.9)], [(6.6, 162.6, -1.0), (6.6, 161.2, -0.4), (6.1, 159.9, -0.6)]])
    over('Left anterior temporal branch', [(4.4, 162.0, 1.9), (5.5, 161.7, 2.2), (6.2, 160.8, 1.7), (6.1, 159.6, 0.9)], twigs=[[(5.7, 161.5, 2.2), (5.1, 160.4, 2.7), (4.3, 159.4, 2.4)]])
    back = 'Left posterior cerebral artery'
    a.add('Left parieto-occipital artery', back, [(0.85, 161.75, -4.25), (0.4, 162.6, -5.3), (inner, 163.6, -6.3), (inner, 164.9, -7.1), (0.4, 166.0, -8.0), (1.5, 166.3, -7.9)], [0.07, 0.065, 0.06, 0.055, 0.045, 0.036], [([(inner, 164.2, -6.7), (inner, 165.4, -6.2), (inner, 166.6, -6.3)], 0.04)], **bare)
    a.add('Left medial occipital artery', back, [(0.85, 161.75, -4.25), (0.4, 161.9, -5.6), (inner + .03, 162.1, -7.0), (inner + .03, 162.2, -8.4), (0.6, 162.3, -9.65), (1.6, 162.6, -9.6)], [0.07, 0.065, 0.06, 0.05, 0.04], [([(inner + .03, 162.1, -7.2), (inner + .03, 161.4, -8.2), (0.5, 161.1, -9.2)], 0.04)], **bare)
    a.add('Left lateral occipital artery', back, [(1.3, 161.35, -3.0), (2.2, 160.9, -4.2), (3.3, 160.4, -5.4), (4.1, 160.4, -6.6), (4.2, 161.0, -7.8)], [0.065, 0.06, 0.05, 0.04], [([(2.6, 160.7, -4.6), (2.3, 160.6, -6.0), (1.9, 160.7, -7.4)], [0.05, 0.036])], **bare)
    # the brain stem and the cerebellum
    a.add('Left superior cerebellar artery', 'Basilar artery', [(0.03, 160.05, 0.8), (0.75, 160.05, 0.55), (1.4, 159.95, -0.25), (1.65, 160.1, -1.3), (1.65, 160.45, -2.4), (1.9, 160.55, -3.6), (2.3, 160.2, -5.0), (2.5, 159.6, -6.2)], [0.08, 0.075, 0.07, 0.065, 0.06, 0.055, 0.045, 0.036], [([(1.7, 160.5, -2.7), (2.8, 160.1, -3.3), (3.9, 159.6, -4.2), (4.6, 159.0, -5.0)], [0.05, 0.036]), ([(1.8, 160.55, -3.3), (1.0, 160.8, -4.2), (0.6, 160.6, -5.4), (0.6, 160.0, -6.6)], [0.05, 0.036])], **bare)
    a.add('Left anterior inferior cerebellar artery', 'Basilar artery', [(0.02, 158.2, -0.05), (0.8, 158.0, -0.1), (1.55, 157.75, -0.7), (2.3, 157.9, -1.3), (3.0, 157.7, -2.1), (3.7, 157.5, -3.0)], [0.065, 0.06, 0.055, 0.05, 0.045, 0.036], [([(2.6, 157.85, -1.65), (3.3, 158.3, -2.2), (4.2, 158.3, -2.9)], 0.036)], muscles=False)
    a.add('Left posterior inferior cerebellar artery', 'Left vertebral artery', [(1.0, 156.15, -1.8), (1.35, 156.5, -2.2), (1.3, 155.95, -2.7), (0.75, 156.3, -3.1), (0.75, 156.7, -4.0), (1.3, 156.4, -5.0), (2.3, 156.6, -6.0), (3.3, 157.4, -6.7)], [0.075, 0.075, 0.07, 0.065, 0.06, 0.055, 0.05, 0.036], [([(1.2, 156.4, -4.9), (0.5, 157.2, -5.8), (0.4, 158.2, -6.9)], [0.05, 0.036]), ([(2.0, 156.5, -5.7), (3.4, 156.9, -5.0), (4.6, 157.7, -4.6)], [0.05, 0.036])], muscles=False)
    across = lambda y, z, far: [(0, y, z), (0.55, y, z + 0.02), (1.15, y - 0.02, z - 0.35), (far, y - 0.05, z - 1.05)]
    a.add('Left lateral pontine branches of basilar artery', None, [(0, 158.35, 0.05), (0, 158.9, 0.35), (0, 159.75, 0.72)], 0.05, [(across(y, z, far), [0.045, 0.036]) for y, z, far in ((158.55, 0.18, 1.85), (159.0, 0.4, 2.05), (159.6, 0.62, 1.95))], voxel=0.032, **bare)
    a.add('Left medial pontine branches of basilar artery', None, [(0, 158.6, 0.2), (0, 159.3, 0.55), (0, 159.9, 0.78)], 0.05, [(across(y, z, 1.7)[:3], [0.042, 0.036]) for y, z in ((158.75, 0.26), (159.3, 0.5), (159.85, 0.72))], voxel=0.032, **bare)
    a.add('Left anterior spinal artery', 'Left vertebral artery', [(0.7, 157.0, -0.8), (0.3, 156.5, -0.95), (0.1, 155.9, -1.25), (0.05, 155.0, -1.65), (0.045, 153.8, -1.8)], [0.05, 0.045, 0.045], **bare)


# ---- the arm
def arm(a):
    a.add('Left axillary artery', 'Left subclavian artery', [(8.4, 140.6, -0.65), (9.8, 139.8, -1.0), (11.5, 138.6, -1.35), (12.9, 137.2, -1.6), (13.9, 135.8, -1.8), (14.4, 134.6, -1.85)], [0.4, 0.38, 0.37, 0.36, 0.35, 0.34], muscles=False)
    a.add('Left brachial artery', 'Left axillary artery', [(14.4, 134.6, -1.85), (15.3, 132.5, -2.0), (16.6, 128.5, -2.15), (17.7, 123.8, -2.2), (18.9, 118.8, -2.1), (20.1, 114.5, -1.8), (21.2, 111.2, -1.5), (21.9, 109.0, -1.35)], [0.32, 0.3, 0.29, 0.28, 0.27, 0.27, 0.26, 0.25])
    a.add('Left thoraco-acromial artery', 'Left axillary artery', [(9.6, 139.4, -0.95), (9.8, 139.3, 0.0), (9.9, 139.0, 0.75)], [0.14, 0.13, 0.12], [([(9.9, 139.05, 0.6), (11.6, 139.9, 0.6), (13.6, 140.7, 0.2)], [0.08, 0.06])])
    a.add('Left pectoral branches of thoraco-acromial artery', 'Left thoraco-acromial artery', [(9.9, 139.0, 0.75), (10.3, 137.3, 2.4), (10.7, 134.4, 4.1), (10.9, 131.2, 5.2), (10.8, 128.0, 5.8)], [0.09, 0.08, 0.07, 0.055], [([(10.1, 138.1, 1.7), (9.0, 136.0, 3.9), (8.0, 133.0, 6.1), (7.4, 130.2, 7.3)], [0.07, 0.05]), ([(10.6, 134.9, 3.7), (12.0, 132.6, 3.9), (12.8, 130.5, 3.9)], [0.06, 0.05])])
    a.add('Left lateral thoracic artery', 'Left axillary artery', [(11.6, 138.3, -1.3), (12.1, 136.6, 0.3), (12.8, 133.0, 1.5), (13.7, 128.6, 2.3), (14.2, 124.0, 2.4), (14.2, 119.6, 2.3)], [0.12, 0.11, 0.1, 0.09, 0.08, 0.06])
    a.add('Left subscapular artery', 'Left axillary artery', [(13.6, 136.2, -1.75), (13.5, 135.3, -2.1), (13.4, 134.6, -2.5)], [0.22, 0.2, 0.19])
    a.add('Left circumflex scapular artery', 'Left subscapular artery', [(13.45, 134.9, -2.3), (13.95, 134.3, -3.6), (14.1, 134.0, -5.0), (13.2, 134.0, -6.6), (11.8, 134.5, -7.8)], [0.14, 0.13, 0.12, 0.1, 0.07])
    a.add('Left thoracodorsal artery', 'Left subscapular artery', [(13.4, 134.6, -2.5), (13.6, 132.6, -3.0), (13.9, 129.8, -3.6), (13.9, 126.6, -4.0)], [0.13, 0.12, 0.1, 0.07])
    a.add('Left anterior circumflex humeral artery', 'Left axillary artery', [(14.35, 134.9, -1.85), (16.0, 135.0, -0.95), (17.7, 135.2, -0.9), (19.0, 135.3, -1.6), (19.5, 135.4, -2.6)], [0.1, 0.09, 0.08, 0.07], [([(17.9, 135.2, -0.95), (18.2, 137.3, -0.75), (18.3, 139.4, -0.75)], [0.06, 0.05])])
    a.add('Left posterior circumflex humeral artery', 'Left axillary artery', [(14.2, 135.0, -1.9), (15.2, 135.1, -3.4), (16.7, 135.3, -4.8), (18.6, 135.7, -5.0), (20.0, 136.0, -4.0), (20.4, 136.0, -2.6)], [0.15, 0.14, 0.13, 0.12, 0.1, 0.07])
    a.add('Left deep brachial artery', 'Left brachial artery', [(16.9, 127.4, -2.15), (17.8, 125.8, -3.6), (19.2, 124.0, -5.0), (20.8, 121.8, -5.5), (21.9, 119.8, -5.2)], [0.17, 0.16, 0.15, 0.14, 0.12])
    a.add('Left radial collateral artery', 'Left deep brachial artery', [(21.9, 119.8, -5.2), (22.9, 117.2, -4.2), (23.5, 114.2, -2.9), (23.9, 111.4, -1.7), (24.3, 108.6, -1.1), (24.6, 105.8, -0.7)], [0.1, 0.1, 0.09, 0.08, 0.07, 0.06])
    a.add('Left middle collateral artery', 'Left deep brachial artery', [(21.4, 120.7, -5.4), (21.9, 118.2, -5.9), (22.7, 115.0, -5.8), (23.3, 111.9, -5.3)], [0.09, 0.08, 0.07, 0.06])
    a.add('Left superior ulnar collateral artery', 'Left brachial artery', [(18.3, 121.4, -2.15), (18.4, 118.0, -3.0), (18.7, 114.5, -4.2), (19.4, 111.0, -5.3), (20.5, 108.4, -5.3), (21.3, 106.8, -4.4)], [0.1, 0.1, 0.09, 0.09, 0.08, 0.06])
    a.add('Left inferior ulnar collateral artery', 'Left brachial artery', [(19.8, 115.4, -1.85), (19.2, 113.6, -2.0), (19.1, 111.5, -2.2), (19.9, 109.3, -2.0), (20.6, 107.6, -1.9)], [0.08, 0.075, 0.07, 0.055])
    a.add('Left radial artery', 'Left brachial artery', [(21.9, 109.0, -1.35), (23.0, 107.4, -0.9), (24.4, 104.4, -0.1), (25.1, 100.0, 0.05), (25.7, 95.5, 0.4), (26.5, 91.0, 1.3), (27.3, 88.0, 2.15), (28.1, 86.7, 2.3), (28.95, 85.7, 1.75), (28.9, 84.7, 1.35), (28.35, 83.7, 1.65)], [0.21, 0.2, 0.19, 0.18, 0.17, 0.17, 0.16, 0.15, 0.14, 0.14, 0.13])
    a.add('Left ulnar artery', 'Left brachial artery', [(21.9, 109.0, -1.35), (22.0, 107.4, -1.75), (21.7, 104.5, -1.9), (21.9, 100.5, -1.2), (22.5, 95.5, 0.1), (23.3, 90.5, 1.6), (24.1, 87.4, 2.75), (24.95, 85.6, 3.55), (25.05, 84.6, 3.95)], [0.23, 0.22, 0.2, 0.18, 0.17, 0.17, 0.16, 0.16, 0.15])
    a.add('Left ulnar recurrent artery', 'Left ulnar artery', [(21.95, 106.8, -1.85), (21.0, 106.6, -1.7), (20.1, 108.0, -1.9), (19.6, 109.6, -2.0)], [0.08, 0.07, 0.06], [([(21.6, 106.6, -1.8), (20.7, 106.4, -3.2), (20.2, 107.6, -4.6), (20.0, 109.2, -5.2)], [0.075, 0.06])])
    a.add('Left common interosseous artery', 'Left ulnar artery', [(21.8, 105.4, -1.85), (22.7, 104.5, -2.0), (23.3, 103.6, -2.45)], [0.14, 0.13, 0.12])
    a.add('Left posterior interosseous artery', 'Left common interosseous artery', [(23.3, 103.6, -2.45), (23.85, 102.8, -3.0), (24.4, 101.5, -4.1), (24.8, 98.0, -3.9), (25.0, 94.2, -2.8), (25.2, 90.6, -1.3), (25.35, 87.8, -0.1)], [0.11, 0.11, 0.1, 0.09, 0.08, 0.07, 0.06])
    a.add('Left recurrent interosseous artery', 'Left posterior interosseous artery', [(24.35, 101.8, -4.0), (24.4, 104.0, -4.9), (24.1, 106.6, -5.1), (23.7, 109.4, -5.2), (23.5, 111.8, -5.5)], [0.08, 0.075, 0.07, 0.055])
HAND = armbones.METACARPALS; PALM = vec(0, -0.15, 1)
def knuckle_gap(k, up): return between_rays(HAND[k], HAND[k + 1], [1.08], up)[0]
def finger(k, side, face, reach=0.95): return list(digits(armbones.FINGER_JOINTS[k], armbones.FINGER_WIDTHS[k], armbones.BACKS[k], side, face, reach))
def hand(a):
    soft = dict(muscles=False)
    a.add('Left palmar carpal branch of radial artery', 'Left radial artery', [(27.2, 88.1, 2.1), (26.3, 87.9, 2.35), (25.2, 87.8, 2.5), (24.2, 87.7, 2.7)], [0.06, 0.055], **soft)
    a.add('Left dorsal carpal branch of ulnar artery', 'Left ulnar artery', [(23.95, 88.0, 2.5), (23.45, 87.0, 1.6), (23.65, 85.9, 0.7), (24.6, 85.0, 0.45), (25.7, 84.7, 0.45)], [0.075, 0.07, 0.065], **soft)
    a.add('Left dorsal carpal anastomosis', 'Left radial artery', [(28.9, 85.0, 1.4), (28.0, 84.7, 0.85), (26.9, 84.6, 0.55), (25.7, 84.7, 0.45)], [0.075, 0.07, 0.065], **soft)
    a.add('Left deep palmar arch', 'Left radial artery', [(28.35, 83.7, 1.65), (28.25, 82.9, 2.6), (27.6, 82.3, 3.1), (26.6, 82.1, 3.2), (25.5, 82.3, 3.35), (24.9, 83.0, 3.8), (24.95, 84.2, 4.05)], [0.13, 0.12, 0.11, 0.1, 0.09, 0.085, 0.08], **soft)
    a.add('Left superficial palmar arterial arch', 'Left ulnar artery', [(25.05, 84.6, 3.95), (25.0, 83.0, 4.4), (25.3, 81.4, 4.75), (26.3, 80.5, 4.95), (27.5, 80.7, 5.0), (28.3, 81.8, 4.9), (28.5, 83.4, 4.5), (28.25, 85.2, 3.6), (27.7, 86.9, 2.7), (27.3, 88.0, 2.2)], [0.15, 0.14, 0.13, 0.12, 0.11, 0.1, 0.09, 0.08, 0.075, 0.07], **soft)
    superficial, deep = 'Left superficial palmar arterial arch', 'Left deep palmar arch'
    webs = {k: knuckle_gap(k, (0, -0.2, 1.05)) for k in (1, 2, 3)}; starts = {1: (27.9, 81.1, 4.95), 2: (26.8, 80.55, 4.98), 3: (25.6, 81.0, 4.85)}
    first = finger(4, 1, -1); inner_side = first[1] + vec(0, 0.2, 0.1)
    lines = {k: [starts[k], (vec(starts[k]) + webs[k]) / 2 + (0, 0, 0.12), webs[k]] for k in webs}
    a.add('Left common palmar digital arteries', superficial, lines[1], [0.1, 0.09], [(lines[2], [0.1, 0.09]), (lines[3], [0.1, 0.09]), (LINES[superficial][0][0][int(0.12 * len(LINES[superficial][0][0])):int(0.52 * len(LINES[superficial][0][0])):4], 0.08)], **soft)
    common = 'Left common palmar digital arteries'; thin = [0.075, 0.065, 0.05]
    # beside each finger: finger k's side toward the thumb is +1 in x here, for the arm hangs with its palm to the front
    sides = {(k, s): finger(k, s, -1) for k in range(5) for s in (-1, 1)}; toward = {(k, s): sides[(k, s)][0][0] for k in range(5) for s in (-1, 1)}; outer = lambda k: 1 if toward[(k, 1)] > toward[(k, -1)] else -1
    past = lambda k, side: sides[(k, side)][2:]          # from the web on
    twigs = [([webs[k], *past(k, -outer(k))], thin, common) for k in (1, 2, 3)] + [([webs[k], *past(k + 1, outer(k + 1))], thin, common) for k in (1, 2, 3)]
    twigs += [([(25.1, 81.9, 4.65), (24.3, 80.3, 4.75), *sides[(4, -outer(4))]], thin, superficial), ([(28.2, 82.8, 2.7), (28.9, 80.4, 4.2), (30.2, 77.9, 4.7), *sides[(1, outer(1))]], thin, deep), ([(28.2, 82.9, 2.6), (29.6, 82.4, 4.6), *sides[(0, -outer(0))]], thin, deep), ([(28.3, 83.0, 2.5), (29.6, 83.0, 4.6), (31.0, 82.0, 5.6), *sides[(0, outer(0))]], thin, deep)]
    line, r, source = twigs[0]; a.add('Left proper palmar digital arteries', source, line, r, twigs[1:], voxel=0.038, **soft)
    gaps = {k: between_rays(HAND[k], HAND[k + 1], [0.12, 0.45, 0.8, 1.02], PALM * 0.35) for k in (1, 2, 3)}
    along = lambda name, low, high, every=5: LINES[name][0][0][int(low * len(LINES[name][0][0])):int(high * len(LINES[name][0][0])):every]
    a.add('Left palmar metacarpal arteries', deep, gaps[1], [0.065, 0.05], [(gaps[2], [0.065, 0.05], deep), (gaps[3], [0.065, 0.05], deep), (along(deep, 0.25, 0.7), 0.06)], **soft)
    backs = {k: between_rays(HAND[k], HAND[k + 1], [0.05, 0.35, 0.7, 1.05], (0, 0, -0.45) if k else (-0.1, 0.0, -0.75)) for k in range(4)}; across = 'Left dorsal carpal anastomosis'
    a.add('Left dorsal metacarpal arteries', across, backs[1], [0.065, 0.05], [(backs[2], [0.065, 0.05], across), (backs[3], [0.065, 0.05], 'Left dorsal carpal branch of ulnar artery'), (backs[0], [0.07, 0.05], 'Left radial artery'), (along(across, 0.3, 1.0), 0.06), ([(25.7, 84.7, 0.45), (25.0, 84.9, 0.5), (24.4, 85.1, 0.5)], 0.06)], **soft)
    on_back = lambda k, s: finger(k, s, 1, 0.6); meta = 'Left dorsal metacarpal arteries'
    twigs = [([backs[k][-1], *on_back(j, s)[2:]], [0.055, 0.04], meta) for k in range(4) for j, s in ((k, -outer(k)), (k + 1, outer(k + 1)))]
    line, r, source = twigs[0]; a.add('Left dorsal digital arteries of hand', source, line, r, twigs[1:], voxel=0.034, **soft)


# ---- the trunk's wall
def groove(n, start=0.1, end=1.0, drop=0.0, count=9, front=True):
    """the line under a rib for its vessels, in the groove inside its lower edge, then under its cartilage; from its share `start`"""
    line, share, way = curve(trunkbones.RIBS[n], count=80); keep = line[(share >= start) & (share <= end)]; out = numpy.stack([keep[:, 0], 0 * keep[:, 0], keep[:, 2] + 0.5], 1); out /= numpy.linalg.norm(out, axis=1, keepdims=True); big = {1: 0.4, 2: 0.55, 3: 0.7, 4: 0.74, 5: 0.78, 6: 0.81, 7: 0.82, 8: 0.81, 9: 0.78, 10: 0.74, 11: 0.64, 12: 0.52}[n]
    down = keep - 0.28 * out - vec(0, big * 0.78 + 0.1 + drop, 0); down = list(down[numpy.linspace(0, len(down) - 1, count).astype(int)])
    if front and n in (1, 2, 3, 4, 5, 6): down += [vec(p) + (0, -0.75 - drop, -0.45) for p in trunkbones.CARTILAGES[n][1:]]
    return down
def beside_spine(n): return trunkbones.RIB_HEADS[n] + vec(0.15, -0.95, 0.35)
def wall(a):
    a.add('Left internal thoracic artery', 'Left subclavian artery', [(3.6, 142.3, -0.4), (3.55, 141.3, 1.0), (3.0, 139.8, 2.7), (2.5, 138.0, 4.1), (2.4, 135.2, 6.6), (2.45, 132.2, 7.6), (2.5, 129.5, 8.3), (2.55, 127.0, 9.0), (2.6, 124.9, 9.6)], [0.16, 0.15, 0.15, 0.14, 0.14, 0.13, 0.13, 0.12, 0.12], fixed=())
    a.add('Left superior epigastric artery', 'Left internal thoracic artery', [(2.6, 124.9, 9.6), (2.9, 122.4, 9.8), (3.3, 119.0, 10.1), (3.5, 115, 10.1), (3.5, 111.5, 10.0), (3.4, 108.5, 9.8)], [0.1, 0.09, 0.08, 0.07, 0.06, 0.05])
    a.add('Left musculophrenic artery', 'Left internal thoracic artery', [(2.6, 124.9, 9.6), (3.9, 121.6, 9.9), (6.0, 118.3, 9.6), (8.6, 115.7, 8.4), (10.5, 113.2, 6.3), (11.7, 110.6, 3.9), (12.0, 108.4, 1.6)], [0.1, 0.09, 0.08, 0.075, 0.07, 0.06, 0.05])
    thin = [0.1, 0.095, 0.09, 0.075]
    a.add('Left first posterior intercostal artery', 'Left supreme intercostal artery', [(3.6, 142.2, -2.8), *groove(1, 0.35, count=5)], [0.075, 0.07, 0.055]); a.add('Left second posterior intercostal artery', 'Left supreme intercostal artery', [(3.1, 140.9, -3.6), *groove(2, 0.32, count=6)], [0.08, 0.075, 0.055])
    thoracic = 'Descending thoracic aorta'
    for side, sign in (('Left', 1), ('Right', -1)):
        lines = []
        for n in range(3, 12):
            head = beside_spine(n) * (sign, 1, 1); level = min(head[1] - 0.6, 135.6); run = [p * (sign, 1, 1) for p in groove(n, 0.16)]; body_ = trunkbones.VERTEBRAE[f'T{n}'] if n < 12 else None
            begin = [(1.7, level, head[2] + 0.9)] if sign > 0 else [(1.0, level, body_.centre[2] + (1.55 if n < 11 else 1.95)), (-0.2, level + 0.1, body_.centre[2] + (1.52 if n < 11 else 1.9)), (-1.35, level + 0.2, body_.centre[2] + (1.1 if n < 11 else 1.55))]
            lines.append(([*begin, head, *run], thin, thoracic if level > 120.6 else 'Abdominal aorta'))
        line, r, source = lines[0]; a.add(f'{side} posterior intercostal arteries', source, line, r, lines[1:] + [inside(thoracic, 0, 200, 0.12), inside('Abdominal aorta', 114, 200, 0.12)], paired=False, voxel=0.048)
        line = [p * (sign, 1, 1) for p in groove(12, 0.14, count=7)]; head = beside_spine(12) * (sign, 1, 1)
        a.add(f'{side} subcostal artery', 'Abdominal aorta', [*([(1.6, 114.4, 0.3)] if sign > 0 else [(0.6, 114.6, 0.55), (-0.7, 114.6, 0.1), (-1.7, 114.5, -0.7)]), head, *line], [0.09, 0.085, 0.08, 0.06], paired=False)
        lines = []
        for n in range(1, 5):
            v = trunkbones.VERTEBRAE[f'L{n}']; y = v.centre[1] - 0.1 if n < 4 else 102.9; z = v.centre[2]; front = z + (1.55 if n < 4 else 2.15); far = [(2.45, y, z - 0.3), (2.6, y - 0.5, z - 1.7), (4.3, y - 1.0, z - 2.6), (6.6, y - 1.2, z - 2.9), (8.8, y - 1.5, z - 2.1)]
            near = [(1.5, y + 0.1, z + 1.3)] if sign > 0 else [(0.7, y + 0.1, front + 0.05), (-0.5, y, front), (-1.7, y, z + 1.0)]; lines.append(([*near, *[vec(p) * (sign, 1, 1) for p in far]], [0.1, 0.09, 0.08, 0.055], 'Abdominal aorta'))
        line, r, source = lines[0]; a.add(f'{side} lumbar arteries', source, line, r, lines[1:] + [inside('Abdominal aorta', 0, 113, 0.1)], paired=False, voxel=0.048)
    a.add('Median sacral artery', 'Abdominal aorta', [(0.4, 103.0, 2.6), (0.15, 101.0, 1.95), (0.0, 98.4, 1.4), (0.0, 96.4, 0.6), (0.0, 95.4, -0.05), (0.0, 94.2, -1.2), (0.0, 92.3, -3.6), (0.0, 90.0, -6.0), (0.0, 88.0, -7.3)], [0.08, 0.075, 0.07, 0.05], paired=False)
    a.add('Left iliolumbar artery', 'Left posterior division of internal iliac artery', [(3.4, 93.9, -1.8), (3.5, 95.0, -2.3), (3.9, 96.3, -2.7)], [0.12, 0.11, 0.1])
    a.add('Left iliacus branch of iliolumbar artery', 'Left iliolumbar artery', [(3.9, 96.3, -2.7), (5.2, 97.6, -3.7), (7.2, 98.7, -3.1), (9.3, 98.6, -1.2), (10.7, 97.9, 0.5), (11.4, 96.8, 2.2), (11.5, 95.7, 3.7)], [0.09, 0.085, 0.08, 0.08, 0.07, 0.06, 0.05])
    a.add('Left lumbar branch of iliolumbar artery', 'Left iliolumbar artery', [(3.9, 96.3, -2.7), (4.3, 97.6, -1.9), (4.8, 99.2, -1.5), (5.4, 101.0, -1.4)], [0.08, 0.07, 0.05]); a.add('Left spinal branch of iliolumbar artery', 'Left iliolumbar artery', [(3.85, 96.2, -2.7), (3.1, 96.6, -2.7), (2.3, 96.8, -3.1), (1.6, 96.7, -3.5)], [0.06, 0.045], clear=False)


# ---- the belly
def dome(points, gap):
    """a line laid this far above (or, less than 0, below) the top of the diaphragm: points are (x, z)"""
    line = curve([(x, 0, z) for x, z in points], count=12)[0]; line[:, 1] = chest.DIAPHRAGM_DOME(line[:, 0], line[:, 2]) + gap; return list(line)
def gut(a):
    main, one = 'Abdominal aorta', dict(paired=False, muscles=False)
    both = lambda points: [points, mirrored(points)]
    lines = [[(1.7, 120.2, 0.2), *dome([(3.0, 0.2), (5.0, 0.8), (7.2, 0.6), (9.2, 2.6)], -0.62)], [(0.2, 120.2, 0.3), *dome([(-2.9, 0.2), (-5.0, 1.0), (-7.4, 0.6), (-9.6, 2.6)], -0.62)]]; more = [dome([(5.2, 0.85), (5.6, 3.4), (4.6, 6.2)], -0.62), dome([(-5.2, 1.0), (-6.0, 3.6), (-5.4, 6.4)], -0.62)]
    a.add('Inferior phrenic artery', main, lines[0], [0.1, 0.09, 0.05], [(lines[1], [0.1, 0.09, 0.05], main), ([(1.3, 120.2, -0.2), (0.87, 120.3, -0.5), (0.4, 120.2, -0.2)], 0.09), *[(m, [0.07, 0.045]) for m in more]], organs=False, **one)
    lines = [[(1.9, 124.6, -2.2), *dome([(2.8, -2.6), (4.6, -3.6), (6.8, -4.4)], 0.14)], [(0.9, 124.4, -2.3), *dome([(-2.6, -2.8), (-4.8, -3.8), (-7.0, -4.4)], 0.14)]]
    a.add('Superior phrenic arteries', 'Descending thoracic aorta', lines[0], [0.08, 0.07, 0.05], [(lines[1], [0.08, 0.07, 0.05], 'Descending thoracic aorta'), inside('Descending thoracic aorta', 122, 127, 0.07)], organs=False, **one)
    a.add('Coeliac trunk', main, [(0.9, 115.9, 1.2), (0.85, 115.85, 2.3), (0.8, 115.6, 3.0)], [0.36, 0.34, 0.32], **one)
    trunk = 'Coeliac trunk'
    a.add('Left gastric artery', trunk, [(0.85, 115.7, 2.8), (1.3, 117.2, 2.7), (1.75, 118.9, 2.6), (2.1, 118.4, 3.8), (1.9, 117.0, 4.9), (1.5, 115.8, 5.6)], [0.17, 0.16, 0.15, 0.13, 0.11, 0.08], [([(1.75, 118.9, 2.6), (1.4, 120.2, 2.0), (1.1, 121.4, 1.4)], [0.08, 0.06])], **one)
    a.add('Splenic artery', trunk, [(0.8, 115.6, 3.0), (2.2, 114.6, 2.4), (3.3, 115.2, 1.5), (4.4, 114.95, 0.8), (5.4, 115.6, 0.0), (6.4, 115.6, -0.45), (7.5, 116.2, -0.8), (8.3, 116.4, -0.9)], [0.27, 0.26, 0.25, 0.24, 0.23, 0.22, 0.21, 0.19], [([(8.0, 116.4, -0.8), (8.6, 117.4, -1.1), (9.0, 118.0, -1.5)], [0.12, 0.09]), ([(8.0, 116.4, -0.8), (8.9, 116.2, -0.7), (9.4, 116.0, -0.6)], [0.12, 0.09]), ([(7.6, 116.2, -0.8), (8.5, 115.3, -0.2), (9.1, 114.6, 0.4)], [0.12, 0.09]), ([(8.2, 116.4, -0.9), (8.9, 116.8, -1.5), (9.4, 116.8, -1.9)], [0.11, 0.09])], **one)
    a.add('Common hepatic artery', trunk, [(0.8, 115.6, 3.0), (0.2, 115.1, 3.7), (-0.7, 114.85, 4.25), (-1.5, 115.0, 4.35)], [0.26, 0.25, 0.24, 0.23], **one)
    a.add('Hepatic artery proper', 'Common hepatic artery', [(-1.5, 115.0, 4.35), (-1.8, 115.8, 4.5), (-1.95, 116.7, 4.55), (-1.95, 117.4, 4.7)], [0.19, 0.18, 0.17, 0.16], **one)
    proper = 'Hepatic artery proper'; within = dict(clear=False, paired=False)
    a.add('Left hepatic artery', proper, [(-1.95, 117.4, 4.7), (-1.5, 118.3, 5.4), (-0.4, 119.05, 5.95), (0.9, 119.6, 6.25), (2.2, 121.0, 6.2), (3.8, 122.1, 6.2), (5.3, 122.7, 6.2)], [0.13, 0.12, 0.11, 0.1, 0.08, 0.06], [([(0.9, 119.6, 6.25), (2.0, 119.8, 7.5), (3.3, 119.9, 8.4), (4.5, 120.2, 8.9)], [0.08, 0.05]), ([(-0.6, 119.0, 5.9), (-1.0, 118.5, 7.2), (-1.5, 117.5, 8.4), (-1.8, 116.6, 9.1)], [0.08, 0.05]), ([(-0.6, 119.0, 5.9), (-1.3, 120.2, 6.3), (-1.8, 121.6, 6.9)], [0.07, 0.05]), ([(-1.5, 118.3, 5.4), (-0.9, 118.9, 4.6), (-0.6, 119.9, 4.0), (-0.5, 121.0, 3.8)], [0.06, 0.045])], **within)
    a.add('Right hepatic artery', proper, [(-1.95, 117.4, 4.7), (-2.7, 117.7, 4.75), (-3.8, 118.5, 4.75), (-5.3, 120.0, 4.7), (-6.4, 121.8, 4.4)], [0.14, 0.13, 0.11, 0.08, 0.055], [([(-3.8, 118.5, 4.75), (-5.4, 118.0, 5.75), (-6.9, 116.9, 6.75), (-8.0, 115.4, 7.2)], [0.09, 0.055]), ([(-2.9, 117.8, 4.75), (-4.7, 118.2, 3.0), (-6.2, 119.2, 0.95), (-7.1, 120.4, -1.3), (-7.6, 121.2, -3.0)], [0.1, 0.08, 0.05]), ([(-4.7, 118.2, 3.0), (-6.3, 117.3, 2.75), (-8.0, 115.9, 2.65), (-9.4, 114.0, 3.0)], [0.08, 0.05]), ([(-3.0, 117.8, 4.75), (-3.5, 116.7, 5.1), (-4.0, 115.8, 5.6)], [0.06, 0.05]), ([(-6.0, 117.55, 6.15), (-6.5, 118.7, 7.2), (-7.2, 119.5, 7.7)], [0.06, 0.045])], **within)
    a.add('Gastroduodenal artery', 'Common hepatic artery', [(-1.5, 115.0, 4.35), (-1.9, 114.2, 3.5), (-2.3, 113.1, 3.0), (-2.7, 112.3, 3.9), (-3.0, 111.6, 4.8)], [0.17, 0.16, 0.15, 0.14, 0.13], **one)
    a.add('Superior mesenteric artery', main, [(0.85, 114.0, 1.5), (0.8, 113.3, 2.7), (0.65, 112.0, 3.15), (0.55, 110.5, 3.45), (0.5, 109.0, 4.35), (0.35, 107.5, 5.8), (0.1, 105.8, 6.3), (-0.3, 104.0, 4.85), (-1.2, 102.0, 3.9), (-2.7, 99.9, 2.4), (-4.4, 98.0, 2.6), (-5.2, 97.3, 2.8)], [0.36, 0.35, 0.33, 0.32, 0.3, 0.28, 0.26, 0.24, 0.2, 0.16, 0.12, 0.1], mesentery_branches(), paired=False, muscles=False, k=0.08)
    upper = 'Superior mesenteric artery'
    a.add('Inferior pancreaticoduodenal artery', upper, [(0.55, 110.7, 3.4), (-0.1, 110.5, 2.95), (-0.9, 110.0, 2.65), (-1.6, 109.0, 2.7)], [0.1, 0.09, 0.08], **one)
    a.add('Anterior inferior pancreaticoduodenal artery', 'Inferior pancreaticoduodenal artery', [(-1.6, 109.0, 2.7), (-1.6, 107.4, 3.6), (-2.6, 107.5, 5.0), (-3.9, 108.4, 5.2), (-4.4, 109.8, 5.1), (-4.0, 111.0, 5.1), (-3.0, 111.6, 4.85)], [0.08, 0.075, 0.07], [([(-4.35, 109.4, 5.1), (-5.0, 109.7, 4.2)], 0.05), ([(-3.4, 107.9, 5.15), (-4.3, 107.3, 4.6)], 0.05)], **one)
    a.add('Middle colic artery', upper, [(0.5, 109.6, 3.9), (-0.4, 109.7, 4.9), (-1.9, 109.7, 5.4), (-3.4, 109.8, 5.4), (-4.8, 109.85, 5.2)], [0.14, 0.13, 0.12, 0.11, 0.1], [([(-0.4, 109.7, 4.9), (0.9, 109.9, 5.4), (2.3, 110.2, 5.3), (3.6, 110.5, 4.9)], [0.1, 0.08])], **one)
    a.add('Right colic artery', upper, [(-0.2, 104.5, 5.3), (-1.3, 104.0, 4.2), (-2.7, 103.7, 2.9), (-4.6, 103.5, 1.1), (-6.4, 103.6, 1.0)], [0.13, 0.12, 0.12, 0.11, 0.1], [([(-5.2, 103.5, 1.0), (-6.3, 104.9, 1.6), (-6.7, 106.2, 2.5)], [0.09, 0.08])], **one)
    a.add('Ileocolic artery', upper, [(-0.8, 102.9, 4.3), (-2.4, 101.4, 3.5), (-4.0, 100.2, 1.95), (-5.2, 99.0, 1.95)], [0.16, 0.15, 0.14, 0.13], **one); low = 'Ileocolic artery'
    a.add('Colic branch of ileocolic artery', low, [(-5.2, 99.0, 1.95), (-6.0, 99.7, 1.9), (-6.4, 101.2, 1.6), (-6.45, 102.8, 1.3)], [0.1, 0.09, 0.08], [([(-5.9, 99.5, 1.95), (-6.0, 98.6, 2.0), (-6.1, 97.5, 2.2)], [0.07, 0.05])], **one)
    a.add('Ileal branch of ileocolic artery', low, [(-5.2, 99.0, 3.2), (-5.3, 98.0, 3.1), (-4.9, 97.3, 3.3), (-4.4, 97.6, 3.55)], [0.09, 0.08, 0.075], **one)
    a.add('Appendicular artery', low, [(-5.1, 99.1, 3.2), (-5.6, 97.6, 1.9), (-5.7, 96.0, 1.7), (-5.2, 94.7, 1.9), (-4.1, 93.7, 2.4), (-2.9, 94.0, 2.9)], [0.07, 0.065, 0.06, 0.05], [([(-5.4, 94.95, 1.8), (-5.4, 94.2, 2.2)], 0.045), ([(-4.4, 93.9, 2.3), (-4.4, 93.3, 2.5)], 0.045)], **one)
    a.add('Inferior mesenteric artery', main, [(1.0, 106.4, 3.0), (1.6, 105.4, 3.8), (1.95, 103.6, 3.9), (2.05, 101.4, 3.6), (2.0, 99.4, 3.1), (1.75, 97.6, 2.5)], [0.21, 0.2, 0.19, 0.18, 0.17, 0.16], **one); lower = 'Inferior mesenteric artery'
    a.add('Left colic artery', lower, [(1.9, 104.3, 3.9), (2.9, 104.4, 3.3), (4.0, 104.7, 2.6), (4.9, 105.0, 2.2)], [0.13, 0.12, 0.12, 0.11], **one)
    a.add('Ascending branch of left colic artery', 'Left colic artery', [(4.9, 105.0, 2.2), (5.7, 106.4, 2.0), (6.3, 108.2, 2.1), (6.9, 110.0, 2.5)], [0.1, 0.09, 0.08], **one); a.add('Descending branch of left colic artery', 'Left colic artery', [(4.9, 105.0, 1.6), (5.6, 103.9, 1.1), (6.3, 102.6, 0.3), (7.0, 101.2, 0.9)], [0.1, 0.09, 0.08], **one)
    ends = [(7.1, 98.2, 1.9), (6.3, 95.2, 2.4), (4.9, 94.4, 2.4), (3.6, 95.0, 1.9)]
    a.add('Sigmoid arteries', lower, [(2.05, 101.6, 3.65), (3.6, 100.8, 2.7), (5.5, 99.6, 2.1), ends[0]], [0.1, 0.09, 0.08], [([(2.05, 100.3, 3.4), (3.8, 98.8, 2.4), (5.3, 96.9, 2.3), ends[1]], [0.1, 0.09, 0.08], lower), ([(2.0, 99.0, 3.0), (3.4, 97.4, 2.2), (4.4, 95.8, 2.3), ends[2]], [0.09, 0.08], lower), ([(1.9, 98.4, 2.8), (2.9, 96.6, 1.9), ends[3]], [0.09, 0.08], lower), ([ends[0], (7.0, 96.6, 2.1), ends[1], (5.6, 94.6, 2.45), ends[2], (4.2, 94.4, 2.2), ends[3]], 0.075)], **one)
    a.add('Superior rectal artery', lower, [(1.75, 97.6, 2.5), (1.35, 96.1, 1.4), (0.8, 94.6, -0.6), (0.3, 92.9, -2.5), (0.05, 91.0, -4.9), (0.0, 89.6, -6.4)], [0.15, 0.14, 0.13, 0.12, 0.11], [(s, [0.09, 0.08, 0.06]) for s in both([(0.0, 89.9, -6.1), (0.9, 88.8, -6.5), (1.7, 87.2, -6.3), (1.9, 85.4, -5.8), (1.7, 83.9, -5.3)])], **one)
    inner_edge = [(-6.2, 98.4, 2.3), (-6.4, 100.3, 1.9), (-6.75, 103.4, 2.2), (-6.7, 106.2, 2.7), (-6.0, 108.4, 4.0), (-4.7, 109.85, 5.1), (-2.4, 110.0, 5.7), (0, 109.9, 6.0), (3.0, 110.45, 5.6), (5.6, 111.3, 4.6), (7.4, 111.9, 3.0), (7.6, 110.6, 1.9), (7.75, 107.5, 1.5), (7.4, 104.0, 1.4), (7.15, 100.8, 1.6), (7.1, 98.0, 1.9)]
    stub = lambda at, by: ([at, vec(at) + by], 0.055)
    a.add('Marginal artery of colon', None, inner_edge, [0.085], [stub(at, by) for at, by in (((-6.7, 101.8, 2.3), (-0.7, 0.1, -0.1)), ((-6.72, 104.8, 2.4), (-0.7, 0.1, 0)), ((-3.5, 109.95, 5.4), (-0.1, -0.7, 0.4)), ((-1.2, 109.95, 5.9), (0, -0.7, 0.3)), ((1.5, 110.15, 5.85), (0, -0.7, 0.3)), ((4.3, 110.85, 5.2), (0.1, -0.7, 0.4)), ((7.7, 109.0, 1.7), (0.7, 0, -0.1)), ((7.6, 105.7, 1.45), (0.7, 0, -0.1)), ((7.3, 102.4, 1.5), (0.7, 0, -0.1)))], fixed=(), **one)
def mesentery_branches():
    """the arteries to the small bowel: a fan of a dozen in the mesentery, joined by arches near the gut"""
    rim = curve([(6.6, 107.0, 0), (7.0, 104.0, 0), (6.9, 100.5, 0), (6.6, 97.2, 0), (5.6, 94.3, 0), (3.6, 92.2, 0), (0.8, 90.6, 0), (-2.0, 90.6, 0), (-4.0, 92.2, 0), (-5.0, 94.4, 0)], count=13)[0]
    root = curve([(0.35, 107.6, 5.7), (0.1, 105.8, 6.25), (-0.3, 104.0, 4.85), (-1.2, 102.0, 3.9), (-2.7, 99.9, 2.4), (-4.6, 97.8, 2.6)], count=13)[0]; high = lambda q: numpy.interp(q[1], root[::-1, 1], root[::-1, 2])
    def sit(q, s): low = numpy.interp(abs(q[0]), [0, 2.2, 3.6, 5, 7, 9], [4.1, 3.9, 2.6, 2.0, 1.8, 1.7]); return vec(q[0], q[1], low + (max(high(q), low) - low) * (1 - s) ** 1.6)          # from the artery in front of the duodenum back to the wall behind the coils
    out, ends = [], []; between = dict(organs=False)          # in the fold the coils hang on
    for k, (r, e) in enumerate(zip(root, rim)):
        end = r + (e - r) * 0.72; ends.append(sit(end, 1)); out.append(([sit(r + (end - r) * s, s) for s in (0.12, 0.4, 0.7, 1.0)], [0.11, 0.09, 0.075], between))
    ends = numpy.array(ends); middle = (rim[:-1] + rim[1:]) / 2; base = (root[:-1] + root[1:]) / 2
    for k in range(len(ends) - 1):          # an arch between each two, and a straight vessel on from its top
        top = sit(base[k] + (middle[k] - base[k]) * 0.8, 1); out.append(([ends[k], (ends[k] + top) / 2 + (top - (ends[k] + ends[k + 1]) / 2) * 0.35, top, (ends[k + 1] + top) / 2 + (top - (ends[k] + ends[k + 1]) / 2) * 0.35, ends[k + 1]], [0.07], between)); out.append(([top, sit(base[k] + (middle[k] - base[k]) * 0.9, 1)], [0.055], between))
    return out


# ---- the kidneys, the adrenal glands and what goes down to the gonads: each side as it is
def kidneys(a):
    main, one = 'Abdominal aorta', dict(paired=False, muscles=False, organs=False)
    a.add('Left renal artery', main, [(1.2, 111.5, 1.9), (2.4, 111.45, 1.25), (3.4, 111.3, 0.55)], [0.31, 0.3, 0.28], **one)
    a.add('Left anterior branch of renal artery', 'Left renal artery', [(3.4, 111.3, 0.55), (4.3, 111.75, 0.35), (4.9, 111.9, -0.2), (5.5, 111.8, -0.85)], [0.19, 0.17, 0.14, 0.09], [([(4.6, 111.9, 0.1), (5.0, 112.6, -0.4), (5.4, 113.3, -1.1)], [0.11, 0.08]), ([(4.5, 111.8, 0.2), (5.1, 110.9, -0.2), (5.7, 110.2, -0.75)], [0.11, 0.08])], **one)
    a.add('Left posterior branch of renal artery', 'Left renal artery', [(3.4, 111.3, 0.55), (4.0, 111.6, -0.35), (4.7, 111.7, -1.3), (5.3, 111.3, -2.0)], [0.15, 0.14, 0.12, 0.08], [([(4.6, 111.7, -1.2), (5.0, 110.4, -1.7), (5.4, 109.7, -1.8)], [0.09, 0.07])], **one)
    a.add('Right renal artery', main, [(0.4, 111.5, 1.6), (-0.6, 111.0, 0.8), (-1.8, 110.4, 0.35), (-2.9, 109.75, 0.45)], [0.3, 0.29, 0.28, 0.27], **one)
    a.add('Right anterior branch of renal artery', 'Right renal artery', [(-2.9, 109.75, 0.5), (-3.9, 109.95, 0.4), (-4.6, 110.05, -0.1), (-5.2, 109.95, -0.75)], [0.19, 0.17, 0.14, 0.09], [([(-4.2, 110.0, 0.25), (-4.7, 110.8, -0.3), (-5.1, 111.5, -1.0)], [0.11, 0.08]), ([(-4.1, 110.0, 0.3), (-4.8, 109.1, -0.1), (-5.4, 108.4, -0.65)], [0.11, 0.08])], **one)
    a.add('Right posterior branch of renal artery', 'Right renal artery', [(-2.9, 109.75, 0.5), (-3.6, 109.9, -0.3), (-4.3, 109.9, -1.2), (-5.0, 109.5, -1.9)], [0.15, 0.14, 0.12, 0.08], [([(-4.2, 109.9, -1.1), (-4.7, 108.7, -1.6), (-5.1, 107.9, -1.7)], [0.09, 0.07])], **one)
    a.add('Left inferior suprarenal artery', 'Left renal artery', [(2.9, 111.4, 0.9), (3.2, 112.9, 0.2), (3.5, 114.2, -0.8), (4.0, 115.3, -1.3)], [0.07, 0.065, 0.055], [([(3.3, 113.4, -0.2), (4.1, 114.2, -1.0), (4.9, 114.9, -1.4)], [0.055, 0.045]), ([(3.5, 114.2, -0.8), (3.1, 115.2, -1.3), (3.0, 116.2, -1.6)], [0.05, 0.045])], paired=False, muscles=False)
    a.add('Right inferior suprarenal artery', 'Right renal artery', [(-2.6, 109.95, 0.5), (-3.0, 111.2, -0.1), (-3.3, 112.6, -0.7), (-3.7, 113.8, -1.0)], [0.07, 0.065, 0.055], [([(-3.1, 111.8, -0.4), (-3.9, 112.6, -0.7), (-4.7, 113.3, -0.9)], [0.055, 0.045]), ([(-3.3, 112.6, -0.7), (-3.0, 113.8, -1.1), (-2.9, 114.8, -1.4)], [0.05, 0.045])], paired=False, muscles=False)
    cord = [(5.35, 94.0, 1.9), (5.75, 91.0, 3.6), (5.4, 89.2, 4.9), (4.2, 87.6, 5.95), (2.95, 86.0, 6.6), (2.35, 84.0, 6.75), (2.3, 81.6, 6.3), (2.35, 79.0, 5.6), (2.4, 77.0, 5.4), (2.35, 75.9, 5.7)]; his = [0.085, 0.08, 0.08, 0.075, 0.075, 0.07]
    a.add('Left testicular artery', main, [(1.3, 109.0, 2.9), (2.2, 107.2, 3.0), (3.2, 104.3, 2.4), (4.2, 100.5, 1.9), (4.9, 97.0, 1.6), *cord], his, paired=False, only='male', organs=False); a.add('Right testicular artery', main, [(0.4, 109.3, 3.0), (-0.9, 108.5, 3.35), (-2.2, 107.0, 3.1), (-3.2, 104.3, 2.4), (-4.2, 100.5, 1.9), (-4.9, 97.0, 1.6), *mirrored(cord)], his, paired=False, only='male', organs=False)
    pelvic = [(4.4, 97.0, 1.95), (4.5, 95.0, 2.0), (4.4, 93.0, 2.1), (3.9, 91.4, 1.2), (4.3, 90.7, -0.2), (5.1, 90.4, -0.9), (4.7, 89.6, -1.15)]; hers = [0.08, 0.08, 0.075, 0.07]
    a.add('Left ovarian artery', main, [(1.3, 109.0, 2.9), (2.2, 107.2, 3.0), (3.2, 104.3, 2.4), (4.1, 100.5, 1.9), *pelvic], hers, paired=False, only='female', organs=False); a.add('Right ovarian artery', main, [(0.4, 109.3, 3.0), (-0.9, 108.5, 3.35), (-2.2, 107.0, 3.1), (-3.2, 104.3, 2.4), (-4.1, 100.5, 1.9), *mirrored(pelvic)], hers, paired=False, only='female', organs=False)


# ---- the pelvis
def pelvis(a):
    a.add('Left common iliac artery', 'Abdominal aorta', [(0.85, 103.3, 3.0), (1.5, 101.9, 2.8), (2.35, 100.0, 2.1), (3.0, 98.2, 1.25)], [0.62, 0.57, 0.54, 0.52], paired=False, muscles=False); a.add('Right common iliac artery', 'Abdominal aorta', [(0.6, 103.3, 3.0), (-0.3, 102.1, 3.35), (-1.6, 100.3, 2.8), (-2.6, 98.9, 1.8), (-3.0, 98.2, 1.25)], [0.62, 0.57, 0.55, 0.53, 0.52], paired=False, muscles=False)
    a.add('Left external iliac artery', 'Left common iliac artery', [(3.0, 98.2, 1.25), (3.7, 96.3, 0.6), (4.0, 94.0, 0.9), (4.3, 91.8, 2.0), (4.6, 90.2, 3.2), (4.85, 88.9, 4.0)], [0.48, 0.46, 0.45, 0.44, 0.44, 0.43], organs=False)
    a.add('Left internal iliac artery', 'Left common iliac artery', [(3.0, 98.2, 1.25), (3.2, 96.7, 0.1), (3.4, 95.2, -0.8), (3.35, 94.1, -1.4)], [0.34, 0.31, 0.29, 0.27])
    a.add('Left anterior division of internal iliac artery', 'Left internal iliac artery', [(3.35, 94.1, -1.4), (3.5, 93.2, -1.6), (3.65, 92.3, -1.8)], [0.22, 0.2, 0.18]); a.add('Left posterior division of internal iliac artery', 'Left internal iliac artery', [(3.35, 94.1, -1.4), (3.45, 93.6, -2.0), (3.6, 93.1, -2.6)], [0.23, 0.22, 0.21])
    front, rear = 'Left anterior division of internal iliac artery', 'Left posterior division of internal iliac artery'
    a.add('Left superior gluteal artery', rear, [(3.6, 93.1, -2.6), (4.2, 92.1, -3.7), (5.1, 91.1, -4.8), (6.2, 91.6, -5.9), (7.4, 92.9, -5.6), (8.8, 94.1, -4.4), (10.2, 94.6, -2.6)], [0.2, 0.19, 0.18, 0.15, 0.12, 0.1, 0.07], [([(6.0, 91.5, -5.8), (6.7, 93.2, -6.6), (7.0, 95.0, -6.8)], [0.1, 0.07]), ([(7.3, 92.8, -5.6), (8.4, 95.5, -5.0), (9.6, 97.4, -3.9)], [0.09, 0.06])])
    a.add('Left inferior gluteal artery', front, [(3.65, 92.3, -1.8), (4.0, 90.8, -3.2), (4.6, 89.0, -4.9), (5.3, 87.4, -6.2), (5.9, 85.4, -6.7), (6.5, 83.2, -6.5), (6.9, 81.0, -6.0)], [0.17, 0.16, 0.15, 0.13, 0.11, 0.09, 0.07], [([(5.4, 87.2, -6.3), (6.4, 87.8, -7.1), (7.2, 88.6, -7.4)], [0.08, 0.06])])
    a.add('Left internal pudendal artery', front, [(3.6, 92.4, -1.75), (3.75, 90.6, -3.2), (4.2, 88.6, -4.9), (4.5, 87.1, -5.75), (4.75, 85.7, -5.2), (4.6, 84.0, -4.4), (4.4, 82.7, -3.3), (3.9, 82.2, -2.0), (3.0, 82.0, -0.5)], [0.12, 0.12, 0.11, 0.11, 0.1, 0.1, 0.1, 0.09, 0.08])
    a.add('Left obturator artery', front, [(3.6, 92.5, -1.7), (4.3, 90.6, -1.4), (4.75, 88.8, -0.5), (4.5, 87.3, 0.6), (4.0, 86.0, 1.3), (3.7, 85.1, 1.7), (3.6, 84.2, 2.2)], [0.11, 0.1, 0.1, 0.09, 0.08])
    a.add('Left inferior epigastric artery', 'Left external iliac artery', [(5.3, 89.3, 3.4), (5.2, 89.6, 5.0), (4.7, 90.9, 6.2), (4.3, 93.5, 7.4), (4.0, 97.5, 8.4), (3.8, 102, 9.0), (3.5, 107.0, 9.5)], [0.12, 0.11, 0.1, 0.1, 0.09, 0.08, 0.06])
    a.add('Left deep artery of penis', 'Left internal pudendal artery', [(3.0, 82.0, -0.5), (2.0, 81.2, -0.8), (1.35, 81.35, 0.4), (0.72, 81.9, 2.2), (0.6, 82.15, 4.2), (0.6, 81.85, 5.85), (0.6, 80.8, 7.45), (0.6, 79.2, 8.6), (0.55, 77.6, 9.25)], [0.07, 0.07, 0.065, 0.055], only='male', clear=False)
    a.add('Left dorsal artery of penis', 'Left internal pudendal artery', [(3.0, 82.0, -0.5), (1.9, 82.3, 1.4), (0.8, 82.75, 2.7), (0.42, 82.98, 4.2), (0.42, 82.75, 6.2), (0.42, 81.5, 8.05), (0.42, 79.6, 9.35), (0.42, 78.1, 9.95)], [0.075, 0.07, 0.065, 0.055], only='male', muscles=False)


# ---- the leg
def leg(a):
    a.add('Left femoral artery', 'Left external iliac artery', [(4.85, 88.9, 4.0), (5.05, 87.3, 4.5), (5.3, 85.3, 4.75), (5.7, 82.6, 4.5), (6.4, 78.8, 4.1), (6.9, 74.0, 3.6), (7.1, 69.0, 2.7), (7.0, 64.0, 1.5), (6.8, 60.0, 0.2), (6.8, 57.5, -0.9), (6.9, 55.9, -1.7)], [0.44, 0.43, 0.42, 0.4, 0.39, 0.38, 0.37, 0.36, 0.36, 0.35, 0.35], organs=False)
    main = 'Left femoral artery'
    a.add('Left popliteal artery', main, [(6.9, 55.9, -1.7), (7.3, 53.0, -3.2), (7.7, 50.0, -4.7), (7.85, 47.0, -5.8), (7.85, 44.0, -6.35), (7.95, 41.5, -6.0), (8.3, 39.3, -5.4), (8.5, 37.8, -5.05)], [0.34, 0.33, 0.32, 0.31, 0.3, 0.29, 0.28, 0.27])
    a.add('Left deep femoral artery', main, [(5.55, 84.2, 4.55), (6.5, 82.3, 3.2), (7.5, 79.8, 2.1), (8.4, 76.5, 1.3), (8.9, 72.0, 0.6), (9.0, 67.0, -0.2), (8.9, 63.0, -1.4), (8.8, 59.5, -2.4)], [0.33, 0.31, 0.29, 0.26, 0.23, 0.19, 0.15, 0.11])
    deep = 'Left deep femoral artery'
    a.add('Left medial circumflex femoral artery', deep, [(6.2, 82.8, 3.5), (6.9, 83.0, 1.9), (7.4, 82.5, 0.2), (8.3, 82.2, -1.6), (9.6, 82.7, -3.0), (10.7, 84.2, -3.5), (10.7, 85.8, -3.2)], [0.17, 0.16, 0.15, 0.14, 0.12, 0.1, 0.08], [([(8.2, 82.2, -1.4), (7.6, 80.9, -2.8), (7.6, 79.0, -3.6)], [0.09, 0.07])])
    a.add('Left lateral circumflex femoral artery', deep, [(6.3, 82.6, 3.4), (7.8, 82.7, 3.2), (9.7, 82.4, 2.6), (11.8, 81.8, 1.8), (13.6, 81.3, 0.5), (14.3, 81.0, -1.4), (13.8, 80.9, -3.3)], [0.19, 0.18, 0.17, 0.14, 0.12, 0.1, 0.07], [([(9.2, 82.5, 2.8), (10.9, 84.1, 2.7), (12.4, 86.2, 2.3)], [0.12, 0.08])])
    a.add('Left descending branch of lateral circumflex femoral artery', 'Left lateral circumflex femoral artery', [(9.0, 82.5, 2.8), (10.0, 79.5, 2.3), (10.9, 77.0, 1.9), (11.2, 74.5, 2.4), (11.5, 71.0, 2.9), (11.6, 68.0, 2.8), (11.6, 61.0, 2.2), (11.4, 54.5, 1.6), (11.3, 50.3, 1.1)], [0.14, 0.13, 0.13, 0.12, 0.12, 0.11, 0.1, 0.08, 0.06])
    through = [([(x, y, z), (x + 1.2, y - 0.3, z - 1.8), (x + 2.8, y - 0.3, z - 3.0), (x + 4.4, y + 0.2, z - 2.6)], [0.12, 0.11, 0.07], deep) for x, y, z in ((8.2, 77.6, 1.5), (8.8, 73.0, 0.75), (9.0, 68.0, 0.0), (8.9, 63.2, -1.3))]
    a.add('Left perforating femoral arteries', deep, *through[0][:2], through[1:] + [(LINES[deep][0][0][int(0.28 * len(LINES[deep][0][0])):int(0.87 * len(LINES[deep][0][0])):8], 0.08)])
    a.add('Left superficial epigastric artery', main, [(5.3, 85.6, 4.75), (5.1, 86.4, 5.9), (5.6, 88.6, 6.9), (6.5, 92.0, 8.2), (7.0, 96.5, 9.2), (6.9, 101.0, 9.7), (6.5, 105.5, 9.9)], [0.08, 0.075, 0.07, 0.065, 0.05], muscles=False)
    a.add('Left superficial external pudendal artery', main, [(5.3, 85.2, 4.75), (4.6, 85.2, 5.8), (3.4, 84.9, 6.5), (2.2, 84.2, 6.95), (1.5, 82.9, 6.9)], [0.075, 0.07, 0.065, 0.05], [([(3.0, 84.7, 6.65), (3.3, 82.8, 6.5), (3.2, 80.6, 6.2)], 0.05)], muscles=False)
    a.add('Left deep external pudendal artery', main, [(5.5, 84.3, 4.7), (4.6, 83.6, 5.3), (3.6, 83.0, 5.7), (2.7, 82.4, 5.8)], [0.075, 0.07, 0.055])
    # round the knee
    ring = [(8.4, 47.3, 2.2), (6.9, 46.7, 1.8), (6.1, 45.0, 1.5), (6.8, 43.2, 1.5), (8.4, 42.2, 1.9), (10.0, 43.2, 1.4), (10.8, 45.0, 1.2), (10.0, 46.7, 1.6)]; knee = 'Left popliteal artery'
    a.add('Left superior medial genicular artery', knee, [(7.6, 50.2, -4.6), (6.2, 50.2, -4.4), (4.9, 49.6, -3.0), (4.4, 48.6, -1.0), (5.0, 47.6, 0.8), (6.4, 46.3, 1.7)], [0.12, 0.115, 0.11, 0.1, 0.08, 0.06]); a.add('Left superior lateral genicular artery', knee, [(7.8, 50.4, -4.5), (9.2, 50.6, -4.2), (10.8, 50.0, -2.7), (11.8, 48.8, -0.8), (11.4, 47.4, 0.6), (10.3, 46.4, 1.5)], [0.12, 0.115, 0.11, 0.1, 0.08, 0.06])
    a.add('Left middle genicular artery', knee, [(7.85, 47.0, -5.8), (7.7, 46.6, -4.9), (7.6, 45.8, -3.9), (7.55, 44.9, -3.2)], [0.08, 0.075, 0.055], [([(7.7, 46.7, -5.0), (6.6, 46.9, -5.4), (5.6, 47.0, -5.5)], [0.055, 0.045]), ([(7.7, 46.7, -5.0), (8.9, 46.9, -5.2), (9.9, 47.0, -5.2)], [0.055, 0.045])], muscles=False)
    a.add('Left inferior medial genicular artery', knee, [(7.85, 43.2, -6.35), (6.4, 42.5, -6.2), (4.6, 41.5, -5.0), (3.6, 40.9, -2.8), (4.1, 41.0, -0.4), (5.6, 42.0, 1.0), (6.7, 43.3, 1.5)], [0.115, 0.11, 0.1, 0.09, 0.08, 0.07, 0.06]); a.add('Left inferior lateral genicular artery', knee, [(7.9, 44.4, -6.3), (9.3, 44.1, -6.2), (11.0, 43.6, -5.0), (11.9, 43.3, -3.0), (11.5, 43.2, -0.8), (10.4, 43.3, 0.9)], [0.115, 0.11, 0.1, 0.09, 0.08, 0.06])
    a.add('Left anterior tibial artery', knee, [(8.5, 37.8, -5.05), (9.2, 37.6, -4.0), (9.75, 37.0, -2.6), (10.0, 35.0, -1.8), (10.0, 31.0, -1.6), (9.7, 25.0, -1.9), (9.1, 18.0, -2.0), (8.3, 12.8, -1.8), (7.6, 9.6, -1.2), (7.45, 8.4, -0.6)], [0.2, 0.19, 0.18, 0.18, 0.17, 0.16, 0.16, 0.15, 0.15, 0.14])
    a.add('Left patellar anastomosis', None, [*ring, ring[0]], [0.06], [([(9.85, 36.4, -2.2), (10.1, 38.4, -0.6), (9.9, 40.6, 0.7), (9.4, 42.5, 1.6)], [0.065, 0.055], 'Left anterior tibial artery')], fixed=(), muscles=False)
    a.add('Left posterior tibial artery', knee, [(8.5, 37.8, -5.05), (8.2, 35.5, -5.2), (7.7, 31.0, -5.1), (7.0, 25.0, -5.0), (6.2, 18.0, -4.9), (5.6, 12.0, -5.0), (5.35, 8.8, -5.0), (5.5, 6.4, -4.5), (5.95, 4.9, -3.6), (6.3, 4.2, -2.9)], [0.25, 0.24, 0.23, 0.21, 0.2, 0.19, 0.18, 0.17, 0.16, 0.15])
    behind = 'Left posterior tibial artery'
    a.add('Left fibular artery', behind, [(8.35, 36.6, -5.1), (9.2, 34.6, -5.5), (10.0, 31.0, -5.8), (10.2, 25.0, -5.9), (9.8, 18.0, -5.9), (9.4, 11.5, -6.1), (9.3, 8.0, -6.3), (9.4, 6.0, -6.7)], [0.18, 0.17, 0.16, 0.14, 0.12, 0.1, 0.09, 0.08])
    a.add('Left calcaneal branches of fibular artery', 'Left fibular artery', [(9.4, 6.0, -6.7), (9.1, 5.0, -7.6), (8.4, 4.3, -8.5)], [0.065, 0.06, 0.05], [([(9.35, 5.7, -6.9), (9.5, 4.4, -6.9), (9.4, 3.2, -7.1)], [0.055, 0.045])], muscles=False); a.add('Left calcaneal branches of posterior tibial artery', behind, [(5.45, 6.8, -4.6), (5.4, 5.6, -5.7), (5.7, 4.6, -7.0), (6.4, 4.0, -8.0)], [0.065, 0.06, 0.05], [([(5.5, 5.2, -6.2), (5.7, 3.7, -6.4), (6.2, 2.5, -6.6)], [0.055, 0.045])], muscles=False)
FOOT = legbones.METATARSALS; TOE_WIDTHS = [[0.72, 0.6, 0.45], [0.42, 0.36, 0.3], [0.4, 0.34, 0.28], [0.4, 0.33, 0.28], [0.4, 0.34, 0.28]]
def toe(k, side, face, reach=0.95): return list(digits(legbones.TOE_JOINTS[k], TOE_WIDTHS[k], (0, 1, 0), side, face, reach))
def gap_of_foot(k, shares, off): return between_rays(FOOT[k], FOOT[k + 1], shares, off)
def foot(a):
    soft = dict(muscles=False); front, behind = 'Left anterior tibial artery', 'Left posterior tibial artery'
    a.add('Left dorsalis pedis artery', front, [(7.45, 8.4, -0.6), (7.6, 7.5, 0.8), (7.75, 6.7, 2.0), (7.95, 6.0, 3.0), (8.1, 5.4, 3.9)], [0.14, 0.14, 0.13, 0.12, 0.11], **soft); top = 'Left dorsalis pedis artery'
    a.add('Left lateral tarsal artery', top, [(7.55, 7.8, 0.4), (8.6, 7.2, 0.5), (9.8, 6.2, 0.6), (10.7, 5.2, 0.5), (11.4, 4.3, 0.5)], [0.08, 0.075, 0.07, 0.06], **soft); a.add('Left arcuate artery', top, [(7.9, 6.1, 2.9), (8.8, 6.2, 2.7), (9.9, 5.8, 2.4), (10.9, 5.0, 1.9), (11.7, 4.1, 1.4)], [0.09, 0.085, 0.08, 0.07], **soft)
    a.add('Left deep plantar artery', top, [(8.1, 5.4, 3.9), (8.05, 4.5, 4.0), (8.1, 3.5, 3.7), (8.35, 2.95, 3.2)], [0.1, 0.095, 0.09], **soft)
    a.add('Left medial plantar artery', behind, [(6.3, 4.2, -2.9), (6.55, 3.6, -1.6), (6.6, 3.2, 0.0), (6.55, 2.9, 1.2)], [0.1, 0.095, 0.09], **soft); a.add('Left superficial medial plantar artery', 'Left medial plantar artery', [(6.55, 2.9, 1.2), (6.35, 2.3, 3.0), (6.2, 1.8, 5.4), (6.3, 1.5, 7.6)], [0.075, 0.07, 0.055], **soft)
    a.add('Left lateral plantar artery', behind, [(6.3, 4.2, -2.9), (7.0, 3.0, -2.2), (8.2, 1.9, -1.5), (9.6, 1.5, -0.7), (10.6, 1.7, 0.3)], [0.14, 0.135, 0.13, 0.125, 0.12], **soft)
    a.add('Left plantar arch', 'Left lateral plantar artery', [(10.6, 1.7, 0.3), (11.0, 2.1, 1.6), (10.5, 2.5, 2.5), (9.5, 2.8, 2.9), (8.4, 2.9, 3.1)], [0.12, 0.115, 0.11, 0.1], **soft); arch = 'Left plantar arch'
    outward = {k: 1 if toe(k, 1, 1)[0][0] > toe(k, -1, 1)[0][0] else -1 for k in range(5)}          # the side of each toe away from the big one
    along = lambda name, low, high, every=5: LINES[name][0][0][int(low * len(LINES[name][0][0])):max(int(high * len(LINES[name][0][0])), 3):every]
    tops = {k: gap_of_foot(k, [0.18, 0.45, 0.75, 1.0], (0, 0.45, 0)) for k in range(4)}; unders = {k: gap_of_foot(k, [0.22, 0.5, 0.8], (0, -0.55, 0)) for k in range(4)}; webs = {k: gap_of_foot(k, [1.0], (0, -0.7, 0.1))[0] for k in range(4)}
    source = {0: top, 1: 'Left arcuate artery', 2: 'Left arcuate artery', 3: 'Left arcuate artery'}
    a.add('Left dorsal metatarsal arteries', source[1], tops[1], [0.075, 0.055], [(tops[k], [0.075, 0.055], source[k]) for k in (0, 2, 3)] + [(along('Left arcuate artery', 0, 0.95), 0.065)], **soft)
    a.add('Left plantar metatarsal arteries', arch, unders[1], [0.085, 0.07], [(unders[k], [0.085, 0.07], arch) for k in (0, 2, 3)] + [(along(arch, 0.1, 1.0), 0.08)], **soft)
    a.add('Left common plantar digital arteries', 'Left plantar metatarsal arteries', [unders[0][-1], webs[0]], [0.07, 0.06], [([unders[k][-1], webs[k]], [0.07, 0.06], 'Left plantar metatarsal arteries') for k in (1, 2, 3)], **soft)
    joins = [([tops[k][j], (vec(tops[k][j]) + unders[k][j]) / 2, unders[k][j]], 0.05, 'Left dorsal metatarsal arteries') for k in range(4) for j in (0, 2)]
    line, r, start = joins[0]; a.add('Left perforating branches of plantar metatarsal arteries', start, line, r, joins[1:], **soft)
    for name, webs_, parent, face in (('Left dorsal digital arteries of foot', {k: tops[k][-1] for k in range(4)}, 'Left dorsal metatarsal arteries', 1), ('Left proper plantar digital arteries', webs, 'Left common plantar digital arteries', -1)):
        lines = [([webs_[k], *toe(j, s, face)], [0.055, 0.05, 0.04], parent) for k in range(4) for j, s in ((k, outward[k]), (k + 1, -outward[k + 1]))]
        if face < 0: lines += [([(8.2, 2.0, 4.2), (6.6, 1.2, 6.6), *toe(0, -outward[0], face)], [0.055, 0.05, 0.04], 'Left plantar metatarsal arteries'), ([(11.6, 2.0, 2.2), (12.9, 1.2, 4.2), *toe(4, outward[4], face)], [0.055, 0.05, 0.04], arch)]
        line, r, start = lines[0]; a.add(name, start, line, r, lines[1:], voxel=0.034, **soft)


# ---- the lungs: each segment's artery runs beside its bronchus
LUNG_ARTERIES = {      # name -> (the bronchus it follows, its parent, half-width, the side of the bronchus it lies on)
    'Superior lobar artery of right lung': None, 'Middle lobar artery of right lung': None, 'Inferior lobar artery of right lung': None,
    'Apical segmental artery of right lung': ('Apical segmental bronchus of right lung', 'Superior lobar artery of right lung', 0.24, 60), 'Anterior segmental artery of right lung': ('Anterior segmental bronchus of right lung', 'Superior lobar artery of right lung', 0.24, 20), 'Posterior segmental artery of right lung': ('Posterior segmental bronchus of right lung', 'Superior lobar artery of right lung', 0.22, 20),
    'Lateral segmental artery of right lung': ('Lateral segmental bronchus of right lung', 'Middle lobar artery of right lung', 0.2, 0), 'Medial segmental artery of right lung': ('Medial segmental bronchus of right lung', 'Middle lobar artery of right lung', 0.2, 0),
    'Superior segmental artery of right lung': ('Superior segmental bronchus of right lung', 'Inferior lobar artery of right lung', 0.22, 0), 'Medial basal segmental artery of right lung': ('Medial basal segmental bronchus of right lung', 'Inferior lobar artery of right lung', 0.19, 90), 'Anterior basal segmental artery of right lung': ('Anterior basal segmental bronchus of right lung', 'Inferior lobar artery of right lung', 0.21, 0),
    'Lateral basal segmental artery of right lung': ('Lateral basal segmental bronchus of right lung', 'Inferior lobar artery of right lung', 0.21, 0), 'Posterior basal segmental artery of right lung': ('Posterior basal segmental bronchus of right lung', 'Inferior lobar artery of right lung', 0.23, -60),
    'Apical segmental artery of left lung': ('Apicoposterior segmental bronchus of left lung', 'Left pulmonary artery', 0.24, 60), 'Posterior segmental artery of left lung': ([(4.7, 134.2, -2.0), (5.6, 135.6, -3.3), (6.6, 137.0, -4.6), (7.4, 138.2, -5.4)], 'Left pulmonary artery', 0.21, 0), 'Anterior segmental artery of left lung': ('Anterior segmental bronchus of left lung', 'Left pulmonary artery', 0.24, 0),
    'Superior lingular artery of left lung': ('Superior lingular segmental bronchus of left lung', 'Left pulmonary artery', 0.2, 0), 'Inferior lingular artery of left lung': ('Inferior lingular segmental bronchus of left lung', 'Left pulmonary artery', 0.2, 0), 'Superior segmental artery of left lung': ('Superior segmental bronchus of left lung', 'Left pulmonary artery', 0.22, 0),
    'Anterior basal segmental artery of left lung': ('Anterior basal segmental bronchus of left lung', 'Left pulmonary artery', 0.21, 0), 'Medial basal segmental artery of left lung': ('Medial basal segmental bronchus of left lung', 'Left pulmonary artery', 0.2, 180), 'Lateral basal segmental artery of left lung': ('Lateral basal segmental bronchus of left lung', 'Left pulmonary artery', 0.21, 0), 'Posterior basal segmental artery of left lung': ('Posterior basal segmental bronchus of left lung', 'Left pulmonary artery', 0.23, 180)}
def lungs(a):
    bare = dict(clear=False, paired=False); right = 'Right pulmonary artery'
    a.add('Superior lobar artery of right lung', right, [(-2.0, 133.95, -0.3), (-2.9, 134.9, -0.5), (-3.8, 135.6, -0.7), (-4.4, 135.7, -0.8)], [0.45, 0.42, 0.38, 0.33], **bare)
    a.add('Inferior lobar artery of right lung', right, [(-3.4, 133.3, -0.8), (-4.4, 132.2, -1.5), (-5.0, 130.6, -2.2), (-5.4, 128.8, -2.8), (-5.8, 127.2, -3.4)], [0.62, 0.56, 0.5, 0.44, 0.36], **bare)
    a.add('Middle lobar artery of right lung', 'Inferior lobar artery of right lung', [(-4.4, 132.2, -1.5), (-4.8, 131.7, -0.6), (-5.2, 131.0, 0.3)], [0.34, 0.31, 0.28], **bare)
    lines = chest.bronchial_lines()
    for name, plan in LUNG_ARTERIES.items():
        if not plan: continue
        follow, parent, size, turn = plan
        if isinstance(follow, str): branches = [(beside(points, numpy.linspace(first, last, len(points)) + size * numpy.linspace(1.05, 0.5, len(points)), turn=turn), first) for points, first, last in lines[follow]]
        else: branches = [(numpy.array(follow), 0.3), (numpy.array([follow[1], vec(follow[1]) + (1.4, 0.6, -1.2), vec(follow[1]) + (2.4, 0.8, -2.2)]), 0.2), (numpy.array([follow[2], vec(follow[2]) + (-0.6, 1.2, -0.4), vec(follow[2]) + (-1.0, 2.2, -0.9)]), 0.17)]
        thick = branches[0][1]; trunk = branches[0][0][1:]; twigs = [(points[1:] if len(points) > 3 else points, [size * 0.72 * (first / thick + 0.3), 0.085]) for points, first in branches[1:]]
        a.add(name, parent, trunk, [size, size * 0.85, size * 0.6, 0.1], twigs, k=0.08, voxel=0.055, **bare)


def add(body):
    LINES.clear(); a = Vessels(body, 'arteries', CLEAR)
    great_vessels(a); aorta(body, a); neck(a); head(a); orbit(a); brain_(a); arm(a); hand(a); lungs(a); pelvis(a); wall(a); gut(a); kidneys(a); leg(a); foot(a)


# ---- laying them all at once
_work, WORKERS = [], 10
def _one(k): return k, _work[k]()

def many(work, efforts=None):
    """the answers of many pieces of work, done side by side, the longest first"""
    global _work
    _work = work; out = [None] * len(work)
    if not work: return out
    with get_context('fork').Pool(min(len(work), WORKERS)) as pool:
        for k, answer in pool.imap_unordered(_one, sorted(range(len(work)), key=lambda k: -(efforts[k] if efforts else 0))): out[k] = answer
    return out

def depth(line, r, things):
    """[(how deep the wall of a vessel runs into a thing, where, which thing)]"""
    way = numpy.gradient(line, axis=0); way /= numpy.maximum(numpy.linalg.norm(way, axis=1, keepdims=True), 1e-9); one = numpy.cross(way, numpy.where(numpy.abs(way[:, 1:2]) < 0.8, vec(0, 1, 0), vec(1, 0, 0))); one /= numpy.linalg.norm(one, axis=1, keepdims=True); two = numpy.cross(way, one)
    wall = (line[:, None] + (one[:, None] * ROUND[0][None, :, None] + two[:, None] * ROUND[1][None, :, None]) * r[:, None, None]).reshape(-1, 3); out = []
    for k, thing in enumerate(things):
        inside = ((wall > thing.lo) & (wall < thing.hi)).all(1)
        if inside.any(): d = -thing.f(wall[inside]); i = int(d.argmax()); out.append((float(d[i]), wall[inside][i], k))
    return out

def lay_all(body, module, limit=0.1):
    """The vessels of one module laid in waves: each wave lays, side by side, every line whose parent and neighbours are already in place. Prints what could not be laid clear by more than limit, cm"""
    parts, lines, before, start, waves = dict(body.parts), dict(LINES), set(used), time.time(), 0
    while True:
        Vessels.later = {}; Vessels.guessed.clear(); Vessels.drawn.clear(); used.clear(); module.add(body); later, Vessels.later = Vessels.later, None
        if not later: break
        if 'timed' in sys.argv: print(f'  wave {waves + 1}: {len(later)} lines of {len(used)}, at {time.time() - start:.0f} s', flush=True)
        for key, line in zip(later, many([work for work, _ in later.values()], [effort for _, effort in later.values()])): kept[key] = numpy.round(line * 100).astype(numpy.int16)
        waves += 1; body.parts.clear(); body.parts.update(parts); LINES.clear(); LINES.update(lines)
    print(f'{module.__name__}: {len(used)} lines laid in {waves} waves, {time.time() - start:.0f} s', flush=True); used.update(before)
    names = {id(part['shape']): name for name, part in body.parts.items()}; names.update({id(shape): name for name, shape in body.bones.items()}); drawn = [(name, line, r, things + ([beside] if beside else [])) for name, line, r, things, beside in Vessels.drawn]; worst = {}
    for (name, line, r, things), found in zip(drawn, many([lambda line=line, r=r, things=things: depth(line, r, things) for _, line, r, things in drawn])):
        for deep, place, k in found:
            if deep <= limit: continue
            if id(things[k]) not in names:          # another vessel: which? (where two are joined, at the end of one, they may)
                if numpy.linalg.norm(line[[0, -1]] - place, axis=1).min() < r.max() + 0.5: continue
                other = min((n for n in LINES if n != name), key=lambda n: min((numpy.linalg.norm(q - place, axis=1) - w).min() for q, w in LINES[n]))
            pair = name, names.get(id(things[k])) or other
            if deep > worst.get(pair, (0,))[0]: worst[pair] = deep, place
    print(f'{module.__name__}: {len(worst)} places not clear by more than {limit} cm')
    for (name, thing), (deep, place) in sorted(worst.items(), key=lambda one: -one[1][0]): print(f'  {deep:.2f} cm  {name}  in  {thing}  at {", ".join(f"{v:.1f}" for v in place)}')


if __name__ == '__main__':
    import build, arteries          # the module the others import, not this running copy of it
    if 'again' in sys.argv[1:]: arteries.kept.clear()
    arteries.WORKERS = next((int(word) for word in sys.argv[1:] if word.isdigit()), arteries.WORKERS)
    start, body = time.time(), build.Body()
    for name in build.MODULES:
        module = importlib.import_module(name)
        if name in ('arteries', 'veins', 'lymph'): arteries.lay_all(body, module)
        elif name != 'nerves': module.add(body)          # the nerves keep clear of the vessels, not the other way about
        if name == 'legmuscles': print(f'bones, organs and muscles read in {time.time() - start:.0f} s', flush=True)
    numpy.savez_compressed(KEPT, **{key: arteries.kept[key] for key in sorted(arteries.used)}); print(f'{len(arteries.used)} lines kept in {KEPT}, {time.time() - start:.0f} s in all')
