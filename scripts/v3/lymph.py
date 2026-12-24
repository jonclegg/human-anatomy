# The lymphatic organs: spleen, thymus, tonsils, and the lymph nodes, which are small beans strung along the vessels by thin lymph vessels.
# Most nodes are placed by the artery or vein they lie on (arteries.LINES), then moved clear of it and of whatever else is there.
import hashlib
import numpy
from shapes import *
from shapes import _near
import arteries, chest, trunkbones
from arteries import LINES, Vessels, bundle, dome, strand


def by(vessel, shares, off=(0, 0, 0), line=0):
    """places on a vessel at these shares of its length, shifted by off"""
    points = LINES[vessel][line][0]; return [points[int(s * (len(points) - 1))] + vec(off) for s in shares]
def both(points): return [p for q in points for p in (vec(q), vec(q) * (-1, 1, 1))]


class Nodes(Vessels):
    def place(self, points, r):
        """each node pushed clear of bones, organs, vessels and muscles, and of the nodes beside it"""
        points = numpy.array([vec(p) for p in points], float); self.unsure = False; around = self.around(points, r, ()); plan = ('nodes', numpy.round(points, 2).tolist(), round(r, 3), around and hashlib.md5(around[1]).hexdigest()); key = hashlib.md5(repr(plan).encode()).hexdigest()[:12]; arteries.used.add(key)
        def work():
            at = points.copy(); hard = [s for s in self.bones + self.organs + self.muscles + ([around[0]] if around else []) if (s.lo - r <= at.max(0) + 0.8).all() and (s.hi + r >= at.min(0) - 0.8).all()]; gap = r * 0.8 + 0.03
            for _ in range(14):
                moved = False
                for s in hard:
                    d = _near(s, at, r + 0.6); bad = d < gap
                    if bad.any(): at[bad] += slope(s, at[bad]) * numpy.minimum(gap - d[bad], 0.3)[:, None]; moved = True
                for i in range(len(at)):
                    for j in range(i):
                        way = at[i] - at[j]; far = numpy.linalg.norm(way)
                        if far < 2.2 * r: push = (way / max(far, 1e-6) if far > 1e-6 else vec(0, 1, 0)) * (2.2 * r - far) / 2; at[i] += push; at[j] -= push; moved = True
                if not moved: break
                away = at - points; far = numpy.linalg.norm(away, axis=1, keepdims=True); at = points + away * numpy.minimum(1, 1.6 / numpy.maximum(far, 1e-9))
            return at
        return self.laid(key, work, points.copy, len(points))

    def nodes(self, name, points, r=0.24, paired=None, reach=3.6):
        """r: half a node's length. Nodes nearer to each other than reach are joined by a lymph vessel"""
        at = self.place(points, r); self.drawn += [(name, p + numpy.array([[0, -0.05, 0], [0, 0.05, 0]]), numpy.full(2, r * 0.7), self.bones + self.organs, None) for p in at]
        chance = numpy.random.default_rng(int(hashlib.md5(name.encode()).hexdigest()[:6], 16)); beans, threads, joined = [], [], [0]
        for i, p in enumerate(at):
            others = numpy.delete(at, i, 0); toward = unit(others[numpy.linalg.norm(others - p, axis=1).argmin()] - p) if len(others) else vec(0, 1, 0); long = unit(toward + chance.normal(size=3) * 0.35); side = unit(numpy.cross(long, chance.normal(size=3))); deep = numpy.cross(long, side); size = r * chance.uniform(0.85, 1.12)
            beans.append(ellipsoid(p, (size, size * 0.68, size * 0.6), axes=[long, side, deep]).cut(ball(p + side * size * 0.95, size * 0.42), k=size * 0.35))          # the dent is where its artery and vein go in
        for i in range(1, len(at)):          # each to the nearest of those already strung
            far = numpy.linalg.norm(at[joined] - at[i], axis=1); j = joined[int(far.argmin())]; joined.append(i)
            if far.min() < reach: way = at[i] - at[j]; bow = unit(numpy.cross(way, chance.normal(size=3))) * numpy.linalg.norm(way) * 0.09; threads.append(strand([at[j], (2 * at[j] + at[i]) / 3 + bow, (at[j] + 2 * at[i]) / 3 - bow * 0.6, at[i]], [r * 0.2]))
        shape = beans[0].join(*beans[1:]) if len(beans) > 1 else beans[0]
        if threads: shape = shape.join(bundle(threads), k=r * 0.2)
        self.body.add(name, shape, 'organs', 'lymphatic', voxel=max(0.036, r * 0.17), paired=paired)


# ---- the organs
def spleen(body, a):
    """a curved bean under the ribs, long axis along the tenth rib; the stomach, kidney and colon press their shapes into its inner side"""
    # its middle line from the round upper end at the back to the narrow lower end in front, following the ribs
    line = [(6.4, 118.6, -5.2), (7.3, 118.6, -4.7), (8.7, 118.0, -3.9), (9.8, 117.0, -2.4), (10.2, 115.8, -0.4), (10.0, 114.5, 1.6), (9.3, 113.5, 3.4), (8.9, 113.1, 4.2)]; out = unit(vec(0.9, 0.1, -0.35)); long = unit(vec(line[-1]) - line[0]); up = unit(numpy.cross(long, out)); up = up if up[1] > 0 else -up
    widths = [0.9, 2.0, 3.0, 3.4, 3.2, 2.3, 1.1, 0.4]; lump = sweep(line, widths, [0.5, 1.05, 1.6, 1.8, 1.65, 1.2, 0.65, 0.3], side=up)
    # two hollow faces on the inside, for the stomach above and in front and the kidney below and behind, with a ridge between them
    middle = vec(line[3]) * 0.5 + vec(line[4]) * 0.5; lump = lump.cut(ball(middle - out * 5.0 + up * 2.5 + long * 0.8, 4.7), k=0.3).cut(ball(middle - out * 4.5 - up * 2.9 - long * 1.6, 4.2), k=0.3)
    rim = curve(line, count=60)[0]
    for share, size in ((0.5, 0.26), (0.62, 0.32), (0.74, 0.24)):          # the notches of its upper border
        p = rim[int(share * 59)]; wide = float(numpy.interp(share, numpy.linspace(0, 1, 8), widths)); lump = lump.cut(sweep([p + up * (wide + 0.05) - out * 2, p + up * (wide + 0.05), p + up * (wide + 0.05) + out * 2], size), k=0.3)
    gate = middle - out * 0.45 + up * 0.25; lump = lump.cut(sweep([gate - long * 2.0, gate, gate + long * 1.8], [0.2, 0.34, 0.2]), k=0.35)          # where the vessels go in
    under = Shape(lambda q: (q[:, 1] - chest.DIAPHRAGM_DOME(q[:, 0], q[:, 2]) + 0.75) * 0.45, lump.lo, lump.hi); neighbours = [body.parts[n]['shape'] for n in ('Stomach', 'Left kidney', 'Left adrenal gland', 'Pancreas', 'Transverse colon', 'Descending colon') if n in body.parts]
    shape = lump.keep(under, k=0.25); shape = shape.cut(*[n.grow(0.1) for n in neighbours if (n.lo <= shape.hi).all() and (n.hi >= shape.lo).all()], k=0.2); shape = fit(shape, a.bones, 0.25); body.add('Spleen', shape, 'organs', 'lymphatic', voxel=0.11, paired=False, smooth=3)
def thymus(body, a):
    """two flat lobed strips behind the breastbone, in front of the great vessels"""
    way = [p['shape'] for n, p in body.parts.items() if n in ('Ascending aorta', 'Arch of aorta', 'Pulmonary trunk', 'Superior vena cava', 'Pericardium', 'Trachea', 'Left brachiocephalic vein', 'Right brachiocephalic vein', 'Brachiocephalic trunk', 'Left common carotid artery', 'Left internal thoracic artery', 'Left internal thoracic veins', 'Right internal thoracic artery', 'Right internal thoracic veins')]
    for name, points, wide, middle in (('Left lobe of thymus', [(0.95, 137.5, 4.05), (1.4, 136.0, 5.05), (2.1, 134.2, 6.1), (2.8, 132.5, 6.75), (3.2, 131.5, 7.0)], [0.3, 0.85, 1.3, 1.4, 0.65], 1), ('Right lobe of thymus', [(0.1, 136.7, 4.6), (-0.1, 135.4, 5.4), (-0.35, 133.8, 6.3), (-0.55, 132.2, 6.95), (-0.6, 131.1, 7.3)], [0.3, 0.75, 1.1, 1.15, 0.5], -1)):
        strip = sweep(points, wide, [0.22, 0.36, 0.42, 0.42, 0.3], side=(1, 0, 0)); lobed = Shape(lambda p, f=strip.f, s=len(name): f(p) + 0.1 * noise(p * 0.75, s), strip.lo - 0.1, strip.hi + 0.1); parting = Shape(lambda p, m=middle: -m * (p[:, 0] - 0.55 - 0.12 * numpy.sin(p[:, 1] * 1.7)) + 0.02, lobed.lo, lobed.hi)
        shape = lobed.keep(parting, k=0.1); body.add(name, fit(shape, way + a.bones, 0.04), 'organs', 'lymphatic', voxel=0.06, paired=False)
def tonsil(body, a):
    """an almond between the two folds at the side of the throat, its free face pitted"""
    middle = vec(2.2, 153.45, 2.05); axes = [vec(1, 0, 0), unit(vec(0, 1, -0.12)), unit(vec(0, 0.12, 1))]; lump = ellipsoid(middle, (0.46, 1.0, 0.62), axes=axes); chance = numpy.random.default_rng(5)
    pits = [ball(middle + vec(-0.46 * (1 - (y / 1.0) ** 2 - (z / 0.62) ** 2) ** 0.5 - 0.02, y, z), chance.uniform(0.06, 0.09)) for y, z in ((0.62, 0.05), (0.38, -0.26), (0.34, 0.24), (0.05, 0.0), (-0.08, 0.36), (-0.12, -0.34), (-0.4, 0.14), (-0.45, -0.18), (-0.72, 0.02))]
    lump = lump.cut(join(pits), k=0.06); near = [p['shape'] for n, p in body.parts.items() if p['layer'] in ('organs', 'muscles') and n in ('Tongue', 'Oropharynx', 'Soft palate', 'Left palatopharyngeus', 'Left palatoglossus', 'Left superior pharyngeal constrictor', 'Left styloglossus', 'Left medial pterygoid')]
    body.add('Left palatine tonsil', fit(lump, near + a.bones, 0.02), 'organs', 'lymphatic', voxel=0.04)


# ---- the nodes, region by region
def limbs(a):
    n = a.nodes
    n('Left anterior tibial node', by('Left anterior tibial artery', [0.12], (0.4, 0, 0.3)), 0.2); n('Left fibular node', by('Left fibular artery', [0.12], (0.4, 0, -0.2)), 0.2); n('Left posterior tibial node', by('Left posterior tibial artery', [0.16], (-0.4, 0, -0.2)), 0.2)
    n('Left deep popliteal nodes', by('Left popliteal artery', [0.3, 0.48, 0.62], (-0.55, 0, 0.35)), 0.24); n('Left superficial popliteal nodes', by('Left popliteal vein', [0.32, 0.45, 0.58], (0.15, 0, -0.75)), 0.26)
    n('Left medial lacunar node', [(3.35, 87.0, 4.1)], 0.3); n('Left intermediate lacunar node', [(4.55, 87.2, 5.0)], 0.27); n('Left lateral lacunar node', [(6.1, 87.6, 4.5)], 0.27); n('Left proximal deep inguinal node', [(3.45, 85.6, 4.5)], 0.32); n('Left intermediate deep inguinal node', [(3.85, 83.7, 4.2)], 0.28)
    n('Left inferior superficial inguinal nodes', [(4.95, 83.6, 5.8), (5.3, 82.1, 5.7), (4.8, 80.6, 5.5), (5.6, 79.6, 5.4)], 0.36); n('Left superolateral superficial inguinal nodes', [(6.2, 86.9, 6.2), (7.2, 87.7, 6.2), (8.2, 88.4, 6.0)], 0.34); n('Left superomedial superficial inguinal nodes', [(4.3, 86.2, 6.3), (3.4, 85.6, 6.6), (2.6, 85.3, 6.8)], 0.32)
    vein = 'Left axillary vein'; n('Left apical axillary nodes', by(vein, [0.18, 0.32, 0.46], (-0.3, -0.7, 0.3)), 0.26); n('Left central axillary nodes', by(vein, [0.66, 0.78, 0.9], (-1.0, -0.6, -0.5)), 0.32); n('Left lateral axillary nodes', by(vein, [0.72, 0.84, 0.96], (0.3, -0.3, -0.95)), 0.27); n('Left brachial nodes', by('Left brachial artery', [0.03, 0.1, 0.17], (0.1, 0.1, 0.65)), 0.24)
    n('Left anterior axillary nodes', by('Left lateral thoracic artery', [0.2, 0.32, 0.44, 0.56], (0.25, 0, 0.4)), 0.29); n('Left posterior axillary nodes', [*by('Left subscapular artery', [0.6], (-0.5, 0, -0.1)), *by('Left thoracodorsal artery', [0.25, 0.5, 0.75], (-0.45, 0, -0.1))], 0.28)
    n('Left interpectoral nodes', by('Left pectoral branches of thoraco-acromial artery', [0.25, 0.45, 0.65], (0.4, 0, 0)), 0.22); n('Left infraclavicular nodes', [(10.1, 139.8, 1.1), (11.2, 139.4, 1.9), (12.3, 138.4, 2.5)], 0.24)
    n('Left cubital nodes', by('Left brachial artery', [0.84, 0.91, 0.98], (0.5, 0, 0.3)), 0.22); n('Left supratrochlear nodes', [(18.7, 114.0, -3.4), (19.2, 112.3, -3.4), (19.6, 110.7, -3.2)], 0.25)
def head_and_neck(a):
    n = a.nodes; jugular = 'Left internal jugular vein'; soft = dict(paired=False)
    n('Left jugulodigastric node', by(jugular, [0.56], (0.75, 0, 0.45)), 0.4); n('Left lateral superior jugular node', by(jugular, [0.42, 0.5], (0.75, 0, 0.1)), 0.28); n('Left anterior inferior jugular nodes', by(jugular, [0.14, 0.23, 0.32], (-0.35, 0, 0.75)), 0.24); n('Left inferior deep lateral cervical nodes', by(jugular, [0.08, 0.16, 0.24], (0.85, 0, 0.0)), 0.25)
    n('Left supraclavicular nodes', [(4.9, 143.0, 1.3), (5.7, 142.9, 0.8), (6.5, 142.4, 0.2)], 0.26); n('Left superficial lateral cervical nodes', by('Left external jugular vein', [0.25, 0.42, 0.6], (0.1, 0, -0.45)), 0.24); n('Superficial anterior cervical nodes', both(by('Left anterior jugular vein', [0.55, 0.7], (-0.35, 0, 0.1))), 0.2, reach=2.6, **soft)
    n('Left pretracheal nodes', [(0.45, 143.6, 2.5), (0.6, 142.5, 2.7), (0.5, 141.4, 2.7)], 0.19); n('Paratracheal cervical nodes', both([(1.6, 145.2, -0.3), (1.65, 144.0, -0.3), (1.6, 142.9, -0.3)]), 0.21, reach=2.0, **soft); n('Left thyroid nodes', [(0.9, 147.7, 2.3), (1.5, 148.5, 2.1)], 0.18); n('Left retropharyngeal nodes', [(0.95, 153.9, 0.45), (1.0, 154.9, 0.55)], 0.19)
    n('Left mandibular node', by('Left facial artery', [0.47], (0.3, 0.1, 0.3)), 0.24); n('Left bucinator node', [(3.9, 153.5, 6.3), (3.4, 154.5, 7.2)], 0.2); n('Left nasolabial node', [(2.35, 156.6, 8.6)], 0.18); n('Left submandibular nodes', [(3.4, 150.3, 3.1), (3.1, 149.9, 4.3), (2.7, 149.7, 5.3)], 0.29); n('Left submental nodes', [(0.6, 149.4, 6.9), (1.2, 149.4, 6.0)], 0.24)
    n('Left intraglandular parotid nodes', by('Left retromandibular vein', [0.1, 0.5, 0.95], (0.45, 0, 0.3)), 0.19); n('Left superficial parotid nodes', [(5.9, 155.5, 1.0), (6.1, 156.4, 1.1), (5.7, 154.6, 1.2)], 0.2); n('Left infra-auricular nodes', [(5.5, 154.3, -0.3), (5.5, 153.3, -0.2)], 0.2); n('Left pre-auricular nodes', [(6.9, 157.9, 1.1), (7.1, 158.9, 1.1)], 0.19)
    n('Left mastoid nodes', [(6.5, 157.3, -2.5), (6.2, 156.1, -2.4)], 0.2); n('Left occipital nodes', by('Left occipital artery', [0.5, 0.6], (0.45, 0.1, -0.1)), 0.22)
def chest_(a):
    n = a.nodes; one = dict(paired=False); V = trunkbones.VERTEBRAE; heart_side = [(-4.6, 129.4, 2.6), (-4.7, 127.4, 2.8)]
    n('Brachiocephalic nodes', [*by('Left brachiocephalic vein', [0.35, 0.6], (0, 0.75, 0.3)), *by('Right brachiocephalic vein', [0.35, 0.7], (-0.75, 0, 0.3))], 0.28, **one); n('Prepericardial nodes', [(-2.6, 135.6, 4.0), (-2.3, 134.2, 5.0), (-2.4, 132.9, 6.0)], 0.24, **one); n('Lateral pericardial nodes', heart_side, 0.24, **one)
    n('Node of ligamentum arteriosum', [(3.1, 136.3, 0.2)], 0.28, **one); n('Node of arch of azygos vein', [(-2.35, 136.2, -0.9)], 0.27, **one); n('Superior tracheobronchial nodes', both([(1.95, 136.0, -1.0), (1.9, 137.2, -1.0)]), 0.29, reach=2.4, **one); n('Inferior tracheobronchial nodes', [(0.0, 133.7, -1.9), (0.75, 133.0, -2.0), (-0.75, 133.0, -2.0), (0, 132.5, -2.2)], 0.33, **one); n('Paratracheal thoracic nodes', both([(1.75, 138.3, -0.8), (1.75, 139.8, -0.7), (1.7, 141.2, -0.5)]), 0.26, reach=2.4, **one)
    lines = chest.bronchial_lines(); at = [vec(points[0][0][k]) + vec(0, 0.42, 0.2) for points in lines.values() for k in (len(points[0][0]) // 2,)]; n('Intrapulmonary nodes', at, 0.2, reach=0, **one)
    n('Juxta-oesophageal nodes', [(0.9, 140.6, -2.3), (1.0, 137.5, -2.6), (0.4, 132.0, -3.0), (0.2, 128.6, -2.6), (0.3, 125.2, -1.6), (0.6, 122.4, -0.6)], 0.22, reach=4.2, **one); n('Prevertebral nodes', [(-0.1, V[f'T{k}'].centre[1], V[f'T{k}'].centre[2] + 1.75) for k in (3, 5, 7, 9, 10)], 0.2, reach=5.6, **one)
    n('Left intercostal nodes', [arteries.beside_spine(k) + vec(0.55, 0.3, 0.45) for k in range(2, 12)], 0.17, reach=0); n('Left parasternal nodes', by('Left internal thoracic artery', [0.35, 0.5, 0.65, 0.8, 0.93], (0.38, 0, 0)), 0.2, reach=4.5)
    n('Superior diaphragmatic nodes', [dome([p, (p[0] + 0.1, p[1] + 0.1)], 0.3)[0] for p in ((-3.2, 0.4), (-3.3, 3.2), (2.4, 0.0), (2.5, 3.2))], 0.23, reach=4.0, **one); n('Inferior diaphragmatic nodes', [dome([p, (p[0] + 0.1, p[1] + 0.1)], -0.6)[0] for p in ((-3.4, -0.6), (-2.4, -1.2), (2.2, 0.8), (1.6, -0.6))], 0.21, reach=3.0, **one)
def belly(a):
    n = a.nodes; one = dict(paired=False); upper = 'Superior mesenteric artery'
    n('Coeliac nodes', by('Coeliac trunk', [0.5, 0.9, 0.9], (0, 0.6, 0.1)) + by('Coeliac trunk', [0.8], (0.6, -0.4, 0.2)), 0.25, **one); n('Superior pancreatic nodes', by('Splenic artery', [0.12, 0.3, 0.48], (0, 0.5, 0.1)), 0.23, **one); n('Inferior pancreatic nodes', [(1.6, 111.2, 3.0), (3.4, 112.2, 2.0), (5.4, 113.1, 0.8)], 0.23, **one); n('Splenic nodes', by('Splenic artery', [0.8, 0.88, 0.96], (0, 0.45, 0.35)), 0.23, **one)
    n('Superior pancreaticoduodenal nodes', by('Gastroduodenal artery', [0.6, 0.95], (-0.45, 0, 0.15)), 0.22, **one); n('Retropyloric nodes', by('Gastroduodenal artery', [0.35, 0.5], (0.35, 0, -0.35)), 0.2, **one); n('Subpyloric nodes', [(-2.3, 111.5, 5.9), (-1.5, 111.2, 6.2)], 0.24, **one); n('Suprapyloric node', [(-1.9, 115.0, 5.6)], 0.24, **one); n('Cystic node', [(-3.2, 116.6, 5.4)], 0.24, **one)
    n('Right gastric nodes', [*by('Left gastric artery', [0.7, 0.98], (-0.45, 0, 0.1)), (0.3, 114.9, 6.2)], 0.22, **one); n('Right gastro-omental nodes', by('Right gastro-omental vein', [0.55, 0.75, 0.95], (0, -0.4, 0.1)), 0.23, **one)
    n('Central superior mesenteric nodes', by(upper, [0.24, 0.36, 0.48], (0.5, 0, 0.3)), 0.25, **one); n('Ileocolic nodes', by('Ileocolic artery', [0.3, 0.6, 0.9], (0.1, 0.42, 0.1)), 0.24, **one)
    tops = [LINES[upper][k][0][-1] for k in range(14, len(LINES[upper]), 2)]; n('Juxta-intestinal mesenteric nodes', [t + (0, 0, 0.32) for t in tops[:12]], 0.19, reach=0, **one); n('Paracolic superior mesenteric nodes', by('Marginal artery of colon', [0.08, 0.17, 0.26, 0.36, 0.46, 0.56, 0.66, 0.78, 0.9], (0, 0.3, 0.1)), 0.2, reach=0, **one)
    n('Appendicular nodes', by('Appendicular artery', [0.4, 0.62], (0.4, 0.1, 0)), 0.19, **one); n('Precaecal nodes', [(-7.4, 98.3, 5.4), (-8.3, 97.5, 6.0)], 0.21, **one); n('Retrocaecal nodes', [(-7.4, 97.0, 0.1), (-8.3, 95.8, 0.2)], 0.21, **one); n('Left colic nodes', [*by('Left colic artery', [0.5, 0.9], (0, 0.4, 0.05)), *by('Ascending branch of left colic artery', [0.6], (-0.35, 0, 0))], 0.22, **one); n('Right colic nodes', by('Right colic artery', [0.35, 0.6, 0.85], (0, 0.4, 0.05)), 0.22, **one); n('Middle colic nodes', by('Middle colic artery', [0.3, 0.6, 0.9], (0, -0.38, 0.05)), 0.22, **one)
    n('Sigmoid nodes', [*by('Sigmoid arteries', [0.55], (0, 0.3, 0.2)), *by('Sigmoid arteries', [0.5], (0, 0.3, 0.2), 1), *by('Sigmoid arteries', [0.5], (0, 0.3, 0.2), 2)], 0.22, **one)
    # round the aorta and the cava, in chains
    chain = lambda vessel, shares, off: by(vessel, shares, off); aorta, cava = 'Abdominal aorta', 'Abdominal part of inferior vena cava'; levels = [0.3, 0.45, 0.6, 0.75, 0.9]; low = [0.25, 0.45, 0.65, 0.85]
    n('Lateral aortic nodes', chain(aorta, levels, (1.3, 0, 0.1)), 0.28, reach=5, **one); n('Pre-aortic nodes', chain(aorta, [0.62, 0.72, 0.9], (0.3, 0, 1.25)), 0.23, reach=5, **one); n('Retro-aortic nodes', chain(aorta, levels[1:], (1.1, -0.6, -1.0)), 0.21, reach=5, **one); n('Intermediate lumbar nodes', chain(aorta, levels, (-1.05, 0.3, -0.2)), 0.21, reach=5, **one)
    n('Precaval nodes', chain(cava, low, (0.1, 0, 1.2)), 0.22, reach=5, **one); n('Lateral caval nodes', chain(cava, low, (-1.3, 0, 0.1)), 0.25, reach=5, **one); n('Retrocaval nodes', chain(cava, low, (-0.9, -0.5, -1.1)), 0.21, reach=5, **one)
def pelvis(a):
    n = a.nodes; one = dict(paired=False); left, right = 'Left common iliac artery', 'Right common iliac artery'
    n('Subaortic nodes', [(0.2, 101.4, 2.2), (0.3, 100.4, 1.7)], 0.27, **one); n('Lateral common iliac nodes', by(left, [0.4, 0.75], (0.85, 0, 0.1)) + by(right, [0.4, 0.75], (-0.85, 0, 0.1)), 0.27, reach=2.8, **one); n('Medial common iliac nodes', by(left, [0.5, 0.85], (-0.85, -0.3, 0.1)) + by(right, [0.5, 0.85], (0.85, -0.3, 0.1)), 0.25, reach=2.8, **one); n('Intermediate common iliac nodes', by(left, [0.6], (0.6, 0, -0.95)) + by(right, [0.6], (-0.7, 0, -0.95)), 0.24, reach=2.8, **one)
    n('Left medial external iliac nodes', by('Left external iliac vein', [0.2, 0.45, 0.7], (-0.75, 0, 0)), 0.28); n('Left intermediate external iliac nodes', by('Left external iliac artery', [0.2, 0.45, 0.7], (0.5, 0, -0.7)), 0.25); n('Left obturator nodes', by('Left obturator artery', [0.25, 0.45], (-0.1, 0.5, 0)), 0.28)
    n('Left superior gluteal nodes', by('Left superior gluteal artery', [0.08, 0.18], (0.1, 0.42, 0.1)), 0.23); n('Left inferior gluteal nodes', by('Left inferior gluteal artery', [0.1, 0.25], (0.4, 0, 0)), 0.23); n('Left lateral sacral nodes', by('Left lateral sacral veins', [0.35, 0.6, 0.85], (0.35, 0, 0.2)), 0.2); n('Median sacral nodes', [*by('Median sacral artery', [0.4], (0.35, 0, 0.1)), *by('Median sacral artery', [0.55], (-0.35, 0, 0.1)), *by('Median sacral artery', [0.7], (0.35, 0, 0.1))], 0.21, **one)
    n('Left lateral vesical nodes', [(4.7, 86.3, 0.6), (4.6, 85.0, -0.7)], 0.22); n('Postvesical nodes', [(1.4, 86.0, -4.9), (0, 87.0, -4.8), (-1.4, 86.0, -4.9)], 0.21, **one); n('Prevesical nodes', [(0.5, 85.0, 4.9), (-0.5, 84.3, 4.7)], 0.2, **one); n('Pararectal nodes', [(2.1, 84.6, -6.2), (2.1, 86.6, -6.7), (-2.1, 84.6, -6.2), (-2.1, 86.6, -6.7)], 0.21, reach=2.6, **one); n('Left inferior epigastric nodes', by('Left inferior epigastric artery', [0.1, 0.18, 0.27], (0.4, 0, 0)), 0.2)


def add(body):
    a = Nodes(body, 'lymphatic', arteries.CLEAR + '|^(Ascending aorta|Pulmonary trunk|Pericardium)$'); spleen(body, a); thymus(body, a); tonsil(body, a); a.organs.append(body.parts['Spleen']['shape']); limbs(a); head_and_neck(a); chest_(a); belly(a); pelvis(a)
