# The mouth and throat: tongue, gums, salivary glands, palate, the three parts of the pharynx, the lining of the nose, and the larynx.
import numpy
from shapes import *
from skull import both, true, through, rise, upright, region, NOSE, BRIDGE, HYOID_HORN_TIP, UPPER_ROW, UPPER_ROW_WIDTH, UPPER_ROW_OUT, LOWER_ROW, LOWER_ROW_WIDTH, LOWER_ROW_OUT

# landmarks other modules can use
THYROID_PROMINENCE = vec(0, 148.0, 3.15)      # Adam's apple
CRICOID_CENTRE = vec(0, 146.1, 1.08); CRICOID_BOTTOM = 145.72    # the trachea hangs below it, half as wide as (1.05, 0.8)
VOCAL_FOLD = [(0.3, 147.4, 1.02), (0.09, 147.42, 2.5)]
PAROTID_DUCT = [(5.98, 155.65, 3.1), (5.9, 155.5, 4.3), (5.3, 155.15, 5.35), (4.2, 154.6, 5.55), (3.3, 154.15, 5.15)]
TONGUE_LINE = [(0, 150.85, 3.25), (0, 151.6, 3.45), (0, 152.5, 4.35), (0, 152.75, 5.7), (0, 152.5, 6.95), (0, 152.35, 7.55)]


# ---- the pharynx: one column of air with a wall behind and at the sides, open in front to nose, mouth and larynx
_middle = through([(145.6, 0.18), (147.2, 0.32), (149.0, 0.95), (150.8, 1.45), (152.5, 1.65), (154.5, 1.7), (156.0, 2.0), (157.4, 2.5)])      # y -> z of its middle
AIRWAY = sweep([(0, y, float(_middle(y))) for y in (145.6, 147.2, 149.0, 150.8, 152.5, 154.5, 156.0, 156.95)], [0.85, 1.15, 1.42, 1.6, 1.8, 1.7, 1.5, 1.2], [0.26, 0.38, 0.72, 0.98, 1.0, 0.92, 0.95, 0.7], power=2.6, cap=0.6)
def pharynx(low, high, front):
    """the wall of the airway between two heights; front: how far forward of its middle the side walls reach, by height"""
    reach = through(front); wall = AIRWAY.cut(AIRWAY.grow(-0.17)); return wall.keep(region(lambda p: low - p[:, 1], lambda p: p[:, 1] - high, lambda p: p[:, 2] - _middle(p[:, 1]) - reach(p[:, 1]), lo=(-2.2, low - 0.1, -0.6), hi=(2.2, high + 0.1, 4.0)))
def soft_palate():
    rows = [[(x, 154.88 + 0.1 * (x / 1.5) ** 2, 3.42), (x * 1.05, 154.95 + 0.12 * (x / 1.5) ** 2, 2.75), (x, 154.74 + 0.2 * (x / 1.5) ** 2, 2.15 + 0.25 * (x / 1.5) ** 2), (x * 0.85, 154.42 + 0.35 * (x / 1.5) ** 2, 1.62 + 0.6 * (x / 1.5) ** 2)] for x in (-1.5, -0.75, 0, 0.75, 1.5)]
    return sheet(rows, [0.36, 0.44, 0.38, 0.26], edge=0.25, along=60, across=70)
def uvula(): return sweep([(0, 154.62, 1.72), (0, 154.35, 1.56), (0, 154.05, 1.5)], [0.2, 0.2, 0.15], cap=1.0)


# ---- the mouth
def top_of(shape, x, z, low, high):
    """how high the shape's upper face is above a place"""
    y = numpy.linspace(high, low, 400); inside = shape.f(numpy.stack([numpy.full(400, x), y, numpy.full(400, z)], 1)) < 0; return y[inside.argmax()]
def tongue():
    body = sweep(TONGUE_LINE, [1.15, 1.5, 1.68, 1.6, 1.25, 0.8], [0.72, 1.05, 1.3, 1.12, 0.62, 0.3], power=2.3, cap=0.9)
    base = join(ellipsoid((0, 151.45, 4.3), (0.95, 0.75, 1.4)), ellipsoid((0, 151.8, 5.6), (0.75, 0.65, 1.3)), k=0.7)                         # the root, high enough for genioglossus and geniohyoid to lie under it
    whole = body.join(base, k=0.7); at = lambda x, z, off=0.0: (x, top_of(whole, x, z, 150.5, 154.5) + off, z)
    groove = sweep([at(0, z, 0.03) for z in (3.7, 4.6, 5.6, 6.6, 7.4)], [0.05, 0.08, 0.08, 0.07, 0.03])
    terminal = both(sweep([at(0.02, 3.05, 0.02), at(0.5, 3.35, 0.02), at(1.0, 3.75, 0.02)], [0.07, 0.06, 0.04]))                              # the V between the body and the root
    papillae = both(join([ball(at(x, z, -0.05), 0.1) for x, z in ((0.0, 3.27), (0.26, 3.4), (0.5, 3.57), (0.73, 3.76), (0.95, 3.98))]))        # vallate papillae, just before it
    bumps = both(join([ball(at(x, z, -0.08), 0.14) for x, z in ((0.22, 2.75), (0.55, 2.85), (0.85, 3.05), (0.35, 2.5), (0.7, 2.55))]))         # lingual tonsil
    return whole.cut(groove, terminal, k=0.12).join(papillae, k=0.05).join(bumps, k=0.08).rough(0.012, 0.22, 51)
def gum(row, width, outward, lift, tall, jaw, teeth_, gap=0.0):
    along = lambda extra, tall_: sweep([vec(p) + (0, lift, 0) for p in row], [w + extra for w in width], tall_, side=outward, power=3.0, cap=0.5, step=0.05)
    coat = jaw.grow(0.13).keep(along(0.6, tall), k=0.15).join(along(0.06, tall - 0.05), k=0.1); return both(coat.cut(jaw.grow(0.01)).cut(*[t.grow(0.05) for t in teeth_], k=0.03))


# ---- the salivary glands: rough, made of lobes
def parotid():
    outer = sweep([(5.95, 157.1, 1.35), (5.72, 156.0, 1.55), (5.25, 154.7, 1.35), (4.75, 153.5, 1.05)], [0.85, 1.45, 1.15, 0.55], [0.34, 0.42, 0.48, 0.4], side=(0, 0, 1), cap=0.9)
    deep = sweep([(5.3, 155.9, 0.45), (4.5, 155.5, 0.35), (3.7, 155.2, 0.6)], [1.35, 1.0, 0.5], [0.42, 0.42, 0.3], side=(0, 1, 0))
    return outer.join(deep, k=0.6).rough(0.032, 0.62, 61)
def submandibular():
    under = ellipsoid((2.75, 151.15, 3.75), (0.5, 0.78, 1.0), axes=[(0.93, 0, 0.36), (0, 1, 0), (-0.36, 0, 0.93)]); above = ellipsoid((2.1, 151.75, 4.3), (0.35, 0.45, 0.8), axes=[(0.9, 0, 0.43), (0, 1, 0), (-0.43, 0, 0.9)])
    return under.join(above, k=0.35).rough(0.028, 0.5, 63)


# ---- the larynx
CARTILAGE_RIGHT = unit((0.598, 0, -0.8))
def thyroid():
    lamina = plate([(-0.12, 147.75), (0.2, 148.05), (0.6, 148.75), (1.3, 149.08), (2.2, 148.95), (2.95, 149.1), (3.1, 148.2), (3.02, 147.1), (2.5, 146.78), (1.75, 146.5), (0.9, 146.65), (0.2, 146.35), (-0.12, 146.35)],
                   0.11, origin=(0.06, 0, 3.02), right=CARTILAGE_RIGHT, up=(0, 1, 0), round=0.09, bulge=lambda s, y: 0.08 * numpy.clip(s * (3.0 - s) / 2.25, 0, 1) - 0.17 * (148.0 - y) * numpy.clip(1 - s / 3, 0, 1))
    upper = sweep([(1.83, 148.9, 0.62), (1.95, 149.4, 0.5), (1.9, 149.8, 0.38)], [0.17, 0.13, 0.1]); lower = sweep([(1.86, 147.3, 0.62), (1.62, 146.7, 0.42), (1.34, 146.2, 0.52)], [0.17, 0.14, 0.12])
    line = sweep([(1.88, 148.75, 0.95), (1.62, 147.7, 1.45), (1.35, 146.75, 1.6)], [0.09, 0.07, 0.09]); keel = cone((0.02, 148.05, 3.02), (0.02, 146.5, 2.72), 0.15, 0.12)                                      # oblique line, the angle in front
    return both(join(lamina, upper, lower, k=0.18).join(line, k=0.15).join(keel, k=0.15))
def cricoid():
    turn = numpy.radians(numpy.linspace(-105, 255, 13)); front = lambda a: 0.5 + 0.5 * numpy.sin(a)                                          # 1 in front, 0 behind
    line = [(1.06 * numpy.cos(a), 146.6 - 0.56 * rise(front(a) * 1.15), 1.08 + 0.8 * numpy.sin(a)) for a in turn]
    ring_ = sweep(line, [0.78 - 0.5 * rise(front(a) * 1.15) for a in turn], [0.17 - 0.03 * front(a) for a in turn], side=(0, 1, 0), power=2.8, cap=0.3, step=0.05)
    facets = both(join(ellipsoid((0.6, 147.32, 0.4), (0.22, 0.12, 0.15)), ellipsoid((1.17, 146.4, 0.72), (0.09, 0.17, 0.17)), k=0.1)); ridge = sweep([(0, 147.2, 0.17), (0, 146.0, 0.2)], 0.09)
    return ring_.join(facets, k=0.12).join(ridge, k=0.15)
def arytenoid():
    heel = vec(0.56, 147.62, 0.62); return join(cone(heel, (0.4, 148.02, 0.44), 0.17, 0.08), cone(heel - (0, 0.08, 0), (0.31, 147.5, 0.98), 0.16, 0.06), cone(heel - (0, 0.05, 0), (0.73, 147.55, 0.47), 0.16, 0.09), k=0.12)
def epiglottis():
    outline = [(0, -1.55), (0.13, -1.4), (0.24, -0.9), (0.55, -0.1), (0.76, 0.6), (0.68, 1.1), (0.36, 1.38), (0, 1.36)]; outline = outline + [(-x, y) for x, y in outline[-2:0:-1]]
    lie = through([(147.9, 2.62), (148.6, 2.42), (149.4, 2.28), (150.2, 2.3), (151.05, 2.1)])
    return plate(outline, 0.08, origin=(0, 149.6, 0), bulge=lambda x, y: lie(y + 149.6) - 0.42 * x * x, round=0.07)


def add(body):
    digestive = lambda name, shape, group, **more: body.add(name, shape, 'organs', group, **more); breathing = lambda name, shape, group='larynx', **more: body.add(name, shape, 'organs', group, **more)
    clear = lambda shape, others=(), gap=0.02: fit(shape, body.near(shape) + list(others), gap)
    bones = body.bones

    # the larynx, from its cartilages to the bands between them
    shield, ring_, leaf, pyramid = thyroid(), cricoid(), epiglottis(), arytenoid(); hyoid = bones['Hyoid bone']; ring_ = fit(ring_, [shield], 0.03); pyramid = fit(pyramid, [ring_], 0.02)
    gristle = dict(voxel=0.045); band = lambda name, rows, thick, clear_of, voxel=0.04, group='larynx', **more: breathing(name, fit(sheet(rows, thick, edge=0.1, along=70, across=70, **more), clear_of, 0.01), group, voxel=voxel)
    breathing('Thyroid cartilage', shield, **gristle); breathing('Cricoid cartilage', ring_, **gristle); breathing('Epiglottis', leaf, voxel=0.04); breathing('Left arytenoid cartilage', pyramid, voxel=0.03)
    breathing('Left corniculate cartilage', cone((0.4, 148.13, 0.42), (0.34, 148.2, 0.4), 0.06, 0.045), voxel=0.018); breathing('Left cuneiform cartilage', cone((0.56, 148.45, 0.94), (0.52, 148.62, 1.06), 0.07, 0.06), voxel=0.022)
    breathing('Left vocal ligament', fit(tube(VOCAL_FOLD, 0.055), [pyramid, shield], 0.005), voxel=0.025)
    band('Left conus elasticus', [[(0.36, 147.32, 0.95), (0.62, 146.9, 0.98), (0.9, 146.42, 0.95)], [(0.25, 147.33, 1.5), (0.52, 146.9, 1.5), (0.82, 146.4, 1.42)], [(0.16, 147.33, 2.05), (0.32, 146.9, 1.95), (0.5, 146.38, 1.8)], [(0.12, 147.3, 2.45), (0.14, 146.9, 2.2), (0.24, 146.38, 1.92)]], 0.1, [ring_, shield, pyramid])
    band('Median cricothyroid ligament', [[(x, 146.62, 2.72 - 0.3 * abs(x)), (x, 146.45, 2.35 - 0.2 * abs(x)), (x * 1.15, 146.24, 1.98 - 0.12 * abs(x))] for x in (-0.24, 0, 0.24)], 0.11, [ring_, shield])
    band('Median thyrohyoid ligament', [[(x, 149.42, 3.4 - 0.12 * x * x), (x * 0.75, 148.75, 3.22), (x * 0.3, 147.95, 3.06)] for x in (-0.85, -0.4, 0, 0.4, 0.85)], 0.12, [hyoid, shield])
    band('Left thyrohyoid membrane', [[(1.0, 149.5, 3.12), (0.72, 149.05, 2.9), (0.46, 148.68, 2.74)], [(1.45, 149.68, 2.55), (1.22, 149.35, 2.25), (1.0, 149.1, 1.98)], [(1.85, 150.05, 1.72), (1.7, 149.55, 1.45), (1.54, 149.12, 1.22)], [(2.03, 150.5, 0.85), (1.95, 149.85, 0.78), (1.8, 149.2, 0.75)]], 0.11, [hyoid, shield])
    breathing('Left lateral thyrohyoid ligament', fit(tube([HYOID_HORN_TIP + (0, -0.12, 0), (2.04, 150.3, 0.42), (1.92, 149.8, 0.37)], [0.1, 0.085, 0.1]), [hyoid, shield], 0.01), voxel=0.03)
    breathing('Hyo-epiglottic ligament', fit(sweep([(0, 149.95, 3.25), (0, 150.1, 2.75), (0, 150.3, 2.3)], [0.4, 0.34, 0.3], 0.07), [hyoid, leaf], 0.01), voxel=0.035)
    breathing('Thyro-epiglottic ligament', fit(sweep([(0, 148.25, 2.56), (0, 147.9, 2.66), (0, 147.6, 2.78)], [0.13, 0.12, 0.14], 0.055), [leaf, shield], 0.005), voxel=0.025)
    behind = pharynx(145.7, 150.89, [(146, -0.15), (147.5, -0.05), (149, 0.15), (150.2, 0.4)]); behind = fit(behind, [shield, ring_, hyoid, pyramid], 0.02)
    body.add('Left cricopharyngeal ligament', fit(sheet([[(0.1, 147.35, 0.12), (0.12, 146.9, 0.06), (0.1, 146.3, 0.05)], [(0.45, 147.4, 0.2), (0.42, 146.9, 0.1), (0.3, 146.3, 0.07)]], 0.1, edge=0.08, along=60, across=60), [ring_], 0.01), 'skeleton', 'ligaments', voxel=0.035)

    # the pharynx and palate
    digestive('Laryngopharynx', clear(behind), 'pharynx', voxel=0.055); digestive('Oropharynx', clear(pharynx(150.88, 155.0, [(150, 0.4), (151.5, 0.8)])), 'pharynx', voxel=0.055); breathing('Nasopharynx', clear(pharynx(154.99, 158.0, [(155, 0.9), (156, 0.9)])), 'pharynx', voxel=0.055)
    drop = uvula(); veil = clear(soft_palate(), [drop]); digestive('Soft palate', veil, 'pharynx', voxel=0.055); digestive('Uvula of palate', drop, 'pharynx', voxel=0.04)

    # the mouth
    lower, upper = ([bones[n] for n in bones if n.startswith(f'Left {jaw} ') and n.endswith('tooth')] for jaw in ('lower', 'upper')); jaw = bones['Mandible']
    digestive('Gingiva of lower jaw', gum(LOWER_ROW, LOWER_ROW_WIDTH, LOWER_ROW_OUT, 0.13, 0.72, jaw, lower), 'mouth', voxel=0.05); digestive('Gingiva of upper jaw', gum(UPPER_ROW, UPPER_ROW_WIDTH, UPPER_ROW_OUT, -0.1, 0.78, bones['Left maxilla'], upper), 'mouth', voxel=0.05)
    under_tongue = clear(sweep([(1.85, 151.35, 4.95), (1.38, 151.3, 5.95), (0.55, 151.25, 6.75)], [0.42, 0.5, 0.4], [0.2, 0.27, 0.22], side=(0, 1, 0)).rough(0.02, 0.4, 65))
    digestive('Tongue', clear(tongue(), [under_tongue, leaf, veil]).cut(both(under_tongue.grow(0.02))), 'tongue', voxel=0.07); digestive('Left sublingual gland', under_tongue, 'salivaryGlands', voxel=0.05)

    # the other salivary glands and their ducts
    below = clear(submandibular()); duct = tube(route([(2.05, 151.85, 4.3), (1.78, 151.9, 5.1), (1.15, 151.95, 6.1), (0.42, 152.0, 6.75)], 0.07, [jaw, under_tongue], fixed=(0,)), 0.07); digestive('Left submandibular gland', fit(below, [duct], 0.0), 'salivaryGlands', voxel=0.055); digestive('Left submandibular duct', duct, 'salivaryGlands', voxel=0.03)
    pipe = tube(route(PAROTID_DUCT, 0.09, [jaw, bones['Left maxilla'], bones['Left zygomatic bone']], fixed=(0,)), 0.085); extra = ellipsoid((5.72, 155.9, 4.2), (0.3, 0.34, 0.62), axes=[(1, 0, 0.12), (0, 1, 0), (-0.12, 0, 1)]).rough(0.025, 0.4, 67)
    digestive('Left parotid gland', fit(clear(parotid()), [pipe], 0.0), 'salivaryGlands', voxel=0.07); digestive('Left accessory parotid gland', clear(extra, [pipe]), 'salivaryGlands', voxel=0.05); digestive('Left parotid duct', pipe, 'salivaryGlands', voxel=0.035)

    # the lining of the nose, a coat inside each half of the nasal cavity
    room = NOSE.grow(-0.03).keep(BRIDGE.grow(-0.28).join(box((0, 157, 5.8), (3, 4, 2.3)), k=0.5)).keep(box((0, 157.5, 6.8), (2, 3, 2.75))); half_room = room.keep(half((0.13, 0, 0), (-1, 0, 0)))
    coat = half_room.cut(half_room.grow(-0.16)).keep(half((0, 0, 4.3), (0, 0, -1))); breathing('Mucosa of nasal cavity', both(fit(coat, body.near(coat, but='cartilage'), 0.01)), 'pharynx', voxel=0.065)
