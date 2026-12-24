# The veins. Deep veins of the limbs and trunk run beside their arteries (a pair of them, joined by rungs, beside the smaller ones), so most are drawn from the artery's line as laid;
# veins under the skin lie on the muscles; the sinuses of the skull lie against its inner face. Every vein starts in the one it empties into. They keep clear of the arteries.
# (The great veins at the heart, the heart's own veins and the four pulmonary veins at the heart are in heart.py.)
import numpy
from shapes import *
import chest, heart, skull, trunkbones
import arteries
from arteries import LINES, Vessels, beside, dome, groove, beside_spine, strand


def along(artery, offs, low=0.0, high=1.0, every=4, line=0):
    """an artery's line as laid, from one share of its length to another (high below low: the other way), shifted by offs, one shift or several along it"""
    points = LINES[artery][line][0]; a, b = sorted((low, high)); n = len(points); part = points[int(a * (n - 1)):int(b * (n - 1)) + 1]; part = numpy.vstack([part[:-1:every], part[-1:]]); part = part[::-1] if high < low else part
    offs = numpy.atleast_2d(numpy.asarray(offs, float)); return part + numpy.stack([numpy.interp(numpy.linspace(0, 1, len(part)), numpy.linspace(0, 1, len(offs)), offs[:, c]) for c in range(3)], 1)
def tree(artery, off, wide=1.25, least=0.05, every=4):
    """every line of an artery and its branches, shifted by off, a little wider: [(points, half-widths)]"""
    return [(along(artery, off, every=every, line=k), numpy.maximum(LINES[artery][k][1][[0, len(LINES[artery][k][1]) // 2, -1]] * wide, least)) for k in range(len(LINES[artery]))]
def pair(artery, wide, out, up=(0, 0, 1), turn=90, low=0.0, high=1.0, rungs=5, line=0):
    """two veins, one each side of an artery, with rungs from one to the other over it: (points, half-widths) of the first, and the rest as twigs"""
    middle = along(artery, (0, 0, 0), low, high, line=line); one, two = beside(middle, out, up, turn), beside(middle, out, up, turn + 180); top = beside(middle, out, up, turn + 90); at = numpy.linspace(0.12, 0.92, rungs) * (len(middle) - 1)
    thick = numpy.atleast_1d(numpy.asarray(wide, float)); lean = lambda line, k: numpy.array([numpy.interp(k, numpy.arange(len(line)), line[:, c]) for c in range(3)])
    return (one, thick), [(two, thick), *[([lean(one, k), lean(top, k + 0.12), lean(two, k + 0.24)], thick.min() * 0.75) for k in at]]


def neck(a):
    one = dict(paired=False, muscles=False); trunk = 'Left brachiocephalic vein'
    a.add('Left brachiocephalic vein', 'Superior vena cava', [(-1.7, 137.5, 2.1), (-0.9, 138.6, 2.75), (0.4, 139.6, 3.05), (1.7, 140.4, 2.75), (2.7, 141.0, 2.2), (3.4, 141.5, 1.75)], [0.72, 0.68, 0.64, 0.62, 0.6, 0.58], fixed=(), **one)
    a.add('Right brachiocephalic vein', 'Superior vena cava', [(-1.75, 137.4, 2.05), (-2.05, 138.8, 1.95), (-2.6, 140.3, 1.95), (-3.4, 141.5, 1.75)], [0.76, 0.7, 0.64, 0.58], fixed=(), **one)
    a.add('Left subclavian vein', trunk, [(3.4, 141.5, 1.75), (4.4, 141.75, 1.75), (5.4, 141.7, 1.6), (6.7, 141.0, 0.95), (8.0, 140.0, 0.35), (9.2, 139.3, 0.0)], [0.52, 0.5, 0.48, 0.47, 0.46, 0.45], muscles=False)
    a.add('Left internal jugular vein', trunk, [(3.4, 141.5, 1.75), (3.7, 143.0, 0.95), (4.0, 145.0, 0.45), (4.1, 147.0, 0.05), (4.05, 149.0, -0.35), (3.75, 151.2, -0.8), (3.2, 153.6, -1.2), *skull.JUGULAR_FORAMEN[:2]], [0.52, 0.54, 0.55, 0.52, 0.48, 0.42, 0.36, 0.32, 0.3], muscles=False)
    a.add('Left external jugular vein', 'Left subclavian vein', [(5.0, 141.75, 1.7), (5.4, 143.0, 1.7), (5.5, 145.0, 0.9), (5.4, 148.0, 0.2), (5.1, 151.0, 0.0), (4.95, 153.6, 0.15)], [0.2, 0.2, 0.19, 0.18, 0.17, 0.16], over=0.24)
    a.add('Left anterior jugular vein', 'Left external jugular vein', [(5.3, 142.7, 1.7), (4.0, 142.1, 2.4), (2.3, 142.0, 2.9), (1.1, 142.9, 3.0), (0.9, 145.0, 2.9), (0.95, 147.6, 3.0), (1.0, 149.4, 4.2)], [0.12, 0.12, 0.12, 0.11, 0.1, 0.08], over=0.18)
    up = [vec(p) + (0.17, 0, -0.2) for p in trunkbones.FORAMINA[:5]]
    a.add('Left vertebral vein', trunk, [(3.3, 141.4, 1.6), (3.85, 142.3, 0.55), (3.7, 143.5, -0.8), (2.9, 144.7, -1.6), *up, vec(trunkbones.ATLAS_HOLE) + (0.17, 0.2, -0.2), (2.9, 155.0, -2.6), (2.7, 155.7, -3.4)], [0.12, 0.1, 0.08, 0.065], clear=False)
    a.add('Left superior thyroid vein', 'Left internal jugular vein', [(3.9, 149.8, -0.5), (3.6, 149.7, 0.7), (3.0, 149.2, 1.3), (2.65, 148.1, 1.5), (2.5, 147.0, 1.4)], [0.1, 0.1, 0.09, 0.07], muscles=False)
def head(a):
    vault = lambda points, height=0.42: heart.lay(points, skull.VAULT, height, rounds=8)[::4]; soft = dict(muscles=False)
    a.add('Left common facial vein', 'Left internal jugular vein', [(3.75, 151.4, -0.8), (3.95, 151.9, 0.3), (3.75, 152.2, 1.1)], [0.17, 0.16, 0.16], **soft)
    a.add('Left facial vein', 'Left common facial vein', [(3.75, 152.2, 1.1), (3.6, 151.2, 2.5), (3.85, 150.8, 3.7), (4.25, 151.4, 4.4), (4.4, 152.6, 4.8), (4.2, 153.9, 5.5), (3.7, 155.0, 6.5), (3.0, 155.8, 7.4)], [0.16, 0.15, 0.15, 0.14, 0.13, 0.12, 0.11, 0.1], **soft)
    a.add('Left angular vein', 'Left facial vein', [(3.0, 155.8, 7.4), (2.2, 157.1, 8.3), (1.5, 158.6, 8.75), (1.1, 160.1, 8.75), (1.1, 161.3, 8.85), (1.4, 162.4, 9.0)], [0.1, 0.09, 0.08, 0.06], **soft)
    a.add('Left posterior division of retromandibular vein', 'Left external jugular vein', [(4.95, 153.6, 0.15), (4.95, 154.3, 0.25), (4.95, 155.0, 0.35)], [0.16, 0.16, 0.16], **soft)
    a.add('Left retromandibular vein', 'Left posterior division of retromandibular vein', [(4.95, 155.0, 0.35), (5.0, 155.7, 0.35), (5.1, 156.5, 0.3)], [0.18, 0.17, 0.16], **soft)
    a.add('Left anterior division of retromandibular vein', 'Left retromandibular vein', [(4.95, 155.0, 0.35), (4.7, 154.0, 0.75), (4.2, 153.0, 1.05), (3.75, 152.2, 1.1)], [0.14, 0.13, 0.13], **soft)
    a.add('Left posterior auricular vein', 'Left external jugular vein', [(4.95, 153.8, 0.15), (5.4, 155.0, -1.0), (6.1, 156.4, -2.0), *vault([(6.8, 158.2, -2.7), (7.3, 160.2, -3.0), (7.4, 161.9, -3.6)], 0.3)], [0.11, 0.1, 0.08, 0.055], **soft)
    a.add('Left superficial temporal veins', 'Left retromandibular vein', [(5.1, 156.5, 0.3), (6.1, 157.2, -0.1), (6.9, 158.3, 0.05), *vault([(7.3, 159.8, -0.1), (7.6, 161.6, -0.7), (7.7, 163.6, -1.9), (7.1, 165.8, -3.3)])], [0.15, 0.13, 0.11, 0.06], [(vault([(7.5, 161.1, -0.5), (7.2, 162.4, 1.3), (6.5, 163.9, 3.4)], 0.44), [0.08, 0.055]), (vault([(7.7, 163.0, -1.5), (7.1, 163.6, -4.0), (6.4, 164.4, -5.8)], 0.44), [0.08, 0.055])], **soft)
    a.add('Left maxillary veins', 'Left retromandibular vein', [(4.95, 155.4, 0.35), (4.5, 155.2, 0.95), (3.9, 155.4, 1.6), (3.4, 155.7, 2.5), (3.1, 156.0, 3.4)], [0.12, 0.11, 0.1, 0.07], [([(3.9, 155.4, 1.6), (3.2, 155.2, 1.9), (2.8, 155.4, 2.8)], [0.07, 0.055]), ([(3.3, 155.75, 2.7), (3.6, 155.5, 4.0), (3.7, 155.2, 5.4), (3.6, 155.1, 6.3)], [0.07, 0.055])], **soft)
    a.add('Left lingual vein', 'Left common facial vein', [(3.8, 152.1, 0.9), (3.1, 152.3, 1.8), (2.5, 152.5, 3.0), (1.9, 152.8, 4.3), (1.5, 153.4, 5.4)], [0.1, 0.09, 0.08, 0.055])
    a.add('Left submental vein', 'Left facial vein', [(3.65, 150.9, 3.4), (3.0, 150.1, 4.4), (2.1, 149.6, 5.7), (1.2, 149.4, 6.8), (0.45, 149.7, 7.7)], [0.085, 0.08, 0.07, 0.055], **soft)
    a.add('Left inferior labial veins', 'Left facial vein', [(4.35, 152.2, 4.7), (3.6, 151.9, 6.2), (2.6, 151.7, 7.5), (1.5, 151.7, 8.5), (0.5, 151.8, 9.0)], [0.08, 0.075, 0.065, 0.05], [([(3.7, 151.95, 6.0), (2.7, 151.0, 7.0), (1.7, 150.7, 7.9)], [0.06, 0.05])], **soft)
    a.add('Left superior labial vein', 'Left facial vein', [(3.55, 155.2, 6.7), (2.9, 154.9, 7.8), (2.0, 154.9, 8.8), (1.0, 154.9, 9.5)], [0.08, 0.075, 0.065, 0.05], **soft)
    a.add('Left occipital vein', 'Left posterior auricular vein', [(5.0, 154.1, -0.1), (5.2, 155.0, -2.0), (5.3, 156.2, -3.9), *vault([(5.0, 157.7, -6.1), (4.4, 159.7, -8.2), (3.8, 162.0, -9.5), (3.0, 164.6, -9.9)], 0.42)], [0.11, 0.1, 0.09, 0.06], **soft)
    bare = dict(muscles=False, organs=False)
    a.add('Left superior ophthalmic vein', 'Left cavernous sinus', [(1.05, 159.75, 2.2), (1.45, 159.85, 3.2), (2.0, 160.35, 4.0), (2.6, 160.7, 5.0), (2.2, 160.85, 6.4), (1.65, 160.65, 7.6), (1.5, 160.2, 8.35)], [0.09, 0.085, 0.08, 0.07, 0.06], **bare)
    a.add('Left inferior ophthalmic vein', 'Left cavernous sinus', [(1.05, 159.35, 2.1), (1.5, 159.0, 3.1), (1.95, 158.45, 4.1), (2.4, 158.0, 5.0), (2.9, 157.75, 5.9)], [0.065, 0.06, 0.05], **bare)


def sinuses(body, a):
    """the great veins in the skull's lining: against its inner face, three-sided along the top"""
    cavity = skull.CRANIAL_CAVITY; on = lambda points, height: numpy.array(heart.lay(points, cavity, -height, rounds=10, free=0)); one = dict(clear=False, muscles=False)
    top = on([(0, 162.0, 7.2), (0, 164.4, 7.8), (0, 167.0, 6.3), (0, 169.2, 3.0), (0, 169.9, -0.5), (0, 169.2, -4.0), (0, 167.0, -7.0), (0, 163.8, -8.9), (0, 160.6, -9.0), (0, 159.5, -8.8)], 0.13); top[:, 0] = 0; top = curve(top[::12], count=24)[0]; meeting = top[-1]
    share = numpy.linspace(0, 1, 5); shape = sweep(top, numpy.interp(share, [0, 1], [0.1, 0.34]), numpy.interp(share, [0, 1], [0.08, 0.17]), side=(1, 0, 0)); LINES['Superior sagittal sinus'] = [strand(top, [0.1, 0.18])]
    body.add('Superior sagittal sinus', shape, 'vessels', 'veins', voxel=0.045, paired=False)
    side = [meeting, *on([(1.4, 159.5, -8.8), (3.1, 159.35, -7.9), (4.6, 159.3, -6.6), (5.6, 159.35, -5.2), (5.75, 159.35, -4.4)], 0.17)[4::5]]
    a.add('Left transverse sinus', None, side, [0.24, 0.25, 0.25], flat=((0.3, 0.1, -1), 0.8), **one)
    a.add('Left sigmoid sinus', 'Left transverse sinus', [side[-1], (5.3, 158.95, -3.65), (4.75, 158.3, -3.0), (4.0, 157.85, -2.45), (3.3, 157.7, -1.85), skull.JUGULAR_FORAMEN[1]], [0.25, 0.26, 0.26, 0.27, 0.28, 0.29], muscles=False, organs=False)
    a.add('Inferior sagittal sinus', None, [(0, 162.9, 5.4), (0, 165.0, 5.2), (0, 166.4, 3.4), (0, 166.9, 0.8), (0, 166.6, -1.8), (0, 165.4, -4.0), (0, 163.7, -5.3)], [0.04, 0.055, 0.07], paired=False, **one)
    a.add('Straight sinus', 'Inferior sagittal sinus', [(0, 163.7, -5.3), (0, 162.4, -6.4), (0, 160.8, -7.7), meeting], [0.1, 0.13, 0.16], paired=False, **one)
    low = on([(0, 159.0, -8.7), (0, 157.6, -7.9), (0, 156.4, -6.4), (0, 155.9, -4.9)], 0.09); low[:, 0] = 0; a.add('Occipital sinus', None, [meeting, *low[2::4]], [0.1, 0.09, 0.07], paired=False, **one)
    # beside the pituitary: a soft bag round the carotid artery, and rungs from side to side
    carotid = bundle_near('Left internal carotid artery', (0.4, 157.8, 0.0), (2.2, 160.9, 2.9)); bones = [b for b in a.bones if (b.lo <= (2.2, 160.8, 2.9)).all() and (b.hi >= (0.3, 158.3, 0.1)).all()]
    bag = sweep([(1.45, 159.0, 0.55), (1.15, 159.5, 1.2), (1.1, 159.75, 1.9), (1.2, 159.75, 2.55)], [0.3, 0.38, 0.4, 0.22], [0.42, 0.55, 0.58, 0.32], side=(1, 0, 0)); body.add('Left cavernous sinus', fit(bag, bones, 0.02).cut(carotid.grow(0.03)), 'vessels', 'veins', voxel=0.035); LINES['Left cavernous sinus'] = [strand([(1.45, 159.0, 0.55), (1.45, 159.6, 1.5), (1.4, 159.8, 2.5)], [0.2, 0.2, 0.2])]; LINES['Right cavernous sinus'] = [(line * (-1, 1, 1), r) for line, r in LINES['Left cavernous sinus']]
    loose = dict(muscles=False, organs=False, paired=False, fixed=(0, -1))
    a.add('Anterior intercavernous sinus', None, [(-0.85, 160.05, 2.45), (-0.4, 160.35, 2.55), (0, 160.4, 2.6), (0.4, 160.35, 2.55), (0.85, 160.05, 2.45)], [0.075], **loose); a.add('Posterior intercavernous sinus', None, [(-0.9, 160.0, 1.0), (-0.4, 160.4, 0.95), (0, 160.45, 0.95), (0.4, 160.4, 0.95), (0.9, 160.0, 1.0)], [0.075], **loose)
    net = [([(-0.95, 159.6, 0.75), (-0.45, 159.5, 0.75), (0, 159.5, 0.8), (0.45, 159.5, 0.75), (0.95, 159.6, 0.75)], 0.06)] + [([(-0.7, y, z), (0, y, z + 0.05), (0.7, y, z)], 0.055) for y, z in ((158.9, 0.45), (158.2, 0.1), (157.5, -0.3))] + [([(s * 0.45, 159.5, 0.75), (s * 0.6, 158.9, 0.45), (s * 0.45, 158.2, 0.1), (s * 0.6, 157.5, -0.3)], 0.055) for s in (-1, 1)]
    on_slope = [bone for bone in a.bones if (bone.lo <= (1, 159.8, 0.9)).all() and (bone.hi >= (-1, 157.2, -0.5)).all()]; lie = lambda line: route(line, 0.055, on_slope, 0.01, rounds=8, fixed=(0, -1))[[*range(0, max(12, 4 * len(line)) - 1, 2), -1]]; made = [(lie(line), r) for line, r in net]; top = curve(made[0][0], count=60)[0]
    made[-2:] = [(numpy.vstack([top[numpy.linalg.norm(top - line[0], axis=1).argmin()], line]), r) for line, r in made[-2:]]          # the two upright ones hang from the uppermost
    body.add('Basilar venous plexus', arteries.bundle([strand(line, r) for line, r in made], 0.05), 'vessels', 'veins', voxel=0.034, paired=False)
    a.add('Left superior petrosal sinus', 'Left transverse sinus', [side[-1], (5.0, 159.6, -3.3), (4.0, 159.75, -2.1), (2.9, 159.65, -0.9), (2.0, 159.4, 0.1), (1.5, 159.3, 0.7)], [0.085, 0.08, 0.075], muscles=False, organs=False); a.add('Left inferior petrosal sinus', 'Left cavernous sinus', [(1.4, 159.1, 0.6), (1.5, 158.5, 0.0), (1.9, 157.9, -0.6), (2.4, 157.5, -1.1), skull.JUGULAR_FORAMEN[1]], [0.09, 0.09, 0.09], muscles=False, organs=False)
def bundle_near(name, low, high):
    """the stretch of a vessel inside a box, as a solid"""
    line, r = LINES[name][0]; keep = ((line > low) & (line < high)).all(1); return arteries.bundle([(line[keep], r[keep])])


def arm(a):
    a.add('Left axillary vein', 'Left subclavian vein', [(9.2, 139.3, 0.0), (10.7, 138.3, -0.35), (12.3, 136.8, -0.7), (13.6, 134.6, -1.1), (14.6, 132.0, -1.7)], [0.44, 0.43, 0.42, 0.4, 0.38]); trunk = 'Left axillary vein'
    # up the arm it lies deep, beside the artery; from the middle of the arm down it is under the skin
    a.add('Left basilic vein', trunk, [(14.6, 132.0, -1.7), (15.6, 128.0, -2.6), (16.7, 123.5, -2.9), (17.5, 119.5, -3.0)], [0.32, 0.27, 0.24, 0.22], [([(17.5, 119.5, -3.0), (18.1, 116.0, -3.0), (19.0, 111.0, -2.9), (19.7, 107.5, -2.7), (20.4, 103.0, -2.8), (21.2, 98.0, -2.4), (22.0, 93.0, -1.4), (22.7, 88.5, -0.1), (23.5, 85.5, 0.7), (24.1, 83.5, 1.3)], [0.22, 0.2, 0.18, 0.15, 0.12], dict(over=0.3))])
    one, twigs = pair('Left brachial artery', [0.16, 0.15, 0.14], 0.42, high=0.97); a.add('Left brachial veins', trunk, *one, twigs)
    a.add('Left cephalic vein', trunk, [(9.9, 138.9, -0.1), (10.6, 138.9, 1.0), (11.7, 138.4, 1.9), (13.4, 137.3, 2.6), (15.8, 134.9, 2.9), (17.9, 131.0, 2.5), (19.6, 126.0, 2.0), (20.9, 120.5, 1.6), (22.1, 115.0, 1.4), (23.3, 110.5, 1.3), (24.2, 107.0, 1.3), (25.2, 103.0, 1.3), (26.6, 97.0, 1.2), (27.8, 91.0, 1.4), (28.7, 87.0, 1.2), (28.9, 84.6, 0.8), (28.3, 82.9, 1.0)], [0.2, 0.19, 0.18, 0.17, 0.15, 0.12], over=0.28)
    a.add('Left median cubital vein', 'Left cephalic vein', [(23.7, 107.6, 1.3), (22.8, 109.0, 1.1), (21.4, 110.6, 0.1), (20.2, 111.7, -1.2), (19.2, 112.2, -2.6)], [0.16, 0.16, 0.16], over=0.28)
    a.add('Left median antebrachial vein', 'Left median cubital vein', [(22.3, 109.6, 0.7), (22.4, 107.0, 1.2), (23.0, 103.0, 1.5), (23.8, 98.0, 1.7), (24.9, 92.0, 2.6), (25.9, 87.5, 3.4)], [0.12, 0.12, 0.11, 0.09], over=0.28)
    for name, artery, wide, out, count in (('Left radial veins', 'Left radial artery', [0.12, 0.11, 0.09], 0.27, 7), ('Left ulnar veins', 'Left ulnar artery', [0.13, 0.12, 0.1], 0.29, 7)):
        one, twigs = pair(artery, wide, out, high=0.8 if 'radial' in name else 0.9, rungs=count); a.add(name, 'Left brachial veins', *one, twigs)
    small = lambda name, artery, off, wide=1.3, parent=trunk: (lambda lines: a.add(name, parent, *lines[0], lines[1:]))(tree(artery, off, wide))
    small('Left anterior circumflex humeral vein', 'Left anterior circumflex humeral artery', (0, 0.25, 0.06)); small('Left posterior circumflex humeral vein', 'Left posterior circumflex humeral artery', (0, 0.36, 0)); small('Left subscapular vein', 'Left subscapular artery', (-0.4, -0.1, 0.1), 1.2)
    small('Left circumflex scapular vein', 'Left circumflex scapular artery', (0.05, 0.32, 0.05), 1.2, 'Left subscapular vein'); small('Left thoracodorsal vein', 'Left thoracodorsal artery', (-0.3, 0, 0.05), 1.2, 'Left subscapular vein')
    line = tree('Left suprascapular artery', (0.05, 0.27, 0.1), 1.25); a.add('Left suprascapular vein', 'Left external jugular vein', *line[0], line[1:], muscles=False)
    a.add('Left lateral thoracic vein', trunk, [(12.3, 136.8, -0.7), (12.9, 135.0, 0.9), (13.6, 131.0, 2.9), (14.3, 125.5, 4.2), (14.0, 119.5, 5.2), (12.6, 113.5, 7.0), (10.6, 108.5, 8.6), (8.7, 105.0, 9.4)], [0.13, 0.12, 0.11, 0.1, 0.08, 0.06], over=0.26)
def hand(a):
    """nets of thin veins: the deep ones beside the arches, the wide net on the back"""
    soft = dict(muscles=False, organs=False, free=True)
    line = tree('Left deep palmar arch', (0, 0.2, -0.02), 1.0); a.add('Left deep palmar venous arch', 'Left radial veins', *line[0], line[1:], **soft); line = tree('Left superficial palmar arterial arch', (0, 0.27, 0.0), 0.95); a.add('Left superficial palmar venous arch', 'Left ulnar veins', *line[0], line[1:], **soft)
    palm = 'Left superficial palmar venous arch'; stems = [(*line, palm) for line in tree('Left common palmar digital arteries', (0.02, 0.0, 0.2), 0.9)[:3]]; fingers = tree('Left proper palmar digital arteries', (0, 0.0, 0.16), 1.05, 0.048, every=3)
    a.add('Left palmar digital veins', palm, *stems[0][:2], stems[1:] + fingers[:6] + [(*line, palm) for line in fingers[6:]], voxel=0.038, **soft)
    rays = {k: arteries.between_rays(arteries.HAND[k], arteries.HAND[k + 1], [1.06, 0.8, 0.45, 0.1], (0, 0, -0.62) if k else (0, 0.2, -0.95)) for k in range(4)}; net = 'Left dorsal venous network of hand'; on = dict(over=0.17, free=True); little, thumb = LINES['Left basilic vein'][1][0][-1], LINES['Left cephalic vein'][0][0][-1]
    ladder = [([rays[1][1], (vec(rays[1][1]) + rays[2][1]) / 2 + (0, 0.6, -0.1), rays[2][1]], 0.08), ([rays[2][1], (vec(rays[2][1]) + rays[3][1]) / 2 + (0, 0.6, -0.1), rays[3][1]], 0.08), ([rays[1][2], (vec(rays[1][2]) + rays[2][1]) / 2, rays[2][2]], 0.07), ([rays[3][1], rays[3][2], little], [0.1, 0.12]), ([rays[1][1], rays[1][2], (27.6, 83.4, 0.6), thumb], [0.1, 0.12]), ([rays[2][2], (26.6, 83.8, 0.5), (27.5, 83.4, 0.6)], [0.08, 0.09]), (rays[3][:2], 0.08), (rays[1][:2], 0.08)]
    a.add(net, 'Left cephalic vein', [(28.4, 83.4, 0.9), *rays[0][2:0:-1], rays[1][1]], [0.12, 0.1, 0.09], [(rays[2][:3], 0.08), *ladder], voxel=0.045, **on)
    lines = []; toward = lambda k, s: arteries.finger(k, s, 1, 0.85)[0][0]
    for k in range(5):
        out = 1 if toward(k, 1) > toward(k, -1) else -1; sides = {}
        for s in (out, -out):
            web = min(max(k - 1 if s == out else k, 0), 3); line = numpy.array(arteries.finger(k, s, 1, 0.85)) + (0, 0, -0.12); sides[s] = line; lines.append(([rays[web][0], *line], [0.07, 0.06, 0.05], net))
        for at in (1, 3): i = min(at, len(sides[1]) - 1); lines.append(([sides[1][i], (sides[1][i] + sides[-1][i]) / 2 + vec(arteries.armbones.BACKS[k]) * 0.25, sides[-1][i]], 0.05))
    a.add('Left dorsal digital veins of hand', net, *lines[0][:2], lines[1:], voxel=0.038, **soft)


def trunk(a):
    one = dict(paired=False, muscles=False); V = trunkbones.VERTEBRAE; front = lambda n, x, off: (x, V[n].centre[1], V[n].centre[2] + off)
    a.add('Azygos vein', 'Superior vena cava', [(-1.8, 136.0, 1.5), (-1.85, 136.8, -0.1), (-1.5, 136.4, -1.7), (-1.05, 135.0, -2.7), front('T6', -0.85, 1.75), front('T7', -0.8, 1.75), front('T8', -0.8, 1.75), front('T9', -0.8, 1.75), front('T10', -0.9, 1.75), front('T11', -1.05, 1.75), front('T12', -1.3, 1.6), (-1.7, 113.6, -0.3)], [0.36, 0.36, 0.35, 0.33, 0.3, 0.28, 0.26, 0.24, 0.22, 0.2, 0.17, 0.14], fixed=(), **one)
    a.add('Hemi-azygos vein', 'Azygos vein', [(-0.75, 125.4, -2.4), (0.1, 125.2, -2.75), (1.1, 124.7, -3.1), (1.75, 123.4, -3.2), front('T10', 1.85, 0.6), front('T11', 1.95, 0.5), front('T12', 2.1, 0.2), (2.4, 113.4, -1.5)], [0.17, 0.17, 0.17, 0.16, 0.15, 0.14, 0.13, 0.11], **one)
    a.add('Accessory hemi-azygos vein', 'Azygos vein', [(-0.75, 128.0, -3.0), (0.3, 128.2, -3.3), (1.4, 129.0, -4.0), front('T6', 1.7, 0.6), front('T5', 1.75, 0.6), front('T4', 1.75, 0.6), (1.9, 139.0, -2.8)], [0.15, 0.15, 0.14, 0.13, 0.12, 0.11, 0.09], **one)
    # the veins between the ribs, above their arteries: the upper ones by one stem, the rest into the azygos veins
    for side, sign in (('Left', 1), ('Right', -1)):
        turned = lambda points: [vec(p) * (sign, 1, 1) for p in points]; high = 'Left brachiocephalic vein' if sign > 0 else 'Azygos vein'; thin = [0.1, 0.095, 0.09, 0.07]
        stem = [(1.9, 140.4, 2.5), (2.6, 140.7, 0.9), (2.7, 140.4, -1.4), (2.5, 139.3, -2.9), (2.3, 137.2, -3.7), (2.2, 134.8, -4.1)] if sign > 0 else [(-1.5, 136.3, -1.8), (-2.1, 137.0, -3.0), (-2.3, 138.6, -3.2), (-2.5, 140.4, -2.8)]; twigs, name = [], f'{side} superior intercostal vein'
        for n in range(2, 12):
            run = turned(groove(n, 0.17 if n > 2 else 0.3, drop=-0.24)); head_ = beside_spine(n) * (sign, 1, 1) + vec(0, 0.24, 0.05)
            into = name if n < 5 else ('Azygos vein' if sign < 0 else 'Accessory hemi-azygos vein' if n < 8 else 'Hemi-azygos vein'); twigs.append(([head_, *run], thin, into))
        core = [(LINES[into][0][0][::10], 0.09) for into in (('Azygos vein',) if sign < 0 else ('Accessory hemi-azygos vein', 'Hemi-azygos vein', 'Azygos vein'))]
        if sign > 0: line = core[-1][0]; core[-1] = line[line[:, 1] < 130], 0.09          # as far as the two on the left cross to it
        link = [([(2.2, 134.8, -4.1), front('T5', 1.75, 0.6)], 0.08)] if sign > 0 else []
        a.add(name, high, stem, [0.15, 0.13, 0.11], link + [(line, r) for line, r in core] + twigs, voxel=0.048, organs=False, **one, beside_of=('Azygos vein', 'Accessory hemi-azygos vein', 'Hemi-azygos vein'))
        head_ = beside_spine(12) * (sign, 1, 1) + vec(0, 0.24, 0.05); a.add(f'{side} subcostal vein', 'Hemi-azygos vein' if sign > 0 else 'Azygos vein', [head_, *turned(groove(12, 0.16, count=7, drop=-0.24))], [0.1, 0.095, 0.09, 0.06], organs=False, **one)
        a.add(f'{side} ascending lumbar vein', f'{side} common iliac vein', turned([(2.8, 97.9, -0.9), (2.75, 99.6, -1.9), (2.75, 101.4, -2.3), (2.8, 104.8, -2.1), (2.75, 108.3, -2.3), (2.6, 111.6, -2.7), (2.4, 114.0, -2.6)]), [0.13, 0.12, 0.11, 0.1], organs=False, **one)
        lines = []
        for n in range(1, 5):
            v = V[f'L{n}']; y = v.centre[1] + 0.3 if n < 4 else 102.6; z = v.centre[2]; near = [(-1.6, y, z + 1.6)] if sign < 0 else [(-0.6, y + 0.1, z + 1.75), (0.7, y + 0.05, z + 1.7), (1.8, y, z + 1.1)]
            lines.append(([*near, *turned([(2.6, y, z - 0.3), (2.75, y - 0.3, z - 1.7), (4.3, y - 0.65, z - 2.5), (6.6, y - 0.8, z - 2.8), (8.8, y - 1.1, z - 2.0)])], [0.13, 0.11, 0.1, 0.06], 'Abdominal part of inferior vena cava'))
        a.add(f'{side} lumbar veins', lines[0][2], *lines[0][:2], lines[1:] + [arteries.inside('Abdominal part of inferior vena cava', 0, 113, 0.12)], voxel=0.05, organs=False, **one)
    line = tree('Left iliolumbar artery', (0.1, 0.1, -0.28), 1.15); more = tree('Left iliacus branch of iliolumbar artery', (0, 0.26, 0.05), 1.15); a.add('Left iliolumbar vein', 'Left common iliac vein', *line[0], [(more[0])], organs=False)
    one_, twigs = pair('Left internal thoracic artery', [0.12, 0.11, 0.1], 0.25, high=0.99, low=0.05, rungs=6); a.add('Left internal thoracic veins', 'Left brachiocephalic vein', *one_, twigs)
    one_, twigs = pair('Left superior epigastric artery', [0.08, 0.07, 0.055], 0.18, rungs=5); a.add('Left superior epigastric veins', 'Left internal thoracic veins', *one_, twigs); one_, twigs = pair('Left musculophrenic artery', [0.08, 0.075, 0.055], 0.18, rungs=5); a.add('Left musculophrenic veins', 'Left internal thoracic veins', *one_, twigs)
    lines = [dome([(-2.6, 0.6), (-4.6, -0.4), (-7.0, -1.8), (-9.4, -2.4)], 0.12), dome([(-3.6, 0.1), (-5.6, 1.6), (-7.8, 2.6), (-10.0, 2.4)], 0.12), dome([(-5.4, 1.45), (-6.2, 3.4), (-6.6, 5.0)], 0.12)]
    a.add('Right superior phrenic vein', 'Thoracic part of inferior vena cava', lines[0], [0.1, 0.09, 0.06], [(lines[1], [0.08, 0.055]), (lines[2], [0.07, 0.05])], organs=False, **one)


def belly(a):
    one = dict(paired=False, muscles=False); cava = 'Abdominal part of inferior vena cava'; kidney = dict(organs=False, **one)
    a.add(cava, 'Thoracic part of inferior vena cava', [heart.INFERIOR_VENA_CAVA[0], (-1.2, 115.0, 1.75), (-1.2, 112.0, 1.95), (-1.27, 110.0, 2.05), (-1.32, 108.0, 2.22), (-1.35, 106.0, 2.45), (-1.32, 104.0, 2.52), (-1.2, 102.7, 2.45)], [1.1, 1.05, 1.0, 0.98, 0.97, 0.95, 0.93, 0.88], flat=((0.1, 0, 1), 0.86), voxel=0.09, clear=False, free=True, **one)
    a.add('Left common iliac vein', cava, [(-1.05, 102.9, 2.4), (0.1, 101.7, 2.2), (1.2, 100.2, 1.75), (2.2, 98.6, 0.85), (2.65, 97.6, 0.2)], [0.74, 0.68, 0.64, 0.6, 0.55], flat=((0, 0.4, 1), 0.82), organs=False, free=True, **one); a.add('Right common iliac vein', cava, [(-1.35, 102.9, 2.4), (-1.9, 101.0, 1.65), (-2.45, 99.1, 0.75), (-2.65, 97.6, 0.2)], [0.74, 0.66, 0.6, 0.55], flat=((0, 0.4, 1), 0.82), organs=False, free=True, **one)
    a.add('Left renal vein', cava, [(-1.0, 109.2, 2.1), (-0.1, 109.0, 3.2), (0.8, 109.05, 3.75), (1.9, 109.8, 3.0), (2.9, 110.4, 1.9), (3.8, 110.7, 1.1), (4.5, 110.8, 0.7)], [0.38, 0.32, 0.29, 0.34, 0.36, 0.34, 0.27], [([(4.1, 110.75, 0.9), (4.8, 111.7, 0.6), (5.3, 112.4, 0.1)], [0.16, 0.12]), ([(4.2, 110.75, 0.85), (4.9, 109.9, 0.55), (5.5, 109.6, 0.0)], [0.16, 0.12])], **kidney)
    a.add('Right renal vein', cava, [(-1.6, 110.4, 1.9), (-2.6, 109.6, 1.45), (-3.6, 109.2, 1.15), (-4.3, 109.0, 0.75)], [0.4, 0.36, 0.34, 0.27], [([(-3.9, 109.1, 1.0), (-4.5, 109.9, 0.75), (-5.0, 110.7, 0.2)], [0.16, 0.12]), ([(-4.0, 109.1, 0.95), (-4.7, 108.2, 0.6), (-5.2, 107.8, 0.0)], [0.16, 0.12])], **kidney)
    for name, artery, only, parent in (('Left testicular vein', 'Left testicular artery', 'male', 'Left renal vein'), ('Right testicular vein', 'Right testicular artery', 'male', cava), ('Left ovarian vein', 'Left ovarian artery', 'female', 'Left renal vein'), ('Right ovarian vein', 'Right ovarian artery', 'female', cava)):
        sign = 1 if 'Left' in name else -1; run = along(artery, [(sign * 0.3, 0, 0.05), (sign * 0.22, 0, 0.0), (sign * 0.2, 0.05, 0.1)], 0.2 if sign > 0 else 0.22, 1.0); a.add(name, parent, [(2.9, 110.4, 1.9), (3.0, 108.6, 2.4), *run] if sign > 0 else [(-1.4, 107.9, 2.7), *run], [0.13, 0.12, 0.11, 0.09], paired=False, only=only, organs=False)
    # the portal vein and what feeds it
    gate = [(-0.9, 113.1, 3.2), *abdomen_portal()]; a.add('Hepatic portal vein', None, gate, [0.62, 0.6, 0.57], clear=False, paired=False); start = gate[0]; portal = 'Hepatic portal vein'
    past = lambda k: (lambda run: [run[0] + (-0.25, 0, 0.42), *run[2:]])(along('Superior mesenteric artery', (-0.1, 0.05, 0.17), line=k)); twigs = [(past(k), [0.13, 0.11, 0.08], dict(free=True, clear=False)) for k in range(1, 13)]          # over the front of the artery, then beside its branches
    a.add('Superior mesenteric vein', portal, [start, (-0.55, 111.7, 3.4), (-0.45, 110.2, 4.0), (-0.5, 108.6, 5.0), (-0.65, 107.0, 6.0), (-0.85, 105.4, 6.0), (-1.15, 103.8, 4.6), (-2.1, 101.7, 3.8), (-3.8, 100.0, 2.3), (-5.0, 98.9, 2.2)], [0.52, 0.48, 0.45, 0.42, 0.38, 0.34, 0.3, 0.24, 0.18, 0.12], twigs, k=0.1, paired=False, muscles=False, beside_of=('Superior mesenteric artery',))
    a.add('Splenic vein', portal, [start, (0.1, 113.7, 3.5), (1.2, 114.1, 2.9), (2.6, 114.2, 1.7), (4.0, 114.4, 0.6), (5.5, 114.7, -0.3), (7.0, 115.4, -0.95), (8.2, 116.0, -1.2)], [0.44, 0.4, 0.38, 0.36, 0.34, 0.32, 0.29, 0.25], [([(7.8, 115.85, -1.1), (8.6, 117.2, -1.6), (9.0, 118.0, -1.9)], [0.15, 0.11]), ([(7.8, 115.85, -1.1), (8.8, 115.6, -0.95), (9.5, 115.4, -0.7)], [0.15, 0.11]), ([(7.4, 115.6, -1.05), (8.4, 114.7, -0.5), (9.0, 114.0, 0.1)], [0.14, 0.11])], **one)
    a.add('Inferior mesenteric vein', 'Splenic vein', [(2.6, 114.1, 1.7), (2.8, 112.6, 1.6), (3.0, 110.5, 2.7), (3.0, 108.0, 3.2), (2.8, 105.0, 3.7), (2.6, 102.0, 3.6), (2.4, 99.4, 3.0), (2.05, 97.4, 2.3)], [0.2, 0.2, 0.19, 0.19, 0.18, 0.17, 0.16, 0.15], **one); lower, upper = 'Inferior mesenteric vein', 'Superior mesenteric vein'
    lines = tree('Sigmoid arteries', (0.1, 0.24, 0.1), 1.2); a.add('Sigmoid veins', lower, *lines[0], [(*line, lower) if k < 3 else line for k, line in enumerate(lines[1:])], free=True, clear=False, paired=False)
    calm = dict(free=True, clear=False, paired=False); line = tree('Middle colic artery', (0.0, 0.05, 0.26), 1.2); a.add('Middle colic vein', upper, *line[0], line[1:], **calm); line = tree('Right colic artery', (0.0, -0.27, 0.1), 1.2); a.add('Right colic vein', upper, *line[0], line[1:], **calm)
    a.add('Left gastro-omental vein', 'Splenic vein', [(7.7, 115.9, -0.5), (8.5, 115.6, 1.2), (8.6, 114.8, 3.2), (8.0, 113.7, 5.0), (6.6, 112.4, 6.1), (5.0, 111.6, 6.9), (3.2, 111.4, 7.4)], [0.13, 0.13, 0.12, 0.1, 0.07], **one); a.add('Right gastro-omental vein', upper, [(-0.4, 111.2, 3.4), (-0.9, 110.7, 4.7), (-1.6, 111.2, 6.0), (-0.9, 111.3, 7.0), (0.6, 111.1, 7.5), (2.4, 111.2, 7.5)], [0.14, 0.13, 0.12, 0.1, 0.07], **one)
    # in the liver: the portal branches run with the arteries, the hepatic veins between them, up to the cava under the diaphragm
    below = (0.05, -0.12, -0.3); inside = dict(clear=False, paired=False); grow = lambda lines, first: [(points, r) for (points, _), r in zip(lines, first)]
    left, right = tree('Left hepatic artery', below), tree('Right hepatic artery', below); a.add('Left portal vein', portal, *grow(left, [[0.4, 0.34, 0.24, 0.1]])[0], grow(left[1:], [[0.2, 0.09], [0.22, 0.1], [0.17, 0.08], [0.15, 0.08]]), k=0.1, voxel=0.075, **inside)
    a.add('Right portal vein', portal, *grow(right, [[0.46, 0.4, 0.28, 0.1]])[0], grow(right[1:], [[0.26, 0.1], [0.32, 0.22, 0.09], [0.24, 0.09], [0.12, 0.09], [0.17, 0.08]]), k=0.1, voxel=0.075, **inside)
    root = 'Thoracic part of inferior vena cava' if LINES['Thoracic part of inferior vena cava'][0][0][:, 1].min() < 121.5 else cava
    a.add('Left hepatic vein', root, [(-1.3, 121.9, 1.9), (-0.4, 122.3, 2.9), (1.0, 122.1, 4.2), (2.6, 121.5, 5.3), (4.4, 120.9, 6.3)], [0.42, 0.38, 0.3, 0.2, 0.09], [([(0.4, 122.2, 3.7), (0.8, 121.2, 5.4), (1.3, 119.9, 7.2)], [0.2, 0.09]), ([(2.0, 121.7, 4.9), (3.2, 122.4, 4.8), (4.4, 122.9, 5.0)], [0.15, 0.08])], k=0.1, voxel=0.075, **inside)
    a.add('Middle hepatic vein', root, [(-1.5, 121.9, 2.0), (-2.0, 121.6, 3.4), (-2.6, 120.6, 5.0), (-3.3, 119.0, 6.6), (-3.9, 117.2, 7.8)], [0.42, 0.37, 0.3, 0.2, 0.09], [([(-2.3, 121.1, 4.2), (-3.6, 121.2, 5.6), (-4.7, 120.7, 7.0)], [0.18, 0.09]), ([(-2.8, 120.2, 5.5), (-2.6, 119.2, 7.2), (-2.4, 117.8, 8.4)], [0.16, 0.08])], k=0.1, voxel=0.075, **inside)
    a.add('Right hepatic vein', root, [(-1.7, 121.7, 1.6), (-3.0, 121.8, 1.8), (-4.8, 121.0, 2.0), (-6.8, 119.3, 2.1), (-8.6, 117.0, 1.9)], [0.46, 0.42, 0.34, 0.22, 0.09], [([(-4.0, 121.4, 1.9), (-6.0, 122.2, 3.0), (-8.0, 122.0, 3.6)], [0.2, 0.09]), ([(-5.4, 120.6, 2.0), (-7.4, 119.6, 0.0), (-9.0, 118.2, -1.6)], [0.2, 0.09])], k=0.1, voxel=0.075, **inside)
def abdomen_portal(): return [(-1.0, 113.2, 3.1), (-1.4, 115.2, 3.4), (-1.6, 117.2, 3.6)]          # the line abdomen.py hollows the liver and pancreas for


def pelvis(a):
    a.add('Left external iliac vein', 'Left common iliac vein', [(2.65, 97.6, 0.15), (3.2, 95.6, -0.35), (3.5, 93.3, -0.1), (3.6, 91.4, 0.9), (3.75, 89.9, 2.3), (3.95, 88.5, 3.5)], [0.52, 0.5, 0.48, 0.48, 0.48, 0.48], organs=False); a.add('Left internal iliac vein', 'Left common iliac vein', [(2.65, 97.6, 0.15), (2.7, 96.3, -0.9), (2.85, 95.0, -1.6), (2.95, 94.0, -1.95)], [0.4, 0.37, 0.35, 0.32]); trunk = 'Left internal iliac vein'
    beside_ = lambda name, artery, off, wide=1.2, parent=trunk, **how: (lambda lines: a.add(name, parent, *lines[0], lines[1:], **{'organs': False, **how}))(tree(artery, off, wide))
    beside_('Left superior gluteal veins', 'Left superior gluteal artery', (0, -0.38, -0.12), 1.15); beside_('Left inferior gluteal veins', 'Left inferior gluteal artery', (-0.33, -0.05, 0.05)); beside_('Left internal pudendal vein', 'Left internal pudendal artery', (-0.12, 0.22, 0.08), 1.15); beside_('Left obturator vein', 'Left obturator artery', (-0.1, -0.24, -0.05), organs=True)          # hers passes the ovary
    a.add('Left lateral sacral veins', trunk, [(3.0, 94.2, -1.5), (2.75, 92.7, -2.8), (2.2, 91.0, -4.8), (1.7, 89.4, -6.5), (1.4, 88.2, -7.2)], [0.11, 0.1, 0.09, 0.07], [([(2.1, 91.2, -5.0), (1.2, 91.4, -4.9), (0.4, 91.5, -4.9)], [0.07, 0.055]), ([(1.75, 89.6, -6.3), (1.0, 89.7, -6.4), (0.35, 89.7, -6.4)], [0.07, 0.055])], muscles=False)
    a.add('Left inferior epigastric vein', 'Left external iliac vein', along('Left inferior epigastric artery', [(-0.28, 0.05, 0), (-0.22, 0, 0)]), [0.13, 0.12, 0.1, 0.07])
    dorsal = [(0, 83.2, 2.6), (0, 83.25, 3.9), (0, 82.95, 6.0), (0, 81.7, 7.95), (0, 79.8, 9.3), (0, 78.2, 9.95)]; a.add('Deep dorsal vein of penis', None, [(0, 83.6, 1.4), *dorsal], [0.12, 0.11, 0.08], paired=False, only='male', muscles=False, fixed=())


def leg(a):
    a.add('Left femoral vein', 'Left external iliac vein', [(3.95, 88.5, 3.5), (4.15, 87.0, 4.1), (4.35, 85.2, 4.35), (4.85, 82.5, 3.95), (5.75, 78.8, 3.35), (6.45, 74.0, 2.8), (6.9, 69.0, 1.85), (7.05, 64.0, 0.65), (7.1, 60.0, -0.75), (7.2, 57.5, -1.85), (7.35, 55.8, -2.6)], [0.48, 0.48, 0.47, 0.44, 0.42, 0.42, 0.41, 0.4, 0.4, 0.39, 0.39], organs=False); main = 'Left femoral vein'
    a.add('Left popliteal vein', main, [(7.35, 55.8, -2.6), (7.8, 53.0, -4.15), (8.15, 50.0, -5.6), (8.3, 47.0, -6.7), (8.25, 44.0, -7.15), (8.3, 41.5, -6.8), (8.6, 39.3, -6.2), (8.75, 37.8, -5.8)], [0.38, 0.37, 0.37, 0.36, 0.36, 0.35, 0.33, 0.31]); knee = 'Left popliteal vein'
    a.add('Left great saphenous vein', main, [(4.4, 85.0, 4.4), (4.3, 84.6, 5.6), (3.8, 82.5, 5.8), (3.1, 78.5, 4.7), (2.7, 73.0, 3.3), (2.6, 66.0, 1.5), (2.9, 59.0, -0.7), (3.1, 53.0, -2.9), (3.1, 48.0, -4.3), (3.0, 43.0, -4.0), (3.3, 37.5, -2.6), (3.9, 30.0, -2.0), (4.6, 20.0, -1.9), (5.1, 13.0, -1.7), (5.4, 9.8, -0.9), (6.0, 7.4, 1.0), (6.7, 6.2, 3.0)], [0.24, 0.23, 0.22, 0.21, 0.2, 0.18, 0.15], over=0.3)
    a.add('Left small saphenous vein', knee, [(8.3, 47.3, -6.7), (8.3, 47.0, -8.0), (8.4, 44.5, -9.2), (8.5, 38.0, -10.1), (8.6, 30.0, -9.9), (8.6, 22.0, -8.6), (9.0, 14.0, -8.0), (10.0, 9.0, -7.4), (10.9, 6.6, -5.8), (11.2, 5.4, -3.2), (11.5, 4.7, -0.6)], [0.18, 0.18, 0.17, 0.16, 0.14, 0.12], over=0.26)
    beside_ = lambda name, artery, off, wide=1.2, parent=main, **how: (lambda lines: a.add(name, parent, *lines[0], lines[1:], **how))(tree(artery, off, wide))
    beside_('Left deep femoral vein', 'Left deep femoral artery', [(-0.5, 0, -0.05), (-0.3, 0, 0.2), (0, 0, 0.32)], 1.1); deep = 'Left deep femoral vein'
    beside_('Left lateral circumflex femoral veins', 'Left lateral circumflex femoral artery', (0, 0.36, 0.08), 1.0, deep); beside_('Left medial circumflex femoral veins', 'Left medial circumflex femoral artery', (0, 0.33, 0), 1.0, deep)
    line = tree('Left perforating femoral arteries', (0, 0.28, 0.05), 1.1); a.add('Left perforating veins', deep, *line[0], line[1:])
    a.add('Left superficial epigastric vein', 'Left great saphenous vein', [(4.3, 84.7, 5.3), (4.9, 86.6, 6.6), (5.9, 89.5, 7.6), (6.8, 93.0, 8.7), (7.3, 97.0, 9.5), (7.3, 101.5, 10.1), (7.0, 105.8, 10.3)], [0.1, 0.1, 0.09, 0.08, 0.06], over=0.24)
    a.add('Left external pudendal veins', 'Left great saphenous vein', [(4.2, 84.2, 5.7), (3.3, 84.5, 6.5), (2.2, 84.6, 7.0), (1.0, 84.5, 6.9)], [0.09, 0.085, 0.075], [([(3.2, 84.5, 6.6), (2.9, 82.6, 6.6), (2.8, 80.6, 6.4)], [0.07, 0.055])], muscles=False)
    a.add('Superficial dorsal veins of penis', 'Left external pudendal veins', [(0.9, 84.4, 6.6), (0.25, 83.9, 6.6), (0, 82.9, 7.4), (0, 81.6, 8.75), (0, 79.9, 9.75), (0, 78.4, 10.35)], [0.075, 0.07, 0.06], [([(0, 83.4, 7.0), (-0.3, 83.9, 6.6), (-0.9, 84.4, 6.6)], 0.06)], paired=False, only='male', muscles=False)
    lines = [line for name, off in (('superior medial', (0, 0.26, 0)), ('superior lateral', (0, 0.26, 0)), ('inferior medial', (0, -0.25, 0)), ('inferior lateral', (0, 0.25, 0))) for line in [(*tree(f'Left {name} genicular artery', off, 1.1)[0], knee)]] + [arteries.inside(knee, 41.5, 51, 0.12)]
    a.add('Left genicular veins', knee, *lines[0][:2], lines[1:], voxel=0.05, organs=False)
    for name, artery, wide, out, high, count in (('Left posterior tibial veins', 'Left posterior tibial artery', [0.15, 0.14, 0.1], 0.36, 0.97, 9), ('Left fibular veins', 'Left fibular artery', [0.14, 0.13, 0.08], 0.3, 1.0, 8), ('Left anterior tibial veins', 'Left anterior tibial artery', [0.13, 0.12, 0.09], 0.29, 0.95, 8)):
        one, twigs = pair(artery, wide, out, high=high, rungs=count); a.add(name, 'Left posterior tibial veins' if 'fibular' in name else knee, *one, twigs)
def foot(a):
    soft = dict(muscles=False, organs=False, free=True); outer = LINES['Left small saphenous vein'][0][0][-1]; beside_ = lambda name, artery, off, wide, parent, more=(), **how: (lambda lines: a.add(name, parent, *lines[0], [*[(*line, parent) for line in lines[1:]], *more], **{**soft, **how}))(tree(artery, off, wide, 0.05))
    a.add('Left dorsal venous arch of foot', 'Left great saphenous vein', [(6.7, 6.2, 3.0), (7.2, 6.3, 4.4), (8.6, 5.9, 4.7), (10.1, 5.2, 3.9), (11.2, 4.6, 2.4), (11.5, 4.7, 0.9), outer], [0.14, 0.13, 0.13, 0.12], [([(6.9, 6.3, 3.6), (8.3, 6.9, 2.2), (9.8, 6.3, 1.6), (11.2, 4.9, 1.2)], [0.08, 0.07])], over=0.2); top = 'Left dorsal venous arch of foot'
    ridges = {k: arteries.gap_of_foot(k, [0.45, 0.7, 1.0], (0, 0.72, 0)) for k in range(4)}; a.add('Left dorsal metatarsal veins', top, ridges[1], [0.085, 0.07], [(ridges[k], [0.085, 0.07], top) for k in (0, 2, 3)] + [(LINES[top][0][0][int(0.12 * len(LINES[top][0][0])):int(0.8 * len(LINES[top][0][0])):6], 0.08)], **soft)
    lines = [([ridges[k][-1], *(numpy.array(arteries.toe(j, s, 1)) + (0, 0.14, 0))], [0.065, 0.06, 0.05], 'Left dorsal metatarsal veins') for k in range(4) for j, s in ((k, 1 if arteries.toe(k, 1, 1)[0][0] > arteries.toe(k, -1, 1)[0][0] else -1), (k + 1, -1 if arteries.toe(k + 1, 1, 1)[0][0] > arteries.toe(k + 1, -1, 1)[0][0] else 1))]; a.add('Left dorsal digital veins of foot', lines[0][2], *lines[0][:2], lines[1:], voxel=0.038, **soft)
    beside_('Left medial plantar veins', 'Left medial plantar artery', (0.22, 0, 0.02), 1.1, 'Left posterior tibial veins', [(*tree('Left superficial medial plantar artery', (0.18, 0, 0), 1.1)[0],)]); beside_('Left lateral plantar veins', 'Left lateral plantar artery', (0.05, 0.05, -0.28), 1.0, 'Left posterior tibial veins')
    beside_('Left plantar venous arch', 'Left plantar arch', (0, 0.05, -0.26), 1.05, 'Left lateral plantar veins'); beside_('Left plantar metatarsal veins', 'Left plantar metatarsal arteries', (0.17, 0.0, -0.02), 1.0, 'Left plantar venous arch'); beside_('Left plantar digital veins', 'Left proper plantar digital arteries', (0, -0.13, 0.0), 1.1, 'Left plantar metatarsal veins', [(*tree('Left common plantar digital arteries', (0.1, -0.12, 0), 1.0)[k],) for k in range(4)], voxel=0.038)
    webs = {k: (vec(arteries.gap_of_foot(k, [1.0], (0, -0.62, 0.15))[0]) + (0.1, 0, 0), vec(ridges[k][-1])) for k in range(4)}; a.add('Left intercapitular veins of foot', None, [*webs[1]], 0.06, [([*webs[k]], 0.06, 'Left dorsal metatarsal veins') for k in (0, 2, 3)] + [([ridges[k][-1], (vec(ridges[k][-1]) + ridges[k + 1][-1]) / 2 + (0, 0.28, -0.25), ridges[k + 1][-1]], 0.055) for k in range(3)], **soft)


# ---- the lungs: the veins run between the segments, away from the bronchi, to the pulmonary veins at the heart
def lungs(a):
    bare = dict(clear=False, paired=False, k=0.08, voxel=0.055); lines = chest.bronchial_lines(); follow = lambda name: numpy.array(lines[name][0][0]); right = lambda name: f'{name} segmental bronchus of right lung'; left = lambda name: f'{name} segmental bronchus of left lung'
    def between(one, two, share=0.5, count=6):
        """halfway between two bronchi, from near the root outward"""
        p, q = (curve(follow(name), count=count)[0] for name in (one, two)); return p + (q - p) * share
    def vein(name, parent, line, size, off=(0, 0, 0), skip=1):
        line = numpy.asarray(line)[skip:] + vec(off); way = unit(line[-1] - line[-3]); side = unit(numpy.cross(way, (0.3, 1, 0.2))); long = numpy.linalg.norm(line[-1] - line[0]); fork = lambda k, s, far: ([line[k], line[k] + way * long * far * 0.45 + side * s * long * far * 0.4, line[k] + way * long * far + side * s * long * far * 0.75], [size * 0.55, 0.075])
        a.add(name, parent, line, [size, size * 0.85, size * 0.55, 0.09], [fork(-4, 1, 0.42), fork(-3, -1, 0.36), fork(-2, 1, 0.24)], **bare)
    upper, lower = 'Left superior pulmonary vein', 'Left inferior pulmonary vein'
    vein('Apicoposterior vein of left lung', upper, between(left('Apicoposterior'), left('Anterior'), 0.35), 0.24, (0, 0, 0.3)); vein('Anterior vein of left lung', upper, between(left('Anterior'), left('Superior lingular'), 0.45), 0.23)
    a.add('Lingular vein of left lung', upper, [(5.7, 131.3, -0.4), (6.3, 130.7, 0.3), (6.8, 130.2, 0.9)], [0.27, 0.25, 0.23], clear=False, paired=False); stem = 'Lingular vein of left lung'
    vein('Superior lingular vein of left lung', stem, between(left('Superior lingular'), left('Inferior lingular'), 0.4), 0.19, (0.1, 0.35, 0.25), 2); vein('Inferior lingular vein of left lung', stem, between(left('Superior lingular'), left('Inferior lingular'), 1.0), 0.19, (0, -0.5, 0.2), 2)
    vein('Superior vein of left lung', lower, between(left('Superior'), left('Superior'), 0), 0.23, (0.1, -0.5, 0.2)); vein('Superior basal vein of left lung', lower, between(left('Anterior basal'), left('Lateral basal'), 0.5), 0.27); vein('Inferior basal vein of left lung', lower, between(left('Medial basal'), left('Posterior basal'), 0.6), 0.27)
    upper, lower = 'Right superior pulmonary vein', 'Right inferior pulmonary vein'
    vein('Apical vein of right lung', upper, between(right('Apical'), right('Anterior'), 0.35), 0.24, (0, 0, 0.2)); vein('Anterior vein of right lung', upper, between(right('Anterior'), right('Anterior'), 0), 0.23, (0, -0.55, 0)); vein('Posterior vein of right lung', upper, between(right('Apical'), right('Posterior'), 0.6), 0.23)
    vein('Lateral vein of right lung', upper, between(right('Lateral'), right('Medial'), 0.35), 0.2, (0, 0.35, 0)); vein('Medial vein of right lung', upper, between(right('Medial'), right('Medial'), 0), 0.2, (0.1, -0.45, 0))
    vein('Superior vein of right lung', lower, between(right('Superior'), right('Superior'), 0), 0.23, (-0.1, -0.5, 0.2)); vein('Superior basal vein of right lung', lower, between(right('Anterior basal'), right('Lateral basal'), 0.5), 0.27); vein('Inferior basal vein of right lung', lower, between(right('Medial basal'), right('Posterior basal'), 0.6), 0.27)


def add(body):
    a = Vessels(body, 'veins', arteries.CLEAR); a.apart = True
    for name in ('Superior vena cava', 'Thoracic part of inferior vena cava', *(f'{side} {level} pulmonary vein' for side in ('Left', 'Right') for level in ('superior', 'inferior'))):
        line, r = {'Superior vena cava': (heart.SUPERIOR_VENA_CAVA, 0.95), 'Thoracic part of inferior vena cava': (heart.INFERIOR_VENA_CAVA, 1.1), 'Left superior pulmonary vein': (heart.LEFT_SUPERIOR_PULMONARY_VEIN, 0.5), 'Left inferior pulmonary vein': (heart.LEFT_INFERIOR_PULMONARY_VEIN, 0.5), 'Right superior pulmonary vein': (heart.RIGHT_SUPERIOR_PULMONARY_VEIN, 0.5), 'Right inferior pulmonary vein': (heart.RIGHT_INFERIOR_PULMONARY_VEIN, 0.5)}[name]; a.line(name, line, [r, r])
    neck(a); sinuses(body, a); head(a); arm(a); hand(a); belly(a); trunk(a); lungs(a); pelvis(a); leg(a); foot(a)
